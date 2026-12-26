# Patrones de herramientas open source aplicados a arancel-mx

**Estado:** documento de diseño, sin cambios de runtime y sin dependencias nuevas. Corte: `main` = `845a120` (2026-12-26).

Tomamos **ideas**, no paquetes. Ninguna de estas herramientas se instala; cada fila dice qué patrón ya existe en el repositorio (con su archivo), qué falta y cuál sería el paso más simple. Todo paso que agregue una acción, un servicio o una dependencia queda marcado como decisión del propietario.

Ningún patrón de esta página convierte a un programa en autoridad jurídica. Lo ambiguo va a revisión humana (ver [legal-automation-reference-architecture.md](legal-automation-reference-architecture.md)).

## Patrón por herramienta

| Herramienta | Patrón que tomamos | Ya existe (evidencia) | Falta | Paso más simple |
|---|---|---|---|---|
| **Dagster** | Activos con frescura declarada: cada salida sabe de qué depende y cuándo está vieja. | Vigilancia de frescura: `pypi-freshness.yml`, `trade-maps-freshness.yml`, `automation-watchdog.yml`; canarios `published-bundle-canary.yml` y `nom-annex-canary.yml`. | Un solo lugar que diga, por activo, su fuente y su antigüedad máxima. | Una tabla en `docs/platform/` (activo, workflow que lo produce, antigüedad máxima, canario que lo vigila), sin código. |
| **dbt** | Pruebas y contratos junto al modelo de datos. | Contrato JSON Schema de Source Registry v2 (`schemas/source-registry-v2.schema.json`); paridad CSV/JSON y conteos NOM en `certification/bundle.py`. | Contrato explícito de columnas para los archivos de la release (`classifications`, `rates`, `nico`). | Declarar en `certify_bundle` las columnas y tipos esperados de cada archivo y fallar si cambian. Se valida con Python estándar, como ya hace `scripts/validate_source_registry_v2.py` con su esquema, sin agregar `jsonschema`. |
| **dlt** | Carga incremental con estado y evidencia por fuente. | Captura con SHA-256 por documento (`sources/capture.py`, `source_capture.json` en el bundle); `no_change` cuando nada cambió (`pipeline/official_dataset.py`). | Nada urgente. | Ninguno. |
| **Great Expectations / Pandera** | Expectativas declarativas sobre los datos, que fallan cerradas. | Las verificaciones existen en código: `certify_bundle` comprueba manifiesto, SHA-256, estructura, paridad CSV/JSON y conteos NOM. | Una lista legible de qué se verifica y con qué umbral. | Documentar las expectativas actuales en una tabla generada desde `CertificationReport`, sin cambiar el código de verificación. |
| **OpenLineage** | Cada corrida emite de dónde vino y qué produjo. | `github_run_id` y fuentes con SHA-256 en el manifiesto (`release/metadata.py`, `release/package.py`). | Linaje por paso: qué captura alimentó qué archivo. | Agregar al manifiesto una lista `inputs → outputs` por paso, con la forma de un `RunEvent` de OpenLineage, sin cliente ni servidor. |
| **Sigstore / SLSA** | Procedencia firmada y verificable de cada artefacto. | El pipeline firma procedencia SLSA de los 6 activos públicos y la verifica con `gh attestation verify` (`official-data-pipeline.yml`, líneas 162 y 236); `docs/release-process.md` explica cómo verificar. | Que el SDK la verifique al descargar. | Documentar en el SDK el comando `gh attestation verify` como paso opcional; no cambia el SDK. |
| **OpenSSF Scorecard** | Higiene de la cadena de suministro medida. | Las 79 referencias `uses:` de los workflows están fijadas por SHA; CodeQL y Dependabot corren. | La puntuación misma. | Añadir el workflow de Scorecard. **Decisión del propietario:** es una acción nueva de terceros. |

## Las 5 capas de automatización legal, con estos patrones

| Capa | Estado hoy (evidencia) | Patrón que encaja | Brecha principal |
|---|---|---|---|
| 1. Descubrimiento durable | Ledger encadenado por hash, con lock y fsync (`sources/dof_ledger.py`); `source-monitor.yml` y `legal-shadow-coverage.yml` corren a diario. El propio módulo advierte que la persistencia entre runners requiere almacenamiento externo. | dlt (estado incremental) | Guardar el ledger y el PDF firmado fuera del runner. Hoy dof-diff-lab cubre el texto, no el PDF. |
| 2. Operaciones tipadas | `LegalOperation` y validación por operación (`pipeline/legal_replay.py`, `_validate`); extractor de tablas de decretos. | dbt (contratos) | Artículos y transitorios con más fórmulas; operaciones de NICO. |
| 3. Reconciliación por campo en DuckDB | Replay en DuckDB con huella de estado (`shadow_state_sha256`) y comparación por campo y por NICO (`legal_field_reconciliation.py`, `legal_nico_reconciliation.py`); #429. | Great Expectations (fallar cerrado) | Comparar contra la anotación humana de la fase 02, que aún no existe. |
| 4. Aplicación atómica con rollback | Solo en sombra. La release sí se publica de forma atómica: directorio temporal y `replace`, con limpieza si algo falla (`release/package.py`). | Dagster (materialización) | La aplicación legal real **no existe y no se construye sin autorización explícita**. |
| 5. Certificación fail-closed | Técnica: `certify_bundle` y SLSA. Legal: `legal_certification.status = not_certified` en cada `meta.json`, y `publishable=false` fijo en `legal_shadow.py`. | Sigstore/SLSA, Scorecard | Compuerta legal real: issue #415 (P0) abierto. Debe decidir el propietario quién firma. |

## Orden sugerido, de menor a mayor costo

1. **Tabla de activos y frescura** (Dagster). Solo documentación.
2. **Tabla de expectativas actuales** (Great Expectations / Pandera). Solo documentación, generada desde el código existente.
3. **Contrato de columnas de los archivos de la release** (dbt). Código pequeño, sin dependencias nuevas.
4. **Linaje `inputs → outputs` en el manifiesto** (OpenLineage). Cambia el manifiesto: conviene revisarlo con los consumidores.
5. **Scorecard.** Requiere decisión del propietario.

Nada de esta lista habilita publicación legal ni cambia la regla de que ninguna tasa se publica sin fuente oficial y revisión humana.
