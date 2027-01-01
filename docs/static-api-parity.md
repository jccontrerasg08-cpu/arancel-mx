# Paridad de la API estática

Tres lectores tienen que dar la misma búsqueda por código, la misma jerarquía y la misma búsqueda por texto para una release verificada. Este documento es para quien cambie cualquiera de los tres.

| Lector | Ubicación |
|---|---|
| `Dataset` de Python | [src/arancel_mx/consumer/query.py](../src/arancel_mx/consumer/query.py) |
| Cliente estático de Python | [src/arancel_mx/static_api.py](../src/arancel_mx/static_api.py) |
| Cliente del navegador | [frontend/src/static-api.js](../frontend/src/static-api.js) |

`tests/test_static_api.py` (`test_browser_client_matches_python_reference`) falla cuando el cliente del navegador se separa de la referencia de Python.

## Reglas que deben seguir idénticas

- Se aceptan códigos de 2, 4, 6, 8 y 10 dígitos. Se quitan puntos, espacios y guiones; cualquier otro carácter se rechaza.
- El formato de pantalla es `8517.13.01` para 8 dígitos y `8517.13.01 00` para 10.
- El texto de búsqueda se normaliza en Unicode (NFKD), se le quitan las marcas y se pasa a minúsculas. `ß` se vuelve `ss`.
- `SCORER_VERSION` vale `"1"` en el módulo de consulta de Python y en el cliente del navegador. Un cambio de puntuación sube los dos.
- Los archivos por capítulo son `records/{hs2}.json`. Un archivo por capítulo es el balance de tamaño elegido: no se genera un archivo por código.
- La caché del navegador es un `Map` que dura lo que la página. Una release nueva se ve al recargar. Eso va con releases inmutables; no es una suscripción en vivo.

## Qué no es la API estática

No aplica tasas preferenciales, no inventa códigos NICO y no clasifica mercancías. `suggest` solo recupera resultados y lleva el mismo aviso en los dos clientes.

## Relacionado

- [Consumo externo](external-consumption.md)
- [Compatibilidad](compatibility.md)
- [Guía para citar el hub](hub-citation-guidance.md)
