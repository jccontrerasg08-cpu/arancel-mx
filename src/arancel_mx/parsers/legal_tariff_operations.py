"""Extract explicitly changed tariff fields into evidence-bound shadow operations.

This adapter does not infer legal scope, effective dates, or missing baseline
values. Callers must provide those facts from an independently reviewed source.
Unknown/new codes and incomplete source rows are returned as blocked items.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit

import pymupdf

from arancel_mx.parsers.decrees import AmbiguousDecreeTable, parse_decree_pages
from arancel_mx.parsers.legal_operations import LegalOperation, create_operation, parse_rate
from arancel_mx.sources.sidof_note import SIDOF_NOTE_EVIDENCE_SEPARATOR, sidof_edition, verify_sidof_note


@dataclass(frozen=True)
class BlockedTariffRow:
    code: str
    reason: str
    evidence: str


@dataclass(frozen=True)
class TariffExtraction:
    # Operations are application-ready only when the entire instrument parsed
    # without blocked rows. Review candidates are retained separately.
    operations: tuple[LegalOperation, ...]
    blocked: tuple[BlockedTariffRow, ...]
    source_sha256: str
    review_operations: tuple[LegalOperation, ...] = ()
    note_sha256: str | None = None

    @property
    def complete(self) -> bool:
        return not self.blocked


def _page_for_code(page_text: Mapping[int, str], code: str) -> int | None:
    dotted = f"{code[:4]}.{code[4:6]}.{code[6:]}"
    matches = [page for page, content in page_text.items() if dotted in content]
    return matches[0] if len(matches) == 1 else None


def extract_tariff_operations(
    pdf_path: Path,
    *,
    instrument_id: str,
    note_id: int,
    source_url: str,
    published_at: str,
    effective_from: str,
    effective_to: str | None,
    article: str,
    scope: str,
    baseline: Mapping[str, Mapping[str, str]],
    edition_pages: tuple[int, int] | None = None,
    expected_source_sha256: str | None = None,
    note_html_path: Path | None = None,
    expected_note_sha256: str | None = None,
) -> TariffExtraction:
    """Compare parsed official tariff rows with a caller-supplied baseline.

    Only explicit IGI/IGE changes for codes present in the baseline become
    operations. A new code, ambiguous PDF page, or missing rate is blocked.
    No baseline or legal date is synthesized here.

    Full SIDOF editions require an independently reviewed, inclusive page range
    (one-based) and expected hashes for the edition PDF and captured note HTML.
    The note must identify its own document and link the requested edition.
    Reviewed pages and signature authorization remain inputs to legal review.

    Application is instrument-atomic: if any row is blocked, no operation is
    returned in `operations`. Extracted candidates remain available only in
    `review_operations` for human review and cannot be passed as a complete
    batch by accidentally consuming the application-ready field.
    """
    if not article.strip() or not scope.strip():
        raise ValueError("article and scope must be explicitly supplied")
    parsed_url = urlsplit(source_url)
    if parsed_url.scheme != "https" or parsed_url.hostname not in {
        "dof.gob.mx", "sidof.segob.gob.mx", "sidofqa.segob.gob.mx", "www.diputados.gob.mx"
    } or parsed_url.username is not None or parsed_url.password is not None:
        raise ValueError("source_url must identify an official DOF, SIDOF, or Diputados HTTPS host")
    edition = sidof_edition(source_url)
    note_digest = None
    if edition is not None:
        edition_id, newsletter = edition
        if edition_pages is None or expected_source_sha256 is None:
            raise ValueError("SIDOF editions require an explicit page range and SHA-256")
        if note_html_path is None or expected_note_sha256 is None:
            raise ValueError("SIDOF editions require captured note HTML and its SHA-256")
        note_digest = verify_sidof_note(
            note_html_path, expected_note_sha256, note_id=note_id, published_at=published_at,
            edition_id=edition_id, newsletter=newsletter,
        )

    pdf = pdf_path.read_bytes()
    digest = hashlib.sha256(pdf).hexdigest()
    if expected_source_sha256 is not None and digest != expected_source_sha256:
        raise ValueError("PDF does not match the expected source SHA-256")
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        first, last = edition_pages if edition_pages is not None else (1, len(document))
        if not 1 <= first <= last <= len(document):
            raise ValueError("PDF page range is outside the source document")
        indices = range(first - 1, last)
        try:
            rows = parse_decree_pages(
                (document[index] for index in indices), require_explicit_duties=True
            )
        except AmbiguousDecreeTable as exc:
            return TariffExtraction(
                (), (BlockedTariffRow("*", "ambiguous duty columns", str(exc)),), digest, note_sha256=note_digest
            )
        page_text = {index + 1: document[index].get_text() for index in indices}
    operations: list[LegalOperation] = []
    blocked: list[BlockedTariffRow] = []
    if not rows:
        return TariffExtraction(
            (), (BlockedTariffRow("*", "no tariff rows parsed from official PDF", str(pdf_path)),), digest,
            note_sha256=note_digest,
        )
    seen: set[str] = set()

    for row in rows:
        if row.code in seen:
            blocked.append(BlockedTariffRow(row.code, "duplicate fraction row", row.description))
            continue
        seen.add(row.code)
        prior = baseline.get(row.code)
        evidence = (
            f"{row.code} | {row.description} | unidad={row.unit or ''} "
            f"| IGI={row.igi or ''} | IGE={row.ige or ''}"
        )
        if note_digest is not None:
            evidence += SIDOF_NOTE_EVIDENCE_SEPARATOR + note_digest
        if prior is None:
            blocked.append(BlockedTariffRow(row.code, "missing independently verified baseline", evidence))
            continue
        if not row.unit:
            blocked.append(BlockedTariffRow(row.code, "missing unit in extracted tariff row", evidence))
            continue
        page = _page_for_code(page_text, row.code)
        if page is None:
            blocked.append(BlockedTariffRow(row.code, "PDF page identity is missing or ambiguous", evidence))
            continue

        for field, after in (("igi", row.igi), ("ige", row.ige)):
            before = prior.get(field)
            if not before or not after:
                blocked.append(BlockedTariffRow(row.code, f"incomplete {field} before/after value", evidence))
                continue
            try:
                normalized_before = parse_rate(before)
                normalized_after = parse_rate(after)
            except ValueError as exc:
                blocked.append(BlockedTariffRow(row.code, f"invalid {field} rate: {exc}", evidence))
                continue
            if normalized_before == normalized_after:
                continue
            kind = "UPDATE_IGI" if field == "igi" else "UPDATE_IGE"
            operations.append(create_operation(
                instrument_id=instrument_id,
                note_id=note_id,
                sha256=digest,
                source_url=source_url,
                page=page,
                article=article,
                evidence=evidence,
                kind=kind,
                code=row.code,
                scope=scope,
                before=normalized_before,
                after=normalized_after,
                published_at=published_at,
                effective_from=effective_from,
                effective_to=effective_to,
            ))

    candidates = tuple(operations)
    return TariffExtraction(
        operations=() if blocked else candidates,
        blocked=tuple(blocked),
        source_sha256=digest,
        review_operations=candidates if blocked else (),
        note_sha256=note_digest,
    )
