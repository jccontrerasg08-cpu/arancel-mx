"""Fail-closed parity check between the installed PyPI dataset and Vercel."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import requests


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
        response = requests.get(url, timeout=30)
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


def _assert_parity(expected: dict[str, str], site: dict[str, object]) -> bool:
    actual_tag = site.get("dataset_tag")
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
) -> None:
    if attempts < 1 or delay < 0:
        raise ValueError("attempts must be positive and delay must not be negative")
    package = json.loads(package_json.read_text(encoding="utf-8"))
    if not isinstance(package, dict):
        raise ValueError("PyPI verification output must be a JSON object")
    if package.get("release_verified") is not True:
        raise ValueError("PyPI package reports release_verified=false")
    expected = _expected_identity(package)
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            site = _fetch_metadata(site_url)
            last_error = None
            if _assert_parity(expected, site):
                print(f"PyPI and Vercel dataset: {expected['dataset_tag']}")
                print(f"manifest SHA-256: {expected['release_manifest_sha256']}")
                print(f"DuckDB SHA-256: {expected['release_duckdb_sha256']}")
                return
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
        f"PyPI/Vercel dataset tag did not converge after {attempts} attempts"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-json", required=True, type=Path)
    parser.add_argument("--site-url", required=True)
    parser.add_argument("--attempts", type=int, default=4)
    parser.add_argument("--delay", type=float, default=5)
    args = parser.parse_args()
    try:
        check_parity(
            args.package_json,
            args.site_url,
            attempts=args.attempts,
            delay=args.delay,
        )
    except (OSError, ValueError, RuntimeError, requests.RequestException) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
