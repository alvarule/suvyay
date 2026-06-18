import datetime

from pydantic import BaseModel, Field
from uuid import UUID

from suvyay import enums


class BorrowLendResponseModel(BaseModel):
    borrow_lend_id: UUID
    type: enums.BorrowLendType
    label: str
    amount: float
    date: datetime.datetime
    people_id: UUID


class BorrowLendCreateModel(BaseModel):
    type: enums.BorrowLendType = Field(default=enums.BorrowLendType.Borrow)
    label: str = Field(min_length=3)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))
    people_id: UUID = Field(
        description="Unique ID", 
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )


class BorrowLendUpdateModel(BaseModel):
    type: enums.BorrowLendType = Field(default=enums.BorrowLendType.Borrow)
    label: str = Field(min_length=3)
    amount: float = Field(gt=0)
    date: datetime.datetime = Field(default=datetime.datetime.now(datetime.timezone.utc))
    people_id: UUID = Field(
        description="Unique ID", 
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )