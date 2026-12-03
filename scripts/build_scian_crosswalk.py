"""Build a pinned TIGIE/NICO to SCIAN crosswalk from INEGI's 2025 workbook.

The source is statistical. A missing code, especially one introduced after the
source cutoff, is reported as unmatched rather than inferred from its fraction.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable
from urllib.request import urlopen

from openpyxl import load_workbook

SOURCE_URL = (
    "https://www.inegi.org.mx/contenidos/app/tigie/"
    "tabla-correlacion-actualizacion-2025.xlsx?v=0.0.1"
)
SOURCE_SHA256 = "50100ee65a3dd80aa57d1b413ae0b39cdd1267a6b3bf3326ca5121b9734674e0"
SOURCE_CUTOFF = "2025-10-31"
EXPECTED_COUNTS = {8: 43, 10: 11_452}
CODE_PATTERN = re.compile(r"\d{4}\.\d{2}\.\d{2}(?:\.\d{2})?")
SCIAN_PATTERN = re.compile(r"\d{6}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_rows(
    rows: Iterable[tuple[Any, ...]], *, expected_counts: dict[int, int] = EXPECTED_COUNTS
) -> list[dict[str, str]]:
    """Validate the forward sheet, retaining explicit 8d and 10d source keys."""
    records: list[dict[str, str]] = []
    seen: set[str] = set()
    counts: Counter[int] = Counter()
    for row_number, row in enumerate(rows, start=5):
        raw_code = row[0] if row else None
        if raw_code is None and not any(value is not None for value in row):
            continue  # the workbook includes many formatted empty rows
        if not isinstance(raw_code, str) or not CODE_PATTERN.fullmatch(raw_code.strip()):
            raise ValueError(f"Invalid TIGIE code in source row {row_number}: {raw_code!r}")
        code = raw_code.strip().replace(".", "")
        scian = str(row[3] or "").strip()
        if not SCIAN_PATTERN.fullmatch(scian):
            raise ValueError(f"Invalid SCIAN class in source row {row_number}: {scian!r}")
        if code in seen:
            raise ValueError(f"Duplicate TIGIE code in source row {row_number}: {code}")
        seen.add(code)
        counts[len(code)] += 1
        records.append(
            {
                "code": code,
                "level": "nico10" if len(code) == 10 else "fraccion8",
                "scian_class": scian,
                "tigie_description": str(row[1] or "").strip(),
                "scian_name": str(row[4] or "").strip(),
            }
        )
    if dict(counts) != expected_counts:
        raise ValueError(f"Unexpected INEGI source coverage: {dict(counts)} != {expected_counts}")
    eight = {record["code"] for record in records if record["level"] == "fraccion8"}
    if any(record["code"][:8] in eight for record in records if record["level"] == "nico10"):
        raise ValueError("An explicit 8-digit source row also has a 10-digit descendant")
    return sorted(records, key=lambda record: record["code"])


def build(source_file: Path) -> dict[str, Any]:
    actual_sha = _sha256(source_file)
    if actual_sha != SOURCE_SHA256:
        raise ValueError(f"Official workbook SHA-256 mismatch: {actual_sha}")
    workbook = load_workbook(source_file, read_only=True, data_only=True)
    try:
        if workbook.sheetnames != ["TIGIE-SCIAN", "SCIAN-TIGIE"]:
            raise ValueError(f"Unexpected workbook sheets: {workbook.sheetnames}")
        sheet = workbook["TIGIE-SCIAN"]
        if tuple(cell.value for cell in sheet[4][:5]) != (
            "Código", "Nombre", None, "Código", "Nombre"
        ):
            raise ValueError("Unexpected TIGIE-SCIAN column headers")
        records = validate_rows(sheet.iter_rows(min_row=5, values_only=True))
    finally:
        workbook.close()
    classes: dict[str, str] = {}
    mappings: dict[str, str] = {}
    for record in records:
        scian = record["scian_class"]
        name = record["scian_name"]
        if scian in classes and classes[scian] != name:
            raise ValueError(f"Conflicting SCIAN names for {scian}")
        classes[scian] = name
        mappings[record["code"]] = scian
    return {
        "schema_version": 1,
        "source": {
            "publisher": "INEGI",
            "title": "Tabla de correlación TIGIE-SCIAN. Actualización 2025",
            "url": SOURCE_URL,
            "sha256": SOURCE_SHA256,
            "tigie_cutoff": SOURCE_CUTOFF,
            "scian_version": "2023",
            "license_url": "https://www.inegi.org.mx/inegi/terminos.html",
            "purpose": "statistical_origin_class; not a regulatory classification",
        },
        "coverage": {"fraccion8": EXPECTED_COUNTS[8], "nico10": EXPECTED_COUNTS[10]},
        "unmatched_status": "not_in_2025_source",
        "classes": dict(sorted(classes.items())),
        "mappings": mappings,
    }


def lookup(crosswalk: dict[str, Any], code: str) -> dict[str, str]:
    """Return a direct source row only; do not assign a NICO from its parent."""
    normalized = code.replace(".", "")
    if not normalized.isdigit() or len(normalized) not in (8, 10):
        raise ValueError("Expected an 8- or 10-digit TIGIE code")
    scian = crosswalk["mappings"].get(normalized)
    if scian is None:
        return {"status": "not_in_2025_source", "code": normalized}
    return {
        "status": "mapped", "code": normalized,
        "level": "nico10" if len(normalized) == 10 else "fraccion8",
        "scian_class": scian, "scian_name": crosswalk["classes"][scian],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-file", type=Path, help="Pinned official XLSX already downloaded")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source_file = args.source_file
    if source_file is None:
        source_file = args.output.parent / "tigie_scian_2025.xlsx"
        source_file.parent.mkdir(parents=True, exist_ok=True)
        # URL is an immutable constant; the downloaded bytes are hash-checked.
        with urlopen(SOURCE_URL, timeout=30) as response, source_file.open("wb") as target:  # noqa: S310
            while chunk := response.read(1024 * 1024):
                target.write(chunk)
    result = build(source_file)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
