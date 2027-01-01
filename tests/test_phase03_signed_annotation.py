"""Fase 03: lo que lee el extractor se compara con la anotación firmada de la fase 02.

La anotación son las filas marcadas ☑ en docs/research/legal-review-prefill.md, revisadas por el
propietario contra los PDF oficiales y firmadas al fusionar el PR #563. Cualquier diferencia en
fracción, página, descripción, unidad, IGI o IGE falla, igual que una fila de más o de menos.
"""

from pathlib import Path
import re

from scripts.legal_review_checklist import DECREES, rows_with_pages

ROOT = Path(__file__).resolve().parents[1]
ANNOTATION = ROOT / "docs/research/legal-review-prefill.md"
ROW = re.compile(r"^\| \d+ \| [^|]+ \| pág\. (\d+): (.+?) \| [^|]+ \| (.*?) \|$")


def literal(value: object) -> str:
    return " ".join(str(value or "").split())


def signed_rows() -> dict[str, list[tuple[str, ...]]]:
    """Filas de la anotación por decreto: (página, fracción, descripción, unidad, IGI, IGE)."""
    decrees: dict[str, list[tuple[str, ...]]] = {}
    current = ""
    for line in ANNOTATION.read_text(encoding="utf-8").splitlines():
        if line.startswith("## ") and line.endswith(".pdf"):
            current = line[3:]
            decrees[current] = []
        match = ROW.match(line)
        if match:
            assert match.group(3) == "☑", f"{current}: fila sin marcar en la anotación: {line}"
            fields = [literal(part) for part in match.group(2).split(" · ")]
            assert len(fields) == 5, line
            decrees[current].append((match.group(1), fields[0].replace(".", ""), *fields[1:]))
    return decrees


def extracted_rows(name: str) -> list[tuple[str, ...]]:
    return [
        (str(page), row.code, literal(row.description), literal(row.unit), literal(row.igi), literal(row.ige))
        for page, row in rows_with_pages(DECREES / name)
    ]


def test_the_signed_annotation_covers_the_three_decrees_and_twenty_rows() -> None:
    decrees = signed_rows()
    assert sorted(decrees) == sorted(path.name for path in DECREES.glob("*.pdf"))
    assert sum(len(rows) for rows in decrees.values()) == 20
    assert "**Revisor:** @jccontrerasg08-cpu" in ANNOTATION.read_text(encoding="utf-8")


def test_the_extractor_reads_exactly_what_the_owner_signed() -> None:
    differences = []
    for name, signed in signed_rows().items():
        extracted = extracted_rows(name)
        for row in sorted(set(signed) ^ set(extracted)):
            side = "solo en la anotación" if row in signed else "solo en el extractor"
            differences.append(f"{name}: {side}: {row}")
        if len(extracted) != len(signed):
            differences.append(f"{name}: {len(extracted)} filas extraídas, {len(signed)} firmadas")
    assert not differences, "\n".join(differences)
