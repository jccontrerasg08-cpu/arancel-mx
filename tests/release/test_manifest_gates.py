"""Every fail-closed check in verify_release rejects a bad manifest or artifact.

Each case breaks one field of an otherwise valid release and expects the
matching error, so a check that stops firing fails here.
"""
from __future__ import annotations

import json

import pytest

from arancel_mx.release.package import verify_release
from tests.release.test_package import _fixture


def _set(path, value):
    def mutate(manifest):
        target = manifest
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return mutate


def _drop(key):
    return lambda manifest: manifest.pop(key)


MANIFEST_CASES = [
    ("validation_status", _set(["validation_status"], "failed"), "validation status is not passed"),
    ("schema_version", _set(["schema_version"], "1"), "schema_version must be 2"),
    ("registry_sha256", _set(["registry_sha256"], "not-a-digest"), "registry_sha256 is invalid"),
    ("row_count zero", _set(["row_count"], 0), "row_count must be a positive integer"),
    ("row_count bool", _set(["row_count"], True), "row_count must be a positive integer"),
    ("level_counts keys", _set(["level_counts"], {"hs2": 1}), "level_counts is not canonical"),
    ("level_counts negative", _set(["level_counts", "hs4"], -1), "level_counts contains invalid values"),
    ("level_counts sum", _set(["level_counts", "hs4"], 3), "level_counts does not match row_count"),
    ("reconciliation not an object", _set(["reconciliation"], []), "reconciliation is not publishable"),
    ("error_codes", _set(["reconciliation", "error_codes"], ["E1"]), "reconciliation.error_codes must be empty"),
    ("discrepancies", _set(["reconciliation", "discrepancies"], [{"x": 1}]), "reconciliation.discrepancies must be empty"),
    ("legal ids", _set(["reconciliation", "legal_document_ids"], "doc-1"), "reconciliation.legal_document_ids must be a list"),
    ("source_identity", _set(["source_identity"], []), "source_identity must be a non-empty list"),
    ("nico_coverage", _set(["nico_coverage"], []), "nico_coverage must be an object"),
    ("artifact set", _drop("artifact_sha256"), "artifact set is not canonical"),
]


def _write(release, mutate):
    path = release / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    mutate(manifest)
    path.write_text(json.dumps(manifest), encoding="utf-8")


@pytest.mark.parametrize(("case", "mutate", "message"), MANIFEST_CASES, ids=[c[0] for c in MANIFEST_CASES])
def test_verify_release_rejects_each_broken_manifest_field(tmp_path, case, mutate, message):
    release, _sources = _fixture(tmp_path)
    _write(release, mutate)
    with pytest.raises(ValueError, match=message):
        verify_release(release)


def test_verify_release_rejects_a_manifest_that_is_not_an_object(tmp_path):
    release, _sources = _fixture(tmp_path)
    (release / "manifest.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        verify_release(release)


def test_verify_release_rejects_a_malformed_artifact_digest(tmp_path):
    release, _sources = _fixture(tmp_path)
    path = release / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    name = next(iter(manifest["artifact_sha256"]))
    manifest["artifact_sha256"][name] = "zz"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Release artifact checksum is invalid"):
        verify_release(release)


def test_verify_release_rejects_a_tampered_artifact(tmp_path):
    release, _sources = _fixture(tmp_path)
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    name = next(iter(manifest["artifact_sha256"]))
    (release / name).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Release artifact checksum mismatch"):
        verify_release(release)


def _rewrite_checksums(release, edit):
    path = release / "SHA256SUMS"
    lines = path.read_text(encoding="ascii").splitlines()
    path.write_text("\n".join(edit(lines)) + "\n", encoding="ascii")


def test_verify_release_rejects_a_wrong_sha256sums_digest(tmp_path):
    # Manifest and artifacts stay intact, so only the SHA256SUMS loop can fail.
    release, _sources = _fixture(tmp_path)

    def wrong_digest(lines):
        digest, name = lines[0].split("  ")
        return [f"{'0' * 64 if digest != '0' * 64 else '1' * 64}  {name}", *lines[1:]]

    _rewrite_checksums(release, wrong_digest)
    with pytest.raises(ValueError, match="SHA256SUMS checksum mismatch"):
        verify_release(release)


def test_verify_release_rejects_a_malformed_sha256sums_line(tmp_path):
    release, _sources = _fixture(tmp_path)
    _rewrite_checksums(release, lambda lines: ["not-a-digest  manifest.json", *lines[1:]])
    with pytest.raises(ValueError, match="Invalid checksum line"):
        verify_release(release)


def test_verify_release_rejects_a_duplicate_sha256sums_entry(tmp_path):
    release, _sources = _fixture(tmp_path)
    _rewrite_checksums(release, lambda lines: [*lines, lines[0]])
    with pytest.raises(ValueError, match="Duplicate checksum entry"):
        verify_release(release)
