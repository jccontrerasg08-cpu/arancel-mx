# Vigilancia y publicación de cambios

El [panel de GitHub Actions](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/workflows/source-monitor.yml) se actualiza en los minutos 08 y 38 de cada hora. GitHub puede retrasar las ejecuciones. Consulta el resumen de la corrida y descarga el artefacto `official-monitor` para ver el texto del transitorio, las filas y el SHA-256 de cada documento. La retención es de siete días. El registro histórico de descubrimiento del pipeline oficial se mantiene por separado.

## Qué se comprueba

El monitor consulta tres días de ediciones SIDOF y reintenta fechas pendientes. Cada seis horas compara las páginas de SNICE, Economía, SAT y Cámara de Diputados. Un cambio de una página puede ser editorial. El monitor no importa por sí solo anexos fiscales, permisos ni cupos. La alerta de una fuente inaccesible conserva la última huella conocida. Una nota nueva que requiere revisión genera un asunto deduplicado en la siguiente corrida de producción.

GitHub Models recibe únicamente filas y texto público del DOF. La variable de repositorio `DOF_MODEL` permite elegir el modelo habilitado. El valor predeterminado es `openai/gpt-4o-mini`. La falta de permisos, cuota o disponibilidad deja el análisis determinista en funcionamiento. Las sugerencias requieren una cita literal vinculada al mismo código y no tienen acceso a la publicación.

## Decisiones

- Una enmienda revisada necesita el documento, la huella y la base SNICE registrados. Su entrada en vigor se calcula en Ciudad de México.
- Un decreto general nuevo solo puede confirmar tasas de una tabla completa cuando el PDF reconciliado, el transitorio simple y SNICE coinciden. Se exige concordancia de código, descripción, unidad, IGI e IGE. Un caso no respaldado requiere revisión. Las cuotas compensatorias se analizan aparte.
- Una propuesta no sustituye la tasa vigente. Revisa las discrepancias, las disposiciones escalonadas, las prórrogas y las excepciones en el documento enlazado. Registra la interpretación revisada y su evidencia en el inventario correspondiente antes de publicar.
- El flujo oficial revisa las fuentes a las 00:05, 05:17, 11:47 y 18:30 de Ciudad de México. Un fallo no autoriza sobrescribir una versión. Ante una caída de la fuente espera el reintento o ejecuta una prueba manual con publicación desactivada. Comprueba la recuperación en el resumen y la versión en `/data/v1/meta.json`.

Los conflictos permanecen en la cola de revisión después de los tres días de consulta. El monitor vuelve a descargar las notas y conserva la evidencia anterior si falla la descarga.
