from typing import Optional
from pydantic import BaseModel, Field
import datetime
from uuid import UUID

from suvyay import enums


class TransactionResponseModel(BaseModel):
    transaction_id: UUID
    label: str
    type: enums.TransactionType
    category: Optional[enums.ExpenseCategory] = None
    amount: float
    date: datetime.datetime
    is_borrowed: bool
    borrow_lend_item_id: Optional[UUID] = None


class TransactionCreateModel(BaseModel):
    label: str = Field(min_length=3)
    type: enums.TransactionType = Field(default=enums.TransactionType.Expense)
    category: Optional[enums.ExpenseCategory] = Field(None)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))
    is_borrowed: bool = Field(default=False)
    people_id: Optional[UUID] = None


class TransactionUpdateModel(BaseModel):
    label: str = Field(min_length=3)
    type: enums.TransactionType
    category: Optional[enums.ExpenseCategory] = Field(None)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))
    is_borrowed: bool = Field(default=False)
    people_id: Optional[UUID] = None
