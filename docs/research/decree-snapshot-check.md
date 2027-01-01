# Decretos de prueba frente a las releases publicadas

Generado con `python -m scripts.decree_snapshot_check --current <release>`. Compara lo que **lee el extractor** en cada decreto con el IGI y el IGE de releases publicadas del dataset. Es la «comparación con snapshots posteriores» de la [fase 03](../roadmap/legal-automation-03-semantic-reconciliation.md).

- **Coincide:** la release publica el valor que leyó el extractor.
- **Difiere:** queda para revisión; no se resuelve aquí. Lo puede explicar un decreto posterior, una tasa temporal que venció o un error de extracción.

No es una conclusión jurídica ni sustituye la [lista de revisión humana](legal-review-checklist.md). El DOF es la publicación oficial.

Release posterior usada en todas las tablas: `data-2026.12.24.r0002`.

## LIGIE_2022_ref01_21jul25.pdf

- Publicación en el DOF: 2025-07-21
- Release anterior: ninguna · primera posterior: `data-2026.08.11` · posterior: `data-2026.12.24.r0002`

| Fracción | Decreto (IGI / IGE) | Anterior | Primera posterior | Veredicto | Posterior | Veredicto |
|---|---|---|---|---|---|---|
| `03019901` | Prohibida / Prohibida | — | Prohibida / Prohibida | coincide | Prohibida / Prohibida | coincide |
| `03028901` | 15 / Prohibida | — | 15 / Prohibida | coincide | 15 / Prohibida | coincide |
| `03028902` | 15 / Ex | — | 15 / Ex. | coincide | 15 / Ex. | coincide |
| `03029903` | 15 / Prohibida | — | 15 / Prohibida | coincide | 15 / Prohibida | coincide |
| `03029904` | 15 / Ex | — | 15 / Ex. | coincide | 15 / Ex. | coincide |
| `03038901` | 15 / Prohibida | — | 15 / Prohibida | coincide | 15 / Prohibida | coincide |
| `03038902` | 15 / Ex | — | 15 / Ex. | coincide | 15 / Ex. | coincide |
| `03039903` | 15 / Prohibida | — | 15 / Prohibida | coincide | 15 / Prohibida | coincide |
| `03039904` | 15 / Ex | — | 15 / Ex. | coincide | 15 / Ex. | coincide |
| `03048901` | 15 / Prohibida | — | 15 / Prohibida | coincide | 15 / Prohibida | coincide |
| `03048902` | 15 / Ex | — | 15 / Ex. | coincide | 15 / Ex. | coincide |

## LIGIE_2022_tarifa13_10nov25.pdf

- Publicación en el DOF: 2025-11-10
- Release anterior: ninguna · primera posterior: `data-2026.08.11` · posterior: `data-2026.12.24.r0002`

| Fracción | Decreto (IGI / IGE) | Anterior | Primera posterior | Veredicto | Posterior | Veredicto |
|---|---|---|---|---|---|---|
| `17011205` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `17011301` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `17011491` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `17019104` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `17019999` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `17029001` | 210.44 / Ex. | — | 210.44 / Ex. | coincide | 210.44 / Ex. | coincide |
| `18061001` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |
| `21069005` | 156 / Ex. | — | 156 / Ex. | coincide | 156 / Ex. | coincide |

## LIGIE_2022_tarifa16_13oct26.pdf

- Publicación en el DOF: 2026-10-13
- Release anterior: `data-2026.10.12` · primera posterior: `data-2026.10.19` · posterior: `data-2026.12.24.r0002`

| Fracción | Decreto (IGI / IGE) | Anterior | Primera posterior | Veredicto | Posterior | Veredicto |
|---|---|---|---|---|---|---|
| `98030001` | Ex. / Ex. | 10 / Ex. | Ex. / Ex. | coincide | Ex. / Ex. | coincide |

**Frente a `data-2026.12.24.r0002`:** 20 coinciden, 0 difieren, 0 no existen.

## Entrada en vigor leída del transitorio

El parser reconoce pocas fórmulas literales y se detiene ante cualquier otra. «Fin» es el primer día en que la tasa ya no aplica. Los días se cuentan como naturales desde la publicación y los años desde la entrada en vigor; esas reglas de cómputo las confirma la persona que firma la lista.

| Decreto | Publicación | En vigor desde | Fin | Fórmula | ¿Coincide con la segunda lectura? |
|---|---|---|---|---|---|
| LIGIE_2022_ref01_21jul25.pdf | 2025-07-21 | 2026-01-17 | — | a los N días de la publicación | sí |
| LIGIE_2022_tarifa13_10nov25.pdf | 2025-11-10 | 2025-11-11 | — | día siguiente a la publicación | sí |
| LIGIE_2022_tarifa16_13oct26.pdf | 2026-10-13 | 2026-10-14 | 2031-10-14 | día siguiente a la publicación; vigencia de cinco años | sí |

## Replay: release anterior + decreto frente a la release posterior

Aplica cada tasa que leyó el extractor a la release anterior al decreto (la fracción y los NICO que toman sus tasas de ella) con el motor de replay en sombra, y compara **todas** las fracciones y NICO del resultado con la primera release posterior. Un cambio entre releases que el decreto no explica queda listado.

La fecha de entrada en vigor sale del transitorio de cada decreto (`parse_entry_into_force`). Si el transitorio no usa una fórmula conocida, el replay se detiene. Una tasa temporal solo se aplica antes de su fin: comparar contra una release posterior al vencimiento detiene el replay, porque qué tasa vuelve después lo decide una persona. Los decretos sin release anterior legible no se pueden reproducir.

| Decreto | Release anterior → posterior | Cambios entre releases | Transiciones del decreto | Sin explicación | Fracciones del decreto que no existían |
|---|---|---|---|---|---|
| LIGIE_2022_ref01_21jul25.pdf | sin release anterior | — | — | no se puede reproducir | — |
| LIGIE_2022_tarifa13_10nov25.pdf | sin release anterior | — | — | no se puede reproducir | — |
| LIGIE_2022_tarifa16_13oct26.pdf | `data-2026.10.12` → `data-2026.10.19` | 2 | 2 | 0 | 0 |

## Relacionado

- [Fase 03: reconciliación semántica](../roadmap/legal-automation-03-semantic-reconciliation.md)
- [Lista prellenada con tres lecturas](legal-review-prefill.md)
