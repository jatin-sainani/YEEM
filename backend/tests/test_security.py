from app.core.security import decrypt_text, encrypt_text, hash_pin, verify_pin


def test_encrypt_roundtrip() -> None:
    key = b"x" * 32
    plaintext = "Trader Joe's"
    encrypted = encrypt_text(plaintext, key)
    assert encrypted != plaintext
    assert decrypt_text(encrypted, key) == plaintext


def test_pin_hash_verify() -> None:
    hashed = hash_pin("123456")
    assert verify_pin("123456", hashed)
    assert not verify_pin("654321", hashed)

