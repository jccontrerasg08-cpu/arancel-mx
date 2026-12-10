"""Exact snapshot comparison for the legal automation shadow pipeline.

Expected rows must be independently derived from verified legal operations.
This module does not establish legal completeness or authorize publication.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable


@dataclass(frozen=True)
class TariffState:
    code: str
    description: str
    unit: str | None
    igi: str | None
    ige: str | None


@dataclass(frozen=True)
class Difference:
    code: str
    field: str
    expected: str | None
    observed: str | None


def _index(rows: Iterable[TariffState]) -> dict[str, TariffState]:
    result: dict[str, TariffState] = {}
    for row in rows:
        if not re.fullmatch(r"[0-9]{8}|[0-9]{10}", row.code):
            raise ValueError(f"Invalid tariff code: {row.code}")
        if row.code in result:
            raise ValueError(f"Duplicate tariff code: {row.code}")
        if not row.description.strip():
            raise ValueError(f"Missing description: {row.code}")
        result[row.code] = row
    if not result:
        raise ValueError("Empty tariff snapshot")
    return result


def compare_snapshots(
    expected: Iterable[TariffState], observed: Iterable[TariffState]
) -> tuple[Difference, ...]:
    """Return every discrepancy, preserving literal field values."""
    left, right = _index(expected), _index(observed)
    differences: list[Difference] = []
    for code in sorted(left.keys() | right.keys()):
        before, after = left.get(code), right.get(code)
        if before is None:
            differences.append(Difference(code, "presence", None, "present"))
        elif after is None:
            differences.append(Difference(code, "presence", "present", None))
        else:
            for field in ("description", "unit", "igi", "ige"):
                a, b = getattr(before, field), getattr(after, field)
                if a != b:
                    differences.append(Difference(code, field, a, b))
    return tuple(differences)
