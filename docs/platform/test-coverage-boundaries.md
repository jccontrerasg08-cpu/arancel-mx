# Cobertura de pruebas en las fronteras críticas

Qué pruebas cubren cada punto donde una entrada mala debe rechazarse. Es para quien cambie una de esas fronteras o quiera saber qué falta probar.

Medido el 2026-12-21 sobre la base `3972595` con
`python -m pytest tests --ignore=tests/e2e --deselect tests/test_documented_urls.py --ignore=tests/package/test_sdist_rebuild.py --cov=arancel_mx --cov-branch`
(1813 pasaron; tres casos de `SHA256SUMS` agregados después llevan la suite a 1816). Cobertura total de líneas y ramas: 90.3 %. La CI exige al menos 87 %
(`[tool.coverage.report] fail_under` en `pyproject.toml`, job `test` de `ci.yml`).
Las cifras son una foto fechada; vuelve a correr el comando para actualizarlas.

Una frontera es un lugar donde una entrada mala se rechaza en vez de pasar:
una descarga de un host oficial, una compuerta de release, un archivo publicado, una ruta pública.

| Frontera | Código | Pruebas | Cobertura |
|---|---|---|---|
| Descarga oficial: solo HTTPS, hosts registrados, tamaño acotado, redirecciones y reintentos | `sources/http.py` | `tests/sources/test_http.py` | 91.2% |
| Registro operativo de fuentes: HTTPS y lista de hosts por entrada | `sources/registry.py` | `tests/sources/test_registry.py`, `tests/sources/test_registry_consumers.py` | 100% |
| Evidencia de captura y registro del DOF (solo anexado, resistente a caídas) | `sources/capture.py`, `sources/dof_ledger.py`, `sources/legal_evidence.py`, `sources/sidof_note.py` | `tests/sources/test_capture.py`, `test_dof_ledger.py`, `test_legal_evidence.py`, `tests/test_legal_shadow_sidof_captures.py` | 86.7%, 95.9%, 95.2%, 88.5% |
| Captura y reconciliación: un reporte no publicable detiene la release | `pipeline/official_sources.py`, `pipeline/reconcile.py` | `tests/pipeline/test_official_sources.py`, `test_reconcile.py` | 93.5%, 94.0% |
| Compuerta de build: los metadatos de la release deben ser publicables y bien formados | `pipeline/build.py` | `tests/pipeline/test_build.py`, `test_release_metadata_gate.py` | 89.0% |
| Detección de cambios del dataset y vigencia de tasas | `pipeline/official_dataset.py`, `pipeline/rate_validity.py` | `tests/pipeline/test_official_dataset*.py`, `test_rate_validity.py` | 89.5%, 94.3% |
| Verificación de la release: manifiesto, sumas de verificación, archivo de fuentes | `release/package.py`, `release/metadata.py` | `tests/release/test_package.py`, `test_manifest_gates.py`, `test_metadata.py` | 87.0%, 92.2% |
| Certificación del paquete de publicación | `certification/bundle.py`, `certification/consumer.py` | `tests/certification/test_bundle.py`, `test_source_archive_gates.py`, `test_consumer.py`, `test_consumer_gates.py`, `test_download_gates.py`, `test_fault_injection.py` | 95%, 98.0% (solo pruebas de certificación; 83.1 % y 81.3 % antes, suite completa) |
| Sombra jurídica (nunca publicable) | `certification/legal_shadow.py`, `pipeline/legal_replay.py`, `pipeline/semantic_reconciliation.py` | `tests/certification/test_legal_shadow.py`, `tests/test_rehearse_legal_shadow.py`, `tests/test_legal_replay_dependencies.py` | 87.3%, 92.9%, 95.2% |
| API estática de datos y su contrato OpenAPI | `static_api.py`, `static_openapi.py` | `tests/test_static_api.py`, `tests/test_static_openapi.py` | 94.8%, 100% |
| Servidor FastAPI | `api/app.py`, `api/routes.py` | `tests/api/` (también corren solas en el job `api-runtime`) | 95.9%, 97.0% |
| Integridad del dataset del consumidor | `consumer/integrity.py`, `consumer/dataset.py` | `tests/consumer/` | 89.1%, 100% |
| Workflows: acciones fijadas, mínimo privilegio, pipefail | `.github/workflows/` | `tests/test_workflow_hardening.py`, `tests/package/test_action_pinning.py`, `tests/certification/test_workflow_contract.py` | no se mide (YAML) |
| Sitio público y frontend | `frontend/src/` | `tests/e2e/*.test.mjs` (Node), `tests/e2e/*.spec.mjs` (Playwright; `browser-smoke`, `cross-browser` jobs) | no se mide |

## Huecos encontrados y cerrados en esta revisión

Antes de esta revisión, ninguna prueba ejecutaba estas comprobaciones fail-closed:

- `sources/registry.py`: rechazar una URL HTTP simple y un host fuera de la lista de la entrada. Ahora las cubren tres pruebas en `tests/sources/test_registry.py`.
- `pipeline/build.py` (`_validated_release_metadata`): rechazar una reconciliación no publicable (incluida la cadena `"true"`), un `source_identity` que no es lista, un estado desconocido del anexo de NOM y secciones de metadatos que no son objeto. Ahora las cubre `tests/pipeline/test_release_metadata_gate.py`.
- `release/package.py` (`verify_release`): 21 comprobaciones del manifiesto, los artefactos y `SHA256SUMS`, incluidos el estado de validación, la versión del esquema, los conteos de filas y niveles, errores de reconciliación no vacíos, un digest mal formado, un artefacto alterado y una entrada de `SHA256SUMS` equivocada, mal formada o duplicada con el manifiesto intacto. Ahora las cubre `tests/release/test_manifest_gates.py`.

## Huecos conocidos

- Dos comprobaciones de `release/package.py` nunca se disparan, porque una anterior rechaza la misma entrada: la línea 168 (`source_identity must not be empty`; `release/metadata.py` rechaza antes una lista vacía) y la 229 (`SHA256SUMS checksum is invalid`; `_checksum_lines` ya exige 64 dígitos hexadecimales). No hacen daño y se dejan así.
- `certification/bundle.py`: los rechazos del archivo de fuentes los cubre `tests/certification/test_source_archive_gates.py` (14 casos). Las comprobaciones de descarga de CSV, JSON y DuckDB y las de `manifest.source_documents` las cubre `tests/certification/test_download_gates.py` (21 casos, incluidas las de procedencia de reformas); el módulo llega a 95 % solo con las pruebas de certificación. Cuatro comprobaciones no se alcanzan por `certify_bundle`: «Missing DuckDB records from CSV» (la compuerta de conteo del consumidor, los ids únicos de DuckDB y la comprobación de ids inesperados no dejan registros CSV de más), «DuckDB NOM counts query returned no row» (`COUNT(*)` siempre devuelve una fila) y las de `manifest.effective_as_of` faltante o inválido (la compuerta de release de DuckDB corre antes y exige que sea igual a la fecha de la base).
- `certification/consumer.py`: cada rechazo de `certify_duckdb` tiene una prueba negativa en `tests/certification/test_consumer_gates.py` (15 casos). La línea 76 (fila de `dataset_release` en `None`) no se alcanza: el conteo justo antes exige exactamente una fila. Un `record_id` duplicado o vacío solo llega a la vista pública con una vista editada a mano, porque `canonical_record` tiene llave primaria; las pruebas usan esa edición.
- `api/repository.py` está en 45.2 %: sus caminos de error solo se alcanzan por los caminos felices de las pruebas de la API.
- No se mide la cobertura del frontend ni del YAML de los workflows; dependen de las pruebas de Node, Playwright y endurecimiento de arriba.

## Relacionado

- [Certificación de producción](../production-certification.md)
- [Arquitectura](../architecture.md)
