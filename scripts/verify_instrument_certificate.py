"""Verify one instrument-level certification artifact in shadow mode.

The command re-reads hash-bound evidence and never authorizes publication.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from arancel_mx.certification.instrument_certificate import verify_instrument_certificate


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--expected-baseline-release-id", required=True)
    parser.add_argument("--expected-baseline-sha256", required=True)
    parser.add_argument("--discovery-report", type=Path, required=True)
    parser.add_argument("--discovery-window", nargs=2, type=date.fromisoformat, metavar=("START", "END"), required=True)
    parser.add_argument("--instrument-review", type=Path, required=True)
    parser.add_argument("--edition-catalog-sha256", required=True)
    parser.add_argument("--discovery-ledger", type=Path, required=True)
    parser.add_argument("--legal-baseline", type=Path, required=True)
    parser.add_argument("--expected-legal-baseline-sha256", required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--expected-reference-sha256", required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--article", required=True)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--edition-pages", nargs=2, type=int, metavar=("FIRST", "LAST"))
    parser.add_argument("--nico-baseline", nargs=2, required=True, metavar=("DUCKDB", "SHA256"))
    parser.add_argument("--nico-reference", nargs=2, required=True, metavar=("DUCKDB", "SHA256"))
    parser.add_argument("--transitory-effective-from", type=date.fromisoformat)
    parser.add_argument("--transitory-effective-to", type=date.fromisoformat)
    args = parser.parse_args(argv)
    try:
        artifact = _read_json(args.artifact)
        discovery = _read_json(args.discovery_report)
        review = _read_json(args.instrument_review)
        if not isinstance(artifact, dict) or not isinstance(discovery, dict) or not isinstance(review, list):
            raise ValueError("artifact and discovery report must be objects; instrument review must be a list")
        report = verify_instrument_certificate(
            artifact,
            evidence_dir=args.evidence_dir,
            baseline_path=args.baseline,
            expected_baseline_release_id=args.expected_baseline_release_id,
            expected_baseline_sha256=args.expected_baseline_sha256,
            discovery_report=discovery,
            discovery_window=(args.discovery_window[0], args.discovery_window[1]),
            instrument_review=review,
            edition_catalog_sha256=args.edition_catalog_sha256,
            discovery_ledger=args.discovery_ledger,
            legal_baseline_path=args.legal_baseline,
            expected_legal_baseline_sha256=args.expected_legal_baseline_sha256,
            reference_path=args.reference,
            expected_reference_sha256=args.expected_reference_sha256,
            effective_as_of=args.as_of,
            article=args.article,
            scope=args.scope,
            edition_pages=tuple(args.edition_pages) if args.edition_pages else None,
            nico_baseline=(Path(args.nico_baseline[0]), args.nico_baseline[1]),
            nico_reference=(Path(args.nico_reference[0]), args.nico_reference[1]),
            transitory_effective_from=(
                args.transitory_effective_from.isoformat() if args.transitory_effective_from else None
            ),
            transitory_effective_to=(
                args.transitory_effective_to.isoformat() if args.transitory_effective_to else None
            ),
        )
    except (OSError, TypeError, ValueError, KeyError) as error:
        print(f"instrument certification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
