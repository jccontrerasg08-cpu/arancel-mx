"""certify_bundle rejects every malformed official-sources archive.

Each case rebuilds the archive of an otherwise valid bundle with one defect,
so a check in _read_source_archive or _certify_source_provenance that stops
firing fails here.
"""
from __future__ import annotations

import json
from pathlib import Path
import tarfile

import pytest

from arancel_mx.certification.bundle import certify_bundle
from tests.certification.test_bundle import SOURCE_BYTES, _bundle, _capture, _replace_archive

CAPTURE = "official-sources/source_capture.json"


def _encode(rows) -> bytes:
    return (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _write(release: Path, members: list[tuple[str, bytes]]) -> None:
    _replace_archive(release, [tarfile.TarInfo(name) for name, _ in members], [payload for _, payload in members])


def _sources() -> list[tuple[str, bytes]]:
    return [(f"official-sources/{name}", payload) for name, payload in sorted(SOURCE_BYTES.items())]


def _with_capture(rows) -> list[tuple[str, bytes]]:
    return [*_sources(), (CAPTURE, _encode(rows))]


def _first_filename() -> str:
    return str(_capture()[0]["filename"])


def _row_change(**changes):
    rows = _capture()
    rows[0].update(changes)
    return rows


CASES = [
    ("duplicate member", lambda: [*_with_capture(_capture()), _sources()[0]], "duplicate source archive member"),
    ("missing capture file", _sources, "missing source_capture.json"),
    ("capture not JSON", lambda: [*_sources(), (CAPTURE, b"{not json")], "source_capture.json is invalid"),
    ("capture not UTF-8", lambda: [*_sources(), (CAPTURE, b"\xff\xfe")], "source_capture.json is invalid"),
    ("capture empty list", lambda: _with_capture([]), "must be a non-empty list"),
    ("capture is an object", lambda: _with_capture({"rows": []}), "must be a non-empty list"),
    ("row not an object", lambda: _with_capture(["row"]), "row 0 must be an object"),
    ("row missing sha256", lambda: _with_capture(_row_change(sha256="")), "row 0 has invalid sha256"),
    ("row blank source_url", lambda: _with_capture(_row_change(source_url="  ")), "row 0 has invalid source_url"),
    ("filename with a path", lambda: _with_capture(_row_change(filename=f"sub/{_first_filename()}")), "row 0 has invalid filename"),
    ("duplicate filename", lambda: _with_capture([*_capture(), _capture()[0]]), "has invalid filename"),
    ("captured source missing", lambda: [m for m in _with_capture(_capture()) if m[0] != f"official-sources/{_first_filename()}"], "missing captured source"),
    ("unregistered extra file", lambda: [*_with_capture(_capture()), ("official-sources/extra.txt", b"extra")], "unregistered source files"),
]


@pytest.mark.parametrize(("case", "members", "message"), CASES, ids=[c[0] for c in CASES])
def test_certify_bundle_rejects_each_malformed_source_archive(tmp_path: Path, case, members, message):
    release = _bundle(tmp_path)
    _write(release, members())
    with pytest.raises(ValueError, match=message):
        certify_bundle(release)


def test_certify_bundle_rejects_a_duplicate_source_document_id(tmp_path: Path):
    release = _bundle(tmp_path)
    rows = _capture()
    assert len(rows) >= 2, "the fixture must capture at least two sources"
    rows[1]["source_document_id"] = rows[0]["source_document_id"]
    _write(release, _with_capture(rows))
    with pytest.raises(ValueError, match="duplicate source_document_id"):
        certify_bundle(release)
