# Triage del DOF como señal complementaria de investigación

Cómo usar el comando `triage` de dof-diff-lab para encontrar publicaciones de comercio exterior que el monitor de arancel-mx no busca. Es para quien investigue cambios normativos; no es una fuente de cambios automáticos.

> **Nota de integración fuera de producción.** Este documento es una compuerta de revisión y una guía para desarrolladores, no una fuente automática de cambios para arancel-mx. La cadena de releases certificadas, el registro de instrumentos jurídicos, la reconciliación oficial y la API estática de solo lectura no cambian.

## El monitor oficial que ya existe

`scripts/watch_dof.py` consulta notas oficiales de SIDOF de varios días y propone **issues de GitHub para revisión humana** sobre posibles instrumentos arancelarios. Ese procedimiento es el flujo de vigilancia de referencia del repositorio: nunca modifica datos arancelarios ni decide el efecto jurídico de un aviso.

Aparte, el repositorio público `dof-diff-lab` ofrece el comando `triage`, sin red, sobre sus catálogos normalizados locales. Produce un JSON más amplio de candidatos de regulación comercial **solo por título**. Esa señal ayuda a encontrar material fuera de una búsqueda centrada en la Tarifa, sobre todo **RGCE, RRNA, permisos y cupos de importación o exportación**.

| Aspecto | `watch_dof.py` de arancel-mx | `triage` de dof-diff-lab |
|---|---|---|
| Entrada principal | Servicio oficial de SIDOF | Títulos de SIDOF/DOF ya normalizados y guardados localmente |
| Salida | Candidatos a issue, solo para revisión | JSON de candidatos de solo lectura con IDs de regla, URL oficial y cobertura |
| Uso posible | Revisión de evidencia arancelaria | Pendientes de investigación o descubrimiento de regulación comercial |
| Autoridad | No afirma efecto jurídico | No afirma efecto jurídico |
| ¿Puede cambiar la Tarifa? | No | No |
| ¿Puede publicar un dataset? | No | No |
| ¿Cómo trata una publicación ausente? | Semántica del monitor actual | Un catálogo local faltante **no** prueba que no hubo publicación |

## Contrato y compuertas de revisión

1. En el otro repositorio, corre por separado `python -m dof_diff_lab sync --date YYYY-MM-DD --root .` para capturar los metadatos oficiales. Se conserva el origen del título y el SHA-256 disponible.
2. `python -m dof_diff_lab triage --root . --start YYYY-MM-DD --end YYYY-MM-DD` imprime un JSON versionado. Revisa `schema_version=1.0`, `rule_version=trade-title-v1`, `status` y `coverage` antes de interpretar cualquier candidato.
3. Examina solo filas con `review_status=unverified_title_match` y una fuente oficial `https://dof.gob.mx` o `https://sidof.segob.gob.mx`. El campo `priority_review` es una priorización léxica, **no una medida de gravedad jurídica o financiera**.
4. Compara los candidatos con los issues `dof-candidate` existentes y con las fuentes arancelarias oficiales, para no repetir revisiones. **Nunca importes un candidato a `legal_instruments.json` de forma automática.**
5. Una persona lee **el instrumento oficial completo** para confirmar su materia, las fracciones afectadas, las fechas de vigencia, el alcance, la retroactividad, las reformas posteriores y su relevancia. Un título puede coincidir por error; que no coincida no significa que la ley no cambió.
6. Un cambio verificado sigue **el pipeline oficial fail-closed**, con fuentes, registro de instrumentos, reconciliación, validación y releases inmutables. No se aplica desde la salida del triage.

Ejemplo:

```bash
# Desde una copia de dof-diff-lab, después de sincronizar la fecha por separado.
python3 -m dof_diff_lab triage --root . --start 2026-11-01 --end 2026-11-10 --limit 100
```

**No** pongas este comando en el generador oficial del dataset. Es un flujo de análisis, y sus resultados no certifican cambios a la TIGIE ni a los NICO. Sus hallazgos se tratan como hipótesis que requieren verificación independiente.

## Decisión de arquitectura

Los dos vigilantes siguen separados. El triage del DOF es una señal de descubrimiento de baja confianza, no una fuente jurídica canónica nueva. arancel-mx ya tiene el vigilante oficial probado y un registro estricto de evidencia; un segundo publicador automático o una segunda ingesta de SIDOF aquí solo agregaría riesgo y mantenimiento. Si más adelante se proponen fuentes automáticas entre repositorios, se exige un esquema versionado para el consumidor, una evaluación registrada de duplicados, revisión de dominios oficiales en los enlaces, métricas de cobertura por fecha, revisión manual y cero permisos de escritura sobre los pipelines de datos y releases.

## Relacionado

- [dof-diff-lab](https://github.com/jccontrerasg08-cpu/dof-diff-lab) y su [contrato de vigilancia comercial](https://github.com/jccontrerasg08-cpu/dof-diff-lab/blob/main/docs/trade-watch-contract.md)
- [Monitor del DOF](../monitor-dof.md)
- [Fase 01: descubrimiento](../roadmap/legal-automation-01-discovery.md)
