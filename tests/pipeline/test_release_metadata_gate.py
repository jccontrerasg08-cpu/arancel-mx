"""The build refuses release metadata that is not publishable or malformed."""
from __future__ import annotations

import pytest

from arancel_mx.pipeline.build import _validated_release_metadata
from tests.pipeline.test_build import release_metadata


def test_valid_release_metadata_passes():
    assert _validated_release_metadata({"release_metadata": release_metadata()})["reconciliation"]["publishable"] is True


CASES = [
    ("not an object", lambda m: "text", "release_metadata must be an object"),
    ("reconciliation not an object", lambda m: {**m, "reconciliation": []}, "reconciliation must be an object"),
    ("not publishable", lambda m: {**m, "reconciliation": {**m["reconciliation"], "publishable": False}}, "reconciliation must be publishable"),
    ("publishable truthy string", lambda m: {**m, "reconciliation": {**m["reconciliation"], "publishable": "true"}}, "reconciliation must be publishable"),
    ("source_identity string", lambda m: {**m, "source_identity": "ligie"}, "source_identity must be a list"),
    ("nico_coverage list", lambda m: {**m, "nico_coverage": []}, "nico_coverage must be an object"),
    ("nom_annex unknown status", lambda m: {**m, "nom_annex": {"status": "maybe"}}, "nom_annex must be an object with a known status"),
    ("rate_validity list", lambda m: {**m, "rate_validity": []}, "rate_validity must be an object"),
    ("rate_corrections list", lambda m: {**m, "rate_corrections": []}, "rate_corrections must be an object"),
]


@pytest.mark.parametrize(("case", "mutate", "message"), CASES, ids=[c[0] for c in CASES])
def test_build_rejects_unpublishable_or_malformed_release_metadata(case, mutate, message):
    with pytest.raises(ValueError, match=message):
        _validated_release_metadata({"release_metadata": mutate(release_metadata())})
