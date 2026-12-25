# Investigación del filtro de tendencia — 2026-12-25

**Fecha:** 2026-12-25
**Hipótesis:** `H-TREND-2026-12-25`
**Pre-registro:** [PRE_REGISTRO_H_TREND_2026-12-25.md](PRE_REGISTRO_H_TREND_2026-12-25.md) v1.0
**Lock:** [pre_registro_h_trend_20261225.lock.json](pre_registro_h_trend_20261225.lock.json)
**Naturaleza:** investigación de solo lectura sobre datos de desarrollo. No se tocó
`server/strategy/strategy.py`, ni el motor, ni la configuración viva, ni
`data/config.json`, ni la base de datos, ni el holdout H1, ni el forward. No se ejecutó
LIVE. No se promete rentabilidad.

**Datos:** `data/bars.csv` (SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`),
2025-01-10 → 2026-06-30, 362 sesiones evaluadas (W1–W6).
**Config base:** `profiles/live_8765/config.json` (SHA-256 `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`),
`paper`, `live_enabled=false`, `next_open`, `or_retracement` 0,382, TP 2R, riesgo
2 % / 6 % / 5 ops / 15 contratos / 350 ticks.
**Holdout:** `2026-07-01 → 2026-10-30` (85 sesiones) sellado; no se abrió.
**Forward:** compuerta sellada hasta 2027-06-14; no se tocó.
**Script:** `scripts/research_tendencia_20261225.py`.
**Resultados:** `reports/investigacion_tendencia_20261225/resultados.json`.

---

## 0. Resumen

1. **Ninguna variante pasa las puertas.** Las 13 variantes de filtro de tendencia
   reducen la muestra por debajo de G4 (≥ 60 operaciones) y de Y1 (≥ 40 operaciones):
   quedan entre 8 y 48 operaciones. El veredicto es **FAIL** para las 13 y para la base.
   La config viva `bb8d` se mantiene sin cambios y el holdout H1 sigue sellado.
2. **El filtro sí bloquea los cortos contra tendencia del Replay, pero no de forma
   selectiva.** El corto del 2025-05-16 lo bloquean las 13 variantes; el del 2025-03-17
   lo bloquean solo `ema200_5m`, `ema50_15m` y `ema50_15m_vwap`; el del 2025-05-12 no
   aparece como señal de `bb8d` en `data/bars.csv` (ni raw ni adjusted), así que el
   backtest no lo reproduce.
3. **La mejor variante en neto y PF es `vwap`:** 30 ops, +4.805,80 USD, PF 1,63,
   DD 2.560,06, OOS W5+W6 −330,24, coste 2× PF 1,57, 5/6 bloques positivos. Pero falla
   G4 (30 < 60 ops), G9 (sin top-5 −430,24) y G12 (12 cortos < 15); también falla Y1
   (30 < 40 ops). No se promociona.
4. **`ema20_5m` es la mejor en PF:** 14 ops, +2.343,94 USD, PF 1,83, DD 1.228,92,
   OOS +1.023,36, coste 2× PF 1,76, 6/6 bloques positivos. Pero falla G4 (14 ops), G9
   (sin top-5 −1.801,04), G10 (top-5 79,97 % del bruto), G11 (IC80 R −0,0472), G12
   (4 cortos) y Y1 (14 < 40). No se promociona.
5. **Las demás variantes son peores que la base o quedan con muy poca muestra.** Ocho de
   las 13 tienen neto negativo; las que tienen neto positivo dependen de muy pocas
   operaciones y no sobreviven a quitar el top-5.
6. **Lo honesto es no activar nada.** El filtro de tendencia no pasa las puertas en
   desarrollo. No se abre H1, no se cambia `profiles/live_8765/config.json`, no se toca
   `data/config.json` y no se activa LIVE. Si se quiere seguir esta línea, hace falta una
   muestra externa nueva y un pre-registro nuevo; no se rescata con otra variante de
   W1–W6.

---

## 1. Alcance y reglas respetadas

- **No se tocó** `server/strategy/strategy.py` (congelado por el lock E-ATR-1), ni
  `server/strategy/indicators.py`, ni el motor, ni los tests golden, ni los locks, ni
  `data/config.json`, ni `profiles/live_8765/config.json`, ni la DB viva, ni
  `server/update.py`, ni `docs/LEGAL.md`, ni `docs/REMOTE.md`.
- **No se abrió** el holdout `2026-07-01 → 2026-10-30`. Todos los backtests terminan el
  2026-06-30.
- **No se tocó** la compuerta forward del test vivo (`var/forward_vivo/`, config `bb8d…`,
  deadline 2027-06-14).
- Los backtests de esta pasada son **in-sample, solo desarrollo, no confirmatorios**. No
  se corrigió por comparaciones múltiples. No se usó el holdout.
- El filtro se simuló en `scripts/research_tendencia_20261225.py` sin modificar el
  servidor ni el motor. El script envuelve `ORBStrategy` y descarta la señal antes del
  riesgo y de la ejecución; el resto del motor se recalcula de forma honesta.

---

## 2. Método

### 2.1 Cómo se simula el filtro sin tocar el motor

El motor (`server/backtest.py::_simulate`) instancia `ORBStrategy` y llama a
`strategy.evaluate(nq, es, True)` en cada vela. El script de investigación:

1. Precalcula los indicadores por sesión y por vela (EMA de 1m, 5m y 15m; VWAP de
   sesión) sin look-ahead.
2. Sustituye temporalmente `bt.ORBStrategy` por una subclase `TrendFilteredStrategy`
   que envuelve `evaluate`:
   - Llama a la estrategia congelada y cachea su `Assess` crudo por `(día, nº de velas)`.
     La evaluación es determinista y no depende del filtro, así que la caché se comparte
     entre variantes y entre 1× y 2×.
   - Devuelve una copia superficial del `Assess` con una señal nueva (el motor muta
     `qty`, `risk_amount` y `meta`).
   - Si el filtro bloquea, pone `assess.signal = None`, marca
     `reject_code = "trend_filter"` y rechaza ese `signal_id` para el resto de la sesión
     (igual que un rechazo de riesgo): la misma señal no se vuelve a entrar más tarde con
     un precio de entrada viejo.
3. Deja que el motor real haga el resto: riesgo, sizing, límites diarios, cooldown,
   ejecución `next_open`, comisiones y slippage. Si bloquear una operación cambia la
   equity o el cupo diario, las operaciones siguientes se recalculan con el estado real
   de la variante, no con una lista post-procesada.

**Límites del método:**

- El filtro es una simulación de investigación: no existe en `server/strategy/strategy.py`
  ni en la config viva. No se activa nada.
- El filtro se evalúa en el momento en que la estrategia emite la señal, con el cierre de
  la última vela de 1m cerrada. No usa velas futuras.
- La caché de evaluación cruda es válida porque la estrategia congelada no depende del
  filtro ni de los costes; solo cambia el estado del motor (riesgo/ejecución).
- El script no reproduce el motor en vivo ni el broker; usa el mismo `_simulate` del
  backtest.

### 2.2 Definiciones de los indicadores

- **Precio de referencia:** cierre de la última vela de 1m de NQ cerrada en el momento de
  la señal.
- **EMA(N):** EMA estándar con `alpha = 2 / (N + 1)`, sembrada con la SMA de los primeros
  N cierres. Se calcula de forma continua sobre la serie RTH de 1m de NQ (sesiones
  concatenadas, sin overnight). Para 5m y 15m se agregan las velas de 1m en bloques
  alineados al reloj y solo se usan bloques completos. Si no hay N velas cerradas, el
  EMA es `None` y el filtro no bloquea.
- **VWAP de sesión:** VWAP acumulado desde las 09:00 ET con precio típico
  `(H + L + C) / 3` y volumen de NQ; si el volumen acumulado es 0, usa el cierre de la
  vela.
- **Bloqueo:** corto si precio > línea; largo si precio < línea. La igualdad no bloquea.
  La combinación `ema50_*_vwap` bloquea si cualquiera de las dos bloquea.

### 2.3 Variantes

| Variante | Línea de tendencia |
|---|---|
| `base` | ninguna (config viva `bb8d`) |
| `ema20_1m`, `ema50_1m`, `ema200_1m` | EMA(20/50/200) en 1m |
| `ema20_5m`, `ema50_5m`, `ema200_5m` | EMA(20/50/200) en 5m |
| `ema20_15m`, `ema50_15m`, `ema200_15m` | EMA(20/50/200) en 15m |
| `vwap` | VWAP de sesión |
| `ema50_1m_vwap`, `ema50_5m_vwap`, `ema50_15m_vwap` | EMA(50) en 1m/5m/15m + VWAP |

### 2.4 Comprobaciones de integridad

| Check | Resultado |
|---|---|
| G1 dataset | 362/362 sesiones, `aligned=true`, `session_validation.ok=true`, 0 sesiones inválidas, 0 sesiones ausentes, CSV válido |
| G2 determinismo | W1 repetido con la base produce operaciones idénticas |
| G3 raw vs adjusted | W1 con series raw y adjusted produce las mismas operaciones |
| G14 integridad | Todas las operaciones tienen `signal_id`, contrato y `expiry`; sin duplicados |

---

## 3. Resultados (desarrollo W1–W6, 362 sesiones)

Todos los números son **in-sample, solo desarrollo, no confirmatorios**. La tabla usa
capital continuo de 25.000 USD, `next_open`, `raw`, comisión 0,62/lado y slippage 1 tick.
El coste 2× usa comisión 1,24/lado y slippage 2 ticks. El Monte Carlo usa
`server/montecarlo.py` con `risk_per_trade = 500`, `max_loss = 1.500`,
`profit_target = 3.000`, 2.000 simulaciones, horizonte 60 sesiones, bloques de 20
sesiones y semilla `20261223`.

| Variante | Ops | Neto USD | PF | DD USD | OOS W5+W6 | Coste 2× PF | Coste 2× neto | Sin top-5 | MC p_max_loss | MC DD esp. | MC DD P95 | 3 trades Replay | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `base` | 83 | +469,16 | 1,02 | 6.329,52 | −1.956,20 | 0,95 | −1.274,68 | −4.751,74 | 0,619 | 2.155,82 | 4.100,00 | 03-17: no · 05-12: sin señal · 05-16: no | FAIL |
| `ema20_1m` | 16 | +1.692,14 | 1,50 | 2.008,14 | +1.395,00 | 1,44 | +1.494,78 | −2.315,94 | 0,000 | 1.965,00 | 1.965,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_1m` | 11 | −869,70 | 0,71 | 2.240,58 | +479,40 | 0,67 | −992,90 | −2.984,22 | 1,000 | 1.965,00 | 1.965,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema200_1m` | 29 | −2.008,92 | 0,75 | 4.391,58 | −122,08 | 0,72 | −2.299,34 | −5.882,90 | 0,493 | 1.069,59 | 2.005,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema20_5m` | 14 | +2.343,94 | 1,83 | 1.228,92 | +1.023,36 | 1,76 | +2.193,38 | −1.801,04 | 0,000 | 1.000,00 | 1.000,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_5m` | 31 | −3.211,50 | 0,66 | 4.138,34 | −1.577,90 | 0,64 | −3.400,52 | −7.085,48 | 0,746 | 2.626,08 | 4.540,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema200_5m` | 46 | −1.118,18 | 0,91 | 4.270,96 | +243,70 | 0,87 | −1.627,86 | −5.177,22 | 0,983 | 2.192,91 | 3.000,00 | 03-17: sí · 05-12: sin señal · 05-16: sí | FAIL |
| `ema20_15m` | 38 | −2.840,46 | 0,74 | 4.194,94 | −556,28 | 0,73 | −3.070,94 | −6.794,96 | 0,755 | 2.556,45 | 3.905,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_15m` | 46 | −2.332,58 | 0,82 | 4.532,24 | −497,74 | 0,81 | −2.535,70 | −6.391,62 | 0,996 | 2.194,80 | 2.905,00 | 03-17: sí · 05-12: sin señal · 05-16: sí | FAIL |
| `ema200_15m` | 48 | −361,76 | 0,97 | 5.336,94 | −491,78 | 0,93 | −1.013,20 | −4.870,86 | 0,660 | 1.299,66 | 1.910,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `vwap` | 30 | +4.805,80 | 1,63 | 2.560,06 | −330,24 | 1,57 | +4.412,56 | −430,24 | 0,000 | 329,34 | 660,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_1m_vwap` | 8 | +48,94 | 1,02 | 1.412,30 | +729,60 | 0,97 | −65,14 | −2.083,34 | 0,000 | 1.000,00 | 1.000,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_5m_vwap` | 17 | +1.965,44 | 1,48 | 1.464,64 | −147,52 | 1,42 | +1.757,86 | −2.402,30 | 0,000 | 1.000,00 | 1.000,00 | 03-17: no · 05-12: sin señal · 05-16: sí | FAIL |
| `ema50_15m_vwap` | 17 | +2.056,16 | 1,54 | 1.287,12 | −263,76 | 1,53 | +1.980,30 | −2.470,84 | 0,000 | 970,00 | 970,00 | 03-17: sí · 05-12: sin señal · 05-16: sí | FAIL |

**Lectura rápida:**

- **Ninguna variante llega a 60 operaciones** (G4) ni a 40 (Y1). La que más se acerca es
  `ema200_15m` con 48 ops, pero pierde −361,76 USD y tiene PF 0,97.
- **`vwap`** es la mejor en neto (+4.805,80) y PF (1,63), con DD 2.560,06 y coste 2× PF
  1,57. Falla G4 (30 ops), G9 (sin top-5 −430,24) y G12 (12 cortos < 15); también falla
  Y1 (30 < 40). Su OOS W5+W6 es −330,24.
- **`ema20_5m`** es la mejor en PF (1,83) y tiene OOS +1.023,36 y 6/6 bloques positivos,
  pero solo 14 ops, top-5 79,97 % del bruto, sin top-5 −1.801,04, IC80 R −0,0472 y 4
  cortos. No es promocionable.
- **`ema20_1m`** tiene 16 ops, PF 1,50, OOS +1.395,00, pero top-5 79,44 %, sin top-5
  −2.315,94, IC80 R −0,1925 y 7 cortos.
- **Las combinaciones EMA50+VWAP** (`ema50_5m_vwap`, `ema50_15m_vwap`) tienen 17 ops,
  PF 1,48–1,54, pero 4/6 bloques positivos, top-5 71,79–77,48 %, sin top-5 −2.402,30 /
  −2.470,84 y 3–6 cortos.
- **Ocho de las 13 variantes tienen neto negativo** (`ema50_1m`, `ema200_1m`,
  `ema50_5m`, `ema200_5m`, `ema20_15m`, `ema50_15m`, `ema200_15m` y la base). El filtro
  no mejora de forma general a la config viva.

---

## 4. Puertas por variante

Puertas G1–G14 y Y1–Y3 del pre-registro. `OK` = cumple; `NO` = falla.

| Variante | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G12 | G13 | G14 | Y1 | Y2 | Y3 | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `base` | OK | OK | OK | OK | NO | OK | NO | NO | NO | NO | NO | OK | OK | OK | OK | NO | NO | FAIL |
| `ema20_1m` | OK | OK | OK | NO | OK | OK | OK | OK | NO | NO | NO | NO | OK | OK | NO | OK | OK | FAIL |
| `ema50_1m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | NO | NO | NO | FAIL |
| `ema200_1m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | NO | NO | NO | FAIL |
| `ema20_5m` | OK | OK | OK | NO | OK | OK | OK | OK | NO | NO | NO | NO | OK | OK | NO | OK | OK | FAIL |
| `ema50_5m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | NO | NO | NO | FAIL |
| `ema200_5m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | OK | NO | NO | FAIL |
| `ema20_15m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | NO | NO | NO | FAIL |
| `ema50_15m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | OK | NO | NO | FAIL |
| `ema200_15m` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | OK | NO | NO | FAIL |
| `vwap` | OK | OK | OK | NO | OK | OK | OK | OK | NO | OK | OK | NO | OK | OK | NO | OK | OK | FAIL |
| `ema50_1m_vwap` | OK | OK | OK | NO | NO | OK | NO | NO | NO | NO | NO | NO | OK | OK | NO | NO | NO | FAIL |
| `ema50_5m_vwap` | OK | OK | OK | NO | OK | OK | NO | OK | NO | NO | NO | NO | OK | OK | NO | OK | OK | FAIL |
| `ema50_15m_vwap` | OK | OK | OK | NO | OK | OK | NO | OK | NO | NO | NO | NO | OK | OK | NO | OK | OK | FAIL |

**Qué falla en las mejores:**

- **`vwap`**: G4 (30 ops < 60), G9 (sin top-5 −430,24), G12 (12 cortos < 15), Y1 (30 < 40).
  Cumple G5 (PF 1,63, R +0,37), G6 (DD 2.560,06 ≤ 8.750 en 1× y 2×), G7 (5/6 bloques),
  G8 (PF 2× 1,57), G10 (top-5 42,24 %, mejor bloque 48,65 %, ex-mejor +2.467,90), G11
  (IC80 R +0,0747), G13, G14, Y2 (PF 1,63 ≥ 1,335) y Y3 (PF 2× 1,57 ≥ 1,10).
- **`ema20_5m`**: G4 (14 ops), G9 (−1.801,04), G10 (top-5 79,97 %), G11 (IC80 R −0,0472),
  G12 (4 cortos), Y1 (14 < 40). Cumple G5, G6, G7 (6/6), G8, G13, G14, Y2, Y3.
- **`ema20_1m`**: G4 (16 ops), G9 (−2.315,94), G10 (top-5 79,44 %), G11 (IC80 R −0,1925),
  G12 (7 cortos), Y1 (16 < 40). Cumple G5, G6, G7 (5/6), G8, G13, G14, Y2, Y3.
- **`ema50_5m_vwap` / `ema50_15m_vwap`**: G4 (17 ops), G7 (4/6 bloques), G9, G10, G11,
  G12 (6 y 3 cortos), Y1 (17 < 40). Cumplen G5, G6, G8, G13, G14, Y2, Y3.

**La base** falla G5 (PF 1,02, R +0,07), G7 (2/6 bloques), G8 (PF 2× 0,95), G9
(−4.751,74), G10 (mejor bloque 887,83 % del neto, ex-mejor −3.696,20), G11 (IC80 R
−0,1165), Y2 (PF 1,02 < 1,335) y Y3 (PF 2× 0,95 < 1,10). Cumple G4 (83 ops, 48L/35S),
G6 (DD 6.329,52 ≤ 8.750 en 1× y 2×), G12 (35 cortos, PF 1,03, R +0,11), G13, G14 y Y1.

---

## 5. Bloques W1–W6 (capital continuo)

| Variante | W1 | W2 | W3 | W4 | W5 | W6 | Bloques + |
|---|---:|---:|---:|---:|---:|---:|---:|
| `base` | +1.990,70 | −452,96 | −3.277,74 | +4.165,36 | −782,22 | −1.173,98 | 2/6 |
| `ema20_1m` | +291,76 | +355,56 | −1.450,26 | +1.100,08 | +355,08 | +1.039,92 | 5/6 |
| `ema50_1m` | −254,40 | +355,56 | −1.450,26 | +0,00 | +355,08 | +124,32 | 3/6 |
| `ema200_1m` | −2.162,54 | +355,56 | −1.950,62 | +1.870,76 | +587,52 | −709,60 | 3/6 |
| `ema20_5m` | +152,94 | +355,56 | +192,20 | +619,88 | +881,28 | +142,08 | 6/6 |
| `ema50_5m` | −2.162,54 | +355,56 | −1.697,38 | +1.870,76 | +277,60 | −1.855,50 | 3/6 |
| `ema200_5m` | +373,94 | −629,62 | −2.782,24 | +1.676,04 | +277,60 | −33,90 | 3/6 |
| `ema20_15m` | −1.944,42 | +355,56 | −1.858,12 | +1.162,80 | +277,60 | −833,88 | 3/6 |
| `ema50_15m` | +373,94 | −335,14 | −3.338,00 | +1.464,36 | +277,60 | −775,34 | 3/6 |
| `ema200_15m` | +1.461,42 | −1.639,20 | −1.290,78 | +1.598,58 | +238,86 | −730,64 | 3/6 |
| `vwap` | +1.782,54 | +709,66 | +305,94 | +2.337,90 | +881,28 | −1.211,52 | 5/6 |
| `ema50_1m_vwap` | −254,40 | +671,04 | −1.097,30 | +0,00 | +587,52 | +142,08 | 3/6 |
| `ema50_5m_vwap` | −29,30 | +671,04 | +199,46 | +1.271,76 | +881,28 | −1.028,80 | 4/6 |
| `ema50_15m_vwap` | +1.752,60 | +138,08 | −617,58 | +1.046,82 | +881,28 | −1.145,04 | 4/6 |

---

## 6. Bootstrap (10.000 remuestreos, semilla 20250102)

IC bootstrap de la esperanza en R (remuestreo de operaciones) y del Δnet frente a la base
(remuestreo independiente de cada brazo).

| Variante | R medio | IC80 R (p10, p90) | IC95 R (p2,5, p97,5) | Δnet vs base | IC95 Δnet (p2,5, p97,5) |
|---|---:|---|---|---:|---|
| `base` | +0,07 | [−0,1165, +0,2517] | [−0,2146, +0,3501] | +161,55 | [−16.878,39, +16.689,56] |
| `ema20_1m` | +0,20 | [−0,1925, +0,5912] | [−0,3794, +0,8081] | +1.209,89 | [−11.595,72, +13.928,22] |
| `ema50_1m` | −0,23 | [−0,5918, +0,1282] | [−0,7309, +0,3291] | −1.382,27 | [−13.585,32, +10.899,97] |
| `ema200_1m` | −0,13 | [−0,3990, +0,1566] | [−0,5345, +0,3131] | −2.517,86 | [−15.533,52, +10.541,45] |
| `ema20_5m` | +0,36 | [−0,0472, +0,7614] | [−0,2486, +0,9743] | +1.869,29 | [−11.032,32, +14.524,04] |
| `ema50_5m` | −0,19 | [−0,4458, +0,0839] | [−0,5735, +0,2332] | −3.704,14 | [−16.960,31, +9.121,13] |
| `ema200_5m` | −0,03 | [−0,2537, +0,2048] | [−0,3620, +0,3300] | −1.536,41 | [−15.611,28, +12.230,83] |
| `ema20_15m` | −0,14 | [−0,3868, +0,1145] | [−0,5034, +0,2437] | −3.284,62 | [−16.890,05, +10.545,29] |
| `ema50_15m` | −0,06 | [−0,2817, +0,1637] | [−0,3967, +0,2833] | −2.770,64 | [−16.681,31, +10.811,55] |
| `ema200_15m` | +0,04 | [−0,1819, +0,2604] | [−0,3025, +0,3873] | −692,99 | [−14.949,95, +13.839,28] |
| `vwap` | +0,37 | [+0,0747, +0,6747] | [−0,0787, +0,8237] | +4.370,06 | [−9.790,75, +18.268,06] |
| `ema50_1m_vwap` | +0,06 | [−0,3538, +0,4775] | [−0,5900, +0,6837] | −453,48 | [−12.965,99, +11.697,25] |
| `ema50_5m_vwap` | +0,33 | [−0,0441, +0,7035] | [−0,2347, +0,9106] | +1.466,39 | [−11.625,11, +14.053,20] |
| `ema50_15m_vwap` | +0,32 | [−0,0489, +0,6929] | [−0,2441, +0,9018] | +1.563,04 | [−11.360,01, +14.224,17] |

Solo `vwap` tiene el límite inferior del IC80 de la esperanza en R por encima de cero
(+0,0747). Su IC95 de R incluye cero (−0,0787) y su IC95 de Δnet incluye cero
(−9.790,75). Con 30 operaciones, el intervalo es muy ancho.

---

## 7. Las tres operaciones del Replay

| Trade Replay | Fecha | Señal en `bb8d` (data/bars.csv) | Operación base | Bloqueada por | Permitida por |
|---|---|---|---|---|---|
| `16 ca0df669782f` | 2025-03-17 | `2025-03-17-short-1742224500` (precio 19.900,50) | `b93a56ca586e`, −913,44, stop_loss | `ema200_5m`, `ema50_15m`, `ema50_15m_vwap` | las otras 10 variantes |
| `20 845397d293cf` | 2025-05-12 | **sin señal** en `bb8d` (raw ni adjusted) | no existe en el backtest | — | — |
| `21 b67c22c497ee` | 2025-05-16 | `2025-05-16-short-1747405800` (precio 21.421,50) | `096c15abed3f`, −589,92, stop_loss | **las 13 variantes** | ninguna |

**Lectura:**

- El corto del **2025-05-16** es el caso más claro: el precio (21.421,50) estaba por
  encima de todas las EMA y del VWAP (21.415,67), así que las 13 variantes lo bloquean.
  Era una operación perdedora (−589,92).
- El corto del **2025-03-17** (precio 19.900,50) solo lo bloquean `ema200_5m`
  (EMA 19.806,71), `ema50_15m` (EMA 19.830,08) y `ema50_15m_vwap`. Las EMA más rápidas
  (1m, 20/50/200 y 5m 20/50) y el VWAP estaban por encima del precio, así que no lo
  bloquean. Era una operación perdedora (−913,44).
- El corto del **2025-05-12** no se reproduce con la config viva `bb8d` sobre
  `data/bars.csv` (ni raw ni adjusted): la estrategia no emite señal ese día. La
  operación del Replay viene de la base paper del panel (otra config o otro dataset, por
  ejemplo el CSV 2023-2026 que no está en este equipo). No se puede evaluar el filtro
  sobre ella en este backtest; se reporta como "sin señal" y no se inventa.

---

## 8. Monte Carlo

`server/montecarlo.py` con `risk_per_trade = 500` USD (2 % de 25.000), `max_loss = 1.500`
USD (6 % diario), `profit_target = 3.000` USD, 2.000 simulaciones, horizonte 60 sesiones,
bloques de 20 sesiones, semilla `20261223`, `trailing = false`. La serie de R por sesión
sale de las operaciones cerradas de cada variante.

| Variante | Sesiones con ops | p_max_loss | p_target | DD esperado | DD P95 | P&L final esperado |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 83 | 0,619 | 0,378 | 2.155,82 | 4.100,00 | +90,72 |
| `ema20_1m` | 16 | 0,000 | 1,000 | 1.965,00 | 1.965,00 | +3.165,00 |
| `ema50_1m` | 11 | 1,000 | 0,000 | 1.965,00 | 1.965,00 | −1.520,00 |
| `ema200_1m` | 29 | 0,493 | 0,507 | 1.069,59 | 2.005,00 | +1.088,93 |
| `ema20_5m` | 14 | 0,000 | 1,000 | 1.000,00 | 1.000,00 | +3.455,00 |
| `ema50_5m` | 31 | 0,746 | 0,255 | 2.626,08 | 4.540,00 | −209,66 |
| `ema200_5m` | 46 | 0,983 | 0,017 | 2.192,91 | 3.000,00 | −1.560,30 |
| `ema20_15m` | 38 | 0,755 | 0,245 | 2.556,45 | 3.905,00 | −690,04 |
| `ema50_15m` | 46 | 0,996 | 0,000 | 2.194,80 | 2.905,00 | −1.624,60 |
| `ema200_15m` | 48 | 0,660 | 0,340 | 1.299,66 | 1.910,00 | +17,84 |
| `vwap` | 30 | 0,000 | 1,000 | 329,34 | 660,00 | +3.370,39 |
| `ema50_1m_vwap` | 8 | 0,000 | 0,000 | 1.000,00 | 1.000,00 | +1.600,00 |
| `ema50_5m_vwap` | 17 | 0,000 | 1,000 | 1.000,00 | 1.000,00 | +3.035,00 |
| `ema50_15m_vwap` | 17 | 0,000 | 1,000 | 970,00 | 970,00 | +3.665,00 |

**Cuidado con leer el Monte Carlo como confirmación:** con pocas operaciones (8–30), el
bootstrap por bloques de sesiones repite las mismas sesiones muchas veces y da
probabilidades extremas (0,000 o 1,000). Es un mapa de estrés, no una prueba. La base,
con 83 operaciones, tiene p_max_loss 0,619 y DD esperado 2.155,82; las variantes con
pocas operaciones tienen intervalos mucho más anchos y no son comparables.

---

## 9. Lectura honesta y límites

- **In-sample:** W1–W6 ya se usaron para investigar la config viva y otras palancas. Esta
  pasada no es confirmatoria. No se corrigió por comparaciones múltiples (13 variantes).
- **Muestra insuficiente:** el filtro de tendencia corta la muestra a 8–48 operaciones.
  Ninguna variante llega a G4 (60 ops) ni a Y1 (40 ops). El resultado es **FAIL** o
  **INCONCLUSO** por muestra, no PASS.
- **Dependencia de pocas operaciones:** las variantes con neto positivo (`vwap`,
  `ema20_5m`, `ema20_1m`, `ema50_5m_vwap`, `ema50_15m_vwap`) tienen el top-5 entre 42 % y
  80 % del bruto y pierden dinero al quitar las 5 mejores operaciones. No sobreviven a
  G9.
- **Cortos:** las variantes con mejor PF tienen muy pocos cortos (3–12), por debajo de
  los 15 que pide G12. El filtro no arregla el camino corto con muestra suficiente.
- **OOS:** `vwap` pierde −330,24 en W5+W6; `ema20_5m` gana +1.023,36 pero con 14 ops;
  `ema20_1m` gana +1.395,00 con 16 ops. El OOS de las combinaciones EMA50+VWAP es
  negativo (−147,52 / −263,76).
- **Coste 2×:** las variantes con PF alto aguantan el coste 2× (`vwap` 1,57, `ema20_5m`
  1,76, `ema20_1m` 1,44), pero con la muestra ya insuficiente. La base no aguanta
  (PF 0,95).
- **Tres operaciones del Replay:** el 2025-05-16 lo bloquean todas; el 2025-03-17 solo
  tres; el 2025-05-12 no existe como señal de `bb8d` en `data/bars.csv`. Bloquear dos
  cortos perdedores no basta para aprobar un filtro: hay que mirar la muestra completa,
  y la muestra completa no pasa.
- **Método:** el filtro se simula en el script, no en `server/strategy/strategy.py`. La
  caché de evaluación cruda es válida porque la estrategia congelada es determinista y
  no depende del filtro; el motor recalcula riesgo, sizing y ejecución con el estado real
  de cada variante.
- **Holdout H1:** `2026-07-01 → 2026-10-30` (85 sesiones) sigue sellado y no se abrió.
- **No se promete rentabilidad.** Si el filtro falla en desarrollo, la respuesta honesta
  es que la línea ORB en MNQ no tiene un edge demostrado con esta configuración.

---

## 10. Veredicto y decisión

| Pregunta | Respuesta |
|---|---|
| ¿Alguna variante pasa todas las puertas G y Y? | **No. Las 13 fallan.** |
| ¿Alguna variante pasa G4 (≥ 60 ops)? | **No.** Máximo 48 ops (`ema200_15m`), y pierde −361,76. |
| ¿Alguna variante pasa Y1 (≥ 40 ops)? | **No.** Máximo 48 ops (`ema200_15m`), y pierde −361,76. |
| ¿Alguna variante pasa G9 (sin top-5 > 0)? | **No.** Todas las variantes con neto positivo pierden al quitar el top-5. |
| ¿Alguna variante pasa G12 (≥ 15 cortos, PF ≥ 0,95, R ≥ −0,05)? | **No.** Las que tienen PF alto tienen 3–12 cortos. |
| ¿Se activa algo en la config viva? | **No.** `profiles/live_8765/config.json` y `data/config.json` quedan intactos. |
| ¿Se abre el holdout H1? | **No.** Sigue sellado. |
| ¿Se rescata con otra variante de W1–W6? | **No.** Si se quiere seguir, hace falta muestra externa nueva y pre-registro nuevo. |

**Decisión:** **FAIL.** Se mantiene la config viva `bb8d` (sin filtro de tendencia). No se
cambia `profiles/live_8765/config.json`, no se toca `data/config.json`, no se activa LIVE
y no se abre H1. El filtro de tendencia queda como línea cerrada en desarrollo hasta que
exista una muestra externa nueva con su propio pre-registro.

---

## 11. Reproducir

```bash
python scripts/research_tendencia_20261225.py
```

Salida: `reports/investigacion_tendencia_20261225/resultados.json`.

- `data/bars.csv` SHA-256: `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`
- `profiles/live_8765/config.json` SHA-256:
  `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`
- `docs/PRE_REGISTRO_H_TREND_2026-12-25.md` SHA-256:
  `80f691062ab9b35a3e206785e686ca71778079e6fb35e8f292836fc92b69097b`
- `docs/pre_registro_h_trend_20261225.lock.json` payload SHA-256:
  `ba1d64a1426e06f49e9ef1bd4cd7078d87014e57a0a1a37116de6dcca44b67c5`

El script corre la base y las 13 variantes en 1× y 2×, calcula las puertas, el bootstrap,
el Monte Carlo y la comprobación de las tres operaciones del Replay. No abre H1 y no
modifica el servidor, la config viva ni `data/config.json`.
