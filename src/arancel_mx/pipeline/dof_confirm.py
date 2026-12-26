"""Confirm a simple new general tariff table against the independent SNICE snapshot."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
import hashlib
import re
from typing import TYPE_CHECKING, Any

from arancel_mx.domain.patterns import FRACTION_COVERAGE
from arancel_mx.pipeline.dof_dates import Window, resolve
from arancel_mx.pipeline.official_sources import OfficialInputSnapshot
from arancel_mx.pipeline.rate_validity import Instrument, Registry, _duty


if TYPE_CHECKING:
    from arancel_mx.parsers.decrees import DecreeRow


def explicit_window(text: str, published: date) -> Window | None:
    body = " ".join(text.lower().split())
    clauses = re.split(r"\btransitorios?\b", body)
    if len(clauses) != 2:
        return None
    if not re.search(r"se modifica[n]? (?:los aranceles|el arancel|la tarifa)", clauses[0]):
        return None
    if not re.search(r"art[ií]culo\s+[uú]nico\b", clauses[0]):
        return None
    if re.search(r"salvo|excepto|exclusivamente|[uú]nicamente|cuotas? compensatorias?|pr[oó]rroga|"
                 r"a excepci[oó]n|except[uú]a|originari[oa]s? de|cupo|condicionad|escalonad|se (?:crean?|suprimen?|derogan?)|"
                 r"artículo (?:primero|segundo)|por un plazo|temporalmente", body):
        return None
    return resolve(published, clauses[1])


def corroborate(rows: list[DecreeRow], fractions: list[dict[str, object]],
                rates: list[dict[str, object]], text: str) -> dict[str, tuple[str, str]]:
    descriptions = {str(row["code"]): row["description"] for row in fractions}
    snapshot = {str(row["code"]): row for row in rates}
    if len(descriptions) != len(fractions) or len(snapshot) != len(rates):
        raise ValueError("Duplicate SNICE fraction or rate")
    # Also count compact and partially separated codes, even when the PDF
    # table parser skipped their rows. Ambiguous coverage requires review.
    seen = FRACTION_COVERAGE.findall(text)
    if not rows or sorted(re.sub(r"\D", "", c) for c in seen) != sorted(r.code for r in rows):
        raise ValueError("Incomplete DOF table coverage")
    verified: dict[str, tuple[str, str]] = {}
    for row in rows:
        if row.code in verified or row.code not in snapshot:
            raise ValueError("Duplicate or missing DOF fraction")
        current = snapshot[row.code]
        if (not row.unit or not row.description or row.description != descriptions.get(row.code)
                or row.unit != current.get("unit_name")):
            raise ValueError(f"DOF description or unit differs from SNICE for {row.code}")
        for field, value in (("igi_text", row.igi), ("ige_text", row.ige)):
            if not value or not re.fullmatch(r"Ex\.|\d{1,3}(?:\.\d+)?%?", value) or value != current.get(field):
                raise ValueError(f"DOF and SNICE duties require review for {row.code}")
        verified[row.code] = str(row.igi), str(row.ige)
    return verified


def latest_table(snapshot: OfficialInputSnapshot, registry: Registry) -> dict[str, Any] | None:
    """Use only a PDF already captured from the legally reconciled Cámara ledger."""
    source = next((s for s in snapshot.sources if s.dataset_key == "dof_tariff_decree"), None)
    if not source or not registry.instruments:
        return None
    day = source.source_document.get("published_at")
    if not isinstance(day, date) or day <= max(i.dof_date for i in registry.instruments):
        return None
    if any(i.sha256 == source.capture.sha256 for i in registry.instruments):
        # Previously registered bytes with another date cannot establish a new law.
        return None
    if source.fetched.media_type != "application/pdf":
        raise ValueError("New DOF tariff evidence requires a verified PDF")
    import pymupdf

    path = source.capture.path
    if hashlib.sha256(path.read_bytes()).hexdigest() != source.capture.sha256:
        raise ValueError("DOF decree digest mismatch")
    with pymupdf.open(path) as pdf:
        text = " ".join(page.get_text() for page in pdf)
    window = explicit_window(text, day)
    if not window:
        raise ValueError("New DOF decree requires review of scope and transitory clauses")
    return {"start": window.start, "last": window.last, "source": source, "text": text}


def confirmed_registry(registry: Registry, table: dict[str, Any], as_of: date,
                       fractions: list[dict[str, object]], rates: list[dict[str, object]]) -> Registry:
    from arancel_mx.parsers.decrees import parse_decree_rows

    source = table["source"]
    if as_of < table["start"] or (table["last"] and as_of > table["last"]):
        return registry
    values = corroborate(parse_decree_rows(source.capture.path), fractions, rates, table["text"])
    rows = dict(registry.rows)
    law = Instrument("dof-" + source.capture.sha256[:16], "confirmed_rate", source.title,
                     source.source_document["published_at"], table["start"], table["last"],
                     source.fetched.final_url, source.capture.sha256)
    for code, (igi, ige) in values.items():
        # A later confirmed table supersedes earlier unmodeled history only
        # within its own window. Keep that history for validity lookbacks.
        prior = registry.unmodeled.get(code, ())
        if code not in rows or any(
            registry.unmodeled_dof_dates.get(key, date.max) >= law.dof_date
            for key in prior
        ):
            raise ValueError(f"Unresolved tariff history for {code}")
        rows[code] = (*rows[code], (law, _duty(igi), _duty(ige)))
    return replace(registry, rows=rows, instruments=(*registry.instruments, law))
