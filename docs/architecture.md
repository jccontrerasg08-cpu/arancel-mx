# Arquitectura

Este documento describe la arquitectura operativa actual de `arancel-mx`, centrada en LIGIE/NICO. No describe una plataforma nacional ya completada: la expansión a legislación y comercio exterior mexicano está documentada como objetivo por fases en [la arquitectura nacional](platform/README.md) y [el estado de implementación](platform/CURRENT-STATUS.md). Primero se presenta el flujo actual y después cada módulo, script y workflow. La decisión que fija esta forma es la [decisión 0002](decisions/0002-arquitectura-github-primero.md).

**Regla central:** GitHub guarda las releases de datos y GitHub Actions ejecuta el pipeline. GitHub Pages sirve la API estática; Vercel sirve el frontend y una función independiente, acotada y de sólo lectura para las series agregadas de INEGI BIE (`/api/trade_balance`). Esa función no es la API arancelaria ni modifica releases. La GitHub Release verificada sigue siendo la fuente canónica de los datos LIGIE/NICO.

## 1. Vista general

```text
Fuentes oficiales                    GitHub Actions (cómputo)                 GitHub (almacenamiento)            Consumo
─────────────────                    ────────────────────────                 ──────────────────────             ───────
Diputados (ledger LIGIE)  ┐                                                                                     ┌ pip + CLI + Dataset
SNICE (LIGIE, NICO,       ├─ captura ─► Official data pipeline (diario) ─► Release data-YYYY.MM.DD ─────────────┤   (descarga y verifica)
  notas nacionales)       │            build → certificación → atestación     6 assets inmutables              │
DOF / SIDOF               ┘            → publicación                                    │                       ├ DuckDB / CSV / JSON
                                              │                                         ▼                       │
                                              ├──► API estática ──────────► rama gh-pages → GitHub Pages ───────┼ /data/v1 (vía Vercel)
                                              │    static_api.py                 /arancel-mx/v1/                │
                                              └──► vigilancia SIDOF ───────► issues «dof-candidate»            └ frontend en Vercel
                                                   watch_dof.py                 (revisión humana)
```

| Pieza | Dónde vive | Qué hace | Estado |
|---|---|---|---|
| Pipeline oficial | `.github/workflows/official-data-pipeline.yml` | Captura, reconcilia, construye, certifica, atestigua y publica. | Vigente, cuatro veces al día (`5 6 * * *`, `17 11 * * *`, `47 17 * * *` y `30 0 * * *`). |
| Release de datos | GitHub Releases `data-YYYY.MM.DD` | `arancel_mx.duckdb`, `.csv`, `.json`, `manifest.json`, `SHA256SUMS`, `official-sources.tar.gz`. | Vigente. Fuente de verdad. |
| API estática | rama `gh-pages`, servida por GitHub Pages | JSON por capítulo HS2, índice de búsqueda y manifest con SHA-256 por archivo. | Vigente. |
| Paquete Python | PyPI `arancel-mx` | Cliente `Dataset`, CLI y servidor FastAPI opcional. | Vigente. |
| Frontend | Vercel (`src/arancel_mx/api/static/site/`) | Sitio y explorador; leen `/data/v1`, que Vercel reescribe hacia Pages. | Vigente. |
| Vigilancia del DOF | job `notify` del pipeline | Consulta SIDOF y abre un issue por instrumento candidato. | Vigente. |
| API dinámica `/v1` | (retirada) | Funciones de Vercel sobre Neon. | **Retirada el 2026-11-20**; `/v1/meta`, `/v1/sections` y `/v1/chapters` redirigen a `/data/v1`, el resto a `/documentation`. |

## 2. Flujo de una publicación

1. **Disparo.** El cron diario o un `workflow_dispatch` inicia el **Official data pipeline**. Las ejecuciones que publican comparten un grupo de concurrency y nunca se solapan.
2. **`build-and-verify`** (sólo lectura).
   - Ejecuta las pruebas.
   - Obtiene la release anterior (`scripts/fetch_previous_release.py`).
   - Construye el candidato con `scripts/run_official_pipeline.py`. Si las fuentes no cambian, el resultado es `no_change` y el job `publish` se omite.
   - Para `built`, la certificación actual valida el bundle técnico, sus hashes, manifest y fuentes capturadas; no es una certificación jurídica independiente y exhaustiva por instrumento.
3. **`publish`** (`contents: write`, `attestations: write`, `id-token: write`), sólo para `built` y bajo las condiciones del workflow. Crea la release inmutable y su attestation.
4. **`pages`** (`contents: write`, `pages: write`), para `built` publicado correctamente y también para `no_change`. Construye la API estática desde la release verificada más reciente y actualiza `gh-pages` si cambia el contenido.
5. **`notify`** (`issues: write`).
   - `scripts/watch_dof.py` revisa los últimos siete días del DOF en SIDOF y abre un issue `dof-candidate` por cada nota arancelaria nueva.
   - `scripts/data_alert.py` abre o cierra el issue de falla del pipeline.

Cada permiso de escritura vive sólo en el job que lo necesita. `tests/test_workflow_hardening.py` lo comprueba sin red.

## 3. Superficies de consumo

| Superficie | Contrato | Documento |
|---|---|---|
| Archivos de release | Seis assets, `manifest.json` schema v2, `SHA256SUMS`. | [Modelo de datos](data-model.md) |
| Python | `Dataset.version("data-YYYY.MM.DD")`, `Dataset.latest()`, `Dataset.open(path)`. | [Consumo externo](external-consumption.md) |
| CLI | `arancel-mx doctor`, `data …`, `lookup`, `search`, `ficha`, `provenance`, etc. | [CLI de consumo](consumer-cli.md) |
| API estática | `GET /data/v1/meta.json`, `records/{hs2}.json`, `search-index.json`… | [Consumo externo](external-consumption.md#api-http-pública) |
| Servidor propio | `pip install "arancel-mx[api]"` y `uvicorn arancel_mx.api.app:app` con `ARANCEL_MX_API_DATASET`. | [Consumo externo](external-consumption.md) |
| `/v1` en Vercel | Retirada el 2026-11-20; redirige a `/data/v1` o a `/documentation`. | [Retiro de la API dinámica](operations/v1-sunset.md) |

### Archivos de la API estática

| Archivo | Contenido |
|---|---|
| `meta.json` | Identidad del dataset, versión del exportador, `release_verified` (integridad técnica) y `legal_certification` (hoy siempre `not_certified`: ninguna release tiene certificación jurídica). |
| `sections.json`, `chapters.json` | 22 secciones (las 21 del SA más la XXII «Operaciones especiales», capítulo 98 de la LIGIE) y capítulos HS2. |
| `records/{hs2}.json` | Todos los registros vigentes del capítulo, con el mismo modelo que `/v1/lookup`. Resuelve `lookup`, `ficha`, `parent` y `children`. |
| `provenance/{hs2}.json` | Fuentes del capítulo y enlaces código → fuente. |
| `national-notes/{hs2}.json` | Notas nacionales del capítulo. |
| `regulations/{hs2}.json` | NOM por fracción del Anexo 2.4.1 de las reglas de comercio exterior: `requirements` (una por NOM y fracción, con numeral, sección, acotación literal, NICO y página del anexo) y `sources` (documento oficial con URL y SHA-256). `annex.status` indica si el release leyó el anexo, arrastró las NOM del release anterior (`carried_forward`) o no las tiene (decisión 0004). Vacío en releases sin el anexo. |
| `search-index.json` | Pares `[código, descripción normalizada]` para `search` y `suggest`. |
| `manifest.json` | SHA-256 y tamaño de cada archivo, más la release de origen. |
| `openapi.json` | Contrato OpenAPI 3.1 de todos los archivos (`arancel_mx.static_openapi`). Determinista, listado en `manifest.json`; `tests/test_static_openapi.py` valida cada archivo exportado contra su esquema y exige que cada archivo tenga exactamente una ruta documentada. |

Un archivo por capítulo en lugar de uno por código reduce el árbol de unos 133,000 archivos a menos de 300 y la generación de una hora a segundos. Hay tres implementaciones que leen el árbol, y `tests/test_static_api.py` comprueba que coincidan entre sí:

- `frontend/src/static-api.js`, en el navegador;
- `arancel_mx.static_api.StaticApi`, en Python;
- el `Dataset` original.

## 4. Módulos del paquete (`src/arancel_mx/`)

| Módulo | Responsabilidad | Entradas principales |
|---|---|---|
| `cli.py` | CLI de mantenimiento y registro de los comandos de consumo. | `build`, `check-updates`, `reconcile`, `release`, `static-api build\|verify` |
| `static_api.py` | Exporta y verifica la API estática; lector `StaticApi`. | `build_static_api`, `verify_static_api` |
| `sources/` | Registro de fuentes, descarga con allowlist de hosts, captura con SHA-256, SIDOF, ledger de Diputados, evidencia DOF, validación de páginas HTML. | `registry.py`, `http.py`, `capture.py`, `sidof.py`, `diputados.py`, `legal_evidence.py`, `html_pages.py`, `dof_pdf.py` |
| `parsers/` | Lectura offline de libros SNICE (LIGIE, NICO), notas nacionales y PDF de jerarquía. | `workbooks.py`, `profiles.py`, `documents.py` |
| `domain/` | Normalización de códigos, identidad de registro y hash semántico. | `normalization.py` |
| `pipeline/` | Orquesta el build oficial: captura, jerarquía, cobertura NICO, reconciliación legal y exportación. | `official_dataset.py`, `official_sources.py`, `build.py`, `hierarchy.py`, `reconcile.py`, `update.py` |
| `storage/` | Esquema y conexión DuckDB. | `duckdb.py` |
| `release/` | Empaquetado de release, verificación de bundle e identidad de fuentes. | `package.py`, `metadata.py` |
| `certification/` | Certificación del bundle y del DuckDB antes de publicar. El artefacto por instrumento y su verificador corren sólo en sombra. | `bundle.py`, `consumer.py`, `legal_shadow.py`, `instrument_certificate.py` |
| `consumer/` | Cliente público: descarga, caché, verificación, consultas, CLI de consumo, errores tipados. | `dataset.py`, `manager.py`, `release_api.py`, `query.py`, `integrity.py`, `cli.py` |
| `api/` | Servidor FastAPI de sólo lectura; también sirve el sitio y `/data/v1`. | `app.py`, `routes.py`, `models.py`, `config.py` |
| `benchmark/` | Evaluación offline de recuperación sobre un conjunto etiquetado. | `classification.py` |

Las fronteras de importación (por ejemplo, que `consumer` no dependa de `pipeline`) se prueban en `tests/test_import_boundaries.py`.

## 5. Scripts (`scripts/`)

| Script | Lo usa |
|---|---|
| `run_official_pipeline.py`, `fetch_previous_release.py`, `workflow_diagnostics.py`, `publish_release.py`, `build_static_pages.py`, `watch_dof.py`, `data_alert.py` | Official data pipeline |
| `check_documented_urls.py`, `validate_ligie_html_pages.py`, `check_duckdb_compat.py`, `certify_package_install.py` | CI |
| `validate_package_tag.py`, `verify_pypi_distributions.py` | Publicación del paquete |
| `certify_github_release.py`, `certify_github_issue.py` | Certificación de producción |
| `check_public_service.py` | Canario diario del bundle publicado |
| `github_api.py`, `package_consumer_probe.py` | Bibliotecas compartidas por los scripts anteriores |
| `build_official_dataset.py` | Build local de punta a punta, sin comparar contra la release anterior |
| `capture_instrument_research.py` | Captura local de instrumentos para el [inventario](research/ligie-instrument-inventory.md) |
| `dependency_compatibility_probe.py` | Pruebas de compatibilidad de dependencias |
| `build-frontend.mjs`, `sync-frontend-static.mjs` | `npm run build:frontend` y mantenimiento del frontend |

## 6. Workflows (`.github/workflows/`)

| Workflow | Disparo | Qué hace |
|---|---|---|
| `ci.yml` | PR y push | `test` (ruff, mypy, presupuesto de tipos, pytest con cobertura ≥ 87 %, URLs documentadas, build y smoke de instalación), `api-runtime` (servidor FastAPI sobre Python 3.13), `browser-smoke` (Playwright). El check requerido en `main` es `test`. |
| `official-data-pipeline.yml` | Diario y manual | Sección 2. |
| `published-bundle-canary.yml` | Diario y manual | Descarga y verifica la última release como lo haría un consumidor. |
| `publish-python-package.yml` | Tags `pkg-v*` | TestPyPI, matriz de certificación y PyPI con Trusted Publishing. Ver [release del paquete](package-release.md). |
| `production-certification.yml` | Manual | Certifica los límites de permisos de escritura. Ver [certificación de producción](production-certification.md). |

## 7. Frontend

- **Fuente:** `frontend/` (Vite + React). Las rutas se declaran en `frontend/src/routes.js` y el contenido en `frontend/src/content.js`.
- **Build:** `npm run build:frontend` compila con Vite y `sync-frontend-static.mjs` copia el resultado, con nombre por hash de contenido, a un único directorio, `src/arancel_mx/api/static/site/`. Vercel lo publica (`outputDirectory` en `vercel.json`), FastAPI lo sirve y el wheel lo incluye.
- **Datos:** el navegador llama a `/data/v1/...`. En Vercel esa ruta se reescribe a GitHub Pages; en un servidor FastAPI local, `app.py` genera el árbol desde el dataset activo la primera vez que se pide.
- **Scripts estables** en `src/arancel_mx/api/static/site/assets/` (no generados por Vite):
  - `site-bridge.js` muestra la release activa leyendo `meta.json` y sólo reescribe `.release-window code`;
  - `hub-interactions.js` y `trade-desk.js` usan el mismo cliente `static-api.js`.
- **Caché en `vercel.json`:**
  - los bundles `index-*` llevan nombre por hash y son `immutable`;
  - los demás assets usan `max-age=0, must-revalidate`.
- **Enrutamiento:** el *fallback* de SPA excluye `assets/`, `data/`, `api/`, `v1/` y `docs/`, para que un archivo inexistente responda 404 y no la página principal.
- **Pruebas:**
  - Playwright en `tests/e2e/*.spec.mjs`, sobre uvicorn;
  - contratos de build en `tests/e2e/*.test.mjs`;
  - paridad del cliente estático en `tests/frontend/static_api_parity.mjs`.

Detalle en [fuente mantenible del frontend](frontend-source.md).

## 8. Invariantes

Si un cambio rompe uno de estos puntos, el cambio está mal aunque las pruebas locales pasen:

1. **Una sola fuente de verdad.** Ninguna superficie publica datos que no estén en una release verificada.
2. **Fail-closed.** Una discrepancia legal, un parser ambiguo o una verificación fallida bloquean la publicación. Nunca se corrigen datos en silencio.
3. **Releases inmutables.** Un tag `data-YYYY.MM.DD` publicado no se reescribe. Cada cambio intradía verificado genera un tag inmutable adicional con sufijo `.r0001`, `.r0002` y sucesivos.
4. **Mínimo privilegio.** Los permisos de escritura viven en un solo job cada uno; las acciones se fijan por SHA.
5. **Sólo lectura hacia fuera.** Ninguna superficie pública acepta escrituras ni requiere credenciales.
6. **Recuperar, no clasificar.** `search` y `suggest` recuperan evidencia; el proyecto no clasifica mercancías ni da asesoría legal.

## 9. Configuración que no vive en el código

| Ajuste | Dónde |
|---|---|
| Protección de `main`, inmutabilidad de releases, permisos de Actions | [Configuración de GitHub](operations/github-settings.md) |
| GitHub Pages desde la rama `gh-pages` | Settings → Pages (se crea con la primera publicación) |
| Variables heredadas de la API dinámica `/v1` | La API fue retirada el 2026-11-20. El runtime actual no requiere Neon; verificar la configuración activa antes de retirar variables antiguas. |

## Relacionado

- [Decisión 0002](decisions/0002-arquitectura-github-primero.md): por qué esta arquitectura.
- [Proceso de release](release-process.md): el pipeline paso a paso.
- [Fuentes y reconciliación](sources.md): qué se captura y cómo se valida.
- [Programa de profundidad](depth-program.md): hacia dónde va el modelo de datos.


## Límite de certificación jurídica

La certificación del bundle (`certify_bundle`) comprueba integridad, estructura, manifest, checksums y los requisitos técnicos configurados. La attestation SLSA identifica el workflow que produjo los bytes. Ninguna de las dos demuestra por sí sola que se haya descubierto y extraído el universo completo de instrumentos jurídicos, que cada transitorio o anexo esté interpretado correctamente o que exista revisión jurídica independiente.

En el workflow actual, `publish` se omite para `no_change`, pero el job `pages` sí puede ejecutarse y materializar la última release en `gh-pages`. Por tanto, `no_change` significa que no se crea una release nueva; no significa que no haya escritura o publicación de la proyección estática. La ruta `pages` debe quedar sujeta al gate de certificación jurídica aplicable antes de habilitar publicación legal automática. Consulta [CURRENT-STATUS](platform/CURRENT-STATUS.md) y [la auditoría Markdown](platform/MARKDOWN-AUDIT.md).
