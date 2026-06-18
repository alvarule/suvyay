from uuid import UUID

from fastapi import APIRouter, status, Path

from suvyay.database.core import db_dependency
from suvyay.modules.auth.services import user_dependency, master_key_dependency
from . import services, models


router = APIRouter(
    tags=['ledgers'],
    prefix='/ledgers'
)


@router.get('/all-ledgers', status_code=status.HTTP_200_OK)
async def get_all_ledgers(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency
):
    return services.get_all_ledgers(
        db=db,
        user=user,
        master_key=master_key
    )


@router.get('/ledger/{ledger_id}', status_code=status.HTTP_200_OK)
async def get_ledger_details(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    ledger_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.get_ledger_details(
        db=db,
        user=user,
        master_key=master_key,
        ledger_id=ledger_id
    )


@router.post('/create-ledger', status_code=status.HTTP_201_CREATED)
async def create_ledger(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    new_ledger: models.LedgerCreateModel
):
    return services.create_ledger(
        db=db,
        user=user,
        master_key=master_key,
        new_ledger=new_ledger
    )


@router.put('/update-ledger/{ledger_id}', status_code=status.HTTP_204_NO_CONTENT)
async def update_ledger(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    updated_ledger: models.LedgerUpdateModel,
    ledger_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.update_ledger(
        db=db,
        user=user,
        master_key=master_key,
        updated_ledger=updated_ledger,
        ledger_id=ledger_id
    )


@router.delete('/delete-ledger/{ledger_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_ledger(
    db: db_dependency,
    user: user_dependency,
    ledger_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.delete_ledger(
        db=db,
        user=user,
        ledger_id=ledger_id,
    )


@router.get('/all-entries/{ledger_id}', status_code=status.HTTP_200_OK)
async def get_all_ledger_entries(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    ledger_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.get_all_ledger_entries(
        db=db,
        user=user,
        master_key=master_key,
        ledger_id=ledger_id
    )


@router.get('/entry/{entry_id}', status_code=status.HTTP_200_OK)
async def get_ledger_entry_details(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    entry_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.get_ledger_entry_details(
        db=db,
        user=user,
        master_key=master_key,
        entry_id=entry_id
    )


@router.post('/create-entry', status_code=status.HTTP_201_CREATED)
async def create_ledger_entry(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    new_entry: models.LedgerEntryCreateModel,
):
    return services.create_ledger_entry(
        db=db,
        user=user,
        master_key=master_key,
        new_entry=new_entry,
    )


@router.put('/update-entry/{entry_id}', status_code=status.HTTP_204_NO_CONTENT)
async def update_ledger_entry(
    db: db_dependency,
    user: user_dependency,
    master_key: master_key_dependency,
    updated_entry: models.LedgerEntryUpdateModel,
    entry_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.update_ledger_entry(
        db=db,
        user=user,
        master_key=master_key,
        updated_entry=updated_entry,
        entry_id=entry_id
    )


@router.delete('/delete-entry/{entry_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_ledger_entry(
    db: db_dependency,
    user: user_dependency,
    entry_id: UUID = Path(
        ...,
        description='Unique ID',
        examples=['ad23339a-c9f8-4be3-92ea-c78535491538']
    )
):
    return services.delete_ledger_entry(
        db=db,
        user=user,
        entry_id=entry_id
    )