from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from suvyay import enums


class PeopleResponseModel(BaseModel):
    people_id: UUID
    name: str
    relationship: enums.RelationshipType
    relationship_other: Optional[str]
    total_lent: float
    total_borrowed: float
    balance: float


class PeopleCreateModel(BaseModel):
    name: str = Field(..., min_length=3, examples=['Robert'])
    relationship: enums.RelationshipType = Field(default=enums.RelationshipType.Friend)
    relationship_other: Optional[str] = Field(default=None, examples=[''])


class PeopleUpdateModel(BaseModel):
    name: str = Field(..., min_length=3, examples=['Daniel'])
    relationship: enums.RelationshipType = Field(default=enums.RelationshipType.Colleague)
    relationship_other: Optional[str] = Field(default=None, examples=[''])