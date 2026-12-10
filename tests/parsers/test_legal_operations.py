from __future__ import annotations

from decimal import Decimal

import pytest

from arancel_mx.parsers.legal_operations import create_operation, parse_rate

BASE = {
    "instrument_id": "fixture-decree-001",
    "note_id": 5800977,
    "sha256": "a" * 64,
    "source_url": "https://sidof.segob.gob.mx/notas/5800977",
    "page": 3,
    "article": "Artículo Primero",
    "evidence": "Se modifica la cuota de la fracción indicada.",
    "kind": "UPDATE_IGI",
    "code": "72091601",
    "scope": "general",
    "before": "10",
    "after": "15",
    "published_at": "2026-12-09",
    "effective_from": "2026-12-10",
}


def test_operation_identity_is_deterministic_and_evidence_bound() -> None:
    first = create_operation(**BASE)
    second = create_operation(**BASE)
    changed = create_operation(**{**BASE, "after": "16"})
    assert first.operation_id == second.operation_id
    assert first.operation_id != changed.operation_id
    assert first.to_dict()["sha256"] == "a" * 64


def test_effective_to_is_exclusive_and_must_follow_start() -> None:
    item = create_operation(**{**BASE, "effective_to": "2027-01-01"})
    assert item.effective_to == "2027-01-01"
    with pytest.raises(ValueError, match="exclusive"):
        create_operation(**{**BASE, "effective_to": "2026-12-10"})


@pytest.mark.parametrize("field,value,message", [
    ("sha256", "not-a-digest", "sha256"),
    ("page", 0, "page"),
    ("note_id", -1, "note_id"),
    ("published_at", "09/12/2026", "published_at"),
    ("effective_from", "2026-02-30", "effective_from"),
    ("kind", "INFERRED_RATE", "unsupported operation"),
    ("evidence", "", "evidence"),
])
def test_invalid_or_unsupported_operations_are_rejected(field, value, message) -> None:
    with pytest.raises(ValueError, match=message):
        create_operation(**{**BASE, field: value})


def test_dependencies_are_deduplicated_and_order_independent() -> None:
    one = create_operation(**{**BASE, "dependencies": ("op-b", "op-a")})
    two = create_operation(**{**BASE, "dependencies": ("op-a", "op-b")})
    assert one.operation_id == two.operation_id
    with pytest.raises(ValueError, match="duplicates"):
        create_operation(**{**BASE, "dependencies": ("op-a", "op-a")})


def test_rate_parser_uses_decimal_without_float_rounding() -> None:
    assert parse_rate("12.3400%") == "12.3400"
    assert Decimal(parse_rate("0.1")) + Decimal(parse_rate("0.2")) == Decimal("0.3")
    assert parse_rate("Ex.") == "Ex."
    assert parse_rate("Exento") == "Exento"
    with pytest.raises(ValueError, match="finite"):
        parse_rate("NaN")


@pytest.mark.parametrize("source_url", [
    "http://sidof.segob.gob.mx/notas/5800977",
    "https:///not-a-host",
    "https://user:secret@sidof.segob.gob.mx/notas/5800977",
])
def test_operation_rejects_insecure_or_ambiguous_evidence_urls(source_url: str) -> None:
    with pytest.raises(ValueError, match="source_url"):
        create_operation(**{**BASE, "source_url": source_url})
