from uuid import UUID

from fastapi import APIRouter, status, Query, Path

from suvyay.database.core import db_dependency
from suvyay.modules.auth.services import user_dependency, master_key_dependency
from . import services, models

router = APIRouter(
    tags=['borrow lends'],
    prefix='/borrow-lends'
)


@router.get("/all", status_code=status.HTTP_200_OK)
async def get_all_borrow_lends(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    people_id: UUID = Query(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]    
    )
):
    return services.get_all_borrow_lends(
        db=db, 
        user=user, 
        master_key=master_key, 
        people_id=people_id
    )


@router.get("/{borrow_lend_id}", status_code=status.HTTP_200_OK)
async def get_borrow_lend(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    borrow_lend_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]  
    )
):
    return services.get_borrow_lend(
        db=db,
        user=user,
        master_key=master_key,
        borrow_lend_id=borrow_lend_id
    )


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_borrow_lend(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    new_borrow_lend: models.BorrowLendCreateModel
):
    return services.create_borrow_lend(
        db=db,
        user=user,
        master_key=master_key,
        new_borrow_lend=new_borrow_lend
    )


@router.put("/update/{borrow_lend_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_borrow_lend(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    updated_borrow_lend: models.BorrowLendUpdateModel,
    borrow_lend_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]  
    )
):
    return services.update_borrow_lend(
        db=db,
        user=user,
        master_key=master_key,
        updated_borrow_lend=updated_borrow_lend,
        borrow_lend_id=borrow_lend_id
    )


@router.delete("/delete/{borrow_lend_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_borrow_lend(
    db: db_dependency,
    user: user_dependency,
    borrow_lend_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]  
    )
):
    return services.delete_borrow_lend(
        db=db,
        user=user,
        borrow_lend_id=borrow_lend_id
    )