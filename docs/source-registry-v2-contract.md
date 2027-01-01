# Source Registry v2: contrato inicial

**Estado:** contrato técnico aislado. No está conectado al pipeline y no contiene un inventario oficial activo.

## Propósito y límites

El catálogo nacional separa cuatro identidades: autoridad, fuente, colección y canal. Una autoridad puede publicar varias colecciones; una colección puede exponerse por más de un canal. Los roles describen la función de la evidencia, no conceden autoridad universal.

El registro operativo `src/arancel_mx/sources/source_registry.json` permanece intacto. Este contrato no cambia adaptadores, descargas, datasets, API ni releases.

## Archivos

- `schemas/source-registry-v2.schema.json`: JSON Schema Draft 2020-12.
- `scripts/validate_source_registry_v2.py`: validador offline con biblioteca estándar.
- `tests/test_source_registry_v2.py`: fixtures sintéticos y pruebas negativas.

## Contrato mínimo

Cada registro exige IDs estables `src.*`, `auth.*`, `col.*`, `chn.*`; jurisdicción; roles separados; URL canónica HTTPS y allowlist; MIME; método y entrypoints de descubrimiento; cadencia; estado de términos y redistribución; retención; fallbacks explícitos; y cobertura con universo, estado, fecha y limitaciones.

Roles admitidos: `legal_publication`, `legal_discovery`, `consolidated_text`, `operational_dataset`, `statistical_dataset`, `procedure_metadata` y `reference_only`. En particular, descubrimiento jurídico no equivale a autoridad de publicación.

## Seguridad y compatibilidad

- Sólo HTTPS absoluto; URLs con credenciales se rechazan.
- El host de cada URL de fuente y entrypoint debe pertenecer a `allowed_hosts`.
- IDs duplicados, roles desconocidos, propiedades no declaradas y referencias fallback inexistentes se rechazan.
- No se hacen solicitudes de red, DNS, redirects ni comprobaciones de disponibilidad.
- El validador no revisa veracidad jurídica, licencia, completitud ni vigencia.
- Los fixtures usan `example.test` y son sintéticos; no son fichas oficiales.
- `certified` es un estado de cobertura descriptivo, no una certificación emitida por el validador.

## Ejecutar

```bash
python scripts/validate_source_registry_v2.py path/to/catalog.json
python -m pytest tests/test_source_registry_v2.py -q
```

Código de salida: 0 válido, 1 errores del contrato, 2 archivo o JSON ilegible.

## Paridad entre el esquema y el validador

El validador de biblioteca estándar es el que hace cumplir el contrato; el JSON Schema documenta la misma forma para
otras herramientas. El 2026-12-19 se revisaron 24 mutaciones del fixture sintético con `jsonschema` (Draft 2020-12) y
con el validador. Coinciden en todos los casos salvo tres, donde el validador es más estricto a propósito:

- `generated_at`, `terms.reviewed_at` y `coverage.last_verified_at`: JSON Schema trata `format` como anotación salvo
  que se active la verificación de formato, así que el esquema acepta fechas mal formadas; el validador las rechaza.
- Una fuente que aparece en su propio `fallback_source_ids`: no se puede expresar en JSON Schema; el validador la
  rechaza.

La misma corrida encontró que el validador aceptaba hosts en mayúsculas que el patrón del esquema `^[a-z0-9.-]+$`
rechaza; ahora el validador aplica ese patrón.

## Relacionado

- [Fuentes](sources.md)
- [Roles de las fuentes oficiales](official-source-roles.md)
- [Promoción de fuentes](source-promotion.md)
