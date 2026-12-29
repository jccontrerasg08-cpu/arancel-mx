"""Merge a validated discovery snapshot into the durable append-only ledger."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from arancel_mx.sources.dof_ledger import DiscoveryLedger


def merge_ledgers(current_path: Path, incoming_path: Path) -> int:
    """Merge an incoming ledger snapshot only when it extends the durable chain."""
    return DiscoveryLedger(current_path).merge_extension(incoming_path)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", type=Path, required=True, help="checked-out durable ledger path")
    parser.add_argument("--incoming", type=Path, required=True, help="validated discovery snapshot path")
    args = parser.parse_args(argv)
    appended = merge_ledgers(args.current, args.incoming)
    print(f"appended_events={appended}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
