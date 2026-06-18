from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from suvyay.database.core import db_dependency
from suvyay.modules.auth import services, models


router = APIRouter(
    tags=['auth'],
    prefix='/auth'
)


@router.post('/login', status_code=status.HTTP_200_OK)
async def login(
    db: db_dependency, 
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):
    return services.login(
        db=db, 
        email=form_data.username, 
        password=form_data.password
    )


@router.post('/signup', status_code=status.HTTP_201_CREATED)
async def signup(
    db: db_dependency, 
    new_profile_model: models.ProfileCreateModel
):
    return services.signup(
        db=db, 
        new_profile_model=new_profile_model
    )


@router.post('/refresh', status_code=status.HTTP_201_CREATED)
async def refresh_token(
    db: db_dependency, 
    refresh_token_model: models.RefreshTokenRequestModel
):
    return services.refresh_token(
        db, 
        refresh_token_model
    )