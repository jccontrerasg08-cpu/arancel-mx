import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from scripts.legal_flow_rehearsal import REPORT, Rehearsal, detect, render, transitions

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
