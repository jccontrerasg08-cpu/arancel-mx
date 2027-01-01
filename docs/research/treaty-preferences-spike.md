# Exploración de preferencias arancelarias por tratado

Qué haría falta para publicar tasas preferenciales de tratados sin mezclarlas con la tasa general. Es para quien evalúe agregar esa capa.

**Estado:** exploratorio. No implementado. No forma parte del dataset principal verificado.

## Frontera

La vista pública `arancel_mx` y `/data/v1` publican el IGI/IGE general de la foto verificada de la LIGIE. Una tasa preferencial del T-MEC, del acuerdo con la UE, del CPTPP o de cualquier otro tratado es otro hecho jurídico: solo aplica cuando se prueba el origen. No se escribe en `igi_text`, `igi_kind` ni `igi_value`.

Si una fuente oficial no lista una preferencia para una fracción, el dataset no la inventa.

## Archivo aparte propuesto (no construido)

Si se hace, se publica un archivo aparte en la release, por ejemplo `preferences.json`, con su propia línea SHA-256 en `SHA256SUMS`. En la primera versión no se agregan columnas a `PUBLIC_COLUMNS`.

Cada fila necesitaría al menos:

| Campo | Significado exigido |
|---|---|
| `code` | `fraccion8` vigente que ya existe en el dataset verificado |
| `treaty_id` | Identificador estable del acuerdo, no solo un nombre para mostrar |
| `preferential_igi_text` | Texto de la tasa tal como se publica, no un porcentaje reescrito |
| `origin_rule_ref` | Referencia a la regla de origen, o un `unknown` explícito |
| `proof_required` | Siempre `true` para una tasa preferencial |
| `effective_from` / `effective_to` | Solo cuando el instrumento las dice |
| `source_url` | Instrumento oficial |
| `source_sha256` | Bytes que se leyeron |
| `instrument_id` | Identificador dentro de un registro versionado, con la misma disciplina que `legal_instruments.json` |

Diseños descartados:

- Meter la tasa preferencial en `igi_text` y esconder la tasa general.
- Un booleano `has_treaty` sin instrumento.
- Llenar un calendario faltante con `0%` porque en general existe un tratado.

## Preguntas abiertas antes de aceptar un esquema

1. Qué anexo del DOF o de SNICE es la autoridad para la lista de tasas de cada tratado, y qué URL es lo bastante estable para calcular su hash.
2. Si las preferencias se expresan por `fraccion8`, por HS6 o por ambos.
3. Con qué frecuencia cambian los anexos frente al pipeline diario de la LIGIE.
4. Si PROSEC queda como un tercer archivo. No es una preferencia de tratado y no comparte esta tabla.

## Fuera de alcance

- Decidir si un embarque califica.
- Clasificar el origen.
- Reemplazar a SNICE o VUCEM.

## Relacionado

- [Tarifas preferenciales del T-MEC por fracción](treaty-preferences/tmec-muestra.md)
- [Modelo de datos](../data-model.md)
