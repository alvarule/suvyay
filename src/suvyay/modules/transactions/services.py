from sqlalchemy.orm import Session

from suvyay.security.encryption import encrypt_with_master_key, decrypt_with_master_key

from suvyay import exceptions
from suvyay import enums
from suvyay.database.models import *
from suvyay.modules.auth.models import CurrentUserModel
from suvyay.modules.transactions import models


def get_all_transactions(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes
):
    # Fetch all transactions of current user from DB
    all_transactions_db_response_models = (
        db.query(Transactions)
        .filter(Transactions.user_id == user.user_id)
        .all()
    )

    # Convert DB rows into list of custom model
    all_transactions = []
    for transaction_item in all_transactions_db_response_models:
        transaction = models.TransactionResponseModel(
            transaction_id=transaction_item.transaction_id,
            label=decrypt_with_master_key(master_key, transaction_item.label, transaction_item.label_nonce),
            type=transaction_item.type,
            category=transaction_item.category,
            amount=transaction_item.amount,
            date=transaction_item.date,
            is_borrowed=transaction_item.is_borrowed,
            borrow_lend_item_id=transaction_item.borrow_lend_item_id
        )
        all_transactions.append(transaction)
    return all_transactions


def get_transaction(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    transaction_id: UUID
):
    # Fetch transaction from DB
    transaction_db_response_model = (
        db.query(Transactions)
        .filter(Transactions.user_id==user.user_id)
        .filter(Transactions.transaction_id==transaction_id)
        .first()
    )

    # Check if transaction exists
    if transaction_db_response_model is None:
        raise exceptions.ItemNotFoundError(item='Transaction')
    
    # Return fetched transaction in custom model
    return models.TransactionResponseModel(
        transaction_id=transaction_id,
        label=decrypt_with_master_key(master_key, transaction_db_response_model.label, transaction_db_response_model.label_nonce),
        type=transaction_db_response_model.type,
        category=transaction_db_response_model.category,
        amount=transaction_db_response_model.amount,
        date=transaction_db_response_model.date,
        is_borrowed=transaction_db_response_model.is_borrowed,
        borrow_lend_item_id=transaction_db_response_model.borrow_lend_item_id
    )


def create_transaction(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    new_transaction: models.TransactionCreateModel
):
    # Check if new transaction is to be synced with Borrow Lend and given people_id is valid
    if new_transaction.is_borrowed and new_transaction.people_id is not None:
        if (
            db.query(People)
            .filter(People.user_id == user.user_id)
            .filter(People.people_id == new_transaction.people_id)
            .first() is None
        ):
            raise exceptions.ItemNotFoundError(item='People')

    try:
        # Encrypt label
        label_encrypted, label_nonce = encrypt_with_master_key(master_key, new_transaction.label.title())
        
        # If new transaction is to be synced with Borrow Lend, first create borrow lend entry in DB
        if new_transaction.is_borrowed:
            new_borrow_lend = BorrowLends(
                type =enums.BorrowLendType.Borrow,
                label = label_encrypted,
                label_nonce = label_nonce,
                amount = new_transaction.amount,
                date = new_transaction.date,
                people_id = new_transaction.people_id,
                user_id = user.user_id
            )
            db.add(new_borrow_lend)
            db.flush()

        # Create transaction entry in DB
        new_trans = Transactions(
            label = label_encrypted,
            label_nonce = label_nonce,
            type = new_transaction.type,
            category = new_transaction.category,
            amount = new_transaction.amount,
            date=new_transaction.date,
            is_borrowed = new_transaction.is_borrowed,
            borrow_lend_item_id = new_borrow_lend.borrow_lend_id if new_transaction.is_borrowed else None,
            user_id=user.user_id
        )

        db.add(new_trans)

        db.commit()
    except:
        db.rollback()
        raise exceptions.CommonError()


def update_transaction(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    updated_transaction: models.TransactionUpdateModel, 
    transaction_id: UUID
):
    # Fetch transaction from DB
    transaction_db_response_model = (
        db.query(Transactions)
        .filter(Transactions.user_id==user.user_id)
        .filter(Transactions.transaction_id==transaction_id)
        .first()
    )

    # Check if transaction exists
    if transaction_db_response_model is None:
        raise exceptions.ItemNotFoundError(item='Transaction')

    if updated_transaction.is_borrowed and updated_transaction.people_id is not None:
        if (
            db.query(People)
            .filter(People.user_id == user.user_id)
            .filter(People.people_id == updated_transaction.people_id)
            .first() is None
        ):
            raise exceptions.ItemNotFoundError(item='People')
        
    try:
        # Encrypt label
        label_encrypted, label_nonce = encrypt_with_master_key(master_key, updated_transaction.label)
        
        # Handle Borrw Lend sync logic
        old_state = transaction_db_response_model.is_borrowed
        new_state = updated_transaction.is_borrowed

        # Case 1: False -> True (new borrow lend)
        if not old_state and new_state:
            new_borrow_lend = BorrowLends(
                type=enums.BorrowLendType.Borrow,
                label=label_encrypted,
                label_nonce=label_nonce,
                amount=updated_transaction.amount,
                date=updated_transaction.date,
                people_id=updated_transaction.people_id,
                user_id=user.user_id
            )
            db.add(new_borrow_lend)
            db.flush()

            transaction_db_response_model.borrow_lend_item_id = new_borrow_lend.borrow_lend_id

        # Case 2: True -> True (update borrow lend)
        if old_state and new_state:
            borrow_lend_db_response_model = (
                db.query(BorrowLends)
                .filter(BorrowLends.borrow_lend_id==transaction_db_response_model.borrow_lend_item_id)
                .first()
            )

            if borrow_lend_db_response_model is not None:
                borrow_lend_db_response_model.label = label_encrypted
                borrow_lend_db_response_model.label_nonce = label_nonce
                borrow_lend_db_response_model.amount = updated_transaction.amount
                borrow_lend_db_response_model.date = updated_transaction.date
                borrow_lend_db_response_model.people_id = updated_transaction.people_id
            
        
        # Case 3: True -> False (delete borrow lend)
        if old_state and not new_state:
            if transaction_db_response_model.borrow_lend_item_id is not None:
                (
                    db.query(BorrowLends)
                    .filter(BorrowLends.borrow_lend_id==transaction_db_response_model.borrow_lend_item_id)
                    .delete()
                )
                
                transaction_db_response_model.borrow_lend_item_id = None

        # Update Fields 
        for key, value in updated_transaction.model_dump().items():
            if key == "label":
                label_encrypted, label_nonce = encrypt_with_master_key(master_key, value)
                setattr(transaction_db_response_model, key, label_encrypted)
                setattr(transaction_db_response_model, "label_nonce", label_nonce)
            elif key == "borrow_lend_item_id":
                continue
            else:
                setattr(transaction_db_response_model, key, value)

        db.commit()
    except:
        db.rollback()
        raise exceptions.CommonError()
    

def delete_transaction(
    db: Session, 
    user: CurrentUserModel, 
    transaction_id: UUID
):
    # Fetch transaction from DB
    transaction_db_response_model = (
        db.query(Transactions)
        .filter(Transactions.user_id==user.user_id)
        .filter(Transactions.transaction_id==transaction_id)
        .first()
    )
    
    # Check if transaction exists
    if transaction_db_response_model is None:
        raise exceptions.ItemNotFoundError(item='Transaction')
    
    # Delete transaction securely
    try:
        if transaction_db_response_model.is_borrowed and transaction_db_response_model.borrow_lend_item_id is not None:
            (
                db.query(BorrowLends)
                .filter(BorrowLends.borrow_lend_id==transaction_db_response_model.borrow_lend_item_id)
                .delete()
            )
            
        db.delete(transaction_db_response_model)
        db.commit()
    except:
        db.rollback()
        raise exceptions.CommonError()