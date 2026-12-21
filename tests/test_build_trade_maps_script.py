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


def _files(year: int, month: str, quarter: str, customs: int, bank: int) -> tuple[dict, dict]:
    world = {"years": [year - 1, year], "ytd_period": {"last_month": month},
             "world": {"economies": [{"exports_year": bank, "imports_year": bank - 1}, {"exports_year": None}]}}
    return world, {"quarters": ["2025-T4", quarter], "customs_year": customs}


def test_coverage_reads_the_latest_period_of_each_series() -> None:
    assert build_trade_maps.coverage(*_files(2025, "2026-07", "2026-T2", 2025, 2025)) == {
        "INEGI partners, full year": "2025",
        "INEGI partners, year to date": "2026-07",
        "INEGI ETEF, quarter": "2026-T2",
        "Economía customs records, year": "2025",
        "World Bank, year": "2025",
    }


def test_newer_periods_flags_only_series_that_moved_forward() -> None:
    committed = build_trade_maps.coverage(*_files(2025, "2026-07", "2026-T2", 2025, 2025))
    fresh = build_trade_maps.coverage(*_files(2025, "2026-09", "2026-T3", 2025, 2025))
    assert build_trade_maps.newer_periods(committed, fresh) == [
        "INEGI partners, year to date: 2026-07 -> 2026-09",
        "INEGI ETEF, quarter: 2026-T2 -> 2026-T3",
    ]
    assert build_trade_maps.newer_periods(committed, committed) == []
    assert build_trade_maps.newer_periods(fresh, committed) == []
