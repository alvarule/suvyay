from uuid import UUID
import datetime

from pydantic import BaseModel, Field

from suvyay import enums


class LedgerResponseModel(BaseModel):
    ledger_id: UUID
    name: str
    total_in: float
    total_out: float
    balance: float


class LedgerCreateModel(BaseModel):
    name: str = Field(
        ...,
        min_length=3,
        description='Ledger Name',
        examples=['Trip to Manali']
    )


class LedgerUpdateModel(BaseModel):
    name: str = Field(
        min_length=3,
        description='Ledger Name',
        examples=['Trip to Manali']
    )


class LedgerEntryResponseModel(BaseModel):
    entry_id: UUID
    label: str
    type: enums.LedgerEntryType
    amount: float
    date: datetime.datetime
    ledger_id: UUID


class LedgerEntryCreateModel(BaseModel):
    label: str = Field(min_length=3)
    type: enums.LedgerEntryType = Field(default=enums.LedgerEntryType.Debit)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))
    ledger_id: UUID = Field(
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )


class LedgerEntryUpdateModel(BaseModel):
    label: str = Field(min_length=3)
    type: enums.LedgerEntryType = Field(default=enums.LedgerEntryType.Debit)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))


