"""Compare the IGI and IGE of a sample of fractions in the published release with the official SNICE workbook.

For each fraction it reads the live, verified release (the same files the MCP server reads), takes the workbook
that the release itself cites as the rate's source, downloads it from www.snice.gob.mx, checks that its SHA-256 is
the one the release recorded, and reads the rates from that workbook with its own minimal reader (not the parser
that built the release). Any difference, a hash that does not match or a fraction missing from the workbook fails.

    python -m scripts.check_official_rates
    python -m scripts.check_official_rates --codes 0207.11.01 1101.00.01

It needs the network and is not part of the offline test suite.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
import urllib.parse
from collections.abc import Callable, Iterable, Sequence
from typing import Any

from openpyxl import load_workbook

from arancel_mx.mcp_server import DEFAULT_BASE_URL, VerifiedRelease, call_tool, http_fetch

OFFICIAL_HOSTS = frozenset({"www.snice.gob.mx", "snice.gob.mx"})
DEFAULT_CODES = (
    "0207.11.01", "1101.00.01", "1109.00.01", "0101.21.01", "0402.10.01",
    "2203.00.01", "3004.90.99", "7209.16.01", "8471.30.01", "8517.13.01",
)
FRACTION = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")


def normalize_rate(value: object) -> str:
    """'10', 10, 10.0 -> '10'; 'Ex.' stays 'Ex.'; empty -> ''."""
    text = "" if value is None else str(value).strip()
    try:
        return f"{float(text):g}"
    except ValueError:
        return text


def official_rates(content: bytes) -> dict[str, tuple[str, str]]:
    """IGI and IGE by fraction from a SNICE 'Fracciones Arancelarias' workbook.

    The columns are found by their headers (fraction, then 'IMP.' and 'EXP.' under 'Arancel %'), not by position.
    """
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    rates: dict[str, tuple[str, str]] = {}
    for sheet in workbook.worksheets:
        code_col = imp_col = exp_col = None
        for row in sheet.iter_rows(values_only=True):
            cells = ["" if c is None else str(c).strip() for c in row]
            if code_col is None:
                for i, cell in enumerate(cells):
                    if cell.lower().startswith("fracción arancelaria"):
                        code_col = i
            if imp_col is None and "IMP." in cells and "EXP." in cells:
                imp_col, exp_col = cells.index("IMP."), cells.index("EXP.")
                continue
            if code_col is None or imp_col is None or exp_col is None or code_col >= len(cells):
                continue
            if FRACTION.match(cells[code_col]):
                rates[cells[code_col]] = (normalize_rate(row[imp_col]), normalize_rate(row[exp_col]))
    if not rates:
        raise ValueError("the workbook has no fraction rows with IMP. and EXP. columns")
    return rates


def compare(
    release: dict[str, dict[str, Any]], official: dict[str, tuple[str, str]]
) -> list[str]:
    """Differences between the release rows ({code: {igi, ige}}) and the official workbook rates."""
    problems = []
    for code, row in release.items():
        if code not in official:
            problems.append(f"{code}: no está en el libro oficial")
            continue
        ours = (normalize_rate(row["igi"]), normalize_rate(row["ige"]))
        if ours != official[code]:
            problems.append(f"{code}: release IGI/IGE {ours}, oficial {official[code]}")
    return problems


def check(
    codes: Iterable[str], *, base_url: str = DEFAULT_BASE_URL, fetch: Callable[[str], bytes | None] = http_fetch
) -> tuple[list[str], list[str]]:
    release = VerifiedRelease(base_url, fetch)
    rows: dict[str, dict[str, dict[str, Any]]] = {}
    sources: dict[str, str] = {}
    for code in codes:
        payload = call_tool(release, "lookup", {"code": code})
        result = payload["result"]
        rate = next(p for p in payload["provenance"] if p.get("role") == "rate" and p.get("is_primary"))
        url, digest = rate["source_url"], rate["sha256"]
        if urllib.parse.urlparse(url).hostname not in OFFICIAL_HOSTS:
            raise ValueError(f"{code}: the rate source is not SNICE ({url})")
        sources[url] = digest
        rows.setdefault(url, {})[code] = {"igi": result["igi"]["text"], "ige": result["ige"]["text"]}
    problems, lines = [], [f"release {release.meta['dataset_version']}"]
    for url, digest in sources.items():
        content = fetch(url)
        if content is None:
            raise ValueError(f"not found: {url}")
        actual = hashlib.sha256(content).hexdigest()
        lines.append(f"fuente {url} sha256 {actual}")
        if actual != digest:
            problems.append(f"{url}: sha256 {actual}, la release registró {digest}")
            continue
        official = official_rates(content)
        problems.extend(compare(rows[url], official))
        for code, row in rows[url].items():
            lines.append(f"  {code}: release {row['igi']}/{row['ige']} · oficial {'/'.join(official.get(code, ('?', '?')))}")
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
