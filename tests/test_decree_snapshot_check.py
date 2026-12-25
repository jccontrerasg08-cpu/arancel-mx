from pathlib import Path

import pytest

from scripts.decree_snapshot_check import FIXTURES, MISSING, Cell, normalize, read, render, verdict
from scripts.legal_review_checklist import FIXTURES as CHECKLIST_FIXTURES


class Record:
    def __init__(self, igi: str, ige: str) -> None:
        self.igi_text, self.ige_text = igi, ige


def test_rates_compare_as_written_ignoring_case_spaces_and_trailing_period() -> None:
    assert normalize(" Ex. ") == normalize("ex") == "ex"
    assert normalize("10") != normalize("1")


def test_verdict_separates_match_difference_and_missing_code() -> None:
    assert verdict("Ex.", "Ex.", Cell("Ex", "ex.")) == "coincide"
    assert verdict("Ex.", "Ex.", Cell("10", "Ex.")) == "difiere"
    assert verdict("Ex.", "Ex.", Cell(MISSING, MISSING)) == "no existe"


def test_a_code_missing_from_a_release_is_reported_not_raised() -> None:
    def lookup(code: str) -> Record:
        raise KeyError(code)

    assert read(lookup, "98030001") == Cell(MISSING, MISSING)


def test_report_flags_a_release_that_disagrees_with_the_extractor() -> None:
    class Release:
        def __init__(self, igi: str) -> None:
            self.igi = igi

        def lookup(self, code: str) -> Record:
            return Record(self.igi, "Ex.") if code.startswith("9803") else Record("Prohibida", "Prohibida")

    text = render("data-test", open_release=lambda tag: Release("10" if tag == "data-test" else "Ex."))
    assert "| difiere |" in text
    assert "no es una conclusión jurídica".casefold() in text.casefold()


def test_covers_the_same_decrees_as_the_human_checklist() -> None:
    assert FIXTURES.keys() == CHECKLIST_FIXTURES.keys()
    for name, (published, before, _after) in FIXTURES.items():
        assert CHECKLIST_FIXTURES[name][:2] == (published, before)


@pytest.mark.parametrize("name", list(FIXTURES))
def test_committed_report_lists_every_fixture(name: str) -> None:
    text = Path("docs/research/decree-snapshot-check.md").read_text(encoding="utf-8")
    assert f"## {name}" in text
