# Vigilancia y publicación de cambios

El [panel de GitHub Actions](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/workflows/source-monitor.yml) se actualiza una vez al día, a las 13:17 UTC (07:17 en la Ciudad de México). GitHub puede retrasar las ejecuciones. Consulta el resumen de la corrida y descarga el artefacto `official-monitor` para ver el texto del transitorio, las filas y el SHA-256 de cada documento. La retención es de siete días. El registro histórico de descubrimiento del pipeline oficial se mantiene por separado.

## Qué se comprueba

El monitor consulta tres días de ediciones SIDOF y reintenta fechas pendientes. Las notas de SIDOF sin título suelen ser encabezados de dependencia: el monitor las comprueba contra el índice público del DOF (`dof.gob.mx`) con la misma función que usa el pipeline oficial (`fetch_index_headings`), y un encabezado confirmado deja de contar como nota sin clasificar. Si el índice no responde, el descubrimiento queda incompleto (advertencia y estado **Incompleto** en `/trust`), pero esa fecha no se reintenta ni hace fallar la corrida; solo se reintentan las fechas de SIDOF ilegibles. Cada seis horas compara las páginas de SNICE, Economía, SAT y Cámara de Diputados. Un cambio de una página puede ser editorial. El monitor no importa por sí solo anexos fiscales, permisos ni cupos. La alerta de una fuente inaccesible conserva la última huella conocida. Una nota nueva que requiere revisión genera un asunto deduplicado en la siguiente corrida de producción.

El monitor extrae las filas y los transitorios mediante reglas locales. La tarea programada no solicita permisos de inferencia ni envía documentos a un modelo. El panel conserva la evidencia para revisión jurídica.

## Decisiones

- Una enmienda revisada necesita el documento, la huella y la base SNICE registrados. Su entrada en vigor se calcula en Ciudad de México.
- Un decreto general nuevo solo puede confirmar tasas de una tabla completa cuando el PDF reconciliado, el transitorio simple y SNICE coinciden. Se exige concordancia de código, descripción, unidad, IGI e IGE. Un caso no respaldado requiere revisión. Las cuotas compensatorias se analizan aparte.
- Una propuesta no sustituye la tasa vigente. Revisa las discrepancias, las disposiciones escalonadas, las prórrogas y las excepciones en el documento enlazado. Registra la interpretación revisada y su evidencia en el inventario correspondiente antes de publicar.
- El flujo oficial revisa las fuentes a las 00:05, 05:17, 11:47 y 18:30 de Ciudad de México. Un fallo no autoriza sobrescribir una versión. Ante una caída de la fuente espera el reintento o ejecuta una prueba manual con publicación desactivada. Comprueba la recuperación en el resumen y la versión en `/data/v1/meta.json`.

Los conflictos permanecen en la cola de revisión después de los tres días de consulta. El monitor vuelve a descargar las notas y conserva la evidencia anterior si falla la descarga.

## Relacionado

- [Documentación de `arancel-mx`](README.md)
- [Decisión 0001: vigilancia diaria del DOF con SIDOF y ejecución por evento](decisions/0001-vigilancia-dof-sidof.md)
- [Triage del DOF como señal complementaria de investigación](research/dof-triage-consumer-contract.md)
