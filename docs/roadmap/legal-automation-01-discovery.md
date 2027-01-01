# Fase 01: descubrimiento y captura del DOF

Cómo el proyecto encuentra cada publicación del DOF que puede tocar la Tarifa y guarda la evidencia oficial antes de leerla. Es para quien mantenga el monitor o revise su cobertura. Estado: implementación parcial en sombra, sin servicios nuevos.

El watcher admite un ledger local optativo con `--ledger RUTA`. Registra los
resultados de la consulta a SIDOF y vuelve a intentar las fechas fallidas aunque
queden fuera de la ventana reciente. Valida la cadena antes de consultar SIDOF.
El ledger guarda metadatos de descubrimiento. Los runners conservan la cadena
en artefactos de Actions. La captura de documentos oficiales se valida por separado.
## Diseño

- Reutilizar sources/sidof.py, sources/http.py, sources/capture.py, scripts/watch_dof.py y pipeline/official_sources.py.
- Persistir un ledger versionado de días, ediciones ordinarias y extraordinarias, notas, SHA256, URL final, estado y reintentos. Recuperar desde el último checkpoint confirmado, no limitar a siete días. Reconsultar ventana reciente para publicaciones tardías. Persistir en artefacto durable verificable, no caché efímera.
- Enumerar notas antes de filtrar; combinar título, organismo, referencias y contenido; registrar exclusiones justificadas. Contrastar con ledger Diputados; capturar PDF firmado y documento individual cuando exista, comprobar identidad y límites de páginas. No confundir edición completa con decreto.
- Un fallo parcial produce estado degraded y salida no exitosa; no avanzar checkpoint sobre huecos. Paginar issues y deduplicar por nota y hash; una revisión documental no equivale a aplicación.
- Estados discovered/captured/classified/pending/verified/applied/blocked; contenido modificado bajo mismo identificador exige revisión.

## Aceptación

Fixtures oficiales con URL/hash, días vacíos válidos, múltiples ediciones, caída parcial, JSON inválido, cambio de esquema, publicación tardía, duplicado, recuperación tras interrupción. No publicar si falta cobertura requerida. Subir diagnóstico incluso al fallar.

## Entrega

PR de implementación con pruebas offline y canario live de solo lectura. Dependencia para fase 02. No cambiar producción hasta fase 04.

## Ensayo manual con artefactos de Actions

El workflow manual `DOF ledger rehearsal` usa la salida del ensayo anterior
de la misma rama. Comprueba el SHA-256 y la cadena antes de reutilizarla. Una
corrida degradada conserva su diagnóstico y su ledger, pero sigue fallando
en Actions. Si el artefacto anterior falta, expiró o está alterado, la
restauración falla. Solo la primera corrida de una rama inicia sin historial.

El ensayo consulta SIDOF sin credenciales de escritura, no crea issues y no
ejecuta la publicación oficial. Los artefactos se guardan durante 30 días.
Si hubo una pausa, el watcher selecciona los huecos más antiguos, hasta
una ventana adicional por corrida. Los reintentos automáticos de fechas fallidas
fuera de la ventana también se acotan y rotan según el último intento. El
resultado indica si el atraso persiste.
Los días con notas sin título quedan pendientes y se vuelven a consultar con
el mismo límite. Esto incluye los días de un ledger anterior que conservan
un título vacío y quedaron registrados como completos. La nueva consulta se
agrega al historial y el checkpoint avanza cuando se resuelve el hueco.

Para comprobar si SIDOF incluyó encabezados de dependencia sin título, ejecuta
`python -m scripts.check_dof_index_headings 2026-12-11 2026-12-14`. La auditoría
compara cada identificador con el índice oficial de su fecha y edición y emite
la URL y el SHA-256 de cada respuesta. Las coincidencias ambiguas quedan
pendientes. El informe es de solo lectura y no modifica el checkpoint.

El pipeline oficial verifica los encabezados por identificador antes de
confirmar el día. El ensayo manual puede registrar esa evidencia con
`python -m scripts.watch_dof --dry-run --verify-index-headings --days 7 --ledger out/discovery.jsonl --result out/dof-watch.json`.
El registro conserva el título vacío y agrega la URL y el SHA-256 del índice a
la entrada confirmada. Cuando falta evidencia o el índice falla, el día sigue
pendiente aunque se hayan podido consultar otros índices de la fecha.

La pérdida de un artefacto requiere recuperar y verificar una copia antes
de reanudar la cadena. No equivale a empezar un registro nuevo.

El pipeline oficial exige un checkpoint para el watcher en ejecuciones de
producción. Para inicializar solo el registro, ejecuta `Official data pipeline`
en `main` con `bootstrap_ledger: true` y `publish: false`. La corrida consulta
SIDOF sin crear issues y guarda el checkpoint solo si este faltaba y la cadena
es válida. El registro nuevo cubre la ventana consultada. Los archivos de
producción se publican mediante su compuerta, independiente del watcher.


## Captura de ediciones firmadas en sombra

La opción `--signed-edition-evidence-dir` captura el PDF completo de cada edición
que contiene una nota arancelaria detectada. Agrupa las notas por edición, conserva
los bytes originales con SHA-256 y escribe un manifiesto atómico que enlaza el PDF
con la fecha, edición y todos los identificadores de nota. El límite de descarga es
200 MiB por PDF y no se siguen cambios de URL. Si SIDOF no declara el PDF, el
servidor entrega HTML, cambia la URL o falla la descarga, el día queda degradado y
el checkpoint no se confirma.

Ejemplo de ensayo sin publicación:

```sh
python -m scripts.watch_dof --dry-run --days 7 \\
  --ledger out/dof-ledger.jsonl --verify-index-headings \\
  --edition-catalog-dir out/evidence/indexes \\
  --sidof-evidence-dir out/evidence/sidof \\
  --signed-edition-evidence-dir out/evidence/signed-editions \\
  --result out/dof-watch.json
```

Esta captura preserva evidencia; no verifica la firma electrónica, la identidad ni
autorización del firmante, no interpreta el contenido y no certifica datos. Esas
comprobaciones permanecen en el procedimiento independiente de certificación.
La opción exige `--dry-run` y no habilita publicación ni mutaciones de GitHub. El workflow `legal-shadow-coverage.yml` guarda los archivos bajo `out/evidence/signed-editions` y adjunta `out/` como artefacto de ejecución con la retención configurada de 30 días; esto conserva evidencia operativa, no constituye un archivo legal permanente.


## Registro solo de anexado

`DiscoveryLedger.merge_extension()` y `scripts.merge_dof_ledger` definen cómo un futuro job aislado escribirá el
registro sin perder historia. La copia entrante tiene que validar su cadena SHA-256 completa y contener la cadena
durable como prefijo exacto de hashes de eventos. Repetir la misma copia no cambia nada; un recorte, una historia
divergente, una alteración o una entrada en la misma ruta se rechazan sin tocar el archivo durable. El reemplazo es
atómico y se sincroniza a disco.

Es una primitiva probada, **todavía no un almacén durable activo en CI**. El flujo diario de cobertura sigue guardando
su evidencia como artefacto por 30 días. Antes de habilitar escrituras hace falta:

1. Una rama dedicada para el registro con su propio ruleset: sin force-push ni borrado, y un solo camino de escritura.
   Hoy el ruleset `main-production` solo cubre la rama principal.
2. Separar el job de descubrimiento, de solo lectura, del job escritor con permisos mínimos. El job que descarga o lee
   documentos del DOF o SIDOF nunca tiene permisos de escritura.

No agrega servicios de almacenamiento ni publicación en producción.


## Versionado del registro

Los eventos nuevos incluyen `schema_version: 1` dentro del payload cubierto por
SHA-256. Los eventos históricos sin ese campo se leen como versión 0 para
permitir continuar la misma cadena sin reescribir su evidencia. Las versiones
desconocidas y los campos no declarados fallan cerrados. Una migración no
recalcula ni reemplaza hashes históricos: el siguiente evento se enlaza al
último hash existente y usa el esquema vigente.

## Relacionado

- [Estado de la automatización jurídica](legal-automation-status.md)
- [Fase 02: operaciones legales](legal-automation-02-legal-operations.md)
- [Monitor del DOF](../monitor-dof.md)
- [Arquitectura de referencia](../architecture/legal-automation-reference-architecture.md)
