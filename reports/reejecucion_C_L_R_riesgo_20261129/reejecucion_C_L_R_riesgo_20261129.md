# C/L/R a 1 contrato y 1 % de riesgo: edge en R vs sizing

**Run:** `REEJECUCION-C-L-R-RIESGO-20261129` · **Schema:** `reejecucion-c-l-r-riesgo-20261129-v1`  
**Fecha:** 2026-11-29 · **Muestra:** 90 sesiones, 2025-01-14 -> 2026-06-17, sin H1.  
**Naturaleza:** solo lectura sobre los artefactos de fase 0. No se consultó el 8765, no se abrió la DB, no se leyó `data/bars.csv` ni H1, no se escribió config ni artefactos de fase 0. Sin commit.

## 0. Veredicto

- **A 1 contrato, el edge de la manual es positivo pero débil:** 2,211 R totales, 0,0351 R/op, R-DD 9,462 R, RDD_R 0,234, 130,88 USD por contrato a 1×. A 2×: 0,469 R y -5,24 USD; el edge desaparece después de costes.
- **El original C tiene más edge que la manual a igual riesgo:** 3,973 R / 0,1074 R/op / RDD_R 0,379 a 1×; 2,181 R / RDD_R 0,200 a 2×. La manual no supera a C en R total, R/op ni RDD_R; su DD-R absoluto es algo menor (9,462 vs 10,470), pero genera menos R.
- **R es el más fuerte en el sample completo:** 12,497 R / RDD_R 1,348 a 1×; 11,025 R / RDD_R 1,153 a 2×; 1.735,14 / 1.599,78 USD por contrato. Su edge sobrevive al coste 2×.
- **OOS (W5–W6) negativo en los tres:** C -8,661 R (12 ops), L -7,343 R (14), R -0,066 R (12). El edge del sample completo se concentra en W1–W4; en OOS R es el menos malo, no un brazo rentable.
- **La pérdida dinámica de la manual es, sobre todo, sizing:** su USD dinámico ejecutable es -806,24 (1×) y -1.192,48 (2×), pero su edge a 1 contrato es 130,88 / -5,24. El efecto de sizing es -937,12 / -1.187,24; la asignación de qty es -1.171,87 / -1.177,84. La manual no pierde por un edge negativo a 1×, pierde porque su qty se asigna mal y porque su edge es inferior al de C/R.
- **Contraste ejecutable L−C:** ΔR total -1,763 / -1,712 R; ΔUSD dinámico -1.476,38 / -1.557,26 = edge -249,74 / -305,48 + sizing -1.226,64 / -1.251,78.
- **El +820,18 publicado no es edge:** se descompone en edge publicado +609,84 y sizing +210,34; al quitar los 9 no-fills, el edge ejecutable es −249,74 y el sizing −1.226,64. La ventaja publicada es selección/no-fill, no una ventaja de ejecución.

## 1. Normalización y definiciones

- **1 contrato por trade** y **tope de riesgo 1 % de 25.000 USD = 250,00**. El stop máximo es 200 ticks en C (100 USD/contrato) y 300 en L/R (150 USD/contrato); 1 contrato cabe en todos y elimina el sizing dinámico. El riesgo realizado es 1R, no el 100 % del tope.
- **R neto** = `(net_pnl / qty) / (|fill − stop| × 2,00)`; incluye fees. **R bruto** = misma fórmula con `gross_pnl`; equivale al `r_multiple` del trade.
- **DD en R** = máximo drawdown de la curva de R neto ordenada por `exit_ts`. **RDD_R** = R total / DD en R.
- **USD 1 contrato** = `net_pnl / qty`. **USD a 250 USD de riesgo** = `R neto × 250`; es una normalización al presupuesto completo, no una qty entera.
- **Qty dinámica** = qty histórica del ledger. Se descompone: `USD dinámico − USD 1c = nivel de tamaño + asignación`, con `nivel = (qty_media − 1) × USD 1c` y `asignación = USD dinámico − qty_media × USD 1c`.
- **Primario:** set ejecutable (auditoría `never_fillable_before_exit`). **Sensibilidad:** set publicado de fase 0 (`no-fill=0` por construcción). La lente es `next_open`; no se re-simulan fills/exits.

## 2. Edge a 1 contrato (set ejecutable)

| Coste | Brazo | Ops | R total | R/op | R-PF | R win | R-DD | RDD_R | OOS R | USD 1c | DD USD 1c | USD 250 | DD USD 250 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x | C | 37 | 3,973 | 0,1074 | 1,156 | 32,43 % | 10,470 | 0,379 | -8,661 | 380,62 | 492,38 | 993,31 | 2.617,56 |
| 1x | L | 63 | 2,211 | 0,0351 | 1,058 | 39,68 % | 9,462 | 0,234 | -7,343 | 130,88 | 851,68 | 552,66 | 2.365,53 |
| 1x | R | 64 | 12,497 | 0,1953 | 1,411 | 48,44 % | 9,274 | 1,348 | -0,066 | 1.735,14 | 827,10 | 3.124,15 | 2.318,45 |
| 2x | C | 37 | 2,181 | 0,0590 | 1,082 | 32,43 % | 10,918 | 0,200 | -9,291 | 300,24 | 519,26 | 545,30 | 2.729,59 |
| 2x | L | 63 | 0,469 | 0,0074 | 1,012 | 39,68 % | 10,117 | 0,046 | -7,705 | -5,24 | 921,36 | 117,30 | 2.529,37 |
| 2x | R | 64 | 11,025 | 0,1723 | 1,355 | 48,44 % | 9,559 | 1,153 | -0,348 | 1.599,78 | 858,70 | 2.756,31 | 2.389,65 |

**Lectura:** el R total y el R/op son la parte que no depende del tamaño. C supera a L en ambos costes; R supera a ambos con margen. El DD en R es parecido entre brazos (9,27–10,92 R); la diferencia está en cuánto R genera cada uno, no en un DD-R desproporcionado. En OOS (W5–W6) los tres son negativos: C -8,661, L -7,343, R -0,066 R; R es el menos negativo. `USD 250` normaliza cada R a un presupuesto de 250 USD (1 % de 25.000); el riesgo realizado medio a 1 contrato es 59–106 USD, así que `USD 1c` no está al tope.

## 3. Sizing: 1 contrato vs qty dinámica

| Coste | Brazo | Qty media | Riesgo medio 1c | USD 1c | USD dinámico | Sizing total | Nivel de tamaño | Asignación | Corr(qty, R) | RDD dinámico |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x | C | 3,76 | 59,05 | 380,62 | 670,14 | 289,52 | 1.049,28 | -759,76 | -0,136 | 0,341 |
| 1x | L | 2,79 | 93,84 | 130,88 | -806,24 | -937,12 | 234,75 | -1.171,87 | -0,118 | -0,301 |
| 1x | R | 2,28 | 105,74 | 1.735,14 | 3.200,96 | 1.465,82 | 2.223,15 | -757,33 | -0,070 | 1,673 |
| 2x | C | 3,76 | 59,55 | 300,24 | 364,78 | 64,54 | 827,69 | -763,15 | -0,148 | 0,177 |
| 2x | L | 2,79 | 94,34 | -5,24 | -1.192,48 | -1.187,24 | -9,40 | -1.177,84 | -0,126 | -0,415 |
| 2x | R | 2,28 | 106,24 | 1.599,78 | 2.891,42 | 1.291,64 | 2.049,72 | -758,08 | -0,074 | 1,460 |

**Lectura:** el **nivel de tamaño** es positivo en 1× para los tres (la qty media > 1 amplifica el edge de 1 contrato); a 2× queda en ≈0 en L (-9,40). La **asignación** es negativa para los tres: la qty no está alineada con el R. En la manual la asignación (-1.171,87 / -1.177,84) supera su edge de 1 contrato (130,88 / -5,24); en C y R la asignación también resta, pero el nivel de tamaño y el edge son mayores. El problema de la manual no es solo “tener 8 contratos”: es **cómo** los asigna.

## 4. Contraste y descomposición edge/sizing

| Contraste | Coste | ΔR total | ΔR/op | ΔUSD dinámico | ΔUSD edge (1c) | ΔUSD sizing | ΔDD-R | ΔRDD_R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L-C | 1x | -1,763 | -0,0723 | -1.476,38 | -249,74 | -1.226,64 | -1,008 | -0,146 |
| R-L | 1x | 10,286 | 0,1602 | 4.007,20 | 1.604,26 | 2.402,94 | -0,188 | 1,114 |
| R-C | 1x | 8,523 | 0,0879 | 2.530,82 | 1.354,52 | 1.176,30 | -1,196 | 0,968 |
| L-C | 2x | -1,712 | -0,0515 | -1.557,26 | -305,48 | -1.251,78 | -0,801 | -0,153 |
| R-L | 2x | 10,556 | 0,1648 | 4.083,90 | 1.605,02 | 2.478,88 | -0,559 | 1,107 |
| R-C | 2x | 8,844 | 0,1133 | 2.526,64 | 1.299,54 | 1.227,10 | -1,360 | 0,954 |

**Identidad:** `ΔUSD dinámico = ΔUSD edge + ΔUSD sizing`. La columna de sizing es el residuo exacto de la comparación a 1 contrato; no es una estimación. El edge de L−C es negativo en 1× y 2×; el sizing es el componente dominante de la pérdida dinámica.

## 5. Publicado vs ejecutable: no-fills

| Coste | Brazo | R publicado | R ejecutable | R no-fill | USD 1c publicado | USD 1c ejecutable | USD 1c no-fill | Dinámico no-fill |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1x | C | 3,963 | 3,973 | -0,010 | 378,88 | 380,62 | -1,74 | -8,70 |
| 1x | L | 9,891 | 2,211 | 7,680 | 988,72 | 130,88 | 857,84 | 2.287,86 |
| 1x | R | 16,089 | 12,497 | 3,592 | 2.079,68 | 1.735,14 | 344,54 | 1.090,14 |
| 2x | C | 2,161 | 2,181 | -0,020 | 296,76 | 300,24 | -3,48 | -17,40 |
| 2x | L | 7,893 | 0,469 | 7,424 | 832,44 | -5,24 | 837,68 | 2.207,22 |
| 2x | R | 14,501 | 11,025 | 3,476 | 1.935,86 | 1.599,78 | 336,08 | 1.060,28 |

**Lectura:** el R publicado de la manual (9,891) cae a 2,211 al excluir sus 9 no-fills; 7,680 R (77,65 %) no son ejecutables. En C el no-fill (1) aporta -1,74 USD a 1 contrato, de modo que el R ejecutable sube ligeramente al excluirlo; en R los 4 no-fills aportan 3,592 R. El 820,18 publicado de L−C se descompone en 609,84 de edge y 210,34 de sizing; el ejecutable L−C es -249,74 de edge y -1.226,64 de sizing.

## 6. Presupuesto de riesgo y DD

- **Tope:** 250,00 (1 % de 25.000 USD). Riesgo máximo de 1 contrato: 169,00; **todos los trades caben** (True). La utilización media del tope con 1 contrato es 37,54 % en L, 42,30 % en R y 23,62 % en C.
- **DD en R:** C 10,470/10,918 R; L 9,462/10,117 R; R 9,274/9,559 R (1×/2×). El DD-R es similar; la diferencia está en el R total y en el RDD_R. A 1 contrato, RDD_R: C 0,379/0,200, L 0,234/0,046, R 1,348/1,153.
- **DD en USD:** el DD a 1 contrato y el DD dinámico se separan en la tabla de sizing. La normalización a 250 USD de riesgo multiplica el DD-R por 250; no es una qty entera.
- **Qty dinámica:** usa más presupuesto que 1 contrato, pero la asignación es negativa en los tres. En la manual, la qty media es 2,79 y la correlación qty-R es -0,118; en R la qty media es 2,28 y el edge de 1 contrato es tan alto que el dinámico sigue ganando.

## 7. Implicación

- **La manual no tiene un edge superior:** a 1 contrato y 1 % de riesgo, C la supera en R total, R/op y RDD_R en 1× y 2×; R la supera por un margen amplio. Su ventaja publicada es no-fill + sizing, no edge.
- **La pérdida dinámica de la manual es mayoritariamente sizing:** su edge a 1 contrato es positivo a 1× (130,88) pero pequeño; la asignación de qty lo convierte en -806,24. A 2× el edge ya es ≈0 y el sizing termina de destruirlo.
- **C es el baseline más honesto:** edge positivo en 1× y 2× a 1 contrato, RDD_R 0,379/0,200. **R es el candidato con más edge en el sample completo:** 12,50/11,03 R, RDD_R 1,348/1,153, USD 1c 1.735,14/1.599,78, y el dinámico 3.200,96/2.891,42; su OOS es ≈0 (-0,07 R), no positivo. Nada es deployment-ready: sigue siendo in-sample y sin forward.

## 8. Verificación y límites

- **Filas:** ledger 3000; next_open C/L/R 356; ejecutables 328; no-fills 28.
- **Identidad de escala:** `net1 × qty = net`; error máximo 0.0. **Identidad de sizing:** nivel + asignación = sizing total; todas OK: True.
- **Reproducción:** los netos dinámicos ejecutables coinciden al céntimo con el informe previo (C 670,14/364,78; L −806,24/−1.192,48; R 3.200,96/2.891,42).
- **Sin escrituras:** no se tocó el 8765, la config, la DB, `data/bars.csv` ni H1; no se modificó fase 0; sin commit.
- **Límites:** no se re-simulan fills/exits (se reescala el `next_open` persistido); R neto incluye fees; el DD-R es sobre W1–W6; el set ejecutable usa la auditoría de no-fills; el USD a 250 USD es una normalización; la qty dinámica es histórica; sin bootstrap/p en esta corrida; sin forward/H1.

## 9. Reproducibilidad

```bash
python reports/reejecucion_C_L_R_riesgo_20261129/reejecucion_C_L_R_riesgo_20261129.py
sha256sum -c reports/reejecucion_C_L_R_riesgo_20261129/reejecucion_C_L_R_riesgo_20261129.md.sha256
sha256sum -c reports/reejecucion_C_L_R_riesgo_20261129/reejecucion_C_L_R_riesgo_20261129.json.sha256
sha256sum -c reports/reejecucion_C_L_R_riesgo_20261129/reejecucion_C_L_R_riesgo_20261129.py.sha256
```

