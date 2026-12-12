from __future__ import annotations

from typing import Any

import pytest

from arancel_mx.certification.bundle import _certify_source_provenance
from arancel_mx.pipeline.dof_amendments import amendment_role, load_amendments

REGISTRY_VERSION = "2026-11-17"
RELEASE_DATE = "2026-12-11"
REQUIRED_ROLES = (
    ("ligie", "ligie_snapshot"),
    ("nico", "nico_snapshot"),
    ("diputados_ligie", "legal_ledger"),
    ("diputados_ligie", "consolidated_text"),
    ("dof_law_reform", "law_reform"),
    ("dof_tariff_decree", "tariff_decree"),
)


def _amendment_version(amendment: dict[str, Any], digest: str) -> str:
    dates = sorted({
        row["verified_as_of"]
        for row in amendment.get("requirements", [])
        if isinstance(row, dict)
        and isinstance(row.get("verified_as_of"), str)
        and row["verified_as_of"] <= RELEASE_DATE
    })
    return ":".join([digest, *dates])


def _provenance(amendment_version: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    _, amendments = load_amendments()
    role = amendment_role(amendments[0])
    rows = [
        (key, document_role, REGISTRY_VERSION)
        for key, document_role in REQUIRED_ROLES
    ]
    rows.append((f"dof_{role}", role, amendment_version))
    captured: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []
    identities: list[dict[str, Any]] = []
    for index, (dataset_key, document_role, version) in enumerate(rows):
        source_id = f"source-{index}"
        source_url = f"https://official.example/{source_id}.pdf"
        digest = f"{index + 1:064x}"
        captured.append({
            "dataset_key": dataset_key,
            "document_role": document_role,
            "filename": f"{source_id}.pdf",
            "sha256": digest,
            "source_document_id": source_id,
            "source_url": source_url,
        })
        documents.append({
            "source_document_id": source_id,
            "source_url": source_url,
            "sha256": digest,
        })
        identities.append({
            "dataset_key": dataset_key,
            "document_role": document_role,
            "source_url": source_url,
            "sha256": digest,
            "registry_version": version,
        })
    return {
        "registry_version": REGISTRY_VERSION,
        "effective_as_of": RELEASE_DATE,
        "source_documents": documents,
        "source_identity": identities,
    }, captured


def test_certifies_amendment_identity_with_its_own_registry_digest() -> None:
    digest, amendments = load_amendments()
    manifest, captured = _provenance(_amendment_version(amendments[0], digest))
    _certify_source_provenance(manifest, captured)


def test_rejects_amendment_identity_from_another_registry() -> None:
    digest, amendments = load_amendments()
    expected = _amendment_version(amendments[0], "0" * 64)
    manifest, captured = _provenance(expected)
    with pytest.raises(ValueError, match="amendment provenance mismatch"):
        _certify_source_provenance(manifest, captured)


def test_rejects_unreviewed_amendment_effective_date() -> None:
    digest, amendments = load_amendments()
    expected = _amendment_version(amendments[0], digest) + ":2026-12-11"
    manifest, captured = _provenance(expected)
    with pytest.raises(ValueError, match="amendment provenance mismatch"):
        _certify_source_provenance(manifest, captured)
