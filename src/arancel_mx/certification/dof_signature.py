"""Shadow inspection of SIDOF edition PDF signatures.

This module checks detached PKCS#7 integrity and the pinned Banxico/SAT chain.
It does not establish signer authorization, revocation status, or an independent
signing time, and it never treats HTTPS, hostname, or SHA-256 as signature proof.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any

TRUST_DIR = Path(__file__).resolve().parent / "trust"
BANXICO_ROOT = TRUST_DIR / "banxico-0005.crt"
SAT_INTERMEDIATE = TRUST_DIR / "AC-Sat1190.crt"
BANXICO_ROOT_DER_SHA256 = "a86baf49b2e91d0141722c4e7026ab246183a8072926e9983edbd4e5ba72515d"
SAT_INTERMEDIATE_DER_SHA256 = "6d1d1f871f0d69233fc94526fecf826bee67181782d6b7e5320b279c97e8dac7"
_BYTE_RANGE = re.compile(rb"/ByteRange\s*\[\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*\]")
_CONTENTS = re.compile(rb"/Contents\s*<([0-9A-Fa-f]+)>")
_SIGNING_TIME = re.compile(rb"/M\s*\((D:[^)]+)\)")
_OPENSSL_TIMEOUT_S = 30


def _openssl() -> str:
    path = shutil.which("openssl")
    if path is None:
        raise ValueError("openssl is required to inspect a SIDOF edition signature")
    return path


def _run_openssl(args: list[str], *, input_bytes: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(  # noqa: S603 - fixed openssl binary, no shell, bounded timeout
        [_openssl(), *args],
        input=input_bytes,
        capture_output=True,
        timeout=_OPENSSL_TIMEOUT_S,
        check=False,
    )


def _der_sha256_from_cert(path: Path) -> str:
    result = _run_openssl(["x509", "-in", str(path), "-outform", "DER"])
    if result.returncode != 0 or not result.stdout:
        raise ValueError(f"cannot read pinned certificate: {path.name}")
    return sha256(result.stdout).hexdigest()


def pinned_trust_anchors() -> dict[str, str]:
    """Return the pinned DER fingerprints after checking the packaged certificates."""
    root = _der_sha256_from_cert(BANXICO_ROOT)
    intermediate = _der_sha256_from_cert(SAT_INTERMEDIATE)
    if root != BANXICO_ROOT_DER_SHA256 or intermediate != SAT_INTERMEDIATE_DER_SHA256:
        raise ValueError("pinned Banxico/SAT trust anchors do not match the recorded DER fingerprints")
    return {"banxico_root_sha256": root, "sat_intermediate_sha256": intermediate}


def _der_trim(contents: bytes) -> bytes:
    if len(contents) < 2 or contents[0] != 0x30:
        raise ValueError("SIDOF edition signature is not a DER PKCS#7 object")
    length_byte = contents[1]
    if length_byte < 0x80:
        header = 2
        size = length_byte
    else:
        count = length_byte & 0x7F
        if count == 0 or count > 4 or len(contents) < 2 + count:
            raise ValueError("SIDOF edition signature has an invalid DER length")
        header = 2 + count
        size = int.from_bytes(contents[2:header], "big")
    end = header + size
    if end > len(contents):
        raise ValueError("SIDOF edition signature is truncated")
    return contents[:end]


def _page_count(pdf: bytes) -> int:
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("PyMuPDF is required to bind extracted pages to a signed edition") from exc
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        return int(document.page_count)


def inspect_signed_edition_pdf(pdf: bytes) -> dict[str, Any]:
    """Inspect one complete SIDOF edition PDF and fail closed on integrity errors."""
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("SIDOF edition evidence is not a PDF")
    ranges = _BYTE_RANGE.findall(pdf)
    contents = _CONTENTS.findall(pdf)
    if len(ranges) != 1 or len(contents) != 1:
        raise ValueError("SIDOF edition PDF must contain exactly one detached signature")
    start1, length1, start2, length2 = (int(value) for value in ranges[0])
    if start1 != 0 or length1 <= 0 or length2 <= 0 or start2 < start1 + length1:
        raise ValueError("SIDOF edition signature ByteRange is invalid")
    if start2 + length2 != len(pdf):
        raise ValueError("SIDOF edition signature does not cover the whole document")
    signed = pdf[start1:start1 + length1] + pdf[start2:start2 + length2]
    signature = _der_trim(bytes.fromhex(contents[0].decode("ascii")))
    anchors = pinned_trust_anchors()
    with tempfile.TemporaryDirectory(prefix="dof-sig-") as tmp:
        tmp_path = Path(tmp)
        signed_path = tmp_path / "signed.bin"
        signature_path = tmp_path / "signature.der"
        chain_path = tmp_path / "chain.pem"
        leaf_path = tmp_path / "leaf.pem"
        signed_path.write_bytes(signed)
        signature_path.write_bytes(signature)
        digest = _run_openssl([
            "cms", "-verify", "-inform", "DER", "-in", str(signature_path),
            "-content", str(signed_path), "-binary", "-noverify", "-out", str(tmp_path / "out.bin"),
        ])
        if digest.returncode != 0:
            raise ValueError("invalid SIDOF edition signature")
        printed = _run_openssl(["pkcs7", "-inform", "DER", "-in", str(signature_path), "-print_certs"])
        if printed.returncode != 0 or b"BEGIN CERTIFICATE" not in printed.stdout:
            raise ValueError("SIDOF edition signature does not contain a signer certificate")
        chain_path.write_bytes(printed.stdout)
        leaf = _run_openssl(["x509", "-in", str(chain_path), "-out", str(leaf_path)])
        if leaf.returncode != 0:
            raise ValueError("cannot read the SIDOF edition signer certificate")
        chain = _run_openssl([
            "verify", "-CAfile", str(BANXICO_ROOT), "-untrusted", str(SAT_INTERMEDIATE), str(leaf_path),
        ])
        if chain.returncode != 0:
            raise ValueError("SIDOF edition signer certificate is not chained to the pinned Banxico/SAT anchors")
        leaf_der = _run_openssl(["x509", "-in", str(leaf_path), "-outform", "DER"])
        subject = _run_openssl(["x509", "-in", str(leaf_path), "-noout", "-subject"])
    declared = _SIGNING_TIME.search(pdf)
    return {
        "signature_present": True,
        "digest_valid": True,
        "whole_document": True,
        "chain_valid": True,
        "signer_certificate_sha256": sha256(leaf_der.stdout).hexdigest(),
        "signer_subject": subject.stdout.decode("utf-8", "replace").strip(),
        "declared_signing_time": declared.group(1).decode("ascii") if declared else None,
        "page_count": _page_count(pdf),
        "trust_anchors": anchors,
        "signer_authorization": "unverified",
        "revocation_status": "unknown",
        "independent_signing_time": "unknown",
        # Integrity of the PDF signature is not DOF signature authenticity.
        "authenticity": "unverified",
    }
