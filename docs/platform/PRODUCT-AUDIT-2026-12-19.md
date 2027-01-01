# Auditoría de producto y frontend: 2026-12-19

**Corte:** 2026-12-19 UTC  
**Repositorio:** `jccontrerasg08-cpu/arancel-mx`  
**Baseline de código:** `main` observado en `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`  
**Sitio:** [arancel-mx.vercel.app](https://arancel-mx.vercel.app/)  
**Tipo:** auditoría estática parcial y contraste de afirmaciones; no equivale a una sesión E2E interactiva.

## 1. Resumen ejecutivo

La auditoría externa compartida por el propietario enumera 19 rutas públicas, reporta una release visible `2026.12.19`, 8,183 fracciones y 11,514 códigos NICO, y declara que no ejecutó CI ni pruebas locales. Esos datos de interfaz y el inventario de rutas se conservan como observaciones aportadas por esa auditoría, no como validación independiente del dataset ni de cada ruta.

En el contraste directo con el código de `main` se confirmaron tres problemas de contenido/experiencia:

1. `/release-analytics` se conecta al mismo componente genérico `MarketingPage` que `/releases`; no presenta una vista analítica independiente.
2. `/documentation` repite el mismo texto genérico en las ocho tarjetas aunque cada tarjeta apunta a un documento distinto.
3. El glosario declara `ANAM · CONSULTA 2026-08-19`; la fecha de revisión es antigua frente al corte de esta auditoría. Se contaron 189 entradas en el archivo fuente, pero no se ha demostrado que todas estén desactualizadas.

## 2. Hallazgos

| ID | Severidad | Confianza | Estado | Ubicación |
|---|---|---|---|---|
| A-01 | Media | Alta | Confirmado por código | `frontend/src/pages.jsx:714`, `frontend/src/marketing-copy.js`, `frontend/src/release-diff-panel.jsx` |
| A-02 | Media | Alta | Confirmado por código | `frontend/src/pages.jsx:648-654`, `frontend/src/content.js:195-204` |
| A-03 | Media | Alta para fecha; no evaluado para vigencia | Fecha declarada confirmada | `frontend/src/content.js:92-97`, `frontend/src/glossary-data.js` |

### Resolución posterior (2026-12-20)

Los hallazgos se conservan como se registraron. Su seguimiento:

| ID | Estado al 2026-12-20 | Evidencia |
|---|---|---|
| A-01 | Resuelto | PR #434 (`f61c148`): `/release-analytics` audita `meta.json`, `manifest.json`, `diffs/index.json` y el reporte (SHA-256 contra el manifiesto, conteos declarados contra cambios) y no muestra cifras si un control falla. En producción, el veredicto es `verified` con 27 de 27 controles. |
| A-02 | Resuelto | PR #434: ocho resúmenes propios con público, ejemplo literal del documento y enlace al historial; `tests/test_documentation_hub_examples.py` analiza los ejemplos de CLI. |
| A-03 | Parcial | PR #434: `scripts/audit_glossary.py` inventaria las 189 entradas y compara contra una captura oficial fechada sin editar el glosario; la página aclara que 2026-08-19 es la fecha de consulta. Falta la captura oficial: `www.anam.gob.mx` responde 403 a accesos automatizados y debe guardarla una persona desde un navegador. |

### A-01. Analítica de releases no diferenciada

**Evidencia:** `PAGE_COMPONENTS['/release-analytics']` retorna `<MarketingPage path="/release-analytics" />`. La ruta `/releases` usa el mismo componente genérico. La página de marketing muestra tres tarjetas estáticas de evidencia, contrato y participación, no indicadores de evolución, cobertura, procedencia ni resultados de validación.

Existe `frontend/src/release-diff-panel.jsx`, que consume un índice y un reporte JSON versionados, valida estructura, par de releases, estado `verified_snapshots`, conteos y cambios, y permite filtrar/paginar. Su existencia no prueba que esté montado en `/release-analytics`; debe comprobarse la fuente de datos y el consumidor antes de reutilizarlo.

**Impacto:** la promesa de una superficie de analítica no coincide con el comportamiento actual. Riesgo principal de confianza y comprensión del producto; no se ha demostrado impacto en el pipeline o en los datos publicados.

**Corrección propuesta:** convertir `/release-analytics` en una vista real basada exclusivamente en reportes de comparación publicados y verificados. Mostrar versiones comparadas, recuentos por tipo de cambio, desglose auxiliar sólo cuando exista, estado de disponibilidad y procedencia. No derivar cobertura legal o calidad jurídica de un diff de registros.

**Aceptación:**
- Dos pares de releases distintos producen resultados distintos y reproducibles.
- Los totales visibles coinciden exactamente con `counts` y `changes` del reporte validado.
- Índice ausente, JSON inválido, par no verificado o datos inconsistentes producen estado explícito sin inventar ceros.
- Enlace al reporte JSON y a las releases origen.
- Pruebas unitarias del loader y E2E de la ruta con fixture verificado, fixture inválido y ausencia de reporte.

### A-02. Centro de documentación con descripciones duplicadas

**Evidencia:** `DocumentationPage` itera `DOCUMENTATION_LINKS`, pero todas las tarjetas usan el mismo texto: «Lee el contrato público mantenido en el repositorio». Los ocho destinos son diferentes: quickstart, consumo externo, guía NICO/LIGIE, roles de fuentes, modelo de datos, CLI, certificación y observabilidad.

**Impacto:** onboarding débil; el usuario no puede elegir un documento por su propósito sin abrirlo.

**Corrección propuesta:** añadir descripciones editoriales específicas y breves para cada documento, derivadas de su contenido actual. Mantener los destinos versionados en GitHub y añadir contexto de audiencia, prerequisitos y resultado esperado cuando el documento lo respalde. No mostrar versiones o fechas que no existan en los archivos.

**Aceptación:**
- Cada tarjeta tiene descripción no vacía y semánticamente distinta.
- Cada destino local existe y abre el documento correcto.
- La búsqueda filtra título y, si se implementa, descripción.
- La vista española e inglesa conserva equivalencia semántica.
- Prueba de contrato para que ningún documento nuevo aparezca sin descripción.

### A-03. Glosario ANAM con fecha de consulta antigua

**Evidencia:** `EDITORIAL_PAGES['/glossary'].eyebrow` declara «ANAM · CONSULTA 2026-08-19». El archivo `frontend/src/glossary-data.js` contiene 189 entradas. La página enlaza al glosario oficial de ANAM.

**Qué no demuestra:** la fecha no prueba que cada definición sea incorrecta, obsoleta o jurídicamente inválida. El conteo tampoco prueba completitud ni equivalencia con el glosario oficial.

**Corrección propuesta:** ejecutar una comparación documentada entrada por entrada contra la fuente oficial disponible. Registrar fecha de captura, URL, hash, estado de comparación y cambios por término; conservar texto histórico y atribución. Si no puede comprobarse una entrada, etiquetarla como no verificada en vez de actualizarla por inferencia.

**Aceptación:**
- Inventario reproducible de las 189 entradas con estado individual.
- Comparación normalizada y diff legible, sin borrar diferencias de significado.
- Fecha de consulta derivada del artefacto de captura y no escrita manualmente.
- Revisión humana de diferencias semánticas y de referencias legales.
- Ninguna definición cambia sólo por OCR, LLM o coincidencia aproximada.

## 3. Estado de verificación de la auditoría

| Área | Evidencia disponible | Estado |
|---|---|---|
| Rutas y navegación | Inventario de 19 rutas aportado por la auditoría externa; código de navegación inspeccionado parcialmente | Parcial |
| Release analytics | Código de rutas y componente inspeccionado | Hallazgo confirmado; sin E2E |
| Documentación | Código de la página y lista de ocho documentos inspeccionados | Hallazgo confirmado; enlaces locales no recorridos en navegador |
| Glosario | Fecha declarada y 189 entradas contadas desde el archivo fuente | Fecha confirmada; vigencia no evaluada |
| Release | API de GitHub muestra `data-2026.12.19` como release inmutable con seis assets | Existencia/metadata confirmada; contenido no descargado ni reconciliado |
| Fracciones/NICO | Conteos reportados por el sitio en la auditoría externa | No validados independientemente |
| Búsqueda, filtros y cálculos | Pruebas existentes identificadas en el repositorio, no ejecutadas en esta auditoría | No verificado |
| Responsive, accesibilidad y consola | Sin sesión de navegador interactiva disponible | No verificado |
| Offline, API y descargas | Contratos y tests en repositorio; sin prueba runtime completa aquí | Parcial |
| Seguridad y privacidad | Sin pentest ni análisis dinámico | No verificado |
| SEO y rendimiento | Sin Lighthouse ni medición de campo | No verificado |

La apertura pública del dominio desde el lector disponible devolvió sólo la envoltura de la aplicación SPA, sin el contenido renderizado. La auditoría externa indica que TinyFish no pudo iniciar por saldo negativo. No se hizo recarga, cargo, ni se afirma que se hayan probado interacciones.

## 4. Reglas de evidencia

- «Ruta recuperable» no significa que todos sus controles funcionen.
- «Prueba existente» no significa que pase.
- «Release inmutable» y SHA-256 prueban identidad/integridad de bytes, no exhaustividad jurídica ni corrección semántica.
- Conteos visibles no son reconciliación independiente del dataset.
- No convertir hallazgos de contenido en defectos de pipeline sin evidencia.
- No usar métricas sintéticas ni inferir cobertura de fuentes a partir de un diff.

## 5. Secuencia de remediación

1. Corregir A-02 con resúmenes documentales derivados de cada archivo y pruebas de enlaces/tarjetas.
2. Corregir A-01 usando el contrato de diff verificado, con métricas sólo cuando estén presentes en los artefactos.
3. Construir la reconciliación A-03 contra la fuente oficial, preservar snapshots y someter diferencias semánticas a revisión humana.
4. Ejecutar pruebas de navegación, búsqueda, filtros, jerarquía, estimador, rutas profundas, responsive, accesibilidad, consola y offline en navegador real.
5. Ejecutar CI completo en el SHA final y repetir pruebas E2E contra preview; registrar logs, navegador, viewport y artefactos.
6. Repetir auditoría de API, descargas, hashes, SEO, seguridad y rendimiento con herramientas apropiadas.

Este informe es una línea base reproducible de hallazgos, no una certificación de la aplicación completa ni una autorización de publicación.


## 6. CI finding from the documentation branch

The CI run `50536936803` on the prior PR #431 head exposed one stale documentation contract assertion in `tests/api/test_public_api_docs_contract.py`: it expected the retired hosted API date `2027-01-31` and used a capitalized `Deprecation` token against lowercased text. The maintained guide correctly records retirement on `2026-11-20`.

The test was corrected to assert lowercase `deprecation` and the completed retirement date `2026-11-20`. This is a test expectation correction, not a production API behavior change. The correction is committed at `1e68489f96440a7eea091fbbbdcdbea921795007`. A new CI run for that exact SHA had not yet appeared at the time of this update; the fix is therefore **not yet verified green**.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
- [Visión del proyecto](../project-overview.md)
