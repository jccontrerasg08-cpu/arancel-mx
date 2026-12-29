from __future__ import annotations

from datetime import date
import json
import os
from pathlib import Path

import pytest

from arancel_mx.sources.dof_ledger import DiscoveryEvent, DiscoveryLedger, GENESIS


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


def test_retry_appends_new_evidence_and_latest_outcome_controls_checkpoint(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    ledger.append(day=date(2026, 12, 1), status="complete")
    failed = ledger.append(
        day=date(2026, 12, 2), status="degraded",
        failures=[{"edition": "EXT", "error": "timeout"}],
    )
    recovered = ledger.append(
        day=date(2026, 12, 2), status="complete", editions=["MAT", "EXT"]
    )

    events = ledger.read()
    assert len(events) == 3
    assert recovered.previous_hash == failed.event_hash
    assert events[1].status == "degraded"  # prior evidence is not rewritten
    assert ledger.confirmed_checkpoint() == date(2026, 12, 2)


def test_late_retry_can_be_appended_after_newer_day_without_rewriting_history(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    ledger.append(day=date(2026, 12, 1), status="degraded")
    ledger.append(day=date(2026, 12, 2), status="complete")
    recovered = ledger.append(day=date(2026, 12, 1), status="complete")

    assert recovered.day == "2026-12-01"
    assert len(ledger.read()) == 3
    assert ledger.confirmed_checkpoint() == date(2026, 12, 2)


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


def test_concurrent_appends_preserve_one_valid_hash_chain(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    ledger = DiscoveryLedger(tmp_path / "sidof.jsonl")
    days = [date(2026, 12, day) for day in range(1, 9)]

    with ThreadPoolExecutor(max_workers=4) as executor:
        events = list(executor.map(
            lambda day: ledger.append(day=day, status="complete"),
            days,
        ))

    stored = ledger.read()
    assert len(stored) == len(days)
    assert len({event.event_hash for event in stored}) == len(days)
    assert all(
        current.previous_hash == previous.event_hash
        for previous, current in zip(stored, stored[1:])
    )
    assert {event.event_hash for event in events} == {
        event.event_hash for event in stored
    }


def test_append_does_not_rewrite_existing_event_bytes(tmp_path: Path) -> None:
    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    first_line = path.read_bytes().splitlines(keepends=True)[0]

    ledger.append(day=date(2026, 12, 2), status="complete")

    assert path.read_bytes().splitlines(keepends=True)[0] == first_line


def test_failed_atomic_replace_preserves_previous_ledger_and_allows_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    original = path.read_bytes()

    def fail_replace(source: str, destination: Path) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr("arancel_mx.sources.dof_ledger.os.replace", fail_replace)
    with pytest.raises(OSError, match="simulated replace failure"):
        ledger.append(day=date(2026, 12, 2), status="complete")

    assert path.read_bytes() == original
    assert ledger.confirmed_checkpoint() == date(2026, 12, 1)
    assert not list(tmp_path.glob(".sidof.jsonl.*.tmp"))

    monkeypatch.undo()
    ledger.append(day=date(2026, 12, 2), status="complete")
    assert ledger.confirmed_checkpoint() == date(2026, 12, 2)
    assert len(ledger.read()) == 2


@pytest.mark.parametrize(
    "note",
    [
        {"cod_nota": 5808256},
        {"cod_nota": 5808256, "title": None},
        {"cod_nota": 5808256, "title": ""},
        {"cod_nota": 5808256, "title": "   "},
    ],
)
def test_complete_event_rejects_missing_or_blank_title_without_index_evidence(note: dict) -> None:
    event = DiscoveryEvent.create(
        day=date(2026, 12, 19),
        status="complete",
        editions=["MAT"],
        notes=[note],
        failures=[],
        previous_hash=GENESIS,
    )

    assert event.is_complete is False


def test_complete_event_accepts_missing_title_with_verified_index_evidence() -> None:
    event = DiscoveryEvent.create(
        day=date(2026, 12, 19),
        status="complete",
        editions=["MAT"],
        notes=[
            {
                "cod_nota": 5808256,
                "title": None,
                "index_heading": {
                    "url": "https://dof.gob.mx/index.php?year=2026&month=12&day=19&edicion=MAT",
                    "sha256": "a" * 64,
                },
            }
        ],
        failures=[],
        previous_hash=GENESIS,
    )

    assert event.is_complete is True


def test_append_keeps_the_ledger_permissions(tmp_path):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    previous = os.umask(0o027)
    try:
        ledger.append(day=date(2026, 12, 1), status="complete")
    finally:
        os.umask(previous)
    assert (tmp_path / "ledger.jsonl").stat().st_mode & 0o777 == 0o640
    (tmp_path / "ledger.jsonl").chmod(0o644)
    ledger.append(day=date(2026, 12, 2), status="complete")
    assert (tmp_path / "ledger.jsonl").stat().st_mode & 0o777 == 0o644


def test_merge_extension_appends_verified_events_atomically(tmp_path: Path) -> None:
    durable_path = tmp_path / "durable.jsonl"
    incoming_path = tmp_path / "incoming.jsonl"
    durable = DiscoveryLedger(durable_path)
    durable.append(day=date(2026, 12, 1), status="complete")
    incoming = DiscoveryLedger(incoming_path)
    incoming.append(day=date(2026, 12, 1), status="complete")
    incoming.append(day=date(2026, 12, 2), status="degraded", failures=[{"error": "timeout"}])

    assert durable.merge_extension(incoming_path) == 1
    assert [event.event_hash for event in durable.read()] == [
        event.event_hash for event in incoming.read()
    ]
    assert durable.confirmed_checkpoint() == date(2026, 12, 1)


def test_merge_extension_is_idempotent_for_the_same_snapshot(tmp_path: Path) -> None:
    durable_path = tmp_path / "durable.jsonl"
    incoming_path = tmp_path / "incoming.jsonl"
    durable = DiscoveryLedger(durable_path)
    durable.append(day=date(2026, 12, 1), status="complete")
    incoming = DiscoveryLedger(incoming_path)
    incoming.append(day=date(2026, 12, 1), status="complete")
    before = durable_path.read_bytes()

    assert durable.merge_extension(incoming_path) == 0
    assert durable_path.read_bytes() == before


def test_merge_extension_rejects_truncated_snapshot_without_mutation(tmp_path: Path) -> None:
    durable_path = tmp_path / "durable.jsonl"
    incoming_path = tmp_path / "incoming.jsonl"
    durable = DiscoveryLedger(durable_path)
    durable.append(day=date(2026, 12, 1), status="complete")
    durable.append(day=date(2026, 12, 2), status="complete")
    incoming = DiscoveryLedger(incoming_path)
    incoming.append(day=date(2026, 12, 1), status="complete")
    before = durable_path.read_bytes()

    with pytest.raises(ValueError, match="truncate"):
        durable.merge_extension(incoming_path)
    assert durable_path.read_bytes() == before


def test_merge_extension_rejects_divergent_hash_chain_without_mutation(tmp_path: Path) -> None:
    durable_path = tmp_path / "durable.jsonl"
    incoming_path = tmp_path / "incoming.jsonl"
    durable = DiscoveryLedger(durable_path)
    durable.append(day=date(2026, 12, 1), status="complete")
    incoming = DiscoveryLedger(incoming_path)
    incoming.append(day=date(2026, 12, 1), status="degraded", failures=[{"error": "different"}])
    before = durable_path.read_bytes()

    with pytest.raises(ValueError, match="does not extend"):
        durable.merge_extension(incoming_path)
    assert durable_path.read_bytes() == before


def test_merge_extension_rejects_tampered_incoming_snapshot(tmp_path: Path) -> None:
    durable_path = tmp_path / "durable.jsonl"
    incoming_path = tmp_path / "incoming.jsonl"
    durable = DiscoveryLedger(durable_path)
    durable.append(day=date(2026, 12, 1), status="complete")
    incoming = DiscoveryLedger(incoming_path)
    incoming.append(day=date(2026, 12, 1), status="complete")
    incoming.append(day=date(2026, 12, 2), status="complete")
    lines = incoming_path.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[1])
    record["status"] = "failed"
    lines[1] = json.dumps(record)
    incoming_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="event hash mismatch"):
        durable.merge_extension(incoming_path)
    assert len(durable.read()) == 1


def test_merge_extension_rejects_same_input_and_destination(tmp_path: Path) -> None:
    path = tmp_path / "ledger.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")

    with pytest.raises(ValueError, match="must be different"):
        ledger.merge_extension(path)

def test_ledger_rejects_unhashed_unknown_record_fields(tmp_path: Path) -> None:
    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    record = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    record["unhashed_metadata"] = "must not be silently accepted"
    path.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="versioned ledger schema"):
        ledger.read()


def test_ledger_rejects_noncanonical_date_even_with_matching_event_hash(tmp_path: Path) -> None:
    import hashlib

    path = tmp_path / "sidof.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    record = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    record["day"] = "20261201"
    payload = {key: value for key, value in record.items() if key != "event_hash"}
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    record["event_hash"] = hashlib.sha256(canonical).hexdigest()
    path.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="canonical ISO date"):
        ledger.read()



def test_new_events_include_an_explicit_supported_schema_version(tmp_path: Path) -> None:
    path = tmp_path / "versioned.jsonl"
    ledger = DiscoveryLedger(path)

    event = ledger.append(day=date(2026, 12, 3), status="complete")

    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["schema_version"] == 1
    assert event.schema_version == 1
    assert ledger.read()[0].schema_version == 1


def test_legacy_unversioned_events_remain_readable_and_can_be_extended(tmp_path: Path) -> None:
    import hashlib

    path = tmp_path / "legacy.jsonl"
    payload = {
        "day": "2026-12-01",
        "status": "complete",
        "editions": ["MAT"],
        "notes": [],
        "failures": [],
        "previous_hash": GENESIS,
    }
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    legacy_hash = hashlib.sha256(canonical).hexdigest()
    path.write_text(
        json.dumps({**payload, "event_hash": legacy_hash}, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    ledger = DiscoveryLedger(path)

    legacy_events = ledger.read()
    assert len(legacy_events) == 1
    assert legacy_events[0].schema_version == 0

    appended = ledger.append(day=date(2026, 12, 2), status="complete")
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert records[0]["event_hash"] == legacy_hash
    assert "schema_version" not in records[0]
    assert records[1]["schema_version"] == 1
    assert appended.previous_hash == legacy_hash
    assert ledger.confirmed_checkpoint() == date(2026, 12, 2)


@pytest.mark.parametrize("unsupported", [2, -1, True, "1"])
def test_ledger_rejects_unsupported_schema_versions(
    tmp_path: Path, unsupported: object
) -> None:
    path = tmp_path / "unsupported.jsonl"
    ledger = DiscoveryLedger(path)
    ledger.append(day=date(2026, 12, 1), status="complete")
    record = json.loads(path.read_text(encoding="utf-8"))
    record["schema_version"] = unsupported
    path.write_text(json.dumps(record, sort_keys=True) + "\\n", encoding="utf-8")

    with pytest.raises(ValueError, match="unsupported ledger schema version"):
        ledger.read()
