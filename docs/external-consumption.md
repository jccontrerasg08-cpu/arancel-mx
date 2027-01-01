# Contrato de consumo externo

Esta es la guía canónica para aplicaciones que consumen `arancel-mx` mediante releases verificadas, Python, CLI o HTTP. El **front door público** es [`https://arancel-mx.vercel.app/`](https://arancel-mx.vercel.app/); GitHub Releases conserva la identidad canónica del dataset y GitHub Pages sirve su API estática.

**[Hub](https://arancel-mx.vercel.app/)** · **[Documentación API](https://arancel-mx.vercel.app/documentation)** · **[Metadata](https://arancel-mx.vercel.app/data/v1/meta.json)** · **[Última release](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest)** · **[Arquitectura](architecture.md)**

## Qué es y qué no es arancel-mx

`arancel-mx` es una capa técnica y reproducible para consultar LIGIE/NICO y su procedencia. Publica artefactos verificables, una API Python, una CLI y una API HTTP GET-only/read-only.

No es un motor de clasificación, una resolución aduanera ni asesoría legal. `search`, `suggest`, `compare` y las fuentes auxiliares ayudan a recuperar o contrastar evidencia; no convierten un resultado en una determinación jurídica.

| Necesidad | Contrato recomendado |
|---|---|
| SQL, BI, ETL o notebooks | DuckDB/CSV/JSON de una release `data-YYYY.MM.DD` |
| Aplicación Python | `Dataset.version("data-YYYY.MM.DD")` |
| Terminal o automatización local | CLI `arancel-mx` |
| Servicio o UI remota | API estática `https://arancel-mx.vercel.app/data/v1/...` |
| Servicio propio con rutas dinámicas | `arancel_mx.api` sobre una release fijada |
| Auditoría | `manifest.json`, `SHA256SUMS`, `provenance` y fuentes capturadas |

## Instalar y fijar versiones

Python 3.11 o superior:

```bash
python -m pip install arancel-mx
arancel-mx --version
arancel-mx doctor
arancel-mx data download --dataset data-YYYY.MM.DD
arancel-mx data verify --dataset data-YYYY.MM.DD
```

La versión del paquete y la versión de los datos son identidades distintas. El estado exacto de publicación del paquete vive en [package-release.md](package-release.md); esta guía evita fijar una versión “latest” que se vuelva obsoleta.

En Python:

```python
from arancel_mx import Dataset

# Release inmutable y explícita.
db = Dataset.version("data-YYYY.MM.DD")
record = db.lookup("01012101")
print(record.code, record.description)
```

- `Dataset.version(...)` fija una release pública inmutable.
- `Dataset.latest()` resuelve la release pública más reciente y la verifica antes de abrirla.
- `Dataset.open(path)` abre un DuckDB local y valida su estructura, pero no lo marca automáticamente como `release_verified`.

El dataset no viene embebido en el wheel. Una actualización del paquete no cambia silenciosamente una release fijada.

## Verificar

El flujo de consumo es **fail-closed**:

```text
resolver una release exacta
  → descargar a estado temporal
  → verificar manifest + SHA256 + estructura DuckDB
  → promover al cache sólo si todo pasó
  → abrir read-only
```

Una release válida publica exactamente seis assets:

```text
arancel_mx.duckdb
arancel_mx.csv
arancel_mx.json
manifest.json
SHA256SUMS
official-sources.tar.gz
```

`manifest.json` usa **schema v2** y conserva identidad de dataset, fuentes, hashes y procedencia de ejecución. Si descargaste los seis assets al mismo directorio, puedes verificar el bundle con:

```bash
sha256sum -c SHA256SUMS
```

Hasta `data-2026.12.31.r0003`, `SHA256SUMS` tenía saltos de línea de Windows. Para esas releases usa `tr -d '\r' < SHA256SUMS | sha256sum -c`.

La CLI aplica el mismo contrato:

```bash
arancel-mx doctor --dataset data-YYYY.MM.DD
arancel-mx data download --dataset data-YYYY.MM.DD
arancel-mx data verify --dataset data-YYYY.MM.DD
```

El `cache` sólo promueve una descarga después de verificarla. `--offline` es estricto: si falta el dataset solicitado o la verificación local falla, no hay fallback silencioso a red ni a otra versión.

Los errores públicos permiten manejar fallos de forma explícita. Por ejemplo, `RecordNotFoundError` representa un código inexistente en el dataset seleccionado; los errores de descarga, schema o integridad pertenecen a la jerarquía pública de errores de dataset.

## Consultar

### CLI

```bash
arancel-mx lookup 01012101
arancel-mx ficha 01012101
arancel-mx search "refrigeradores"
arancel-mx suggest "camisas de algodón de punto"
arancel-mx chapters
arancel-mx parent 01012101
arancel-mx children 010121
arancel-mx provenance 01012101
arancel-mx compare 01012101
arancel-mx wco cite 01
```

`search` y `suggest` son retrieve-only. `compare` contrasta el dataset verificado con la superficie VUCEM correspondiente cuando aplica; es una ayuda de verificación, no un clasificador.

### Python

```python
from arancel_mx import Dataset

db = Dataset.version("data-YYYY.MM.DD")
record = db.lookup("01012101")
card = db.ficha("01012101")
sources = db.provenance("01012101")
comparison = db.compare("01012101")
```

La superficie pública reexporta modelos de lectura como `TariffRecord`, `Ficha`, `ProvenanceRecord`, `SearchResult`, `DatasetInfo`, `HsSection` y `CompareRow`. Usa esos tipos en vez de depender de estructuras internas del DuckDB cuando necesites un contrato Python estable.

Los campos canónicos usan `fraccion8` para la fracción mexicana y `nico10` para el código completo. Si una aplicación downstream expone aliases como `fraction8` o `classification10`, debe documentar el mapeo y no mezclar semánticas de ocho y diez dígitos.

IGI/IGE se conservan como literales oficiales, por ejemplo `igi_text` y `ige_text`; no se reinterpretan automáticamente como otros impuestos.

### Goldens documentales, no consultas live

Los siguientes ejemplos existen para fijar semántica de tests y documentación. **No son una promesa de vigencia futura ni una instrucción de clasificación.**

- El fixture `01012101` tiene un hijo NICO `0101210100`; en ese golden `igi_text` es `10` y `ige_text` es `Ex.`.
- El ejemplo histórico SIICEX `11063001` para harina de sagú **no está** en el snapshot oficial usado por la comparación documental y debe fallar cerrado. El par vigente documentado para sagú es `11062002`, con literal IGI `10`. La fuente y el contexto completo están en [sources.md](sources.md).

### API HTTP pública

La API pública es un conjunto de archivos JSON estáticos que el pipeline genera para cada release verificada y publica en GitHub Pages. Es **GET-only**, **read-only**, no requiere API key y responde con CORS abierto. El hub la expone en el mismo dominio:

```bash
export ARANCEL_MX_API_URL="https://arancel-mx.vercel.app"
curl "$ARANCEL_MX_API_URL/data/v1/meta.json"
curl "$ARANCEL_MX_API_URL/data/v1/chapters.json"
curl "$ARANCEL_MX_API_URL/data/v1/records/85.json"
curl "$ARANCEL_MX_API_URL/data/v1/search-index.json"
curl "$ARANCEL_MX_API_URL/data/v1/manifest.json"
```

| Archivo | Equivale a |
|---|---|
| `meta.json` | `/v1/meta`: identidad del dataset servido. |
| `records/{hs2}.json` | `/v1/lookup/{code}`, `/v1/ficha/{code}`, padre e hijos: todos los registros del capítulo, con el mismo modelo de respuesta. |
| `provenance/{hs2}.json` | `/v1/codes/{code}/provenance`. |
| `national-notes/{hs2}.json` | `/v1/chapters/{chapter}/national-notes`. |
| `regulations/{hs2}.json` | Sin equivalente en `/v1`. NOM por fracción del Anexo 2.4.1: `{"annex": {"status"}, "sources": {…}, "requirements": [{"fraction8", "numeral", "numeral_meaning", "section", "nom", "scope", "nico", "annex_page", "source_document_id"}]}`. `scope` es la acotación literal del anexo («Únicamente:», «Excepto:») y limita a qué productos aplica la NOM; indica qué revisar y no determina si un producto está sujeto. `annex.status` es `available`, `carried_forward` (el anexo no se pudo leer ese día y se conservan, sin cambios, las NOM del release `annex.carried_from`), `unavailable` (el release se construyó sin poder leer el anexo ni arrastrar NOM) o `not_included` (release anterior al anexo): una fracción sin filas sólo es «no aparece en el anexo» cuando es `available`. |
| `sections.json`, `chapters.json` | `/v1/sections`, `/v1/chapters`. |
| `search-index.json` | `/v1/search` y `/v1/suggest`, evaluados por el cliente. |
| `manifest.json` | SHA-256 y tamaño de cada archivo, más la release de origen. |
| `openapi.json` | Sin equivalente en `/v1`. Descripción OpenAPI 3.1 de todos los archivos anteriores: rutas, parámetros (`{chapter}`, `{pair}`) y esquema JSON de cada uno. Los esquemas de registros, notas, secciones y fuentes salen de los mismos modelos que serializan los datos, y una prueba valida cada archivo exportado contra su esquema. Úsalo para generar clientes o validar lo que descargas. |

Para buscar `8517130100`, abre `records/85.json` y filtra por `code`. El cliente de navegador [`frontend/src/static-api.js`](../frontend/src/static-api.js) reproduce `lookup`, `ficha`, `parent`, `children`, `provenance`, `search` y `suggest` sobre estos archivos, y sus resultados se prueban contra el `Dataset` de Python. Cada archivo se puede verificar contra `manifest.json`; el origen directo, sin pasar por Vercel, es `https://jccontrerasg08-cpu.github.io/arancel-mx/v1/`.

La guía de rutas y límites está en [`/documentation`](https://arancel-mx.vercel.app/documentation). Vercel reescribe `/data/v1` hacia GitHub Pages y conserva una función acotada `/api/trade_balance` para las series agregadas de INEGI BIE. Esa función no sustituye la API arancelaria, no escribe releases ni modifica el dataset legal. **La GitHub Release verificada sigue siendo la fuente canónica de los datos LIGIE/NICO; Pages y Vercel distribuyen esa release.**

#### Rutas dinámicas `/v1`

Las rutas `/v1/meta`, `/v1/search?q=…`, `/v1/lookup/8517130100` y `/readyz` existen en dos lugares:

- **En tu propio servidor.** El paquete incluye un servidor FastAPI GET-only. Instálalo con su extra, porque la CLI y el MCP no necesitan FastAPI:

  ```bash
  python -m pip install "arancel-mx[api]"
  ARANCEL_MX_API_DATASET=data-YYYY.MM.DD uvicorn arancel_mx.api.app:app
  ```

  `/readyz` responde *ready* sólo cuando la release fijada se descargó y verificó.
- **En `https://arancel-mx.vercel.app/v1/...`.** La API dinámica fue retirada el 2026-11-20. Las rutas antiguas redirigen permanentemente según la [guía de retiro](operations/v1-sunset.md); no dependen de Neon ni deben tratarse como un endpoint operativo. El servidor FastAPI que un consumidor aloja por su cuenta conserva sus rutas `/v1`.

### Feed de cambios del DOF

`https://arancel-mx.vercel.app/feeds/dof-changes.xml` es un feed Atom con los instrumentos del DOF que modifican la Tarifa de la LIGIE, los mismos de `/changes`: una entrada por instrumento, de la más reciente a la más antigua, con fecha de publicación, entrada en vigor, operaciones, enlace a su página y al PDF de referencia. Se genera con el frontend desde `frontend/src/dof-changes.json` y su `<updated>` es la fecha DOF más reciente, no la de compilación. No es una publicación oficial: el DOF es la fuente con efectos legales. Las releases de datos tienen su propio feed en GitHub (`https://github.com/jccontrerasg08-cpu/arancel-mx/releases.atom`).

## Autoingesta

Una aplicación puede cargar DuckDB, CSV o JSON en Postgres, un warehouse u otro almacén propio. Esa copia downstream no se convierte en la fuente upstream.

Conserva, como mínimo:

- tag `data-YYYY.MM.DD` de origen;
- `manifest.json` y checksums de la release;
- momento de ingesta downstream;
- transformaciones adicionales aplicadas por tu sistema.

No ejecutes un scrape paralelo de Diputados/DOF/SNICE y lo presentes como equivalente a una release de `arancel-mx`.

## Mapeo de procedencia

La trazabilidad se reconstruye desde las columnas por fila, `Dataset.provenance(code)` / `arancel-mx provenance`, `manifest.json` y los bytes preservados en `official-sources.tar.gz`.

No hace falta inventar un séptimo asset para representar procedencia. Para el schema exacto consulta [data-model.md](data-model.md), y para roles/autoridad de fuente consulta [official-source-roles.md](official-source-roles.md) y [sources.md](sources.md).

## Fuera de alcance

No infieras del dataset o de la API medidas que el contrato no publica. Entre otros, `arancel-mx` no publica por defecto:

- IVA, GIR u otros conceptos que no estén modelados como campos del dataset;
- NOM, permisos, franja/región, TLC/T-MEC o PROSEC como un motor de cumplimiento;
- una resolución de clasificación;
- una API de escritura o administración;
- una copia en Postgres u otra base como fuente canónica del dataset;
- SIICEX, VUCEM, RGCE o dumps `tigieX` como sustitutos de la identidad LIGIE/NICO de la release;
- interpretación jurídica automática de fuentes auxiliares.

VUCEM puede participar como superficie informativa de contraste y RGCE puede ser relevante para un caso jurídico, pero eso no significa que sus contenidos completos formen parte del schema publicado por este proyecto.

La ausencia de un campo nunca debe rellenarse mediante suposición.

## Licencia y atribución

El código original se distribuye bajo [Apache-2.0](../LICENSE). Revisa también [NOTICE](../NOTICE) y [TERMS.md](../TERMS.md).

Las publicaciones de Cámara de Diputados, DOF, SNICE, ANAM u otras autoridades conservan su propio estatus jurídico. Preservar bytes capturados para verificación no implica relicenciar las publicaciones oficiales.

`arancel-mx` **no constituye asesoría legal**. Para clasificación, cumplimiento, importación o exportación consulta las publicaciones oficiales aplicables y, cuando corresponda, profesionales especializados.

## Documentación relacionada

- [Inicio rápido](consumer-quickstart.md): elegir web, CLI, Python, DuckDB o HTTP.
- [CLI de consumo](consumer-cli.md): comandos, caché, offline y formatos.
- [Modelo de datos](data-model.md): tablas, tipos y manifest.
- [Guía NICO/LIGIE](nico-ligie-guide.md): jerarquía HS → fracción → NICO.
- [Roles de fuentes oficiales](official-source-roles.md): función de cada publicación.
- [Fuentes y reconciliación](sources.md): cadena de confianza y goldens de contraste.
- [Proceso de release](release-process.md): publicación autónoma y fail-closed.
- [Release del paquete](package-release.md): estado PyPI/TestPyPI y separación código/datos.
- [Arquitectura](architecture.md): piezas, flujo de publicación y fronteras.
- [Centro de documentación](README.md): índice completo por intención.

## Relacionado

- [Documentación de `arancel-mx`](README.md)
- [Arquitectura](architecture.md)
- [Release del paquete de Python](package-release.md)
- [Fuentes oficiales](sources.md)
