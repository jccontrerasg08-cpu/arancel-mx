# arancel-mx: plataforma nacional de comercio exterior

> **Objetivo:** construir una infraestructura pública, abierta, versionada y reproducible para consultar el marco jurídico y los datos oficiales del comercio exterior de México, tomando como referencia funcional a legislation.gov.uk, pero adaptando el modelo a la estructura institucional, documental y operativa mexicana.

**Fecha de línea base:** 2026-12-19.  
**Estado:** especificación objetivo y plan de ingeniería. Los documentos no significan que las capacidades estén implementadas, que la cobertura sea exhaustiva o que el contenido constituya asesoría jurídica.

## Lectura ejecutiva

arancel-mx debe evolucionar desde su núcleo actual de datos LIGIE/NICO hacia una plataforma con cuatro capas coordinadas:

1. **Registro documental:** qué publicó cada autoridad, dónde, cuándo y con qué evidencia.
2. **Corpus jurídico temporal:** instrumentos, versiones, disposiciones, transitorios y efectos jurídicos.
3. **Datos operativos de comercio exterior:** fracciones, NICO, aranceles, RRNA, NOM, origen, cupos, programas, procedimientos y estadísticas.
4. **Distribución pública:** páginas legibles, API estable, feeds, descargas masivas, SDK y trazabilidad.

La regla central es que **ninguna salida derivada puede aparentar mayor certeza o cobertura que la evidencia que la respalda**. La ausencia de un registro no prueba la ausencia de una obligación. Una captura válida no demuestra extracción completa. Un hash válido no demuestra corrección jurídica. Una compilación correcta no equivale a una certificación legal.

## Mapa de documentos

| Documento | Pregunta que resuelve |
|---|---|
| [00. Carta de producto y alcance](00-product-charter-and-scope.md) | Qué producto estamos construyendo, para quién, qué incluye y qué no. |
| [01. Arquitectura de sistema](01-system-architecture.md) | Cómo se conectan las capas, componentes, flujos y límites de confianza. |
| [02. Modelo de dominio y tiempo](02-domain-model-and-temporal.md) | Qué entidades existen, cómo se relacionan y cómo se consulta la vigencia. |
| [03. Registro nacional de fuentes](03-source-registry-v2.md) | Cómo se registra autoridad, cobertura, licencias, captura y fallback por fuente. |
| [04. Ingesta y certificación jurídica](04-legal-ingestion-replay-certification.md) | Cómo pasar de una publicación oficial a una proyección verificable sin inventar efectos. |
| [05. API, búsqueda y experiencia](05-api-search-and-ux.md) | Cómo se presentan y distribuyen los datos sin ocultar incertidumbre. |
| [06. Automatización, seguridad y operación](06-automation-security-sre.md) | Cómo mantenerlo durable, seguro y barato. |
| [07. Roadmap, aceptación y gobierno](07-roadmap-acceptance-governance.md) | Qué se construye primero, cómo se acepta y quién puede promover cambios. |
| [08. Referencias y comparables](08-reference-register-and-benchmarks.md) | Fuentes oficiales mexicanas, estándares internacionales y patrones reutilizables. |
| [Análisis inicial de brechas](implementation-gap-analysis.md) | Qué existe hoy en el repositorio y qué falta. |
| [Arquitectura nacional inicial](mexico-foreign-trade-legislation-platform.md) | Visión, comparables internacionales y alcance por dominio. |

## Línea base observada en el repositorio

La línea base debe entenderse como una fotografía del código y documentación de `main` inspeccionada el 2026-12-19, no como una auditoría de todos los despliegues externos.

| Superficie | Estado observado |
|---|---|
| Paquete Python | `arancel-mx` 0.4.1 en `pyproject.toml`, Python >=3.11. |
| Dataset | Pipeline LIGIE/NICO, DuckDB y exportaciones; releases de datos separadas de la versión del paquete. |
| Fuentes operativas | `src/arancel_mx/sources/source_registry.json`, con roles de fuente, hosts y familias. |
| Ledger arancelario | `src/arancel_mx/sources/legal_instruments.json`, especializado en instrumentos de tasas LIGIE. |
| Referencias de comercio exterior | `docs/research/external-trade-coverage-map.md` y `external-trade-source-catalog.json`. |
| API | Archivos JSON estáticos GET-only bajo `/data/v1`, descritos en README. |
| Pipeline programado | `.github/workflows/official-data-pipeline.yml`, con cuatro horarios cron y un trabajo de publicación condicionado. |
| Operaciones jurídicas | Existe un roadmap específico `docs/roadmap/legal-automation-02-legal-operations.md`; su estado declarado es propuesta, no implementación completa. |
| Certificación | Hay integridad de bundle, hashes y procedencia; no asumir que equivalen a certificación jurídica integral. |

## Principios no negociables

- DOF es el registro de publicación jurídica federal; SNICE y otras autoridades aportan datasets, consolidaciones, índices y referencias con roles específicos. Ninguna fuente gana autoridad universal.
- Preservar bytes originales, URL, fecha de captura, headers relevantes, hash y localizador.
- Separar fecha de publicación, fecha de entrada en vigor, intervalo de vigencia y fecha en que el sistema observó el documento.
- No reemplazar el texto original por un PDF consolidado o una hoja de cálculo.
- No convertir propuestas, solicitudes o proyectos en derecho vigente.
- No convertir OCR, inferencia de LLM o coincidencia textual en una operación jurídica aprobada.
- Las ambigüedades y formatos no soportados deben quedar en cuarentena, no resolverse por heurística silenciosa.
- Mantener la última release válida durante fallos de fuente o de pipeline.
- No procesar datos transaccionales, expedientes, credenciales, pedimentos ni información personal de VUCEM/SAT.
- Mantener la arquitectura GitHub-first y estática para los datos arancelarios y jurídicos. La función Vercel `/api/trade_balance` para series agregadas BIE de INEGI es una excepción acotada; no se debe convertir en backend de publicación ni fuente de verdad.

## Definición de éxito

El producto será exitoso cuando una persona pueda navegar desde una fracción o un instrumento hasta la publicación oficial que lo respalda, entender qué versión estaba vigente en una fecha, ver qué está confirmado y qué no, descargar los datos y reproducir el resultado con artefactos verificables.

La meta no es “tener todos los enlaces”. La meta es cobertura medible, trazable, temporal y revisable por dominio.

## Estado de implementación y límites de confianza

Este capítulo describe el diseño y/o el área técnica correspondiente; no debe interpretarse como evidencia de que la cobertura nacional o la automatización jurídica estén completas. Para el estado verificable, los PRs y sus SHA, la separación entre el runtime LIGIE/NICO y el catálogo nacional propuesto, la cola de trabajo y los gates de publicación, consulta [CURRENT-STATUS.md](CURRENT-STATUS.md). Mantén la publicación jurídica deshabilitada hasta cumplir todos los criterios de certificación independiente. No activar fuentes, migrar el registro operativo ni promover datos a producción por inferencia.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [00. Carta de producto y alcance](00-product-charter-and-scope.md)
- [01. Arquitectura de sistema](01-system-architecture.md)
- [02. Modelo de dominio y temporalidad](02-domain-model-and-temporal.md)
