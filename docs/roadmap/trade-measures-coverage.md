# Mapa de cobertura: medidas de comercio exterior por fracción

Revisado el 2026-12-26. Este mapa dice qué medidas de comercio exterior mexicano aplican por fracción arancelaria, dónde se publican oficialmente y quién las cubre hoy:

- **arancel-mx** las liga a la ficha de cada fracción.
- **dof-diff-lab** archiva el texto del DOF.
- **[wiki-comercio-exterior-mx](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/)** las explica.

Al final propone el orden para lo que falta en la ficha.

Reglas para todo lo que se agregue:

- Cada medida lleva el enlace oficial y la huella (SHA-256) de la copia leída.
- Va marcada «no certificado» y aparte de la tasa general IGI/IGE.
- No copia cifras que no se hayan verificado contra la copia oficial. Si no se puede verificar, solo va el enlace.
- No repite lo que la wiki explica: liga a ella.

## Quién hace qué

| Repositorio | Papel |
|---|---|
| arancel-mx | Tarifa por fracción (IGI/IGE, NICO) y medidas ligadas a la fracción en la ficha |
| dof-diff-lab | Captura diaria del DOF con texto, huella y fracciones citadas (`texto-AAAA-MM/AAAA-MM-DD.jsonl.gz`). Sirve para descubrir medidas que se publican en el DOF; no ve lo que se publica solo en SNICE, SAT o VUCEM |
| wiki-comercio-exterior-mx | Explica cada figura, su fundamento y su trámite |

## Cobertura actual

«DOF» en la columna dof-diff-lab significa que la medida se publica en el DOF y la captura diaria la recoge desde el 2-sep-2026, la primera fecha con captura. No significa que la lista vigente completa esté ahí.

| Medida | Publicación oficial | arancel-mx (ficha) | dof-diff-lab | Wiki |
|---|---|---|---|---|
| Tasa general IGI/IGE y NICO | DOF (decretos que modifican la Tarifa de la LIGIE) | Sí: tasa, vigencia, NICO y procedencia; aviso de decretos que modifican la TIGIE y de cambios de NICO que citan la fracción (#510) | DOF | [Aranceles](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/contribuciones/aranceles/), [TIGIE y NICO](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/clasificacion/tigie-nico/) |
| Cuotas compensatorias (antidumping y revisiones) | DOF (resoluciones de la SE) | Sí, desde el 2-sep-2026: enlace y huella, sin cifras (#504). Refresco semanal (#506) | DOF | [Cuotas compensatorias](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/contribuciones/cuotas-compensatorias/) |
| NOM en importación y exportación (Anexo 2.4.1) | DOF (Acuerdo de reglas y criterios de la SE y sus reformas) | Sí: NOM listadas por fracción, con acotación y página del anexo; aviso cuando el DOF modifica el anexo citando la fracción (#508) | DOF | [Anexo 2.4.1](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/anexo-2-4-1/) |
| IMMEX, Anexos I y II | DOF (Decreto IMMEX y sus reformas) | Sí: mercancías excluidas o sensibles por fracción, con fuentes y huella | DOF | [IMMEX](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/immex/) |
| Permiso previo de importación o exportación (Anexo 2.2.1) | DOF (Acuerdo de reglas y criterios de la SE) | Sí, como aviso: notas de permiso y modificaciones a los Anexos 2.2.x que citan la fracción (#507, #508); además el aviso fijo de la 9803.00.01 | DOF | [Anexo 2.2.1](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/anexo-2-2-1/) |
| Precios estimados (Anexos 1 y 2 de la resolución de la SHCP) | DOF (resoluciones de la SHCP) | Sí, como aviso con enlace y huella (#507) | DOF | Sin página propia |
| Cupos (arancel-cupo y cupos de exportación) | DOF (acuerdos de la SE); asignación por SNICE | Sí, como aviso con enlace y huella (#507); la asignación en SNICE no | DOF | Mencionados en [Reglas y criterios de la SE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/reglas-criterios-se/) |
| Regulaciones de otras dependencias (SADER/SENASICA, Salud/COFEPRIS, SEMARNAT, STPS, Energía) | DOF (acuerdos de cada dependencia que listan fracciones) | Sí, como aviso con la dependencia nombrada (#509). Hoy solo STPS: las demás llegan con el historial | DOF | [RRNA](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/clasificacion/rrna/), [Reglas y criterios de la SE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/reglas-criterios-se/) |
| Padrón de importadores de sectores específicos (Anexo 10 de las RGCE) | DOF (RGCE del SAT y sus anexos) | Sí, como aviso cuando el título de la modificación lista el Anexo 10 (#511). Sin entradas en la captura actual | DOF | [Padrón de importadores](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/fundamentos/padron-importadores/) |
| PROSEC (sectores y fracciones del Decreto) | DOF (Decreto PROSEC y sus reformas) | Sí, como aviso (#511). Sin entradas en la captura actual | DOF | [PROSEC](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/prosec/) |
| Regla Octava (fracciones 9802 y permiso de la SE) | DOF (Tarifa de la LIGIE y Acuerdo de reglas y criterios de la SE) | Sí: la ficha de cada fracción 98.02 explica que requiere la autorización de la SE, sin plazos, con enlace a la wiki | DOF | [PROSEC](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/prosec/), [IMMEX](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/immex/) |
| Preferencias arancelarias de tratados (T-MEC, UE, CPTPP y otros) | DOF (decretos que aplican cada tratado); textos en SNICE | Parcial: la ficha liga a los tratados y avisa de las decisiones de comisión que citan la fracción (#510); no publica tasas preferenciales | DOF | [T-MEC y tratados](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/tlc-tmec/), [Reglas de origen](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/reglas-de-origen/) |
| RGCE (reglas generales de comercio exterior) | DOF (resolución anual del SAT y sus modificaciones) | No por fracción: se aplica por operación, no por fracción | DOF | [Pedimento y RGCE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/aduana/pedimento-rgce/) |

## Lo que falta

El orden propuesto el 2026-12-25 quedó cubierto entre #504 y #511 (más la Regla Octava): cada tipo de medida llega a la ficha como aviso con enlace al DOF y huella, sin cifras. Lo que queda depende de datos, no de código:

1. **Historial.** dof-diff-lab recupera el DOF de lo nuevo a lo viejo, 60 fechas por día desde el 26-dic-2026, hasta 2020. El refresco semanal (#506) busca capturas desde el 2020-01-01, así que las medidas anteriores al 2-sep-2026 (regulaciones de otras dependencias, Anexo 10, PROSEC) llegan solas conforme se publican, sin cambiar código.
2. **Tasas preferenciales por tratado y tasas PROSEC.** Siguen fuera: son tablas grandes por tratado, año y sector, y copiarlas exige verificar cada cifra contra la copia oficial. La ficha liga; no publica.
3. **Listas fuera del DOF** (asignaciones de cupo en SNICE, padrón en el SAT, trámites en VUCEM). Leerlas pide abrir esos sitios en la red, y esa decisión es del dueño. Por ahora no se abre la red a SNICE ni a la UPCI.

Las RGCE no se ligan por fracción: se aplican por operación, y la wiki ya las explica. Solo su Anexo 10 llega a la ficha.

## Qué no cubre este mapa

- No dice si una medida está vigente para una operación concreta, ni calcula lo que paga un importador.
- Hoy la captura de dof-diff-lab con texto empieza el 2-sep-2026; el historial hacia 2020 se está recuperando. Una medida publicada antes y todavía vigente no aparece en la ficha hasta que su fecha llegue al historial.
- SNICE, el SAT y VUCEM publican listas fuera del DOF (por ejemplo, las asignaciones de cupo). Leerlas pide permitir esos sitios en la red del repositorio, y esa decisión es del dueño.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Estado de la automatización jurídica (2027-01-01)](legal-automation-status.md)
- [Fuentes oficiales](../sources.md)
