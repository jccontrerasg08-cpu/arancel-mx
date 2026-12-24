"""Write the validated freshness output consumed by the trade-map refresh gate."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

_ALLOWED = frozenset({"true", "false"})


def render_refresh_output(payload: Any) -> str:
    if not isinstance(payload, dict) or set(payload) != {"refresh_required"}:
        raise ValueError("expected exactly one refresh_required field")
    value = payload["refresh_required"]
    if not isinstance(value, str) or value not in _ALLOWED:
        raise ValueError("refresh_required must be the literal true or false")
    return f"refresh_required={value}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--values-json", type=Path, required=True)
    args = parser.parse_args()
    output = os.environ.get("GITHUB_OUTPUT", "")
    if not output:
        raise ValueError("GITHUB_OUTPUT is not set")
    payload = json.loads(args.values_json.read_text(encoding="utf-8"))
    rendered = render_refresh_output(payload)
    with Path(output).open("a", encoding="utf-8") as stream:
        stream.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
