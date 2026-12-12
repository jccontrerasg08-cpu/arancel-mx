from __future__ import annotations

from typing import Any

import pytest

from arancel_mx.certification.bundle import _certify_source_provenance
from arancel_mx.pipeline.dof_amendments import amendment_role, load_amendments

REGISTRY_VERSION = "2026-11-17"
REQUIRED_ROLES = (
    ("ligie", "ligie_snapshot"),
    ("nico", "nico_snapshot"),
    ("diputados_ligie", "legal_ledger"),
    ("diputados_ligie", "consolidated_text"),
    ("dof_law_reform", "law_reform"),
    ("dof_tariff_decree", "tariff_decree"),
)


def _provenance(amendment_version: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    digest, amendments = load_amendments()
    role = amendment_role(amendments[0])
    rows = [
        (key, document_role, REGISTRY_VERSION)
        for key, document_role in REQUIRED_ROLES
    ]
    rows.append(("dof_amendment", role, amendment_version))
    captured: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []
    identities: list[dict[str, Any]] = []
    for index, (dataset_key, document_role, version) in enumerate(rows):
        source_id = f"source-{index}"
        source_url = f"https://official.example/{source_id}.pdf"
        sha256 = f"{index + 1:064x}"
        captured.append({
            "dataset_key": dataset_key,
            "document_role": document_role,
            "filename": f"{source_id}.pdf",
            "sha256": sha256,
            "source_document_id": source_id,
            "source_url": source_url,
        })
        documents.append({
            "source_document_id": source_id,
            "source_url": source_url,
            "sha256": sha256,
        })
        identities.append({
            "dataset_key": dataset_key,
            "document_role": document_role,
            "source_url": source_url,
            "sha256": sha256,
            "registry_version": version,
        })
    return {
        "registry_version": REGISTRY_VERSION,
        "source_documents": documents,
        "source_identity": identities,
    }, captured


def test_certifies_amendment_identity_with_its_own_registry_digest() -> None:
    digest, _ = load_amendments()
    manifest, captured = _provenance(f"{digest}:2026-12-01")
    _certify_source_provenance(manifest, captured)


def test_rejects_amendment_identity_from_another_registry() -> None:
    manifest, captured = _provenance(f"{'0' * 64}:2026-12-01")
    with pytest.raises(ValueError, match="amendment registry version mismatch"):
        _certify_source_provenance(manifest, captured)


def test_rejects_noncanonical_amendment_effective_dates() -> None:
    digest, _ = load_amendments()
    manifest, captured = _provenance(f"{digest}:2026-12-02:2026-12-01")
    with pytest.raises(ValueError, match="amendment dates are not canonical"):
        _certify_source_provenance(manifest, captured)
