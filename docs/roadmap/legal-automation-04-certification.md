# Fase 04: certificación y operación autónoma

Qué tiene que demostrar el proyecto antes de publicar un cambio jurídico sin intervención, y cómo lo ensaya hoy en sombra. Es para quien mantenga la certificación o decida habilitar la publicación.

Estado: implementación parcial en shadow mode; publicación jurídica no habilitada. PR [#429](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/429) se integró en `main` mediante el commit squash `74692d6` el 2026-12-20. Integra replay/reconciliación de evidencia en modo sombra, pero no cumple todavía la certificación completa de esta fase. Depende de 01-03 y requiere cerrar los gaps enumerados abajo.

Arquitectura objetivo, flujo de estados, contratos de durabilidad, permisos, gate, observabilidad y matriz de recuperación: [Arquitectura de referencia de automatización jurídica](../architecture/legal-automation-reference-architecture.md).

## Dependencias y estado de integración

| Etapa | Entrega a la siguiente etapa | Estado |
| --- | --- | --- |
| Descubrimiento DOF | Notas, fechas y resultado por edición | `watch_dof` conserva cobertura de consulta |
| Registro durable | Checkpoint verificado e identificadores de origen | El ensayo restaura el registro desde Actions. La captura documental es una etapa aparte |
| Operaciones | Operaciones canónicas con SHA-256, fuente y vigencia | Modelo y extracción parcial. Faltan tipos y cobertura histórica |
| Reconciliación | Diferencias por campo e intervalo con denominador explícito | El ensayo puede comparar una referencia suministrada con el estado de DuckDB |
| Aplicación | Estado candidato y resultado por operación | Transacciones en el ensayo. El orden por dependencias se prueba en el borrador #392 |
| Certificación | Evidencia de cobertura, hashes y resultado bloqueante | La certificación del bundle oficial sigue operativa. `legal-shadow-coverage.yml` certifica a diario, en sombra, la cobertura de descubrimiento de la última semana. Falta unirla con la validación legal independiente |
| Publicación | Release inmutable autorizada | El pipeline oficial sigue su ruta vigente. El ensayo legal permanece aislado |
| Verificación y restauración | Identidad pública comprobada y evidencia de recuperación | El canario verifica SHA-256 del sitio. Falta ensayar la restauración del flujo legal completo |

## Cambios

Reutilizar .github/workflows/official-data-pipeline.yml, certification/bundle.py, release/package.py, static_api.py y scripts/fetch_previous_release.py. Integrar primero en shadow mode sin publicación; luego gate obligatorio antes de no_change, materialización y publicación. Verificar independientemente el reporte semántico y evidencia, no confiar en un booleano generado por el builder.
Fingerprint determinista de fuentes, parsers, registros, configuración, esquema, dependencias bloqueadas y transiciones de vigencia; reconstruir al cambiar lógica o cruzar fecha efectiva aunque bytes oficiales no cambien. Distinguir cambio de código irrelevante. Mantener releases inmutables y resolver colisiones de versión intradía sin sobrescribir.
NOM: distinguir disponible, carried_forward y unavailable, fecha de fuente y última comprobación; nunca presentar dato viejo como vigente verificado. API: distinguir recurso faltante de colección vacía. Publicar estado de cobertura, última revisión exitosa, divergencias explicadas y pendientes; no filtrar secretos ni documentos no autorizados.

## Aceptación

CI completa, replay real, canario live, dry run oficial, igualdad DuckDB/CSV/JSON/API, SHA256 y attestations, pruebas E2E, rollback y fallos inyectados (SIDOF, SNICE, PDF, publicación). Cero operaciones sin evidencia, cero cambios inexplicados, cero huecos silenciosos. 100% de operaciones detectadas contabilizadas como aplicadas, futuras, fuera de alcance o bloqueadas; no equivale a 100% de interpretación de cualquier decreto. Bloquear publicación ante desconocidos relevantes. Mantener última release válida y mostrar posible desactualización.

## Runbook

Alerta deduplicada con nota, hash, etapa, fracciones, error y acción; reintentos acotados y recuperación desde checkpoint. Revisar shadow reports y fixtures antes de habilitar gate. No desactivar controles para obtener CI verde. Sin Neon, sin nuevos servicios obligatorios, sin dependencia de IA en runtime. Documentar limitaciones en README y guía de operación. No merge ni publicación hasta validación y autorización aplicable.

## Disposición explícita de instrumentos bloqueados

El inventario de revisión admite `disposition: "blocked"` únicamente con
`operation_ids: []` y una razón no vacía. La cobertura conserva el identificador
de nota y la razón en `candidate_notes_blocked`, pero el resultado de cobertura
permanece en fallo: documentar un bloqueo no equivale a resolver el instrumento,
a completar su interpretación ni a autorizar publicación. Si aparecen operaciones
para una nota declarada bloqueada, la diferencia de operaciones también bloquea
el ensayo. La disposición es un registro técnico de trabajo pendiente, no una
conclusión jurídica.

## Ensayo local de reproducción

```sh
python -m scripts.rehearse_legal_shadow --baseline baseline.json \
  --operations operations.json --evidence-dir evidencia --as-of 2026-12-10 \
  --reference referencia.json --discovery-report dof-watch.json \
  --discovery-window 2026-12-08 2026-12-10 \
  --instrument-review instrumentos-revisados.json
```

Las operaciones provienen del modelo `LegalOperation.to_dict()`. Cada archivo de evidencia se guarda
con su SHA-256 como nombre. El baseline contiene filas con `code`, `field`,
`value`, `effective_from` y, opcionalmente, `effective_to` exclusivo.

El ensayo verifica los bytes y las identidades antes de reproducir el lote.
Usa DuckDB en memoria e informa un resultado por operación. En caso de fallo
termina con código distinto de cero y no emite una certificación parcial.
El informe tiene `publishable: false`. La captura de fuentes, el baseline
oficial y la ejecución dentro de Actions todavía se integran por separado.

`--reference` compara las filas de DuckDB después de aplicar el lote con una
proyección preparada por separado. La referencia incluye todos los intervalos
esperados del alcance ensayado y declara `effective_to: null` para intervalos
abiertos. El reporte incluye las huellas de ambas proyecciones, los conteos y
las diferencias. Una referencia vacía o un desacuerdo conserva el informe y
produce salida no exitosa. La coincidencia solo acredita el alcance de la
referencia entregada.

`--discovery-report` enlaza el inventario del watcher con el lote del ensayo.
Selecciona el periodo esperado con `--discovery-window INICIO FIN`. Las fechas
son inclusivas y deben elegirse a partir del alcance del ensayo. Sin esa ventana,
el resultado conserva el diagnóstico y marca la cobertura como incompleta.
También falla si faltan fechas, si hay fechas repetidas o fuera del periodo,
si hay notas sin título, si un candidato carece de operaciones o si una
operación corresponde a una nota ajena al inventario o con otra fecha.
La coincidencia acredita el inventario y el periodo entregados.

El watcher puede archivar el catálogo reciente del DOF y los índices de las
ediciones publicadas de cada día revisado. Ejecuta `scripts.watch_dof` con
`--dry-run --edition-catalog-dir evidencia --verify-index-headings` y
`--ledger dof-ledger.jsonl`. Guarda el SHA-256 de `edition_catalog.sha256`
que contiene el reporte del watcher. Si el catálogo registra una edición
ausente en SIDOF, el watcher conserva el índice disponible y marca la fecha
para volver a revisarla. En el ensayo agrega
`--edition-catalog-sha256 SHA256 --discovery-ledger dof-ledger.jsonl`.
Agrega `--require-index-coverage` para exigir un índice verificado por cada
edición del periodo. Si falta uno, el ensayo conserva el diagnóstico y
devuelve una salida no exitosa.

Usa también `--sidof-evidence-dir evidencia` en el watcher y
`--require-sidof-captures` en el ensayo para comprobar los JSON originales de
SIDOF de todo el periodo. Las capturas conservan la URL y el SHA-256 por
fecha. El ensayo vuelve a leer las notas y compara sus identificadores y
campos con el último evento de cada día en el registro. Así detecta omisiones
en el registro, incluso para notas fuera del índice público. El control
abarca las respuestas recibidas del servicio oficial.
El ensayo verifica la captura y la cadena del registro, compara los números y
tipos de edición y documenta las ediciones faltantes o inesperadas. La
comparación exige un periodo estrictamente interior al catálogo reciente,
porque el primer y último día del listado pueden ser parciales. Esto
comprueba las ediciones del catálogo para ese periodo. El ensayo vuelve a
obtener los candidatos arancelarios del registro con las reglas del watcher
y señala cualquier nota omitida, añadida o con metadatos distintos en el
reporte resumido. La coincidencia se limita a las notas capturadas y a las
reglas vigentes de selección. Para cada índice de encabezados archivado,
el ensayo también compara los enlaces visibles de notas con el registro de
esa fecha y edición. Las omisiones aparecen en `index_note_checks` y las
ediciones sin un índice verificado aparecen en `editions_without_verified_index`.
Si el catálogo lista dos ediciones del mismo tipo en un día, se requiere un
identificador de edición para asignar sus notas.
La cobertura de las notas fuera de los índices visibles y la certificación
jurídica aún requieren validación.

`--instrument-review` recibe una lista de objetos con `note_id` y
`operation_ids`. Cada nota candidata requiere una revisión con el conjunto
completo de operaciones esperado. El ensayo identifica las operaciones que
faltan o sobran y las revisiones que no corresponden al inventario. Los
identificadores canónicos vinculan cada operación a sus campos y al SHA-256
de la evidencia. La revisión del alcance y el contenido jurídico sigue el
procedimiento de certificación.

Para una operación extraída de una edición completa de SIDOF, conserva el PDF y
el HTML de la ficha en `--evidence-dir`, cada uno con su SHA-256 como nombre.
Antes de ejecutar DuckDB, el ensayo verifica ambos archivos y comprueba que la
ficha identifique la nota y la edición de la operación. Una ficha ausente,
alterada o que corresponda a otra nota o edición detiene el ensayo.
Cuando el lote incluye un inventario del watcher, el ensayo compara también
el número y el tipo de edición del inventario con la ficha verificada.
`sidof_edition_checks` registra ambos valores. Una edición ausente o distinta
en el inventario impide declarar la cobertura completa.

Para conservar los índices originales durante una vigilancia de ensayo, agrega
`--heading-evidence-dir evidencia` a `scripts.watch_dof` junto con
`--verify-index-headings`, `--ledger` y `--dry-run`. El monitor guarda el
HTML con su SHA-256 como nombre.

Cuando el inventario trae comprobantes de encabezados, el ensayo vuelve a
calcular el SHA-256 del archivo en `--evidence-dir` y comprueba la fecha,
la edición y los identificadores en ese HTML. Un archivo ausente, alterado o
incompatible bloquea la cobertura y queda identificado en
`heading_evidence_failures`. El ensayo también señala cualquier encabezado que
figure como candidato, nota sin resolver u operación.

Para reconciliar los NICO de las fracciones cuyo IGI o IGE cambió, agrega
`--nico-baseline DUCKDB SHA256 --nico-reference DUCKDB SHA256`. Usa cortes
publicados que se hayan verificado antes. El corte inicial debe preceder al
primer cambio y el de referencia debe coincidir con `--as-of`. El ensayo lee
ambos en modo de solo lectura y usa la relación explícita
`values_from_level = 'fraccion8'` del corte inicial para proyectar la tarifa
vigente de la fracción a sus NICO. Para cada fracción seleccionada, el ensayo
compara ambos impuestos, también cuando el lote sólo modifica uno. El valor sin
operación debe mantenerse en el estado reproducido durante todo el periodo
entre cortes y coincidir con el corte inicial tanto en la fracción como en sus
NICO. La comprobación detecta cambios temporales y huecos en esa vigencia. Un
NICO añadido, ausente o con un valor distinto queda visible en el
reporte. Los cambios de clasificación y sus intervalos requieren evidencia y
reconciliación propias.

La prueba `test_rehearsal_with_tarifa16_official_evidence` enlaza la nota SIDOF
5800977 con el PDF oficial de `tarifa16` que conserva el repositorio. Verifica
el SHA-256, extrae la fila `9803.00.01` y reproduce el cambio de IGI de `10` a
`Ex.` en su fecha de inicio. La prueba toma la vigencia y la tasa de referencia
del registro de instrumentos revisado. La tasa posterior al vencimiento exige
evidencia y una operación explícita en el replay.


## Artefacto de certificación por instrumento (sombra)

El contrato canónico vive en `schemas/instrument-certification-v1.schema.json` y
`arancel_mx.certification.instrument_certificate`. El artefacto ata, para un
instrumento:

- identidad inmutable (`instrument_id`, `note_id`, `edition_id`, `edition_name`);
- URLs oficiales y SHA-256 de los documentos fuente;
- fechas de publicación y vigencia;
- alcance arancelario y las operaciones propuestas exactas;
- versiones de parser y esquema;
- identidad de la release baseline (`release_id` y SHA-256);
- huellas del reporte de descubrimiento y de la revisión por instrumento;
- estado de autenticidad de firma, que permanece `unverified` o
  `not_applicable`.

Cuando el instrumento cita una edición SIDOF, el verificador exige el PDF de
esa edición, comprueba que la firma PKCS#7 cubre el documento completo, valida
el digest y encadena el certificado del firmante a los anclas fijadas de
Banxico `0005` y SAT `AC-Sat1190`. Una firma ausente, inválida o fuera de esa
cadena bloquea el ensayo. El informe registra integridad de firma, no
autenticidad: la autorización del firmante, la revocación y un tiempo de firma
independiente siguen sin probarse.

HTTPS, el hostname oficial y el SHA-256 identifican bytes capturados. No
prueban la autenticidad de la firma del DOF, la autorización del firmante, la
revocación ni un tiempo de firma independiente. El artefacto no incluye
`publishable` ni `release_gate_passed`.

El verificador independiente (`scripts/verify_instrument_certificate.py`)
vuelve a leer la evidencia, recalcula hashes e identificadores de operación,
repite la cobertura de descubrimiento y compara la baseline fijada. Exige
también el catálogo de ediciones, el registro diario, un índice verificado
por cada edición del periodo y las capturas SIDOF de cada fecha. Después
vuelve a extraer las operaciones IGI/IGE del PDF fijado, las reproduce
contra una baseline legal fijada y reconcilia el estado con una referencia
preparada por separado. Si una fila queda bloqueada, si la extracción no
coincide con el lote certificado o si la referencia no cuadra, rechaza el
instrumento entero. No acepta un booleano de publicación producido por el
constructor. Falla cerrado ante evidencia ausente, fuente alterada,
baseline obsoleta, descubrimiento incompleto, candidato sin resolver,
instrumento parcial o bloqueado, y operaciones `UNKNOWN`. El resultado
conserva `publishable: false`. Esta pieza no se conecta al pipeline oficial
ni cambia `legal_certification.status`. La coincidencia acredita el alcance
de la referencia entregada; no certifica el dataset completo.
Las operaciones de actualización de IGI, IGE, descripción y unidad pueden
reproducirse en sombra. Cualquier otra clase —altas, bajas, NICO, tasas
temporales o escalonadas, abrogación, corrección u `UNKNOWN`— bloquea el
instrumento entero y queda nombrada en el error. Un efecto no soportado no
desaparece del lote.
El ensayo también exige dos cortes DuckDB fijados por SHA-256: uno anterior
al cambio y otro en la fecha de corte. Compara la herencia NICO de las
fracciones cuyo IGI o IGE cambió. Un corte ausente, un hash distinto, un
padre que no hereda o un NICO añadido o ausente bloquean el instrumento.
La coincidencia cubre ese alcance, no el dataset completo.
Si el PDF fijado contiene un transitorio, el verificador exige las fechas
de vigencia revisadas por separado y comprueba que coinciden con el
artefacto. No interpreta el transitorio: el informe deja
`transitory_provisions.interpretation` en `unverified`. Un transitorio sin
esa disposición, o con fechas distintas, bloquea el instrumento.
Un registro de descubrimiento ausente bloquea el ensayo como evidencia
faltante. Una cadena alterada del registro también bloquea. Tras restaurar
la evidencia, un reintento debe repetir el mismo informe en sombra.
Un instrumento revisado como `no_change` exige alcance arancelario no vacío,
cubierto por la baseline y la referencia fijadas, y reconcilia la herencia
NICO de esas fracciones aunque no haya cambio de cuota.

```sh
python -m scripts.verify_instrument_certificate --artifact instrumento.json \
  --evidence-dir evidencia --baseline baseline.json \
  --expected-baseline-release-id data-YYYY.MM.DD \
  --expected-baseline-sha256 SHA256 \
  --discovery-report dof-watch.json --discovery-window INICIO FIN \
  --instrument-review instrumentos-revisados.json \
  --edition-catalog-sha256 SHA256 --discovery-ledger dof-ledger.jsonl \
  --legal-baseline legal-baseline.json \
  --expected-legal-baseline-sha256 SHA256 \
  --reference referencia.json --expected-reference-sha256 SHA256 \
  --as-of YYYY-MM-DD --article "Artículo Único" --scope fraction \
  --edition-pages PRIMERA ULTIMA
```

## Estado de integración actual

El trabajo shadow de PR #429 está fusionado en `main` mediante `74692d6` y no autoriza publicación. La pipeline operativa actual aún no consume un certificado jurídico independiente que cubra el universo de instrumentos, revisión autenticada, replay independiente y reconciliación semántica. Además, la ruta `no_change` omite `publish`, pero puede ejecutar `pages`; esa ruta también debe quedar protegida por el gate antes de habilitar publicación jurídica automática. Ver [CURRENT-STATUS](../platform/CURRENT-STATUS.md).

## Ensayo diario en Actions

`legal-shadow-coverage.yml` corre cada día a las 15:43 UTC, a mano y al cambiar su propio archivo. Descubre solo los días de la ventana con
`--edition-catalog-dir` y `--sidof-evidence-dir`, y ejecuta el ensayo con lote vacío sobre los días estrictamente
interiores al catálogo (de hace cinco a hace dos días, hora de la Ciudad de México), con
`--require-index-coverage`, `--require-sidof-captures` y `--pending-review-ok`. El job falla si falta una edición, un
índice verificado o una captura, o si queda una nota sin título (`discovery_complete: false`). Un candidato arancelario
sin operaciones revisadas queda en el reporte y en su aviso `dof-candidate`, pero no hace fallar el job. Conserva
el reporte y la evidencia como artefacto por 30 días. Es solo lectura: no publica, no crea issues y el reporte
conserva `publishable: false`. Un resultado verde acredita la cobertura del periodo, no la interpretación jurídica.

## Relacionado

- [Estado de la automatización jurídica](legal-automation-status.md)
- [Arquitectura de referencia](../architecture/legal-automation-reference-architecture.md)
- [Certificación de producción](../production-certification.md)
- [Proceso de release](../release-process.md)
