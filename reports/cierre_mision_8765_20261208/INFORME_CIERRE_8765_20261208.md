# Cierre de misión 8765 — configuración manual vs original y mejoras

**Fecha:** 2026-12-08 · **Proceso:** PID **16016**, `127.0.0.1:8765`, modo `paper`, motor `stopped` · **Naturaleza:** lectura y análisis; no se reinició el bot, no se ejecutó forward/live y no se modificó la configuración.

## 0. Veredicto

**La configuración manual no supera a la original de forma demostrable.**

En la comparación same-series, mismo fill `next_open` y mismos costes, la manual hace **72 operaciones** y deja **+1,481.12 USD**; la original hace **38** y deja **+658.94 USD**. El delta de neto es **+822.18 USD**, pero viene de **+34 operaciones más**: la esperanza solo sube **+3.23 USD/op**. El IC95% de esa diferencia es **[-109.41; +115.17] USD/op**, que incluye cero. El DD es **+86.64 USD peor** y las fees **+84.32 USD mayores**.

No hay base para afirmar que la manual sea mejor; tampoco para revertirla por este resultado. La ventaja agregada es cobertura de señales, no una ventaja de ejecución demostrada. **No se promueve ningún cambio a la config viva.**

El PnL nativo del 8765 (**+4,883.88 USD**, `signal_price`) no es comparable: el propio artefacto mide un sesgo de **+3,069.04 USD** frente a `next_open`. No se usa para el veredicto.

## 1. Qué está corriendo y qué se compara

| Hecho | Valor | Prueba |
|---|---|---|
| Proceso | PID **16016**, arranque **2026-11-25 17:16:56**, `uvicorn server.main:app --host 127.0.0.1 --port 8765` | `GET /api/health`, `GET /api/status`; captura `api_status_20261208.json` |
| Estado | `stopped` · `paper` · sin posición · sin órdenes | `api_status_20261208.json` |
| Config efectiva | `profiles/live_8765/config.json` · SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | archivo + `GET /api/config` (settings canónico igual: **True**) |
| Baseline sellada | `docs/protocolo_backtest.lock.json` · SHA-256 **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`** | lock; settings canónico `09dc05923d81a1d61bead548d274fe6a9cecbf37f6e37473904c0603b1bdef99` |
| Baseline materializada | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` · SHA-256 **`fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49`** | materialización read-only del lock |
| Copia manual del run | `research-kit/estudios/8765_vs_original_20261206/configs/manual.json` · SHA-256 **`04df7bfaabb650b577b9e9cfbfb5377f1ae7a7697ec28d9ca4ccaf461fb29d4f`** | canónico igual al archivo vivo: **True** |
| Copia original del run | `research-kit/estudios/8765_vs_original_20261206/configs/original.json` · SHA-256 **`7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a`** | original efectiva del run |

La baseline **no** es la config viva: el hash `1b981d…` es la manual. La original establecida es el lock `55d898…` y su materialización `fc6453…`; comparar `1b981d` contra sí misma daría un diff vacío.

## 2. Diff exacto, campo a campo

Método: `Settings.model_dump()` sobre el archivo vivo y la materialización canónica de la original; después `flatten` y comparación de valores. Son **11 campos cambiados**. No se infiere ningún valor: los ausentes se listan aparte.

**L** = `profiles/live_8765/config.json` (`1b981d…`). **O** = `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` (`fc6453…`). **K** = `docs/protocolo_backtest.lock.json` (`55d898…`).

| Campo | Original (baseline) | Manual (viva) | Clase | Normalizado en el run | Prueba |
|---|---|---|---|---|---|
| `execution.fill_model` | `next_open` | `signal_price` | ejecución / fill | sí: next_open en ambos brazos | L / O / K |
| `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | `data/bars.csv` | feed / dataset | sí: misma serie del kit | L / O / K |
| `feed.replay_speed` | `2.5` | `8` | feed / reloj (inerte en PnL) | no aplica: no cambia PnL | L / O / K |
| `feed.series_mode` | `raw` | `adjusted` | feed / serie | sí: adjusted en ambos | L / O / K |
| `risk.max_contracts` | `5` | `8` | riesgo / sizing | no: es parte de la comparación | L / O / K |
| `risk.max_sl_ticks` | `200` | `300` | riesgo / stop | no: es parte de la comparación | L / O / K |
| `strategy.entry_reference` | `or_mid` | `or_retracement` | estrategia / entrada | no: es parte de la comparación | L / O / K |
| `strategy.entry_trigger` | `close` | `touch` | estrategia / entrada | no: es parte de la comparación | L / O / K |
| `strategy.retest_tolerance_ticks` | `12` | `24` | estrategia / selección | no: es parte de la comparación | L / O / K |
| `strategy.setup_validity_minutes` | `150` | `210` | estrategia / selección | no: es parte de la comparación | L / O / K |
| `strategy.tp_rr` | `3` | `2` | estrategia / salida | no: es parte de la comparación | L / O / K |

### 2.1 Campos que no cambian pero importan

| Campo | Manual | Original | Nota |
|---|---|---|---|
| `strategy.or_retracement_pct` | 0.382 | 0.382 | presente en ambos; 0.382; en la original es inerte porque entry_reference=or_mid |
| `risk.min_stop_or_ratio` | 0 | 0 | presente en ambos; 0.0; no es 0.25 |
| `risk.entry_exclusion_start` |  |  | presente en ambos; cadena vacía; desactivado |
| `risk.entry_exclusion_end` |  |  | presente en ambos; cadena vacía; desactivado |
| `feed.forward_window` | false | false | ausente del archivo vivo; default false; no es un override manual |
| `risk.size_at_fill` | false | false | ausente de ambos archivos; default false; no es un override manual |

### 2.2 Campos ausentes de los archivos

- **En el archivo vivo:** `feed.forward_window`, `risk.size_at_fill`. Son defaults del motor (`feed.forward_window=false`, `risk.size_at_fill=false`); no son overrides manuales.
- **En la materialización original:** `risk.size_at_fill`. Es el default `risk.size_at_fill=false`; no es un campo manual.
- **En el lock sellado:** `feed.forward_window`, `risk.entry_exclusion_end`, `risk.entry_exclusion_start`, `risk.min_stop_or_ratio`, `risk.size_at_fill`, `strategy.or_retracement_pct`, `strategy.retest_depth`. El lock es un subconjunto; la materialización canónica añade esos defaults. No hay ninguna diferencia efectiva entre lock y canónica tras aplicar defaults: **True**.

**Ningún campo manual falta del archivo vivo.** Los 11 campos del diff y los 2 que se querían comprobar (`strategy.or_retracement_pct` y `risk.min_stop_or_ratio`) están presentes: 13/13. En particular, `strategy.or_retracement_pct=0.382` está presente y activo en la manual; `risk.min_stop_or_ratio=0.0` está presente y **no** es 0.25.

### 2.3 Hashes de los archivos

| Rol | Ruta | SHA-256 |
|---|---|---|
| live_config | `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| api_config_snapshot | `reports/cierre_mision_8765_20261208/api_config_20261208.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| api_status_snapshot | `reports/cierre_mision_8765_20261208/api_status_20261208.json` | `8dc8c19fa788ebe1d0ef466a3bb2a04639cc6e75c859dc0e4a14ecd0422cbdb4` |
| baseline_lock | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| baseline_canonical | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | `fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49` |
| manual_study_copy | `research-kit/estudios/8765_vs_original_20261206/configs/manual.json` | `04df7bfaabb650b577b9e9cfbfb5377f1ae7a7697ec28d9ca4ccaf461fb29d4f` |
| original_study_copy | `research-kit/estudios/8765_vs_original_20261206/configs/original.json` | `7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a` |
| results | `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z/RESULTS.json` | `edc0aa6acde1e5ece9068615b65b14fa563c035e744eebc5d8a89459330c196a` |
| trades_manual | `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z/TRADES_manual.csv` | `f9d8a20614a356bc8e90f63cd15f0231e01dac76038d56852a199d1313bbcd51` |
| trades_original | `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z/TRADES_original.csv` | `8207f83791f0513cd68a62768e568610dc290eb8c9d0c28cfeab492cd9d52732` |
| dataset | `research-kit/Data_Hist_MNQ/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |
| raw_comparison | `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json` | `b08eea03174ecbfa50cf1a820cf1efed3565161d1b9acea795fea39392a41243` |
| raw_report | `reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md` | `57ba210e8456cd419a9abbf7203b6871b68627fb00cd77e6444eae5763b8b5a7` |
| tables | `reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md` | `9e785491eff6cff4865b3bd1d20337aa2f6f6ac4bd1a1726662f12d93efccd7a` |
| cost2x | `reports/coste2x_original_retr33_20261204/analisis_coste2x_20261204.json` | `8dc81ac4aaa9d53c6891aab2b1c4568c30b9cf085e05baeba0d532c9fe4f3a94` |
| veredicto_config | `reports/autoloop/VEREDICTO_CONFIG_8765_20261205.md` | `bc4dbdf6d6b1d345e1a4fd43bdc11483b1aeb7628f30f83508571beacb841150` |
| addendum_fills | `var/bot8765_dd_study/ADDENDUM_TICK_NOFILL_TP3_2X_20261206.md` | `f595251bfacceb80223adfb897739e91882a03235666f44185004ef3329c1d3e` |
| cierre_rentabilidad_20261203 | `reports/cierre_rentabilidad_8765_20261203/INFORME_CIERRE_RENTABILIDAD_8765_20261203.md` | `9fe7b081e9c8397d1628a6ada2e1b7048c9303319051d83416d5856e979b8342` |

**Nota de la copia original del run:** `original_study_copy` no es byte-idéntica a la canónica: cambia `feed.csv_path` a `data/bars.csv`, `feed.series_mode` a `adjusted`, `feed.replay_speed` a `4.5` y escribe `risk.size_at_fill=false`. El harness normaliza feed/fill; no cambia la comparación económica. La canónica es la referencia del diff.

## 3. Rentabilidad de la misma estrategia y período

**Muestra:** 362 sesiones, **2025-01-10 → 2026-06-30**, W1–W6; dataset `bars_mnq_nq_es_1m_roll_adjusted.csv` (`1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f`); **misma base ORB+SMT, mismas ventanas, mismo fill y mismos costes**; lo que cambia entre brazos son los 11 parámetros del diff. **Fill `next_open` en ambos**; comisión 0,62/lado y 1 tick de slippage; capital 25.000 USD; H1 no usado.

| Métrica | Manual 8/300/210/24 TP2 | Original 5/200/150/12 TP3 | Delta |
|---|---:|---:|---:|
| Operaciones | 72 | 38 | +34 |
| Neto USD | +1,481.12 | +658.94 | +822.18 |
| Retorno acumulado | 5.92% | 2.64% | +3.29 pp |
| Expectancy USD/op | +20.57 | +17.34 | +3.23 |
| DD máximo USD | 2,054.46 | 1,967.82 | +86.64 |
| DD máximo % | 7.78% | 7.14% | +0.64 pp |
| Profit factor | 1.17 | 1.13 | +0.04 |
| Win rate | 47.22% | 31.58% | +15.64 pp |
| Fees USD | 262.88 | 178.56 | +84.32 |
| Contratos totales | 212 | 144 | +68 |
| W4 USD | +2,601.98 | +2,034.12 | +567.86 |
| Ex-W4 USD | -1,120.86 | -1,375.18 | +254.32 |
| OOS W5+W6 USD | -666.50 | -1,895.44 | +1,228.94 |
| Bloques positivos | 3/6 | 3/6 | — |

**Intervalo de confianza del delta:** bootstrap por bloques de 20 operaciones, 10.000 remuestreos, semillas 20261206/20261214: **[-109.41; +115.17] USD/op**. Incluye cero. Las esperanzas individuales son **[-26.90; +64.11]** (manual) y **[-89.35; +114.25]** (original). El artefacto raw reporta p **0,7266** con bootstrap diario de neto.

El artefacto raw corrobora la dirección: **+1,481.62** vs **+661.44**, delta **+820.18**, con IC95% de neto **[-3,646.70; +5,451.06]** y p **0.7266**.

**Reconciliación kit vs raw común:** no difieren solo en el neto; también cambian OOS y ex-W4. La diferencia es de normalización de feed/serie, no de estrategia, y no mueve el veredicto.

| Métrica | Kit ajustado | Raw común | Δ (raw−kit) |
|---|---:|---:|---:|
| Neto manual | +1.481,12 | +1.481,62 | +0,50 |
| OOS manual (W5+W6) | −666,50 | −668,00 | −1,50 |
| Ex-W4 manual | −1.120,86 | −1.120,36 | +0,50 |
| Neto original | +658,94 | +661,44 | +2,50 |
| OOS original (W5+W6) | −1.895,44 | −1.895,44 | 0,00 |
| Ex-W4 original | −1.375,18 | −1.372,68 | +2,50 |

**Lo que no se usa:** el PnL nativo `signal_price` (**+4,550.66**; API **+4,883.88**) no es comparable y no se usa. El antiguo ledger “9 no-fills / −806,24” está **invalidado** por el clasificador de `entry_ts`; el clasificador vigente, armado en `trigger_ts`, da **0 no-fills** y reproduce los 72/38. No se usa el número invalidado.

**Veredicto:** la manual gana **+822.18 USD** en el punto estimado, pero la diferencia de esperanza **no es distinguible de cero**; ambos brazos tienen OOS negativo (**-666.50** y **-1,895.44**) y ambos dependen de W4 (ex-W4 **-1,120.86** y **-1,375.18**). **No hay superioridad demostrada.**

## 4. Mejoras a la estrategia del 8765, ordenadas por rentabilidad esperada

Regla: un delta bruto in-sample no es una mejora ejecutable ni una promoción. Primero se separa el ledger bruto del ejecutable; después se rankea solo lo que sobrevive a la cobertura. La config viva no se toca.

### 4.1 Candidata #1: `or_retracement_pct` 0,382 → 0,33

- **Qué cambia:** el retroceso de entrada de 0,382 a 0,33, manteniendo el resto de la config. Se mide con **fill `next_open`** (orden a mercado), no con `signal_price`.
- **Por qué debería subir el neto:** entra antes en el retroceso del OR, lo que cambia la selección y el precio de entrada; en la muestra, el neto pasa de **+1.481,62** a **+6.429,92 USD** (**+4.948,30**), con PF 1,96 y DD 1.438,12.
- **Evidencia vigente:** `resultados_comparacion.json` → `variants.retr33`; 72 ops; **0 no-fills con `trigger_ts`**; OOS **+509,28**; W4 **64,35%**; ex-W4 **+2.292,08**; 5/6 bloques. Bootstrap vs viva: **+4.948,30**, IC95% **[+1.946,41; +8.144,61]**, p **0,0002**; vs original: **+5.768,48**, IC95% **[+972,55; +10.678,09]**, p **0,02**.
- **Reconciliación obligatoria de fills:** el proyecto conserva un haircut anterior de **7/72 `never_fillable_before_exit`**, que suma **+2.023,74** y deja **65 ops, +4.406,18, PF 1,6575, DD 1.724,38, W4 85,86%**. Ese haircut se retiró al corregir el clasificador a `trigger_ts` (0 no-fills); **no es el resultado primario**, pero se reporta: si se desconfía de `trigger_ts`, la candidata **falla W4 (85,86% >70%)**. El all-in es **+3.908,68**.
- **Coste/riesgo:** cambio de un parámetro (bajo coste), pero **alto riesgo de selección in-sample**; OOS no es un holdout limpio; el 2× ya falla G9 (4/6; W6 −37,14). **No es una promoción.**
- **Kill/reversión:** el 2× actual ya falla G9; solo un **forward 2× nuevo, pre-registrado, que pase G9 y W4 ≤70%** puede revivirla. Si no, volver a 0,382 y archivar. **0,34** es alternativa de robustez (OOS +543,30, W4 55,28%, ex-W4 +2.803,34, pero 4/6 bloques), no una segunda promoción.

### 4.2 Ranking de mejoras medidas

**NO-GO histórico:** la única mejora que sobrevive como candidata es 0,33; no se promociona (2× falla G9 y el caso conservador falla W4). Solo un forward 2× nuevo puede revivirla. No hay un #2 que sobreviva a la regla de cobertura: `min_stop` y `5 contratos` pasan a filtros/controles no rankeados (4.4), y TP3 se rechaza por su ledger ejecutable (4.3).

| # | Mejora | Ops | Neto | Δ neto | OOS | W4/neto | DD | Δ DD | IC95% Δ esperanza | Bloques |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | `or_retracement_pct` 0,382 → 0,33 | 72 | +6.429,92 | +4.948,30 | +509,28 | 64,35% | 1.438,12 | −616,34 | [+1.946,41; +8.144,61] | 5/6 |

La ficha completa de 0,33 está en 4.1; no se duplica aquí. `Neto` es absoluto; Δ DD negativo = menos drawdown; W4/neto es concentración (gate ≤70%).

### 4.3 TP3: bruto vs ejecutable — rechazada, no rankeada

| Ledger | Ops | Neto | Δ vs manual | OOS | DD | W4/neto | No-fills |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bruto común (`next_open`) | 72 | +3.518,16 | +2.036,54 | +1,00 | 1.756,52 | 73,66% | 7/72 |
| Ejecutable común | 65 | **+645,62** | **−836,00** | **−1.130,34** | **2.487,12** | — | 7 excluidos (+2.872,54) |

El +2.036,54 es bruto común y no sobrevive a los 7/72 no-fills: el ejecutable queda **por debajo de la manual** (+645,62 vs +1.481,62; **−836,00**), con **DD 2.487,12** y **OOS −1.130,34**. Se rechaza; no es un #2 defendible. **Reapertura:** solo un forward ejecutable con OOS >0 y DD <2.000; no cambiar la config por esta evidencia. Fuentes: `reports/autoloop/VEREDICTO_CONFIG_8765_20261205.md`, `var/bot8765_dd_study/ADDENDUM_TICK_NOFILL_TP3_2X_20261206.md` y `reports/cierre_rentabilidad_8765_20261203/INFORME_CIERRE_RENTABILIDAD_8765_20261203.md`.

### 4.4 Filtros y controles no rankeados

No son mejoras de rentabilidad: no compiten con 0,33 porque recortan cobertura o tamaño.

| Cambio | Ops | Neto | Δ neto | OOS | W4/neto | Por qué | Evidencia | Coste/riesgo | Kill |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| `min_stop_or_ratio` 0,0 → 0,25 | 43 | +1.854,58 | +373,46 | −681,66 | 124,23% | Evita stops más ajustados que 0,25 OR. | `TRADES_manual_minstop.csv` + `RESULTS.json` (`edc0…`); **43 ops vs 72** (29 señales menos); 2/6 bloques. | **Filtro de cobertura**, no like-for-like; OOS negativo; sin forward. | OOS ≤0 o <60 ops → volver a 0. |
| `max_contracts` 8 → 5 | 72 | +1.500,24 | +19,12 | −625,76 | 173,44% | No busca edge: recorta tamaño para bajar DD. | `TRADES_manual_c5.csv` + `RESULTS.json`; DD −60,68; IC [−66,53; +69,15]. | **Control de riesgo**, no mejora de rentabilidad; recorta upside. | Si el neto cae y el DD no baja → volver a 8. |

### 4.5 Rechazadas por la evidencia

| Cambio | Ops | Δ neto USD | OOS USD | Δ DD USD | IC95% Δ esperanza | Decisión |
|---|---:|---:|---:|---:|---|---|
| SL 200 ticks (`manual_sl200`) | 48 | −1.468,36 | −501,54 | +115,44 | [−98,51; +39,30] | No aplicar |
| validez 150 + retest 12 (`manual_freq`) | 59 | −2.680,56 | −2.109,12 | +1.067,52 | [−124,79; +7,36] | No aplicar |
| `or_mid` + `close` (`manual_entry`) | 72 | −1.364,56 | −2.075,00 | +492,08 | [−98,57; +53,25] | No aplicar |

También se rechazan: `retr30` (neto +2.809,48 vs viva, OOS +610,04, pero W4/neto 83,56% >70%), la exclusión 12:00–14:00 (neto −538,90 vs viva; OOS −413,56), y `SL 200`/`validez 150` (neto y OOS negativos). No se reabren sin un pre-registro nuevo. **No hay una corrida válida de la exclusión 11:30–13:30**: el dump que la sugería usa `data/config.json` 10/300, no la viva.

### 4.6 Sin evidencia suficiente (no rankeadas)

| Idea | Estado |
|---|---|
| Exclusión horaria 11:30–13:30 | No hay corrida válida sobre la viva; el dump que la sugería usa `data/config.json` 10/300. **Sin evidencia.** |
| Trailing stop / TP parcial | No hay corrida aislada en el proyecto; **no se inventa cifra.** |
| Cambios de SMT (pivote, ventana, tolerancia) | No hay ablación same-series; **sin evidencia.** |
| Sizing dinámico / vol targeting | No hay corrida aislada; **sin evidencia.** |
| Fill limit / parcial | No hay corrida ejecutable en el motor; **sin evidencia.** |

## 5. Verificación de no intervención

- `profiles/live_8765/config.json`: hash **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** antes y después; idéntico. No se escribió.
- Proceso: PID **16016**, `StartTime` **2026-11-25 17:16:56**; no se reinició. `status=stopped`, `mode=paper`, sin posición ni órdenes.
- No hay listeners 8775/8776; la tarea `YEDBot-Forward-Autorun` **no existe**; no se lanzó forward ni live.
- No se abrió la DB del bot para escritura, no se enviaron órdenes y no se tocó H1.
- `git status --porcelain`: **567 → 568** líneas; la única línea nueva es `?? reports/cierre_mision_8765_20261208/`. Al excluir esa carpeta, el diff contra el estado previo es **vacío**: no se modificó ningún otro archivo.
- **Prueba persistida:** `VERIFICACION_CIERRE_8765_20261208.txt`, con timestamp, hash de config, `Get-Process` (PID/StartTime), `netstat`, `schtasks`, `git status` y `sha256sum -c` reales. No se incluye en `SHA256SUMS` para evitar autorreferencia; se puede comprobar con `sha256sum`.
- Los únicos archivos nuevos son los de `reports/cierre_mision_8765_20261208/`: este informe, `EVIDENCIA_CIERRE_8765_20261208.json`, el script de análisis, las capturas read-only de API, el manifiesto SHA256 y la verificación persistida. El resto del árbol conserva sus 567 entradas preexistentes.

## 6. Límites

- La comparación es **in-sample**, sobre 362 sesiones; no es forward ni holdout.
- El fill es `next_open` modelado; no hay ticks, latencia ni fills reales. El `signal_price` nativo no se usa.
- La original se ejecutó sobre la misma serie normalizada, no en su feed raw nativo; la diferencia de feed queda fuera de la comparación.
- La candidata 0,33 se eligió en la misma muestra y su OOS se usó para la vecindad; no es un OOS limpio.
- No se puede afirmar que la manual sea mejor; el IC del delta incluye cero y el OOS de ambos brazos es negativo.
- No se ha implementado ni promovido ninguna mejora; el 8765 queda como estaba.
