from datetime import date
from pathlib import Path

import pytest

from scripts.decree_snapshot_check import FIXTURES, MISSING, Cell, normalize, read, render, render_replay, replay_decree, verdict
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

DECREE = "LIGIE_2022_tarifa16_13oct26.pdf"
FRACTION = ("98030001", "Partes", "Kg", "10", "Ex.", "fraccion8")
NICO = ("9803000100", "Partes", "Kg", "10", "Ex.", "fraccion8")
OTHER = ("01011001", "Caballos", "Cbza", "Ex.", "Ex.", "fraccion8")


def releases(after: list[tuple]) -> object:
    snapshots = {"before": (date(2026, 10, 12), [OTHER, FRACTION, NICO]), "after": (date(2026, 10, 19), after)}
    return lambda tag: snapshots[tag]


def test_replay_explains_the_rate_change_on_the_fraction_and_the_nico_that_inherits_it() -> None:
    after = [OTHER, FRACTION[:3] + ("Ex.",) + FRACTION[4:], NICO[:3] + ("Ex.",) + NICO[4:]]
    result = replay_decree(DECREE, "2026-10-13", "before", "after", releases(after))
    assert (result.observed_changes, result.transitions, result.unexplained, result.missing) == (2, 2, (), ())


def test_replay_lists_a_change_the_decree_does_not_explain() -> None:
    after = [OTHER[:3] + ("5",) + OTHER[4:], FRACTION[:3] + ("Ex.",) + FRACTION[4:], NICO[:3] + ("Ex.",) + NICO[4:]]
    result = replay_decree(DECREE, "2026-10-13", "before", "after", releases(after))
    assert [(item.code, item.field, item.expected, item.observed) for item in result.unexplained] == [("01011001", "igi", "Ex.", "5")]


def test_replay_lists_a_release_that_did_not_apply_the_decree() -> None:
    result = replay_decree(DECREE, "2026-10-13", "before", "after", releases([OTHER, FRACTION, NICO]))
    assert {item.code for item in result.unexplained} == {"98030001", "9803000100"}


def test_replay_report_marks_decrees_without_a_previous_release() -> None:
    after = [OTHER, FRACTION[:3] + ("Ex.",) + FRACTION[4:], NICO[:3] + ("Ex.",) + NICO[4:]]
    text = render_replay(lambda tag: releases(after)("before" if tag == "data-2026.10.12" else "after"))
    assert text.count("no se puede reproducir") == 2
    assert f"| {DECREE} | `data-2026.10.12` → `data-2026.10.19` | 2 | 2 | 0 | 0 |" in text


def test_committed_report_lists_the_entry_into_force_of_every_decree() -> None:
    text = Path("docs/research/decree-snapshot-check.md").read_text(encoding="utf-8")
    assert "| LIGIE_2022_tarifa16_13oct26.pdf | 2026-10-13 | 2026-10-14 | 2031-10-14 |" in text
    assert text.count("| sí |") == len(FIXTURES)


def test_replay_stops_after_a_temporary_rate_expires_instead_of_guessing_the_next_rate() -> None:
    snapshots = {"before": (date(2026, 10, 12), [OTHER, FRACTION, NICO]), "after": (date(2031, 10, 14), [OTHER, FRACTION, NICO])}
    with pytest.raises(ValueError, match="temporary rate ended on 2031-10-14"):
        replay_decree(DECREE, "2026-10-13", "before", "after", lambda tag: snapshots[tag])
