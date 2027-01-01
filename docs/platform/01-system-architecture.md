# 01. Arquitectura de sistema

## 1. Arquitectura lógica

La arquitectura tiene una ruta de datos principal y una ruta de control. Las autoridades son sistemas externos; arancel-mx conserva evidencia y proyecciones, pero no controla las fuentes.

```mermaid
flowchart TB
  subgraph EXT["Fuentes externas y autoridades"]
    DOF["DOF / SIDOF\npublicación jurídica"]
    SE["SNICE / Secretaría de Economía\ntarifa, RRNA, programas"]
    SAT["SAT / ANAM\nRGCE, anexos, información"]
    DIP["Cámara de Diputados\ntextos e historiales"]
    TR["Tratados / OMC / OMA / ALADI"]
    EST["INEGI / Banxico\nestadística"]
    SEC["Autoridades sectoriales\nNOM, permisos, sanidad"]
  end
  subgraph CAP["Captura aislada"]
    DISC["Descubrimiento"]
    FETCH["Fetch limitado y allowlisted"]
    RAW["Originales inmutables\nSHA-256 + metadata"]
    LEDGER["Ledger append-only"]
  end
  subgraph CORE["Núcleo de conocimiento"]
    PARSE["Parseo determinista"]
    MODEL["Modelo canónico\ninstrumentos + datos"]
    EFFECTS["Motor de efectos temporales"]
    RECON["Reconciliación y cobertura"]
    REVIEW["Revisión independiente"]
    REPLAY["Replay reproducible"]
    CERT["Certificación"]
  end
  subgraph DIST["Distribución"]
    BUILD["Proyección de release"]
    API["API / feeds / bulk"]
    WEB["Sitio y búsqueda"]
    SDK["Python / CLI / DuckDB"]
  end
  EXT --> DISC --> FETCH --> RAW --> LEDGER --> PARSE --> MODEL
  MODEL --> EFFECTS --> RECON --> REVIEW --> REPLAY --> CERT --> BUILD
  BUILD --> API
  BUILD --> WEB
  BUILD --> SDK
  CERT -. "bloquea si falla" .-> BUILD
```

## 2. Capas y responsabilidades

| Capa | Responsabilidad | No debe hacer |
|---|---|---|
| Source registry | Definir identidad, rol, alcance, host, licencia, frecuencia y fallback de cada fuente | Afirmar vigencia o exhaustividad por sí mismo. |
| Discovery | Detectar documentos nuevos, cambios, retiros y paginación | Interpretar el efecto jurídico. |
| Capture | Obtener bytes con límites, metadata y hash | Parsear o publicar. |
| Evidence ledger | Registrar eventos de observación y artefactos sin reescribir historia | Sobrescribir la captura anterior. |
| Parsers | Extraer estructura y valores de formatos conocidos | Completar datos faltantes por inferencia. |
| Canonical model | Normalizar instrumentos, versiones, disposiciones y datos de comercio | Mezclar texto original con consolidaciones editoriales. |
| Legal effects | Modelar cambios con locator, alcance y fecha | Aplicar efectos ambiguos o asumir publicación = vigencia. |
| Reconciliation | Comparar inventarios, conteos, operaciones, fuentes y versiones | Convertir una diferencia inexplicada en aceptación. |
| Review | Validar operaciones con identidad y evidencia | Aprobar su propio parser o su propia extracción. |
| Replay | Reproducir resultados con entradas fijadas | Depender de la fuente viva para reproducir una release histórica. |
| Certification | Emitir atestación ligada a entradas, código, reglas, revisión y salidas | Confundir checksum con corrección legal. |
| Distribution | Servir proyecciones certificadas | Editar directamente los datos canónicos. |

## 3. Ruta de datos

1. **Descubrir:** registrar la URL, identificador externo, fecha, relación con una colección y razón de detección.
2. **Capturar:** descargar con timeout, tamaño máximo, allowlist y retención; preservar el original.
3. **Identificar:** determinar tipo documental, autoridad, número, fecha, anexos y posibles relaciones.
4. **Extraer:** ejecutar parser versionado y determinista, guardar texto/estructura y locators.
5. **Reconciliar:** comparar lo extraído con índices, páginas, conteos, anexos, documentos anteriores y una segunda lectura independiente.
6. **Revisar:** asignar revisión a personas distintas del autor del parser y del pipeline.
7. **Reproducir:** generar la misma salida desde el snapshot de evidencia, en entorno limpio.
8. **Certificar:** firmar o atestar la relación entre evidencia, decisiones, software y artefactos.
9. **Publicar:** generar una release inmutable y promoverla a los consumidores.
10. **Verificar:** ejecutar canarios y comparar lo servido con el digest certificado.

## 4. Ruta de control

```mermaid
flowchart TD
  A["Scheduler / workflow_dispatch"] --> B["Policy + source registry"]
  B --> C["Discovery report"]
  C --> D{"Captura válida?"}
  D -- No --> Q["Quarantine + alert"]
  D -- Sí --> E["Parse + inventory"]
  E --> F{"Cobertura reconciliada?"}
  F -- No --> Q
  F -- Sí --> G["Human legal review"]
  G --> H{"Aprobación independiente?"}
  H -- No --> Q
  H -- Sí --> I["Offline replay"]
  I --> J{"Semantic diff expected?"}
  J -- No --> Q
  J -- Sí --> K["Certificate"]
  K --> L{"Universal publish gate"}
  L -- No --> Q
  L -- Sí --> M["Immutable release"]
  M --> N["Canary + served digest"]
  N --> O{"Healthy?"}
  O -- No --> P["Rollback to last known-good"]
  O -- Sí --> R["Promote / notify"]
```

## 5. Decisiones de despliegue

### GitHub-first y estático al inicio
- GitHub Actions para tareas programadas y bajo demanda.
- Git para código, schemas, fixtures, manifests y decisiones versionadas.
- Artifacts de Actions para candidatos temporales; Releases para outputs inmutables.
- DuckDB como formato analítico y de build; JSON/CSV para interoperabilidad.
- Vercel para la experiencia web, sin convertirlo en fuente de verdad.
- PyPI para SDK; versión del paquete separada de la versión de datos.

### No introducir por defecto
Kafka, Redis, Airflow, Temporal, Kubernetes, una base de datos always-on, un motor de búsqueda administrado ni OCR/LLM de pago. Sólo justificar una nueva pieza con métricas de volumen, latencia, concurrencia, disponibilidad o coste que no puedan resolverse con el diseño actual.

## 6. Límites de confianza

- Documentos externos se consideran entrada no confiable incluso si provienen de un dominio oficial.
- El proceso de captura y parseo no recibe permisos de escritura en Releases, PyPI o despliegues.
- El job de publicación no vuelve a descargar ni reparsear fuentes; consume sólo un bundle certificado.
- Revisión, certificación y publicación tienen identidades/permisos distintos.
- Los tokens no se persisten en checkout de jobs que procesan documentos externos.
- Los consumidores reciben sólo artefactos de releases promovidas.

## 7. Disponibilidad degradada

Cuando una fuente falla, el producto conserva la última release válida, muestra fecha de observación y estado de cobertura, y emite alerta. No se reemplaza un dataset válido por uno vacío o parcial. Un fallo de una fuente no relacionada no debe bloquear todo el producto, pero sí debe bloquear el dominio afectado si su cobertura ya no puede afirmarse.

## 8. Escalamiento de arquitectura

Mover una colección a almacenamiento externo sólo cuando el historial, tamaño o límites de GitHub lo requieran. Mover consultas a un servicio dinámico sólo cuando el índice estático no alcance latencia/volumen aceptables. Mantener exportaciones reproducibles aunque se incorpore una base de datos.

## Estado de implementación y límites de confianza

Este capítulo describe el diseño y/o el área técnica correspondiente; no debe interpretarse como evidencia de que la cobertura nacional o la automatización jurídica estén completas. Para el estado verificable, los PRs y sus SHA, la separación entre el runtime LIGIE/NICO y el catálogo nacional propuesto, la cola de trabajo y los gates de publicación, consulta [CURRENT-STATUS.md](CURRENT-STATUS.md). Mantén la publicación jurídica deshabilitada hasta cumplir todos los criterios de certificación independiente. No activar fuentes, migrar el registro operativo ni promover datos a producción por inferencia.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
