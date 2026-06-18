from sqlalchemy import Column, UUID, LargeBinary, Text, ForeignKey, DateTime, Boolean, Enum, Numeric, CheckConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from suvyay.database.core import BaseModel
from suvyay import enums


class Auth(BaseModel):
    """
    Authentication table storing user credentials and encryption metadata.
    This table is the root identity record for a user.

    Columns:
        user_id (UUID, PK):
            Unique identifier for the user.

        email (Text, UNIQUE, NOT NULL):
            User's email address used for login.

        hashed_password (Text, NOT NULL):
            Securely hashed user password.

        encrypted_master_key (LargeBinary, NOT NULL):
            Encrypted master key used for client-side or field-level encryption.

        master_key_nonce (LargeBinary, NOT NULL):
            Nonce/IV used for encrypting the master key.
    """
    
    __tablename__ = 'auth'

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    email = Column(Text, unique=True, nullable=False)
    hashed_password = Column(Text, nullable=False)
    encrypted_master_key = Column(LargeBinary, nullable=False)
    master_key_nonce = Column(LargeBinary, nullable=False)

    profiles = relationship('Profiles', back_populates='auth', cascade='all, delete-orphan')
    refresh_tokens = relationship('RefreshTokens', back_populates='auth')


class RefreshTokens(BaseModel):
    """
    Stores refresh tokens for authentication lifecycle management.

    Used for:
        - Session persistence
        - Token revocation tracking
        - Security auditing

    Columns:
        token_id (UUID, PK):
            Unique identifier for the refresh token.

        token (Text, UNIQUE, INDEXED, NOT NULL):
            The refresh token string.

        expires_at (DateTime, NOT NULL):
            Expiration timestamp of the token.

        revoked (Boolean, NOT NULL, default=False):
            Indicates whether the token has been invalidated.

        user_id (UUID, FK -> auth.user_id):
            Associated user. Delete if user is deleted.
    """
    
    __tablename__ = 'refresh_tokens'

    token_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    token = Column(Text, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey("auth.user_id", ondelete="CASCADE"))

    auth = relationship('Auth', back_populates='refresh_tokens')


class Profiles(BaseModel):
    """
    Stores user profile information.
    This acts as the main ownership entity for all financial data.

    Columns:
        user_id (UUID, PK, FK -> auth.user_id):
            Unique identifier linking to Auth table.

        name (LargeBinary, NOT NULL):
            Encrypted user name.

        name_nonce (LargeBinary, NOT NULL):
            Nonce used for encrypting the name.
    """
    
    __tablename__ = 'profiles'

    name = Column(LargeBinary, nullable=False)
    name_nonce = Column(LargeBinary, nullable=False)
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("auth.user_id", ondelete="CASCADE"),nullable=False, index=True, primary_key=True)

    auth = relationship('Auth', back_populates='profiles')

    transactions = relationship('Transactions', back_populates='profile', cascade='all, delete-orphan')
    people = relationship('People', back_populates='profile', cascade='all, delete-orphan')
    borrow_lends = relationship('BorrowLends', back_populates='profile', cascade='all, delete-orphan')
    ledgers = relationship('Ledgers', back_populates='profile', cascade='all, delete-orphan')
    ledger_entries = relationship('LedgerEntries', back_populates='profile', cascade='all, delete-orphan')


class Transactions(BaseModel):
    """
    Stores all financial transactions for a user.

    Columns:
        transaction_id (UUID, PK):
            Unique identifier for the transaction.

        label (LargeBinary, NOT NULL):
            Encrypted transaction label/description.

        label_nonce (LargeBinary, NOT NULL):
            Nonce used for label encryption.

        type (Enum, NOT NULL):
            Type of transaction (Income, Expense).

        category (Enum, NULLABLE):
            Expense category classification (Food, Essentials, Wants, Others).

        amount (Numeric(10,2), NOT NULL, CHECK > 0):
            Transaction amount (must be positive).

        date (DateTime, NOT NULL):
            Timestamp of the transaction.

        user_id (UUID, FK -> profiles.user_id):
            Owner of the transaction.

        is_borrowed (Boolean, default=False):
            Indicates if transaction is tied to borrow/lend.

        borrow_lend_item_id (UUID, FK -> borrow_lends.borrow_lend_id):
            Optional reference to borrow/lend entry.
    """
    
    
    __tablename__ = 'transactions'

    transaction_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4)
    label = Column(LargeBinary, nullable=False)
    label_nonce = Column(LargeBinary, nullable=False)
    type = Column(Enum(enums.TransactionType), nullable=False)
    category = Column(Enum(enums.ExpenseCategory))
    amount = Column(Numeric(10, 2), CheckConstraint('amount > 0', name='amount_check'), nullable=False)
    date = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    is_borrowed = Column(Boolean, default=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey('profiles.user_id', ondelete='CASCADE'), nullable=False, index=True)
    borrow_lend_item_id = Column(UUID(as_uuid=True), ForeignKey('borrow_lends.borrow_lend_id', ondelete='CASCADE'), nullable=True)

    profile = relationship('Profiles', back_populates='transactions')
    borrow_lend = relationship('BorrowLends', back_populates='transaction')


class People(BaseModel):
    """
    Stores contacts associated with a user.
    Used primarily for borrow/lend tracking.

    Columns:
        people_id (UUID, PK):
            Unique identifier for the person.

        name (LargeBinary, NOT NULL):
            Encrypted name of the person.

        name_nonce (LargeBinary, NOT NULL):
            Nonce used for encryption.
        
        name_index (LargeBinary, NOT NULL):
            Blind index used for searching

        relationship_type (Enum, NOT NULL):
            Predefined relationship category (Friend, Family, Relative, Colleague, Other).

        relationship_other (Text, NULLABLE):
            Custom relationship description if 'Other'.

        user_id (UUID, FK -> profiles.user_id):
            Owner of this contact.
    """
    
    __tablename__ = 'people'

    people_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4)
    name = Column(LargeBinary, nullable=False)
    name_nonce = Column(LargeBinary, nullable=False)
    name_index = Column(LargeBinary, nullable=False)
    relationship_type = Column(Enum(enums.RelationshipType), nullable=False)
    relationship_other = Column(Text)

    user_id = Column(UUID(as_uuid=True), ForeignKey('profiles.user_id', ondelete='CASCADE'), nullable=False, index=True)

    profile = relationship('Profiles', back_populates='people')
    borrow_lends = relationship('BorrowLends', back_populates='people', cascade='all, delete-orphan')


class BorrowLends(BaseModel):
    """
    Tracks money borrowed or lent by the user.

    Columns:
        borrow_lend_id (UUID, PK):
            Unique identifier.

        type (Enum, NOT NULL):
            Borrow or Lend.

        label (LargeBinary, NOT NULL):
            Encrypted description.

        label_nonce (LargeBinary, NOT NULL):
            Nonce for encryption.

        amount (Numeric(10,2), NOT NULL, CHECK > 0):
            Amount involved.

        date (DateTime, NOT NULL):
            Transaction date.

        user_id (UUID, FK -> profiles.user_id):
            Owner of the record.

        people_id (UUID, FK -> people.people_id):
            Associated person.
    """
    
    __tablename__ = 'borrow_lends'

    borrow_lend_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4)
    type = Column(Enum(enums.BorrowLendType), nullable=False)
    label = Column(LargeBinary, nullable=False)
    label_nonce = Column(LargeBinary, nullable=False)
    amount = Column(Numeric(10, 2), CheckConstraint('amount > 0', name='amount_check'), nullable=False)
    date = Column(DateTime(timezone=True), default=func.now(), nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey('profiles.user_id', ondelete='CASCADE'), nullable=False, index=True)
    people_id = Column(UUID(as_uuid=True), ForeignKey('people.people_id', ondelete='CASCADE'), nullable=False, index=True)

    profile = relationship('Profiles', back_populates='borrow_lends')
    people = relationship('People', back_populates='borrow_lends')
    transaction = relationship('Transactions', back_populates='borrow_lend', cascade='all, delete-orphan')


class Ledgers(BaseModel):
    """
    Represents user-defined ledgers (accounts or books).

    Columns:
        ledger_id (UUID, PK):
            Unique identifier.

        name (LargeBinary, NOT NULL):
            Encrypted ledger name.
        
        name_nonce (LargeBinary, NOT NULL):
            Nonce for encryption.

        name_index (LargeBinary, NOT NULL):
            Blind index used for searching
            
        user_id (UUID, FK -> profiles.user_id):
            Owner of the ledger.
    """
    
    __tablename__ = 'ledgers'

    ledger_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    name = Column(LargeBinary, nullable=False)
    name_nonce = Column(LargeBinary, nullable=False)
    name_index = Column(LargeBinary, nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey('profiles.user_id', ondelete='CASCADE'), nullable=False, index=True)

    profile = relationship('Profiles', back_populates='ledgers')
    ledger_entries = relationship('LedgerEntries', back_populates='ledger', cascade='all, delete-orphan')


class LedgerEntries(BaseModel):
    """
    Stores individual entries within a ledger.

    Columns:
        entry_id (UUID, PK):
            Unique identifier.

        label (LargeBinary, NOT NULL):
            Encrypted entry description.

        label_nonce (LargeBinary, NOT NULL):
            Nonce for encryption.

        type (Enum, NOT NULL):
            Entry type (Credit, Debit).

        amount (Numeric(10,2), NOT NULL, CHECK > 0):
            Entry amount.

        date (DateTime, NOT NULL):
            Entry timestamp.

        user_id (UUID, FK -> profiles.user_id):
            Owner of the entry.

        ledger_id (UUID, FK -> ledgers.ledger_id):
            Associated ledger.
    """
    
    __tablename__ = 'ledger_entries'

    entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    label = Column(LargeBinary, nullable=False)
    label_nonce = Column(LargeBinary, nullable=False)
    type = Column(Enum(enums.LedgerEntryType), nullable=False)
    amount = Column(Numeric(10, 2), CheckConstraint('amount > 0', name='amount_check'), nullable=False)
    date = Column(DateTime(timezone=True), default=func.now(), nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey('profiles.user_id', ondelete='CASCADE'), index=True)
    ledger_id = Column(UUID(as_uuid=True), ForeignKey('ledgers.ledger_id', ondelete='CASCADE'), index=True)

    profile = relationship('Profiles', back_populates='ledger_entries')
    ledger = relationship('Ledgers', back_populates='ledger_entries')

