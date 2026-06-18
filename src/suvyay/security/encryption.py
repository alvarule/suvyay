import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv


load_dotenv()


ROOT_ENC_KEY = base64.urlsafe_b64decode(os.getenv("ROOT_ENC_KEY"))


def encrypt_with_root_key(master_key: bytes) -> bytes:
    """
    Encrypt a user's master key using the application root key.

    Uses AES-GCM with a randomly generated nonce to ensure
    confidentiality and integrity.

    Args:
        master_key (bytes):
            Plaintext master key to be encrypted.

    Returns:
        tuple[bytes, bytes]:
            - ciphertext: Encrypted master key
            - nonce: Random 12-byte nonce used for encryption
    """
    
    aes = AESGCM(ROOT_ENC_KEY)

    nonce = os.urandom(12)

    ciphertext = aes.encrypt(
        nonce=nonce,
        data=master_key,
        associated_data=None
    )

    return ciphertext, nonce


def decrypt_with_root_key(ciphertext: bytes, nonce: bytes) -> bytes:
    """
    Decrypt a user's master key using the application root key.

    Args:
        ciphertext (bytes):
            Encrypted master key.

        nonce (bytes):
            Nonce used during encryption.

    Returns:
        bytes:
            Decrypted (plaintext) master key.
    """

    aes = AESGCM(ROOT_ENC_KEY)

    master_key = aes.decrypt(
        nonce=nonce,
        data=ciphertext,
        associated_data=None
    )

    return master_key


def encrypt_with_master_key(master_key: bytes, value: str) -> bytes:
    """
    Encrypt a string value using a user's master key.

    Args:
        master_key (bytes):
            User-specific encryption key.

        value (str):
            Plaintext value to encrypt.

    Returns:
        tuple[bytes | None, bytes | None]:
            - ciphertext: Encrypted value
            - nonce: Random nonce used for encryption
            Returns (None, None) if input value is None.
    """

    if value is None:
        return None, None
    
    aes = AESGCM(master_key)

    nonce = os.urandom(12)

    ciphertext = aes.encrypt(
        nonce=nonce,
        data=value.encode("utf-8"),
        associated_data=None
    )

    return ciphertext, nonce


def decrypt_with_master_key(master_key: bytes, ciphertext: bytes, nonce: bytes) -> str:
    """
    Decrypt a value using a user's master key.

    Args:
        master_key (bytes):
            User-specific encryption key.

        ciphertext (bytes):
            Encrypted data.

        nonce (bytes):
            Nonce used during encryption.

    Returns:
        str | None:
            Decrypted plaintext string.
            Returns None if ciphertext is None.
    """

    if ciphertext is None:
        return None
    
    aes = AESGCM(master_key)

    plaintext = aes.decrypt(
        nonce=nonce,
        data=ciphertext,
        associated_data=None
    )

    return plaintext
