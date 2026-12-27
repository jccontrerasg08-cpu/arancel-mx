# Servidor MCP de solo lectura (`arancel-mx mcp`)

**Estado:** en el código fuente. Llega a PyPI con la próxima versión del paquete; la 0.3.8 todavía no lo trae.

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

## Cómo protege los datos

- **Solo sirve una release verificada:** `meta.json` debe decir `release_verified: true`, y `manifest.json` debe
  ser de la misma `dataset_version`.
- **Solo descarga archivos del manifiesto**, de `https://arancel-mx.vercel.app/data/v1`, y rechaza cualquiera
  cuyo SHA-256 no coincida.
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

Desde el código fuente, mientras no salga la versión:

```json
{
  "mcpServers": {
    "arancel-mx": { "command": "python", "args": ["-m", "arancel_mx", "mcp"] }
  }
}
```

`--base-url` apunta a otra copia de la API estática, por ejemplo el origen en GitHub Pages
`https://jccontrerasg08-cpu.github.io/arancel-mx/v1`.
