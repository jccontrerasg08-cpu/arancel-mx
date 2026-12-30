# Estado operativo y de implementación

**Corte de evidencia:** 2026-12-30 UTC (estado de main, PRs y CI); la auditoría Markdown de la sección 9 conserva su corte histórico del 2026-12-19  
**Repositorio:** [jccontrerasg08-cpu/arancel-mx](https://github.com/jccontrerasg08-cpu/arancel-mx)  
**Baseline observado:** `main` = `39ec83e182591eab19daf979f58acc5b7b297ef3`

Este documento es la fuente de verdad documental para distinguir el producto operativo actual del objetivo de plataforma nacional. Es una fotografía fechada: cada agente debe refrescar GitHub, ramas, PRs, checks y fuentes antes de actuar.

## 1. Producto operativo frente al objetivo

**Operativo hoy:** paquete y dataset técnico centrados en LIGIE/NICO, pipeline de datos, DuckDB/CSV/JSON, CLI/SDK, API estática y hub web. Vercel conserva además una función separada y acotada `/api/trade_balance` para las series agregadas BIE de INEGI; no es la API arancelaria ni modifica releases. La cobertura, frescura y release servida deben comprobarse por separado en la metadata y los artefactos publicados.

**Objetivo de evolución:** plataforma nacional, versionada, temporal, trazable y reproducible para legislación y comercio exterior mexicano, con corpus de instrumentos DOF, TIGIE/NICO, RRNA/NOM, tratados/origen, programas, procedimientos públicos, aduanas y estadísticas oficiales.

El segundo punto es una dirección de producto, no una afirmación de que ya exista cobertura nacional completa. Los mapas de fuentes y documentos de diseño son planes y registros de investigación hasta que exista evidencia de captura, universo, extracción, revisión y cobertura.

## 2. Estado de PRs y CI observado al 2026-12-30

| PR | Estado | Evidencia / siguiente acción |
|---|---|---|
| #564 | Abierto, draft | Head `96406cb3bd33fbef6a9b878271ed335ea0f13174`. CI #52707800021 terminó con los seis jobs exitosos. No se registraron aprobaciones de revisión al consultar; CI verde no implica autorización de merge ni certificación legal. |
| #560 | Abierto, draft | Head `1444f5b418d4ffb7ccbffffd2b951bcb6c539f32`, cinco commits detrás de main. Dataset crece de 30 a 103 notas, sigue `certified: false`. CI #52622469412 terminó `action_required` sin jobs visibles; no cuenta como validación. Rebase, revisión semántica y CI completo pendientes. |
| #540 | Abierto | Dependabot React Router 7.18.8, head `8cd621a886139e7659f50be098c84440125cddfe`, cinco commits detrás. CI #52500637254 falló en la comparación de assets compilados con los archivos publicados; las pruebas de navegador se omitieron. Regenerar/commitear assets reproducibles; no relajar el gate. |
| #563 | Integrado | Actualización del prefill de revisión legal; #564 añade el control de firma posterior. |
| #556 | Integrado | Primitiva de merge de ledger append-only y pruebas negativas. |
| #557 | Integrado | OCR local opcional; la integración real se prueba en un job dedicado. |
| #549 | Integrado | FastAPI separado como extra `api`; el paquete base y MCP no requieren FastAPI. |

CI #564 (run `52707800021`) terminó con los seis jobs exitosos. #560 no tiene una ejecución validada (`action_required`, sin jobs visibles); #540 falló en la paridad de assets generados.

**Hallazgos semánticos de #560:** la estructura de 103 notas y 7,370 relaciones inversas es consistente, pero la revisión de títulos encontró cuatro riesgos: (1) `5791119` no extrae origen por la construcción “originarias del Reino de Tailandia”; (2) `5780168` mezcla dos cláusulas de origen de investigaciones distintas en un solo campo; (3) `5608676` se etiqueta como cambio del padrón sectorial aunque el título enumera múltiples anexos RGCE; (4) `5785818` modifica TIGIE y PROSEC pero el clasificador de primera coincidencia lo deja solo como PROSEC. Corregir parser, pruebas y salida generada antes de considerar la integración. No inferir vigencia ni alcance por la lista de fracciones citadas. El pipeline oficial programado `52699648559` falló en descubrimiento DOF; `publish` y `pages` se omitieron. La última release verificada debe conservarse; un fallo de fuente no es `no_change`.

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

- **P0 (parcial):** baseline de main y principales workflows/consumidores identificados; falta cerrar un inventario completo y comprobable de productores, consumidores, endpoints, datasets, artefactos y permisos.
- **P1 (parcial):** Source Registry v2 tiene schema, validador stdlib y pruebas negativas con fixtures sintéticos. Faltan fixtures oficiales verificados, inventario nacional con universo declarado, validación cruzada continua schema/validador y adaptador compatible. Sigue aislado del runtime.
- **P2 (parcial):** existe ledger JSONL encadenado por SHA-256, append/merge atómico con lock y fsync. El pipeline oficial restaura el último artefacto de ledger no expirado de main y guarda el siguiente con retención de 90 días. Falta archivo permanente fuera de Actions, política de recuperación más allá de la retención y demostrar replay byte-identical de capturas documentales originales.
- **P3 (incompleto):** corpus DOF por instrumento/publicación/versión/provisión, locators y contabilidad exhaustiva de cobertura.
- **P4 (incompleto):** efectos jurídicos tipados, temporalidad bitemporal y tratamiento de transitorios/correcciones/derogaciones con evidencia independiente.
- **P5-P9:** verticales medibles de RRNA/NOM, tratados/origen, programas/procedimientos, API/búsqueda y estadísticas separadas del derecho.
- **P10 (bloqueado):** certificación jurídica independiente y gates universales fail-closed.
- **P11:** expansión nacional colección por colección con cobertura declarada.

No declarar una fase completa por tener documentación, endpoints, artefactos de CI o catálogos parciales. No activar publicación jurídica automática.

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

**Estado final al corte (2026-12-30):** producto operativo LIGIE/NICO; plataforma nacional en construcción por fases; ledger DOF con persistencia temporal en artefactos de Actions, no archivo permanente; Source Registry v2 aislado y con fixtures sintéticos; PR #564 CI incompleta; publicación jurídica automática bloqueada.


## 9. Auditoría documental Markdown

Se inspeccionaron los 83 archivos Markdown presentes en `main` al SHA base indicado: 70 en `docs/`, 8 en la raíz, 4 skills bajo `.cursor/skills/` y la plantilla de PR. La revisión detectó y corrigió en esta rama errores de índice, duplicaciones, permisos mal descritos, el reparto real de jobs `publish/pages`, el significado de `no_change`, la frontera entre certificación técnica y jurídica, y la diferencia entre fuentes citadas e integraciones reales. El informe completo está en [MARKDOWN-AUDIT.md](MARKDOWN-AUDIT.md). Los RFCs, ADRs, inventarios y planes con fecha se conservaron como registros históricos; no se reescribieron como si fueran estado operativo.

La corrección documental se integró con PR #431 (`7d5e1fd`, 2026-12-20). `tests/test_markdown_documentation.py` comprueba enlaces relativos a archivos Markdown y filas de tabla con escapes literales, y corre en CI en cada PR. La comprobación de anchors y enlaces externos aún requiere una pasada adicional.


## Auditoría de producto y frontend

La auditoría estática del 2026-12-19 registra los hallazgos A-01 (analítica de releases), A-02 (descripciones genéricas en documentación) y A-03 (fecha de revisión del glosario). Consultar [PRODUCT-AUDIT-2026-12-19.md](PRODUCT-AUDIT-2026-12-19.md). Los hallazgos no implican que las pruebas interactivas, el dataset completo ni la vigencia jurídica hayan sido validados. La remediación debe seguir el orden y los criterios de aceptación del informe. Estado al 2026-12-20: A-01 y A-02 resueltos en PR #434 (`f61c148`); A-03 parcial (herramienta lista, falta la captura oficial de ANAM). El mismo PR aplicó una `Content-Security-Policy` y corrigió el contraste WCAG 2.1 AA.


## 10. Corrección semántica de medidas comerciales (#560, 2026-12-30)

- Rama `bot/trade-measures`; PR #560 continúa abierto y draft. SHA final observado: `d90cfe420b1121e8e86d5bfba97a18727b25662b`.
- Cambios realizados: parser de origen con soporte para «del» y límites entre investigaciones; clasificación explícita de modificaciones RGCE con varios anexos; clasificación multiinstrumento para títulos que combinan TIGIE con PROSEC/cupos/otros decretos; visualización de etiquetas secundarias y advertencias bilingües; regresiones unitarias y E2E.
- Registros derivados actualizados: 8 de 103. Se preservaron publicación, URL, SHA-256 de captura, fracciones y asociaciones inversas. Conteos posteriores a la actualización: 103 medidas, 7,370 claves en `byFraction`; `certified: false`.
- Los títulos de las notas 5780168, 5608676, 5778241, 5785818, 5671926 y 5783297 ya no se presentan como una única categoría/alcance cuando el propio título enumera más de una investigación, anexo o instrumento.
- **CI no validada para el SHA final.** El run 52711238856 pertenecía al SHA intermedio 44124ab5ddbf212cc93fb5bf9776262514071c73; los jobs fueron cancelados al actualizarse la rama. No hay evidencia de un run completo sobre d90cfe420b1121e8e86d5bfba97a18727b25662b.
- La actualización de los ocho registros es una regeneración puntual de metadatos title-only a partir de los títulos ya capturados. No sustituye una ejecución limpia de `scripts.build_trade_measures` sobre todas las capturas diarias retenidas.
- Próximos gates: (1) CI completo sobre SHA final; (2) replay limpio del builder y comparación byte/hash; (3) auditoría semántica del resto del catálogo; (4) verificación contra cada publicación DOF para cualquier afirmación sobre alcance, producto, origen o vigencia. Ningún resultado de esta slice certifica legalmente una medida.

## 11. CI sobre el SHA final de #560 (2026-12-30)

- PR #560 sigue abierto, draft y sin merge. Head: d90cfe420b1121e8e86d5bfba97a18727b25662b. Run: https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52711345969 .
- Último estado consultado: ocr-integration, official-sources, api-runtime y cross-browser completados con éxito; browser-smoke falló; job test seguía en curso. Por tanto, CI no está aprobado.
- Causa concreta del fallo de browser-smoke: el build frontend terminó, pero git status --porcelain -- src/arancel_mx/api/static/site detectó diferencias. Vite 8.4.5 generó nuevos chunks y sync-frontend-static.mjs cambió el nombre estable del bundle principal; el sitio estático rastreado conservaba assets anteriores. La comprobación estricta salió con código 1.
- El gate detecta deriva real entre fuente/build y artefactos publicados. No desactivarlo ni cambiarlo a warning.
- La rama de trabajo está 5 commits detrás de main. Debe reconciliarse el branch con la base actual antes de regenerar los assets; después ejecutar npm ci y npm run build:frontend con Node 22, inspeccionar la lista completa de altas/bajas/modificaciones y commitear el resultado exacto.
- La instalación npm reportó 28 paquetes añadidos y cero vulnerabilidades. Esto no significa que el resto de los tests hayan pasado.
- La lectura oficial del DOF de la nota 5780168 confirma que el punto 776 distingue una investigación antidumping sobre China, Estados Unidos y Malasia de una investigación antisubvención sobre Estados Unidos. La nota también enumera fracciones, regímenes y la cláusula «o por cualquier otra». El catálogo debe preservar esos campos como relaciones estructuradas y no convertir la mera mención de fracciones en una conclusión de aplicabilidad. Fuente: https://www.dof.gob.mx/nota_detalle.php?codigo=5780168&fecha=16/02/2026 .


## 12. Lectura directa de DOF 5780168: brecha de alcance estructurado

Fuente primaria consultada: https://www.dof.gob.mx/nota_detalle.php?codigo=5780168&fecha=16/02/2026 .

- La ficha actual contiene 35 fracciones para esta nota, pero no conserva un localizador de párrafo por cada mención ni distingue las listas de fracciones citadas en los puntos 12, 14 y 776.
- El DOF describe el producto como aceros laminados en frío y enumera exclusiones materiales explícitas (por ejemplo, espesores iguales o superiores a 4.75 mm y ciertos tipos de acero). El dataset actual no expresa ese alcance por producto ni las exclusiones.
- El documento distingue modalidades antidumping para Estados Unidos, Malasia y China y antisubvención para Estados Unidos. También separa regímenes aduaneros y menciona Regla Octava/Capítulo 98.
- El punto 776 enumera fracciones de TIGIE y Regla Octava y termina con «o por cualquier otra». No se debe interpretar esa cláusula como una lista cerrada ni como cobertura automática de todo código sin leer su contexto y condiciones.
- La captura de 35 fracciones es útil como conjunto de menciones, pero no basta para demostrar qué fracción/producto/origen/régimen queda cubierto por cada modalidad. No convertir el conjunto agregado en una afirmación de aplicabilidad.
- Próxima mejora de esquema: relaciones de fracción con localizador (punto/párrafo), modalidad de investigación, producto, origen, régimen aduanero, Regla Octava, tipo de mención y evidencia textual. Mantener las exclusiones de producto como condiciones separadas. Si una relación no puede mapearse con certeza, marcarla como unresolved y no propagarla a una proyección de cumplimiento.

## 13. Corrección de etiqueta para remedios comerciales (#560, 2026-12-30)

- Hallazgo: 60 registros usaban `countervailing_duty`, que la interfaz traducía como «Cuota compensatoria», aunque incluyen inicios de investigación antidumping, investigaciones antisubvención, resoluciones preliminares/finales, exámenes de vigencia, revisiones y avisos. La etiqueta podía sugerir erróneamente que ya existía una cuota impuesta.
- Corrección en la rama #560: nuevo tipo neutral `trade_remedy`, mostrado como «Remedio comercial» / «Trade remedy». La ficha conserva el detalle en `procedure` y `stage`.
- Parser, pruebas unitarias, E2E y los 60 registros del JSON derivados actualizados. Se agregó una regresión para exigir 60 registros `trade_remedy` y cero registros con el tipo antiguo.
- Comprobación estructural posterior: 103 medidas, 7,370 claves inversas, reversibilidad exacta, 0 tipos antiguos, `certified: false`. No equivale a ejecución de tests.
- Nuevo head: `792faf249f3fa8c1180aa204d18cd74dcf1ddea4`. Run CI 52712552169 estaba pending al consultar. El run anterior 52711345969 tuvo 4 jobs exitosos, browser-smoke fallido por assets generados desfasados y test aún en curso. No declarar CI verde.

## 14. DOF 5780168: exclusions explícitas y NICO (2026-12-30)

Segunda lectura del documento oficial: https://www.dof.gob.mx/nota_detalle.php?codigo=5780168&fecha=16/02/2026 .

- El registro del catálogo conserva 35 códigos de 8 dígitos en un solo array. Eso no conserva la procedencia de cada mención ni permite distinguir códigos usados como ejemplo, códigos citados como clasificación arancelaria, códigos incluidos en la investigación y códigos expresamente excluidos.
- El punto 42(c) del DOF identifica exclusiones expresas por combinación de fracción y NICO: 7226.20.01 NICO 00; 7225.50.07 NICO 08; 7225.19.99 NICO 00; 7225.50.07 NICO 91, 07 y 10; y 7225.50.91 NICO 91, 07 y 10. El punto 42(a)-(b) también describe exclusiones de producto por características del acero; el punto 42(e) excluye determinadas operaciones bajo Regla Octava según la descripción.
- El punto 43 indica además que determinadas fracciones de aceros eléctricos/magnéticos no forman parte de la investigación. Por tanto, una relación binaria a nivel de fracción de 8 dígitos no es suficiente: puede haber NICO incluidos y excluidos bajo una misma fracción, además de condiciones materiales y de operación.
- El punto 776 enumera la cobertura inicial por fracciones, regímenes y Regla Octava, pero incluye «o por cualquier otra». Esa cláusula requiere interpretación contextual y no debe convertirse automáticamente en una expansión indiscriminada a todas las fracciones.
- Conclusión: las 35 entradas actuales solo pueden considerarse menciones agregadas hasta que cada código se vincule a su párrafo, modalidad, NICO, producto, origen, régimen, exclusión y naturaleza de la relación. No deben presentarse como 35 fracciones afectadas.
- Prioridad nueva: NICO de 2 dígitos, descripción del producto, espesor, aleación, exclusiones, régimen y Regla Octava deben formar parte de la evidencia de alcance. Mantener las exclusiones explícitas como condiciones negativas que prevalecen sobre una mención general cuando el texto y el contexto así lo indiquen; si hay ambigüedad, estado unresolved.


### Resultado posterior de CI (run 52712552169)

- El segundo run sobre el cambio de categoría volvió a fallar en browser-smoke, otra vez en el gate de assets estáticos. El log vuelve a mostrar eliminación del bundle rastreado y alta de un nuevo conjunto de chunks, incluido `index-26c59c688e7b.js`.
- En la última consulta: api-runtime y official-sources pasaron; browser-smoke falló; test, ocr-integration y cross-browser seguían en curso. No hay aprobación global.
- Esto confirma que el bloqueo de assets es independiente de la corrección semántica `trade_remedy`. Debe resolverse mediante build reproducible y sincronización de artefactos, no alterando las pruebas ni el parser de medidas.


## 13. Corrección de regresión E2E y revisión de nota 5780168 (2026-12-30)

- Revisión de la rama `bot/trade-measures` confirmó que la nota 5780168 ya está clasificada como `trade_remedy`, etapa `inicio`, procedimiento combinado antidumping/antisubvención y origen global vacío. No está clasificada como cuota compensatoria impuesta.
- La lectura oficial de SIDOF/DOF confirma que se trata de una resolución de inicio. El punto 776 identifica dos alcances: antidumping para China, Estados Unidos y Malasia; antisubvención para Estados Unidos, bajo los regímenes indicados y con fracciones TIGIE más códigos de Regla Octava. La resolución entra en vigor al día siguiente de su publicación. Véase https://sidof.segob.gob.mx/notas/docFuente/5780168 y PDF oficial https://www.gob.mx/cms/uploads/attachment/file/1065453/20260216_RIAd_Aceros_laminados_en_fr_o.pdf .
- La ficha mantiene 35 fracciones agregadas citadas en la captura, pero no las separa por punto/párrafo. Por ello sigue siendo un catálogo de menciones y no una relación de aplicabilidad por producto/origen/régimen.
- Se encontró una aserción E2E contradictoria: el test declaraba que ningún registro debía usar `countervailing_duty`, pero después esperaba ese valor para la nota 5797809, que es un remedio comercial antidumping en etapa final. Se corrigió la expectativa a `trade_remedy` y se añadió la comprobación de etapa `final`.
- Commit correctivo E2E: `562c4eecdd42587e0a6f1286f40b7014f134577f`. CI nuevo asociado al SHA: run `52712777386`, pendiente al momento de documentar. No afirmar aprobación hasta consultar jobs completos.
- PR #560 sigue draft, sin merge. La rama aún requiere reconciliación con main (5 commits behind al último compare) y regeneración limpia de los assets estáticos; no relajar el gate de browser-smoke.

## 2026-12-30: latest observed #560 head update

- A follow-up commit `562c4eecdd42587e0a6f1286f40b7014f134577f` was observed after the trade-remedy relabeling. Its diff updates the E2E expectation for note 5797809 to `trade_remedy` and asserts its stage is `final`.
- Latest PR head is now `562c4eecdd42587e0a6f1286f40b7014f134577f`; new CI run `52712777386` was queued at last inspection. Earlier run `52712552169` had browser-smoke fail on static-asset drift; other jobs were not all complete. Re-check the new run before claiming validation.
- Latest structural read still shows 103 measures, 60 `trade_remedy`, zero old `countervailing_duty`, and `certified: false`.


## 14. Estado tras última regresión E2E (2026-12-30)

- Head actual de #560: `2780ad5c9b7974016d3e6d627940bba45e1b64b0`; PR draft y no fusionado.
- Se corrigió la expectativa E2E obsoleta para 5797809 (`trade_remedy`, etapa `final`) y se agregó prueba unitaria para que 5780168 se mantenga como investigación mixta en etapa `inicio`.
- Run anterior `52712777386` fue cancelado en todos sus jobs al recibir commits posteriores; no es evidencia de fallo del código ni de éxito.
- Nuevo run `52712845119` está `queued` para el SHA actual. No hay jobs ni resultados aún. Verificar su conclusión antes de avanzar.
- La rama `bot/trade-measures` sigue 5 commits detrás de `main` y toca 41 archivos, incluidos assets estáticos. No actualizar esos assets manualmente ni relajar el gate; primero reconciliar la base y reproducir el build bloqueado.
- La rama documental está 30 commits ahead y 0 behind, limitada a los tres documentos de plataforma.

### Latest moving head / CI 52712845119

- Latest PR head at 2026-12-30 08:34Z: `2780ad5c9b7974016d3e6d627940bba45e1b64b0`, title “Test mixed trade remedy initiation stage semantics”. It adds a unit regression for the mixed antidumping/antisubsidy initiation in note 5780168.
- CI run `52712845119` is in progress; browser-smoke has already failed again on the generated static asset consistency gate. At last inspection, OCR integration, test, cross-browser, API runtime and official-sources were still running.
- Branch comparison: 15 commits ahead, 5 behind main. PR #560 remains draft, 41 changed files, not merged. Do not infer the other jobs' results until completed.

## 2026-12-30: #560 evidence ledger and current CI state

- PR #560 remains open and draft. Its title is now “Catálogo de medidas de comercio exterior citadas por fracción”; it is not merged or deployed.
- Latest branch head: f255535756aaf81b513a889d947362d9ff9ea081. The commit adds frontend/src/trade-measure-scope-evidence.json and E2E assertions for note 5780168.
- Evidence ledger separates 35 aggregate mentions from the 29 tariff fractions expressly enumerated in point 776: 14 TIGIE + 15 Rule Eight. Six additional mentions are preserved with context: four fractions expressly outside the investigation under point 43, and two additional fractions referenced in NICO-specific exclusions under point 42(c).
- Point 42(c) also identifies NICO-only exclusions within 7225.50.91, which is itself among the 29 codes listed in point 776. Do not propagate a NICO exclusion to every NICO under that fraction.
- The catch-all text “o por cualquier otra” remains unexpanded. The resolution initiates investigations; it does not itself impose a final compensatory duty. The evidence ledger is machine-readable and not yet rendered in the UI.
- Official source: https://sidof.segob.gob.mx/notas/docFuente/5780168 . Point 776, point 42(c) and point 43 contain the operative list and exclusions.
- Last observed CI run 52712845119 on the previous head: OCR integration, cross-browser, API runtime and official sources succeeded; browser-smoke failed at the strict generated-asset consistency gate; test was cancelled after a later branch update. This is not a green CI.
- The new head has no workflow run associated in the connector response. The workflow file states that commits created by the workflow token do not trigger another workflow; the current connection has no workflow-dispatch action. Arrange a manual workflow_dispatch on the new head before calling the new E2E assertion validated.
- PR branch comparison: 16 commits ahead, 5 behind main. Main's five newer commits include CI workflow changes, OCR fallback, durable DOF ledger, legal-shadow disposition recording and release-publish fixes. Review those commits before reconciling; do not force-push or merge blindly.
- Static asset failure remains independent: npm ci succeeds, Vite build completes, but sync emits a different set of content-hashed bundles than those tracked. Preserve the strict gate. Regenerate from Node 22 + lockfile after reconciling with main and inspect all generated files.
- No merge, release, deployment, legal certification or new PR.

## 2026-12-30: merge main into #560 work branch

- The five commits that had landed on main after the #560 merge base were integrated into bot/trade-measures with merge commit 587a22c74b2ba08c2edc8bb28b04036670c16476. This updates only the feature branch; main was not changed.
- The tree-level reconciliation compared file changes on both sides from the common base. There were zero overlapping changed file paths; the PR branch changes were overlaid on current main and the merge commit has both parents.
- Current comparison: bot/trade-measures is 18 commits ahead and 0 behind main. PR #560 remains open, draft, not merged, and not deployed.
- The PR description/title were updated to describe a neutral discovery catalog, not automatic compensatory duties.
- Latest head 587a22c74b2ba08c2edc8bb28b04036670c16476 has no workflow run associated in the connector response. Previous run 52712845119 is not validation of this head: four jobs passed, browser-smoke failed on generated assets, and test was cancelled after branch movement.
- Raw GitHub PR state reports mergeable=true but mergeable_state=blocked; do not confuse mergeability with CI approval or readiness. The PR remains draft.
- Remaining blockers: run full CI on current head; regenerate and verify static assets with Node 22/npm ci; render the new evidence ledger in the UI; replay the builder against retained daily captures; retain all non-inference tests.

## 2026-12-30: Rule Eight exclusions added to 5780168 evidence

- Latest #560 head: 7d8a53f78488a01c49453e1d46dd4e830db8d2c3. The evidence ledger now includes point 42(e) and eleven description terms that exclude certain Rule Eight operations.
- E2E assertions now check the 11 terms and paragraph locator 42(e). The new assertions have not been executed in CI.
- Current branch comparison: 18 commits ahead, 0 behind main. Merge commit 587a22c74b2ba08c2edc8bb28b04036670c16476 integrates the five newer main commits. Main remains unchanged.
- No workflow run is associated with the latest head. Previous run 52712845119 is stale: browser-smoke failed on assets and test was cancelled. Manual workflow_dispatch is required.
- PR #560 remains draft/open/not merged. No deploy, release or certification. The evidence ledger is not yet rendered in UI.


## 2026-12-30: fresh CI run and deletion audit

- Current feature head remains 7d8a53f78488a01c49453e1d46dd4e830db8d2c3; main remains 39ec83e182591eab19daf979f58acc5b7b297ef3; feature is 18 ahead / 0 behind.
- Fresh CI run 52714005613 is in progress on the exact current head. official-sources, api-runtime, ocr-integration and cross-browser succeeded. browser-smoke failed at “Verify published frontend assets match the locked build”. The Python test job remained in progress at the last poll.
- The browser-smoke log confirms Node 22.24.0 / npm 10.9.9, npm ci succeeded with 0 vulnerabilities, and Vite built successfully. The strict git-cleanliness check fails because generated static bundles and route HTML differ from the checked-in published copy.
- The only PR file marked removed is a hashed frontend bundle, trade-measures-section-lfDArjGi.js, replaced by trade-measures-section-BaYt8evd.js. No source component, tests, or source data file is deleted. Other content-hashed JS bundles are reported as renames.
- Do not restore old hashed assets manually. Regenerate with the locked Node/npm environment and inspect the full diff. Preserve the strict gate.
- Build warnings: classic site-bridge.js and hub-interactions.js are not bundled as modules; /assets/site-brand.css is not present in frontend build input and remains a runtime URL. Verify their intentional static hosting and deployment availability separately.
- PR #560 description now records the fresh run and exact CI status. PR remains open/draft/unmerged.


## 2026-12-30: CI run 52714005613 completed

- Run 52714005613 completed with overall conclusion FAILURE on current feature head 7d8a53f78488a01c49453e1d46dd4e830db8d2c3.
- Five of six jobs succeeded: test, official-sources, api-runtime, ocr-integration and cross-browser.
- The only failing job is browser-smoke, specifically “Verify published frontend assets match the locked build”.
- The test job, including the new E2E scope-evidence assertions, completed successfully.
- The failure is not an application test failure. npm ci succeeded, Vite build succeeded, but the generated static output differs from the committed static site and fails the intentional clean-tree gate.
- PR #560 body was updated with these final results. PR remains open/draft/unmerged.
