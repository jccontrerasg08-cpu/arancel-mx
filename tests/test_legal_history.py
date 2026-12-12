import json

from scripts.legal_history import history_files


def test_release_history_links_each_nico_to_its_fraction_and_evidence():
    tag = "data-2026.12.12.r0001"
    chapters = history_files(tag)
    payload = json.loads(chapters["history/39.json"])
    assert payload["tag"] == tag
    entries = payload["rows"]["39172203"]
    assert any(e.get("nico") == "3917220301" and e["kind"] == "suppress" for e in entries)
    assert any(e.get("nico") == "3917220302" and e["kind"] == "create" for e in entries)
    assert all(e["source_url"].startswith("https://") for e in entries)
    assert any(e["kind"] == "rate" for e in entries)


def test_old_release_excludes_later_publications_but_keeps_announced_changes():
    chapters = history_files("data-2022.06.07.r0001")
    entries = [row for data in chapters.values()
               for rows in json.loads(data)["rows"].values() for row in rows]
    assert entries
    assert all(row["dof_date"] <= "2022-06-07" for row in entries)
    assert any(row.get("entry_into_force", "") > "2022-06-07" for row in entries)
