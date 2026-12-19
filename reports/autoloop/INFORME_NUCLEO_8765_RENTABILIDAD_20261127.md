> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Valoración de la config manual 8765 frente a la original y mejoras priorizadas

**Fecha:** 2026-11-27 · **Alcance:** 8765 en paper, W1–W6, 362 sesiones (2025-01-10 … 2026-06-30) · **Modo:** solo lectura.
**Restricciones respetadas:** no se reinició ni reconfiguró el 8765, no se escribió en la DB, no se leyó ni modificó H1, no se editó la config, el pre-registro ni ningún artefacto bloqueado. Este informe es nuevo y no sobrescribe ninguno existente.

## 1. Configuración manual realmente observada

### 1.1 Estado de la instancia

| Evidencia | Valor observado |
|---|---|
| Listener | `127.0.0.1:8765`, PID **16016** (`netstat -ano`) |
| `GET /api/status` | `status = "stopped"`, `mode = "paper"`, `instrument = "MNQ"` |
| `GET /api/config` | `settings` idéntico a `profiles/live_8765/config.json` (`api_settings_equal_profile = True`) |
| Hash del perfil | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Datos | `data/bars.csv`, CSV histórico **ajustado**, 362 sesiones, 2025-01-10 09:00 → 2026-06-30 15:59 |
| Feed | `loop_sessions = true`, `replay_speed = 8.0`, sin feed live |
| Ejecución real | `paper`, `live_enabled = false`, `broker = "none"`, `environment = "demo"` |
| `GET /api/stats` | 72 trades, neto **4.883,88**, DD **1.330,82**, PF 1,55, win rate 47,22 %, fees 295,12, avg/trade 67,83 |

**Lectura:** el proceso está vivo, pero el motor está **detenido** (`stopped`) y reproduce un CSV histórico en paper. No hay operación en vivo ni feed de mercado. La “config que corre ahora” es la servida por la instancia y coincide byte a byte con el perfil; el agregado de la DB es el resultado final de la pasada paper, no una señal forward.

> R3 capturó un snapshot en ejecución el 2025-02-28 (12 trades, equity 26.902,18); el estado actual es `stopped` y el agregado final de la DB es 72 trades / 4.883,88. El snapshot no se usa como estado actual.

### 1.2 Parámetros efectivos

| Bloque | Manual 8765 (observada) |
|---|---|
| Instrumento | MNQ; referencia NQ; comparación ES |
| ORB | 09:00–10:00 ET; ancho máximo 1,2 % |
| SMT | Activo; pivot 5, ventana 60 min, tolerancia 8 ticks, min break 2, validez 120 min, recovery |
| Entrada | `or_retracement` 0,382; disparo `touch`; validez 210 min; retest 24 ticks; close breakout + recovery; sin reentry |
| Salida | TP 2R; SL estructural (depth 3, buffer 4 ticks, ATR 14×1,2); min range 10 ticks; breakout buffer 2 |
| Riesgo | Capital 25.000; 1 % por trade; máx. 8 contratos; SL máx. 300 ticks; pérdida diaria 3 % (~750); máx. 3 trades/día; 1 concurrente; `min_stop_or_ratio = 0`; ventana 09:00–15:30; cierre 15:55; cooldown 5 min |
| Costes | Comisión 0,62/lado; slippage 1 tick; max slippage 4 ticks; partial fills desactivados |
| Fill | `signal_price` |

### 1.3 Diff parámetro por parámetro frente a la original

La original canónica es `profiles/backtest_real/config.json` (SHA-256 `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`) con el parche de frecuencia **150/12** aplicado en memoria; el fichero físico conserva 210/24. El diff de R3 (`live_manual_vs_original_20261126.json#config_diff_manual_live_vs_original`) contiene exactamente estas 9 claves:

| Parámetro | Manual 8765 | Original | Diferencia |
|---|---|---|---|
| `execution.fill_model` | `signal_price` | `next_open` | **Sí** |
| `feed.replay_speed` | 8,0 | 4,5 | **Sí** (solo replay) |
| `risk.max_contracts` | 8 | 5 | **Sí** |
| `risk.max_sl_ticks` | 300 | 200 | **Sí** |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | **Sí** |
| `strategy.entry_trigger` | `touch` | `close` | **Sí** |
| `strategy.retest_tolerance_ticks` | 24 | 12 | **Sí** |
| `strategy.setup_validity_minutes` | 210 | 150 | **Sí** |
| `strategy.tp_rr` | 2,0 | 3,0 | **Sí** |

**Sin cambios:** `mode=paper`, `live_enabled=false`, instrumento/referencias, ORB 09:00–10:00 y ancho 1,2 %, SMT, `risk_per_trade_pct=1,0`, `max_trades_per_day=3`, `max_concurrent_positions=1`, `max_daily_loss_pct=3,0`, `min_stop_or_ratio=0,0`, ventana 09:00–15:30, cierre 15:55, cooldown 5, comisión 0,62/lado y slippage 1 tick. El original usa 5 contratos, SL 200, TP 3, `or_mid`/`close`, 150/12 y `next_open`.

## 2. Comparación de rentabilidad sobre la misma base

### 2.1 Base comparable

La comparación R3 (`live_manual_vs_original_20261126.json`) usa **las mismas 362 sesiones W1–W6**, el mismo `data/bars.csv` (SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`), capital 25.000, coste 1× (0,62/lado + 1 tick) y las mismas métricas. `holdout_used = false`; no se usó H1. El bruto es neto de fees; el slippage modelado ya está incorporado y no se suma otra vez.

| Variante | Trades | Win rate | PnL neto | Expectancy/op | DD | Fees | PF |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Original** 5/200/150/12, TP3, `or_mid`/`close`, `next_open` | 38 | **31,58 %** | **661,44** | **17,41** | **1.967,82** | **178,56** | **1,13** |
| **Manual `next_open`** (fill comparable) | 72 | **47,22 %** | **1.481,62** | **20,58** | **2.054,46** | **262,88** | **1,17** |
| **Manual `signal_price`** (harness) | 72 | 47,22 % | **4.550,66** | **63,20** | **1.330,82** | **267,84** | **1,58** |
| **Manual DB** (paper observado) | 72 | 47,22 % | **4.883,88** | **67,83** | **1.330,82** | **295,12** | **1,55** |

### 2.2 Deltas citados

| Métrica | Manual `next_open` − original | Manual `signal_price` − original |
|---|---:|---:|
| Trades | **+34** | +34 |
| Win rate | **+15,64 pp** | +15,64 pp |
| PnL neto | **+820,18** | +3.889,22 (fill mixto; no limpio) |
| Expectancy/op | **+3,17** | +45,79 (fill mixto) |
| Max DD | **+86,64** (peor) | −637,00 (mejor) |
| Fees | **+84,32** | — |
| PF | **+0,04** | +0,45 |

Fuente de los deltas: `valoracion_manual_vs_original_20261127.json#deltas.manual_next_open_minus_original` y `#deltas.manual_signal_price_minus_original`. El `+3.889,22` no es una comparación limpia: mezcla el `signal_price` de la manual con el `next_open` de la original. Bajo el mismo fill, el edge de señal es **+3.134,72** y el de `next_open` es **+820,18**; la mezcla sobreestima **754,50**. El **+820,18 es el número limpio**.

### 2.3 Qué es observado y qué es inferencia

| Bloque | Qué representa | Cifras |
|---|---|---|
| **DB paper observada** | Pasada paper continua de la manual, con sizing sobre equity y fill `signal_price`. Es lo que reporta `/api/stats`, pero **no es la misma contabilidad que la original** | 72 / **4.883,88** / DD **1.330,82** / fees 295,12 / avg 67,83 |
| **Harness original** | Baseline canónico, misma ventana y coste, `next_open` | 38 / **661,44** / DD **1.967,82** / fees 178,56 / expectancy 17,41 |
| **Harness manual `signal_price`** | Misma config de la manual, 25.000 reiniciados por ventana; techo contable | 72 / **4.550,66** / DD **1.330,82** / fees 267,84 / expectancy 63,20 |
| **Harness manual `next_open`** | Misma config y mismo ledger de 72 señales, repreciado al fill de la original; **inferencia de ejecutabilidad**, no fill real | 72 / **1.481,62** / DD **2.054,46** / fees 262,88 / expectancy 20,58 |

- La DB **4.883,88** y el harness `signal_price` **4.550,66** comparten 72 trades y DD 1.330,82; la diferencia **+333,22** es sizing/equity, no fills (`fill_audit_8765_20261126.json#reconciliation`).
- El **4.883,88** no es rentabilidad ejecutable: **9 trades nunca ejecutables** aportan **4.028,88** (82,5 % del panel); el modelo `signal_price` explica **3.069,04 de 3.889,22** (79 %). La mayor parte del neto del panel es contabilidad de fill.
- La comparación limpia es `next_open` vs `next_open`: **+820,18**, con **+86,64 de DD peor**. El DB y el `signal_price` no se usan para el veredicto.
- La muestra es pequeña para inferencia: 38/72 trades, 13/17 operaciones OOS, 362 sesiones con mayoría sin operación. Los IC documentados son anchos; la parte observada es el PnL histórico, la parte inferencial es el edge forward.

### 2.4 IS/OOS

| Régimen | Original | Manual `next_open` |
|---|---:|---:|
| IS W1–W4: ops / neto / PF | 25 / **2.556,88** / 1,92 | 55 / **2.149,62** / 1,33 |
| OOS W5–W6: ops / neto / PF | 13 / **−1.895,44** / 0,14 | 17 / **−668,00** / 0,71 |
| OOS DD | 1.967,82 | 983,04 |

**Ambas pierden fuera de muestra.** La manual pierde menos OOS (delta **+1.227,44**), pero no tiene OOS positivo. No hay evidencia de una ventaja forward.

## 3. Veredicto

### **Indistinguible.**

La manual **no demuestra** que mejore a la original; tampoco está demostrado que empeore. El punto estimado con `next_open` es favorable en neto (**+820,18**, **+3,17/op**, **+15,64 pp** de win rate, PF **+0,04**), pero:

- el **DD es 86,64 peor** (**2.054,46** vs **1.967,82**) y supera el gate de 2.000;
- el **OOS es negativo** en ambas (**−668,00** vs **−1.895,44**);
- el IC por sesiones es **`[−3.695,94; +5.247,44]`**, con **p unilateral 0,3644** y bilateral derivado **0,7288**: incluye cero;
- el IC antiguo de **6 ventanas** es **`[−1.865,60; +3.018,68]`**, **p bilateral 0,501**, **n=6**; es una **sensibilidad histórica entre ventanas**, no el IC del forward. Su ancho menor y su p menor no son evidencia más fuerte: no capturan la varianza dentro de las ventanas;
- el N80 para L−C es **27.071,7 sesiones** y el MDE80 a 742 es **10.154,53**: el forward de 742 no tiene potencia para separar +820,18 del ruido;
- el **4.883,88** y el **4.550,66** son contabilidad/fill, no una mejora demostrada.

**Conclusión operativa:** **NO PROMOVER**; mantener paper y no tocar la config del 8765. La manual no es una mejora demostrada ni una degradación demostrada: es indistinguible con esta muestra.

## 4. Mejoras priorizadas por rentabilidad

Orden por efecto medido **en su propia base**; no son aditivas y las bases no son intercambiables.

| Prioridad | Cambio concreto | Evidencia | Efecto esperado | Riesgo / coste | ¿Testeable ahora? |
|---:|---|---|---|---|---|
| **1** | **`retr30`**: `strategy.or_retracement_pct` **0,382 → 0,30**; nada más | 68 ops, **4.291,10**, PF 1,67, DD **1.683,42**, OOS **+610,04**; 2× 3.951,70, DD 1.750,84, OOS +546,58; Δ vs manual `next_open` **+2.809,48**, DD **−371,04**; p **0,1396**, IC95 % `[−962,15; 6.526,19]` | **+2.809,48** a 1×; única de 32 con OOS > 0 y DD < 2.000 | Selección entre 32 variantes; p=0,1396 e IC incluye cero; OOS de solo 12 ops; W3 −1.354,60 y W4 3.585,78 (concentración); N80 **1.286,5** sesiones; 742 insuficiente (MDE 7.582,81) | **Sí, ya medida**; **no adoptar**; un forward nuevo sería necesario para promover |
| **2** | **`p1_reset`**: `max_contracts` 8→5; `max_sl_ticks` 300→200; `tp_rr` 2→3; `entry_reference` `or_retracement`→`or_mid`; `entry_trigger` `touch`→`close`; mantener 210/24 | 46 ops, **1.992,26**, PF 1,37, DD **1.947,82**, OOS **−1.875,44**; Δ vs manual `next_open` **+510,64**, DD −106,64; 2× DD **2.044,14** | +510,64 en la muestra completa, pero **OOS negativo**; no es una mejora de rentabilidad | Bundle de 5 cambios; 2× incumple DD 2.000; W5/W6 negativas; no aísla el componente | **Sí, ya medida**; **no promover**; no justifica un forward |
| **3** | **`validity_240`**: `strategy.setup_validity_minutes` **210 → 240** | Evidencia 150→240 sobre la original: 51 ops, **1.695,96**, DD **1.583,44**, Δ vs original **+1.034,52**, DD −384,38; W4 2.034,12; ex-W4 −338,16; W5 −1.036,52; W6 −392,62 | +1.034,52 vs original, pero **no medido 210→240 en la viva**; W4 concentra el neto | Tier C; concentración; W5/W6 negativas; la evidencia es de la original, no de la manual | **No con los datos actuales**; requiere medir 210→240 y un forward nuevo para promover |

**Nota sobre `excl_1130`:** el cambio `entry_exclusion_start='11:30'` / `entry_exclusion_end='12:30'` tiene un efecto puntual de **+1.381,12** (1×) y +1.577,24 (2×), pero **p=0,4268**, N80 **4.600** y 742 insuficiente (MDE 7.048,37); está **descartado**. Se cita por su tamaño, no como propuesta.

**Lectura:** `retr30` es la única candidata con OOS positivo y DD < 2.000, pero no pasa ruido ni potencia; `p1_reset` es un control de riesgo con OOS negativo; `validity_240` es un piloto de cobertura, no una mejora de rentabilidad demostrada. **Ninguna se adopta con 362 sesiones.** No se toca la config viva.

## 5. Artefactos, hashes y verificación

| Artefacto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/fill_audit_live_metrics_20261126.json` | `1312681438bdb6a883a84adef58a93baee348d1cccc80afd0e35e680b4dd0f52` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` |
| `reports/autoloop/valoracion_manual_vs_original_20261127.json` | `49ccd389938c555fc575af92b471fe656ad5958711c0c3a7d759da48ecd4f5fb` |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` | `f5723b4b913e285d063647f3286b549f07aaad09dde7bc872331a3b15367486c` |
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` | `ea3c4ceedb676fb36142b45818e9828d37cec14a094e6ac8fa9ba9a5a485d09d` |
| `logs/current_next_open_significance_20261126.json` | `fe0986222863c2f8bb28974f8965b3708bf00761672c8866079e695505986fd9` |

**Verificación:** el listener sigue en PID 16016; `/api/config.settings` sigue siendo idéntico al perfil; `/api/status` sigue `stopped`; `/api/stats` sigue 72/4.883,88/1.330,82; la DB conserva `4b56cb4e…`; los hashes de R3, auditoría, power, valoración, pre-registro y lock coinciden con los valores anteriores. **H1 no se leyó ni se modificó**; no se sobrescribió ningún artefacto existente ni se escribió en config o DB; no se hizo commit. El único archivo nuevo es este informe.

## 6. Reproducibilidad

- Config viva: `GET http://127.0.0.1:8765/api/config`, `/api/status`, `/api/stats`; perfil `profiles/live_8765/config.json`.
- Comparación: `reports/autoloop/live_manual_vs_original_20261126.json#aggregate` y `#config_diff_manual_live_vs_original`.
- Deltas: `reports/autoloop/valoracion_manual_vs_original_20261127.json#deltas`.
- Fills: `reports/autoloop/fill_audit_live_metrics_20261126.json#comparable_fill` y `reports/autoloop/fill_audit_8765_20261126.json#significance_reference`.
- Potencia e IC: `reports/autoloop/power_forward_3brazos_20261126.json#contrasts.L_minus_C` y `#legacy_ic_reconciliation`; método del IC antiguo: `reports/autoloop/RECONSTRUCCION_IC_ANTIGUO_LC_20261127.md`.
- Mejoras: `reports/autoloop/valoracion_manual_vs_original_20261127.json#improvements` y `#discarded`.
