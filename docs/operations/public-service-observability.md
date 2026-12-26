# Observabilidad del servicio público

Este documento explica cómo comprobar que el sitio público sirve la API estática de datos de la última release verificada y cómo medir su latencia. Está dirigido a mantenedores que revisan una release o investigan una falla del sitio. La sonda es de sólo lectura: no publica datos, no sincroniza fuentes, no modifica releases y no convierte una medición puntual en un acuerdo de nivel de servicio.

## Qué comprueba

`scripts/check_public_service.py` consulta por `GET`, contra `https://arancel-mx.vercel.app` por defecto, los archivos de la API estática que Vercel reescribe hacia GitHub Pages:

| Archivo | Condición |
|---|---|
| `https://arancel-mx.vercel.app/data/v1/meta.json` | Responde `application/json`, declara `dataset_tag` y `dataset_version`, y `release_verified` es `true`. |
| `https://arancel-mx.vercel.app/data/v1/manifest.json` | Declara el mismo `dataset_tag` que `meta.json` y lista `records/85.json` entre sus archivos. |
| `https://arancel-mx.vercel.app/data/v1/records/85.json` | Es una lista no vacía de registros del capítulo 85, cada uno con `code`, y su `dataset_version` coincide con `meta.json`. |
| `https://arancel-mx.vercel.app/data/v1/search-index.json` | Contiene `entries` no vacías para la búsqueda retrieve-only. |

Cualquier condición incumplida termina con un error y código distinto de cero. La sonda no usa rutas alternativas como fallback.

## Ejecutar una comprobación de contrato

```bash
python scripts/check_public_service.py
```

Opciones:

- `--base-url URL` apunta la sonda a otro despliegue, por ejemplo un servidor FastAPI local (`http://127.0.0.1:8000`), que sirve el mismo árbol en `/data/v1`.
- `--timeout SEGUNDOS` fija el tiempo máximo por petición (20 por defecto).

El canario diario [`published-bundle-canary.yml`](../../.github/workflows/published-bundle-canary.yml) ejecuta `python scripts/check_public_service.py --timeout 20` después de descargar y verificar el bundle publicado.

## Medir una muestra de latencia

```bash
python scripts/check_public_service.py --latency-samples 3
```

Cada muestra consulta `/data/v1/meta.json`, `/data/v1/search-index.json` y `/data/v1/records/85.json`. El comando imprime ruta, código HTTP y duración por petición. Los resultados sirven para comparar cambios o decidir una investigación; no bloquean CI ni activan cachés o cambios de ranking.

## Interpretación responsable

Separa red, caché del CDN y tamaño del archivo antes de atribuir una diferencia de latencia. `search-index.json` es el archivo más grande del árbol y domina la primera búsqueda en el navegador. Una diferencia aislada no justifica cambiar el formato del árbol sin una línea base repetible. La búsqueda y las sugerencias son retrieve-only: no clasifican mercancías ni constituyen asesoría legal.

## Relacionado

- [Arquitectura](../architecture.md#archivos-de-la-api-estática)
- [Proceso de release](../release-process.md#9-api-estática-en-github-pages)
- [Consumo externo](../external-consumption.md)
- [Configuración de GitHub](github-settings.md#7-github-pages)

## Lighthouse semanal

`.github/workflows/lighthouse-weekly.yml` (lunes 14:23 UTC, o a mano) ejecuta `scripts/lighthouse-check.mjs` contra `https://arancel-mx.vercel.app` (`/`, `/app`, `/learn`, `/trade`, `/data`, `/maps`), escribe la tabla en el resumen del job y falla si **accesibilidad < 95, mejores prácticas < 90 o SEO < 95**. El rendimiento sólo se reporta: depende de la carga del runner, así que es una tendencia, no una puerta. Usa `lighthouse@12.8.2` fijado y el Chrome del runner; no añade acciones de terceros. Para cambiar de dominio, el script acepta `--base`. Una segunda tabla, «Performance detail», guarda por página LCP, CLS, TBT, KiB de JS y total, y los archivos que bloquean el render con su costo, para ver la causa de una caída sin repetir la medición a mano.

## Vigilante de la automatización

`.github/workflows/automation-watchdog.yml` corre cada 3 horas (minuto 19) y ejecuta `python -m scripts.automation_watchdog`. Mira la última corrida **automática** en `main` de cada tarea: la programada o la encadenada a otro workflow (los canarios y la frescura de PyPI también corren al terminar con éxito el pipeline de datos). Las corridas manuales no cuentan, para que un éxito lanzado a mano no oculte una falla; una corrida encadenada que se omitió porque el pipeline falló tampoco es un resultado. Mantiene un issue por tarea con la etiqueta `automation-alert`:

| Estado de la última corrida automática | Acción |
|---|---|
| Falló (`failure`, `timed_out`, `startup_failure`) | Abre el issue; si ya existe, actualiza el cuerpo con la corrida nueva sin comentar |
| Sin corridas dentro del umbral (GitHub retrasa, omite o, tras mucha inactividad del repositorio, desactiva los cron), o una corrida que sigue en cola o en curso pasado el umbral | Abre el issue o comenta el cambio de estado |
| Correcta | Comenta la corrida que lo recupera y cierra el issue |
| En curso o sin datos | No toca el issue |

| Tarea | Cadencia | Umbral sin corridas | Alerta por falla |
|---|---|---|---|
| `official-data-pipeline.yml` | 4 veces al día | 24 h | No: el pipeline tiene sus propios avisos (`scripts.data_alert`, etiqueta `data-alert`) |
| `source-monitor.yml` | diario | 48 h | Sí |
| `published-bundle-canary.yml` | diario | 48 h | Sí |
| `nom-annex-canary.yml` | diario | 48 h | Sí |
| `pypi-freshness.yml` | diario | 48 h | Sí |
| `lighthouse-weekly.yml` | semanal | 9 días | Sí |
| `trade-maps-freshness.yml` | semanal | 9 días | Sí |
| `trade-measures-refresh.yml` | semanal | 9 días | Sí |

Sólo ese job tiene `issues: write`, además de `actions: read`. Una corrida manual es ensayo (`dry_run`) salvo que se desmarque. La etiqueta `automation-alert` está separada de `data-alert` para que la recuperación del pipeline no cierre avisos de los canarios. `/trust` muestra el mismo estado con los mismos umbrales (`frontend/src/automation-feed.js`; una prueba mantiene iguales ambas listas), junto con la última corrida del propio vigilante.

`/trust` añade un estado que el vigilante no usa: **Incompleto**. El monitor de fuentes termina en verde aunque el descubrimiento del DOF quede incompleto (notas sin título que el índice del DOF no confirmó como encabezados, páginas del índice o fechas de SIDOF ilegibles, o relleno pendiente), y lo dice en una advertencia `DOF discovery is …` (`discovery_warning` en `scripts/monitor_sources.py`). Para esa tarea, `/trust` lee las anotaciones de la corrida (una consulta más, y otra sólo si hay anotaciones) y la muestra como incompleta en vez de correcta. Si no puede leerlas, la fila queda como no disponible. Una prueba (`tests/automation/test_monitor_sources.py`) mantiene igual el inicio del mensaje en los dos lados. El vigilante no abre avisos por este estado.

Para ensayarlo: *Actions → Automation watchdog → Run workflow* con `dry_run` marcado. Imprime el estado de cada tarea y las acciones que tomaría.

### Lo que sigue siendo humano a propósito

- Revisar las publicaciones del DOF detectadas (`dof-candidate`) e incorporarlas al inventario: es una decisión jurídica.
- `production-certification.yml`: crea y borra una release y un issue temporales para certificar esas fronteras.
- `dof-ledger-rehearsal.yml`: ensayo manual; la vigilancia real del DOF ya corre a diario dentro del pipeline.
- Fusionar PRs de Dependabot: las versiones fijadas alimentan el build oficial de datos.
