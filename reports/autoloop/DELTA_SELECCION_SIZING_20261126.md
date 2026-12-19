# Delta viva vs original: señales extra, comunes y sizing

**Corte:** 2026-11-26. **Fill:** `next_open` 1× y 2×. **Datos:** los JSON de fase ya persistidos; no se re-simuló nada.

## 0. Respuesta corta

El delta de la viva es **+820,18**. Las **40 señales extra** aportan **+2.143,18** y las **6 original-only evitadas** añaden **+1.357,74**: la selección suma **+3.500,92**. Las **32 comunes restan -2.680,74**. El neto es la suma de esos tres bloques.

Con riesgo normalizado a **250 $** por señal, la selección vale **+3.670,33**, las comunes **-2.188,44** y el sizing/riesgo real **-661,72**. El delta normalizado sería **+1.481,90**; el sizing lo reduce a **+820,18**.

No es una mejora de sizing: **el sizing resta**, no suma. La fuente positiva es la selección; el lastre es la ejecución de las señales comunes.

## 1. Método

- Emparejamiento exacto por `signal_id`: 32 comunes, 40 solo viva, 6 solo original.
- `risk = qty × 2 $/punto × |entry_price − stop|`; es el riesgo de stop real, no el planificado.
- `PnL normalizado = pnl / risk × 250`; 250 $ = 1 % de 25.000 $ de capital inicial.
- `sizing = delta real − delta normalizado`; mide la asignación de riesgo/contratos, no la selección.
- Coste 1× y 2×; fill `next_open`; fees incluidos en `pnl`.

## 2. Contribución bruta (1×)

| Componente | N viva | N orig | PnL viva | PnL orig | Δ viva−orig |
|---|---|---|---|---|---|
| Comunes | 32 | 32 | -661,56 | 2.019,18 | -2.680,74 |
| Extra de la viva | 40 | 0 | 2.143,18 | 0,00 | +2.143,18 |
| Original-only evitadas | 0 | 6 | 0,00 | -1.357,74 | +1.357,74 |
| Selección (extra + evitadas) | 40 | 6 | 2.143,18 | -1.357,74 | +3.500,92 |
| Total | 72 | 38 | 1.481,62 | 661,44 | +820,18 |

Las extra por sí solas explican **+2.143,18**, más que el delta total; las comunes lo reducen en **-2.680,74**. Las seis evitadas son todas perdedoras: evitarlas aporta **+1.357,74**.

## 3. Riesgo normalizado: selección vs sizing (1×)

| Componente | Δ real | Δ normalizado 250 $ | Sizing (real − norm.) |
|---|---|---|---|
| Comunes | -2.680,74 | -2.188,44 | -492,30 |
| Extra de la viva | +2.143,18 | +2.099,94 | +43,24 |
| Original-only evitadas | +1.357,74 | +1.570,39 | -212,65 |
| Selección (extra + evitadas) | +3.500,92 | +3.670,33 | -169,41 |
| Total | +820,18 | +1.481,90 | -661,72 |

La **selección** es **+3.670,33** a riesgo igualado; las **comunes** siguen siendo **-2.188,44**. El drag común no es solo que la viva size más: persiste al normalizar. El **sizing reduce el delta en 661,72**, porque el riesgo real se asigna de forma menos favorable que 250 $ planos.

### Comunes: mismos 12 ganadores y 20 perdedores, distinto payoff

| Comunes | Ganadores | Perdedores | Bruto ganador | Bruto perdedor | Neto |
|---|---|---|---|---|---|
| Viva | 12 | 20 | 4.067,80 | -4.729,36 | -661,56 |
| Original | 12 | 20 | 5.641,66 | -3.622,48 | 2.019,18 |
| Δ | 0 | 0 | -1.573,86 | -1.106,88 | -2.680,74 |

El conteo es idéntico (12/20), pero la viva gana **1.573,86** menos en los ganadores y pierde **1.106,88** más en los perdedores. Eso explica los **-2.680,74** de las comunes. El patrón es compatible con que el TP 2 y la entrada con retest 24 empeoren estas señales; no se prueba causalidad con 32 observaciones.

### Riesgo real

| Grupo | N | Riesgo medio $ | Ganadores | Perdedores |
|---|---|---|---|---|
| Viva | 72 | 241,61 | 34 | 38 |
| Original | 38 | 212,29 | 12 | 26 |
| Comunes viva | 32 | 226,60 | 12 | 20 |
| Comunes original | 32 | 211,09 | 12 | 20 |
| Extra viva | 40 | 253,62 | 22 | 18 |
| Evitadas original | 6 | 218,67 | 0 | 6 |

La viva arriesga de media **241,61** por trade frente a **212,29** de la original. En las comunes, la viva arriesga **226,60** y la original **211,09**. Además, la viva arriesga **233,43** en los perdedores comunes y **215,23** en los ganadores; la original, **223,54** y **190,34**. Esa asignación más adversa explica el gap de **-492,30**; el de las extra es **+43,24**.

## 4. 2×: el mismo signo

| Escenario | Δ real | Δ norm. | Selección norm. | Comunes norm. | Sizing |
|---|---|---|---|---|---|
| 1× | +820,18 | +1.481,90 | +3.670,33 | -2.188,44 | -661,72 |
| 2× | +667,36 | +1.432,88 | +3.475,16 | -2.042,28 | -765,52 |

A 2× el delta cae a **+667,36**, pero la selección sigue positiva (**+3.475,16**) y las comunes negativas (**-2.042,28**); el sizing reduce el delta en **765,52**. No es un artefacto del coste 1×.

## 5. Por ventana

| Ventana | Comunes N | Común raw | Común norm. | Extra raw | Evitadas raw | Δ raw | Δ norm. |
|---|---|---|---|---|---|---|---|
| W1 | 7 | -995,52 | -721,12 | +539,86 | +450,72 | -4,94 | +124,11 |
| W2 | 3 | -400,78 | -280,56 | +42,66 | +161,20 | -196,92 | -96,87 |
| W3 | 9 | -551,78 | -556,96 | -221,48 | 0,00 | -773,26 | -577,42 |
| W4 | 4 | -698,28 | -501,67 | +1.266,14 | 0,00 | +567,86 | +973,49 |
| W5 | 3 | +191,20 | +6,83 | +34,36 | +434,90 | +660,46 | +448,02 |
| W6 | 6 | -225,58 | -134,96 | +481,64 | +310,92 | +566,98 | +610,56 |

W4 aporta **+567,86** del delta; fuera de W4 quedan **+252,32** reales (**+508,41** normalizados). Las extra fuera de W4 siguen positivas, pero el resultado está concentrado: no es un edge uniforme en las seis ventanas.

## 6. Ejemplos que explican el drag común

Peores diferencias comunes (viva − original):

| Sesión | Dir. | Viva | Original | Δ | Salida viva | Salida orig. |
|---|---|---|---|---|---|---|
| 2025-03-27 | long | -266,20 | 456,30 | -722,50 | stop_loss | take_profit |
| 2026-05-22 | long | -252,72 | 318,80 | -571,52 | stop_loss | take_profit |
| 2025-12-24 | long | 428,28 | 768,80 | -340,52 | take_profit | take_profit |
| 2025-11-28 | long | 357,52 | 614,28 | -256,76 | take_profit | session_close |
| 2025-03-17 | short | -456,72 | -203,70 | -253,02 | stop_loss | stop_loss |

Mejores diferencias comunes:

| Sesión | Dir. | Viva | Original | Δ | Salida viva | Salida orig. |
|---|---|---|---|---|---|---|
| 2026-06-17 | short | 261,76 | -237,72 | +499,48 | take_profit | stop_loss |
| 2025-02-11 | long | 457,56 | 162,78 | +294,78 | take_profit | session_close |
| 2026-01-21 | long | -116,22 | -233,70 | +117,48 | stop_loss | stop_loss |

Las extra que más aportan:

| Sesión | Dir. | PnL viva | Qty | Salida |
|---|---|---|---|---|
| 2025-01-29 | short | 493,04 | 4 | take_profit |
| 2025-10-29 | short | 472,52 | 2 | take_profit |
| 2025-12-31 | short | 419,04 | 4 | take_profit |
| 2026-04-16 | long | 399,04 | 4 | take_profit |
| 2025-05-28 | short | 398,80 | 5 | take_profit |

Las seis original-only evitadas:

| Sesión | Dir. | PnL original | Qty | Salida |
|---|---|---|---|---|
| 2025-01-27 | long | -450,72 | 3 | stop_loss |
| 2026-05-04 | long | -248,70 | 5 | stop_loss |
| 2026-02-19 | long | -231,20 | 5 | stop_loss |
| 2026-03-23 | long | -203,70 | 5 | stop_loss |
| 2025-05-12 | short | -161,20 | 5 | stop_loss |
| 2026-04-06 | short | -62,22 | 3 | stop_loss |

## 7. Lectura y límites

- **Selección no es causal.** Las 40 extra no son aleatorias: las elige la propia configuración de la viva. El desglose dice de dónde sale el P&L, no que esas señales vayan a repetir.
- **Comunes no es sizing puro.** Comparten `signal_id`, pero no entrada, stop ni TP. El drag común de **-2.188,44** ya está normalizado a riesgo igual; el sizing añade **-492,30**.
- **El total no es significativo.** La auditoría da p=0,501 (R2-S) y el bootstrap por sesión 0,7266. Los bloques de esta descomposición heredan ese ruido; no se presenta ninguno como alpha demostrado.
- **Concentración.** W4 explica el 69 % del delta; fuera de W4 el neto es **+252,32**. Las extra fuera de W4 siguen positivas, pero mucho menores.
- **Normalización alternativa.** Con `planned_risk_amount` en vez del stop real: comunes -2.861,70, selección +4.300,14, sizing -618,26. El signo no cambia; la base primaria es el stop real porque el gap de `next_open` altera el riesgo.
- **Sin forward, sin cola, sin H1.** No se prueba que la selección se repita; solo se mide lo que hizo en W1–W6.

## 8. Constancia

Solo lectura: se cargaron los dos JSON de fase; no se abrió SQLite, no se ejecutó el motor, no se accedió a H1, no se reinició ni reconfiguró el 8765. No hay commit ni push. El estado del 8765 y los hashes de config/DB se comprueban por separado al cerrar.

**Fuentes:** `improvement_proposals_20261126_1x.json` (`07dde1bef197…`) y `improvement_proposals_20261126_2x.json` (`b3763689b306…`).
