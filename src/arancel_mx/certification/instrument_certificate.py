"""Canonical instrument-level certification artifact and independent shadow verifier.

The builder serializes hash-bound identity for one official instrument. The
verifier re-reads evidence, recomputes hashes and discovery predicates, and
never trusts a publishable flag from the builder. SIDOF editions must carry a
PDF whose detached signature and pinned Banxico/SAT chain can be checked.
That integrity check is not DOF signature authenticity, signer authorization,
revocation, or an independent signing time. Discovery must also close for the
window: catalog editions, verified indexes, SIDOF captures, and candidate
dispositions. The verifier re-extracts tariff operations from the bound PDF,
replays them against a pinned legal baseline, and reconciles the result
against an independently prepared reference. A blocked row rejects the whole
instrument. This module does not authorize publication or change legal
certification status.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping, Sequence
from urllib.parse import urlsplit

import duckdb
import pymupdf

from arancel_mx.certification.dof_signature import inspect_signed_edition_pdf
from arancel_mx.certification.legal_shadow import (
    verify_discovery_coverage,
    verify_edition_catalog_coverage,
)
from arancel_mx.parsers.legal_operations import OPERATION_KINDS, create_operation
from arancel_mx.parsers.legal_tariff_operations import extract_tariff_operations
from arancel_mx.pipeline.legal_field_reconciliation import reconcile_projected_fields
from arancel_mx.pipeline.legal_nico_reconciliation import reconcile_inherited_nico
from arancel_mx.pipeline.legal_replay import (
    apply_shadow_operations,
    initialize_shadow_schema,
    shadow_state_sha256,
)
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from arancel_mx.sources.sidof_note import (
    SIDOF_NOTE_EVIDENCE_SEPARATOR,
    read_verified_sidof_note,
    sidof_edition,
)

ARTIFACT_SCHEMA_VERSION = "1"
PARSER_VERSION = "legal_operations.v1"
OPERATION_SCHEMA_VERSION = "legal_operation.v1"
SHADOW_REPLAY_KINDS = frozenset({"UPDATE_IGI", "UPDATE_IGE", "UPDATE_DESCRIPTION", "UPDATE_UNIT"})
SIGNATURE_UNVERIFIED_REASON = (
    "HTTPS, official hostname and SHA-256 identify captured bytes; they do not "
    "prove DOF signature authenticity, signer authorization, revocation status, "
    "or independent signing time."
)
SIGNATURE_NOT_APPLICABLE_REASON = (
    "No SIDOF signed-edition URL is bound to this instrument. HTTPS, hostname "
    "and SHA-256 still do not prove official signature authenticity."
)
OFFICIAL_HOSTS = frozenset({
    "dof.gob.mx",
    "sidof.segob.gob.mx",
    "sidofqa.segob.gob.mx",
    "www.diputados.gob.mx",
})
EDITION_NAMES = frozenset({"Matutina", "Vespertina", "Extraordinaria"})
DISPOSITIONS = frozenset({"operations", "no_change", "blocked"})
DOCUMENT_ROLES = frozenset({"edition_pdf", "source_pdf", "sidof_note_html", "dof_index_html"})
ARTIFACT_FIELDS = (
    "artifact_schema_version",
    "artifact_id",
    "mode",
    "instrument_id",
    "note_id",
    "edition_id",
    "edition_name",
    "published_at",
    "effective_from",
    "effective_to",
    "source_urls",
    "source_documents",
    "tariff_scope",
    "parser_version",
    "schema_version",
    "baseline",
    "operations",
    "disposition",
    "blocked_reason",
    "discovery_window",
    "discovery_report_sha256",
    "instrument_review_sha256",
    "signature_authenticity",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ARTIFACT_ID = re.compile(r"^ic-[0-9a-f]{64}$")
_OPERATION_FIELDS = (
    "operation_id", "instrument_id", "note_id", "sha256", "source_url", "page",
    "article", "evidence", "kind", "code", "scope", "before", "after",
    "published_at", "effective_from", "effective_to", "dependencies",
)


def canonical_json(value: object) -> bytes:
    """Serialize a JSON value with deterministic key order and no extra whitespace."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_json(value: object) -> str:
    return sha256_bytes(canonical_json(value))


def _require_mapping(value: object, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be an object")
    return value


def _closed_keys(value: Mapping[str, Any], expected: Iterable[str], label: str) -> None:
    expected_keys = set(expected)
    extra = sorted(set(value) - expected_keys)
    missing = sorted(expected_keys - set(value))
    if extra:
        raise ValueError(f"{label} has unknown fields: {', '.join(extra)}")
    if missing:
        raise ValueError(f"{label} is missing fields: {', '.join(missing)}")


def _iso_date(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO calendar date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO calendar date") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field} must be an ISO calendar date")
    return value


def _positive_int(value: object, field: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def _nonempty_str(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field} must be a non-empty canonical string")
    return value


def _sha256(value: object, field: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _official_https_url(value: object, field: str) -> str:
    url = _nonempty_str(value, field)
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in OFFICIAL_HOSTS
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError(f"{field} must be an official HTTPS URL without credentials")
    return url


def _read_evidence(evidence_dir: Path, digest: str) -> bytes:
    path = evidence_dir / digest
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"missing evidence: {digest}") from exc
    if sha256_bytes(content) != digest:
        raise ValueError(f"tampered source: {digest}")
    return content


def _canonical_operations(operations: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    canonical: list[dict[str, Any]] = []
    seen: set[str] = set()
    for record in operations:
        payload = dict(_require_mapping(record, "operation"))
        _closed_keys(payload, _OPERATION_FIELDS, "operation")
        dependencies = payload.pop("dependencies")
        operation_id = payload.pop("operation_id")
        if not isinstance(dependencies, list) or any(not isinstance(item, str) or not item for item in dependencies):
            raise ValueError("operation dependencies must be a list of non-empty IDs")
        operation = create_operation(**payload, dependencies=tuple(dependencies))
        if operation.operation_id != operation_id:
            raise ValueError("operation ID does not match the canonical legal record")
        if operation.operation_id in seen:
            raise ValueError(f"duplicate operation ID: {operation.operation_id}")
        seen.add(operation.operation_id)
        canonical.append(operation.to_dict())
    canonical.sort(key=lambda item: item["operation_id"])
    return canonical


def _signature_record(*, source_urls: Iterable[str]) -> dict[str, str]:
    signed_edition = any(sidof_edition(url) is not None for url in source_urls)
    if signed_edition:
        return {"status": "unverified", "reason": SIGNATURE_UNVERIFIED_REASON}
    return {"status": "not_applicable", "reason": SIGNATURE_NOT_APPLICABLE_REASON}


def canonical_instrument_review(instrument_review: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    records = [dict(_require_mapping(item, "instrument review")) for item in instrument_review]
    return sorted(records, key=lambda item: (item.get("note_id") is None, item.get("note_id"), canonical_json(item)))


def _artifact_payload(artifact: Mapping[str, Any]) -> dict[str, Any]:
    return {key: artifact[key] for key in ARTIFACT_FIELDS if key != "artifact_id"}


def artifact_id_for(artifact: Mapping[str, Any]) -> str:
    return "ic-" + sha256_json(_artifact_payload(artifact))


def validate_instrument_artifact(artifact: object) -> dict[str, Any]:
    """Validate the closed artifact schema and recompute its identity."""
    payload = dict(_require_mapping(artifact, "instrument certification artifact"))
    if "publishable" in payload or "release_gate_passed" in payload:
        raise ValueError("instrument certification artifact must not carry a publication boolean")
    _closed_keys(payload, ARTIFACT_FIELDS, "instrument certification artifact")
    if payload["artifact_schema_version"] != ARTIFACT_SCHEMA_VERSION:
        raise ValueError("unsupported instrument certification schema version")
    if payload["mode"] != "shadow":
        raise ValueError("instrument certification artifact must remain in shadow mode")
    if not isinstance(payload["artifact_id"], str) or _ARTIFACT_ID.fullmatch(payload["artifact_id"]) is None:
        raise ValueError("artifact_id must be ic- followed by a SHA-256 digest")
    _nonempty_str(payload["instrument_id"], "instrument_id")
    _positive_int(payload["note_id"], "note_id")
    _positive_int(payload["edition_id"], "edition_id")
    if payload["edition_name"] not in EDITION_NAMES:
        raise ValueError("edition_name must be an official DOF edition name")
    published_at = _iso_date(payload["published_at"], "published_at")
    effective_from = _iso_date(payload["effective_from"], "effective_from")
    effective_to = payload["effective_to"]
    if effective_to is not None:
        effective_to = _iso_date(effective_to, "effective_to")
        if effective_to <= effective_from:
            raise ValueError("effective_to is exclusive and must be after effective_from")
    source_urls = payload["source_urls"]
    if not isinstance(source_urls, list) or not source_urls:
        raise ValueError("source_urls must be a non-empty list")
    canonical_urls = [_official_https_url(url, "source_urls") for url in source_urls]
    if canonical_urls != sorted(set(canonical_urls)):
        raise ValueError("source_urls must be unique and sorted")
    documents = payload["source_documents"]
    if not isinstance(documents, list) or not documents:
        raise ValueError("source_documents must be a non-empty list")
    seen_docs: set[tuple[str, str, str]] = set()
    canonical_docs = []
    for document in documents:
        item = dict(_require_mapping(document, "source document"))
        _closed_keys(item, ("role", "url", "sha256"), "source document")
        if item["role"] not in DOCUMENT_ROLES:
            raise ValueError("unsupported source document role")
        url = _official_https_url(item["url"], "source document url")
        digest = _sha256(item["sha256"], "source document sha256")
        key = (item["role"], url, digest)
        if key in seen_docs:
            raise ValueError("duplicate source document")
        seen_docs.add(key)
        canonical_docs.append({"role": item["role"], "url": url, "sha256": digest})
    if canonical_docs != sorted(canonical_docs, key=lambda item: (item["role"], item["url"], item["sha256"])):
        raise ValueError("source_documents must be sorted")
    scope = payload["tariff_scope"]
    if not isinstance(scope, list) or any(not isinstance(code, str) or not code.strip() or code != code.strip() for code in scope):
        raise ValueError("tariff_scope must be a list of canonical tariff codes")
    if scope != sorted(set(scope)):
        raise ValueError("tariff_scope must be unique and sorted")
    if payload["disposition"] != "blocked" and not scope:
        raise ValueError("tariff_scope must be a non-empty list")
    if payload["parser_version"] != PARSER_VERSION:
        raise ValueError("parser_version does not match the verifier")
    if payload["schema_version"] != OPERATION_SCHEMA_VERSION:
        raise ValueError("schema_version does not match the verifier")
    baseline = dict(_require_mapping(payload["baseline"], "baseline"))
    _closed_keys(baseline, ("release_id", "sha256"), "baseline")
    _nonempty_str(baseline["release_id"], "baseline.release_id")
    _sha256(baseline["sha256"], "baseline.sha256")
    operations = payload["operations"]
    if not isinstance(operations, list):
        raise ValueError("operations must be a list")
    canonical_operations = _canonical_operations(operations)
    if operations != canonical_operations:
        raise ValueError("operations must be canonical and sorted by operation_id")
    disposition = payload["disposition"]
    if disposition not in DISPOSITIONS:
        raise ValueError("unsupported instrument disposition")
    blocked_reason = payload["blocked_reason"]
    if disposition == "blocked":
        _nonempty_str(blocked_reason, "blocked_reason")
        if canonical_operations:
            raise ValueError("blocked instruments cannot carry proposed operations")
    elif blocked_reason is not None:
        raise ValueError("blocked_reason is only valid for a blocked instrument")
    if disposition == "operations" and not canonical_operations:
        raise ValueError("operations disposition requires the exact proposed operations")
    if disposition == "no_change" and canonical_operations:
        raise ValueError("no_change disposition cannot carry proposed operations")
    window = dict(_require_mapping(payload["discovery_window"], "discovery_window"))
    _closed_keys(window, ("start", "end"), "discovery_window")
    start = _iso_date(window["start"], "discovery_window.start")
    end = _iso_date(window["end"], "discovery_window.end")
    if start > end:
        raise ValueError("discovery window starts after it ends")
    _sha256(payload["discovery_report_sha256"], "discovery_report_sha256")
    _sha256(payload["instrument_review_sha256"], "instrument_review_sha256")
    signature = dict(_require_mapping(payload["signature_authenticity"], "signature_authenticity"))
    _closed_keys(signature, ("status", "reason"), "signature_authenticity")
    expected_signature = _signature_record(source_urls=canonical_urls)
    if signature != expected_signature:
        raise ValueError("signature authenticity must remain unverified unless independently proven")
    if payload["artifact_id"] != artifact_id_for(payload):
        raise ValueError("artifact_id does not match the canonical instrument record")
    payload["published_at"] = published_at
    payload["effective_from"] = effective_from
    payload["effective_to"] = effective_to
    payload["source_urls"] = canonical_urls
    payload["source_documents"] = canonical_docs
    payload["operations"] = canonical_operations
    payload["baseline"] = baseline
    payload["discovery_window"] = {"start": start, "end": end}
    payload["signature_authenticity"] = signature
    return payload


def build_instrument_certificate(
    *,
    instrument_id: str,
    note_id: int,
    edition_id: int,
    edition_name: str,
    published_at: str,
    effective_from: str,
    effective_to: str | None,
    source_urls: Iterable[str],
    source_documents: Iterable[Mapping[str, Any]],
    tariff_scope: Iterable[str],
    baseline_release_id: str,
    baseline_sha256: str,
    operations: Iterable[Mapping[str, Any]],
    disposition: str,
    discovery_window: tuple[date, date],
    discovery_report: Mapping[str, Any],
    instrument_review: Iterable[Mapping[str, Any]],
    blocked_reason: str | None = None,
) -> dict[str, Any]:
    """Build the canonical shadow artifact. The result is never publishable."""
    urls = sorted({_official_https_url(url, "source_urls") for url in source_urls})
    documents = []
    for document in source_documents:
        item = dict(_require_mapping(document, "source document"))
        documents.append({
            "role": item.get("role"),
            "url": item.get("url"),
            "sha256": item.get("sha256"),
        })
    documents.sort(key=lambda item: (str(item["role"]), str(item["url"]), str(item["sha256"])))
    artifact = {
        "artifact_schema_version": ARTIFACT_SCHEMA_VERSION,
        "mode": "shadow",
        "instrument_id": instrument_id,
        "note_id": note_id,
        "edition_id": edition_id,
        "edition_name": edition_name,
        "published_at": published_at,
        "effective_from": effective_from,
        "effective_to": effective_to,
        "source_urls": urls,
        "source_documents": documents,
        "tariff_scope": sorted(set(tariff_scope)),
        "parser_version": PARSER_VERSION,
        "schema_version": OPERATION_SCHEMA_VERSION,
        "baseline": {"release_id": baseline_release_id, "sha256": baseline_sha256},
        "operations": _canonical_operations(operations),
        "disposition": disposition,
        "blocked_reason": blocked_reason,
        "discovery_window": {
            "start": discovery_window[0].isoformat(),
            "end": discovery_window[1].isoformat(),
        },
        "discovery_report_sha256": sha256_json(dict(discovery_report)),
        "instrument_review_sha256": sha256_json(canonical_instrument_review(instrument_review)),
        "signature_authenticity": _signature_record(source_urls=urls),
    }
    artifact["artifact_id"] = artifact_id_for(artifact)
    return validate_instrument_artifact(artifact)


def _verify_source_documents(
    artifact: Mapping[str, Any], evidence_dir: Path,
) -> tuple[dict[int, set[tuple[int, str]]], dict[str, Any] | None]:
    documents = {(item["role"], item["sha256"]): item for item in artifact["source_documents"]}
    source_hashes = {item["sha256"] for item in artifact["source_documents"]}
    for digest in source_hashes:
        _read_evidence(evidence_dir, digest)
    signature_integrity = None
    sidof_urls = [url for url in artifact["source_urls"] if sidof_edition(url) is not None]
    if sidof_urls:
        edition_docs = [item for item in artifact["source_documents"] if item["role"] == "edition_pdf"]
        if len(edition_docs) != 1:
            raise ValueError("SIDOF instruments require exactly one signed edition PDF")
        edition_doc = edition_docs[0]
        if edition_doc["url"] not in artifact["source_urls"]:
            raise ValueError("signed edition PDF URL is not bound in source_urls")
        signature_integrity = inspect_signed_edition_pdf(_read_evidence(evidence_dir, edition_doc["sha256"]))
        page_count = signature_integrity["page_count"]
        if any(operation["page"] > page_count for operation in artifact["operations"]):
            raise ValueError("operation page is outside the signed edition")
    verified_editions: dict[int, set[tuple[int, str]]] = {}
    for operation in artifact["operations"]:
        if operation["instrument_id"] != artifact["instrument_id"]:
            raise ValueError("operation instrument_id differs from the certified instrument")
        if operation["note_id"] != artifact["note_id"]:
            raise ValueError("operation note_id differs from the certified instrument")
        if operation["published_at"] != artifact["published_at"]:
            raise ValueError("operation publication date differs from the certified instrument")
        if operation["sha256"] not in source_hashes:
            raise ValueError("operation source hash is not bound in source_documents")
        if operation["source_url"] not in artifact["source_urls"]:
            raise ValueError("operation source URL is not bound in source_urls")
        if operation["kind"] not in OPERATION_KINDS:
            raise ValueError(f"unsupported operation kind: {operation['kind']}")
        if operation["kind"] == "UNKNOWN":
            raise ValueError("UNKNOWN operations block the entire instrument")
        if operation["kind"] not in SHADOW_REPLAY_KINDS:
            raise ValueError(
                f"unsupported legal effect: {operation['kind']} blocks the entire instrument"
            )
        edition = sidof_edition(operation["source_url"])
        if edition is None:
            continue
        edition_id, newsletter = edition
        if int(edition_id) != artifact["edition_id"]:
            raise ValueError("SIDOF edition ID differs from the certified instrument")
        _, _, note_digest = str(operation["evidence"]).rpartition(SIDOF_NOTE_EVIDENCE_SEPARATOR)
        if _SHA256.fullmatch(note_digest) is None:
            raise ValueError("missing SIDOF note evidence digest")
        note_doc = documents.get(("sidof_note_html", note_digest))
        if note_doc is None:
            raise ValueError("missing SIDOF note evidence")
        note = read_verified_sidof_note(
            evidence_dir / note_digest,
            note_digest,
            note_id=artifact["note_id"],
            published_at=artifact["published_at"],
            edition_id=edition_id,
            newsletter=newsletter,
        )
        if note.edition_name != artifact["edition_name"]:
            raise ValueError("SIDOF edition name differs from the certified instrument")
        verified_editions.setdefault(artifact["note_id"], set()).add((note.edition_id, note.edition_name))
    if artifact["disposition"] == "operations":
        operation_codes = sorted({operation["code"] for operation in artifact["operations"]})
        if operation_codes != artifact["tariff_scope"]:
            raise ValueError("partial instrument: tariff scope does not match the proposed operations")
        if any(
            operation["effective_from"] != artifact["effective_from"]
            or operation["effective_to"] != artifact["effective_to"]
            for operation in artifact["operations"]
        ):
            raise ValueError("operation effective dates differ from the certified instrument")
    return verified_editions, signature_integrity


def _pinned_json(path: Path, expected_sha256: str, label: str) -> Any:
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"missing {label}") from exc
    if sha256_bytes(content) != _sha256(expected_sha256, f"expected_{label}_sha256"):
        raise ValueError(f"{label} SHA-256 does not match the independently pinned digest")
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} must be JSON") from exc


def _legal_rows(payload: object, label: str) -> list[dict[str, Any]]:
    if not isinstance(payload, list) or not payload or any(not isinstance(row, dict) for row in payload):
        raise ValueError(f"{label} must be a non-empty JSON array of objects")
    return payload


def _active_duties(rows: list[dict[str, Any]], day: date) -> dict[str, dict[str, str]]:
    active: dict[str, dict[str, str]] = {}
    for row in rows:
        code, field, value = row.get("code"), row.get("field"), row.get("value")
        if not isinstance(code, str) or not isinstance(field, str) or not isinstance(value, str):
            raise ValueError("legal baseline rows need text code, field, and value")
        start = date.fromisoformat(str(row["effective_from"]))
        raw_end = row.get("effective_to")
        end = date.fromisoformat(raw_end) if raw_end is not None else None
        if start <= day and (end is None or day < end):
            duties = active.setdefault(code, {})
            if field in duties:
                raise ValueError(f"overlapping legal baseline for {code}.{field}")
            duties[field] = value
    return active


def _transitory_present(pdf_path: Path, edition_pages: tuple[int, int] | None) -> bool:
    with pymupdf.open(pdf_path) as document:
        first, last = edition_pages if edition_pages is not None else (1, len(document))
        if not 1 <= first <= last <= len(document):
            raise ValueError("PDF page range is outside the source document")
        text = "\n".join(document[index].get_text() for index in range(first - 1, last))
    return "TRANSITORIO" in text.upper()


def _source_pdf(artifact: Mapping[str, Any]) -> dict[str, Any]:
    role = "edition_pdf" if any(sidof_edition(url) is not None for url in artifact["source_urls"]) else "source_pdf"
    documents = [item for item in artifact["source_documents"] if item["role"] == role]
    if len(documents) != 1:
        raise ValueError(f"instrument certification requires exactly one {role}")
    return documents[0]


def _replay_instrument(
    artifact: Mapping[str, Any],
    *,
    evidence_dir: Path,
    legal_baseline: list[dict[str, Any]],
    reference: list[dict[str, Any]],
    effective_as_of: date,
    article: str,
    scope: str,
    edition_pages: tuple[int, int] | None,
    nico_baseline: tuple[Path, str],
    nico_reference: tuple[Path, str],
    tariff_scope: Sequence[str],
) -> dict[str, Any]:
    if artifact["disposition"] == "operations" and effective_as_of < date.fromisoformat(artifact["effective_from"]):
        raise ValueError("shadow replay as-of precedes the instrument effective date")
    if any(operation["article"] != article or operation["scope"] != scope for operation in artifact["operations"]):
        raise ValueError("operation article or scope differs from the independently supplied review inputs")
    source = _source_pdf(artifact)
    note_docs = [item for item in artifact["source_documents"] if item["role"] == "sidof_note_html"]
    extraction = extract_tariff_operations(
        evidence_dir / source["sha256"],
        instrument_id=artifact["instrument_id"],
        note_id=artifact["note_id"],
        source_url=source["url"],
        published_at=artifact["published_at"],
        effective_from=artifact["effective_from"],
        effective_to=artifact["effective_to"],
        article=article,
        scope=scope,
        baseline=_active_duties(legal_baseline, date.fromisoformat(artifact["effective_from"])),
        edition_pages=edition_pages,
        expected_source_sha256=source["sha256"],
        note_html_path=(evidence_dir / note_docs[0]["sha256"]) if note_docs else None,
        expected_note_sha256=note_docs[0]["sha256"] if note_docs else None,
    )
    if not extraction.complete or extraction.blocked:
        raise ValueError("blocked instrument: extraction left an unresolved tariff row")
    extracted_ids = sorted(operation.operation_id for operation in extraction.operations)
    artifact_ids = sorted(operation["operation_id"] for operation in artifact["operations"])
    if extracted_ids != artifact_ids:
        raise ValueError("partial instrument: extracted operations do not match the certified batch")
    if artifact["disposition"] == "operations" and not extracted_ids:
        raise ValueError("operations disposition requires extracted tariff changes")
    if artifact["disposition"] == "no_change" and extracted_ids:
        raise ValueError("no_change disposition cannot carry extracted tariff changes")

    rows = []
    for row in legal_baseline:
        start = date.fromisoformat(str(row["effective_from"]))
        raw_end = row.get("effective_to")
        end = date.fromisoformat(raw_end) if raw_end is not None else None
        rows.append((row["code"], row["field"], row["value"], start, end))
    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.executemany(
            "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, 'baseline')",
            rows,
        )
        replay = apply_shadow_operations(
            connection,
            artifact["operations"],
            effective_as_of=effective_as_of,
            expected_baseline_sha256=shadow_state_sha256(connection),
        )
        observed = connection.execute(
            "SELECT code, field, value, effective_from, effective_to FROM legal_shadow_state"
        ).fetchall()
        nico_report = reconcile_inherited_nico(
            connection,
            artifact["operations"],
            effective_as_of=effective_as_of,
            baseline=nico_baseline,
            reference=nico_reference,
            fractions=tariff_scope,
        )
    comparison = reconcile_projected_fields(
        reference,
        (
            {
                "code": code,
                "field": field,
                "value": value,
                "effective_from": start.isoformat(),
                "effective_to": None if end is None else end.isoformat(),
            }
            for code, field, value, start, end in observed
        ),
    )
    if not comparison.matches:
        raise ValueError("reconciliation failed: replayed fields differ from the pinned reference")
    if not nico_report["matches"]:
        raise ValueError("reconciliation failed: NICO inheritance differs from the pinned snapshots")
    return {
        "extraction_sha256": extraction.source_sha256,
        "extracted_operation_ids": extracted_ids,
        "replay": {
            "applied": replay["applied"],
            "skipped": replay["skipped"],
            "baseline_sha256": replay["baseline_sha256"],
            "result_sha256": replay["result_sha256"],
        },
        "field_reconciliation": {**asdict(comparison), "matches": comparison.matches, "coverage": comparison.coverage},
        "nico_reconciliation": nico_report,
    }


def verify_instrument_certificate(
    artifact: Mapping[str, Any],
    *,
    evidence_dir: Path,
    baseline_path: Path,
    expected_baseline_release_id: str,
    expected_baseline_sha256: str,
    discovery_report: Mapping[str, Any],
    discovery_window: tuple[date, date],
    instrument_review: Iterable[Mapping[str, Any]],
    edition_catalog_sha256: str,
    discovery_ledger: Path,
    legal_baseline_path: Path,
    expected_legal_baseline_sha256: str,
    reference_path: Path,
    expected_reference_sha256: str,
    effective_as_of: date,
    article: str,
    scope: str,
    edition_pages: tuple[int, int] | None = None,
    nico_baseline: tuple[Path, str] | None = None,
    nico_reference: tuple[Path, str] | None = None,
    transitory_effective_from: str | None = None,
    transitory_effective_to: str | None = None,
) -> dict[str, Any]:
    """Independently verify a shadow artifact against hash-bound evidence.

    The verifier recomputes identities and discovery predicates. It ignores any
    publication claim and always reports ``publishable: false``. Discovery must
    close for the whole window: catalog editions, verified indexes, SIDOF
    captures, and candidate dispositions.
    """
    canonical = validate_instrument_artifact(artifact)
    expected_release = _nonempty_str(expected_baseline_release_id, "expected_baseline_release_id")
    expected_digest = _sha256(expected_baseline_sha256, "expected_baseline_sha256")
    try:
        baseline_bytes = baseline_path.read_bytes()
    except OSError as exc:
        raise ValueError("missing baseline evidence") from exc
    observed_baseline = sha256_bytes(baseline_bytes)
    if observed_baseline != expected_digest:
        raise ValueError("baseline SHA-256 does not match the independently pinned baseline")
    if (
        canonical["baseline"]["release_id"] != expected_release
        or canonical["baseline"]["sha256"] != expected_digest
        or observed_baseline != canonical["baseline"]["sha256"]
    ):
        raise ValueError("stale baseline: artifact baseline identity differs from the pinned release")
    review = canonical_instrument_review(instrument_review)
    if sha256_json(dict(discovery_report)) != canonical["discovery_report_sha256"]:
        raise ValueError("discovery report hash does not match the artifact")
    if sha256_json(review) != canonical["instrument_review_sha256"]:
        raise ValueError("instrument review hash does not match the artifact")
    window = (date.fromisoformat(canonical["discovery_window"]["start"]), date.fromisoformat(canonical["discovery_window"]["end"]))
    if window != discovery_window:
        raise ValueError("discovery window differs from the independently supplied window")
    verified_editions, signature_integrity = _verify_source_documents(canonical, evidence_dir)
    coverage = verify_discovery_coverage(
        discovery_report,
        canonical["operations"],
        evidence_dir=evidence_dir,
        verified_editions=verified_editions,
        expected_window=discovery_window,
        reviewed_instruments=review,
    )
    if coverage["unclassified_untitled_notes"]:
        raise ValueError("incomplete discovery: untitled or unresolved notes remain")
    if coverage["candidate_notes_without_operations"] or coverage["candidate_notes_without_review"]:
        raise ValueError("unresolved candidate: a discovered instrument lacks a complete disposition")
    if coverage["candidate_notes_blocked"] or canonical["disposition"] == "blocked":
        raise ValueError("blocked instrument cannot be certified")
    if not coverage["matches"]:
        raise ValueError("incomplete discovery: coverage predicates did not close")
    catalog_pin = _sha256(edition_catalog_sha256, "edition_catalog_sha256")
    recorded_catalog = discovery_report.get("edition_catalog")
    if (
        not isinstance(recorded_catalog, Mapping)
        or recorded_catalog.get("sha256") != catalog_pin
    ):
        raise ValueError("discovery report catalog pin differs from the independently supplied catalog")
    # DiscoveryLedger.read() treats a missing file as an empty chain, which would
    # look like incomplete official coverage after an interrupted run.
    if not discovery_ledger.is_file():
        raise ValueError("missing discovery ledger")
    catalog = verify_edition_catalog_coverage(
        catalog_digest=catalog_pin,
        evidence_dir=evidence_dir,
        ledger=DiscoveryLedger(discovery_ledger),
        window=discovery_window,
        discovery_candidates=discovery_report["candidates"],
        verified_indexes=coverage["verified_index_headings"],
        require_index_coverage=True,
        sidof_captures=discovery_report.get("sidof_day_captures"),
        require_sidof_captures=True,
    )
    coverage["edition_catalog"] = catalog
    coverage["matches"] = coverage["matches"] and catalog["matches"]
    if not catalog["matches"]:
        raise ValueError(
            "incomplete discovery: edition catalog, index, or SIDOF capture coverage did not close"
        )
    if canonical["disposition"] != "operations" and canonical["disposition"] != "no_change":
        raise ValueError("unsupported instrument disposition")
    legal_baseline = _legal_rows(
        _pinned_json(legal_baseline_path, expected_legal_baseline_sha256, "legal baseline"),
        "legal baseline",
    )
    reference = _legal_rows(
        _pinned_json(reference_path, expected_reference_sha256, "reference"),
        "reference",
    )
    baseline_codes = {row.get("code") for row in legal_baseline}
    reference_codes = {row.get("code") for row in reference}
    if any(code not in baseline_codes or code not in reference_codes for code in canonical["tariff_scope"]):
        raise ValueError("tariff scope is not covered by the pinned legal baseline and reference")
    if nico_baseline is None or nico_reference is None:
        raise ValueError("pinned NICO baseline and reference snapshots are required")
    replay = _replay_instrument(
        canonical,
        evidence_dir=evidence_dir,
        legal_baseline=legal_baseline,
        reference=reference,
        effective_as_of=effective_as_of,
        article=_nonempty_str(article, "article"),
        scope=_nonempty_str(scope, "scope"),
        edition_pages=edition_pages,
        nico_baseline=(nico_baseline[0], _sha256(nico_baseline[1], "nico_baseline_sha256")),
        nico_reference=(nico_reference[0], _sha256(nico_reference[1], "nico_reference_sha256")),
        tariff_scope=canonical["tariff_scope"],
    )
    source = _source_pdf(canonical)
    transitory_present = _transitory_present(evidence_dir / source["sha256"], edition_pages)
    if transitory_present:
        if transitory_effective_from is None or (
            canonical["effective_to"] is not None and transitory_effective_to is None
        ):
            raise ValueError("uninterpreted transitory provision blocks the entire instrument")
        if (
            transitory_effective_from != canonical["effective_from"]
            or transitory_effective_to != canonical["effective_to"]
        ):
            raise ValueError("transitory disposition dates differ from the certified instrument")
    elif transitory_effective_from is not None or transitory_effective_to is not None:
        raise ValueError("transitory disposition supplied but no transitory provision was found")
    return {
        "mode": "shadow",
        "artifact_id": canonical["artifact_id"],
        "instrument_id": canonical["instrument_id"],
        "note_id": canonical["note_id"],
        "edition_id": canonical["edition_id"],
        "baseline_release_id": canonical["baseline"]["release_id"],
        "baseline_sha256": canonical["baseline"]["sha256"],
        "discovery_coverage": coverage,
        "shadow_replay": replay,
        "transitory_provisions": {
            "present": transitory_present,
            "interpretation": "unverified" if transitory_present else "not_applicable",
        },
        "operation_dispositions": [
            {
                "operation_id": operation["operation_id"],
                "kind": operation["kind"],
                "disposition": "shadow_replay",
            }
            for operation in canonical["operations"]
        ],
        "signature_authenticity": canonical["signature_authenticity"],
        **({"signature_integrity": signature_integrity} if signature_integrity is not None else {}),
        "shadow_checks_passed": True,
        # Shadow verification never authorizes publication, even when identity checks pass.
        "release_gate_passed": False,
        "publishable": False,
    }
