# Plataforma nacional de comercio exterior de México
## Objetivo: un legislation.gov.uk para todo el comercio exterior mexicano

**Estado:** arquitectura objetivo y plan de producto. No implica que la cobertura actual sea completa ni habilita publicación jurídica automática.

**Plan de implementación y brechas verificables:** [implementation-gap-analysis.md](implementation-gap-analysis.md).

## 1. Visión

Convertir arancel-mx en una plataforma pública, abierta, versionada, navegable y programable que reúna el marco jurídico y los datos oficiales relevantes para importar, exportar, clasificar mercancías y cumplir obligaciones de comercio exterior en México.

La referencia funcional es legislation.gov.uk: no un repositorio de PDFs, sino un sistema de documentos estructurados, identificadores estables, versiones históricas, cambios y efectos jurídicos, relaciones entre disposiciones, feeds, API, descargas masivas y páginas legibles. El alcance mexicano debe ampliarse a tarifas, medidas no arancelarias, reglas operativas, tratados, programas, estadísticas, trámites y criterios administrativos, distinguiendo siempre su naturaleza y autoridad.

**Promesa:** para una fracción, mercancía, país, régimen, fecha y tipo de operación, el usuario puede descubrir las disposiciones y datos pertinentes, revisar su fuente oficial, saber qué versión aplicaba en una fecha, ver qué cambió, descargar los datos y reproducir la respuesta.

No prometer cumplimiento garantizado, clasificación vinculante ni determinaciones oficiales. La plataforma informa y demuestra procedencia; no sustituye autoridades, agentes aduanales ni asesoría profesional.

## 2. Principios

1. Autoridad y fuente explícitas en cada dato.
2. Documento oficial original preservado, nunca corregido silenciosamente.
3. Versiones temporales: publicación, vigencia, observación, captura y fecha de corte son fechas distintas.
4. Efectos jurídicos explícitos y sustentados en artículo, transitorio, alcance y fecha.
5. Cobertura medible por dominio, fuente y periodo.
6. Derecho, datos estadísticos, trámites, avisos y guías no se etiquetan todos como ley.
7. Determinismo: cada respuesta se reproduce con baseline, fecha, código y fuentes.
8. Reutilización sujeta a licencias, privacidad y términos oficiales.
9. Fail closed: evidencia incompleta significa desconocido, nunca sin cambios.
10. Bajo costo: procesamiento incremental, estático primero y sin servicios permanentes por defecto.

## 3. Alcance nacional

### Marco jurídico
- Constitución y legislación federal relacionada con comercio exterior.
- Ley Aduanera y Reglamento; LIGIE/TIGIE; Ley de Comercio Exterior y Reglamento.
- Código Fiscal y disposiciones fiscales aduaneras pertinentes.
- RGCE, anexos, resoluciones, criterios y modificaciones.
- Acuerdos de reglas y criterios de Secretaría de Economía.
- Decretos, acuerdos, circulares y disposiciones generales publicadas en DOF.
- NOM y normas técnicas aplicables a mercancías y procesos de importación/exportación.

### TIGIE, clasificación y nomenclatura
- TIGIE por fracción y NICO, descripción, unidad, notas y tasas IGI/IGE.
- Reglas Generales y Complementarias, Notas Nacionales y notas legales.
- Correlaciones entre versiones del Sistema Armonizado, fracciones y NICO.
- Tasas por origen, tratado, programa y régimen cuando exista fundamento oficial.
- Cupos, aranceles-cupo, tasas temporales, exenciones y preferencias.
- Resoluciones anticipadas y criterios de clasificación publicables.
- Vigencias futuras, transitorios y derogaciones.

### Regulaciones y restricciones no arancelarias
- Permisos previos, avisos automáticos, cupos, certificados y autorizaciones.
- NOM por fracción/mercancía, dependencia, etapa y modalidad.
- Medidas sanitarias, fitosanitarias, ambientales, salud, seguridad y patrimonio.
- Cuotas compensatorias, salvaguardas y remedios comerciales.
- Etiquetado, marcado, origen, empaque y documentación.
- Excepciones, regímenes especiales y condiciones de aplicación.

### Tratados y origen
- Tratados, protocolos, anexos y decisiones de comités.
- Reglas específicas de origen, certificados, acumulación, tolerancias y procedimientos.
- Preferencias arancelarias por país, producto, régimen y fecha.
- Acuerdos de alcance parcial y complementación económica.
- Correlación entre reglas de origen y fracciones; nunca inferir equivalencias por similitud textual.

### Programas, regímenes y facilitación
- IMMEX, PROSEC, Drawback y otros programas de fomento.
- Regímenes aduaneros, depósito fiscal, recinto fiscalizado, tránsito, temporal y definitivo.
- Padrones, autorizaciones, certificaciones y beneficios, con límites de privacidad.
- VUCEM: trámites, requisitos, formatos y catálogos públicos; no automatizar transacciones autenticadas sin autorización expresa.
- Manuales, criterios y guías, distinguiendo orientación de normas vinculantes.

### Estadística y operación
- Importaciones/exportaciones por valor, volumen, país, producto, periodo y unidad.
- INEGI, Banco de México y datos oficiales de Secretaría de Economía.
- Series, revisiones, metodología, fecha de actualización y granularidad.
- Indicadores de programas, cupos y medidas cuando sean datos abiertos.
- SIAVI clásico se conserva como histórico, no como dato vigente.

### Procedimientos y resoluciones
- Trámites, formatos, plazos, derechos, autoridad, fundamento y canal oficial.
- Resoluciones anticipadas y resoluciones administrativas publicables.
- Anteproyectos y consultas CONAMER marcados como proyectos, nunca como vigentes.
- Jurisprudencia solo cuando exista fuente oficial y cobertura suficiente.

## 4. Registro inicial de fuentes mexicanas

El catálogo será declarativo y versionado. Ningún scraper decide por sí solo que un sitio es autoridad.

| Fuente | Dominio | Uso y cautela |
| --- | --- | --- |
| DOF | Publicación oficial de leyes, decretos, acuerdos, NOM, resoluciones y avisos | Fuente primaria; capturar edición, fecha, sección, nota, URL y bytes originales. |
| SIDOF | Índices y notas del DOF | Descubrimiento; verificar contra el documento oficial. |
| SNICE / Secretaría de Economía | TIGIE/LIGIE, NICO, RRNA, cupos, permisos, programas y biblioteca jurídica | Fuente operativa central; versionar y contrastar instrumentos con DOF. |
| SIAVI clásico | Datos arancelarios y estadísticos históricos | SNICE informa que dejó de actualizarse en febrero de 2022, con datos hasta noviembre de 2021. Solo histórico. |
| SIAVI Data | Estadística y consultas de comercio exterior | Acceso/registro y cobertura pueden variar; registrar fecha y granularidad. |
| SAT | RGCE, anexos, catálogos y criterios fiscales/aduaneros | Distinguir DOF de páginas informativas y catálogos operativos. |
| ANAM | Operación aduanera, manuales, estadísticas y criterios | Registrar fecha/versión; manual no sustituye ley o reglas. |
| VUCEM | Trámites, requisitos, formatos y catálogos interinstitucionales | Respetar autenticación, términos y privacidad. |
| INEGI | Estadísticas oficiales de comercio exterior | Datos estadísticos, metodología y revisiones; no fuente de vigencia normativa. |
| Banco de México | Cubos y series de comercio exterior | Estadística; conservar metodología, unidad, periodo y fecha. |
| CONAMER | Anteproyectos, MIR y consultas regulatorias | Marcar etapa de proyecto, no disposición vigente. |
| SRE / tratados | Textos, decretos promulgatorios y estado de tratados | Verificar promulgación, publicación y fechas mexicanas. |
| COFEPRIS, SENASICA, SEMARNAT, SENER, SEDENA, SALUD, PROFEPA, INAH/INBAL y otras | RRNA y autorizaciones sectoriales | Mapear competencia y fuente por instrumento; no asumir exhaustividad. |
| OMC, OMA, ALADI y órganos de tratados | Nomenclatura, notificaciones y contexto | Corroboración; anclar regla mexicana a fuente nacional competente. |

Cada fuente tendrá identificador, organismo, dominios permitidos, autoridad, formatos, método de descubrimiento, frecuencia, licencia, retención, fallback permitido, última verificación y cobertura.

## 5. Patrones de proyectos comparables que adoptaremos

No copiar código o activos sin revisar licencia y atribución. Reutilizar patrones, estándares, esquemas y componentes compatibles.

### legislation.gov.uk / The National Archives
Adoptar API de búsqueda, documentos, identificadores, efectos, notas explicativas y feeds; XML estructurado; URI estable por instrumento y sección; versiones fechadas; separación entre original, revisado y efectos no aplicados; OpenAPI y bulk downloads.
No adoptar CLML como esquema mexicano sin extensiones. No afirmar texto consolidado si los efectos no se pueden aplicar de forma demostrable.

### Akoma Ntoso / OASIS LegalDocML / FRBR
Adoptar identidad separada de obra, expresión/versión y manifestación/formato; identificadores persistentes para documento, artículo, párrafo y versión; metadatos de autoría, jurisdicción, fechas e idioma.
Crear un perfil mexicano inspirado en AKN, con extensiones para tarifas, NICO, NOM, cupos y medidas. Los datos arancelarios tabulares serán entidades de dominio enlazadas, no texto legal forzado dentro de AKN.

### Panopticon y monitores de cambios
Adoptar captura de bytes originales antes del parseo; hashes separados de documento, texto normalizado, extracción y procedencia; diffs por artículo, sección y celda; timeline de observación; comparación de fuentes.

### Legalize y repositorios legislativos versionados
Adoptar Git como historial auditable, commits deterministas, snapshots y consultas temporales; cambios como eventos reproducibles; separar fuente y vistas derivadas.

### Codify y parsers estructurales
Adoptar parseo determinista offline, schemas, fixtures y validación; separar OCR, extracción y normalización; IA solo como sugerencia trazable, nunca como verdad jurídica.

### Lex API y distribución analítica
Adoptar API documentada, endpoints de búsqueda, bulk Parquet y ejemplos para investigadores; índices derivados reconstruibles; búsqueda exacta por identificador/fracción/fecha siempre disponible.

## 6. Modelo de datos canónico

Mantener documentos fuente separados de entidades derivadas. Modelo relacional/graph-friendly, serialización JSON/JSONL.

Entidades:
- Source: autoridad, dominio, licencia, formatos y política de actualización.
- SourceCapture: URL, timestamp, status HTTP, headers, hash, tamaño, MIME y storage URI.
- Instrument: identificador estable, título, tipo, emisor, jurisdicción, publicación, vigencia y estado.
- InstrumentVersion: expresión/versión, fecha de corte, hash, texto estructurado y formato.
- Provision: artículo, fracción, párrafo, inciso, transitorio, tabla, página y locator.
- LegalEffect: instrumento afectante/afectado, tipo, alcance, fecha, evidencia y estado de aplicación.
- TariffItem: código, nivel HS/TIGIE, fracción, NICO, descripción, unidad, notas y vigencia.
- TariffMeasure: IGI/IGE, tasa, unidad, modalidad, país/origen, régimen, programa, cupo, vigencia y fundamento.
- NonTariffMeasure: tipo RRNA, producto/fracción, país, dependencia, etapa, requisito, excepción, vigencia y fundamento.
- OriginRule: tratado, parte, regla, fracción/HS, criterio, procedimiento, tolerancia y vigencia.
- TradeProgram: IMMEX/PROSEC/Drawback, elegibilidad, beneficio, condición, exclusión y vigencia.
- Quota: mercancía, país, volumen, asignación, periodo, procedimiento y fuente.
- Procedure: trámite, autoridad, requisitos, formato, plazo, costo oficial, canal, fundamento y versión.
- TradeStatistic: periodo, flujo, producto, país, valor, volumen, unidad, metodología y revisión.
- ClassificationDecision: mercancía, fracción/NICO propuesto, fundamento, alcance, fecha y estatus; nunca presentarlo como resolución oficial si no lo es.
- ReviewDecision: revisor, alcance, decisión, fecha, fingerprint, evidencia y conflicto declarado.
- Certification: baseline, inputs, outputs, hashes, coverage, policy, firma/attestation y resultado.

Relaciones tipadas: amends, repeals, replaces, implements, interprets, references, derived_from, applies_to, has_exception, has_effective_period, supersedes, correlates_to, requires_procedure, governed_by_treaty. Cada relación conserva evidencia, locator, vigencia, certeza y estado de revisión.

## 7. Tiempo: dos relojes

Conservar valid time (cuándo aplica jurídicamente/operativamente) y transaction/observation time (cuándo la plataforma lo recibió, verificó o corrigió).

Campos: published_at, effective_from, effective_to, observed_at, captured_at, superseded_at, as_of_date y timezone. Usar intervalos semiabiertos [effective_from, effective_to). Nunca inferir entrada en vigor por fecha de publicación: transitorios y reglas especiales prevalecen.

Permitir tres preguntas diferentes: qué se publicó, qué sabía la plataforma en una fecha y qué era aplicable a una operación en otra fecha.

## 8. Experiencia de usuario

### Navegación
1. Normativa
2. TIGIE y NICO
3. Regulaciones no arancelarias
4. Tratados y origen
5. Programas y regímenes
6. Aduanas y procedimientos
7. Estadísticas de comercio
8. Cambios recientes
9. API y descargas

### Página de instrumento
Identificador, título, autoridad, tipo, estado, fuente oficial, original, versiones, diferencias, timeline, artículos/transitorios con anchors estables, efectos aplicados/no aplicados, instrumentos relacionados, materias/fracciones afectadas, cobertura, advertencias y descargas JSON/XML.

### Página de fracción/NICO
Código y descripción por vigencia; IGI/IGE y preferencias por origen, régimen y fundamento; RRNA, NOM, permisos, avisos, cuotas compensatorias, cupos y excepciones; reglas de origen por tratado; programas; correlaciones históricas; estadísticas; evidencia por campo y advertencias de cobertura/conflicto.

### Buscador
Búsqueda exacta por fracción/NICO, título, instrumento, artículo, edición DOF, dependencia, país, tratado, fecha, programa, NOM, permiso y tipo de medida. Filtros por vigente a fecha, publicado en rango, fuente y estado de revisión.

## 9. API y formatos

OpenAPI-first y contratos versionados. Rutas objetivo:
- GET /v1/sources
- GET /v1/instruments
- GET /v1/instruments/{instrument_id}
- GET /v1/instruments/{instrument_id}/versions
- GET /v1/instruments/{instrument_id}/effects
- GET /v1/provisions/{provision_id}
- GET /v1/tariff/items/{code}?as_of=YYYY-MM-DD
- GET /v1/tariff/items/{code}/measures
- GET /v1/non-tariff-measures?code=&country=&as_of=
- GET /v1/origin-rules?agreement=&code=&as_of=
- GET /v1/programs
- GET /v1/procedures
- GET /v1/trade-statistics
- GET /v1/changes?since=&domain=
- GET /v1/coverage
- GET /v1/certifications/{id}
- GET /v1/health

Formatos: HTML accesible, JSON, XML con perfil mexicano, Akoma Ntoso cuando el mapeo sea fiel, CSV, Parquet para bulk, PDF solo como representación y JSON-LD/RDF opcional. Toda respuesta relevante incluye source_refs, as_of, observed_at, coverage_status y warnings. Health técnico nunca implica certificación jurídica.

## 10. Arquitectura técnica de bajo costo

Fuente de verdad: originales direccionados por SHA-256, ledger append-only, snapshots, datasets reproducibles Parquet/JSON/CSV, catálogo de fuentes y schemas en Git, releases inmutables e índices reconstruibles.

Procesamiento inicial:
- GitHub Actions programado y por evento.
- Jobs pequeños, idempotentes y de privilegios mínimos.
- Descarga incremental, ETag/Last-Modified cuando exista, cache y rate limits.
- Python para parsers y pipelines; DuckDB para procesamiento offline.
- SQLite/archivos versionados para metadatos pequeños si hace falta.
- Índice estático para búsqueda moderada; escalar solo con métricas.
- Frontend estático y API serverless solo donde sea necesario.

No agregar inicialmente Kafka, Redis, Temporal, Airflow, Dagster, Prefect, base de datos always-on, OCR/LLM comercial por ciclo, ni scraping headless si existe feed/API/descarga oficial. Medir bytes/mes, ejecuciones, minutos Actions, tamaño de índices, latencia, tasa de fallos y revisión humana antes de pagar infraestructura.

## 11. Ingesta y fallbacks

Prioridad: API/feed oficial; descarga oficial estructurada; HTML oficial con parser determinista; PDF digital; OCR local para escaneos con revisión. Fuentes secundarias solo descubren o corroboran, nunca reemplazan evidencia primaria cuando se exige publicación oficial.

- 429/5xx/timeout: Retry-After, backoff con jitter, circuit breaker y máximo de intentos.
- 404: verificar cambio de URL/identificador; conservar captura previa.
- HTML/schema distinto: SCHEMA_DRIFT, cuarentena y fixture; nunca no_change.
- Fuente caída: conservar última versión verificada, marcar STALE y exponer fecha de corte.
- Índices discrepantes: conservar ambas capturas y abrir conflicto.
- PDF/layout nuevo: UNKNOWN_LAYOUT y revisión; no adivinar tablas.
- Operación no soportada: BLOCKED_UNKNOWN; no aplicar parcialmente.
- Artifact expirado: restaurar evidencia durable; si falta, recapturar y comparar hash.
- Runner interrumpido: reanudar desde checkpoint y outbox idempotente.
- Canary/publicación fallida: detener promoción y conservar última release verificada.
- Notificación fallida: conservar incidente y reintentar aviso por separado.
- Sin fallback verificable: bloquear el flujo afectado.

## 12. Pipelines y gobierno

Separar discover, capture, parse, reconcile, review, replay, certify, publish y monitor. Captura/parseo sin permisos de escritura/publicación; writer del ledger aislado; revisión jurídica atribuida a una identidad y alcance; gate común para built, no_change, Pages, API y promoción.

## 13. Cobertura visible

Estados:
- CURRENT_VERIFIED: inventario y captura verificados hasta fecha declarada.
- CURRENT_PARTIAL: cobertura parcial con gaps listados.
- STALE: no hay actualización en ventana esperada.
- DEGRADED: fuente/parser con fallos.
- UNKNOWN: cobertura o autoridad no demostrada.
- NOT_IN_SCOPE: exclusión documentada.

No mostrar un único "actualizado" para todo el sitio. Cada dominio/dataset declara corte y cobertura.

Objetivos de ingeniería:
- 100% de filas publicadas con locator y provenance.
- 100% de instrumentos detectados contabilizados.
- 0 instrumentos UNKNOWN aplicados automáticamente.
- 0 releases sin manifest verificable.
- 0 fuentes secundarias presentadas como primarias.
- 100% endpoints con as_of y frescura.
- Restore demostrado en runner limpio.
- Publicación bloqueada si un predicado crítico es unknown.

## 14. Fases

0. Inventario de datasets, parsers, fuentes, workflows, endpoints y consumidores; mapear cada campo a fuente/autoridad/fecha; revisar licencias.
1. Núcleo legislativo: catálogo de fuentes, IDs estables, captura durable, versiones, diffs, efectos, timeline y API.
2. Núcleo arancelario: TIGIE/NICO temporal, IGI/IGE, notas, unidades, reglas, correlaciones y páginas de fracción.
3. RRNA/tratados/operación: NOM, permisos, cupos, cuotas, origen, preferencias, IMMEX/PROSEC/Drawback, trámites y regímenes.
4. Estadística: INEGI/Banxico/SE, Parquet, metodología, revisiones y series.
5. Certificación: revisión autenticada, replay independiente, certificado, gate universal y rollback.
6. Plataforma pública: navegación, búsqueda, feeds, API, bulk downloads y cobertura visible.

Cada fase requiere pruebas y criterios de salida; página o endpoint no equivalen a cobertura completa.

## 15. Criterios de éxito

- Consultar original y versiones por fecha.
- Ver efectos y relaciones con evidencia exacta.
- Consultar TIGIE/NICO, aranceles y medidas por fecha, país, régimen y programa.
- Encontrar RRNA, origen, cupos, permisos y NOM con fundamento.
- Consultar estadísticas sin confundirlas con derecho vigente.
- Consumir API/feeds/bulk y reproducir respuestas por hashes y fecha de corte.
- Identificar gaps, retrasos, conflictos y contenido no revisado.
- Fallos parciales no destruyen última versión válida.
- Pipelines y fallbacks reproducibles.
- Costos medidos y límites definidos.

## 16. Fuentes técnicas y mexicanas

- The National Archives Legislation API/OpenAPI: https://www.legislation.gov.uk/openapi
- XML, versiones y efectos: https://www.legislation.gov.uk/developer/formats/xml
- Legislation data documentation: https://github.com/legislation/data-documentation
- OASIS LegalDocML/Akoma Ntoso: https://www.oasis-open.org/committees/tc_home.php?wg_abbrev=legaldocml
- Lex API: https://github.com/i-dot-ai/lex
- SNICE: https://www.snice.gob.mx/cs/avi/snice/home.html
- LIGIE/TIGIE: https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html
- SIAVI Data: https://www.snice.gob.mx/cs/avi/snice/hce.siavi.data.html
- SIAVI clásico y nota de discontinuación: https://www.snice.gob.mx/cs/avi/snice/hce.siavi.html
- Fuentes estadísticas SNICE: https://www.snice.gob.mx/cs/avi/snice/fuentesestadisticas.html
- Tratados y acuerdos de México: https://www.gob.mx/se/acciones-y-programas/comercio-exterior-paises-con-tratados-y-acuerdos-firmados-con-mexico

La lista es un inventario inicial. Cada conector requiere validación de documentación, licencias, acceso, cobertura y pruebas antes de automatizarlo.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Brecha de implementación: plataforma nacional de comercio exterior](implementation-gap-analysis.md)
