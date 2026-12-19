"""Transactional, deterministic replay of supported legal field operations.

This is a shadow-mode primitive: it mutates only the caller-provided DuckDB
connection and never publishes or touches production release files.
"""
from __future__ import annotations

from datetime import date
import hashlib
import heapq
import json
from typing import Any, Iterable, Mapping

_FIELD_BY_KIND = {
    "UPDATE_IGI": "igi",
    "UPDATE_IGE": "ige",
    "UPDATE_DESCRIPTION": "description",
    "UPDATE_UNIT": "unit",
}
_REQUIRED = {
    "operation_id", "instrument_id", "kind", "code", "before", "after",
    "effective_from", "effective_to", "sha256",
}


def _payload_hash(operation: Mapping[str, Any]) -> str:
    canonical = json.dumps(dict(operation), ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _validate(operation: Mapping[str, Any]) -> tuple[str, str, date, date | None]:
    missing = sorted(_REQUIRED - set(operation))
    if missing:
        raise ValueError(f"operation missing required fields: {', '.join(missing)}")
    for identity_field in ("operation_id", "instrument_id"):
        identity = operation[identity_field]
        if not isinstance(identity, str) or not identity.strip() or identity != identity.strip():
            raise ValueError(f"operation {identity_field} must be a non-empty canonical string")
    kind = str(operation["kind"])
    if kind not in _FIELD_BY_KIND:
        raise ValueError(f"unsupported operation kind for shadow replay: {kind}")
    code = operation["code"]
    if not isinstance(code, str) or not code.strip():
        raise ValueError("operation code must be a non-empty string")
    if code != code.strip():
        raise ValueError("operation code must not contain surrounding whitespace")
    start_raw = operation["effective_from"]
    if not isinstance(start_raw, str):
        raise ValueError("operation effective_from must be an ISO calendar date")
    try:
        start = date.fromisoformat(start_raw)
    except ValueError as error:
        raise ValueError("operation effective_from must be an ISO calendar date") from error
    if start.isoformat() != start_raw:
        raise ValueError("operation effective_from must use canonical YYYY-MM-DD form")

    end_raw = operation["effective_to"]
    if end_raw is not None and not isinstance(end_raw, str):
        raise ValueError("operation effective_to must be an ISO calendar date or null")
    try:
        end = date.fromisoformat(end_raw) if end_raw is not None else None
    except ValueError as error:
        raise ValueError("operation effective_to must be an ISO calendar date or null") from error
    if end is not None and end.isoformat() != end_raw:
        raise ValueError("operation effective_to must use canonical YYYY-MM-DD form or null")
    if end is not None and end <= start:
        raise ValueError("effective_to is exclusive and must be after effective_from")
    digest = str(operation["sha256"])
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("operation sha256 must be a lowercase 64-character digest")
    return kind, code, start, end


def _dependencies(operation: Mapping[str, Any]) -> tuple[str, ...]:
    raw = operation.get("dependencies", [])
    if not isinstance(raw, (list, tuple)):
        raise ValueError("operation dependencies must be an array")
    values = tuple(raw)
    if any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in values):
        raise ValueError("operation dependencies must contain non-empty IDs")
    if len(set(values)) != len(values):
        raise ValueError("operation dependencies must not contain duplicates")
    operation_id = str(operation["operation_id"])
    if operation_id in values:
        raise ValueError(f"operation cannot depend on itself: {operation_id}")
    return values


def _dependency_order(
    validated: list[tuple[Mapping[str, Any], str, str, date, date | None]],
    connection: Any,
) -> list[tuple[Mapping[str, Any], str, str, date, date | None]]:
    by_id = {str(item[0]["operation_id"]): item for item in validated}
    existing_dates = {
        str(row[0]): row[1]
        for row in connection.execute(
            "SELECT operation_id, effective_from FROM legal_shadow_state"
        ).fetchall()
    }
    registered = {
        str(row[0])
        for row in connection.execute("SELECT operation_id FROM legal_shadow_operations").fetchall()
    }
    pending: dict[str, set[str]] = {}
    dependents: dict[str, set[str]] = {operation_id: set() for operation_id in by_id}
    for operation_id, item in by_id.items():
        operation, _, _, start, _ = item
        unresolved = set()
        for dependency in _dependencies(operation):
            if dependency in by_id:
                dependency_start = by_id[dependency][3]
                if dependency_start > start:
                    raise ValueError(
                        f"operation effective date precedes dependency: {operation_id} -> {dependency}"
                    )
                unresolved.add(dependency)
                dependents[dependency].add(operation_id)
            elif dependency not in registered:
                raise ValueError(f"missing legal operation dependency: {operation_id} -> {dependency}")
            else:
                persisted_dependency_start = existing_dates.get(dependency)
                if persisted_dependency_start is None:
                    raise ValueError(f"dependency has no applied shadow state: {dependency}")
                if persisted_dependency_start > start:
                    raise ValueError(
                        f"operation effective date precedes dependency: {operation_id} -> {dependency}"
                    )
        pending[operation_id] = unresolved

    def sort_key(operation_id: str) -> tuple[date, str, str]:
        item = by_id[operation_id]
        return item[3], str(item[0]["instrument_id"]), operation_id

    ready = [(sort_key(operation_id), operation_id) for operation_id, deps in pending.items() if not deps]
    heapq.heapify(ready)
    ordered: list[str] = []
    emitted: set[str] = set()
    while ready:
        _, current = heapq.heappop(ready)
        ordered.append(current)
        emitted.add(current)
        for child in dependents[current]:
            pending[child].discard(current)
            if not pending[child] and child not in emitted:
                heapq.heappush(ready, (sort_key(child), child))
    if len(ordered) != len(by_id):
        raise ValueError("cyclic legal operation dependencies")
    return [by_id[operation_id] for operation_id in ordered]


def initialize_shadow_schema(connection: Any) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS legal_shadow_state (
            code VARCHAR NOT NULL,
            field VARCHAR NOT NULL,
            value VARCHAR,
            effective_from DATE NOT NULL,
            effective_to DATE,
            operation_id VARCHAR NOT NULL,
            PRIMARY KEY (code, field, effective_from)
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS legal_shadow_operations (
            operation_id VARCHAR PRIMARY KEY,
            payload_sha256 VARCHAR NOT NULL,
            instrument_id VARCHAR NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS legal_shadow_checkpoint (
            singleton BOOLEAN PRIMARY KEY CHECK (singleton),
            generation BIGINT NOT NULL
        )
    """)
    connection.execute("INSERT INTO legal_shadow_checkpoint VALUES (TRUE, 0) ON CONFLICT DO NOTHING")


def shadow_state_sha256(connection: Any) -> str:
    """Fingerprint the field history and replay ledger of an initialized shadow database."""
    fields = connection.execute(
        """
        SELECT code, field, value, effective_from, effective_to, operation_id
        FROM legal_shadow_state ORDER BY code, field, effective_from
        """
    ).fetchall()
    ledger = connection.execute(
        """
        SELECT operation_id, payload_sha256, instrument_id
        FROM legal_shadow_operations ORDER BY operation_id
        """
    ).fetchall()
    return _payload_hash({"schema": 1, "fields": fields, "ledger": ledger})


def _verify_applied_state(
    connection: Any,
    operation_id: str,
    *,
    code: str,
    field: str,
    value: str | None,
    start: date,
    end: date | None,
) -> None:
    rows = connection.execute(
        """
        SELECT code, field, value, effective_from, effective_to
        FROM legal_shadow_state WHERE operation_id = ? LIMIT 2
        """,
        [operation_id],
    ).fetchall()
    if len(rows) != 1 or rows[0][:4] != (code, field, value, start):
        raise ValueError(f"applied operation state mismatch: {operation_id}")
    actual_end = rows[0][4]
    if actual_end == end:
        return
    # A later applied operation can legitimately shorten the original interval.
    if actual_end is None or actual_end <= start or (end is not None and actual_end > end):
        raise ValueError(f"applied operation state mismatch: {operation_id} has an invalid effective interval")
    successor = connection.execute(
        """
        SELECT 1 FROM legal_shadow_state AS state
        JOIN legal_shadow_operations AS receipt USING (operation_id)
        WHERE state.code = ? AND state.field = ? AND state.effective_from = ?
        """,
        [code, field, actual_end],
    ).fetchone()
    if successor is None:
        raise ValueError(f"applied operation state mismatch: {operation_id} has an unexplained effective end")


def apply_shadow_operations(
    connection: Any,
    operations: Iterable[Mapping[str, Any]],
    *,
    effective_as_of: date,
    expected_baseline_sha256: str | None = None,
) -> dict[str, Any]:
    """Apply supported field updates atomically, enforcing before-values and idempotency."""
    batch = list(operations)
    validated = []
    seen: set[str] = set()
    for operation in batch:
        kind, code, start, end = _validate(operation)
        operation_id = str(operation["operation_id"])
        if not operation_id or operation_id in seen:
            raise ValueError("duplicate or empty operation_id in batch")
        seen.add(operation_id)
        validated.append((operation, kind, code, start, end))
    connection.execute("BEGIN TRANSACTION")
    try:
        initialize_shadow_schema(connection)
        # DuckDB treats overlapping updates to this row as a write conflict,
        # even when the replay batches would modify different tariff fields.
        connection.execute("UPDATE legal_shadow_checkpoint SET generation = generation + 1")
        if expected_baseline_sha256 is not None:
            baseline_sha256 = shadow_state_sha256(connection)
            if baseline_sha256 != expected_baseline_sha256:
                raise ValueError(
                    f"shadow baseline SHA-256 mismatch: expected {expected_baseline_sha256}, "
                    f"found {baseline_sha256}"
                )
        validated = _dependency_order(validated, connection)
        applied: list[str] = []
        skipped: list[str] = []
        for operation, kind, code, start, end in validated:
            operation_id = str(operation["operation_id"])
            field = _FIELD_BY_KIND[kind]
            after = str(operation["after"]) if operation["after"] is not None else None
            canonical = dict(operation)
            if "dependencies" in canonical:
                canonical["dependencies"] = sorted(_dependencies(operation))
            payload_hash = _payload_hash(canonical)
            existing = connection.execute(
                "SELECT payload_sha256 FROM legal_shadow_operations WHERE operation_id = ?",
                [operation_id],
            ).fetchone()
            if existing:
                # Older shadow ledgers may contain the hash of the original input order.
                if existing[0] != payload_hash and existing[0] != _payload_hash(operation):
                    raise ValueError(f"operation_id reused with different payload: {operation_id}")
                _verify_applied_state(
                    connection, operation_id, code=code, field=field, value=after, start=start, end=end,
                )
                skipped.append(operation_id)
                continue
            if start > effective_as_of:
                skipped.append(operation_id)
                continue
            if connection.execute(
                """
                SELECT 1 FROM legal_shadow_state
                WHERE code = ? AND field = ? AND effective_from >= ? LIMIT 1
                """,
                [code, field, start],
            ).fetchone():
                raise ValueError(f"out-of-order effective date for {code}.{field}: {start}")
            active_rows = connection.execute(
                """
                SELECT value, effective_from FROM legal_shadow_state
                WHERE code = ? AND field = ? AND effective_from <= ?
                  AND (effective_to IS NULL OR ? < effective_to)
                LIMIT 2
                """,
                [code, field, start, start],
            ).fetchall()
            if len(active_rows) > 1:
                raise ValueError(f"overlapping shadow baseline for {code}.{field} at {start}")
            current = active_rows[0] if active_rows else None
            current_value = current[0] if current else None
            expected_before = (
                str(operation["before"]) if operation["before"] is not None else None
            )
            if current_value != expected_before:
                raise ValueError(
                    f"precondition failed for {code}.{field}: "
                    f"expected {expected_before!r}, found {current_value!r}"
                )
            if current:
                connection.execute(
                    """
                    UPDATE legal_shadow_state SET effective_to = ?
                    WHERE code = ? AND field = ? AND effective_from = ?
                    """,
                    [start, code, field, current[1]],
                )
            connection.execute(
                """
                INSERT INTO legal_shadow_state
                (code, field, value, effective_from, effective_to, operation_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [code, field, after, start, end, operation_id],
            )
            connection.execute(
                "INSERT INTO legal_shadow_operations VALUES (?, ?, ?)",
                [operation_id, payload_hash, str(operation["instrument_id"])],
            )
            applied.append(operation_id)
        result: dict[str, Any] = {
            "applied": applied, "skipped": skipped, "effective_as_of": effective_as_of.isoformat(),
        }
        if expected_baseline_sha256 is not None:
            result["baseline_sha256"] = expected_baseline_sha256
            result["result_sha256"] = shadow_state_sha256(connection)
        connection.execute("COMMIT")
        return result
    except Exception:
        connection.execute("ROLLBACK")
        raise
