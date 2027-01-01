# 04. Ingesta jurídica, replay y certificación

## 1. Regla de publicación

**La publicación automática de cambios jurídicos permanece deshabilitada hasta que todos los gates descritos aquí estén implementados y aprobados.** La ejecución programada puede descubrir y preparar candidatos, pero no debe convertir una detección en derecho vigente por sí sola.

## 2. Pipeline como máquina de estados

```mermaid
stateDiagram-v2
  [*] --> DISCOVERED
  DISCOVERED --> CAPTURED: original + metadata + hash
  DISCOVERED --> SOURCE_ERROR: timeout / 5xx
  CAPTURED --> PARSED: parser versionado
  CAPTURED --> QUARANTINED: formato / integridad
  PARSED --> RECONCILED: inventario completo
  PARSED --> QUARANTINED: truncado / operación desconocida
  RECONCILED --> REVIEW_PENDING: sin diferencias inexplicadas
  RECONCILED --> QUARANTINED: conteos / cobertura no cierran
  REVIEW_PENDING --> REVIEWED: revisor independiente
  REVIEW_PENDING --> QUARANTINED: rechazo / evidencia insuficiente
  REVIEWED --> REPLAYED: entorno limpio + baseline fijado
  REPLAYED --> CERTIFIED: semántica esperada
  REPLAYED --> QUARANTINED: drift / no determinismo
  CERTIFIED --> PUBLISHED: gate universal + autorización
  CERTIFIED --> HOLD: falta aprobación de producción
  SOURCE_ERROR --> [*]
  QUARANTINED --> [*]
  PUBLISHED --> [*]
  HOLD --> [*]
```

Estados no equivalentes:
- `CAPTURED`: los bytes fueron guardados.
- `PARSED`: el parser generó estructura.
- `RECONCILED`: inventario y extracción cuadran según controles definidos.
- `REVIEWED`: una persona independiente aprobó el alcance revisado.
- `REPLAYED`: la salida fue reproducida desde entradas fijadas.
- `CERTIFIED`: existe atestación verificable ligada a todo lo anterior.
- `PUBLISHED`: una release inmutable fue promovida y verificada.

## 3. Evidencia y procedencia

Por cada recurso:
- URL solicitada, URL final, redirects y host.
- Timestamp UTC de captura y timestamp local de observación si aplica.
- Status HTTP, headers relevantes, MIME, tamaño, encoding.
- SHA-256 del original y URI de almacenamiento direccionado por contenido.
- ID de fuente/colección, método de descubrimiento y referencia externa.
- Parser/schema/version, logs y resultado.
- Páginas, artículos, anexos, tablas y locators usados.
- Relación con versiones previas y documentos modificadores.
- Revisión humana, comentarios, resolución y firma/identidad.
- Digest de salidas y certificado de release.

No modificar un original. Una captura corregida crea un nuevo evento que apunta al anterior y explica la corrección.

## 4. Inventario de operaciones

Cada instrumento debe tener un inventario esperado:
- Disposiciones afectadas y disposiciones modificadoras.
- Tablas, anexos, fracciones, NICO y rangos de códigos.
- Operaciones detectadas, operaciones extraídas y operaciones aceptadas.
- Conteos por tipo, páginas y segmentos.
- Operaciones no soportadas o no localizadas.
- Diferencias con baseline y justificación.

Un documento con 20 operaciones detectadas y 19 extraídas no puede publicarse aunque las 19 sean correctas. La operación faltante debe estar explicada, excluida formalmente o resuelta.

## 5. Operaciones soportadas y límites

El motor debe reconocer de forma explícita:
- Alta/baja/sustitución de fracciones.
- Cambio de IGI, IGE, descripción, unidad y notas.
- Alta/baja/cambio de NICO.
- Tasa temporal, escalonada, específica, mixta o exenta.
- Cupos y límites de volumen.
- Corrección/fe de erratas.
- Reforma, derogación, abrogación, suspensión y entrada en vigor.
- Modificaciones de anexos y tablas partidas.

Las operaciones desconocidas se marcan `UNKNOWN` y bloquean la proyección afectada. No usar LLM como autoridad de publicación. Puede apoyar extracción candidata, nunca decidir vigencia o aplicar efectos.

## 6. Tratamiento de tablas y documentos difíciles

- Detectar columnas por encabezado y posición; nunca desplazar silenciosamente valores vacíos.
- Mantener celdas vacías, celdas combinadas, notas al pie, encabezados repetidos y continuación de tablas.
- PDF digital: extraer texto y geometría; conservar coordenadas.
- PDF escaneado: OCR con score y bounding boxes; doble cotejo visual.
- XLS/XLSX: conservar sheet, row, column, formulas/values y estilos cuando influyan.
- HTML: conservar DOM locator, encabezados y enlaces.
- Anexos grandes: segmentar por páginas/hojas con hashes por segmento.
- Archivos truncados o corruptos: cuarentena.
- Nomenclaturas correlacionadas: conservar tabla de correspondencia, no inferir equivalencia 1:1.

## 7. Reconciliación independiente

Comparar, según aplique:
1. Índice/aviso oficial vs documentos capturados.
2. Páginas declaradas vs páginas leídas.
3. Filas/tablas/hojas esperadas vs extraídas.
4. Inventario manual independiente vs operaciones del parser.
5. Códigos antes/después vs release previa.
6. Texto de transitorios vs fechas calculadas.
7. Fuente estructurada SNICE vs fundamento publicado en DOF.
8. Replay de candidato vs salida certificada.

Una segunda extracción no debe compartir la misma lógica que el parser primario cuando se usa como prueba de independencia.

## 8. Revisión humana

- Revisor distinto del autor del parser y del operador que inició el pipeline.
- Identidad autenticada, timestamp, alcance, evidencia y decisión.
- Aprobación por instrumento y por operación; no un checkbox general para un lote ambiguo.
- Rechazo y cambios generan una nueva revisión, sin borrar la anterior.
- Conflictos de interés o falta de competencia se escalan.
- Ningún agente automatizado se atribuye identidad de revisor legal.

## 9. Replay y certificado

El replay usa:
- Snapshot de originales y metadatos.
- Commit exacto de código.
- Versiones exactas de parsers, dependencias y schemas.
- Baseline y configuración.
- Decisiones de revisión.
- Entorno reproducible y reloj controlado.
- Proyección y checksums esperados.

El certificado debe enlazar al menos:
- ID de release y alcance de cobertura.
- Hashes de cada entrada y salida.
- Commit, workflow run y versiones.
- Conteos y reconciliaciones.
- IDs de revisión y aprobaciones.
- Resultados de replay, policy version y firma/attestation.
- Excepciones, límites y fuentes degradadas.

## 10. Gates universales

El mismo gate debe proteger:
- Builds con cambios (`built`).
- Builds sin cambios (`no_change`).
- Pages y API.
- PyPI si contiene datos derivados.
- Releases/tags y promoción de alias `latest`.
- Canarios y notificaciones de éxito.

El estado `no_change` no es una vía para saltarse certificación o frescura. Debe probarse que la cobertura esperada fue observada y que no se omitió una fuente fallida.

## 11. Casos negativos obligatorios

- Documento no accesible, 404 o 5xx.
- Documento publicado pero no incluido en índice.
- Hash válido de archivo truncado.
- Cambio de esquema o parser sin fixture.
- Página/anexo ausente.
- Operación desconocida.
- Transitorio contradictorio o fecha incierta.
- Corrección posterior.
- Dos fuentes con valores diferentes.
- Revisión ausente, vencida o del mismo actor.
- Replay no determinista.
- Certificado de otro commit/dataset.
- Gate omitido en `no_change`.
- Pages/API sirven digest distinto.
- Canario falla después de promoción.

Todos deben bloquear la salida afectada, conservar la última release válida y generar diagnóstico accionable.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado de la automatización jurídica (2027-01-01)](../roadmap/legal-automation-status.md)
- [Certificación de producción](../production-certification.md)
