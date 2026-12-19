> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Propuestas de rentabilidad para la viva 8/300 del 8765

**Fecha:** 2026-11-26 · **Dataset:** W1–W6, 362 sesiones (2025-01-10 … 2026-06-30) · **Holdout:** no usado.

> Trabajo read-only: no se reinició el 8765, no se escribió su config ni la DB, no se usó H1 y no se hizo commit ni push.

## 0. Veredicto y recomendación única

**No hay una mejora de estrategia que pueda presentarse como rentable y adoptable.** La única acción que cambia una decisión es corregir el fill: la viva reporta **4.550,66** con `signal_price`, pero con el fill comparable `next_open` quedan **1.481,62** (Δ **−3.069,04**), PF **1,17** y DD **2.054,46**. El 82,5 % del P&L headline son 9 trades que nunca fueron ejecutables en el nivel señalado; con `next_open` esos mismos 9 trades siguen siendo el mejor grupo (**+2.287,86**), mientras los otros 63 suman **−806,24**.

**Recomendación única:** cambiar **primero la medición** de `signal_price` a `next_open` (y, si se opera con límite, contabilizar los no-fills); **no cambiar parámetros de la estrategia**. Mantener la viva `8/300/210/24` en paper. La única hipótesis económica que merece un forward es `retr30` (profundidad 0,382 → 0,30), pero **no se adopta**: p = 0,1396, IC95 % incluye cero y solo hay 12 operaciones OOS.

### Delta de la recomendación

| Decisión | Neto | PF | DD | Lectura |
|---|---:|---:|---:|---|
| Corregir fill `signal_price` → `next_open` | -3.069,04 | -0,41 | +723,64 | No es una mejora de rentabilidad; elimina 3.069,04 de P&L no ejecutable. |
| No cambiar parámetros (viva next_open) | 0 | 0 | 0 | Mantener 72 ops / 1.481,62 / 1,17 / 2.054,46. |
| `retr30` (candidata, no adoptada) | +2.809,48 | +0,50 | -371,04 | p = 0,1396; IC95 % incluye cero; OOS +610,04 con 12 ops. Solo forward. |

**Medido vs inferido.** Medido: re-simulación W1–W6 con el harness, costes 1×/2× y bootstrap por sesión. Inferido: que `retr30` repita en forward; no está demostrado. Ninguna cifra de esta tabla usa `signal_price` salvo la fila de corrección, que precisamente cuantifica su sesgo.

## 1. Alcance, método y referencias

- **Viva:** `profiles/live_8765/config.json`, `8/300/210/24`, TP 2, `or_retracement` 0,382, `touch`, `signal_price`.
- **Original:** `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open`.
- **Motor:** `server.backtest._simulate`, mismas ventanas y dataset que la auditoría; capital inicial 25.000; 0,62/lado + 1 tick a 1×; 1,24/lado + 2 ticks a 2×.
- **Fills:** `signal_price` (referencia, no comparable), `next_open` (ejecutable siempre) y límite causal con TTL 15/30/60 min y no-fills contabilizados.
- **Bootstrap:** sesión, bloque 20, 10.000 réplicas, semilla 20250102; ceros en sesiones sin trade. IC95 % por percentiles; p de dos colas.
- **IS/OOS:** W1–W4 / W5–W6. No hay walk-forward específico de `retr30`; el walk-forward de presets existente se cita como control de sobreajuste.
- **Provenance:** las fases 1×/2× base son re-simulaciones persistidas del mismo harness (35 y 5 variantes); esta pasada añade la extensión 2× de riesgo 0,80/0,70/0,60 % y `maxwidth_06`. No se re-ejecutaron las 35 variantes base (6.426,9 s); sus SHA-256 están en el JSON.

`8/300` significa `max_contracts=8` y `max_sl_ticks=300`; `210/24`, `setup_validity_minutes=210` y `retest_tolerance_ticks=24`. La tabla siguiente es la configuración efectiva, no una reconstrucción de la API.

| Parámetro | Viva 8765 | Original 5/200/150/12 |
|---|---|---|
| Entrada | or_retracement / touch | or_mid / close |
| Retroceso del OR | 0,382 | 0,382 |
| Retest (ticks) | 24 | 12 |
| Validez (min) | 210 | 150 |
| TP (R) | 2 | 3 |
| Máx. contratos | 8 | 5 |
| Máx. stop (ticks) | 300 | 200 |
| Riesgo/trade | 1,0 % | 1,0 % |
| Ancho máx. OR | 1,2 % | 1,2 % |
| SMT | sí | sí |
| Fill | signal_price | next_open |

La original canónica aplica `setup_validity_minutes=150` y `retest_tolerance_ticks=12`; el fichero físico `profiles/backtest_real/config.json` contiene 210/24 y se parchea en memoria, como en la auditoría.

### Referencias canónicas

| Brazo | Fill | Ops | Neto | PF | DD | OOS neto | OOS PF |
|---|---|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12` | next_open | 38 | 661,44 | 1,13 | 1.967,82 | -1.895,44 | 0,14 |
| Viva `8/300` | next_open | 72 | 1.481,62 | 1,17 | 2.054,46 | -668,00 | 0,71 |
| Viva `8/300` | signal_price | 72 | 4.550,66 | 1,58 | 1.330,82 | 251,26 | 1,12 |

**2× de referencia:** viva next_open **1.014,74 / 1,11 / 2.284,92**; original **347,38 / 1,07 / 2.064,14**. A 2× la viva honesta ya incumple DD < 2.000; el sizing debe leerse contra ese punto, no contra `signal_price`.

**Viva vs original, fill comparable.** 1×: **+820,18** de neto, **+0,04** de PF, **+86,64** de DD y **+1.227,44** de OOS. 2×: **+667,36** de neto, **+0,04** de PF y **+220,78** de DD. El p R2-S de la auditoría para 1× es **0,501**; el bootstrap por sesión de este runner da **0,7266**. Ninguno es significativo.

## 2. (1) Sesgo de llenado: qué neto sobrevive con contabilidad honesta

### 2.1 Modelos de fill

| Modelo | Ops | Neto 1× | PF | DD | Δ neto vs viva next_open | Δ PF | Δ DD | Δ neto vs original | No-fills | OOS neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva 8/300, signal_price (referencia del modelo) | 72 | 4.550,66 | 1,58 | 1.330,82 | +3.069,04 | +0,41 | -723,64 | +3.889,22 | — | 251,26 |
| Viva 8/300, next_open (referencia honesta) | 72 | 1.481,62 | 1,17 | 2.054,46 | 0,00 | 0,00 | 0,00 | +820,18 | — | -668,00 |
| Original 5/200/150/12, next_open | 38 | 661,44 | 1,13 | 1.967,82 | -820,18 | -0,04 | -86,64 | 0,00 | — | -1.895,44 |
| Viva 8/300, límite causal TTL 15 min | 47 | 350,08 | 1,06 | 1.908,40 | -1.131,54 | -0,11 | -146,06 | -311,36 | 25 | -374,18 |
| Viva 8/300, límite causal TTL 30 min | 53 | 898,02 | 1,14 | 1.398,50 | -583,60 | -0,03 | -655,96 | +236,58 | 19 | -764,12 |
| Viva 8/300, límite causal TTL 60 min | 63 | 1.143,50 | 1,16 | 1.811,44 | -338,12 | -0,01 | -243,02 | +482,06 | 9 | -880,34 |

**Lectura.** `signal_price` no es una comparación: sobreestima el neto en **3.069,04** y el PF en **0,41**; el DD es **723,64** menor que el honesto. También invierte el OOS: **+251,26** con `signal_price` frente a **−668,00** con `next_open`. `next_open` es el benchmark ejecutable. El límite causal no arregla el problema: con TTL 30 deja **898,02** y 19 no-fills; con TTL 60, **1.143,50** y 9 no-fills. El coste de los no-fills (P&L que esas señales habrían dado con `next_open`) es **2.200,10** y **1.476,62**, respectivamente; el límite compensa parte con mejores entradas, pero no lo suficiente.

### 2.2 Los 9 trades no ejecutables

| Signal | Dir | Qty | Entrada ET | PnL signal_price | PnL next_open | Salida signal | Salida next |
|---|---|---:|---|---:|---:|---|---|
| 2025-01-24-short-1737731700 | short | 2 | 2025-01-24 11:59 | +465,52 | +329,52 | take_profit | take_profit |
| 2025-02-13-long-1739459700 | long | 8 | 2025-02-13 13:21 | +482,08 | +194,08 | take_profit | take_profit |
| 2025-06-24-long-1750775400 | long | 2 | 2025-06-24 11:06 | +441,52 | +335,52 | take_profit | take_profit |
| 2025-08-14-long-1755181800 | long | 5 | 2025-08-14 13:57 | +456,30 | +36,30 | take_profit | take_profit |
| 2025-08-26-long-1756217700 | long | 8 | 2025-08-26 13:56 | +378,08 | +250,08 | take_profit | take_profit |
| 2025-11-11-short-1762874100 | short | 2 | 2025-11-11 11:25 | +373,52 | +354,52 | take_profit | take_profit |
| 2026-04-16-long-1776351600 | long | 5 | 2026-04-16 14:32 | +551,30 | +399,04 | take_profit | take_profit |
| 2026-05-14-long-1778769000 | long | 2 | 2026-05-14 13:28 | +391,52 | +335,52 | take_profit | take_profit |
| 2026-05-26-long-1779804000 | long | 4 | 2026-05-26 12:31 | +489,04 | +53,28 | take_profit | take_profit |

**Total de los 9:** `signal_price` **4.028,88**; `next_open` **2.287,86**; diferencia **-1.741,02**. Los 9 eran TP con `signal_price`; el nivel no se volvió a tocar antes de la salida. Con `next_open` siguen siendo 9 ganadores, pero el P&L cae a **2.287,86**. Los otros 63 trades, que sí eran ejecutables en la vela de fill o después, suman **-806,24** con `next_open`.

| Grupo | Trades | Neto signal_price | Neto next_open | Ganadores | Mediana hora | Mediana OR % | Mediana stop/OR | Mediana retest (ticks) | Mediana delay (min) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fillable_at_fill_bar | 49 | +705,50 | +286,58 | 20 | 11,93 | 0,428 | 0,388 | 235,1 | 44,0 |
| fillable_later | 14 | +149,50 | -1.092,82 | 5 | 12,28 | 0,560 | 0,227 | 288,2 | 83,5 |
| never_fillable_before_exit | 9 | +4.028,88 | +2.287,86 | 9 | 13,35 | 0,492 | 0,173 | 267,6 | 95,0 |

**Consecuencia contraintuitiva:** el grupo que no era ejecutable en el nivel es el único que aporta con `next_open`. No se debe “filtrar los fantasmas”: el problema era el modelo de fill, no la señal. Cualquier filtro que elimine entradas tardías/anchas puede eliminar el mejor subconjunto honesto.

## 3. (2) Sizing y riesgo: DD < 2.000 a 1× y 2×

| Variante | Ops | Neto 1× | PF 1× | DD 1× | Neto 2× | PF 2× | DD 2× | OOS 1× | OOS 2× | Δ neto vs viva 1× | Δ DD vs viva 1× | Δ neto 2× vs viva | Δ DD 2× vs viva | Δ neto 2× vs original | DD < 2.000 en ambos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Viva, next_open, riesgo 0.80 % | 72 | 1.178,18 | 1,17 | 1.565,68 | 809,36 | 1,12 | 1.746,86 | -745,10 | -834,70 | -303,44 | -488,78 | -205,38 | -538,06 | +461,98 | sí |
| Viva, next_open, riesgo 0.70 % | 72 | 838,42 | 1,14 | 1.282,28 | 525,84 | 1,09 | 1.441,56 | -490,16 | -566,32 | -643,20 | -772,18 | -488,90 | -843,36 | +178,46 | sí |
| Viva, next_open, riesgo 0.60 % | 72 | 809,46 | 1,16 | 1.067,40 | 336,40 | 1,07 | 1.199,80 | -471,70 | -538,90 | -672,16 | -987,06 | -678,34 | -1.085,12 | -10,98 | sí |
| Viva, next_open, max_contracts 7 | 72 | 1.462,34 | 1,17 | 2.049,48 | n/d | n/d | n/d | -668,00 | n/d | -19,28 | -4,98 | n/d | n/d | n/d | no |
| Viva, next_open, max_contracts 6 | 72 | 1.443,06 | 1,17 | 2.044,50 | n/d | n/d | n/d | -668,00 | n/d | -38,56 | -9,96 | n/d | n/d | n/d | no |
| Retroceso 30 % + riesgo 0.80 % | 68 | 2.914,46 | 1,59 | 1.090,00 | 2.657,42 | 1,52 | 1.140,50 | -91,04 | -137,08 | +1.432,84 | -964,46 | +1.642,68 | -1.144,42 | +2.310,04 | sí |

**Lectura.** El riesgo 0,80/0,70/0,60 % de la viva reduce el DD, pero también el neto y el OOS; no es una mejora de rentabilidad. `retr30_risk080` es la única calibración medida que conserva un neto superior a la viva **y** DD < 2.000 a 1× y 2×: **2.914,46 / 1.090,00** a 1× y **2.657,42 / 1.140,50** a 2×, pero su OOS 1× es **−91,04** y el 2× **−137,08**: compra riesgo, no edge. Los contratos 7/6 no pasan el techo ni a 1× (DD 2.049,48 / 2.044,50) y no se midieron a 2×; no son una solución. A 2×, las ops son 72, 72 y 71 para riesgo 0,80/0,70/0,60; `retr30` y `retr30_risk080` conservan 68.

## 4. (3) Filtros de calidad de señal

La tabla de grupos ya muestra el problema: la hora, el ancho del OR y el retest separan algo a los grupos, pero el grupo “no ejecutable” es el que gana con `next_open`; un filtro que lo elimine destruye el resultado. Las condiciones probadas cubren sesión (hora y exclusión 12:00–14:00), volatilidad (ancho del OR), distancia del nivel (retest) y régimen/SMT. Las variantes re-simuladas lo confirman:

| Filtro | Ops | Neto | PF | DD | OOS neto | Δ neto vs viva | p vs viva | Resultado |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Viva, next_open, exclusión 12:00–14:00 | 40 | 942,72 | 1,19 | 1.863,04 | -413,56 | -538,90 | n/d | descartada |
| Viva, next_open, min_stop_or_ratio 0.25 | 43 | 1.853,58 | 1,42 | 1.698,28 | -681,66 | +371,96 | n/d | descartada |
| Viva, next_open, OR máximo 1.0 % | 70 | 1.289,56 | 1,15 | 2.362,74 | -551,78 | -192,06 | n/d | descartada |
| Viva, next_open, SMT off | 79 | 258,66 | 1,02 | 3.092,26 | -851,66 | -1.222,96 | n/d | descartada |
| Viva, next_open, tolerancia de retesteo 16 ticks | 74 | 1.768,98 | 1,20 | 1.978,66 | -848,72 | +287,36 | n/d | descartada |
| Viva, next_open, OR máximo 0.60 % (post-hoc) | 52 | 2.421,74 | 1,44 | 1.816,06 | -1.403,02 | +940,12 | 0,4288 | descartada |

**Resultado:** ningún filtro supera el OOS de la viva (`−668,00`). `excl_1200_1400` deja 942,72 y OOS −413,56; `minstop_025` 1.853,58 y OOS −681,66; `maxwidth_10` 1.289,56, DD 2.362,74 y OOS −551,78; `smt_off` 258,66, DD 3.092,26 y OOS −851,66; `retest16` 1.768,98 y OOS −848,72. La variante `maxwidth_06`, si está presente, se juzga con el mismo criterio; su umbral se eligió después de ver los 72 trades, así que es exploratorio y no una validación confirmatoria. Si no está, el informe lo declara como no ejecutado y no infiere su resultado.

## 5. (4) Parámetros: búsqueda acotada y sobreajuste

`8/300` son contratos/stop (`max_contracts=8`, `max_sl_ticks=300`); la búsqueda cubre 7/6 contratos y 250 ticks de stop, con 8/300 como base. También cubre profundidad de entrada, TP, buffers de stop, retesteo y validez; no se barrió `atr_period` ni `structural_depth`.

| Variante | Ops | Neto 1× | PF | DD | 2× neto | 2× DD | IS neto | OOS neto | OOS PF | Δ neto vs viva | Δ neto vs original | p vs viva |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva, next_open, retroceso 25 % del OR | 69 | 5.216,90 | 1,88 | 1.731,24 | n/d | n/d | 5.433,94 | -217,04 | 0,83 | +3.735,28 | +4.555,46 | 0,1182 |
| Viva, next_open, retroceso 30 % del OR | 68 | 4.291,10 | 1,67 | 1.683,42 | 3.951,70 | 1.750,84 | 3.681,06 | 610,04 | 1,44 | +2.809,48 | +3.629,66 | 0,1396 |
| Viva, next_open, retroceso 35 % del OR | 73 | 5.285,00 | 1,76 | 1.385,82 | n/d | n/d | 5.543,40 | -258,40 | 0,85 | +3.803,38 | +4.623,56 | 0,0114 |
| Viva, next_open, TP 2.5R | 72 | 2.491,90 | 1,28 | 1.787,56 | n/d | n/d | 2.707,40 | -215,50 | 0,91 | +1.010,28 | +1.830,46 | 0,2366 |
| Viva, next_open, TP 3.0R | 72 | 3.518,16 | 1,38 | 1.756,52 | n/d | n/d | 3.517,16 | 1,00 | 1,00 | +2.036,54 | +2.856,72 | 0,0998 |
| Viva, next_open, buffer de stop 2 ticks | 72 | 2.196,42 | 1,26 | 2.002,94 | n/d | n/d | 2.239,90 | -43,48 | 0,98 | +714,80 | +1.534,98 | 0,3182 |
| Viva, next_open, buffer de stop 6 ticks | 71 | 1.541,10 | 1,18 | 1.982,72 | n/d | n/d | 2.199,10 | -658,00 | 0,72 | +59,48 | +879,66 | n/d |
| Viva, next_open, tolerancia de retesteo 16 ticks | 74 | 1.768,98 | 1,20 | 1.978,66 | n/d | n/d | 2.617,70 | -848,72 | 0,65 | +287,36 | +1.107,54 | n/d |
| Viva, next_open, max_sl_ticks 250 | 60 | 1.533,74 | 1,20 | 1.817,02 | n/d | n/d | 2.036,78 | -503,04 | 0,73 | +52,12 | +872,30 | n/d |
| Viva, next_open, validez 150 min | 58 | -1.033,74 | 0,87 | 2.748,02 | n/d | n/d | 966,40 | -2.000,14 | 0,14 | -2.515,36 | -1.695,18 | n/d |
| Retroceso 30 % + TP 3.0R | 68 | 3.926,62 | 1,53 | 2.374,48 | n/d | n/d | 3.313,08 | 613,54 | 1,44 | +2.445,00 | +3.265,18 | 0,2534 |

**Sensibilidad de la entrada.** `retr25` gana **5.216,90** pero OOS **−217,04**; `retr35` gana **5.285,00** (p = 0,0114) pero OOS **−258,40**; `retr30` gana **4.291,10**, OOS **+610,04**, p = **0,1396**. El óptimo es estrecho y solo `retr30` tiene OOS positivo. El **83,6 %** de su neto está en W4; sin W4 el neto cae a **705,32**. Es un candidato, no una mejora demostrada.

**Walk-forward.** El walk-forward de presets existente no supera a baseline: selección **−7,00** vs baseline **+296,62** en los cinco tests (W2–W6), con 2/5 tests positivos. No se usó para elegir `retr30`; se cita como evidencia de que la selección in-sample no se traduce automáticamente en OOS. No hay walk-forward específico de `retr30`; sería el siguiente experimento, no una validación existente.

## 6. (5) Gestión de salida y asimetría de los 9 TP

| Variante | Ops | Neto | PF | DD | OOS neto | Δ neto vs viva | p vs viva | Lectura |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Viva, next_open, TP 2.5R | 72 | 2.491,90 | 1,28 | 1.787,56 | -215,50 | +1.010,28 | 0,2366 | descartada |
| Viva, next_open, TP 3.0R | 72 | 3.518,16 | 1,38 | 1.756,52 | 1,00 | +2.036,54 | 0,0998 | descartada |
| Viva, next_open, time-stop 30 min | 72 | 566,12 | 1,11 | 1.440,16 | 356,76 | -915,50 | n/d | descartada |
| Viva, next_open, time-stop 60 min | 72 | 415,62 | 1,06 | 1.778,16 | -539,00 | -1.066,00 | n/d | descartada |
| Viva, next_open, time-stop 120 min | 72 | 1.208,62 | 1,16 | 1.754,44 | -668,00 | -273,00 | n/d | descartada |
| Retroceso 30 % + TP 3.0R | 68 | 3.926,62 | 1,53 | 2.374,48 | 613,54 | +2.445,00 | 0,2534 | descartada |
| Viva, next_open, buffer de stop 2 ticks | 72 | 2.196,42 | 1,26 | 2.002,94 | -43,48 | +714,80 | 0,3182 | descartada |
| Viva, next_open, buffer de stop 6 ticks | 71 | 1.541,10 | 1,18 | 1.982,72 | -658,00 | +59,48 | n/d | descartada |

Los 9 trades no ejecutables eran **9/9 TP** y aportaban **4.028,88** con `signal_price`; con `next_open` siguen siendo 9/9 ganadores y aportan **2.287,86**. No son un argumento para saltarlos ni para subir el TP: son el mejor grupo honesto. Subir TP a 3R deja **3.518,16** y OOS **+1,00** (PF 1,00); bajarlo a 2,5R deja **2.491,90** y OOS **−215,50**. Los time-stops 30/60/120 dan **566,12 / 415,62 / 1.208,62** y OOS **+356,76 / −539,00 / −668,00**. Ninguna salida alternativa mejora a la viva honesta de forma estable.

## 7. Ranking por neto (solo fills honestos)

Se excluyen las referencias. `Δ` se mide contra la viva `next_open` y contra la original `5/200/150/12`; las filas con `signal_price` no entran. El estado aplica el gate: neto > viva, DD < 2.000, OOS > 0 y p < 0,05.

| # | Propuesta | Fill | Ops | Neto | PF | DD | Δ neto viva | Δ PF viva | Δ DD viva | Δ neto orig | Δ PF orig | Δ DD orig | OOS | p vs viva | Estado |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Viva, next_open, retroceso 35 % del OR | next_open | 73 | 5.285,00 | 1,76 | 1.385,82 | +3.803,38 | +0,59 | -668,64 | +4.623,56 | +0,63 | -582,00 | -258,40 | 0,0114 | descartada |
| 2 | Viva, next_open, retroceso 25 % del OR | next_open | 69 | 5.216,90 | 1,88 | 1.731,24 | +3.735,28 | +0,71 | -323,22 | +4.555,46 | +0,75 | -236,58 | -217,04 | 0,1182 | descartada |
| 3 | Viva, next_open, retroceso 30 % del OR | next_open | 68 | 4.291,10 | 1,67 | 1.683,42 | +2.809,48 | +0,50 | -371,04 | +3.629,66 | +0,54 | -284,40 | 610,04 | 0,1396 | candidata no adoptada |
| 4 | Retroceso 30 % + TP 3.0R | next_open | 68 | 3.926,62 | 1,53 | 2.374,48 | +2.445,00 | +0,36 | +320,02 | +3.265,18 | +0,40 | +406,66 | 613,54 | 0,2534 | descartada |
| 5 | Viva, next_open, TP 3.0R | next_open | 72 | 3.518,16 | 1,38 | 1.756,52 | +2.036,54 | +0,21 | -297,94 | +2.856,72 | +0,25 | -211,30 | 1,00 | 0,0998 | descartada |
| 6 | Retroceso 30 % + riesgo 0.80 % | next_open | 68 | 2.914,46 | 1,59 | 1.090,00 | +1.432,84 | +0,42 | -964,46 | +2.253,02 | +0,46 | -877,82 | -91,04 | 0,3366 | descartada |
| 7 | Viva, next_open, TP 2.5R | next_open | 72 | 2.491,90 | 1,28 | 1.787,56 | +1.010,28 | +0,11 | -266,90 | +1.830,46 | +0,15 | -180,26 | -215,50 | 0,2366 | descartada |
| 8 | Viva, next_open, OR máximo 0.60 % (post-hoc) | next_open | 52 | 2.421,74 | 1,44 | 1.816,06 | +940,12 | +0,27 | -238,40 | +1.760,30 | +0,31 | -151,76 | -1.403,02 | 0,4288 | descartada |
| 9 | Viva, next_open, buffer de stop 2 ticks | next_open | 72 | 2.196,42 | 1,26 | 2.002,94 | +714,80 | +0,09 | -51,52 | +1.534,98 | +0,13 | +35,12 | -43,48 | 0,3182 | descartada |
| 10 | Viva, next_open, min_stop_or_ratio 0.25 | next_open | 43 | 1.853,58 | 1,42 | 1.698,28 | +371,96 | +0,25 | -356,18 | +1.192,14 | +0,29 | -269,54 | -681,66 | n/d | descartada |
| 11 | Viva, next_open, tolerancia de retesteo 16 ticks | next_open | 74 | 1.768,98 | 1,20 | 1.978,66 | +287,36 | +0,03 | -75,80 | +1.107,54 | +0,07 | +10,84 | -848,72 | n/d | descartada |
| 12 | Viva, next_open, buffer de stop 6 ticks | next_open | 71 | 1.541,10 | 1,18 | 1.982,72 | +59,48 | +0,01 | -71,74 | +879,66 | +0,05 | +14,90 | -658,00 | n/d | descartada |
| 13 | Viva, next_open, max_sl_ticks 250 | next_open | 60 | 1.533,74 | 1,20 | 1.817,02 | +52,12 | +0,03 | -237,44 | +872,30 | +0,07 | -150,80 | -503,04 | n/d | descartada |
| 14 | Viva, next_open, max_contracts 7 | next_open | 72 | 1.462,34 | 1,17 | 2.049,48 | -19,28 | 0,00 | -4,98 | +800,90 | +0,04 | +81,66 | -668,00 | n/d | descartada |
| 15 | Viva, next_open, max_contracts 6 | next_open | 72 | 1.443,06 | 1,17 | 2.044,50 | -38,56 | 0,00 | -9,96 | +781,62 | +0,04 | +76,68 | -668,00 | n/d | descartada |
| 16 | Viva, next_open, OR máximo 1.0 % | next_open | 70 | 1.289,56 | 1,15 | 2.362,74 | -192,06 | -0,02 | +308,28 | +628,12 | +0,02 | +394,92 | -551,78 | n/d | descartada |
| 17 | Riesgo 0.60 %, TP 2.5R | next_open | 72 | 1.248,46 | 1,24 | 969,90 | -233,16 | +0,07 | -1.084,56 | +587,02 | +0,11 | -997,92 | -191,20 | n/d | descartada |
| 18 | Viva, next_open, time-stop 120 min | next_open | 72 | 1.208,62 | 1,16 | 1.754,44 | -273,00 | -0,01 | -300,02 | +547,18 | +0,03 | -213,38 | -668,00 | n/d | descartada |
| 19 | Viva, next_open, riesgo 0.80 % | next_open | 72 | 1.178,18 | 1,17 | 1.565,68 | -303,44 | 0,00 | -488,78 | +516,74 | +0,04 | -402,14 | -745,10 | n/d | descartada |
| 20 | Viva 8/300, límite causal TTL 60 min | limit | 63 | 1.143,50 | 1,16 | 1.811,44 | -338,12 | -0,01 | -243,02 | +482,06 | +0,03 | -156,38 | -880,34 | n/d | descartada |
| 21 | Viva, next_open, exclusión 12:00–14:00 | next_open | 40 | 942,72 | 1,19 | 1.863,04 | -538,90 | +0,02 | -191,42 | +281,28 | +0,06 | -104,78 | -413,56 | n/d | descartada |
| 22 | Viva 8/300, límite causal TTL 30 min | limit | 53 | 898,02 | 1,14 | 1.398,50 | -583,60 | -0,03 | -655,96 | +236,58 | +0,01 | -569,32 | -764,12 | n/d | descartada |
| 23 | Viva, next_open, riesgo 0.70 % | next_open | 72 | 838,42 | 1,14 | 1.282,28 | -643,20 | -0,03 | -772,18 | +176,98 | +0,01 | -685,54 | -490,16 | n/d | descartada |
| 24 | Viva, next_open, riesgo 0.60 % | next_open | 72 | 809,46 | 1,16 | 1.067,40 | -672,16 | -0,01 | -987,06 | +148,02 | +0,03 | -900,42 | -471,70 | 0,5418 | descartada |
| 25 | Viva, next_open, time-stop 30 min | next_open | 72 | 566,12 | 1,11 | 1.440,16 | -915,50 | -0,06 | -614,30 | -95,32 | -0,02 | -527,66 | 356,76 | n/d | descartada |
| 26 | Límite TTL 30, riesgo 0.70 % | limit | 53 | 549,26 | 1,13 | 928,64 | -932,36 | -0,04 | -1.125,82 | -112,18 | 0,00 | -1.039,18 | -548,74 | n/d | descartada |
| 27 | Límite TTL 30, riesgo 0.60 %, min_stop_or_ratio 0.25 | limit | 33 | 499,64 | 1,23 | 629,94 | -981,98 | +0,06 | -1.424,52 | -161,80 | +0,10 | -1.337,88 | -368,18 | n/d | descartada |
| 28 | Viva, next_open, time-stop 60 min | next_open | 72 | 415,62 | 1,06 | 1.778,16 | -1.066,00 | -0,11 | -276,30 | -245,82 | -0,07 | -189,66 | -539,00 | n/d | descartada |
| 29 | Viva 8/300, límite causal TTL 15 min | limit | 47 | 350,08 | 1,06 | 1.908,40 | -1.131,54 | -0,11 | -146,06 | -311,36 | -0,07 | -59,42 | -374,18 | n/d | descartada |
| 30 | Límite TTL 30, riesgo 0.60 % | limit | 53 | 304,38 | 1,08 | 912,12 | -1.177,24 | -0,09 | -1.142,34 | -357,06 | -0,05 | -1.055,70 | -469,76 | 0,4346 | descartada |
| 31 | Viva, next_open, SMT off | next_open | 79 | 258,66 | 1,02 | 3.092,26 | -1.222,96 | -0,15 | +1.037,80 | -402,78 | -0,11 | +1.124,44 | -851,66 | n/d | descartada |
| 32 | Límite TTL 30, riesgo 0.60 %, time-stop 60 min | limit | 53 | 95,38 | 1,03 | 805,62 | -1.386,24 | -0,14 | -1.248,84 | -566,06 | -0,10 | -1.162,20 | -340,76 | 0,3976 | descartada |
| 33 | Viva, next_open, validez 150 min | next_open | 58 | -1.033,74 | 0,87 | 2.748,02 | -2.515,36 | -0,30 | +693,56 | -1.695,18 | -0,26 | +780,20 | -2.000,14 | n/d | descartada |

### Descartes explícitos

- **`retr35` y `retr25`:** más neto total, pero OOS **−258,40** y **−217,04**. No son mejoras OOS; el p de `retr35` (0,0114) mide el total, no la estabilidad.
- **`retr30`:** única con OOS positivo y DD < 2.000, pero p = 0,1396, IC95 % incluye cero y 12 ops OOS. **No adoptada**; solo hipótesis de forward.
- **`tp30`, `tp25`, time-stops, buffers, `sl250`, `retest16`, `valid150`:** OOS ≤ 0 o neto inferior; `valid150` además pierde dinero. Descartadas.
- **Filtros:** todos pierden OOS. El grupo “fantasma” es el mejor con `next_open`; filtrarlo es contraproducente.
- **Sizing puro:** reduce DD pero también neto/OOS; no es una mejora de rentabilidad. `retr30_risk080` solo sirve como overlay de riesgo, no como alpha.
- **Límite causal:** 350,08 / 898,02 / 1.143,50 con 25/19/9 no-fills; peor que `next_open`. La contabilidad honesta no lo salva.

## 8. Recomendación única y qué queda sin probar

**Cambiar primero la medición, no la estrategia.** Pasar de `signal_price` a `next_open` en la evaluación/paper replay; si se usa límite, contabilizar no-fills. La viva debe seguir en `8/300/210/24` y en paper. El delta de esa corrección es **−3.069,04 de neto, −0,41 de PF y +723,64 de DD**; no es una pérdida nueva, es P&L que nunca fue ejecutable.

**No adoptar `retr30` todavía.** Su delta medido a 1× es **+2.809,48 de neto, +0,50 de PF y −371,04 de DD**; a 2× conserva **3.951,70 / 1,60 / 1.750,84**. La evidencia a favor es OOS **+610,04** y DD < 2.000; la evidencia en contra es p = **0,1396**, IC95 % **[−962,15; +6.526,19]**, 12 ops OOS y 83,6 % del neto en W4. No supera el ruido; se descarta como propuesta adoptable y queda como hipótesis para un forward.

**Sin probar:** forward real, cola/parciales del bróker, tasa de fill fuera de muestra, H1, walk-forward específico de `retr30`, sensibilidad 0,28/0,32 y una muestra OOS mayor. Nada de eso se infiere de W1–W6.

## 9. Integridad y artefactos

| Comprobación | Valor |
|---|---|
| `GET /api/health` | 200 |
| Listener 8765 / PID | 16016 |
| sha256 config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| sha256 DB | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| HEAD | `58beff959b057dc30fb0784bc75861f8f372bdb5` |
| Rutas sucias fuera de `reports/` | 51 |
| Rutas sucias totales | 212 |

No se abrió SQLite ni H1; solo se leyó el archivo de DB para su hash. No se reinició ni reconfiguró el 8765. No hay commit ni push.

**Reproducción:**

```bash
python reports/autoloop/run_propuestas_rentabilidad_20261126.py
python reports/autoloop/run_propuestas_rentabilidad_20261126.py --check
```

**Fuentes:** `improvement_proposals_20261126_1x.json` (`07dde1bef197…`), `improvement_proposals_20261126_2x.json` (`b3763689b306…`), `sizing_2x_20261126.json` (`2949d7de1f43…`), `width06_1x_20261126.json` (`ae3038d9d018…`), `fill_audit_8765_20261126.json` (`b6aac4adc9cc…`), `improvement_proposals_20261126.json` (`2e2d5424c341…`).

**Límites.** Los p-valores son individuales, sin corrección por familia; la búsqueda de parámetros es acotada pero múltiple. El OOS W5–W6 tiene 12 operaciones para `retr30`; el MDE80 del delta es 5.296,42, muy por encima del efecto. No se presenta ninguna propuesta como rentable si solo mejora bajo `signal_price`.

