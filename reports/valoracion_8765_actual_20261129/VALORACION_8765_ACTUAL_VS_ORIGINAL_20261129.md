# Valoración del 8765 actual frente a la original establecida

**Run:** `VALORACION-8765-ACTUAL-20261129` · **Schema:** `valoracion-8765-actual-vs-original-20261129-v1`  
**Fecha:** 2026-11-29 · **Actualización:** 2026-11-30 · **Estado:** `complete_readonly` · `can_execute=false`  
**Naturaleza:** solo lectura. No se reinició, paró ni reconfiguró el 8765; no se abrió SQLite; no se escribió config/DB; no se ejecutó forward/replay/backtest/paper; no se usó H1; no hay commit. La actualización 2026-11-30 es documental: resuelve lock vs R3 sin reejecutar ni tocar el 8765.

## 0. Veredicto

- **Baseline resuelto (2026-11-30).** R3 2026-11-26 es el baseline económico único de la comparación; el lock 2026-11-20 queda como autoridad de parámetros/protocolo, no como baseline PnL alternativo. No cambia ninguna cifra publicada: el lock no tiene PnL ejecutado (0 operaciones) y R3 aporta las 38 operaciones. Ver §2.1.
- **El servidor está vivo, pero el bot no está operando.** PID **16016**, `127.0.0.1:8765` LISTENING, `/api/status.status=stopped`, sesión **2026-06-30**, sin posición. La cuenta paper tiene **72 trades** y **+4.883,88 USD**, pero es el final de un replay, no un forward vivo.
- **La config servida es `profiles/live_8765/config.json` (`1b981d247b6c…`), no `data/config.json`.** `/api/config` coincide campo por campo con ese fichero; `data/config.json` es otro snapshot (`9bf4f9c7e1dc…`).
- **El +4.883,88 no es un PnL ejecutable.** 9 de 72 trades **nunca fueron ejecutables al nivel signal** y aportan **+4.028,88 (82,49%)**; los 63 ejecutables netos suman **+855,00**. Los 9 son ganadores a TP: es el techo del fill `signal_price`, no una validación de fills.
- **El delta comparable (backtest `signal_price` vs original `next_open`) es +3.889,22.** De él, **+3.069,04 (78,91%) es el fill `signal_price` vs `next_open`** y **+820,18 (21,09%) es el bundle de parámetros**; el bundle no se puede repartir por parámetro con las identidades de coste.
- **El delta live aparente es +4.222,44, pero no es comparable con el +3.889,22.** La cuenta viva suma +333,22 de sizing/equity frente al harness `signal_price`; los fees live vs original son **+116,56** y el MOC live **+3,00**. El slippage live **no está identificado**.
- **A 2× la manual next_open queda en +1.014,74, con DD 2.284,92 > 2.000.** La original 2× queda en +347,38 con DD 2.064,14. Ninguna pasa un gate DD<2.000; la signal_price 2× (+3.954,80, DD 1.371,14) no es ejecutable. **El 2× es overlay de coste, no un ledger independiente.**
- **El 62/72 es una identidad de redondeo, no calibración de fills.** La identidad determinista es **72/72**; **54/63** es el set ejecutable; los 10 no-1 son redondeo. El MOC actual está a 0; la propuesta es 1/2 ticks.

## 1. Evidencia de la lectura viva

| Elemento | Valor observado | Evidencia |
|---|---|---|
| PID / inicio | **16016** · `2026-11-25T17:16:56.8276027-06:00` | `Win32_Process` + `Get-Process` |
| Uptime antes / después | 334.129,578 s → 334.130,431 s | misma captura before/after |
| Comando | `C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `Win32_Process`; sin `--profile` |
| Entorno | **no expuesto** | `Win32_Process` no devuelve env; no se leyó memoria del proceso |
| Listener | `127.0.0.1:8765` LISTENING; conexión establecida desde PID 4224 | `netstat -ano` before/after |
| Config viva | `profiles/live_8765/config.json`; SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; mtime **`2026-11-25T18:37:37-0600`** | hash + stat before/after |
| API `/api/config` | HTTP 200; SHA-256 del body **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`**; `settings` == disco | evidencia `evidence/api_config.json` |
| `data/config.json` | SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; **no** es la config servida | hash |
| `/api/health` | `ok` | HTTP 200 |
| `/api/status` | `status=stopped`, `mode=paper`, sesión `2026-06-30`, posición `null` | HTTP 200 |
| `/api/stats` | **72 trades**, neto **4.883,88**, fees **295,12**, DD **1.330,82** (4,77%) | HTTP 200 |
| Config/DB sin cambios | config hash igual; DB/WAL/SHM tamaño y mtime iguales | before/after |
| Log | +251 bytes | access log del servidor por nuestras 4 GET; no es escritura nuestra |

**Proceso y config:** el proceso arrancó el **2026-11-25 17:16:56 -06:00**. El fichero de config tiene mtime **18:37:37 -06:00**, posterior al arranque; el log de la misma instancia registra un `PUT /api/config` 200 y un `POST /api/bot/start` al inicio. La API actual coincide con el disco; el body del PUT no queda en el log, así que la causalidad exacta del cambio de las 18:37 no se puede reconstruir desde el log.

**Entorno:** el comando no incluye `--profile` ni `YED_PROFILE_DIR`; Windows no expone el entorno de otro proceso por `Win32_Process`. **Dato que falta:** las variables `YED_PROFILE_DIR`/`YED_CONFIG_PATH`/`YED_DB_PATH` del PID 16016. La identificación del perfil se apoya en que `GET /api/config.settings` es exactamente `profiles/live_8765/config.json`, y en que `data/config.json` difiere; no se abrió la DB para confirmar la ruta.

## 2. Baseline: “original establecida”

| Elemento | Valor |
|---|---|
| Ruta canónica | `docs/protocolo_backtest.lock.json` |
| Fecha / protocolo | **2026-11-20** · protocolo **1.2** · SHA-256 **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`** |
| Settings | 5 contratos · max_sl 200 · validez 150 · retest 12 · TP 3R · `or_mid`/`close` · `next_open` · 0,62/lado · 1 tick |
| Medición 1× | `reports/autoloop/_fresh_original_1x.json` · 38 trades · **+661,44** · DD 1.967,82 · PF 1.13 · fees 178,56 |
| Medición 2× | `reports/autoloop/_fresh_original_2x.json` · 38 trades · **+347,38** · DD 2.064,14 · PF 1.07 · fees 357,12 |
| Dataset de la medición | `data/bars.csv`; SHA-256 **`1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`**; W1–W6, 362 sesiones, 25.000 USD |
| Rol resuelto | **Lock = autoridad de parámetros; R3 = baseline económico único** (2026-11-30) |

**Caveat de baseline:** Resuelto 2026-11-30: `data/real/bars_mnq_nq_es_1m.csv` y `data/bars.csv` son el mismo fichero (SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`); el lock lo usa raw y R3 adjusted. El ajuste es aditivo por contrato y desplaza 438210 de 454590 barras operables (96,40%); §4.4/G3 exige las mismas operaciones. R3 es el baseline económico; el lock es la autoridad de parámetros.  
**Aviso de perfil físico:** profiles/backtest_real/config.json tiene 210/24 en disco; la original canónica aplica el parche 150/12 en memoria. No es el baseline sin el parche.

### 2.1 Resolución única (2026-11-30)

**Recomendación:** R3 2026-11-26 es el baseline económico único de la comparación; el lock 2026-11-20 queda como autoridad de parámetros/protocolo, no como baseline PnL alternativo.

| Dimensión | Lock 2026-11-20 | R3 2026-11-26 | Qué cambia |
|---|---|---|---|
| Parámetros | 5/200/150/12 · TP 3R · `or_mid`/`close` · `next_open` | mismos parámetros efectivos | **0 diferencias económicas**; 3 no económicas (`csv_path`, `series_mode`, `replay_speed`) |
| Fichero | `data/real/bars_mnq_nq_es_1m.csv` raw | `data/bars.csv` adjusted | **mismo SHA-256 `1cc455e937e6…`**; 462.150 filas; 368 sesiones de calendario |
| Serie | raw | adjusted | **438.210/454.590 barras operables desplazadas (96,40%)**; offset aditivo por contrato; máximo 1.725,25 pts en MNQ/NQ y 396,50 en ES |
| PnL | 0 operaciones; `frozen-not-executed` | 38 operaciones; **+661,44 / +347,38**; DD 1.967,82 / 2.064,14 | el lock aporta **0**; R3 aporta **100%** del comparador |
| Comparación | no definida sin PnL | +820,18 vs manual `next_open` | **ninguna cifra publicada cambia** |

**Qué cambia exactamente:** El lock no tiene PnL ejecutado; R3 aporta las 38 operaciones. Usar el lock como comparador dejaría la comparación indefinida; usar R3 no cambia ninguna cifra publicada. El delta esperado bajo G3 es 0,00 porque el fichero es el mismo y el ajuste es aditivo por contrato; no se ejecutó un rerun para medirlo.

**Delta económico lock → R3:** medido, **no disponible** (el lock no se ejecutó); esperado bajo §4.4/G3, **0,00 USD**; no se ejecutó un rerun raw/adjusted. El lock declara `file_sha256: null`, así que no hay prueba histórica de qué fichero leyó; el fichero actual en su ruta es byte a byte el de R3.

**Perímetro:** 362 sesiones operables; 6 sesiones de roll excluidas (2025-03-13, 2025-06-12, 2025-09-11, 2025-12-11, 2026-03-12, 2026-06-10); sin holdout (`holdout_used=false`).

## 3. Diff parámetro a parámetro

| Categoría | Viva | Original | Estado |
|---|---|---|---|
| Universo | MNQ / NQ / ES; paper; live_enabled=false | MNQ / NQ / ES; paper; live_enabled=false | same |
| Timeframe / ORB | señal 1m; confirmación 15m; ORB 09:00–10:00 NY; ancho máx 1,2% | señal 1m; confirmación 15m; ORB 09:00–10:00 NY; ancho máx 1,2% | same |
| Umbrales de señal | buffer 2; rango mín 10; SMT activo (pivote 5, ventana 60, tol 8, ruptura 2) | buffer 2; rango mín 10; SMT activo (pivote 5, ventana 60, tol 8, ruptura 2) | same |
| Entrada / retest / validez | or_retracement 0,382; touch; retest 24; validez 210 | or_mid; close; retest 12; validez 150 | different |
| Sizing / qty | máx 8 contratos; 1% riesgo; 3 trades/día; 1 concurrente; 25k | máx 5 contratos; 1% riesgo; 3 trades/día; 1 concurrente; 25k | different |
| Caps / SL / TP | max_sl 300 ticks; TP 2R; SL structural + 4 ticks; ATR 14×1,2 | max_sl 200 ticks; TP 3R; SL structural + 4 ticks; ATR 14×1,2 | different |
| Ventanas horarias | 09:00–15:30; cierre 15:55; cooldown 5; sin exclusiones | 09:00–15:30; cierre 15:55; cooldown 5; sin exclusiones | same |
| Fees | 0,62/lado; 1,24 round-trip; sin exchange/regulatoria | 0,62/lado; 1,24 round-trip; sin exchange/regulatoria | same |
| Slippage / fill | 1 tick; max 4; fill_model=signal_price (base signal, +1 tick) | 1 tick; max 4; fill_model=next_open (base open, +1 tick) | different |
| MOC | close_at_session_end=true; cierre 15:55; ledger 0 slippage MOC | close_at_session_end=true; cierre 15:55; ledger 0 slippage MOC | cost-model-different |
| Datos / replay | data/bars.csv adjusted; replay 8,0 | data/real/bars_mnq_nq_es_1m.csv raw; replay 2,5 | different |

### 3.1 Diferencias materiales

| Parámetro | Viva | Original | Económico |
|---|---|---|---|
| `execution.fill_model` | `signal_price` | `next_open` | sí |
| `feed.csv_path` | `data/bars.csv` | `data/real/bars_mnq_nq_es_1m.csv` | no |
| `feed.replay_speed` | `8.0` | `2.5` | no |
| `feed.series_mode` | `adjusted` | `raw` | no |
| `risk.max_contracts` | `8` | `5` | sí |
| `risk.max_sl_ticks` | `300` | `200` | sí |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | sí |
| `strategy.entry_trigger` | `touch` | `close` | sí |
| `strategy.retest_tolerance_ticks` | `24` | `12` | sí |
| `strategy.setup_validity_minutes` | `210` | `150` | sí |
| `strategy.tp_rr` | `2.0` | `3.0` | sí |

**Conteo:** 8 diferencias económicas y 3 no económicas (dataset/replay).  
**Defaults equivalentes:** min_stop_or_ratio=0, entry_exclusion vacío y retest_depth=1,0 son defaults equivalentes; or_retracement_pct no está activo en el baseline or_mid.

**Dataset/replay:** el lock y R3 apuntan a ficheros byte a byte idénticos; solo cambia `series_mode` (raw vs adjusted) y la velocidad de replay. Cuantificación y resolución en §2.1; no hay delta económico medido.

## 4. PnL 1× / 2× — el 2× es overlay de coste

| Variante | Fill | Trades | Net 1× | Net 2× | DD 1× | DD 2× | Fees 1× | Fees 2× |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Original | next_open | 38 | 661,44 | 347,38 | 1.967,82 | 2.064,14 | 178,56 | 357,12 |
| Manual next_open | next_open | 72 | 1.481,62 | 1.014,74 | 2.054,46 | 2.284,92 | 262,88 | 525,76 |
| Manual signal_price | signal_price | 72 | 4.550,66 | 3.954,80 | 1.330,82 | 1.371,14 | 267,84 | 535,68 |
| **Cuenta paper viva** | signal_price | 72 | 4.883,88 | **no medido** | 1.330,82 | — | 295,12 | — |

**2× = overlay de coste, no ledger independiente.** Los nets y fees 2× reprecian el mismo ledger 1× con comisión 1,24/lado y slippage 2 ticks; no se añade un ledger nuevo. La cuenta viva 2× **no se ejecutó**.

**Cuenta viva:** neto +4.883,88, fees 295,12, 238 contratos, DD 1.330,82 (4,77%), PF 1.55, win rate 47.22%. No es el harness: la cuenta continua tiene 238 contratos y el harness 216; la diferencia +333,22 es sizing/equity, no fill.

**2× (overlay):** la manual next_open cae a +1.014,74 y DD 2.284,92; la original a +347,38 y DD 2.064,14. La signal_price 2× +3.954,80 y DD 1.371,14, pero no es ejecutable. La cuenta viva 2× **no se ejecutó**.

## 5. Puente de atribución

**Alcance:** el delta comparable **+3.889,22** es backtest `signal_price` vs original `next_open` sobre el mismo dataset; el delta live aparente **+4.222,44** es la cuenta paper viva vs original. Son escalas distintas: no se suman ni se mezclan.

| Componente | USD | % del delta comparable | Alcance / estado |
|---|---:|---:|---|
| Delta comparable signal_price vs original | 3.889,22 | 100,00% | comparable; medido |
| Fill signal_price vs next_open | 3.069,04 | 78,91% | comparable; medido |
| Bundle de parámetros next_open vs original | 820,18 | 21,09% | comparable; medido como bundle |
| Cuenta viva vs harness signal_price | 333,22 | — | live; sizing/equity |
| No ejecutables en la cuenta viva | 4.028,88 | 82,49% del neto viva | live; medido |
| Ejecutables en la cuenta viva | 855,00 | — | live; medido |

**Lectura comparable:** el fill explica **78,91%** del delta comparable; el bundle de parámetros, **21,09%**. El bundle no se reparte por parámetro con las identidades de coste: esas identidades solo separan fees, slippage y MOC. El delta live aparente no se reparte con estas identidades; sus componentes live se detallan en 5.2.

### 5.1 Alcance comparable

| Divergencia | Magnitud medida | Estado |
|---|---:|---|
| fill_model signal_price vs next_open | 3.069,04 | medido en backtest comparable |
| bundle de parámetros con next_open | 820,18 | medido como bundle; no aislado |
| max_contracts 8 vs 5 | — | exposición medida; PnL no identificado |
| max_sl_ticks 300 vs 200 | — | exposición medida; PnL no identificado |
| tp_rr 2 vs 3 | — | resultado medido; confundido |
| entrada/retest/validez | — | cobertura medida; PnL next_open no separado |
| fees 0,62/lado (comparable next_open) | 84,32 | medido; componente del bundle |
| slippage 1 tick (comparable next_open) | 68,50 | medido; comparable |
| MOC 0 vs 1/2 ticks (comparable next_open) | 2,00 (total 8,00 vs original 6,00) | medido el qty; coste supuesto |
| dataset / replay | — | no medido; mismo fichero, solo serie |

**No identificado:** contribución causal de `max_contracts`, `max_sl_ticks`, `tp_rr`, `entry_reference`/`trigger`, `retest_tolerance`, `setup_validity` por separado. Los valores de sizing/stop/TP son exposiciones y resultados medidos, no contribuciones aisladas.

### 5.2 Alcance live

| Divergencia | Magnitud medida | Estado |
|---|---:|---|
| sizing 8 vs 5 / equity compuesto | 333,22 | medido; reconciliación |
| fees live vs original | 116,56 (84,32 bundle + 32,24 sizing) | medido; 84,32 bundle + 32,24 sizing |
| slippage live | — | no identificado |
| MOC live vs original | 3,00 (total live 9,00 vs original 6,00) | medido el qty; coste supuesto |

**Fees live vs original:** 295,12 − 178,56 = **116,56**, compuesto por **84,32** de bundle (`262,88 − 178,56`) y **32,24** de sizing (`295,12 − 262,88`). El puente `next_open` no es un ledger live.

**MOC live:** **9,00** total vs **6,00** original; delta **3,00** a 1×. A 2× sensibilidad: 18,00 vs 12,00 (delta 6,00), no ejecutado.

**Slippage live:** **no identificado**. 68,50 es la diferencia comparable `next_open` manual vs original; no se usa como slippage live.

### 5.3 El 62/72

El `fill_audit` de la DB tiene **62/72** slips exactamente +1 tick, 4 por debajo y 6 por encima (media 1,0083, SD 0,0957, min 0,68, max 1,48). La identidad determinista `entry=round((signal+1 tick)/tick)*tick` se cumple en **72/72**; **54/63** es el set ejecutable; los 9 no-fills incluyen 8 exactos +1 y 1 redondeo. **No es validación de fills.**

Los 9 `never_fillable_before_exit` aportan **+4.028,88 (82,49%)** de la cuenta viva, con 38 contratos y 9/9 ganadores a TP. Con `next_open` y salidas fijas, el grupo aporta +2.424,38; el total fijo es +2.023,88 y el harness next_open que re-simula salidas da +1.481,62. La diferencia entre +2.023,88 y +1.481,62 (542,26) es el efecto de re-simular salidas, no solo la entrada.

### 5.4 Coste 1×→2× y MOC (overlay)

| Variante | Δ 1×→2× | Δ fees | Δ slippage / no-fee |
|---|---:|---:|---:|
| Original | -314,06 | 178,56 | 135,50 |
| Manual next_open | -466,88 | 262,88 | 204,00 |
| Manual signal_price | -595,86 | 267,84 | 328,02 |

**2× = overlay de coste, no ledger independiente.** En la manual next_open el Δ −466,88 se descompone exactamente en 262,88 fees + 204,00 slippage. En la original, −314,06 = 178,56 + 135,50. En signal_price, −595,86 = 267,84 fees + 328,02 no-fee; el overlay se apoya en un **re-run** con posible cambio de qty/salidas, por lo que se marca como overlay con caveat. Los fees/nets 2× no son un ledger 2× independiente.

| Variante | MOC qty | Falta 1× | Falta 2× | Net 1× con MOC | Net 2× con MOC |
|---|---:|---:|---:|---:|---:|
| Original | 12 | 6,00 | 12,00 | 655,44 | 335,38 |
| Manual next_open | 16 | 8,00 | 16,00 | 1.473,62 | 998,74 |
| Cuenta viva | 18 | 9,00 | 18,00* | 4.874,88 | no medido |

\* 2× de la cuenta viva no ejecutado; 18,00 es la sensibilidad si el qty MOC no cambia. El ledger actual costea MOC a 0; la propuesta 1/2 ticks.

## 6. Mejoras priorizadas por rentabilidad

Ninguna es una mejora demostrada; el orden es de **esperanza medida**, no de promoción. La muestra es in-sample W1–W6 y el ruido no permite adoptar.

Los 2× de esta sección se reportan como **overlay de coste** del ledger 1×; no son un ledger independiente.

### 1. `retr30` — candidate_not_adopted

**Cambio:** strategy.or_retracement_pct: 0,382 → 0,30; el resto de la viva no cambia.

**Impacto estimado:** +2.809,48 USD a 1× (+2.936,96 a 2×) y −371,04 de DD frente a la manual, con OOS +610,04; es la única variante de 32 con OOS positivo y DD<2.000.

**Evidencia:** 68 ops · 1× 4.291,10 · 2× 3.951,70 · DD 1× 1.683,42 · DD 2× 1.750,84 · OOS 610,04 · p 0.1396

**Riesgo:** Selección entre 32 variantes; p=0,1396 y IC95% incluye cero; OOS de solo 12 ops; W3 −1.354,60 y concentración en W4 3.585,78; no hay corrección familiar.

**Condición de validación:** Pre-registrar 1.286 sesiones (o el N80 que fije el forward) con next_open y coste 1×/2×; exigir OOS positivo, DD<2.000 y p<0,05 antes de promover. 742 no alcanza: MDE 7.582,81 > 2.809,48.  
**Gate:** No adoptar con 362; no promover hasta replicar OOS y pasar 2× con DD<2.000.

### 2. `p1_reset` — risk_control_hypothesis_not_promotable

**Cambio:** max_contracts 8→5; max_sl_ticks 300→200; tp_rr 2,0→3,0; entry_reference or_retracement→or_mid; entry_trigger touch→close; mantener 210/24 y next_open.

**Impacto estimado:** +510,64 USD y −106,64 de DD frente a la manual en la muestra completa; +1.330,82 y −20,00 frente a la original.

**Evidencia:** 46 ops · 1× 1.992,26 · 2× 1.607,02 · DD 1× 1.947,82 · DD 2× 2.044,14 · OOS -1.875,44

**Riesgo:** El OOS es −1.875,44 (13 ops): la ventaja es in-sample; 2× DD 2.044,14 > 2.000; el bundle de cinco cambios no aísla el efecto; W5/W6 negativas.

**Condición de validación:** No promover: el OOS ya es negativo. Si se quiere un control de riesgo, pre-registrar 2.021 sesiones frente a la original (o 61.753 frente a la manual) y exigir OOS positivo; 742 solo detecta efectos >4.501,70/9.548,54.  
**Gate:** No adoptar; no es una mejora de rentabilidad demostrada.

### 3. `validity_240` — coverage_pilot_not_promotable

**Cambio:** strategy.setup_validity_minutes: 210 → 240 (la evidencia mide 150→240 sobre la original; el tramo 210→240 no está medido).

**Impacto estimado:** +1.034,52 USD y −384,38 de DD frente a la original, con 51 ops; mejora cobertura (6/6 ventanas) pero no la concentración.

**Evidencia:** 51 ops · 1× 1.695,96 · DD 1× 1.583,44

**Riesgo:** Medido sobre la original 150→240, no sobre la viva 210→240; W4 aporta 119,9 % del neto; W5/W6 negativas; P2 de concentración falla; tier C y promotion=false.

**Condición de validación:** Piloto de cobertura, no de rentabilidad: 742 sesiones con next_open, 2×, ≥24 ops y ≥5/6 trimestres activos; calcular potencia con la SD observada antes de promover. Sin N80 persistido, no se puede fijar un número con la evidencia actual.  
**Gate:** No adoptar; no pasar el gate de concentración ni el OOS.

### Cambios de validación, no de estrategia

- **Usar `next_open` como fill primario** y `signal_price` solo como contabilidad. El fill signal explica 78,91% del delta aparente y 82,49% del neto viva viene de trades no ejecutables.
- **Congelar `COST-1X2X-20261129`** con MOC 0 o 1/2; la propuesta es 1/2. El 2× next_open falla DD<2.000 (2.284,92); la original 2× también (2.064,14).
- **No promover con 362 sesiones.** `retr30` requiere 1.286,5 sesiones (742 no alcanza); `P1` requiere 61.752,9 frente a la manual; `validity_240` es tier C y falla concentración.

## 7. Decisiones que solo puede tomar el usuario

**Resuelta (2026-11-30) — baseline:** R3 2026-11-26 es el baseline económico único de la comparación; el lock 2026-11-20 queda como autoridad de parámetros/protocolo, no como baseline PnL alternativo.  
Razón: El lock fija los parámetros, pero está frozen-not-executed y no tiene PnL; R3 sí tiene 38 operaciones ejecutadas. Además, el fichero del lock y el de R3 son byte a byte el mismo; solo cambia raw vs adjusted.  
Efecto: No se recalcula ninguna cifra. El lock aporta 0 operaciones y R3 las 38; la comparación manual next_open vs original sigue en +820,18.

**Pendientes (5):**

- **¿0,62/lado es all-in o falta exchange/clearing/regulatoria?**  
  Razón: El ledger solo tiene commission_per_contract_side=0,62; no hay línea de exchange/regulatoria.  
  Default de este informe: No asumir; si no es all-in, el 1× está subestimado.  
  Impacto: Afecta a todos los nets y al 2×.
- **¿MOC 0 o 1/2 ticks?**  
  Razón: El ledger actual cierra a close con 0 slippage; el modelo auditado propone 1/2.  
  Default de este informe: Propuesta 1/2; el legacy 0 queda cuantificado.  
  Impacto: Cuenta viva: 9,00 a 1× y 18,00 a 2× si el qty no cambia; original 6/12; manual next_open 8/16.
- **¿Se acepta next_open como fill primario y signal_price solo contable?**  
  Razón: signal_price produce 4.550,66 y 82,49% del neto viva viene de 9 trades no ejecutables al nivel signal.  
  Default de este informe: Recomendado next_open; signal_price no debe usarse para promover.  
  Impacto: El delta aparente cae de 3.889,22 a 820,18.
- **¿Se mantiene el gate DD < 2.000 USD?**  
  Razón: Manual next_open 2× DD 2.284,92; original 2× DD 2.064,14; signal_price 2× 1.371,14 pero no ejecutable.  
  Default de este informe: Sí; el 2× next_open falla.  
  Impacto: Bloquea la promoción de la manual y de P1.
- **¿Se reinicia el motor para forward?**  
  Razón: El proceso está vivo pero /api/status=stopped y la sesión terminó en 2026-06-30; no se tocó.  
  Default de este informe: No en este encargo; decisión separada.  
  Impacto: No hay forward nuevo sin reinicio y pre-registro.

## 8. Restricciones y verificación

- No se reinició, paró ni reconfiguró el 8765; el PID/start no cambiaron.
- Solo se enviaron 4 GET (`health`, `config`, `status`, `stats`); 0 PUT/POST/DELETE.
- No se abrió SQLite; no se escribió config/DB. La DB/WAL/SHM conservaron tamaño y mtime.
- El log del servidor creció +251 bytes por el access log de las GET; no es una escritura nuestra.
- No se ejecutó forward/replay/backtest/paper; no se usó H1; no hay commit.
- El motor está `stopped`; no se arrancó. El 8765 sigue vivo y intacto.

- La resolución lock/R3 es documental: no se ejecutó un rerun raw/adjusted ni se recalculó ningún PnL.

## 9. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `data/real/bars_mnq_nq_es_1m.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |
| `data/real/bars_mnq_nq_es_1m_roll_adjusted.manifest.json` | `882fee7a43d6dc73eef78509c8341f3d1865637f076f72b40145f40646b33245` |
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` | `624066755a85edcf7d45ebaac448bcefad8a2f31659b858ad4826ac762fb085a` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/autoloop/_fresh_original_2x.json` | `a6886e452fd0cb116fee5de8d4aba4a1f48a8abd1c2463af3591c91bc8f15c9a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` |
| `reports/autoloop/valoracion_manual_vs_original_20261127.json` | `49ccd389938c555fc575af92b471fe656ad5958711c0c3a7d759da48ecd4f5fb` |
| `reports/valoracion_8765_actual_20261129/live_capture_20261129.json` | `c2f18eca0bf4c5c1c043f0d9c85bd11003a7784f060979352b44166e9a59d571` |
| `reports/valoracion_8765_actual_20261129/evidence/api_config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| `reports/valoracion_8765_actual_20261129/evidence/api_status.json` | `2a9a956b1717cc38c69d482dda7b096d9e6777e4259053fd583d30b430b5097e` |
| `reports/valoracion_8765_actual_20261129/evidence/api_stats.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` |

## 10. Siguiente paso

1. Confirmar fee schedule real y MOC 0 vs 1/2.
2. **Resuelto 2026-11-30:** usar R3 2026-11-26 como baseline económico único, con los parámetros del lock 2026-11-20. No buscar un PnL del lock ni reabrir la comparación; el lock no se ejecutó.
3. Si se acepta `next_open` como primario, pre-registrar `retr30` con el N80 de 1.286,5 sesiones; no promover con 362.
4. No reiniciar el 8765 para forward sin una decisión explícita y un pre-registro nuevo.

