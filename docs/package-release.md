# Release del paquete de Python

Este documento es el contrato de mantenimiento para publicar `arancel-mx` en TestPyPI y PyPI. La instalación, la CLI y la API de Python para consumidores viven en [`docs/consumer-cli.md`](consumer-cli.md) y [`docs/external-consumption.md`](external-consumption.md). La transacción de la GitHub Release `data-*` vive en [`docs/release-process.md`](release-process.md).

## Estado de las versiones

[PyPI](https://pypi.org/project/arancel-mx/) muestra la última versión publicada del paquete. El tag `pkg-v0.3.8` introdujo el soporte para revisiones intradía y se publicó como [`arancel-mx==0.3.8`](https://pypi.org/project/arancel-mx/0.3.8/). Para publicar cada versión se requiere superar las pruebas de TestPyPI y recibir la aprobación del entorno `pypi`. `pkg-v0.3.9` agregó `arancel-mx mcp` (servidor MCP de solo lectura, ver [`docs/mcp.md`](mcp.md)) y se publicó como [`arancel-mx==0.3.9`](https://pypi.org/project/arancel-mx/0.3.9/). `pkg-v0.3.10` sumó al MCP las notas del DOF y los artículos de la wiki y se publicó como [`arancel-mx==0.3.10`](https://pypi.org/project/arancel-mx/0.3.10/). `pkg-v0.3.11` hizo que el MCP también encuentre las notas del DOF que solo tienen texto en Word y se publicó como [`arancel-mx==0.3.11`](https://pypi.org/project/arancel-mx/0.3.11/). `pkg-v0.4.0` dejó fuera de esas búsquedas el Word de una sección entera del índice del DOF y se publicó como [`arancel-mx==0.4.0`](https://pypi.org/project/arancel-mx/0.4.0/). El checkout prepara `0.4.1`, que suma al MCP la herramienta `canasta`; su tag es `pkg-v0.4.1` y no está en PyPI hasta superar esas compuertas.

`0.3.3`, `0.3.4` y `0.3.5` existen sólo en TestPyPI y no deben promoverse ni reconstruirse con las mismas versiones:

- `0.3.3` falló porque el workflow anterior interpretaba `$GITHUB_WORKSPACE` con PowerShell;
- `0.3.4` no podía imprimir una flecha Unicode en la ayuda de la CLI con CP1252;
- `0.3.5` se certificó antes de que se integraran en main cambios posteriores de assets del Central Hub y de la API.

La [certificación de `0.3.8`](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/49172018667) comprobó que el paquete instalado desde TestPyPI descargaba y verificaba los seis archivos de una revisión oficial inmutable. El workflow [`PyPI freshness`](../.github/workflows/pypi-freshness.yml) instala el paquete público a diario y comprueba que el dataset verificado coincide con el del sitio.

El dataset no se empaqueta en el wheel ni en el sdist. Los datos arancelarios publicados permanecen en GitHub Releases inmutables con nombre `data-YYYY.MM.DD` o `data-YYYY.MM.DD.rNNNN` para las revisiones del mismo día.

Quien mantenga el repositorio y necesite el pipeline de ETL y parsing puede instalar el extra opcional:

```bash
pip install "arancel-mx[maintainer]"
```

## Versiones del paquete y de los datos son independientes

La distribución de Python usa versiones PEP 440. Los datasets arancelarios usan tags de fecha inmutables, como `data-2026.12.13.r0001`. La versión vigente del dataset se puede consultar en [GitHub Releases](https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest) y la del paquete en [PyPI](https://pypi.org/project/arancel-mx/).

Un cambio en el paquete no crea un dataset arancelario nuevo. Un dataset arancelario nuevo no exige reconstruir el wheel de Python.

## Tags de git y GitHub Releases

Los candidatos del paquete usan tags de git como:

```text
pkg-v0.2.0
```

El workflow del paquete **no debe crear una GitHub Release** para los tags `pkg-v*`. Las GitHub Releases quedan reservadas para los bundles `data-*`, porque los enlaces públicos `/releases/latest/download/...` del repositorio forman parte del contrato de descarga del dataset.

El canal de publicación del paquete es, en cambio:

```text
git tag pkg-vX.Y.Z
        ↓
GitHub Actions construye una sola vez
        ↓
TestPyPI
        ↓
certificación externa
        ↓
aprobación manual de producción
        ↓
PyPI
```

## Regla de construir una sola vez

El wheel y el sdist que se promueven a PyPI deben ser exactamente los mismos bytes certificados a través de TestPyPI. Una publicación de producción no puede reconstruir el paquete después de la certificación en staging. Los valores SHA-256 se generan justo después de la única construcción. Se comprueban antes de cada publicación y contra los bytes descargados de TestPyPI y PyPI.

## Compuertas de release

Una versión del paquete no se considera lista sólo porque `python -m build` termine bien. La secuencia de release también exige:

1. validación del contenido de la distribución;
2. revisión de dependencias;
3. instalaciones limpias fuera del checkout del código fuente;
4. matrices de compatibilidad de Python y sistema operativo;
5. verificación del wheel y del sdist de la versión exacta en TestPyPI e instalación del wheel verificado con dependencias de PyPI;
6. descarga real del dataset con verificaciones de integridad y consulta;
7. nueva prueba en modo estricto sin conexión;
8. aprobación manual del environment `pypi`;
9. instalación desde PyPI después de publicar.

Trusted Publishing subió `arancel-mx==0.2.0` el 2026-08-12. La publicación actual exige la matriz Ubuntu/Windows/macOS × CPython 3.11, 3.12 y 3.13 después de TestPyPI (`external-certification-matrix` en `publish-python-package.yml`). La comprobación de una revisión de datos se realiza en Ubuntu con CPython 3.11.

## Relacionado

- [Configuración de TestPyPI y PyPI](testpypi-pypi-setup.md)
- [CLI de consumo](consumer-cli.md)
- [Proceso de release](release-process.md)
- [Política de compatibilidad](compatibility.md)
