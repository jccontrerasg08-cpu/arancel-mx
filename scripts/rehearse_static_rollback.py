"""Rehearse restoration of a verified static release entirely offline."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from typing import Any, Sequence

from arancel_mx.consumer.cache import DatasetCache
from arancel_mx.consumer.dataset import Dataset
from arancel_mx.consumer.integrity import sha256_file
from arancel_mx.domain.normalization import normalize_code
from arancel_mx.static_api import StaticApi, build_static_api, verify_static_api
from scripts.legal_history import history_files


def _observe(root: Path, tag: str, code: str) -> dict[str, Any]:
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    meta = json.loads((root / "meta.json").read_text(encoding="utf-8"))
    if (
        manifest["dataset_tag"] != tag or meta["dataset_tag"] != tag
        or manifest["dataset_version"] != tag.removeprefix("data-")
        or meta["dataset_version"] != manifest["dataset_version"]
        or meta["release_verified"] is not True
        or meta["structural_valid"] is not True
    ):
        raise ValueError(f"static release identity mismatch for {tag}")
    problems = verify_static_api(root)
    if problems:
        raise ValueError("; ".join(problems))
    record = StaticApi(root).lookup(code)
    if record.dataset_version != manifest["dataset_version"]:
        raise ValueError(f"static probe version mismatch for {code}")
    return {
        "dataset_tag": tag,
        "manifest_sha256": sha256_file(manifest_path),
        "files": len(manifest["files"]),
        "record_count": manifest["record_count"],
        "probe": {
            "code": record.code,
            "dataset_version": record.dataset_version,
            "igi": record.igi.text if record.igi else None,
            "ige": record.ige.text if record.ige else None,
        },
    }


def _activate(
    root: Path, target: Path, tag: str, code: str, *, expected_manifest_sha256: str | None = None,
) -> None:
    verified = _observe(target, tag, code)
    if expected_manifest_sha256 is not None and verified["manifest_sha256"] != expected_manifest_sha256:
        raise ValueError("rollback target has a different manifest from the initial verified tree")
    next_tree = root / "next"
    next_tree.symlink_to(target.name, target_is_directory=True)
    next_tree.replace(root / "active")


def rehearse_rollback(
    baseline: Dataset, candidate: Dataset, *, probe_code: str,
) -> dict[str, Any]:
    """Activate a candidate in a temporary tree, corrupt it and restore the prior tree."""
    if any(
        not dataset.info.release_verified or dataset.info.source != "managed-cache"
        for dataset in (baseline, candidate)
    ):
        raise ValueError("rollback rehearsal requires two verified cached releases")
    baseline_version, candidate_version = baseline.info.dataset_version, candidate.info.dataset_version
    # Cached data tags use zero-padded ISO dates and revision numbers.
    if not baseline_version or not candidate_version or baseline_version >= candidate_version:
        raise ValueError("baseline must be an older verified release than the candidate")
    baseline_tag = f"data-{baseline_version}"
    candidate_tag = f"data-{candidate_version}"
    code = normalize_code(probe_code)
    database_sha256 = {}
    manifest_sha256 = {}
    with TemporaryDirectory(prefix="arancel-rollback-") as directory:
        root = Path(directory)
        previous, next_release = root / "baseline", root / "candidate"
        for dataset, target, tag in (
            (baseline, previous, baseline_tag), (candidate, next_release, candidate_tag),
        ):
            source = Path(dataset.info.path)
            cache = DatasetCache(source.parent.parent)
            paths = cache.paths(tag)
            if source != paths.duckdb:
                raise ValueError(f"rollback input does not match the verified cache path for {tag}")
            receipt = cache.load_verified(tag)
            expected_files = (
                ("DuckDB", paths.duckdb, receipt.duckdb_sha256),
                ("manifest", paths.manifest, receipt.manifest_sha256),
            )
            snapshot = root / f"{target.name}-source"
            snapshot.mkdir()
            for label, original, expected in expected_files:
                copied = snapshot / original.name
                copyfile(original, copied)
                if sha256_file(copied) != expected:
                    raise ValueError(f"source {label} differs from verified cache for {tag}")

            snapshot_db = snapshot / source.name
            with Dataset.open(snapshot_db).connect() as connection:
                release_row = connection.execute(
                    "SELECT generated_at FROM dataset_release WHERE dataset_version = ?",
                    [dataset.info.dataset_version],
                ).fetchone()
            if release_row is None or not isinstance(release_row[0], datetime):
                raise ValueError(f"missing release timestamp for {tag}")
            timestamp = release_row[0]
            generated_at = (
                timestamp.astimezone(timezone.utc) if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
            )
            build_static_api(
                snapshot_db, target, dataset_tag=tag, release_verified=True,
                generated_at=generated_at,
                extra_files=history_files(tag),
            )
            for label, original, expected in expected_files:
                if sha256_file(snapshot / original.name) != expected:
                    raise ValueError(f"source {label} changed during static build for {tag}")
            database_sha256[tag] = receipt.duckdb_sha256
            manifest_sha256[tag] = receipt.manifest_sha256

        active = root / "active"
        _activate(root, previous, baseline_tag, code)
        initial = _observe(active, baseline_tag, code)
        _activate(root, next_release, candidate_tag, code)
        activated = _observe(active, candidate_tag, code)

        damaged_asset = f"records/{code[:2]}.json"
        (next_release / damaged_asset).write_bytes(b"[]\n")
        problems = verify_static_api(active)
        if problems != [f"sha256 mismatch: {damaged_asset}"]:
            raise ValueError(f"unexpected fault injection result: {problems}")

        _activate(root, previous, baseline_tag, code, expected_manifest_sha256=initial["manifest_sha256"])
        restored = _observe(active, baseline_tag, code)
        if restored != initial:
            raise ValueError("restored release differs from the initial verified tree")
        return {
            "mode": "isolated_static_rollback",
            "source_duckdb_sha256": database_sha256,
            "source_manifest_sha256": manifest_sha256,
            "baseline": initial,
            "activated_candidate": activated,
            "detected_failures": problems,
            "restored_baseline": restored,
            "restored_exact_manifest": True,
        }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--probe-code", required=True)
    args = parser.parse_args(argv)
    print(json.dumps(rehearse_rollback(
        Dataset.version(args.baseline, offline=True, cache_dir=args.cache_dir),
        Dataset.version(args.candidate, offline=True, cache_dir=args.cache_dir),
        probe_code=args.probe_code,
    ), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
