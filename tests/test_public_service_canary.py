from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any

import pytest

from scripts import check_public_service
from scripts.check_public_service import check_public_contract

ROOT = Path(__file__).resolve().parents[1]


def test_public_service_canary_script_is_versioned() -> None:
    assert (ROOT / "scripts" / "check_public_service.py").is_file()


class _Response:
    def __init__(self, payload: Any, *, content_type: str = "application/json") -> None:
        self.status_code = 200
        self.headers = {"Content-Type": content_type}
        self.content = b"<html>Swagger UI</html>" if content_type == "text/html" else json.dumps(payload).encode()

    def json(self) -> Any:
        return json.loads(self.content)

    def raise_for_status(self) -> None:
        return None


class _Session:
    def __init__(self, responses: dict[str, _Response]) -> None:
        self.responses = responses

    def get(self, url: str, *, timeout: float) -> _Response:
        return self.responses[url]


def _responses(
    *, dataset_version: str = "2026.08.17", dataset_tag: str | None = None,
    record_dataset_version: str | None = None,
) -> dict[str, _Response]:
    base = "https://example.test/data/v1"
    dataset_tag = dataset_tag or f"data-{dataset_version}"
    record = {
        "code": "8517130100",
        "level": "nico10",
    }
    if record_dataset_version is not None:
        record["dataset_version"] = record_dataset_version
    responses = {
        f"{base}/meta.json": _Response(
            {
                "dataset_tag": dataset_tag,
                "dataset_version": dataset_version,
                "release_verified": True,
            }
        ),
        f"{base}/records/85.json": _Response([{"dataset_version": dataset_version, **record}]),
        f"{base}/search-index.json": _Response(
            {"scorer_version": "1", "entries": [["8517130100", "telefonos inteligentes"]]}
        ),
        "https://example.test/v1/meta": _Response({}),
    }
    responses[f"{base}/manifest.json"] = _Response(
        {
            "dataset_tag": dataset_tag,
            "dataset_version": dataset_version,
            "files": {
                url.removeprefix(f"{base}/"): {"sha256": sha256(response.content).hexdigest()}
                for url, response in responses.items()
                if url.startswith(f"{base}/")
            },
        }
    )
    return responses


def test_public_contract_probes_only_the_static_data_api() -> None:
    result = check_public_contract(_Session(_responses()), base_url="https://example.test")

    assert result.dataset_version == "2026.08.17"
    assert result.checked_paths == (
        "/data/v1/meta.json",
        "/data/v1/manifest.json",
        "/data/v1/records/85.json",
        "/data/v1/search-index.json",
    )
    assert all(not path.startswith("/v1/") for path in result.checked_paths)


def test_latency_probe_is_read_only_and_reports_each_static_file() -> None:
    ticks = iter((0.0, 0.1, 1.0, 1.3, 2.0, 2.5))
    measure_public_latency = getattr(check_public_service, "measure_public_latency", None)
    assert callable(measure_public_latency)
    result = measure_public_latency(
        _Session(_responses()),
        base_url="https://example.test",
        samples=1,
        clock=lambda: next(ticks),
    )

    assert tuple(sample.path for sample in result.samples) == (
        "/data/v1/meta.json",
        "/data/v1/search-index.json",
        "/data/v1/records/85.json",
    )
    assert tuple(sample.seconds for sample in result.samples) == pytest.approx((0.1, 0.3, 0.5))
    assert all(sample.status_code == 200 for sample in result.samples)


def test_public_contract_rejects_records_from_another_release() -> None:
    session = _Session(_responses(record_dataset_version="2026.08.16"))

    with pytest.raises(ValueError, match="dataset_version must match"):
        check_public_contract(session, base_url="https://example.test")


def test_public_contract_rejects_records_missing_dataset_version() -> None:
    responses = _responses()
    records_url = "https://example.test/data/v1/records/85.json"
    manifest_url = "https://example.test/data/v1/manifest.json"
    records = responses[records_url].json()
    del records[0]["dataset_version"]
    responses[records_url] = _Response(records)
    manifest = responses[manifest_url].json()
    manifest["files"]["records/85.json"]["sha256"] = sha256(responses[records_url].content).hexdigest()
    responses[manifest_url] = _Response(manifest)

    with pytest.raises(ValueError, match="records/85.json dataset_version must match"):
        check_public_contract(_Session(responses), base_url="https://example.test")


@pytest.mark.parametrize("manifest_version", ["2026.08.16", None])
def test_public_contract_rejects_a_manifest_without_the_matching_version(manifest_version: str | None) -> None:
    responses = _responses()
    manifest_url = "https://example.test/data/v1/manifest.json"
    manifest = responses[manifest_url].json()
    if manifest_version is None:
        del manifest["dataset_version"]
    else:
        manifest["dataset_version"] = manifest_version
    responses[manifest_url] = _Response(manifest)

    with pytest.raises(ValueError, match="manifest.json dataset_version must match"):
        check_public_contract(_Session(responses), base_url="https://example.test")


def test_public_contract_rejects_a_tag_inconsistent_with_the_dataset_version() -> None:
    session = _Session(_responses(dataset_tag="data-2026.08.16"))

    with pytest.raises(ValueError, match="meta.json dataset_tag must match"):
        check_public_contract(session, base_url="https://example.test")


def test_public_contract_accepts_an_intraday_revision() -> None:
    session = _Session(_responses(dataset_version="2026.08.17.r0001"))

    assert check_public_contract(session, base_url="https://example.test").dataset_version == "2026.08.17.r0001"


def test_public_contract_rejects_an_unverified_release() -> None:
    responses = _responses()
    responses["https://example.test/data/v1/meta.json"] = _Response(
        {"dataset_tag": "data-2026.08.17", "dataset_version": "2026.08.17", "release_verified": False}
    )

    with pytest.raises(ValueError, match="verified release"):
        check_public_contract(_Session(responses), base_url="https://example.test")


def test_public_contract_rejects_a_missing_dataset_tag() -> None:
    responses = _responses()
    responses["https://example.test/data/v1/meta.json"] = _Response(
        {"dataset_version": "2026.08.17", "release_verified": True}
    )

    with pytest.raises(ValueError, match="dataset_tag"):
        check_public_contract(_Session(responses), base_url="https://example.test")


def test_public_contract_rejects_a_non_json_response() -> None:
    responses = _responses()
    responses["https://example.test/data/v1/records/85.json"] = _Response({}, content_type="text/html")

    with pytest.raises(ValueError, match="application/json"):
        check_public_contract(_Session(responses), base_url="https://example.test")


@pytest.mark.parametrize("path", ["meta.json", "records/85.json", "search-index.json"])
def test_public_contract_compares_raw_response_bytes(path: str) -> None:
    responses = _responses()
    responses[f"https://example.test/data/v1/{path}"].content += b"\n"
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        check_public_contract(_Session(responses), base_url="https://example.test")


def test_public_contract_requires_a_digest_for_each_sampled_file() -> None:
    responses = _responses()
    manifest_url = "https://example.test/data/v1/manifest.json"
    manifest = responses[manifest_url].json()
    del manifest["files"]["search-index.json"]
    responses[manifest_url] = _Response(manifest)
    with pytest.raises(ValueError, match="must declare SHA-256 for /data/v1/search-index.json"):
        check_public_contract(_Session(responses), base_url="https://example.test")
