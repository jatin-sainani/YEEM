from __future__ import annotations

import io
import re
from datetime import UTC, date, datetime
from decimal import Decimal

import pdfplumber

from app.parsers.base import ParseResult, RawTransaction


LINE_PATTERN = re.compile(
    r"(?P<date>\d{1,2}/\d{1,2}(?:/\d{2,4})?)\s+(?P<desc>.+?)\s+(?P<amount>-?\$?\d[\d,]*\.\d{2})$"
)


def _parse_date(raw_value: str) -> date:
    raw_value = raw_value.strip()
    if raw_value.count("/") == 1:
        raw_value = f"{raw_value}/{datetime.now(UTC).year}"
    month, day, year = [int(part) for part in raw_value.split("/")]
    if year < 100:
        year += 2000
    return datetime(year, month, day, tzinfo=UTC).date()


def parse_pdf(data: bytes, provider: str) -> ParseResult:
    warnings: list[str] = []
    transactions: list[RawTransaction] = []

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        all_lines: list[str] = []
        pages_with_text = 0
        pages_with_images = 0
        for page in pdf.pages:
            extracted = page.extract_text() or ""
            if extracted.strip():
                pages_with_text += 1
                all_lines.extend([line.strip() for line in extracted.splitlines() if line.strip()])
            if page.images:
                pages_with_images += 1

    confidence = 0.92
    for line in all_lines:
        match = LINE_PATTERN.search(line)
        if not match:
            continue

        raw_date = match.group("date")
        raw_desc = match.group("desc").strip()
        raw_amount = match.group("amount").replace("$", "").replace(",", "")

        try:
            posted_date = _parse_date(raw_date)
            amount = Decimal(raw_amount).quantize(Decimal("0.01"))
        except Exception:
            warnings.append(f"Failed to parse PDF line: {line[:80]}")
            continue

        if raw_desc == "":
            warnings.append("Encountered empty description line in PDF.")
            continue

        transactions.append(
            RawTransaction(
                posted_date=posted_date,
                amount=amount,
                merchant_raw=raw_desc,
                source_txn_id=None,
                confidence=confidence,
            )
        )

    if not transactions:
        if pages_with_text == 0 and pages_with_images > 0:
            warnings.append(
                "PDF has no text layer (likely scanned receipt). OCR is required before transactions can be extracted."
            )
        else:
            warnings.append("No transactions extracted from PDF template parser.")

    return ParseResult(provider=provider, source_type="pdf", transactions=transactions, warnings=warnings)
