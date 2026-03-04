import hashlib
import re
from datetime import date
from decimal import Decimal


def normalize_merchant(merchant: str) -> str:
    normalized = merchant.lower().strip()
    normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def build_fingerprint(
    posted_date: date,
    amount: Decimal,
    merchant_norm: str,
    account_last4: str | None = None,
    source_txn_id: str | None = None,
) -> str:
    raw = "|".join(
        [
            posted_date.isoformat(),
            str(abs(amount)),
            merchant_norm,
            account_last4 or "",
            source_txn_id or "",
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

