from __future__ import annotations

from datetime import date
import importlib.util
import json
from pathlib import Path

from arancel_mx.domain.patterns import FRACTION_COVERAGE
from arancel_mx.pipeline.dof_dates import Window, resolve

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "tests" / "fixtures" / "regex_cases.json").read_text(encoding="utf-8"))["cases"]
_spec = importlib.util.spec_from_file_location("regex_benchmark", ROOT / "scripts" / "regex_benchmark.py")
assert _spec and _spec.loader
benchmark = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(benchmark)


def test_every_case_is_read_exactly_by_the_new_patterns() -> None:
    for case in CASES:
        _, new = benchmark.FAMILIES[case["family"]]
        assert new(case["text"]) == case["expected"], case


def test_real_cases_cite_a_note_and_its_text_hash() -> None:
    real = [c for c in CASES if c["note"] != "sintético"]
    assert len(real) >= 15
    for case in real:
        assert case["note"].isdigit() and len(case["text_sha256"]) == 64 and case["published"]


def test_scores_before_and_after() -> None:
    scores = benchmark.score(CASES)
    for family, versions in scores.items():
        after = versions["después"]
        assert after["falsos_positivos"] == after["faltantes"] == 0, family
        assert after["casos_correctos"] == after["casos"], family
    assert scores["fraction"]["antes"]["falsos_positivos"] == 1  # 080.889.2533.01.00
    assert scores["nico"]["antes"]["faltantes"] == 2
    assert scores["date"]["antes"]["faltantes"] == 4


def test_coverage_pattern_stays_broad_so_doubtful_tables_go_to_review() -> None:
    # Compact and partly separated codes still count, and so do amounts and years:
    # every extra match fails the coverage check and sends the decree to a person.
    assert FRACTION_COVERAGE.findall("01012101 y 0101.21 01") == ["01012101", "0101.21 01"]
    assert FRACTION_COVERAGE.findall("0.01377928 Dls/") == ["01377928"]


def test_entry_into_force_reads_ordinal_first_day() -> None:
    published = date(2025, 12, 29)
    assert resolve(published, "El presente Decreto entrará en vigor el 1o. de enero de 2026.") == Window(date(2026, 1, 1))
    assert resolve(published, "El presente Decreto entrará en vigor el 1.° de enero de 2026.") == Window(date(2026, 1, 1))
    assert resolve(published, "El presente Decreto entrará en vigor el primero de enero de 2026.") == Window(date(2026, 1, 1))
    assert resolve(published, "Entrará en vigor el primero de enero de dos mil veintiséis.") is None
