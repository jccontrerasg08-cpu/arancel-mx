from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Mapping


@dataclass(frozen=True)
class CaptureManifest:
    path: Path
    manifest_path: Path
    sha256: str
    metadata: Mapping[str, Any]


def _safe_segment(value: object) -> str:
    segment = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-._")
    if not segment:
        raise ValueError("capture metadata contains an empty path segment")
    return segment


def atomic_write_bytes(path: Path, content: bytes) -> None:
    """Write a complete artifact before replacing the destination."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = NamedTemporaryFile(
        "wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False,
    )
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    """Write compact, key-sorted JSON so readers never see a partial file."""
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
    atomic_write_bytes(path, text.encode("utf-8"))


def capture_document(
    content: bytes, metadata: Mapping[str, Any], raw_root: Path
) -> CaptureManifest:
    required = ("source_id", "kind", "observed_at", "source_url", "filename")
    missing = [key for key in required if not metadata.get(key)]
    if missing:
        raise ValueError(f"missing capture metadata: {', '.join(missing)}")
    digest = hashlib.sha256(content).hexdigest()
    directory = (
        Path(raw_root)
        / _safe_segment(metadata["observed_at"])
        / _safe_segment(metadata["source_id"])
        / _safe_segment(metadata["kind"])
    )
    directory.mkdir(parents=True, exist_ok=True)
    filename = _safe_segment(metadata["filename"])
    target = directory / filename
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            candidate = target.with_name(f"{target.stem}-{digest[:8]}{target.suffix}")
            if candidate.exists() and hashlib.sha256(candidate.read_bytes()).hexdigest() != digest:
                raise ValueError(f"capture hash collision: {candidate}")
            target = candidate
    if not target.exists():
        atomic_write_bytes(target, content)
    manifest_path = target.with_suffix(target.suffix + ".manifest.json")
    payload = dict(metadata)
    payload.update({"path": target.relative_to(raw_root).as_posix(), "sha256": digest, "size": len(content)})
    if manifest_path.exists():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        comparable_existing = {
            key: value for key, value in existing.items() if key != "retrieved_at"
        }
        comparable_payload = {
            key: value for key, value in payload.items() if key != "retrieved_at"
        }
        if comparable_existing != comparable_payload:
            raise ValueError(f"capture manifest conflict: {manifest_path}")
        payload = existing
    else:
        atomic_write_json(manifest_path, payload)
    return CaptureManifest(target, manifest_path, digest, payload)
