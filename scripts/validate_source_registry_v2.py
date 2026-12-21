"""Offline, standard-library validator for the independent national source catalogue."""
from __future__ import annotations
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

TOP = {"schema_version", "catalog_id", "generated_at", "sources"}
FIELDS = {"source_id", "authority_id", "collection_id", "channel_id", "name", "jurisdiction", "roles", "canonical_url", "allowed_hosts", "media_types", "discovery", "cadence", "terms", "retention", "fallback_source_ids", "coverage"}
ENUMS = {
 "jurisdiction": {"federal", "state", "municipal", "international"},
 "roles": {"legal_publication", "legal_discovery", "consolidated_text", "operational_dataset", "statistical_dataset", "procedure_metadata", "reference_only"},
 "discovery": {"html_index", "api", "rss_atom", "sitemap", "manual_inventory", "static_file"},
 "cadence": {"continuous", "daily", "weekly", "monthly", "quarterly", "annual", "on_change", "manual"},
 "terms_status": {"not_reviewed", "reviewed", "restricted", "unknown"},
 "redistribution": {"allowed", "metadata_only", "restricted", "unknown"},
 "retention": {"content_addressed", "release_artifact", "metadata_only", "ephemeral"},
 "coverage": {"unknown", "discovery_only", "partially_captured", "captured", "extracted", "reconciled", "certified"},
}
ID_PATTERNS = {"source_id": r"src\.[a-z0-9][a-z0-9.-]*", "authority_id": r"auth\.[a-z0-9][a-z0-9.-]*", "collection_id": r"col\.[a-z0-9][a-z0-9.-]*", "channel_id": r"chn\.[a-z0-9][a-z0-9.-]*"}

# RFC 3339 shapes behind the schema's "date" and "date-time" formats. Python's fromisoformat alone also takes
# forms the schema does not, such as "20261219", "2026-W51-6", a date-only timestamp or one without an offset.
RFC3339_DATE = r"\d{4}-\d{2}-\d{2}"
RFC3339_DATE_TIME = r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)"

def _iso(value: object, label: str, errors: list[str], date_time: bool = False) -> None:
    if not isinstance(value, str):
        errors.append(f"{label}: expected ISO string")
        return
    if not re.fullmatch(RFC3339_DATE_TIME if date_time else RFC3339_DATE, value):
        errors.append(f"{label}: invalid ISO value")
        return
    try:
        datetime.fromisoformat(value.upper().replace("Z", "+00:00")) if date_time else date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label}: invalid ISO value")

def _url(value: object, hosts: set[str], label: str, errors: list[str]) -> None:
    if not isinstance(value, str):
        errors.append(f"{label}: expected URL")
        return
    p = urlparse(value)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        errors.append(f"{label}: must be absolute HTTPS without credentials")
    elif hosts and p.hostname.lower() not in hosts:
        errors.append(f"{label}: host {p.hostname!r} is not allowlisted")

def validate_registry(payload: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["$: expected object"]
    errors += [f"$: unknown field {k!r}" for k in sorted(set(payload) - TOP)]
    errors += [f"$: missing field {k!r}" for k in sorted(TOP - set(payload))]
    if payload.get("schema_version") != "2.0.0": errors.append("schema_version: expected 2.0.0")
    if payload.get("catalog_id") != "mx.foreign-trade.sources": errors.append("catalog_id: invalid")
    _iso(payload.get("generated_at"), "generated_at", errors, True)
    sources = payload.get("sources")
    if not isinstance(sources, list): return errors + ["sources: expected array"]
    ids: set[str] = set()
    fallback_refs: list[tuple[int, str]] = []
    for i, s in enumerate(sources):
        p = f"sources[{i}]"
        if not isinstance(s, dict):
            errors.append(f"{p}: expected object")
            continue
        errors += [f"{p}: unknown field {k!r}" for k in sorted(set(s) - FIELDS)]
        errors += [f"{p}: missing field {k!r}" for k in sorted(FIELDS - set(s))]
        for field, pattern in ID_PATTERNS.items():
            value = s.get(field)
            if not isinstance(value, str) or not re.fullmatch(pattern, value):
                errors.append(f"{p}.{field}: invalid stable ID")
        sid = s.get("source_id")
        if isinstance(sid, str):
            if sid in ids: errors.append(f"{p}.source_id: duplicate ID {sid!r}")
            ids.add(sid)
        if not isinstance(s.get("name"), str) or not s["name"].strip(): errors.append(f"{p}.name: empty")
        for field, enum in (("jurisdiction", ENUMS["jurisdiction"]), ("retention", ENUMS["retention"])):
            if not isinstance(s.get(field), str) or s.get(field) not in enum: errors.append(f"{p}.{field}: invalid value")
        roles = s.get("roles")
        if not isinstance(roles, list) or not roles or any(not isinstance(x, str) for x in roles) or len(roles) != len(set(roles)):
            errors.append(f"{p}.roles: expected non-empty unique string array")
        elif set(roles) - ENUMS["roles"]: errors.append(f"{p}.roles: unknown role")
        hosts = s.get("allowed_hosts")
        # Same rule as the schema pattern ^[a-z0-9.-]+$: hosts are written in lowercase, so the catalogue is the
        # single canonical spelling compared against URLs.
        if not isinstance(hosts, list) or not hosts or any(not isinstance(x, str) or not re.fullmatch(r"[a-z0-9.-]+", x) for x in hosts):
            errors.append(f"{p}.allowed_hosts: expected non-empty string array")
            hostset: set[str] = set()
        else:
            hostset = {x.lower() for x in hosts}
            if len(hostset) != len(hosts): errors.append(f"{p}.allowed_hosts: duplicates")
        _url(s.get("canonical_url"), hostset, f"{p}.canonical_url", errors)
        media = s.get("media_types")
        if not isinstance(media, list) or not media or any(not isinstance(x, str) or not re.fullmatch(r"[a-z0-9.+-]+/[a-z0-9.+*-]+", x) for x in media):
            errors.append(f"{p}.media_types: invalid")
        elif len(media) != len(set(media)): errors.append(f"{p}.media_types: duplicates")
        d = s.get("discovery")
        if not isinstance(d, dict) or set(d) != {"method", "entrypoints"}:
            errors.append(f"{p}.discovery: expected method and entrypoints")
        else:
            if not isinstance(d.get("method"), str) or d.get("method") not in ENUMS["discovery"]: errors.append(f"{p}.discovery.method: invalid")
            eps = d.get("entrypoints")
            if not isinstance(eps, list) or not eps: errors.append(f"{p}.discovery.entrypoints: expected non-empty array")
            else:
                for j, u in enumerate(eps): _url(u, hostset, f"{p}.discovery.entrypoints[{j}]", errors)
        c = s.get("cadence")
        if not isinstance(c, dict) or not {"mode"} <= set(c) or set(c) - {"mode", "max_age_days"}:
            errors.append(f"{p}.cadence: invalid object")
        else:
            if not isinstance(c.get("mode"), str) or c.get("mode") not in ENUMS["cadence"]: errors.append(f"{p}.cadence.mode: invalid")
            age = c.get("max_age_days")
            # The schema makes max_age_days optional but never null: an explicit null fails like any non-integer.
            if "max_age_days" in c and (not isinstance(age, int) or isinstance(age, bool) or age < 1): errors.append(f"{p}.cadence.max_age_days: expected positive integer")
        t = s.get("terms")
        if not isinstance(t, dict) or not {"status", "redistribution", "reviewed_at"} <= set(t) or set(t) - {"status", "url", "redistribution", "reviewed_at"}:
            errors.append(f"{p}.terms: invalid object")
        else:
            if not isinstance(t.get("status"), str) or t.get("status") not in ENUMS["terms_status"]: errors.append(f"{p}.terms.status: invalid")
            if not isinstance(t.get("redistribution"), str) or t.get("redistribution") not in ENUMS["redistribution"]: errors.append(f"{p}.terms.redistribution: invalid")
            if t.get("reviewed_at") is not None: _iso(t["reviewed_at"], f"{p}.terms.reviewed_at", errors)
            if "url" in t: _url(t["url"], set(), f"{p}.terms.url", errors)
        fb = s.get("fallback_source_ids")
        if not isinstance(fb, list) or any(not isinstance(x, str) for x in fb) or len(fb) != len(set(fb)):
            errors.append(f"{p}.fallback_source_ids: expected unique string array")
        else:
            if any(not x.startswith("src.") for x in fb): errors.append(f"{p}.fallback_source_ids: expected src.* IDs")
            if s.get("source_id") in fb: errors.append(f"{p}.fallback_source_ids: a source cannot be its own fallback")
            fallback_refs.extend((i, x) for x in fb)
        cov = s.get("coverage")
        required = {"universe", "status", "last_verified_at", "limitations"}
        if not isinstance(cov, dict) or not required <= set(cov) or set(cov) - required:
            errors.append(f"{p}.coverage: invalid object")
        else:
            if not isinstance(cov.get("universe"), str) or not cov["universe"].strip(): errors.append(f"{p}.coverage.universe: empty")
            if not isinstance(cov.get("status"), str) or cov.get("status") not in ENUMS["coverage"]: errors.append(f"{p}.coverage.status: invalid")
            if cov.get("last_verified_at") is not None: _iso(cov["last_verified_at"], f"{p}.coverage.last_verified_at", errors)
            if not isinstance(cov.get("limitations"), list) or any(not isinstance(x, str) for x in cov["limitations"]): errors.append(f"{p}.coverage.limitations: expected string array")
    for i, ref in fallback_refs:
        if ref not in ids: errors.append(f"sources[{i}].fallback_source_ids: unknown source {ref!r}")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    try: payload = json.loads(args.catalog.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read JSON: {exc}", file=sys.stderr)
        return 2
    errors = validate_registry(payload)
    if errors:
        for item in errors: print(f"ERROR: {item}", file=sys.stderr)
        return 1
    print("OK: valid Source Registry v2.0.0")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
