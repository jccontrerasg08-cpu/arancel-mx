# Estado operativo y de implementación

**Corte vigente:** 2026-12-30 UTC. `main` = `8443fef515d94d438a6e6b6fa8d41f9466d1c893` (squash de #567).
**Repositorio:** [jccontrerasg08-cpu/arancel-mx](https://github.com/jccontrerasg08-cpu/arancel-mx)

Este corte reemplaza como estado operativo el corte histórico del 2026-12-20 que sigue más abajo. Ese texto se conserva como registro; no describe `main` actual.

## Corte 2026-12-30

- Producción: Vercel `/data/v1/meta.json` y Pages `/v1/meta.json` sirven `data-2026.12.30`. `release_manifest_sha256` = `13b5d972fcf486daf6f58284f198cef4a3d3ba8c8d647dbd06ae7654984804a3`. `release_duckdb_sha256` = `f75bb754ebb0c3cb8f8bf2f43b88e801875469a09ebb690126b12eb80cee0b8a`. Ambos coinciden con los assets de la release. `legal_certification.status` = `not_certified`.
- La release `data-2026.12.30` apunta a `39ec83e182591eab19daf979f58acc5b7b297ef3`, anterior a `main`. El pipeline programado [52763971073](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52763971073) terminó bien. El anterior, [52699648559](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52699648559), falló por HTTP 504 de `dof.gob.mx`.
- PRs abiertos al corte: draft #564, draft #560, Dependabot #540 (`browser-smoke` exige assets generados desde el lockfile). #568 es este corte documental.
- #565 y #567 quedaron fusionados. El propietario cerró #415 al fusionar #565. Los criterios de la issue siguen sin marcarse como cumplidos en su cuerpo. La publicación jurídica automática sigue bloqueada: el pipeline oficial no consume el verificador de instrumento. #567 bloquea un transitorio no interpretado; no lo interpreta.
- Siguiente trabajo seguro: no cablear la compuerta de publicación. Quedan autorización del firmante, revocación, tiempo de firma independiente, extractores de clases no soportadas, interpretación del transitorio, snapshots del dataset completo, revisión jurídica independiente y autorización de release.

**Corte histórico:** 2026-12-20 UTC (estado de PRs, automatización y producción); la auditoría Markdown de la sección 9 conserva su corte del 2026-12-19
**Baseline histórico:** `main` = `52b45d8d8f57013aca343d30559099f32caef752` (#441)

Este documento es la fuente de verdad documental para distinguir el producto operativo actual del objetivo de plataforma nacional. Es una fotografía fechada: cada agente debe refrescar GitHub, ramas, PRs, checks y fuentes antes de actuar.

## 1. Producto operativo frente al objetivo

**Operativo hoy:** paquete y dataset técnico centrados en LIGIE/NICO, pipeline de datos, DuckDB/CSV/JSON, CLI/SDK, API estática y hub web. Vercel conserva además una función separada y acotada `/api/trade_balance` para las series agregadas BIE de INEGI; no es la API arancelaria ni modifica releases. La cobertura, frescura y release servida deben comprobarse por separado en la metadata y los artefactos publicados.

**Objetivo de evolución:** plataforma nacional, versionada, temporal, trazable y reproducible para legislación y comercio exterior mexicano, con corpus de instrumentos DOF, TIGIE/NICO, RRNA/NOM, tratados/origen, programas, procedimientos públicos, aduanas y estadísticas oficiales.

El segundo punto es una dirección de producto, no una afirmación de que ya exista cobertura nacional completa. Los mapas de fuentes y documentos de diseño son planes y registros de investigación hasta que exista evidencia de captura, universo, extracción, revisión y cobertura.

## 2. Estado de PRs observado

Al corte no hay PRs abiertos. Todo lo que estaba en draft al 2026-12-19 se integró por squash el 2026-12-20, con CI verde en el SHA final y con autorización explícita del propietario para fusionar trabajo verificado. El detalle de cada PR, su SHA en `main` y la evidencia está en [WORK-QUEUE.md](WORK-QUEUE.md).

| PR | Integración en `main` | Alcance y límite |
|---|---|---|
| [#429](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/429) | `74692d6` | Replay/reconciliación legal en shadow mode. `publishable` y `release_gate_passed` siguen fijos en `false`; no habilita publicación legal. |
| [#431](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/431) | `7d5e1fd` | Diseño de plataforma nacional y auditoría Markdown; sin cambios de runtime. |
| [#432](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/432) | `fc269a3` | Handoff portable, cola y bitácora (ahora en `main`). |
| [#433](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/433) | `b6a58a0` | Contrato aislado Source Registry v2; no conectado al runtime. |
| [#440](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/440), [#441](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/441) | `bd71a3e`, `52b45d8` | Estado del roadmap legal tras #429; disposición explícita `no_change` para instrumentos revisados sin operaciones (solo shadow). |

Verificación en producción tras la primera corrida programada posterior (pipeline `50621247050`, 2026-12-20): release `data-2026.12.20` publicada; `meta.json` expone `release_manifest_sha256` y `release_duckdb_sha256`; los canarios encadenados y `pypi-freshness` (incluida la paridad de hashes PyPI/Vercel) pasaron; el vigilante de automatización corre en su horario sin abrir alertas. Un estado verde es técnico: no certifica vigencia jurídica.

## 3. Source Registry v2: separación obligatoria

El registro actual `src/arancel_mx/sources/source_registry.json` y su loader `src/arancel_mx/sources/registry.py` siguen siendo el contrato operativo especializado del pipeline LIGIE/NICO.

La propuesta Source Registry v2 es un catálogo nacional separado. PR #433 (integrado como `b6a58a0`, sin conexión al runtime) agregó:
- `schemas/source-registry-v2.schema.json`
- `scripts/validate_source_registry_v2.py`
- `tests/test_source_registry_v2.py`
- `docs/source-registry-v2-contract.md`

No sustituir, ampliar ni migrar el registro operativo; no activar conectores ni fuentes nuevas; no cambiar datasets, pipelines, API o publicación como efecto colateral. Antes de una migración se requieren inventario de productores/consumidores, fixtures oficiales verificados, paridad schema/validador, adaptador de compatibilidad y pruebas de regresión.

## 4. Regla de autoridad y evidencia

- DOF es la publicación jurídica primaria para instrumentos federales publicados en el Diario Oficial.
- Cámara de Diputados, SNICE, SAT, ANAM, VUCEM, INEGI, Banco de México y autoridades sectoriales pueden cumplir roles complementarios distintos: texto consolidado, datos operativos, procedimientos, estadísticas, descubrimiento o corroboración.
- El rol de cada fuente debe declararse por colección y propósito. Un portal de consulta, índice, catálogo o fuente secundaria no sustituye el instrumento oficial.
- Capturar bytes originales y metadatos antes de parsear. Conservar URL final, fecha, MIME, tamaño, hash, locator y términos de uso.
- OCR, LLM y heurísticas pueden ayudar a detectar o extraer candidatos, pero nunca son autoridad jurídica ni aplican efectos por sí solos.
- Formatos desconocidos, anexos incompletos, transitorios ambiguos, conflictos y operaciones no soportadas van a cuarentena; bloquean la proyección afectada.

## 5. Publicación jurídica: bloqueada hasta certificación completa

La publicación jurídica automática debe permanecer deshabilitada. Ni `built`, ni `no_change`, ni un checksum, ni una ejecución exitosa de CI equivalen a certificación legal.

No habilitar promoción a Pages, API, release o dataset jurídico hasta demostrar conjuntamente:
1. Universo de instrumentos y baseline aprobados, con ledger durable de descubrimiento/captura.
2. Inventario atómico por instrumento y extracción completa de texto, tablas, anexos, NICO, transitorios, correcciones, temporalidad y clases de operación aplicables.
3. Revisión jurídica independiente, autenticada, atribuida y ligada al alcance exacto.
4. Replay independiente en entorno limpio desde inputs fijados.
5. Reconciliación semántica contra proyecciones de referencia independientes.
6. Certificado vinculado por procedencia a inputs, hashes, código, reglas, revisión y outputs.
7. Gates comunes fail-closed para `built`, `no_change`, materialización Pages, API, release y promoción.
8. Pruebas negativas y de inyección de fallos, canary, rollback y recuperación demostrada.
9. Autorización explícita de producción.

Un hash demuestra integridad de bytes, no exhaustividad, vigencia ni interpretación jurídica. Una lista de índices demuestra descubrimiento, no extracción íntegra.

## 6. Cola de implementación

- **P0:** inventario completo de productores/consumidores, workflows, endpoints, datasets, artefactos y tests; caracterizar el registro operativo.
- **P1:** cerrar contrato Source Registry v2, paridad schema/validador, fixtures oficiales, inventario verificable y adaptador sin alterar runtime.
- **P2:** captura durable direccionada por contenido, ledger append-only e idempotencia.
- **P3:** corpus DOF por instrumento/publicación/versión/provisión, con locators y contabilidad de cobertura.
- **P4:** efectos jurídicos tipados y modelo bitemporal.
- **P5-P9:** slices verticales medibles de RRNA/NOM, tratados/origen, programas/procedimientos, API/búsqueda y estadísticas separadas del derecho.
- **P10:** certificación independiente y gates universales.
- **P11:** expansión nacional colección por colección, con cobertura declarada.

No declarar una fase completa por tener documentación, endpoints o un catálogo de fuentes.

## 7. Seguridad operativa y automatización

- Una sola integración activa por vez; reutilizar los PRs existentes y evitar abrir más ramas concurrentes.
- PRs de diseño/contrato permanecen draft hasta revisión y evidencia.
- No merge, release, deploy, publicación legal, activación de fuente, cambio de secretos/permisos/infraestructura ni modificación de datos de producción sin autorización explícita.
- Mantener la última versión verificada si una fuente falla; nunca convertir fallo, ausencia de evidencia o schema drift en `no_change`.
- El task externo “Operación de arancel-mx” conserva una configuración horaria antigua. El intento de actualizar su prompt fue rechazado por la restricción de frecuencia del plan; no afirmar que opera con este protocolo. GitHub Actions programa pipelines de repositorio, no un agente autónomo de programación.

## 8. Protocolo obligatorio para la siguiente IA

1. Leer este documento, `docs/platform/README.md`, `AGENTS.md` y el capítulo de arquitectura pertinente. La cola y el handoff portable están en `main`: [WORK-QUEUE.md](WORK-QUEUE.md), [AI-HANDOFF.md](AI-HANDOFF.md) y la bitácora append-only [automation-log.md](automation-log.md).
2. Consultar estado actual de `main`, PRs, SHA, checks, reviews y workflows; esta tabla es histórica al corte.
3. Elegir un solo ítem desbloqueado con criterios de aceptación observables.
4. Inspeccionar archivos, llamadas, consumidores y tests antes de editar.
5. Cambiar el mínimo necesario y mantener compatibilidad.
6. Ejecutar pruebas focalizadas y las verificaciones relevantes; registrar comando, entorno, exit code y SHA.
7. Revisar el diff completo y actualizar la cola y el handoff en la misma rama de trabajo cuando corresponda; la bitácora es append-only.
8. Mantener el PR en draft salvo autorización explícita del propietario para fusionar, y detenerse antes de cualquier operación de producción (publicación jurídica, release manual, activación de fuentes, secretos o permisos).

**Estado final al corte:** plataforma nacional diseñada, no construida integralmente; contrato Source Registry v2 integrado pero aislado del runtime; publicación jurídica automática bloqueada; P0/P1 siguen abiertos.


## 9. Auditoría documental Markdown

Se inspeccionaron los 83 archivos Markdown presentes en `main` al SHA base indicado: 70 en `docs/`, 8 en la raíz, 4 skills bajo `.cursor/skills/` y la plantilla de PR. La revisión detectó y corrigió en esta rama errores de índice, duplicaciones, permisos mal descritos, el reparto real de jobs `publish/pages`, el significado de `no_change`, la frontera entre certificación técnica y jurídica, y la diferencia entre fuentes citadas e integraciones reales. El informe completo está en [MARKDOWN-AUDIT.md](MARKDOWN-AUDIT.md). Los RFCs, ADRs, inventarios y planes con fecha se conservaron como registros históricos; no se reescribieron como si fueran estado operativo.

La corrección documental se integró con PR #431 (`7d5e1fd`, 2026-12-20). `tests/test_markdown_documentation.py` comprueba enlaces relativos a archivos Markdown y filas de tabla con escapes literales, y corre en CI en cada PR. La comprobación de anchors y enlaces externos aún requiere una pasada adicional.


## Auditoría de producto y frontend

La auditoría estática del 2026-12-19 registra los hallazgos A-01 (analítica de releases), A-02 (descripciones genéricas en documentación) y A-03 (fecha de revisión del glosario). Consultar [PRODUCT-AUDIT-2026-12-19.md](PRODUCT-AUDIT-2026-12-19.md). Los hallazgos no implican que las pruebas interactivas, el dataset completo ni la vigencia jurídica hayan sido validados. La remediación debe seguir el orden y los criterios de aceptación del informe. Estado al 2026-12-20: A-01 y A-02 resueltos en PR #434 (`f61c148`); A-03 parcial (herramienta lista, falta la captura oficial de ANAM). El mismo PR aplicó una `Content-Security-Policy` y corrigió el contraste WCAG 2.1 AA.
