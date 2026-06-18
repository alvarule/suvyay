from pydantic import BaseModel, EmailStr, Field
from uuid import UUID


class ProfileCreateModel(BaseModel):
    """
    Request model for user registration.
    Used when creating a new user account.

    Fields:
        name:
            User's display name.

        email:
            User's email address (must be valid format).

        password:
            Plain-text password (will be hashed before storage).
    """

    name: str = Field(
        examples=['John'], 
        min_length=3,
        description="User's display name (minimum 3 characters)"
    )
    email: EmailStr = Field(
        examples=['john@example.com'],
        description="Valid email address used for authentication"
    )
    password: str = Field(
        examples=['password'], 
        min_length=8,
        description="User password (minimum 8 characters)"
    )


class CurrentUserModel(BaseModel):
    """
    Represents the authenticated user extracted from a token.
    Typically used in:
        - Dependency injection
        - Authorization checks

    Fields:
        user_id:
            Unique identifier of the user.

        email:
            Email associated with the user.
    """

    user_id: UUID
    email: str


class TokenModel(BaseModel):
    """
    Response model for authentication tokens.
    Returned after:
        - Login
        - Token refresh

    Fields:
        access_token:
            Short-lived JWT used for API authentication.

        refresh_token:
            Long-lived token used to obtain new access tokens.

        token_type:
            Type of token (always 'bearer').
    """

    access_token: str
    refresh_token: str
    token_type: str


class RefreshTokenRequestModel(BaseModel):
    """
    Request model for refreshing access tokens.

    Fields:
        refresh_token:
            Valid refresh token issued during authentication.
            Expected to be a fixed-length secure token.
    """

    refresh_token: str = Field(
        min_length=43, 
        max_length=43,
        description="Refresh token"
    )