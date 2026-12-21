import io

import pytest

from scripts import build_trade_maps
from scripts.build_trade_maps import ResponseTooLarge, read_capped


def test_read_capped_returns_body_within_limit() -> None:
    assert read_capped(io.BytesIO(b'{"data": []}'), limit=12) == b'{"data": []}'


def test_read_capped_rejects_oversized_body() -> None:
    with pytest.raises(ResponseTooLarge):
        read_capped(io.BytesIO(b"x" * 13), limit=12)


def test_fetch_json_does_not_retry_oversized_response(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    class Huge(io.BytesIO):
        def __enter__(self) -> "Huge":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

    def fake_urlopen(request: object, timeout: int) -> Huge:
        calls.append(request)
        return Huge(b"x" * (build_trade_maps.MAX_RESPONSE_BYTES + 1))

    monkeypatch.setattr(build_trade_maps.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ResponseTooLarge):
        build_trade_maps.fetch_json("https://example.test/api", {})
    assert len(calls) == 1


def test_fetch_json_refuses_plain_http() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        build_trade_maps.fetch_json("http://example.test/api", {})
