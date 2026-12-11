from datetime import date
from hashlib import sha256
from shutil import copytree

import pytest

from arancel_mx.sources.dof_ledger import DiscoveryLedger
from scripts.dof_ledger_snapshot import seal, verify
from scripts.watch_dof import watch


def test_new_runner_restores_failed_day_and_extends_verified_history(tmp_path):
    prior = tmp_path / "prior"
    ledger = DiscoveryLedger(prior / "ledger.jsonl")
    old_day = date(2026, 12, 1)

    def failed_fetch(day):
        raise ConnectionError(f"fixture unavailable for {day}")

    first = watch(failed_fetch, today=old_day, days=1, client=None, ledger=ledger)
    assert first["status"] == "failed"
    seal(prior)

    restored = tmp_path / "restored"
    copytree(prior, restored)
    verify(restored)
    restored_ledger = DiscoveryLedger(restored / "ledger.jsonl")
    second = watch(
        lambda day: {"messageCode": 200, "response": "OK", "NotasMatutinas": []},
        today=date(2026, 12, 10), days=1, client=None, ledger=restored_ledger,
    )
    assert second["days_checked"] == ["2026-12-10", "2026-12-02", "2026-12-01"]
    seal(restored)
    verify(restored)
    events = restored_ledger.read()
    assert events[0].event_hash == ledger.read()[0].event_hash
    assert events[-1].status == "complete"


def test_snapshot_verify_rejects_an_unsealed_change(tmp_path):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    ledger.append(day=date(2026, 12, 10), status="complete")
    seal(tmp_path)
    ledger.append(day=date(2026, 12, 11), status="complete")

    with pytest.raises(ValueError, match="checksum mismatch"):
        verify(tmp_path)


def test_snapshot_verify_rejects_a_corrupted_chain_even_with_a_matching_file_hash(tmp_path):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    ledger.append(day=date(2026, 12, 10), status="complete")
    corrupted = ledger.path.read_bytes().replace(b'"complete"', b'"failed"')
    ledger.path.write_bytes(corrupted)
    (tmp_path / "ledger.sha256").write_text(sha256(corrupted).hexdigest(), encoding="ascii")

    with pytest.raises(ValueError, match="event hash mismatch"):
        verify(tmp_path)


def test_snapshot_seal_rejects_an_empty_ledger(tmp_path):
    (tmp_path / "ledger.jsonl").touch()
    with pytest.raises(ValueError, match="no events"):
        seal(tmp_path)
