from uuid import UUID

from fastapi import APIRouter, status, Path

from suvyay.database.core import db_dependency
from suvyay.modules.auth.services import user_dependency, master_key_dependency
from . import services, models


router = APIRouter(
    tags=['people'],
    prefix='/people'
)


@router.get("/all", status_code=status.HTTP_200_OK)
async def get_all_people(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency
):
    return services.get_all_people(
        db=db, 
        user=user, 
        master_key=master_key
    )


@router.get("/{people_id}", status_code=status.HTTP_200_OK)
async def get_people(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    people_id: UUID = Path(
        ..., 
        description='Unique ID', 
        examples=['3fa85f64-5717-4562-b3fc-2c963f66afa6']
    )
):
    return services.get_people(
        db=db, 
        user=user, 
        master_key=master_key, 
        people_id=people_id
    )


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_people(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    new_people: models.PeopleCreateModel
):
    return services.create_people(
        db=db, 
        user=user, 
        master_key=master_key, 
        new_people=new_people
    )


@router.put("/update/{people_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_people(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    updated_people: models.PeopleUpdateModel,
    people_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['3fa85f64-5717-4562-b3fc-2c963f66afa6']
    )
):
    return services.update_people(
        db=db, 
        user=user, 
        master_key=master_key, 
        updated_people=updated_people, 
        people_id=people_id
    )


@router.delete("/delete/{people_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_people(
    db: db_dependency,
    user: user_dependency,
    people_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=["ad23339a-c9f8-4be3-92ea-c78535491538"]
    )
):
    return services.delete_people(
        db=db, 
        user=user, 
        people_id=people_id
    )

