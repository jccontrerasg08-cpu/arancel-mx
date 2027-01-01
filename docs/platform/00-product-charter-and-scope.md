# 00. Carta de producto y alcance

## 1. Misión

Hacer que el marco jurídico y los datos públicos del comercio exterior mexicano sean descubribles, navegables, versionados, citables, reutilizables por software y auditables. La referencia funcional es legislation.gov.uk: identificadores estables, texto estructurado, versiones temporales, efectos, feeds, API y descargas. La adaptación mexicana debe cubrir también datos operativos que no son legislación, sin confundirlos con ella.

## 2. Usuarios y trabajos por resolver

| Usuario | Necesidad principal | Resultado esperado |
|---|---|---|
| Importador/exportador | Entender qué instrumento o fuente oficial debe revisar | Vista documental y de cobertura, no una determinación personalizada. |
| Agente aduanal / consultor | Navegar fracciones, notas, medidas e instrumentos relacionados | Relaciones con evidencia, vigencia y advertencias. |
| Abogado / especialista regulatorio | Revisar reformas, transitorios y versiones | Texto por versión, efectos pendientes/aplicados y citas estables. |
| Analista económico | Cruzar nomenclatura, medidas y estadísticas | Datos tabulares con metodología y periodos. |
| Desarrollador / equipo de datos | Integrar datos en sistemas | API GET-only, JSON/CSV/Parquet, DuckDB, SDK y manifests. |
| Investigador / sociedad civil | Entender qué publicó una autoridad y cómo cambió | Historial, fuentes, diffs y reproducibilidad. |
| Mantenedor del proyecto | Actualizar fuentes sin romper la release | Ingesta idempotente, gates, observabilidad y rollback. |

## 3. Alcance funcional nacional

### A. Marco jurídico general
- Constitución y leyes federales relevantes para comercio exterior.
- Ley Aduanera, Ley de Comercio Exterior, LIGIE, Código Fiscal, leyes tributarias y leyes sectoriales.
- Reglamentos, decretos, acuerdos, resoluciones, reglas, circulares y disposiciones administrativas.
- Transitorios, fe de erratas, aclaraciones, modificaciones, derogaciones y abrogaciones.
- Versiones originales, consolidadas y reconstrucciones temporales, claramente diferenciadas.

### B. Tarifa y clasificación
- TIGIE/LIGIE, fracciones, NICO, unidades, descripciones, notas legales, reglas generales y complementarias.
- Correlaciones entre nomenclaturas y versiones del Sistema Armonizado.
- Tasas generales de importación/exportación, arancel-cupo y tasas temporales o escalonadas.
- Propuestas NICO y solicitudes, etiquetadas como propuestas y nunca como vigentes.
- Notas nacionales, tablas y anexos con trazabilidad.

### C. Regulaciones y medidas
- NOM y estándares que aparezcan en instrumentos oficiales.
- Permisos previos, avisos automáticos, autorizaciones y certificados.
- Cupos, asignaciones, salvaguardas, cuotas compensatorias y remedios comerciales.
- Restricciones por país, origen, uso, régimen, autoridad o periodo.
- Excepciones, notas, condiciones y fundamentos.

### D. Tratados y origen
- Tratados, acuerdos, protocolos, anexos y decisiones de comités.
- Reglas de origen generales y específicas por producto.
- Acumulación, de minimis, tránsito, certificación y verificación, cuando la fuente permita estructurarlo.
- Tasas preferenciales sólo cuando exista evidencia suficiente y se modele su condición; nunca por una mera coincidencia de país.

### E. Programas y procedimientos
- IMMEX, PROSEC, Drawback y otros instrumentos de fomento.
- Regímenes aduaneros, trámites, requisitos públicos, formatos, plazos y autoridades.
- Metadatos públicos de VUCEM y enlaces a procedimientos oficiales.
- Sin iniciar trámites, autenticarse ni almacenar expedientes.

### F. Datos económicos
- Estadísticas de comercio exterior de INEGI, Banxico y otras fuentes públicas.
- Importaciones/exportaciones por periodo, país, producto, valor, volumen y unidad, cuando la metodología lo permita.
- Indicadores derivados con fórmula, unidad, metodología, fecha de revisión y límites.
- Separación estricta entre estadística descriptiva y obligación jurídica.

## 4. Fuera de alcance (límites explícitos)

- Clasificación arancelaria oficial o dictamen vinculante de una mercancía.
- Asesoría legal, fiscal o aduanera individualizada.
- Garantizar cumplimiento de una operación o declarar que una mercancía puede importarse/exportarse.
- Presentar pedimentos, pagos, permisos, solicitudes o trámites.
- Acceder a cuentas, expedientes, padrones individuales o sistemas transaccionales.
- Sustituir el DOF, SNICE, SAT, ANAM, VUCEM, INEGI u otras autoridades.
- Predecir o inventar el contenido de un documento no accesible.
- Publicar automáticamente una interpretación legal no revisada.

## 5. Modelo de madurez y lenguaje público

Usar estados controlados y explicados:
- `CURRENT_VERIFIED`: cobertura del conjunto definido verificada con evidencia y controles completos.
- `CURRENT_PARTIAL`: hay datos actuales, pero el alcance está incompleto o limitado.
- `STALE`: la última observación excedió el SLA de la fuente.
- `DEGRADED`: la fuente o el proceso funciona parcialmente.
- `UNKNOWN`: no se pudo determinar el estado.
- `NOT_IN_SCOPE`: el dominio no está incorporado.
- `UNDER_REVIEW`: contenido detectado, pendiente de reconciliación o revisión.
- `PROPOSAL`: iniciativa o documento no vigente, sin promoverlo a obligación.
- `SUPERSEDED`: reemplazado por otra versión, conservando historia.

Nunca usar “completo”, “vigente” o “verificado” sin definir unidad, fecha, fuente y prueba.

## 6. Promesa del producto

Cada ficha debe responder:
1. ¿Qué es este objeto?
2. ¿Qué autoridad y documento lo respalda?
3. ¿Cuál es la versión y el periodo aplicable?
4. ¿Qué cambió y por qué?
5. ¿Qué tan completa es la cobertura?
6. ¿Qué evidencia puedo abrir o descargar?
7. ¿Qué no sabe o no determina arancel-mx?

## 7. Principios de producto

- Primero evidencia, luego interpretación.
- La ausencia de datos no es evidencia de ausencia.
- Una tasa general no equivale a una tasa preferencial o a un impuesto total.
- Fracción/NICO no determinan por sí solos RRNA ni elegibilidad.
- La estadística no es norma.
- Los portales transaccionales no son repositorios de expedientes.
- Las advertencias deben estar junto al resultado, no escondidas en términos legales.

## Estado de implementación y límites de confianza

Este capítulo describe el diseño y/o el área técnica correspondiente; no debe interpretarse como evidencia de que la cobertura nacional o la automatización jurídica estén completas. Para el estado verificable, los PRs y sus SHA, la separación entre el runtime LIGIE/NICO y el catálogo nacional propuesto, la cola de trabajo y los gates de publicación, consulta [CURRENT-STATUS.md](CURRENT-STATUS.md). Mantén la publicación jurídica deshabilitada hasta cumplir todos los criterios de certificación independiente. No activar fuentes, migrar el registro operativo ni promover datos a producción por inferencia.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
