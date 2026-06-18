from fastapi import HTTPException, status


class CommonError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Server Error!')


class InvalidInputError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Input")


class InvalidCredentialsError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid Credentials')


class InvalidTokenError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid Token')


class AuthenticationError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail='Authentication Error')


class EmailAlreadyExistError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail='Email Already Exists!')


class ItemAlreadyExistError(HTTPException):
    def __init__(self, item: str):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=f'{item} Already Exists')


class UserNotFoundError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail='User Not Found')


class ItemNotFoundError(HTTPException):
    def __init__(self, item: str):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=f'{item} Not Found')
