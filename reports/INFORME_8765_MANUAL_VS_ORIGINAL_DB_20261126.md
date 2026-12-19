> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11 y §12).  
> Se conserva por trazabilidad; su +4.883,88 y su p 0,7266 están superados por R3 y la revisión α=0,025. No actualizar aquí.

# Informe de rentabilidad — 8765 manual frente a la original

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha de corte:** 2026-11-26 (hora local del proyecto)  
**Autor:** análisis de solo lectura sobre las DBs y artefactos del proyecto  
**Alcance:** W1–W6, `data/bars.csv`, 25.000 USD iniciales, `paper`  
**Holdout:** H1 (`2026-07-01 → 2026-10-30`) **no leído, no ejecutado, no usado para elegir nada**.

> **Resumen de una línea:** la configuración manual del 8765 **es más rentable en el punto observado** (72 ops, +4.883,88 USD) que la original establecida (38 ops, +661,44 USD), pero **no demuestra una superioridad robusta**: el 79 % del delta pareado canónico es el cambio de fill `signal_price`, y con el fill comparable `next_open` la ventaja baja a +820,18 USD, con peor drawdown y sin significación estadística.

---

## 1. Veredicto ejecutivo

### 1.1 Respuesta directa

**Sí, la configuración manual del 8765 supera a la original en rentabilidad realizada en la muestra.**  
**No, no se puede afirmar que sea una mejora robusta ni que deba promoverse a real.**

| Comparación | Original `5/200/150/12` | Manual viva `8/300/210/24` | Lectura |
|---|---:|---:|---|
| DB real / operaciones | 38 (backtest canónico) | **72 (DB del 8765)** | La manual opera casi el doble |
| Neto | **+661,44** | **+4.883,88** | +4.222,44 USD en la DB real |
| Neto con fill comparable `next_open` | +661,44 | **+1.481,62** | +820,18 USD justos |
| Profit factor | 1,13 | **1,55** (DB) / 1,17 (`next_open`) | La ventaja se diluye al corregir fill |
| Win rate | 31,58 % | **47,22 %** | Mayor acierto, menor avg win |
| Expectativa USD/op | 17,41 | **67,83** (DB) / 20,58 (`next_open`) | La ventaja justa es modesta |
| Drawdown máximo | 1.967,82 | **1.330,82** (DB) / 2.054,46 (`next_open`) | Con fill justo el DD empeora |
| Significación del delta | — | **p = 0,501** (`next_open`) | IC incluye cero; no concluyente |

**Conclusión:** la manual gana el “partido” nominal, pero **no por un edge demostrado**: gana por más frecuencia, más exposición y, sobre todo, por un supuesto de fill más favorable. La comparación limpia deja una mejora de +820,18 USD, con **+86,64 USD más de drawdown** y un PF que apenas sube de 1,13 a 1,17. No hay evidencia suficiente para revertir a la original ni para promover la manual a real.

### 1.2 Decisión operativa

1. **No tocar el 8765**: sigue en `paper`, PID 16016, motor `stopped` por fin de datos; su config, DB y `data/config.json` no se modificaron.
2. **No promover a real**: `live_enabled=false`, broker `none`; no hay forward ni holdout.
3. **No revertir a la original**: la original tiene menos neto y peor DD en la muestra; no es una mejora.
4. **Validar P1 antes de cambiar la viva**: P1 es la única variante medida que mejora el neto y el DD frente a la viva con el mismo fill, pero sigue siendo in-sample.
5. **Corregir la medición antes de decidir**: cualquier conclusión que use `signal_price` está midiendo principalmente el fill, no la estrategia.

---

## 2. Estado comprobado y fuentes reales

### 2.1 Estado del 8765

| Dato | Valor observado |
|---|---|
| Proceso | PID **16016**, listener `127.0.0.1:8765` |
| `/api/health` | HTTP 200, `status=ok`, versión 1.0.0 |
| `/api/status` | `status=stopped`, `mode=paper`, sesión **2026-06-30** |
| Operaciones / neto | **72** / **+4.883,88** |
| Posición abierta | Ninguna |
| Config efectiva | `8/300/210/24`, TP 2, `or_retracement`/`touch`, `signal_price` |
| Perfil | `profiles/live_8765/config.json`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| DB | `profiles/live_8765/yedbot.db`, 72 trades, 72 puntos de equity, 725 eventos |
| Dataset | `data/bars.csv`, 362 sesiones, SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |

**Matiz importante:** “el 8765 sigue vivo” se refiere al **servidor**; el **motor** está `stopped` porque terminó el CSV el 2026-06-30. No hay forward posterior.

### 2.2 Fuentes usadas

| Fuente | Qué aporta | Límite |
|---|---|---|
| `profiles/live_8765/yedbot.db` | Operaciones y curva reales del 8765 | Solo lectura; 72 trades |
| `profiles/live_8765_replay/yedbot.db` | Replay aislado del 8767 | Solo 3 trades al corte; ventana W6 parcial |
| `reports/autoloop/repro_concentracion_20261125T004249Z/trades_original.json` | Ledger de la original (38 trades) | Backtest, no DB de una cuenta viva |
| `reports/autoloop/live_manual_vs_original_20261126.json` | Comparación pareada manual vs original, mismos datos y ventanas | 1×; W1–W6; `holdout_used=false` |
| `reports/autoloop/live_vs_original_bootstrap_20261126.json` | Incertidumbre del delta | Bootstrap por sesión/ventanas |
| `profiles/live_8765/config.json` | Config viva | SHA-256 `1b981d…` |
| `profiles/backtest_real/config.json` + parche 150/12 | Original canónica | Físico `8fd7…`; el parche se aplica en memoria |

La original **no tiene una DB de operaciones en vivo**. Es una simulación con el mismo dataset; por eso se compara contra su ledger canónico de backtest, no contra una cuenta real.

### 2.3 Integridad

- Las consultas a las DBs se hicieron con `mode=ro` y `PRAGMA query_only=ON`.
- No se escribió en ninguna DB, no se cambió ningún `config.json`, no se arrancó/paró/reinició el 8765.
- El 8767 sigue corriendo; no se detuvo para este análisis.
- No se abrió el holdout.
- No se creó commit.

---

## 3. Configuración: qué difiere exactamente

### 3.1 Config viva frente a la original canónica

La original establecida es **`5/200/150/12`**, TP 3, `or_mid`/`close`, `next_open`. La viva es **`8/300/210/24`**, TP 2, `or_retracement`/`touch`, `signal_price`. Hay **9 diferencias**; una (`replay_speed`) no afecta al P&L:

| Parámetro | Original | Viva manual | Efecto esperado |
|---|---:|---:|---|
| `risk.max_contracts` | 5 | **8** | Más tamaño y más DD |
| `risk.max_sl_ticks` | 200 | **300** | Stops más profundos, más riesgo por operación |
| `strategy.setup_validity_minutes` | 150 | **210** | Más tiempo para validar setups |
| `strategy.retest_tolerance_ticks` | 12 | **24** | Más tolerancia de retest |
| `strategy.tp_rr` | 3,0 | **2,0** | Más aciertos, menor avg win |
| `strategy.entry_reference` | `or_mid` | **`or_retracement`** | Entrada más anticipada |
| `strategy.entry_trigger` | `close` | **`touch`** | Entrada antes de confirmación de cierre |
| `execution.fill_model` | `next_open` | **`signal_price`** | Fill más favorable; **no es una regla de estrategia** |
| `feed.replay_speed` | 4,5 | **8,0** | Solo velocidad de replay; no P&L |

No hay otras diferencias económicas. `min_stop_or_ratio` es 0,00 en ambas; las exclusiones horarias están vacías; comisión 0,62/lado y slippage 1 tick.

### 3.2 `data/config.json` no es la original

`data/config.json` (`9bf4f9c7…`) es la **base histórica 10/300/210/24**, TP 3, `or_mid`/`close`, `next_open`. No es la config viva y tampoco es la original. La original solo se reconstruye desde `profiles/backtest_real/config.json` (`8fd7cfa2…`) con el parche en memoria `setup_validity_minutes=150`, `retest_tolerance_ticks=12`.

---

## 4. Métricas reales: DB viva frente a original

### 4.1 Tabla principal

La DB viva es una **cuenta continua** (capital compuesto). La original es un backtest con reinicio de capital por ventana; por eso la tabla es descriptiva y el delta pareado de §6 es el que manda para la atribución.

| Métrica | Original `5/200/150/12` | 8765 real `8/300/210/24` | Replay 8767 (parcial) |
|---|---:|---:|---:|
| Ventana | W1–W6 (2025-01-10 → 2026-06-30) | 2025-01-15 → 2026-06-17 (dentro de W1–W6) | 2026-04-06 → 2026-04-16 (W6 parcial) |
| Operaciones | **38** | **72** | **3** |
| Neto | **+661,44** | **+4.883,88** | **−558,36** |
| Retorno sobre 25.000 | 2,65 % | **19,54 %** | −2,23 % |
| Ganadoras / perdedoras | 12 / 26 | **34 / 38** | 0 / 3 |
| Win rate | 31,58 % | **47,22 %** | 0,00 % |
| Profit factor | 1,13 | **1,55** | 0,00 |
| Expectativa USD/op | 17,41 | **67,83** | −186,12 |
| R medio | 0,13 | **0,31** | −1,02 |
| Bruto ganador | 5.641,66 | **13.764,86** | 0,00 |
| Bruto perdedor | −4.980,22 | **−8.880,98** | −558,36 |
| Avg win / avg loss | 470,14 / −191,55 | **404,85 / −233,71** | 0 / −186,12 |
| Fees | 178,56 | **295,12** | 17,36 |
| Mejor trade | **+768,80** | **+551,30** | −62,22 |
| Peor trade | **−450,72** | **−304,44** | −265,92 |
| Drawdown máximo | **1.967,82** (7,14 %) | **1.330,82** (4,77 %) | 558,36 (2,23 %) |
| Equity final | 25.661,44 | **29.883,88** | 24.441,64 |
| Posición abierta | No | No | No |

**Lectura:** en la DB real la manual gana más, con **más operaciones, mejor win rate, mejor PF y menor DD**. Pero su avg win es menor (404,85 vs 470,14) y su avg loss es peor (−233,71 vs −191,55): el resultado depende de la frecuencia y del tamaño, no de una mejor asimetría por operación.

### 4.2 Comparación pareada con el mismo fill

La fila `manual_live` usa `signal_price`; la fila `manual_next_open` es la comparable con la original. Misma ventana, mismo dataset, mismos costes.

| Configuración / fill | Ops | Neto | PF | DD | Win rate | Expectativa | Avg R |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, `next_open` | 38 | **661,44** | 1,13 | **1.967,82** | 31,58 % | 17,41 | 0,13 |
| Manual `8/300/210/24`, `signal_price` | 72 | **4.550,66** | 1,58 | **1.330,82** | 47,22 % | 63,20 | 0,31 |
| Manual, fill comparable `next_open` | 72 | **1.481,62** | 1,17 | **2.054,46** | 47,22 % | 20,58 | 0,15 |
| P1 `5/200/210/24`, TP 3, `or_mid`/`close`, `next_open` | 46 | **1.992,26** | 1,37 | **1.947,82** | 32,61 % | 43,31 | 0,25 |

**Deltas frente a la original:**

| Comparación | Δ ops | Δ neto | Δ PF | Δ DD |
|---|---:|---:|---:|---:|
| Manual `signal_price` | +34 | **+3.889,22** | +0,45 | **−637,00** |
| Manual `next_open` | +34 | **+820,18** | +0,04 | **+86,64** |
| P1 `next_open` | +8 | **+1.330,82** | +0,24 | **−20,00** |

La DB real (+4.883,88) frente al control pareado (+4.550,66) difiere en **+333,22** por capitalización continua y sizing compuesto; no es una tercera señal.

### 4.3 Distribución por `exit_reason`

| Exit reason | Original ops / PnL | 8765 real ops / PnL | Replay 8767 ops / PnL |
|---|---:|---:|---:|
| `take_profit` | 9 / **+4.445,86** | 26 / **+12.230,98** | 0 / 0 |
| `stop_loss` | 24 / **−4.890,04** | 36 / **−8.799,28** | 3 / **−558,36** |
| `session_close` | 5 / **+1.105,62** | 10 / **+1.452,18** | 0 / 0 |
| **Total** | **38 / +661,44** | **72 / +4.883,88** | **3 / −558,36** |

La manual tiene **más take-profits** (26 vs 9) pero también **más stops** (36 vs 24). El TP 2,0 explica la mayor tasa de acierto; el mayor número de stops explica que el avg loss sea peor. El `session_close` es positivo en ambas, pero no es la fuente principal del resultado.

### 4.4 Distribución por ventana W1–W6

| Ventana | Original ops / neto | 8765 real ops / neto | 8765 real − original |
|---|---:|---:|---:|
| W1 (2025-01-10 → 2025-03-31) | 8 / **+364,82** | 19 / **+1.484,16** | +1.119,34 |
| W2 (2025-04-01 → 2025-06-30) | 4 / **+268,40** | 8 / **+374,74** | +106,34 |
| W3 (2025-07-01 → 2025-09-30) | 9 / **−110,46** | 18 / **−78,18** | +32,28 |
| W4 (2025-10-01 → 2025-12-31) | 4 / **+2.034,12** | 10 / **+3.113,76** | +1.079,64 |
| W5 (2026-01-01 → 2026-03-31) | 5 / **−1.036,52** | 5 / **−530,02** | +506,50 |
| W6 (2026-04-01 → 2026-06-30) | 8 / **−858,92** | 12 / **+519,42** | +1.378,34 |
| **Total** | **38 / +661,44** | **72 / +4.883,88** | **+4.222,44** |

**Concentración:** la manual gana en las seis ventanas, pero **W1 + W4 + W6** aportan la mayor parte del delta. W3 y W5 siguen siendo negativas para ambas. La mejora no es uniforme: W4 aporta +3.113,76 (64 % del neto real) y W6 es la única ventana donde la manual pasa de pérdida a ganancia.

### 4.5 Distribución mensual

| Mes | Original ops / neto | 8765 real ops / neto |
|---|---:|---:|
| 2025-01 | 2 / −619,42 | 5 / +838,16 |
| 2025-02 | 2 / +455,30 | 7 / +1.064,02 |
| 2025-03 | 4 / +528,94 | 7 / −418,02 |
| 2025-05 | 3 / −378,88 | 4 / +6,62 |
| 2025-06 | 1 / +647,28 | 4 / +368,12 |
| 2025-07 | 4 / +855,12 | 7 / +120,20 |
| 2025-08 | 1 / −348,72 | 4 / +922,18 |
| 2025-09 | 4 / −616,86 | 7 / −1.120,56 |
| 2025-10 | 1 / +533,52 | 4 / +1.032,06 |
| 2025-11 | 1 / +614,28 | 2 / +918,80 |
| 2025-12 | 2 / +886,32 | 4 / +1.162,90 |
| 2026-01 | 2 / −362,40 | 3 / −793,10 |
| 2026-02 | 1 / −231,20 | 1 / +526,56 |
| 2026-03 | 2 / −442,92 | 1 / −263,48 |
| 2026-04 | 3 / −433,64 | 6 / −44,26 |
| 2026-05 | 4 / −187,56 | 5 / +52,16 |
| 2026-06 | 1 / −237,72 | 1 / +511,52 |
| **Total** | **38 / +661,44** | **72 / +4.883,88** |

**Año 2025:** manual +4.894,48 (55 ops) vs original +2.556,88 (25 ops).  
**Año 2026:** manual **−10,60** (17 ops) vs original **−1.895,44** (13 ops).  
La manual prácticamente empata en 2026; su ventaja se concentra en 2025. Eso refuerza que no es un edge estable en el tiempo.

---

## 5. Replay 8767: qué demuestra y qué no

### 5.1 Configuración del replay

`profiles/live_8765_replay/config.json` no es una copia de la viva `8/300`: es la base histórica **10/300/210/24**, TP 3, `or_mid`/`close`, `next_open`, `start_date=2026-04-01`, `replay_speed=8`. SHA-256 del perfil: `16648def57e1a3e77863e45d7b62f59ae6cbeb3cee4ba6d06041e31455c5d984`.

| Dato del replay | Valor al corte |
|---|---|
| Estado | `running` |
| PID | 3440 |
| Puerto | 8767 |
| Sesión actual | 2026-04-17 |
| Operaciones cerradas | **3** |
| Neto | **−558,36** |
| Exit reasons | 3 × `stop_loss` |
| DB | `profiles/live_8765_replay/yedbot.db` |
| Ventana | W6 parcial (2026-04-06 → 2026-04-16 al corte) |

### 5.2 Por qué no entra en el veredicto

1. **Configuración distinta:** 10 contratos/300 ticks, no 8/300. Es la base histórica, no la viva.
2. **Ventana distinta:** empieza el 2026-04-01; solo cubre W6, no W1–W6.
3. **Muestra mínima:** 3 trades, los tres perdedores; no hay ninguna inferencia de rentabilidad.
4. **Uso correcto:** demuestra que el motor de replay, la DB aislada y el arranque funcionan; sirve como banco de pruebas, no como evidencia del veredicto.

Si se comparara su −558,36 contra el +661,44 de la original completa, se estaría mezclando **ventana parcial + configuración distinta + muestra pequeña**. No se hace.

---

## 6. Atribución: parámetros, fill y ventana temporal

### 6.1 La ventana principal es la misma

La DB viva cubre **2025-01-15 → 2026-06-17** y la original **2025-01-15 → 2026-06-17** dentro de las mismas W1–W6. La diferencia de días es de una sesión de entrada, no de una ventana distinta. **En la comparación principal no hay una parte del delta atribuible a ventana temporal.** El replay 8767 sí tiene una ventana distinta (W6 parcial), pero se excluye del veredicto por configuración y muestra.

### 6.2 Descomposición del delta aparente

| Componente | Importe | % del delta aparente | Comentario |
|---|---:|---:|---|
| Delta aparente DB manual − original | **+4.222,44** | 100 % | Incluye fill, tamaño, parámetros y capitalización |
| Efecto del fill `signal_price` vs `next_open` | **+3.069,04** | ~73 % | La mayor parte; no es una regla de estrategia |
| Delta con fill comparable `next_open` | **+820,18** | ~19 % | Mejora neta justa |
| Capitalización continua DB vs control pareado | **+333,22** | ~8 % | Interés compuesto/sizing; no es ventana |
| Ventana temporal distinta | **0,00** | 0 % | W1–W6 en ambas; el replay parcial se excluye |

**Lectura:** el 79 % del delta aparente de la comparación canónica (3.069,04 de 3.889,22) es fill. Si se acepta el fill como real, la manual gana; si se exige el mismo fill que la original, la mejora es +820,18 y el DD empeora. La diferencia de la DB real (+333,22) es capitalización, no una señal distinta.

### 6.3 Qué parámetros parecen aportar y qué no se puede separar

- **Tamaño 8 vs 5:** sube el neto nominal y el DD; no es una fuente de edge. P1 con 5 contratos tiene mejor RDD.
- **Stop 300 vs 200:** la evidencia histórica 10/300 muestra +448,84 de neto y −587,20 de DD al bajar a 200; **no está medido en la viva 8/300**.
- **TP 2 vs 3:** TP 2 sube el win rate (47,22 % vs 31,58 %) pero reduce el avg win (404,85 vs 470,14). No está aislado de la entrada.
- **Entrada `or_retracement`/`touch` vs `or_mid`/`close`:** la manual genera 72 trades y muchas señales solo-manuales; P1 usa la entrada original y tiene 46 trades. No está aislada.
- **`setup 210`/`retest 24` vs `150/12`:** más cobertura; la evidencia de `setup 240` es de otra base, no de la viva.
- **Fill:** no es una mejora de estrategia; es el supuesto que más infla el resultado.

La comparación pareada no permite separar cada parámetro: solo P1 está reejecutada como bundle. Las propuestas de §8 marcan explícitamente qué está medido en la viva y qué es una extrapolación.

---

## 7. Por qué la ventaja no es “robusta”

1. **Significación:** el delta `next_open` +820,18 tiene **p = 0,501** (bootstrap por ventanas); el IC incluye cero. El delta `signal_price` +3.889,22 tiene p = 0,0996 y tampoco es concluyente. La muestra es 38 vs 72 trades en 362 sesiones.
2. **Drawdown:** con el fill justo, el DD sube de 1.967,82 a **2.054,46** (+86,64). La manual no domina en riesgo cuando se compara honestamente.
3. **Concentración temporal:** la ventaja se concentra en 2025; en 2026 la manual está plana (−10,60) y la original pierde −1.895,44. W4 aporta el 64 % del neto real; W6 es la única ventana claramente ganadora.
4. **Fill:** el 79 % del delta pareado canónico es `signal_price`; el resultado “real” de la DB no es ejecutable sin demostrar que ese fill se consigue.
5. **In-sample:** la viva y P1 salen de experimentos sobre W1–W6; no hay forward ni holdout.
6. **Costes:** a 2× la manual `next_open` da 1.014,74 / DD 2.284,92; incumple el límite PM5 de DD 2.000. La ventaja no resiste el estrés de costes.

---

## 8. Mejoras priorizadas por impacto esperado en rentabilidad

**Regla de lectura:** no se toca el 8765. Las propuestas se ordenan por impacto esperado en el **neto de la config viva**, no por el número más grande de otra base. “Medido” significa backtest ejecutado; “extrapolación” significa que la evidencia viene de otra configuración. Ninguna es adoptable sin la validación de §9.

### 8.1 Prioridad 0 — condición de medición, no mejora de estrategia

| Cambio | Actual | Propuesto | Por qué |
|---|---:|---:|---|
| `execution.fill_model` | `signal_price` | **`next_open`** | Sin esto, el 79 % del delta es un supuesto de fill. No es una ganancia: baja el neto reportado de 4.550,66 a 1.481,62 y sube el DD a 2.054,46. |

### 8.2 Prioridad 1 — P1: el único bundle medido que mejora neto y DD frente a la viva con el mismo fill

| Parámetro / regla | Actual | Propuesto |
|---|---:|---:|
| `risk.max_contracts` | 8 | **5** |
| `risk.max_sl_ticks` | 300 | **200** |
| `strategy.tp_rr` | 2,0 | **3,0** |
| `strategy.entry_reference` | `or_retracement` | **`or_mid`** |
| `strategy.entry_trigger` | `touch` | **`close`** |
| `strategy.setup_validity_minutes` | 210 | **210** (sin cambio) |
| `strategy.retest_tolerance_ticks` | 24 | **24** (sin cambio) |
| `execution.fill_model` | `signal_price` | **`next_open`** |

**Impacto medido (R3, 2026-11-26, W1–W6, mismo dataset):**

- P1: **46 ops / +1.992,26 / PF 1,37 / DD 1.947,82**.
- Frente a la viva `next_open` (+1.481,62 / DD 2.054,46): **+510,64 neto y −106,64 DD**.
- Frente a la original (+661,44 / DD 1.967,82): **+1.330,82 y −20,00**.
- **Límite:** P1 no supera el neto de la base 10/300 (+2.022,94; −30,68), pero la viva es 8/300; contra ella sí mejora. Es un bundle elegido in-sample; W5 (−1.240,22) y W6 (−635,22) siguen negativas. A 2×: 1.607,02 / PF 1,28 / DD 2.044,14; incumple PM5 por 44,14.

**Decisión:** primera candidata a validar, no a promover.

### 8.3 Prioridad 2 — Stop 200 aislado

| Parámetro | Actual | Propuesto |
|---|---:|---:|
| `risk.max_sl_ticks` | 300 | **200** |
| Todo lo demás | — | Sin cambio; `next_open` para medir |

**Impacto:** en el análogo 10/300, bajar 300→200 dio **+448,84 neto y −587,20 DD** (46 vs 72 ops). **No está medido en la viva 8/300.** Es la versión mínima de P1 si no se quiere cambiar entrada/TP/tamaño; si se adopta P1, queda subsumido.

**Riesgo:** recorta stops que podrían recuperar; reduce oportunidades; el top-3 sigue concentrando el resultado.

### 8.4 Prioridad 3 — Extensión de validez 210 → 240

| Parámetro | Actual | Propuesto |
|---|---:|---:|
| `strategy.setup_validity_minutes` | 210 | **240** |
| Todo lo demás | — | Sin cambio; `next_open` para medir |

**Impacto:** la evidencia disponible mide **150→240 sobre la original**: 51 ops / +1.695,96 / DD 1.583,44, es decir **+1.034,52 neto y −384,38 DD** frente a la original. La viva ya está en 210, así que **210→240 es una extrapolación**, no una medición directa. Riesgo: W5 −1.036,52 y W6 −392,62; W4 explica ~120 % del neto; la concentración empeora.

**Decisión:** segunda candidata si se busca cobertura; no adoptar sin correr 210→240 en la viva.

### 8.5 Prioridad 4 — TP 3 aislado

| Parámetro | Actual | Propuesto |
|---|---:|---:|
| `strategy.tp_rr` | 2,0 | **3,0** |
| Entrada / sizing / stop | — | Sin cambio para aislar el efecto |

**Impacto:** P1 (TP 3) tiene mejor PF y avg win que la viva, pero el cambio está confundido con entrada y sizing. El TP 2 actual sube el win rate a 47,22 %; el TP 3 de P1 baja a 32,61 % y sube el avg win. **No está aislado**; la expectativa de mejora es positiva pero no cuantificable con la evidencia actual.

### 8.6 Prioridad 5 — Entrada `or_mid` + `close`

| Parámetro | Actual | Propuesto |
|---|---:|---:|
| `strategy.entry_reference` | `or_retracement` | **`or_mid`** |
| `strategy.entry_trigger` | `touch` | **`close`** |
| TP / sizing / stop | — | Sin cambio para aislar el efecto |

**Impacto:** P1/P2 usan la entrada original; la viva genera 72 trades, P1 46. La expectativa es **menos trades y más calidad media**, pero no está aislado. No se puede cuantificar sin una ablación 2×2.

### 8.7 Prioridad 6 — BE a 1R (overlay de gestión)

| Regla | Actual | Propuesto |
|---|---|---|
| Gestión del stop | Sin BE | Mover a break-even desde la vela siguiente a **+1R**; sin parciales |

**Impacto:** en el cohorte filtrado de 14 ops, `be_1r` pasó de 3.026,88 a **3.163,38** (**+136,50**) y el DD cashflow bajó 630,32; top-3 70,08 %→64,18 %. **No medido en la viva**; puede cortar ganadores. Prioridad baja por impacto y muestra.

### 8.8 Prioridad 7 — Filtro `min_stop_or_ratio=0,25` (no promover)

| Parámetro | Actual | Propuesto |
|---|---:|---:|
| `risk.min_stop_or_ratio` | 0,00 | 0,25 (solo hipótesis) |

**Evidencia:** el filtro dinámico da +1.786,66 (1×) / +2.193,32 (2×) sobre la base 10/300, pero el re-test con qty=1 separa la selección: **+592,96 / +656,92**, p 0,0694 / 0,0460, con W5+W6 concentrando ~80–83 %. No está medido en la viva 8/300 y la interacción con sizing explica ~2/3 del delta. **No adoptar**; solo validar si se dedica una corrida específica.

### 8.9 Resumen de prioridades

| # | Cambio | Impacto esperado en neto | Base | Confianza | Decisión |
|---:|---|---:|---|---|---|
| 0 | `fill_model → next_open` | −3.069,04 aparente | Viva | Alta (medición) | Obligatorio para medir |
| 1 | P1 (5/200, TP3, or_mid/close) | **+510,64** vs viva `next_open`; +1.330,82 vs original | Viva + R3 | Media (in-sample) | **Validar primero** |
| 2 | Stop 200 aislado | +448,84 (análogo 10/300) | Otra base | Media-baja | Validar si no se toma P1 |
| 3 | Validez 240 | +1.034,52 vs original | Otra base | Baja (extrapolación) | Validar después |
| 4 | TP 3 aislado | No cuantificado | P1 bundle | Baja | Ablación |
| 5 | Entrada or_mid/close | No cuantificado | P1 bundle | Baja | Ablación 2×2 |
| 6 | BE 1R | +136,50 (cohorte 14) | Cohorte | Baja | Overlay futuro |
| 7 | Filtro 0,25 | +593/+657 selección; p marginal | Otra base | Muy baja | **No promover** |

---

## 9. Cómo validar cada mejora con el replay 8767

### 9.1 Limitación de partida

El 8767 actual es un replay **10/300/210/24, TP 3, `or_mid`/`close`, `next_open`**, no la viva 8/300. Por tanto:

- Sirve como **banco de pruebas** y para verificar que el motor/DB aislada funcionan.
- **No** es una prueba directa de P1 ni de la viva.
- Para probar P1/stop/validez/entrada, hay que usar una **copia aislada del perfil vivo** en un perfil temporal, nunca el 8765 ni su DB.

### 9.2 Protocolo reproducible

1. **Snapshot del control actual del 8767**: dejar que termine su W6 parcial o usar el corte actual; guardar `trades`, neto, PF, DD, win rate, expectativa y `exit_reason` desde `profiles/live_8765_replay/yedbot.db`.
2. **Crear un perfil temporal** (p. ej. `profiles/verify_p1_replay`) copiando `profiles/live_8765/config.json`; **no** editar `profiles/live_8765`.
3. Aplicar **un solo cambio** por corrida (P1, stop 200, validez 240, TP 3, entrada, filtro) y poner `execution.fill_model=next_open`; para cobertura completa, `feed.start_date=2025-01-10` y el mismo `data/bars.csv`.
4. Ejecutar en el **8767** (o en otro puerto loopback si el 8767 sigue ocupado), con `YED_PROFILE_DIR` apuntando al perfil temporal; nunca al 8765.
5. Extraer de la DB temporal las mismas métricas de §4 y comparar **por ventana W1–W6**, no solo el agregado. Repetir a **1× y 2×**.
6. **Puerta de promoción:** superar a la viva `next_open` (neto > 1.481,62; DD ≤ 2.054,46), superar a la original (661,44 / DD 1.967,82), mantener PF > 1,17, ser positivo a 2× con DD ≤ 2.000, operar en 6/6 ventanas y no depender de top-3. Si no pasa, no se toca la viva.
7. **No usar H1** (`2026-07-01 → 2026-10-30`) para elegir; el forward debe ser posterior y pre-registrado.

### 9.3 Qué mide cada corrida

| Mejora | Perfil temporal | Cambio exacto | Comparación |
|---|---|---|---|
| P1 | Copia de la viva | 5/200, TP3, `or_mid`/`close`, `next_open` | Viva `next_open` y original |
| Stop 200 | Copia de la viva | Solo `max_sl_ticks=200` | Viva `next_open` |
| Validez 240 | Copia de la viva | Solo `setup_validity_minutes=240` | Viva `next_open` |
| TP 3 | Copia de la viva | Solo `tp_rr=3.0` | Viva `next_open` |
| Entrada | Copia de la viva | `or_mid` + `close` | Viva `next_open` |
| BE 1R | Copia + overlay | Regla de gestión BE | Viva `next_open` |
| Filtro 0,25 | Copia de la viva | Solo `min_stop_or_ratio=0.25` | Solo si se dedica corrida |

**Nota:** el 8767 actual puede seguir corriendo; no hace falta detenerlo para el análisis del informe. Para las corridas de mejora, reutilizar su infraestructura **solo después** de que termine o en un puerto loopback separado, y siempre con un perfil temporal; el 8765 no se toca.

---

## 10. Integridad final

| Comprobación | Resultado |
|---|---|
| 8765 PID | **16016**, listener `127.0.0.1:8765` |
| 8765 estado | Servidor `ok`; motor `stopped`; sesión 2026-06-30 |
| 8765 DB | **72 trades**, 725 eventos, equity 29.883,88 |
| Hash DB 8765 | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| Hash WAL 8765 | `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626` |
| Config viva | `1b981d…`, sin cambios |
| `data/config.json` | `9bf4f9c7…`, sin cambios |
| Original física | `8fd7cfa2…`; parche 150/12 en memoria, sin escritura |
| Consultas DB | `mode=ro`, `PRAGMA query_only=ON`; sin escrituras |
| 8765 | No reiniciado, no parado, no reconfigurado |
| 8767 | Sigue `running`, PID 3440; no se detuvo |
| Holdout | No leído |
| Commit | Ninguno |

**Conclusión de integridad:** el 8765, su perfil, su DB y `data/config.json` permanecen sin modificaciones. Las únicas lecturas fueron consultas SQLite de solo lectura y `GET` de health/status/config.

---

## 11. Fuentes y reproducción

- `profiles/live_8765/yedbot.db`
- `profiles/live_8765_replay/yedbot.db`
- `profiles/live_8765/config.json`
- `profiles/backtest_real/config.json`
- `data/config.json`
- `reports/autoloop/repro_concentracion_20261125T004249Z/trades_original.json`
- `reports/autoloop/live_manual_vs_original_20261126.json`
- `reports/autoloop/live_vs_original_bootstrap_20261126.json`
- `reports/autoloop/live_vs_original_x2_20261126.json`
- `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (baseline canónica de la original)

**Método:** suma de `trades.pnl` de la DB para neto; `server.stats.compute_stats` para PF, win rate, expectativa, avg R, best/worst y DD; curva de `equity` con capital inicial 25.000 para verificar el DD; agrupación por `exit_ts` en `America/New_York` para meses/ventanas. La original se leyó de su ledger de backtest; no se inventó una DB de la original.

**Este informe no modifica ni sustituye la decisión canónica de la misión; es el entregable de rentabilidad basado en las DBs y en el replay 8767.**
