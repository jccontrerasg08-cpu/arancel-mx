"""The CLI examples shown on /documentation and /release-analytics must parse with the real CLI."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from arancel_mx.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("frontend/src/content.js", "frontend/src/release-analytics-page.jsx")
COMMAND = re.compile(r"(?:example: '|<code>)(arancel-mx [^'<]+)")


def _examples() -> list[str]:
    found: list[str] = []
    for name in SOURCES:
        found.extend(COMMAND.findall((ROOT / name).read_text(encoding="utf-8")))
    return found


def test_examples_are_found() -> None:
    assert len(_examples()) >= 4


@pytest.mark.parametrize("command", _examples())
def test_example_parses(command: str) -> None:
    argv = shlex.split(command)[1:]
    build_parser().parse_args(argv)
