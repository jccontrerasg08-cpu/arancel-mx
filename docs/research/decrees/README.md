# Borradores de revisión de decretos

Cada decreto arancelario nuevo que encuentra el monitor del DOF llega aquí como un borrador para que una persona lo revise.
Ningún borrador es una conclusión jurídica, cambia datos ni certifica nada. El DOF es la publicación oficial.

## Cómo llega cada decreto

1. **Detección.** `source-monitor.yml` consulta SIDOF a diario y guarda la evidencia de cada nota en el artefacto
   `official-monitor`: número de nota, título, SHA-256 del documento oficial, filas de tabla y texto del transitorio.
2. **Borrador.** Cuando el monitor termina bien en `main`, `decree-review-draft.yml` corre
   `python -m scripts.decree_review_draft`. Por cada documento con filas de tasas o de NICO escribe
   `docs/research/decrees/<fecha>-nota-<nota>-<inicio del SHA-256>.md`, con:
   - la URL oficial y su SHA-256;
   - la entrada en vigor leída del transitorio, o «No reconocida» cuando la fórmula no es una de las conocidas;
   - cada fila junto al IGI e IGE de la última release publicada.

   Para un acuerdo de NICO, el borrador trae cada alta o supresión junto a lo que muestra la release.
   Los sube a la rama fija `bot/decree-review` y abre ahí un solo PR en borrador. Ese es el único job con permisos
   de escritura, y nunca fusiona ni publica.
   Si una corrida del borrador falló, los decretos de ese día ya no salen en el monitor siguiente. Para recuperarlos,
   corre el flujo a mano con `monitor_run` = número de la corrida del monitor de ese día (su evidencia dura 7 días).
3. **Segunda lectura (IA).** La pide una persona a una sesión de Claude Code, por ejemplo:
   «haz la segunda lectura del decreto de `<archivo>`». La sesión lee el documento oficial por un método distinto
   al monitor (imágenes de página), guarda lo leído en `<borrador>.second-reading.json` y corre
   `python -m scripts.decree_second_reading <borrador>.md`. El script marca cada fila como corroborada, discrepa o
   dudosa, con su cita, y lista lo que el documento trae y el borrador no, un conteo distinto o otro transitorio.
   Luego sube el cambio a la misma rama. No usa API, llaves ni servicios de pago, y ese push
   también corre el CI.
3b. **Captura independiente.** Cada borrador compara sus filas con el texto de la misma nota que guarda
   [dof-diff-lab](https://github.com/jccontrerasg08-cpu/dof-diff-lab) en sus releases públicas `texto-AAAA-MM`
   (solo lectura, sin llave): «coincide», «difiere» con la cita de esa captura, o «no encontrada», y el
   `text_sha256` de la captura. Es otro proyecto que baja el DOF por otro camino, así que un error de lectura de uno
   de los dos se nota en el otro. Una fila que difiere bloquea la firma igual que «discrepa»; si la release o la
   nota no existen todavía, el borrador lo dice y no bloquea. La nota 5804791 coincide en 15 de 15 filas
   (`tests/test_decree_capture.py`). Ninguna de las dos capturas es autoridad jurídica: el DOF lo es.
4. **Firma en dos toques.** La persona revisora contrasta el borrador con el documento oficial y, desde la app de
   GitHub, toca «Ready for review» y «Squash and merge». **Fusionar el PR es la firma del revisor:** GitHub registra
   quién lo fusionó y cuándo. Si la segunda lectura corroboró todas las filas, no hay que editar nada. Una fila que
   «discrepa», «dudosa» o quedó sin segunda lectura necesita una nota en «Correcto (persona)» con lo que dice el
   documento; mientras falte, el job `test` del CI falla y GitHub no deja fusionar (`scripts/review_signoff.py`).
   Un borrador con la segunda lectura «Pendiente.» tampoco se puede fusionar. La misma regla vale para la lista de
   la fase 02 ([prellenada](../legal-review-prefill.md)). «Approve» no hace falta: el ruleset de `main` pide 0
   aprobaciones y GitHub no deja aprobar un PR propio.
   La línea **Revisor / Fecha** la llena `python -m scripts.review_signoff sign` con el usuario que fusionó y la fecha
   del merge. Tras el merge, el flujo «Review signature» (`.github/workflows/review-signature.yml`) la escribe y abre
   un PR borrador `bot/firma-<PR>` con ese cambio y le arranca la CI con un `workflow_dispatch` (los commits del token
   del flujo no la arrancan solos); esa corrida revisa todos los documentos de revisión con la compuerta de firma. No
   escribe en `main`, cuyo ruleset sigue exigiendo PR. Fusionar ese PR deja la firma en `main`.

## Cobertura comprobada (2026-12-25)

Se pasaron por el mismo código del flujo las tres reformas del DOF que guarda `official-sources.tar.gz` de
`data-2026.12.25`. Cada una se verificó contra su SHA-256 en `source_capture.json`.

| Nota SIDOF | Publicación | Qué es | Resultado |
|---|---|---|---|
| 5788992 | 2026-05-29 | Reglas de NOM en la frontera | Sin tablas de tasas ni de NICO: no genera borrador. |
| 5799697 | 2026-09-28 | Reglas de NOM en la frontera | Sin tablas de tasas ni de NICO: no genera borrador. Su transitorio tiene una excepción con otra fecha, en días hábiles: el parser responde «no reconocida». |
| 5804791 | 2026-11-24 | Acuerdo de NICO | [Borrador](2026-11-24-nota-5804791-5d9cec4b.md): 11 altas con la misma descripción en la release y 4 supresiones que ya no están, 15 de 15. Entrada en vigor 2026-11-25. Segunda lectura: 15 corroboradas, 0 discrepan, 0 dudosas. Falta la firma. |

## Reglas

- Un borrador existente nunca se sobrescribe, porque puede tener ya la segunda lectura o las marcas del revisor.
  Si el documento oficial cambia, su SHA-256 cambia y llega como un borrador nuevo.
- «Difiere» o «no existe» frente a la release es lo normal mientras la release aún no incluye el decreto.
- Un modelo de lenguaje no es autoridad jurídica: la segunda lectura corrobora, la persona decide.
- La firma de un borrador no publica nada. La compuerta de publicación de la fase 04 sigue pendiente de decisión.

## Requisito del repositorio

El flujo abre el PR con el token de GitHub Actions. Para eso, en Settings → Actions → General debe estar activa
la opción «Allow GitHub Actions to create and approve pull requests». Si no lo está, el borrador queda en la rama
`bot/decree-review` y el flujo falla al abrir el PR, lo que lo hace visible. Activarla es decisión del propietario.

## Relacionado

- [Documentación de `arancel-mx`](../../README.md)
- [Lista de la fase 02 prellenada con tres lecturas](../legal-review-prefill.md)
- [Revisión: ACUERDO que modifica al diverso por el que se dan a conocer los Números de Identificación Comercial (NICO) y sus tablas de correlación](2026-11-24-nota-5804791-5d9cec4b.md)
