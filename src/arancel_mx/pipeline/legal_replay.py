"""Transactional, deterministic replay of supported legal field operations.

This is a shadow-mode primitive: it mutates only the caller-provided DuckDB
connection and never publishes or touches production release files.
"""
from __future__ import annotations

from datetime import date
import hashlib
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
    kind = str(operation["kind"])
    if kind not in _FIELD_BY_KIND:
        raise ValueError(f"unsupported operation kind for shadow replay: {kind}")
    code = str(operation["code"]).strip()
    if not code:
        raise ValueError("operation code cannot be empty")
    start = date.fromisoformat(str(operation["effective_from"]))
    end_raw = operation["effective_to"]
    end = date.fromisoformat(str(end_raw)) if end_raw else None
    if end is not None and end <= start:
        raise ValueError("effective_to is exclusive and must be after effective_from")
    digest = str(operation["sha256"])
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("operation sha256 must be a lowercase 64-character digest")
    return kind, code, start, end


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


def apply_shadow_operations(
    connection: Any,
    operations: Iterable[Mapping[str, Any]],
    *,
    effective_as_of: date,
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
    validated.sort(key=lambda item: (item[3], str(item[0]["instrument_id"]), str(item[0]["operation_id"])))

    connection.execute("BEGIN TRANSACTION")
    try:
        initialize_shadow_schema(connection)
        applied: list[str] = []
        skipped: list[str] = []
        for operation, kind, code, start, end in validated:
            operation_id = str(operation["operation_id"])
            payload_hash = _payload_hash(operation)
            existing = connection.execute(
                "SELECT payload_sha256 FROM legal_shadow_operations WHERE operation_id = ?",
                [operation_id],
            ).fetchone()
            if existing:
                if existing[0] != payload_hash:
                    raise ValueError(f"operation_id reused with different payload: {operation_id}")
                skipped.append(operation_id)
                continue
            if start > effective_as_of:
                skipped.append(operation_id)
                continue
            field = _FIELD_BY_KIND[kind]
            if connection.execute(
                """
                SELECT 1 FROM legal_shadow_state
                WHERE code = ? AND field = ? AND effective_from >= ? LIMIT 1
                """,
                [code, field, start],
            ).fetchone():
                raise ValueError(f"out-of-order effective date for {code}.{field}: {start}")
            current = connection.execute(
                """
                SELECT value, effective_from FROM legal_shadow_state
                WHERE code = ? AND field = ? AND effective_from <= ?
                  AND (effective_to IS NULL OR ? < effective_to)
                ORDER BY effective_from DESC LIMIT 1
                """,
                [code, field, start, start],
            ).fetchone()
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
                [code, field, None if operation["after"] is None else str(operation["after"]), start, end, operation_id],
            )
            connection.execute(
                "INSERT INTO legal_shadow_operations VALUES (?, ?, ?)",
                [operation_id, payload_hash, str(operation["instrument_id"])],
            )
            applied.append(operation_id)
        connection.execute("COMMIT")
        return {"applied": applied, "skipped": skipped, "effective_as_of": effective_as_of.isoformat()}
    except Exception:
        connection.execute("ROLLBACK")
        raise
