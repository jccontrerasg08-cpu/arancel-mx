# Operational source registry: producers and consumers

File: `src/arancel_mx/sources/source_registry.json` (7 entries: `diputados_ligie`,
`ligie`, `nico`, `nico_proposals`, `national_notes`, `nom_annex`,
`weighted_tariff_indicators`). It is hand-edited; nothing generates it.

The validating loader is `load_source_registry()` in
`src/arancel_mx/sources/registry.py`. It rejects any registered URL that is not
HTTPS or whose host is outside the entry's `allowed_hosts`. New code reads the
registry through it.

`tests/sources/test_registry_consumers.py` fails when a file outside the lists
below opens `source_registry.json` directly or imports the loader, so this map
stays in step with the code.

## Through the loader

| Consumer | Entries used | Purpose |
|---|---|---|
| `src/arancel_mx/pipeline/official_sources.py` | all five dataset entries | capture official documents for a release |
| `src/arancel_mx/sources/html_pages.py` | `ligie`, `nico` | discover documents on registered pages |
| `src/arancel_mx/benchmark/classification.py` | all | benchmark document classification |
| `scripts/check_documented_urls.py` | all | check every canonical URL in the docs |
| `scripts/check_nom_annex.py` | `nom_annex` | check the NOM annex source |
| `scripts/monitor_sources.py` | `diputados_ligie`, `ligie`, `nico`, `national_notes` | weekly page-change monitor (`source-monitor.yml`) |

Downstream, `src/arancel_mx/pipeline/reconcile.py` receives the loaded entries
from `official_sources.py` and `html_pages.py` (it never loads the file) and
matches discovered links against each entry's families, including `nico_proposals`.

## Raw file reads (by design)

| Reader | Why it does not use the loader |
|---|---|
| `src/arancel_mx/sources/registry.py` | it is the loader |
| `src/arancel_mx/pipeline/official_sources.py` (`_registry_metadata`) | hashes the exact bytes for the release manifest |
| `src/arancel_mx/consumer/doctor.py` | only checks the packaged file is present and parses |
| `scripts/certify_package_install.py` | only checks the installed package ships the file |
| `frontend/src/national-notes.js` | bundles the national notes URL into the static site at build time |

The frontend import is checked by the loader's tests indirectly: the URL it
reads (`national_notes.direct_documents.national_notes`) is validated whenever
the loader runs in CI.

## Not consumers

`src/arancel_mx/pipeline/rate_validity.py` has its own `load_registry()` for
the rate-validity instrument registry, a separate file. Many modules use the
strings `"nico"`, `"ligie"` and so on as dataset keys; that is not a registry read.

Source Registry v2 (`scripts/validate_source_registry_v2.py`) is a separate,
isolated catalogue and does not read this file.
