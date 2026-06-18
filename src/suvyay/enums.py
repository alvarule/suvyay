from enum import Enum


class TransactionType(Enum):
    Income = "Income"
    Expense = "Expense"


class ExpenseCategory(Enum):
    Food = "Food"
    Essentials = "Essentials"
    Wants = "Wants"
    Others = "Others"
    

class BorrowLendType(Enum):
    Borrow = "Borrow"
    Lend = "Lend"


class RelationshipType(Enum):
    Friend = "Friend"
    Family = "Family"
    Relative = "Relative"
    Colleague = "Colleague"
    Other = "Other"


class LedgerEntryType(Enum):
    Credit = "Credit"
    Debit = "Debit"
