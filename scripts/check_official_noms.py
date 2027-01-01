"""Compare the NOM that the published release lists for a sample of fractions with the official Annex 2.4.1 PDF.

For each fraction it reads the live, verified release (data/v1/regulations/{hs2}.json, behind the same manifest the
MCP server checks), takes the annex document that the release cites, downloads it from www.snice.gob.mx, checks
that its SHA-256 is the one the release recorded, and reads the annex page the release cites with PyMuPDF, on its own
(not with the parser that built the release). A row counts as matching when the NOM is in that fraction's row, or,
for tables without a NOM column, in the heading above the table (see row_nom_text). A missing fraction, a NOM in another row,
or a hash that does not match fails.

    python -m scripts.check_official_noms
    python -m scripts.check_official_noms --codes 8413.11.01 0402.10.01

It needs the network and is not part of the offline test suite. It checks what the release says about the annex; it
does not decide whether a NOM applies to a product.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import urllib.parse
from collections.abc import Callable, Iterable, Sequence
from typing import Any

import pymupdf

from arancel_mx.mcp_server import DEFAULT_BASE_URL, VerifiedRelease, http_fetch

OFFICIAL_HOSTS = frozenset({"www.snice.gob.mx", "snice.gob.mx"})
# One fraction from each of ten chapters: food, drinks, chemicals, plastics, textiles, footwear, machinery,
# electrical equipment, vehicles and toys.
DEFAULT_CODES = (
    "0402.10.01", "2203.00.01", "3303.00.01", "3924.10.01", "6109.10.01",
    "6403.99.99", "8413.11.01", "8516.31.01", "8703.80.01", "9503.00.02",
)
# A row starts with its fraction code on a line of its own; a code quoted inside a description does not count.
FRACTION = re.compile(r"^\s*\d{4}\.\d{2}\.\d{2}\s*$", re.MULTILINE)


def _squash(text: str) -> str:
    """Drop all whitespace, so a NOM split across lines ('NOM-222-SCFI/SAGARPA-\\n2018') reads whole."""
    return re.sub(r"\s+", "", text)


def row_nom_text(pages: Sequence[str], page: int, code: str) -> str | None:
    """The annex text that names the NOM for `code` on page `page` (1-based), whitespace removed.

    The annex has two layouts. In most numerals the table has a 'NOM / Acotación' column, so the NOM is in the row:
    the text from the code to the next fraction code (crossing into the next page). In others the table has only an
    'Acotación' column and the NOM is in the heading above the table, which can be pages above the row: the text from the
    last NOM named before the row up to the next 'Fracción arancelaria' header is returned instead. Which one
    applies is read from the table header nearest above the code, never guessed from the NOM.
    """
    if not 1 <= page <= len(pages):
        return None
    text = pages[page - 1]
    match = re.search(rf"^\s*{re.escape(code)}\s*$", text, re.MULTILINE)
    if match is None:
        return None
    start = match.start()
    before = "".join(pages[: page - 1]) + text[:start]
    header = before.rfind("Descripción")
    if header >= 0 and _squash(before[header:]).startswith("DescripciónNOM"):
        rest = text[match.end():] + (pages[page] if page < len(pages) else "")
        following = FRACTION.search(rest)
        return _squash(rest[: following.start()] if following else rest)
    # In these sections only the headings name NOMs, and a heading can be pages above the row.
    heading_start = before.rfind("NOM-")
    if heading_start < 0:
        return None
    table = before.find("Fracción", heading_start)
    return _squash(before[heading_start: table if table >= 0 else None])


def compare(rows: Iterable[dict[str, Any]], pages: Sequence[str]) -> list[str]:
    """Differences between release requirement rows and the annex pages they cite."""
    problems = []
    for row in rows:
        code = f"{row['fraction8'][:4]}.{row['fraction8'][4:6]}.{row['fraction8'][6:]}"
        text = row_nom_text(pages, row["annex_page"], code)
        if text is None:
            problems.append(f"{code}: no está en la página {row['annex_page']} del anexo")
        elif _squash(row["nom"]) not in text:
            problems.append(f"{code}: {row['nom']} no aparece en su fila ni en su encabezado (página {row['annex_page']})")
    return problems


def check(
    codes: Iterable[str], *, base_url: str = DEFAULT_BASE_URL, fetch: Callable[[str], bytes | None] = http_fetch
) -> tuple[list[str], list[str]]:
    release = VerifiedRelease(base_url, fetch)
    wanted = {code.replace(".", ""): code for code in codes}
    by_source: dict[str, list[dict[str, Any]]] = {}
    unlisted: dict[str, list[str]] = {}
    sources: dict[str, dict[str, Any]] = {}
    problems: list[str] = []
    for hs2 in sorted({digits[:2] for digits in wanted}):
        payload = release._json(f"regulations/{hs2}.json")  # hash-checked against the release manifest
        if payload is None:
            problems.append(f"regulations/{hs2}.json no está en la release")
            continue
        annexes = {
            sid: src for sid, src in payload["sources"].items()
            if urllib.parse.urlparse(src["source_url"]).hostname in OFFICIAL_HOSTS
        }
        if len(annexes) != 1:
            problems.append(f"regulations/{hs2}.json cita {len(annexes)} anexos de SNICE, se esperaba 1")
            continue
        (annex_id, annex), = annexes.items()
        sources[annex["source_url"]] = annex
        for digits, code in wanted.items():
            if not digits.startswith(hs2):
                continue
            rows = [r for r in payload["requirements"] if r["fraction8"] == digits and r["source_document_id"] == annex_id]
            if rows:
                by_source.setdefault(annex["source_url"], []).extend(rows)
            elif not any(r["fraction8"] == digits for r in payload["requirements"]):
                unlisted.setdefault(annex["source_url"], []).append(code)
    lines = [f"release {release.meta['dataset_version']}"]
    for url, source in sources.items():
        content = fetch(url)
        if content is None:
            raise ValueError(f"not found: {url}")
        actual = hashlib.sha256(content).hexdigest()
        lines.append(f"fuente {url} sha256 {actual}")
        if actual != source["sha256"]:
            problems.append(f"{url}: sha256 {actual}, la release registró {source['sha256']}")
            continue
        with pymupdf.open(stream=content, filetype="pdf") as document:
            pages = [page.get_text() for page in document]
        rows = by_source.get(url, [])
        problems.extend(compare(rows, pages))
        for row in rows:
            lines.append(f"  {row['fraction8']} página {row['annex_page']}: {row['nom']}")
        for code in unlisted.get(url, []):
            # The release lists no NOM for this fraction: the annex must have no row for it either.
            listed = [n + 1 for n, text in enumerate(pages) if re.search(rf"^\\s*{re.escape(code)}\\s*$", text, re.MULTILINE)]
            if listed:
                problems.append(f"{code}: la release no lista NOM, pero el anexo tiene la fila en las páginas {listed}")
            lines.append(f"  {code.replace('.', '')}: sin NOM en la release ni fila en el anexo" if not listed else f"  {code}: ver diferencia")
    return problems, lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--codes", nargs="+", default=list(DEFAULT_CODES))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args(argv)
    problems, lines = check(args.codes, base_url=args.base_url)
    print("\n".join(lines))
    for problem in problems:
        print(f"DIFERENCIA: {problem}", file=sys.stderr)
    print(f"{len(args.codes)} fracciones comparadas; {len(problems)} diferencias")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
