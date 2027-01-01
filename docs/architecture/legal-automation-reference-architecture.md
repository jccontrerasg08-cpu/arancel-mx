# Arquitectura de referencia: automatización jurídica durable

Estado: diseño objetivo; no habilita publicación jurídica. La implementación debe avanzar por etapas y demostrar cada contrato con pruebas y evidencia real.

## Objetivo y límites de confianza

El sistema debe detectar publicaciones oficiales, conservar evidencia verificable, identificar cada instrumento y sus operaciones, reconstruir el estado normativo aplicable, comparar el resultado con una referencia independiente y publicar únicamente un paquete certificado. La automatización puede preparar y verificar trabajo; no sustituye la validación jurídica independiente de instrumentos ambiguos, desconocidos o de alto impacto.

Principios obligatorios:

1. **Fail closed:** una fuente incompleta, un día sin cobertura, un instrumento sin clasificar, una operación sin evidencia, una vigencia ambigua o una divergencia detiene la candidatura legal.
2. **Evidence first:** cada decisión se enlaza a bytes oficiales, URL canónica, SHA-256, nota/edición, página, artículo/transitorio y fragmento exacto.
3. **Append-only:** no se reescribe la historia. Las correcciones y reintentos agregan eventos y referencias a eventos anteriores.
4. **Idempotencia:** reejecutar un mismo evento o instrumento no duplica operaciones, efectos ni publicaciones.
5. **Determinismo:** la misma evidencia, baseline, parser, configuración y fecha de corte producen el mismo fingerprint y resultado.
6. **Separación de privilegios:** la captura y el parseo de documentos no reciben credenciales de escritura/publicación.
7. **Reproducibilidad:** cada candidato puede reconstruirse desde evidencia inmutable, baseline fijado y versiones exactas de código/dependencias.
8. **No confundir integridad con corrección:** SHA-256 prueba identidad de bytes; no prueba que el instrumento se haya interpretado completamente.
9. **Sin dependencia de LLM en runtime:** modelos pueden asistir triage, nunca decidir la verdad jurídica ni autorizar publicación.
10. **Última versión válida protegida:** ante fallo se conserva la release vigente y se expone su fecha de corte y estado de frescura.

## Diagrama de arquitectura objetivo

```mermaid
flowchart TD
    subgraph S["1. Fuentes oficiales y descubrimiento"]
      S1["DOF / SIDOF: índices y ediciones"]
      S2["SNICE / TIGIE / NICO / fuentes oficiales"]
      S3["Catálogo de fuentes y cobertura esperada"]
      S1 --> D["Watcher multi-ventana"]
      S2 --> D
      S3 --> D
      D --> DQ{"¿Cobertura completa,<br/>fuentes disponibles y verificadas?"}
      DQ -- "No" --> GAP["Registrar gap / degradación<br/>reintento acotado + alerta"]
      DQ -- "Sí" --> CAP["Capturar HTML, PDF, metadatos<br/>y respuestas originales"]
    end

    subgraph P["2. Persistencia y evidencia"]
      CAP --> HASH["Calcular hashes, identidad,<br/>URL, fecha, edición y tamaño"]
      HASH --> EV["Evidence store inmutable
por content hash"]
      EV --> LED["Ledger append-only hash-chained<br/>checkpoint contiguo"]
      LED --> OUT["Outbox de trabajo
(clave idempotente por instrumento)"]
      GAP --> LED
    end

    subgraph X["3. Interpretación y control de instrumentos"]
      OUT --> FETCH["Resolver y verificar ficha,<br/>PDF, edición y firma disponible"]
      FETCH --> IQ{"¿Identidad y bytes<br/>coinciden?"}
      IQ -- "No" --> HOLD["Quarantine: evidencia inválida"]
      IQ -- "Sí" --> EX["Extracción estructurada<br/>artículos, tablas y transitorios"]
      EX --> ALT["Segunda extracción independiente<br/>conteos / códigos / secciones"]
      ALT --> INV["Inventario completo de operaciones
incluye UNKNOWN y fuera de alcance"]
      INV --> RV["Revisión jurídica independiente
por instrumento y operación"]
      RV --> RQ{"¿Todas las operaciones<br/>resueltas y aprobadas?"}
      RQ -- "No" --> HOLD
    end

    subgraph C["4. Replay y certificación"]
      RQ -- "Sí" --> BASE["Fijar baseline oficial<br/>snapshot SHA-256"]
      BASE --> PLAN["Ordenar dependencias y vigencias
(intervalos semiabiertos)"]
      PLAN --> REPLAY["Replay transaccional en DuckDB aislado"]
      REPLAY --> REC["Reconciliar campos, NICO,<br/>conteos y proyección independiente"]
      REC --> CQ{"¿Cero diferencias<br/>no explicadas y 100% contabilizado?"}
      CQ -- "No" --> HOLD
      CQ -- "Sí" --> CERT["Certificado firmado / attested<br/>con fingerprints y matriz de evidencia"]
    end

    subgraph PUB["5. Publicación y operación"]
      CERT --> GATE["Policy gate independiente
sobre BUILT y NO_CHANGE"]
      GATE --> PG{"¿Gate, autorización,<br/>protecciones y frescura OK?"}
      PG -- "No" --> HOLD
      PG -- "Sí" --> REL["Crear release inmutable
sin sobrescribir tags/assets"]
      REL --> VERIFY["Verificar attestation, hashes,<br/>DuckDB = CSV = JSON = API"]
      VERIFY --> CANARY["Canary público + smoke tests<br/>verificación de frescura"]
      CANARY --> OK{"¿Identidad y servicio<br/>público correctos?"}
      OK -- "No" --> ROLLBACK["Detener promoción / restaurar<br/>última release válida"]
      OK -- "Sí" --> DONE["Marcar publicación verificada<br/>checkpoint de publicación"]
    end

    HOLD --> CASE["Caso de revisión con evidencia,<br/>causa, responsable y SLA"]
    CASE --> RV
    ROLLBACK --> CASE
    DONE --> MON["Monitor continuo de fuentes,<br/>API, release y vigencias"]
    MON --> D
```

## Secuencia de ejecución y contratos entre etapas

| Etapa | Entrada inmutable | Salida durable | Condición de avance |
| --- | --- | --- | --- |
| Descubrimiento | Ventana temporal, catálogo de ediciones, reglas de selección | Evento de watcher, índice capturado, notas candidatas, fallos | Todas las ediciones esperadas resueltas; gaps explícitos |
| Captura | Identificador de nota/edición | HTML/PDF/respuesta original, URL, hash, metadatos | Identidad de nota, edición y bytes comprobada |
| Normalización | Evidencia capturada | Instrumento canónico y referencias por página/artículo | No hay colisiones ni metadatos ambiguos |
| Extracción | Instrumento completo | Inventario de operaciones, incluidas desconocidas | Conteos y cobertura reconciliados por extracción independiente |
| Revisión | Inventario + evidencia | Decisión por instrumento y operación | Revisor autenticado, alcance y huella aprobados |
| Baseline | Release anterior verificada | Snapshot fijado + huella | Fuente, fecha de corte y esquema compatibles |
| Replay | Operaciones aprobadas + baseline | Estado candidato y ledger de aplicación | Transacción completa, precondiciones y dependencias válidas |
| Reconciliación | Candidato + referencia independiente | Reporte por campo, fracción/NICO e intervalo | Cero diferencias inexplicadas; denominador explícito |
| Certificación | Evidencia completa de todas las etapas | Certificado con huellas y predicados | Verificador independiente reproduce el certificado |
| Publicación | Bundle certificado + autorización | Release inmutable + attestations | Gate aprobado también en no_change |
| Verificación | Release y endpoint público | Canario, hashes y checkpoint | Assets y API corresponden exactamente a la release |
| Recuperación | Fallo detectado + última release válida | Incidente y acción de rollback | Servicio vuelve a estado conocido sin borrar evidencia |

## Durabilidad real: no depender de artifacts temporales

Los artifacts de GitHub Actions sirven como transporte entre jobs, no como fuente de verdad a largo plazo. Su retención es limitada y no deben ser el único lugar donde viva el ledger o la evidencia legal.

Diseño recomendado, sin introducir una base de datos externa obligatoria:

- **Ledger:** rama dedicada y protegida, por ejemplo `legal-ledger`, con commits append-only y snapshots JSONL hash-chained. Solo un job escritor pequeño y aislado puede actualizarla.
- **Evidence objects:** objetos direccionados por contenido (SHA-256) en un almacén durable. Primera opción: assets de releases/repositorio de evidencia con retención explícita y política de inmutabilidad; si el tamaño o volumen lo exige, almacenamiento de objetos con versionado y retención. El ledger guarda ubicación, hash y tamaño, nunca depende de nombres temporales.
- **Actions artifacts:** staging temporal entre captura, revisión y replay. Cada artifact debe tener manifest, hashes y expiración declarada; nunca es el único registro.
- **Checkpoints:** commits firmados/attested con último día contiguo completo, hash del ledger, catálogo de ediciones, última captura verificada y fingerprint de reglas.
- **Outbox:** registro durable de tareas pendientes. Cada tarea tiene clave idempotente `(source_id, edition_id, source_sha256, parser_fingerprint)`, estado y número de intentos. El worker puede reanudar sin volver a emitir efectos.
- **Publicación:** release/tag inmutable; nunca sobrescribir una release existente. Colisiones intradía requieren una nueva identidad determinista o bloqueo explícito.
- **Backup/restore:** snapshots periódicos del ledger y evidencia crítica; prueba automatizada de restauración y verificación de cadena, no solo copia exitosa.

La rama ledger debe tener protección contra force-push y borrado, revisión de cambios administrativos y retención de historial. Los commits de ledger deben ser generados por el job escritor con permisos mínimos. No conceder `contents: write` al job que descarga o analiza documentos externos.

## Máquina de estados y recuperación

Estados del instrumento:

`DISCOVERED -> CAPTURED -> VERIFIED -> EXTRACTED -> RECONCILED -> REVIEW_REQUIRED -> APPROVED -> REPLAYED -> CERTIFIED -> PUBLISHED -> PUBLICLY_VERIFIED`

Estados terminales de excepción:

- `DEGRADED`: la fuente respondió parcialmente o la cobertura temporal no se puede cerrar.
- `QUARANTINED`: hash, identidad, firma, formato o metadatos no verificables.
- `BLOCKED_UNKNOWN`: hay operación o disposición no soportada.
- `REVIEW_REQUIRED`: falta decisión jurídica humana.
- `REPLAY_FAILED`: precondición, dependencia, vigencia o transacción falló.
- `RECONCILIATION_FAILED`: diferencias o denominadores no explicados.
- `CERTIFICATION_FAILED`: evidencia ausente, stale, incompleta o fingerprint distinto.
- `PUBLICATION_FAILED`: publicación o attestation no verificable.
- `ROLLBACK_REQUIRED`: canary o identidad pública incorrectos.

Las transiciones son monotónicas excepto cuando un nuevo evento de reintento crea una nueva evaluación. Nunca se borra un fallo previo. Un retry exitoso añade un evento que referencia el intento fallido. Reintentos con backoff exponencial y jitter, máximo configurable, circuit breaker por fuente y cola de revisión para errores persistentes. No reintentar indefinidamente errores deterministas (schema, firma inválida, evidencia contradictoria).

## Certificado de publicación: contenido mínimo

El certificado no es un booleano. Debe ser un documento canónico, serializado de forma determinista, con:

- `certificate_schema_version`, `certificate_id`, `created_at`, `effective_as_of`.
- SHA-256 del baseline, estado candidato, bundle y todos los objetos de evidencia.
- Identificadores de DOF/SIDOF, edición, nota, URLs, páginas, artículos y transitorios.
- Huellas del extractor, reconciliador, parser, código, lockfile, configuración, esquema y reglas de selección.
- Inventario de operaciones detectadas, aplicadas, futuras, derogadas, fuera de alcance, desconocidas y bloqueadas; todos los conteos con denominador y referencias.
- Decisión y huella del revisor por instrumento/operación; identidad autenticada y fecha.
- Resultados del replay, precondiciones, dependencias, NICO, proyección independiente y divergencias explicadas.
- Cobertura temporal y de ediciones, gaps, fallos, reintentos y frescura.
- Resultado de cada predicado del gate, identidad del workflow firmante y attestations.
- Autorización de publicación y su alcance.

El verificador debe volver a calcular hashes, validar esquemas, volver a ejecutar los predicados y comparar el certificado con los artifacts. No aceptar un certificado producido por el mismo paso que genera el candidato sin verificación independiente.

## Gate único y obligatorio

El mismo policy gate debe ejecutarse en todos los caminos que puedan alterar lo que ve el usuario: publicación nueva, `no_change`, Pages, API, materialización de assets, promoción de release y despliegue. `no_change` significa únicamente que el bundle de datos no cambió; no demuestra que no haya una obligación jurídica pendiente ni que el sitio esté sirviendo un candidato certificado.

Predicados mínimos:

- ledger íntegro, checkpoint contiguo y cobertura de ediciones completa para el periodo;
- capturas y fichas verificadas, fuentes frescas y hashes concordantes;
- todos los instrumentos candidatos contabilizados y con extracción completa;
- cero operaciones `UNKNOWN` o no revisadas dentro del alcance de publicación;
- baseline oficial fijado y vigente;
- replay determinista, transaccional y reproducible;
- cero conflictos de dependencias, solapamientos o fechas ambiguas;
- reconciliación de tarifa y NICO con referencia independiente;
- igualdad de proyecciones DuckDB/CSV/JSON/API;
- certificado verificable, attestation válida y autorización vigente;
- canary y plan de rollback disponibles;
- ningún secreto ni evidencia restringida dentro de assets públicos.

Si un predicado no se puede evaluar, su resultado es **unknown**, nunca pass. Un unknown bloquea.

## Seguridad, permisos y aislamiento

| Job | Permisos | Puede hacer | No puede hacer |
| --- | --- | --- | --- |
| Discover/capture | `contents: read` | Consultar fuentes, capturar evidencia, crear artifacts | Escribir ledger, publicar, acceder a secretos de publicación |
| Parse/replay | `contents: read` | Analizar evidencia no confiable en runner aislado | Tokens de escritura, deploy, modificar release |
| Ledger writer | `contents: write` acotado | Validar y anexar eventos al ledger | Ejecutar parsers, descargar documentos, publicar |
| Legal review | Identidad de revisión | Aprobar/rechazar instrumento y alcance | Cambiar bytes o resultados de replay |
| Certifier | `contents: read`, attestations según necesidad | Verificar de forma independiente | Modificar bundle/candidato |
| Publisher | permisos mínimos de release/attestation | Publicar artefacto ya certificado | Interpretar documentos o omitir el gate |
| Canary/monitor | lectura pública | Verificar hashes, API y frescura | Mutar releases o ledger |

Pin de actions por SHA, dependencias bloqueadas, tokens de vida corta, sin persistir credenciales en checkout, límites de CPU/memoria/tiempo/tamaño, validación estricta de MIME y archivos, defensa contra path traversal y archivos comprimidos maliciosos. Tratar HTML/PDF/ZIP como entrada hostil. No ejecutar macros, scripts embebidos ni contenido descargado.

## Observabilidad y operación

Cada alerta debe incluir `instrument_id`, nota/edición, SHA-256, etapa, estado, causa estructurada, primer timestamp, último intento, próxima acción y enlace al run. Deduplicar por clave idempotente; escalar cuando un gap supera el SLA. Métricas mínimas:

- cobertura de ediciones y días contiguos;
- retraso de descubrimiento/captura y edad de la última fuente verificada;
- ratio de captura, extracción, revisión y certificación;
- instrumentos/operaciones desconocidos y pendientes;
- tasa de retries, circuit breakers y fallos por fuente;
- tiempo desde publicación oficial hasta release verificada;
- divergencias por campo y número de NICO afectados;
- canary, hash mismatch, API freshness y rollback.

Un dashboard debe distinguir claramente `fresh`, `stale`, `degraded`, `blocked` y `unknown`. No representar una release antigua como jurídicamente vigente solo porque el servidor responde 200.

## Plan de implementación por fases

1. **P0 - Durabilidad y contratos:** ledger persistente append-only, outbox idempotente, manifests de evidencia, restore test y cobertura temporal. No tocar publicación.
2. **P0 - Inventario y extracción:** ampliar clases de operaciones y cobertura histórica; segunda extracción independiente; fixtures anotados por revisores.
3. **P0 - Revisión y replay:** revisión instrument-atomic, baseline pinneado, replay y reconciliación independiente; shadow mode.
4. **P1 - Certificación:** esquema del certificado, verificador independiente, fingerprints, attestations y pruebas de manipulación/obsolescencia.
5. **P1 - Gate:** ejecutar el gate en todos los caminos, incluidos `no_change`, Pages y API; primero en modo observación, luego bloquear en staging.
6. **P1 - Canario y recuperación:** fault injection, restauración, rollback y simulación de indisponibilidad/fuentes corruptas.
7. **P2 - Activación controlada:** habilitar publicación jurídica solo tras fixtures reales suficientes, revisión legal independiente, aprobación explícita y periodo shadow sin divergencias.

Cada fase debe tener PR pequeño, tests de regresión, evidencia de CI y criterio de salida. No mezclar cambios de descubrimiento, parser, permisos y publicación en un único cambio masivo.

## Matriz de pruebas de resiliencia

| Escenario | Resultado requerido |
| --- | --- |
| Runner termina entre captura y commit de ledger | Evidencia staged recuperable; checkpoint no avanza |
| Repetición de mismo workflow/nota | Sin duplicar eventos lógicos ni operaciones |
| Dos workers procesan la misma nota | Un claim idempotente; el segundo reanuda/observa |
| Fuente 5xx/timeout/HTML vacío | Degraded, retry limitado, gap visible |
| SIDOF omite una edición | No cerrar checkpoint contiguo |
| PDF sustituido o hash distinto | Quarantine, sin extracción ni publicación |
| PDF escaneado/tabla partida/columna vacía | UNKNOWN o revisión, nunca extracción silenciosamente parcial |
| Instrumento sin transitorios procesados | Inventario incompleto, gate bloqueado |
| Fecha efectiva ambigua o futura | Bloqueo o programación explícita, nunca aplicar antes |
| Operación repetida o dependencia circular | Idempotencia o fallo transaccional |
| Baseline desactualizado | Certificación bloqueada |
| Reconciliación NICO divergente | Bloqueo con detalle por fracción/NICO |
| Artifact temporal expirado | Recuperar desde almacenamiento durable; si no, bloquear |
| Certificado alterado o parser fingerprint distinto | Verificación fallida |
| `no_change` con obligación pendiente | Gate bloquea Pages/materialización |
| Release ya existente con mismo tag y bytes distintos | No sobrescribir; incidente |
| API sirve assets de otra release | Canary falla y promoción se detiene |
| Rollback interrumpido | Reanudar desde checkpoint; no borrar evidencia |
| Revisor no autenticado o aprobación expirada | No certificar |

## Criterio de salida global

No declarar “automatización jurídica completa” hasta demostrar en CI y en un ensayo end-to-end reproducible:

- captura de una ventana real de ediciones oficiales con cobertura comprobada;
- almacenamiento durable y restauración del ledger/evidencia desde un runner limpio;
- extracción anotada independientemente para todas las clases soportadas;
- contabilización del 100% de operaciones detectadas, sin huecos silenciosos;
- aprobación jurídica trazable por instrumento;
- replay repetible desde baseline fijado;
- reconciliación independiente, incluyendo NICO y vigencias;
- certificado verificable y attestation;
- gate probado en `built` y `no_change`, incluidos Pages/API;
- fallo inyectado en cada frontera y recuperación/rollback;
- canary público que confirma identidad exacta de la release.

La cobertura de operaciones detectadas no equivale a interpretación universal de todo cambio legal. Los formatos y efectos no soportados deben quedar bloqueados hasta que exista una implementación validada.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Estado de la automatización jurídica (2027-01-01)](../roadmap/legal-automation-status.md)
- [Certificación de producción](../production-certification.md)
