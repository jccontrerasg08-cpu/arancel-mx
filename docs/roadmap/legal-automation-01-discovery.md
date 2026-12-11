# P0: Descubrimiento y captura legal
Estado: implementación parcial en borrador. Sin Neon.

El watcher admite un ledger local optativo con `--ledger RUTA`. Registra los
resultados de la consulta a SIDOF y vuelve a intentar las fechas fallidas aunque
queden fuera de la ventana reciente. Valida la cadena antes de consultar SIDOF.
El ledger guarda metadatos de descubrimiento. La conservación entre runners y
la captura de los documentos oficiales quedan pendientes.
## Cambios
- Reutilizar sources/sidof.py, sources/http.py, sources/capture.py, scripts/watch_dof.py y pipeline/official_sources.py.
- Persistir un ledger versionado de días, ediciones ordinarias y extraordinarias, notas, SHA256, URL final, estado y reintentos. Recuperar desde el último checkpoint confirmado, no limitar a siete días. Reconsultar ventana reciente para publicaciones tardías. Persistir en artefacto durable verificable, no caché efímera.
- Enumerar notas antes de filtrar; combinar título, organismo, referencias y contenido; registrar exclusiones justificadas. Contrastar con ledger Diputados; capturar PDF firmado y documento individual cuando exista, comprobar identidad y límites de páginas. No confundir edición completa con decreto.
- Un fallo parcial produce estado degraded y salida no exitosa; no avanzar checkpoint sobre huecos. Paginar issues y deduplicar por nota y hash; una revisión documental no equivale a aplicación.
- Estados discovered/captured/classified/pending/verified/applied/blocked; contenido modificado bajo mismo identificador exige revisión.
## Aceptación
Fixtures oficiales con URL/hash, días vacíos válidos, múltiples ediciones, caída parcial, JSON inválido, cambio de esquema, publicación tardía, duplicado, recuperación tras interrupción. No publicar si falta cobertura requerida. Subir diagnóstico incluso al fallar.
## Entrega
PR de implementación con pruebas offline y canario live de solo lectura. Dependencia para fase 02. No cambiar producción hasta fase 04.

## Bootstrap y recuperación del ledger

La ausencia o expiración del artefacto no equivale a un ledger nuevo. Las
ejecuciones programadas fallan de forma cerrada cuando no pueden restaurar
una cadena retenida. El único bootstrap permitido es una ejecución manual en
`main` con `bootstrap_ledger=true` y `publish=true`, después de verificar
por separado que no existe una copia histórica recuperable. Conservar el run
de bootstrap como génesis y desactivar el uso de esa opción inmediatamente
después. Una descarga o validación fallida nunca se convierte en bootstrap.
