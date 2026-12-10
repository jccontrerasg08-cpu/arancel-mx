# P0: Descubrimiento y captura legal
Estado: propuesta, no implementado. Sin Neon.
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
