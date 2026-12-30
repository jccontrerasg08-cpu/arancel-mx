from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import pytest

from arancel_mx.certification.dof_signature import (
    BANXICO_ROOT_DER_SHA256,
    SAT_INTERMEDIATE_DER_SHA256,
    inspect_signed_edition_pdf,
    pinned_trust_anchors,
)

ROOT = Path(__file__).resolve().parents[2]
SIGNED_EDITION = ROOT / "tests" / "fixtures" / "pdf" / "sidof" / "330185.pdf"
UNSIGNED_FIXTURE = ROOT / "tests" / "fixtures" / "pdf" / "decrees" / "LIGIE_2022_tarifa16_13oct26.pdf"


def test_pinned_trust_anchors_match_issue_415_der_fingerprints():
    anchors = pinned_trust_anchors()
    assert anchors["banxico_root_sha256"] == BANXICO_ROOT_DER_SHA256
    assert anchors["sat_intermediate_sha256"] == SAT_INTERMEDIATE_DER_SHA256


def test_official_signed_edition_has_valid_digest_and_pinned_chain():
    pdf = SIGNED_EDITION.read_bytes()
    assert sha256(pdf).hexdigest() == "0e41ca4a9a0aeb4c3dab4f8302537f8940b51f99c61311444b3f1f9456ed0bd2"
    report = inspect_signed_edition_pdf(pdf)
    assert report["digest_valid"] is True
    assert report["chain_valid"] is True
    assert report["whole_document"] is True
    assert report["page_count"] >= 5
    assert report["declared_signing_time"] == "D:20261013000242-06'00'"
    assert report["authenticity"] == "unverified"
    assert report["revocation_status"] == "unknown"
    assert report["independent_signing_time"] == "unknown"
    assert report["signer_authorization"] == "unverified"


def test_tampered_or_unsigned_pdfs_fail_closed():
    pdf = bytearray(SIGNED_EDITION.read_bytes())
    pdf[10] ^= 0x01
    with pytest.raises(ValueError, match="invalid SIDOF edition signature"):
        inspect_signed_edition_pdf(bytes(pdf))
    with pytest.raises(ValueError, match="exactly one detached signature"):
        inspect_signed_edition_pdf(UNSIGNED_FIXTURE.read_bytes())
    with pytest.raises(ValueError, match="not a PDF"):
        inspect_signed_edition_pdf(b"not-a-pdf")
