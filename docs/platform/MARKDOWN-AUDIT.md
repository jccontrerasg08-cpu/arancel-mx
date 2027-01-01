# Auditoría integral de documentación Markdown

**Fecha de revisión:** 2026-12-19 UTC  
**Rama de referencia auditada:** `main`  
**SHA de referencia:** `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`  
**Inventario:** 83 archivos Markdown

## Alcance y método

Se recorrió el árbol completo de GitHub y se inspeccionó el contenido Markdown de los 83 archivos detectados. El inventario se distribuye así:

| Ubicación | Archivos |
|---|---:|
| `docs/` | 70 |
| raíz del repositorio | 8 |
| `.cursor/skills/` | 4 |
| `.github/pull_request_template.md` | 1 |
| **Total** | **83** |

La revisión buscó coherencia entre producto actual y objetivo nacional, afirmaciones de cobertura, autoridad de fuentes, estado de propuestas, flujo real de Actions, permisos, publicación `built/no_change`, Pages, certificación jurídica, enlaces internos visibles, fechas y documentos históricos. Se hizo una segunda pasada de coherencia sobre las guías de consumo, compatibilidad, quickstart, retiro de `/v1`, ADRs y roadmap.

Este documento registra el resultado de la revisión documental. No sustituye una auditoría automatizada de cada enlace externo, una revisión jurídica ni la ejecución de pruebas de software.

## Hallazgos de alta prioridad

### 1. La ruta `no_change` no equivale a ausencia de publicación

El workflow real `.github/workflows/official-data-pipeline.yml` tiene jobs separados `build-and-verify`, `publish`, `pages` y `notify`.

- `publish` se omite cuando el resultado es `no_change`.
- `pages` puede ejecutarse tanto para `no_change` como para un `built` publicado correctamente.
- Por tanto, `no_change` significa que no se crea una nueva GitHub Release; no significa que no exista escritura en `gh-pages` ni materialización de la API estática.

Varios textos anteriores resumían `no_change` como «no publica» sin esta distinción. Se corrigieron los runbooks de arquitectura, release y configuración en esta rama.

### 2. Certificación técnica no equivale a certificación jurídica

`certify_bundle()`, los checksums, el manifest y la attestation SLSA validan propiedades técnicas del bundle y su procedencia. No demuestran por sí solos:
- universo completo de instrumentos jurídicos;
- extracción atómica de artículos, tablas, anexos y transitorios;
- revisión jurídica independiente y autenticada;
- replay independiente y reconciliación semántica completa;
- certificación jurídica nacional ni interpretación correcta de cada efecto.

La automatización de publicación jurídica nacional permanece bloqueada. El trabajo shadow de PR #429 no es una autorización de publicación y todavía no satisface la fase de certificación.

### 3. El job de Pages estaba descrito dentro de `publish`

La documentación de arquitectura atribuía a `publish` permisos y pasos que pertenecen al job separado `pages`. Se corrigió la descripción y se separaron sus permisos en el runbook de configuración de GitHub.

### 4. Índice documental defectuoso y duplicado

`docs/README.md` tenía dos filas de tabla separadas por los caracteres literales `\n`, además de secciones duplicadas de plataforma nacional y un enlace de contrato que no era portable entre PRs. Se reparó el salto de línea, se consolidó el bloque de plataforma y se enlazó PR #433 como propuesta en revisión.

### 5. Fuente externa confundida con integración propia

`docs/official-source-roles.md` podía sugerir que el proyecto recuperaba directamente registros de VUCEM. Se aclaró que VUCEM es una herramienta oficial externa para contrastar y que la mención de una fuente en documentación no prueba que exista un conector o sincronización.

### 6. Duplicación y permisos mal agrupados

`docs/operations/github-settings.md` repetía una oración sobre los checks de CI y atribuía `pages: write` al job `publish`. Se corrigieron ambas cosas y se aclaró que los permisos de GitHub no son certificación jurídica.

## Archivos corregidos en esta rama

| Archivo | Corrección |
|---|---|
| `README.md` | Explica producto actual LIGIE/NICO frente al objetivo nacional y el límite de certificación. |
| `README.en.md` | Equivalente en inglés. |
| `docs/README.md` | Reparación de tabla, eliminación de duplicados y navegación al estado/auditoría/plataforma. |
| `docs/architecture.md` | Jobs reales, permisos, Pages, límite de certificación jurídica y excepción Vercel `/api/trade_balance`. |
| `docs/external-consumption.md` | Retiro real de `/v1` en Vercel y distinción con FastAPI local y `/api/trade_balance`. |
| `docs/compatibility.md` | Retiro de `/v1` alojado en Vercel completado; API FastAPI local preservada. |
| `docs/consumer-quickstart.md` | Instrucciones de migración actualizadas al retiro ya completado. |
| `docs/operations/v1-sunset.md` | Checklist externo marcado como no verificado; se advierte sobre borrado irreversible de Neon. |
| `docs/decisions/0001-vigilancia-dof-sidof.md` y `0002-arquitectura-github-primero.md` | Contexto histórico preservado con notas de vigencia y excepciones actuales. |
| `docs/depth-program.md` | Línea histórica de arquitectura actualizada sin borrar su fecha original. |
| `docs/platform/README.md` | Excepción acotada de INEGI BIE en Vercel documentada.
| `docs/release-process.md` | Jobs reales, `no_change`, Pages y alcance técnico de `certify_bundle()`. |
| `docs/sources.md` | Alcance del registro LIGIE/NICO y límites de reconciliación. |
| `docs/source-history.md` | Distingue historial de releases de certificación jurídica independiente. |
| `docs/official-source-roles.md` | Aclara que VUCEM no es un conector propio. |
| `docs/operations/github-settings.md` | Elimina duplicado y corrige separación de permisos. |
| `docs/project-overview.md` | Distingue capacidades actuales y objetivo nacional. |
| `docs/roadmap/legal-automation-04-certification.md` | Refleja que existe trabajo shadow parcial en PR #429, pero la certificación y publicación siguen bloqueadas. |
| `docs/research/external-trade-coverage-map.md` | Aclara que el mapa es de fuentes y referencias, no prueba de integración. |
| `docs/research/trade-hub.md` | Separa navegación/orientación de cobertura de datos integrada. |

## Documentos revisados que deben conservar su carácter histórico

No deben reescribirse como si fueran estado actual:
- decisiones ADR 0001–0005;
- auditoría NotebookLM de 2026-11-21, inventario y RFCs 01–12;
- mapa/inventario de instrumentos LIGIE con su release de referencia;
- planes y especificaciones D4 fechados;
- changelog y documentos de sunset/deprecación;
- skills Ponytail, plantilla de PR, checklist de open source y políticas de contribución.

Cuando se reutilicen, el agente debe respetar su fecha de corte y comprobar el estado actual en `CURRENT-STATUS.md`.

## Documentos cuyo alcance ya es explícitamente acotado

- `docs/production-certification.md`: certifica fronteras de escritura aisladas de GitHub, no interpretación jurídica.
- `docs/monitor-dof.md`: describe el monitor horario de descubrimiento; la vigilancia no aplica efectos legales ni publica por sí sola.
- `docs/research/dof-triage-consumer-contract.md`: señal de investigación suplementaria sin efectos de producción.
- RFCs NotebookLM: propuestas documentales y contratos sugeridos, no funcionalidades implementadas.
- `docs/research/treaty-preferences-spike.md`: esquema de investigación no implementado.

## Pendientes de documentación/verificación

1. Ejecutar un comprobador de enlaces relativos sobre el árbol completo, distinguiendo archivos, directorios e IDs de heading.
2. Ejecutar validación de Markdown/lint sobre todos los 83 archivos con las reglas reales del repositorio.
3. Reconciliar claims operativos de cada documento con el workflow y código fuente tras cualquier cambio.
4. Añadir un control CI para detectar links locales rotos, tablas con escapes literales `\n` y encabezados duplicados en índices.
5. Revisar fechas y URLs externas en los mapas de fuentes antes de activar cada colección.
6. Actualizar `CURRENT-STATUS.md`, `WORK-QUEUE.md` y `AI-HANDOFF.md` al cambiar SHA, PR o estado CI.

## Regla para futuras ediciones

Los documentos operativos deben describir el comportamiento observado del código actual. Las arquitecturas objetivo, RFCs y mapas de investigación deben etiquetarse como propuesta o referencia. No declarar «completo», «nacional», «legalmente certificado», «automático» o «vigente» sin evidencia directa y proporcional.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Guía de estilo de la documentación](../documentation-style.md)
