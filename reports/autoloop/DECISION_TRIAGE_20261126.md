# Triage de decisiones — 2026-11-26

Objetivo: reducir el ranking de propuestas a los tres pasos que pueden cambiar una decisión y retirar el resto.
Todo lo que sigue está medido con el dataset y las ventanas W1–W6 (362 sesiones), coste 1×, fill `next_open`
salvo donde se indique. **No se ha iniciado ninguna fase nueva para escribir este documento.**

## Regla de corte

Un paso se queda solo si cumple las tres condiciones:

1. cambia una decisión binaria (desplegar / no desplegar, cambiar / no cambiar la estrategia, seguir / parar);
2. su efecto está medido con fill honesto, no con `signal_price`;
3. no está dominado por otro paso del ranking.

El neto alto por sí solo no basta: `retr25` y `retr35` ganan más que `retr30` en total y aun así quedan fuera,
porque su ganancia es íntegramente in-sample.

## Los tres pasos

### 1. Fijar la contabilidad de fills (`next_open` + límite causal)

**Decisión que cambia:** si la viva es rentable o no.

| Modelo | Ops | Neto | PF | DD | OOS neto | OOS PF |
|---|---:|---:|---:|---:|---:|---:|
| `signal_price` (lo que reporta hoy) | 72 | 4.550,66 | 1,58 | 1.330,82 | +251,26 | 1,12 |
| `next_open` (honesto) | 72 | 1.481,62 | 1,17 | 2.054,46 | **−668,00** | 0,71 |

- Δ = **−3.069,04** (−67,4 % del neto reportado).
- Los 9 TP fantasma concentran **4.028,88 de 4.883,88** (82,5 %) del P&L que muestra la viva.
- Fuera de muestra la viva pierde `−668,00` (PF 0,71); la original pierde `−1.895,44` (PF 0,14) sobre 13 ops.

**Por qué es el primero:** sin este cambio, cualquier otro ranking se construye sobre un P&L que no se puede
ejecutar. No cuesta ninguna ejecución nueva: ya está medido. Y cambia el veredicto de "rentable" a
"no rentable fuera de muestra".

### 2. Entrada por retroceso del 30 % del OR (`retr30`)

**Decisión que cambia:** la entrada de la viva (0,382 → 0,30).

| Variante | Ops | Neto | PF | DD | OOS ops | OOS neto | OOS PF | OOS DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| viva honesta | 72 | 1.481,62 | 1,17 | 2.054,46 | 17 | −668,00 | 0,71 | 983,04 |
| `retr30` | 68 | **4.291,10** | 1,67 | 1.683,42 | 12 | **+610,04** | 1,44 | 423,70 |

- Δ vs viva honesta: **+2.809,48** neto, **+1.278,04** OOS, DD −371,04.
- Δ vs original (`661,44`, OOS `−1.895,44`): +3.629,66 neto, +2.505,48 OOS.
- IS 3.681,06 (PF 1,73) y OOS +610,04: la única variante con OOS > 0 y DD < 2.000 a 1×.

**Por qué:** es el único cambio de estrategia que sobrevive fuera de muestra. El resto de mejoras de neto
(`tp30`, `retr25`, `retr35`, `minstop_025`) se apoya en IS y se da la vuelta en OOS.

### 3. Gate de coste 2× y sizing sobre `retr30`

**Decisión que cambia:** desplegar o no, y con qué riesgo.

- A 2× el coste sube a 1,24/lado + 2 ticks; el DD de `retr30` (1.683,42 a 1×) es el único que puede cruzar
  los 2.000.
- La palanca de riesgo ya está medida a 1× y no sale gratis: `retr30_risk080` baja el DD a 1.090,00 pero el
  OOS pasa de **+610,04 a −91,04** (−701,08). Bajar riesgo normaliza el tamaño y se come el edge.
- Es el último dato que puede vetar el paso 2. Sin él, `retr30` es "candidata medida a 1×", no "desplegable".

**Estado: no iniciado.** Por instrucción no se ha lanzado la fase 2× ni el `combine`.

## Descartes

| Propuesta | Medido | Por qué se retira |
|---|---|---|
| `retr25`, `retr35` | 5.216,90 / 5.285,00 total; OOS **−217,04 / −258,40** | Todo el neto es IS (5.433,94 / 5.543,40). Confirman que 0,30 es el pico OOS, no un rango a barrer. |
| `retr30_tp30` | 3.926,62; DD 2.374,48; OOS +613,54 | Domina `retr30`: +3,50 OOS a cambio de −364,48 de neto y +691,06 de DD, incumpliendo DD < 2.000. |
| `retr30_risk080` | 2.914,46; DD 1.090,00; OOS **−91,04** | El sizing por riesgo elimina el edge OOS. Sirve como perilla del paso 3, no como propuesta. |
| `tp25`, `tp30` | 2.491,90 / 3.518,16; OOS −215,50 / **+1,00** | El TP ancho gana solo en IS; su OOS es ruido puro (PF 1,00). No hay decisión que sostener. |
| `excl_1200_1400`, `minstop_025`, `maxwidth_10`, `smt_off` | 942,72 / 1.853,58 / 1.289,56 / 258,66; OOS −413,56 / −681,66 / −551,78 / −851,66 | Ningún filtro sobrevive OOS. `minstop_025` es el caso típico: 2.535,24 IS contra −681,66 OOS. `maxwidth` rompe DD (2.362,74) y `smt_off` lo destroza (3.092,26). |
| `slbuf2`, `slbuf6`, `sl250`, `retest16`, `valid150` | 2.196,42 / 1.541,10 / 1.533,74 / 1.768,98 / −1.033,74; OOS −43,48 / −658,00 / −503,04 / −848,72 / −2.000,14 | Ninguno supera a la viva honesta en OOS. `valid150` además pierde dinero (PF 0,87). |
| `timestop30`, `timestop60`, `timestop120` | 566,12 / 415,62 / 1.208,62; OOS +356,76 / −539,00 / −668,00 | Los tres quedan por debajo de 1.481,62. El de 120 deja el OOS idéntico a la viva: no hace nada. |
| Límite causal `limit15/30/60` | 350,08 / 898,02 / 1.143,50; 25 / 19 / 9 no-fills; OOS −374,18 / −764,12 / −880,34 | Ahorra coste de entrada pero pierde las ops que sí corrían. El "ahorro" no compensa los no-fills. |
| Sizing puro `risk080/070/060`, `mc7/mc6`, `limit30_risk*`, combinaciones | 809,46–1.462,34; OOS ≤ −471,70 (mc6/mc7 repiten −668,00) | Todos por debajo de la viva honesta. `mc6`/`mc7` solo tocan 1–2 ops: perillas de DD, no propuestas. Se usan únicamente dentro del paso 3. |
| `original_next_open` | 661,44; OOS −1.895,44 | Referencia de comparación, no propuesta. |

## Notas de honestidad

- Todos los números son **medidos a 1×**. El 2× es la única dimensión sin medir de los tres pasos y está
  declarado como gate, no como resultado.
- No se ha ejecutado el bootstrap final (fase `combine`): el corte se hace por OOS y dominancia, que ya
  excluye a todos los descartados sin necesidad de p-valor. El p-valor de `retr30` queda pendiente para el
  gate del paso 3.
- Descartar no borra evidencia: los JSON y logs quedan intactos; simplemente no consumen más ejecuciones ni
  entran en el ranking.
- Sin cambios en el proceso 8765, su config, la DB ni H1; sin commits.
