"""Seal or verify the local DOF discovery ledger used by the manual rehearsal."""

from __future__ import annotations

import argparse
from hashlib import file_digest
from pathlib import Path
from typing import Sequence

from arancel_mx.sources.dof_ledger import DiscoveryLedger


def _snapshot_digest(directory: Path) -> str:
    ledger_path = directory / "ledger.jsonl"
    with ledger_path.open("rb") as ledger:
        digest = file_digest(ledger, "sha256").hexdigest()
    if not DiscoveryLedger(ledger_path).read():
        raise ValueError("discovery ledger has no events")
    return digest


def seal(directory: Path) -> None:
    digest = _snapshot_digest(directory)
    (directory / "ledger.sha256").write_text(f"{digest}\n", encoding="ascii")


def verify(directory: Path) -> None:
    expected = (directory / "ledger.sha256").read_text(encoding="ascii").strip()
    if expected != _snapshot_digest(directory):
        raise ValueError("discovery ledger checksum mismatch")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["seal", "verify"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        (seal if args.command == "seal" else verify)(args.directory)
    except (OSError, ValueError) as error:
        parser.exit(1, f"DOF ledger snapshot failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
