import os
from dotenv import load_dotenv 
from typing import Annotated
from datetime import datetime, timedelta, timezone
import secrets

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError, ExpiredSignatureError

from suvyay.database.models import *
from suvyay.database.core import db_dependency
from suvyay.security.hashing import create_password_hash, verify_password_hash
from suvyay.security.encryption import encrypt_with_root_key, encrypt_with_master_key, decrypt_with_root_key
from suvyay import exceptions
from . import models


load_dotenv()


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS"))


"""
OAuth2 Bearer token extractor used for authentication.

- Reads token from Authorization header
- Used as dependency in protected routes
- tokenUrl is used for OpenAPI docs (login endpoint)
"""
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="/auth/login")


# Utility Functions

def create_access_token(
    user_id: UUID, 
    email: str
):
    """
    Generate a JWT access token for authenticated users.

    The token includes:
        - User identifier
        - Subject (email)
        - Expiration timestamp

    Args:
        user_id (UUID):
            Unique identifier of the user.

        email (str):
            User's email address (used as JWT subject).

    Returns:
        str:
            Encoded JWT access token.
    """

    expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "id": str(user_id),
        "sub": email,
        "exp": expires
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token():
    """
    Generate a secure refresh token and its expiration timestamp.

    Returns:
        tuple[str, datetime]:
            - token: Cryptographically secure random string
            - expires_at: Expiration timestamp
    """

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    return token, expires_at


def get_current_user(
    token: Annotated[str, Depends(oauth2_bearer)]
) -> models.CurrentUserModel:
    """
    Decode and validate JWT access token to retrieve the current user.

    Args:
        token (str):
            JWT access token extracted via OAuth2 dependency.

    Returns:
        CurrentUserModel:
            Authenticated user details (user_id and email).
    """

    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("id")
        email = payload.get("sub")
        if user_id is None or email is None:
            pass
        return models.CurrentUserModel(
            user_id=user_id,
            email=email
        )
    except ExpiredSignatureError:
        raise exceptions.InvalidTokenError()

    except JWTError:
        raise exceptions.CommonError()

# Dependency alias for injecting authenticated user into routes
user_dependency = Annotated[models.CurrentUserModel, Depends(get_current_user)]


def get_user_master_key(
    user: user_dependency, 
    db: db_dependency
):
    """
    Retrieve and decrypt the user's master encryption key.

    Args:
        user (CurrentUserModel):
            Authenticated user obtained from JWT.

        db (Session):
            Active database session.

    Returns:
        bytes:
            Decrypted master key for the user.
    """
    
    user_db_response = db.query(Auth).filter(Auth.user_id == user.user_id).first()
    master_key = decrypt_with_root_key(user_db_response.encrypted_master_key, user_db_response.master_key_nonce)
    return master_key

# Dependency alias for injecting decrypted master key into routes/services
master_key_dependency = Annotated[bytes, Depends(get_user_master_key)]


# Services

def login(
    db: Session, 
    email: str, 
    password: str
):
    """
    Checks user existence and returns JWT token and a refresh token with predefined expiration times
    Ensures:
        - User email exists
        - Password matches

    Args:
        db: Database Session
        
        email: User's Email ID

        password: User's Password (plaintext)

    Returns:
        Token Model:
            - JWT Token
            - Refresh Token
            - Token type
    """

    # Check user existence and verify password
    user_db_response = db.query(Auth).filter(Auth.email == email).first()
    
    if user_db_response is None:
        raise exceptions.UserNotFoundError()
    if not verify_password_hash(password, user_db_response.hashed_password):
        raise exceptions.InvalidCredentialsError()

    # Generates refresh token and creates DB entry for generated refresh token
    refresh_token, expires_at = create_refresh_token()
    
    new_refresh_token_db_request_model = RefreshTokens(
        token=refresh_token,
        expires_at=expires_at,
        user_id=user_db_response.user_id
    )

    try:
        db.add(new_refresh_token_db_request_model)
        db.commit()

    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()
    
    # Return user's access token
    token = create_access_token(user_db_response.user_id, user_db_response.email)

    return models.TokenModel(
        access_token=token,
        refresh_token=refresh_token,
        token_type="Bearer"
    )

    
def signup(
    db: Session, 
    new_profile_model: models.ProfileCreateModel
):
    """
    Creates new user in Authentication and Profile table

    Args:
        db: Database Session

        new_profile_model: Request model for user registration

    Returns: 
        Token model:
            - JWT Token
            - Refresh Token
            - Token type
    """
    
    try:
        # Prepares data of new user
        hashed_password = create_password_hash(new_profile_model.password)

        master_key = os.urandom(32)
        encrypted_master_key, master_key_nonce = encrypt_with_root_key(master_key)

        encrypted_name, name_nonce = encrypt_with_master_key(master_key=master_key, value=new_profile_model.name)
        
        del master_key
    
        # Create new user in Authentication table
        new_user_db_model = Auth(
            email=new_profile_model.email.lower().strip(),
            hashed_password=hashed_password,
            encrypted_master_key=encrypted_master_key,
            master_key_nonce=master_key_nonce
        )
        db.add(new_user_db_model)
        db.flush()

        # Create new user in Profile table
        new_profile_user_id = new_user_db_model.user_id
        new_profile_db_model = Profiles(
            user_id = new_profile_user_id,
            name = encrypted_name,
            name_nonce = name_nonce
        )
        db.add(new_profile_db_model)

        # Generate a refresh token and add it in the Database
        refresh_token, expires_at = create_refresh_token()

        new_refresh_token_db_request_model = RefreshTokens(
            token=refresh_token,
            expires_at=expires_at,
            user_id=new_profile_user_id
        )

        db.add(new_refresh_token_db_request_model)

        db.commit()

        # Return user's access token
        token = create_access_token(new_profile_user_id, new_profile_model.email)

        return models.TokenModel(
            access_token=token,
            refresh_token=refresh_token,
            token_type="Bearer"
        )
    
    except IntegrityError:
        db.rollback()
        raise exceptions.EmailAlreadyExistError()

    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()


def refresh_token(
    db: Session, 
    refresh_token_model: models.RefreshTokenRequestModel
):
    """
    Creates a new refresh token by revoking previous refresh token
    Uses Token rotation mechanism

    Args:
        db: Database Session

        refresh_token_model: Request model for refresh token
    
    Returns:
        Token model:
            - JWT Token
            - Refresh Token
            - Token type
    """

    # Check input refresh token is valid (exists & not expired and not revoked)
    refresh_token_db_response = (
        db.query(RefreshTokens)
        .filter(RefreshTokens.token == refresh_token_model.refresh_token)
        .with_for_update()
        .first()
    )

    if refresh_token_db_response is None:
        raise exceptions.InvalidTokenError()
    
    if refresh_token_db_response.expires_at < datetime.now(timezone.utc):
        raise exceptions.InvalidTokenError()

    # If token already revoked, consider security concern and revoke all refresh tokens of the specific user
    if refresh_token_db_response.revoked:
        (
            db.query(RefreshTokens)
            .filter(RefreshTokens.user_id == refresh_token_db_response.user_id)
            .update({'revoked': True})
        )
        db.commit()
        raise exceptions.InvalidTokenError()

    # Get user's data
    user_db_response = (
        db.query(Auth)
        .filter(Auth.user_id == refresh_token_db_response.user_id)
        .first()
    )

    # Check if user exists
    if user_db_response is None:
        raise exceptions.UserNotFoundError()
    
    # Create new refresh token
    new_refresh_token, expires_at = create_refresh_token()
    
    new_refresh_token_db_request_model = RefreshTokens(
        token=new_refresh_token,
        expires_at=expires_at,
        user_id=user_db_response.user_id
    )

    # Revoked previous refresh token
    refresh_token_db_response.revoked = True

    # Add new refresh token in Database & update it with changes
    try:     
        db.add(new_refresh_token_db_request_model)
        db.commit()

        new_access_token = create_access_token(user_db_response.user_id, user_db_response.email)

        return models.TokenModel(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="Bearer"
        )
    
    except IntegrityError:
        db.rollback()
        raise exceptions.CommonError()

    except Exception as e:
        db.rollback()
        raise exceptions.CommonError()

    
