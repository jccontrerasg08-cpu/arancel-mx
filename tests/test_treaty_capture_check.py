import hashlib

import pytest

from scripts import treaty_capture_check as check

TEXT = "\n".join(
    [
        "ARTÍCULO 1. Exenta.",
        "ARTÍCULO 4. Lista:",
        "Fracción",
        "0207.14.02",
        "Hígados.",
        "1701.99.99",
        "Los demás.",
        "ARTÍCULO 5. Lista:",
        "1701.99.99",
        "Los demás.",
        "ARTÍCULO 6. Otro.",
        "TRANSITORIOS",
        "0808.10.01",
    ]
)
DOC = """| Fracción | Artículo | Ubicación en el texto | Estado | Correcto (persona) |
|---|---|---|---|---|
| 0207.14.02 | 1 y 4 | lista art. 4: renglón 4 | limpia |  |
| 1701.99.99 | 4 y 5 | renglón 6; renglón 9 | limpia |  |
| 0808.10.01 | 1 | renglón 1 | limpia |  |
| 0402.21.01 | 1 | renglón 1 | limpia |  |
| 1701.99.99 | 4 y 5 | renglón 6 | limpia |  |
"""


def test_lists_only_count_lines_inside_articles_4_and_5():
    assert check.list_lines(TEXT) == {"0207.14.02": {4: [4]}, "1701.99.99": {4: [6], 5: [9]}}


def test_fill_writes_coincide_or_difiere_per_row_and_is_idempotent():
    filled = check.fill(DOC.replace("| 0402.21.01 | 1 |", "| 0207.14.02 | 1 |"), TEXT)
    rows = [line for line in filled.splitlines() if line.startswith("| 0") or line.startswith("| 1")]
    assert "| coincide: art. 4, renglón 4 |" in rows[0]
    assert "| coincide: art. 4, renglón 6; art. 5, renglón 9 |" in rows[1]
    assert "| coincide: no está en las listas de los arts. 4 y 5 |" in rows[2]
    assert "| difiere: la captura la lista en art. 4, renglón 4; la fila dice art. 1 |" in rows[3]
    assert "difiere: la captura la lista en art. 4, renglón 6; art. 5, renglón 9; la fila no cita el renglón 9" in rows[4]
    assert check.fill(filled, TEXT) == filled
    assert filled.splitlines()[0].count("|") == DOC.splitlines()[0].count("|") + 1


def test_capture_must_match_the_cited_hash():
    text = "otro texto"
    with pytest.raises(ValueError, match="hashes to"):
        check.checked_text({"text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest()})
    with pytest.raises(ValueError, match="no capture"):
        check.checked_text(None)
