"""Cada documento de docs/ cierra con «## Relacionado» y enlaces que existen."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Instrucciones para agentes, en inglés, y archivos que escribe un script.
EXCEPTIONS = {
    "docs/platform/AI-HANDOFF.md",
    "docs/platform/WORK-QUEUE.md",
    "docs/research/decree-snapshot-check.md",
    "docs/research/legal-flow-rehearsal.md",
    "docs/research/legal-review-checklist.md",
    "docs/research/legal-review-prefill.md",
    "docs/research/treaty-preferences/tmec-muestra.md",
    "docs/research/treaty-preferences/tmec-tarifa.md",
}
GENERATED_DECREE = re.compile(r"docs/research/decrees/\d{4}-")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def _docs():
    out = subprocess.check_output(["git", "ls-files", "docs/*.md"], cwd=ROOT, text=True)
    return [p for p in out.split() if p not in EXCEPTIONS and not GENERATED_DECREE.match(p)]


def test_every_doc_ends_with_related_links_that_exist():
    problems = []
    for rel in _docs():
        text = (ROOT / rel).read_text(encoding="utf-8")
        _, found, tail = text.partition("\n## Relacionado\n")
        if not found:
            problems.append(f"{rel}: falta «## Relacionado»")
            continue
        if "\n## " in tail:
            problems.append(f"{rel}: «## Relacionado» no es la última sección")
        links = [h for h in LINK.findall(tail) if not h.startswith(("http:", "https:"))]
        if not 2 <= len(links) <= 5:
            problems.append(f"{rel}: {len(links)} enlaces relativos (se esperan 2 a 5)")
        for href in links:
            if not (ROOT / rel).parent.joinpath(href).exists():
                problems.append(f"{rel}: enlace roto {href}")
    assert not problems, "\n".join(problems)
