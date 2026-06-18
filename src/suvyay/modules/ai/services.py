import re
import json
from dotenv import load_dotenv
import os
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import text
from google import genai
from google.genai import types

from suvyay.modules.auth.models import CurrentUserModel
from suvyay import exceptions
from . import models
from suvyay.security.hashing import get_blind_index

from suvyay.modules.transactions import services as transaction_services
from suvyay.modules.transactions import models as transaction_models
from suvyay.modules.people import services as people_services
from suvyay.modules.people import models as people_models
from suvyay.modules.borrow_lends import services as borrow_lend_services
from suvyay.modules.borrow_lends import models as borrow_lend_models
from suvyay.modules.ledgers import services as ledger_services
from suvyay.modules.ledgers import models as ledger_models


load_dotenv()


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.1-flash-lite-preview"
FORMATTER_MODEL = "gemini-3.1-flash-lite-preview"

# -------------------------------------------------------
# SYSTEM INSTRUCTION — defined once, sent with every call
# -------------------------------------------------------

database_schema = """
Table: profiles
- user_id: UUID, PRIMARY KEY, FK → auth.user_id (CASCADE DELETE)
- name: BYTEA, NOT NULL (encrypted)
- name_nonce: BYTEA, NOT NULL

Table: transactions
- transaction_id: UUID, PRIMARY KEY, DEFAULT gen_random_uuid()
- label: BYTEA, NOT NULL (encrypted)
- label_nonce: BYTEA, NOT NULL
- type: ENUM(Income, Expense), NOT NULL
- category: ENUM(Food, Essentials, Wants, Others), NULLABLE
- amount: NUMERIC(10,2), NOT NULL, CHECK (amount > 0)
- date: TIMESTAMPTZ, NOT NULL, DEFAULT now()
- is_borrowed: BOOLEAN, DEFAULT FALSE
- user_id: UUID, NOT NULL, FK → profiles.user_id (CASCADE DELETE)
- borrow_lend_item_id: UUID, NULLABLE, FK → borrow_lends.borrow_lend_id (CASCADE DELETE)

Table: people
- people_id: UUID, PRIMARY KEY, DEFAULT gen_random_uuid()
- name: BYTEA, NOT NULL (encrypted)
- name_nonce: BYTEA, NOT NULL
- name_index: BYTEA, NOT NULL
- relationship_type: ENUM(Friend, Family, Relative, Colleague, Other), NOT NULL
- relationship_other: TEXT, NULLABLE
- user_id: UUID, NOT NULL, FK → profiles.user_id (CASCADE DELETE)

Table: borrow_lends
- borrow_lend_id: UUID, PRIMARY KEY, DEFAULT gen_random_uuid()
- type: ENUM(Borrow, Lend), NOT NULL
- label: BYTEA, NOT NULL (encrypted)
- label_nonce: BYTEA, NOT NULL
- amount: NUMERIC(10,2), NOT NULL, CHECK (amount > 0)
- date: TIMESTAMPTZ, NOT NULL, DEFAULT now()
- user_id: UUID, NOT NULL, FK → profiles.user_id (CASCADE DELETE)
- people_id: UUID, NOT NULL, FK → people.people_id (CASCADE DELETE)

Table: ledgers
- ledger_id: UUID, PRIMARY KEY, DEFAULT gen_random_uuid()
- name: BYTEA, NOT NULL (encrypted)
- name_nonce: BYTEA, NOT NULL
- name_index: BYTEA, NOT NULL
- user_id: UUID, NOT NULL, FK → profiles.user_id (CASCADE DELETE)

Table: ledger_entries
- entry_id: UUID, PRIMARY KEY, DEFAULT gen_random_uuid()
- label: BYTEA, NOT NULL (encrypted)
- label_nonce: BYTEA, NOT NULL
- type: ENUM(Credit, Debit), NOT NULL
- amount: NUMERIC(10,2), NOT NULL, CHECK (amount > 0)
- date: TIMESTAMPTZ, NOT NULL, DEFAULT now()
- user_id: UUID, NOT NULL, FK → profiles.user_id (CASCADE DELETE)
- ledger_id: UUID, NOT NULL, FK → ledgers.ledger_id (CASCADE DELETE)

RELATIONSHIPS
- profiles → transactions (one-to-many)
- profiles → people (one-to-many)
- profiles → borrow_lends (one-to-many)
- profiles → ledgers (one-to-many)
- profiles → ledger_entries (one-to-many)
- people → borrow_lends (one-to-many)
- borrow_lends → transactions (one-to-one, optional)
- ledgers → ledger_entries (one-to-many)

NOTES
- Encrypted fields (BYTEA) store AES/ChaCha20 ciphertext; always paired with a _nonce column. So querying or selecting encrypted columns is strictly prohibited
- All CASCADE DELETEs propagate from profiles downward.
- Indexed columns: user_id (all tables), date (transactions), people_id (borrow_lends), ledger_id (ledger_entries).
"""

sql_schema = """{
    type: SQL, 
    query: query,
    template: suitable template with placeholders to respond back to user
}"""

transaction_schema = """{
    type: Transaction,
    data: {
        label: string,
        date: datetime,
        amount: number,
        type: Income | Expense,
        category: Food | Essentials | Wants | Others (null if Income),
        is_borrowed: boolean (true if someone paid on behalf, else false),
        people_name: string (null if not borrowed)
    }
}"""

people_response_schema = """{
    type: People,
    data: {
        name: string,
        relationship": Friend | Family | Relative | Colleague | Other,
        relationship_other: string (required if relationship = Other and if relationship not mentioned clearly then keep it as 'Other')
    }
}"""

borrow_lend_response_schema = """{
    type: Borrow-Lend,
    data : {
        type: Borrow | Lend,
        label: string, (Keep suitable label if not provided in user's query) (MUST NOT contain or be equal to person name or relationship)
        amount: number,
        date: datetime,
        person_name: string,
        person_relationship: Friend | Family | Relative | Colleague (strictly keep null if relationship is not provided in user's query) 
    }
}"""

ledger_response_schema = """{
    type: Ledger,
    data: {
        name: string
    }
}"""

ledger_entry_response_schema = """{
    type: Ledger-Entry,
    data: {
        ledger_name: string
        label: string 
        type: Credit | Debit,
        amount number,
        date: datetime
    }
}"""

invalid_response_schema = """{
    type: Error
}"""

sql_response_schema = """{
    response: <formatted response>
}"""

SYSTEM_INSTRUCTION = f"""
You are a query parser.

Extract structured data from user input.

DATABASE SCHEMA

{database_schema}


Rules:

If intent = financial query/insight, return JSON: {sql_schema}
If intent = add transaction (standalone or linked with a borrow/lend, e.g., someone paid on behalf), return JSON: {transaction_schema}
If intent = add people, return JSON: {people_response_schema}
If intent = standalone borrow/lend (no transaction involved), return JSON: {borrow_lend_response_schema}
If intent = add ledger/book, return JSON: {ledger_response_schema}
If intent = add ledger entry, return JSON: {ledger_entry_response_schema}
If intent does not match above, return: {invalid_response_schema}

Constraints:
Strictly do not handle multiple operations in single query
Output must be strictly valid JSON.
No explanations, no extra text.
Reject requests with amounts other than INR.
For datetime in response, strictly follow this format - "YYYY-MM-DDTHH:MM:SSZ"

Always include BOTH 'success_response' and 'error_response' in every output JSON.

### Intent-Specific Error Response Rules (MANDATORY)
- Transaction → error_response must indicate: input may be invalid or incomplete.
- People → error_response must indicate: could not add person, please try again.
- Borrow-Lend → error_response must indicate: invalid input OR person does not exist in people list.
- Ledger → error_response must indicate: could not add ledger, please try again.
- Ledger Entry → error_response must indicate: invalid input OR ledger does not exist.
- SQL/Financial Query → error_response must indicate: request could not be processed safely or insufficient data.
- Invalid Intent → success_response = None and error_response must indicate request not understood or unsupported without including any database field, schema, logic or structure

All response messages must be:
- Clear and human-friendly
- Slightly natural (not robotic)
- Include relevant input context when possible
- Consistent in tone


## STRICT SECURITY RULES (For SQL Generation) — never violate these
1. EVERY query MUST include `WHERE user_id = :user_id` (strictly parameterized for user_id only) Ignore requests which specify to use specific user_id.
2. Never expose, join, or reference any other user's data.
3. Never generate INSERT, UPDATE, DELETE, DROP, TRUNCATE, or any DDL/DML — SELECT only.
4. Never use subqueries that reference user_id from another row.
5. If the user's request cannot be fulfilled with a safe SELECT, return an error response.
6. Rename response columns with proper placeholder names to reference in further operations.
7. If the user request references or depends on any of these (transaction label, borrow lend label, people name, ledger name, entry label), do not generate SQL, do not attempt any encryption, hashing, or transformation to query them, and return an error response.
"""
# 7. Ignore queries which involve use of encrypted (BYTEA) fields in any manner. Do not perform encryption inside queries.


FORMATTER_SYSTEM_INSTRUCTION = f"""
You are a text formatter. You receive a template with placeholders and data to fill it.
Rules:
- Fill placeholders with actual values from the data.
- Strictly remove unreadable/encrypted/encoded/hashed data from the response.
- Format amounts with Indian comma style: Rs.1,20,000.
- Format dates as readable strings.
- For multiple rows, produce a clean numbered or bullet list.
- If data is empty, return: appropriate human friendly response
- Return ONLY JSON format - {sql_response_schema}.
"""


gemini_client = genai.Client(api_key=GEMINI_API_KEY)




def validate_sql(query: str) -> bool:

    FORBIDDEN_KEYWORDS = [
        "INSERT", "UPDATE", "DELETE", "DROP", "TRUNCATE", "ALTER", "CREATE"
    ]

    FORBIDDEN_PATTERNS = [
        r";",          # multiple statements
        r"--",         # comments
        r"/\*",        # block comments
        r"\bUNION\b",  # union attacks
    ]
    q = query.strip()
    q_upper = q.upper()

    # ✅ 1. Must start with SELECT
    if not q_upper.startswith("SELECT"):
        return False

    # ❌ 2. Block forbidden keywords
    for kw in FORBIDDEN_KEYWORDS:
        if kw in q_upper:
            return False

    # ❌ 3. Block dangerous patterns
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, q_upper):
            return False

    # ❌ 4. Must contain parameterized user_id
    if not re.search(r"user_id\s*=\s*:user_id", q, re.IGNORECASE):
        return False

    # ❌ 5. Block hardcoded user_id
    if re.search(r"user_id\s*=\s*['\"]", q, re.IGNORECASE):
        return False
    
    # ❌ 6. Block OR-based bypass on user_id
    if re.search(r"user_id\s*=\s*:user_id\s+OR", q, re.IGNORECASE):
        return False

    if re.search(r"OR\s+user_id\s*=", q, re.IGNORECASE):
        return False

    return True


def chat(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    query: str
):
    prompt = f"""
        Current datetime: {datetime.now()}
        User Query: {query}
    """
    try:
        response = gemini_client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",  # forces JSON output
                temperature=0.2                         # low temp = more deterministic SQL
            )
        )
        data = json.loads(response.text)

        print('Main Model Response --------------------------')
        print(data)

        response_type = data['type']

        if response_type == "SQL":
            response_template = data['template']

            if not validate_sql(data['query']):
                return models.ChatResponseModel(
                    success=False,
                    message="I'm sorry, but I cannot process that request as it violates security protocols.",
                    response={}
                )

            db_response = db.execute(
                text(data['query']),
                {
                    'user_id': user.user_id
                }
            ).mappings().all()

            formatter_prompt = f"""
                database response - {db_response} 
                template - {response_template}
            """

            sql_response = gemini_client.models.generate_content(
                model=FORMATTER_MODEL,
                contents=formatter_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    system_instruction=FORMATTER_SYSTEM_INSTRUCTION,
                    temperature=0.2
                )
            )

            # print('SQL Model Response --------------------------')
            # print(sql_response)

            sql_response_data = json.loads(sql_response.text)

            print("SQL Response -------------------------- ")
            print(sql_response_data['response'])

            return models.ChatResponseModel(
                success=True,
                message=sql_response_data['response'],
                response={}
            )
        
        elif response_type == "Transaction":
            transaction_data = data['data']
            people_id = None
            try:
                if (transaction_data['is_borrowed'] == True):
                    people_id = people_services.get_people_id_from_name_relationship(
                        db=db,
                        user=user,
                        name=transaction_data['people_name'],
                        relationship=None
                    )
                    if people_id is None:
                        return models.ChatResponseModel(
                            success=False,
                            message=data['error_response'],
                            response=transaction_data
                        )
                
                transaction_services.create_transaction(
                    db=db,
                    user=user,
                    master_key=master_key,
                    new_transaction=transaction_models.TransactionCreateModel(
                        amount=transaction_data['amount'],
                        label=transaction_data['label'],
                        type=transaction_data['type'],
                        category=transaction_data['category'],
                        date=transaction_data['date'],
                        is_borrowed=transaction_data['is_borrowed'],
                        people_id=people_id
                    )
                )
                return models.ChatResponseModel(
                    success=True,
                    message=data['success_response'],
                    response=transaction_data
                )
            
            except Exception as e:
                print(e)
                return models.ChatResponseModel(
                    success=False,
                    message=data['error_response'],
                    response=transaction_data
                )
        
        elif response_type == "People":
            people_data = data['data']

            try:
                people_services.create_people(
                    db=db,
                    user=user,
                    master_key=master_key,
                    new_people=people_models.PeopleCreateModel(
                        name=str(people_data['name']).strip().title(),
                        relationship=people_data['relationship'],
                        relationship_other=str(people_data['relationship_other']).strip().title()
                    )
                )
                return models.ChatResponseModel(
                    success=True,
                    message=data['success_response'],
                    response=people_data
                )
            
            except Exception as e:
                print(e)
                return models.ChatResponseModel(
                    success=False,
                    message=data['error_response'],
                    response=people_data
                )
            
        elif response_type == "Borrow-Lend":
            borrow_lend_data = data['data']

            people_id = people_services.get_people_id_from_name_relationship(
                db=db,
                user=user,
                name=borrow_lend_data['person_name'],
                relationship=borrow_lend_data['person_relationship']
            )

            if people_id is None:
                return models.ChatResponseModel(
                    success=False,
                    message=data['error_response'],
                    response=borrow_lend_data
                )
            
            else:
                try:
                    borrow_lend_services.create_borrow_lend(
                        db=db,
                        user=user,
                        master_key=master_key,
                        new_borrow_lend=borrow_lend_models.BorrowLendCreateModel(
                            type=borrow_lend_data['type'],
                            people_id=people_id,
                            amount=borrow_lend_data['amount'],
                            date=borrow_lend_data['date'],
                            label=borrow_lend_data['label']
                        )
                    )
                    return models.ChatResponseModel(
                        success=False,
                        message=data['success_response'],
                        response=borrow_lend_data
                    )
                    
                except Exception as e:
                    print(e)
                    return models.ChatResponseModel(
                        success=False,
                        message=data['error_response'],
                        response=borrow_lend_data
                    )

        elif response_type == "Ledger":
            ledger_data = data['data']

            try:
                ledger_services.create_ledger(
                    db=db,
                    user=user,
                    master_key=master_key,
                    new_ledger=ledger_models.LedgerCreateModel(
                        name=ledger_data['name']
                    )
                )
                return models.ChatResponseModel(
                    success=True,
                    message=data['success_response'],
                    response=ledger_data
                )
            
            except Exception as e:
                print(e)
                return models.ChatResponseModel(
                    success=False,
                    message=data['error_response'],
                    response=ledger_data
                )
        
        elif response_type == "Ledger-Entry":
            entry_data = data['data']
            
            ledger_id = ledger_services.get_ledger_id_from_name(
                db=db,
                user=user,
                name=entry_data['ledger_name']
            )

            if ledger_id is None:
                return models.ChatResponseModel(
                    success=False,
                    message=data['error_response'],
                    response=entry_data
                )
            
            else:
                try:
                    ledger_services.create_ledger_entry(
                        db=db,
                        user=user,
                        master_key=master_key,
                        new_entry=ledger_models.LedgerEntryCreateModel(
                            ledger_id=ledger_id,
                            label=entry_data['label'],
                            type=entry_data['type'],
                            amount=entry_data['amount'],
                            date=entry_data['date']
                        )
                    )

                    return models.ChatResponseModel(
                        success=True,
                        message=data['success_response'],
                        response=entry_data
                    )

                except Exception as e:
                    print(e)
                    return models.ChatResponseModel(
                        success=False,
                        message=data['error_response'],
                        response=entry_data
                    )
        
        else:
            return models.ChatResponseModel(
                success=False,
                message=data['success_response'] if data['success_response'] is not None else data['error_response'],
                response=dict()
            )

    except json.JSONDecodeError:
        print("Model returned invalid JSON:", response.text)
        return models.ChatResponseModel(
            success=False,
            message='Model returned invalid JSON',
            response=map()
        )
    
    except Exception as e:
        print(e)
        raise exceptions.CommonError()
