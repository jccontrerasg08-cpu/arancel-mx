from datetime import date

import pytest

from scripts.check_dof_index_headings import heading_ids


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
