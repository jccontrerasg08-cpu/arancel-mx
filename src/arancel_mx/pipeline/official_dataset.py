"""End-to-end construction of the canonical dataset from official sources."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
import hashlib
from pathlib import Path
from typing import Any, Literal, cast

from arancel_mx.domain.normalization import canonical_json
from arancel_mx.parsers.documents import (
    parse_ligie_pdf_hierarchy,
    parse_national_notes_html,
)
from arancel_mx.parsers.nom_annex import (
    locate_annex_span,
    parse_annex,
    read_annex_pages,
    requirement_rows,
    validate_annex_structure,
)
from arancel_mx.parsers.profiles import resolve_workbook_profile
from arancel_mx.parsers.workbooks import (
    parse_ligie_workbook,
    parse_nico_workbook,
    probe_workbook,
)
from arancel_mx.pipeline.build import export_arancel_release, materialize_arancel
from arancel_mx.pipeline.dof_confirm import confirmed_registry, latest_table
from arancel_mx.pipeline.dof_amendments import amend_nico, amend_nom, amendment_role, load_amendments
from arancel_mx.pipeline.description_corrections import (
    apply_description_corrections,
    load_corrections,
)
from arancel_mx.pipeline.hierarchy import assemble_classifications
from arancel_mx.pipeline.rate_corrections import (
    apply_rate_corrections,
    date_corrected_rates,
    load_rate_corrections,
)
from arancel_mx.pipeline.nico_coverage import nico_coverage_report
from arancel_mx.pipeline.nom_carry import carry_forward
from arancel_mx.pipeline.official_sources import (
    OfficialInputSnapshot,
    capture_official_inputs,
    write_release_sources,
)
from arancel_mx.pipeline.rate_validity import Registry, assign_rate_validity, load_registry
from arancel_mx.release.metadata import (
    ReleaseProvenance,
    SourceIdentity,
    source_identity_changed,
    source_identity_from_manifest,
    source_identity_history,
)
from arancel_mx.release.package import (
    prepare_release_archive,
    verify_release,
    verify_sources,
)
from arancel_mx.sources.http import decode_fetched_text
from arancel_mx.storage.duckdb import connect, init_tariff_db


RELEASE_LEVELS = ("hs2", "hs4", "hs6", "fraccion8", "nico10")
_LEGACY_BASELINE_VERSION = "2026.08.10"
# The packages whose code turns captured sources into published rows.
_BUILDER_PACKAGES = ("domain", "parsers", "pipeline", "storage")


@dataclass(frozen=True)
class OfficialDatasetConfig:
    work_dir: Path
    output_dir: Path
    effective_as_of: date
    dataset_version: str
    generated_at: datetime
    schema_version: str = "2"
    ligie_version: str = "LIGIE-2022"
    timeout_s: float = 60.0
    git_commit_sha: str = "local"
    github_run_id: str = "local"
    github_run_attempt: str = "local"
    github_workflow_ref: str = "local"
    github_artifact_name: str = "local"

    def provenance(self) -> ReleaseProvenance:
        return ReleaseProvenance(
            git_commit_sha=self.git_commit_sha,
            github_run_id=self.github_run_id,
            github_run_attempt=self.github_run_attempt,
            github_workflow_ref=self.github_workflow_ref,
            github_artifact_name=self.github_artifact_name,
        )


@dataclass(frozen=True)
class OfficialBuildResult:
    status: Literal["no_change", "built"]
    dataset_version: str
    schema_version: str
    row_count: int
    validation_status: str
    source_count: int
    output_dir: str | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _build_timestamp(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")
    return value.astimezone(timezone.utc).replace(microsecond=0)


def _fraction_and_rate_rows(staging_rows, source_id: str, config: OfficialDatasetConfig):
    fractions: list[dict[str, object]] = []
    rates: list[dict[str, object]] = []
    for staging in staging_rows:
        normalized = staging.normalized
        fraction = {
            "level": "fraccion8",
            "code": normalized["code"],
            "description": normalized["description"],
            "ligie_version": config.ligie_version,
            "validity_basis": "observed_snapshot",
            "updated_at": config.effective_as_of,
            "published_at": None,
            "classification_effective_from": None,
            "classification_effective_to": None,
            "source_document_id": source_id,
        }
        rate = {
            "code": normalized["code"],
            "unit_code": normalized.get("unit_code"),
            "unit_name": normalized.get("unit_name"),
            "igi_text": normalized.get("igi_text"),
            "igi_kind": normalized.get("igi_kind"),
            "igi_value": normalized.get("igi_value"),
            "ige_text": normalized.get("ige_text"),
            "ige_kind": normalized.get("ige_kind"),
            "ige_value": normalized.get("ige_value"),
            "ligie_version": config.ligie_version,
            "updated_at": config.effective_as_of,
            "published_at": None,
            "rate_effective_from": None,
            "rate_effective_to": None,
            "source_document_id": source_id,
        }
        fractions.append(fraction)
        has_tariff_values = any(
            value not in (None, "")
            for value in (
                normalized.get("igi_text"),
                normalized.get("ige_text"),
                normalized.get("igi_value"),
                normalized.get("ige_value"),
            )
        )
        if has_tariff_values:
            rates.append(rate)
    return fractions, rates


def _nico_rows(staging_rows, source_id: str, config: OfficialDatasetConfig):
    return [
        {
            "level": "nico10",
            "code": staging.normalized["nico10"],
            "description": staging.normalized["description"],
            "ligie_version": config.ligie_version,
            "validity_basis": "observed_snapshot",
            "updated_at": config.effective_as_of,
            "published_at": None,
            "classification_effective_from": None,
            "classification_effective_to": None,
            "source_document_id": source_id,
        }
        for staging in staging_rows
    ]


def _level_counts(classifications: list[dict[str, object]]) -> dict[str, int]:
    counts = Counter(str(row["level"]) for row in classifications)
    return {level: int(counts.get(level, 0)) for level in RELEASE_LEVELS}


def _required_source(
    snapshot: OfficialInputSnapshot,
    dataset_key: str,
    document_role: str,
):
    matches = [
        source
        for source in snapshot.sources
        if source.dataset_key == dataset_key and source.document_role == document_role
    ]
    if len(matches) != 1:
        raise ValueError(
            "official snapshot must contain exactly one source "
            f"{dataset_key}/{document_role}; found {len(matches)}"
        )
    return matches[0]


def _read_nom_annex(
    snapshot: OfficialInputSnapshot,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """NOM rows from the captured annex, or no rows and why. Never raises: the annex is ancillary."""
    source = next(
        (
            item
            for item in snapshot.sources
            if (item.dataset_key, item.document_role) == ("nom_annex", "nom_annex_rules")
        ),
        None,
    )
    if source is None:
        reason = getattr(snapshot, "nom_annex_error", None) or "the annex was not captured"
        return [], {"status": "unavailable", "reason": reason}
    source_id = str(source.source_document["source_document_id"])
    try:
        span = locate_annex_span(source.capture.path)
        parsed = parse_annex(
            read_annex_pages(
                source.capture.path,
                span.first_page,
                span.last_page,
                start_y=span.start_y,
                end_y=span.end_y,
            ),
            first_page=span.first_page,
        )
        summary = validate_annex_structure(parsed)
    except Exception as exc:  # noqa: BLE001 - ancillary source: a corrupt PDF or odd layout must not stop the release
        return [], {
            "status": "unavailable",
            "reason": f"{type(exc).__name__}: {exc}"[:300],
            "source_document_id": source_id,
        }
    rows = requirement_rows(parsed, source_document_id=source_id)
    return rows, {
        "status": "available",
        "source_document_id": source_id,
        "rows": len(rows),
        "first_page": span.first_page,
        "last_page": span.last_page,
        **summary,
    }


def _notes_sha256(notes: Sequence[Mapping[str, object]]) -> str:
    """Hash what the release publishes from the national notes page, not the page itself."""
    content = [{key: value for key, value in row.items() if key != "source_document_id"} for row in notes]
    return hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()


def _builder_sha256() -> str:
    """Hash the build code, so a parser fix is published even when no source changed."""
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for package in _BUILDER_PACKAGES:
        for path in sorted((root / package).rglob("*.py")):
            digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
            digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def _notes_only_reformatted(
    current: Sequence[SourceIdentity],
    previous: Sequence[SourceIdentity],
    notes_sha256: str,
    previous_manifest: Mapping[str, object],
) -> bool:
    """Whether the notes page changed bytes but still yields the notes the previous release published.

    dof.gob.mx serves the same note with different whitespace and footer markup from one request to the
    next. Anything other than those bytes (another URL, another registry version) is still a change.
    """
    report = previous_manifest.get("change_detection")
    if not isinstance(report, Mapping) or report.get("national_notes_sha256") != notes_sha256:
        return False
    now, before = (
        [(item.source_url, item.registry_version) for item in items if item.dataset_key == "national_notes"]
        for items in (current, previous)
    )
    return bool(now) and now == before


def _without_annex(
    identities: Sequence[SourceIdentity], amendment_roles: set[str]
) -> tuple[SourceIdentity, ...]:
    return tuple(
        item for item in identities
        if item.dataset_key != "nom_annex" and item.document_role not in amendment_roles
    )


def _nom_counts(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    return {
        "rows": len(rows),
        "requirements": len(rows),
        "fractions": len({row["fraction8"] for row in rows}),
        "numerals": sorted({cast(int, row["numeral"]) for row in rows}),
        "sections": sorted({
            cast(str, row["section"]) for row in rows
            if row["numeral"] == 3 and row.get("section")
        }),
    }


def _release_metadata(
    config: OfficialDatasetConfig,
    snapshot: OfficialInputSnapshot,
    classifications: list[dict[str, object]],
    previous_manifest: Mapping[str, object] | None,
    rate_validity: Mapping[str, object],
    description_corrections: Mapping[str, object],
    rate_corrections: Mapping[str, object],
    nom_annex: Mapping[str, object] | None = None,
    change_detection: Mapping[str, object] | None = None,
) -> dict[str, object]:
    metadata: dict[str, object] = {
        "rate_validity": dict(rate_validity),
        "description_corrections": dict(description_corrections),
        "rate_corrections": dict(rate_corrections),
        "registry_version": snapshot.registry_version,
        "registry_sha256": snapshot.registry_sha256,
        **config.provenance().to_dict(),
        "level_counts": _level_counts(classifications),
        "reconciliation": asdict(snapshot.reconciliation),
        "nico_coverage": nico_coverage_report(
            classifications,
            [identity.to_dict() for identity in snapshot.identities],
        ),
        "source_identity": [
            identity.to_dict()
            for identity in sorted(
                snapshot.identities,
                key=lambda item: (
                    item.dataset_key,
                    item.document_role,
                    item.source_url,
                    item.sha256,
                    item.registry_version,
                ),
            )
        ],
        "source_history": source_identity_history(snapshot.identities, previous_manifest),
    }
    if nom_annex is not None:
        metadata["nom_annex"] = dict(nom_annex)
    if change_detection is not None:
        metadata["change_detection"] = dict(change_detection)
    return metadata


def _no_change_result(
    config: OfficialDatasetConfig,
    previous_manifest: Mapping[str, object],
    source_count: int,
) -> dict[str, object]:
    validation_status = str(previous_manifest.get("validation_status", ""))
    if validation_status != "passed":
        raise ValueError("previous manifest must describe a passed release")
    row_count = previous_manifest.get("row_count")
    if not isinstance(row_count, int) or isinstance(row_count, bool) or row_count <= 0:
        raise ValueError("previous manifest must contain a positive row_count")
    return OfficialBuildResult(
        status="no_change",
        dataset_version=config.dataset_version,
        schema_version=config.schema_version,
        row_count=row_count,
        validation_status=validation_status,
        source_count=source_count,
        output_dir=None,
    ).to_dict()


def _registry_sha(previous_manifest: Mapping[str, object], key: str) -> object:
    report = previous_manifest.get(key)
    return report.get("registry_sha256") if isinstance(report, Mapping) else None


def _rate_registry_changed(previous_manifest: Mapping[str, object], as_of: date) -> bool:
    """Rebuild when registry inputs change or a modeled validity boundary is crossed."""
    registry = load_registry()
    report = previous_manifest.get("rate_validity")
    previous_date = report.get("as_of") if isinstance(report, Mapping) else None
    try:
        previous_as_of = date.fromisoformat(previous_date) if isinstance(previous_date, str) else None
    except ValueError:
        previous_as_of = None
    if previous_as_of is None or previous_as_of > as_of:
        return True
    return (
        _registry_sha(previous_manifest, "rate_validity") != registry.sha256
        or (isinstance(report, Mapping) and report.get("evidence_link_version") != 1)
        or _registry_sha(previous_manifest, "description_corrections")
        != load_corrections()[0]
        or _registry_sha(previous_manifest, "rate_corrections")
        != load_rate_corrections()[0]
        or any(
            previous_as_of < item.entry_into_force <= as_of
            or (item.validity_end is not None and previous_as_of <= item.validity_end < as_of)
            for item in registry.instruments
        )
    )


def _link_captured_rate_evidence(
    rates: list[dict[str, object]], registry: Registry, snapshot: OfficialInputSnapshot
) -> int:
    documents = {
        (source.capture.sha256, source.source_document["published_at"]):
        source.source_document["source_document_id"]
        for source in snapshot.sources
        if source.dataset_key in {"dof_law_reform", "dof_tariff_decree"}
    }
    evidence_by_instrument = {
        item.id: documents[(item.sha256, item.dof_date)]
        for item in registry.instruments
        if (item.sha256, item.dof_date) in documents
    }
    linked = 0
    for rate in rates:
        source_id = evidence_by_instrument.get(str(rate.get("rate_instrument_id", "")))
        if source_id is not None:
            rate["rate_evidence_document_id"] = source_id
            linked += 1
    return linked


def _is_legacy_baseline(previous_manifest: Mapping[str, object]) -> bool:
    status = previous_manifest.get("baseline_status")
    if status != "legacy_baseline":
        return False
    if (
        previous_manifest.get("dataset_version") != _LEGACY_BASELINE_VERSION
        or previous_manifest.get("schema_version") != "1"
        or previous_manifest.get("validation_status") != "passed"
    ):
        raise ValueError("invalid legacy_baseline manifest marker")
    row_count = previous_manifest.get("row_count")
    if not isinstance(row_count, int) or isinstance(row_count, bool) or row_count <= 0:
        raise ValueError("invalid legacy_baseline manifest row_count")
    return True


def build_official_dataset(
    config: OfficialDatasetConfig,
    session: Any | None = None,
    previous_manifest: Mapping[str, object] | None = None,
    previous_nom: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build one verified release, or stop after a reconciled no-change check."""
    if config.timeout_s <= 0:
        raise ValueError("timeout_s must be positive")
    generated_at = _build_timestamp(config.generated_at)
    if config.work_dir.exists() and any(config.work_dir.iterdir()):
        raise FileExistsError(f"Work directory is not empty: {config.work_dir}")
    if config.output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {config.output_dir}")
    config.work_dir.mkdir(parents=True, exist_ok=True)

    # capture_official_inputs() includes the mandatory legal reconciliation gate.
    # Only a successfully reconciled current snapshot is eligible for no-change.
    snapshot = capture_official_inputs(config, session=session)
    rate_registry = load_registry()
    decree = latest_table(snapshot, rate_registry)
    legacy_baseline = previous_manifest is not None and _is_legacy_baseline(previous_manifest)
    nom_requirements, nom_annex_status = _read_nom_annex(snapshot)
    amendments_sha256, amendments = load_amendments()
    amendment_sources = {source.document_role: source for source in snapshot.sources}
    nom_amendments = [amendment for amendment in amendments if amendment["baseline_kind"] == "nom_annex"]
    if nom_annex_status["status"] == "available":
        for amendment in nom_amendments:
            captured = amendment_sources.get(amendment_role(amendment))
            if captured is not None:
                source_id = str(captured.source_document["source_document_id"])
                nom_requirements = amend_nom(nom_requirements, amendment, source_id, config.effective_as_of)
        nom_annex_status.update(_nom_counts(nom_requirements))
    notes_source = _required_source(snapshot, "national_notes", "national_notes")
    national_notes = parse_national_notes_html(
        decode_fetched_text(notes_source.fetched),
        str(notes_source.source_document["source_document_id"]),
    )
    change_detection = {
        "national_notes_sha256": _notes_sha256(national_notes),
        "builder_sha256": _builder_sha256(),
        "amendments_sha256": amendments_sha256,
    }
    if previous_manifest is not None and not legacy_baseline:
        previous_identity = source_identity_from_manifest(previous_manifest)
        current_identity = snapshot.identities
        if nom_annex_status["status"] != "available":
            # An annex that cannot be read must not by itself replace a release that has NOM data
            # with one that has none (decision 0004): compare everything but the annex, and keep the
            # previous release when nothing else moved. The canary reports the failure.
            roles = {amendment_role(amendment) for amendment in nom_amendments}
            current_identity = _without_annex(current_identity, roles)
            previous_identity = _without_annex(previous_identity, roles)
        if _notes_only_reformatted(
            current_identity, previous_identity, change_detection["national_notes_sha256"], previous_manifest
        ):
            current_identity, previous_identity = (
                tuple(item for item in items if item.dataset_key != "national_notes")
                for items in (current_identity, previous_identity)
            )
        previous_detection = previous_manifest.get("change_detection")
        build_inputs_changed = (
            isinstance(previous_detection, Mapping)
            and any(
                previous_detection.get(key) != change_detection[key]
                for key in ("builder_sha256", "amendments_sha256")
            )
        )
        previous_annex = previous_manifest.get("nom_annex")
        annex_recovered = (
            nom_annex_status["status"] == "available"
            and isinstance(previous_annex, Mapping)
            and previous_annex.get("status") in {"unavailable", "carried_forward"}
        )
        annex_counts_changed = (
            nom_annex_status["status"] == "available"
            and isinstance(previous_annex, Mapping)
            and previous_annex.get("status") == "available"
            and any(previous_annex.get(key) != nom_annex_status[key] for key in ("requirements", "fractions"))
        )
        if (
            not source_identity_changed(current_identity, previous_identity)
            and not _rate_registry_changed(previous_manifest, config.effective_as_of)
            and not (decree and str(previous_manifest.get("effective_as_of", ""))
                     < decree["start"].isoformat() <= config.effective_as_of.isoformat())
            and not (decree and decree["last"] and
                     str(previous_manifest.get("effective_as_of", "")) <= decree["last"].isoformat()
                     < config.effective_as_of.isoformat())
            and not annex_recovered
            and not annex_counts_changed
            and not build_inputs_changed
        ):
            return _no_change_result(
                config,
                previous_manifest,
                source_count=len(snapshot.identities),
            )

    # A marked schema-v1 baseline deliberately reaches the full build. The schema
    # and provenance upgrade itself is a meaningful release change even if tariff
    # rows would otherwise be logically identical.
    ligie_source = _required_source(snapshot, "ligie", "ligie_snapshot")
    nico_source = _required_source(snapshot, "nico", "nico_snapshot")
    diputados_source = _required_source(
        snapshot, "diputados_ligie", "consolidated_text"
    )

    ligie_profile = resolve_workbook_profile(
        probe_workbook(ligie_source.capture.path), "ligie_snapshot"
    )
    ligie_staging = parse_ligie_workbook(
        ligie_source.capture.path,
        {"source_document_id": ligie_source.source_document["source_document_id"]},
        ligie_profile.profile,
    )
    fraction_rows, rate_rows = _fraction_and_rate_rows(
        ligie_staging,
        str(ligie_source.source_document["source_document_id"]),
        config,
    )
    # Corrections run first, so validity is computed for the corrected rate.
    rate_corrections = apply_rate_corrections(rate_rows)
    if decree:
        rate_registry = confirmed_registry(rate_registry, decree, config.effective_as_of, fraction_rows, rate_rows)
    rate_validity = assign_rate_validity(rate_rows, config.effective_as_of, rate_registry)
    rate_validity["evidence_link_version"] = 1
    rate_validity["dated_with_captured_evidence"] = _link_captured_rate_evidence(
        rate_rows, rate_registry, snapshot
    )
    rate_corrections["dated"] = date_corrected_rates(rate_rows, rate_corrections)

    nico_profile = resolve_workbook_profile(
        probe_workbook(nico_source.capture.path), "nico_snapshot"
    )
    nico_staging = parse_nico_workbook(
        nico_source.capture.path,
        {"source_document_id": nico_source.source_document["source_document_id"]},
        nico_profile.profile,
    )
    nico_rows = _nico_rows(
        nico_staging,
        str(nico_source.source_document["source_document_id"]),
        config,
    )
    for amendment in amendments:
        if amendment["baseline_kind"] == "nico" and amendment_role(amendment) in amendment_sources:
            amendment_source_id = str(amendment_sources[amendment_role(amendment)].source_document["source_document_id"])
            nico_rows = amend_nico(nico_rows, amendment, amendment_source_id)

    hs_rows = parse_ligie_pdf_hierarchy(
        diputados_source.capture.path,
        str(diputados_source.source_document["source_document_id"]),
        config.ligie_version,
        published_at=None,
        effective_from=None,
    )
    for row in hs_rows:
        row["updated_at"] = config.effective_as_of
        row["published_at"] = None
        row["validity_basis"] = "observed_snapshot"
    classifications = assemble_classifications(hs_rows, fraction_rows, nico_rows)
    description_corrections = apply_description_corrections(classifications)

    source_documents = [item.source_document for item in snapshot.sources]
    if nom_annex_status["status"] != "available":
        # Decision 0004, option 2: keep the previous release's NOM, unchanged and still attributed to the
        # annex edition they were read from, rather than dropping them for a day the annex is unreadable.
        carried = carry_forward(
            previous_nom,
            None if legacy_baseline else previous_manifest,
            {str(row["code"]) for row in fraction_rows},
            str(nom_annex_status.get("reason", "")),
        )
        if carried is not None:
            nom_requirements, carried_documents, nom_annex_status = carried
            nom_annex_status.update(_nom_counts(nom_requirements))
            known_ids = {str(row["source_document_id"]) for row in source_documents}
            source_documents.extend(
                row for row in carried_documents if str(row["source_document_id"]) not in known_ids
            )
    source_documents = sorted(source_documents, key=lambda row: str(row["source_document_id"]))
    release = {
        "dataset_version": config.dataset_version,
        "schema_version": config.schema_version,
        "ligie_version": config.ligie_version,
        "effective_as_of": config.effective_as_of,
        "generated_at": generated_at,
        "release_metadata": _release_metadata(
            config,
            snapshot,
            classifications,
            None if legacy_baseline else previous_manifest,
            rate_validity,
            description_corrections,
            rate_corrections,
            nom_annex_status,
            change_detection,
        ),
    }
    candidate = config.work_dir / "candidate" / "arancel_mx.duckdb"
    init_tariff_db(candidate)
    with connect(candidate) as connection:
        build_summary = materialize_arancel(
            connection,
            source_documents,
            classifications,
            rate_rows,
            release,
            national_notes=national_notes,
            nom_requirements=nom_requirements,
        )
        level_counts = dict(
            connection.execute(
                "SELECT level, COUNT(*) FROM arancel_mx GROUP BY level"
            ).fetchall()
        )
        duty_counts = connection.execute(
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE level = 'fraccion8'
                      AND igi_text IS NOT NULL
                      AND TRIM(igi_text) <> ''
                ),
                COUNT(*) FILTER (
                    WHERE level = 'fraccion8'
                      AND ige_text IS NOT NULL
                      AND TRIM(ige_text) <> ''
                )
            FROM arancel_mx
            """
        ).fetchone()
        if duty_counts is None:
            raise ValueError("canonical duty-count query returned no row")
        igi_count, ige_count = duty_counts
    row_count = build_summary.get("row_count")
    if not isinstance(row_count, int) or isinstance(row_count, bool) or row_count <= 0:
        raise ValueError("canonical dataset contains no rows")
    if int(level_counts.get("fraccion8", 0)) <= 0:
        raise ValueError("canonical dataset contains no tariff fractions")
    if int(level_counts.get("nico10", 0)) <= 0:
        raise ValueError("canonical dataset contains no NICO rows")
    if int(igi_count) <= 0 or int(ige_count) <= 0:
        raise ValueError("canonical tariff fractions contain no IGI/IGE tariff values")

    export_arancel_release(candidate, config.output_dir)
    source_dir = write_release_sources(config, snapshot.sources)
    source_rows = verify_sources(source_dir)
    prepare_release_archive(
        config.output_dir,
        source_dir,
        config.work_dir / "latest",
    )
    verified = verify_release(config.output_dir)

    return OfficialBuildResult(
        status="built",
        dataset_version=str(verified["dataset_version"]),
        schema_version=str(verified["schema_version"]),
        row_count=int(verified["row_count"]),
        validation_status=str(verified["validation_status"]),
        source_count=len(source_rows),
        output_dir=str(config.output_dir),
    ).to_dict()
