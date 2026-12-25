# Mapa de cobertura: medidas de comercio exterior por fracción

Revisado el 2026-12-25. Este mapa dice qué medidas de comercio exterior mexicano aplican por fracción arancelaria, dónde se publican oficialmente y quién las cubre hoy:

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
| Tasa general IGI/IGE y NICO | DOF (decretos que modifican la Tarifa de la LIGIE) | Sí: tasa, vigencia, NICO y procedencia | DOF | [Aranceles](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/contribuciones/aranceles/), [TIGIE y NICO](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/clasificacion/tigie-nico/) |
| Cuotas compensatorias (antidumping y revisiones) | DOF (resoluciones de la SE) | Sí, desde el 2-sep-2026: enlace y huella, sin cifras (#504, en revisión). Refresco semanal propuesto | DOF | [Cuotas compensatorias](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/contribuciones/cuotas-compensatorias/) |
| NOM en importación y exportación (Anexo 2.4.1) | DOF (Acuerdo de reglas y criterios de la SE y sus reformas) | Sí: NOM listadas por fracción, con acotación y página del anexo | DOF | [Anexo 2.4.1](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/anexo-2-4-1/) |
| IMMEX, Anexos I y II | DOF (Decreto IMMEX y sus reformas) | Sí: mercancías excluidas o sensibles por fracción, con fuentes y huella | DOF | [IMMEX](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/immex/) |
| Permiso previo de importación o exportación (Anexo 2.2.1) | DOF (Acuerdo de reglas y criterios de la SE) | Parcial: solo el aviso de la fracción 9803.00.01 (vehículos) | DOF | [Anexo 2.2.1](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/anexo-2-2-1/) |
| Precios estimados (Anexos 1 y 2 de la resolución de la SHCP) | DOF (resoluciones de la SHCP) | No. Va en el siguiente borrador | DOF | Sin página propia |
| Cupos (arancel-cupo y cupos de exportación) | DOF (acuerdos de la SE); asignación por SNICE | No. Va en el siguiente borrador | DOF | Mencionados en [Reglas y criterios de la SE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/reglas-criterios-se/) |
| Regulaciones de otras dependencias (SADER/SENASICA, Salud/COFEPRIS, SEMARNAT, STPS, Energía) | DOF (acuerdos de cada dependencia que listan fracciones) | No | DOF | [RRNA](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/clasificacion/rrna/), [Reglas y criterios de la SE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/rrna/reglas-criterios-se/) |
| Padrón de importadores de sectores específicos (Anexo 10 de las RGCE) | DOF (RGCE del SAT y sus anexos) | No | DOF | [Padrón de importadores](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/fundamentos/padron-importadores/) |
| PROSEC (sectores y fracciones del Decreto) | DOF (Decreto PROSEC y sus reformas) | No | DOF | [PROSEC](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/prosec/) |
| Regla Octava (fracciones 9802 y permiso de la SE) | DOF (Tarifa de la LIGIE y Acuerdo de reglas y criterios de la SE) | Parcial: la fracción 9802 está en la tarifa; la ficha IMMEX cita la fuente de la Regla 8 | DOF | [IMMEX](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/immex/) |
| Preferencias arancelarias de tratados (T-MEC, UE, CPTPP y otros) | DOF (decretos que aplican cada tratado); textos en SNICE | No: la ficha dice que la release no incluye tasas preferenciales y liga a los tratados | DOF | [T-MEC y tratados](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/tlc-tmec/), [Reglas de origen](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas/reglas-de-origen/) |
| RGCE (reglas generales de comercio exterior) | DOF (resolución anual del SAT y sus modificaciones) | No por fracción: se aplica por operación, no por fracción | DOF | [Pedimento y RGCE](https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/aduana/pedimento-rgce/) |

## Lo que falta, por valor para un importador

Ya está decidido el orden de las tres que siguen. En un solo borrador:

1. precios estimados;
2. cupos;
3. permisos previos.

Las NOM se amplían aparte.

Para lo demás propongo este orden, de mayor a menor valor:

1. **Regulaciones de otras dependencias por fracción** (SADER/SENASICA, COFEPRIS, SEMARNAT, STPS, Energía). Sin el documento de la dependencia la mercancía no pasa. Cada dependencia publica en el DOF un acuerdo que lista fracciones, así que dof-diff-lab ya sirve para descubrirlos.
2. **Padrón de importadores de sectores específicos.** Sin el registro en el sector no se puede importar. El Anexo 10 de las RGCE lista los sectores con sus fracciones, y se publica en el DOF con cada resolución del SAT.
3. **Preferencias de tratados: qué tratados dan preferencia a la fracción, solo con enlace al decreto.** Vale mucho, pero las tasas preferenciales son tablas grandes por tratado y por año, y copiarlas exige verificar cada cifra. El primer paso es ligar, no publicar tasas.
4. **PROSEC.** Es un programa que se solicita, y la fracción solo indica el sector y la tasa del programa. Se liga al Decreto; no se copian las tasas mientras no se verifiquen.
5. **Regla Octava.** Hoy está a medias. Basta con explicar en la ficha de las 9802 que requieren permiso de la SE, con enlace.

Las RGCE no se ligan por fracción: se aplican por operación, y la wiki ya las explica.

## Qué no cubre este mapa

- No dice si una medida está vigente para una operación concreta, ni calcula lo que paga un importador.
- La captura de dof-diff-lab empieza el 2-sep-2026. Las medidas publicadas antes, que pueden seguir vigentes, necesitan otra fuente o una carga inicial desde la copia oficial del DOF.
- SNICE, el SAT y VUCEM publican listas fuera del DOF (por ejemplo, las asignaciones de cupo). Leerlas pide permitir esos sitios en la red del repositorio, y esa decisión es del dueño.
