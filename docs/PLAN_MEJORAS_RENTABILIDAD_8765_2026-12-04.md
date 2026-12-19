# Plan de mejoras de rentabilidad — 8765

**Fecha:** 2026-12-04
**Naturaleza:** consolidación de mediciones y una medición reproducible nueva. No se escribió configuración, no se abrió la DB, no se hizo HTTP al 8765, no se enviaron órdenes, no se reinició ni paró el proceso y no se abrió el holdout H1. El barrido de §5 se ejecutó sobre el snapshot congelado de la config viva, en memoria y con barras locales; es el único backtest de este turno.
**Línea base:** config viva del 8765, `profiles/live_8765/config.json`, 8 contratos / SL 300 / validez 210 / retest 24 / retracement 0,382 / TP 2R / `signal_price`. Hash de archivo **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; canónico **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`**.
**Control:** original canónica `docs/protocolo_backtest.lock.json#settings`, 5 / 200 / 150 / 12 / `or_mid` / `close` / TP 3R / `next_open`.

---

> **Corrección 2026-12-04:** este documento usa el clasificador de fills armado en `entry_ts`. El “9 no-fills”, `−806,24`, `+670,14` ejecutable y `p 0,4960` quedaron invalidados al armar el toque en `trigger_ts`: 0 no-fills, viva `+1.481,62`, original `+661,44`, `p 0,7266`; 0,33 corregido es `6.429,92`, W4 `64,35 %`, ex-W4 `+2.292,08`, OOS `+509,28`. Ver [`INFORME_COMPARACION.md`](../reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md) y [`VEREDICTO_RENTABILIDAD_8765_2026-12-04.md`](VEREDICTO_RENTABILIDAD_8765_2026-12-04.md). La Gate 2 anterior queda invalidada; hace falta un pre-registro nuevo.

## 0. Recomendación única

**No cambiar la config viva. La única mejora que supera a la viva en ledger ejecutable y en OOS es `or_retracement_pct = 0,33` en el ledger híbrido (4.406,18 / OOS 509,28 frente a −806,24 / −1.455,84), y no se promueve: falla el gate de concentración (W4 = 85,86 % > 70 %), no se separa de 0,30 ni de 0,34 (p 0,2754 / 0,4750) y no tiene forward. Se recomienda prepararla como candidata única de un forward pre-registrado, con los gates de §6.2, sin tocar el 8765.**

---

## 1. Marco de medición

### 1.1 Definiciones

| Término | Definición operativa |
|---|---|
| **Ledger ejecutable** | P&L `next_open` de las señales cuyo nivel `signal_entry` fue tocado entre `entry_ts` y la salida; se excluyen las `never_fillable_before_exit`. |
| **No-fill** | Señal cuyo nivel nunca fue tocado en esa ventana; su P&L es contable, no ejecutable. |
| **OOS** | W5 + W6, `2026-01-01 → 2026-06-30`. Se usó para elegir la vecindad 0,28–0,34; no es un holdout limpio. |
| **Delta de ledger** | Neto ejecutable de la variante menos neto ejecutable de la viva (−806,24). |
| **Delta OOS** | OOS ejecutable de la variante menos OOS ejecutable de la viva (−1.455,84). |
| **Stop-first** | `ExecutionEngine` con `ambiguous_bar = stop_loss_first` (`server/backtest.py:732`): si stop y target caben en la misma vela, se ejecuta el stop. |
| **Barras** | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv`, filtradas a `symbol == MNQ` (el archivo mezcla MNQ, NQ y ES). |

### 1.2 Línea base y control

| Métrica | Viva 8765 | Original canónica | Delta |
|---|---:|---:|---:|
| `next_open` ops / neto | 72 / +1.481,62 | 38 / +661,44 | +34 / +820,18 |
| No-fills ops / P&L `next_open` | 9 / +2.287,86 | 1 / −8,70 | — |
| **Ejecutable ops / neto** | **63 / −806,24** | **37 / +670,14** | **−26 / −1.476,38** |
| PF ejecutable | 0,9080 | 1,1348 | −0,2268 |
| DD ejecutable | 2.676,36 | 1.967,82 | +708,54 |
| OOS ejecutable | **−1.455,84** | **−1.886,74** | +430,90 |
| All-in | −936,24 | +1.198,14 | −2.134,38 |
| W4 | +2.247,46 (9 fills) | +2.034,12 (4 fills) | +213,34 |
| Fuera de W4 | **−3.053,70** (54 fills) | **−1.363,98** (33 fills) | **−1.689,72** |

**El forense de ejecución** confirma que no hay fills reales: 62/72 entradas son exactamente +1 tick y 0 favorables; `next_open` cuesta **3.069,04** frente a `signal_price` (4.550,66 → 1.481,62) y 51/72 entradas empeoran. El `signal_price` de 4.550,66 **no es un P&L ejecutable**; el nativo de 4.883,88 de la DB no es comparable y no se usa para promocionar.

**La original no es una ganadora validada:** gana el ledger ejecutable, pero su OOS es −1.886,74 y su ventaja es toda de W4 (303,5 % del neto). Es el control menos malo, no una promesa. El delta ejecutable viva−original (−1.476,38) tiene p 0,4960 e IC95 % [−5.611,57; +2.780,08]: no es concluyente en magnitud, pero la carga de la prueba está en la viva y no la supera.

### 1.3 Regla de orden

El orden es por **delta de ledger ejecutable**, no por neto `next_open` ni por titular. Un neto de mercado que dependa de no-fills no es una mejora ejecutable: se marca como referencia y no compite. Un overlay que mejore el total pero destruya OOS se descarta aunque su número sea el más alto.

---

## 2. Contradicciones del expediente, resueltas antes de ordenar

| # | Contradicción | Cifras en conflicto | Resolución | Fuente |
|---:|---|---|---|---|
| 1 | Número de hojas del diff | El informe enumera 9; el diff canónico da 11 cambios; el diff crudo da 16 filas | **11 cambios efectivos.** Las 16 filas = 11 valores cambiados + 5 claves añadidas (entre ellas, exclusiones vacías, `min_stop_or_ratio` 0, `retest_depth` y `or_retracement_pct`). Solo `or_retracement_pct` tiene efecto medido; no se suman 16 causas. | `docs/INFORME_FINAL_8765_RENTABILIDAD_2026-12-03.md` §1.3; `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §1.5 |
| 2 | Hash canónico | El informe cita `d23230b1…`; no se reproduce | El canónico del experimento es **`479d9e35…`** (captura viva y DB `experiment_paper`); el hash del archivo es **`1b981d…`**. Se usa `479d9e35…` para la config y `1b981d…` para el fichero. | `reports/cierre_rentabilidad_8765_20261203/cierre_rentabilidad_8765_20261203.json` → `identity`; `verification` |
| 3 | Feed de la original | +670,14 se presenta a veces como corrida nativa | Es un **ledger homogéneo** con `data/bars.csv` adjusted y el mismo clasificador, no una corrida nativa con su feed raw. Sirve de control; su validación nativa es la puerta 1 del plan previo. | `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md`; `reports/cierre.../cierre...json` → `inconsistencies` |
| 4 | TP3 | +3.518,16 `next_open` y p 0,0998 en el informe canónico; 645,62 ejecutable y OOS −1.130,34 en la auditoría de fills | **Manda el ledger ejecutable:** 65 ops, 645,62, PF 1,0704, DD 2.487,12, OOS −1.130,34, 7 no-fills +2.872,54. TP3 se degrada a contraste, no a mejora. | `reports/mejora_candidata_20261204/consolidado_variantes_20261204.json` → `tp30` |
| 5 | SL / contratos / validez / retest | El informe da −1.468,36 / +18,62 / −2.289,26 / −158,88 | Esos cuatro son deltas **`next_open`**, no del ledger ejecutable. En ejecutable son **−803,32 / +185,18 / −1.020,96 / −72,94**; ninguno supera el gate. Se usa la cifra ejecutable. | `consolidado_variantes_20261204.json` → `msl200`, `mc5`, `validity90`, `retest12` |
| 6 | Orden límite 0,33 | 7.219,34 es el mayor total del expediente; el informe lo descarta por OOS 97,28 | No es una mejora independiente: es un **overlay de ejecución sobre 0,33**. Frente a 0,33 híbrido suma +2.813,16 de ledger pero **−412,00 de OOS**; 98,6 % del total está en W1–W4 y el 2x OOS es 49,06. Llena los 7 que nunca llenan (+3.194,24) y pierde 2 fillables (−299,42). Se descarta como primaria. | `reports/no_fill_filter_20261203/limit_fill_20261203.json` → `variants.retr33` |
| 7 | Exclusión 11:30–13:30 | Un dump da +3.340,90 (48 ops); los locks dan p 0,6248 / 0,5106 | El dump usa `data/config.json` **10/300** (`9bf4f9…`), no la viva 8/300. Sobre la viva, el ledger ejecutable da +1.692,88 y OOS +197,42 (p 0,3002), con W4 164 % del neto: signo inestable y dependencia de W4. Se descarta. | `consolidado_variantes_20261204.json` → `excl_1130`; `docs/INFORME_FINAL...` §1.5 |
| 8 | Los 9 no-fills | 4.028,88 a `signal_price`; 2.287,86 a `next_open`; 0 en el ledger ejecutable; un control desde `trigger+60` da 4.659,38 | 4.028,88 es el P&L DB de los 9; 2.287,86 es su hipotético `next_open`; el ledger ejecutable los excluye. **0/9 se llenan con el límite armado como hoy** (el nivel se toca 1 min después del trigger, pero la orden se arma en la confirmación 15 m, 2–153 min después). El control `trigger+60` de 4.659,38 es lookahead de la secuencia de retest y no se promociona. El contrafactual con stop-first es +1.762,04 y OOS −148,98. Se descarta como fix de fill. | `reports/forense_ejecucion_8765_20261202/forense_ejecucion_8765_20261202.json` → `no_fill`, `verdict`; §4 de este documento |
| 9 | 0,33 vs 0,30 vs 0,34 | 0,33 tiene el mayor total ejecutable; 0,30 el mayor OOS; 0,34 casi empata | 0,33 híbrido 4.406,18; 0,30 híbrido 3.200,96; 0,34 híbrido 3.748,36. Los deltas pareados son **+1.205,22 (p 0,2754)** y **+657,82 (p 0,4750)**: la familia no se separa. 0,33 es la candidata por total, no una ganadora demostrada. | `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` → `variants`, `baselines` |
| 10 | W4: ledger vs concentración | 0,33 híbrido gana el ledger con W4 85,86 %; 0,33 mercado baja a 64,35 % pero depende de 7 no-fills +2.023,74 | **La candidata ejecutable falla el gate W4 ≤ 70 %; la variante que lo pasa no es ejecutable.** Es la contradicción que impide promover 0,33 y la razón de que la recomendación sea forward, no cambio de config. | `reprice_retr33_34...json` → `variants.retr33.executable`, `next_open`; `limit_fill...json` |

---

## 3. Ranking por delta de ledger ejecutable

### 3.1 Supervivientes: superan a la viva en ledger y en OOS

| # | Mejora | Ejecutable | Δ ledger | OOS | Δ OOS | W4 % | ex-W4 | PF | DD | Fuente | Estado |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | **0,33 híbrido** | **4.406,18** | **+5.212,42** | **509,28** | **+1.965,12** | 85,86 % | +622,86 | 1,6575 | 1.724,38 | `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` → `variants.retr33.executable` | **Candidata única**; falla W4 ≤ 70 % |
| 2 | 0,31 híbrido | 4.130,54 | +4.936,78 | 484,30 | +1.940,14 | 89,2 % | +445,26 | 1,6228 | 1.661,20 | `reports/mejora_candidata_20261204/sweep_retracement_20261204.json` → `variants.r310` | Superviviente no pre-especificada; no se elige por argmax |
| 3 | 0,32 híbrido | 4.117,36 | +4.923,60 | 77,80 | +1.533,64 | 91,0 % | +372,08 | 1,6011 | 1.721,44 | `sweep_retracement_20261204.json` → `variants.r320` | OOS casi nulo; no candidata |
| 4 | 0,34 híbrido | 3.748,36 | +4.554,60 | 543,30 | +1.999,14 | 83,0 % | +637,60 | 1,5840 | 1.809,62 | `reprice_retr33_34...json` → `variants.retr34.executable` | Robustez; no primaria (p 0,4750 vs 0,33) |
| 5 | 0,30 híbrido | 3.200,96 | +4.007,20 | **610,04** | **+2.065,88** | 112,02 % | **−384,82** | 1,4978 | 1.913,68 | `reprice_retr33_34...json` → `baselines.retr30.executable` | Falla ex-W4 > 0; control/fallback |

Los cinco superan a la viva en ledger y OOS. **Solo el 0,33 tiene el mayor ledger; el 0,30 tiene el mayor OOS; el 0,34 es el mejor compromiso.** Ninguno pasa el gate de concentración: todos tienen W4 > 70 %.

### 3.2 Descartadas: motivo numérico

El límite 0,33 aparece aquí con el mayor delta de ledger del expediente (+8.025,58), pero no es una mejora independiente: es un overlay de ejecución sobre 0,33 y pierde 412,00 de OOS frente a su propia base (0,33 híbrido).

| Mejora | Ejecutable | Δ ledger | OOS | Δ OOS | Motivo numérico | Fuente |
|---|---:|---:|---:|---:|---|---|
| Límite real 0,33 (overlay) | 7.219,34 | +8.025,58 | 97,28 | +1.553,12 | Frente a 0,33 híbrido: **+2.813,16 de ledger y −412,00 de OOS**. 98,6 % en W1–W4; 2x OOS 49,06; llena los 7 never-fillable (+3.194,24) y pierde 2 fillables (−299,42); conservador 6.834,76 / OOS 35,98 (+2.428,58 / −473,30). | `reports/no_fill_filter_20261203/limit_fill_20261203.json` → `variants.retr33` |
| Trigger `close` | 1.500,28 | +2.306,52 | −564,10 | +891,74 | **OOS < 0**; W4 137 % del neto; ex-W4 −554,44. | `consolidado_variantes_20261204.json` → `trigger_close` |
| Exclusión 11:30–13:30 | 886,64 | +1.692,88 | 197,42 | +1.653,26 | OOS +197,42 < 509,28 de 0,33; **p 0,3002**; W4 164 % del neto; signo inestable. | `consolidado...json` → `excl_1130` |
| `min_stop_or_ratio` 0,25 | 834,02 | +1.640,26 | −681,66 | +774,18 | **OOS < 0**; W4 234 %; ex-W4 −1.115,36. | `consolidado...json` → `minstop025` |
| TP3 (`tp_rr=3,0`) | 645,62 | +1.451,86 | −1.130,34 | +325,50 | **OOS < 0**; 7 no-fills +2.872,54; W4 401 %; DD 2.487,12. | `consolidado...json` → `tp30` |
| `risk_per_trade` 0,8 % | −422,60 | +383,64 | −1.265,42 | +190,42 | **OOS < 0**; no compensa el recorte. | `consolidado...json` → `risk080` |
| `max_contracts` 8→5 | −621,06 | +185,18 | −1.415,10 | +40,74 | Efecto nulo; **OOS < 0**. | `consolidado...json` → `mc5` |
| `retest_tolerance` 24→12 | −879,18 | −72,94 | −1.566,32 | −110,48 | **Peor en ledger y en OOS**. | `consolidado...json` → `retest12` |
| `max_sl_ticks` 300→200 | −1.609,56 | −803,32 | −1.290,88 | +164,96 | **Peor ledger** y OOS < 0; DD 2.663,28. | `consolidado...json` → `msl200` |
| `setup_validity` 210→90 | −1.827,20 | −1.020,96 | −1.200,04 | +255,80 | **Peor ledger** y OOS < 0. | `consolidado...json` → `validity90` |
| Recuperar los 9 no-fills | 0,00 | 0,00 | 0,00 | 0,00 | **0/9 llenan** con el límite armado hoy. Contrafactual armando en el trigger: +1.762,04 de ledger y **−148,98 de OOS** (3 stops en W6). | §4; `reports/autoloop/fill_audit_8765_20261126.json`; barrido propio |

### 3.3 No computables en OOS (no compiten)

| Mejora | Δ ledger | OOS | Motivo |
|---|---:|---:|---|
| Sizing fijo 250 USD / cap 2 | +1.006,88 | **no medido** | p 0,4846; recorta cola y DD (−638,70), pero el artefacto no reporta OOS. Es overlay de riesgo, no edge de entrada. |
| Sizing `risk_per_trade` 0,8 % | +383,64 | −1.265,42 | Se mide, pero OOS < 0; ya descartado en §3.2. |

---

## 4. Los 9 no-fills: verificación y contrafactual

### 4.1 Verificación

Los 9 no-fills están en W1 (2), W2 (1), W3 (2), W4 (1) y W6 (3). Todos salieron a take-profit en la DB. Cruce 72/72 por `signal_id`, 0 discrepancias de ventana.

| Señal | Retraso trigger→entry | Primer toque tras el trigger | Distancia mínima tras `entry_ts` | ¿Llena con límite en `signal_entry`? |
|---|---:|---|---:|---|
| 2025-01-24 short ×2 | 21 min | 11:39 | 48 ticks | No |
| 2025-02-13 long ×8 | 2 min | 13:20 | 54 ticks | No |
| 2025-06-24 long ×2 | 7 min | 11:00 | 19 ticks | No |
| 2025-08-14 long ×5 | **153 min** | 11:25 | 141 ticks | No |
| 2025-08-26 long ×8 | 2 min | 13:55 | 26,8 ticks | No |
| 2025-11-11 short ×2 | 2 min | 11:24 | **7 ticks** | No |
| 2026-04-16 long ×5 | 10 min | 14:23 | 14 ticks | No |
| 2026-05-14 long ×2 | 2 min | 13:27 | 34 ticks | No |
| 2026-05-26 long ×4 | 42 min | 11:50 | 187 ticks | No |

**Resultado: 0 de 9.** El nivel se toca en la barra inmediatamente posterior al trigger en los 9, pero la orden se arma al cierre de la confirmación 15 m; para entonces el precio ya se fue. En 5 de los 9 el toque ocurre en la propia barra cuyo cierre arma la orden: se pierde por un instante. El más cercano quedó a 7 ticks (1,75 puntos); la mediana, a 34 ticks.

### 4.2 Contrafactual: armar el límite en el trigger

Si se pre-arma el límite al cierre del trigger, **9/9 llenan**. Pero entrar antes cambia el camino:

| Señal | Si llena en `signal_entry` | P&L con stop-first |
|---|---|---:|
| 2025-08-14 long ×5 | stop en la misma barra del fill | **−239,90** |
| 2026-04-16 long ×5 | stop 14:27 antes del TP 14:46 | **−287,50** |
| 2026-05-26 long ×4 | stop 11:54 antes del TP 12:34 | **−254,00** |
| Otras 6 | TP en la salida registrada | +2.543,44 |
| **Total** | | **+1.762,04** |

- Con todos los exits registrados, sin comprobar stop: **+4.047,08** (cuadra con los 4.028,88 de la DB más 18,2 de slippage de 1 tick).
- Con stop-first: **+1.762,04** de ledger; **OOS −148,98** (los 3 de W6: −287,50 + 392,52 − 254,00).
- El control `trigger+60` del forense da 4.659,38, pero es lookahead de la secuencia de retest y no se promociona.
- Esto no es un parche de fill: elimina la confirmación de recuperación, que es parte de la definición de la señal. Se descarta.

---

## 5. Medición reproducible de la mejor candidata

### 5.1 Método

| Elemento | Valor |
|---|---|
| Motor | `server/backtest.py` (`ExecutionEngine`) vía `reports/backtest/_manual_common.run_windows` |
| Contabilidad | `ExecutionEngine`, `ambiguous_bar = stop_loss_first` |
| Config base | `reports/reprice_fill_audit_20261201/live_config_snapshot_20261201.json` (8/300/210/24, TP2, retr 0,382) |
| Rango barrido | `or_retracement_pct` ∈ {0,310; 0,320; 0,330; 0,340; 0,360; 0,382} |
| Barras | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv`, `symbol == MNQ` |
| Ventanas | W1–W6, 362 sesiones, `2025-01-10 → 2026-06-30`; H1 sellado |
| Ledger | `next_open` y ejecutable (`next_open` − `never_fillable_before_exit`) |
| Bootstrap | bloques de 20 sesiones, 10.000 réplicas, semilla 20250102 |
| Script | `reports/mejora_candidata_20261204/sweep_retracement_20261204.py` |
| Resultado | `reports/mejora_candidata_20261204/sweep_retracement_20261204.json` |

### 5.2 Calibración

El barrido reproduce el expediente al céntimo, lo que valida el motor y el clasificador:

| Punto | `next_open` | Ejecutable | OOS | No-fills | Referencia |
|---|---:|---:|---:|---:|---|
| r = 0,382 | 1.481,62 | **−806,24** | −1.455,84 | 9 | Viva 8765 |
| r = 0,330 | 6.429,92 | **4.406,18** | 509,28 | 7 | 0,33 del expediente |
| r = 0,340 | 6.268,62 | **3.748,36** | 543,30 | 8 | 0,34 del expediente |

### 5.3 Barrido

| r | No-fills | `next_open` | **Ejecutable** | **Δ ledger vs 0,382** | **OOS** | **Δ OOS** | W4 % | ex-W4 | PF | DD |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,310 | 6 | 5.910,48 | 4.130,54 | +4.936,78 | 484,30 | +1.940,14 | 89,2 % | +445,26 | 1,6228 | 1.661,20 |
| 0,320 | 7 | 6.168,82 | 4.117,36 | +4.923,60 | **77,80** | +1.533,64 | 91,0 % | +372,08 | 1.6011 | 1.721,44 |
| **0,330** | **7** | **6.429,92** | **4.406,18** | **+5.212,42** | **509,28** | **+1.965,12** | **85,86 %** | **+622,86** | **1,6575** | **1.724,38** |
| 0,340 | 8 | 6.268,62 | 3.748,36 | +4.554,60 | **543,30** | **+1.999,14** | 83,0 % | +637,60 | 1,5840 | 1.809,62 |
| 0,360 | 8 | 3.865,02 | 1.543,48 | +2.349,72 | **−494,16** | +961,68 | 165,3 % | −1.008,00 | 1,2053 | 2.152,84 |
| 0,382 | 9 | 1.481,62 | −806,24 | 0,00 | −1.455,84 | 0,00 | n/a | −3.053,70 | 0,9080 | 2.676,36 |

Bootstrap de la candidata contra la viva: **+5.212,42**, IC95 % **[+2.456,59; +8.178,83]**, p **< 0,0001** (suelo de 10.000 réplicas), excluye cero. La candidata **sí supera a la config establecida en el ledger ejecutable y en OOS**.

### 5.4 Lectura: no es una meseta

- **El máximo de ledger es 0,33 (4.406,18); el máximo de OOS es 0,34 (543,30); el máximo OOS del expediente es 0,30 (610,04).** No hay un punto que domine en ambas métricas.
- **La superficie no es suave:** 0,32 cae a OOS 77,80 entre 0,31 (484,30) y 0,33 (509,28); 0,36 se hunde a OOS −494,16 y ex-W4 −1.008,00. El 0,33 es un pico local, no una meseta de dosis-respuesta.
- **Todos los híbridos fallan W4 ≤ 70 %:** 0,31 89,2 %, 0,32 91,0 %, 0,33 85,86 %, 0,34 83,0 %, 0,30 112,02 %. El único que baja a 64,35 % es 0,33 mercado, que depende de 7 no-fills +2.023,74 y no es ejecutable.
- **La familia no se separa:** 0,33−0,30 = +1.205,22, p 0,2754; 0,33−0,34 = +657,82, p 0,4750. El 0,33 gana el total, pero no demuestra ser mejor que sus vecinos.
- **El 0,33 no es un argmax nuevo:** la vecindad se eligió con W1–W6; añadir 0,31/0,32/0,36 es robustez, no una segunda selección. Se mantiene el 0,33 pre-especificado, no el máximo de un barrido nuevo.

---

## 6. Recomendación única y gates

### 6.1 Recomendación

**Preparar `0,33 híbrido` como candidata única de un forward pre-registrado. No cambiar la config viva ahora.** Es la única variante que supera a la viva en ledger ejecutable (+5.212,42) y en OOS (+1.965,12), con IC95 % que excluye cero frente a la viva. No se promueve porque:

1. **W4 = 85,86 % > 70 %** y ex-W4 +622,86: el resultado sigue dependiendo de un trimestre.
2. **No se separa de 0,30 ni de 0,34** (p 0,2754 / 0,4750).
3. **No hay forward:** W5/W6 se usaron para elegir la vecindad 0,28–0,34.
4. **El ledger es híbrido:** asume fill completo en el primer toque, sin cola ni parciales.

### 6.2 Gates de parada

**Estos gates se evalúan sobre el forward y el confirmatorio, no sobre la muestra que eligió la variante.** El W4 in-sample de 85,86 % es un diagnóstico de fragilidad —por eso no se promueve ahora—, no un gate de entrada al forward.

| Gate | Regla | Consecuencia |
|---|---|---|
| G0 — Ledger | Ledger del forward > 0 y PF ≥ 1,10 | Si no, se descarta |
| G1 — OOS 1x / 2x | OOS 1x > 0 y OOS 2x > 0 | Si no, se descarta |
| G2 — Concentración | ex-W4 > 0 y W4 ≤ 70 % | Si no, **STOP**; no se rescata con 0,34, límite o TP3 |
| G3 — DD | DD ≤ 2.000 | Si no, se descarta |
| G4 — Bloques | ≥ 5/6 bloques positivos | Si no, no se compra el confirmatorio |
| G5 — 742 (piloto común) | delta 0,33−0,30 ≥ 3.130 híbrido o ≥ 3.690 mercado | Si no, **STOP**; no se gastan las **4.260** restantes (híbrido) o **1.467** (mercado) |
| G6 — Confirmatorio | 5.002 sesiones / 898 ops; α 0,05/32; ex-W4 > 0, W4 ≤ 70 %, OOS 1x/2x > 0, DD ≤ 2.000, PF ≥ 1,10, 5/6 bloques, ≥ 60 ops | Si falla, se retira la candidata; no se alarga la muestra |

**Presupuesto (híbrido, la candidata de este plan):** 742 sesiones (piloto común) solo pagan 0,33−0,382 **híbrido** (455/82). **No pagan** 0,33−0,30 **híbrido** (5.002/898). El **brazo mercado** usaría 0,33−0,382 mercado **589/117** y 0,33−0,30 mercado **2.209/439**. 742 es el **14,8 % de 5.002** (híbrido) y el **33,6 % de 2.209** (mercado). Por eso 742 es un pilot de ejecución/futilidad, no un gate confirmatorio de 0,33 vs 0,30.

### 6.3 Lo que no se hace

- **No se toca la config viva ni el proceso del 8765.** El hash `1b981d…` y el PID 16016 se mantienen.
- **No se promueve 0,33 por el total de 6.429,92:** ese número es de mercado y depende de 7 no-fills +2.023,74.
- **No se usa el límite 0,33 como mejora:** su OOS 97,28 y su Δ OOS −412,00 frente a 0,33 lo descalifican.
- **No se recuperan los 9 no-fills:** 0/9 con el límite actual; el contrafactual armando en el trigger es +1.762,04 de ledger y −148,98 de OOS.
- **No se abre H1 para “ver si ayuda”:** es un one-shot de 85 sesiones, sin potencia para 0,33−0,30.
- **No se rescata un fallo con 0,34, 0,30, TP3, SL200, límite o filtro W4-only:** cada uno tiene su delta de ledger y OOS en §3.

---

## 7. Verificación de no intervención

### 7.1 Proceso y config

| Comprobación | Antes | Después |
|---|---|---|
| PID | **16016** | **16016** |
| Arranque | 2026-11-25T17:16:56.8276027−06:00 | **Igual** |
| Listener | `127.0.0.1:8765` LISTENING 16016 | **Igual** |
| Hash de config | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | **Igual** |
| Estado | paper, stopped, live_enabled=false, broker none | **Igual** |

No se llamó a `/api/start`, `/api/stop`, `/api/config` ni a ningún endpoint de control. No se abrió la DB. No se envió ninguna orden. No se reinició, paró ni reconfiguró el proceso. No se escribió config, estrategia ni baseline.

### 7.2 Archivos nuevos

| Archivo | Contenido |
|---|---|
| `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` | Este documento |
| `reports/mejora_candidata_20261204/consolidado_variantes_20261204.py` | Consolidación reproducible de las 11 variantes |
| `reports/mejora_candidata_20261204/consolidado_variantes_20261204.json` | Ledger ejecutable y OOS de las 11 variantes |
| `reports/mejora_candidata_20261204/sweep_retracement_20261204.py` | Barrido reproducible 0,31–0,382 |
| `reports/mejora_candidata_20261204/sweep_retracement_20261204.json` | Resultado del barrido, con calibración |
| `reports/mejora_candidata_20261204/sweep_retracement_20261204.log` | Log del barrido (712,8 s) |

No se sobrescribió ningún artefacto existente. `profiles/live_8765/config.json` figura como modificado frente a HEAD desde antes de este turno (mtime 2026-11-25 18:37:37; hash `1b981d…` estable antes y después); este turno no lo escribió. Los cambios preexistentes en `docs/` y `data/forward/` son de turnos anteriores y del forward paralelo; tampoco los produjo este turno.

### 7.3 Holdout

H1 (`2026-07-01 → 2026-10-30`, 85 sesiones) sigue sellado. No se leyó, no se abrió, no se deselló y no se ejecutó ningún backtest sobre él. El barrido termina el `2026-06-30`.

---

## 8. Fuentes y trazabilidad

| Cifra | Artefacto | Ruta del resultado |
|---|---|---|
| Viva −806,24 / OOS −1.455,84; original +670,14 / −1.886,74 | `cierre_rentabilidad_8765_20261203.json` | `metrics.live.executable`, `metrics.original.executable` |
| 0,33 híbrido 4.406,18 / OOS 509,28; 0,34 3.748,36 / 543,30; 0,30 3.200,96 / 610,04 | `reprice_retr33_34_20261202.json` | `variants.retr33`, `variants.retr34`, `baselines.retr30` |
| 11 variantes de una tecla (TP3, SL200, mc5, validez, retest, exclusión, trigger, minstop, risk) | `improvements_raw_20261201.json` + `consolidado_variantes_20261204.json` | `variants.<id>` |
| Límite 0,33 (el `limit_fill_0.33` del expediente): 7.219,34 / OOS 97,28; 7/7 never-fillable llenados (+3.194,24); 2 fillables perdidos (−299,42); conservador 6.834,76 / OOS 35,98 | `reports/no_fill_filter_20261203/limit_fill_20261203.json` | `variants.retr33` |
| 9 no-fills: 4.028,88 DB; 2.287,86 `next_open`; 0 ejecutable. Forense: 4.550,66 `signal_price`; 3.069,04 de fill effect; 62/72 fills a +1 tick | `reports/forense_ejecucion_8765_20261202/forense_ejecucion_8765_20261202.json` | `no_fill`, `next_open`, `signal_price`, `fill_effect_signal_minus_next` |
| 0/9 recuperables; contrafactual +1.762,04 / OOS −148,98 | `reports/autoloop/fill_audit_8765_20261126.json` + barrido propio | `per_trade`, §4 |
| Barrido 0,31–0,382 con stop-first | `sweep_retracement_20261204.json` | `variants.r310…r382` |
| Bootstrap 0,33 vs viva: +5.212,42, IC [+2.456,59; +8.178,83] | `reprice_retr33_34...json` | `variants.retr33.bootstrap_vs_manual_exec` |
| 0,33−0,30: +1.205,22, p 0,2754; 0,33−0,34: +657,82, p 0,4750 | `reprice_retr33_34...json` | `variants.retr33.bootstrap_vs_retr30_exec`, `comparisons` |
| Marco y contradicciones | `INFORME_FINAL_8765_RENTABILIDAD_2026-12-03.md`, `VALORACION_8765_VS_ORIGINAL_2026-12-03.md`, `PROPUESTAS_RENTABILIDAD_2026-12-03.md`, `DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` | §1–§7 |

**Cierre:** la única mejora que supera a la viva en las dos métricas que importan es 0,33 híbrido; no se promueve por concentración, falta de separación familiar y ausencia de forward. La recomendación es prepararla para un forward pre-registrado y no tocar el 8765.
