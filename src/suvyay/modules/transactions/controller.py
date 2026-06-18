from uuid import UUID

from fastapi import APIRouter, status, Query, Path

from suvyay.modules.auth.services import user_dependency, master_key_dependency
from suvyay.database.core import db_dependency
from suvyay.modules.transactions import services, models

router = APIRouter(
    tags=['transactions'],
    prefix='/transaction'
)


@router.get("/all", status_code=status.HTTP_200_OK)
async def get_all_transactions(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency
):
    return services.get_all_transactions(
        db=db, 
        user=user, 
        master_key=master_key
    )


@router.get("/{transaction_id}", status_code=status.HTTP_200_OK)
async def get_transaction(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    transaction_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]
    )
):
    return services.get_transaction(
        db=db, 
        user=user, 
        master_key=master_key, 
        transaction_id=transaction_id
    )


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_transaction(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    new_transaction: models.TransactionCreateModel
):
    return services.create_transaction(
        db=db, 
        user=user, 
        master_key=master_key, 
        new_transaction=new_transaction
    )


@router.put("/update/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_transaction(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    updated_transaction: models.TransactionUpdateModel, 
    transaction_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]
    )
):
    return services.update_transaction(
        db=db, user=user, 
        master_key=master_key, 
        updated_transaction=updated_transaction, 
        transaction_id=transaction_id
    )


@router.delete("/delete/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    db: db_dependency, 
    user: user_dependency, 
    transaction_id: UUID = Path(
        ...,
        description="Unique ID", 
        examples= ["3fa85f64-5717-4562-b3fc-2c963f66afa6"]
    )
):
    return services.delete_transaction(
        db=db, 
        user=user, 
        transaction_id=transaction_id
    )