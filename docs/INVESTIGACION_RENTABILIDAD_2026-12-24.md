# Investigación de rentabilidad — 2026-12-24

**Fecha:** 2026-12-24
**Naturaleza:** investigación de solo lectura sobre datos de desarrollo. No se tocó
`server/strategy/strategy.py`, ni el motor, ni la configuración viva, ni la base de datos,
ni el holdout, ni el forward. No se ejecutó LIVE. No se promete rentabilidad.

**Datos:** `data/bars.csv` (SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`),
2025-01-10 → 2026-06-30, 362 sesiones evaluadas (W1–W6).
**Config base:** `profiles/live_8765/config.json` (SHA-256 `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`),
`paper`, `live_enabled=false`, `next_open`, `or_retracement` 0,382, TP 2R, riesgo
2 % / 6 % / 5 ops / 15 contratos / 350 ticks.
**Holdout:** `2026-07-01 → 2026-10-30` sellado; no se abrió.
**Forward:** compuerta sellada hasta 2027-06-14; no se tocó.
**Script:** `scripts/research_rentabilidad_20261224.py`.
**Resultados:** `reports/investigacion_rentabilidad_20261224/resultados.json`.

---

## 0. Resumen

1. **La config viva no tiene un edge demostrado en desarrollo.** En W1–W6 (362 sesiones,
   capital continuo de 25.000 USD) da **83 operaciones, +469,16 USD, PF 1,02,
   DD 6.329,52 USD (25,3 %)**. Es casi break-even con un drawdown grande. El estudio
   previo 2023-2026 del mismo perfil (TP2) tampoco encuentra edge: 298 ops, PF 1,02,
   R medio −0,017.
2. **Subir el riesgo no crea rentabilidad.** El sizing escala el neto y el drawdown casi
   en la misma proporción. Con PF ≈ 1,0, pasar de 2 % a 3 % por operación multiplica el
   drawdown y no mejora el PF ni la esperanza en R. El gate de DD ≤ 2.000 USD ya se
   rompe con el 2 % actual en desarrollo. En dev, `risk5` (cap 25) da −423,84 con DD
   16.789,32 y `risk10` da −8.589,30 con DD 35.966,88. El cambio de HOME-147 (5 % con
   cap 10) da +1.696,68 = 3,6x la base anual en bb8d, con DD 11.448,48 (45,8 % del
   inicio), ex-W4 −5.885,74, OOS −3.542,82 y coste 2× −368,80 (PF 0,99). El 5,66x de
   HOME-147 es de su muestra de 72 ops (base 1.595 USD/año); el multiplicador depende
   de la muestra y del punto de partida.
3. **La única palanca con efecto grande medido in-sample es `or_retracement_pct = 0,33`.**
   En la muestra 2023-2026 del perfil manual anterior dio 72 ops, +6.429,92 USD, PF 1,96,
   DD 1.438,12, W4 64,35 %, ex-W4 +2.292,08, OOS +509,28. Es in-sample, con riesgo de
   sobreajuste alto y concentración en W4. En desarrollo con la config viva actual:
   91 ops, +10.927,90 USD, CAGR 28,72 %, PF 1,42, DD 5.517,24 (22,1 % del inicio),
   ex-W4 +524,22, OOS W5+W6 −1.374,54, sin top-5 +4.095,76; con coste 2× PF 1,38 y
   +9.643,42. `0,34` da 86 ops, +11.942,26, PF 1,50, DD 5.110,54, ex-W4 +2.441,68,
   OOS −594,60; `0,30` da 88 ops, +9.352,68, PF 1,41, ex-W4 −31,62, OOS −1.924,62.
   La meseta 0,33–0,34 es real in-sample, pero el OOS es negativo. Necesita muestra
   externa nueva y un pre-registro nuevo; no se aplica ahora.
4. **Filtros de hora, volatilidad y noticias no pasan.** El filtro 13:00–15:00 tiene PF
   alto in-sample pero poca muestra (21 ops en la prueba ciega), 2024 negativo y no tiene
   forward. En dev, `window13_15` da 21 ops, +4.659,62, PF 2,12, DD 1.810,24 (7,2 % del
   inicio), ex-W4 +3.238,60 y OOS +3.573,20, pero top-5 53,4 % del bruto y sin top-5
   −50,50. El bloqueo 10:30–11:00 / 12:30–13:00 es ruido (percentil 92,7 de un control
   aleatorio). Los días macro son peores y el filtro de noticias cuesta 24 % de la muestra.
5. **Salidas y TP/SL no dan un ganador claro.** TP3,5 > TP3 > TP2 en 2023-2026, pero los
   tres quedan por debajo del gate PF 1,335. BE, trailing y parciales empeoran el baseline
   de 230 ops. En desarrollo con la config viva: `tp3` da 83 ops, +5.878,90, PF 1,21,
   DD 6.311,52, ex-W4 +1.072,98, OOS +223,48; `tp35` da 83 ops, +6.334,68, PF 1,22,
   DD 5.978,98, ex-W4 +2.639,52, OOS +917,48. Los dos mejoran la base y tienen ex-W4
   y OOS positivos, pero PF 1,21–1,22 y sin top-5 negativo (−2.143,12 / −3.013,34):
   dependen de pocas operaciones grandes. `sl300` sube el neto a +3.000,40 pero con
   ex-W4 −3.081,40 y OOS −2.045,44; `sl200` recorta a 48 ops; `trigger_close` y
   `smt_norecovery` no pasan ex-W4 ni OOS.
6. **Micros y otros instrumentos no aportan edge.** MES (derivado de ES) tiene PF R 0,79
   en baseline y 0,58 con filtro; NQ duplica la señal de MNQ; ES casi no opera. Otras
   líneas (tendencia, carry, prima de volatilidad, overnight) ya están en NO-GO.
7. **Lo honesto es no prometer más rentabilidad anual con esta evidencia.** El holdout
   sigue sellado. La compuerta forward del test vivo sigue sellada hasta 2027-06-14. El
   siguiente paso útil es conseguir datos nuevos (Databento) y pre-registrar **una sola**
   hipótesis de estrategia: `or_retracement_pct = 0,33` frente a la config viva, con las
   puertas de este documento. Si falla, se mantiene la config viva y no se rescata con
   0,34 ni 0,30. En paralelo, el cambio de riesgo 5 % / cap 10 que HOME-151 aplica en
   `data/config.json` necesita su propia confirmación en muestra nueva (borrador #2):
   en bb8d da 3,6x la base, no 5,66x, y falla coste 2×. La meta 5x no se sostiene con
   sizing solo; la única palanca con evidencia grande es `retr33`/`retr34`, y su OOS
   es negativo.

---

## 1. Alcance y reglas respetadas

- **No se tocó** `server/strategy/strategy.py` (SHA-256 `a62aba14…`, el del lock E-ATR-1),
  ni `server/strategy/indicators.py` (`549dfa0d…`), ni el motor, ni los tests golden, ni
  los locks, ni `data/config.json`, ni `profiles/live_8765/config.json`, ni la DB viva.
- **No se abrió** el holdout `2026-07-01 → 2026-10-30`. Todos los backtests terminan el
  2026-06-30.
- **No se tocó** la compuerta forward del test vivo (`var/forward_vivo/`, config `bb8d…`,
  deadline 2027-06-14).
- **No se tocaron** `docs/LEGAL.md` ni `docs/REMOTE.md`.
- Los backtests de esta pasada son **in-sample, solo desarrollo, no confirmatorios**. No
  se corrigió por comparaciones múltiples. No se usó bootstrap. No se usó el holdout.
- El CSV 2023-2026 que usaron los estudios de `var/` (`data/real/bars_mnq_nq_es_1m_2023_2026.csv`,
  SHA `871ca198…`) **no está en este equipo**. Solo está `data/bars.csv` (2025-2026). Por
  eso esta pasada no repite los números 2023-2026: los cita y corre la rejilla nueva sobre
  el tramo de desarrollo.

---

## 2. Mapa de evidencia

### 2.1 Estrategia, entrada y frecuencia

| Estudio | Muestra | Resultado | Veredicto |
|---|---|---|---|
| Protocolo v1.2, original `5/200/150/12`, `or_mid`/`close`, TP3, `next_open` | W1–W6, 362 sesiones | 38 ops, +661,44 USD, PF 1,13, DD 1.967,82, exp. R +0,131 | Falla G4–G12 (muestra, edge, DD, consistencia, costes, outliers, concentración, bootstrap, cortos). `INCONCLUSO`. Holdout sellado. |
| Manual 8765 `10/300/210/24`, `or_retracement` 0,382/`touch`, TP2 | W1–W6, 362 sesiones | 72 ops, +2.022,94 USD, PF 1,22, DD 2.891,66; en ledger común `next_open`: +1.481,62, PF 1,17, DD 2.054,46, OOS −668,00, ex-W4 −1.120,36 | No distinguible de la original (bootstrap p = 0,7266). Depende de W4. No se promociona. |
| Ablación de las 4 claves (original → manual) | W1–W6 | validez 150→210: +1.155,08; retest 12→24: +808,24; contratos 5→10: −98,82; SL 200→300: −1.198,92; las cuatro: +1.361,50 y DD +923,84 | La frecuencia ayuda; el stop 300 y los contratos no son edge. |
| 11 presets default (curva continua) | W1–W6 | `sl_depth_6`: 15 ops, +1.539,64, PF 2,02, DD 1.199,86, ex-W4 +273,56, 4/6 bloques (Tier B). `setup_validity_240`: 51 ops, +1.695,96, PF 1,28. `smt_tolerance_16`: 48 ops, +1.091,64. `smt_window_120`: 39 ops, +1.005,98. `rr_2_5`: 38 ops, +742,94. `entry_or_level` y `entry_breakout_direct`: 4 ops cada uno. | A 0, B 1, C 10. Ninguno se promueve. `sl_depth_6` solo ampliaría muestra. |
| Walk-forward de presets | 5 folds W1–W6 | El selector elige `setup_validity_240`, `rr_2_5` y `smt_window_120`; el agregado es plano-negativo y peor que no seleccionar | No mejora a baseline. No hay promoción. |
| Filtro `min_stop_or_ratio = 0,25` | W1–W6 | Manual + filtro: 43 ops, +3.809,60, PF 1,92, DD 1.660,04. P2 + filtro: 17 ops, +4.202,20, PF 4,25, DD 946,38 | Gates `INCONCLUSO` (cobertura/concentración, P6 costes no evaluable). Forward descartado. |
| M-SL200 (`max_sl_ticks` 300→200 sobre manual) | W1–W6 | +448,84 USD y −587,20 DD frente al manual. P2 (`10/200/210/24`): 46 ops, +2.471,78, PF 1,39, DD 2.304,46 | Falla PM5 (DD ≤ 2.000). Forward pre-registrado, no ejecutado. |
| P2 + BE 1R | W1–W6 | 46 ops, +2.036,52, PF 1,48, DD 1.794,46 | Forward pre-registrado, no ejecutado. |
| Familia `or_retracement_pct` 0,33 / 0,34 / 0,30 | W1–W6, `next_open` | R33: 72 ops, +6.429,92, PF 1,96, DD 1.438,12, W4 64,35 %, ex-W4 +2.292,08, OOS +509,28. R34: 73 ops, +6.268,62, PF 1,98. R30: 68 ops, +4.291,10, PF 1,67, W4 83,56 %. | R33 es la única candidata. Riesgo de sobreajuste alto. Forward no ejecutable; el memo de potencia dice que el forward de 5.002 sesiones no vale la pena. |
| Entrada viva vs A (mercado en ruptura) vs B (límite en ruptura) | 2023-2026, 856 sesiones, perfil TP2 | Viva: 297 ops, PF R 0,9693, −881,44. A: 246 ops, PF R 1,1584, +5.648,02. B: 213 ops, PF R 1,0645, +3.354,22. `signal_price`: 298 ops, PF 1,1941, +12.599,16 (no ejecutable). | B pierde porque las 33 no llenadas son las mejores de A (selección adversa). A no es la entrada viva. No se aprueba. |
| TP2 vs TP3 vs TP3,5 | 2023-2026, 298 ops, perfil 7061d5fd | TP3: PF 1,0865, +6.566,52. TP2: PF 1,0226, +1.641,30. TP3,5: PF 1,1417, +10.816,98. | Los tres por debajo del gate PF 1,335. TP3,5 es el mejor; no se promociona. |
| Salidas: BE, trailing, parciales | 230 ops f520 (2023-2025) | Baseline TP3: PF 0,970, −1.868,20. TP2: PF 0,809, −11.759,42. BE 1,5R: PF 0,890, −6.368,46. Trailing y parciales peores. | Ninguna salida supera al baseline. |
| BE 1R y parcial 50 % + BE sobre filtro 0,25 | 14 ops W1–W6 | BE: +136,50 neto, DD −75 %. Parcial + BE: −288,76 neto, DD −78 %. | 14 ops in-sample; no se traslada. |
| Continuación tendencial sin retesteo | W1–W6 | 147 ops, PF 0,91, −1.854,62, DD 3.290,20 | Retirada del código. |
| E-ATR-1 (stop por ATR) | — | Pre-registrado, no ejecutado | Bloqueado: falta muestra externa nueva. Lock E-ATR-1 congela `strategy.py`. |

### 2.2 Filtros de hora, volatilidad y noticias

| Estudio | Muestra | Resultado | Veredicto |
|---|---|---|---|
| Filtro 13:00–15:00 con split temporal | Cohorte TP3 298 ops (2023-2026) | Ajuste (213 ops): baseline PF 1,0278 vs filtro 1,2461. Prueba ciega (83 ops): baseline PF 1,2730 vs filtro 3,0497 (21 ops). | Falta de muestra (21 vs mínimo 58,7). No aprobado. 2024 negativo. |
| Bloqueo 10:30–11:00 y 12:30–13:00 | 297 ops (2023-2026) | Bloqueadas 76 ops (25,6 %), neto −6.843,16. Permitidas 221 ops, PF R 1,1186, +5.961,72. Control aleatorio: percentil 92,7. | Ruido. NQ y MES no repiten. |
| Baja volatilidad (`vol_60m < 0,0366`) | 2023-2026 | MNQ 148 ops, PF R 1,2124, +5.471,14; NQ y MES van `high_better`; 2024 y 2026 negativos. | Cerrar. No supera al filtro de hora y la dirección no se repite. |
| Hora vs volatilidad | 297 ops | La hora no es estable en los tres tramos de volatilidad. `vol > mediana`: PF 0,7879, −6.019,06. | No. La volatilidad ordena el resultado; la hora no tiene efecto propio. |
| Filtro de noticias macro | 298 ops TP2 (2023-2026) | Días críticos: 72 ops, PF USD 0,9240, −1.546,30. Resto: 226 ops, PF 1,0610, +3.187,60. Cuarentena: 9 ops, PF 1,891. Bloquear el día crítico pierde 24,16 % de la muestra. | No activar. Los días macro son peores, pero el filtro cuesta muestra. |
| Reality Check N=25 | 25 variantes W1–W6 | Ninguna sobrevive (p = 0,547). Mejor nominal `excl_1200_1400`: +1.478 de delta, neto 3.500,94, DD 1.835,30, RDD 1,9076, IC95 % incluye cero, p 0,2838, 3/6 ventanas. Base sin top-3: −196,98. | No pasa. La base es frágil. |
| Exclusión 12:00–14:00 / 11:30–13:30 | W1–W6 | Pre-registros forward no ejecutados. `11:30–13:30`: delta +908,92 neto, DD −1.402,82, pero W1 y W4 negativos. | No se promociona. |

### 2.3 Sizing, riesgo y compounding

| Estudio | Resultado | Lectura |
|---|---|---|
| Ablación contratos 5→10 | −98,82 USD de neto | Más contratos no crean edge; cambian el tamaño. |
| Ablación SL 200→300 | −1.198,92 USD de neto | El stop más ancho no ayuda en W1–W6. |
| Runtime 8765 vs control W1–W6 | +246,44 USD: 19 ops con +1 contrato (+247,94) y 4 fills de 1 tick (−1,50) | El compounding por equity cambia USD, no R. Las 72 señales son las mismas. |
| Factorial stop × frecuencia con qty=1 | Frecuencia 210/24: +0,1436 R/op y +9,40 R totales, 5/6 ventanas. Stop 300: −0,0915 R/op. | La frecuencia es el lever; el stop 300 no es edge. Los contratos son sizing. |
| Sizing de riesgo fijo 1R = 400 USD | MNQ baseline 297 ops, PF R 0,9693, −881,44. Filtro (b): 69 ops, PF R 1,3816, +4.164,08. NQ 23→10; ES 2→0. | Falta de muestra; sobrevive el baseline sin filtro. |
| MES micro derivado de ES | MES baseline 433 ops, PF R 0,7925. Filtro 99 ops, PF R 0,5833. Conjunto efectivo 168 ops, PF R 0,9394, neto R −4,17. | Pasa la puerta relativa pero no es rentable. MES no aporta edge. |
| Overlay de sizing por volatilidad (HOME-97) | INCONCLUSIVE, apagado (DSR 0,82; HLZ t 0,86; PBO 1,0; control de escala aleatoria Sharpe 0,72 < p95 0,859) | Si se retoma, pide nuevo pre-registro con objetivo neutral a exposición, redondeo no discontinuo, rango overnight real y datos out-of-sample nuevos. |
| Caps diarios y `size_at_fill` | `daily_profit3`, `daily_loss3` y `trades3` idénticos a la base (los caps nunca se activan). `size_at_fill`: +1.449,78, PF 1,06, DD 5.826,72, ex-W4 −3.420,80, OOS −2.706,54. `contracts5`: +1.249,60, PF 1,06, DD 4.831,78, ex-W4 −2.301,92, OOS −1.372,88. | Mejoran el neto de la base pero no crean edge; ex-W4 y OOS siguen negativos. |
| Riesgo 5 % / cap 10 (HOME-147) | En bb8d: 83 ops, +1.696,68, CAGR 4,68 %, PF 1,04, DD 11.448,48 (45,8 % del inicio), ex-W4 −5.885,74, OOS −3.542,82. Coste 2×: −368,80, PF 0,99. | En esta muestra da 3,6x la base (no 5,66x) y falla coste 2×; el 5,66x de HOME-147 es de su muestra de 72 ops (base 1.595 USD/año). |

### 2.4 Instrumentos y otras líneas

| Línea | Resultado | Veredicto |
|---|---|---|
| ORB en NQ y ES | MNQ baseline 298 ops, PF 1,0010; filtro 70 ops, PF 1,3485. NQ y ES con muy pocas ops. Conjunto efectivo 77 ops vs umbral 138,75. | Falta de muestra. |
| Deriva overnight | Larga: PF neto 1,1796, pero DD 297,3R (> 25R). Corta: PF 0,7989, DD 623,42R. | No vale. |
| Deriva previa a eventos (FOMC/CPI/NFP) | FOMC: 72 ops < 120. CPI/NFP: no hay barras pre-mercado a las 08:30. | Archivado sin P&L. |
| Tendencia clásica Donchian 55/20 | Cartera de 6 futuros: PF 1,111, DD 162,21R, una operación aporta 53,5 %. | NO-GO. |
| Tendencia multimercado (29 futuros) | PF 1,156, DD 637,2R, una operación aporta 18,7 %. | NO-GO. |
| Oro TSMOM | 37 ops en 3 años (12,33/año), bajo el suelo de 40/año. | `ARCHIVE_NO_POWER`. |
| Prima de riesgo de volatilidad BTC/ETH | PF 0,926, neto −24,24R, DD 98,93R. | No. |
| Carry delta-neutral | — | NO-GO. |
| Análisis de shorts | No hay sesgo direccional contra los shorts; el problema es geometría (referencia de entrada y stop anclado al OR) y validez SMT. | Diagnóstico, no lever. |

### 2.5 Protocolo, forwards y estado actual

- **Protocolo v1.2:** desarrollo 362 sesiones; holdout 85 sesiones sellado. El baseline
  original falla 9 de 14 puertas. `INCONCLUSO`.
- **22 pre-registros forward, 0 ejecutables.** El único diseño serio es el de 3 brazos
  C/L/R33 de 742 sesiones, pero no es ejecutable (faltan feed, perfiles y arnés) y su
  efecto histórico está concentrado en W4 (85,9 %). El memo de potencia dice que el
  forward de 5.002 sesiones no vale la pena. `DECISION_FORWARDS_2026-12-06` recomienda
  cancelar y archivar los 22 como planes de ejecución.
- **Compuerta forward del test vivo:** aplicada el 2026-12-14, config `bb8d…`, monitor
  0/40, deadline 2027-06-14. PASS: PF neto USD ≥ 1,335 y PF con costes dobles ≥ 1,10.
  CLOSE: PF ≤ 1,00 con 40 o más. WATCH: entre 1,00 y 1,335. Sin filtros.
- **Prueba limpia en paper:** 9 ops y −275,88 USD al 2026-12-13; más tarde 88 ops,
  +740,32 USD auditados, PF 1,0348. El test vivo de 244 ops con `next_open` deja
  −637,72 USD y PF R 0,9820. No es forward: es replay de datos históricos.
- **Config viva:** `bb8d0096…`, `paper`, `live_enabled=false`, broker `none`,
  `next_open`, `or_retracement` 0,382, `entry_trigger=touch`, `require_recovery_close=true`,
  `smt.require_recovery=true`, TP 2,0, riesgo 2 % / 6 % / 5 ops / 15 contratos / 350 ticks,
  ventana 15:45, cierre 15:55, comisión 0,62/lado, slippage 1 tick.

---

## 3. Datos y motor disponibles

- **`data/bars.csv`:** 2025-01-10 09:00 → 2026-06-30 15:59 ET, 368 sesiones de calendario,
  362 evaluadas (6 rolls excluidas), 462.150 filas (3 símbolos × 154.050 velas), SHA-256
  `1cc455e9…`. Es el dataset de desarrollo del protocolo.
- **No está** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` (SHA `871ca198…`) ni el CSV
  2023-2024. Los estudios de `var/` que los usaron no se pueden repetir aquí.
- **Motor:** `server/backtest.py` (`prepare_dataset`, `_simulate`, `run_backtest`,
  `run_variants`). `prepare_dataset` acepta como máximo 250 sesiones por llamada; para
  las 362 de desarrollo se sube `MAX_BACKTEST_DAYS` en memoria, como hace
  `reports/backtest/run_continuous_equity_dev.py`. `_simulate` arrastra el equity entre
  sesiones (compounding) y usa `RiskManager` para sizing, caps diarios, ventana horaria,
  exclusión, cooldown, `max_sl_ticks` y `min_stop_or_ratio`.
- **Filtro de noticias:** el motor de backtest no aplica la sección `news`; solo existe en
  el motor vivo / prop. Por eso no se probó aquí; se cita el estudio de `var/news_filter`.
- **Frozen:** `server/strategy/strategy.py` SHA `a62aba14…` y `indicators.py` SHA
  `549dfa0d…`, ambos iguales al lock E-ATR-1. No se modificaron.
- **`var/`:** 20 carpetas de investigación del 2026-12-13/14 (baja volatilidad, bloqueo de
  ventanas, entrada límite, entrada viva, filtro de hora, hora vs volatilidad, MES micro,
  filtro de noticias, ORB NQ/ES, sizing de riesgo fijo, TP2 vs TP3, extensión 2023-2024 y
  2025, ejecución, auditoría de fill, repuntuar papel, forward vivo, forward hora filtro,
  live feed, arreglo de fill). Sus resultados se resumen en §2.

---

## 4. Backtests de esta pasada (solo desarrollo)

**Método:** config viva `bb8d…` con `feed.csv_path = data/bars.csv` y `series_mode = raw`
en memoria. 362 sesiones, 25.000 USD iniciales, comisión 0,62/lado, slippage 1 tick,
`next_open`. Se corre cada variante en **curva continua** (el equity se arrastra entre
sesiones) y, para las variantes clave, también con **capital reiniciado por ventana**
(W1–W6, trades concatenados), que es la convención de los informes W1–W6 publicados.
Todo es in-sample y no confirmatorio.

### 4.1 Entrada y salida (curva continua)

Solo cambia una clave respecto a la config viva. `DD % inicio` = DD USD / 25.000.
`Sin top-5` = neto después de quitar las 5 mejores operaciones.

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | WR % | R medio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `base` (viva) | 83 | +469,16 | 1,30 % | 1,02 | 6.329,52 | 25,3 % | 43,4 % | 0,07 | −3.696,20 | −1.956,20 | −4.751,74 |
| `retr33` (`or_retracement_pct=0,33`) | 91 | +10.927,90 | 28,72 % | 1,42 | 5.517,24 | 22,1 % | 47,2 % | 0,23 | +524,22 | −1.374,54 | +4.095,76 |
| `retr34` (`0,34`) | 86 | +11.942,26 | 31,24 % | 1,50 | 5.110,54 | 20,4 % | 48,8 % | 0,22 | +2.441,68 | −594,60 | +5.277,88 |
| `retr30` (`0,30`) | 88 | +9.352,68 | 24,76 % | 1,41 | 4.563,50 | 18,3 % | 48,9 % | 0,19 | −31,62 | −1.924,62 | +3.019,78 |
| `retr40` (`0,40`) | 84 | +504,78 | 1,40 % | 1,02 | 5.052,80 | 20,2 % | 42,9 % | 0,05 | −3.710,34 | −1.456,58 | −4.441,34 |
| `or_mid` | 84 | +2.174,84 | 5,98 % | 1,09 | 5.156,88 | 20,6 % | 42,9 % | 0,07 | −1.417,76 | −3.092,20 | −3.397,18 |
| `tp3` (`tp_rr=3,0`) | 83 | +5.878,90 | 15,84 % | 1,21 | 6.311,52 | 25,2 % | 41,0 % | 0,16 | +1.072,98 | +223,48 | −2.143,12 |
| `tp35` (`tp_rr=3,5`) | 83 | +6.334,68 | 17,03 % | 1,22 | 5.978,98 | 23,9 % | 41,0 % | 0,18 | +2.639,52 | +917,48 | −3.013,34 |
| `sl200` (`max_sl_ticks=200`) | 48 | +247,34 | 0,69 % | 1,02 | 4.598,16 | 18,4 % | 43,8 % | 0,10 | −3.055,74 | −1.183,46 | −4.724,10 |
| `sl300` (`max_sl_ticks=300`) | 72 | +3.000,40 | 8,21 % | 1,14 | 4.679,70 | 18,7 % | 47,2 % | 0,15 | −3.081,40 | −2.045,44 | −2.194,28 |
| `trigger_close` (`entry_trigger=close`) | 77 | +2.469,62 | 6,78 % | 1,11 | 5.965,52 | 23,9 % | 41,6 % | 0,08 | −1.923,20 | −1.842,08 | −2.829,98 |
| `smt_norecovery` | 83 | +402,96 | 1,12 % | 1,02 | 6.200,50 | 24,8 % | 42,2 % | 0,07 | −3.927,40 | −2.463,42 | −4.817,94 |

**Lectura.** `retr33` y `retr34` son las únicas variantes con neto grande, ex-W4
positivo y sin top-5 positivo. `retr34` sale algo mejor en ex-W4, OOS y DD en esta
muestra; `retr33` era el brazo elegido por la evidencia 2023-2026. La meseta
0,33–0,34 es real in-sample, pero el OOS es negativo en las dos. `retr30` ya pierde
el ex-W4 y el OOS. `tp3` y `tp35` mejoran el neto con las mismas 83 operaciones y
tienen ex-W4 y OOS positivos, pero PF 1,21–1,22 y sin top-5 negativo: dependen de
pocas operaciones grandes. `sl300`, `trigger_close`, `or_mid` y `smt_norecovery`
no pasan ex-W4 ni OOS. `sl200` recorta la muestra a 48 ops y no mejora.

### 4.2 Filtros de hora

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | WR % | R medio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `window13_15` (entradas 13:00–15:00) | 21 | +4.659,62 | 12,63 % | 2,12 | 1.810,24 | 7,2 % | 61,9 % | 0,37 | +3.238,60 | +3.573,20 | −50,50 |
| `window13_1545` (entradas ≥13:00) | 21 | +4.659,62 | 12,63 % | 2,12 | 1.810,24 | 7,2 % | 61,9 % | 0,37 | +3.238,60 | +3.573,20 | −50,50 |
| `excl_1030_1100` | 74 | +3.122,30 | 8,54 % | 1,14 | 4.194,64 | 16,8 % | 46,0 % | 0,12 | −1.891,62 | −2.536,40 | −2.382,54 |
| `excl_1230_1300` | 78 | +2.273,74 | 6,25 % | 1,09 | 5.606,18 | 22,4 % | 44,9 % | 0,12 | −2.202,40 | −2.035,76 | −3.113,12 |
| `excl_1200_1400` | 49 | +134,00 | 0,37 % | 1,01 | 6.260,30 | 25,0 % | 40,8 % | 0,10 | −3.506,20 | −1.375,46 | −4.955,76 |

**Lectura.** `window13_15` es la mejor relación riesgo/beneficio de toda la rejilla:
PF 2,12, DD 1.810,24 (7,2 % del inicio), ex-W4 +3.238,60 y OOS +3.573,20. Pero
tiene solo 21 operaciones en 18 meses, el top-5 concentra 53,4 % del bruto y
`Sin top-5` es −50,50. `window13_1545` es idéntica: el fin a las 15:00 no ata nada
(no hay entradas entre 15:00 y 15:45). Los bloqueos 10:30–11:00 y 12:30–13:00
mejoran el neto de la base pero siguen con ex-W4 y OOS negativos; `excl_1200_1400`
mata la muestra. El estudio 2023-2026 ya había visto 21 ops en la prueba ciega y
2024 negativo: falta potencia, no se promociona.

### 4.3 Sizing, riesgo, caps y compounding

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `risk1` (1 %) | 83 | +342,52 | 0,95 % | 1,03 | 2.563,14 | 10,3 % | −1.487,98 | −842,20 | −1.933,16 |
| `risk15` (1,5 %) | 83 | +237,52 | 0,66 % | 1,01 | 4.434,90 | 17,7 % | −2.784,16 | −1.618,84 | −3.448,84 |
| `risk25` (2,5 %) | 83 | +494,62 | 1,37 % | 1,02 | 7.769,94 | 31,1 % | −4.970,88 | −2.879,12 | −5.947,06 |
| `risk30` (3 %) | 83 | +942,92 | 2,61 % | 1,03 | 9.414,44 | 37,7 % | −5.790,00 | −3.333,86 | −7.150,12 |
| `risk5` (5 %, cap 25, dl 15 %) | 83 | −423,84 | −1,18 % | 0,99 | 16.789,32 | 67,2 % | −11.017,08 | −5.868,06 | −14.263,12 |
| `risk10` (10 %, cap 50, dl 30 %) | 83 | −8.589,30 | −25,40 % | 0,93 | 35.966,88 | 143,9 % | −23.969,08 | −11.522,26 | −38.287,78 |
| `contracts10` (máx 10) | 83 | +602,56 | 1,67 % | 1,02 | 6.029,96 | 24,1 % | −3.562,80 | −1.904,76 | −4.572,74 |
| `contracts5` (máx 5) | 83 | +1.249,60 | 3,45 % | 1,06 | 4.831,78 | 19,3 % | −2.301,92 | −1.372,88 | −3.503,88 |
| `size_at_fill` | 83 | +1.449,78 | 4,00 % | 1,06 | 5.826,72 | 23,3 % | −3.420,80 | −2.706,54 | −4.622,36 |
| `daily_profit3` (cap 3 %) | 83 | +469,16 | 1,30 % | 1,02 | 6.329,52 | 25,3 % | −3.696,20 | −1.956,20 | −4.751,74 |
| `daily_loss3` (cap 3 %) | 83 | +469,16 | 1,30 % | 1,02 | 6.329,52 | 25,3 % | −3.696,20 | −1.956,20 | −4.751,74 |
| `trades3` (máx 3/día) | 83 | +469,16 | 1,30 % | 1,02 | 6.329,52 | 25,3 % | −3.696,20 | −1.956,20 | −4.751,74 |
| `risk5_cap10` (5 %, máx 10) | 83 | +1.696,68 | 4,68 % | 1,04 | 11.448,48 | 45,8 % | −5.885,74 | −3.542,82 | −10.135,52 |
| `risk5_cap10_dl15` (dl 15 %) | 83 | +1.696,68 | 4,68 % | 1,04 | 11.448,48 | 45,8 % | −5.885,74 | −3.542,82 | −10.135,52 |
| `retr33_risk5_cap10` | 91 | +15.563,48 | 40,06 % | 1,32 | 11.052,80 | 44,2 % | −1.048,66 | −3.303,20 | +2.786,76 |
| `retr34_risk5_cap10` | 86 | +17.636,24 | 45,01 % | 1,41 | 9.441,60 | 37,8 % | +1.796,70 | −1.745,80 | +5.475,76 |
| `retr33_risk5` (cap 25, dl 15 %) | 91 | +30.774,42 | 74,82 % | 1,36 | 17.462,44 | 69,8 % | −814,38 | −4.731,52 | +7.356,34 |
| `retr33_risk10` (cap 50, dl 30 %) | 91 | +53.258,38 | 121,31 % | 1,26 | 41.510,38 | 166,0 % | −14.499,80 | −15.911,12 | −582,50 |
| `retr34_risk5` (cap 25, dl 15 %) | 86 | +33.869,08 | 81,52 % | 1,44 | 17.542,36 | 70,2 % | +3.758,98 | −1.498,76 | +11.300,54 |
| `window13_15_risk5` (cap 25, dl 15 %) | 21 | +11.534,04 | 30,22 % | 2,09 | 4.103,68 | 16,4 % | +8.424,12 | +9.929,48 | −1.327,92 |
| `window13_15_risk5_cap10` (5 %, máx 10) | 21 | +6.461,74 | 17,36 % | 1,93 | 2.712,30 | 10,8 % | +4.276,30 | +6.070,60 | −2.315,00 |
| `retr33_contracts5` | 91 | +8.456,30 | 22,49 % | 1,41 | 4.700,14 | 18,8 % | +539,40 | −1.119,68 | +3.007,06 |
| `retr33_window13_15` | 25 | +3.504,06 | 9,56 % | 1,72 | 2.332,70 | 9,3 % | +809,50 | +1.227,58 | −1.266,06 |

**Lectura.** El riesgo no crea edge: con PF ≈ 1,0, subir de 2 % a 3 %, 5 % o 10 %
solo escala el drawdown. `risk5` y `risk10` sobre la base destruyen capital
(−423,84 y −8.589,30; DD 67 % y 144 % del inicio). `risk5_cap10` (la config que
HOME-147 propone) da +1.696,68 = 3,6x la base anual en esta muestra, con DD
11.448,48 (45,8 % del inicio), ex-W4 −5.885,74 y OOS −3.542,82; el cap diario de
6 % no cambia nada (idéntico con 15 %). `risk1` baja el DD a 2.563,14 pero también
el neto; `contracts5` y `size_at_fill` mejoran el neto de la base pero siguen con
ex-W4 y OOS negativos. Los caps diarios y `trades3` nunca se activan (idénticos a
la base). `retr33_risk5_cap10` y `retr34_risk5_cap10` dan 15,6k y 17,6k con DD
44,2 % y 37,8 % del inicio y OOS negativo; `retr33_risk5` y `retr34_risk5` (cap 25)
dan 30,8k y 33,9k pero con DD 70 % del inicio. `window13_15_risk5` mantiene ex-W4
y OOS positivos con 5 % de riesgo, pero son 21 ops y apila dos palancas;
`window13_15_risk5_cap10` baja el neto a +6.461,74 y el DD a 2.712,30 (10,8 % del
inicio), con ex-W4 +4.276,30 y OOS +6.070,60, pero sigue con 21 ops y sin top-5
−2.315,00. `retr33_contracts5` baja neto y DD a la vez: RDD 1,80 frente a 1,98 de
`retr33`; no mejora. `retr33_window13_15` da +3.504,06, peor que `window13_15` sola
(+4.659,62): las palancas no se apilan. `tp35_risk5_cap10` da +4.249,80, PF 1,09,
DD 12.319,06 (49,3 % del inicio) y sin top-5 −12.288,66: no.

### 4.4 Coste 2× (comisión 1,24/lado, slippage 2 ticks)

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `base_cost2x` | 83 | −1.274,68 | −3,58 % | 0,95 | 6.858,72 | 27,4 % | −5.050,80 | −2.405,60 | −6.102,98 |
| `risk5_cap10_cost2x` | 83 | −368,80 | −1,03 % | 0,99 | 12.273,46 | 49,1 % | −7.498,56 | −3.894,20 | −11.759,70 |
| `retr33_cost2x` | 91 | +9.643,42 | 25,50 % | 1,38 | 5.705,50 | 22,8 % | −277,86 | −1.495,22 | +3.087,16 |
| `retr34_cost2x` | 86 | +10.926,36 | 28,71 % | 1,45 | 5.267,14 | 21,1 % | +1.562,72 | −970,74 | +4.535,62 |
| `tp35_cost2x` | 83 | +4.866,66 | 13,18 % | 1,17 | 6.419,00 | 25,7 % | +1.353,86 | +290,32 | −4.364,88 |
| `window13_15_cost2x` | 21 | +3.966,70 | 10,80 % | 1,93 | 1.868,48 | 7,5 % | +2.834,68 | +3.368,38 | −552,06 |
| `retr34_risk5_cap10_cost2x` | 86 | +15.610,46 | 40,18 % | 1,35 | 9.643,20 | 38,6 % | +30,38 | −2.126,60 | +3.557,50 |
| `window13_15_risk5_cap10_cost2x` | 21 | +6.029,48 | 16,23 % | 1,85 | 2.813,10 | 11,3 % | +3.934,10 | +5.936,20 | −2.642,50 |
| `retr33_risk5_cap10_cost2x` | 91 | +13.793,42 | 35,78 % | 1,28 | 11.464,60 | 45,9 % | −2.525,34 | −3.701,40 | +1.121,98 |

**Lectura.** La base no sobrevive al coste 2×: −1.274,68, PF 0,95. `risk5_cap10`
tampoco: −368,80, PF 0,99. `retr33` y `retr34` sobreviven con PF 1,38 y 1,45 y neto
+9.643,42 / +10.926,36, aunque su ex-W4 y OOS se debilitan. `tp35` sobrevive con PF
1,17, +4.866,66, ex-W4 +1.353,86 y OOS +290,32, pero sin top-5 −4.364,88: depende de
pocas operaciones. `window13_15` sobrevive con PF 1,93, +3.966,70, ex-W4 +2.834,68 y
OOS +3.368,38, pero son 21 ops. `retr34_risk5_cap10` sobrevive con PF 1,35 y +15.610,46,
pero DD 9.643,20 (38,6 % del inicio) y OOS −2.126,60. `window13_15_risk5_cap10`
sobrevive con PF 1,85 y +6.029,48, pero 21 ops y sin top-5 −2.642,50.
`retr33_risk5_cap10` sobrevive con PF 1,28 y +13.793,42, pero DD 11.464,60 (45,9 %
del inicio), ex-W4 −2.525,34 y OOS −3.701,40. El coste 2× es la prueba más dura y la
que separa a los candidatos reales del ruido: la base y el 5 % / cap 10 sin edge no
pasan; `retr33`, `retr34`, `tp35`, `window13_15` y sus variantes con cap 10 sí.

### 4.5 Por ventana (capital reiniciado W1–W6)

| Variante | Ops | Neto USD | PF | DD USD | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `base` | 83 | +1.092,68 | 1,05 | 5.794,14 | −3.383,46 | −1.969,58 | −4.154,52 |
| `retr33` | 91 | +10.887,24 | 1,53 | 4.291,96 | +1.499,40 | −1.147,72 | +5.348,60 |
| `retr34` | 86 | +11.079,84 | 1,58 | 3.964,28 | +2.615,10 | −737,00 | +5.618,70 |
| `retr30` | 88 | +9.810,18 | 1,53 | 3.803,00 | +1.103,44 | −1.489,76 | +4.332,60 |
| `tp3` | 83 | +5.786,26 | 1,24 | 5.393,56 | +1.548,38 | −9,82 | −2.156,22 |
| `window13_15` | 21 | +4.537,84 | 2,11 | 1.810,24 | +3.116,82 | +3.451,42 | −113,24 |
| `risk5` | 83 | +3.341,08 | 1,05 | 15.686,40 | −9.481,00 | −5.225,64 | −11.204,28 |
| `retr34_risk5` | 86 | +34.051,92 | 1,67 | 10.477,66 | +7.773,34 | −1.511,40 | +17.677,26 |
| `window13_15_risk5` | 21 | +10.983,98 | 2,05 | 4.103,68 | +7.477,02 | +8.982,38 | −1.210,82 |
| `retr33_window13_15` | 25 | +3.704,26 | 1,81 | 2.133,48 | +719,42 | +938,28 | −970,06 |
| `retr33_contracts5` | 91 | +8.480,72 | 1,47 | 3.846,98 | +1.184,60 | −736,30 | +3.721,76 |

**Lectura.** La convención de capital reiniciado confirma lo mismo: `retr33` y
`retr34` son los únicos con neto grande, ex-W4 y sin top-5 positivos, pero el OOS
sigue negativo. `window13_15` mantiene ex-W4 y OOS positivos con 21 ops.
`retr34_risk5` da +34.051,92 con DD 10.477,66 y OOS −1.511,40. `risk5` sobre la
base da +3.341,08 con DD 15.686,40 y OOS −5.225,64. `retr33_risk5` no se corrió
por ventana (solo continua); su continua ya muestra DD 17.462,44 y OOS −4.731,52.

### 4.6 Meta 5x: cuentas honestas

La base en dev gana 469,16 USD en 1,4365 años = **326,6 USD/año**. La meta 5x es
**≈1.633 USD/año** (≈6,5 % de CAGR sobre 25.000). En la muestra, estas variantes
superan ese umbral:

| Variante | USD/año | x base | DD % inicio | ex-W4 | OOS | Coste 2× PF | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---|
| `retr33` | 7.607 | 23,3x | 22,1 % | +524,22 | −1.374,54 | 1,38 | Único grande que sobrevive coste 2× y sin top-5; OOS negativo. |
| `retr34` | 8.313 | 25,5x | 20,4 % | +2.441,68 | −594,60 | 1,45 | Meseta 0,33–0,34; no es rescate. |
| `tp35` | 4.410 | 13,5x | 23,9 % | +2.639,52 | +917,48 | 1,17 | PF 1,22; depende de top-5. |
| `tp3` | 4.092 | 12,5x | 25,2 % | +1.072,98 | +223,48 | — | PF 1,21; depende de top-5. |
| `window13_15` | 3.244 | 9,9x | 7,2 % | +3.238,60 | +3.573,20 | 1,93 | 21 ops; poca potencia. |
| `retr33_risk5_cap10` | 10.834 | 33,2x | 44,2 % | −1.048,66 | −3.303,20 | 1,28 | DD 44 % y OOS negativo. |
| `retr34_risk5_cap10` | 12.277 | 37,6x | 37,8 % | +1.796,70 | −1.745,80 | 1,35 | DD 38 % y OOS negativo. |
| `retr33_risk5` | 21.423 | 65,6x | 69,8 % | −814,38 | −4.731,52 | — | DD 70 % del inicio; no. |
| `retr34_risk5` | 23.578 | 72,2x | 70,2 % | +3.758,98 | −1.498,76 | — | DD 70 % del inicio; no. |
| `window13_15_risk5` | 8.029 | 24,6x | 16,4 % | +8.424,12 | +9.929,48 | — | 21 ops; apila dos palancas. |
| `window13_15_risk5_cap10` | 4.498 | 13,8x | 10,8 % | +4.276,30 | +6.070,60 | 1,85 | 21 ops; apila dos palancas. |
| `risk5_cap10` (HOME-147) | 1.181 | 3,6x | 45,8 % | −5.885,74 | −3.542,82 | 0,99 | No llega a 5x en bb8d y falla coste 2×. |

**Ojo con el multiplicador.** HOME-147 reporta 5,66x con 5 % / cap 10 sobre su
muestra de 72 ops (base 1.595 USD/año). En la config viva bb8d (83 ops, base
326,6 USD/año) el mismo cambio da 3,6x y DD 45,8 % del inicio. El multiplicador
depende de la muestra y del punto de partida; no es una propiedad del sizing.
La meta 5x se alcanza in-sample con `retr33`/`retr34` (23–25x) y con `tp35`/`tp3`
(12–13x), pero todos tienen OOS negativo o dependencia de top-5. No se promete.

### 4.7 Candidatos de ezur-bot (HOME-146): evaluación sin correrlos

Estos cambios viven en `server/execution.py`, `server/risk.py` o `server/config.py`.
No se corrieron en esta pasada porque el motor está congelado y cualquier cambio
debe ir detrás de un flag en config **por defecto APAGADO** para no mover los
resultados de backtest ni los tests golden, y con pre-registro nuevo. La lectura
sale de la evidencia existente:

| Candidato | Qué hace | Evidencia existente | Lectura para la meta 5x |
|---|---|---|---|
| Break-even a 1R | Mueve el stop a la entrada al llegar a +1R | 230 ops f520 (2023-2025): BE 1,5R PF 0,890 vs baseline TP3 PF 0,970 (peor). Filtro 0,25 (14 ops W1–W6): BE +136,50 neto, DD −75 %. P2+BE 46 ops: +2.036,52, PF 1,48, DD 1.794,46 vs P2 +2.471,78, PF 1,39, DD 2.304,46. | Reduce DD, no sube el neto; en la muestra grande empeora. No es palanca de 5x. Solo como overlay de riesgo con pre-registro nuevo. |
| Trailing ATR 4,0 | Stop trailing a 4 ATR en vez de TP fijo 3R | 230 ops f520: trailing y parciales peores que el baseline. | Sin evidencia positiva; no es palanca de 5x. Necesita flag + pre-registro; baja prioridad. |
| Pirámide 0,5 a +1R (máx 1) | Añade 0,5 del tamaño al llegar a +1R | Sin evidencia en yedbot. Aumenta tamaño después de un ganador; con PF ≈ 1,0 aumenta el riesgo y la concentración. | No ahora. Necesita flag + pre-registro; no hay edge que amplificar. |
| Freno suave de DD (10 % / 20 % / 25 %) | Tamaño completo hasta 10 % DD, lineal a 1,0 al 20 %, halt al 25 % | Sin evidencia en yedbot. Es un reductor de riesgo, no un generador de edge. | Útil como seguro para configs de alto riesgo (p. ej. `retr33_risk5` con DD 39 % de pico o `retr34_risk5` con 28 %), pero no sube el neto. Necesita flag + pre-registro. |
| Freno suave de pérdida diaria (mitad de tamaño al 80 % del límite) | Baja el tamaño al acercarse al cap diario | En la base el cap diario de 6 % nunca se activa (`daily_loss3` idéntico a base); con `risk5_cap10` el cap de 6 % tampoco cambia nada (`risk5_cap10_dl15` idéntico). | Impacto casi nulo en la base; solo relevante si se sube el riesgo. No es palanca de 5x. |
| Sizing por volatilidad | Ajusta tamaño según vol | HOME-97: INCONCLUSIVE, apagado (DSR 0,82; HLZ t 0,86; PBO 1,0; control de escala aleatoria Sharpe 0,72 < p95 0,859). | Se queda apagado. |

**Lectura.** Ninguno de los candidatos de ezur-bot sube el neto por sí solo: BE,
trailing y frenos son reductores de riesgo; la pirámide amplifica el riesgo sin un
edge probado; el sizing por volatilidad ya está apagado. El único que podría
tener sentido como seguro es el freno suave de DD, y solo después de validar una
config de alto riesgo en muestra nueva. No se implementan en esta pasada.

---

## 5. Candidatos rankeados

### 5.1 Criterios de ranking

Con la meta 5x y más riesgo permitido, el orden no es solo por neto. Pesan:

1. **Neto anualizado ≥ 5x la base** (≥ 1.633 USD/año en dev).
2. **ex-W4 > 0 y OOS W5+W6 ≥ 0**: no depender de un solo bloque.
3. **Sin top-5 > 0**: no depender de cinco operaciones.
4. **PF ≥ 1,10 con coste 2×**: sobrevivir al coste duplicado.
5. **DD ≤ 35 % del capital inicial** (≤ 8.750 USD) y muestra ≥ 40 ops.
6. **Una sola palanca por pre-registro**: no apilar entrada + riesgo + filtro.

### 5.2 Ranking

| # | Candidato | USD/año (x base) | PF | DD % inicio | ex-W4 | OOS | Sin top-5 | Coste 2× PF | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | `retr33` (`or_retracement_pct=0,33`) | 7.607 (23,3x) | 1,42 | 22,1 % | +524,22 | −1.374,54 | +4.095,76 | 1,38 | **Pre-registrado (borrador #1)**. Única palanca grande que sobrevive coste 2× y sin top-5. OOS negativo y W4 concentra el neto: necesita muestra nueva. |
| 2 | `risk5_cap10` (5 % + máx 10 contratos) | 1.181 (3,6x) | 1,04 | 45,8 % | −5.885,74 | −3.542,82 | −10.135,52 | 0,99 | **Pre-registrado (borrador #2) como confirmación de HOME-147**. En bb8d no llega a 5x y falla coste 2×; el 5,66x de HOME-147 es de su muestra de 72 ops. |
| 3 | `tp35` (`tp_rr=3,5`) | 4.410 (13,5x) | 1,22 | 23,9 % | +2.639,52 | +917,48 | −3.013,34 | 1,17 | Candidato secundario. Misma entrada, mejor salida; ex-W4 y OOS positivos y sobrevive coste 2×, pero PF 1,22 y depende de top-5. Necesita su propio pre-registro; no se apila con `retr33`. |
| 4 | `window13_15` (entradas 13:00–15:00) | 3.244 (9,9x) | 2,12 | 7,2 % | +3.238,60 | +3.573,20 | −50,50 | 1,93 | Candidato secundario. Mejor riesgo/beneficio y sobrevive coste 2×, pero 21 ops, top-5 53,4 % y 2024 negativo en 2023-2026. Poca potencia; no se promociona. |
| 5 | `retr34` (`0,34`) | 8.313 (25,5x) | 1,50 | 20,4 % | +2.441,68 | −594,60 | +5.277,88 | 1,45 | No se usa como rescate de `retr33`; es la misma meseta 0,33–0,34. Si `retr33` falla, no se prueba 0,34 con la misma muestra. |
| 6 | `retr30` (`0,30`) | 6.511 (19,9x) | 1,41 | 18,3 % | −31,62 | −1.924,62 | +3.019,78 | — | Misma meseta; ex-W4 ≈ 0 y OOS negativo. No. |
| 7 | `retr33_risk5_cap10` | 10.834 (33,2x) | 1,32 | 44,2 % | −1.048,66 | −3.303,20 | +2.786,76 | 1,28 | Leverage sobre `retr33`; DD 44 % y OOS negativo. No. |
| 8 | `retr34_risk5_cap10` | 12.277 (37,6x) | 1,41 | 37,8 % | +1.796,70 | −1.745,80 | +5.475,76 | 1,35 | El mejor de los apalancados con cap 10 y sobrevive coste 2×, pero DD 38 % y OOS negativo. No. |
| 9 | `window13_15_risk5` / `window13_15_risk5_cap10` | 8.029 (24,6x) / 4.498 (13,8x) | 2,09 / 1,93 | 16,4 % / 10,8 % | +8.424,12 / +4.276,30 | +9.929,48 / +6.070,60 | −1.327,92 / −2.315,00 | 1,85 / 1,85 | Mantienen ex-W4/OOS con 5 % de riesgo y sobreviven coste 2×, pero 21 ops y apilan dos palancas. No se promocionan; solo después de validar `window13_15`. |
| 10 | `retr33_contracts5` | 5.887 (18,0x) | 1,41 | 18,8 % | +539,40 | −1.119,68 | +3.007,06 | — | Baja neto y DD; RDD 1,80 vs 1,98 de `retr33`. No mejora. |
| 11 | `retr33_window13_15` | 2.439 (7,5x) | 1,72 | 9,3 % | +809,50 | +1.227,58 | −1.266,06 | — | Peor que `window13_15` sola (+3.504,06). Las palancas no se apilan. No. |
| 12 | `sl300`, `trigger_close`, `or_mid`, `excl_1030_1100`, `excl_1230_1300` | 1.500–2.200 (4,6–6,7x) | 1,09–1,14 | 16,8–23,9 % | negativos | negativos | negativos | — | No pasan ex-W4 ni OOS. No. |
| 13 | `size_at_fill`, `contracts5`, `contracts10` | 870–1.009 (2,7–3,1x) | 1,02–1,06 | 19,3–24,1 % | negativos | negativos | negativos | — | Mejoran el neto de la base pero no crean edge. No. |
| 14 | `risk5`, `risk10`, `risk25`, `risk30`, `risk1`, `risk15` | −8.589 a +943 | 0,93–1,03 | 10,3–143,9 % | negativos | negativos | negativos | — | El riesgo no crea edge; con PF ≈ 1,0 solo escala el DD. No. |
| 15 | `daily_profit3`, `daily_loss3`, `trades3` | igual a base | 1,02 | 25,3 % | −3.696,20 | −1.956,20 | −4.751,74 | — | Los caps nunca se activan. No. |
| 16 | `smt_norecovery`, `sl200`, `excl_1200_1400` | 134–403 | 1,01–1,02 | 18,4–25,0 % | negativos | negativos | negativos | — | No. |

### 5.3 Qué recomendar y qué no

- **Para la meta 5x:** la única forma honesta de acercarse es validar `retr33` en
  muestra nueva (borrador #1), que in-sample da 23,3x la base anual, sobrevive
  coste 2× y sin top-5, o confirmar el cambio de riesgo 5 % / cap 10 (borrador #2)
  en muestra nueva, sabiendo que en bb8d da 3,6x y falla coste 2×. No se recomienda
  subir `max_contracts` por encima de 10 ni apilar `retr33` + riesgo 5 % + filtro
  horario: el DD se dispara y el OOS sigue negativo.
- **Para HOME-1:** el 5 % / cap 10 no es 5x en bb8d; es 3,6x con DD 45,8 % del
  inicio y PF 0,99 con coste 2×. Si el objetivo es 5x, la palanca con más evidencia
  es `retr33`/`retr34` (23–25x in-sample, coste 2× OK), pero OOS negativo; no se
  puede prometer. El 5,66x de HOME-147 es de su muestra de 72 ops (base 1.595
  USD/año); el multiplicador depende de la muestra.
- **Si `retr33` falla en muestra nueva:** no rescatar con 0,34 ni 0,30. El
  siguiente candidato sería `tp35` (misma entrada, mejor salida) o `window13_15`
  (filtro horario), cada uno con su propio pre-registro y sin apilar.
- **Candidatos de ezur-bot:** no suben el neto por sí solos. BE 1R, trailing ATR y
  frenos son reductores de riesgo; la pirámide amplifica el riesgo sin edge
  probado; el sizing por volatilidad sigue apagado (HOME-97). Si se implementan,
  debe ser detrás de un flag en config por defecto APAGADO y con pre-registro
  nuevo; no en esta pasada.
- **Lo que no se hace:** no se toca `server/strategy/strategy.py`, ni el lock
  E-ATR-1, ni `data/config.json`, ni la config viva, ni la DB, ni el holdout, ni
  la compuerta forward. No se activa LIVE. No se promete rentabilidad.

---

## 6. Pre-registro borrador #1 — `or_retracement_pct = 0,33`

**Versión:** 0.1 (borrador para discusión; no sellado).
**Fecha:** 2026-12-24.
**Estado:** borrador. No crea lock, no autoriza corridas, no cambia la config viva.
**Hipótesis:** `H-RETR33-2026-12-24`.
**Base:** config viva `profiles/live_8765/config.json` (SHA-256 `bb8d0096…`), `paper`,
`live_enabled=false`, `next_open`.
**Datos:** muestra externa nueva, disjunta de W1–W6, H1, 2024, burn-in y los forwards
existentes. Se adquiere con Databento (crédito de 125 USD) o el proveedor que elija el
dueño; no se usa el CSV 2023-2026.

**Documento completo del pre-registro:** [PRE_REGISTRO_H_RETR33_2026-12-24.md](PRE_REGISTRO_H_RETR33_2026-12-24.md) (v1.1). **Lock de ejecución:** [pre_registro_h_retr33_20261224.lock.json](pre_registro_h_retr33_20261224.lock.json).

**Nota de versión:** la v1.1 del pre-registro (2026-12-24, pre-ejecución) alineó G6 y H4 con §5.1: `max_drawdown` ≤ 8.750 USD (35 % de 25.000) en 1× y en 2×. El borrador #1 de abajo conserva los umbrales originales (2.000 / 2.500 USD) como historial.

### 6.1 Pregunta y endpoint confirmatorio

**Pregunta:** en una muestra externa nueva, ¿`or_retracement_pct = 0,33` mejora el neto
ejecutable y el perfil de riesgo frente a la config viva (`0,382`) con las mismas señales,
costes y `next_open`?

**Endpoint primario único:** `Δnet_1×(0,33 − 0,382)` en USD, con `fill_model = next_open`,
`series_mode = raw`, comisión 0,62/lado y slippage 1 tick. Es el único test inferencial.

**Hipótesis nula:** `Δnet_1× ≤ 0` o el IC95 % incluye cero o falla una puerta operativa.
**Hipótesis alternativa:** `Δnet_1× > 0`, con IC95 % inferior > 0 y p unilateral < 0,025
(alfa 0,05 / 2 brazos). No se añaden brazos, celdas, subgrupos ni bloques después de ver
los datos. `0,34` y `0,30` no se usan como rescate.

### 6.2 Datos y ventanas

| Elemento | Regla |
|---|---|
| Inicio | Primera sesión elegible ≥ 2027-01-04 (o la primera hábil después de la fecha de compra de datos) |
| Muestra | 250 sesiones evaluadas (≈ 1 año), 6 bloques de ~41–42 sesiones |
| Holdout | Últimas 85 sesiones de la muestra, selladas hasta que el desarrollo pase todas las puertas |
| Rolls / festivos / cierres cortos | Excluidos como en el protocolo v1.2; no se imputan |
| Contratos | Trimestrales H/M/U/Z; regla de roll de `PROTOCOLO_BACKTEST.md` §2.2 |
| Validación | D1–D8 de `PROTOCOLO_BACKTEST.md` §2.4; `ok=true`, `aligned=true`, 0 huecos intra-sesión |
| Prohibido | Reutilizar W1–W6, H1, 2024, burn-in o los forwards existentes; interpolar; derivar MNQ de NQ; ajustar fechas después de ver resultados |

Si el proveedor no entrega exactamente el rango, no se sustituye por otro: se redacta una
versión nueva.

### 6.3 Configuración congelada

Los dos brazos clonan la config viva y solo cambian `strategy.or_retracement_pct`:

| Parámetro | Control | Tratamiento |
|---|---:|---:|
| `strategy.or_retracement_pct` | 0,382 | **0,33** |
| `strategy.entry_reference` | `or_retracement` | igual |
| `strategy.entry_trigger` | `touch` | igual |
| `strategy.require_recovery_close` | `true` | igual |
| `smt.require_recovery` | `true` | igual |
| `strategy.tp_rr` | 2,0 | igual |
| `strategy.setup_validity_minutes` | 210 | igual |
| `strategy.retest_tolerance_ticks` | 24 | igual |
| `risk.risk_per_trade_pct` | 2,0 | igual |
| `risk.max_daily_loss_pct` | 6,0 | igual |
| `risk.max_trades_per_day` | 5 | igual |
| `risk.max_contracts` | 15 | igual |
| `risk.max_sl_ticks` | 350 | igual |
| `risk.trade_window_end` | 15:45 | igual |
| `risk.session_close_time` | 15:55 | igual |
| `execution.fill_model` | `next_open` | igual |
| `execution.commission_per_contract_side` | 0,62 | igual |
| `execution.slippage_ticks` | 1 | igual |
| `feed.series_mode` | `raw` | igual |
| `feed.exclude_roll_sessions` | `true` | igual |

Coste 2×: comisión 1,24/lado y slippage 2 ticks, sin cambiar señales, tamaño ni geometría.
El 2× es una puerta de robustez, no un brazo nuevo.

### 6.4 Métricas

Las de `server/stats.py` sobre operaciones cerradas, netas de comisiones y slippage:
operaciones, win rate, profit factor, expectativa USD y R, R total, P&L neto, comisiones,
drawdown máximo y % (cerrado y abierto), Sharpe/Sortino, rachas, MFE/MAE, duración,
por dirección, por hora/día, por mes, barras ambiguas, días operados. Derivadas: IC
bootstrap de la esperanza en R (10.000 remuestreos, semilla fija), drop-best-5,
concentración top-5 y mejor mes, operaciones por sesión.

### 6.5 Criterios de aceptación

**Puertas duras — desarrollo (250 sesiones):**

| ID | Criterio | Umbral |
|---|---|---|
| G1 | Integridad del dataset | D1–D8; 250/250 sesiones; 0 huecos intra-sesión; rolls correctos |
| G2 | Determinismo | Repetir el primer bloque da operaciones idénticas |
| G3 | Raw vs adjusted | Mismas operaciones en el primer bloque con ambos modos |
| G4 | Muestra | ≥ 60 operaciones cerradas por brazo; ≥ 15 largos y ≥ 15 cortos |
| G5 | Edge neto | PF ≥ 1,10 y expectativa ≥ +0,05 R en el brazo 0,33 |
| G6 | Riesgo | DD ≤ 2.000 USD (8 % de 25.000) en 1× y en 2× |
| G7 | Consistencia | ≥ 5/6 bloques con neto positivo en 0,33; ningún bloque con ≥ 15 ops y PF < 0,70 |
| G8 | Robustez a costes | PF ≥ 1,10 con coste 2× |
| G9 | Outliers | Neto > 0 tras quitar las 5 mejores operaciones |
| G10 | Concentración | Top-5 ≤ 50 % del beneficio bruto; mejor bloque ≤ 70 % del neto; ex-mejor-bloque > 0 |
| G11 | Estadística | Límite inferior del IC bootstrap al 80 % de la esperanza en R > 0 |
| G12 | Cortos | PF de cortos ≥ 0,95 y expectativa de cortos ≥ −0,05 R (con ≥ 15 cortos) |
| G13 | Ambigüedad | Barras ambiguas ≤ 5 % de las operaciones |
| G14 | Integridad de resultados | Cada operación con `signal_id`, contrato y `expiry`; sin duplicados ni huérfanas |

**Puertas del holdout (85 sesiones):**

| ID | Criterio | Umbral |
|---|---|---|
| H1 | Integridad | D1–D8; 85/85 sesiones; 0 huecos |
| H2 | Muestra | ≥ 18 operaciones en 0,33 |
| H3 | Edge | PF ≥ 1,00 y expectativa ≥ 0,00 R en 0,33 |
| H4 | Riesgo | DD ≤ 2.500 USD (10 % de 25.000) |
| H5 | Sin cambios | Configuración, dataset y código idénticos a los del desarrollo |

**Resultado global:**

| Desarrollo | Holdout | Resultado |
|---|---|---|
| Todas las G | Todas las H | **APTO para un pre-registro de despliegue** (no cambia la config viva por sí solo) |
| Todas las G | H3 o H4 fallan | **RECHAZADO** |
| Todas las G | Holdout inconcluso | **INCONCLUSO**; no se promueve |
| Alguna G falla | No se ejecuta | **RECHAZADO** o **INCONCLUSO** según G4 |

### 6.6 Regla de decisión

- **PASS:** todas las G y todas las H → se abre un pre-registro de despliegue nuevo. No se
  cambia la config viva en el mismo acto.
- **FAIL:** se mantiene la config viva (`0,382`). No se prueba `0,34` ni `0,30` como
  rescate. No se reutiliza la muestra.
- **INCONCLUSO:** no se promociona; se decide si se amplía la muestra con datos nuevos o se
  cierra la línea.
- **Prohibido:** abrir el holdout antes de que el desarrollo pase todas las G; cambiar
  parámetros después de ver resultados; usar W1–W6 o H1 como confirmación; tocar
  `server/strategy/strategy.py` o el lock E-ATR-1; activar LIVE.

### 6.7 Por qué este pre-registro y no otro

- Es la única palanca con efecto grande medido in-sample: R33 dio +6.429,92 USD y PF 1,96
  frente a +1.481,62 y PF 1,17 de la viva en el perfil manual anterior (W1–W6).
- En desarrollo con la config viva bb8d (362 sesiones): 91 ops, +10.927,90, PF 1,42,
  DD 5.517,24, ex-W4 +524,22, OOS −1.374,54, sin top-5 +4.095,76; coste 2× PF 1,38 y
  +9.643,42. `0,34` da +11.942,26, PF 1,50, ex-W4 +2.441,68, OOS −594,60; `0,30` da
  +9.352,68, PF 1,41, ex-W4 −31,62, OOS −1.924,62. La meseta 0,33–0,34 no se separa
  limpio; por eso el brazo pre-registrado sigue siendo 0,33 (elegido por la evidencia
  2023-2026) y 0,34/0,30 no son rescate.
- Relación con la meta 5x: en dev, `retr33` da 7.607 USD/año = 23,3x la base anual de
  326,6 USD/año; supera la meta 5x in-sample. No es una promesa: el OOS es negativo y la
  muestra es in-sample.
- El efecto es de una sola clave: `or_retracement_pct`. No se mezcla con sizing, TP, SL ni
  filtros.
- El riesgo de sobreajuste es alto: W4 aporta 64,35 % del neto en 2023-2026 y la mayor
  parte del neto en dev, el forward de 5.002 sesiones no tiene potencia suficiente y el
  de 742 no es ejecutable. Por eso la muestra nueva es obligatoria y el holdout se sella.
- Si R33 no pasa, la respuesta honesta es que la línea ORB en MNQ no tiene un edge
  demostrado con esta configuración.

---

## 7. Pre-registro borrador #2 — riesgo 5 % con tope 10 contratos (confirmación HOME-147)

**Versión:** 0.2 (borrador para discusión; no sellado).
**Fecha:** 2026-12-24.
**Estado:** borrador. No crea lock, no autoriza corridas, no cambia la config viva ni
`data/config.json`.
**Hipótesis:** `H-RISK5-CAP10-2026-12-24`.
**Base:** config viva `bb8d…` (2 % por operación, 6 % pérdida diaria, 5 ops/día,
15 contratos, 350 ticks de stop máximo).
**Contexto:** HOME-147 encontró, en su muestra de 72 ops (1,4247 años), que
`risk_per_trade_pct = 5.0` con `max_contracts = 10` da +12.872,68 USD = 9.035 USD/año =
5,66x su base de 1.595 USD/año, DD 8.558 USD (34,2 % del inicio), racha de 13 pérdidas
y P(final < inicio) 19 %. HOME-151 aplica ese cambio en `data/config.json`. Este
borrador es la confirmación en muestra externa nueva; no aplica el cambio por sí solo.
**Datos:** la misma muestra externa nueva del borrador #1 (no W1–W6, no H1, no 2024, no
burn-in, no forwards existentes).

### 7.1 Pregunta y endpoint

**Pregunta:** en una muestra externa nueva, ¿`risk_per_trade_pct = 5.0` con
`max_contracts = 10` (y el resto de la config viva igual) da al menos 5x el neto anual
del brazo 2 % / 15 contratos, con DD ≤ 35 % del capital inicial, PF ≥ 1,10 con coste 2×
y P(final < inicio) ≤ 20 %?

**Endpoint primario:** `Δnet_1× (B − A)` en USD, con `fill_model = next_open`,
`series_mode = raw`, comisión 0,62/lado y slippage 1 tick.
**Endpoint secundario:** neto anualizado B/A (meta ≥ 5x), DD máximo en USD y % del
capital inicial, PF con coste 2×, P(final < inicio) por bootstrap de operaciones.

**Hipótesis nula:** `Δnet_1× ≤ 0` o el IC95 % incluye cero o falla una puerta operativa.
**Hipótesis alternativa:** `Δnet_1× > 0`, con IC95 % inferior > 0 y p unilateral < 0,025
(alfa 0,05 / 2 brazos).

### 7.2 Brazos

| Brazo | `risk_per_trade_pct` | `max_contracts` | `max_daily_loss_pct` | Papel |
|---|---:|---:|---:|---|
| A — viva | 2,0 | 15 | 6,0 | Control |
| B — HOME-147 | 5,0 | 10 | 6,0 | Tratamiento |
| C — sensibilidad | 4,0 | 10 | 6,0 | Sensibilidad (no decide) |

Solo cambian `risk_per_trade_pct` y `max_contracts`. Estrategia, entrada, TP, SL,
ventana, costes y feed son idénticos. No se prueba 6 %, 8 % ni 10 %; no se sube
`max_contracts` por encima de 10 (HOME-147: cap 20/30/50 da más neto pero DD 65–109 %
del inicio y rompe el cost stress). El cap diario de 6 % se queda igual: en dev, subirlo
a 15 % no cambió nada (`risk5_cap10_dl15` idéntico a `risk5_cap10`).

### 7.3 Ventanas y puertas

Misma muestra, bloques y holdout que el borrador #1. Puertas duras: G1–G4 y G14 iguales;
G5: PF ≥ 1,10 en B; G6: DD ≤ 8.750 USD (35 % de 25.000) en B a 1× y 2×; G7: ≥ 5/6
bloques positivos en B; G8: PF ≥ 1,10 con coste 2× en B; G9: neto > 0 tras quitar top-5
en B; G10: top-5 ≤ 50 % del bruto y mejor bloque ≤ 70 % del neto; G11: IC bootstrap
80 % > 0; G12: cortos ≥ 0,95; G13: ambigüedad ≤ 5 %; G15 (meta): neto anualizado B ≥ 5×
A y P(final < inicio) en B ≤ 20 %.
Holdout: H1–H5 iguales, con H3 PF ≥ 1,00 y H4 DD ≤ 10.000 USD (40 % de 25.000); H6:
neto anualizado B ≥ 5× A en el holdout.

### 7.4 Regla de decisión

- **PASS:** B pasa todas las G y H → se confirma el cambio de config en paper y se abre
  un pre-registro de despliegue. No se activa LIVE.
- **FAIL:** se revierte a 2 % / 15 contratos. No se sube el riesgo para compensar.
- **INCONCLUSO:** se mantiene paper; no se sube `max_contracts` ni se prueba 6 %/8 %/10 %
  con la misma muestra.
- **Nota honesta:** en desarrollo con bb8d (83 ops), B da +1.696,68 USD = 3,6x la base
  de 326,6 USD/año, DD 11.448,48 (45,8 % del inicio), ex-W4 −5.885,74, OOS −3.542,82 y
  coste 2× −368,80 (PF 0,99). No llega a 5x y falla el cost stress en esta muestra. El
  5,66x de HOME-147 es de su muestra de 72 ops (base 1.595 USD/año); el multiplicador
  depende de la muestra y del punto de partida. Si B no pasa en la muestra nueva, la
  meta 5x no se sostiene con sizing solo.

---

## 8. Qué no hacer

- No subir `risk_per_trade_pct` para “compensar” un PF cercano a 1. Multiplica el
  drawdown y el riesgo de ruina; no crea edge.
- No presentar el 5 % / cap 10 como “5x” sin la salvedad de la muestra: en bb8d da 3,6x
  con DD 45,8 % del inicio y falla coste 2× (PF 0,99); el 5,66x de HOME-147 es de su
  muestra de 72 ops (base 1.595 USD/año).
- No subir `max_contracts` por encima de 10: HOME-147 vio que cap 20/30/50 da más neto
  pero DD 65–109 % del inicio y rompe el cost stress.
- No apilar `retr33` + riesgo 5 % + filtro horario: `retr33_window13_15` da +3.504,06,
  peor que `window13_15` sola; `retr33_risk5` y `retr34_risk5` tienen DD 70 % del inicio.
- No usar `retr34` ni `retr30` como rescate de `retr33` en la misma muestra.
- No implementar BE 1R, trailing ATR, pirámide ni frenos suaves sin un flag en config
  por defecto APAGADO y un pre-registro nuevo; no suben el neto por sí solos.
- No abrir el holdout `2026-07-01 → 2026-10-30` ni reutilizar W1–W6 como confirmación.
- No tocar `server/strategy/strategy.py`, el lock E-ATR-1, `data/config.json`, la config
  viva, la DB ni la compuerta forward.
- No probar más filtros sobre la misma muestra: la familia de filtros ya está agotada y
  seguir probando es sobreajuste.
- No activar LIVE. No prometer rentabilidad.

---

## 9. Reproducir

```bash
python scripts/research_rentabilidad_20261224.py
python scripts/research_rentabilidad_20261224.py --workers 4 --only retr33,tp35,window13_15
python scripts/research_rentabilidad_20261224.py --workers 4 --no-windows --only risk5_cap10_cost2x
```

El script lee `profiles/live_8765/config.json` y `data/bars.csv`, corre la rejilla en
memoria y escribe `reports/investigacion_rentabilidad_20261224/resultados.json`. Los
`partial_*.jsonl` son intermedios de cada worker (no se commitean). No modifica
`server/`, la config viva, la DB, el holdout ni el forward. La rejilla completa son 50
variantes; las de coste 2× y las de riesgo 5 % / cap 10 se corrieron en continuo
(`--no-windows`) para no alargar la pasada.

Hashes de referencia:

| Objeto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `server/strategy/strategy.py` | `a62aba141b9beefef4a891f35baac18884f67d39704d1dc0ea480fadc4061ebe` |
| `server/strategy/indicators.py` | `549dfa0d2afe39d09d6196b50902cf42092f942e728631b55e062ccc8e06826a` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `docs/experimento_stop_atr.lock.json` | `946980fc71bd885d4080f2786dfc0d830a4da2f4affe0b3845fb75a36a5a50a0` |
