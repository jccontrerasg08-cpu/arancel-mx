# Operación autónoma de bajo costo

Estado: diseño de operación recomendado. No habilita publicación jurídica automática.

## Decisión de arquitectura

Mantener el runtime sin servicios siempre encendidos. Usar GitHub Actions para trabajos programados/event-driven, Git como historial auditable, releases inmutables para paquetes públicos y el sitio estático existente para distribución. No introducir Temporal, Dagster, Prefect, Neon/Postgres, Redis, Kafka ni un worker 24/7 mientras el volumen no lo justifique.

Los proyectos de referencia aportan patrones, no infraestructura que debamos replicar:

- **Legalize:** documentos normativos versionados como archivos y reformas como commits; útil para reconstrucción temporal y diffs reproducibles.
- **Panopticon:** fuentes oficiales, bytes originales, hashes separados para payload/texto/provenance y diffs deterministas; no confundir el instante de observación con la entrada en vigor.
- **legislation.gov.uk:** feeds Atom/XML, metadatos, APIs y efectos estructurados; preferir interfaces oficiales estructuradas antes de scraping.
- **Codify:** extracción estructural y validación offline de documentos; mantener la extracción determinista y reservar modelos para asistencia opcional.

## Topología barata

| Necesidad | Primera opción | Fallback | Condición de bloqueo |
| --- | --- | --- | --- |
| Orquestación | GitHub Actions programado y manual | Re-run del job fallido; ejecución local reproducible | No continuar si falta evidencia del run previo |
| Estado pequeño | Ledger JSONL hash-chained en rama protegida | Restaurar último checkpoint válido y reproducir eventos | Cadena rota, hueco temporal o conflicto |
| Transporte entre jobs | Actions artifacts con manifest y hashes | Re-descargar fuente oficial y verificar el hash esperado | Artifact ausente + fuente distinta/no disponible |
| Evidencia histórica | Objetos comprimidos y direccionados por SHA-256 en releases/repositorio público | Re-captura de URL oficial solo si bytes/hash coinciden | No reconstruir bytes distintos como si fueran originales |
| Cola | Outbox JSONL durable, claves idempotentes | Recalcular pendientes desde ledger | No emitir operación duplicada |
| Datos publicados | Release/tag inmutable + static API | Mantener última release válida | No sobrescribir tag ni servir un bundle no verificado |
| Monitor | Workflow scheduled y canary HTTP | Re-run manual + issue deduplicado | Marcar degraded/stale, nunca verde por ausencia de alerta |
| Notificación | GitHub Issues/Actions summary | Log estructurado y artefacto diagnóstico | Conservar incidente aunque falle el aviso |
| Revisión jurídica | Aprobación humana trazable en GitHub | Mantener candidato en shadow mode | Sin aprobación no hay certificación legal |

## Política de fallbacks

1. **HTTP 429/5xx/timeout:** respetar Retry-After; backoff exponencial con jitter; máximo de intentos; circuit breaker por host. No martillar la fuente.
2. **Respuesta vacía, HTML inesperado o schema cambiado:** no tratar como día sin cambios; registrar degradación, preservar bytes y abrir incidente.
3. **Fuente primaria caída:** usar una fuente secundaria únicamente para descubrir/triage. No sustituye la evidencia oficial requerida para certificar.
4. **SIDOF e índice DOF discrepan:** conservar ambas capturas, marcar conflicto y bloquear cierre del checkpoint.
5. **PDF escaneado, tabla partida o layout desconocido:** clasificar como UNKNOWN y solicitar revisión; nunca inferir silenciosamente.
6. **Artifact temporal expirado:** intentar restaurar desde el ledger/evidence store durable; si no está, re-capturar y comparar SHA-256. Si no coincide, quarantine.
7. **Runner cancelado:** reanudar desde checkpoint validado; el paso debe ser idempotente y no volver a emitir efectos ya registrados.
8. **Dos workers compiten:** lock del ledger + clave idempotente por fuente/edición/hash/parser. Un único escritor; conflictos se reintentan después de leer el nuevo head.
9. **Publicación o canary falla:** detener promoción y conservar la última release válida. Rollback solo a una release cuya attestation y hashes se vuelvan a verificar.
10. **Servicio de notificación falla:** no revertir el estado del pipeline; dejar incidente durable y reintentar notificación separadamente.
11. **Certificado ausente, expirado o inválido:** bloquear el camino legal, incluso si el dataset es no_change.
12. **No hay fallback verificable:** detener el flujo afectado, mostrar la última fecha de datos y alertar.

## Controles de costo

- Ejecutar consultas incrementales por ventana temporal; backfill histórico solo bajo demanda o en lotes acotados.
- Cachear respuestas por URL + ETag/Last-Modified cuando el servidor los soporte; validar siempre el hash del contenido recibido.
- Compartir descargas y manifests entre jobs por artifact, sin volver a descargar el mismo instrumento en cada job.
- Evitar matrices grandes y runners self-hosted; usar un runner hosted por etapa y timeouts explícitos.
- Separar CI de PR (fixtures offline) de probes oficiales (pocos, programados y con límites).
- No ejecutar LLM, OCR de pago ni navegador headless en cada ciclo. OCR solo para PDFs sin texto y con revisión humana; el parseo normal debe ser determinista.
- No duplicar monitorización si GitHub Actions, Pages y Vercel ya exponen health checks suficientes.
- Medir minutos de Actions, almacenamiento, descargas y llamadas externas por workflow. Poner límites y alertar antes de añadir infraestructura.
- Mantener artifacts temporales con retención corta y evidencia legal crítica fuera de esa retención. No confundir 90 días de artifact retention con archivo permanente.

## Reglas de seguridad

- El job que descarga/parsea documentos no recibe tokens con permisos de escritura.
- El escritor del ledger recibe solo permiso de contenido estrictamente necesario y no procesa documentos.
- Separar publicación de datos de certificación jurídica. Un release de datos no debe afirmar que todos los cambios legales fueron interpretados.
- Proteger la rama de ledger contra force-push/borrado y validar toda la cadena antes de anexar.
- Si la escritura de ledger falla, no avanzar checkpoint.
- Nunca guardar secretos, tokens o datos personales en el ledger ni en artifacts públicos.

## Criterios para añadir infraestructura pagada

Solo considerar almacenamiento de objetos externo o un orquestador durable si se demuestra al menos uno de estos límites:

- GitHub storage/bandwidth/retención ya no cubre el volumen de evidencia.
- La cola necesita concurrencia sostenida que Actions no puede ofrecer.
- El RTO/RPO requerido no puede satisfacerse con snapshots y restore probados.
- El costo medido de Actions/reintentos supera el costo total de una alternativa.

Antes de contratar, medir volumen mensual de bytes originales, crecimiento del ledger, número de ejecuciones, minutos de runner, tasa de reintentos y tiempo humano de revisión. No contratar por anticipado.

## Fases ejecutables

1. Añadir locking inter-proceso y append incremental al ledger; probar escritores concurrentes y cadena hash.
2. Crear rama durable con protección; migrar checkpoint actual sin perder historia; validar restauración en runner limpio.
3. Añadir outbox idempotente y workers reanudables, manteniendo los permisos separados.
4. Persistir objetos de evidencia relevantes por SHA-256 y generar manifiestos verificables.
5. Producir inventario completo de instrumentos y operaciones, incluyendo UNKNOWN.
6. Conectar revisión humana, baseline fijado, replay independiente y reconciliación.
7. Emitir certificado verificable y probar el gate en built/no_change/Pages/API.
8. Inyectar fallos y verificar recuperación/rollback antes de cualquier activación.

No marcar una fase como terminada por tener documentación: requiere pruebas ejecutadas y evidencia de restauración/recuperación.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Proceso de publicación](../release-process.md)
- [Observabilidad del servicio público](public-service-observability.md)
