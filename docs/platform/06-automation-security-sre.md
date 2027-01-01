# 06. Automatización, seguridad y operación

## 1. Objetivos operativos

- Coste bajo y predecible.
- Reejecución idempotente.
- Recuperación sin perder la última release válida.
- Separación entre captura, revisión y publicación.
- Diagnóstico de fallos sin depender de una sesión de ChatGPT.
- Cero secretos en repositorio, artefactos o logs.
- Ningún cambio jurídico se publica por una ruta alternativa.

## 2. Automatizaciones

| Flujo | Frecuencia objetivo | Salida | Permisos |
|---|---|---|---|
| DOF discovery | Según cadencia acordada y límites de la fuente; hoy existe workflow programado | Ledger, capturas nuevas, issues | Read + artefactos de candidato. |
| SNICE tariff/NICO refresh | Según disponibilidad oficial y ventana de actualización | Dataset candidato y reporte de diferencias | Read + artefactos de candidato. |
| Otras fuentes | Cadencia específica por SLA de colección | Capturas y estado de cobertura | Read. |
| Parser/reconciliation | Por cada lote capturado | Inventario, métricas, cuarentena | Read + artifacts. |
| Human review | Por instrumento que cambie salida | Decisiones firmadas | Permiso de revisión, sin publicar. |
| Replay/certification | Por candidato aprobado | Certificado | Permiso restringido de atestación. |
| Release/promotion | Sólo tras todos los gates | Release inmutable y alias | Write limitado. |
| Canary | Después de publicación | Digest/HTTP/contrato | Read público. |
| Dependency/security watch | Diario o semanal según criticidad | Alertas/PR | Sin despliegue automático. |
| Link/source health | Diario con rate limits | Estado de fuente | Read. |

No crear cuatro cron jobs independientes por cada fuente si pueden agruparse por colección. Evitar colisiones con concurrency groups y conservar los runs pendientes importantes.

## 3. Seguridad por diseño

### Red y captura
- Allowlist de host y esquema HTTPS.
- Validar DNS/redirects; bloquear loopback, link-local, RFC1918, metadata endpoints y cambios a IP privadas.
- Limitar bytes, tiempo, redirects, páginas, filas, profundidad y descompresión.
- Mitigar ZIP/XML bombs y archivos polimórficos.
- Validar MIME con firma real del archivo, no sólo Content-Type.
- Sanitizar nombres de archivo y rutas.
- No ejecutar macros, scripts, JavaScript ni contenido activo.

### Procesamiento
- Jobs efímeros y permisos mínimos.
- Checkout sin persistir token para procesos que parsean fuentes externas.
- Parsers sin red salvo paso explícito de captura.
- Dependencias fijadas y actualizaciones controladas.
- Límites de memoria/CPU/tiempo.
- Cuarentena de artefactos y logs sin datos personales.

### Publicación
- Separar identidad de build, review, certification y release.
- OIDC/attestations cuando la plataforma lo soporte.
- Protección de environments y branch protections.
- Release inmutable; no sobrescribir tags.
- Promoción de `latest` sólo después del canario.
- Publicación manual como fallback explícito y auditado, nunca bypass del certificado.

## 4. Idempotencia y concurrencia

- Identidad de captura por fuente + recurso + hash + timestamp/versión observada.
- Reejecutar una misma captura no duplica instrumentos ni efectos.
- Escrituras de ledger con lock, append-only y flush/fsync según sistema.
- Writes atómicos: temp file + fsync + rename.
- Concurrency group por colección mutable.
- Lock de publicación global para evitar dos releases compitiendo.
- Orden determinista de filas, JSON, manifests y checksums.

## 5. Reintentos y fallbacks

| Fallo | Respuesta |
|---|---|
| 429 | Respetar Retry-After, backoff con jitter y límite. |
| 5xx/timeout | Reintentos acotados; preservar snapshot anterior. |
| 404 | Registrar observación; verificar índice/historial antes de tratarlo como retiro. |
| Host nuevo | Bloquear hasta allowlist review. |
| MIME inesperado | Cuarentena. |
| Parser/schema drift | No usar parser permisivo; issue con fixture. |
| Archivo truncado | Detectar por EOF, tamaño, páginas/filas y checksums; bloquear. |
| Runner interrumpido | Checkpoint por etapa y reanudar sin duplicar. |
| Artefacto expirado | Reconstruir desde capturas inmutables; si no existen, no certificar. |
| Canario fallido | Revertir alias/promoción a último digest conocido bueno. |

## 6. Observabilidad

Métricas mínimas:
- Descubrimientos por fuente/colección.
- Capturas válidas, fallidas, vacías y duplicadas.
- Latencia y bytes por fuente.
- Antigüedad de última captura y última verificación.
- Páginas/filas/tablas detectadas vs extraídas.
- Operaciones jurídicas por tipo y desconocidas.
- Cobertura por dominio y periodo.
- Reconciliaciones fallidas y cuarentenas.
- Tiempo de parser/replay/certificación.
- Tamaño de artefactos, releases y coste de CI.
- Resultado de canarios y digest servido.

Alertas:
- Fuente crítica stale.
- Caída abrupta de volumen/filas.
- Documento nuevo no parseado.
- Operación desconocida.
- Gate omitido o fallo de certificado.
- Diferencia entre digest publicado y servido.
- Crecimiento de tiempo/coste por encima de umbral.
- Tarea programada fallida o sin corridas recientes: lo cubre el [vigilante de la automatización](../operations/public-service-observability.md#vigilante-de-la-automatización) (un issue `automation-alert` por tarea, cerrado al recuperarse).

## 7. Objetivos de servicio propuestos

Estos son objetivos iniciales a validar con métricas, no compromisos ya alcanzados:
- Recuperar la última release válida en menos de 30 minutos.
- RPO de datos publicados: cero para releases inmutables; capturas candidatas pueden retrasarse sin afectar release anterior.
- RTO de pipeline: 4 horas para restaurar capacidad de construir candidato.
- Frescura por fuente: SLA definido individualmente; no imponer un único SLA a DOF, SNICE, estadísticas y tratados.
- 100% de artefactos publicados con manifest y checksums.
- 100% de cambios jurídicos publicados con evidencia, revisión, replay y certificado.
- Cero rutas de publicación que omitan el gate.

## 8. Coste

- Usar runners hosted bajo demanda y cache de dependencias.
- Separar jobs offline de probes de red para que una caída de fuente no invalide pruebas deterministas.
- Evitar instalar dependencias de OCR/ML en el job de build si no son necesarias.
- Retención de candidatos corta; originales de release y evidencia con política definida.
- Deduplicación por hash.
- Publicar índices estáticos precomputados para consultas frecuentes.
- Medir minutos de Actions, almacenamiento, egress, builds de Vercel y PyPI antes de escalar.
- No ejecutar LLM en cada documento; sólo como ayuda acotada y nunca como autoridad legal.

## 9. Runbooks mínimos

- Fuente oficial no disponible.
- Fuente cambió esquema/host.
- Parser produjo caída de registros.
- Documento con tabla partida o PDF escaneado.
- Revisión legal rechazada.
- Replay no determinista.
- Release falló a mitad de publicación.
- API/Web sirven digest viejo o mixto.
- Rollback y reconstrucción de release.
- Rotación/revocación de token comprometido.

Cada runbook incluye detección, impacto, decisión de stop/go, comandos, evidencia que guardar, rollback, comunicación y responsable.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Observabilidad del servicio público](../operations/public-service-observability.md)
