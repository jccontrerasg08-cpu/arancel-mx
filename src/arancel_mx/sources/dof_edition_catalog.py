"""Read the DOF's rolling catalog of recent editions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from arancel_mx.sources.capture import atomic_write_bytes
from arancel_mx.sources.dof_index import DOF_EDITION_NAMES
from arancel_mx.sources.http import build_official_session, fetch_official_document

DOF_EDITION_CATALOG_URL = "https://diariooficial.gob.mx/BB_menuPrincipal.php"
MAX_EDITION_CATALOG_BYTES = 64 * 1024
_MONTHS = {month: index for index, month in enumerate("Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split(), 1)}
_DATE = re.compile(r"([0-9]{2})-([A-Za-z]{3})-([0-9]{4})")


@dataclass(frozen=True, order=True)
class DofEdition:
    day: str
    edition: str
    cod_diario: int


def parse_edition_catalog(content: bytes) -> list[DofEdition]:
    """Validate the complete response, including the declared row count."""
    payload = json.loads(content)
    if not isinstance(payload, dict) or set(payload) != {"total_object", "list"}:
        raise ValueError("invalid DOF edition catalog")
    rows = payload["list"]
    if not isinstance(rows, list) or not rows or type(payload["total_object"]) is not int:
        raise ValueError("invalid DOF edition catalog rows")
    if len(rows) != payload["total_object"]:
        raise ValueError("DOF edition catalog row count differs from its declaration")
    editions: list[DofEdition] = []
    seen: set[int] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid DOF edition catalog row")
        published_on, code, edition = row.get("fecha"), row.get("cod_diario"), row.get("edicion")
        match = _DATE.fullmatch(published_on) if isinstance(published_on, str) else None
        if (match is None or match[2] not in _MONTHS or not isinstance(code, str)
                or not re.fullmatch(r"[1-9][0-9]*", code)
                or not isinstance(edition, str) or edition not in DOF_EDITION_NAMES):
            raise ValueError("invalid DOF edition catalog identity")
        day = date(int(match[3]), _MONTHS[match[2]], int(match[1])).isoformat()
        edition_id = int(code)
        if edition_id in seen or (editions and day > editions[-1].day):
            raise ValueError("duplicate edition ID or out-of-order day in DOF edition catalog")
        seen.add(edition_id)
        editions.append(DofEdition(day, edition, edition_id))
    return editions


def capture_edition_catalog(evidence_dir: Path) -> str:
    """Archive the validated official response under its SHA-256."""
    with build_official_session() as session:
        document = fetch_official_document(
            session, DOF_EDITION_CATALOG_URL, ("diariooficial.gob.mx",),
            ("application/json", "text/html", "text/plain"), max_bytes=MAX_EDITION_CATALOG_BYTES,
        )
    if document.final_url != DOF_EDITION_CATALOG_URL:
        raise ValueError("DOF edition catalog URL redirected")
    parse_edition_catalog(document.content)
    digest = sha256(document.content).hexdigest()
    atomic_write_bytes(evidence_dir / digest, document.content)
    return digest
