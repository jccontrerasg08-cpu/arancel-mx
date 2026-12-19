<div align="center">

<img src="docs/assets/arancel-mx-banner.svg" alt="arancel.mx - datos arancelarios abiertos de México" width="100%" />

# arancel-mx

## Datos arancelarios de México, verificables y listos para usar

`arancel-mx` convierte publicaciones oficiales de LIGIE/NICO en una capa de datos abierta, reproducible y fácil de consumir desde archivos, DuckDB, CLI, Python o HTTP.

<p>
  <strong>Español</strong> · <a href="./README.en.md">English</a>
</p>

[![CI](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/workflows/ci.yml/badge.svg)](https://github.com/jccontrerasg08-cpu/arancel-mx/actions)
[![PyPI](https://img.shields.io/pypi/v/arancel-mx?logo=pypi)](https://pypi.org/project/arancel-mx/)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue?logo=python&style=flat-square)](https://www.python.org)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![DuckDB](https://img.shields.io/badge/DuckDB-embedded-FFF000?logo=duckdb&logoColor=000)](https://duckdb.org/)

**[Abrir hub](https://arancel-mx.vercel.app/)** · **[Documentación API](https://arancel-mx.vercel.app/documentation)** · **[Últimos datos](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest)** · **[Documentación](docs/README.md)**

</div>

**Por qué existe.** Los datos arancelarios mexicanos aparecen en fuentes, páginas y documentos con roles distintos. Consumirlos bien exige conservar procedencia, vigencia, jerarquía, evidencia, hashes y una identidad reproducible del dataset. `arancel-mx` concentra ese trabajo para que una aplicación no tenga que reconstruir su propia versión de LIGIE/NICO.

La experiencia interactiva vive en **[arancel-mx.vercel.app](https://arancel-mx.vercel.app/)**. GitHub conserva el código, las releases verificables y la documentación profunda.

## Qué puedes hacer

| Quiero... | Superficie | Empieza aquí |
|---|---|---|
| Buscar una fracción, HS o NICO desde el navegador | **Hub web** | [arancel-mx.vercel.app](https://arancel-mx.vercel.app/) |
| Analizar muchas filas con SQL, BI, notebooks o ETL | **Datos / DuckDB** | `arancel-mx data download` |
| Consultar códigos y fichas rápidamente | **CLI** | `arancel-mx lookup 01012101` |
| Integrar datos en una aplicación | **Python** | `from arancel_mx import Dataset` |
| Consumir una interfaz GET-only/read-only | **HTTP / API** | `GET /data/v1/meta.json`, `/data/v1/records/85.json` |
| Comprobar cómo se produjo un resultado | **Auditoría y reproducción** | `manifest.json`, `SHA256SUMS`, `provenance`, `data verify` |


> **Cobertura NICO**: algunas fracciones recientes pueden no tener descendientes NICO publicados porque la fuente oficial de NICO aún no los incluye. Usa `arancel-mx data nico-coverage` para ver el detalle (incluyendo el lag conocido de las fracciones Totoaba).

La **API HTTP pública** es **GET-only**, **read-only** y funciona **sin API key**: son archivos JSON estáticos que GitHub Pages publica con cada release y que el hub sirve en `/data/v1`. El hub de rutas y límites vive en `/documentation`.

El paquete Python y el dataset se versionan por separado. Una versión del paquete no fija los datos: las releases del dataset usan tags inmutables `data-YYYY.MM.DD[.rNNNN]`.


**Versiones del paquete, datos y API.**

La versión de PyPI identifica el SDK Python, no el dataset arancelario. `/data/v1` es el contrato HTTP estático, no la versión del paquete. La antigua API dinámica `/v1` alojada fue retirada. Descarga y verifica el dataset vigente por separado; una caché offline puede ser anterior. La interfaz web puede recibir cambios independientemente del SDK.

## Estado y cómo citar

### Estado actual

| Superficie | Versión / estado |
|---|---|
| Paquete Python | [última versión en PyPI](https://pypi.org/project/arancel-mx/) |
| Dataset público | [última release verificada](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest) (`data-YYYY.MM.DD[.rNNNN]`, tag inmutable) |
| Hub web | [arancel-mx.vercel.app](https://arancel-mx.vercel.app/) |
| Cobertura NICO | El dataset no inventa NICO. Si el código no está publicado, `lookup` y `ficha` fallan cerrado. |

> Los datos provienen de fuentes oficiales (SNICE, DOF, Diputados) y se publican con SHA-256, manifest y cadena de procedencia. No constituyen clasificación oficial ni asesoría legal.

### Cómo citar

```text
arancel-mx dataset data-YYYY.MM.DD
https://github.com/jccontrerasg08-cpu/arancel-mx/releases/tag/data-YYYY.MM.DD
SHA-256 del DuckDB / CSV / JSON según SHA256SUMS de la release
```

Ejemplo reproducible:

```bash
arancel-mx data download --dataset data-YYYY.MM.DD
arancel-mx data verify --dataset data-YYYY.MM.DD
arancel-mx lookup 85171301 --dataset data-YYYY.MM.DD
```

Ejemplos en el repositorio: [examples/quickstart_duckdb.py](examples/quickstart_duckdb.py) (API Python) y [examples/sql_chapter_audit.py](examples/sql_chapter_audit.py) (SQL de sólo lectura sobre el DuckDB local).


**Descargas directas:** [DuckDB](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/arancel_mx.duckdb) · [CSV](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/arancel_mx.csv) · [JSON](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/arancel_mx.json) · [Manifest](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/manifest.json) · [SHA256SUMS](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/SHA256SUMS)

## Empieza en 60 segundos

```bash
pip install arancel-mx
arancel-mx doctor
arancel-mx data download
arancel-mx lookup 01012101
arancel-mx data verify
```

O lee la API estática desde el mismo dominio (el capítulo 85 contiene `8517130100`):

```bash
curl "https://arancel-mx.vercel.app/data/v1/meta.json"
curl "https://arancel-mx.vercel.app/data/v1/records/85.json"
```

Para formatos, caché, modo offline y selección explícita de dataset, sigue el [inicio rápido](docs/consumer-quickstart.md) y la [referencia CLI](docs/consumer-cli.md).

## Por qué confiar

La confianza no depende de que el README diga “está actualizado”. Cada publicación válida conserva una cadena verificable desde las fuentes observadas hasta los bytes publicados:

```text
fuentes oficiales
      ↓
captura + identidad + SHA256
      ↓
reconciliación y validación
      ↓
DuckDB canónico + CSV + JSON
      ↓
manifest + checksums + fuentes capturadas
      ↓
GitHub Release inmutable
```

<p align="center">
  <img src="docs/assets/pipeline.svg" alt="Pipeline de fuentes oficiales a una release verificable" width="900" />
</p>

GitHub Actions construye y publica; GitHub guarda la release y sirve su API estática; Vercel sólo sirve el sitio. La **release verificada sigue siendo la fuente de verdad** ([arquitectura](docs/architecture.md)).

Profundiza en [roles de fuentes oficiales](docs/official-source-roles.md), [fuentes y reconciliación](docs/sources.md), [modelo de datos](docs/data-model.md) y [proceso de release](docs/release-process.md).

## Documentación

| Necesidad | Documento |
|---|---|
| Instalar, descargar y consultar | [Inicio rápido](docs/consumer-quickstart.md) · [CLI](docs/consumer-cli.md) |
| Integrar archivos, Python o HTTP | [Consumo externo](docs/external-consumption.md) |
| Entender HS → fracción MX → NICO | [Guía NICO/LIGIE](docs/nico-ligie-guide.md) |
| Entender procedencia y promoción de fuentes | [Roles oficiales](docs/official-source-roles.md) · [Fuentes](docs/sources.md) · [Promoción SNICE_DOCS](docs/source-promotion.md) |
| Consultar el contexto oficial de comercio exterior sin mezclarlo con la tarifa | [Mapa de cobertura oficial de comercio exterior](docs/research/external-trade-coverage-map.md) |
| Entender el proyecto y sus fronteras | [Visión del proyecto](docs/project-overview.md) · [Arquitectura](docs/architecture.md) |
| Navegar toda la documentación | **[Centro de documentación](docs/README.md)** |

## Alcance

`arancel-mx` es una capa técnica y pública de datos para LIGIE/NICO, procedencia y consumo reproducible. No pretende ser un sistema completo de comercio exterior. **No clasifica mercancías. No constituye asesoría legal.**

El código se distribuye bajo [Apache-2.0](LICENSE). Para colaborar consulta [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) y [TERMS.md](TERMS.md).

**[Hub](https://arancel-mx.vercel.app/)** · **[Documentación API](https://arancel-mx.vercel.app/documentation)** · **[Releases](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest)** · **[Docs](docs/README.md)** · **[English](README.en.md)**


## Evolución hacia la plataforma nacional

El producto operativo actual sigue centrado en LIGIE/NICO. La plataforma nacional de legislación y comercio exterior es el objetivo de evolución, no una afirmación de cobertura ya alcanzada. Consulta el [estado operativo, PRs, límites legales y protocolo de continuidad](docs/platform/CURRENT-STATUS.md) y el [diseño de la plataforma](docs/platform/README.md). La publicación jurídica automática permanece bloqueada hasta completar certificación independiente y gates fail-closed.


## Plataforma nacional: objetivo y estado

El producto operativo de este repositorio sigue siendo una capa técnica de datos centrada en LIGIE/NICO. La evolución hacia una plataforma nacional de legislación y comercio exterior mexicano es un objetivo arquitectónico por fases, no una afirmación de que ya se haya integrado o cubierto todo el marco jurídico, las RRNA, los tratados, los programas, los trámites o las estadísticas.

La publicación de releases actuales cuenta con controles técnicos de captura, validación, hashes, procedencia y atestación. Eso no equivale a una certificación jurídica independiente y exhaustiva de cada instrumento. La automatización de publicación jurídica nacional permanece bloqueada hasta cumplir los gates de inventario por instrumento, revisión independiente, replay, reconciliación y certificación descritos en el [estado de implementación](docs/platform/CURRENT-STATUS.md).

Consulta también la [auditoría de los 83 archivos Markdown](docs/platform/MARKDOWN-AUDIT.md) y el [diseño de plataforma nacional](docs/platform/README.md).
