"""Rehearse a prepared legal batch offline in a fresh, in-memory database."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date
from hashlib import file_digest
import json
from pathlib import Path
import re
from typing import Any, Sequence

import duckdb

from arancel_mx.certification.legal_shadow import (
    deterministic_fingerprint,
    verify_discovery_coverage,
    verify_edition_catalog_coverage,
    verify_shadow_accounting,
)
from arancel_mx.consumer.errors import DatasetIntegrityError
from arancel_mx.parsers.legal_operations import create_operation
from arancel_mx.pipeline.legal_field_reconciliation import reconcile_projected_fields
from arancel_mx.pipeline.legal_nico_reconciliation import reconcile_inherited_nico
from arancel_mx.pipeline.legal_replay import apply_shadow_operations, initialize_shadow_schema, shadow_state_sha256
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from arancel_mx.sources.sidof_note import (
    SIDOF_NOTE_EVIDENCE_SEPARATOR,
    VerifiedSidofNote,
    read_verified_sidof_note,
    sidof_edition,
)


def _read_records(path: Path) -> list[dict[str, Any]]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError(f"{path.name} must contain a JSON array of objects")
    return records


def rehearse(
    *,
    baseline: list[dict[str, Any]],
    operations: list[dict[str, Any]],
    evidence_dir: Path,
    effective_as_of: date,
    reference: list[dict[str, Any]] | None = None,
    discovery_report: dict[str, Any] | None = None,
    discovery_window: tuple[date, date] | None = None,
    edition_catalog: tuple[str, Path] | None = None,
    require_index_coverage: bool = False,
    require_sidof_captures: bool = False,
    instrument_review: list[dict[str, Any]] | None = None,
    nico_snapshots: tuple[tuple[Path, str], tuple[Path, str]] | None = None,
) -> dict[str, Any]:
    """Validate evidence bytes and account for every operation without publishing."""
    if instrument_review is not None and discovery_report is None:
        raise ValueError("instrument review requires a DOF discovery report")
    if discovery_window is not None and discovery_report is None:
        raise ValueError("DOF discovery window requires a DOF discovery report")
    if edition_catalog is not None and discovery_window is None:
        raise ValueError("DOF edition comparison requires an explicit DOF discovery window")
    if require_index_coverage and edition_catalog is None:
        raise ValueError("complete DOF index coverage requires a pinned edition catalog and discovery ledger")
    if require_sidof_captures and edition_catalog is None:
        raise ValueError("daily SIDOF capture verification requires a pinned edition catalog and discovery ledger")
    verified_digests: set[str] = set()
    verified_notes: dict[tuple[str, int, str, str], VerifiedSidofNote] = {}
    verified_editions: dict[int, set[tuple[int, str]]] = {}
    verified_operations: list[dict[str, Any]] = []
    for record in operations:
        values = dict(record)
        operation_id = values.pop("operation_id", None)
        dependencies = values.pop("dependencies", [])
        if not isinstance(dependencies, list):
            raise ValueError("operation dependencies must be a JSON array")
        operation = create_operation(**values, dependencies=tuple(dependencies))
        if operation.operation_id != operation_id:
            raise ValueError("operation ID does not match the canonical legal record")
        digest = operation.sha256
        if digest not in verified_digests:
            evidence = evidence_dir / digest
            try:
                with evidence.open("rb") as handle:
                    actual_digest = file_digest(handle, "sha256").hexdigest()
            except OSError as error:
                raise ValueError(f"cannot read evidence for {operation_id}: {digest}") from error
            if actual_digest != digest:
                raise ValueError(f"evidence SHA-256 mismatch for {operation_id}")
            verified_digests.add(digest)
        edition = sidof_edition(operation.source_url)
        if edition is not None:
            edition_id, newsletter = edition
            _, _, note_digest = operation.evidence.rpartition(SIDOF_NOTE_EVIDENCE_SEPARATOR)
            if not re.fullmatch(r"[0-9a-f]{64}", note_digest):
                raise ValueError(f"missing SIDOF note evidence digest for {operation_id}")
            note_key = (operation.source_url, operation.note_id, operation.published_at, note_digest)
            if note_key not in verified_notes:
                try:
                    verified_notes[note_key] = read_verified_sidof_note(
                        evidence_dir / note_digest, note_digest, note_id=operation.note_id,
                        published_at=operation.published_at, edition_id=edition_id, newsletter=newsletter,
                    )
                except OSError as error:
                    raise ValueError(f"cannot read SIDOF note evidence for {operation_id}: {note_digest}") from error
            note = verified_notes[note_key]
            verified_editions.setdefault(operation.note_id, set()).add((note.edition_id, note.edition_name))
        verified_operations.append(operation.to_dict())

    rows: list[tuple[str, str, str | None, date, date | None]] = []
    for row in baseline:
        code, field, value = row["code"], row["field"], row["value"]
        if not isinstance(code, str) or not code or not isinstance(field, str) or not field:
            raise ValueError("baseline code and field must be non-empty strings")
        if value is not None and not isinstance(value, str):
            raise ValueError("baseline value must be a string or null")
        start = date.fromisoformat(row["effective_from"])
        raw_end = row.get("effective_to")
        end = date.fromisoformat(raw_end) if raw_end is not None else None
        if end is not None and end <= start:
            raise ValueError(f"invalid baseline interval for {code}.{field}")
        rows.append((code, field, value, start, end))
    rows.sort(key=lambda row: (row[0], row[1], row[3]))
    for previous, current in zip(rows, rows[1:], strict=False):
        if previous[:2] == current[:2] and (previous[4] is None or previous[4] > current[3]):
            raise ValueError(f"overlapping baseline intervals for {current[0]}.{current[1]}")

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        if rows:
            connection.executemany(
                "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, 'baseline')",
                rows,
            )
        replay = apply_shadow_operations(
            connection,
            verified_operations,
            effective_as_of=effective_as_of,
            expected_baseline_sha256=shadow_state_sha256(connection),
        )
        field_report = None
        nico_report = None
        if reference is not None:
            columns = ("code", "field", "value", "effective_from", "effective_to")
            observed = connection.execute(
                "SELECT code, field, value, effective_from, effective_to FROM legal_shadow_state"
            ).fetchall()
            comparison = reconcile_projected_fields(
                reference, (dict(zip(columns, row, strict=True)) for row in observed)
            )
            field_report = {**asdict(comparison), "matches": comparison.matches, "coverage": comparison.coverage}
        if nico_snapshots is not None:
            applied = set(replay["applied"])
            nico_report = reconcile_inherited_nico(
                connection,
                [op for op in verified_operations if op["operation_id"] in applied],
                effective_as_of=effective_as_of,
                baseline=nico_snapshots[0],
                reference=nico_snapshots[1],
            )

    applied_ids = set(replay["applied"])
    future_ids = {
        record["operation_id"]
        for record in verified_operations
        if date.fromisoformat(record["effective_from"]) > effective_as_of
    }
    if set(replay["skipped"]) != future_ids or applied_ids & future_ids:
        raise ValueError("unexpected replay state in a fresh database")
    all_ids = {record["operation_id"] for record in verified_operations}
    if applied_ids | future_ids != all_ids:
        raise ValueError("replay did not account for every operation")

    ordered_operations = sorted(verified_operations, key=lambda row: row["operation_id"])
    outcomes = [
        {
            "operation_id": record["operation_id"],
            "sha256": record["sha256"],
            "status": "applied" if record["operation_id"] in applied_ids else "future",
        }
        for record in ordered_operations
    ]
    fingerprint_inputs = {
        "report_schema": 1,
        "effective_as_of": effective_as_of.isoformat(),
        "baseline": rows,
        "operations": ordered_operations,
    }
    if field_report is not None:
        fingerprint_inputs["field_reconciliation"] = field_report
    if nico_report is not None:
        fingerprint_inputs["nico_reconciliation"] = nico_report
    discovery_coverage = (
        verify_discovery_coverage(
            discovery_report, ordered_operations, evidence_dir=evidence_dir, expected_window=discovery_window,
            reviewed_instruments=instrument_review or (), verified_editions=verified_editions,
        )
        if discovery_report is not None else None
    )
    if discovery_coverage is not None and discovery_report is not None:
        if edition_catalog is not None and discovery_window is not None:
            catalog_digest, ledger_path = edition_catalog
            editions = verify_edition_catalog_coverage(
                catalog_digest=catalog_digest, evidence_dir=evidence_dir,
                ledger=DiscoveryLedger(ledger_path), window=discovery_window,
                discovery_candidates=discovery_report["candidates"],
                verified_indexes=discovery_coverage["verified_index_headings"],
                require_index_coverage=require_index_coverage,
                sidof_captures=discovery_report.get("sidof_day_captures"),
                require_sidof_captures=require_sidof_captures,
            )
            discovery_coverage["edition_catalog"] = editions
            discovery_coverage["matches"] = discovery_coverage["matches"] and editions["matches"]
            discovery_coverage["discovery_complete"] = discovery_coverage["discovery_complete"] and editions["matches"]
        fingerprint_inputs["discovery_coverage"] = discovery_coverage
    fingerprint = deterministic_fingerprint(fingerprint_inputs)
    report = verify_shadow_accounting(operations, outcomes, fingerprint=fingerprint)
    return {
        **report,
        "effective_as_of": effective_as_of.isoformat(),
        "operation_outcomes": outcomes,
        "baseline_sha256": replay["baseline_sha256"],
        "result_sha256": replay["result_sha256"],
        **({"field_reconciliation": field_report} if field_report is not None else {}),
        **({"nico_reconciliation": nico_report} if nico_report is not None else {}),
        **({"discovery_coverage": discovery_coverage} if discovery_coverage is not None else {}),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--operations", type=Path, required=True)
    parser.add_argument("--reference", type=Path, help="Independently prepared legal field intervals")
    parser.add_argument("--discovery-report", type=Path, help="DOF watcher results for the shadow batch")
    parser.add_argument(
        "--discovery-window", nargs=2, type=date.fromisoformat, metavar=("START", "END"),
        help="Inclusive dates required for a matching DOF discovery coverage result",
    )
    parser.add_argument("--instrument-review", type=Path, help="Reviewed exact operation IDs by DOF note")
    parser.add_argument("--edition-catalog-sha256", help="Pinned DOF edition catalog archived in the evidence directory")
    parser.add_argument("--discovery-ledger", type=Path, help="Ledger produced by the DOF watcher")
    parser.add_argument("--require-index-coverage", action="store_true", help="Require a verified index for each edition")
    parser.add_argument("--require-sidof-captures", action="store_true", help="Require archived SIDOF JSON for each day")
    parser.add_argument(
        "--pending-review-ok", action="store_true",
        help="Exit 0 when discovery is complete even if candidates still wait for review (the report keeps them)",
    )
    parser.add_argument("--nico-baseline", nargs=2, metavar=("DUCKDB", "SHA256"))
    parser.add_argument("--nico-reference", nargs=2, metavar=("DUCKDB", "SHA256"))
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args(argv)
    if bool(args.nico_baseline) != bool(args.nico_reference):
        parser.error("--nico-baseline and --nico-reference must be supplied together")
    if bool(args.edition_catalog_sha256) != bool(args.discovery_ledger):
        parser.error("--edition-catalog-sha256 and --discovery-ledger must be supplied together")
    edition_catalog = (args.edition_catalog_sha256, args.discovery_ledger) if args.edition_catalog_sha256 else None
    discovery_window = (args.discovery_window[0], args.discovery_window[1]) if args.discovery_window else None
    nico_snapshots = None
    if args.nico_baseline:
        nico_snapshots = (
            (Path(args.nico_baseline[0]), args.nico_baseline[1]),
            (Path(args.nico_reference[0]), args.nico_reference[1]),
        )
    try:
        discovery = json.loads(args.discovery_report.read_text(encoding="utf-8")) if args.discovery_report else None
        if args.discovery_report and not isinstance(discovery, dict):
            raise ValueError("DOF discovery report must be a JSON object")
        report = rehearse(
            baseline=_read_records(args.baseline),
            operations=_read_records(args.operations),
            evidence_dir=args.evidence_dir,
            effective_as_of=args.as_of,
            reference=_read_records(args.reference) if args.reference is not None else None,
            discovery_report=discovery,
            discovery_window=discovery_window,
            edition_catalog=edition_catalog,
            require_index_coverage=args.require_index_coverage,
            require_sidof_captures=args.require_sidof_captures,
            instrument_review=_read_records(args.instrument_review) if args.instrument_review is not None else None,
            nico_snapshots=nico_snapshots,
        )
    except (ValueError, TypeError, KeyError, OSError, duckdb.Error, DatasetIntegrityError) as error:
        parser.exit(1, f"shadow rehearsal failed: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    checks = ("field_reconciliation", "discovery_coverage", "nico_reconciliation")
    if args.pending_review_ok and "discovery_coverage" in report:
        # Candidates without review stay listed in the report and keep publishable false; only a gap in discovery fails.
        checks = ("field_reconciliation", "nico_reconciliation")
        if not report["discovery_coverage"]["discovery_complete"]:
            return 1
    return int(any(not report[key]["matches"] for key in checks if key in report))


if __name__ == "__main__":
    raise SystemExit(main())
