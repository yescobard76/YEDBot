# Informe final — 8765 vs original y plan de mejoras por rentabilidad

**Fecha:** 2026-12-03  
**Naturaleza:** análisis en solo lectura. No se editó `profiles/live_8765/config.json`, no se abrió la DB, no se hizo HTTP al 8765, no se reinició ni se tocó el proceso, no se enviaron órdenes, no se ejecutó backtest/replay/forward y no se accedió al holdout H1.  
**Config viva:** `profiles/live_8765/config.json`, SHA-256 de archivo **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; SHA-256 canónico **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`**.  
**Original de referencia:** `docs/protocolo_backtest.lock.json#settings`, SHA-256 de archivo **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`**; SHA-256 canónico **`87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`**.  
**Proceso:** PID **16016**, escuchando en **`127.0.0.1:8765`**; `paper`, `stopped`, `live_enabled=false`, broker `none`.

---

> **Corrección 2026-12-04:** este documento usa el clasificador de fills armado en `entry_ts`. El “9 no-fills”, `−806,24`, `+670,14` ejecutable y `p 0,4960` quedaron invalidados al armar el toque en `trigger_ts`: 0 no-fills, viva `+1.481,62`, original `+661,44`, `p 0,7266`. Ver [`INFORME_COMPARACION.md`](../reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md) y [`VEREDICTO_RENTABILIDAD_8765_2026-12-04.md`](VEREDICTO_RENTABILIDAD_8765_2026-12-04.md). No usar estas cifras para decidir.

## 0. Veredicto

**La config manual viva no demuestra ser más rentable que la original en el ledger ejecutable.**

- `next_open`: viva **+1.481,62** (72 ops) vs original **+661,44** (38 ops).  
- Ejecutable, eliminando no-fills: viva **−806,24** (63 ops) vs original **+670,14** (37 ops).  
- Delta ejecutable: **−1.476,38 USD**, p **0,4960**, IC95 % **[−5.611,57; +2.780,08]**. No es concluyente, pero la carga de la prueba está en la viva y no la supera.  
- La causa exacta del cambio de signo: los **9 no-fills** de la viva aportan **+2.287,86** y no son ejecutables; `1.481,62 − 2.287,86 = −806,24`. La original solo tiene **1 no-fill**, perdedor por **−8,70**.  
- La viva depende de **W4** (`2025-10-01 → 2025-12-31`): **9 fills, +2.247,46**; fuera de W4, **54 fills, −3.053,70**.  
- La original también depende de W4: **4 fills, +2.034,12**; fuera de W4, **33 fills, −1.363,98**. Fuera de W4, la viva pierde **1.689,72** más.  
- Ninguna de las dos es una ganadora forward: OOS de la viva **−1.455,84**; OOS de la original **−1.886,74**. La original es el control menos malo, no una promesa.

**Plan:** la única mejora medida que mueve el neto es cambiar el retracement a **0,33** y ejecutar a mercado en `next_open`; **0,34** es una alternativa de robustez casi empatada; **0,30** es control/fallback. TP3, límite real, SL/contratos/validez/retest y un filtro W4-only se descartan.

---

## 1. Definiciones disponibles y diff exacto

### 1.1 Qué configuración corre en el 8765

La definición efectiva es el archivo `profiles/live_8765/config.json`, con hash de archivo `1b981d…f81c`. La captura read-only de 2026-12-02 verificó que `/api/config` y la DB `experiment_paper` coincidían con el canónico `479d9e…`; el proceso estaba en `paper`, `stopped`, `live_enabled=false`, broker `none`.

| Elemento | Viva |
|---|---|
| Contratos máximos | **8** |
| Riesgo por trade | 1,0 % |
| Stop máximo | **300 ticks** |
| Validez del setup | **210 min** |
| Tolerancia de retest | **24 ticks** |
| Referencia / trigger | **`or_retracement` / `touch`** |
| Retracement | **0,382** |
| TP | **2,0 R** |
| Fill | **`signal_price`** |
| Feed | `data/bars.csv`, **`adjusted`**, replay 8,0 |
| Ventana | 09:00–15:30; cierre 15:55 |
| Límites | 3 trades/día; 1 posición concurrente; pérdida diaria 3 %; cooldown 5 min |
| Costes | 0,62/lado; slippage 1 tick; capital inicial 25.000 |

### 1.2 Qué es la original de referencia

La definición original **sí está disponible** en el repo: `docs/protocolo_backtest.lock.json#settings`. Su canónico es `87b8b9f1…2234e708`, y coincide con el `config_sha256` del snapshot de control `data/forward/2026-12-01_p1_dd2000/arms/control/profile/snapshot.json` y con `window.json`.

No existe un `profiles/original/config.json` separado. Las copias físicas que parecen candidatas **no son la original**:

| Archivo | SHA-256 | Qué contiene | Veredicto |
|---|---|---|---|
| `docs/protocolo_backtest.lock.json#settings` | `55d898…f353c` | 5/200/**150/12**, TP3, `or_mid`/`close`, `next_open`, raw | **Original canónica** |
| `profiles/backtest_real/config.json` | `8fd7cf…df4f` | 5/200/**210/24**, `data/bars.csv` adjusted, replay 4,5 | Copia contaminada; no es la original |
| `data/config.json` | `9bf4f9…479f` | **10/300/210/24**, `data/bars.csv` adjusted | Snapshot histórico; no es la original |

Por eso el diff se hace contra `lock.settings`, no contra las copias físicas. Si se usara `profiles/backtest_real` se compararía otra config y se introducirían diferencias falsas en validez, retest y feed.

### 1.3 Diff parámetro a parámetro

El diff recursivo devuelve **16 filas**: **11 valores cambiados** y **5 claves añadidas en la viva**. No hay claves presentes en la original y ausentes en la viva.

| # | Parámetro | Viva | Original | Lectura |
|---:|---|---:|---:|---|
| 1 | `execution.fill_model` | `signal_price` | `next_open` | **Clave medida.** El fill de la viva infla +3.069,04; 53/72 trades empeoran al repreciar. |
| 2 | `risk.max_contracts` | **8** | **5** | Escala P&L y DD; no cambia el signo por sí solo. |
| 3 | `risk.max_sl_ticks` | **300** | **200** | Sin efecto aislado concluyente; evidencia contradictoria. |
| 4 | `strategy.entry_reference` | **`or_retracement`** | **`or_mid`** | Entrelazado con trigger/retest; no se aísla. |
| 5 | `strategy.entry_trigger` | **`touch`** | **`close`** | 72 vs 38 señales; 9 no-fills manuales. |
| 6 | `strategy.setup_validity_minutes` | **210** | **150** | 13 entradas con retraso >150 min; sin neto aislado. |
| 7 | `strategy.retest_tolerance_ticks` | **24** | **12** | Entrelazado con referencia/trigger; sin neto aislado. |
| 8 | `strategy.tp_rr` | **2,0** | **3,0** | TP3 ejecutable **645,62**, OOS **−1.130,34**; no mejora. |
| 9 | `feed.csv_path` | `data/bars.csv` | `data/real/bars_mnq_nq_es_1m.csv` | Entorno de datos; no es palanca de estrategia. |
| 10 | `feed.series_mode` | `adjusted` | `raw` | Entorno; el ledger común usa adjusted para ambos. |
| 11 | `feed.replay_speed` | **8,0** | **2,5** | Inerte: solo cambia el reloj de replay. |
| 12 | `risk.entry_exclusion_start` | `""` (añadida) | ausente | Vacía; no hay filtro horario. |
| 13 | `risk.entry_exclusion_end` | `""` (añadida) | ausente | Vacía; no hay filtro horario. |
| 14 | `risk.min_stop_or_ratio` | **0,0** (añadida) | ausente | Inerte con 0. |
| 15 | `strategy.or_retracement_pct` | **0,382** (añadida) | ausente | **Efectiva**: solo tiene sentido porque la referencia es `or_retracement`; en la original `or_mid` la ignora. |
| 16 | `strategy.retest_depth` | **1,0** (añadida) | ausente | No medida; no se le atribuye P&L. |

**Lo que no difiere:** instrumento `MNQ`, referencias NQ/ES, ORB 09:00–10:00 (ancho máximo 1,2 %), SMT, riesgo 1 %, pérdida diaria 3 %, 3 trades/día, 1 posición concurrente, ventana 09:00–15:30, cierre 15:55, cooldown 5 min, comisión 0,62/lado, slippage 1 tick, `sl_mode=structural`, `sl_buffer_ticks=4`, ATR 14/1,2, `structural_depth=3`, `require_recovery_close=true`, `allow_reentry_after_false_breakout=false`, `simulate_partial_fills=false`. No hay filtro de régimen ni exclusión horaria en ninguna de las dos.

**Lectura causal:** solo el fill tiene un efecto directo y distinguible; el retracement es la única palanca de estrategia medida en vecindad. SL, contratos, validez, retest, trigger y profundidad están entrelazados o no medidos; no se pueden sumar como una explicación de 16 hojas.

---

## 2. Comparación de rentabilidad comparable

### 2.1 Criterio

- Instrumento: **MNQ**; referencias NQ/ES.  
- Periodo: **W1–W6, 362 sesiones**, `2025-01-10 → 2026-06-30`.  
- P&L: **neto 1×**, comisión 0,62/lado, slippage 1 tick, capital inicial 25.000.  
- Dataset del ledger común: `data/bars.csv`, serie **adjusted**; el clasificador de fill es el mismo para ambas (`meta.signal_entry`; largo llena si `low <= nivel`, corto si `high >= nivel`; si no toca antes del exit, es `never_fillable_before_exit`).  
- La viva sale del ledger `lock` de 72 trades; la original, de la lista registrada de 38 trades (`reports/autoloop/_fresh_original_1x.json`). **No se reejecutó un backtest nativo de la original**: se aplicó el mismo clasificador y el mismo criterio de P&L.  
- El holdout H1 no se usó.

### 2.2 Agregados

| Métrica | Viva | Original | Delta |
|---|---:|---:|---:|
| `next_open`: ops / neto | 72 / **+1.481,62** | 38 / **+661,44** | +34 / **+820,18** |
| No-fills: ops / P&L | **9 / +2.287,86** | **1 / −8,70** | — |
| Ejecutable: ops / neto | **63 / −806,24** | **37 / +670,14** | −26 / **−1.476,38** |
| PF ejecutable | **0,9080** | **1,1348** | −0,2268 |
| DD ejecutable | **2.676,36** | **1.967,82** | +708,54 |
| OOS W5+W6 | **−1.455,84** | **−1.886,74** | +430,90 |
| All-in | **−936,24** | **+1.198,14** | −2.134,38 |
| W4 | **+2.247,46** | **+2.034,12** | +213,34 |
| Fuera de W4 | **−3.053,70** | **−1.363,98** | **−1.689,72** |

**Identidad de la viva:** `1.481,62 − 2.287,86 = −806,24`. Los 9 no-fills son todos take-profit. **Identidad de la original:** `661,44 + 8,70 = 670,14`; su único no-fill es una pérdida pequeña.

**Conclusión estadística:** el delta ejecutable −1.476,38 tiene p **0,4960** e IC95 % **[−5.611,57; +2.780,08]**. No se puede afirmar superioridad de ninguna de las dos; sí se puede afirmar que el titular `signal_price` de la viva no es comparable.

### 2.3 63 fills vs 9 no-fills

| Grupo | Ops | Neto | W4 | Fuera W4 | W4 W/L | PF W4 | PF fuera W4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **63 fills viva** | 63 | **−806,24** | **+2.247,46** | **−3.053,70** | 8 / 1 | **19,58** | **0,6465** |
| **9 no-fills viva** | 9 | **+2.287,86** | **+354,52** | **+1.933,34** | 1 / 0 | n/a | n/a |
| 72 viva (suma) | 72 | +1.481,62 | +2.601,98 | −1.120,36 | 9 / 1 | — | — |
| **37 fills original** | 37 | **+670,14** | **+2.034,12** | **−1.363,98** | 4 / 0 | n/a | **0,7256** |
| **1 no-fill original** | 1 | **−8,70** | 0 | −8,70 | 0 / 1 | — | — |

**W4 de la viva:** 9 fills (14,3 %) generan **+2.247,46**; fuera de W4, 54 fills pierden **−3.053,70**. W4 tiene 8 ganadoras y 1 perdedora; fuera de W4, 17 ganadoras y 37 perdedoras. W4 aporta el **29,8 % del beneficio bruto** y solo el **1,4 % de la pérdida bruta**; fuera de W4 está el 70,2 % del beneficio y el 98,6 % de la pérdida.

**W4 de la original:** 4 fills (10,8 %) generan **+2.034,12**, todos ganadores; fuera de W4, 33 fills pierden **−1.363,98** (8W/25L; PF 0,7256). La original también depende de W4, pero su agujero fuera de W4 es **1.689,72 menor** que el de la viva.

**No-fills:** los 9 son take-profit y no ejecutables. Solo 1 cae en W4 (+354,52, 15,5 %); fuera de W4 aportan **+1.933,34**. No son un problema de W4: son un colchón de papel repartido fuera de W4. Si se suman a los fills, W4 queda +2.601,98 y fuera de W4 −1.120,36; es decir, los no-fills **tapan parte del agujero**, pero no son cobrables.

### 2.4 Concentración de los 63 fills

| Métrica | 63 fills | 9 no-fills |
|---|---:|---:|
| Ganadoras / perdedoras | 25 / 38 | 9 / 0 |
| Beneficio bruto / pérdida bruta | 7.953,62 / −8.759,86 | 2.287,86 / 0 |
| Mejor operación | +493,04 (6,2 % GP) | +399,04 (17,4 %) |
| Top 3 | +1.429,84 (18,0 %) | +1.089,08 (47,6 %) |
| Top 5 | +2.319,92 (29,2 %) | +1.754,12 (76,7 %) |
| HHI absoluto / N efectivo | 0,0188 / **53,1** | 0,1381 / **7,2** |
| Gini absoluto | 0,2466 | 0,2645 |
| Neto sin top 3 ganadores | **−2.236,08** | +1.198,78 |
| Neto sin top 3 perdedores | **+431,62** | — |

**Lectura:** los 63 fills **no dependen de una sola operación** —el mejor trade es 6,2 % del GP, el top-5 el 29,2 %, y el HHI equivale a 53 trades efectivos—, pero **el signo es frágil a la cola**: el neto es solo el 4,8 % del flujo bruto absoluto (16.713,48); sin los 3 mejores cae a −2.236,08 y sin los 3 peores sube a +431,62. No es “un trade”, pero sí es un resultado fino y dependiente de la composición exacta de ganadores y perdedores.

**No-fills:** su +2.287,86 está más concentrado (top-5 76,7 %, HHI efectivo 7,2 de 9), aunque siguen positivos sin los 5 mejores (+533,74). Es un artefacto de papel, no una prueba de resistencia.

### 2.5 Qué es medición y qué es inferencia

- **Medido:** la viva (72 trades) y sus 63 fills/9 no-fills salen del ledger `lock` y del clasificador de fills. Los agregados, W4 y concentración se recalculan trade a trade.  
- **Medido/registrado:** la original usa la lista de 38 trades ya verificada y el mismo clasificador; sus 37 fills y 1 no-fill se derivan, no se reejecutan.  
- **Inferencia:** la comparación original es un ledger homogéneo con `data/bars.csv` adjusted, no una corrida nativa de la original con su feed raw. No se puede afirmar que revertir la config reproduzca +670,14 sin reejecutar.  
- **No medido:** no hay forward, no hay holdout, y W5/W6 ya se usaron para elegir la vecindad 0,28–0,34. W4 es in-sample; no es una validación.

---

## 3. Plan de mejoras priorizado por impacto en rentabilidad

Regla de orden: **neto ejecutable 1×**, mismo instrumento/periodo/coste; no se ordena por número de señales ni se cuentan no-fills. “Mercado” asume fill de todas las señales a `next_open`; “híbrido” elimina las no ejecutables. El mercado es el techo; el híbrido, el suelo conservador.

| # | Cambio de parámetro/regla | Magnitud | Efecto medido en P&L | Riesgo principal | Cómo comprobarlo |
|---:|---|---|---|---|---|
| **1** | `strategy.or_retracement_pct: 0,382 → 0,33`; `execution.fill_model: signal_price → next_open`; orden a mercado en la apertura siguiente. Resto de la viva igual. | 72 señales; **65 fills híbridos**; 7 no-fills. | **Mercado 6.429,92**; **híbrido 4.406,18**; Δ vs viva ejecutable **+5.212,42**; Δ vs viva mercado **+4.948,30**. OOS **509,28**; W4 **64,35 %** mercado / **85,86 %** híbrido; DD 1.438,12 / 1.724,38; PF 1,9585 / 1,6575. | El mercado asume que **todas** llenan; los 7 no-fills valen **+2.023,74**. En híbrido W4 sube a 85,86 % (>70 %). Sin forward; W5/W6 no es holdout limpio. | Pre-registro nuevo de **0,33 mercado vs 0,30 mercado vs original**. Pilot 742 (piloto común): 0,33−0,382 **mercado** N80 **589/117** ops; **sí paga**. Confirmatorio **2.209/439**: 0,33−0,30 **mercado**. (En híbrido: 455/82 para 0,33−0,382 y 5.002/898 para 0,33−0,30.) Gates: ex-W4 >0, W4 ≤70 %, OOS 1×/2× >0, DD ≤2.000, PF ≥1,10, 5/6 bloques, ≥60 ops, fill rate conciliado. |
| **2** | `strategy.or_retracement_pct: 0,382 → 0,34`; misma ejecución a mercado. | 73 señales; **65 fills híbridos**. | **Mercado 6.268,62**; **híbrido 3.748,36**; Δ vs viva mercado **+4.787,00**; Δ vs viva ejecutable **+4.554,60**. OOS **543,30**; W4 **55,28 %** mercado / **82,99 %** híbrido; ex-W4 2.803,34 / 637,60; DD 1.516,40 / 1.809,62; PF 1,9766 / 1,5840. | Casi empate con 0,33 (+161,30 de total; p 0,8954) y añade otra celda/familia; 1.890,86 de su neto depende de fills posteriores. No es una segunda oportunidad independiente. | Solo como **robustez**, no como trial propio: mismo forward; exigir que supere a 0,33 después de costes y que W4 ≤70 %; si no, quedarse con 0,33. |
| **3** | `strategy.or_retracement_pct: 0,382 → 0,30`; misma ejecución a mercado. | 68 señales; **64 fills híbridos**. | **Mercado 4.291,10**; **híbrido 3.200,96**; Δ vs viva mercado **+2.809,48**; Δ vs viva ejecutable **+4.007,20**. OOS **610,04**; W4 **83,56 %** mercado / **112,02 %** híbrido; ex-W4 705,32 / **−384,82**; DD 1.683,42 / 1.913,68; PF 1,6668 / 1,4978. | W4 >70 % y ex-W4 negativo en híbrido; neto inferior a 0,33 y 0,34. Solo fallback/control. | Mismo forward; exigir ex-W4 >0 y W4 ≤70 %; si falla, descartar. No promoverlo por su OOS 610,04: +100,76 vs 0,33 es ruido (p 0,7546). |
| **4** | Overlay de sizing: `qty = max(1, min(2, floor(250 / risk_per_contract)))`; no cambia entrada/salida. | Tamaño fijo 250 USD, cap 2 contratos. | **+1.006,88 ejecutable**; DD **−638,70**; p **0,4846**. | No es alpha: es composición de tamaño; p no significativo; recorta la cola. No se suma a 0,33 sin medir conjuntamente. | A/B separado 20–30 señales/6 meses: +300 USD vs `next_open`, PF ≥1,25, DD ≤1.800, IC90 pareado >0; matar si top-3/W4 >80 %. |

**Ranking de neto medido:** **0,33 mercado (6.429,92) > 0,34 mercado (6.268,62) > 0,33 híbrido (4.406,18) > 0,30 mercado (4.291,10) > 0,34 híbrido (3.748,36) > 0,30 híbrido (3.200,96) > TP3 ejecutable (645,62)**. El #1 estricto en ledger ejecutable es **0,33 híbrido**; el #1 de mercado es **0,33**, condicional a fills. 0,34 no se propone como primaria por el casi empate y la familia; 0,30 no se propone como primaria por W4/ex-W4.

**Presupuesto de validación (mercado):** 742 sesiones solo pagan **0,33−0,382 mercado** (**589/117**). **No pagan** 0,33−0,30 mercado (**2.209/439**) ni TP3 (2.370/471). Por eso 742 (piloto común) es un **pilot de ejecución/futilidad**, no un gate confirmatorio de 0,33 vs 0,30: si el delta de 0,33−0,30 a 742 es <**3.690** (mercado), se para; si lo supera, se compran las **2.209**. **En híbrido, el presupuesto es 455/82 para 0,33−0,382 y 5.002/898 para 0,33−0,30**, con el umbral de **3.130**; 742 es el **33,6 % de 2.209** (mercado) y el **14,8 % de 5.002** (híbrido). Para que 742 bastara en 0,33−0,30 híbrido, el SE tendría que caer de 1.118,76 a ≤431 (61,5 %), algo que la distribución actual no respalda: 36 de 59 señales comunes tienen delta distinto y el neto común aporta +1.376,70.

---

## 4. Descartes explícitos

| Propuesta | Evidencia | Por qué se descarta |
|---|---|---|
| **TP3 (`tp_rr=3,0`)** | `next_open` 3.518,16 aparenta +2.036,54, pero ejecutable **645,62** y OOS **−1.130,34**; 7 no-fills +2.872,54. | La ventaja es fill, no estrategia; no mueve el neto ejecutable de forma sostenible. |
| **Orden límite real 0,33** | Total 7.219,34, pero OOS **97,28** y 2× OOS **49,06**; 98,6 % del total en W1–W4. | Optimización in-sample de la ejecución; no conserva OOS. |
| **`max_sl_ticks` 300 → 200** | −1.468,36; DD +115,44 (peor). | Destruye neto y no mejora DD. |
| **`max_contracts` 8 → 5** | +18,62; p 0,8804. | No mueve la aguja; no es palanca de rentabilidad. |
| **`setup_validity_minutes` 210 → 90** | −2.289,26. | Destruye neto. |
| **`retest_tolerance_ticks` 24 → 12** | −158,88. | Empeora neto y no compensa. |
| **Filtro W4-only / regla de régimen** | No hay una regla medida; W4 es in-sample y 4/9 fills concentran el resultado. | Sería overfit y embellecería el backtest; no hay evidencia forward. Se descarta como propuesta. |
| **Contar no-fills o usar `signal_price`** | 9 no-fills +2.287,86; 7 de 0,33 +2.023,74; TP3 7 +2.872,54. | No son ejecutables; convierten un artefacto de fill en una mejora falsa. |
| **Promocionar 0,33 con el test 0,33−0,382** | N80 **589/117 mercado** (455/82 híbrido); 742 (piloto común) lo paga en ambos brazos. | Es un gate de ejecución contra un baseline roto (−806,24; ex-W4 −3.053,70), no una prueba de edge. |
| **Original como “mejora”** | +670,14 ejecutable, pero OOS **−1.886,74** y all-in OOS **−1.031,24**. | Es el control menos malo, no una ganadora forward. Se usa como baseline, no como propuesta. |

---

## 5. Verificación y no mutación

### 5.1 Diff y cifras

- Diff recalculado desde los dos JSON: **16 filas** (11 cambios + 5 añadidas), sin claves eliminadas.  
- `config_sha256` recalculado con `server.experiments.config_sha256`: viva **`479d9e…`**; original **`87b8b9f1…`**.  
- Agregados recalculados desde los trades: viva 72 / +1.481,62; 63 / −806,24; 9 / +2.287,86; original 38 / +661,44; 37 / +670,14; 1 / −8,70.  
- W4: viva 9 / +2.247,46; fuera 54 / −3.053,70. Original 4 / +2.034,12; fuera 33 / −1.363,98.  
- Concentración: 63 fills HHI 0,0188 / N efectivo 53,1; top-5 29,2 % del GP; sin top-3 ganadores −2.236,08. 9 no-fills top-5 76,7 %; W4 solo 1 / +354,52; fuera +1.933,34.

### 5.2 Evidencia de no mutación

Comandos ejecutados al cierre, sin HTTP, sin DB, sin órdenes y sin reinicio:

```text
$ sha256sum profiles/live_8765/config.json
1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c *profiles/live_8765/config.json

$ netstat -ano | grep -E '127\.0\.0\.1:8765'
  TCP    127.0.0.1:8765         0.0.0.0:0              LISTENING       16016

$ tasklist /FI "PID eq 16016"
python.exe                   16016 Console                    1      4,868 K
```

El hash es el mismo de la captura; el PID 16016 sigue escuchando. No se escribió la config, no se reinició el proceso y no se enviaron órdenes. `git status` muestra `M` en `profiles/live_8765/config.json` porque la config viva difiere de HEAD; **no es una escritura de esta pasada**. Este cierre solo añade este informe; el informe de propuestas de la pasada anterior ya existía.

---

## 6. Límites

- **In-sample:** W1–W6 se usaron para seleccionar la vecindad; W5/W6 no es un holdout limpio. No hay forward ni live.  
- **Original derivada:** +670,14 es un ledger homogéneo con `data/bars.csv` adjusted, no una corrida nativa de la original con su feed raw.  
- **Fill model:** el mercado asume fill completo en todas las señales; el híbrido exige toque del nivel. No hay ticks, cola, parciales ni subastas.  
- **W4:** es una ventana in-sample de 63 sesiones; su concentración es un riesgo de régimen, no una validación.  
- **Potencia:** 63 vs 37 ops y p 0,4960; no hay evidencia suficiente para declarar superioridad de la viva ni de la original.  
- **Holdout:** H1 (`2026-07-01 → 2026-10-30`) no se usó.

---

## 7. Cierre

**La viva no es más rentable que la original en el ledger ejecutable:** −806,24 vs +670,14; su +1.481,62 en `next_open` es un artefacto de 9 no-fills (+2.287,86). **W4 domina el resultado de los fills** (+2.247,46 en 9 fills; −3.053,70 fuera), y los no-fills son un colchón de papel concentrado, no una prueba de robustez.

**Mejor propuesta medida:** **0,33 + mercado en `next_open`** (6.429,92 mercado / 4.406,18 híbrido; +5.212,42 vs viva ejecutable), con **0,34** como robustez casi empatada y **0,30** como control/fallback. **TP3, límite real, SL/contratos/validez/retest y un filtro W4-only se descartan.** No se toca la config ni el 8765: hash `1b981d…f81c` y PID 16016 en `127.0.0.1:8765`.
