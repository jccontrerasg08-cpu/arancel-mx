# Propuesta: que un agente de IA consulte arancel-mx (2026-12-25)

**Estado: propuesta. No está implementada y requiere el sí del propietario.**

> **Actualización 2026-12-27:** la opción A (`llms.txt`) está publicada. La opción B quedó implementada en un
> borrador ([`docs/mcp.md`](../mcp.md)), pendiente del sí del propietario y de la próxima versión del paquete.
> La opción C sigue descartada.

## Lo que ya existe

- La API estática `https://arancel-mx.vercel.app/data/v1` (archivos JSON de una release) con su contrato
  OpenAPI 3.1 en `/data/v1/openapi.json`, generado por `static_openapi.py` a partir de los mismos modelos que
  escriben los datos.
- `meta.json` declara la release (`dataset_version`), `release_verified`, los SHA-256 del manifiesto y de DuckDB
  y `legal_certification.status = not_certified`.
- `provenance/{capítulo}.json` da, por fuente, autoridad, URL, SHA-256 y fechas.
- No hay `llms.txt` (el sitio responde 404) ni servidor MCP.

## Opciones

| Opción | Qué es | Costo | Riesgo |
| --- | --- | --- | --- |
| **A. `llms.txt` + OpenAPI estática** | Un archivo de texto en la raíz del sitio que explica a un agente qué es el sitio, dónde están `openapi.json`, `meta.json` y `provenance/`, y las reglas para citar. | Un archivo estático y una prueba. Sin dependencias, sin servidor, sin cambios en la CSP. | Bajo. El agente sigue las reglas solo si las lee; los datos ya son públicos. |
| B. Servidor MCP de solo lectura dentro del paquete de PyPI | Un comando `arancel-mx mcp` (stdio) con herramientas `lookup`, `search`, `provenance` e `info` sobre la release descargada y verificada por SHA-256. | Unas 150 líneas de JSON-RPC escritas a mano para no añadir la dependencia del SDK de MCP. Corre en la máquina del usuario, gratis. | Medio. Nueva superficie que mantener y probar; requiere una versión del paquete (decisión pendiente de 0.3.9). |
| C. MCP alojado en Vercel | Un servidor remoto. | Función servidor permanente. | **Descartada:** contradice la regla de no reintroducir una API alojada general en Vercel. |

**Recomendación:** A primero; B solo si un agente concreto necesita herramientas en lugar de leer archivos.

## Reglas que debe cumplir cualquier opción

1. Cada respuesta lleva `dataset_version`, la fecha de la release y la URL y el SHA-256 de la fuente (`provenance`).
2. Solo se exponen releases con `release_verified: true`, y siempre con `legal_certification.status`.
3. Nunca se presenta un dato como «vigente» en sentido jurídico. `is_current` y `validity_basis: observed_snapshot`
   describen la release observada, no una certificación. El texto para el agente lo dice así: «según la release
   X, publicada el Y, a partir de Z; el DOF es la publicación oficial».
4. Sin escritura, sin claves y sin datos personales.
5. Las cifras jurídicas no verificadas (operaciones en sombra, extracciones sin revisión) no se exponen.

## Borrador de `llms.txt` (opción A)

```text
# arancel-mx

> Tarifa arancelaria de México (LIGIE/TIGIE y NICO) como datos abiertos y versionados. Fuente de datos
> técnica, no certificada jurídicamente: el DOF es la publicación oficial.

## Datos
- [Contrato OpenAPI](https://arancel-mx.vercel.app/data/v1/openapi.json): todos los archivos de la API estática.
- [Release servida](https://arancel-mx.vercel.app/data/v1/meta.json): versión, integridad y estado de certificación.
- [Procedencia por capítulo](https://arancel-mx.vercel.app/data/v1/provenance/01.json): autoridad, URL y SHA-256 de cada fuente.

## Reglas para citar
- Cita siempre la versión de la release (`dataset_version`) y la fuente de `provenance`.
- `legal_certification.status` es `not_certified`: no presentes un valor como vigente jurídicamente.
- Para una operación real, remite al DOF y a la autoridad aduanera.
```

## Siguiente paso si se aprueba

Opción A: agregar `llms.txt` al sitio y una prueba que compruebe que enlaza solo rutas que existen y que
contiene la advertencia de certificación. Medio día de trabajo, en un PR en borrador.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Servidor MCP de solo lectura (`arancel-mx mcp`)](../mcp.md)
