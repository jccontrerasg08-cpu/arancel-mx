"""Repository-wide guards for local Markdown links and malformed table escapes."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\((?:<([^>]+)>|([^\s)]+))")
MARKDOWN_RE = re.compile(r"\.md$", re.IGNORECASE)


def _markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if not any(part in {".git", "node_modules", ".venv", "__pycache__"} for part in path.parts)
    )


def test_relative_markdown_links_resolve_to_repository_files() -> None:
    broken: list[str] = []
    for source in _markdown_files():
        text = source.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            target = match.group(1) or match.group(2) or ""
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or target.startswith("/") or not parsed.path:
                continue
            path = unquote(parsed.path)
            if not MARKDOWN_RE.search(path):
                continue
            resolved = (source.parent / path).resolve()
            if not resolved.is_file():
                broken.append(f"{source.relative_to(ROOT)} -> {target}")

    assert not broken, "Broken relative Markdown links:\n" + "\n".join(broken)


def test_markdown_tables_do_not_contain_literal_escaped_newline_rows() -> None:
    malformed: list[str] = []
    for source in _markdown_files():
        text = source.read_text(encoding="utf-8")
        if re.search(r"\\\\n\\|", text):
            malformed.append(str(source.relative_to(ROOT)))

    assert not malformed, "Literal \\n before a Markdown table row: " + ", ".join(malformed)
