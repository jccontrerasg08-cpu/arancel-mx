"""Audit untitled SIDOF rows against edition headings in the public DOF index."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import json
from urllib.parse import parse_qs, urlencode, urlsplit

from arancel_mx.sources.http import build_official_session, decode_fetched_text, fetch_official_document
from arancel_mx.sources.sidof import parse_notes
from scripts.watch_dof import _fetch_day_from_sidof

_EDITION_NAMES = {"MAT": "Matutina", "VES": "Vespertina", "EXT": "Extraordinaria"}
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


def heading_ids(html: str, day: date, edition: str) -> set[int]:
    """Accept IDs only from unambiguous heading cells on the requested index."""
    parser = EditionIndex()
    parser.feed(html)
    parser.close()
    expected = f"Fecha: {day:%d/%m/%Y} - Edición {_EDITION_NAMES[edition]}"
    if parser.edition_labels != {expected}:
        raise ValueError(f"DOF index date or edition mismatch: expected {expected}")
    return {code for code, count in parser.heading_links.items() if count == 1} - parser.note_links


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("days", type=date.fromisoformat, nargs="+")
    args = parser.parse_args()
    incomplete = False
    with build_official_session() as session:
        for day in sorted(set(args.days)):
            untitled: dict[str, set[int]] = {}
            for note in parse_notes(_fetch_day_from_sidof(day)):
                if not note.title:
                    untitled.setdefault(note.edition, set()).add(note.cod_nota)

            for edition, candidates in sorted(untitled.items()):
                query = urlencode({"year": day.year, "month": f"{day:%m}", "day": f"{day:%d}", "edicion": edition})
                url = f"https://{_DOF_HOST}/index.php?{query}"
                document = fetch_official_document(session, url, (_DOF_HOST,), ("text/html",), max_bytes=4 * 1024 * 1024)
                confirmed = candidates & heading_ids(decode_fetched_text(document), day, edition)
                unresolved = candidates - confirmed
                incomplete |= bool(unresolved)
                print(json.dumps({
                    "date": day.isoformat(), "edition": edition, "url": document.final_url,
                    "sha256": sha256(document.content).hexdigest(), "headings": sorted(confirmed),
                    "unresolved": sorted(unresolved),
                }, sort_keys=True))
    return int(incomplete)


if __name__ == "__main__":
    raise SystemExit(main())
