"""Verify the wheel and sdist served by PyPI or TestPyPI against the build-once artifact."""

from __future__ import annotations

import argparse
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import urlopen


_INDEXES = {
    "pypi": ("pypi.org", "files.pythonhosted.org"),
    "testpypi": ("test.pypi.org", "test-files.pythonhosted.org"),
}


class PublicationPending(RuntimeError):
    """The public index or CDN has not served all expected artifacts yet."""


def _read_url(url: str, *, limit: int) -> bytes:
    try:
        with urlopen(url, timeout=30) as response:  # noqa: S310 - callers constrain HTTPS origins
            final_url = urlsplit(response.geturl())
            if final_url.scheme != "https" or final_url.netloc != urlsplit(url).netloc:
                raise ValueError("PyPI response was redirected to a different origin")
            content = response.read(limit + 1)
    except HTTPError as exc:
        if exc.code in {404, 429} or 500 <= exc.code < 600:
            raise PublicationPending(f"temporary PyPI HTTP status {exc.code}") from exc
        raise
    except (OSError, HTTPException) as exc:
        # URLError, timeouts, resets and IncompleteRead mid-response are transient;
        # the caller's bounded retry budget decides when to give up.
        raise PublicationPending("temporary PyPI connection failure") from exc
    if len(content) > limit:
        raise ValueError("PyPI response exceeds the expected size")
    return content


def _expected_hashes(directory: Path, version: str) -> dict[str, str]:
    expected_names = {f"arancel_mx-{version}-py3-none-any.whl", f"arancel_mx-{version}.tar.gz"}
    hashes: dict[str, str] = {}
    for line in (directory / "SHA256SUMS.package").read_text(encoding="ascii").splitlines():
        digest, _, filename = line.partition("  ")
        if filename not in expected_names or filename in hashes or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("invalid build-once package checksum record")
        hashes[filename] = digest
    if hashes.keys() != expected_names:
        raise ValueError("build-once checksums must identify the wheel and sdist")
    return hashes


def verify_distributions(version: str, build: Path, destination: Path, *, index: str = "pypi") -> None:
    expected = _expected_hashes(build, version)
    index_host, file_host = _INDEXES[index]
    url = f"https://{index_host}/pypi/arancel-mx/{quote(version, safe='')}/json"
    files = json.loads(_read_url(url, limit=2 * 1024 * 1024))["urls"]
    if not isinstance(files, list):
        raise ValueError("invalid PyPI distribution listing")
    urls: dict[str, str] = {}
    for file in files:
        name = file["filename"]
        if name not in expected or name in urls:
            raise ValueError(f"unexpected or duplicate PyPI distribution: {name}")
        if file["digests"]["sha256"] != expected[name]:
            raise ValueError(f"PyPI checksum differs from the build-once checksum: {name}")
        download = file["url"]
        parsed = urlsplit(download)
        if parsed.scheme != "https" or parsed.netloc != file_host:
            raise ValueError(f"invalid PyPI distribution origin: {name}")
        urls[name] = download
    if urls.keys() != expected.keys():
        raise PublicationPending("PyPI has not listed both distributions for this version")

    verified = {}
    for name, download in sorted(urls.items()):
        size = (build / name).stat().st_size
        content = _read_url(download, limit=size)
        if len(content) != size or hashlib.sha256(content).hexdigest() != expected[name]:
            raise ValueError(f"downloaded PyPI file differs from the build-once bytes: {name}")
        verified[name] = content

    destination.mkdir(parents=True, exist_ok=True)
    for name, content in verified.items():
        (destination / name).write_bytes(content)
        print(f"{expected[name]}  {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--index", choices=tuple(_INDEXES), default="pypi")
    parser.add_argument("--attempts", type=int, default=20)
    parser.add_argument("--delay-seconds", type=float, default=15)
    args = parser.parse_args(argv)
    if args.attempts < 1 or args.delay_seconds < 0:
        parser.error("attempts must be positive and delay must not be negative")
    for attempt in range(1, args.attempts + 1):
        try:
            verify_distributions(args.version, args.build, args.destination, index=args.index)
            return 0
        except PublicationPending as exc:
            print(f"{args.index} attempt {attempt}/{args.attempts}: {exc}", file=sys.stderr)
            if attempt < args.attempts:
                time.sleep(args.delay_seconds)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            print(f"{args.index} distribution verification failed: {exc}", file=sys.stderr)
            return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
