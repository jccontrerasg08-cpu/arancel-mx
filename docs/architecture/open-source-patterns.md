# Patrones de herramientas open source aplicados a arancel-mx

**Estado:** documento de diseño, sin cambios de runtime y sin dependencias nuevas. Corte: `main` = `845a120` (2026-12-26).

Tomamos **ideas**, no paquetes. Ninguna de estas herramientas se instala; cada fila dice qué patrón ya existe en el repositorio (con su archivo), qué falta y cuál sería el paso más simple. Todo paso que agregue una acción, un servicio o una dependencia queda marcado como decisión del propietario.

Ningún patrón de esta página convierte a un programa en autoridad jurídica. Lo ambiguo va a revisión humana (ver [legal-automation-reference-architecture.md](legal-automation-reference-architecture.md)).

## Patrón por herramienta

| Herramienta | Patrón que tomamos | Ya existe (evidencia) | Falta | Paso más simple |
|---|---|---|---|---|
| **Dagster** | Activos con frescura declarada: cada salida sabe de qué depende y cuándo está vieja. | **Ya existe.** `JOBS` en `scripts/automation_watchdog.py` da a cada workflow su antigüedad máxima (24 h el pipeline; 48 h monitor, canarios, PyPI y cobertura legal; 9 días los semanales). `automation-watchdog.yml` lo revisa cada 3 horas y `/trust` lo muestra (`frontend/src/automation-feed.js`; una prueba mantiene iguales ambas listas). | Nada. | Ninguno: es la tabla de frescura. |
| **dbt** | Pruebas y contratos junto al modelo de datos. | **Ya existe para la release.** `certify_bundle` falla si las columnas de CSV o JSON no coinciden con el contrato público (`certification/bundle.py`, líneas 275 y 293). Source Registry v2 tiene su JSON Schema (`schemas/source-registry-v2.schema.json`). | Nada. Los 11 JSON que generan los scripts para el frontend (`frontend/src/*.json`) los lee una prueba; por ejemplo, `tests/e2e/frontend-trade-measures.test.mjs` fija las claves exactas de cada medida. | Ninguno. |
| **dlt** | Carga incremental con estado y evidencia por fuente. | Captura con SHA-256 por documento (`sources/capture.py`, `source_capture.json` en el bundle); `no_change` cuando nada cambió (`pipeline/official_dataset.py`). | Nada urgente. | Ninguno. |
| **Great Expectations / Pandera** | Expectativas declarativas sobre los datos, que fallan cerradas. | **Ya existe en código** y falla cerrado en la primera violación (`ValueError`). La lista está en la sección siguiente. | Una lista legible. | Esta página la trae. |
| **OpenLineage** | Cada corrida emite de dónde vino y qué produjo. | `github_run_id` y fuentes con SHA-256 en el manifiesto (`release/metadata.py`, `release/package.py`). | Linaje por paso: qué captura alimentó qué archivo. | Agregar al manifiesto una lista `inputs → outputs` por paso, con la forma de un `RunEvent` de OpenLineage, sin cliente ni servidor. |
| **Sigstore / SLSA** | Procedencia firmada y verificable de cada artefacto. | El pipeline firma procedencia SLSA de los 6 activos públicos y la verifica con `gh attestation verify` (`official-data-pipeline.yml`, líneas 162 y 236); `docs/release-process.md` explica cómo verificar. | Que el SDK la verifique al descargar. | Documentar en el SDK el comando `gh attestation verify` como paso opcional; no cambia el SDK. |
| **OpenSSF Scorecard** | Higiene de la cadena de suministro medida. | Las 79 referencias `uses:` de los workflows están fijadas por SHA; CodeQL y Dependabot corren. | La puntuación misma. | Añadir el workflow de Scorecard. **Decisión del propietario:** es una acción nueva de terceros. |

## Expectativas que ya verifica `certify_bundle`

Todas fallan cerradas: la primera violación lanza `ValueError` y la release no se certifica (`src/arancel_mx/certification/bundle.py`).

| Qué se verifica | Dónde |
|---|---|
| El archivo de fuentes no trae rutas inseguras ni miembros duplicados o ilegibles. | `_safe_archive_name`, `_read_source_archive` |
| `source_capture.json` existe, es una lista no vacía y cada fila tiene sus 6 campos. | `_read_source_archive` |
| Cada fuente capturada está en el archivo y su SHA-256 coincide; no hay fuentes sin registrar. | `_read_source_archive` |
| Están los 6 roles de fuente obligatorios (LIGIE, NICO, ledger y texto de Diputados, reforma y decreto del DOF). | `REQUIRED_SOURCE_ROLES` |
| `manifest.source_documents` y la captura coinciden, sin duplicados. | `_manifest_source_documents`, `_certify_source_provenance` |
| `effective_as_of` existe y es válido; la identidad del registro coincide. | `_certify_source_provenance` |
| Las columnas de CSV y JSON coinciden con el contrato público. | `_read_csv_rows`, `_read_json_rows` |
| `record_id` es válido y único en CSV y en JSON. | `_keyed_csv`, `_keyed_json` |
| Los conteos de filas coinciden con `manifest.row_count`, y los conjuntos de `record_id` de CSV y JSON son iguales. | `_certify_csv_json` |
| Los valores de CSV y JSON coinciden columna por columna. | `_certify_csv_json` |
| DuckDB tiene exactamente los mismos `record_id` (ni faltantes ni inesperados) y los mismos valores que el CSV. | `_certify_csv_json` |
| Los conteos de NOM coinciden con el manifiesto, cuando se piden. | `_certify_nom_counts` |

Esto certifica **integridad técnica**, no vigencia jurídica: cada `meta.json` lo dice en `legal_certification.status = not_certified`.

## Las 5 capas de automatización legal, con estos patrones

| Capa | Estado hoy (evidencia) | Patrón que encaja | Brecha principal |
|---|---|---|---|
| 1. Descubrimiento durable | Ledger encadenado por hash, con lock y fsync (`sources/dof_ledger.py`); `source-monitor.yml` y `legal-shadow-coverage.yml` corren a diario. El propio módulo advierte que la persistencia entre runners requiere almacenamiento externo. | dlt (estado incremental) | Guardar el ledger y el PDF firmado fuera del runner. Hoy dof-diff-lab cubre el texto, no el PDF. |
| 2. Operaciones tipadas | `LegalOperation` y validación por operación (`pipeline/legal_replay.py`, `_validate`); extractor de tablas de decretos. | dbt (contratos) | Artículos y transitorios con más fórmulas; operaciones de NICO. |
| 3. Reconciliación por campo en DuckDB | Replay en DuckDB con huella de estado (`shadow_state_sha256`) y comparación por campo y por NICO (`legal_field_reconciliation.py`, `legal_nico_reconciliation.py`); #429. | Great Expectations (fallar cerrado) | Comparar contra la anotación humana de la fase 02, que aún no existe. |
| 4. Aplicación atómica con rollback | Solo en sombra. La release sí se publica de forma atómica: directorio temporal y `replace`, con limpieza si algo falla (`release/package.py`). | Dagster (materialización) | La aplicación legal real **no existe y no se construye sin autorización explícita**. |
| 5. Certificación fail-closed | Técnica: `certify_bundle` y SLSA. Legal: `legal_certification.status = not_certified` en cada `meta.json`, y `publishable=false` fijo en `legal_shadow.py`. | Sigstore/SLSA, Scorecard | Compuerta legal real: issue #415 (P0) abierto. Debe decidir el propietario quién firma. |

## Orden sugerido, de menor a mayor costo

La frescura (Dagster), los contratos de la release y de los JSON del frontend (dbt) y las expectativas (Great Expectations) **ya existen**: esta página solo las nombra. Queda:

1. **Linaje `inputs → outputs` en el manifiesto** (OpenLineage). Cambia el manifiesto: conviene revisarlo con los consumidores.
2. **Scorecard.** Requiere decisión del propietario.

Nada de esta lista habilita publicación legal ni cambia la regla de que ninguna tasa se publica sin fuente oficial y revisión humana.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Arquitectura de referencia: automatización jurídica durable](legal-automation-reference-architecture.md)
