from pathlib import Path

from arancel_mx.parsers.decrees import parse_decree_rows
from scripts.legal_review_checklist import DECREES, FIXTURES, rows_with_pages


def test_checklist_keeps_every_extracted_row_and_its_page() -> None:
    for name in FIXTURES:
        path = DECREES / name
        paged = rows_with_pages(path)
        assert [row for _, row in paged] == parse_decree_rows(path)
        assert all(page >= 1 for page, _ in paged)


def test_committed_checklist_lists_every_fixture() -> None:
    text = Path("docs/research/legal-review-checklist.md").read_text(encoding="utf-8")
    for name in FIXTURES:
        assert f"## {name}" in text
    assert "no una conclusión jurídica" in text
