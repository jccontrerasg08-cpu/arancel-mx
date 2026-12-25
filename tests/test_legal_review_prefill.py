import json
from pathlib import Path

from scripts.decree_snapshot_check import MISSING, Cell
from scripts.legal_review_checklist import FIXTURES as CHECKLIST_FIXTURES
from scripts.legal_review_checklist import DECREES, rows_with_pages
from scripts.legal_review_prefill import SECOND_READING, compare_row, render

PAGE, ROW = rows_with_pages(DECREES / "LIGIE_2022_tarifa16_13oct26.pdf")[0]
TRANSCRIBED = json.loads(SECOND_READING.read_text(encoding="utf-8"))["decrees"]["LIGIE_2022_tarifa16_13oct26.pdf"]["rows"][0]


def test_three_matching_readings_corroborate_the_row() -> None:
    assert compare_row(PAGE, ROW, TRANSCRIBED, Cell("Ex.", "Ex.")).status == "corroborada"


def test_a_second_reading_that_disagrees_sends_the_row_to_the_person() -> None:
    result = compare_row(PAGE, ROW, {**TRANSCRIBED, "igi": "10"}, Cell("Ex.", "Ex."))
    assert result.status == "discrepa"
    assert "igi" in result.reasons[0]


def test_a_release_that_disagrees_or_lacks_the_code_is_not_corroborated() -> None:
    assert compare_row(PAGE, ROW, TRANSCRIBED, Cell("10", "Ex.")).status == "discrepa"
    assert compare_row(PAGE, ROW, TRANSCRIBED, Cell(MISSING, MISSING)).status == "dudosa"
    assert compare_row(PAGE, ROW, None, Cell("Ex.", "Ex.")).status == "discrepa"


def test_report_counts_rows_left_for_the_person_and_flags_a_missing_row(tmp_path: Path) -> None:
    reading = json.loads(SECOND_READING.read_text(encoding="utf-8"))
    reading["decrees"]["LIGIE_2022_tarifa13_10nov25.pdf"]["rows"].pop()

    class Release:
        def lookup(self, code: str) -> object:
            raise KeyError(code)

    path = tmp_path / "reading.json"
    path.write_text(json.dumps(reading), encoding="utf-8")
    text = render(open_release=lambda tag: Release(), second_reading=path)
    assert "falta o sobra alguna fila" in text
    assert "Quedan 20 filas para revisión" in text
    assert "no certifica" in text


def test_second_reading_covers_every_checklist_decree_and_the_committed_report_is_current() -> None:
    reading = json.loads(SECOND_READING.read_text(encoding="utf-8"))
    assert reading["decrees"].keys() == CHECKLIST_FIXTURES.keys()
    text = Path("docs/research/legal-review-prefill.md").read_text(encoding="utf-8")
    assert "**Resultado:** 20 filas corroboradas, 0 discrepan y 0 dudosas." in text
    assert "no la sustituye" in text
