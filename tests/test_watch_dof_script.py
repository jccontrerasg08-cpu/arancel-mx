from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import pytest

import scripts.watch_dof as watch_dof
from arancel_mx.sources.dof_index import IndexHeadingEvidence
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from scripts.github_api import GitHubNotFound

FIXTURE = Path(__file__).parent / "fixtures" / "sidof" / "notas-13-10-2026.json"


def _payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class FakeClient:
    def __init__(
        self, existing_bodies: list[str] | None = None, label_exists: bool = True
    ) -> None:
        self.calls: list[tuple[str, str, dict | None]] = []
        self.existing = [
            {"number": index + 1, "body": body}
            for index, body in enumerate(existing_bodies or [])
        ]
        self.label_exists = label_exists

    def request_json(self, method: str, path: str, json: dict | None = None):
        self.calls.append((method, path, json))
        if method == "GET" and path.startswith("/labels/"):
            if not self.label_exists:
                raise GitHubNotFound(404, "Not Found")
            return {"name": "dof-candidate"}
        if method == "GET" and path.startswith("/issues"):
            return self.existing
        if method == "POST":
            return {"number": 99}
        raise AssertionError(path)


def _fetch(day: date) -> dict:
    if day == date(2026, 10, 13):
        return _payload()
    return {"messageCode": 200, "response": "OK", "NotasMatutinas": []}


def test_watch_opens_one_issue_per_new_tariff_note() -> None:
    client = FakeClient()
    result = watch_dof.watch(_fetch, today=date(2026, 10, 16), days=7, client=client)

    # The fixture also contains an untitled SIDOF note; issue creation for the
    # titled tariff candidate does not classify that separate note.
    assert result["status"] == "degraded"
    assert result["unclassified_untitled_notes"] == [5800976]
    assert len(result["days_checked"]) == 7
    assert [item["cod_nota"] for item in result["candidates"]] == [5800977]
    assert result["issues_created_for"] == [5800977]
    created = [
        call for call in client.calls if call[0] == "POST" and call[1] == "/issues"
    ]
    assert len(created) == 1
    body = created[0][2]
    assert body["labels"] == ["dof-candidate"]
    assert body["title"].startswith(
        "DOF 2026-10-13: Decreto por el que se modifica la Tarifa"
    )
    assert "<!-- arancel-mx-dof-note:5800977 -->" in body["body"]
    assert (
        "https://sidofqa.segob.gob.mx/dof/sidof/documentos/pdf/330185" in body["body"]
    )


def test_watch_is_idempotent_across_runs() -> None:
    client = FakeClient(existing_bodies=["texto\n<!-- arancel-mx-dof-note:5800977 -->"])
    result = watch_dof.watch(_fetch, today=date(2026, 10, 16), days=7, client=client)

    assert result["issues_created_for"] == []
    assert not [
        call for call in client.calls if call[1] == "/issues" and call[0] == "POST"
    ]


def test_watch_creates_missing_label() -> None:
    client = FakeClient(label_exists=False)
    watch_dof.watch(_fetch, today=date(2026, 10, 13), days=1, client=client)

    assert ("POST", "/labels") in [(method, path) for method, path, _ in client.calls]


def test_unreachable_days_are_recorded_without_hiding_others(tmp_path: Path) -> None:
    def flaky(day: date) -> dict:
        if day == date(2026, 10, 15):
            raise ConnectionError("reset")
        return _fetch(day)

    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    result = watch_dof.watch(flaky, today=date(2026, 10, 16), days=4, client=None, ledger=ledger)

    assert {event.day: event.status for event in ledger.read()} == {
        "2026-10-16": "complete", "2026-10-15": "failed",
        "2026-10-14": "complete", "2026-10-13": "degraded",
    }
    assert result["status"] == "degraded"
    assert result["failures"][0]["date"] == "2026-10-15"
    assert [item["cod_nota"] for item in result["candidates"]] == [5800977]
    assert result["issues_created_for"] == []


def test_watch_fails_when_no_day_could_be_checked(
    tmp_path: Path, monkeypatch
) -> None:
    def down(day: date) -> dict:
        raise ConnectionError("blocked")

    monkeypatch.setattr(watch_dof, "_fetch_day_from_sidof", down)
    result_path = tmp_path / "watch.json"
    assert (
        watch_dof.main(
            [
                "--days",
                "2",
                "--today",
                "2026-10-16",
                "--result",
                str(result_path),
                "--dry-run",
            ]
        )
        == 1
    )
    assert json.loads(result_path.read_text(encoding="utf-8"))["status"] == "failed"


def test_known_notes_reads_second_page() -> None:
    class PaginatedClient(FakeClient):
        def request_json(self, method, path, json=None):
            if path.endswith("page=1"):
                return [{"body": ""}] * 100
            if path.endswith("page=2"):
                return [{"body": "<!-- arancel-mx-dof-note:5800977 -->"}]
            return super().request_json(method, path, json)

    result = watch_dof.watch(
        _fetch, today=date(2026, 10, 13), days=1, client=PaginatedClient()
    )
    assert result["issues_created_for"] == []


def test_partial_outage_returns_nonzero(tmp_path, monkeypatch) -> None:
    def flaky(day):
        if day == date(2026, 10, 15):
            raise ConnectionError("reset")
        return _fetch(day)

    monkeypatch.setattr(watch_dof, "_fetch_day_from_sidof", flaky)
    result_path = tmp_path / "watch.json"
    assert watch_dof.main([
        "--days", "2", "--today", "2026-10-16",
        "--result", str(result_path), "--dry-run",
    ]) == 1
    assert json.loads(result_path.read_text(encoding="utf-8"))["status"] == "degraded"


def test_watch_reports_untitled_notes() -> None:
    result = watch_dof.watch(
        _fetch, today=date(2026, 10, 13), days=1, client=None
    )
    assert result["unclassified_untitled_notes"] == [5800976]


def test_shadow_index_retries_legacy_day_and_preserves_evidence(tmp_path: Path) -> None:
    day = date(2026, 10, 13)
    today = date(2026, 10, 14)
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    legacy = ledger.append(day=day, status="complete", notes=[{"cod_nota": 5800976, "title": ""}])
    url = "https://dof.gob.mx/index.php?year=2026&month=10&day=13&edicion=MAT"

    def verify_index(index_day, edition):
        assert (index_day, edition) == (day, "MAT")
        return IndexHeadingEvidence(frozenset({5800976, 5800977}), url, "a" * 64)

    result = watch_dof.watch(_fetch, today=today, days=1, client=None, ledger=ledger, verify_index=verify_index)

    assert result["status"] == "ok"
    assert result["unclassified_untitled_notes"] == []
    assert result["verified_index_headings"] == [
        {"date": day.isoformat(), "edition": "MAT", "ids": [5800976], "url": url, "sha256": "a" * 64},
    ]
    assert [candidate["cod_nota"] for candidate in result["candidates"]] == [5800977]
    assert ledger.confirmed_checkpoint() == today
    assert ledger.read()[0] == legacy
    note = next(note for note in ledger.read()[-1].notes if note["cod_nota"] == 5800976)
    assert note["title"] == ""
    assert note["index_heading"] == {"url": url, "sha256": "a" * 64}


@pytest.mark.parametrize("invalid_index", [False, True])
def test_shadow_index_keeps_unverified_notes_pending(tmp_path: Path, invalid_index: bool) -> None:
    day = date(2026, 10, 13)
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")

    def verify_index(index_day, edition):
        if invalid_index:
            raise ValueError("index date or edition mismatch")
        return IndexHeadingEvidence(frozenset({5800977}), "https://dof.gob.mx/index.php?edicion=MAT", "a" * 64)

    result = watch_dof.watch(_fetch, today=day, days=1, client=None, ledger=ledger, verify_index=verify_index)

    assert result["status"] == "degraded"
    assert result["unclassified_untitled_notes"] == [5800976]
    assert result["verified_index_headings"] == []
    assert bool(result["failures"]) is invalid_index
    assert ledger.confirmed_checkpoint() is None


def test_cli_rejects_index_verification_without_ledger(tmp_path: Path, capsys) -> None:
    with pytest.raises(SystemExit) as error:
        watch_dof.main([
            "--result", str(tmp_path / "watch.json"), "--verify-index-headings", "--dry-run",
        ])
    assert error.value.code == 2
    assert "requires --ledger" in capsys.readouterr().err


@pytest.mark.parametrize("unavailable", [False, True])
def test_catalog_index_is_archived_even_when_the_notes_have_titles(tmp_path: Path, unavailable: bool) -> None:
    day = date(2026, 10, 13)
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    url = "https://dof.gob.mx/index.php?year=2026&month=10&day=13&edicion=MAT"
    calls = []

    def fetch_day(requested):
        payload = _fetch(requested)
        payload["NotasMatutinas"] = [note for note in payload["NotasMatutinas"] if note.get("titulo")]
        return payload

    def verify_index(index_day, edition):
        calls.append((index_day, edition))
        if unavailable:
            raise ValueError("unavailable index")
        return IndexHeadingEvidence(frozenset(), url, "a" * 64)

    result = watch_dof.watch(
        fetch_day, today=day, days=1, client=None, ledger=ledger, verify_index=verify_index,
        catalog_editions={day.isoformat(): {"MAT"}},
    )

    assert calls == [(day, "MAT")]
    assert result["unclassified_untitled_notes"] == []
    if unavailable:
        assert result["status"] == "degraded"
        assert ledger.confirmed_checkpoint() is None
        assert result["verified_index_headings"] == []
    else:
        assert result["status"] == "ok"
        assert ledger.confirmed_checkpoint() == day
        assert result["verified_index_headings"] == [
            {"date": day.isoformat(), "edition": "MAT", "ids": [], "url": url, "sha256": "a" * 64},
        ]


def test_cli_archives_a_catalog_edition_absent_from_the_sidof_feed(tmp_path: Path, monkeypatch) -> None:
    day = date(2026, 10, 13)
    catalog = json.dumps({
        "total_object": 1, "list": [{"cod_diario": "1234", "fecha": "13-Oct-2026", "edicion": "VES"}],
    }).encode()
    digest = sha256(catalog).hexdigest()
    (tmp_path / digest).write_bytes(catalog)
    receipt_url = "https://dof.gob.mx/index.php?year=2026&month=10&day=13&edicion=VES"

    def verify_index(index_day, edition, *, evidence_dir):
        assert (index_day, edition, evidence_dir) == (day, "VES", tmp_path)
        return IndexHeadingEvidence(frozenset(), receipt_url, "b" * 64)

    monkeypatch.setattr(watch_dof, "capture_edition_catalog", lambda _: digest)
    monkeypatch.setattr(watch_dof, "_fetch_day_from_sidof", lambda _: {
        "messageCode": 200, "response": "OK", "NotasMatutinas": [],
    })
    monkeypatch.setattr(watch_dof, "fetch_index_headings", verify_index)
    result_path = tmp_path / "watch.json"
    ledger_path = tmp_path / "ledger.jsonl"
    assert watch_dof.main([
        "--today", day.isoformat(), "--days", "1", "--ledger", str(ledger_path),
        "--result", str(result_path), "--dry-run", "--edition-catalog-dir", str(tmp_path), "--verify-index-headings",
    ]) == 1
    result = json.loads(result_path.read_text())
    assert result["status"] == "degraded"
    assert result["failures"] == [{
        "date": day.isoformat(), "edition": "VES", "source": "SIDOF",
        "error": "edition listed in the DOF catalog is absent from SIDOF",
    }]
    assert DiscoveryLedger(ledger_path).confirmed_checkpoint() is None
    assert result["verified_index_headings"] == [
        {"date": day.isoformat(), "edition": "VES", "ids": [], "url": receipt_url, "sha256": "b" * 64},
    ]


def test_cli_production_watch_preserves_titled_issue_with_index_enabled(tmp_path: Path, monkeypatch) -> None:
    day = date(2026, 10, 13)
    client = FakeClient()
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/arancel-mx")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setattr(watch_dof, "GitHubApi", lambda *args, **kwargs: client)
    monkeypatch.setattr(watch_dof, "_fetch_day_from_sidof", _fetch)
    evidence = IndexHeadingEvidence(
        frozenset({5800976}), "https://dof.gob.mx/index.php?year=2026&month=10&day=13&edicion=MAT", "a" * 64,
    )
    monkeypatch.setattr(watch_dof, "fetch_index_headings", lambda day, edition: evidence)
    ledger_path = tmp_path / "ledger.jsonl"
    result_path = tmp_path / "watch.json"

    assert watch_dof.main([
        "--days", "1", "--today", day.isoformat(), "--ledger", str(ledger_path),
        "--result", str(result_path), "--verify-index-headings",
    ]) == 0
    result = json.loads(result_path.read_text())
    assert result["issues_created_for"] == [5800977]
    assert result["verified_index_headings"][0]["ids"] == [5800976]
    assert DiscoveryLedger(ledger_path).confirmed_checkpoint() == day


def test_watch_retries_legacy_day_until_sidof_supplies_missing_title(tmp_path: Path) -> None:
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    old_day = date(2026, 10, 13)
    previous_day = date(2026, 10, 12)
    today = date(2026, 10, 15)
    ledger.append(day=previous_day, status="complete")
    legacy = ledger.append(day=old_day, status="complete", notes=[{"cod_nota": 5800976, "title": ""}])
    ledger.append(day=date(2026, 10, 14), status="complete")
    assert ledger.confirmed_checkpoint() == previous_day

    first = watch_dof.watch(_fetch, today=today, days=1, client=None, ledger=ledger)
    assert first["status"] == "degraded"
    assert first["days_checked"] == [today.isoformat(), old_day.isoformat()]
    assert ledger.confirmed_checkpoint() == previous_day

    def corrected_source(day: date) -> dict:
        payload = _fetch(day)
        for item in payload["NotasMatutinas"]:
            if item["codNota"] == 5800976:
                item["titulo"] = "Aviso administrativo"
        return payload

    second = watch_dof.watch(corrected_source, today=today, days=1, client=None, ledger=ledger)
    assert second["status"] == "ok"
    assert ledger.confirmed_checkpoint() == today
    assert ledger.read()[1] == legacy


def test_watch_rejects_wrong_publication_date() -> None:
    result = watch_dof.watch(
        lambda day: _payload(), today=date(2026, 10, 14), days=1, client=None
    )
    assert result["status"] == "failed"
    assert result["days_checked"] == []
    assert result["candidates"] == []
    assert "different date" in result["failures"][0]["error"]


def test_watch_recovers_failed_date_outside_window() -> None:
    result = watch_dof.watch(
        _fetch,
        today=date(2026, 11, 1),
        days=1,
        client=None,
        retry_days=[date(2026, 10, 13), date(2026, 10, 13)],
    )
    assert result["days_checked"] == ["2026-11-01", "2026-10-13"]
    assert [item["cod_nota"] for item in result["candidates"]] == [5800977]


def test_watch_preserves_failed_retry_date() -> None:
    def unavailable(day: date) -> dict:
        if day == date(2026, 10, 13):
            raise ConnectionError("still unavailable")
        return _fetch(day)

    result = watch_dof.watch(
        unavailable,
        today=date(2026, 11, 1),
        days=1,
        client=None,
        retry_days=[date(2026, 10, 13)],
    )
    assert result["status"] == "degraded"
    assert result["failures"][0]["date"] == "2026-10-13"

def test_cli_ledger_retries_failed_dates_outside_the_recent_window(tmp_path, monkeypatch) -> None:
    old_day = date(2026, 10, 13)
    ledger_path = tmp_path / "discovery.jsonl"
    ledger = DiscoveryLedger(ledger_path)
    ledger.append(day=old_day, status="failed", failures=[{"error": "timeout"}])
    before = ledger_path.read_bytes()
    monkeypatch.setattr(watch_dof, "_fetch_day_from_sidof", _fetch)
    result_path = tmp_path / "watch.json"

    assert watch_dof.main([
        "--days", "1", "--today", "2026-10-21",
        "--result", str(result_path), "--ledger", str(ledger_path), "--dry-run",
    ]) == 1  # The older date responded, but an untitled note still needs review.

    assert ledger_path.read_bytes().startswith(before)
    events = ledger.read()
    assert [event.status for event in events if event.day == old_day.isoformat()] == ["failed", "degraded"]
    assert any(note["cod_nota"] == 5800977 for note in events[-1].notes)
    assert ledger.confirmed_checkpoint() is None
    result = json.loads(result_path.read_text())
    assert result["days_checked"] == ["2026-10-21", "2026-10-14", "2026-10-13"]
    assert result["backfill_remaining"] is True


def test_watch_rejects_corrupt_ledger_before_fetching(tmp_path) -> None:
    ledger_path = tmp_path / "discovery.jsonl"
    ledger_path.write_text("invalid ledger\n")

    def must_not_fetch(day):
        pytest.fail(f"unexpected fetch for {day}")

    with pytest.raises(ValueError, match="invalid discovery ledger"):
        watch_dof.watch(
            must_not_fetch, today=date(2026, 10, 21), days=1,
            client=None, ledger=DiscoveryLedger(ledger_path),
        )

def test_cli_rejects_using_the_watch_result_path_for_the_ledger(tmp_path, capsys) -> None:
    path = tmp_path / "discovery.jsonl"
    with pytest.raises(SystemExit) as exc:
        watch_dof.main(["--result", str(path), "--ledger", str(path), "--dry-run"])
    assert exc.value.code == 2
    assert "must be different files" in capsys.readouterr().err
    assert not path.exists()

def test_watch_backfills_one_window_without_reporting_a_gap_as_success(tmp_path):
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    ledger.append(day=date(2026, 10, 13), status="complete")

    first = watch_dof.watch(_fetch, today=date(2026, 10, 16), days=1, client=None, ledger=ledger)
    assert first["days_checked"] == ["2026-10-16", "2026-10-14"]
    assert first["status"] == "degraded"
    assert ledger.confirmed_checkpoint() == date(2026, 10, 14)

    second = watch_dof.watch(_fetch, today=date(2026, 10, 17), days=1, client=None, ledger=ledger)
    assert second["days_checked"] == ["2026-10-17", "2026-10-15"]
    assert second["status"] == "ok"
    assert ledger.confirmed_checkpoint() == date(2026, 10, 17)


def test_watch_rotates_old_failed_dates_within_a_bounded_retry_budget(tmp_path):
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    first = date(2026, 10, 13)
    second = date(2026, 10, 14)
    for day in (first, second):
        ledger.append(day=day, status="failed")

    def source(day):
        if day == first:
            raise ConnectionError("old outage persists")
        return {"messageCode": 200, "response": "OK", "NotasMatutinas": []}

    result = watch_dof.watch(source, today=date(2026, 10, 15), days=1, client=None, ledger=ledger)
    assert result["status"] == "degraded"
    assert [record["date"] for record in result["failures"]] == [first.isoformat()]
    assert result["backfill_remaining"] is True

    result = watch_dof.watch(source, today=date(2026, 10, 16), days=1, client=None, ledger=ledger)
    assert result["days_checked"] == ["2026-10-16", second.isoformat()]
    assert result["status"] == "degraded"
    assert result["backfill_remaining"] is True


def test_signed_pdf_capture_failure_keeps_discovery_checkpoint_pending(tmp_path):
    day = date(2026, 10, 13)
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")

    def failed_capture(notes):
        assert [note.cod_nota for note in notes] == [5800977]
        return [], [{
            "date": day.isoformat(),
            "edition": "MAT",
            "source": "SIDOF signed edition PDF",
            "error": "PDF unavailable",
        }]

    result = watch_dof.watch(
        _fetch, today=day, days=1, client=None, ledger=ledger,
        capture_signed_edition=failed_capture,
    )

    assert result["status"] == "degraded"
    assert result["signed_edition_captures"] == []
    assert result["failures"][0]["source"] == "SIDOF signed edition PDF"
    assert ledger.confirmed_checkpoint() is None


def test_signed_pdf_capture_is_reported_before_checkpoint_confirmation(tmp_path):
    day = date(2026, 10, 13)
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")

    def successful_capture(notes):
        return [{"date": day.isoformat(), "note_ids": [5800977], "sha256": "a" * 64}], []

    def titled_only(requested):
        payload = _fetch(requested)
        payload["NotasMatutinas"] = [item for item in payload["NotasMatutinas"] if item.get("titulo")]
        return payload

    result = watch_dof.watch(
        titled_only, today=day, days=1, client=None, ledger=ledger,
        capture_signed_edition=successful_capture,
    )

    assert result["status"] == "ok"
    assert result["signed_edition_captures"][0]["sha256"] == "a" * 64
    assert ledger.confirmed_checkpoint() == day


def test_cli_rejects_signed_pdf_capture_outside_dry_run(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        watch_dof.main([
            "--days", "1", "--today", "2026-10-13",
            "--result", str(tmp_path / "watch.json"),
            "--signed-edition-evidence-dir", str(tmp_path / "signed"),
        ])
    assert error.value.code == 2
    assert "requires --dry-run" in capsys.readouterr().err


def test_basket_decree_issue_points_to_the_line_helper() -> None:
    from arancel_mx.sources.sidof import DofNote

    def note(title: str) -> DofNote:
        return DofNote(cod_nota=5809121, cod_diario=331765, published_on=date(2026, 12, 28), edition="VES",
                       section="UNICA", title=title, organism="PRESIDENCIA DE LA REPUBLICA", page=23,
                       has_doc=True, has_pdf=True)

    basket = watch_dof.issue_body(note("DECRETO por el que se modifica el diverso ... de la canasta básica"))
    assert "scripts.basket_decree_ranges --note 5809121 --date 2026-12-28" in basket
    other = watch_dof.issue_body(note("DECRETO por el que se modifica la Tarifa de la Ley de los Impuestos Generales"))
    assert "basket_decree_ranges" not in other
