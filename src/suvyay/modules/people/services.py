from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import Optional

from suvyay.modules.auth.models import CurrentUserModel
from suvyay import exceptions
from suvyay.security.encryption import encrypt_with_master_key, decrypt_with_master_key
from suvyay.security.hashing import get_blind_index
from suvyay.database.models import *
from . import models


def get_people_id_from_name_relationship(
    db: Session,
    user: CurrentUserModel,
    name: str,
    relationship: Optional[str] = None
):
    try:
        name_index = get_blind_index(name)

        people_db_response = (
            db.query(People)
            .filter(People.user_id == user.user_id)
            .filter(People.name_index == name_index)
            .first()
        ) if relationship is None else (
            db.query(People)
            .filter(People.user_id == user.user_id)
            .filter(People.relationship_type == relationship)
            .filter(People.name_index == name_index)
            .first()
        )

        if people_db_response is None:
            return None
        
        else:
            return people_db_response.people_id
    
    except Exception as e:
        print(e)
        return None


def get_all_people(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes
):
    all_people_db_response = (
        db.query(
            People,
            func.coalesce(
                func.sum(
                    case(
                        (BorrowLends.type == enums.BorrowLendType.Lend, BorrowLends.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_lent'),
            func.coalesce(
                func.sum(
                    case(
                        (BorrowLends.type == enums.BorrowLendType.Borrow, BorrowLends.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_borrowed'),
            func.coalesce(
                (
                    func.sum(
                        case(
                            (BorrowLends.type == enums.BorrowLendType.Lend, BorrowLends.amount),
                            else_=0
                        )
                    ) - 
                    func.sum(
                        case(
                            (BorrowLends.type == enums.BorrowLendType.Borrow, BorrowLends.amount),
                            else_=0
                        )
                    )
                ),
                0
            ).label('balance')
        )
        .outerjoin(People.borrow_lends)
        .filter(People.user_id == user.user_id)
        .group_by(People.people_id)
        .all()
    )

    all_people = []

    for people_item, total_borrowed, total_lent, balance in all_people_db_response:
        people = models.PeopleResponseModel(
            people_id=people_item.people_id,
            name=decrypt_with_master_key(master_key, people_item.name, people_item.name_nonce),
            relationship=people_item.relationship_type,
            relationship_other=people_item.relationship_other,
            total_lent=total_lent,
            total_borrowed=total_borrowed,
            balance=balance
        )
        all_people.append(people)

    return all_people


def get_people(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    people_id: UUID
):
    people_db_response = (
        db.query(
            People,
func.coalesce(
                func.sum(
                    case(
                        (BorrowLends.type == enums.BorrowLendType.Lend, BorrowLends.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_lent'),
            func.coalesce(
                func.sum(
                    case(
                        (BorrowLends.type == enums.BorrowLendType.Borrow, BorrowLends.amount),
                        else_=0
                    )
                ),
                0
            ).label('total_borrowed'),
            func.coalesce(
                (
                    func.sum(
                        case(
                            (BorrowLends.type == enums.BorrowLendType.Lend, BorrowLends.amount),
                            else_=0
                        )
                    ) - 
                    func.sum(
                        case(
                            (BorrowLends.type == enums.BorrowLendType.Borrow, BorrowLends.amount),
                            else_=0
                        )
                    )
                ),
                0
            ).label('balance')
        )
        .outerjoin(People.borrow_lends)
        .filter(People.user_id == user.user_id)
        .filter(People.people_id == people_id)
        .group_by(People.people_id)
        .first()
    )

    if people_db_response is None:
        raise exceptions.ItemNotFoundError(item='People')

    people_item, total_lent, total_borrowed, balance = people_db_response

    return models.PeopleResponseModel(
        people_id=people_item.people_id,
        name=decrypt_with_master_key(master_key, people_item.name, people_item.name_nonce),
        relationship=people_item.relationship_type,
        relationship_other=people_item.relationship_other,
        total_lent=total_lent,
        total_borrowed=total_borrowed,
        balance=balance
    )


def create_people(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    new_people: models.PeopleCreateModel
):
    if (
        new_people.relationship == enums.RelationshipType.Other and 
        (new_people.relationship_other is None or new_people.relationship_other.strip() == '')
    ):
        raise exceptions.InvalidInputError()
    
    try:
        name_encrypted, name_nonce = encrypt_with_master_key(master_key, new_people.name)
        name_index = get_blind_index(new_people.name)

        new_people_db_request = People(
            name=name_encrypted,
            name_nonce=name_nonce,
            name_index=name_index,
            relationship_type=new_people.relationship,
            relationship_other=(
                new_people.relationship_other 
                if new_people.relationship == enums.RelationshipType.Other 
                else None
            ),
            user_id=user.user_id
        )
        db.add(new_people_db_request)

        db.commit()

    except Exception as e:
        print(e)
        db.rollback()
        raise exceptions.CommonError()


def update_people(
    db: Session, 
    user: CurrentUserModel, 
    master_key: bytes, 
    updated_people: models.PeopleUpdateModel, 
    people_id: UUID
):

    people_db_response = (
        db.query(People)
        .filter(People.user_id == user.user_id)
        .filter(People.people_id == people_id)
        .first()
    )

    if people_db_response is None:
        raise exceptions.ItemNotFoundError(item='People')

    if (
        updated_people.relationship == enums.RelationshipType.Other and
        (updated_people.relationship_other is None or updated_people.relationship_other.strip() == '')
    ):
        raise exceptions.InvalidInputError()
    
    try:
        name_encrypted, name_nonce = encrypt_with_master_key(master_key, updated_people.name)
        name_index = get_blind_index(updated_people.name)

        for key, value in updated_people.model_dump().items():
            if key == "name":
                setattr(people_db_response, key, name_encrypted)
                setattr(people_db_response, "name_nonce", name_nonce)
                setattr(people_db_response, "name_index", name_index)
            elif key == "relationship_other":
                if updated_people.relationship == enums.RelationshipType.Other:
                    setattr(people_db_response, key, value)
                else:
                    setattr(people_db_response, key, None)
            else:
                setattr(people_db_response, key, value)
        
        db.commit()
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def delete_people(
    db: Session, 
    user: CurrentUserModel, 
    people_id: UUID
):
    people_db_response = (
        db.query(People)
        .filter(People.user_id == user.user_id)
        .filter(People.people_id == people_id)
        .first()
    )

    if people_db_response is None:
        raise exceptions.ItemNotFoundError(item='People')
    
    try:
        (
            db.query(BorrowLends)
            .filter(BorrowLends.user_id == user.user_id)
            .filter(BorrowLends.people_id == people_id)
            .delete()
        )
        
        db.delete(people_db_response)
        db.commit()
        
    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()