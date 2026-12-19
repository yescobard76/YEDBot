# Auditoria 8765 — configuracion manual viva vs original establecida

**Fecha:** 2026-12-05  
**Estado:** `read_only_completed` · solo lectura · sin runs · sin commit  
**Proceso:** PID **16016** en `127.0.0.1:8765` · motor `stopped` · modo `paper`  
**Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`  
**Original:** lock `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` · materializacion `fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49`

---

## 0. Veredicto en una frase

La configuracion manual viva del 8765 **no demuestra superioridad** sobre la original: gana **+820,18 USD** en el ledger comun `next_open` (362 sesiones), pero el IC95 incluye cero (p **0,7266**), el DD es **+86,64 USD peor**, el OOS sigue negativo (**-668,00**) y en las **32 senales comunes pierde -2.680,74**. La ventaja agregada es **cobertura de senales**, no mejor ejecucion. No hay base para cambiar el 8765 ni para activar LIVE.

**Matiz de hash:** el `1b981d...` del encargo es la **config viva**, no la original. La original establecida es el lock `55d898...` y su materializacion read-only `fc6453...`; el diff se hace contra esta ultima. Comparar `1b981d` contra si misma daria un diff vacio.

---

## 1. Alcance y garantias

| Elemento | Resultado |
|---|---|
| Fuente de la config efectiva | `GET /api/config.settings`, contrastado con `profiles/live_8765/config.json` |
| Proceso | PID 16016; `uvicorn server.main:app --host 127.0.0.1 --port 8765`; escucha `127.0.0.1:8765` |
| Estado del motor | `stopped`; `risk.blocked_reason = Motor detenido`; sin posicion ni ordenes |
| Modo | `paper`; `live.live_enabled=false`; broker `none`; entorno `demo` |
| Datos | CSV `data/bars.csv`; `series_mode=adjusted`; 151.530 velas 1m; hash `1cc455e9...` |
| Muestra de rentabilidad | W1-W6, 362 sesiones, 2025-01-10..2026-06-30; `next_open` raw; H1 no usado |
| Runs nuevos | Ninguno: sin backtest, replay, forward, paper ni orden |
| Escrituras | Solo este informe, su JSON y `SHA256SUMS`; nada en 8765, DB, pre-registro ni fase 0 |
| Commit | Ninguno |

**Limitacion de entorno:** no se pudo leer el entorno del proceso (psutil no esta instalado). La config efectiva se confirmo porque `GET /api/config.settings` es **identico** a `profiles/live_8765/config.json` (`api==live=True`) y distinto de `data/config.json` en 5 claves. La mtime del archivo vivo es posterior al arranque del proceso; por eso la prueba es el endpoint en memoria, no la mtime.

---

## 2. Configuracion efectiva viva (AHORA)

### 2.1 Proceso y estado

| Campo | Valor | Fuente |
|---|---|---|
| PID | **16016** (padre 8524, ya no existe) | `netstat` + `Get-CimInstance` |
| Arranque | 2026-11-25 17:16:56 | PowerShell `StartTime` |
| Comando | `python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `CommandLine` |
| Health | `{'status': 'ok', 'version': '1.0.0', 'time': 1796435067795}` | `GET /api/health` |
| Status | `stopped` · `paper` · `MNQ` | `GET /api/status` |
| Sesion | `{'date': '2026-06-30', 'or_start': '09:00', 'or_end': '10:00', 'timezone': 'America/New_York', 'trade_window_start': '09:00', 'trade_window_end': '15:30', 'close_time': '15:55'}` | `GET /api/status` |
| Equity / cum P&L | **29,883.88** / **4,883.88** | `GET /api/status.risk` |
| Max DD | **4.77%** (1,020.00 open) | `GET /api/status.risk` |
| Posicion / ordenes | `None` / `[]` | `GET /api/status` |

**Lectura:** el proceso esta vivo, pero **no esta operando**: el motor esta detenido y no hay posicion ni ordenes. Los trades de la DB son paper/replay historico, no una sesion en curso.

### 2.2 Parametros efectivos

Todos los valores de la tabla salen de `GET /api/config.settings` y coinciden con `profiles/live_8765/config.json` (`1b981d...`). No salen de `data/config.json` ni de `GET /api/config.defaults`.

| Bloque | Valores efectivos |
|---|---|
| Modo / simbolos | `paper`; MNQ; referencia NQ; comparacion ES; `live_enabled=false` |
| ORB / sesion | 09:00-10:00 ET; max width 1.2%; trade window 09:00-15:30; cierre 15:55 |
| SMT | enabled; pivot 5; window 60m; tolerance 8t; min break 2t; validity 120m; 1m; recovery |
| Estrategia | `YED ORB+SMT`; confirm 15m; close breakout; buffer 2; min range 10t; structural depth 3 |
| Filtros | `use_smt=True`; `require_close_breakout=True`; `require_recovery_close=True`; `allow_reentry=False` |
| Entrada | `entry_reference=or_retracement`; `or_retracement_pct=0.382`; `entry_trigger=touch`; retest depth 1.0; tolerance 24t |
| Frecuencia | validez 210m; reentry False |
| Stop / TP | `sl_mode=structural`; buffer 4t; ATR 14 x 1.2; `tp_rr=2.0` |
| Riesgo | 1,0%/trade; daily loss 3,0%; daily profit 0.0%; max trades 3; max concurrent 1; **max_contracts 8**; **max_sl_ticks 300**; `min_stop_or_ratio=0.0`; no-trade-after-losses 0; cooldown 5m; exclusion `-` |
| Ejecucion | tick 0,25 / 0,50 / point 2,00; comision 0,62/lado; slippage 1t; **fill_model `signal_price`**; partial fills False (ratio 0.6); max slippage 4t |
| Feed | provider `csv`; `data/bars.csv`; **series `adjusted`**; exclude roll True; **replay 8.0x**; loop True; start ``; latency 0 ms; `forward_window` ausente => false |
| Live | broker `none`; environment `demo`; account_ref ``; data_feed ``; `live_enabled=False`; confirmation `` |

### 2.3 Que se confirmo y que no

- **Confirmado:** `GET /api/config.settings` == `profiles/live_8765/config.json`; valores de estrategia, riesgo, ejecucion y feed exactos.
- **Confirmado:** `data/config.json` **no** es la config efectiva; difiere en `fill_model`, `max_contracts`, `entry_reference`, `entry_trigger` y `tp_rr`.
- **No confirmado directamente:** las variables de entorno `YED_PROFILE_DIR`/`YED_CONFIG_PATH`; no se pudo leer el entorno. La coincidencia exacta con el perfil y la DB viva es la evidencia disponible.
- **Confirmado:** el motor esta `stopped`, no hay posicion/ordenes; la config esta cargada en memoria y es consultable.

---

## 3. Original establecida y aclaracion de hashes

| Objeto | Path | SHA-256 | Papel |
|---|---|---|---|
| S1 | `profiles/live_8765/config.json + GET /api/config + GET /api/status` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Config efectiva viva, defaults, estado, stats nativos y trades. |
| S2 | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | Original establecida congelada (5/200/150/12, TP3, next_open). |
| S3 | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | `fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49` | Materializacion read-only de la original para el diff. |

La original efectiva es **5 contratos / SL 200 / validez 150 / retest 12 / TP 3.0 / `or_mid` / `close` / `next_open` / raw / replay 2.5**. La viva es **8 / 300 / 210 / 24 / TP 2.0 / `or_retracement` / `touch` / `signal_price` / adjusted / replay 8.0**. `or_retracement_pct=0.382` aparece en ambos, pero en la original es inerte porque usa `or_mid`; en la viva esta activo.

---

## 4. Diff clave por clave

12 diferencias: **11 efectivas** + `feed.forward_window` ausente/false (esquema). Clases: estrategia, riesgo, ejecucion, feed/entorno y operativa.

| # | Clave | Viva | Original | Clase | Efecto esperado / evidencia | Confianza |
|---:|---|---|---|---|---|---|
| 1 | `risk.max_contracts` | `8` | `5` | riesgo / sizing | Mas contratos deberian subir neto y DD. En la comparacion same-feed 8c vs 5c: 5c deja 1,500.24 (delta +18.62) y DD 1,993.78 (delta -60.68); 8c no anade neto medible y anade DD. En P1->P2 (5->10) el delta fue +479.52 de neto y +356.64 de DD. No es una ablacion aislada. [S4] [S5] [S8] | media |
| 2 | `risk.max_sl_ticks` | `300` | `200` | riesgo / stop | Un stop mas ancho evita stops prematuros pero aumenta la perdida por evento. Bajar 300->200 en la base viva: neto 13.26 (delta -1,468.36), DD 2,169.90; 300 es mejor en esta muestra. No es una ablacion limpia: cambia seleccion, precio y tamano. [S4] [S5] [S8] | media |
| 3 | `strategy.setup_validity_minutes` | `210` | `150` | estrategia / seleccion | Mas validez amplia la ventana y aumenta cobertura. Bajar 210->150: neto -1,033.74 (delta -2,515.36), DD 2,748.02, 58 ops. La viva 210 es una fuente grande de senales; no hay ablacion de una sola clave. [S4] [S5] [S8] | media |
| 4 | `strategy.retest_tolerance_ticks` | `24` | `12` | estrategia / seleccion | Mas tolerancia relaja el retest y aumenta entradas. Bajar 24->12: neto 1,322.74 (delta -158.88), DD 1,877.54 (mejor DD, peor neto). El efecto neto es pequeno y no esta aislado. [S4] [S5] | media |
| 5 | `strategy.entry_reference` | `or_retracement` | `or_mid` | estrategia / entrada | La referencia de entrada cambia seleccion y precio. El bundle original or_mid/close deja 118.06 (delta -1,363.56), DD 2,546.54. En las 32 senales comunes el precio de la viva empeora -3,422.00; la ventaja agregada viene de cobertura, no de mejor precio en las comunes. [S4] [S5] [S9] | media |
| 6 | `strategy.entry_trigger` | `touch` | `close` | estrategia / entrada | touch entra antes que close: mas senales y mas fills potenciales; no es una mejora de calidad por si misma. En el bundle or_mid/close el neto cae -1,363.56. La ventaja agregada no sobrevive OOS: -668.00, aunque mejora el -1,895.44 original. [S4] [S5] [S8] | media |
| 7 | `strategy.tp_rr` | `2.0` | `3.0` | estrategia / salida | TP 3.0 sube el payoff y baja el win rate; same-feed +2,036.54 (3,518.16 vs 1,481.62) y DD 1,756.52. Pero en el ledger ejecutable queda 645.62, OOS -1,130.34 y DD 2,487.12: el signo no sobrevive. [S4] [S5] [S11] | baja |
| 8 | `execution.fill_model` | `signal_price` | `next_open` | ejecucion / fill | signal_price sobreestima el resultado: 4,550.66 vs 1,481.62 con next_open en el mismo ledger (gap 3,069.04). No es alpha ni una mejora de estrategia; es supuesto de fill. La DB viva nativa suma 4,883.88 y tampoco es un fill independiente. [S4] [S5] [S7] [S9] | alta |
| 9 | `feed.csv_path` | `data/bars.csv` | `data/real/bars_mnq_nq_es_1m.csv` | feed / entorno | El ledger comun usa el mismo raw para ambos brazos, asi que esta diferencia se neutraliza y no se le atribuye P&L. No hay A/B nativo limpio del path. No cuantificable con la evidencia actual. [S1] [S3] [S4] [S12] | media |
| 10 | `feed.series_mode` | `adjusted` | `raw` | feed / entorno | adjusted vs raw no tiene A/B puro en la viva. El offset de roll es constante por contrato y los trades son intradia: 71/71 trades R33 sin cambio de offset. Se espera neutral para P&L, pero no esta medido de forma nativa. No cuantificable con la evidencia actual. [S3] [S12] | media |
| 11 | `feed.replay_speed` | `8.0` | `2.5` | operativa | Solo cambia el tiempo de pared del replay. 8x vs 1x: secuencia de trades identica, delta 0.00. No es una palanca de rentabilidad. [S4] [S5] [S8] | alta |
| 12 | `feed.forward_window` | `<ausente>` | `False` | esquema | La viva no trae la clave; el default efectivo es false. La original la materializa en false. No hay efecto de estrategia ni de P&L. [S1] [S3] | alta |

**No diferencias relevantes:** comision 0,62/lado, slippage 1 tick, tick/point values, capital 25.000, max trades 3, max concurrent 1, horario, SMT, ORB y cooldown son iguales. `min_stop_or_ratio=0.0` en ambas.

---

## 5. Rentabilidad relativa

### 5.1 Ledger comun `next_open`

Misma muestra raw W1-W6, 362 sesiones, 2025-01-10..2026-06-30, `next_open`, 0 no-fills primarios; H1 no usado. **No se ejecuto nada nuevo**: las cifras salen de `resultados_comparacion.json` y `TABLAS.md`.

| Metrica | Original | Viva 8765 | Delta (viva - original) |
|---|---:|---:|---:|
| Operaciones | 38 | 72 | +34 |
| Neto USD | **661.44** | **1,481.62** | **+820.18** |
| PF | 1.13 | 1.17 | +0.04 |
| Max DD USD | 1,967.82 | 2,054.46 | +86.64 |
| Win rate | 31.58% | 47.22% | +15.64 pp |
| Expectancy USD | 17.41 | 20.58 | +3.17 |
| Payoff (avg win / avg loss) | 2.45 | 1.31 | -1.14 |
| Avg win / avg loss | 470.14 / -191.55 | 301.22 / -230.52 | — |
| Avg R | 0.13 | 0.15 | +0.02 |
| Fees USD | 178.56 | 262.88 | +84.32 |
| OOS W5+W6 | -1,895.44 | -668.00 | +1,227.44 |
| Ex-W4 | -1,372.68 | -1,120.36 | +252.32 |
| W4 share | 307.53% | 175.62% | -131.91 pp |
| Bloques positivos | 3/6 | 3/6 | +0 |

**Significancia:** delta +820,18 USD; IC95 **[-3.646,70; +5.451,06]**; p bilateral **0,7266**; no significativo (bootstrap por bloques, [S5]).

### 5.2 De donde viene la diferencia

| Grupo | n | Neto | Lectura |
|---|---:|---:|---|
| Senales comunes | 32 | viva **-661.56** / original **2,019.18** | delta **-2,680.74**; la viva pierde en las comunes |
| Solo viva | 40 | +2,143.18 | cobertura adicional; explica el grueso de la ventaja |
| Solo original | 6 | -1,357.74 | senales que la viva no toma |
| Total | 72 / 38 | +1,481.62 / +661.44 | cuadra con 5.1 |

**Lectura:** la ventaja agregada no viene de ejecutar mejor las mismas senales; viene de tomar 40 senales extra (+2.143,18) y de que las 6 solo-original restan -1.357,74. En las 32 comunes, la viva pierde -2.680,74. Es **cobertura**, no alpha de ejecucion.

### 5.3 La DB nativa no es el ledger de decision

| Vista | Trades | Neto | PF | DD | Win | Expectancy | Fees |
|---|---:|---:|---:|---:|---:|---:|---:|
| DB paper nativa (`signal_price`) | 72 | **4,883.88** | 1.55 | 1,330.82 | 47.22% | 67.83 | 295.12 |
| `signal_price` controlado | 72 | 4,550.66 | 1.58 | 1,330.82 | 47.22% | 63.20 | 267.84 |
| `next_open` (decision) | 72 | 1,481.62 | 1.17 | 2,054.46 | 47.22% | 20.58 | 262.88 |

La DB nativa tiene **72 trades**, **238 contratos** y **295.12** de fees; el controlado `signal_price` tiene 216 contratos y 267,84 de fees. La diferencia **+333.22** es sizing/capital compuesto, no un fill distinto. El gap de fill real es **+3,069.04** entre `signal_price` controlado y `next_open`. No usar la DB como prueba de fills.

### 5.4 Coste 2x

| Brazo | Trades | Neto | PF | DD | Win | Expectancy |
|---|---:|---:|---:|---:|---:|---:|
| Original 2x | 38 | 347.38 | 1.07 | 2,064.14 | 31.58% | 9.14 |
| Viva 2x (`next_open`) | 72 | **1,014.74** | 1.11 | **2,284.92** | 47.22% | 14.09 |

**Delta 2x:** +667.36 de neto y +220.78 de DD. El ranking se mantiene, pero el DD de la viva **2.284,92 > 2.000**: no pasa el umbral de riesgo. El 2x es una re-simulacion de coste, no forward.

### 5.5 Veredicto de rentabilidad

La viva gana en el punto estimado (+820.18, PF 1.17 vs 1.13, expectancy 20.58 vs 17.41), pero no es significativa (p 0.7266, IC95 incluye cero), tiene peor DD (+86.64), OOS negativo (-668.00) y en las 32 senales comunes pierde -2,680.74. La ventaja agregada es cobertura de senales, no mejor ejecucion. No hay base para cambiar el 8765.

**No cuantificable con la evidencia actual:** el efecto nativo de `feed.csv_path`/`series_mode` en la viva (el ledger comun lo neutraliza; no hay A/B nativo), el efecto aislado de `max_contracts` en 8c, y el de `min_stop` en la viva 8/300/210/24 (solo hay P2 10/200). Para cuantificarlos haria falta una ablacion de una sola clave, mismo feed/coste, bootstrap por bloques y, para el forward, una muestra prospectiva.

---

## 6. Mejoras priorizadas por rentabilidad esperada

La tabla esta ordenada por **prioridad de rentabilidad esperada**, no solo por el delta bruto: R30 se deja al final por ser control y fallar gates, y min_stop no es cuantificable en la viva. La columna Confianza corrige por muestra, gates y riesgo: no es lo mismo un numero alto in-sample que una mejora promotable.

| # | Mejora | Delta neto vs viva | Delta DD | Evidencia | Confianza | Estado |
|---:|---|---:|---:|---|---|---|
| 1 | **or_retracement_pct 0.382 -> 0.33 (R33)** | +4,948.30 | -616.34 | TABLAS: retr33 72 ops, +6,429.92, PF 1.96, DD 1,438.12, WR 51.4%, OOS +509.28, ex-W4 +2,292.08, W4 64.35%, 5/6 bloques. A 2x real 6,146.82, pero G9 falla 4/6 por W6 -37.14. | baja | candidata; no produccion |
| 2 | **or_retracement_pct 0.382 -> 0.34 (R34)** | +4,787.00 | -538.06 | TABLAS: retr34 73 ops, +6,268.62, PF 1.98, DD 1,516.40, WR 53.4%, OOS +543.30, ex-W4 +2,803.34, W4 55.28%, 4/6 bloques. A 2x cota 5,849.74 y 4/6. | baja | sensibilidad; no promocionable |
| 3 | **tp_rr 2.0 -> 3.0** | +2,036.54 | -297.94 | TABLAS: viva_tp3 72 ops, +3,518.16, PF 1.38, DD 1,756.52, WR 44.4%. Ejecutable 645.62; OOS -1,130.34; DD 2,487.12. | baja | no adoptar |
| 4 | **risk.min_stop_or_ratio 0.0 -> 0.25 sobre la viva** | n/d | n/d | La evidencia disponible es P2 10/200 (17 ops, +4,202.20, PF 4.25, DD 946.38) y una base 10c/TP3, no la viva 8c/TP2. No esta medido en la viva 1b981d. En la variante viva+SL300 el delta +1,786.66 tiene W5 = 83.8% del total y rechaza todos los qty>5 (confusor de sizing). | baja | hipotesis; no cuantificable en la viva actual |
| 5 | **max_contracts 8 -> 5 (overlay de riesgo)** | +18.62 | -60.68 | TABLAS: viva_5c 72 ops, +1,500.24, PF 1.18, DD 1,993.78; viva_8c +1,481.62, DD 2,054.46. | media | overlay de riesgo; no alpha |
| 6 | **Mantener 210/24, or_retracement/touch y SL300** | +0.00 | +0.00 | TABLAS: viva_validity150 -1,033.74; viva_entry_orig 118.06; viva_stop200 13.26; viva_retest12 1,322.74. | media | defensiva; no sube rentabilidad |
| 7 | **Usar next_open como ledger de decision** | n/d | n/d | S4/S5: viva_signal_price 4,550.66; viva_8c 1,481.62; S9: DB 4,883.88 vs signal_price controlado 4,550.66, diferencia 333.22 por sizing/capital (238 vs 216 contratos). | alta | prerrequisito de medicion |
| 8 | **or_retracement_pct 0.382 -> 0.30 (R30, control)** | +2,809.48 | -371.04 | TABLAS/estres: R30 68 ops, +4,291.10, PF 1.67, DD 1,683.42, W4 83.56%, ex-W4 705.32; G6/G7 FAIL. | baja | control; no mejora |

### 6.1 or_retracement_pct 0.382 -> 0.33 (R33)

- **Cambio:** strategy.or_retracement_pct = 0.33; el resto igual a la viva 1b981d.
- **Mecanismo:** Retroceso mas superficial (33% del OR frente a 38.2%): entra antes en la misma geometria, mejora el precio de entrada y la seleccion. En la muestra hace 72 ops, +6,429.92, PF 1.96, DD 1,438.12 y OOS +509.28.
- **Evidencia:** TABLAS: retr33 72 ops, +6,429.92, PF 1.96, DD 1,438.12, WR 51.4%, OOS +509.28, ex-W4 +2,292.08, W4 64.35%, 5/6 bloques. A 2x real 6,146.82, pero G9 falla 4/6 por W6 -37.14. [S4] [S5] [S10] [S11]
- **Riesgo/coste:** In-sample y seleccionado de la vecindad 0.28-0.34; no hay forward. W4 64.35% y 2x G9 4/6. La potencia para preferir 0.33 sobre 0.30 exige ~5.002 sesiones; no es una confirmacion. No es produccion.
- **Como se verifica sin tocar el 8765:** Nuevo forward/pre-registro R33 vs R30, mismo feed/coste, G0-G12, piloto 742 y confirmatorio 5.002. La fase 0 existente esta bloqueada por P1/ventana y no se toca; no se ejecuta nada ahora.
- **Confianza:** **baja** · **Estado:** candidata; no produccion

### 6.2 or_retracement_pct 0.382 -> 0.34 (R34)

- **Cambio:** strategy.or_retracement_pct = 0.34; el resto igual a la viva 1b981d.
- **Mecanismo:** Retroceso intermedio: reduce la concentracion en W4 (55.28% vs 64.35%) y mejora ex-W4 (+2,803.34 vs +2,292.08) frente a 0.33, pero falla G9 4/6 y no es primaria ni gate. Sirve para mostrar que 0.33 no es un pico aislado de la vecindad.
- **Evidencia:** TABLAS: retr34 73 ops, +6,268.62, PF 1.98, DD 1,516.40, WR 53.4%, OOS +543.30, ex-W4 +2,803.34, W4 55.28%, 4/6 bloques. A 2x cota 5,849.74 y 4/6. [S4] [S5] [S11]
- **Riesgo/coste:** Falla G9 a 1x y 2x; no tiene gate propio; es sensibilidad descriptiva. No se promociona. Frente a R33, la diferencia es -161.30; no es un pico aislado.
- **Como se verifica sin tocar el 8765:** Solo como sensibilidad en el mismo forward familiar; no como brazo promovible. No se toca el 8765 ni se ejecuta nada ahora.
- **Confianza:** **baja** · **Estado:** sensibilidad; no promocionable

### 6.3 tp_rr 2.0 -> 3.0

- **Cambio:** strategy.tp_rr = 3.0; misma entrada y riesgo.
- **Mecanismo:** Mas payoff por acierto y menos win rate. Same-feed sube +2,036.54 (3,518.16 vs 1,481.62) y baja DD -297.94, pero el ledger ejecutable queda 645.62, OOS -1,130.34 y DD 2,487.12.
- **Evidencia:** TABLAS: viva_tp3 72 ops, +3,518.16, PF 1.38, DD 1,756.52, WR 44.4%. Ejecutable 645.62; OOS -1,130.34; DD 2,487.12. [S4] [S5] [S11]
- **Riesgo/coste:** El titular no sobrevive al ledger ejecutable ni al OOS; no se adopta.
- **Como se verifica sin tocar el 8765:** No merece un forward nuevo por rentabilidad; si se prueba, lock de una sola clave con ledger ejecutable y coste 2x.
- **Confianza:** **baja** · **Estado:** no adoptar

### 6.4 risk.min_stop_or_ratio 0.0 -> 0.25 sobre la viva

- **Cambio:** Anadir risk.min_stop_or_ratio = 0.25 a la viva 8/300/210/24, sin cambiar stop, sizing, frecuencia ni feed.
- **Mecanismo:** Rechaza entradas con stop estrecho respecto al ORB, que en la muestra P2 son las de peor R. En P2 10/200 acepta 17/46 y sube +1,730.42; el placebo de seleccion da p=0.0065 y los LOBO son positivos.
- **Evidencia:** La evidencia disponible es P2 10/200 (17 ops, +4,202.20, PF 4.25, DD 946.38) y una base 10c/TP3, no la viva 8c/TP2. No esta medido en la viva 1b981d. En la variante viva+SL300 el delta +1,786.66 tiene W5 = 83.8% del total y rechaza todos los qty>5 (confusor de sizing). [S5] [S8] [S9]
- **Riesgo/coste:** Muestra pequena, concentracion extrema, confusor de sizing, sin P6 exacto y sin forward. No es high-confidence; es hipotesis.
- **Como se verifica sin tocar el 8765:** Lock nuevo C=viva 8/300/210/24, T=+0.25, mismo sizing, one-shot, P6 coste 2x, >=30 ops T, DD_T <= 2,500 y <= DD_C, >=3/6 bloques. Sin tocar el 8765.
- **Confianza:** **baja** · **Estado:** hipotesis; no cuantificable en la viva actual
- **Nota:** No usar +1,786.66 como delta contra 1b981d: esa cifra es de una base distinta (10c/TP3/or_mid) y no de la viva actual.

### 6.5 max_contracts 8 -> 5 (overlay de riesgo)

- **Cambio:** risk.max_contracts = 5; mismo resto.
- **Mecanismo:** Reduce exposicion y DD; en el ledger same-feed 5c deja +18.62 de neto y -60.68 de DD frente a 8c. No crea edge: es un overlay de riesgo, no una mejora de rentabilidad.
- **Evidencia:** TABLAS: viva_5c 72 ops, +1,500.24, PF 1.18, DD 1,993.78; viva_8c +1,481.62, DD 2,054.46. [S4] [S5]
- **Riesgo/coste:** Reduce el neto esperado a futuro si el sizing aportaba; el +18.62 es ruido. No priorizar por rentabilidad.
- **Como se verifica sin tocar el 8765:** Solo si el objetivo es DD; test de sizing con equity fijo y mismo set de senales, fuera del 8765.
- **Confianza:** **media** · **Estado:** overlay de riesgo; no alpha

### 6.6 Mantener 210/24, or_retracement/touch y SL300

- **Cambio:** No cambiar la viva en esas claves; no revertir a 150/12, or_mid/close ni SL200.
- **Mecanismo:** En la misma base, revertir a 150 deja -2,515.36; a or_mid/close, -1,363.56; a SL200, -1,468.36; a retest12, -158.88. La viva no es optima, pero revertir es peor en esta muestra.
- **Evidencia:** TABLAS: viva_validity150 -1,033.74; viva_entry_orig 118.06; viva_stop200 13.26; viva_retest12 1,322.74. [S4] [S5]
- **Riesgo/coste:** Es una conclusion defensiva in-sample, no una prueba forward; el stop 300 sigue siendo un riesgo de cola.
- **Como se verifica sin tocar el 8765:** No requiere run; si se cuestiona, ablacion de una clave con el mismo feed/coste y bootstrap por bloques.
- **Confianza:** **media** · **Estado:** defensiva; no sube rentabilidad

### 6.7 Usar next_open como ledger de decision

- **Cambio:** No cambiar el motor: medir y promover solo con execution.fill_model=next_open, no con signal_price.
- **Mecanismo:** signal_price y next_open no son el mismo experimento: 4,550.66 vs 1,481.62 (gap 3,069.04). La DB nativa 4,883.88 no es un fill independiente; el gap de 3,069.04 es supuesto de fill, no alpha.
- **Evidencia:** S4/S5: viva_signal_price 4,550.66; viva_8c 1,481.62; S9: DB 4,883.88 vs signal_price controlado 4,550.66, diferencia 333.22 por sizing/capital (238 vs 216 contratos). [S4] [S5] [S7] [S9]
- **Riesgo/coste:** No es una mejora de estrategia; es una condicion de validez. Sin next_open, cualquier promocion se apoya en un fill no ejecutable.
- **Como se verifica sin tocar el 8765:** Reproducir el ledger next_open en el forward; no se toca el 8765.
- **Confianza:** **alta** · **Estado:** prerrequisito de medicion

### 6.8 or_retracement_pct 0.382 -> 0.30 (R30, control)

- **Cambio:** strategy.or_retracement_pct = 0.30; no es una mejora, es el control del contraste primario.
- **Mecanismo:** Sube +2,809.48 frente a la viva, pero concentra 83.56% en W4 y falla G6/G7; su ex-W4 es solo 705.32 y a 2x cae a 409.64. No es fallback ni red de seguridad.
- **Evidencia:** TABLAS/estres: R30 68 ops, +4,291.10, PF 1.67, DD 1,683.42, W4 83.56%, ex-W4 705.32; G6/G7 FAIL. [S4] [S5] [S11]
- **Riesgo/coste:** Concentracion extrema; no se promociona. Se queda como control del contraste R33-R30.
- **Como se verifica sin tocar el 8765:** Solo como control en el forward familiar; no se toca el 8765.
- **Confianza:** **baja** · **Estado:** control; no mejora

**High-confidence:** el ledger `next_open` (gap 3.069,04), el replay 8x vs 1x (0,00) y la invariancia raw/adjusted (offset constante, 71/71 R33). **Hipotesis:** 0,33, 0,34, TP3 y min_stop; ninguna tiene forward.

---

## 7. Que no hacer

- **No cambiar el 8765 ni activar LIVE.** No hay forward; `can_execute=false` en el pre-registro.
- **No adoptar SL200:** en la base viva deja 13,26 (-1.468,36) y DD 2.169,90.
- **No revertir a validez 150 ni retest 12:** dejan -1.033,74 (-2.515,36) y 1.322,74 (-158,88).
- **No volver a `or_mid`/`close`:** el bundle deja 118,06 (-1.363,56) y DD 2.546,54.
- **No usar `signal_price` ni la DB 4.883,88 como prueba de rentabilidad:** gap de 3.069,04 frente a `next_open`; la DB no es fill independiente.
- **No usar el 2x como aprobacion:** DD 2.284,92 > 2.000.
- **No tocar H1, el pre-registro v1.1 ni los artefactos de fase 0.**
- **No ejecutar backtest/replay/forward/paper** para producir estas cifras; no se hizo.

---

## 8. Verificacion de integridad

| Check | Resultado |
|---|---|
| Config viva antes/despues | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` / `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Config viva sin cambios | **True** |
| Pre-registro v1.1 | `c5d79f9cee32b6d50f699fb2857b593807a8c5c698640cc9e9f979c2a31c2df5`; sin cambios: **True** |
| Fase 0 `SHA256SUMS` | `33f05160d415c87de7b836f573a3f765eca50d7f20885b998e0c8594d7ba6080`; `sha256sum -c` OK al cierre |
| DB viva (solo lectura) | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| DB WAL | `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626` |
| Runs / ordenes / POST | Ninguno |
| Commit | Ninguno |

El informe se genero con GET a `/api/health`, `/api/config`, `/api/status`, `/api/stats` y `/api/trades`; no se envio ningun POST, no se reinicio el proceso y no se escribio la config ni la DB. La DB se abrio con `mode=ro` y `PRAGMA query_only=ON`.

---

## 9. Fuentes

| Ref | Artefacto | SHA-256 | Uso |
|---|---|---|---|
| S1 | `profiles/live_8765/config.json + GET /api/config + GET /api/status` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Config efectiva viva, defaults, estado, stats nativos y trades. |
| S2 | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | Original establecida congelada (5/200/150/12, TP3, next_open). |
| S3 | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | `fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49` | Materializacion read-only de la original para el diff. |
| S4 | `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json` | `b08eea03174ecbfa50cf1a820cf1efed3565161d1b9acea795fea39392a41243` | Metricas y ventanas del ledger comun next_open. |
| S5 | `reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md` | `9e785491eff6cff4865b3bd1d20337aa2f6f6ac4bd1a1726662f12d93efccd7a` | Tablas agregadas, palancas, bootstrap y gates. |
| S6 | `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json` | `2514106259affc1d60a54dab90bff14df6773fe2c55adf5dc11cb63d9f0b182d` | Trades signal_id del ledger comun; 32 comunes y 40/6 extra. |
| S7 | `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` | Agregados 1x/2x y deltas de la viva vs original. |
| S8 | `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `475f33e22bab27bbec2d8027faffe4cfc0bd5e54979cdf085e6fed156e793977` | Cierre historico: atribucion, comunes, 2x y limitaciones. |
| S9 | `reports/auditoria_8765_rentabilidad_20261129/INFORME.md` | `ea2b10cac5a545fc4cf66354b33aac86735c407fc5365017b771c41826b0bdfa` | Auditoria de fills/DB: 32 comunes, -2,680.74, gap DB vs harness. |
| S10 | `reports/coste2x_original_retr33_20261204/INFORME_COSTE2X_20261204.md` | `092a0a0cd51478fd05eddf4625eeba2d74cc3bf74a97474bc6f6adff515d41e1` | Coste 2x real de original y R33; calibracion. |
| S11 | `reports/estres_2x_bloques_r34_r30_20261205/INFORME.md` | `1f50f58136ac567b4599119dcaaa0cd631f6abc8e76488407c56873ef404b4d5` | Gates G6/G7/G9 y 2x de R33/R34/R30. |
| S12 | `reports/raw_vs_adjusted_20261205/INFORME.md` | `5312245665c6a7e21f7f29264f1b05aa60a5f1cfdad501a064cf8665010a29af` | Invariancia raw/adjusted por offset de roll. |
| S13 | `reports/fase0_fam033_034_20261205/SHA256SUMS` | `33f05160d415c87de7b836f573a3f765eca50d7f20885b998e0c8594d7ba6080` | Sellado de los artefactos de fase 0; no modificados. |
| S14 | `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` | `c5d79f9cee32b6d50f699fb2857b593807a8c5c698640cc9e9f979c2a31c2df5` | Pre-registro v1.1; no reescrito. |
| S15 | `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` | DB paper nativa leida en mode=ro; 72 trades, 238 contratos. |
| S16 | `GET /api/stats?period=all + GET /api/trades?period=all` | `snapshot` | Stats y trades nativos del proceso; snapshot read-only. |

**Limitaciones finales:** la comparacion es in-sample W1-W6, no forward; la DB nativa es `signal_price` y no un fill independiente; el 2x es coste, no forward; el entorno del proceso no fue legible; y el motor esta detenido. Nada de esto autoriza a cambiar el 8765.
