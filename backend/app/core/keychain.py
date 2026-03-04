import keyring

from app.core.config import settings


class KeychainError(RuntimeError):
    """Raised when a keychain operation fails."""


def set_secret(name: str, value: str) -> None:
    try:
        keyring.set_password(settings.keychain_service_name, name, value)
    except Exception as exc:  # pragma: no cover - backend specific
        raise KeychainError(f"Failed to write secret '{name}' to keychain.") from exc


def get_secret(name: str) -> str | None:
    try:
        return keyring.get_password(settings.keychain_service_name, name)
    except Exception as exc:  # pragma: no cover - backend specific
        raise KeychainError(f"Failed to read secret '{name}' from keychain.") from exc

