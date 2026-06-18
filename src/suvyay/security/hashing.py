from dotenv import load_dotenv
import os

import hmac
import hashlib
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


load_dotenv()


SECRET_PEPPER = os.getenv("SECRET_PEPPER").encode()


pass_hasher = PasswordHasher(
    time_cost=3, # Iterations
    memory_cost=65536, # Memory used
    parallelism=4,
    hash_len=32,
    salt_len=16
)


def create_password_hash(
    value: str
) -> str:
    return pass_hasher.hash(value)


def verify_password_hash(
    value: str, 
    hashed_value: str
) -> bool:
    try:
        return pass_hasher.verify(hashed_value, value)
    except VerifyMismatchError:
        return False


def get_blind_index(
    value: str
) -> bytes:
    normalized_value = value.strip().lower()

    return hmac.new(
        SECRET_PEPPER,
        normalized_value.encode('utf-8'),
        hashlib.sha256
    ).digest()