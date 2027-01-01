# Brecha de implementación: plataforma nacional de comercio exterior

**Estado:** diagnóstico técnico inicial basado en el árbol de `main` inspeccionado el 2026-12-19. No certifica vigencia jurídica ni cobertura completa.

Este documento convierte la arquitectura objetivo en una secuencia de trabajo verificable. Distingue lo que ya existe, lo que sólo es referencia y lo que aún debe construirse. Evita duplicar componentes o introducir infraestructura antes de demostrar que hace falta.

## 1. Lo que ya existe

| Capacidad | Implementación existente | Estado real que debe preservarse |
|---|---|---|
| Dataset LIGIE/NICO | Pipeline Python, DuckDB, releases fechadas, manifest, checksums y evidencia de fuentes | Núcleo funcional del producto; no equivale a un corpus legislativo nacional. |
| Registro de fuentes del pipeline arancelario | `src/arancel_mx/sources/source_registry.json` + `registry.py` | Allowlist y clasificación de fuentes para datasets concretos. No es todavía un catálogo nacional de todos los instrumentos y autoridades. |
| Instrumentos de tasas LIGIE | `src/arancel_mx/sources/legal_instruments.json` | Ledger especializado para modificaciones arancelarias; no es un grafo general de efectos jurídicos. |
| Mapa público de materias relacionadas | `docs/research/external-trade-coverage-map.md` y `external-trade-source-catalog.json` | Referencias y límites de producto; no son ingesta estructurada ni requisitos aplicables calculados. |
| Notas nacionales y NOM | Exportación estática por capítulo en la API de datos | Cobertura acotada a los documentos/annexes incorporados y certificados en releases. |
| DOF/SIDOF | Descubrimiento, ledger y issues de revisión | Detectar una nota no equivale a extraer y clasificar todas sus operaciones jurídicas. |
| Certificación | Certificación de bundle, hashes, checksums y atestación de build | Integridad de artefactos no demuestra exhaustividad legal ni correcta aplicación de efectos. |
| API | JSON estático GET-only en `/data/v1` | Contrato de consumo del dataset actual, no API de instrumentos, versiones, efectos, RRNA o tratados. |
| Sitio | Frontend estático servido por Vercel | Debe seguir siendo una proyección de releases verificadas; no crear una segunda fuente de verdad. |

## 2. Brechas que bloquean el objetivo nacional

### G0. Gobierno de fuentes y autoridad
- Crear identificadores estables por organismo, fuente, colección y canal.
- Registrar autoridad por tipo de dato: publicación jurídica, texto consolidado, tarifa operativa, estadística, trámite o material informativo.
- Registrar licencia, términos, hosts, formatos, frecuencia, método de descubrimiento, retención, límites y fallback.
- Registrar cobertura esperada, última captura, última verificación y responsable de cada colección.
- No promover automáticamente una fuente secundaria a fuente primaria.

### G1. Captura documental durable
- Capturar bytes originales antes de extraer texto.
- Guardar URL solicitada/final, fecha, status HTTP, headers relevantes, MIME, tamaño y SHA-256.
- Mantener ledger append-only y almacenamiento direccionado por contenido.
- Diferenciar fallo de fuente, ausencia legítima, cambio de esquema y captura incompleta.
- Reproducir una captura desde artefactos archivados sin volver a consultar el sitio.

### G2. Corpus legislativo estructurado
- Identificar instrumento, publicación, versión, autoridad, jurisdicción, idioma y fechas.
- Extraer artículos, fracciones, incisos, tablas y transitorios con locators estables.
- Conservar vínculo a PDF/HTML oficial y hash del original.
- Añadir perfil mexicano AKN/FRBR sólo donde el mapeo sea fiel; no inventar estructura a partir de OCR.
- Distinguir texto original, consolidado editorial y proyección calculada.

### G3. Efectos jurídicos
- Modelar reforma, adición, derogación, abrogación, sustitución, corrección y entrada en vigor.
- Cada efecto debe identificar disposición afectada, disposición modificadora, locator, alcance, fecha y evidencia.
- Resolver transitorios y vigencias condicionadas sin asumir que publicación = entrada en vigor.
- Si una operación no se entiende o afecta parcialmente una tabla, dejarla pendiente y bloquear la proyección afectada.

### G4. Dominios de comercio exterior
- TIGIE/NICO: ampliar la línea temporal y relaciones entre nomenclaturas, notas, tasas y medidas.
- RRNA/NOM: modelar dependencia, etapa, mercancía, fracción/NICO, país, excepción, vigencia y fundamento.
- Tratados/origen: instrumentos, partes, reglas específicas, pruebas, acumulación y fechas.
- Cupos/remedios: volumen, asignación, país, medida, periodo y resolución.
- IMMEX/PROSEC/Drawback y regímenes: requisitos, elegibilidad, beneficios, límites y procedimientos.
- Trámites/VUCEM: sólo metadatos públicos; separar servicios transaccionales y datos personales.
- Estadística: series, unidad, metodología, revisiones y periodo; nunca presentarla como norma.

### G5. API y experiencia pública
- API OpenAPI versionada para fuentes, instrumentos, versiones, disposiciones, efectos, fracciones, medidas, origen, programas, trámites, estadísticas y cobertura.
- Páginas HTML con URL estable por instrumento, versión, artículo y fracción.
- Feeds de cambios, descargas masivas y exportaciones CSV/JSON/Parquet.
- Cada resultado debe declarar `as_of`, `observed_at`, fuente, cobertura y advertencias.
- No mostrar una respuesta vacía como prueba de que no existe una medida.

### G6. Certificación jurídica y publicación
- Inventario de operaciones detectadas y reconciliadas por instrumento.
- Revisión independiente autenticada y atribuida.
- Baseline fijado, replay independiente y comparación semántica.
- Certificado ligado criptográficamente a entradas, salidas, reglas, revisión y cobertura.
- Gate universal para `built`, `no_change`, Pages, API y promoción.
- Canarios, rollback, restauración y pruebas de fallo.
- La certificación técnica de un bundle existente no debe etiquetarse como certificación jurídica integral.

## 3. Contratos de datos mínimos

Todo objeto derivado debe incluir o referenciar:

- `id`: identificador estable y no reutilizable.
- `source_id` y `capture_id`: fuente y captura exactas.
- `source_locator`: URL y localizador dentro del documento.
- `original_sha256`: hash de los bytes originales.
- `extraction_version`: parser/schema que produjo el objeto.
- `published_at`, `effective_from`, `effective_to`: publicación y vigencia, cuando procedan.
- `observed_at`, `captured_at`: tiempo de observación y captura.
- `review_status`: estado de revisión explícito.
- `coverage_status`: cobertura conocida; nunca inferir `complete` de una consulta vacía.

Los intervalos de vigencia serán semiabiertos `[effective_from, effective_to)`. Las fechas desconocidas permanecen nulas y visibles, no se rellenan por heurística.

## 4. Secuencia de entrega y criterios de aceptación

| Fase | Entrega | Aceptación verificable |
|---|---|---|
| A. Inventario | Crosswalk de módulos, fuentes, datasets, workflows, endpoints y consumidores | Cada superficie existente tiene dueño, contrato, autoridad y estado; sin duplicar el registro arancelario. |
| B. Source registry v2 | Catálogo nacional separado del registro de ingesta LIGIE/NICO | Schema validado, IDs únicos, URLs HTTPS, roles explícitos y fixtures de cada fuente. |
| C. Captura durable | Artefactos originales, ledger, hash y replay offline | Una captura se restaura en runner limpio y produce el mismo digest. |
| D. Corpus legal mínimo | DOF → instrumento → versión → disposiciones | Fixtures de publicación, PDF/HTML, transitorios, corrección y documento no parseable; errores quedan en cuarentena. |
| E. Efectos jurídicos | Operaciones tipadas y grafo temporal | Tests de reforma, derogación, sustitución, vigencia futura y efecto ambiguo; ninguna ambigüedad se aplica. |
| F. Primer dominio ampliado | Un dominio acotado (por ejemplo, acuerdos RRNA/NOM) de extremo a extremo | Fuente primaria, cobertura enumerada, filas con locator, replay y consulta `as_of`. |
| G. API y UI | Endpoints y páginas basados en objetos certificados | Contratos OpenAPI, pruebas de compatibilidad y advertencias de cobertura visibles. |
| H. Certificación | Revisión independiente, replay y gate común | Un caso positivo y todos los escenarios negativos bloquean/publican según política; evidencia durable. |
| I. Expansión nacional | Tratados, programas, cupos, procedimientos y estadísticas | Cada dominio supera los mismos criterios; no se declara cobertura nacional por sumar enlaces. |

## 5. Restricciones operativas

1. Mantener GitHub Actions + artefactos/release como cómputo y almacenamiento inicial; medir antes de añadir base de datos permanente.
2. No desplegar Kafka, Redis, Airflow, Temporal ni OCR/LLM comercial por defecto.
3. Los conectores deben ser idempotentes, con límites de bytes, timeout, backoff y allowlist.
4. Captura y parseo de documentos no confiables corren sin permisos de escritura/publicación.
5. Separar permisos de captura, revisión, certificación y publicación.
6. Mantener la última release válida aunque una fuente falle.
7. Ninguna tarea de este roadmap autoriza publicar cambios jurídicos sin cumplir los gates y la revisión exigida.

## 6. Próximo vertical slice recomendado

Implementar primero **Source Registry v2 + validación offline**, reutilizando los registros existentes sin cambiar su significado:

1. Definir schema versionado para fuentes y colecciones nacionales.
2. Migrar el mapa de cobertura y el catálogo externo a referencias por ID, preservando su estado de referencia.
3. Mantener `source_registry.json` como registro operativo del pipeline LIGIE hasta que exista una migración compatible.
4. Añadir tests para IDs duplicados, URL no HTTPS, host no permitido, rol de autoridad contradictorio, fecha inválida y fuente sin política de actualización.
5. Publicar un reporte de cobertura del catálogo, sin conectar aún las fuentes nuevas al pipeline de release.

Este primer slice crea el inventario nacional sin introducir scraping ni cambiar los datos que hoy consumen los usuarios. Después se puede incorporar una fuente por vez, con evidencia y pruebas específicas.


## Actualización de frescura de fuentes (2026-12-19)

La revisión del índice oficial del SAT encontró publicaciones RGCE posteriores a la fecha de verificación registrada en el catálogo existente: 3a modificación RGCE 2026 (2026-11-23), 4a modificación RGCE 2026 (2026-12-07) y segunda modificación al Anexo 2 (2026-12-07). El catálogo existente indicaba revisión del índice el 2026-11-21. Esto confirma una brecha de frescura en la metadata, no una extracción ya completada. Debe abrirse un trabajo de captura DOF, reconciliación de transitorios/anexos y revisión antes de actualizar cualquier dato publicado. Referencia: https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce2026.html.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
- [Estado de la automatización jurídica (2027-01-01)](../roadmap/legal-automation-status.md)
