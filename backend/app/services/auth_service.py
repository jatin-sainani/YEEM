from __future__ import annotations

import base64
import json
import secrets
import threading
from datetime import UTC, datetime, timedelta

from app.core.config import ensure_app_dirs, settings
from app.core.keychain import get_secret, set_secret
from app.core.security import generate_data_key, hash_pin, verify_pin


class AuthService:
    def __init__(self) -> None:
        ensure_app_dirs()
        self._lock = threading.Lock()
        self._sessions: dict[str, datetime] = {}
        self._session_timeout = timedelta(seconds=settings.session_timeout_seconds)

    def _load_config(self) -> dict:
        if settings.config_path.exists():
            return json.loads(settings.config_path.read_text(encoding="utf-8"))
        return {}

    def _save_config(self, config: dict) -> None:
        settings.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    def is_pin_configured(self) -> bool:
        config = self._load_config()
        return bool(config.get("pin_hash"))

    def setup_pin(self, pin: str) -> None:
        config = self._load_config()
        config["pin_hash"] = hash_pin(pin)
        config["pin_set_at"] = datetime.now(UTC).isoformat()
        self._save_config(config)
        self._ensure_data_key_exists()

    def _ensure_data_key_exists(self) -> None:
        current = get_secret("data_key_b64")
        if current:
            return
        key = generate_data_key()
        set_secret("data_key_b64", base64.b64encode(key).decode("utf-8"))

    def unlock(self, pin: str) -> str:
        config = self._load_config()
        hashed_pin = config.get("pin_hash")
        if not hashed_pin:
            raise ValueError("PIN has not been configured.")
        if not verify_pin(pin, hashed_pin):
            raise ValueError("Invalid PIN.")
        self._ensure_data_key_exists()
        return self._create_session()

    def _create_session(self) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = datetime.now(UTC)
        return token

    def validate_session(self, token: str) -> bool:
        with self._lock:
            last_seen = self._sessions.get(token)
            if not last_seen:
                return False
            if datetime.now(UTC) - last_seen > self._session_timeout:
                self._sessions.pop(token, None)
                return False
            self._sessions[token] = datetime.now(UTC)
            return True

    def auth_status(self, token: str | None) -> tuple[bool, bool]:
        pin_configured = self.is_pin_configured()
        session_valid = bool(token and self.validate_session(token))
        return pin_configured, session_valid

    def get_data_key(self) -> bytes:
        secret = get_secret("data_key_b64")
        if not secret:
            raise RuntimeError("Data encryption key is not configured.")
        return base64.b64decode(secret.encode("utf-8"))

    def set_splitwise_token(self, token: str) -> None:
        set_secret("splitwise_api_token", token)

    def get_splitwise_token(self) -> str | None:
        return get_secret("splitwise_api_token")


auth_service = AuthService()

