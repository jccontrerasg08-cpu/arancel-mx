"""Keep docs/platform/source-registry-consumers.md in step with the code."""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "platform" / "source-registry-consumers.md"
SCANNED = ("src", "scripts", "frontend/src")
SUFFIXES = {".py", ".js", ".jsx", ".mjs"}
RAW = re.compile(r"source_registry\.json")
LOADER = re.compile(r"\bload_source_registry\b")


def _readers(pattern: re.Pattern[str]) -> set[str]:
    found = set()
    for top in SCANNED:
        for path in (ROOT / top).rglob("*"):
            if path.suffix not in SUFFIXES or "static" in path.parts:
                continue
            if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
                found.add(path.relative_to(ROOT).as_posix())
    return found


def _documented(section: str) -> set[str]:
    text = DOC.read_text(encoding="utf-8")
    body = text.split(f"## {section}", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"^\| `([^`]+)`", body, flags=re.M))


def test_every_loader_consumer_is_documented() -> None:
    readers = _readers(LOADER) - {"src/arancel_mx/sources/registry.py"}
    assert readers == _documented("A través del cargador")


def test_every_raw_reader_is_documented() -> None:
    assert _readers(RAW) == _documented("Lecturas directas del archivo (a propósito)")


def test_monitor_reads_pages_through_the_validating_loader() -> None:
    from scripts import monitor_sources

    from arancel_mx.sources.registry import load_source_registry

    registry = load_source_registry()
    pages = monitor_sources.official_pages(2026)
    for key in monitor_sources.REGISTERED_PAGES:
        assert pages[key] == registry[key].canonical_page
