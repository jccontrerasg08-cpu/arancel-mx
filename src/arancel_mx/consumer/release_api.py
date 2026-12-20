"""Exact, immutable discovery of public ``data-*`` GitHub Releases."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
import re
from types import MappingProxyType
from typing import Any, Mapping
from urllib.parse import urlparse

import requests

from arancel_mx.consumer.errors import (
    DatasetDownloadError,
    DatasetIntegrityError,
    DatasetVersionNotFoundError,
)
from arancel_mx.release.package import PUBLIC_RELEASE_ASSETS


_REPOSITORY = "jccontrerasg08-cpu/arancel-mx"
_API_ROOT = f"https://api.github.com/repos/{_REPOSITORY}"
_DATA_TAG_RE = re.compile(r"data-([0-9]{4}\.[0-9]{2}\.[0-9]{2})(?:\.r(?!0000)[0-9]{4})?")
_API_DIGEST_RE = re.compile(r"^sha256:([0-9a-fA-F]{64})$")
_MAX_LIST_PAGES = 10
_PAGE_SIZE = 100

EXPECTED_ASSETS = frozenset(PUBLIC_RELEASE_ASSETS)


@dataclass(frozen=True, slots=True)
class ReleaseAsset:
    """One immutable asset resolved from a specific data release."""

    asset_id: int
    name: str
    url: str
    size: int
    api_sha256: str | None


@dataclass(frozen=True, slots=True)
class DataRelease:
    """One validated immutable GitHub data release."""

    tag: str
    release_id: int
    assets_by_name: Mapping[str, ReleaseAsset]


def _require_mapping(value: object, *, context: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise DatasetIntegrityError(f"{context} must be a JSON object")
    return value


def _require_int(value: object, *, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DatasetIntegrityError(f"{context} must be an integer")
    return value


def _valid_data_tag(tag: str) -> bool:
    match = _DATA_TAG_RE.fullmatch(tag)
    if match is None:
        return False
    try:
        date.fromisoformat(match.group(1).replace(".", "-"))
    except ValueError:
        return False
    return True


def _parse_api_digest(value: object, *, asset_name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise DatasetIntegrityError(f"malformed GitHub digest for asset {asset_name}")
    match = _API_DIGEST_RE.fullmatch(value)
    if match is None:
        raise DatasetIntegrityError(f"malformed GitHub digest for asset {asset_name}")
    return match.group(1).lower()


def _parse_asset(value: object, *, tag: str) -> ReleaseAsset:
    payload = _require_mapping(value, context="release asset")
    name = payload.get("name")
    if not isinstance(name, str) or not name:
        raise DatasetIntegrityError("release asset name must be a non-empty string")

    url = payload.get("browser_download_url")
    if not isinstance(url, str) or not url:
        raise DatasetIntegrityError(f"release asset {name} is missing browser_download_url")
    expected_path = f"/{_REPOSITORY}/releases/download/{tag}/{name}"
    parsed = urlparse(url)
    # The session sends the user's GitHub token, so the download must stay on github.com.
    if parsed.scheme != "https" or parsed.netloc != "github.com":
        raise DatasetIntegrityError(f"release asset {name} must download from https://github.com")
    if parsed.path != expected_path or parsed.params or parsed.query or parsed.fragment:
        raise DatasetIntegrityError(
            f"release asset {name} does not use an exact release download URL"
        )

    asset_id = _require_int(payload.get("id"), context=f"asset {name} id")
    size = _require_int(payload.get("size"), context=f"asset {name} size")
    if size < 0:
        raise DatasetIntegrityError(f"asset {name} size must not be negative")

    return ReleaseAsset(
        asset_id=asset_id,
        name=name,
        url=url,
        size=size,
        api_sha256=_parse_api_digest(payload.get("digest"), asset_name=name),
    )


def _parse_release(value: object) -> DataRelease:
    payload = _require_mapping(value, context="GitHub release")

    tag = payload.get("tag_name")
    if not isinstance(tag, str) or not _valid_data_tag(tag):
        raise DatasetIntegrityError("GitHub latest release is not a valid data release tag")
    if payload.get("draft") is not False:
        raise DatasetIntegrityError(f"data release {tag} is draft or has invalid draft state")
    if payload.get("prerelease") is not False:
        raise DatasetIntegrityError(
            f"data release {tag} is prerelease or has invalid prerelease state"
        )

    release_id = _require_int(payload.get("id"), context="release id")
    raw_assets = payload.get("assets")
    if not isinstance(raw_assets, list):
        raise DatasetIntegrityError(f"data release {tag} assets must be a list")

    assets: dict[str, ReleaseAsset] = {}
    for raw_asset in raw_assets:
        asset = _parse_asset(raw_asset, tag=tag)
        if asset.name in assets:
            raise DatasetIntegrityError(
                f"data release {tag} contains duplicate asset name {asset.name}"
            )
        assets[asset.name] = asset

    actual_names = frozenset(assets)
    if actual_names != EXPECTED_ASSETS:
        missing = sorted(EXPECTED_ASSETS - actual_names)
        extra = sorted(actual_names - EXPECTED_ASSETS)
        raise DatasetIntegrityError(
            f"data release {tag} asset set mismatch: missing={missing} extra={extra}"
        )

    return DataRelease(
        tag=tag,
        release_id=release_id,
        assets_by_name=MappingProxyType(dict(assets)),
    )


class GitHubReleaseClient:
    """Resolve public data releases without relying on mutable download aliases."""

    def __init__(self, session: requests.Session, *, timeout: float) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        self._session = session
        self._timeout = float(timeout)

    def _release_page(self, page: int) -> tuple[list[object], bool]:
        url = f"{_API_ROOT}/releases"
        try:
            response = self._session.get(
                url, params={"per_page": _PAGE_SIZE, "page": page}, timeout=self._timeout
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise DatasetDownloadError(
                f"failed to query GitHub releases: {url}"
            ) from exc
        if not isinstance(payload, list):
            raise DatasetIntegrityError("GitHub releases listing must be a JSON array")
        return payload, "next" in response.links

    def latest(self) -> DataRelease:
        """Return the newest valid data release, ignoring package-only releases."""

        newest = max(self._public_data_payloads(), key=lambda entry: entry[0], default=None)
        if newest is None:
            raise DatasetVersionNotFoundError("no public data release found")
        return _parse_release(newest[1])

    def version(self, tag: str) -> DataRelease:
        """Resolve one exact data tag, mapping a GitHub 404 to the public error."""

        if not _valid_data_tag(tag):
            raise DatasetVersionNotFoundError(f"invalid data release tag: {tag}")

        url = f"{_API_ROOT}/releases/tags/{tag}"
        try:
            response = self._session.get(url, timeout=self._timeout)
            if response.status_code == 404:
                raise DatasetVersionNotFoundError(
                    f"dataset version not found: {tag}"
                )
            response.raise_for_status()
            payload = response.json()
        except DatasetVersionNotFoundError:
            raise
        except requests.RequestException as exc:
            raise DatasetDownloadError(
                f"failed to query GitHub releases for {tag}"
            ) from exc

        release = _parse_release(payload)
        if release.tag != tag:
            raise DatasetIntegrityError(
                f"GitHub release tag mismatch: requested={tag} resolved={release.tag}"
            )
        return release

    def list(self) -> tuple[DataRelease, ...]:
        """Return valid data releases newest first with bounded pagination."""

        releases = [_parse_release(payload) for _, payload in self._public_data_payloads()]
        return tuple(sorted(releases, key=lambda release: release.tag, reverse=True))

    def _public_data_payloads(self) -> Iterator[tuple[str, Mapping[str, Any]]]:
        for page in range(1, _MAX_LIST_PAGES + 1):
            payload, has_next = self._release_page(page)
            for item in payload:
                release_payload = _require_mapping(item, context="GitHub release")
                tag = release_payload.get("tag_name")
                # Package and other non-data releases are expected in this repository.
                # A tag claiming the data namespace must never be silently skipped:
                # otherwise a malformed newest dataset can make an older release look current.
                if not isinstance(tag, str) or not tag.startswith("data-"):
                    continue
                draft, prerelease = release_payload.get("draft"), release_payload.get("prerelease")
                if not isinstance(draft, bool) or not isinstance(prerelease, bool):
                    raise DatasetIntegrityError(f"data release {tag} has invalid publication flags")
                # Drafts (visible with a token) and prereleases are not published data,
                # so a temporary tag on one must not block selecting a public release.
                if draft or prerelease:
                    continue
                if not _valid_data_tag(tag):
                    raise DatasetIntegrityError(f"malformed data release tag: {tag!r}")
                yield tag, release_payload
            if not has_next:
                return

        raise DatasetDownloadError(
            f"GitHub releases listing did not reach the end within {_MAX_LIST_PAGES} pages"
        )
