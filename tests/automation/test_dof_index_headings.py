from contextlib import nullcontext
from datetime import date, datetime, timezone
from hashlib import sha256

import pytest

from arancel_mx.sources import dof_index
from arancel_mx.sources.dof_index import heading_ids
from arancel_mx.sources.http import FetchedDocument


def test_only_unambiguous_official_heading_ids_are_returned():
    html = """
    <span>Fecha: 14/12/2026 - Edici&oacute;n Matutina</span>
    <td class="subtitle_azul">Dependencia <a href="/nota_to_doc.php?codnota=1">DOC</a></td>
    <td><a href="/nota_to_doc.php?codnota=2">Regular note</a></td>
    <td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=3">Ambiguous</a></td>
    <td><a href="/nota_detalle.php?codigo=3&amp;fecha=14/12/2026">Full note</a></td>
    <td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=4">Duplicated</a></td>
    <td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=4">Duplicated</a></td>
    <td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=5&amp;codnota=6">Ambiguous</a></td>
    <td class="subtitle_azul"><a href="https://other.example/nota_to_doc.php?codnota=7">External</a></td>
    """
    assert heading_ids(html, date(2026, 12, 14), "MAT") == {1}


@pytest.mark.parametrize("day,edition", [(date(2026, 12, 13), "MAT"), (date(2026, 12, 14), "VES")])
def test_index_must_identify_the_expected_date_and_edition(day, edition):
    with pytest.raises(ValueError, match="index date or edition mismatch"):
        heading_ids("<span>Fecha: 14/12/2026 - Edición Matutina</span>", day, edition)


def test_capture_preserves_the_bytes_and_declared_charset(tmp_path, monkeypatch):
    day = date(2026, 12, 14)
    url = "https://dof.gob.mx/index.php?year=2026&month=12&day=14&edicion=MAT"
    content = (
        "<span>Fecha: 14/12/2026 - Edición Matutina</span>"
        '<td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=1">DOC</a></td>'
    ).encode("iso-8859-1")
    document = FetchedDocument(url, url, "text/html", content, datetime.now(timezone.utc), "iso-8859-1")
    monkeypatch.setattr(dof_index, "build_official_session", lambda: nullcontext(None))
    monkeypatch.setattr(dof_index, "fetch_official_document", lambda *args, **kwargs: document)

    receipt = dof_index.fetch_index_headings(day, "MAT", evidence_dir=tmp_path)

    assert receipt.ids == {1}
    assert receipt.charset == "iso-8859-1"
    assert receipt.sha256 == sha256(content).hexdigest()
    assert (tmp_path / receipt.sha256).read_bytes() == content
    assert dof_index.fetch_index_headings(day, "MAT", evidence_dir=tmp_path) == receipt
