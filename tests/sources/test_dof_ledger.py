from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from arancel_mx.sources.dof_ledger import DiscoveryLedger, GENESIS


def test_ledger_appends_hash_chained_events_and_recovers_checkpoint(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "state" / "sidof.jsonl")
    first = ledger.append(day=date(2026, 12, 1), status="complete", editions=["MAT", "EXT"])
    second = ledger.append(day=date(2026, 12, 2), status="complete", editions=["MAT"])
    assert first.previous_hash == GENESIS
    assert second.previous_hash == first.event_hash
    assert ledger.confirmed_checkpoint() == date(2026, 12, 2)
    assert len(ledger.read()) == 2


def test_partial_day_does_not_advance_checkpoint(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    ledger.append(day=date(2026, 12, 1), status="complete")
    ledger.append(day=date(2026, 12, 2), status="degraded", failures=[{"edition": "EXT", "error": "timeout"}])
    assert ledger.confirmed_checkpoint() == date(2026, 12, 1)


def test_missing_day_stops_checkpoint_even_when_later_day_is_complete(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    ledger.append(day=date(2026, 12, 1), status="complete")
    ledger.append(day=date(2026, 12, 3), status="complete")
    assert ledger.confirmed_checkpoint() == date(2026, 12, 1)


def test_duplicate_or_out_of_order_day_is_rejected(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    ledger.append(day=date(2026, 12, 2), status="complete")
    with pytest.raises(ValueError, match="strictly increasing"):
        ledger.append(day=date(2026, 12, 2), status="complete")
    with pytest.raises(ValueError, match="strictly increasing"):
        ledger.append(day=date(2026, 12, 1), status="complete")


def test_tampered_record_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete", notes=[{"cod_nota": 123, "sha256": "abc"}])
    record = json.loads(path.read_text(encoding="utf-8"))
    record["notes"][0]["sha256"] = "tampered"
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="event hash mismatch"):
        ledger.read()


def test_recovery_rejects_broken_hash_chain(tmp_path: Path) -> None:
    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    record = json.loads(path.read_text(encoding="utf-8"))
    record["previous_hash"] = "f" * 64
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="broken hash-chain"):
        ledger.read()
