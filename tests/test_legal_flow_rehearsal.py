import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
import duckdb

from scripts.legal_flow_rehearsal import REPORT, Rehearsal, detect, render, transitions
from arancel_mx.pipeline.semantic_reconciliation import LegalTransition, TariffState, replay_transitions_duckdb

HTML = """<html><body><p>ACUERDO que modifica al diverso por el que se dan a conocer los NICO y sus tablas.</p>
<table><tr><td>Fracción Arancelaria</td><td>NICO</td><td>Descripción NICO</td></tr>
<tr><td>3917.40.01</td><td>01</td><td>De polipropileno (P.P.).</td></tr>
<tr><td>3917.40.01</td><td>00</td><td>SUPRIMIDO</td></tr></table>
<p>TRANSITORIO</p><p>ÚNICO.- El presente Acuerdo entra en vigor el día siguiente al de su publicación.</p></body></html>"""


def sources(tmp_path: Path, digest: str | None = None) -> Path:
    raw = HTML.encode()
    (tmp_path / "dof-amendment-1.html").write_bytes(raw)
    capture = [{"filename": "dof-amendment-1.html", "published_at": "2026-11-24", "sha256": digest or hashlib.sha256(raw).hexdigest()}]
    (tmp_path / "source_capture.json").write_text(json.dumps(capture))
    return tmp_path


def test_detection_reads_the_kept_copy_only_when_its_sha256_matches(tmp_path: Path) -> None:
    evidence = detect(sources(tmp_path), 1)
    assert [(r["code"], r["operation"]) for r in evidence["rows"]] == [("3917400101", "nico"), ("3917400100", "suppress")]
    tampered = tmp_path / "tampered"
    tampered.mkdir()
    with pytest.raises(ValueError, match="SHA-256"):
        detect(sources(tampered, "0" * 64), 1)


def test_new_nicos_take_unit_and_rates_from_their_fraction_and_suppressions_need_the_old_row(tmp_path: Path) -> None:
    evidence = detect(sources(tmp_path), 1)
    baseline = [("39174001", "Accesorios.", "Kg", "7", "Ex.", None), ("3917400100", "Accesorios.", "Kg", "7", "Ex.", "fraccion8")]
    added, removed = transitions(evidence, date(2026, 11, 25), baseline)
    assert (added.before, added.after.code, added.after.unit, added.after.igi, added.after.ige) == (None, "3917400101", "Kg", "7", "Ex.")
    assert (removed.before.code, removed.after) == ("3917400100", None)
    assert added.source_sha256 == evidence["sha256"]


def test_report_states_each_step_the_lag_and_what_production_still_needs() -> None:
    text = render(Rehearsal(
        sha256="a" * 64, published=date(2026, 11, 24), rows=15, effective_from=date(2026, 11, 25), draft_name="d.md",
        second_reading={"corroborada": 15, "discrepa": 0, "dudosa": 0}, baseline=("b", date(2026, 11, 24)),
        observed=("o", date(2026, 12, 12)), previous=("p", date(2026, 12, 11), 0), transitions=15, observed_changes=15, unexplained=(),
    ))
    assert "15 cambios publicados, 0 sin explicar" in text and "17 días después" in text
    assert "Nada publicado" in text and "## Qué faltaría para producción" in text


def test_committed_report_shows_a_clean_rehearsal() -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert "15 corroboradas, 0 discrepan, 0 dudosas" in text
    assert "15 cambios publicados, 0 sin explicar" in text
    assert "`data-2026.12.11` (2026-12-11) tenía 0 diferencias" in text


def test_duckdb_replay_commits_the_whole_nico_batch() -> None:
    connection = duckdb.connect(":memory:")
    parent = TariffState("39174001", "Accesorios.", "Kg", "7", "Ex.")
    operation = LegalTransition(
        "5804791:3917400101", date(2026, 11, 25), 0, "a" * 64, "sidof:5804791",
        None, TariffState("3917400101", "De polipropileno.", "Kg", "7", "Ex."),
    )
    try:
        result = replay_transitions_duckdb(
            connection, [parent], [operation],
            baseline_on=date(2026, 11, 24), as_of=date(2026, 11, 25),
        )
        assert result == (parent, operation.after)
        assert connection.execute("SELECT count(*) FROM legal_shadow_applied").fetchone()[0] == 1
    finally:
        connection.close()


def test_duckdb_replay_rolls_back_on_a_failed_precondition() -> None:
    connection = duckdb.connect(":memory:")
    baseline = [TariffState("39174001", "Accesorios.", "Kg", "7", "Ex.")]
    # The first operation is valid and is written; the second fails, so the rollback must undo the first.
    added = LegalTransition(
        "5804791:3917400101", date(2026, 11, 25), 0, "a" * 64, "sidof:5804791",
        None, TariffState("3917400101", "De polipropileno.", "Kg", "7", "Ex."),
    )
    operation = LegalTransition(
        "5804791:39174001", date(2026, 11, 25), 1, "a" * 64, "sidof:5804791",
        TariffState("39174001", "texto incorrecto", "Kg", "7", "Ex."),
        TariffState("39174001", "texto corregido", "Kg", "7", "Ex."),
    )
    try:
        with pytest.raises(ValueError, match="precondition mismatch"):
            replay_transitions_duckdb(
                connection, baseline, [added, operation],
                baseline_on=date(2026, 11, 24), as_of=date(2026, 11, 25),
            )
        rows = connection.execute(
            "SELECT code, description, unit, igi, ige FROM legal_shadow_state ORDER BY code"
        ).fetchall()
        assert rows == [("39174001", "Accesorios.", "Kg", "7", "Ex.")]
        assert connection.execute("SELECT count(*) FROM legal_shadow_applied").fetchone()[0] == 0
    finally:
        connection.close()

def test_duckdb_replay_rolls_back_when_the_independent_postcondition_disagrees(monkeypatch: pytest.MonkeyPatch) -> None:
    import arancel_mx.pipeline.semantic_reconciliation as reconciliation

    connection = duckdb.connect(":memory:")
    parent = TariffState("39174001", "Accesorios.", "Kg", "7", "Ex.")
    added = LegalTransition(
        "5804791:3917400101", date(2026, 11, 25), 0, "a" * 64, "sidof:5804791",
        None, TariffState("3917400101", "De polipropileno.", "Kg", "7", "Ex."),
    )
    # Simulate a disagreement in the independent pure replay after DuckDB has applied the batch.
    monkeypatch.setattr(reconciliation, "replay_transitions", lambda *args, **kwargs: (parent,))
    try:
        with pytest.raises(ValueError, match="differs from the independently validated shadow result"):
            replay_transitions_duckdb(
                connection, [parent], [added],
                baseline_on=date(2026, 11, 24), as_of=date(2026, 11, 25),
            )
        rows = connection.execute(
            "SELECT code, description, unit, igi, ige FROM legal_shadow_state ORDER BY code"
        ).fetchall()
        assert rows == [("39174001", "Accesorios.", "Kg", "7", "Ex.")]
        assert connection.execute("SELECT count(*) FROM legal_shadow_applied").fetchone()[0] == 0
    finally:
        connection.close()


@pytest.mark.parametrize(
    ("second", "message"),
    [
        (
            LegalTransition(
                "5804791:3917400102", date(2026, 11, 25), 0, "b" * 64, "sidof:5804791",
                None, TariffState("3917400102", "Otra alta.", "Kg", "7", "Ex."),
            ),
            "Ambiguous legal ordering",
        ),
        (
            LegalTransition(
                "5804791:3917400102", date(2026, 11, 25), 1, "not-a-sha256", "sidof:5804791",
                None, TariffState("3917400102", "Otra alta.", "Kg", "7", "Ex."),
            ),
            "Invalid evidence hash",
        ),
    ],
)
def test_duckdb_replay_rolls_back_when_batch_metadata_is_invalid(
    second: LegalTransition, message: str
) -> None:
    connection = duckdb.connect(":memory:")
    parent = TariffState("39174001", "Accesorios.", "Kg", "7", "Ex.")
    first = LegalTransition(
        "5804791:3917400101", date(2026, 11, 25), 0, "a" * 64, "sidof:5804791",
        None, TariffState("3917400101", "De polipropileno.", "Kg", "7", "Ex."),
    )
    # DuckDB writes the first operation before the independent validator rejects the batch.
    try:
        with pytest.raises(ValueError, match=message):
            replay_transitions_duckdb(
                connection, [parent], [first, second],
                baseline_on=date(2026, 11, 24), as_of=date(2026, 11, 25),
            )
        rows = connection.execute(
            "SELECT code, description, unit, igi, ige FROM legal_shadow_state ORDER BY code"
        ).fetchall()
        assert rows == [("39174001", "Accesorios.", "Kg", "7", "Ex.")]
        assert connection.execute("SELECT count(*) FROM legal_shadow_applied").fetchone()[0] == 0
    finally:
        connection.close()


RATE_PDF = Path("tests/fixtures/pdf/decrees/LIGIE_2022_tarifa16_13oct26.pdf")


def rate_sources(tmp_path: Path, digest: str | None = None) -> Path:
    raw = RATE_PDF.read_bytes()
    (tmp_path / "dof-tariff-decree.pdf").write_bytes(raw)
    capture = [{"filename": "dof-tariff-decree.pdf", "published_at": "2026-10-13", "source_url": "https://example.invalid/d.pdf",
                "sha256": digest or hashlib.sha256(raw).hexdigest()}]
    (tmp_path / "source_capture.json").write_text(json.dumps(capture))
    return tmp_path


class RateRelease:
    class info:  # noqa: N801 - mirrors Dataset.info
        dataset_version = "2026.10.12"

    def lookup(self, code: str) -> object:
        if code != "98030001":
            raise KeyError(code)
        return type("Record", (), {"igi_text": "10", "ige_text": "Ex."})()


def test_rate_decree_runs_every_step_on_its_kept_pdf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import scripts.decree_review_draft as drafts
    from scripts.legal_flow_rehearsal import rehearse_rates, render_rates

    def offline(*args: object, **kwargs: object) -> None:
        raise AssertionError("the rehearsal must not use the network")

    monkeypatch.setattr(drafts.urllib.request, "urlopen", offline)

    before = [("98030001", "Partes.", "Kg", "10", "Ex.", None), ("9803000100", "Partes.", "Kg", "10", "Ex.", "fraccion8"),
              ("01011001", "Caballos.", "Cbza", "Ex.", "Ex.", None)]
    after = [(c, d, u, "Ex." if c.startswith("9803") else i, e, s) for c, d, u, i, e, s in before]
    snapshots = {"data-2026.10.12": (date(2026, 10, 12), before), "data-2026.10.19": (date(2026, 10, 19), after)}
    result = rehearse_rates(rate_sources(tmp_path), load=snapshots.__getitem__, open_release=lambda tag: RateRelease())
    assert (result.rows, result.effective_from, result.transitions, result.observed_changes, result.unexplained) == (
        1, date(2026, 10, 14), 2, 2, ())
    assert result.second_reading == {"corroborada": 1, "discrepa": 0, "dudosa": 0}
    assert result.draft_name == f"2026-10-13-nota-5800977-{result.sha256[:8]}.md"
    text = render_rates(result)
    assert "5 días después de la entrada en vigor (2026-10-14)" in text and "Nada publicado" in text

    stale = dict(snapshots, **{"data-2026.10.19": (date(2026, 10, 19), before)})
    assert rehearse_rates(rate_sources(tmp_path), load=stale.__getitem__, open_release=lambda tag: RateRelease()).unexplained == (
        "98030001 igi", "9803000100 igi")
    tampered = tmp_path / "tampered"
    tampered.mkdir()
    with pytest.raises(ValueError, match="SHA-256"):
        rehearse_rates(rate_sources(tampered, "0" * 64), load=snapshots.__getitem__, open_release=lambda tag: RateRelease())


def test_committed_report_includes_the_rate_decree() -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert "## Segundo ensayo: decreto con cambio de tasas" in text
    assert "2 cambio(s) publicados, 0 sin explicar" in text and "1 corroboradas, 0 discrepan, 0 dudosas" in text
