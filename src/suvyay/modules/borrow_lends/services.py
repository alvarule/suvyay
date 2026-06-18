from sqlalchemy.orm import Session

from suvyay.database.models import *
from suvyay import exceptions
from suvyay.security.encryption import encrypt_with_master_key, decrypt_with_master_key
from suvyay.modules.auth.models import CurrentUserModel
from . import models


def get_all_borrow_lends(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    people_id: UUID
):
    all_borrow_lends_db_response = (
        db.query(BorrowLends)
        .filter(BorrowLends.user_id==user.user_id)
        .filter(BorrowLends.people_id==people_id)
        .all()
    )

    all_borrow_lends = []

    for borrow_lend_item in all_borrow_lends_db_response:
        borrow_lend = models.BorrowLendResponseModel(
            borrow_lend_id=borrow_lend_item.borrow_lend_id,
            type=borrow_lend_item.type,
            label=decrypt_with_master_key(master_key, borrow_lend_item.label, borrow_lend_item.label_nonce),
            amount=borrow_lend_item.amount,
            date=borrow_lend_item.date,
            people_id=borrow_lend_item.people_id
        )

        all_borrow_lends.append(borrow_lend)

    return all_borrow_lends


def get_borrow_lend(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    borrow_lend_id: UUID
):
    borrow_lend_db_response = (
        db.query(BorrowLends)
        .filter(BorrowLends.user_id == user.user_id)
        .filter(BorrowLends.borrow_lend_id == borrow_lend_id)
        .first()
    )

    if borrow_lend_db_response is None:
        raise exceptions.ItemNotFoundError(item='Borrow-Lend')

    return models.BorrowLendResponseModel(
        borrow_lend_id=borrow_lend_db_response.borrow_lend_id,
        type=borrow_lend_db_response.type,
        label=decrypt_with_master_key(master_key, borrow_lend_db_response.label, borrow_lend_db_response.label_nonce),
        amount=borrow_lend_db_response.amount,
        date=borrow_lend_db_response.date,
        people_id=borrow_lend_db_response.people_id
    )


def create_borrow_lend(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    new_borrow_lend: models.BorrowLendCreateModel
):
    if (
        db.query(People)
        .filter(People.user_id == user.user_id)
        .filter(People.people_id == new_borrow_lend.people_id)
        .first() is None
    ):
        raise exceptions.ItemNotFoundError(item='People')

    label_encrypted, label_nonce = encrypt_with_master_key(master_key, new_borrow_lend.label)

    new_borrow_lend_db_request = BorrowLends(
        type=new_borrow_lend.type,
        label=label_encrypted,
        label_nonce=label_nonce,
        amount=new_borrow_lend.amount,
        date=new_borrow_lend.date,
        user_id=user.user_id,
        people_id=new_borrow_lend.people_id
    )

    try:
        db.add(new_borrow_lend_db_request)
        db.commit()
        return new_borrow_lend_db_request.borrow_lend_id
    except:
        db.rollback()
        raise exceptions.CommonError()


def update_borrow_lend(
    db: Session,
    user: CurrentUserModel,
    master_key: bytes,
    updated_borrow_lend: models.BorrowLendUpdateModel,
    borrow_lend_id: UUID
):
    borrow_lend_db_response = (
        db.query(BorrowLends)
        .filter(BorrowLends.user_id == user.user_id)
        .filter(BorrowLends.borrow_lend_id == borrow_lend_id)
        .first()
    )

    if borrow_lend_db_response is None:
        raise exceptions.ItemNotFoundError(item='Borrow/Lend')

    if (
        db.query(People)
        .filter(People.user_id == user.user_id)
        .filter(People.people_id == updated_borrow_lend.people_id)
        .first() is None
    ):
        raise exceptions.ItemNotFoundError(item='People')
    
    label_encrypted, label_nonce = encrypt_with_master_key(master_key, updated_borrow_lend.label)
    
    for key, value in updated_borrow_lend.model_dump().items():
        if key == "label":
            setattr(borrow_lend_db_response, key, label_encrypted)
            setattr(borrow_lend_db_response, "label_nonce", label_nonce)
        else:
            setattr(borrow_lend_db_response, key, value)
        
    try:
        db.commit()
    except:
        db.rollback()
        raise exceptions.CommonError()


def delete_borrow_lend(
    db: Session,
    user: CurrentUserModel,
    borrow_lend_id: UUID
):
    borrow_lend_db_response = (
        db.query(BorrowLends)
        .filter(BorrowLends.user_id == user.user_id)
        .filter(BorrowLends.borrow_lend_id == borrow_lend_id)
        .first()
    )

    if borrow_lend_db_response is None:
        raise exceptions.ItemNotFoundError(item='Borrow/Lend')
    
    try:
        db.delete(borrow_lend_db_response)
        db.commit()
    except:
        db.rollback()
        raise exceptions.CommonError()