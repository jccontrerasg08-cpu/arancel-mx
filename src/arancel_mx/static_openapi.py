"""OpenAPI 3.1 description of the static data API (``/data/v1``).

The static API is a tree of JSON files, not a server, but integrators still need one machine-readable
contract: which resources exist, how their paths are formed and what each file contains. This document
describes every file family that ``build_static_api`` writes. Record, note, section and provenance
schemas come from the same pydantic models that serialize the files, so the contract cannot drift
from the data; ``tests/test_static_openapi.py`` checks the rest against a real export.

The document is deterministic (no timestamps) and is published inside the release tree, listed in
``manifest.json`` with its SHA-256 like every other file.
"""

from __future__ import annotations

from typing import Any

from pydantic.json_schema import models_json_schema

from arancel_mx.api import API_VERSION
from arancel_mx.api.models import NationalNoteResponse, ProvenanceResponse, SectionResponse, TariffResponse

OPENAPI_FILE = "openapi.json"
PUBLIC_SERVERS = (
    ("https://arancel-mx.vercel.app/data/v1", "Public site (rewrites to the GitHub Pages origin)"),
    ("https://jccontrerasg08-cpu.github.io/arancel-mx/v1", "GitHub Pages origin"),
)
ANNEX_STATUSES = ("available", "unavailable", "carried_forward", "not_included")

_REF = "#/components/schemas/{model}"
_CHAPTER = {
    "name": "chapter",
    "in": "path",
    "required": True,
    "description": "Two-digit HS chapter (01-98). Only chapters present in the release have files.",
    "schema": {"type": "string", "pattern": "^[0-9]{2}$"},
}
_DIFF_PAIR = {
    "name": "pair",
    "in": "path",
    "required": True,
    "description": "`{from}--{to}` dataset versions, as listed in `diffs/index.json`.",
    "schema": {"type": "string", "pattern": r"^[0-9]{4}\.[0-9]{2}\.[0-9]{2}(\.r[0-9]{4})?--[0-9]{4}\.[0-9]{2}\.[0-9]{2}(\.r[0-9]{4})?$"},
}


def _ref(name: str) -> dict[str, str]:
    return {"$ref": _REF.format(model=name)}


def _array(name: str) -> dict[str, Any]:
    return {"type": "array", "items": _ref(name)}


def _model_schemas() -> dict[str, Any]:
    _, definitions = models_json_schema(
        [(model, "serialization") for model in (TariffResponse, NationalNoteResponse, SectionResponse, ProvenanceResponse)],
        ref_template=_REF,
    )
    return dict(definitions["$defs"])


def _hand_written_schemas(models: dict[str, Any]) -> dict[str, Any]:
    # Imported here: static_api imports this module, and the source fields must be the ones it exports.
    from arancel_mx.static_api import _SOURCE_FIELDS as source_fields

    provenance = models["ProvenanceResponse"]["properties"]
    source_document = {
        "type": "object",
        "description": "Official document a record or NOM requirement cites.",
        "properties": {field: provenance[field] for field in source_fields},
        "required": list(source_fields),
    }
    annex = {
        "type": "object",
        "description": "Whether the release carries the NOM annex, and from which document.",
        "properties": {
            "status": {
                "type": "string",
                "enum": list(ANNEX_STATUSES),
                "description": "`not_included` means the release metadata does not say; it is unknown, not a "
                "statement that no NOM applies.",
            },
            "carried_from": {"type": "string", "description": "Release the annex was carried forward from."},
        },
        "required": ["status"],
    }
    return {
        "Meta": {
            "type": "object",
            "description": "Identity and status of the published release.",
            "properties": {
                "api_version": {"type": "string"},
                "package_version": {"type": "string"},
                "dataset_tag": {"type": "string", "examples": ["data-2026.12.19.r0001"]},
                "dataset_version": {"type": "string"},
                "schema_version": {"type": "string"},
                "read_only": {"const": True},
                "release_verified": {
                    "type": "boolean",
                    "description": "Technical integrity only (manifest, SHA-256, structure). Not a legal certification.",
                },
                "structural_valid": {"type": "boolean"},
                "release_manifest_sha256": {
                    "type": ["string", "null"],
                    "pattern": "^[0-9a-f]{64}$",
                    "description": "SHA-256 of the release manifest the tree was built from, when available.",
                },
                "release_duckdb_sha256": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$",
                    "description": "SHA-256 of the DuckDB the tree was built from. Lets clients check parity with PyPI.",
                },
                "level_counts": {
                    "type": "object",
                    "properties": {"fraccion8": {"type": "integer"}, "nico10": {"type": "integer"}},
                    "required": ["fraccion8", "nico10"],
                },
                "nom_status": {"type": "string", "enum": list(ANNEX_STATUSES)},
                "legal_certification": {
                    "type": "object",
                    "description": "Always `not_certified` until legal certification controls exist.",
                    "properties": {"status": {"type": "string", "enum": ["not_certified"]}, "note": {"type": "string"}},
                    "required": ["status", "note"],
                },
                "static_format": {"type": "string"},
            },
            "required": [
                "api_version", "package_version", "dataset_tag", "dataset_version", "schema_version", "read_only",
                "release_verified", "structural_valid", "release_manifest_sha256", "release_duckdb_sha256",
                "level_counts", "nom_status", "legal_certification", "static_format",
            ],
        },
        "Manifest": {
            "type": "object",
            "description": "Size and SHA-256 of every other file of the release tree.",
            "properties": {
                "static_format": {"type": "string"},
                "dataset_tag": {"type": "string"},
                "dataset_version": {"type": "string"},
                "generated_at": {"type": "string", "format": "date-time"},
                "record_count": {"type": "integer"},
                "files": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "object",
                        "properties": {
                            "bytes": {"type": "integer"},
                            "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                        },
                        "required": ["bytes", "sha256"],
                    },
                },
            },
            "required": ["static_format", "dataset_tag", "dataset_version", "generated_at", "record_count", "files"],
        },
        "SearchIndex": {
            "type": "object",
            "description": "Code and normalized description of every current record, for client-side search.",
            "properties": {
                "scorer_version": {"type": "string"},
                "entries": {
                    "type": "array",
                    "items": {"type": "array", "prefixItems": [{"type": "string"}, {"type": "string"}], "minItems": 2, "maxItems": 2},
                },
            },
            "required": ["scorer_version", "entries"],
        },
        "Annex": annex,
        "NomIndex": {
            "type": "object",
            "properties": {
                "dataset_tag": {"type": "string"},
                "annex": _ref("Annex"),
                "entries": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"nom": {"type": "string"}, "fractions": {"type": "array", "items": {"type": "string"}}},
                        "required": ["nom", "fractions"],
                    },
                },
            },
            "required": ["dataset_tag", "annex", "entries"],
        },
        "SourceDocument": source_document,
        "ChapterProvenance": {
            "type": "object",
            "properties": {
                "sources": {"type": "object", "additionalProperties": _ref("SourceDocument")},
                "links": {
                    "type": "object",
                    "description": "Per code: `[source_document_id, role, is_primary]` triples.",
                    "additionalProperties": {
                        "type": "array",
                        "items": {
                            "type": "array",
                            "prefixItems": [{"type": "string"}, {"type": "string"}, {"type": "boolean"}],
                            "minItems": 3,
                            "maxItems": 3,
                        },
                    },
                },
            },
            "required": ["sources", "links"],
        },
        "ChapterRegulations": {
            "type": "object",
            "description": "NOM requirements of one chapter (empty lists for a release without them).",
            "properties": {
                "annex": _ref("Annex"),
                "sources": {"type": "object", "additionalProperties": _ref("SourceDocument")},
                "requirements": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "fraction8": {"type": "string"},
                            "numeral": {"type": "integer"},
                            "numeral_meaning": {"type": "string"},
                            "section": {"type": ["string", "null"]},
                            "nom": {"type": "string"},
                            "scope": {"type": ["string", "null"]},
                            "nico": {
                                "type": "array",
                                "description": "NICO lines the requirement is limited to (empty: the whole fraction).",
                                "items": {
                                    "type": "object",
                                    "properties": {"nico": {"type": "string"}, "description": {"type": "string"}},
                                    "required": ["nico", "description"],
                                },
                            },
                            "annex_page": {"type": "integer"},
                            "source_document_id": {"type": "string"},
                        },
                        "required": [
                            "fraction8", "numeral", "numeral_meaning", "section", "nom", "scope", "nico",
                            "annex_page", "source_document_id",
                        ],
                    },
                },
            },
            "required": ["annex", "sources", "requirements"],
        },
        **_diff_schemas(),
    }


def _diff_schemas() -> dict[str, Any]:
    """Schemas of the `diffs/` files, built from the constants that produce them."""

    from arancel_mx.consumer.release_diff import (
        _AUXILIARY_COLUMNS,
        _AUXILIARY_EVENTS,
        DIFF_POLICY_VERSION,
        EVENTS,
        LEVELS,
    )
    from arancel_mx.diff_pages import DIFF_INDEX_POLICY

    value = {"type": ["string", "null"]}
    statuses = ["verified_snapshots", "unverified_local_files"]

    def counts(events: tuple[str, ...]) -> dict[str, Any]:
        return {"type": "object", "properties": {event: {"type": "integer"} for event in events}, "required": list(events)}

    def auxiliary(table: str, name: str) -> dict[str, Any]:
        identity, _ = _AUXILIARY_COLUMNS[table]
        events = _AUXILIARY_EVENTS[table]
        change = {
            "type": "object",
            "properties": {
                **{column: {"type": "string"} for column in identity},
                "event": {"type": "string", "enum": list(events)},
                "old_value": value,
                "new_value": value,
            },
            "required": [*identity, "event", "old_value", "new_value"],
        }
        return {
            "description": f"{name}: compared, or the reason it could not be (an older release without the view).",
            "anyOf": [
                {
                    "type": "object",
                    "properties": {
                        "status": {"const": "compared"},
                        "rows_from": {"type": "integer"},
                        "rows_to": {"type": "integer"},
                        "by_event": counts(events),
                        "changes": {"type": "array", "items": change},
                    },
                    "required": ["status", "rows_from", "rows_to", "by_event", "changes"],
                },
                {
                    "type": "object",
                    "properties": {
                        "status": {"const": "not_compared"},
                        "reason": {"type": "string"},
                        "changes": {"type": "array", "maxItems": 0},
                    },
                    "required": ["status", "reason", "changes"],
                },
            ],
        }

    tables = {"nom": "NOM requirements of Annex 2.4.1", "national_notes": "National Notes"}
    side = {
        "type": "object",
        "properties": {
            "dataset_version": value,
            "release_verified": {"type": "boolean"},
            "github_digest_state": value,
        },
        "required": ["dataset_version", "release_verified", "github_digest_state"],
    }
    index_entry = {
        "type": "object",
        "properties": {
            "from": {"type": "string"},
            "to": {"type": "string"},
            "path": {"type": "string", "pattern": r"^diffs/.+--.+\.json$"},
            "comparison_status": {"type": "string", "enum": statuses},
            "changes": {"type": "integer"},
            "by_event": counts(EVENTS),
            "auxiliary": {
                "type": "object",
                "properties": {
                    table: {
                        "type": "object",
                        "properties": {
                            "status": {"type": "string", "enum": ["compared", "not_compared"]},
                            "changes": {"type": "integer"},
                        },
                        "required": ["status", "changes"],
                    }
                    for table in tables
                },
                "required": list(tables),
            },
        },
        "required": ["from", "to", "path", "comparison_status", "changes", "by_event", "auxiliary"],
    }
    return {
        "DiffIndex": {
            "type": "object",
            "description": f"Contract `{DIFF_INDEX_POLICY}`: the published comparison of this release with the previous "
            "one. Without a previous release, `diffs` is empty and `reason` says why.",
            "properties": {
                "policy_version": {"const": DIFF_INDEX_POLICY},
                "to": {"type": "string"},
                "latest": value,
                "diffs": {"type": "array", "items": index_entry},
                "reason": {"type": "string"},
                "note": {"type": "string"},
            },
            "required": ["policy_version", "to", "latest", "diffs"],
        },
        "DiffSide": side,
        "DiffChange": {
            "type": "object",
            "description": "One literal difference of one record. Not a legal event.",
            "properties": {
                "code": {"type": "string"},
                "level": {"type": "string", "enum": list(LEVELS)},
                "event": {"type": "string", "enum": list(EVENTS)},
                "old_value": value,
                "new_value": value,
            },
            "required": ["code", "level", "event", "old_value", "new_value"],
        },
        "DiffReport": {
            "type": "object",
            "description": f"Contract `{DIFF_POLICY_VERSION}`: record-level changes between two verified releases. "
            "Its SHA-256 is listed in `manifest.json`.",
            "properties": {
                "policy_version": {"const": DIFF_POLICY_VERSION},
                "from": _ref("DiffSide"),
                "to": _ref("DiffSide"),
                "comparison_status": {"type": "string", "enum": statuses},
                "levels": {"type": "array", "items": {"type": "string", "enum": list(LEVELS)}},
                "counts": {
                    "type": "object",
                    "properties": {
                        "rows_from": {"type": "integer"},
                        "rows_to": {"type": "integer"},
                        "changes": {"type": "integer"},
                        "by_event": counts(EVENTS),
                        "by_level": counts(LEVELS),
                    },
                    "required": ["rows_from", "rows_to", "changes", "by_event", "by_level"],
                },
                "note": {"type": "string"},
                "changes": {"type": "array", "items": _ref("DiffChange")},
                "auxiliary": {
                    "type": "object",
                    "properties": {table: auxiliary(table, name) for table, name in tables.items()},
                    "required": list(tables),
                },
            },
            "required": ["policy_version", "from", "to", "comparison_status", "levels", "counts", "note", "changes", "auxiliary"],
        },
    }


def _history_schema() -> dict[str, Any]:
    """Schema of `history/{chapter}.json` (written by `scripts/legal_history.py`): the documented instruments that
    mention each fraction up to the release date, separate from the current rates."""

    date = {"type": "string", "pattern": r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}
    common = {"id": {"type": "string"}, "dof_date": date, "source_url": {"type": "string"}}
    entry = {"anyOf": [
        {"type": "object", "description": "A Tarifa row of a modeled instrument.",
         "properties": {**common, "kind": {"const": "rate"}, "entry_into_force": date,
                        "validity_end": {"anyOf": [date, {"type": "null"}]},
                        "igi": {"type": "string"}, "ige": {"type": "string"}},
         "required": ["id", "kind", "dof_date", "source_url", "entry_into_force", "validity_end", "igi", "ige"]},
        {"type": "object", "description": "An instrument that mentions the fraction and that the registry does not "
         "model: the fraction gets no validity dates while it may govern.",
         "properties": {**common, "kind": {"const": "unmodeled"}},
         "required": ["id", "kind", "dof_date", "source_url"]},
        {"type": "object", "description": "A NICO created or suppressed by a DOF amendment.",
         "properties": {**common, "kind": {"type": "string", "enum": ["create", "suppress"]},
                        "nico": {"type": "string", "pattern": "^[0-9]{10}$"}, "entry_into_force": date},
         "required": ["id", "kind", "dof_date", "source_url", "nico", "entry_into_force"]},
    ]}
    return {
        "ChapterHistory": {
            "type": "object",
            "description": "Instruments documented for each fraction of one chapter up to the release date. A record "
            "of what was published, not a legal certification of what is in force.",
            "properties": {
                "tag": {"type": "string"},
                "registry": {"type": "string"},
                "rows": {"type": "object", "additionalProperties": {"type": "array", "items": entry}},
            },
            "required": ["tag", "registry", "rows"],
        },
    }


def _closed(schema: Any) -> Any:
    """Mark every object schema with declared properties as closed.

    The document ships inside the release tree it describes, so each file carries exactly the keys listed. JSON
    Schema treats an omitted `additionalProperties` as open; closing it lets consumers reject undocumented keys.
    """

    if isinstance(schema, dict):
        closed = {key: _closed(item) for key, item in schema.items()}
        if "properties" in closed and "additionalProperties" not in closed:
            closed["additionalProperties"] = False
        return closed
    if isinstance(schema, list):
        return [_closed(item) for item in schema]
    return schema


def _get(summary: str, schema: dict[str, Any], *, parameters: list[dict[str, Any]] | None = None, description: str = "") -> dict[str, Any]:
    operation: dict[str, Any] = {
        "summary": summary,
        "responses": {
            "200": {"description": "JSON file of the published release.", "content": {"application/json": {"schema": schema}}},
            "404": {"description": "The file does not exist in this release."},
        },
    }
    if description:
        operation["description"] = description
    if parameters:
        operation["parameters"] = parameters
    return {"get": operation}


def build_static_openapi() -> dict[str, Any]:
    """Return the OpenAPI document that describes every file family of the static API."""

    models = _model_schemas()
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "arancel-mx static data API",
            "version": API_VERSION,
            "summary": "Read-only JSON files of the published Mexican tariff (LIGIE/TIGIE) release.",
            "description": (
                "Every path is a static file of one release, regenerated by the release pipeline. "
                "Verify integrity with the SHA-256 values in `manifest.json`. `release_verified` is technical "
                "integrity, not a legal certification; the DOF is the authoritative publication."
            ),
            "license": {"name": "Apache-2.0", "identifier": "Apache-2.0"},
        },
        "servers": [{"url": url, "description": description} for url, description in PUBLIC_SERVERS],
        "paths": {
            "/meta.json": _get("Release identity and status", _ref("Meta")),
            "/manifest.json": _get("SHA-256 of every file", _ref("Manifest")),
            "/openapi.json": _get("This document", {"type": "object"}),
            "/chapters.json": _get("HS chapter records", _array("TariffResponse")),
            "/sections.json": _get("HS sections", _array("SectionResponse")),
            "/search-index.json": _get("Client-side search index", _ref("SearchIndex")),
            "/nom-index.json": _get("NOM to fractions index", _ref("NomIndex")),
            "/records/{chapter}.json": _get(
                "Current records of one chapter", _array("TariffResponse"), parameters=[_CHAPTER],
                description="Every heading, subheading, fraction and NICO of the chapter, ordered by code.",
            ),
            "/provenance/{chapter}.json": _get("Source documents of one chapter", _ref("ChapterProvenance"), parameters=[_CHAPTER]),
            "/national-notes/{chapter}.json": _get("National notes of one chapter", _array("NationalNoteResponse"), parameters=[_CHAPTER]),
            "/regulations/{chapter}.json": _get("NOM requirements of one chapter", _ref("ChapterRegulations"), parameters=[_CHAPTER]),
            "/history/{chapter}.json": _get(
                "Documented instruments of one chapter", _ref("ChapterHistory"), parameters=[_CHAPTER],
                description="Keyed by 8-digit fraction. Only chapters with documented instruments have a file.",
            ),
            "/diffs/index.json": _get("Published release comparison", _ref("DiffIndex")),
            "/diffs/{pair}.json": _get("Release comparison report", _ref("DiffReport"), parameters=[_DIFF_PAIR]),
        },
        "components": {"schemas": _closed({**models, **_hand_written_schemas(models), **_history_schema()})},
    }
