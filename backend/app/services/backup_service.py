from __future__ import annotations

import base64
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings
from app.core.security import derive_key_from_passphrase
from app.db.session import engine


class BackupService:
    @staticmethod
    def export_backup(passphrase: str) -> str:
        if not settings.db_path.exists():
            raise ValueError("Database file does not exist.")
        db_bytes = settings.db_path.read_bytes()
        salt = os.urandom(16)
        key = derive_key_from_passphrase(passphrase=passphrase, salt=salt)
        nonce = os.urandom(12)
        encrypted = AESGCM(key).encrypt(nonce, db_bytes, None)
        payload = {
            "version": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "salt_b64": base64.b64encode(salt).decode("utf-8"),
            "nonce_b64": base64.b64encode(nonce).decode("utf-8"),
            "ciphertext_b64": base64.b64encode(encrypted).decode("utf-8"),
        }

        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        backup_path = settings.backups_dir / f"yeem-{timestamp}.yeembak"
        backup_path.write_text(json.dumps(payload), encoding="utf-8")
        return str(backup_path)

    @staticmethod
    def restore_backup(backup_path: str, passphrase: str) -> bool:
        path = Path(backup_path)
        if not path.exists():
            raise ValueError("Backup file not found.")

        payload = json.loads(path.read_text(encoding="utf-8"))
        salt = base64.b64decode(payload["salt_b64"])
        nonce = base64.b64decode(payload["nonce_b64"])
        ciphertext = base64.b64decode(payload["ciphertext_b64"])
        key = derive_key_from_passphrase(passphrase=passphrase, salt=salt)
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)

        engine.dispose()
        settings.db_path.write_bytes(plaintext)
        return True


backup_service = BackupService()
