from datetime import date

from arancel_mx.pipeline.dof_amendments import amend_nico, amend_nom, load_amendments


def test_nico_changes_preserve_dof_provenance_and_the_effective_date():
    _, amendments = load_amendments()
    nico = next(item for item in amendments if item["baseline_kind"] == "nico")
    rows = [{"code": code, "source_document_id": "snice"} for code in nico["suppress"]]
    rows.extend([
        {"code": "3920499901", "source_document_id": "snice"},
        {"code": "8515809101", "source_document_id": "snice"},
    ])
    reconciled = amend_nico(rows, nico, "dof-5804791")

    assert len(reconciled) == len(rows) + 7
    assert not {row["code"] for row in reconciled}.intersection(nico["suppress"])
    added = [row for row in reconciled if row["source_document_id"] == "dof-5804791"]
    assert {row["code"] for row in added} == {code for code, _ in nico["create"]}
    assert {row["classification_effective_from"] for row in added} == {date(2026, 11, 25)}


def test_nom_changes_keep_ellipses_and_use_the_amendment_for_new_text():
    _, amendments = load_amendments()
    may, september = amendments[:2]
    nicos = [{"nico": "00", "description": "Descendiente del corte original"}]
    rows = [
        {"fraction8": "84136001", "numeral": 1, "nom": "NOM-004-ENER-2014", "nico": []},
        {"fraction8": "84136099", "numeral": 1, "nom": "NOM-004-ENER-2014", "nico": nicos},
        {"fraction8": "95030022", "numeral": 3, "nom": "NOM-015-SCFI-2007", "nico": []},
    ]
    earlier = amend_nom(rows, may, "dof-5788992", date(2026, 9, 29))
    updated = amend_nom(earlier, september, "dof-5799697", date(2026, 12, 11))

    assert not any(row["fraction8"] == "84136001" for row in updated)
    pump, = [row for row in updated if row["fraction8"] == "84136099"]
    assert (pump["nom"], pump["nico"], pump["source_document_id"]) == ("NOM-004-ENER-2025", nicos, "dof-5788992")
    assert rows[-1] in updated
    assert any(row["fraction8"] == "85171301" and row["nom"] == "NOM-221/2-SCFI-2018" for row in updated)
    early_september = amend_nom(earlier, september, "dof-5799697", date(2026, 9, 29))
    assert not any(row["nom"] == "NOM-221/2-SCFI-2018" for row in early_september)


def test_reviewed_nico_amendment_starts_after_publication_and_respects_expiry():
    import pytest

    from arancel_mx.pipeline.dof_amendments import amendment_applies

    _, amendments = load_amendments()
    nico = next(item for item in amendments if item["note"] == 5804791)
    assert not amendment_applies(nico, date(2026, 11, 24))
    assert amendment_applies(nico, date(2026, 11, 25))
    assert amendment_applies(nico, date(2027, 1, 1))
    temporary = {**nico, "effective_to": "2026-12-31"}
    assert amendment_applies(temporary, date(2026, 12, 31))
    assert not amendment_applies(temporary, date(2027, 1, 1))
    with pytest.raises(ValueError, match="ends before"):
        amendment_applies({**nico, "effective_to": "2026-11-24"}, date(2026, 11, 25))


def test_the_december_agreement_adds_the_steel_nom_and_leaves_the_conditional_cement_nom_out():
    from arancel_mx.pipeline.dof_amendments import amendment_applies

    _, amendments = load_amendments()
    steel, = [item for item in amendments if item["note"] == 5809925]
    assert not amendment_applies(steel, date(2026, 12, 30))
    assert amendment_applies(steel, date(2026, 12, 31))

    kept = {"fraction8": "73141999", "numeral": 3, "nom": "NOM-050-SCFI-2004", "nico": []}
    rows = amend_nom([kept], steel, "dof-5809925", date(2026, 12, 31))

    assert kept in rows
    added = [row for row in rows if row is not kept]
    assert {row["fraction8"] for row in added} == {
        "72142001", "72142099", "72149999", "72155091", "72159099", "72283099", "73089002", "73089099",
        "73141999", "73142001", "73143101", "73143999", "73144999",
    }
    assert {(row["numeral"], row["nom"]) for row in added} == {(1, "NOM-251-SE-2025")}
    assert all(str(row["scope"]).startswith("Únicamente: ") and row["nico"] for row in added)
    # Numeral 5 (cement, NOM-EM-023-SE-2026) applies only after a notice the Secretaría has yet to issue.
    assert not any(item["fraction8"].startswith("2523") for item in steel["requirements"])
