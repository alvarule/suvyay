from sqlalchemy.orm import Session
from sqlalchemy import func, case

from suvyay.database.models import *
from suvyay.modules.auth.models import CurrentUserModel
from suvyay.security.encryption import encrypt_with_master_key, decrypt_with_master_key
from suvyay.security.hashing import get_blind_index
from suvyay import exceptions
from . import models


def get_ledger_id_from_name(
    db: Session,
    user: CurrentUserModel,
    name: str
):
    try:
        name_index = get_blind_index(name)

        ledger_db_response = (
            db.query(Ledgers)
            .filter(Ledgers.user_id == user.user_id)
            .filter(Ledgers.name_index == name_index)
            .first()
        )

        if ledger_db_response is None:
            return None
        
        else:
            return ledger_db_response.ledger_id

    except Exception as e:
        print(e)
        return None


def get_all_ledgers(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes
):
    ledger_db_response = (
        db.query(
            Ledgers,
            func.coalesce(
                func.sum(
                    case(
                        (LedgerEntries.type == enums.LedgerEntryType.Credit, LedgerEntries.amount), 
                        else_=0
                    )
                ),
                0
            ).label('total_in'),
            func.coalesce(
                func.sum(
                    case(
                        (LedgerEntries.type == enums.LedgerEntryType.Debit, LedgerEntries.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_out'),
            func.coalesce(
                (
                    func.sum(
                        case(
                            (LedgerEntries.type == enums.LedgerEntryType.Credit, LedgerEntries.amount), 
                            else_=0
                        )
                    ) -
                    func.sum(
                        case(
                            (LedgerEntries.type == enums.LedgerEntryType.Debit, LedgerEntries.amount), 
                            else_=0
                        )
                    )
                ),
                0
            ).label('balance')
        )
        .outerjoin(Ledgers.ledger_entries)
        .filter(Ledgers.user_id == user.user_id)
        .group_by(Ledgers.ledger_id)
        .all()
    )

    all_ledgers = []
    
    for ledger_item, total_in, total_out, balance in ledger_db_response:
        ledger = models.LedgerResponseModel(
            ledger_id=ledger_item.ledger_id,
            name=decrypt_with_master_key(master_key, ledger_item.name, ledger_item.name_nonce),
            balance=balance,
            total_in=total_in,
            total_out=total_out
        )

        all_ledgers.append(ledger)

    return all_ledgers


def get_ledger_details(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    ledger_id: UUID
):
    ledger_db_response = (
        db.query(
            Ledgers,
            func.coalesce(
                func.sum(
                    case(
                        (LedgerEntries.type == enums.LedgerEntryType.Credit, LedgerEntries.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_in'),
            func.coalesce(
                func.sum(
                    case(
                        (LedgerEntries.type == enums.LedgerEntryType.Debit, LedgerEntries.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_out'),
            func.coalesce(
                (
                    func.sum(
                        case(
                            (LedgerEntries.type == enums.LedgerEntryType.Credit, LedgerEntries.amount),
                            else_=0
                        )
                    ) - 
                    func.sum(
                        case(
                            (LedgerEntries.type == enums.LedgerEntryType.Debit, LedgerEntries.amount),
                            else_=0
                        )
                    )
                ),
                0
            ).label('balance')
        )
        .outerjoin(Ledgers.ledger_entries)
        .filter(Ledgers.user_id == user.user_id)
        .filter(Ledgers.ledger_id == ledger_id)
        .group_by(Ledgers.ledger_id)
        .first()
    )

    if ledger_db_response is None:
        raise exceptions.ItemNotFoundError(item='Ledger')

    return models.LedgerResponseModel(
        ledger_id=ledger_db_response.Ledgers.ledger_id,
        name=decrypt_with_master_key(master_key, ledger_db_response.Ledgers.name, ledger_db_response.Ledgers.name_nonce),
        balance=ledger_db_response.balance,
        total_in=ledger_db_response.total_in,
        total_out=ledger_db_response.total_out
    )


def create_ledger(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    new_ledger: models.LedgerCreateModel
):
    name_encrypted, name_nonce = encrypt_with_master_key(master_key, new_ledger.name)
    name_index = get_blind_index(new_ledger.name)
    
    ledger_db_request = Ledgers(
        name = name_encrypted,
        name_nonce = name_nonce,
        name_index = name_index,
        user_id = user.user_id
    )

    try:
        db.add(ledger_db_request)
        db.commit()
    
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def update_ledger(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    updated_ledger: models.LedgerUpdateModel,
    ledger_id: UUID
):
    ledger_db_response = (
        db.query(Ledgers)
        .filter(Ledgers.user_id == user.user_id)
        .filter(Ledgers.ledger_id == ledger_id)
        .first()
    )

    if ledger_db_response is None:
        raise exceptions.ItemNotFoundError(item='Ledger')

    for key, value in updated_ledger.model_dump().items():
        if key == 'name':
            name_encrypted, name_nonce = encrypt_with_master_key(master_key, updated_ledger.name)
            name_index = get_blind_index(updated_ledger.name)
            setattr(ledger_db_response, key, name_encrypted)
            setattr(ledger_db_response, 'name_nonce', name_nonce)
            setattr(ledger_db_response, 'name_index', name_index)
        else:
            setattr(ledger_db_response, key, value)

    try:
        db.commit()
    
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def delete_ledger(
    db: Session,
    user: CurrentUserModel,
    ledger_id: UUID
):
    ledger_db_response = (
        db.query(Ledgers)
        .filter(Ledgers.user_id == user.user_id)
        .filter(Ledgers.ledger_id == ledger_id)
        .first()
    )

    if ledger_db_response is None:
        raise exceptions.ItemNotFoundError(item='Ledger')
    
    try:
        (
            db.query(LedgerEntries)
            .filter(LedgerEntries.user_id == user.user_id)
            .filter(LedgerEntries.ledger_id == ledger_id)
            .delete()
        )

        db.delete(ledger_db_response)
        db.commit()
    
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def get_all_ledger_entries(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    ledger_id: UUID
):
    all_entries_db_response = (
        db.query(LedgerEntries)
        .filter(LedgerEntries.user_id == user.user_id)
        .filter(LedgerEntries.ledger_id == ledger_id)
        .all()
    )

    all_entries = []

    for entry_item in all_entries_db_response:
        entry = models.LedgerEntryResponseModel(
            entry_id=entry_item.entry_id,
            label=decrypt_with_master_key(master_key, entry_item.label, entry_item.label_nonce),
            type=entry_item.type,
            amount=entry_item.amount,
            date=entry_item.date,
            ledger_id=entry_item.ledger_id
        )
        all_entries.append(entry)

    return all_entries


def get_ledger_entry_details(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    entry_id: UUID
):
    entry_db_response = (
        db.query(LedgerEntries)
        .filter(LedgerEntries.user_id == user.user_id)
        .filter(LedgerEntries.entry_id == entry_id)
        .first()
    )

    if entry_db_response is None:
        raise exceptions.ItemNotFoundError(item='Entry')

    return models.LedgerEntryResponseModel(
        entry_id=entry_db_response.entry_id,
        label=decrypt_with_master_key(master_key, entry_db_response.label, entry_db_response.label_nonce),
        type=entry_db_response.type,
        amount=entry_db_response.amount,
        date=entry_db_response.date,
        ledger_id=entry_db_response.ledger_id
    )


def create_ledger_entry(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    new_entry: models.LedgerEntryCreateModel,
):
    if (
        db.query(Ledgers)
        .filter(Ledgers.user_id == user.user_id)
        .filter(Ledgers.ledger_id == new_entry.ledger_id)
        .first()
    ) is None:
        raise exceptions.ItemNotFoundError(item='Ledger')

    label_encrypted, label_nonce = encrypt_with_master_key(master_key, new_entry.label)

    new_entry_db_request = LedgerEntries(
        label = label_encrypted,
        label_nonce = label_nonce,
        type=new_entry.type,
        amount=new_entry.amount,
        date=new_entry.date,
        user_id=user.user_id,
        ledger_id=new_entry.ledger_id
    )

    try:
        db.add(new_entry_db_request)
        db.commit()
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def update_ledger_entry(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    updated_entry: models.LedgerEntryUpdateModel,
    entry_id: UUID
):
    entry_db_response = (
        db.query(LedgerEntries)
        .filter(LedgerEntries.user_id == user.user_id)
        .filter(LedgerEntries.entry_id == entry_id)
        .first()
    )

    if entry_db_response is None:
        raise exceptions.ItemNotFoundError(item='Entry')
    
    for key, value in updated_entry.model_dump().items():
        if key == 'label':
            label_encrypted, label_nonce = encrypt_with_master_key(master_key, updated_entry.label)
            setattr(entry_db_response, key, label_encrypted)
            setattr(entry_db_response, 'label_nonce', label_nonce)
        else:
            setattr(entry_db_response, key, value)
    
    try:
        db.commit()

    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def delete_ledger_entry(
    db: Session,
    user: CurrentUserModel,
    entry_id: UUID
):
    entry_db_response = (
        db.query(LedgerEntries)
        .filter(LedgerEntries.user_id == user.user_id)
        .filter(LedgerEntries.entry_id == entry_id)
        .first()
    )

    if entry_db_response is None:
        raise exceptions.ItemNotFoundError(item='Entry')
    
    try:
        db.delete(entry_db_response)
        db.commit()
    
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()