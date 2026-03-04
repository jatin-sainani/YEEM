from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO

import pandas as pd

from app.parsers.base import ParseResult, RawTransaction


DATE_COLUMNS = ["date", "trans date", "transaction date", "posted date", "posting date"]
DESC_COLUMNS = ["description", "merchant", "details", "memo", "name"]
AMOUNT_COLUMNS = ["amount", "transaction amount", "amt", "value"]
DEBIT_COLUMNS = ["debit", "withdrawal", "charge"]
CREDIT_COLUMNS = ["credit", "deposit", "payment"]
SOURCE_ID_COLUMNS = ["id", "reference", "transaction id", "fitid"]


def _find_col(columns: list[str], candidates: list[str]) -> str | None:
    normalized = {c.lower().strip(): c for c in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    for original in columns:
        lower = original.lower().strip()
        if any(candidate in lower for candidate in candidates):
            return original
    return None


def _to_decimal(value: object) -> Decimal | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    string_value = str(value).replace("$", "").replace(",", "").strip()
    if string_value == "":
        return None
    return Decimal(string_value).quantize(Decimal("0.01"))


def parse_csv(data: bytes, provider: str) -> ParseResult:
    df = pd.read_csv(BytesIO(data))
    columns = [str(c) for c in df.columns]

    date_col = _find_col(columns, DATE_COLUMNS)
    desc_col = _find_col(columns, DESC_COLUMNS)
    amount_col = _find_col(columns, AMOUNT_COLUMNS)
    debit_col = _find_col(columns, DEBIT_COLUMNS)
    credit_col = _find_col(columns, CREDIT_COLUMNS)
    source_id_col = _find_col(columns, SOURCE_ID_COLUMNS)

    if not date_col or not desc_col:
        raise ValueError("CSV must contain date and description-like columns.")
    if not amount_col and not (debit_col or credit_col):
        raise ValueError("CSV must contain amount or debit/credit columns.")

    confidence = 0.98 if amount_col else 0.93
    transactions: list[RawTransaction] = []
    warnings: list[str] = []

    for index, row in df.iterrows():
        try:
            posted_date = pd.to_datetime(row[date_col]).date()
        except Exception:
            warnings.append(f"Row {index}: invalid date value")
            continue

        merchant_raw = str(row.get(desc_col, "")).strip()
        if merchant_raw == "":
            warnings.append(f"Row {index}: missing merchant/description")
            continue

        amount = None
        if amount_col:
            amount = _to_decimal(row.get(amount_col))
        else:
            debit_amount = _to_decimal(row.get(debit_col)) if debit_col else Decimal("0.00")
            credit_amount = _to_decimal(row.get(credit_col)) if credit_col else Decimal("0.00")
            if debit_amount is None and credit_amount is None:
                warnings.append(f"Row {index}: missing debit/credit values")
                continue
            debit_amount = debit_amount or Decimal("0.00")
            credit_amount = credit_amount or Decimal("0.00")
            amount = (debit_amount - credit_amount).quantize(Decimal("0.01"))

        if amount is None:
            warnings.append(f"Row {index}: invalid amount value")
            continue

        source_txn_id = None
        if source_id_col:
            source_txn_id = str(row.get(source_id_col, "")).strip() or None

        transactions.append(
            RawTransaction(
                posted_date=posted_date if isinstance(posted_date, date) else pd.to_datetime(posted_date).date(),
                amount=amount,
                merchant_raw=merchant_raw,
                source_txn_id=source_txn_id,
                confidence=confidence,
            )
        )

    return ParseResult(provider=provider, source_type="csv", transactions=transactions, warnings=warnings)

