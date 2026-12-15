from dataclasses import replace

import pytest

from arancel_mx.consumer.dataset import Dataset
from arancel_mx.consumer.integrity import sha256_file
from arancel_mx.static_api import build_static_api
from scripts import rehearse_static_rollback
from scripts.rehearse_static_rollback import _activate, rehearse_rollback
from tests.consumer.conftest import create_consumer_duckdb


def test_rollback_restores_the_verified_static_tree_after_active_asset_corruption(tmp_path):
    before = Dataset.open(create_consumer_duckdb(tmp_path / "before.duckdb"))
    after = Dataset.open(create_consumer_duckdb(tmp_path / "after.duckdb", dataset_version="2026.08.12"))
    with pytest.raises(ValueError, match="requires two verified"):
        rehearse_rollback(before, after, probe_code="01012101")

    baseline = Dataset(before.info.path, replace(before.info, release_verified=True))
    candidate = Dataset(after.info.path, replace(after.info, release_verified=True))
    result = rehearse_rollback(baseline, candidate, probe_code="01012101")
    assert result["detected_failures"] == ["sha256 mismatch: records/01.json"]
    assert result["activated_candidate"]["probe"]["dataset_version"] == "2026.08.12"
    assert result["restored_baseline"] == result["baseline"]
    assert result["restored_baseline"]["probe"]["dataset_version"] == "2026.08.11"
    assert result["restored_exact_manifest"] is True
    assert rehearse_rollback(baseline, candidate, probe_code="01012101") == result
    assert result["source_duckdb_sha256"] == {
        "data-2026.08.11": sha256_file(before.info.path),
        "data-2026.08.12": sha256_file(after.info.path),
    }
    with pytest.raises(ValueError, match="baseline must be an older verified release"):
        rehearse_rollback(candidate, baseline, probe_code="01012101")


def test_an_unexpected_rollback_manifest_cannot_replace_the_active_pointer(tmp_path):
    source = create_consumer_duckdb(tmp_path / "data.duckdb")
    previous = tmp_path / "previous"
    current = tmp_path / "current"
    for target in (previous, current):
        build_static_api(source, target, dataset_tag="data-2026.08.11", release_verified=True)
    (tmp_path / "active").symlink_to(current.name, target_is_directory=True)

    with pytest.raises(ValueError, match="different manifest"):
        _activate(tmp_path, previous, "data-2026.08.11", "01012101", expected_manifest_sha256="0" * 64)
    assert (tmp_path / "active").resolve() == current.resolve()


def test_rollback_rejects_input_that_changes_during_static_build(tmp_path, monkeypatch):
    before = Dataset.open(create_consumer_duckdb(tmp_path / "before.duckdb"))
    after = Dataset.open(create_consumer_duckdb(tmp_path / "after.duckdb", dataset_version="2026.08.12"))
    baseline = Dataset(before.info.path, replace(before.info, release_verified=True))
    candidate = Dataset(after.info.path, replace(after.info, release_verified=True))

    def build_with_changed_source(source, *args, **kwargs):
        build_static_api(source, *args, **kwargs)
        with source.open("ab") as handle:
            handle.write(b"changed after reading")

    monkeypatch.setattr(rehearse_static_rollback, "build_static_api", build_with_changed_source)
    with pytest.raises(ValueError, match="source DuckDB changed during static build"):
        rehearse_rollback(baseline, candidate, probe_code="01012101")
