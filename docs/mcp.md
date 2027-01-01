# Servidor MCP de solo lectura (`arancel-mx mcp`)

**Estado:** las herramientas de la tarifa vienen desde `arancel-mx` 0.3.9; las de DOF y wiki, desde la 0.3.10; desde la 0.3.11 también encuentran las notas que solo tienen texto en Word, desde la 0.4.0 dejan fuera el Word de una sección entera del índice del DOF, que no es una nota, y desde la 0.4.1 (tag `pkg-v0.4.1`) se suma `canasta`.

`arancel-mx mcp` deja que un agente de IA que corre en tu máquina (Claude Desktop, Claude Code u otro cliente MCP)
consulte la release publicada de arancel-mx. Es un proceso local que habla MCP por stdio: no es un servidor en
internet, no guarda claves y no escribe nada.

## Herramientas

| Herramienta | Qué devuelve |
| --- | --- |
| `info` | La release servida: `dataset_version`, conteos, estado de las NOM. |
| `lookup` | El registro de un código (capítulo a NICO) con IGI/IGE y sus fuentes. |
| `search` | Hasta 20 resultados por código o descripción, cada uno con sus fuentes. |
| `provenance` | Los documentos fuente de un código: autoridad, URL, SHA-256 y fechas. |

Cada respuesta lleva `dataset_version`, `provenance` y `legal_certification`, que hoy es `not_certified`, con un
aviso de que el DOF es la publicación oficial.

### Comercio exterior: DOF y wiki

| Herramienta | Qué devuelve |
| --- | --- |
| `dof_buscar` | Notas del DOF de una fecha o un rango de hasta 31 días, filtradas por texto, fracción citada (4, 6 u 8 dígitos) o tema (`trade`, `fiscal`…). Cada nota trae su URL oficial en `dof.gob.mx`, su fecha y el SHA-256 de su texto. |
| `dof_nota` | El texto completo de una nota y sus tablas. Aparte, las sugerencias del modelo de lenguaje de dof-diff-lab, marcadas `oficial: false`. El texto se corta a 20,000 caracteres (`texto_truncado`); con `buscar` (una fracción como `7209.16.01` o una frase como `TRANSITORIO`) devuelve los fragmentos de toda la nota donde aparece, con su posición. |
| `wiki_buscar` | Artículos de [wiki-comercio-exterior-mx](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/) con sus fuentes oficiales y su estado de revisión legal. Cuenta palabras completas, sin palabras vacías como «de» o «la», y da más peso a las raras (p. ej. «cuarta» frente a «rgce»). `coincidencia` dice si la página tiene la frase exacta, todas las palabras o solo una parte. |
| `canasta` | Si una fracción (8 dígitos, o un NICO de 10) está exenta de arancel por el decreto de la canasta básica en una `fecha` (por omisión, hoy), con su nota del DOF, línea, SHA-256 del texto y condición (p. ej. «Únicamente sardina»). Lee la lista que muestra el sitio, tal como quedó en `main` tras revisión. `lookup` da la tasa general de la LIGIE; esta exención va aparte. Una fila «por confirmar» nunca sale como exenta. |
| `wiki_leer` | Un artículo completo por su ruta, con su ficha de fuentes. |

- **De dónde salen:** el texto de las notas viene de los releases públicos `texto-AAAA-MM` de
  [dof-diff-lab](https://github.com/jccontrerasg08-cpu/dof-diff-lab). La wiki se lee de su índice de búsqueda y
  de su índice de fuentes publicados.
- **Verificación:** una nota cuyo texto no coincide con su `text_sha256` se descarta.
- **`dataset_version`:** el archivo del release del DOF de cada día, o el SHA-256 de los índices de la wiki.
- **Aviso:** cada respuesta dice que es información y no asesoría ni certificación jurídica, y que la fuente
  oficial es el DOF o la autoridad citada.
- **Límites:** las fracciones, NOM y fechas citadas son coincidencias de patrón, no una calificación jurídica, y
  la wiki explica pero no es fuente.
- **`fuentes_revisadas_hasta`:** el último evento normativo que la wiki revisó para esa página. No es la fecha
  en que una norma deja de aplicar.

## Cómo protege los datos

- **Solo sirve una release verificada:** `meta.json` debe decir `release_verified: true`, y `manifest.json` debe
  ser de la misma `dataset_version`.
- **Solo descarga archivos del manifiesto**, de `https://arancel-mx.vercel.app/data/v1`, y rechaza cualquiera
  cuyo SHA-256 no coincida.
- **Sigue a la release publicada:** cada 5 minutos, o en cuanto un archivo ya no coincide con el manifiesto que tiene
  en memoria, vuelve a abrir la release y la verifica de nuevo. Si el sitio no responde, conserva la última release
  verificada; si la nueva no está verificada, deja de servir la tarifa.
- **Habla UTF-8** por stdio en cualquier sistema, también en Windows.
- **No llama a ningún modelo de lenguaje** y no tiene dependencias nuevas: el protocolo JSON-RPC está escrito a
  mano.

## Configuración

Para Claude Desktop o Claude Code (`.mcp.json`):

```json
{
  "mcpServers": {
    "arancel-mx": { "command": "arancel-mx", "args": ["mcp"] }
  }
}
```

Desde el código fuente:

```json
{
  "mcpServers": {
    "arancel-mx": { "command": "python", "args": ["-m", "arancel_mx", "mcp"] }
  }
}
```

`--base-url` apunta a otra copia de la API estática, por ejemplo el origen en GitHub Pages
`https://jccontrerasg08-cpu.github.io/arancel-mx/v1`.

## Relacionado

- [Documentación de `arancel-mx`](README.md)
- [Contrato de consumo externo](external-consumption.md)
- [Inicio rápido para consumidores](consumer-quickstart.md)
