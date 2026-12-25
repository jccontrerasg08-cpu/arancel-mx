from __future__ import annotations

from datetime import date
import gzip
import json
from pathlib import Path
import re

import pytest

import scripts.decree_review_draft as drafts
from scripts.decree_review_draft import capture_section, capture_verdict
from scripts.review_signoff import blockers

FIXTURE = Path("tests/fixtures/dof-diff-lab/2026-11-24-5804791.json")
SIGNED = Path("docs/research/decrees/2026-11-24-nota-5804791-5d9cec4b.md")
ROW = re.compile(r"^\| \d+ \| `([^`]+)` \| `([^`]+)` \| (alta|supresión) \| (.*?) \| ")
TEXT = "Fracción Arancelaria\nNICO\nDescripción NICO\n3917.40.01\n01\nDe polipropileno (P.P.).\n3917.40.01\n00\nSUPRIMIDO\n"


def document(rows: list[tuple[str, str, str, str]]) -> dict[str, object]:
    return {"note": 5804791, "published_at": "2026-11-24",
            "rows": [{"operation": op, "cells": [f, n, d]} for f, n, op, d in rows]}


def test_rows_that_match_the_capture_word_for_word() -> None:
    assert capture_verdict(TEXT, "3917.40.01", "01", "De  polipropileno (P.P.).") == "coincide"
    assert capture_verdict(TEXT, "3917.40.01", "00", "SUPRIMIDO") == "coincide"


def test_a_row_that_differs_quotes_the_capture_and_blocks_the_signature() -> None:
    verdict = capture_verdict(TEXT, "3917.40.01", "01", "De polietileno (P.E.).")
    assert verdict == "difiere: «De polipropileno (P.P.).»"
    section = "\n".join(capture_section(document([("3917.40.01", "01", "nico", "De polietileno (P.E.).")]),
                                        {"text": TEXT, "text_sha256": "a" * 64}))
    assert "0 coinciden, 1 difieren" in section and "`" + "a" * 64 + "`" in section
    assert blockers(section) == ["fila 1: difiere de la captura independiente y sin nota en «Correcto (persona)»"]
    assert blockers(section.replace("| ☐ |", "| ☑ el PDF oficial dice «De polietileno (P.E.).» |")) == []


def test_a_row_or_note_missing_from_the_capture_is_reported_and_does_not_block() -> None:
    assert capture_verdict(TEXT, "8609.00.01", "01", "Contenedores") == "no encontrada"
    missing = "\n".join(capture_section(document([("3917.40.01", "01", "nico", "x")]), None))
    assert "Captura no disponible" in missing and "`texto-2026-11`" in missing and blockers(missing) == []


def test_rate_rows_look_for_the_description_after_the_fraction() -> None:
    text = "TARIFA\n0302.89.01\nTotoabas en vida libre.\nKg\n15\nProhibida\n"
    assert capture_verdict(text, "0302.89.01", None, "Totoabas en vida libre.") == "coincide"
    assert capture_verdict(text, "0302.89.01", None, "Totoabas de manejo intensivo").startswith("difiere: «0302.89.01 Totoabas")
    assert capture_verdict(text, "0303.89.01", None, "Totoabas") == "no encontrada"


def test_note_5804791_matches_its_independent_capture_15_of_15() -> None:
    capture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    rows = [ROW.match(line) for line in SIGNED.read_text(encoding="utf-8").splitlines()]
    rows = [m for m in rows if m]
    assert len(rows) == 15
    verdicts = [capture_verdict(capture["text"], m.group(1), m.group(2), m.group(4)) for m in rows]
    assert verdicts == ["coincide"] * 15
    assert capture["text_sha256"].startswith("4381c86a")


def test_download_reads_the_days_release_and_picks_the_note(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = gzip.compress(b'{"code": "1", "text": "otra"}\n{"code": "5804791", "text": "esta"}\n')
    seen = []

    class Response:
        def __enter__(self): return self
        def __exit__(self, *exc: object) -> None: return None
        def read(self) -> bytes: return payload

    monkeypatch.setattr(drafts.urllib.request, "urlopen", lambda url, timeout: seen.append(url) or Response())
    assert drafts.download_capture(5804791, date(2026, 11, 24)) == {"code": "5804791", "text": "esta"}
    assert seen == ["https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-2026-11/2026-11-24.jsonl.gz"]

    def missing(url: str, timeout: int) -> None:
        raise drafts.urllib.error.HTTPError(url, 404, "Not Found", None, None)  # type: ignore[arg-type]

    monkeypatch.setattr(drafts.urllib.request, "urlopen", missing)
    assert drafts.download_capture(5804791, date(2026, 11, 24)) is None
