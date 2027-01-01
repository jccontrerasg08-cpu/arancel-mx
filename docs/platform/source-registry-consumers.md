# Registro operativo de fuentes: quién lo escribe y quién lo lee

Mapa de los archivos que leen el registro operativo de fuentes. Es para quien agregue una fuente o un lector nuevo.

Archivo: `src/arancel_mx/sources/source_registry.json` (7 entradas: `diputados_ligie`,
`ligie`, `nico`, `nico_proposals`, `national_notes`, `nom_annex`,
`weighted_tariff_indicators`). Se edita a mano; nada lo genera.

El cargador que valida es `load_source_registry()` en
`src/arancel_mx/sources/registry.py`. Rechaza cualquier URL registrada que no sea
HTTPS o cuyo host esté fuera de los `allowed_hosts` de la entrada. El código nuevo
lee el registro a través de él.

`tests/sources/test_registry_consumers.py` falla cuando un archivo fuera de las listas
de abajo abre `source_registry.json` directamente o importa el cargador, así este mapa
sigue al día con el código.

## A través del cargador

| Consumidor | Entradas que usa | Propósito |
|---|---|---|
| `src/arancel_mx/pipeline/official_sources.py` | las cinco entradas del dataset | capturar los documentos oficiales de una release |
| `src/arancel_mx/sources/html_pages.py` | `ligie`, `nico` | descubrir documentos en las páginas registradas |
| `src/arancel_mx/benchmark/classification.py` | todas | benchmark de clasificación de documentos |
| `scripts/check_documented_urls.py` | todas | revisar cada URL canónica de la documentación |
| `scripts/check_nom_annex.py` | `nom_annex` | revisar la fuente del anexo de NOM |
| `scripts/monitor_sources.py` | `diputados_ligie`, `ligie`, `nico`, `national_notes` | monitor diario de cambios en páginas (`source-monitor.yml`) |

Más abajo en el flujo, `src/arancel_mx/pipeline/reconcile.py` recibe las entradas
cargadas desde `official_sources.py` y `html_pages.py` (nunca carga el archivo) y
compara los enlaces descubiertos con las familias de cada entrada, incluida `nico_proposals`.

## Lecturas directas del archivo (a propósito)

| Lector | Por qué no usa el cargador |
|---|---|
| `src/arancel_mx/sources/registry.py` | es el cargador |
| `src/arancel_mx/pipeline/official_sources.py` (`_registry_metadata`) | calcula el hash de los bytes exactos para el manifiesto de la release |
| `src/arancel_mx/consumer/doctor.py` | solo revisa que el archivo empaquetado exista y se pueda leer |
| `scripts/certify_package_install.py` | solo revisa que el paquete instalado traiga el archivo |
| `frontend/src/national-notes.js` | incluye la URL de las notas nacionales en el sitio estático al construirlo |

La importación del frontend la cubren indirectamente las pruebas del cargador: la URL que
lee (`national_notes.direct_documents.national_notes`) se valida cada vez que el cargador
corre en CI.

## Lo que no es un consumidor

`src/arancel_mx/pipeline/rate_validity.py` tiene su propio `load_registry()` para
el registro de instrumentos de vigencia de tasas, que es otro archivo. Muchos módulos usan
las cadenas `"nico"`, `"ligie"` y demás como llaves de dataset; eso no es leer el registro.

El Source Registry v2 (`scripts/validate_source_registry_v2.py`) es un catálogo aparte y
aislado, y no lee este archivo.

## Relacionado

- [Contrato del Source Registry v2](../source-registry-v2-contract.md)
- [Fuentes](../sources.md)
