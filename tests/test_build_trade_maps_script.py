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


def _files(year: int, month: str, quarter: str, customs: int) -> tuple[dict, dict]:
    world = {"years": [year - 1, year], "ytd_period": {"last_month": month}, "world": {"economies": []}}
    return world, {"quarters": ["2025-T4", quarter], "customs_year": customs}


def test_coverage_reads_the_latest_period_of_each_series() -> None:
    assert build_trade_maps.coverage(*_files(2025, "2026-07", "2026-T2", 2025)) == {
        "INEGI partners, full year": "2025",
        "INEGI partners, year to date": "2026-07",
        "INEGI ETEF, quarter": "2026-T2",
        "Economía customs records, full year": "2025",
    }


def test_newer_periods_flags_only_series_that_moved_forward() -> None:
    committed = build_trade_maps.coverage(*_files(2025, "2026-07", "2026-T2", 2025))
    fresh = build_trade_maps.coverage(*_files(2025, "2026-09", "2026-T3", 2026))
    assert build_trade_maps.newer_periods(committed, fresh) == [
        "INEGI partners, year to date: 2026-07 -> 2026-09",
        "INEGI ETEF, quarter: 2026-T2 -> 2026-T3",
        "Economía customs records, full year: 2025 -> 2026",
    ]
    assert build_trade_maps.newer_periods(committed, committed) == []
    assert build_trade_maps.newer_periods(fresh, committed) == []


def test_latest_full_year_ignores_a_partial_year() -> None:
    assert build_trade_maps.latest_full_year([202511, 202512, 202601, 202609]) == 2025
    assert build_trade_maps.latest_full_year([202512, 202612]) == 2026
    with pytest.raises(ValueError):
        build_trade_maps.latest_full_year([202601])


def test_customs_year_comes_from_the_customs_cube(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple] = []

    def fake_cube(name: str, drilldowns: str, **cuts: str) -> list[dict]:
        calls.append((name, drilldowns))
        return [{"Month ID": 202512}, {"Month ID": 202609}]

    monkeypatch.setattr(build_trade_maps, "cube", fake_cube)
    assert build_trade_maps.customs_full_year() == 2025
    assert calls == [("economy_foreign_trade_ent", "Month")]


def test_world_bank_advances_are_compared_per_economy_and_flow() -> None:
    committed = {"economies": [{"iso3": "USA", "exports_year": 2025, "imports_year": 2025},
                               {"iso3": "BRA", "exports_year": 2024, "imports_year": 2025}]}
    fresh = {"economies": [{"iso3": "USA", "exports_year": 2025, "imports_year": 2025},
                           {"iso3": "BRA", "exports_year": 2025, "imports_year": 2025},
                           {"iso3": "NEW", "exports_year": 2025, "imports_year": None}]}
    # Brazil catching up to a year the United States already has is still an advance.
    assert build_trade_maps.world_bank_advances(committed, fresh) == [
        "World Bank BRA exports: 2024 -> 2025",
        "World Bank NEW exports: none -> 2025",
    ]
    assert build_trade_maps.world_bank_advances(fresh, fresh) == []


def test_build_uses_the_customs_cube_year_not_inegis(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    asked: list[int] = []

    def fake_states(year: int) -> dict:
        asked.append(year)
        return {"quarters": ["2026-T2"], "customs_year": year, "states": []}

    monkeypatch.setattr(build_trade_maps, "build_partners", lambda: {"years": [2024, 2025], "ytd_period": {"last_month": "2026-07"}, "partners": []})
    monkeypatch.setattr(build_trade_maps, "build_world", lambda: {"last_updated": {}, "economies": []})
    monkeypatch.setattr(build_trade_maps, "build_states", fake_states)
    monkeypatch.setattr(build_trade_maps, "customs_full_year", lambda: 2026)
    monkeypatch.setattr(build_trade_maps, "OUT_WORLD", tmp_path / "world.json")
    monkeypatch.setattr(build_trade_maps, "OUT_STATES", tmp_path / "states.json")
    monkeypatch.setattr("sys.argv", ["build_trade_maps.py", "--retrieved", "2026-12-21"])
    assert build_trade_maps.main() == 0
    assert asked == [2026]
