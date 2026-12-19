> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Configuración manual del 8765 vs original — cierre de rentabilidad

**Fecha de cierre:** 2026-11-25

**Alcance:** W1–W6, 362 sesiones, 2025-01-10 → 2026-06-30, `data/bars.csv` `1cc455e9…af8a`. Holdout no utilizado.

**DB runtime:** `profiles/live_8765/yedbot.db`, abierta con `mode=ro`.

**Config valorada:** `10/300/210/24`, `min_stop_or_ratio=0.00`, `paper`, `live_enabled=false`.

**8765 en el momento de la medición:** **no atiende** (sin listener ni proceso del bot; comprobado 2026-11-25T04:29:50Z, ver 9.1). La valoración se refiere a la config que ese puerto cargaría —`data/config.json` o `profiles/live_8765/config.json`, byte a byte idénticos—, **in-sample W1–W6** (9.1.1).

---

## 1. Veredicto

**En la muestra, la configuración manual es mejor en rentabilidad puntual, peor en drawdown y no estadísticamente distinguible de la original.**

| Pregunta | Respuesta |
|---|---|
| ¿Más neto? | Sí en la muestra: **+2.022,94 vs +661,44 USD** (+1.361,50; +205,8 %). |
| ¿Más PF? | Sí: **1,22 vs 1,13**. |
| ¿Más win rate / R? | Sí: **36,11 % vs 31,58 %**; R total **13,19 vs 4,98**. |
| ¿Mejor riesgo? | **No:** DD **2.891,66 vs 1.967,82 USD**, +923,84 USD. |
| ¿Distinguible del ruido? | **No:** bootstrap por ventanas, IC 95 % **[−3.056,32; +6.965,66]**, p **0,6544**, incluye cero. |
| ¿Probado forward? | **No.** Es in-sample; no hay forward ejecutado y el holdout está sellado. |

**Lectura correcta:** la manual tiene mejor expectativa histórica, pero no se puede afirmar que sea más rentable hacia adelante. El +1.361,50 USD no es una autorización para cambiar el 8765.

---

## 2. Configuración exacta y dataset

### 2.1 Diferencias económicas

| Parámetro | Original establecida | Manual 8765 |
|---|---:|---:|
| `risk.max_contracts` | 5 | **10** |
| `risk.max_sl_ticks` | 200 | **300** |
| `strategy.setup_validity_minutes` | 150 | **210** |
| `strategy.retest_tolerance_ticks` | 12 | **24** |
| `risk.min_stop_or_ratio` | 0,00 | 0,00 |
| `risk.initial_capital` | 25.000 | 25.000 |
| `risk.risk_per_trade_pct` | 1,0 % | 1,0 % |
| `risk.max_trades_per_day` | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 |
| `risk.entry_exclusion_start/end` | vacío | vacío |
| `live.live_enabled` | false | false |
| `live.broker` | none | none |

`feed.replay_speed` (8× vs 4,5×) es operativo y no forma parte del hash canónico de trading; no se usa para atribuir rentabilidad.

### 2.2 Dataset y ventana idénticos

- Ventanas **W1–W6**, **362 sesiones**, 2025-01-10 → 2026-06-30.
- `data/bars.csv` SHA-256: `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`.
- `scope.holdout_used=false`; no se leyó ni ejecutó el holdout.
- La comparación controlada usa los mismos 72 eventos de señal para manual y runtime; la original tiene 38 señales, porque su validez 150/retest 12 no dispara las 34 adicionales.

---

## 3. Tabla comparable: manual vs original

La columna **manual controlada** es la comparación justa: misma config `10/300/210/24`, ejecutada en W1–W6 con reinicio de capital por ventana, como el control. La columna **runtime 8765** es la curva real de paper, continua; se muestra para trazabilidad, no para declarar el edge.

| Métrica | Original `5/200/150/12` | Manual controlada `10/300/210/24` | Runtime 8765 continuo |
|---|---:|---:|---:|
| Neto | **661,44** | **2.022,94** | **2.269,38** |
| PF exacto (mostrado) | 1,132813 (**1,13**) | 1,220012 (**1,22**) | 1,227335 (**1,23**) |
| DD máximo | **1.967,82** | **2.891,66** | **3.099,36** |
| Win rate | **31,58 %** (12/38) | **36,11 %** (26/72) | **36,11 %** (26/72) |
| R total | **4,98** | **13,19** | **13,19** |
| Operaciones | **38** | **72** | **72** |
| `max_contracts` | 5 | 10 | 10 |
| Contratos totales | **144** | **269** | **288** |
| Neto por operación | **17,41** | **28,10** | **31,52** |
| Neto por contrato | **4,59** | **7,52** | **7,88** |
| Expectancy R | 0,130 | 0,180 | 0,183 |
| RDD (neto / DD) | 0,3361 | 0,6996 | 0,7322 |

Notas:

- PF se calcula con PnL neto de fees: `ganancias brutas / |pérdidas brutas|`.
- DD es **close-to-close**, sobre la secuencia de 72 PnL; no hay equity intradía del control. La DB del runtime solo guarda equity al cierre de operación.
- El runtime tiene **269 + 19 = 288 contratos**: exactamente los 19 contratos adicionales del sizing continuo.
- El runtime no es una muestra independiente: es la misma secuencia de 72 señales con capital compuesto.

---

## 4. El +246,44 runtime vs control: ya reconciliado

No se rehace el puente; se conserva como antecedente y se usa para el PF/DD.

| Bloque | Ops | Δ bruto | Δ fees | Δ neto |
|---|---:|---:|---:|---:|
| `qty+1` | 19 | +271,50 | +23,56 | **+247,94** |
| Diferencia de 1 tick | 4 | −1,50 | 0,00 | **−1,50** |
| Idénticas | 49 | 0,00 | 0,00 | **0,00** |
| **Total** | **72** | **+270,00** | **+23,56** | **+246,44** |

- 72/72 señales emparejadas por `signal_id`; mismas entradas, dirección y `exit_reason`.
- **100 % del +246,44 es sizing compuesto**, no señal: +247,94 de los 19 contratos extra y −1,50 de cuatro fills de un tick.
- Al normalizar a los mismos contratos, el +246,44 **desaparece**: queda el neto del control, 2.022,94, más el ruido de ejecución de −1,50.

Evidencia completa: `reports/backtest/runtime_vs_control_trade_reconciliation.csv` (72 filas) y `RUNTIME_VS_CONTROL_RECONCILIATION.md`.

---

## 5. Cierre del DD: +207,70 sin residuo

Las dos curvas alcanzan el máximo y el mínimo en **los mismos trades, índices 55 y 68** de la secuencia ordenada por entrada:

| Punto | Manual controlada | Runtime 8765 | Δ runtime − control |
|---|---:|---:|---:|
| Pico (trade 55, salida 2025-12-26) | 29.526,90 | 29.982,78 | **+455,88** |
| Valle (trade 68, salida 2026-05-19) | 26.635,24 | 26.883,42 | **+248,18** |
| **DD = pico − valle** | **2.891,66** | **3.099,36** | **+207,70** |

Comprobación exacta:

```text
DD runtime  = 29.982,78 − 26.883,42 = 3.099,36
DD control  = 29.526,90 − 26.635,24 = 2.891,66
Δ DD        = (29.982,78 − 29.526,90) − (26.883,42 − 26.635,24)
            = 455,88 − 248,18
            = +207,70
Residuo     = 0,00
```

Descomposición del desplazamiento acumulado en esos dos puntos:

| Bloque | Hasta el pico (55) | Hasta el valle (68) |
|---|---:|---:|
| 19 `qty+1` | +457,38 | +249,68 |
| 4 diferencias de tick | −1,50 | −1,50 |
| **Total** | **+455,88** | **+248,18** |

El DD se amplía porque el sizing extra acumula **+455,88** en el pico, pero solo conserva **+248,18** en el valle: entre pico y valle el runtime devuelve **207,70 USD más** que el control. Es el mismo puente de capital, no un DD distinto ni una operación faltante.

### 5.1 DD manual vs original: +923,84, también con residuo cero

La secuencia de atribución del artefacto `live_vs_original_mission.json` es exacta:

| Palanca | Δ DD |
|---|---:|
| Original → P1 `5/200/210/24` (frecuencia) | **−20,00** |
| P1 → P2 `10/200/210/24` (contratos 5→10) | **+356,64** |
| P2 → manual `10/300/210/24` (stop 200→300) | **+587,20** |
| **Total** | **+923,84** |
| **Residuo** | **0,00** |

El DD peor de la manual **no viene de la frecuencia**: P1 tiene 1.947,82, ligeramente por debajo de la original. Viene de **+10 contratos** (+356,64) y, sobre todo, del **stop 300** (+587,20). Es el hallazgo de riesgo más importante del cierre.

---

## 6. Cierre del PF: 1,23 vs 1,22 sin residuo

### 6.1 Runtime vs control

| Componente | Ganancias brutas | Pérdidas brutas | PF exacto | PF mostrado |
|---|---:|---:|---:|---:|
| Manual controlada | 11.217,62 | 9.194,68 | 1,220012 | **1,22** |
| Runtime 8765 | 12.251,92 | 9.982,54 | 1,227335 | **1,23** |
| Δ | **+1.034,30** | **+787,86** | **+0,007323** | **+0,01** |

Descomposición del cambio de ganancias/pérdidas:

| Bloque | Δ ganancias | Δ pérdidas | Δ neto |
|---|---:|---:|---:|
| 19 `qty+1` | +1.034,30 | +786,36 | +247,94 |
| 4 diferencias de tick | 0,00 | +1,50 | −1,50 |
| **Total** | **+1.034,30** | **+787,86** | **+246,44** |

Comprobación:

```text
PF control = 11.217,62 / 9.194,68 = 1,220012
PF runtime = 12.251,92 / 9.982,54 = 1,227335
Δ PF       = 0,007323
Mostrado   = 0,01  (redondeo a 2 decimales)
Residuo económico = 0,00
```

El +0,01 mostrado **no es un dato independiente**: es el redondeo de +0,007323. No hay PF perdido ni ganancia no explicada.

### 6.2 Manual vs original

| Métrica | Original | Manual | Δ |
|---|---:|---:|---:|
| Ganancias brutas | 5.641,66 | 11.217,62 | +5.575,96 |
| Pérdidas brutas | 4.980,22 | 9.194,68 | +4.214,46 |
| PF exacto | 1,132813 | 1,220012 | **+0,087199** |
| PF mostrado | 1,13 | 1,22 | **+0,09** |

El PF mejora porque las ganancias brutas crecen más que las pérdidas; pero el DD también crece. PF más alto no equivale a mejor riesgo.

---

## 7. ¿Mejor, peor o indistinguible?

### 7.1 Efecto bruto y ruido

- **Neto:** +1.361,50 USD, de 661,44 a 2.022,94 (+205,8 %).
- **PF:** +0,09.
- **Win rate:** +4,53 puntos.
- **R total:** +8,21.
- **DD:** +923,84 USD; el DD porcentual pasa de 7,141 % a 9,793 %.
- **Bootstrap por 6 ventanas, 10.000 remuestreos:** Δ medio **+1.390,94**; IC 95 % **[−3.056,32; +6.965,66]**; **p=0,6544**; incluye cero.

**Conclusión estadística:** con 6 bloques y 72/38 operaciones, la diferencia no se distingue del ruido. El punto estimado favorece a la manual, pero el intervalo es compatible con pérdidas grandes. No es evidencia forward.

### 7.2 ¿De dónde viene la ventaja manual?

Atribución secuencial exacta del artefacto, con **residuo 0,00**:

| Palanca | Δ neto | Δ DD |
|---|---:|---:|
| Frecuencia / cobertura `210/24` (original → P1 `5/200`) | **+1.330,82** | −20,00 |
| Contratos 5→10 (P1 → P2 `10/200`) | **+479,52** | +356,64 |
| Stop 200→300 (P2 → manual `10/300`) | **−448,84** | +587,20 |
| **Total** | **+1.361,50** | **+923,84** |
| **Residuo** | **0,00** | **0,00** |

La mayor parte del neto viene de **tomar 34 señales más**, no de 10 contratos. El sizing 5→10 aporta +479,52, pero el stop 300 se come −448,84: el stop más ancho y el sizing extra se anulan casi por completo en neto, mientras ambos empeoran el DD.

### 7.3 La prueba de las señales comunes

En las **37 señales que ambas toman**:

| Brazo | Neto en 37 comunes | Cobertura |
|---|---:|---:|
| Manual | **752,02** | 51,39 % de sus 72 |
| Original | **910,14** | 97,37 % de sus 38 |
| **Diferencia** | **−158,12** | — |

La manual **pierde 158,12 USD en los trades que ambas ejecutan**. El agregado se explica por:

- 35 señales solo manual: **+1.270,92**.
- 1 señal solo original: **−248,70**.
- Comunes: **−158,12**.
- Total: **+1.361,50**.

Por tanto, **no hay evidencia de mejor ejecución ni mejor selección por señal**. La ventaja agregada es **cobertura/frecuencia**, no calidad de las señales compartidas.

### 7.4 Normalización del sizing

Hay dos preguntas distintas y no conviene mezclarlas:

1. **Runtime vs control (+246,44):** al igualar contratos, **desaparece por completo**. Las 72 señales son idénticas; el +246,44 es 100 % sizing compuesto (+247,94) menos −1,50 de tick. **No hay señal en ese delta.**
2. **Manual vs original (+1.361,50):** al bajar a **5 contratos**, el mejor artefacto exacto es **P1 `5/200/210/24`**:
   - P1: **1.992,26 USD**, PF **1,37**, DD **1.947,82**, 46 ops.
   - P1 a coste **2x** (corrida exacta nueva): **1.607,02 USD**, PF **1,28**, DD **2.044,14**, RDD 0,7862. Δ vs manual **+170,14** (a 1x era −30,68). Domina a la manual y a `5/300` en neto, DD y RDD, pero su DD a 2x **incumple PM5 por 44,14**.
   - Frente a manual: **−30,68 USD** de neto, **−943,84 USD** de DD.
   - Frente a original: **+1.330,82 USD** de neto, **−20,00 USD** de DD.
   - **No se invierte**: a 5 contratos, la frecuencia manual sigue batiendo a la original en neto y DD.
   - P1 cambia también el stop 300→200, así que no bastaba como normalización de sizing.

**Normalización pura (corrida exacta nueva `5/300/210/24`):** 72 operaciones idénticas en entrada, salida y precio, solo cambia el tamaño (21 capadas a 5). Neto **1.543,42**, DD **2.535,02**, RDD **0,6088** a 1x; **1.131,32 / 2.642,54** a 2x. Frente a la manual: **−479,52 de neto, −356,64 de DD y RDD 0,6996 → 0,6088**: el efecto de tamaño puro **empeora la eficiencia**. El efecto que mejora P1 es el stop: 5/300 → 5/200 suma **+448,84 de neto y −587,20 de DD** (RDD 1,0228). Aditivos en neto: 2.022,94 − 479,52 = 1.543,42; +448,84 = 1.992,26 = P1. Artefacto: `reports/autoloop/validacion_contracts_5_20261125.json`.

**Conclusión de normalización:** el +246,44 del runtime **es puro sizing y desaparece**; el +1.361,50 de la manual **no desaparece a 5 contratos**, pero su componente de sizing es solo +479,52 y queda compensado por el stop −448,84. La ventaja real de la manual es **más cobertura**, no 10 contratos ni mejor señal.

---

## 8. Mejoras priorizadas por rentabilidad esperada

Ranking por Δ neto histórico frente a la manual en W1–W6 (`2025-01-10` → `2026-06-30`, 362 sesiones, mismo CSV `adjusted`). No son promociones: son hipótesis in-sample. Las cinco filas tienen cifra a coste x2 (1,24/lado, 2 ticks); además, la base y las tres propuestas tienen bootstrap del delta en los dos regímenes (informe, §9.2.1). **Ninguna supera la puerta de significación a 1x ni a 2x.**

| # | Cambio exacto | Δ neto | Neto / PF / DD | Ops | Ventanas (Δ neto vs manual) | Coste / riesgo | Invalidaría |
|---:|---|---:|---|---:|---|---|---|
| 1 | `risk.min_stop_or_ratio: 0,00 → 0,25` (10/300/210/24) | **+1.786,66** | 3.809,60 / 1,92 / 1.660,04 | 43 | W5 +1.497,14 (6→0); W3 +524,28; W6 +419,62; W1 −566,42; W2 −87,96; W4 0 | Una línea; rechaza todos los `qty>5` (confusor de sizing); W5 = 0 ops. A coste x2: **+2.193,32** (3.630,20 / 1,86 / 1.706,58) | Forward H1 con PF ≤ manual o Δ neto ≤ 0; que el efecto desaparezca a qty fija; que W5 no sea el bloque dominante |
| 2 | `entry_exclusion 12:00–14:00` | **+1.478,00** | 3.500,94 / 1,65 / 1.835,30 | 46 | W6 +934,32; W5 +537,84; W3 +349,02; W4 +224,20; W2 −61,20; W1 −506,18 | Una ventana; 26 señales menos; in-sample; a coste x2 **+1.749,50** (p 0,1966, sin significación) | Forward con Δ ≤ 0; que la ventana vecina no reproduzca el signo |
| 3 | `entry_exclusion 11:30–12:30` | **+1.317,96** | 3.340,90 / 1,67 / 1.259,18 | 48 | W5 +959,30; W6 +671,44; W2 +439,64; W3 −113,06; W1 −289,56; W4 −349,80 | Igual que 2; mejor DD de la terna; 24 señales menos; a coste x2 **+1.554,90** (p 0,3272) | Igual que 2; que el Δ dependa de un solo bloque; forward con Δ ≤ 0 |
| 4 | `entry_exclusion 11:30–13:30` (candidato autoloop) | **+1.180,88** | 3.203,82 / 1,90 / 1.376,54 | 36 | W5 +1.497,14 (6→0); W6 +934,32; W2 +532,12; W3 −288,32; W4 −448,56; W1 −1.045,82 | Reprecio exacto disponible; W5 = 0; 36 ops; a coste x2 **+1.538,26** (2.975,14 / 1,81 / 1.421,08) | Forward con PF ≤ manual; no superar el test de selección (25 variantes) |
| 5 | `risk.max_sl_ticks: 300 → 200` (M-SL200) | **+448,84** (x2: **+534,18**) | 2.471,78 / 1,39 / 2.304,46 (x2: 1.971,06 / 1,30 / 2.425,42) | 46 | W3 +627,90; W6 +587,20; W2 +224,46; W1 −489,84; W4 −500,88; W5 0 (coste base; x2 en 8.4) | Una línea; el DD **incumple PM5** (<2.000) en ambos regímenes; lock M/C/T ya pre-registrado; coste x2 en 8.4 | Forward M/C/T con DD > 2.000 o Δ neto ≤ 0; que el recorte de 26 stops >200 sea sesgo de stop |
| — | `max_contracts 10→5` + `SL 200` (P1) | −30,68 (1x) / **+170,14 (2x)** | 1.992,26 / 1,37 / 1.947,82 (2x: **1.607,02 / 1,28 / 2.044,14**) | 46 | — | 1x: asignación de riesgo (DD −943,84). 2x: gana neto (+170,14) y DD (−979,68), pero DD 2x incumple PM5 | Solo si el objetivo es riesgo; con gate de DD estresado |

### 8.1 Recomendación nº1 y qué no promover

**Con el bootstrap del delta a 1x y 2x, ninguna propuesta es significativa; el orden de prioridad para forward pasa a ser 12:00–14:00, `min_stop_or_ratio=0,25` y 11:30–12:30 (informe, §9.4).** Dicho eso, la mayor mejora nominal sigue siendo el filtro 0,25: **pre-registrar y validar en forward `min_stop_or_ratio=0,25`, sin aplicarlo al 8765.** Es la mayor mejora nominal (+1.786,66 a coste base; +2.193,32 a coste x2), con reprecio exacto de costes y DD −1.231,62. Antes de gastar H1 debe pasar el test de selección (25 variantes) y el bootstrap por sesión; si no lo pasa, se mantiene la manual y no se abre el holdout.

**No promover todavía (ninguna tiene forward):**

- **Filtro 0,25:** hipótesis nº1, no cambio autorizado. Confusor de sizing (0 ops con qty>5) y W5 = 0 ops.
- **Exclusiones horarias (12:00–14:00, 11:30–12:30, 11:30–13:30):** in-sample, ventanas solapadas y elegidas a posteriori; las tres tienen reprecio de costes y bootstrap del delta a 1x y 2x, y ninguna alcanza significación. Sin lock forward.
- **M-SL200:** su DD incumple PM5 (<2.000) a coste base (2.304,46) y a coste x2 (2.425,42), aunque mejora el neto (+448,84 exacto; +534,18 x2). Debe resolverse en el lock M/C/T, no por el histórico.
- **P1 (5 contratos):** a 1x no sube neto (−30,68); a 2x sí (+170,14) y con −979,68 de DD, pero su DD 2.044,14 incumple PM5. Es una decisión de presupuesto de riesgo, no una mejora de neto demostrable (p 0,8816 a 2x).

### 8.2 ¿Mantener el sizing compuesto es una mejora?

**No. Es una decisión de capital, no una mejora de estrategia.**

| Política | Δ neto vs control | Δ DD | Δ PF | Lectura |
|---|---:|---:|---:|---|
| Capital compuesto (runtime) | **+246,44** | **+207,70** | +0,0073 | Añade 19 contratos; no añade señal |
| Reset de 25.000 por ventana (control) | 0,00 | 0,00 | 0,00 | Base comparable |

- El compuesto **no cambia las 72 señales**: cambia el tamaño de 19 operaciones.
- Al normalizar contratos, el +246,44 **desaparece**; por tanto no es alpha.
- El reset por ventana **no es una mejora de rentabilidad**: reduce neto y DD a la vez. Es una decisión de **presupuesto de riesgo y comparabilidad**.
- Recomendación: si se reporta edge de estrategia, usar **contratos iguales o capital reiniciado**; si se opera con compuesto, dimensionar el límite de DD sobre la curva compuesta y no contar el +246,44 como mérito de la señal.
- **No se cambia nada en el 8765** en este cierre.

### 8.3 Reprecio exacto con coste x2: manual + `min_stop_or_ratio=0,25`

Misma ejecución en ambos brazos: comisión **1,24/lado** y **2 ticks** de slippage. W1–W6, 362 sesiones, mismo `data/bars.csv` `1cc455e9…af8a` y misma config `9bf4f9c7…e29479f`. Script: `reports/backtest/_manual_stopor025_costx2_w1_w6.py`; artefacto: `_manual_stopor025_costx2_w1_w6.json`.

| Brazo (coste x2) | Ops | Neto | PF | DD | DD % | Expectancy | Win rate | R total | RDD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Manual `10/300/210/24` | 72 | **1.436,88** | 1,15 | 3.023,82 | 10,39 % | 19,96 | 36,11 % | 11,75 | 0,4752 |
| Manual + `min_stop_or_ratio=0,25` | 43 | **3.630,20** | **1,86** | **1.706,58** | **5,98 %** | 84,42 | 48,84 % | 19,95 | **2,1272** |
| **Δ (filtro − manual)** | **−29** | **+2.193,32** | **+0,71** | **−1.317,24** | **−4,40 pp** | +64,46 | +12,73 pp | +8,20 | **+1,6520** |

El control reproduce exactamente la cifra publicada de `cost_x2` (72 ops, 1.436,88, PF 1,15, DD 3.023,82): el delta es atribuible solo al filtro (`settings_diff` = una clave).

Coste: la manual pierde **−586,06** al pasar de coste base a coste x2; el brazo filtrado pierde **−179,40** (3.809,60 → 3.630,20). El filtro no solo gana por selección: **su cohorte es más barata de operar**.

| Ventana | Neto manual | Neto manual+0,25 | Δ | Ops |
|---|---:|---:|---:|---:|
| W1 | 2.551,18 | 2.134,84 | −416,34 | 19→9 |
| W2 | 352,60 | 311,68 | −40,92 | 8→5 |
| W3 | −1.203,94 | −632,38 | +571,56 | 17→14 |
| W4 | 2.414,46 | 2.414,46 | 0,00 | 12→12 |
| W5 | −1.577,78 | **0,00** | **+1.577,78** | 6→0 |
| W6 | −1.099,64 | −598,40 | +501,24 | 10→3 |
| **Total** | **1.436,88** | **3.630,20** | **+2.193,32** | 72→43 |

Lectura y límites:

- **W5 concentra el Δ:** 71,9 % con coste x2 (83,8 % a coste base). El filtro rechaza las 6 operaciones de W5; W3+W6 aportan +1.072,80, W1+W2 restan −457,26 y W4 es idéntica.
- **Confusor de sizing confirmado:** el brazo aceptado tiene `max_qty=5` y **0 ops con qty>5**. El filtro rechaza justo las entradas de stop estrecho, que son las que el sizing llevaba a 6–10 contratos; el Δ mezcla selección y tamaño.
- **In-sample:** no hay forward y el holdout no se abrió. No se promociona ni se toca el 8765.

### 8.4 Reprecio de costes: M-SL200 vs manual

Mismo runner, ventanas y dataset; el único cambio entre brazos es `risk.max_sl_ticks: 300 → 200`. Los dos regímenes se ejecutan en la misma corrida: **exacto del bot** (0,62/lado, 1 tick) y **stress x2** (1,24/lado, 2 ticks). Script: `_manual_msl200_costs_w1_w6.py`; artefacto: `_manual_msl200_costs_w1_w6.json`.

| Régimen | Brazo | Ops | Neto | PF | DD | DD % |
|---|---|---:|---:|---:|---:|---:|
| Exacto (0,62 / 1) | Manual `10/300/210/24` | 72 | 2.022,94 | 1,22 | 2.891,66 | 9,79 % |
| Exacto (0,62 / 1) | M-SL200 `10/200/210/24` | 46 | **2.471,78** | **1,39** | **2.304,46** | 7,84 % |
| Coste x2 (1,24 / 2) | Manual `10/300/210/24` | 72 | 1.436,88 | 1,15 | 3.023,82 | 10,39 % |
| Coste x2 (1,24 / 2) | M-SL200 `10/200/210/24` | 46 | **1.971,06** | **1,30** | **2.425,42** | 8,35 % |

**Δ M-SL200 − manual:**

| Régimen | Δ ops | Δ neto | Δ PF | Δ DD | Δ RDD |
|---|---:|---:|---:|---:|---:|
| Exacto | −26 | **+448,84** | **+0,17** | **−587,20** | +0,3730 |
| Coste x2 | −26 | **+534,18** | **+0,15** | **−598,40** | +0,3375 |

Ventanas a coste x2:

| Ventana | Manual | M-SL200 | Δ | Ops |
|---|---:|---:|---:|---:|
| W1 | 2.551,18 | 2.079,50 | −471,68 | 19→14 |
| W2 | 352,60 | 585,52 | +232,92 | 8→5 |
| W3 | −1.203,94 | −554,64 | +649,30 | 17→11 |
| W4 | 2.414,46 | 1.939,70 | −474,76 | 12→3 |
| W5 | −1.577,78 | −1.577,78 | 0,00 | 6→6 |
| W6 | −1.099,64 | −501,24 | +598,40 | 10→7 |
| **Total** | **1.436,88** | **1.971,06** | **+534,18** | 72→46 |

Lectura:

- **El signo se mantiene y mejora con costes:** +448,84 exacto y +534,18 a coste x2. M-SL200 pierde **500,72** al pasar a coste x2, frente a **586,06** de la manual: su cohorte es algo más barata porque hace 26 operaciones menos.
- **El DD baja en ambos regímenes** (−587,20 y −598,40), pero **sigue por encima de 2.000** (2.304,46 y 2.425,42). El límite PM5 no se cumple ni con costes exactos ni con estrés.
- **Ventanas:** el neto extra sale de W3 (+649,30), W6 (+598,40) y W2 (+232,92); pierde en W1 (−471,68) y W4 (−474,76); W5 es idéntica. No es una mejora distribuida: recorta 26 operaciones de stop profundo y cambia la composición.
- **Sigue siendo in-sample** y sin forward. El reprecio no cambia la decisión: M-SL200 no se promueve; se resuelve en el lock M/C/T.

### 8.5 Lo que no se propone

- Subir contratos por encima de 10: no hay artefacto; el salto 5→10 ya añade +356,64 de DD.
- P2 + filtro 0,25 (`SL200`): +2.179,26 nominal, pero 17 ops, gates `INCONCLUSO`, top-2 85,28 % del neto y P6 no evaluable. No es una mejora robusta.
- Cambiar `tp_rr`, `risk_per_trade_pct` o filtros de calendario: no hay brazos W1–W6 que los justifiquen.
- Cambiar replay 8×→1×: 0,00 USD de efecto; es operativo.

---

## 9. Estado y trazabilidad del runtime 8765

### 9.1 Estado del 8765 en el momento de la medición

Comprobación de este cierre, **2026-11-25T04:29:50Z** (2026-11-24 22:29:50 hora local, UTC−6):

```text
netstat -ano | grep ":8765"                                   -> sin filas (IPv4 e IPv6)
Get-NetTCPConnection -LocalPort 8765                           -> sin conexiones
Get-CimInstance Win32_Process | Where CommandLine -match 8765  -> ningún python del bot
Get-NetTCPConnection -LocalPort 8766 -State Listen             -> 127.0.0.1:8766, PID 11172
```

- **8765: no atiende. No hay listener ni proceso del bot en ese puerto ahora.** Es una **observación operativa**, no un cambio hecho: no se arrancó, paró ni reconfiguró nada.
- **8766:** sigue escuchando en loopback, PID 11172 (`python -u run.py`, arrancado 2026-11-24 21:30:15 local). Es otra instancia, con perfil y DB propios (`profiles/shadow_msl200`); no se tocó.
- **Última instancia documentada del 8765:** PID 15108, `python.exe -u run.py`, arrancada 2026-11-24T02:12:49Z con el lanzador `YED_PORT=8765 YED_PROFILE_DIR="$PWD/profiles/live_8765" YED_OPEN=0 python -u run.py` (`reports/backtest/live_8765_decision_check.json`, `manual_8765_live_snapshot.json`). Ese proceso ya no existe.
- La DB del perfil conserva `engine_state.status="running"` y sesión 2026-06-30, pero es **estado persistido obsoleto**; el último evento es `Fin de los datos disponibles; motor detenido` (evento 729).

### 9.1.1 Ruta de arranque y config efectiva del 8765

`run.py` toma `YED_PORT` (por defecto **8765**) y `YED_PROFILE_DIR`; `server/config.py` deriva `CONFIG_PATH = PROFILE_DIR/config.json` y `DB_PATH = CONFIG_PATH.parent/yedbot.db`. Hay dos rutas reales:

| Ruta | Comando | Config efectiva | DB efectiva |
|---|---|---|---|
| `start.bat` | `.venv\Scripts\python.exe run.py` (sin variables) | `data/config.json` | `data/yedbot.db` |
| Lanzador manual documentado | `YED_PORT=8765 YED_PROFILE_DIR=profiles/live_8765 YED_OPEN=0 python -u run.py` | `profiles/live_8765/config.json` | `profiles/live_8765/yedbot.db` |

La **última instancia documentada** del 8765 (PID 15108) se lanzó con el lanzador manual, así que su config efectiva era `profiles/live_8765/config.json`. `start.bat` es la ruta genérica y usaría `data/config.json`.

**Coincidencia con el brazo «manual» evaluado:** los dos ficheros son **byte a byte idénticos**: SHA-256 de fichero `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` y hash canónico `d3cff10d7842af4ab29c571c1fb8554841dfc128b9454df55eb53933286dcd10`. Ese es exactamente el `config_sha256` con el que se ejecutaron los brazos de rentabilidad (`data/config.json` como `MANUAL_PATH`). **No hay discrepancia de configuración:** el 8765 cargaría la misma config evaluada por cualquiera de las dos rutas. Lo único que cambia por ruta es la DB: `profiles/live_8765/yedbot.db` es la de los 72 trades del runtime (evento 729) y `data/yedbot.db` tiene 23 trades de otra corrida (evento 3818). La columna «runtime 8765» del informe usa la primera.

**Conclusión:** las cifras de rentabilidad del informe —manual `1.436,88` / PF `1,15` / DD `3.023,82` y manual+0,25 `3.630,20` / PF `1,86` / DD `1.706,58` a coste x2— se refieren a esa config, **in-sample W1–W6**, no al proceso actual ni a una muestra forward. Que el 8765 no atienda no invalida la medición; limita la afirmación forward.

### 9.2 Config exacta y hashes

| Artefacto | SHA-256 |
|---|---|
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `profiles/live_8765/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| Hash canónico de trading (recalculado) | `d3cff10d7842af4ab29c571c1fb8554841dfc128b9454df55eb53933286dcd10` |
| `kv.experiment.paper.config_sha256` (DB runtime) | `d3cff10d7842af4ab29c571c1fb8554841dfc128b9454df55eb53933286dcd10` |
| Config original (artefacto) | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |

Las dos configs del 8765 son **idénticas entre sí** y su hash canónico **coincide exactamente** con el que la DB registró en `experiment.paper` para la corrida de paper:

- `schema_version`: `experiment-v1`
- `sessions`: 362
- `config_sha256`: `d3cff10d…dcd10`
- `dataset_sha256`: `5bc39b1e…43ab5`
- `data_source`: CSV

**Sí: la config actual es la que generó los 72 trades del runtime.** No hay desfase de contenido. Los 72 trades de la DB son la misma secuencia de 72 señales del control; el `config_sha256` canónico lo prueba. La diferencia de neto es sizing compuesto, no una config distinta.

No se escribió en la DB: se abrió en `mode=ro`; no se modificó ninguna fila, configuración, cola ni archivo de estrategia.

---

## 10. Datos faltantes y límites declarados

No se estima nada de forma silenciosa. Falta:

1. **Artefacto exacto `5/300/210/24`.** **Resuelto en esta pasada:** 72 ops, 1.543,42 / DD 2.535,02 / RDD 0,6088 a 1x, y 1.131,32 / 2.642,54 a 2x (`validacion_contracts_5_20261125.json`). Queda descartada por dominada: P1 da más neto con menos DD.
2. **Reprecio exacto de costes: completo.** Manual, P1, `5/300`, filtro 0,25, exclusiones y M-SL200 tienen corrida a 1,24/lado + 2 ticks. P1 a 2x: **1.607,02 / PF 1,28 / DD 2.044,14** (`validacion_p1_20261125.json`). La original tiene `stress_costs.json` (347,38 / 1,07 / 2.064,14). P6 del filtro sigue `NO_EVALUABLE` como gate; el reprecio no lo sustituye.
3. **Forward / muestra independiente.** No hay forward ejecutado; el holdout no se usó. Todo el informe es in-sample.
4. **Equity intradía del control.** El DD se reconstruye de los 72 PnL de cierre; no hay equity intradía para el control. El DD del runtime también es close-to-close.
5. **Evidencia de exclusión horaria con coste y forward.** Los brazos de exclusión están en el harness histórico, pero no tienen P6 exacto ni validación prospectiva.

Estas faltas no invalidan los cierres contables de neto, PF y DD; limitan la conclusión forward y la promoción.

---

## 11. Reproducción y fuentes

### 11.1 Cálculos de este cierre

```python
# DB en solo lectura
con = sqlite3.connect("file:profiles/live_8765/yedbot.db?mode=ro", uri=True)

# PF
gp = sum(t["pnl"] for t in trades if t["pnl"] > 0)
gl = -sum(t["pnl"] for t in trades if t["pnl"] < 0)
pf = gp / gl

# DD close-to-close
equity = 25000.0
peak = equity
max_dd = 0.0
for t in trades:
    equity += t["pnl"]
    peak = max(peak, equity)
    max_dd = max(max_dd, peak - equity)

# Identidad de config
from server.experiments import config_sha256
assert config_sha256(load_settings()) == identity["config_sha256"]
```

- La DB runtime se abrió con `mode=ro`.
- El control se reconstruyó desde `reports/autoloop/progreso.json#manual_base`.
- El emparejamiento se hizo por `meta.signal_id` / `signal_id`; 72/72.
- El DD de control y runtime se calculó con la misma función, ordenando por `entry_ts`.

### 11.2 Fuentes primarias

| Fuente | Uso |
|---|---|
| `reports/autoloop/progreso.json` | Control manual W1–W6, 72 trades |
| `profiles/live_8765/yedbot.db` | Runtime 72 trades, equity, `experiment.paper` |
| `reports/backtest/p2_w1_w6_confirm.json` | Original 38; P2 46 |
| `reports/backtest/live_vs_original_mission.json` | Agregados, diff, atribución, bootstrap, comunes |
| `reports/backtest/runtime_vs_control_trade_reconciliation.csv` | 72 filas del puente runtime-control |
| `reports/backtest/RUNTIME_VS_CONTROL_RECONCILIATION.md` | Puente de neto ya cerrado |
| `reports/backtest/_live_filter025_w1_w6.json` | Manual + filtro 0,25; 43 ops |
| `reports/backtest/_manual_stopor025_costx2_w1_w6.json` | Reprecio coste x2: manual vs manual + filtro 0,25 (8.3) |
| `reports/backtest/8765_state_config_check.json` | Estado real del 8765, rutas de arranque y hashes de config (9.1) |
| `reports/backtest/_manual_msl200_costs_w1_w6.json` | Reprecio exacto y coste x2 de M-SL200 vs manual (8.4) |
| `reports/backtest/_manual_filter025_w1_w6.json` | P2 + filtro 0,25; 17 ops |
| `reports/backtest/filter025_gates.json` | Gates del filtro; INCONCLUSO |
| `reports/autoloop/resultados.jsonl` | Brazos de exclusión `excl_1200_1400` y `excl_1130_1230` |
| `reports/autoloop/queue.json` | IDs y patches exactos de las exclusiones |
| `reports/backtest/stress_costs.json` | Stress exacto de la original |
| `data/config.json`, `profiles/live_8765/config.json` | Config actual y hashes |
| `reports/backtest/MANUAL_8765_PROFITABILITY_CLOSURE.md` | Antecedente de ranking y gates |

### 11.3 Integridad del cierre

- **No** se arrancó, paró ni reconfiguró el 8765.
- **No** se escribió en la DB; solo `mode=ro`.
- **No** se tocó el holdout.
- **No** se modificó código de estrategia, configuración, cola ni perfiles.
- **No** se hizo commit ni push.
- El reprecio de 8.3 corrió en memoria sobre W1–W6 y solo escribió su JSON de evidencia; no tocó DB, configs ni procesos.
- El 8766 sigue en su listener loopback, PID 11172, sin cambios.

---

## 12. Recomendación final

1. **Estado:** el 8765 no atiende en la medición (9.1); no se ha arrancado, parado ni reconfigurado. Nada de lo siguiente se aplica hoy sin forward.
2. **Mejor situada, sin significación:** llevar a forward `entry_exclusion 12:00–14:00` (+1.478,00 a coste base; **+1.749,50 a coste x2**; 3.186,38 / PF 1,58 / DD 1.880,10; 46 ops; p 0,2656 → **0,1966**, IC 95 % a 2x [−1.024,98; +4.594,65], incluye cero). Su delta sobrevive y se amplía a 2x, pero **no pasa el bootstrap en ningún régimen**: no es evidencia suficiente para promoverla. **No aplicarla al 8765.**
3. **Después:** `min_stop_or_ratio=0,25` (mayor neto nominal: +1.786,66 base / **+2.193,32 x2**; 43 ops; 71,9–83,8 % del delta en W5 y confusor de sizing) y `11:30–12:30` (+1.317,96 / +1.554,90 x2; p 0,4002 → 0,3272). **Ninguna supera el bootstrap del delta en ningún régimen.** Y M-SL200 (+448,84 exacto; **+534,18 a coste x2**), cuyo DD 2.304,46 / 2.425,42 incumple PM5 en ambos regímenes. Nada se promueve sin forward.
4. **No contar el +246,44 como edge.** Es capital compuesto: 19 contratos extra y −1,50 de tick; a igualdad de contratos desaparece.
5. **Si el objetivo es riesgo y comparabilidad, P1 `5/200/210/24`** reduce el DD 943,84 a cambio de 30,68 de neto a 1x; a 2x gana además 170,14 de neto, pero su DD 2.044,14 incumple PM5. No es una mejora de rentabilidad demostrable; es una decisión de asignación con gate de DD estresado.
6. **La normalización pura ya está cerrada:** la corrida `5/300/210/24` da **1.543,42 / DD 2.535,02 / RDD 0,6088** con las mismas 72 operaciones. El tamaño cuesta 479,52 de neto y empeora el RDD; todo el efecto de P1 viene del stop 200. `5/300/210/24` queda descartada por dominada.
