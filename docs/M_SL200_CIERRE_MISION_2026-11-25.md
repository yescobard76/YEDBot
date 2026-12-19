# Cierre M-SL200 frente a manual y original — 2026-11-25

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

## 0. Veredicto

**M-SL200 no es promocionable.** Su reproducción histórica es correcta y mejora el neto, el PF y el DD frente a la configuración manual, pero **falla PM5** porque su drawdown de **2.304,46 USD** supera el límite duro de **2.000 USD**. Además, el resultado está concentrado en W1/W4, W5 sigue siendo la misma pérdida de **−1.497,14 USD**, y no existe validación forward.

La lectura correcta es: **mejor candidato histórico que la manual para explorar, no una configuración ganadora ni una promoción**.

---

## 1. Alcance, configuraciones y método

### 1.1 Configuraciones comparadas

| Etiqueta | Configuración | Descripción |
|---|---|---|
| **M-SL200** | `10/200/210/24` | Manual con una sola palanca: `risk.max_sl_ticks: 300 → 200`. 10 contratos, validez 210 min, tolerancia 24 ticks, TP 3R, filtro 0,00. |
| **Manual** | `10/300/210/24` | Configuración manual de referencia del 8765; 10 contratos y stop máximo 300 ticks. |
| **Original** | `5/200/150/12` | Referencia original establecida; 5 contratos, stop 200, validez 150 min, tolerancia 12 ticks. No es una variante de la manual: cambia cuatro parámetros. |

M-SL200 es exactamente la manual más `max_sl_ticks=200`. No cambia contratos, frecuencia, TP, ORB, SMT, ejecución ni costes.

### 1.2 Datos y ventanas

- Dataset único: `data/bars.csv`.
- Ventanas canónicas W1–W6, **362 sesiones**, del **2025-01-10** al **2026-06-30**.
- W1: 54 sesiones; W2: 61; W3: 63; W4: 63; W5: 60; W6: 61.
- Costes base: comisión 0,62 USD por contrato y lado; slippage 1 tick por lado.
- Modo: paper/backtest; sin broker y sin forward.
- **Holdout no utilizado.** Las ventanas terminan el 2026-06-30.

Fuentes principales:

| Fuente | Uso |
|---|---|
| `reports/autoloop/verificacion.json` | Reproducción exacta de M-SL200; `match` de trades/net/PF/DD; hash `5b88d6a0a9fe2a906c0a60f6b28853a718e22d54aa99c3f22df8b32822418702`. |
| `reports/autoloop/resultados.jsonl` | Filas `manual_base` y `sl_200`; métricas agregadas y por ventana. |
| `reports/autoloop/progreso.json` | Trade-level de `manual_base` y `sl_200`; permite recalcular WR/avg R y el cohorte eliminado. |
| `reports/autoloop/resultados_original.jsonl` | Fila `original_5_200_150_12`; 38 ops. |
| `reports/backtest/p2_w1_w6_confirm.json` | Trade-level de la original para recalcular WR/avg R por ventana. |
| `reports/backtest/_windows.py` | Definición única de W1–W6; no incluye holdout. |

### 1.3 Reproducción

M-SL200 fue re-ejecutado en un proceso aislado con:

```bash
python research/verify_variant.py --id sl_200
```

Resultado: salida **0**, **46 ops**, **+2.471,78 USD**, **PF 1,39**, **DD 2.304,46**, **RDD 1,0726**, **WR 32,61 %**, **avg R 0,25**. `match.trades`, `match.net`, `match.pf` y `match.dd` son `true`; `delta_net=0,00`.

---

## 2. Comparación agregada

| Configuración | Ops | Neto USD | PF | DD USD | DD % | Win rate | Avg R | RDD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **M-SL200** | **46** | **+2.471,78** | **1,39** | **2.304,46** | 7,841 % | 32,61 % | **0,25** | **1,0726** |
| Manual | 72 | +2.022,94 | 1,22 | 2.891,66 | 9,793 % | 36,11 % | 0,18 | 0,6996 |
| Original | 38 | +661,44 | 1,13 | 1.967,82 | 7,141 % | 31,58 % | 0,13 | 0,3361 |

### 2.1 M-SL200 frente a la manual

| Métrica | Δ M-SL200 − manual |
|---|---:|
| Operaciones | **−26** |
| Neto | **+448,84 USD** |
| PF | **+0,17** |
| DD | **−587,20 USD** |
| Win rate | **−3,50 pp** |
| Avg R | **+0,07** |
| RDD | **+0,3730** |

**Lo que mejora:** neto, PF, DD, avg R y RDD.  
**Lo que empeora:** frecuencia y win rate.  
**Lo que no cambia:** el riesgo absoluto sigue por encima del límite de 2.000 USD.

### 2.2 M-SL200 frente a la original

| Métrica | Δ M-SL200 − original |
|---|---:|
| Operaciones | **+8** |
| Neto | **+1.810,34 USD** |
| PF | **+0,26** |
| DD | **+336,64 USD** (peor) |
| Win rate | **+1,03 pp** |
| Avg R | **+0,12** |
| RDD | **+0,7365** |

M-SL200 gana mucho neto y PF frente a la original, pero **no domina en riesgo absoluto**: su DD es **336,64 USD mayor** que el de la original. La original, con solo 38 ops y +661,44 USD, mantiene un DD por debajo de 2.000; M-SL200 no.

---

## 3. Desglose por ventana

### 3.1 M-SL200 frente a la manual

Formato de cada celda: `ops / neto USD / PF / DD USD / WR / avg R`.  
`Δ neto` es **M-SL200 − manual**.

| Ventana | M-SL200 | Manual | Δ neto | Lectura |
|---|---|---:|---:|---|
| **W1** | 14 / +2.245,50 / 2,53 / 716,56 / 50,00 % / 0,70 | 19 / +2.735,34 / 2,42 / 901,04 / 52,63 % / 0,75 | **−489,84** | **Pierde.** Elimina 5 ops que en la manual aportaban **+546,08**. |
| **W2** | 5 / +642,76 / 2,21 / 532,12 / 40,00 % / 0,62 | 8 / +418,30 / 1,47 / 898,84 / 37,50 % / 0,25 | **+224,46** | **Gana.** Elimina 3 ops que perdían **−224,46**. |
| **W3** | 11 / −460,32 / 0,73 / 1.470,66 / 18,18 % / −0,19 | 17 / −1.088,22 / 0,58 / 2.184,32 / 23,53 % / −0,25 | **+627,90** | **Gana pese a bajar el acierto.** Elimina 6 ops que perdían **−627,90**; el avg R negativo mejora de −0,25 a −0,19. |
| **W4** | 3 / +1.960,60 / n/d / 0,00 / 100,00 % / 3,00 | 12 / +2.461,48 / 5,05 / 229,48 / 66,67 % / 1,03 | **−500,88** | **Pierde.** Elimina 9 ops que aportaban **+500,88**; quedan solo 3 ops, todas ganadoras. |
| **W5** | 6 / −1.497,14 / 0,00 / 1.497,14 / 0,00 % / −1,01 | 6 / −1.497,14 / 0,00 / 1.497,14 / 0,00 % / −1,01 | **0,00** | **No cambia.** Los 6 stops van de 47,1 a 156,0 ticks; el tope de 200 no toca la peor ventana. |
| **W6** | 7 / −419,62 / 0,60 / 807,32 / 14,29 % / −0,31 | 10 / −1.006,82 / 0,39 / 1.394,52 / 10,00 % / −0,52 | **+587,20** | **Gana.** Elimina 3 ops que perdían **−587,20**; la ventana sigue negativa. |

**Resumen:** M-SL200 gana en **W2, W3 y W6**; pierde en **W1 y W4**; empata en **W5**.

### 3.2 M-SL200 frente a la original, solo neto

| Ventana | M-SL200 | Original | Δ M-SL200 − original |
|---|---:|---:|---:|
| W1 | +2.245,50 | +364,82 | **+1.880,68** |
| W2 | +642,76 | +268,40 | **+374,36** |
| W3 | −460,32 | −110,46 | **−349,86** |
| W4 | +1.960,60 | +2.034,12 | **−73,52** |
| W5 | −1.497,14 | −1.036,52 | **−460,62** |
| W6 | −419,62 | −858,92 | **+439,30** |

Frente a la original, M-SL200 gana en **W1/W2/W6**, pero pierde en **W3/W4/W5**. La mejora agregada de +1.810,34 USD no es uniforme: depende de tres ventanas y deja **W3/W5/W6** negativas.

### 3.3 Concentración del resultado

| Configuración | W1 + W4 | W3 + W5 + W6 | W2 | W1+W4 como % del neto |
|---|---:|---:|---:|---:|
| **M-SL200** | **+4.206,10** | **−2.377,08** | +642,76 | **170,2 %** |
| Manual | +5.196,82 | −3.592,18 | +418,30 | 256,9 % |

M-SL200 reduce a la vez los positivos de W1/W4 y los negativos de W3/W5/W6, pero **sigue dependiendo de W1/W4**. W1+W4 representan el **86,74 %** de las ventanas positivas y **170,2 %** del neto total. W4 contiene solo **3 operaciones**; su +1.960,60 es especialmente frágil.

La peor parte no se corrige: **W5 + W6 = −1.916,76 USD**, y W5 es idéntica a la manual. El tope de stop de 200 no es un filtro de régimen ni de horario.

---

## 4. Por qué M-SL200 gana y por qué pierde

### 4.1 Es un subconjunto estricto de la manual

M-SL200 no añade señales: **46 de sus 46 operaciones están dentro de las 72 de la manual**. Elimina **26 operaciones** y no crea ninguna nueva.

| Grupo | Ops | Neto | PF | WR | Avg R |
|---|---:|---:|---:|---:|---:|
| Señales comunes | 46 | Manual **+2.415,54** / M-SL200 **+2.471,78** | — | — | — |
| Solo manual (eliminadas) | 26 | **−392,60** | 0,86 | 42,31 % | 0,06 |
| Solo M-SL200 | 0 | 0,00 | — | — | — |

Descomposición del Δ neto:

- Eliminar un cohorte que pierde **−392,60** aporta **+392,60**.
- Las 46 señales comunes rinden **+56,24** más en M-SL200.
- Total: **+448,84**.

Por tanto, la mejora es **sobre todo selección**, no una mejor ejecución de las mismas señales. El cohorte eliminado no es homogéneo: incluye 11 ganadoras y 15 perdedoras.

### 4.2 El cohorte eliminado explica las ventanas

| Ventana | Ops eliminadas | Neto del cohorte eliminado | Efecto en M-SL200 |
|---|---:|---:|---|
| W1 | 5 | **+546,08** | Quitar ganadoras hace perder W1. |
| W2 | 3 | **−224,46** | Quitar perdedoras hace ganar W2. |
| W3 | 6 | **−627,90** | Quitar perdedoras hace ganar W3. |
| W4 | 9 | **+500,88** | Quitar ganadoras hace perder W4. |
| W5 | 0 | 0,00 | Sin efecto: el tope no toca W5. |
| W6 | 3 | **−587,20** | Quitar perdedoras hace ganar W6. |

La coincidencia de signos es la explicación principal. La diferencia exacta entre el efecto del cohorte y el Δ neto de cada ventana se debe al cambio de sizing/equity en las 46 señales comunes; no se presenta como una relación aditiva perfecta.

### 4.3 Por qué baja el win rate pero sube el PF

El cohorte eliminado tiene **42,31 %** de acierto, superior al 32,61 % de M-SL200. Al quitar operaciones con acierto relativamente alto, el win rate baja de **36,11 % a 32,61 %**. Sin embargo:

- El cohorte eliminado tiene **PF 0,86** y **avg R 0,06**.
- M-SL200 conserva un avg R de **0,25** y eleva el PF a **1,39**.
- El sistema gana **cortando la cola de pérdidas**, no acertando más.

### 4.4 Por qué W5 no mejora

W5 tiene **6 ops, 6 pérdidas, 0 % WR, −1.497,14 USD**. Los stops de esas operaciones son **47,1; 76,0; 75,7; 85,5; 156,0; 78,1 ticks**. Todos están por debajo de 200, así que `max_sl_ticks=200` **no rechaza ninguna**. Las entradas ocurren entre **11:33 y 12:53 ET**.

Esto importa para las mejoras: el problema de W5 no es la profundidad del stop, sino **el horario/régimen de entrada**. Un cambio de stop no puede arreglarlo.

---

## 5. Rentabilidad ajustada a riesgo y gates

### 5.1 Lectura de PF, DD y RDD

| Comparación | PF | DD | RDD | Conclusión |
|---|---:|---:|---:|---|
| M-SL200 vs manual | 1,39 vs 1,22 | 2.304,46 vs 2.891,66 | 1,0726 vs 0,6996 | Mejor retorno y mejor riesgo **relativo a la manual**. |
| M-SL200 vs original | 1,39 vs 1,13 | 2.304,46 vs 1.967,82 | 1,0726 vs 0,3361 | Mejor retorno y RDD, pero **peor DD absoluto** que la original. |

M-SL200 no es dominante: **mejora la manual en PF y DD**, pero **empeora el DD de la original**. Su ventaja de RDD viene de un neto mucho mayor, no de un riesgo absoluto menor.

### 5.2 PM5: fallo claro

PM5 exige, como mínimo:

1. `DD_candidato ≤ DD_manual` → **2.304,46 ≤ 2.891,66: PASS**.
2. `DD_candidato ≤ 2.000` → **2.304,46 ≤ 2.000: FAIL**.

El segundo criterio es vinculante. **M-SL200 no pasa PM5** aunque su DD sea 587,20 USD menor que el de la manual. No se puede promover con la evidencia actual.

### 5.3 Concentración y otras cautelas

- **W1 + W4 = 170,2 % del neto**. Sin W1/W4, el resultado es negativo.
- **W4 tiene solo 3 ops**; su +1.960,60 es un soporte frágil.
- **W5 + W6 = −1.916,76**; 2026 sigue negativo.
- **PM6 adicional:** el mejor mes es 2025-02 con +1.313,00 USD, **53,12 % del neto**, por encima del 50 % del criterio de concentración. Es un chequeo de robustez, no una validación oficial sustitutiva de PM5.
- **Top-5 operaciones:** +3.604,34 USD, **41,17 %** del gross profit; el top-1 es 8,78 %. El criterio de top-5 pasaría, pero el mejor mes no.
- **Sin forward:** `forward_validation` sigue en `insufficient_data`; no hay muestra prospectiva.
- **Sin coste estresado exacto para M-SL200:** no se ha repreciado este brazo con comisión 1,24/lado y slippage 2 ticks; no se afirma que sobreviva a ese estrés.

---

## 6. Mejoras priorizadas por impacto en rentabilidad

**Regla de lectura:** ninguna se implementa ni se promociona en este cierre. Las cifras son in-sample W1–W6. Las mejoras #1–#3 se midieron sobre la **manual** y **no están combinadas con `sl_200`**; no se asume aditividad. La #4 es la única combinación M-SL200 medida.

### #1 — Exclusión de entradas 12:00–14:00 ET

| Campo | Detalle |
|---|---|
| Cambio | `risk.entry_exclusion_start="12:00"` y `risk.entry_exclusion_end="14:00"`; nada más. |
| Base medida | Manual `10/300/210/24`. |
| Resultado | **46 ops, +3.500,94 USD, PF 1,65, DD 1.835,30, WR 43,48 %, avg R 0,40, RDD 1,9076.** |
| Δ vs manual | **+1.478,00 USD**, **−1.056,36 DD**, **+0,43 PF**. |
| Ventanas | W1 +2.229,16; W2 +357,10; W3 −739,20; W4 +2.685,68; W5 −959,30; W6 −72,50. |
| Hipótesis | W5 pierde 6/6 entre 11:33 y 12:53; W6 también concentra pérdidas de mediodía. Excluir 12:00–14:00 elimina 2 de las 6 pérdidas de W5 y casi toda la pérdida de W6, conservando W1/W4. |
| Por qué no es suficiente | W5 sigue en −959,30 con 4 pérdidas anteriores a las 12:00; W3 sigue negativa. No es un arreglo completo del régimen. |
| Sobreajuste | **Alto.** La ventana se eligió sobre las mismas seis ventanas; 46 ops; W3/W5 negativas; sin OOS; no hay coste estresado exacto para esta ventana. |
| Validación exacta | `python research/verify_variant.py --id excl_1200_1400` y después un forward pre-registrado con PM5/PM6, coste 1,24/lado + 2 ticks y ≥3/6 ventanas positivas. No promover por el resultado histórico. |

### #2 — Exclusión de entradas 11:30–12:30 ET

| Campo | Detalle |
|---|---|
| Cambio | `risk.entry_exclusion_start="11:30"` y `risk.entry_exclusion_end="12:30"`. |
| Base medida | Manual `10/300/210/24`. |
| Resultado | **48 ops, +3.340,90 USD, PF 1,67, DD 1.259,18, WR 43,75 %, avg R 0,40, RDD 2,6532.** |
| Δ vs manual | **+1.317,96 USD**, **−1.632,48 DD**, **+0,45 PF**. |
| Ventanas | W1 +2.445,78; W2 +857,94; W3 −1.201,28; W4 +2.111,68; W5 −537,84; W6 −335,38. |
| Hipótesis | Recorta 4 de las 6 pérdidas de W5 y reduce W6, con más muestra que la ventana 11:30–13:30. El DD baja a 1.259,18, el mejor equilibrio neto/DD de la familia. |
| Por qué no es suficiente | W3 empeora de −1.088,22 a −1.201,28; W5/W6 siguen negativas. El filtro también quita operaciones buenas de W3. |
| Sobreajuste | **Alto.** 48 ops, pero la ventana es in-sample; W3 negativa; sin OOS; sin coste estresado exacto. |
| Validación exacta | `python research/verify_variant.py --id excl_1130_1230`, seguido de forward con gates de DD, concentración y costes. |

### #3 — Exclusión de entradas 11:30–13:30 ET

| Campo | Detalle |
|---|---|
| Cambio | `risk.entry_exclusion_start="11:30"` y `risk.entry_exclusion_end="13:30"`. |
| Base medida | Manual `10/300/210/24`. |
| Resultado | **36 ops, +3.203,82 USD, PF 1,90, DD 1.376,54, WR 47,22 %, avg R 0,47, RDD 2,3274.** |
| Δ vs manual | **+1.180,88 USD**, **−1.515,12 DD**, **+0,68 PF**. |
| Ventanas | W1 +1.689,52; W2 +950,42; W3 −1.376,54; W4 +2.012,92; W5 **0,00**; W6 −72,50. |
| Hipótesis | W5 pierde 6/6 entre 11:33 y 12:53, y W6 pierde sobre todo en la pausa. Excluir 11:30–13:30 elimina W5 por completo y deja W6 casi plana; sube PF y avg R. |
| Por qué no es suficiente | W3 empeora a −1.376,54; W1 y W4 también ceden. La mejora depende de eliminar una franja con muchas pérdidas, pero también elimina ganadoras; no es un edge de alta frecuencia. |
| Sobreajuste | **Alto.** 36 ops; la ventana se eligió in-sample; W3 negativa; el top-5 documentado en el reprecio previo explica más del 100 % del neto; sin OOS. |
| Validación exacta | `python research/verify_variant.py --id excl_1130_1330`; el reprecio exacto existente es `reports/autoloop/reprecio_excl_1130_1330.jsonl`. Después, forward con concentración y coste. |

### #4 — M-SL200 + exclusión 11:30–13:30 (solo como sonda de muestra pequeña)

| Campo | Detalle |
|---|---|
| Cambio | `risk.max_sl_ticks=200` **y** exclusión `11:30–13:30`. |
| Base medida | Manual; el resultado es el brazo combinado `10/200/210/24` + exclusión. |
| Resultado | **17 ops, +2.805,52 USD, PF 2,74, DD 813,86, WR 47,06 %, avg R 0,73, RDD 3,4472.** |
| Δ vs M-SL200 | **+333,74 USD**, **−1.490,60 DD**, **+1,35 PF**; vs manual, +782,58 USD y −2.077,80 DD. |
| Ventanas | W1 +1.143,44; W2 +1.174,88; W3 −813,86; W4 +1.229,32; W5 **0,00**; W6 +71,74. |
| Hipótesis | M-SL200 quita la cola de stops profundos; la exclusión quita la franja de W5. Juntas atacan las dos fuentes de pérdida identificadas. |
| Por qué no se prioriza | **17 operaciones**; W3 sigue negativa; cambia dos decisiones a la vez; el resultado puede ser una combinación afortunada de la muestra. No es una base para promoción. |
| Sobreajuste | **Muy alto.** 17 ops, dos parámetros elegidos in-sample, cero cobertura de 2026 en W5 (por exclusión), sin forward. |
| Validación exacta | `python research/verify_variant.py --id excl_1130_1330+sl_200`; además existe `excl_1130_1330+sl_200+cost_x2` (17 ops, +2.638,54, PF 2,56, DD 843,22) como estrés de costes. Aun así, no promover con 17 ops. |

### 6.1 Orden práctico

1. **#1 `excl_1200_1400`**: mayor neto histórico con 46 ops y DD por debajo de 2.000; es la primera a validar si el objetivo es rentabilidad.
2. **#2 `excl_1130_1230`**: casi el mismo neto, mejor DD/RDD y más muestra; alternativa preferible si se prioriza riesgo.
3. **#3 `excl_1130_1330`**: mejor PF y W5=0, pero W3 empeora y la muestra baja a 36 ops.
4. **#4 `excl_1130_1330+sl_200`**: solo como sonda; 17 ops no alcanzan para una decisión.

**No son aditivas.** #1–#3 son ventanas alternativas de la misma familia; elegir una, no acumularlas. #4 combina dos cambios y debe tratarse como una hipótesis nueva.

### 6.2 Descartadas y controles

| Variante | Resultado | Decisión |
|---|---|---|
| `sl_250` | 60 ops, +728,06, PF 1,08, DD 3.186,32 | Peor que la manual; descartar. |
| `rr_2_5`, `rr_3_5`, `tol_18`, `validity_180`, `contracts_7`, `sl_buffer_8` | Todos con neto inferior a la manual | No son mejoras de rentabilidad en W1–W6. |
| `daily_loss_2`, `range_min_15` | Idénticos a la manual en esta muestra | Sin efecto medido; no priorizar. |
| P1 / 5 contratos | 46 ops, +1.992,26, PF 1,37, DD 1.947,82 | Control de riesgo: baja DD, pero **−479,52 vs M-SL200**; no es mejora de neto. |
| P2 + filtro `min_stop_or_ratio=0,25` | 17 ops, +4.202,20, PF 4,25, DD 946,38; gates `INCONCLUSO` | No promocionable: 17 ops, 4/6 trimestres, cero en 2026, sin coste exacto; no es una base para este cierre. |

---

## 7. Estado de los sistemas y límites

### 7.1 8765

- **Sin listener** al cierre de este informe.
- `data/config.json` y `profiles/live_8765/config.json` conservan el SHA-256 **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`**.
- No se arrancó, reinició, reconfiguró ni escribió en la DB viva.
- La configuración manual sigue siendo **`10/300/210/24`**, `mode=paper`, `live_enabled=false`.

### 7.2 Shadow 8766

- Sigue en **`127.0.0.1:8766`**, perfil **`profiles/shadow_msl200`** y DB **`profiles/shadow_msl200/yedbot.db`**.
- Es un replay paper histórico, no un forward con datos nuevos.
- No se cambió su configuración, su DB ni su código en este cierre.

### 7.3 Límites de la evidencia

- Todo el análisis es **in-sample W1–W6**; no hay holdout ni forward.
- No hay bootstrap específico de M-SL200 en `verificacion.json`; no se afirma significancia estadística.
- No hay coste estresado exacto de M-SL200.
- El 8765 no está corriendo; las cifras “manual” son del artefacto controlado, no de un runtime actual.
- No se implementó ninguna mejora, no se cambió `queue.json`, no se modificó ningún perfil vivo y no se hizo commit ni push.

---

## 8. Reproducción y fuentes

```bash
# Reproducción exacta de M-SL200 en proceso aislado
python research/verify_variant.py --id sl_200

# Comparativas ya registradas
python - <<'PY'
import json
from pathlib import Path
for line in Path('reports/autoloop/resultados.jsonl').read_text(encoding='utf-8').splitlines():
    r = json.loads(line)
    if r['id'] in {'manual_base', 'sl_200'}:
        print(r['id'], r['trades'], r['net'], r['pf'], r['dd'], r['win_rate'], r['avg_r'])
PY

# Estado del 8765: debe devolver NO_LISTENER_8765
netstat -ano | grep -E ':8765\s' || echo NO_LISTENER_8765
```

**Archivos de evidencia:** `reports/autoloop/verificacion.json`, `reports/autoloop/resultados.jsonl`, `reports/autoloop/progreso.json`, `reports/autoloop/resultados_original.jsonl`, `reports/backtest/p2_w1_w6_confirm.json`, `reports/backtest/_windows.py`, `reports/autoloop/reprecio_excl_1130_1330.jsonl`.
