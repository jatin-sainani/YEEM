from app.parsers.csv_parser import parse_csv
from app.services.parser_service import detect_provider, parse_upload


def test_parse_csv_handles_multi_section_bank_export() -> None:
    sample_csv = """\
"Date","ABA Num","Currency","Account Num","Account Name","Beginning Balance","Deposits and Other Credits","Checks and Other Debits","Ending Balance"
"03/05/2026","231372691","USD","1234","CHECKING","+5023.87","+911.67","-1091.79","+4843.75"

"Date","ABA Num","Currency","Account Num","Account Name","Description","BAI Code","Amount","Serial Num","Ref Num"
"02/27/2026","231372691","USD","1234","CHECKING","PAYROLL","","+449.54","2026022700000001",""
"02/26/2026","231372691","USD","1234","CHECKING","CARD PURCHASE","","-3.00","2026022600000001",""
"""
    result = parse_csv(sample_csv.encode("utf-8"), provider="santander")
    assert len(result.transactions) == 2
    assert result.transactions[0].merchant_raw == "PAYROLL"
    assert float(result.transactions[0].amount) == 449.54
    assert float(result.transactions[1].amount) == -3.0
    assert result.transactions[0].category is None


def test_parse_csv_extracts_category_column() -> None:
    sample_csv = """\
"Date","Description","Amount","Category"
"02/01/2026","Trader Joe's","-32.10","Groceries"
"02/02/2026","Uber","-14.50","Transport"
"""
    result = parse_csv(sample_csv.encode("utf-8"), provider="generic")
    assert len(result.transactions) == 2
    assert result.transactions[0].category == "Groceries"
    assert result.transactions[1].category == "Transport"


def test_parse_upload_discover_flips_amount_signs() -> None:
    sample_csv = """\
"Trans. Date","Post Date","Description","Amount","Category"
"02/01/2026","02/01/2026","COFFEE SHOP","12.50","Restaurants"
"02/01/2026","02/01/2026","INTERNET PAYMENT - THANK YOU","-100.00","Payments and Credits"
"""

    result = parse_upload(
        file_name="Discover-Feb-2026.csv",
        file_bytes=sample_csv.encode("utf-8"),
    )

    assert len(result.transactions) == 2
    # Discover charges should become expenses (negative).
    assert float(result.transactions[0].amount) == -12.5
    # Discover payments/credits should become money-in (positive).
    assert float(result.transactions[1].amount) == 100.0


def test_detect_provider_santander() -> None:
    assert detect_provider("Santander Feb 2026.csv") == "santander"
