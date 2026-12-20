"""Fail-closed parity check between the installed PyPI dataset and Vercel."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

import requests


_DATA_TAG = re.compile(r"data-[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.r(?!0000)[0-9]{4})?")


class RetryableMetadataError(RuntimeError):
    """A transport or deployment-propagation condition safe to retry."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _expected_identity(package: dict[str, object]) -> dict[str, str]:
    dataset_version = package.get("dataset_version")
    database_path_value = package.get("path")
    if not isinstance(dataset_version, str) or not dataset_version.strip():
        raise ValueError("PyPI verification output has no dataset_version")
    if not isinstance(database_path_value, str) or not database_path_value.strip():
        raise ValueError("PyPI verification output has no database path")
    database_path = Path(database_path_value)
    manifest_path = database_path.with_name("manifest.json")
    if not database_path.is_file() or not manifest_path.is_file():
        raise ValueError("verified PyPI cache is missing its database or manifest")
    return {
        "dataset_tag": "data-" + dataset_version,
        "release_manifest_sha256": _sha256_file(manifest_path),
        "release_duckdb_sha256": _sha256_file(database_path),
    }


def _fetch_metadata(url: str) -> dict[str, object]:
    try:
        response = requests.get(url, headers={"Cache-Control": "no-cache"}, timeout=30)
    except (requests.Timeout, requests.ConnectionError) as exc:
        raise RetryableMetadataError(f"temporary Vercel metadata transport error: {exc}") from exc
    if response.status_code == 429 or response.status_code >= 500:
        raise RetryableMetadataError(
            f"temporary Vercel metadata HTTP status: {response.status_code}"
        )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Vercel metadata response must be a JSON object")
    return payload


def _dataset_tag(value: object) -> str:
    if not isinstance(value, str) or _DATA_TAG.fullmatch(value) is None:
        raise ValueError(f"invalid data release tag: {value!r}")
    return value


def _verified_identity(package: object) -> dict[str, str]:
    if not isinstance(package, dict):
        raise ValueError("PyPI verification output must be a JSON object")
    if package.get("release_verified") is not True:
        raise ValueError("PyPI package reports release_verified=false")
    expected = _expected_identity(package)
    _dataset_tag(expected["dataset_tag"])
    return expected


def _sdk_json(*args: str) -> object:
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-I", "-m", "arancel_mx", *args, "--format", "json"],
        check=True, stdout=subprocess.PIPE, text=True,
    )
    return json.loads(result.stdout)


def _refresh_expected_identity(expected: dict[str, str]) -> dict[str, str]:
    # Ask the installed SDK to resolve GitHub's current release. The site tag
    # alone cannot select or authorize a replacement for a verified dataset.
    downloaded = _sdk_json("data", "download")
    path = downloaded.get("path") if isinstance(downloaded, dict) else None
    if not isinstance(path, str) or not path:
        raise ValueError("PyPI download output has no database path")
    tag = _dataset_tag(Path(path).parent.name)
    if tag <= expected["dataset_tag"]:
        return expected
    refreshed = _verified_identity(_sdk_json("data", "verify", "--dataset", tag, "--bundle"))
    if refreshed["dataset_tag"] != tag:
        raise ValueError(f"PyPI verification returned a different release from {tag}")
    return refreshed


def _assert_parity(expected: dict[str, str], site: dict[str, object]) -> bool:
    actual_tag = _dataset_tag(site.get("dataset_tag"))
    if actual_tag != expected["dataset_tag"]:
        print(
            f"Vercel dataset tag is not converged: expected={expected['dataset_tag']} "
            f"actual={actual_tag!r}"
        )
        return False
    if site.get("release_verified") is not True:
        raise ValueError("Vercel reports release_verified=false")
    for field in ("release_manifest_sha256", "release_duckdb_sha256"):
        actual = site.get(field)
        if not isinstance(actual, str) or actual != expected[field]:
            raise ValueError(
                f"Vercel {field} mismatch: expected={expected[field]} actual={actual!r}"
            )
    return True


def check_parity(
    package_json: Path,
    site_url: str,
    *,
    attempts: int = 4,
    delay: float = 5,
) -> str:
    if attempts < 1 or delay < 0:
        raise ValueError("attempts must be positive and delay must not be negative")
    package = json.loads(package_json.read_text(encoding="utf-8"))
    expected = _verified_identity(package)
    last_error: Exception | None = None
    last_tag: str | None = None
    for attempt in range(1, attempts + 1):
        try:
            site = _fetch_metadata(site_url)
            last_error = None
            last_tag = _dataset_tag(site.get("dataset_tag"))
            if _assert_parity(expected, site):
                print(f"PyPI and Vercel dataset: {expected['dataset_tag']}")
                print(f"manifest SHA-256: {expected['release_manifest_sha256']}")
                print(f"DuckDB SHA-256: {expected['release_duckdb_sha256']}")
                return expected["dataset_tag"]
            if attempt < attempts and last_tag > expected["dataset_tag"]:
                expected = _refresh_expected_identity(expected)
        except RetryableMetadataError as exc:
            last_error = exc
            print(f"Retryable metadata condition ({attempt}/{attempts}): {exc}", file=sys.stderr)
        if attempt < attempts:
            time.sleep(delay)
    if last_error is not None:
        raise RuntimeError(
            f"Vercel metadata did not become available after {attempts} attempts: {last_error}"
        ) from last_error
    raise RuntimeError(
        f"PyPI/Vercel dataset tag did not converge after {attempts} attempts: "
        f"PyPI={expected['dataset_tag']} Vercel={last_tag}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-json", required=True, type=Path)
    parser.add_argument("--site-url", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    parser.add_argument("--delay", type=float, default=5)
    args = parser.parse_args()
    try:
        tag = check_parity(
            args.package_json,
            args.site_url,
            attempts=args.attempts,
            delay=args.delay,
        )
        subprocess.run(  # noqa: S603
            [sys.executable, "-I", "-m", "arancel_mx", "lookup", "01012101", "--dataset", tag, "--offline"],
            check=True,
        )
    except (OSError, ValueError, RuntimeError, requests.RequestException, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
