"""Rebuild or check the reviewed IMMEX annex tables against their pinned official sources."""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import Any

import pymupdf

from arancel_mx.sources.http import build_official_session, fetch_official_document
from arancel_mx.sources.vucem import TableParser

REGISTER = Path(__file__).resolve().parents[1] / "frontend/src/immex-annexes.json"
HOSTS = ("sidof.segob.gob.mx", "www.diputados.gob.mx")
SOURCE_FILES = {
    "annexI": "annexI.html",
    "annexII": "annexII.pdf",
    "textile": "textile.html",
    "rule8": "rule8.html",
    "sugar": "sugar.html",
}
FRACTION = re.compile(r"\d{4}\.\d{2}\.\d{2}")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _check_sources(
    sources: Mapping[str, Any], directory: Path | None
) -> tuple[dict[str, bytes], dict[str, dict[str, str]]]:
    if sources.keys() != SOURCE_FILES.keys():
        raise ValueError("IMMEX register must name all five reviewed sources")
    evidence: dict[str, bytes] = {}
    checks: dict[str, dict[str, str]] = {}
    with build_official_session() as session:
        for key, filename in SOURCE_FILES.items():
            source = sources[key]
            media = "application/pdf" if filename.endswith(".pdf") else "text/html"
            result = checks[key] = {"url": source["url"], "expected_sha256": source["sha256"]}
            try:
                payload = (
                    (directory / filename).read_bytes()
                    if directory is not None
                    else fetch_official_document(
                        session, source["url"], HOSTS, (media,), timeout_s=18, max_bytes=10_000_000
                    ).content
                )
            except (OSError, ValueError) as error:
                result.update(status="unavailable", error=str(error))
                continue
            actual = sha256(payload).hexdigest()
            result["actual_sha256"] = actual
            if actual != source["sha256"]:
                result.update(status="sha256_mismatch", error=f"official source SHA-256 changed ({actual})")
                continue
            result["status"] = "verified"
            evidence[key] = payload
    return evidence, checks


def _html_tables(document: bytes) -> list[list[list[str]]]:
    parser = TableParser()
    parser.feed(document.decode("utf-8"))
    parser.close()
    return parser.tables


def _html_rows(tables: Sequence[list[list[str]]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for table in tables:
        for row in table:
            if not FRACTION.fullmatch(row[0]):
                continue
            code = row[0].replace(".", "")
            if code in result or len(row) < 2 or not row[1]:
                raise ValueError(f"IMMEX HTML row is duplicate or incomplete: {code}")
            result[code] = _clean(row[1])
    return result


def _pdf_sections(pdf: bytes) -> dict[str, dict[str, str]]:
    """Read the layout of the pinned 18 Nov 2022 signed edition."""
    sections: dict[str, dict[str, str]] = {key: {} for key in "ABCDEF"}
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        for index in range(16, 46):
            tables = doc[index].find_tables().tables
            # On these three pages the note shares space with the preceding table
            # or with several IMMEX sections. The source hash pins the layout.
            special = {16: ("A", tables[-1:]), 43: ("CD", tables), 45: ("DEF", tables)}
            if index in special:
                names, tables = special[index]
            else:
                letter = "B" if index < 23 else "C" if index < 43 else "D"
                names = letter * len(tables)
            for letter, table in zip(names, tables, strict=True):
                rows = sections[letter]
                current = None
                for row in table.extract():
                    if len(row) != 6:
                        raise ValueError(f"Unexpected table layout in Annex II, part {letter}, page {index + 1}")
                    codes = {
                        _clean(cell).replace(".", "") for cell in row[:3] if cell and FRACTION.fullmatch(_clean(cell))
                    }
                    description = _clean(" ".join(cell for cell in row[3:] if cell))
                    if len(codes) > 1:
                        raise ValueError(f"Ambiguous codes in Annex II, part {letter}, page {index + 1}")
                    if codes:
                        (current,) = codes
                        if current in rows:
                            raise ValueError(f"Duplicate code in Annex II, part {letter}: {current}")
                        rows[current] = description
                    elif description:
                        if current is None:
                            raise ValueError(f"Unattached description in Annex II, part {letter}, page {index + 1}")
                        rows[current] = _clean(f"{rows[current]} {description}")
    return sections


def build(evidence: Mapping[str, bytes]) -> dict[str, Any]:
    annex_i = _html_rows(_html_tables(evidence["annexI"]))
    sections = _pdf_sections(evidence["annexII"])
    removals = _html_rows(_html_tables(evidence["textile"])[2:3])
    if not removals or not removals.keys() <= sections["C"].keys():
        raise ValueError("The 2024 removals must resolve to entries in Annex II, part C")
    sections["C"] = {key: value for key, value in sections["C"].items() if key not in removals}
    sections["G"] = _html_rows(_html_tables(evidence["rule8"])[-2:])
    annex_ii = {code: [part, description] for part, rows in sections.items() for code, description in rows.items()}
    if (
        not annex_i
        or not all(sections.values())
        or len(annex_ii) != sum(map(len, sections.values()))
        or any(not item[1] for item in annex_ii.values())
    ):
        raise ValueError("Unexpected IMMEX annex coverage. Review the source tables before updating the register")
    return {"annexI": annex_i, "annexII": annex_ii}


def differences(existing: Mapping[str, Any], rebuilt: Mapping[str, Any]) -> list[dict[str, Any]]:
    changes = []
    for annex, rows in rebuilt.items():
        previous = existing[annex]
        for code in sorted(rows.keys() | previous.keys()):
            if previous.get(code) == rows.get(code):
                continue
            action = "added" if code not in previous else "removed" if code not in rows else "changed"
            changes.append(
                {"annex": annex, "code": code, "action": action, "before": previous.get(code), "after": rows.get(code)}
            )
    return changes


def _write_register(path: Path, register: Mapping[str, Any]) -> None:
    # Keep each fraction on its own line so a reviewer can inspect the generated diff.
    def encode(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    blocks = [f'  "reviewedOn": {encode(register["reviewedOn"])}']
    for key in ("sources", "annexI", "annexII"):
        members = ",\n".join(f"    {encode(code)}: {encode(row)}" for code, row in register[key].items())
        blocks.append(f"  {encode(key)}: {{\n{members}\n  }}")
    _write_text(path, "{\n" + ",\n".join(blocks) + "\n}\n")


def _write_text(path: Path, content: str) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(content)
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources-dir", type=Path, help="Use a local source cache with annexI.html, annexII.pdf, etc.")
    parser.add_argument("--register", type=Path, default=REGISTER, help="Reviewed register to check")
    parser.add_argument("--write", action="store_true", help="Rewrite the selected register with the reviewed sources")
    parser.add_argument("--report", type=Path, help="Save the source checks and full row diff as JSON")
    args = parser.parse_args(argv)
    if args.report and args.report.resolve() == args.register.resolve():
        parser.error("--report must use a different path from --register")
    report: dict[str, Any] = {"schema_version": 1, "status": "error", "sources": {}, "changes": []}
    error_message = None
    try:
        existing = json.loads(args.register.read_text(encoding="utf-8"))
        evidence, checks = _check_sources(existing["sources"], args.sources_dir)
        report.update(reviewed_on=existing["reviewedOn"], sources=checks)
        failures = [
            f"{key}: {result['error']}. Review {result['url']}"
            for key, result in checks.items()
            if "error" in result
        ]
        if failures:
            report["status"] = "source_check_failed"
            raise ValueError("\n".join(failures))
        rebuilt = build(evidence)
        changes = differences(existing, rebuilt)
        report.update(changes=changes, row_counts={annex: len(rows) for annex, rows in rebuilt.items()})
        if changes and not args.write:
            report["status"] = "row_drift"
            preview = ", ".join(f"{row['annex']} {row['code']} {row['action']}" for row in changes[:12])
            raise ValueError(f"{len(changes)} IMMEX rows differ: {preview}")
        if changes:
            for annex, rows in rebuilt.items():
                existing[annex] = dict(sorted(rows.items()))
            _write_register(args.register, existing)
        report["status"] = "rebuilt" if changes else "verified"
        print(f"IMMEX: Annex I {len(rebuilt['annexI'])}, Annex II {len(rebuilt['annexII'])}, official SHA-256 verified")
    except (OSError, ValueError, RuntimeError, KeyError, IndexError) as error:
        error_message = report["error"] = str(error)
    if args.report:
        try:
            _write_text(args.report, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        except OSError as error:
            diagnostic = f"Could not save IMMEX audit report: {error}"
            parser.exit(1, f"{error_message}\n{diagnostic}\n" if error_message else f"{diagnostic}\n")
    if error_message is not None:
        parser.exit(1, f"{error_message}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
