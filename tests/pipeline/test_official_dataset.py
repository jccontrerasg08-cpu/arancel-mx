from dataclasses import replace
from datetime import date, datetime, timezone
from functools import lru_cache
import hashlib
from io import BytesIO
import json
from pathlib import Path

import duckdb
from openpyxl import Workbook
import pytest

from arancel_mx.pipeline import official_dataset, official_sources
from arancel_mx.pipeline.official_dataset import (
    OfficialDatasetConfig,
    build_official_dataset,
)
from arancel_mx.pipeline.rate_validity import load_registry
from arancel_mx.static_api import StaticApi, build_static_api
from arancel_mx.sources.legal_evidence import RequiredDofEvidence
from tests.pipeline.annex_fixture import ANNEX_URL, annex_pdf_bytes


DIPUTADOS_LEDGER = (
    Path(__file__).parents[1] / "fixtures" / "diputados" / "ligie_2022.html"
).read_text(encoding="utf-8")
DIPUTADOS_URL = "https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022.htm"
DIPUTADOS_PDF = "https://www.diputados.gob.mx/LeyesBiblio/pdf/LIGIE_2022.pdf"
LAW_REFORM_URL = "https://www.diputados.gob.mx/LeyesBiblio/ref/reforma02.pdf"
TARIFF_DECREE_URL = "https://www.diputados.gob.mx/LeyesBiblio/ref/tarifa15.pdf"
LIGIE_INDEX = "https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html"
NICO_INDEX = "https://www.snice.gob.mx/cs/avi/snice/ligie.nico2022.html"
SNICE_DOCS_INDEX = "https://www.snice.gob.mx/~oracle/SNICE_DOCS/"
LIGIE_URL = "https://www.snice.gob.mx/files/FRACCIONESARANCELARIAS_20260810.XLSX"
NICO_URL = "https://www.snice.gob.mx/files/NICO-AGOSTO26-LIGIE_20260810-20260810.XLSX"
NOTES_URL = "https://dof.gob.mx/nota_detalle.php?codigo=5673161&fecha=02/12/2022"
NOTES_HTML = (
    Path(__file__).parents[1] / "fixtures" / "dof" / "national-notes-2022.html"
).read_text(encoding="utf-8")
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def workbook_bytes(rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Datos"
    for row in rows:
        sheet.append(row)
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def ligie_workbook_bytes(*, include_rates=True):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "FA"
    for _ in range(6):
        sheet.append([None])
    if include_rates:
        sheet.append(
            [
                None,
                None,
                "Fracción Arancelaria",
                "Descripción",
                "Unidad de Medida",
                "Arancel %",
                None,
            ]
        )
        sheet.append([None, None, None, None, None, "IMP.", "EXP."])
        sheet.append(
            [
                None,
                None,
                "0101.21.01",
                "Reproductores de raza pura.",
                "Cbza",
                "10",
                "Ex.",
            ]
        )
    else:
        sheet.append(
            [None, None, "Fracción Arancelaria", "Descripción", "Unidad de Medida"]
        )
        sheet.append(
            [None, None, "0101.21.01", "Reproductores de raza pura.", "Cbza"]
        )
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


PDF_HIERARCHY = (
    Path(__file__).parents[1] / "fixtures" / "pdf" / "ligie_hierarchy.pdf"
)


@lru_cache(maxsize=1)
def fixture_bytes():
    ligie_bytes = ligie_workbook_bytes()
    nico_bytes = workbook_bytes(
        [
            ["Fracción Arancelaria", "NICO", "Descripción NICO"],
            ["01012101", "00", "Reproductores de raza pura."],
        ]
    )
    return ligie_bytes, nico_bytes, PDF_HIERARCHY.read_bytes()


class Response:
    def __init__(self, url, content, content_type, text=None):
        self.url = url
        self.content = content
        self.headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
        }
        self._text = text

    @property
    def text(self):
        if self._text is not None:
            return self._text
        return self.content.decode("utf-8", errors="replace")

    def iter_content(self, chunk_size=1024 * 1024):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start : start + chunk_size]

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.requested = []

    def get(self, url, timeout=None, stream=False, allow_redirects=True):
        self.requested.append(url)
        if url not in self.responses:
            raise AssertionError(f"unexpected network URL: {url}")
        return self.responses[url]


def fake_session():
    ligie_html = f'<a href="{LIGIE_URL}">Fracciones 20260810</a>'
    nico_html = f'<a href="{NICO_URL}">NICO 20260810</a>'
    annex_html = f'<a href="{ANNEX_URL}">Acuerdo reglas 20260520</a>'
    corpus_html = ligie_html + nico_html + annex_html
    ligie_bytes, nico_bytes, pdf_bytes = fixture_bytes()
    responses = {
        DIPUTADOS_URL: Response(
            DIPUTADOS_URL,
            DIPUTADOS_LEDGER.encode("utf-8"),
            "text/html; charset=utf-8",
            DIPUTADOS_LEDGER,
        ),
        DIPUTADOS_PDF: Response(DIPUTADOS_PDF, pdf_bytes, "application/pdf"),
        LAW_REFORM_URL: Response(
            LAW_REFORM_URL, b"%PDF-1.7\nlaw-reform", "application/pdf"
        ),
        TARIFF_DECREE_URL: Response(
            TARIFF_DECREE_URL, b"%PDF-1.7\ntariff-decree", "application/pdf"
        ),
        LIGIE_INDEX: Response(
            LIGIE_INDEX, ligie_html.encode("utf-8"), "text/html", ligie_html
        ),
        NICO_INDEX: Response(
            NICO_INDEX, nico_html.encode("utf-8"), "text/html", nico_html
        ),
        SNICE_DOCS_INDEX: Response(
            SNICE_DOCS_INDEX,
            corpus_html.encode("utf-8"),
            "text/html",
            corpus_html,
        ),
        LIGIE_URL: Response(LIGIE_URL, ligie_bytes, XLSX_TYPE),
        NICO_URL: Response(NICO_URL, nico_bytes, XLSX_TYPE),
        ANNEX_URL: Response(ANNEX_URL, annex_pdf_bytes(), "application/pdf"),
        NOTES_URL: Response(
            NOTES_URL, NOTES_HTML.encode("utf-8"), "text/html; charset=utf-8", NOTES_HTML
        ),
    }
    return FakeSession(responses)


def config(tmp_path, name):
    return OfficialDatasetConfig(
        work_dir=tmp_path / f"{name}-work",
        output_dir=tmp_path / f"{name}-release",
        effective_as_of=date(2026, 8, 10),
        dataset_version="2026.08.10",
        generated_at=datetime(2026, 8, 10, 8, 0, tzinfo=timezone.utc),
    )


def checksum_map(release_dir):
    result = {}
    for line in (release_dir / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", maxsplit=1)
        result[name] = digest
    return result


def test_offline_build_produces_verified_release(tmp_path):
    build_config = config(tmp_path, "first")
    session = fake_session()

    summary = build_official_dataset(build_config, session=session)

    assert summary["validation_status"] == "passed"
    assert summary["row_count"] == 5
    assert summary["source_count"] == 8
    assert sorted(path.name for path in build_config.output_dir.iterdir()) == [
        "SHA256SUMS",
        "arancel_mx.csv",
        "arancel_mx.duckdb",
        "arancel_mx.json",
        "manifest.json",
        "official-sources.tar.gz",
    ]
    assert set(session.requested) == {
        DIPUTADOS_URL,
        DIPUTADOS_PDF,
        LAW_REFORM_URL,
        TARIFF_DECREE_URL,
        LIGIE_INDEX,
        NICO_INDEX,
        SNICE_DOCS_INDEX,
        LIGIE_URL,
        NICO_URL,
        ANNEX_URL,
        NOTES_URL,
    }

    with duckdb.connect(
        str(build_config.output_dir / "arancel_mx.duckdb"), read_only=True
    ) as connection:
        levels = dict(
            connection.execute(
                "SELECT level, COUNT(*) FROM arancel_mx GROUP BY level ORDER BY level"
            ).fetchall()
        )
        fraction_rate = connection.execute(
            """
            SELECT unit_name, igi_text, igi_kind, CAST(igi_value AS VARCHAR),
                   ige_text, ige_kind, CAST(ige_value AS VARCHAR)
            FROM arancel_mx
            WHERE level = 'fraccion8' AND code = '01012101'
            """
        ).fetchone()
        notes_count = connection.execute(
            "SELECT COUNT(*) FROM arancel_mx_national_notes"
        ).fetchone()[0]
        assert notes_count == 20
        chapter_notes = connection.execute(
            "SELECT chapter, note_number, text FROM arancel_mx_national_notes "
            "ORDER BY chapter, note_number"
        ).fetchall()
        assert chapter_notes[0][0] == "01"
        assert chapter_notes[0][1] == "1"
    assert levels == {"fraccion8": 1, "hs2": 1, "hs4": 1, "hs6": 1, "nico10": 1}
    assert fraction_rate == (
        "Cbza",
        "10",
        "ad_valorem",
        "10.000000",
        "Ex.",
        "exento",
        "0.000000",
    )

    manifest = json.loads(
        (build_config.output_dir / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["validation_status"] == "passed"
    assert len(manifest["source_documents"]) == 8
    assert {
        (
            identity["dataset_key"],
            identity["document_role"],
        )
        for identity in manifest["source_identity"]
    } == {
        ("ligie", "ligie_snapshot"),
        ("nico", "nico_snapshot"),
        ("diputados_ligie", "legal_ledger"),
        ("diputados_ligie", "consolidated_text"),
        ("dof_law_reform", "law_reform"),
        ("dof_tariff_decree", "tariff_decree"),
        ("national_notes", "national_notes"),
        ("nom_annex", "nom_annex_rules"),
    }
    coverage = manifest["nico_coverage"]
    assert coverage["counts"] == {
        "fraccion8": 1,
        "with_nico_descendant": 1,
        "missing_nico_descendant": 0,
        "known_upstream_lag": 0,
        "unclassified_missing": 0,
    }
    assert {item["dataset_key"] for item in coverage["source_identity"]} == {
        "ligie",
        "nico",
    }
    for source in manifest["source_documents"]:
        assert source["source_url"].startswith("https://")
        assert len(source["sha256"]) == 64
        assert "local_path" not in source
    national_notes_source = next(
        source
        for source in manifest["source_documents"]
        if source["title"] == "Notas nacionales LIGIE (DOF)"
    )
    assert national_notes_source["source_url"] == NOTES_URL
    assert national_notes_source["publication_venue"] == "Diario Oficial de la Federación"


def test_build_rejects_fraction_dataset_without_tariff_values(tmp_path):
    build_config = config(tmp_path, "missing-rates")
    session = fake_session()
    session.responses[LIGIE_URL] = Response(
        LIGIE_URL,
        ligie_workbook_bytes(include_rates=False),
        XLSX_TYPE,
    )

    with pytest.raises(ValueError, match="no matching tariff rate"):
        build_official_dataset(build_config, session=session)


def test_build_accepts_declared_legacy_charset_for_diputados_ledger(tmp_path):
    build_config = config(tmp_path, "legacy-ledger")
    session = fake_session()
    legacy_ledger = "<!-- Reforma – vigente -->\n" + DIPUTADOS_LEDGER
    session.responses[DIPUTADOS_URL] = Response(
        DIPUTADOS_URL,
        legacy_ledger.encode("cp1252"),
        "text/html; charset=windows-1252",
    )

    summary = build_official_dataset(build_config, session=session)

    assert summary["validation_status"] == "passed"
    assert summary["row_count"] == 5


def test_build_blocks_mismatched_legal_evidence_before_output(tmp_path, monkeypatch):
    build_config = config(tmp_path, "legal-mismatch")
    monkeypatch.setattr(
        official_sources,
        "required_dof_evidence",
        lambda _ledger: (
            RequiredDofEvidence(
                role="law_reform",
                published_at=date(2025, 12, 28),
                url=LAW_REFORM_URL,
                media_type="application/pdf",
            ),
            RequiredDofEvidence(
                role="tariff_decree",
                published_at=date(2026, 4, 23),
                url=TARIFF_DECREE_URL,
                media_type="application/pdf",
            ),
        ),
    )

    with pytest.raises(
        ValueError,
        match=r"legal reconciliation failed: .*missing_dof_evidence:law_reform",
    ):
        build_official_dataset(build_config, session=fake_session())

    assert not build_config.output_dir.exists()
    assert not (build_config.work_dir / "candidate" / "arancel_mx.duckdb").exists()


def test_identical_inputs_produce_logically_deterministic_release(
    tmp_path, monkeypatch
):
    fixed_retrieved_at = datetime(2026, 8, 10, 7, 59, 31, tzinfo=timezone.utc)
    real_fetch = official_sources.fetch_official_document

    def fetch_with_fixed_timestamp(*args, **kwargs):
        return replace(real_fetch(*args, **kwargs), retrieved_at=fixed_retrieved_at)

    monkeypatch.setattr(
        official_sources,
        "fetch_official_document",
        fetch_with_fixed_timestamp,
    )
    first = config(tmp_path, "first")
    second = config(tmp_path, "second")

    build_official_dataset(first, session=fake_session())
    build_official_dataset(second, session=fake_session())

    deterministic_assets = (
        "arancel_mx.csv",
        "arancel_mx.json",
        "official-sources.tar.gz",
    )
    for name in deterministic_assets:
        assert (first.output_dir / name).read_bytes() == (second.output_dir / name).read_bytes()

    first_checksums = checksum_map(first.output_dir)
    second_checksums = checksum_map(second.output_dir)
    for name in deterministic_assets:
        assert first_checksums[name] == second_checksums[name]

    first_manifest = json.loads(
        (first.output_dir / "manifest.json").read_text(encoding="utf-8")
    )
    second_manifest = json.loads(
        (second.output_dir / "manifest.json").read_text(encoding="utf-8")
    )
    first_db_hash = first_manifest["artifact_sha256"].pop("arancel_mx.duckdb")
    second_db_hash = second_manifest["artifact_sha256"].pop("arancel_mx.duckdb")
    # The lineage block repeats each output's hash, so the DuckDB entry differs in exactly the same way.
    for manifest, db_hash in ((first_manifest, first_db_hash), (second_manifest, second_db_hash)):
        outputs = manifest["lineage"]["outputs"]
        assert {"name": "arancel_mx.duckdb", "sha256": db_hash} in outputs
        outputs.remove({"name": "arancel_mx.duckdb", "sha256": db_hash})
    assert first_manifest == second_manifest
    assert first_db_hash == first_checksums["arancel_mx.duckdb"]
    assert second_db_hash == second_checksums["arancel_mx.duckdb"]
    assert first_db_hash == hashlib.sha256(
        (first.output_dir / "arancel_mx.duckdb").read_bytes()
    ).hexdigest()
    assert second_db_hash == hashlib.sha256(
        (second.output_dir / "arancel_mx.duckdb").read_bytes()
    ).hexdigest()

    queries = {
        "ids": "SELECT record_id FROM arancel_mx ORDER BY level, code",
        "hashes": "SELECT record_hash FROM arancel_mx ORDER BY level, code",
        "rows": "SELECT level, code, description, igi_text, ige_text FROM arancel_mx ORDER BY level, code",
    }
    with duckdb.connect(str(first.output_dir / "arancel_mx.duckdb"), read_only=True) as left:
        with duckdb.connect(str(second.output_dir / "arancel_mx.duckdb"), read_only=True) as right:
            for query in queries.values():
                assert left.execute(query).fetchall() == right.execute(query).fetchall()


def test_schema_v2_manifest_replay_returns_no_change_without_candidate(tmp_path):
    first = config(tmp_path, "first-published")
    first_summary = build_official_dataset(first, session=fake_session())
    previous_manifest = json.loads(
        (first.output_dir / "manifest.json").read_text(encoding="utf-8")
    )
    second = config(tmp_path, "second-evaluation")

    result = build_official_dataset(
        second,
        session=fake_session(),
        previous_manifest=previous_manifest,
    )

    assert first_summary["status"] == "built"
    assert previous_manifest["schema_version"] == "2"
    assert result == {
        "status": "no_change",
        "dataset_version": "2026.08.10",
        "schema_version": "2",
        "row_count": 5,
        "validation_status": "passed",
        "source_count": 8,
        "output_dir": None,
    }
    assert not second.output_dir.exists()
    assert not (second.work_dir / "candidate" / "arancel_mx.duckdb").exists()


def _published(tmp_path, name="published"):
    first = config(tmp_path, name)
    build_official_dataset(first, session=fake_session())
    return json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))


def _session_with_notes(replace_from, replace_to):
    session = fake_session()
    page = session.responses[NOTES_URL].content
    changed = page.replace(replace_from, replace_to)
    assert changed != page
    session.responses[NOTES_URL] = Response(NOTES_URL, changed, "text/html")
    return session


def test_a_notes_page_that_only_changes_markup_does_not_create_a_release(tmp_path):
    """dof.gob.mx varies whitespace and footer markup per request: 45 releases in a row had only that change."""
    manifest = _published(tmp_path)
    session = _session_with_notes(b"</body>", b"<!--  served by another node -->\n  </body>")

    result = build_official_dataset(config(tmp_path, "again"), session=session, previous_manifest=manifest)

    assert result["status"] == "no_change"


def test_a_notes_page_with_different_notes_creates_a_release(tmp_path):
    manifest = _published(tmp_path)
    manifest["change_detection"]["national_notes_sha256"] = "0" * 64
    session = _session_with_notes(b"</body>", b"<!-- edited --></body>")

    result = build_official_dataset(config(tmp_path, "edited"), session=session, previous_manifest=manifest)

    assert result["status"] == "built"


def test_a_release_without_the_notes_hash_is_rebuilt_once(tmp_path):
    manifest = _published(tmp_path)
    del manifest["change_detection"]
    session = _session_with_notes(b"</body>", b"<!-- first run after the upgrade --></body>")
    upgraded = config(tmp_path, "upgraded")

    result = build_official_dataset(upgraded, session=session, previous_manifest=manifest)

    assert result["status"] == "built"
    recorded = json.loads((upgraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert set(recorded["change_detection"]) == {
        "national_notes_sha256", "builder_sha256", "amendments_sha256",
    }


def test_new_build_code_creates_a_release_even_if_no_source_changed(tmp_path, monkeypatch):
    manifest = _published(tmp_path)
    monkeypatch.setattr(official_dataset, "_builder_sha256", lambda: "f" * 64)

    result = build_official_dataset(config(tmp_path, "parser-fix"), session=fake_session(), previous_manifest=manifest)

    assert result["status"] == "built"


def test_a_corrected_dof_amendment_creates_a_release_even_if_no_source_changed(tmp_path, monkeypatch):
    """Correcting the rows of an already registered note changes no captured source."""
    manifest = _published(tmp_path)
    _, amendments = official_dataset.load_amendments()
    monkeypatch.setattr(official_dataset, "load_amendments", lambda: ("f" * 64, amendments))

    result = build_official_dataset(config(tmp_path, "corrected"), session=fake_session(), previous_manifest=manifest)

    assert result["status"] == "built"


def test_checksums_use_unix_line_endings_so_sha256sum_can_read_them(tmp_path):
    built = config(tmp_path, "checksums")
    build_official_dataset(built, session=fake_session())

    content = (built.output_dir / "SHA256SUMS").read_bytes()
    assert b"\r" not in content and content.endswith(b"\n") and content.count(b"\n") == 5


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (date(2026, 10, 13), date(2026, 10, 14), "built"),
        (date(2031, 10, 13), date(2031, 10, 14), "no_change"),
        (date(2031, 10, 14), date(2031, 10, 15), "built"),
    ],
)
def test_unchanged_sources_rebuild_at_instrument_boundaries(tmp_path, before, after, expected):
    first = replace(config(tmp_path, "before"), effective_as_of=before)
    build_official_dataset(first, session=fake_session())
    manifest = json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))
    second = replace(config(tmp_path, "after"), effective_as_of=after)

    result = build_official_dataset(second, session=fake_session(), previous_manifest=manifest)

    assert result["status"] == expected
    if expected == "built":
        published = json.loads((second.output_dir / "manifest.json").read_text(encoding="utf-8"))
        assert published["rate_validity"]["as_of"] == after.isoformat()


@pytest.mark.parametrize("mismatch", [None, "bytes", "date"])
def test_static_rate_provenance_requires_the_captured_instrument(tmp_path, monkeypatch, mismatch):
    registry = load_registry()
    original, igi, ige = next(entry for entry in registry.rows["01012101"] if entry[0].id == "orig")
    digest = hashlib.sha256(b"%PDF-1.7\ntariff-decree").hexdigest()
    instrument = replace(
        original,
        id="fixture-decree",
        kind="tariff_decree",
        dof_date=date(2026, 4, 22) if mismatch == "date" else date(2026, 4, 23),
        entry_into_force=date(2026, 4, 24),
        source_url=TARIFF_DECREE_URL,
        sha256="a" * 64 if mismatch == "bytes" else digest,
    )
    fixture_registry = replace(registry, instruments=(instrument,), rows={"01012101": ((instrument, igi, ige),)})
    monkeypatch.setattr("arancel_mx.pipeline.official_dataset.load_registry", lambda: fixture_registry)
    cfg = config(tmp_path, "rate-evidence")
    build_official_dataset(cfg, session=fake_session())
    out = tmp_path / "static"
    build_static_api(cfg.output_dir / "arancel_mx.duckdb", out, dataset_tag="data-2026.08.10", release_verified=True)

    sources = StaticApi(out).provenance("01012101")
    assert any(source.role == "rate" and source.is_primary for source in sources)
    evidence = [source for source in sources if source.role == "modification"]
    if mismatch is None:
        source, = evidence
        assert (source.source_url, source.sha256, source.is_primary) == (TARIFF_DECREE_URL, digest, False)
    else:
        assert evidence == []


def relax_annex_floors(monkeypatch):
    """The one-row fixture annex is far below the floors that guard the real annex."""
    from arancel_mx.parsers import nom_annex

    monkeypatch.setattr(nom_annex, "_MIN_RECORDS", 1)
    monkeypatch.setattr(nom_annex, "_MIN_FRACTIONS", 1)
    monkeypatch.setattr(nom_annex, "_MIN_SECTIONS", 0)
    monkeypatch.setattr(nom_annex, "_REQUIRED_NUMERALS", (1,))


def test_offline_build_stores_nom_requirements_from_the_annex(tmp_path, monkeypatch):
    relax_annex_floors(monkeypatch)
    build_config = config(tmp_path, "annex")

    build_official_dataset(build_config, session=fake_session())

    with duckdb.connect(
        str(build_config.output_dir / "arancel_mx.duckdb"), read_only=True
    ) as connection:
        rows = connection.execute(
            "SELECT fraction8, numeral, numeral_meaning, nom, annex_page"
            " FROM arancel_mx_nom_requirements"
        ).fetchall()

    assert rows == [("01012101", 1, "import_noms", "NOM-EM-004-SAG/ZOO-2020", 2)]


def session_without_annex():
    session = fake_session()
    html = session.responses[SNICE_DOCS_INDEX].text.replace(f'<a href="{ANNEX_URL}">Acuerdo reglas 20260520</a>', "")
    session.responses[SNICE_DOCS_INDEX] = Response(SNICE_DOCS_INDEX, html.encode("utf-8"), "text/html", html)
    return session


def test_an_unreadable_annex_does_not_stop_the_release_and_is_recorded(tmp_path):
    degraded = config(tmp_path, "degraded")

    summary = build_official_dataset(degraded, session=fake_session())

    manifest = json.loads((degraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert summary["status"] == "built"
    assert manifest["nom_annex"]["status"] == "unavailable"
    assert "numeral" in manifest["nom_annex"]["reason"]
    with duckdb.connect(str(degraded.output_dir / "arancel_mx.duckdb"), read_only=True) as connection:
        assert connection.execute("SELECT COUNT(*) FROM arancel_mx_nom_requirements").fetchone()[0] == 0


def test_a_missing_annex_is_recorded_with_the_reason_and_the_release_still_builds(tmp_path):
    degraded = config(tmp_path, "missing")

    summary = build_official_dataset(degraded, session=session_without_annex())

    manifest = json.loads((degraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert summary["status"] == "built"
    assert summary["source_count"] == 7
    assert manifest["nom_annex"]["status"] == "unavailable"
    assert "nom_annex" in manifest["nom_annex"]["reason"]


def test_a_readable_annex_is_recorded_as_available_with_its_counts(tmp_path, monkeypatch):
    relax_annex_floors(monkeypatch)
    ok = config(tmp_path, "available")

    build_official_dataset(ok, session=fake_session())

    manifest = json.loads((ok.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["nom_annex"]["status"] == "available"
    assert manifest["nom_annex"]["records"] == 1
    assert manifest["nom_annex"]["fractions"] == 1


def test_reviewed_nom_amendments_refresh_counts_and_survive_annex_outages(tmp_path, monkeypatch):
    note_url = "https://sidof.segob.gob.mx/notas/docFuente/5788992"
    note = b"<html><body>Reviewed NOM amendment</body></html>"
    with_annex = fake_session()
    with_annex.responses[note_url] = Response(note_url, note, "text/html")
    amendment = {
        "note": 5788992,
        "baseline_kind": "nom_annex",
        "baseline_sha256": hashlib.sha256(with_annex.responses[ANNEX_URL].content).hexdigest(),
        "effective_from": "2026-05-30",
        "published_at": "2026-05-29",
        "url": note_url,
        "sha256": hashlib.sha256(note).hexdigest(),
        "title": "Reviewed NOM amendment",
        "requirements": [{
            "fraction8": "01012101", "numeral": 1, "section": None,
            "nom": "NOM-999-SCFI-2026", "scope": None, "annex_page": 1,
            "carry_nicos": False, "nico": [],
        }],
    }
    monkeypatch.setattr(official_sources, "load_amendments", lambda: ("a" * 64, [amendment]))
    monkeypatch.setattr(official_dataset, "load_amendments", lambda: ("a" * 64, [amendment]))
    with monkeypatch.context() as relaxed:
        relax_annex_floors(relaxed)
        first = config(tmp_path, "with-review")
        build_official_dataset(first, session=with_annex)
    manifest = json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["nom_annex"]["rows"] == manifest["nom_annex"]["requirements"] == 2
    assert any(identity["document_role"] == "amendment_5788992" for identity in manifest["source_identity"])

    missing = config(tmp_path, "missing-annex")
    result = build_official_dataset(missing, session=session_without_annex(), previous_manifest=manifest)
    assert result["status"] == "no_change"

    unreadable = config(tmp_path, "unreadable-annex")
    result = build_official_dataset(unreadable, session=with_annex, previous_manifest=manifest)
    assert result["status"] == "no_change"

    with monkeypatch.context() as relaxed:
        relax_annex_floors(relaxed)
        repair = config(tmp_path, "repair-count")
        manifest["nom_annex"]["requirements"] = 1
        result = build_official_dataset(repair, session=with_annex, previous_manifest=manifest)
    assert result["status"] == "built"
    repaired = json.loads((repair.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert repaired["nom_annex"]["requirements"] == 2


def test_an_annex_that_stops_working_keeps_the_previous_release_when_nothing_else_changed(tmp_path, monkeypatch):
    with monkeypatch.context() as relaxed:
        relax_annex_floors(relaxed)
        first = config(tmp_path, "with-annex")
        build_official_dataset(first, session=fake_session())
    previous_manifest = json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert previous_manifest["nom_annex"]["status"] == "available"
    second = config(tmp_path, "annex-broken")

    result = build_official_dataset(second, session=session_without_annex(), previous_manifest=previous_manifest)

    assert result["status"] == "no_change"
    assert not second.output_dir.exists()


def test_an_annex_that_stops_working_does_not_hide_a_real_source_change(tmp_path, monkeypatch):
    with monkeypatch.context() as relaxed:
        relax_annex_floors(relaxed)
        first = config(tmp_path, "baseline")
        build_official_dataset(first, session=fake_session())
    previous_manifest = json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))
    for identity in previous_manifest["source_identity"]:
        if identity["dataset_key"] == "ligie":
            identity["sha256"] = "0" * 64
    second = config(tmp_path, "tariff-changed")

    result = build_official_dataset(second, session=session_without_annex(), previous_manifest=previous_manifest)

    assert result["status"] == "built"
    manifest = json.loads((second.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["nom_annex"]["status"] == "unavailable"


def test_an_annex_that_becomes_readable_again_rebuilds_even_if_no_source_changed(tmp_path, monkeypatch):
    degraded = config(tmp_path, "degraded-first")
    build_official_dataset(degraded, session=fake_session())
    previous_manifest = json.loads((degraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert previous_manifest["nom_annex"]["status"] == "unavailable"
    relax_annex_floors(monkeypatch)
    recovered = config(tmp_path, "recovered")

    result = build_official_dataset(recovered, session=fake_session(), previous_manifest=previous_manifest)

    assert result["status"] == "built"
    manifest = json.loads((recovered.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["nom_annex"]["status"] == "available"


def test_a_corrupt_annex_pdf_does_not_stop_the_release(tmp_path):
    session = fake_session()
    session.responses[ANNEX_URL] = Response(ANNEX_URL, b"%PDF-1.7\nnot really a pdf", "application/pdf")
    degraded = config(tmp_path, "corrupt")

    summary = build_official_dataset(degraded, session=session)

    manifest = json.loads((degraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert summary["status"] == "built"
    assert manifest["nom_annex"]["status"] == "unavailable"


def test_an_unexpected_error_while_capturing_the_annex_does_not_stop_the_release(tmp_path):
    session = fake_session()
    del session.responses[ANNEX_URL]  # the fake raises AssertionError, a type no handler lists by name
    degraded = config(tmp_path, "capture-error")

    summary = build_official_dataset(degraded, session=session)

    manifest = json.loads((degraded.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert summary["status"] == "built"
    assert manifest["nom_annex"]["status"] == "unavailable"
    assert "unexpected network URL" in manifest["nom_annex"]["reason"]


def _baseline_with_annex(tmp_path, monkeypatch):
    """A published release that has NOM, as the manifest and the NOM rows the next run would fetch."""
    from arancel_mx.pipeline.nom_carry import extract_previous_nom

    with monkeypatch.context() as relaxed:
        relax_annex_floors(relaxed)
        first = config(tmp_path, "baseline")
        build_official_dataset(first, session=fake_session())
    manifest = json.loads((first.output_dir / "manifest.json").read_text(encoding="utf-8"))
    return manifest, extract_previous_nom(first.output_dir / "arancel_mx.duckdb", manifest)


def _with_tariff_change(manifest):
    changed = json.loads(json.dumps(manifest))
    for identity in changed["source_identity"]:
        if identity["dataset_key"] == "ligie":
            identity["sha256"] = "0" * 64
    return changed


def test_an_unreadable_annex_carries_the_previous_nom_unchanged_when_the_tariff_changes(tmp_path, monkeypatch):
    manifest, previous_nom = _baseline_with_annex(tmp_path, monkeypatch)
    second = config(tmp_path, "carried")

    result = build_official_dataset(
        second,
        session=session_without_annex(),
        previous_manifest=_with_tariff_change(manifest),
        previous_nom=previous_nom,
    )

    assert result["status"] == "built"
    carried = json.loads((second.output_dir / "manifest.json").read_text(encoding="utf-8"))["nom_annex"]
    assert carried["status"] == "carried_forward"
    assert carried["carried_from"] == manifest["dataset_version"]
    assert carried["rows"] == 1 and carried["dropped_rows"] == 0
    assert "nom_annex" in carried["reason"]
    with duckdb.connect(str(second.output_dir / "arancel_mx.duckdb"), read_only=True) as connection:
        rows = connection.execute(
            "SELECT fraction8, numeral, nom, scope, nico_json, annex_page, source_document_id"
            " FROM arancel_mx_nom_requirements"
        ).fetchall()
        source = connection.execute(
            "SELECT sha256 FROM source_document WHERE source_document_id = ?", [rows[0][-1]]
        ).fetchone()
    original = previous_nom["rows"][0]
    assert rows == [
        (
            original["fraction8"],
            original["numeral"],
            original["nom"],
            original["scope"],
            original["nico_json"],
            original["annex_page"],
            original["source_document_id"],
        )
    ]
    assert source is not None and source[0] == previous_nom["source_documents"][0]["sha256"]


def test_nom_is_not_carried_unless_it_provably_belongs_to_the_previous_release(tmp_path, monkeypatch):
    manifest, previous_nom = _baseline_with_annex(tmp_path, monkeypatch)
    for name, tampered in {
        "other-database": {**previous_nom, "database_sha256": "0" * 64},
        "other-version": {**previous_nom, "dataset_version": "1999.01.01"},
        "wrong-count": None,
    }.items():
        second = config(tmp_path, name)
        stale = _with_tariff_change(manifest)
        if tampered is None:
            stale["nom_annex"]["rows"] = 99
            tampered = previous_nom

        build_official_dataset(
            second, session=session_without_annex(), previous_manifest=stale, previous_nom=tampered
        )

        status = json.loads((second.output_dir / "manifest.json").read_text(encoding="utf-8"))["nom_annex"]
        assert status["status"] == "unavailable", name


def test_carried_nom_drops_fractions_that_no_longer_exist_and_says_so():
    from arancel_mx.pipeline.nom_carry import carry_forward

    def row(fraction):
        return {
            "fraction8": fraction, "numeral": 1, "numeral_meaning": "import_noms", "section": None,
            "nom": "NOM-X", "scope": None, "nico_json": "[]", "annex_page": 5, "source_document_id": "doc",
        }

    manifest = {
        "dataset_version": "2026.01.01",
        "artifact_sha256": {"arancel_mx.duckdb": "a" * 64},
        "nom_annex": {"status": "available", "rows": 2},
    }
    previous = {
        "dataset_version": "2026.01.01",
        "database_sha256": "a" * 64,
        "rows": [row("01012101"), row("99999999")],
        "source_documents": [{
            "source_document_id": "doc", "authority": "SE", "publication_venue": "SNICE", "title": "Annex",
            "source_url": "https://example.test/a.pdf", "media_type": "application/pdf", "sha256": "b" * 64,
            "local_path": None, "published_at": None, "effective_from": None, "effective_to": None,
            "observed_at": "2026-01-01", "retrieved_at": "2026-01-01T00:00:00",
        }],
    }

    rows, documents, status = carry_forward(previous, manifest, {"01012101"}, "boom")

    assert [item["fraction8"] for item in rows] == ["01012101"]
    assert status["dropped_rows"] == 1 and status["rows"] == 1
    assert [item["source_document_id"] for item in documents] == ["doc"]
    assert carry_forward(previous, manifest, {"11111111"}, "boom") is None
    assert carry_forward(None, manifest, {"01012101"}, "boom") is None
    assert carry_forward(previous, {**manifest, "nom_annex": {"status": "unavailable"}}, {"01012101"}, "x") is None


def test_a_carried_release_is_rebuilt_with_fresh_nom_once_the_annex_reads_again(tmp_path, monkeypatch):
    manifest, previous_nom = _baseline_with_annex(tmp_path, monkeypatch)
    carried = config(tmp_path, "carried-first")
    build_official_dataset(
        carried, session=session_without_annex(),
        previous_manifest=_with_tariff_change(manifest), previous_nom=previous_nom,
    )
    carried_manifest = json.loads((carried.output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert carried_manifest["nom_annex"]["status"] == "carried_forward"
    relax_annex_floors(monkeypatch)
    recovered = config(tmp_path, "recovered-from-carry")

    result = build_official_dataset(recovered, session=fake_session(), previous_manifest=carried_manifest)

    assert result["status"] == "built"
    status = json.loads((recovered.output_dir / "manifest.json").read_text(encoding="utf-8"))["nom_annex"]
    assert status["status"] == "available"


def test_extracting_previous_nom_refuses_a_database_that_is_not_the_published_one(tmp_path, monkeypatch):
    from arancel_mx.pipeline.nom_carry import extract_previous_nom

    manifest, _ = _baseline_with_annex(tmp_path, monkeypatch)
    forged = json.loads(json.dumps(manifest))
    forged["artifact_sha256"]["arancel_mx.duckdb"] = "0" * 64

    with pytest.raises(ValueError, match="SHA-256"):
        extract_previous_nom(tmp_path / "baseline-release" / "arancel_mx.duckdb", forged)
