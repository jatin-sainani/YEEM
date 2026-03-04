import base64
import os

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


password_hasher = PasswordHasher()


def hash_pin(pin: str) -> str:
    return password_hasher.hash(pin)


def verify_pin(pin: str, hashed_pin: str) -> bool:
    try:
        return password_hasher.verify(hashed_pin, pin)
    except VerifyMismatchError:
        return False


def generate_data_key() -> bytes:
    return os.urandom(32)


def encrypt_text(plaintext: str, key: bytes) -> str:
    nonce = os.urandom(12)
    aes = AESGCM(key)
    ciphertext = aes.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt_text(ciphertext_b64: str, key: bytes) -> str:
    payload = base64.b64decode(ciphertext_b64)
    nonce = payload[:12]
    ciphertext = payload[12:]
    aes = AESGCM(key)
    plaintext = aes.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")


def derive_key_from_passphrase(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=390_000,
    )
    return kdf.derive(passphrase.encode("utf-8"))

