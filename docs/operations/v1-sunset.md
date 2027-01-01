# Retiro de la API dinámica `/v1`

**Estado: retirada el 2026-11-20** por decisión del propietario, antes de la fecha anunciada (2027-01-31). La API dinámica de Vercel sobre Neon (`api/operational.py`), su cron semanal de sincronización (`api/sync_operational.py`) y la proyección `arancel_mx.operational` ya no existen en el repositorio. El reemplazo es la API estática de [decisión 0002](../decisions/0002-arquitectura-github-primero.md) en `/data/v1`, descrita en [arquitectura](../architecture.md#archivos-de-la-api-estática) y en [consumo externo](../external-consumption.md#api-http-pública).

> **Nota de estado y seguridad (2026-12-19):** el retiro del código `/v1` está completado en el repositorio. Este documento conserva el registro de migración. No ejecutes automáticamente las tareas externas de eliminación de Neon, variables o integraciones: su estado actual en las cuentas no se ha verificado aquí. La eliminación del proyecto de base de datos es irreversible y requiere comprobación de dependencias y autorización explícita del propietario.

## Qué pasa con las direcciones antiguas

`vercel.json` redirige de forma permanente (308):

| Antes | Ahora |
|---|---|
| `/v1/meta` | `/data/v1/meta.json` |
| `/v1/sections` | `/data/v1/sections.json` |
| `/v1/chapters` | `/data/v1/chapters.json` |
| `/v1` y cualquier otra `/v1/...` (`search`, `suggest`, `lookup`, `ficha`, `codes/...`, `repository`, `national-notes`) | `/documentation` |
| `/healthz`, `/readyz` | sin ruta (404); el estado del servicio lo vigila `check_public_service.py` sobre `/data/v1` |

Para lo que fue `search`, `lookup`, `ficha`, `parent`, `children`, `provenance` y `national-notes`, el equivalente es `/data/v1/search-index.json` más `/data/v1/records/{hs2}.json`, `/data/v1/provenance/{hs2}.json` y `/data/v1/national-notes/{hs2}.json`. El explorador y el escritorio de comercio ya los usaban.

## Qué se retiró

- `api/operational.py`, `api/sync_operational.py`, `api/_runtime.py` y el `buildCommand` que instalaba `psycopg` con hashes.
- `crons`, `functions` y los encabezados `Deprecation`/`Sunset` de `vercel.json`.
- `src/arancel_mx/operational/`, `scripts/promote_operational_release.py`, `requirements/vercel.txt`, el extra `operational` de `pyproject.toml` y las pinas de `psycopg` en `requirements/production-build.txt`.
- Las pruebas de `tests/operations/` que dependían de lo anterior. Quedan las de la función de balanza comercial (`api/trade_balance.py`) y las de contrato de `vercel.json`.

El servidor FastAPI sigue en el paquete (`arancel_mx.api`) y el job `api-runtime` de CI lo sigue probando.

## Comprobaciones externas pendientes (no ejecutar sin verificar)

El código ya no usa ninguno de estos recursos, así que no hay prisa ni orden obligatorio:

1. En Vercel (Settings → Environment Variables), borrar `ARANCEL_MX_DATABASE_URL`, `ARANCEL_MX_DATABASE_DATABASE_URL` y `CRON_SECRET`.
2. Verificar si el proyecto Neon sigue existiendo. Su eliminación es irreversible; no hacerlo sin confirmar dependencias, respaldos y autorización explícita.
3. Verificar si la integración de Neon permanece conectada en Vercel. Desinstalarla sólo después de confirmar que ningún proyecto/entorno la usa.

## Reversión

Este párrafo describe el mecanismo histórico de reversión del cambio de 2026-11-20. No debe ejecutarse como procedimiento de rollback sin reconstruir primero la arquitectura, las dependencias y la configuración actual. La función y el cron antiguos no deben restaurarse como workaround.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Decisión 0002: GitHub como origen y servidor de datos; Vercel sólo para el frontend](../decisions/0002-arquitectura-github-primero.md)
- [Arquitectura](../architecture.md)
- [Contrato de consumo externo](../external-consumption.md)
