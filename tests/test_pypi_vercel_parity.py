from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts import check_pypi_vercel_parity
from scripts.check_pypi_vercel_parity import _assert_parity, _expected_identity


def test_expected_identity_uses_verified_cache_artifact_hashes(tmp_path: Path) -> None:
    database = tmp_path / "data-2026.12.14.r0001" / "arancel_mx.duckdb"
    database.parent.mkdir()
    database.write_bytes(b"duckdb-fixture")
    manifest = database.with_name("manifest.json")
    manifest.write_bytes(b'{"dataset_version":"2026.12.14.r0001"}\n')

    expected = _expected_identity(
        {
            "dataset_version": "2026.12.14.r0001",
            "path": str(database),
        }
    )

    assert expected == {
        "dataset_tag": "data-2026.12.14.r0001",
        "release_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "release_duckdb_sha256": hashlib.sha256(database.read_bytes()).hexdigest(),
    }


def test_tag_lag_is_retryable_but_matching_tag_hash_mismatch_is_fatal() -> None:
    expected = {
        "dataset_tag": "data-2026.12.14.r0001",
        "release_manifest_sha256": "a" * 64,
        "release_duckdb_sha256": "b" * 64,
    }
    stale = {"dataset_tag": "data-2026.12.13.r0001"}
    assert _assert_parity(expected, stale) is False

    current_but_corrupt = {
        "dataset_tag": expected["dataset_tag"],
        "release_verified": True,
        "release_manifest_sha256": "c" * 64,
        "release_duckdb_sha256": expected["release_duckdb_sha256"],
    }
    with pytest.raises(ValueError, match="release_manifest_sha256 mismatch"):
        _assert_parity(expected, current_but_corrupt)


def test_check_parity_retries_tag_lag_then_accepts_matching_hashes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "data-2026.12.14.r0001" / "arancel_mx.duckdb"
    database.parent.mkdir()
    database.write_bytes(b"duckdb-fixture")
    manifest = database.with_name("manifest.json")
    manifest.write_bytes(b'{"dataset_version":"2026.12.14.r0001"}\\n')
    package_json = tmp_path / "package.json"
    package_json.write_text(
        json.dumps({
            "dataset_version": "2026.12.14.r0001",
            "path": str(database),
            "release_verified": True,
        }),
        encoding="utf-8",
    )
    expected = _expected_identity(json.loads(package_json.read_text(encoding="utf-8")))
    responses = [
        {"dataset_tag": "data-2026.12.13.r0001"},
        {
            **expected,
            "release_verified": True,
        },
    ]
    sleeps: list[float] = []
    monkeypatch.setattr(
        check_pypi_vercel_parity,
        "_fetch_metadata",
        lambda _url: responses.pop(0),
    )
    monkeypatch.setattr(check_pypi_vercel_parity.time, "sleep", sleeps.append)

    check_pypi_vercel_parity.check_parity(
        package_json, "https://example.invalid/meta.json", attempts=2, delay=3
    )

    assert responses == []
    assert sleeps == [3]


def test_check_parity_reselects_latest_package_after_vercel_advances(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "arancel_mx.duckdb"
    database.write_bytes(b"old database")
    database.with_name("manifest.json").write_bytes(b"old manifest")
    package_json = tmp_path / "package.json"
    package_json.write_text(json.dumps({
        "dataset_version": "2026.12.15",
        "path": str(database),
        "release_verified": True,
    }), encoding="utf-8")
    new_identity = {
        "dataset_tag": "data-2026.12.15.r0001",
        "release_manifest_sha256": "a" * 64,
        "release_duckdb_sha256": "b" * 64,
    }
    refreshed_from: list[str] = []

    def refresh(previous: dict[str, str]) -> dict[str, str]:
        refreshed_from.append(previous["dataset_tag"])
        return new_identity

    monkeypatch.setattr(check_pypi_vercel_parity, "_refresh_expected_identity", refresh)
    monkeypatch.setattr(
        check_pypi_vercel_parity, "_fetch_metadata",
        lambda _: {**new_identity, "release_verified": True},
    )

    check_pypi_vercel_parity.check_parity(
        package_json, "https://example.invalid/meta.json", attempts=2, delay=0
    )

    assert refreshed_from == ["data-2026.12.15"]


def test_refresh_pins_bundle_verification_to_the_sdk_selected_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "data-2026.12.15.r0001" / "arancel_mx.duckdb"
    database.parent.mkdir()
    database.write_bytes(b"current database")
    database.with_name("manifest.json").write_bytes(b"current manifest")
    calls: list[tuple[str, ...]] = []

    def run_sdk(*args: str) -> dict[str, object]:
        calls.append(args)
        result: dict[str, object] = {"path": str(database)}
        if args[1] == "verify":
            result.update(dataset_version="2026.12.15.r0001", release_verified=True)
        return result

    monkeypatch.setattr(check_pypi_vercel_parity, "_sdk_json", run_sdk)
    result = check_pypi_vercel_parity._refresh_expected_identity({"dataset_tag": "data-2026.12.15"})

    assert calls == [
        ("data", "download"),
        ("data", "verify", "--dataset", "data-2026.12.15.r0001", "--bundle"),
    ]
    assert result["dataset_tag"] == "data-2026.12.15.r0001"
    assert result["release_duckdb_sha256"] == hashlib.sha256(database.read_bytes()).hexdigest()


def test_refresh_keeps_the_verified_version_if_latest_has_not_advanced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = {"dataset_tag": "data-2026.12.15"}

    def run_sdk(*args: str) -> dict[str, str]:
        assert args == ("data", "download")
        return {"path": "/cache/data-2026.12.15/arancel_mx.duckdb"}

    monkeypatch.setattr(check_pypi_vercel_parity, "_sdk_json", run_sdk)

    assert check_pypi_vercel_parity._refresh_expected_identity(expected) == expected
