from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from scripts.review_signoff import PLACEHOLDER, blockers, main, sign

DRAFT = """# Revisión: ACUERDO de prueba

| # | Fracción | NICO | Operación | Descripción del acuerdo | Descripción en la release | Comparación | Segunda lectura (IA) | Correcto (persona) |
|---|---|---|---|---|---|---|---|---|
| 1 | `3917.40.01` | `01` | alta | De polipropileno (P.P.). | De polipropileno (P.P.). | coincide | {first} | {note} |
| 2 | `3917.40.01` | `00` | supresión | SUPRIMIDO | no existe | ya no está | corroborada: «SUPRIMIDO» | ☐ |

## Segunda lectura (IA)

{reading}

## Firma

{signature}
"""


def draft(first: str = "corroborada: «De polipropileno (P.P.).»", note: str = "☐", reading: str = "Resultado: 2 corroboradas.") -> str:
    return DRAFT.format(first=first, note=note, reading=reading, signature=PLACEHOLDER)


def test_a_fully_corroborated_draft_merges_without_editing_anything() -> None:
    assert blockers(draft()) == []


@pytest.mark.parametrize("status", ["discrepa: el documento dice «De polietileno.»", "dudosa: ilegible en la imagen", ""])
def test_a_row_that_is_not_corroborated_blocks_the_merge_until_it_has_a_note(status: str) -> None:
    [problem] = blockers(draft(first=status))
    assert problem.startswith("fila 1:") and "sin nota" in problem
    assert blockers(draft(first=status, note="☑ el PDF dice «De polipropileno (P.P.).»; la imagen estaba cortada")) == []


def test_a_draft_whose_second_reading_is_pending_cannot_be_signed() -> None:
    assert blockers(draft(reading="Pendiente. Pídela a una sesión de Claude Code.")) == ["la segunda lectura sigue pendiente"]


def test_the_phase_02_list_uses_the_same_rule() -> None:
    header = "| # | Estado | Cita de la segunda lectura | Motivo | Correcto (persona) |\n|---|---|---|---|---|\n"
    assert blockers(header + "| 1 | corroborada | pág. 2: 0301.99.01 | — | ☐ |\n") == []
    assert blockers(header + "| 1 | dudosa | pág. 2: 0301.99.01 | no está en la release | ☐ |\n") == [
        "fila 1: dudosa y sin nota en «Correcto (persona)»"
    ]


@pytest.mark.parametrize(
    "path",
    ["docs/research/legal-review-prefill.md"],
)
def test_the_phase_02_list_has_the_expected_merge_signature(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8")
    assert blockers(text) == []
    assert "**Revisor:** @jccontrerasg08-cpu (fusionó el PR #563)  **Fecha:** 2026-12-29" in text
    assert PLACEHOLDER not in text


def test_sign_writes_who_merged_and_when_once() -> None:
    signed = sign(draft(), by="jccontrerasg08-cpu", on=date(2026, 12, 26), pr=495)
    assert "**Revisor:** @jccontrerasg08-cpu (fusionó el PR #495)  **Fecha:** 2026-12-26" in signed
    assert PLACEHOLDER not in signed
    with pytest.raises(ValueError, match="no blank signature line"):
        sign(signed, by="jccontrerasg08-cpu", on=date(2026, 12, 26), pr=495)
    with pytest.raises(ValueError, match="Not a GitHub user name"):
        sign(draft(), by="x; rm -rf /", on=date(2026, 12, 26), pr=495)


def test_check_command_fails_and_names_the_row(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good, bad = tmp_path / "good.md", tmp_path / "bad.md"
    good.write_text(draft(), encoding="utf-8")
    bad.write_text(draft(first="discrepa: el documento dice otra cosa"), encoding="utf-8")
    assert main(["check", str(good), str(tmp_path / "deleted.md")]) == 0
    assert main(["check", str(good), str(bad)]) == 1
    assert "bad.md: fila 1: discrepa y sin nota" in capsys.readouterr().out


def test_tmec_sample_cannot_be_signed_until_each_row_is_read_against_the_official_text():
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "docs/research/treaty-preferences/tmec-muestra.md").read_text(encoding="utf-8")
    # Every row matches dof-diff-lab's capture; only the doubtful used-car row needs a person's note.
    header = next(line for line in text.splitlines() if line.startswith("| Fracción"))
    note_at = [cell.strip() for cell in header.strip().strip("|").split("|")].index("Correcto (persona)")
    rows = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| 8703.23.02")}
    cells = rows["8703.23.02"].split("|")
    noted = cells[note_at + 1].strip()
    cells[note_at + 1] = "  "
    without_note = text.replace(rows["8703.23.02"], "|".join(cells))
    assert blockers(without_note) == ["fila 8703.23.02: dudosa y sin nota en «Correcto (persona)»"]
    assert blockers(text) == ([] if noted else blockers(without_note))
    # The CI gate reads this folder, so the sample cannot be merged by accident.
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "'docs/research/treaty-preferences/*.md'" in workflow


CAPTURE_TABLE = """| Fracción | Estado | Captura independiente (dof-diff-lab) | Correcto (persona) |
|---|---|---|---|
| {code} | {status} | {capture} | {note} |
"""


@pytest.mark.parametrize(
    ("status", "capture", "note", "blocked"),
    [
        ("limpia", "coincide: art. 4, renglón 38", "", False),
        ("limpia", "difiere: la captura no la lista", "", True),
        ("dudosa: autos usados", "coincide: no está en las listas", "", True),
        ("discrepa", "coincide: no está en las listas", "", True),
        ("dudosa: autos usados", "coincide: no está en las listas", "Sí, revisado en DOF", False),
        ("limpia", "difiere: la captura no la lista", "No, corregir", False),
    ],
)
def test_capture_column_blocks_rows_that_differ_or_are_doubtful(status, capture, note, blocked):
    problems = blockers(CAPTURE_TABLE.format(code="8703.23.02", status=status, capture=capture, note=note))
    assert bool(problems) is blocked
