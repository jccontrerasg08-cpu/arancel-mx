# 05. API, búsqueda y experiencia pública

## 1. Principio

El sitio, la API, el SDK y las descargas son proyecciones del mismo conjunto de datos certificado. Ninguna superficie mantiene una copia editable de la verdad jurídica.

## 2. Superficies de consumo

| Superficie | Propósito | Contrato |
|---|---|---|
| Web | Lectura, búsqueda y navegación humana | URLs estables, accesibilidad, cobertura y evidencia visibles. |
| API estática | Integración simple y escalable | GET-only, versionada, cacheable y sin credenciales. |
| API de corpus | Instrumentos, versiones, disposiciones y efectos | Se introduce sólo al certificar el modelo y sus datos. |
| Bulk | Análisis, BI, investigación | DuckDB, CSV, JSONL/JSON, Parquet y manifests. |
| SDK/CLI | Uso desde Python y terminal | Dataset explícito, verificación, offline y compatibilidad semántica. |
| Feeds | Cambios detectados y publicados | Diferenciar detección, revisión, certificación y publicación. |

## 3. Identificadores y URLs

Diseñar URIs estables y legibles:
- `/law/{instrument-id}`
- `/law/{instrument-id}/version/{version-id}`
- `/law/{instrument-id}/provision/{provision-id}`
- `/changes/{effect-id}`
- `/tariff/{nomenclature}/{code}`
- `/measure/{measure-id}`
- `/origin/{agreement-id}/{rule-id}`
- `/program/{program-id}`
- `/procedure/{procedure-id}`
- `/statistics/{series-id}`

Las URLs no deben depender del título, porque puede cambiar. Un redirect conserva IDs retirados o fusionados.

## 4. Endpoints propuestos

La API actual `/data/v1` sigue vigente como contrato del dataset arancelario existente. Los siguientes endpoints son una evolución propuesta, no rutas ya implementadas:

| Endpoint | Función |
|---|---|
| `GET /api/v1/sources` | Catálogo de fuentes y cobertura. |
| `GET /api/v1/instruments` | Buscar instrumentos. |
| `GET /api/v1/instruments/{id}` | Metadatos y versiones. |
| `GET /api/v1/instruments/{id}/versions/{version}` | Contenido de una versión. |
| `GET /api/v1/provisions/{id}` | Disposición y contexto. |
| `GET /api/v1/effects` | Efectos por fecha, instrumento o disposición. |
| `GET /api/v1/tariff/items/{code}` | Ficha fracción/NICO y jerarquía. |
| `GET /api/v1/tariff/measures` | Medidas arancelarias y periodos. |
| `GET /api/v1/non-tariff-measures` | RRNA/NOM con alcance y evidencia. |
| `GET /api/v1/origin-rules` | Reglas de origen estructuradas. |
| `GET /api/v1/quotas` | Cupos, volumen, periodo y asignación publicada. |
| `GET /api/v1/programs` | Programas y requisitos públicos. |
| `GET /api/v1/procedures` | Metadatos de trámites. |
| `GET /api/v1/statistics` | Series y metadatos estadísticos. |
| `GET /api/v1/coverage` | Cobertura, frescura y dominios no incorporados. |
| `GET /api/v1/changes/feed` | Feed de cambios publicados. |

Mantener separación de versiones entre API, paquete Python y datasets. No versionar el contrato por fecha de release de datos.

## 5. Envelope de respuesta

```json
{
  "api_version": "1",
  "dataset_id": "data-YYYY.MM.DD",
  "generated_at": "2026-12-19T00:00:00Z",
  "as_of": "2026-12-19",
  "known_at": "2026-12-19T00:00:00Z",
  "coverage": {
    "status": "CURRENT_PARTIAL",
    "scope": "tariff",
    "sources": ["snice.ligie", "dof.sidof"]
  },
  "data": {},
  "evidence": [],
  "warnings": []
}
```

Ejemplo ilustrativo. No afirmar `CURRENT_VERIFIED` salvo que el scope exacto esté enumerado y reconciliado.

## 6. Parámetros temporales y de cobertura

- `as_of=YYYY-MM-DD`: validez jurídica/operativa consultada.
- `known_at=ISO-8601`: conocimiento disponible para el sistema en ese momento.
- `include_prospective=true`: incluye contenido publicado con entrada en vigor futura.
- `include_superseded=true`: devuelve versiones anteriores.
- `source_id`: limita a fuente/colección.
- `coverage_scope`: identifica qué universo se declara cubierto.

Las respuestas deben mostrar los parámetros aplicados. Si no se conoce la vigencia, devolver `unknown`, no elegir la versión más reciente por defecto.

## 7. Búsqueda y navegación

Filtros:
- Número/título/tipo/autoridad/fecha de instrumento.
- Fracción, NICO, capítulo, nomenclatura y unidad.
- País, origen, destino, autoridad y régimen.
- Tipo de medida, etapa de operación, periodo y estatus.
- Fuente, estado de revisión, cobertura y fecha de captura.

Ranking:
1. Coincidencia exacta de ID/código.
2. Coincidencia exacta de título/número.
3. Texto normalizado y sinónimos controlados.
4. Relaciones explícitas y navegación contextual.

No usar similitud semántica como prueba jurídica ni como clasificación arancelaria. Si se incorpora búsqueda vectorial, debe ser auxiliar, con citas y advertencia, nunca fuente de verdad.

## 8. Página de instrumento

Debe mostrar:
- Identidad, autoridad, tipo, número y publicación.
- Texto original y versiones disponibles.
- Fecha de publicación y vigencia por disposición.
- Transitorios y efectos aplicados/pendientes.
- Documentos relacionados, anexos y fe de erratas.
- Captura original, hash, parser, revisión y certificado.
- Diff entre versiones y enlaces estables.
- Advertencia cuando el documento no está estructurado o la cobertura es parcial.

## 9. Página de fracción/NICO

Debe mostrar:
- Código, nomenclatura, jerarquía, unidad y descripción.
- Periodo de validez y cambios anteriores/futuros.
- IGI/IGE y naturaleza de la tasa (ad valorem, específica, mixta, exenta, etc.).
- Notas legales y nacionales relevantes.
- Medidas relacionadas sólo cuando el alcance esté documentado.
- Fuente estructurada y fundamento DOF por separado.
- País/origen/preferencia sólo si hay regla y evidencia suficientes.
- Cobertura y fecha de actualización.
- Botón/enlace al documento original; nunca presentar la ficha como resolución oficial.

## 10. Accesibilidad y UX

- HTML semántico, teclado, foco visible, contraste y lectores de pantalla.
- Tablas con encabezados, filtros accesibles y exportación.
- Mostrar fecha y estado cerca del dato.
- No usar sólo color para indicar riesgo o vigencia.
- Diffs lado a lado con texto añadido/eliminado y locator.
- Diseño usable en móvil, con descargas que no bloqueen la lectura.
- Español como idioma principal; campos originales conservados en el idioma de publicación.

## 11. Compatibilidad y deprecación

- OpenAPI como contrato verificable.
- Pruebas de snapshot y contract tests.
- Cambios aditivos dentro de una versión mayor.
- Campos retirados con periodo de deprecación documentado.
- Dataset y API deben poder reproducirse desde una release identificada.
- Mantener el contrato `/data/v1` mientras consumidores lo utilicen; migración con fixtures y ventana de compatibilidad.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Contrato de consumo externo](../external-consumption.md)
- [Paridad de la API estática](../static-api-parity.md)
