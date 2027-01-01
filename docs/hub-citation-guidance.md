# Cómo citar el hub y su release

El hub en [arancel-mx.vercel.app](https://arancel-mx.vercel.app/) es una proyección de una GitHub Release inmutable. Cita esa release, no «el sitio hoy». Este documento es para quien use una cifra del hub en un trabajo, un reporte o un sistema.

## Qué identifica al dataset

`GET /data/v1/meta.json` es la identidad legible por máquina. Los campos que se anotan son:

| Campo | Uso en una cita |
|---|---|
| `dataset_tag` | Nombre de la release, con forma `data-YYYY.MM.DD` |
| `dataset_version` | La misma versión de calendario sin el prefijo `data-` |
| `schema_version` | Esquema del manifiesto. Las releases públicas actuales usan `"2"` |
| `release_verified` | Tiene que ser `true` antes de citar el resultado como release verificada |
| `package_version` | Paquete de Python que exportó los archivos. No fija los datos |

Ejemplo de cita:

```text
arancel-mx dataset data-YYYY.MM.DD
schema 2, release_verified true
https://github.com/jccontrerasg08-cpu/arancel-mx/releases/tag/data-YYYY.MM.DD
SHA-256 del archivo consumido, tomado del SHA256SUMS de esa release
código consultado y fecha de consulta
```

Lee la identidad antes de copiar una cifra de la página:

```bash
curl -fsS "https://arancel-mx.vercel.app/data/v1/meta.json"
```

Si `release_verified` no es `true`, no describas el resultado como release verificada.

## Copiar la cita a mano

1. Lee `dataset_tag` en `meta.json` o en la insignia de release del encabezado o el pie del hub.
2. Abre `https://github.com/jccontrerasg08-cpu/arancel-mx/releases/tag/<dataset_tag>`.
3. Copia de `SHA256SUMS` la línea SHA-256 del archivo que usaste (`arancel_mx.duckdb`, `arancel_mx.csv` o `arancel_mx.json`).
4. Anota el código y la fecha de consulta junto a esa etiqueta.

La ficha de cada registro tiene un botón «Copiar cita» / «Copy citation» que arma exactamente esos campos desde `meta.json`: etiqueta de la release, esquema, estado de verificación, URL de la release, código y descripción del registro, URL de la página y fecha de consulta. No escribe ningún SHA-256: la cita le pide al lector copiarlo del `SHA256SUMS` de esa release. Cuando `release_verified` no es `true`, la cita lo dice, y cuando `meta.json` no se puede leer o no trae una etiqueta `data-YYYY.MM.DD`, el botón no aparece.

## Celular

En pantallas angostas el encabezado se vuelve un menú. La insignia de release y el buscador siguen a la mano. Un código de fracción y su resumen de IGI/IGE se leen sin desplazamiento horizontal. Para archivar, prefiere el JSON estático: el diseño de la página no es la cita.

## Qué no citar como tarifa

- Una sugerencia de búsqueda. `suggest` solo recupera resultados y lo dice.
- Una comparación con VUCEM. `compare` es informativa y no es la identidad jurídica.
- Una tasa preferencial, una tasa PROSEC o una RRNA que el dataset principal no publica.

## Relacionado

- [Consumo externo](external-consumption.md)
- [Paridad de la API estática](static-api-parity.md)
- [Proceso de release](release-process.md)
