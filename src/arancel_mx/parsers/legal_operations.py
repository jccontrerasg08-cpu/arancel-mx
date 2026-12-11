"""Deterministic, evidence-bound legal operation records.

This module defines the strict interchange contract for operations extracted from
official instruments. It does not interpret legal text or publish tariff changes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
from typing import Any, Mapping
from urllib.parse import urlsplit

OPERATION_KINDS = frozenset({
    "CREATE_FRACTION", "DELETE_FRACTION", "UPDATE_IGI", "UPDATE_IGE",
    "UPDATE_DESCRIPTION", "UPDATE_UNIT", "CREATE_NICO", "DELETE_NICO",
    "UPDATE_NICO", "TEMPORARY_RATE", "SCHEDULED_RATE", "REPEAL",
    "CORRIGENDUM", "UNKNOWN",
})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def parse_rate(value: object) -> str:
    """Normalize numeric rates with Decimal while preserving legal text values."""
    if isinstance(value, bool) or value is None:
        raise ValueError("rate must be a numeric or explicit textual value")
    raw = str(value).strip()
    if not raw:
        raise ValueError("rate cannot be empty")
    try:
        number = Decimal(raw.removesuffix("%").strip())
    except InvalidOperation:
        # Specific, mixed, exempt and otherwise non-numeric rates remain literal.
        return raw
    if not number.is_finite():
        raise ValueError("rate must be finite")
    return format(number, "f")


@dataclass(frozen=True)
class LegalOperation:
    operation_id: str
    instrument_id: str
    note_id: int
    sha256: str
    source_url: str
    page: int
    article: str
    evidence: str
    kind: str
    code: str
    scope: str
    before: Any
    after: Any
    published_at: str
    effective_from: str
    effective_to: str | None
    dependencies: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation_id": self.operation_id,
            "instrument_id": self.instrument_id,
            "note_id": self.note_id,
            "sha256": self.sha256,
            "source_url": self.source_url,
            "page": self.page,
            "article": self.article,
            "evidence": self.evidence,
            "kind": self.kind,
            "code": self.code,
            "scope": self.scope,
            "before": self.before,
            "after": self.after,
            "published_at": self.published_at,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "dependencies": list(self.dependencies),
        }


def _date(value: str, field: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO calendar date") from exc


def _canonical(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def create_operation(
    *, instrument_id: str, note_id: int, sha256: str, source_url: str,
    page: int, article: str, evidence: str, kind: str, code: str, scope: str,
    before: Any, after: Any, published_at: str, effective_from: str,
    effective_to: str | None = None, dependencies: tuple[str, ...] = (),
) -> LegalOperation:
    required = {
        "instrument_id": instrument_id, "source_url": source_url, "article": article,
        "evidence": evidence, "code": code, "scope": scope,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required")
    parsed_source = urlsplit(source_url)
    if (
        parsed_source.scheme != "https"
        or not parsed_source.hostname
        or parsed_source.username is not None
        or parsed_source.password is not None
    ):
        raise ValueError("source_url must be an HTTPS URL without embedded credentials")
    if not isinstance(note_id, int) or isinstance(note_id, bool) or note_id <= 0:
        raise ValueError("note_id must be a positive integer")
    if not _SHA256.fullmatch(sha256):
        raise ValueError("sha256 must be a lowercase 64-character digest")
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        raise ValueError("page must be a positive one-based page number")
    if kind not in OPERATION_KINDS:
        raise ValueError(f"unsupported operation kind: {kind}")
    published = _date(published_at, "published_at")
    start = _date(effective_from, "effective_from")
    end = _date(effective_to, "effective_to") if effective_to is not None else None
    if end is not None and end <= start:
        raise ValueError("effective_to is exclusive and must be after effective_from")
    if not isinstance(dependencies, tuple) or any(not isinstance(item, str) or not item for item in dependencies):
        raise ValueError("dependencies must be a tuple of non-empty operation IDs")
    if len(set(dependencies)) != len(dependencies):
        raise ValueError("dependencies must not contain duplicates")
    payload = {
        "instrument_id": instrument_id, "note_id": note_id, "sha256": sha256,
        "source_url": source_url, "page": page, "article": article, "evidence": evidence,
        "kind": kind, "code": code, "scope": scope, "before": before, "after": after,
        "published_at": published.isoformat(), "effective_from": start.isoformat(),
        "effective_to": end.isoformat() if end else None, "dependencies": sorted(dependencies),
    }
    operation_id = "op-" + hashlib.sha256(_canonical(payload)).hexdigest()
    return LegalOperation(
        operation_id=operation_id, instrument_id=instrument_id, note_id=note_id,
        sha256=sha256, source_url=source_url, page=page, article=article,
        evidence=evidence, kind=kind, code=code, scope=scope, before=before,
        after=after, published_at=payload["published_at"],
        effective_from=payload["effective_from"], effective_to=payload["effective_to"],
        dependencies=tuple(payload["dependencies"]),
    )
