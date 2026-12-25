# Pre-registro H-TREND-2026-12-25 — filtro de tendencia en la entrada frente a la config viva

**Versión:** 1.0
**Fecha:** 2026-12-25
**Hipótesis:** `H-TREND-2026-12-25`
**Estado:** pre-registrado. Lock de ejecución:
`docs/pre_registro_h_trend_20261225.lock.json` (SHA-256 de este documento v1.0 y de la
configuración congelada). No autoriza LIVE, no cambia la config viva, no toca
`data/config.json`, no abre el holdout H1 y no modifica `server/strategy/strategy.py`.
**Base:** config viva `profiles/live_8765/config.json` (SHA-256
`bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`), `paper`,
`live_enabled=false`, broker `none`, `next_open`.
**Investigación que lo motiva:** pantalla Replay del panel. Tres cortos
(`trade id 16 ca0df669782f` del 2025-03-17, `trade id 20 845397d293cf` del 2025-05-12 y
`trade id 21 b67c22c497ee` del 2025-05-16) entraron mientras el precio subía. La
estrategia no tiene filtro de tendencia: solo filtra por ancho del OR, divergencia SMT,
validez del setup y ventana de operación.
**Protocolo de referencia:** [PROTOCOLO_BACKTEST.md](PROTOCOLO_BACKTEST.md) v1.2.

> Este pre-registro no demuestra que el filtro de tendencia sea rentable. Fija de
> antemano qué se va a medir, sobre qué muestra de desarrollo, con qué umbrales y qué
> resultado obliga a rechazarlo. Su valor es que impide cambiar las reglas después de
> ver el backtest.

---

## 0. Respuesta corta

Se pre-registra una prueba de **filtro de tendencia aplicado solo a la entrada** frente a
la config viva `bb8d`. La muestra de desarrollo es **W1–W6** (`data/bars.csv`,
2025-01-10 → 2026-06-30, 362 sesiones evaluadas). El holdout **H1**
(`2026-07-01 → 2026-10-30`, 85 sesiones) **sigue sellado y no se abre** en este
pre-registro. No se usa 2024, no se usa el burn-in y no se reutilizan forwards.

| Elemento | Regla |
|---|---|
| Endpoint primario | `Δnet_1×(variante − base)` en USD, con `next_open`, `raw`, comisión 0,62/lado y slippage 1 tick |
| Brazos | Control `base` (`bb8d`, sin filtro) y 13 variantes de filtro; única diferencia: el filtro de tendencia en la entrada |
| Desarrollo | W1–W6, 362 sesiones evaluadas (2025-01-10 → 2026-06-30), bloques W1–W6 |
| Holdout H1 existente | `2026-07-01 → 2026-10-30`, 85 sesiones: **sigue sellado y no se abre** |
| Decisión | PASS solo si la variante pasa todas las G y la puerta YEDBot; si no, se mantiene la config viva (`bb8d`) |
| Rescate | Ninguna variante se usa como rescate de otra; no se reutiliza W1–W6 como confirmación |

**Lectura honesta:** W1–W6 ya se usaron para investigar la config viva y otras palancas.
Los resultados de este pre-registro son **in-sample y exploratorios**; no son
confirmatorios. Si una variante pasa todas las puertas en desarrollo, queda como
**candidata para un pre-registro nuevo con muestra externa**; no se activa en la config
viva y no se abre H1 para confirmarla.

---

## 1. Reglas de pre-registro

1. Todo lo fijado aquí (ventana, configuración, variantes, métricas y umbrales) se decide
   **antes** de mirar el primer resultado de la pasada de desarrollo.
2. El documento se congela con su SHA-256 en el lock de ejecución. Cualquier cambio
   sustantivo posterior exige **versión nueva** y una **muestra nueva**; no se puede
   reutilizar la muestra de esta versión.
3. El holdout H1 (`2026-07-01 → 2026-10-30`, 85 sesiones) **no se ejecuta** en este
   pre-registro. No se abre para confirmar ni para descartar ninguna variante.
4. No se optimizan parámetros en esta versión. Las 13 variantes están fijadas abajo. No
   se añaden celdas, subgrupos, bloques ni filtros después de ver los datos.
5. Los datos, la configuración efectiva, los hashes y los resultados crudos se archivan
   con cada ejecución. El CSV del proveedor no se versiona ni se redistribuye.
6. No se toca `server/strategy/strategy.py`, ni el lock E-ATR-1, ni el motor, ni
   `data/config.json`, ni `profiles/live_8765/config.json`, ni `docs/LEGAL.md`, ni
   `docs/REMOTE.md`, ni `server/update.py`. El filtro se simula en un script de
   investigación bajo `scripts/` sin modificar el comportamiento del motor.
7. Si una variante pasa todas las puertas en desarrollo, se abre un PR con este
   pre-registro, el informe de investigación, los resultados y los tests, **sin activar
   nada** en la config viva ni en `data/config.json`. Si ninguna pasa, se guarda el
   resultado y se mantiene la config viva.

---

## 2. Pregunta y endpoint confirmatorio

**Pregunta:** en la muestra de desarrollo W1–W6, ¿bloquear las entradas contra la
tendencia (corto si el precio está por encima de la línea de tendencia; largo si está por
debajo) mejora el neto ejecutable y el perfil de riesgo frente a la config viva `bb8d`,
con las mismas señales, costes y `next_open`?

**Endpoint primario único:** `Δnet_1×(variante − base)` en USD, con
`fill_model = next_open`, `series_mode = raw`, comisión 0,62 USD por contrato y lado, y
slippage 1 tick. Es el único test inferencial de la pasada de desarrollo.

**Hipótesis nula (H0):** `Δnet_1× ≤ 0`, o el IC95 % incluye cero, o falla una puerta
operativa.

**Hipótesis alternativa (H1):** `Δnet_1× > 0`, con límite inferior del IC95 % > 0 y
p unilateral < 0,025 (alfa 0,05 / 2 brazos) para la variante seleccionada.

No se añaden brazos, celdas, subgrupos ni bloques después de ver los datos. Si una
variante falla, no se rescata con otra variante de la misma muestra.

**Familia y multiplicidad:**

| Contraste | Papel | Alfa |
|---|---|---|
| `Δnet_1×(variante − base)` para cada una de las 13 variantes | **exploratorio en desarrollo**; la variante que pase todas las puertas queda como candidata | sin alfa confirmatorio en dev |
| `Δnet_1×(variante seleccionada − base)` en muestra externa nueva | **primario confirmatorio** (pre-registro futuro) | 0,025 unilateral |
| Puertas G, YEDBot y H | condiciones operativas conjuntas | sin alfa adicional |

Las 13 variantes se evalúan en desarrollo para elegir como máximo una candidata. La
prueba confirmatoria con alfa 0,025 sería sobre una muestra externa nueva, con un
pre-registro nuevo; no se hace aquí. Las puertas operativas no son tests de superioridad
y no se corrigen entre sí: son condiciones conjuntivas.

---

## 3. Datos y ventanas

### 3.1 Muestra de desarrollo

| Elemento | Regla |
|---|---|
| Origen | `data/bars.csv` (SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`) |
| Inicio | 2025-01-10 |
| Fin | 2026-06-30 |
| Sesiones evaluadas | **362** (W1–W6) |
| Sesiones excluidas | 6 sesiones de roll: 2025-03-13, 2025-06-12, 2025-09-11, 2025-12-11, 2026-03-12, 2026-06-10 |
| Series | `raw`, RTH 09:00–15:59 ET, contratos trimestrales H/M/U/Z |
| Validación | D1–D8 de `PROTOCOLO_BACKTEST.md` §2.4; `ok=true`, `aligned=true`, 0 huecos intra-sesión |
| Prohibido | Abrir H1, usar 2024, usar el burn-in, reutilizar forwards, interpolar, derivar MNQ de NQ, ajustar fechas después de ver resultados |

### 3.2 Bloques del desarrollo

| Bloque | Fechas | Sesiones evaluadas | Papel |
|---|---|---:|---|
| W1 | 2025-01-10 → 2025-03-31 | 54 | Consistencia |
| W2 | 2025-04-01 → 2025-06-30 | 61 | Consistencia |
| W3 | 2025-07-01 → 2025-09-30 | 63 | Consistencia |
| W4 | 2025-10-01 → 2025-12-31 | 63 | Consistencia |
| W5 | 2026-01-01 → 2026-03-31 | 60 | Consistencia / OOS |
| W6 | 2026-04-01 → 2026-06-30 | 61 | Consistencia / OOS |
| **Total** | **2025-01-10 → 2026-06-30** | **362** | Desarrollo |

Los bloques son consecutivos y se definen por fecha de sesión. El OOS de desarrollo es
W5+W6 (121 sesiones). No es una muestra externa: W1–W6 ya se usaron para investigar.

### 3.3 Holdout H1 (sellado)

| Elemento | Regla |
|---|---|
| Ventana | 2026-07-01 → 2026-10-30 |
| Sesiones | 85 |
| Estado | **SELLADO. No se abre en este pre-registro.** |
| Uso | Ninguno. No se ejecuta, no se inspecciona, no se usa para confirmar ni para descartar |

El holdout H1 no se abre aunque una variante pase todas las puertas de desarrollo. Para
usar H1 haría falta un pre-registro nuevo y una autorización explícita del dueño.

---

## 4. Configuración congelada

### 4.1 Base

Los 14 brazos (control + 13 variantes) clonan la config viva `bb8d` y solo se diferencian
en el filtro de tendencia aplicado a la entrada. No se cambia nada más:

| Parámetro | Valor |
|---|---:|
| `strategy.entry_reference` | `or_retracement` |
| `strategy.or_retracement_pct` | 0,382 |
| `strategy.entry_trigger` | `touch` |
| `strategy.require_recovery_close` | `true` |
| `smt.require_recovery` | `true` |
| `strategy.tp_rr` | 2,0 |
| `strategy.setup_validity_minutes` | 210 |
| `strategy.retest_tolerance_ticks` | 24 |
| `risk.risk_per_trade_pct` | 2,0 |
| `risk.max_daily_loss_pct` | 6,0 |
| `risk.max_trades_per_day` | 5 |
| `risk.max_contracts` | 15 |
| `risk.max_sl_ticks` | 350 |
| `risk.trade_window_end` | 15:45 |
| `risk.session_close_time` | 15:55 |
| `execution.fill_model` | `next_open` |
| `execution.commission_per_contract_side` | 0,62 |
| `execution.slippage_ticks` | 1 |
| `feed.series_mode` | `raw` |
| `feed.exclude_roll_sessions` | `true` |

No se cambia stop, TP, validez, retest, sizing, SMT, ORB, cooldown, horario ni
contratos. La comparación es de **una sola palanca**: el filtro de tendencia en la
entrada.

### 4.2 Variantes del filtro

Todas las variantes aplican el filtro **solo a la entrada**: si el filtro bloquea, la
señal se descarta antes del riesgo y de la ejecución. No se cambian stops, objetivos,
tamaño, salidas ni la lógica interna de la estrategia. Una señal bloqueada queda
rechazada para ese día (igual que un rechazo de riesgo): no se vuelve a entrar más tarde
con la misma señal y un precio de entrada viejo.

| Variante | Línea de tendencia | Regla de bloqueo |
|---|---|---|
| `base` | ninguna | control, config viva `bb8d` |
| `ema20_1m` | EMA(20) en 1m | corto si precio > EMA; largo si precio < EMA |
| `ema50_1m` | EMA(50) en 1m | corto si precio > EMA; largo si precio < EMA |
| `ema200_1m` | EMA(200) en 1m | corto si precio > EMA; largo si precio < EMA |
| `ema20_5m` | EMA(20) en 5m | corto si precio > EMA; largo si precio < EMA |
| `ema50_5m` | EMA(50) en 5m | corto si precio > EMA; largo si precio < EMA |
| `ema200_5m` | EMA(200) en 5m | corto si precio > EMA; largo si precio < EMA |
| `ema20_15m` | EMA(20) en 15m | corto si precio > EMA; largo si precio < EMA |
| `ema50_15m` | EMA(50) en 15m | corto si precio > EMA; largo si precio < EMA |
| `ema200_15m` | EMA(200) en 15m | corto si precio > EMA; largo si precio < EMA |
| `vwap` | VWAP de sesión | corto si precio > VWAP; largo si precio < VWAP |
| `ema50_1m_vwap` | EMA(50) en 1m + VWAP | bloquea si cualquiera de las dos bloquea |
| `ema50_5m_vwap` | EMA(50) en 5m + VWAP | bloquea si cualquiera de las dos bloquea |
| `ema50_15m_vwap` | EMA(50) en 15m + VWAP | bloquea si cualquiera de las dos bloquea |

**Definiciones exactas:**

- **Precio de referencia:** cierre de la última vela de 1m de NQ cerrada en el momento en
  que la estrategia emite la señal (el mismo precio que ve la estrategia al evaluar; sin
  look-ahead).
- **EMA(N):** media móvil exponencial estándar con `alpha = 2 / (N + 1)`, sembrada con la
  SMA de los primeros N cierres. Se calcula de forma continua sobre la serie RTH de 1m de
  NQ (sesiones concatenadas, sin barras overnight). Para 5m y 15m se agregan las velas de
  1m en bloques alineados al reloj y solo se usan bloques **completos** (sin look-ahead).
  Si no hay N velas cerradas suficientes, el EMA es `None` y el filtro **no bloquea**.
- **VWAP de sesión:** VWAP acumulado desde las 09:00 ET con precio típico
  `(H + L + C) / 3` y volumen de NQ. Si el volumen acumulado es 0, usa el cierre de la
  vela (misma convención que `server/strategy/indicators.py`).
- **Igualdad:** si el precio es exactamente igual a la línea, **no bloquea**.
- **Combinación:** `ema50_*_vwap` bloquea si el EMA bloquea **o** el VWAP bloquea. Si una
  de las dos líneas no está disponible, decide la otra.
- **Aplicación:** el filtro se evalúa en el momento de la señal, con las velas cerradas
  hasta ese momento. No se aplica a la salida ni a la gestión de la posición.

**Por qué tres combinaciones:** el encargo dice "combinación EMA50 + VWAP" sin fijar la
temporalidad del EMA50. Para no elegirla después de ver resultados, se pre-registran las
tres temporalidades (1m, 5m y 15m) como variantes separadas.

### 4.3 Coste 2×

| Parámetro | 1× | 2× |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 USD | 1,24 USD |
| Slippage por lado | 1 tick | 2 ticks |
| `max_slippage_ticks` | 4 | 4 |
| `execution.fill_model` | `next_open` | `next_open` |
| `feed.series_mode` | `raw` | `raw` |
| `feed.exclude_roll_sessions` | `true` | `true` |

El 2× no cambia señales, tamaño ni geometría; solo comisiones y slippage. Es una puerta
de robustez, no un brazo nuevo.

### 4.4 Rangos de parámetros

En esta versión **no se explora ninguno**. No hay búsqueda en rejilla, ni optimización,
ni selección de la mejor combinación. Solo se comparan las 13 variantes fijadas arriba
contra la base.

---

## 5. Métricas

Se calculan con `server/stats.py` sobre operaciones **cerradas**, netas de comisiones y
slippage. La curva de equity es de P&L cerrado; el drawdown abierto se reporta aparte.

| Métrica | Definición / campo |
|---|---|
| Operaciones | `trades` |
| Win rate | `win_rate` |
| Profit factor | `profit_factor` = beneficio bruto / \|pérdida bruta\| |
| Expectativa USD | `expectancy` = P&L neto / operaciones |
| Expectativa R | media de `r_multiple` |
| R total | `total_r` |
| P&L neto | `net_profit` |
| Comisiones | `fees` |
| Drawdown máximo | `max_drawdown` y `max_drawdown_pct` (cerrado) |
| Drawdown abierto | `max_open_drawdown` y `max_open_drawdown_pct` |
| Sharpe / Sortino | diarios, anualizados a 252 (`sharpe`, `sortino`) |
| Rachas | `best_win_streak`, `worst_loss_streak` |
| MFE / MAE | `avg_mfe_r`, `avg_mae_r` |
| Duración media | `avg_duration_sec` |
| Por dirección | `by_direction` (largos y cortos por separado) |
| Por tipo de señal | `by_signal` |
| Por mes | `monthly` |
| Por hora / día | `by_hour`, `by_weekday` |
| Barras ambiguas | `ambiguous_bars` y `diagnostics.ambiguous_bars` |
| Días operados | `days_traded` |

Métricas derivadas que se calculan en el informe (no están en `compute_stats`):

- **IC bootstrap** de la esperanza en R y del `Δnet_1×`: 10.000 remuestreos con
  reemplazo de las operaciones (no de sesiones), semilla fija `20250102`, percentiles
  2,5 / 10 / 90 / 97,5.
- **Sensibilidad a costes:** comisión 1,24 USD por lado y slippage 2 ticks (máximo 4).
- **Drop-best:** P&L neto tras eliminar las 5 mejores operaciones.
- **Concentración:** peso de las 5 mejores operaciones sobre el beneficio bruto, del
  mejor bloque sobre el P&L neto y del mejor mes sobre el P&L neto.
- **Operaciones por sesión** y porcentaje de sesiones operadas.
- **Impacto de las barras ambiguas:** P&L de las operaciones afectadas y porcentaje sobre
  el total.
- **Monte Carlo:** `server/montecarlo.py` con `risk_per_trade = 500` USD (2 % de 25.000),
  `max_loss = 1.500` USD (6 % diario), `profit_target = 3.000` USD, `simulations = 2.000`,
  `horizon_sessions = 60`, `block_sessions = 20`, semilla `20261223`, `trailing = false`.
  Se reportan `p_max_loss`, `p_target`, `expected_max_drawdown`, `p95_max_drawdown` y
  `expected_final_pnl`.
- **Tres operaciones del Replay:** para cada variante se comprueba si el filtro habría
  bloqueado los cortos del 2025-03-17, 2025-05-12 y 2025-05-16 (ids de la base paper
  `16 ca0df669782f`, `20 845397d293cf`, `21 b67c22c497ee`). Se reporta el resultado de
  la comprobación directa sobre la señal de la operación base y sobre la lista de señales
  bloqueadas de la variante.

---

## 6. Criterios de aceptación

Los umbrales son **puertas de promoción a un pre-registro de despliegue**, no una prueba
de rentabilidad. Se fijan antes de ver resultados y no se relajan después.

### 6.1 Puertas duras — desarrollo (W1–W6, 362 sesiones)

| ID | Criterio | Umbral |
|---|---|---|
| G1 | Integridad del dataset | D1–D8; **362/362** sesiones evaluadas; 0 huecos intra-sesión; rolls correctos |
| G2 | Determinismo | Repetir el primer bloque produce operaciones idénticas |
| G3 | Raw vs adjusted | Mismas operaciones en el primer bloque con ambos modos |
| G4 | Muestra | ≥ **60** operaciones cerradas por brazo; ≥ **15** largos y ≥ **15** cortos |
| G5 | Edge neto | PF ≥ **1,10** y expectativa ≥ **+0,05 R** en la variante |
| G6 | Riesgo | `max_drawdown` ≤ **8.750 USD** (35 % de 25.000) en 1× y en 2× |
| G7 | Consistencia | ≥ **5/6** bloques con neto positivo en la variante; ningún bloque con ≥ 15 ops y PF < 0,70 |
| G8 | Robustez a costes | PF ≥ **1,10** con coste 2× en la variante |
| G9 | Robustez a outliers | P&L neto > 0 tras eliminar las 5 mejores operaciones en la variante |
| G10 | Concentración | Top 5 operaciones ≤ **50 %** del beneficio bruto; mejor bloque ≤ **70 %** del P&L neto; ex-mejor-bloque > 0 |
| G11 | Estadística | Límite inferior del IC bootstrap al **80 %** de la esperanza en R > 0 en la variante |
| G12 | Cortos | PF de cortos ≥ **0,95** y expectativa de cortos ≥ **−0,05 R** (con ≥ 15 cortos) |
| G13 | Ambigüedad | Barras ambiguas ≤ **5 %** de las operaciones |
| G14 | Integridad de resultados | Cada operación tiene `signal_id`, contrato y `expiry`; sin duplicados ni posiciones huérfanas |

Si G4 no se cumple por muestra insuficiente (menos de 60 operaciones, o menos de 15 en
una dirección), el resultado es **INCONCLUSO**, no aprobado: la muestra no permite
distinguir la estrategia de la nada.

### 6.2 Puerta YEDBot (promoción a paper/forward)

Además de G1–G14, la variante debe cumplir la puerta de promoción del proyecto
(`docs/VEREDICTO_ORB_MNQ.md`, `docs/ANALITICA.md`):

| ID | Criterio | Umbral |
|---|---|---|
| Y1 | Muestra | ≥ **40** operaciones cerradas en la variante |
| Y2 | Edge neto | PF ≥ **1,335** en 1× |
| Y3 | Costes dobles | PF ≥ **1,10** en 2× |

### 6.3 Puertas del holdout H1 (85 sesiones) — NO SE EJECUTAN

| ID | Criterio | Umbral |
|---|---|---|
| H1 | Integridad | D1–D8; **85/85** sesiones evaluadas; 0 huecos intra-sesión |
| H2 | Muestra | ≥ **18** operaciones en la variante |
| H3 | Edge | PF ≥ **1,00** y expectativa ≥ **0,00 R** en la variante |
| H4 | Riesgo | `max_drawdown` ≤ **8.750 USD** (35 % de 25.000) en 1× y en 2× |
| H5 | Sin cambios | Configuración, dataset y código idénticos a los del desarrollo |

**H1 no se abre en este pre-registro.** Las puertas H1–H5 quedan definidas para un
pre-registro futuro con autorización explícita; no se evalúan aquí.

### 6.4 Resultado global

| Desarrollo (W1–W6) | Holdout H1 | Resultado |
|---|---|---|
| Todas las G y Y1–Y3 cumplidas | No se ejecuta | **APTO como candidato para un pre-registro nuevo con muestra externa** (no cambia la config viva por sí solo) |
| Alguna G o Y falla | No se ejecuta | **RECHAZADO** o **INCONCLUSO** según G4 |
| Holdout H1 | — | **SELLADO. No se abre.** |

"APTO como candidato" no significa apto para LIVE. El modo LIVE sigue bloqueado por falta
de adaptador de broker y no se habilita con este pre-registro.

---

## 7. Regla de decisión

- **PASS:** todas las G y Y1–Y3 en una variante → queda como candidata para un
  pre-registro nuevo con muestra externa. No se cambia la config viva en el mismo acto.
  No se activa LIVE. H1 sigue sellado.
- **FAIL:** se mantiene la config viva (`bb8d`). No se rescata con otra variante de la
  misma muestra. No se reutiliza W1–W6 como confirmación.
- **INCONCLUSO:** G4 no se cumple → no se promociona; se decide si se amplía la muestra
  con datos nuevos o se cierra la línea.
- **Prohibido:** abrir H1; cambiar parámetros después de ver resultados; usar W1–W6 como
  confirmación; tocar `server/strategy/strategy.py` o el lock E-ATR-1; tocar
  `data/config.json` o la config viva; activar LIVE; reutilizar los forwards existentes;
  usar 2024 o el burn-in.

### 7.1 Qué rechaza la hipótesis

La hipótesis se rechaza si ocurre cualquiera de estas condiciones:

1. **Endpoint primario:** `Δnet_1×(variante − base) ≤ 0`, o el IC95 % incluye cero, o
   p unilateral ≥ 0,025.
2. **Puerta G4:** menos de 60 operaciones por brazo, o menos de 15 largos o 15 cortos →
   `INCONCLUSO` (no PASS).
3. **Puerta G5:** PF < 1,10 o expectativa < +0,05 R en la variante.
4. **Puerta G6:** DD > 8.750 USD en 1× o en 2×.
5. **Puerta G7:** menos de 5/6 bloques positivos, o un bloque con ≥ 15 ops y PF < 0,70.
6. **Puerta G8:** PF < 1,10 con coste 2×.
7. **Puerta G9:** neto ≤ 0 tras quitar las 5 mejores operaciones.
8. **Puerta G10:** top-5 > 50 % del bruto, mejor bloque > 70 % del neto, o
   ex-mejor-bloque ≤ 0.
9. **Puerta G11:** límite inferior del IC bootstrap al 80 % de la esperanza en R ≤ 0.
10. **Puerta G12:** PF de cortos < 0,95 o expectativa de cortos < −0,05 R.
11. **Puerta G13:** barras ambiguas > 5 % de las operaciones.
12. **Puerta G14:** operación sin `signal_id`, contrato o `expiry`, duplicada o huérfana.
13. **Puerta YEDBot:** menos de 40 operaciones, PF < 1,335 en 1× o PF < 1,10 en 2×.
14. **Integridad de datos:** D1–D8 no se cumplen → no hay backtest.

Si una variante falla, no se rescata con otra variante de la misma muestra. El siguiente
candidato, si se quiere, sería una variante distinta con su propio pre-registro y sin
apilar.

---

## 8. Evidencia que motiva la hipótesis y límites honestos

### 8.1 Las tres operaciones del Replay

En la pantalla Replay del panel, tres cortos entraron mientras el precio subía:

| Trade id | Fecha | Dirección | Observación |
|---|---|---|---|
| `16 ca0df669782f` | 2025-03-17 | corto | entró con el precio subiendo |
| `20 845397d293cf` | 2025-05-12 | corto | entró con el precio subiendo |
| `21 b67c22c497ee` | 2025-05-16 | corto | entró con el precio subiendo |

La estrategia no tiene filtro de tendencia: solo filtra por ancho del OR, divergencia
SMT, validez del setup y ventana de operación. La hipótesis es que bloquear las entradas
contra la tendencia mejora el neto y el perfil de riesgo.

### 8.2 Lo que la evidencia permite y no permite

- **Permite** fijar esta hipótesis y este pre-registro antes de correr la pasada de
  desarrollo.
- **No permite** declarar el filtro confirmado: W1–W6 ya se usaron para investigar y la
  pasada es in-sample.
- **No permite** prometer rentabilidad: si el filtro no pasa las puertas, la respuesta
  honesta es que la línea ORB en MNQ no tiene un edge demostrado con esta configuración.
- **No permite** abrir H1: H1 sigue sellado y no se usa para confirmar ni para descartar.
- **No permite** asumir que las tres operaciones del Replay son idénticas a las del
  backtest: son operaciones paper de la base del panel; la comprobación en el backtest se
  hace sobre las operaciones de la config viva en las mismas fechas y direcciones.

### 8.3 Caveats honestos

- **In-sample:** todos los números de la pasada de desarrollo son de desarrollo y no
  confirmatorios. No se corrigió por comparaciones múltiples.
- **Múltiples variantes:** se prueban 13 filtros; es exploratorio. La variante que pase
  no queda confirmada por ello.
- **Muestra:** el filtro puede reducir las operaciones por debajo de G4 (60 ops) o de Y1
  (40 ops). Si pasa, el resultado es `INCONCLUSO` o `RECHAZADO`, no PASS.
- **Filtro en script:** el filtro se simula en `scripts/research_tendencia_20261225.py`
  sin modificar `server/strategy/strategy.py` ni el motor. El script envuelve la
  estrategia y descarta la señal antes del riesgo y la ejecución; el resto del motor
  (riesgo, sizing, límites diarios, ejecución) se recalcula de forma honesta.
- **Indicadores:** EMA y VWAP se calculan sobre la serie RTH de 1m de NQ (la misma que ve
  la estrategia). El EMA es continuo entre sesiones (sin overnight); el VWAP se reinicia
  cada sesión a las 09:00 ET. Los bloques de 5m y 15m solo usan velas completas.
- **Holdout H1:** `2026-07-01 → 2026-10-30` (85 sesiones) sigue sellado y no se abre en
  este pre-registro.
- **No se promete rentabilidad.** Si el filtro falla en desarrollo, la respuesta honesta
  es que la línea ORB en MNQ no tiene un edge demostrado con esta configuración.

---

## 9. Procedimiento de ejecución

1. Verificar el SHA-256 de este pre-registro y de la config base `bb8d` contra el lock.
2. Ejecutar `python scripts/research_tendencia_20261225.py` (solo desarrollo W1–W6, sin
   holdout). El script corre la base y las 13 variantes en 1× y 2×, calcula métricas,
   puertas, bootstrap, Monte Carlo y la comprobación de las tres operaciones del Replay.
3. Guardar los resultados crudos en
   `reports/investigacion_tendencia_20261225/resultados.json`.
4. Escribir el informe de investigación con la tabla de resultados, el método, los límites
   y el veredicto PASS/FAIL/INCONCLUSO por variante.
5. Si una variante pasa todas las puertas: abrir un PR con este pre-registro, el informe,
   los resultados y los tests, **sin activar nada** en la config viva ni en
   `data/config.json`. Si ninguna pasa: guardar el resultado y decirlo claramente.
6. No abrir H1. No tocar `server/strategy/strategy.py`, el lock E-ATR-1, `data/config.json`,
   `profiles/live_8765/config.json`, `docs/LEGAL.md`, `docs/REMOTE.md` ni
   `server/update.py`.

---

## 10. Registro de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 1.0 | 2026-12-25 | Versión inicial pre-registrada | Fija hipótesis, endpoint, 13 variantes de filtro de tendencia, ventana de desarrollo W1–W6, puertas G/Y/H, regla de decisión y holdout H1 sellado |

Reglas:

- Antes de ejecutar: cualquier corrección exige versión nueva y regenerar el lock.
- Después de ver resultados de desarrollo: no se admite ningún cambio dentro de esta
  versión. Cualquier mejora es una versión nueva con una muestra nueva.
- H1 no se abre en esta versión.

---

## 11. Limitaciones

- El backtest usa velas de 1 minuto y ejecución a la apertura siguiente; no modela libro
  de órdenes, cola ni latencia variable. El slippage es fijo y acotado.
- En velas ambiguas se asume el peor caso (SL primero). Es conservador, pero no sustituye
  a datos de tick.
- No hay parciales, ni órdenes nativas, ni rechazos de broker.
- La regla de roll es de calendario, no de volumen. Es determinista, pero puede diferir
  del momento en que el mercado real cambia de liquidez.
- La muestra esperada (~60–100 operaciones por brazo) da intervalos de confianza amplios.
  Un resultado positivo no prueba una ventaja duradera; uno negativo no descarta una
  variante mejor.
- El bootstrap remuestrea operaciones, no sesiones: no corrige la dependencia entre las
  hasta cinco operaciones de un mismo día. El IC debe leerse como una cota optimista de
  la precisión.
- El tamaño se fija al 2 % del capital con un máximo de 15 contratos; cambios de capital
  cambian el tamaño y los resultados en USD.
- Los datos son para investigación personal; no se redistribuyen.
- Nada de esto valida el camino Short más allá de lo que muestre la muestra. La variante
  bajista de SMT sigue sin validación estadística independiente.
- Este pre-registro no cambia la config viva, no toca `data/config.json`, no abre el
  holdout H1 y no activa LIVE.
