# 08. Registro de referencias y patrones comparables

**Revisión documental:** 2026-12-19. Los enlaces son puntos de partida para registrar fuentes; no equivalen a capturas archivadas ni a una validación de vigencia de cada instrumento.

## 1. Referencias internacionales de diseño

| Referencia | Patrón reutilizable | Adaptación a arancel-mx | No copiar ciegamente |
|---|---|---|---|
| [legislation.gov.uk OpenAPI](https://www.legislation.gov.uk/openapi) | APIs separadas para búsqueda, documento, identificadores, efectos, notas, evaluaciones y sitemap | OpenAPI modular para fuentes, instrumentos, versiones, disposiciones, efectos y cobertura | Sus estructuras jurídicas y vocabulario específicos del Reino Unido. |
| [Legislation API overview](https://legislation.github.io/data-documentation/api/overview.html) | El sitio y la API comparten recursos; feeds, paginación y negociación de formatos | HTML y API desde un mismo modelo; feeds Atom/JSON para cambios | Suponer que México ofrece el mismo nivel de XML o feeds oficiales. |
| [Legislation formats](https://legislation.github.io/data-documentation/formats/overview.html) | XML, AKN, HTML, PDF y Atom como representaciones distintas | Mantener original y generar proyecciones desde un modelo canónico | Convertir un PDF escaneado a XML y presentarlo como fuente original. |
| [Publication Log](https://legislation.github.io/data-documentation/api/publication-log.html) | Feed de altas, republicaciones, revisiones y retiros | Ledger de eventos de publicación y observación | Confundir republicación del portal con reforma jurídica. |
| [Effects API](https://legislation.github.io/data-documentation/api/search.html) | Efectos enlazan instrumento modificador, disposición afectada, tipo y vigencia | Grafo de efectos con evidencia, alcance, fechas y estado de aplicación | Aplicar efectos sin resolver transitorios o excepciones mexicanas. |
| [OASIS Akoma Ntoso](https://www.oasis-open.org/standard/akn-v1-0/) | Vocabulario estructurado para documentos parlamentarios, legislativos y judiciales | Perfil mexicano con namespaces y extensiones controladas | Suponer que AKN resuelve por sí solo la semántica de vigencia o el contenido mexicano. |
| [OASIS Akoma Ntoso 2.0 announcement](https://www.oasis-open.org/2026/10/13/akoma-ntoso-v2-0-approved-as-oasis-standard-for-machine-readable-legal-and-legislative-documents/) | Mantener el estándar bajo revisión y versionar el perfil | Evaluar AKN 2.0/3.1 y compatibilidad de tooling antes de fijar una versión | Migrar sin revisar compatibilidad, validadores y ecosistema. |
| [Lex API](https://lex-api.com/) | API y formatos bulk para reutilización de corpus legal | Estudiar bulk/Parquet y contrato para integradores | Copiar código o datos sin revisar licencia y procedencia. |
| [Federal Register: public inspection](https://www.federalregister.gov/reader-aids/developer-resources/rest-api) (revisado 2026-12-20) | Los documentos se exponen en "public inspection" antes de su publicación, separados de lo ya publicado | `/changes` muestra las detecciones de la vigilancia del DOF pendientes de revisión, fuera de la línea de tiempo y sin contarlas como cambios | Tratar una detección automática como publicación vigente o como interpretación. |
| [UK Trade Tariff backend](https://github.com/trade-tariff/trade-tariff-backend) (revisado 2026-12-20) | La sincronización diaria no avanza si una actualización anterior falló y revierte cada actualización por separado | Confirma el diseño fail-closed del pipeline: ninguna release se publica sobre una etapa fallida | Su dependencia de un feed oficial TARIC con deltas diarios: México no ofrece un equivalente. |
| [Git scraping](https://simonwillison.net/2020/Oct/9/git-scraping/) y [Flat Data](https://githubnext.com/projects/flat-data) (revisado 2026-12-20) | Tareas programadas que guardan una copia y sólo registran cambios, con el historial como bitácora | Los canarios y el monitor de fuentes; su última corrida ahora es visible en `/trust` | Guardar documentos oficiales en Git sin hash, procedencia ni licencia. |

## 2. Fuentes mexicanas prioritarias

| Dominio | Fuente oficial | Rol correcto | URL |
|---|---|---|---|
| Publicación federal | Diario Oficial de la Federación | Evidencia primaria de publicación de leyes, decretos, acuerdos y demás actos federales | https://www.dof.gob.mx/ |
| Consulta/historial DOF | DOF | Navegación de publicaciones e histórico | https://dof.gob.mx/historia.php |
| LIGIE/TIGIE | SNICE / Secretaría de Economía | Dataset operativo de tarifa y materiales relacionados | https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html |
| NICO | SNICE / Secretaría de Economía | Descargas y modificaciones de NICO | https://www.snice.gob.mx/cs/avi/snice/ligie.nico2022.html |
| Notas nacionales | SNICE | Consulta de notas nacionales | https://www.snice.gob.mx/cs/avi/snice/ligie.notasnac22.html |
| RRNA, avisos y permisos | SNICE | Índice oficial de medidas y orientación operativa | https://www.snice.gob.mx/cs/avi/snice/drrnas.avisosypermisos.html |
| Programas de fomento | SNICE | Referencia IMMEX y navegación a PROSEC/Drawback | https://www.snice.gob.mx/cs/avi/snice/programasdefom.immex.html |
| Normatividad RGCE | SAT | Índice operativo de RGCE, modificaciones y anexos | https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce2026.html |
| Leyes e historial legislativo | Cámara de Diputados | Texto consolidado e historial de reformas; contrastar con DOF | https://www.diputados.gob.mx/LeyesBiblio/index.htm |
| Tratados | Secretaría de Economía | Inventario y acceso a instrumentos comerciales | https://www.gob.mx/se/acciones-y-programas/comercio-exterior-paises-con-tratados-y-acuerdos-firmados-con-mexico |
| Trámites | VUCEM | Portal transaccional y metadatos públicos de procedimientos | https://www.ventanillaunica.gob.mx/vucem/index.html |
| Estadística | INEGI | Balanza Comercial de Mercancías de México y metodología | https://www.inegi.org.mx/temas/balanza/ |
| Estadística monetaria | Banxico | Series económicas oficiales | https://www.banxico.org.mx/SieInternet/ |

## 3. Hallazgo de frescura en la revisión del 2026-12-19

El catálogo de fuentes actual de `main` registra el índice de modificaciones RGCE 2026 con revisión del 2026-11-21. La consulta del índice oficial del SAT realizada para esta especificación muestra ahora:

- RGCE 2026 iniciales: publicadas el 2025-12-27.
- 1a modificación: 2026-05-14.
- 2a modificación: 2026-09-22.
- 3a modificación: 2026-11-23.
- 4a modificación: 2026-12-07.
- El Anexo 2 también muestra una segunda modificación publicada el 2026-12-07.

**Implicación:** la metadata del catálogo existente debe volver a revisarse y actualizarse con evidencia documental de cada publicación. Esta observación no afirma que el texto completo, sus transitorios o el alcance de cada cambio ya estén extraídos, reconciliados o incorporados al dataset. El índice SAT indica expresamente que para sustentar legalmente actos o resoluciones debe consultarse el DOF. Referencia: [SAT, Normatividad RMF/RGCE 2026](https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce2026.html).

## 4. Notas de autoridad y jerarquía

1. **DOF:** prueba de publicación federal y punto de partida para fechas, texto, anexos y transitorios. El propio DOF describe su función como órgano de publicación de disposiciones oficiales federales.
2. **SNICE:** fuente oficial operativa y de descubrimiento para tarifa, NICO, RRNA, cupos y programas. Sus archivos deben vincularse con la publicación que les da fundamento.
3. **SAT:** publica índices, reglas y anexos operativos. Una versión compilada ayuda a navegar, pero el índice consultado advierte que el fundamento debe verificarse en DOF.
4. **Diputados:** útil para textos e historiales legislativos consolidados. Registrar diferencia entre última reforma, fecha de consolidación y entrada en vigor.
5. **VUCEM:** servicio transaccional; arancel-mx sólo cataloga metadatos públicos y enlaces. No recolecta expedientes ni credenciales.
6. **INEGI/Banxico:** fuentes de estadística; series y metodología se modelan fuera del grafo de obligaciones jurídicas.

## 5. Reglas para añadir una referencia nueva

Antes de activar una fuente:
- Confirmar dominio y autoridad.
- Identificar qué afirmaciones puede sustentar.
- Confirmar términos, licencia y posibilidad de redistribución.
- Definir universo esperado y método de descubrimiento.
- Guardar captura y hash.
- Construir fixture de formato real.
- Definir cobertura histórica, cadencia y fallback.
- Evitar que una fuente informativa se convierta en fuente jurídica primaria.
- Registrar la fecha exacta de última verificación.
- Hacer visible lo que no se pudo confirmar.

## 6. Referencias de diseño: decisiones derivadas

- Identificadores y URIs estables para instrumento y disposición.
- Versiones por fecha, no sólo una página mutable.
- Feed de eventos y cambios.
- API modular y documentada con OpenAPI.
- XML/AKN como formato de intercambio cuando el contenido estructurado sea fiel; JSON para APIs y Parquet/CSV para análisis.
- Preservar el original y generar HTML/PDF como vistas, no como evidencia sustituta.
- Exponer efectos jurídicos con estado y fecha.
- Mantener metadata de cobertura, licencias, fuente y calidad en cada resultado.

## 7. Licencias y propiedad intelectual

La existencia de un portal público no implica permiso irrestricto para copiar, redistribuir o republicar todos sus datos, logos, imágenes o documentos auxiliares. Antes de copiar software de comparables o redistribuir contenido:
- revisar licencia del repositorio y dependencias;
- respetar términos y avisos de fuente;
- preferir estándares abiertos y formatos documentados;
- atribuir el origen;
- conservar hash y enlace;
- separar datos gubernamentales reutilizables de materiales protegidos;
- no copiar marca, identidad visual o apariencia que sugiera afiliación oficial.

La arquitectura puede aprender de patrones y estándares sin copiar código, diseño protegido ni contenido fuera de licencia.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Patrones de herramientas open source aplicados a arancel-mx](../architecture/open-source-patterns.md)
- [Benchmark de clasificación asistida](../classification-benchmark.md)
