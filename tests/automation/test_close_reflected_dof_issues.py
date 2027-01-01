from datetime import date

from scripts import close_reflected_dof_issues as closer
from scripts.watch_dof import LABEL

DAY = date(2026, 12, 31)
BASKET = {"decree": "5676565", "until": {"note": "5809121"}, "byFraction": {"11090001": {"note": "5809121"}}}
MEASURES = {"measures": [
    {"note": "5809992", "kind": "trade_remedy", "fractions": ["28151201"]},
    {"note": "5800001", "kind": "tigie_amendment", "fractions": ["72091601"]},
    {"note": "5800002", "kind": "nom", "fractions": ["72142001"]},
    {"note": "5800002", "kind": "tigie_amendment", "fractions": ["72142001"]},
]}


def _day(rows):
    return lambda _day: rows


def test_label_matches_the_watcher():
    assert closer.LABEL == LABEL


def test_basket_note_closes():
    assert "canasta" in closer.reason_to_close("5809121", DAY, BASKET, MEASURES, _day(None))


def test_linked_trade_remedy_closes_and_rate_amendments_stay_open():
    assert "trade_remedy" in closer.reason_to_close("5809992", DAY, BASKET, MEASURES, _day(None))
    assert closer.reason_to_close("5800001", DAY, BASKET, MEASURES, _day([])) is None
    # One rate-changing kind for the note keeps it open, even beside another kind.
    assert closer.reason_to_close("5800002", DAY, BASKET, MEASURES, _day([])) is None


def test_note_citing_no_fraction_closes_and_missing_capture_stays_open():
    rows = [{"code": "5809989", "tariff_items": [], "text_sha256": "a" * 64},
            {"code": "5809990", "tariff_items": ["0207.11.01"], "text_sha256": "b" * 64}]
    assert "no cita ninguna fracción" in closer.reason_to_close("5809989", DAY, BASKET, MEASURES, _day(rows))
    assert closer.reason_to_close("5809990", DAY, BASKET, MEASURES, _day(rows)) is None
    assert closer.reason_to_close("5809989", DAY, BASKET, MEASURES, _day(None)) is None
    assert closer.reason_to_close("5809991", DAY, BASKET, MEASURES, _day(rows)) is None


def test_comment_says_it_is_not_legal_review():
    text = closer.comment("motivo")
    assert closer.MARKER in text and "no es una revisión jurídica" in text and "not_certified" in text


def test_main_closes_only_reflected_issues_and_dry_run_writes_nothing(monkeypatch):
    calls = []
    issues = [
        {"number": 1, "body": "| Fecha | 2026-12-28 |\n<!-- arancel-mx-dof-note:5809121 -->"},
        {"number": 2, "body": "| Fecha | 2026-12-31 |\n<!-- arancel-mx-dof-note:5800001 -->"},
        {"number": 3, "body": "sin marcador"},
        {"number": 4, "body": "x", "pull_request": {}},
    ]

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def request_json(self, method, path, **kwargs):
            calls.append((method, path, kwargs))
            return issues if method == "GET" else {}

    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setattr(closer, "GitHubApi", Client)
    monkeypatch.setattr(closer, "download_day", lambda _day: [])
    monkeypatch.setattr(closer.json, "loads", lambda text: BASKET if "basket" in text else MEASURES)
    monkeypatch.setattr(closer.Path, "read_text", lambda self, encoding=None: "basket" if "basket" in self.name else "measures")

    assert closer.main([]) == 0
    assert [c[0] for c in calls] == ["GET"]
    calls.clear()
    assert closer.main(["--apply"]) == 0
    writes = [(m, p) for m, p, _ in calls if m != "GET"]
    assert writes == [("POST", "/issues/1/comments"), ("PATCH", "/issues/1")]
