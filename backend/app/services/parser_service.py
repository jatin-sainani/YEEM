from pathlib import Path

from app.parsers.base import ParseResult
from app.parsers.csv_parser import parse_csv
from app.parsers.pdf_parser import parse_pdf


def _normalize_discover_amount_signs(parse_result: ParseResult) -> ParseResult:
    # Discover exports usually represent charges as positive and payments/credits as negative.
    # YEEM uses the opposite sign convention: expenses negative, money-in positive.
    if parse_result.provider != "discover":
        return parse_result
    for transaction in parse_result.transactions:
        transaction.amount = -transaction.amount
    return parse_result


def detect_provider(file_name: str, source_hint: str | None = None) -> str:
    if source_hint:
        return source_hint.lower().strip()

    lowered = file_name.lower()
    if "santander" in lowered:
        return "santander"
    if "discover" in lowered:
        return "discover"
    if "apple" in lowered or "wallet" in lowered:
        return "apple_wallet"
    if "bank" in lowered:
        return "bank_account"
    return "generic"


def parse_upload(file_name: str, file_bytes: bytes, source_hint: str | None = None) -> ParseResult:
    provider = detect_provider(file_name=file_name, source_hint=source_hint)
    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf":
        result = parse_pdf(data=file_bytes, provider=provider)
    else:
        result = parse_csv(data=file_bytes, provider=provider)
    return _normalize_discover_amount_signs(result)

