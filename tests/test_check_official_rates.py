import io

from openpyxl import Workbook

from scripts.check_official_rates import compare, normalize_rate, official_rates


def workbook() -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.append(["", "", "Fracción Arancelaria", "", "", "Arancel %", ""])
    sheet.append(["", "", "", "", "", "IMP.", "EXP."])
    sheet.append(["", "", "0207.11.01", "Kg", "Pollo", 75, "Ex."])
    sheet.append(["", "", "8471.30.01", "Pza", "Portátiles", "Ex.", "Ex."])
    sheet.append(["", "", "Capítulo 85", "", "", "", ""])
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def test_rates_are_read_by_header_and_normalized() -> None:
    assert official_rates(workbook()) == {"0207.11.01": ("75", "Ex."), "8471.30.01": ("Ex.", "Ex.")}
    assert normalize_rate(10.0) == normalize_rate("10") == "10"
    assert normalize_rate(None) == ""


def test_a_different_or_missing_rate_is_reported() -> None:
    official = official_rates(workbook())
    assert compare({"0207.11.01": {"igi": "75", "ige": "Ex."}}, official) == []
    assert compare({"0207.11.01": {"igi": "20", "ige": "Ex."}}, official) == [
        "0207.11.01: release IGI/IGE ('20', 'Ex.'), oficial ('75', 'Ex.')"
    ]
    assert compare({"0101.21.01": {"igi": "10", "ige": "Ex."}}, official) == ["0101.21.01: no está en el libro oficial"]
