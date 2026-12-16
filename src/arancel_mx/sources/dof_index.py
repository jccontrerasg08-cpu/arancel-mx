"""Verify heading identities against the public DOF edition index."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from arancel_mx.sources.capture import atomic_write_bytes
from arancel_mx.sources.http import build_official_session, decode_fetched_text, fetch_official_document

DOF_EDITION_NAMES = {"MAT": "Matutina", "VES": "Vespertina", "EXT": "Extraordinaria"}
_DOF_HOST = "dof.gob.mx"


class EditionIndex(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._heading_cell = False
        self.edition_labels: set[str] = set()
        self.heading_links: Counter[int] = Counter()
        self.note_links: set[int] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "td":
            self._heading_cell = "subtitle_azul" in (values.get("class") or "").split()
        if tag != "a" or not values.get("href"):
            return
        target = urlsplit(values["href"] or "")
        if target.netloc or target.scheme:
            return
        query = parse_qs(target.query)
        path = target.path.removeprefix("/")
        if path == "nota_to_doc.php" and self._heading_cell:
            self._read_id(query.get("codnota", []), self.heading_links)
        if path == "nota_detalle.php":
            code = query.get("codigo", [])
            if len(code) == 1 and code[0].isascii() and code[0].isdecimal():
                self.note_links.add(int(code[0]))

    @staticmethod
    def _read_id(values: list[str], counts: Counter[int]) -> None:
        if len(values) == 1 and values[0].isascii() and values[0].isdecimal():
            counts[int(values[0])] += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self._heading_cell = False

    def handle_data(self, data: str) -> None:
        label = " ".join(data.split())
        if label.startswith("Fecha:") and " - Edición " in label:
            self.edition_labels.add(label)

    def confirmed_heading_ids(self) -> set[int]:
        return {code for code, count in self.heading_links.items() if count == 1} - self.note_links


def parse_edition_index(html: str, day: date, edition: str) -> EditionIndex:
    """Read headings and visible note links for the requested index."""
    parser = EditionIndex()
    parser.feed(html)
    parser.close()
    expected = f"Fecha: {day:%d/%m/%Y} - Edición {DOF_EDITION_NAMES[edition]}"
    if parser.edition_labels != {expected}:
        raise ValueError(f"DOF index date or edition mismatch: expected {expected}")
    return parser


def heading_ids(html: str, day: date, edition: str) -> set[int]:
    """Accept IDs only from unambiguous heading cells on the requested index."""
    return parse_edition_index(html, day, edition).confirmed_heading_ids()


@dataclass(frozen=True)
class IndexHeadingEvidence:
    ids: frozenset[int]
    url: str
    sha256: str
    charset: str | None = None


def fetch_index_headings(day: date, edition: str, *, evidence_dir: Path | None = None) -> IndexHeadingEvidence:
    query = urlencode({"year": day.year, "month": f"{day:%m}", "day": f"{day:%d}", "edicion": edition})
    url = f"https://{_DOF_HOST}/index.php?{query}"
    with build_official_session() as session:
        document = fetch_official_document(
            session, url, (_DOF_HOST,), ("text/html",), max_bytes=4 * 1024 * 1024,
        )
    ids = frozenset(heading_ids(decode_fetched_text(document), day, edition))
    digest = sha256(document.content).hexdigest()
    if evidence_dir is not None:
        atomic_write_bytes(evidence_dir / digest, document.content)
    return IndexHeadingEvidence(
        ids=ids, url=document.final_url, sha256=digest,
        charset=document.charset if evidence_dir is not None else None,
    )
