from datetime import date

import pytest

from arancel_mx.parsers.decrees import DecreeRow
from arancel_mx.pipeline.dof_confirm import corroborate, explicit_window

TEXT = ("Artículo Único. Se modifica la Tarifa. 0101.21.01 Caballos Cbza 10 Ex. "
        "TRANSITORIO ÚNICO.- El presente Decreto entra en vigor el día siguiente al de su publicación.")


def test_decree_requires_unconditional_scope():
    day = date(2026, 12, 31)
    assert explicit_window(TEXT, day).start == date(2027, 1, 1)
    for condition in ("Salvo las mercancías", "Cupo", "Cuota compensatoria", "Se suprimen"):
        assert explicit_window(condition + " " + TEXT, day) is None


def test_both_duties_unit_and_description_must_match_snice():
    rows = [DecreeRow("01012101", "Caballos", "Cbza", "10", "Ex.")]
    fractions = [{"code": "01012101", "description": "Caballos"}]
    rate = {"code": "01012101", "unit_name": "Cbza", "igi_text": "10", "ige_text": "Ex."}
    assert corroborate(rows, fractions, [rate], TEXT) == {"01012101": ("10", "Ex.")}
    for field in ("igi_text", "ige_text", "unit_name", "code"):
        with pytest.raises(ValueError):
            corroborate(rows, fractions, [{**rate, field: "other"}], TEXT)
    with pytest.raises(ValueError):
        corroborate(rows, fractions, [rate], TEXT + " 0101.21.02")


def test_new_table_only_confirms_independent_rates_within_its_window(monkeypatch):
    from types import SimpleNamespace

    from arancel_mx.pipeline.dof_confirm import confirmed_registry
    from arancel_mx.pipeline.rate_validity import load_registry, rate_validity

    source = SimpleNamespace(capture=SimpleNamespace(path="table.pdf", sha256="a" * 64),
                             title="Decreto", source_document={"published_at": date(2026, 12, 31)},
                             fetched=SimpleNamespace(final_url="https://www.diputados.gob.mx/test.pdf"))
    table = {"start": date(2027, 1, 1), "last": date(2027, 2, 1), "source": source, "text": TEXT}
    monkeypatch.setattr("arancel_mx.parsers.decrees.parse_decree_rows",
                        lambda path: [DecreeRow("01012101", "Caballos", "Cbza", "10", "Ex.")])
    registry = load_registry()
    fractions = [{"code": "01012101", "description": "Caballos"}]
    rates = [{"code": "01012101", "unit_name": "Cbza", "igi_text": "10", "ige_text": "Ex."}]
    assert confirmed_registry(registry, table, date(2026, 12, 31), fractions, rates) is registry
    active = confirmed_registry(registry, table, date(2027, 1, 1), fractions, rates)
    decision = rate_validity(active, "01012101", "10", "Ex.", date(2027, 1, 1))
    assert decision.instrument_id == "dof-" + "a" * 16
    assert confirmed_registry(registry, table, date(2027, 2, 2), fractions, rates) is registry

    from dataclasses import replace

    partial = replace(registry, unmodeled={"01012101": ("staged",)})
    for dates in ({}, {"staged": date(2026, 12, 31)}, {"staged": date(2027, 1, 1)}):
        with pytest.raises(ValueError, match="Unresolved tariff history"):
            confirmed_registry(replace(partial, unmodeled_dof_dates=dates),
                               table, date(2027, 1, 1), fractions, rates)
    earlier = replace(partial, unmodeled_dof_dates={"staged": date(2026, 12, 30)})
    active = confirmed_registry(earlier, table, date(2027, 1, 1), fractions, rates)
    decision = rate_validity(active, "01012101", "10", "Ex.", date(2027, 1, 1))
    assert decision.rate_effective_from == date(2027, 1, 1)
    assert decision.rate_effective_to == date(2027, 2, 1)
    assert active.unmodeled == earlier.unmodeled


def test_ambiguous_or_incomplete_evidence_requires_review():
    rows = [DecreeRow("01012101", "Caballos", "Cbza", "10", "Ex.")]
    fractions = [{"code": "01012101", "description": "Caballos"}]
    rates = [{"code": "01012101", "unit_name": "Cbza", "igi_text": "10", "ige_text": "Ex."}]
    for codes, duties in ((fractions * 2, rates), (fractions, rates * 2)):
        with pytest.raises(ValueError, match="Duplicate SNICE"):
            corroborate(rows, codes, duties, TEXT)
    for missed in ("01012102", "0101 21 02", "0101.2102"):
        with pytest.raises(ValueError, match="coverage"):
            corroborate(rows, fractions, rates, TEXT + " " + missed)
    for restriction in ("Cuotas compensatorias", "A excepción de", "Originarias de"):
        assert explicit_window(restriction + " " + TEXT, date(2026, 12, 12)) is None
