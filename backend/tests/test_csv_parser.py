from app.parsers.csv_parser import parse_csv
from app.services.parser_service import detect_provider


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


def test_detect_provider_santander() -> None:
    assert detect_provider("Santander Feb 2026.csv") == "santander"

