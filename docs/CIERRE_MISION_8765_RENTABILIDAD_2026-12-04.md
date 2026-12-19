# Cierre de misión — config manual del 8765 vs original canónica

**Fecha:** 2026-12-04  
**Objeto:** config que corre en `127.0.0.1:8765` (PID 16016) frente a la config original establecida.  
**Naturaleza:** cierre documental de solo lectura. No se ejecutó ningún forward, backtest, replay ni paper; no se creó perfil, captura, lock ni ventana; no se modificó `profiles/live_8765/config.json`; no se reinició ni se consultó el 8765 por HTTP; no se abrió su DB; no se enviaron órdenes; no se abrió el holdout H1.  
**Entregable:** este único documento. Las cifras 1× se releen de `reports/comparacion_viva_vs_original_raw_20261204/` (raw ya auditado); el 2× se calcula en este acto por escalado aritmético del mismo ledger y se declara como tal.

---

## 0. Respuesta corta

1. **La config del 8765 sí es la que asumían los análisis previos:** `8 contratos / stop 300 / validez 210 / retest 24`, TP `2,0 R`, entrada `or_retracement` 0,382 + `touch`, fill nativo `signal_price`. No hay mismatch que obligue a detenerse; el hash es el esperado (`1b981d24…f81c`).
2. **El diff económico real son 7 claves de estrategia/riesgo.** El `fill_model` es una octava diferencia, pero se neutraliza al imponer `next_open` a ambos brazos; el feed y el `replay_speed` también se neutralizan o son inertes. El resto de parámetros es idéntico o equivalente por defecto.
3. **En el ledger común `next_open`, la manual supera a la original en el punto estimado:** 72 ops y **+1.481,62** frente a 38 ops y **+661,44** (Δ **+820,18**; PF 1,17 vs 1,13; OOS −668,00 vs −1.895,44), pero **empeora el DD** (2.054,46 vs 1.967,82; Δ +86,64) y **la diferencia no es estadísticamente concluyente** (IC95 [−3.646,70; +5.451,06], p = 0,7266). Es **in-sample y no confirmatoria**.
4. **El 2× aritmético mantiene la ventaja** (+1.640,36 de neto; +2.454,88 de OOS) y también duplica el DD (+173,28), pero **no es ejecutable** con los topes actuales: exigiría 16 contratos en la manual (máximo 8) y 10 en la original (máximo 5), y duplicaría el riesgo por trade al 2 %.
5. **Ninguna de las dos es robusta:** ambas tienen el neto ex-W4 negativo (manual −1.120,36; original −1.372,68). La manual concentra menos en W4 (175,62 % del neto vs 307,53 %), pero sigue dependiendo de W4 para ser positiva.
6. **La mejora con mejor relación rentabilidad/riesgo para pre-registrar:** `or_retracement_pct` 0,382 → **0,33** (neto 6.429,92; PF 1,96; DD 1.438,12; W4 64,35 %; ex-W4 +2.292,08; OOS +509,28), con riesgo de sobreajuste **alto** y forward **obligatorio**. No se aplica ni se ejecuta en este acto.

---

## 1. Diferencial real de configuración

### 1.1 Qué se considera “original establecida”

La original canónica **no** es el archivo `profiles/backtest_real/config.json` sin patch: ese archivo conserva 210/24 y un `replay_speed` de 4,5 (`profiles/backtest_real/config.json:79`). La original efectiva es **lock + patch en memoria**:

- `docs/protocolo_backtest.lock.json:170` fija `setup_validity_minutes: 150`.
- `docs/protocolo_backtest.lock.json:174` fija `retest_tolerance_ticks: 12`.
- `reports/backtest/_manual_common.py:44-45` define `ORIGINAL_FREQUENCY_PATCH` con 150/12, y la línea 58 lo aplica sobre el archivo original.
- El resto de la original: `or_mid` (`:173`), `close` (`:176`), TP `3,0` (`:181`), 5 contratos (`:191`), stop 200 (`:192`), `next_open` (`:206`).
- El lock tiene SHA-256 `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`; el archivo original `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`; el patch `a16a8b0eb76d22d4cf9702c898dbe54c8d9935611e73f0cb2a87912f978fba22`.

### 1.2 Claves que difieren y cambian comportamiento

| # | Clave | Manual 8765 | Original canónica | Efecto |
|---:|---|---|---|---|
| 1 | `strategy.setup_validity_minutes` | **210** (`profiles/live_8765/config.json:28`) | **150** (`docs/protocolo_backtest.lock.json:170`) | La manual mantiene vivo el setup 60 min más; acepta señales que la original descarta. |
| 2 | `strategy.retest_tolerance_ticks` | **24** (`:34`) | **12** (`:174`) | La manual tolera un retesteo 12 ticks más lejos; cambia qué toques son válidos. |
| 3 | `strategy.entry_reference` | **`or_retracement`** (`:31`) | **`or_mid`** (`:173`) | La manual entra en un retroceso fraccional del OR; la original, en el 50 % (mid). |
| 4 | `strategy.entry_trigger` | **`touch`** (`:36`) | **`close`** (`:176`) | La manual arma con el toque; la original exige cierre de recuperación. |
| 5 | `strategy.tp_rr` | **2,0** (`:41`) | **3,0** (`:181`) | La manual toma beneficio antes; la original busca más R por acierto. |
| 6 | `risk.max_contracts` | **8** (`:51`) | **5** (`:191`) | La manual permite hasta 8 contratos frente a 5. |
| 7 | `risk.max_sl_ticks` | **300** (`:52`) | **200** (`:192`) | La manual acepta stops 100 ticks más anchos; cambia el sizing por riesgo y la supervivencia. |
| 8 | `execution.fill_model` | **`signal_price`** (`:69`) | **`next_open`** (`:206`) | Diferencia nativa de fill; **neutralizada** en el ledger común al forzar `next_open` en ambos brazos. |

Las **7 primeras** son la única fuente de diferencia de comportamiento en la comparación común. La octava (`fill_model`) describe cómo llena cada config de forma nativa, pero no entra en la comparación: el ledger común impone `next_open` a los dos brazos. La lectura nativa de la manual con `signal_price` es +4.550,66 y **no es comparable** con el `next_open` de la original (`reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md:22`).

### 1.3 Claves que difieren pero no cambian el comportamiento comparado

| Clave | Manual | Original | Por qué no cuenta |
|---|---|---|---|
| `feed.csv_path` | `data/bars.csv` (`:76`) | `data/real/bars_mnq_nq_es_1m.csv` (`docs/protocolo_backtest.lock.json:213`) | El protocolo común sobreescribe ambos brazos al mismo raw (`TABLAS.md:3`). |
| `feed.series_mode` | `adjusted` (`:77`) | `raw` (`docs/protocolo_backtest.lock.json:214`) | Misma razón: la comparación se hace sobre `series_mode=raw`. |
| `feed.replay_speed` | `8,0` (`:79`) | `2,5` (`docs/protocolo_backtest.lock.json:216`) | Solo afecta a la velocidad de reproducción, no a la secuencia de decisiones. El archivo original declara 4,5 (`profiles/backtest_real/config.json:79`); el lock canónico declara 2,5. Es inerte. |
| `risk.min_stop_or_ratio` | `0,0` (`:53`) | ausente en el lock | El default del motor es `0.0` (`server/config.py:159`): filtro desactivado en ambos. |
| `strategy.retest_depth` | `1,0` | ausente en el lock | El default del motor es `1.0` (`server/config.py:120-123`): mismo valor efectivo. |
| `risk.entry_exclusion_start` | `""` (`:56`) | ausente | Campo vacío = filtro desactivado; el default también es vacío. |
| `risk.entry_exclusion_end` | `""` (`:57`) | ausente | Campo vacío = filtro desactivado; el default también es vacío. |
| `strategy.or_retracement_pct` | `0,382` (`:32`) | ausente en el lock | En la original es inerte porque `entry_reference=or_mid`; en la manual sí se usa porque `entry_reference=or_retracement`. |

> Nota de precisión: el lock declara `replay_speed: 2.5`, no 4,5. El 4,5 es el valor del archivo `profiles/backtest_real/config.json`. La diferencia es irrelevante para la secuencia, pero se corrige aquí para no repetir una cifra equivocada.

### 1.4 ¿El resto es idéntico?

Sí, salvo las equivalencias anteriores. Un diff estructurado hoja por hoja entre la config viva y `lock.settings` da **76 hojas comparables, 60 idénticas y 16 diferentes**. De las 16:

- 7 son las claves económicas de estrategia/riesgo de la tabla 1.2;
- 1 es `fill_model`, neutralizado;
- 2 son feed, neutralizados por el protocolo común;
- 1 es `replay_speed`, inerte;
- 5 son defaults/inactivas (`min_stop_or_ratio`, `retest_depth`, `entry_exclusion_start`, `entry_exclusion_end`, `or_retracement_pct`).

Parámetros idénticos verificados, con línea en ambos documentos:

| Parámetro | Valor | Manual | Original |
|---|---|---:|---|
| `initial_capital` | 25.000 | `:45` | `:185` |
| `risk_per_trade_pct` | 1,0 % | `:46` | `:186` |
| `max_daily_loss_pct` | 3,0 % | `:47` | `:187` |
| `max_trades_per_day` | 3 | `:49` | `:189` |
| `trade_window_start/end` | 09:00–15:30 | `:54-55` | `:193-194` |
| `tick_size` | 0,25 | `:64` | `:201` |
| `slippage_ticks` | 1 | `:67` | `:204` |
| `max_slippage_ticks` | 4 | `:72` | `:209` |
| `exclude_roll_sessions` | `true` | `:78` | `:215` |
| `loop_sessions` | `true` | `:80` | `:217` |
| `broker` | `none` | `:85` | `:222` |
| `live_enabled` | `false` | `:89` | `:226` |

**Conclusión del punto 1:** no hay mismatch entre la config que corre y la que asumían los análisis. La comparación económica es válida y se limita a las 7 claves de estrategia/riesgo; el fill nativo se neutraliza y el feed se iguala.

---

## 2. Rentabilidad sobre el ledger ejecutable

### 2.1 Ledger y conciliación

- **Fuente:** `data/real/bars_mnq_nq_es_1m.csv`, SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, 154.050 velas MNQ, `2025-01-10 09:00` → `2026-06-30 15:59`, `series_mode=raw`.
- **Ventanas:** W1–W6, **362 sesiones**; W1 54, W2 61, W3 63, W4 63, W5 60, W6 61 (`TABLAS.md:29-34`).
- **Fill:** `next_open` en ambos brazos; **clasificador armado en `trigger_ts`**, no en `entry_ts`. La conciliación es por `signal_id`.
- **No-fills primarios:** **0** en ambos brazos (38/38 y 72/72). El “1” y el “9” que aparecen en la tabla de auditoría son el haircut legado desde `entry_ts`; con el clasificador vigente, esos niveles ya se habían tocado en el trigger y no son no-fills reales (`TABLAS.md:102-111`).
- **Fill rate:** **100 % modelado y conciliado** (38/38 original; 72/72 manual). Es un fill de disponibilidad OHLC, **no** una promesa de cola, parciales o prioridad de broker.
- **Sin `signal_price`:** el +4.550,66 nativo de la manual no se usa para el veredicto; mide el supuesto de fill, no alpha (`TABLAS.md:22`; `INFORME_COMPARACION.md:31`).

### 2.2 Tabla 1× — ledger común `next_open`

| Brazo | Ops | Neto | PF | DD | W4 | W4 % del neto | Ex-W4 | OOS W5+W6 | Fill rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original canónica | 38 | **+661,44** | 1,13 | **1.967,82** | +2.034,12 | **307,53 %** | −1.372,68 | **−1.895,44** (13 ops) | 38/38 = 100 % |
| Manual 8765 | 72 | **+1.481,62** | 1,17 | 2.054,46 | +2.601,98 | **175,62 %** | −1.120,36 | **−668,00** (17 ops) | 72/72 = 100 % |
| **Δ (manual − original)** | **+34** | **+820,18** | **+0,04** | **+86,64** | **+567,86** | **−131,91 pp (mejor)** | **+252,32** | **+1.227,44** | 0 pp (100 % vs 100 %) |

Fuente: `TABLAS.md:9-10` y `TABLAS.md:32`; OOS y W4/ex-W4 en `INFORME_COMPARACION.md:26` y `:102-103`. El 1× se reprodujo desde el raw con `server.stats.compute_stats` y coincide al céntimo con `TABLAS.md:9-10`.

Magnitudes relativas: el neto de la manual es **2,24×** el de la original (+124,0 %); el PF sube un **3,5 %**; el DD empeora un **4,4 %**; el OOS mejora un **64,8 %** (sigue negativo); el ex-W4 mejora un **18,4 %** (sigue negativo). El W4 % es W4/neto y puede superar 100 % porque el ex-W4 es negativo en ambos brazos.

### 2.3 Tabla 2× — sensibilidad aritmética de tamaño

**Definición:** mismo ledger, cada trade con `qty×2`, `gross_pnl×2`, `fees×2`, `pnl×2`, capital inicial 25.000. No es una re-simulación ni una config válida: duplica el riesgo por trade al 2 % y excede los topes (`max_contracts` 8 y 5). Se reporta como elasticidad contable, no como resultado ejecutable.

| Brazo | Ops | Neto | PF | DD | W4 | W4 % del neto | Ex-W4 | OOS W5+W6 | Fill rate | Max qty |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 38 | **+1.322,88** | 1,13 | **3.935,64** | +4.068,24 | **307,53 %** | −2.745,36 | **−3.790,88** | 38/38 = 100 % | 10 (tope 5) |
| Manual | 72 | **+2.963,24** | 1,17 | 4.108,92 | +5.203,96 | **175,62 %** | −2.240,72 | **−1.336,00** | 72/72 = 100 % | 16 (tope 8) |
| **Δ** | 0 | **+1.640,36** | **+0,00** | **+173,28** | **+1.135,72** | **−131,91 pp (mejor)** | **+504,64** | **+2.454,88** | 0 pp (100 % vs 100 %) | — |

El PF, la concentración W4 y el fill rate no cambian por construcción: el escalado es lineal y no crea ni elimina fills (38/38 y 72/72; sin imputaciones). El DD se duplica. **Todos los campos de esta tabla 2× se calculan o derivan del mismo raw; no hay campos no medidos en ella.** En esta muestra y bajo esta definición, **ninguno de los dos brazos cumple el gate DD 2× ≤ 2.000** (original 3.935,64; manual 4.108,92). El 2× de las variantes 0,33/0,34/0,30 **no está medido**: sus trades no están en el raw de esta corrida.

### 2.4 Veredicto explícito

**En el punto estimado, la config manual supera a la original**: +820,18 de neto a 1× (+1.640,36 a 2×), PF 1,17 vs 1,13, OOS −668,00 vs −1.895,44 y ex-W4 −1.120,36 vs −1.372,68. **Empata en significancia estadística**: el bootstrap de bloques da +820,18 con IC95 [−3.646,70; +5.451,06] y p = 0,7266, de modo que no se puede rechazar igualdad (`TABLAS.md:119`). **Empeora en DD**: +86,64 a 1× y +173,28 a 2×. **Esta comparación es in-sample y no confirmatoria**: W1–W6 se usaron para elegir la vecindad de parámetros y no hay forward; la afirmación correcta es “la manual es mejor en el punto estimado de esta muestra”, no “la manual es más rentable” en general.

Descomposición por ventana (`TABLAS.md:29-34`): la ventaja no es amplia. La manual gana en W4 (+567,86), W5 (+660,46) y W6 (+566,98), pero pierde en W2 (−196,92) y sobre todo en **W3 (−773,26)**; W1 queda plano (−4,94). El resultado depende de W4/W5/W6, y W5/W6 se usaron para elegir la vecindad de 0,33: no son un OOS limpio.

Otras métricas: win rate 47,22 % vs 31,58 %; expectancy +20,58 vs +17,41; avg R 0,15 vs 0,13; fees 262,88 vs 178,56 (`TABLAS.md:9-10`). La concentración W4 es 175,62 % del neto en la manual y 307,53 % en la original: ambas tienen ex-W4 negativo, así que **ninguna es una ganadora robusta**.

---

## 3. Propuestas priorizadas por rentabilidad esperada / riesgo de sobreajuste

Criterio: ledger común `next_open`, 1×, misma muestra, mismo instrumento y costes; no se usa `signal_price` para decidir. El orden es por relación rentabilidad/riesgo de sobreajuste, no por elegancia. Todo lo que no está medido se marca como **no medido**.

### P1 — `or_retracement_pct` 0,382 → 0,33 (prioridad 1)

- **Qué cambia:** solo el porcentaje de retroceso del OR; resto de la config viva congelada. En el forward se clona la config y se cambia únicamente esa clave.
- **Mecanismo:** entra en un retroceso menos profundo (33 % vs 38,2 % del ancho del OR). En continuaciones, mejora el precio de entrada y reduce la dependencia de un retroceso más profundo; también cambia qué señales tocan el nivel.
- **Evidencia a favor:** 72 ops, **+6.429,92**, PF **1,96**, DD **1.438,12**, W4 4.137,84 (**64,35 %**, pasa ≤70 %), ex-W4 **+2.292,08**, OOS **+509,28** (`TABLAS.md:18`; `INFORME_COMPARACION.md:104`). Δ vs viva **+4.948,30**. Bootstrap vs original **+5.768,48**, IC95 [972,55; 10.678,09], p 0,0200 nominal (`TABLAS.md:120`).
- **Evidencia en contra:** es **in-sample**; 0,33 se eligió de la vecindad 0,28–0,34 mirando W5/W6; 0,34 queda a solo +161,30 de neto, lo que indica una meseta y no una validación; 72 ops es muestra pequeña; **el 2× no está medido** (los trades de 0,33 no están en el raw de esta corrida); la Gate 2 anterior quedó invalidada por el cambio de clasificador.
- **Riesgo de sobreajuste:** **alto** (selección de umbral sobre la misma muestra, múltiples cortes probados, OOS no limpio).
- **¿Requiere forward?** **Sí, obligatorio.** El pre-registro existente `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md` cubre **0,33 frente a 0,30** con gates G0–G12 (`:189-203`), ventana 742 → 5.002 y `can_execute=false` (`:6`). El contraste 0,33 frente a la viva 0,382 es solo **secundario descriptivo** (`:56`), no confirmatorio.

### P2 — `or_retracement_pct` → 0,34 (prioridad 2)

- **Qué cambia:** solo el porcentaje de retroceso, a 0,34.
- **Mecanismo:** el mismo que P1, un punto más profundo que 0,33 (34 % vs 33 %).
- **Evidencia a favor:** 73 ops, **+6.268,62**, PF **1,98**, DD **1.516,40**, W4 3.465,28 (**55,28 %**), ex-W4 **+2.803,34**, OOS **+543,30** (`TABLAS.md:19`; `INFORME_COMPARACION.md:105`). Es la alternativa con mejor robustez de concentración, aunque con menor neto.
- **Evidencia en contra:** menor neto que 0,33; parámetro adyacente elegido en la misma vecindad; **2× no medido**; no tiene pre-registro propio. El pre-registro de 0,33 dice expresamente que **0,34 no se usa como rescate** si 0,33 falla (`docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md:60`).
- **Riesgo de sobreajuste:** **alto** (misma selección de vecindad; además es el vecino más cercano).
- **¿Requiere forward?** **Sí, con un pre-registro nuevo** específico para 0,34 y los mismos gates G0–G12 (`docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md:189-203`); el de 0,33 no cubre 0,34.

### P3 — TP 2,0 → 3,0 (prioridad 3)

- **Qué cambia:** solo `tp_rr`, de 2,0 a 3,0.
- **Mecanismo:** deja correr más los ganadores y busca más R por acierto; a cambio, más devolución del beneficio abierto cuando el precio no alcanza el objetivo más lejano.
- **Evidencia a favor:** 72 ops, **+3.518,16**, PF **1,38**, DD **1.756,52**, ex-W4 **+926,68**; Δ vs viva **+2.036,54** (`TABLAS.md:16`). El 2× medido da +7.036,32, DD 3.513,04.
- **Evidencia en contra:** W4 2.591,48 = **73,66 %**, incumple ≤70 %; OOS **+1,00** (prácticamente cero); neto muy inferior a 0,33/0,34; el DD 2× incumple el gate ≤2.000.
- **Riesgo de sobreajuste:** **moderado-alto** (palanca única, pero elegida sobre la misma muestra y con OOS nulo).
- **¿Requiere forward?** **Sí, con un pre-registro nuevo** y los mismos gates G0–G12 (`docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md:189-203`); no está cubierto por el de 0,33.

### P4 — Contratos 8 → 5 (no es mejora de rentabilidad)

- **Qué cambia:** `risk.max_contracts` a 5, igualando el tope de la original.
- **Mecanismo:** overlay de riesgo, no alpha: reduce el tamaño y, con ello, el DD; el efecto sobre el neto es casi nulo en esta muestra.
- **Evidencia a favor:** +18,62 de neto, PF +0,01, DD −60,68 (`TABLAS.md:12`). El 2× medido da +3.000,48, DD 3.987,56.
- **Evidencia en contra:** OOS **−627,26**; el efecto es casi nulo y no corrige la dependencia de W4.
- **Riesgo de sobreajuste:** **bajo**, pero **no sube la rentabilidad**; es una decisión de control de riesgo.
- **¿Requiere forward?** No como mejora de alpha. Si se promociona como cambio de riesgo, debe validarse con el mismo ledger y los gates G0–G12 del pre-registro de 0,33; no se recomienda como palanca de rentabilidad.

### 3.1 Descartadas explícitamente (sin soporte en los datos)

| Propuesta | Resultado | Por qué se descarta |
|---|---:|---|
| Stop 300 → 200 | −1.468,36; DD +115,44 | Empeora neto y DD (`TABLAS.md:13`). |
| Validez 210 → 150 | −2.515,36; DD +693,56 | Empeora neto y DD (`TABLAS.md:14`). |
| Retest 24 → 12 | −158,88; DD −176,92 | Baja el DD pero también el neto; no es mejora de rentabilidad (`TABLAS.md:15`). |
| P1: validez 150→210 y retest 12→24 sobre la original | +1.330,82 vs original; OOS −1.875,44; W4 98,41 % | OOS negativo y concentración casi total en W4 (`TABLAS.md:23`; `INFORME_COMPARACION.md:158`). |
| Entrada `or_mid`/`close` | +118,06; Δ −1.363,56 | Es la entrada original; cae el neto (`TABLAS.md:20`). |
| Excluir entradas 12:00–14:00 | −538,90 | Resta neto y es un filtro de régimen; no generaliza (`TABLAS.md:21`). |
| 10 contratos | +62,52 | No hay alpha de sizing; solo más riesgo (`TABLAS.md:11`). |
| `signal_price` nativo | +4.550,66 | No es el fill común ni una promesa de broker; no se usa para decidir (`TABLAS.md:22`). |
| `or_retracement_pct` 0,30 | +2.809,48; W4 83,56 % | Incumple W4 ≤70 %; peor neto que 0,33/0,34 (`TABLAS.md:17`; `INFORME_COMPARACION.md:106`). |
| Subir tamaño a 2× como “mejora” | +1.640,36 de delta, DD 4.108,92 | No es estrategia: duplica riesgo, excede `max_contracts` e incumple DD 2× ≤2.000. |

### 3.2 No medido (no se presenta como resultado)

- **2× de 0,33, 0,34 y 0,30:** sus trades no están en el raw de esta corrida; no se calculó.
- **Combinaciones factoriales** (0,33 × TP3, 0,33 × P1, 0,33 × sizing): no hay ledger factorial; no se infiere una suma de deltas.
- **Trailing, break-even, parciales y salidas dinámicas:** no están en el motor ni se midió su path-dependence.
- **Costes más allá del 2× lineal:** comisión, slippage y capacidad de cola a tamaños mayores no están medidos.
- **Fills reales de broker** (cola, parciales, prioridad): el ledger es OHLC; el 100 % es modelado.
- **H1 y forward real:** el holdout sigue sellado; ninguna cifra de este documento es forward.
- **Filtros por régimen** (solo W4, solo rango, excluir horas): se midieron algunos como diagnóstico, pero son candidatos claros a sobreajuste y no se promueven.

---

## 4. Integridad final

### 4.1 Hashes verificados en este acto

| Archivo | SHA-256 | Estado |
|---|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | **Coincide con el esperado** |
| `data/real/bars_mnq_nq_es_1m.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | **Coincide con el registrado** (`INFORME_COMPARACION.md:182`) |
| `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json` | `2514106259affc1d60a54dab90bff14df6773fe2c55adf5dc11cb63d9f0b182d` | Fuente de trades |
| `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json` | `b08eea03174ecbfa50cf1a820cf1efed3565161d1b9acea795fea39392a41243` | Agregados |
| `reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md` | `14e7ec1ce939c9b8809ece1e22045359f21df5117aff76df7ff862586e54398f` | Tablas citadas |
| `reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md` | `aa9a4b80b516ab9687a79e967b67600a50c568c76da255816e6b6c3adcf0edb5` | Informe citado |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | Original canónica |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Archivo original (no canónico sin patch) |
| `reports/backtest/_manual_common.py` | `a16a8b0eb76d22d4cf9702c898dbe54c8d9935611e73f0cb2a87912f978fba22` | Patch 150/12 |
| `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md` | `808857bfa9fd6283bf9a0040adac8b96839fe508bd917df705d92d5a41d1a642` | Pre-registro 0,33; `can_execute=false` |

### 4.2 Proceso 8765

- **PID 16016**, proceso `python`, `StartTime = 2026-11-25 17:16:56` (hora local). Lleva más de 9 días arrancado: **no ha habido reinicio** en este acto.
- **Listener:** `127.0.0.1:8765` atendido por el PID 16016 (`Get-NetTCPConnection -LocalPort 8765 -State Listen`).
- **Sin HTTP:** no se hizo ninguna petición al 8765; no se abrió su DB; no se enviaron órdenes.
- **Config intacta:** hash `1b981d…f81c`, idéntico al esperado; no se escribió el archivo.

### 4.3 Forward y ventanas

- **`can_execute=false`** en `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md:6`, `:285`, `:341` y `:356`; estado `pre_registered_not_executed`.
- **Ninguna ventana `data/forward` nueva:** el directorio contiene exactamente las 9 entradas preexistentes (`2026-12-01_p1_dd2000`, `2026-12-01_p1_filter025`, `FORWARD-TASK-TEST-20261124-A`, `HARNESS-20261123-183629-15984`, `HARNESS-20261123-183642-17980`, `HARNESS-20261123-183825-6380`, `HARNESS-20261123-184005-14756`, `HARNESS-20261123-185202-15100`, `HARNESS-SMOKE`). **No existe ninguna `2026-12-04*`.**
- Las modificaciones de git en `data/forward/2026-12-01_p1_filter025` y en los `HARNESS-*` son **preexistentes** (forward P1 anterior); este acto no las creó ni las tocó.
- **Archivos creados por este acto:** solo este documento. El repositorio ya contenía numerosos archivos untracked de actos anteriores; este acto no añadió ninguno distinto del documento. Los cálculos auxiliares se ejecutaron desde scripts temporales en `%TEMP%`, fuera del proyecto, y se eliminaron.

### 4.4 Reproducibilidad

```bash
sha256sum profiles/live_8765/config.json data/real/bars_mnq_nq_es_1m.csv \
  reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json
powershell.exe -NoProfile -Command 'Get-Process -Id 16016 | Select-Object Id,StartTime'
powershell.exe -NoProfile -Command 'Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object -ExpandProperty OwningProcess'
```

El 1× se reconstruye con `server.stats.compute_stats(trades, 25000.0)` sobre `variants.<brazo>.trades` del raw. El 2× se obtiene escalando `qty`, `gross_pnl`, `fees` y `pnl` por 2 antes de la misma función; el 1× así calculado reproduce `TABLAS.md:9-10` al céntimo. El PF y la concentración W4 son invariantes al escalado; el DD escala linealmente.

---

## 5. Cierre

- **No hay mismatch de config:** la manual es 8/300/210/24, TP 2, `or_retracement` 0,382/touch, `signal_price`; la original canónica es 5/200/150/12, TP 3, `or_mid`/close, `next_open`.
- **La manual gana en el punto estimado** (+820,18 a 1×; +1.640,36 a 2×), **empeora el DD** (+86,64; +173,28) y **no es estadísticamente concluyente** (IC cruza cero; p 0,7266). Es in-sample y no confirmatoria.
- **Ninguna de las dos es robusta:** ambas tienen ex-W4 negativo; la manual depende menos de W4, pero sigue dependiendo.
- **La candidata primaria para el siguiente paso** es 0,33, con sobreajuste alto y forward obligatorio bajo el pre-registro existente (0,33 vs 0,30); 0,34 queda como alternativa de robustez, no como plan B automático. No se aplica, no se ejecuta y no se promociona en este acto.
- **El 8765 sigue con el mismo PID, el mismo listener y la misma config; no se ejecutó ningún forward ni se creó ninguna ventana.**
