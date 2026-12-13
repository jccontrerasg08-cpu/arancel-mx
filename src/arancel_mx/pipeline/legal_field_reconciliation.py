from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from typing import Any, Iterable, Mapping, Protocol

_REQUIRED = ("code", "field", "effective_from", "effective_to", "value")


@dataclass(frozen=True, order=True)
class FieldDiscrepancy:
    kind: str
    code: str
    field: str
    effective_from: str
    effective_to: str
    expected: str
    observed: str


@dataclass(frozen=True)
class FieldReconciliation:
    expected_rows: int
    observed_rows: int
    matched_rows: int
    discrepancies: tuple[FieldDiscrepancy, ...]
    expected_sha256: str
    observed_sha256: str

    @property
    def matches(self) -> bool:
        """Whether two non-empty projections match; this is not release authorization."""
        return self.expected_rows > 0 and not self.discrepancies

    @property
    def coverage(self) -> float | None:
        # Keep the denominator explicit; zero expected rows means undefined coverage.
        return self.matched_rows / self.expected_rows if self.expected_rows else None


def _normalise(rows: Iterable[Mapping[str, Any]], label: str) -> dict[tuple[str, str, str, str], str | None]:
    indexed: dict[tuple[str, str, str, str], str | None] = {}
    for position, row in enumerate(rows):
        if not isinstance(row, Mapping):
            raise ValueError(f"{label} row {position} must be a mapping")
        missing = [name for name in _REQUIRED if name not in row]
        if missing:
            raise ValueError(f"{label} row {position} missing fields: {', '.join(missing)}")
        code, field, value = row["code"], row["field"], row["value"]
        if not isinstance(code, str) or not code.strip():
            raise ValueError(f"{label} row {position} has an empty code")
        if not isinstance(field, str) or not field.strip():
            raise ValueError(f"{label} row {position} has an empty field")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{label} row {position} value must be text or null")
        start = date.fromisoformat(str(row["effective_from"])).isoformat()
        raw_end = row["effective_to"]
        try:
            end = date.fromisoformat(str(raw_end)).isoformat() if raw_end is not None else ""
        except ValueError as error:
            raise ValueError(f"{label} row {position} effective_to must be an ISO calendar date or null") from error
        if end and end <= start:
            raise ValueError(f"{label} row {position} has an invalid half-open interval")
        key = (code.strip(), field.strip(), start, end)
        if key in indexed:
            raise ValueError(f"{label} contains duplicate field interval: {key}")
        indexed[key] = value
    by_field: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for code, field, start, end in indexed:
        by_field.setdefault((code, field), []).append((start, end))
    for identity, intervals in by_field.items():
        ordered = sorted(intervals)
        for previous, current in zip(ordered, ordered[1:]):
            previous_end = previous[1]
            if not previous_end or previous_end > current[0]:
                raise ValueError(
                    f"{label} contains overlapping field intervals for {identity[0]}.{identity[1]}"
                )
    return indexed


def reconcile_projected_fields(
    expected_rows: Iterable[Mapping[str, Any]],
    observed_rows: Iterable[Mapping[str, Any]],
) -> FieldReconciliation:
    """Compare explicit projections; omissions never imply repeal or deletion.

    Values are compared literally so Ex., mixed rates, units and descriptions
    are not coerced into numbers or silently normalized.
    """
    expected = _normalise(expected_rows, "expected")
    observed = _normalise(observed_rows, "observed")
    discrepancies: list[FieldDiscrepancy] = []
    matched = 0
    for key in sorted(set(expected) | set(observed)):
        before, after = expected.get(key), observed.get(key)
        if key in expected and key in observed and before == after:
            matched += 1
            continue
        if key not in observed:
            kind = "missing_expected_field"
        elif key not in expected:
            kind = "unexpected_observed_field"
        else:
            kind = "field_value_mismatch"
        discrepancies.append(FieldDiscrepancy(
            kind, key[0], key[1], key[2], key[3],
            "<absent>" if key not in expected else ("<null>" if before is None else before),
            "<absent>" if key not in observed else ("<null>" if after is None else after),
        ))
    def digest(projection: dict[tuple[str, str, str, str], str | None]) -> str:
        canonical = json.dumps(sorted(projection.items()), ensure_ascii=False, separators=(",", ":"))
        return sha256(canonical.encode("utf-8")).hexdigest()

    return FieldReconciliation(
        len(expected), len(observed), matched, tuple(discrepancies), digest(expected), digest(observed)
    )


class _DuckDBRelation(Protocol):
    @property
    def columns(self) -> list[str]: ...

    def fetchall(self) -> list[tuple[Any, ...]]: ...


def _relation_rows(relation: _DuckDBRelation, label: str) -> list[dict[str, Any]]:
    """Materialize a read-only DuckDB relation with an explicit projection."""
    columns = tuple(relation.columns)
    if len(columns) != len(set(columns)):
        raise ValueError(f"{label} DuckDB projection contains duplicate columns")
    missing = [name for name in _REQUIRED if name not in columns]
    if missing:
        raise ValueError(
            f"{label} DuckDB projection missing columns: {', '.join(missing)}"
        )
    return [
        dict(zip(columns, values, strict=True))
        for values in relation.fetchall()
    ]


def reconcile_duckdb_relations(
    expected_relation: _DuckDBRelation,
    observed_relation: _DuckDBRelation,
) -> FieldReconciliation:
    """Reconcile two caller-projected DuckDB relations without mutating either.

    The caller owns snapshot selection and transaction boundaries. Both
    relations must explicitly expose the legal field projection columns,
    including a null effective_to for an open interval.
    """
    return reconcile_projected_fields(
        _relation_rows(expected_relation, "expected"),
        _relation_rows(observed_relation, "observed"),
    )
