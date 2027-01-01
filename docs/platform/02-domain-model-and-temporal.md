# 02. Modelo de dominio y temporalidad

## 1. Dos ejes temporales

El modelo debe separar:

- **Tiempo de validez (valid time):** cuándo una disposición, tasa o medida produce efectos jurídicos u operativos.
- **Tiempo de conocimiento (transaction/observation time):** cuándo arancel-mx capturó, procesó, revisó o publicó esa información.

Ejemplo: una reforma publicada el día P puede entrar en vigor el día E. El sistema puede descubrirla el día D y corregir una extracción el día C. Son hechos diferentes.

Los intervalos de vigencia usan la convención semiabierta `[valid_from, valid_to)`. `valid_to=null` significa que no se conoce un final en la proyección actual, no que la norma sea eterna.

## 2. Entidades canónicas

| Entidad | Propósito | Claves / atributos principales |
|---|---|---|
| `Authority` | Autoridad emisora o responsable de fuente | `authority_id`, nombre, ámbito, jurisdicción. |
| `Source` | Canal/colección de información | `source_id`, authority_id, role, licence, cadence, policy. |
| `SourceCapture` | Observación de una URL/recurso | `capture_id`, source_id, URL final, timestamps, status, MIME, bytes, SHA-256. |
| `Instrument` | Identidad jurídica persistente | `instrument_id`, tipo, autoridad, número, título, jurisdicción. |
| `InstrumentVersion` | Manifestación documental específica | `version_id`, instrument_id, publication_id, hash, versión/estado, fechas. |
| `Provision` | Artículo, fracción, inciso, tabla o transitorio | `provision_id`, version_id, locator, parent_id, text, order. |
| `LegalEffect` | Operación que modifica otra disposición | `effect_id`, affecting_provision, affected_provision, operation, scope, dates. |
| `TariffItem` | Fracción/NICO y su jerarquía | código como string, nomenclatura, unidad, descripción, parent, interval. |
| `TariffMeasure` | Tasa o medida arancelaria | item_id, tax type, value expression, origin/condition, interval, legal basis. |
| `NonTariffMeasure` | RRNA, NOM, permiso, aviso, restricción | scope, authority, product scope, country, stage, exceptions, interval. |
| `OriginRule` | Regla específica de origen | agreement, product scope, rule text/structured rule, conditions, period. |
| `Quota` | Cupo y asignación | product, country, quantity, unit, period, allocation method. |
| `TradeRemedy` | Cuota compensatoria/salvaguarda | product, origin, rate, case, resolution, period. |
| `TradeProgram` | IMMEX/PROSEC/Drawback y otros | instrument, eligibility, benefits, constraints, procedure. |
| `Procedure` | Trámite o proceso público | authority, steps, requirements, forms, fees, service URL. |
| `TradeStatistic` | Serie/observación estadística | provider, series, period, geography, value, unit, methodology. |
| `ReviewDecision` | Decisión humana documentada | reviewer identity, scope, decision, rationale, evidence refs, timestamp. |
| `Certification` | Atestación de una proyección | inputs, code, policy, reviewers, replay, outputs, digest, signature. |

## 3. Relaciones principales

```mermaid
erDiagram
  AUTHORITY ||--o{ SOURCE : owns
  SOURCE ||--o{ SOURCE_CAPTURE : observed_as
  SOURCE_CAPTURE ||--o{ INSTRUMENT_VERSION : supports
  INSTRUMENT ||--o{ INSTRUMENT_VERSION : has
  INSTRUMENT_VERSION ||--o{ PROVISION : contains
  PROVISION ||--o{ LEGAL_EFFECT : affects_or_is_affected
  PROVISION ||--o{ TARIFF_MEASURE : grounds
  TARIFF_ITEM ||--o{ TARIFF_MEASURE : has
  TARIFF_ITEM ||--o{ NON_TARIFF_MEASURE : scoped_by
  INSTRUMENT ||--o{ ORIGIN_RULE : establishes
  INSTRUMENT ||--o{ QUOTA : establishes
  INSTRUMENT ||--o{ TRADE_PROGRAM : establishes
  SOURCE_CAPTURE ||--o{ REVIEW_DECISION : reviewed_against
  REVIEW_DECISION ||--o{ CERTIFICATION : contributes_to
```

La relación de una disposición con una medida no siempre es 1:1. Una disposición puede establecer una tabla completa; una medida puede depender de varias disposiciones, notas y transitorios. El modelo debe admitir relaciones N:M con locators.

## 4. Identificadores

- IDs internos estables, opacos y no reutilizables.
- El identificador externo de DOF, número de decreto o URL es un atributo, no la clave primaria universal.
- Identificadores de disposición deben sobrevivir a cambios de formato cuando la identidad jurídica sea inequívoca.
- Si una reforma sustituye un artículo, conservar el lineage entre versiones, no sobrescribir el texto previo.
- Los códigos arancelarios se guardan como strings para preservar ceros y longitud.

## 5. Fechas y estados

Campos mínimos según entidad:
- `published_at`: fecha/hora de publicación oficial.
- `effective_from`: inicio de vigencia confirmado.
- `effective_to`: fin de vigencia confirmado.
- `captured_at`: captura del artefacto.
- `observed_at`: última observación del recurso.
- `processed_at`: ejecución de parser.
- `reviewed_at`: revisión humana.
- `released_at`: promoción pública.

No asumir que la fecha de publicación equivale a la entrada en vigor. Resolver transitorios, vacatio legis, fechas escalonadas, condiciones y excepciones. Fechas ambiguas se mantienen sin resolver y bloquean la proyección dependiente.

## 6. Tipos de operación jurídica

- `CREATE`, `AMEND`, `SUBSTITUTE`, `REPEAL`, `ABROGATE`, `CORRIGENDUM`, `SUSPEND`, `REINSTATE`, `COMMENCE`, `EXTEND`, `EXPIRE`, `UNKNOWN`.
- `UNKNOWN` no es un efecto aplicable; representa una operación detectada que necesita revisión.
- Operaciones de tarifa más específicas: alta/baja de fracción, cambio de IGI/IGE, unidad, descripción, NICO, tasa temporal/escalonada, cupo y correlación.
- No convertir una referencia a un código en una operación sobre ese código.
- No interpretar una derogación parcial como baja completa.
- Una abrogación no restaura ciegamente un valor anterior: requiere reconstruir el estado normativo aplicable.

## 7. Expresiones de tasas y cantidades

- Mantener `Decimal` para valores numéricos y no usar float binario.
- Preservar expresiones: porcentaje, específico por unidad, mixto, exento, prohibido, cuota fija, fórmula, tasa preferencial condicionada.
- No mapear `Ex.`, `Prohibida`, vacío y cero a un mismo valor.
- Unidad y base imponible son parte de la semántica de la medida.
- Conservar valor original y valor normalizado; normalización debe ser reversible.

## 8. Ejemplo conceptual

```json
{
  "effect_id": "eff:mx:dof:<stable-id>",
  "operation": "UPDATE_IGI",
  "affected": {
    "entity": "tariff_item",
    "code": "01012101",
    "nomenclature": "TIGIE",
    "locator": "Anexo/Tarifa/01012101"
  },
  "before": {"kind": "percent", "value": "10"},
  "after": {"kind": "exempt", "display": "Ex."},
  "published_at": "2026-01-01",
  "effective_from": "2026-01-15",
  "effective_to": null,
  "evidence": [{"capture_id": "cap:...", "page": 4, "anchor": "tabla-2"}],
  "review_status": "approved"
}
```

Los IDs y fechas del ejemplo son ilustrativos, no datos jurídicos reales.

## 9. Consultas temporales

La consulta de un objeto debe permitir:
- `as_of`: reconstruir la situación válida a una fecha.
- `known_at`: reconstruir lo que el sistema conocía en una fecha histórica.
- `include_prospective`: incluir disposiciones publicadas pero aún no vigentes, claramente etiquetadas.
- `include_superseded`: incluir versiones sustituidas.
- `coverage`: mostrar si el conjunto consultado es completo, parcial, desconocido o fuera de alcance.

Si dos operaciones se contradicen, tienen alcance incierto o fechas incompatibles, no resolver por “último archivo gana”. Abrir conflicto y bloquear las proyecciones afectadas.

## Estado de implementación y límites de confianza

Este capítulo describe el diseño y/o el área técnica correspondiente; no debe interpretarse como evidencia de que la cobertura nacional o la automatización jurídica estén completas. Para el estado verificable, los PRs y sus SHA, la separación entre el runtime LIGIE/NICO y el catálogo nacional propuesto, la cola de trabajo y los gates de publicación, consulta [CURRENT-STATUS.md](CURRENT-STATUS.md). Mantén la publicación jurídica deshabilitada hasta cumplir todos los criterios de certificación independiente. No activar fuentes, migrar el registro operativo ni promover datos a producción por inferencia.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
