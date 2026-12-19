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
