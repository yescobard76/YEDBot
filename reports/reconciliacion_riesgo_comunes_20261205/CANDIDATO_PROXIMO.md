# Configuración candidata próxima — hipótesis, no aplicar

**Fecha:** 2026-12-05  
**Estado:** **NO APLICADA**. El 8765 sigue con `profiles/live_8765/config.json` (`1b981d24…`), `paper`, `stopped`, `live_enabled=false`, PID 16016.  
**Naturaleza:** documento. No se escribió config, no se reinició el proceso, no se ejecutó ningún motor.  
**Base:** `RECONCILIACION_RIESGO_COMUNES.json` y `MEJORAS_PRIORIZADAS.md`.  
**Etiqueta:** **hipótesis in-sample**; brazo de **paper etiquetado** (objetivo de riesgo no cumplido), **no promocionable**. Ninguna cifra de este documento es una promesa fuera de muestra.

---

## 1. Qué cambia frente a la config viva

Solo tres claves. El resto conserva exactamente los valores del perfil vivo.

| Clave | Vivo | Candidato | Mejora | Por qué |
|---|---|---|---|---|
| `execution.fill_model` | `signal_price` | **`next_open`** | M5 | Elimina el P&L no cobrable de 3.069,04 y permite que M2 dimensione sobre el fill real. |
| `risk.max_contracts` | `8` | **`5`** | M4 | Alinea la pérdida teórica máxima (5 × 300 × 0,50 = 750) con el límite diario del 3 %. |
| `risk.min_stop_or_ratio` | `0.0` | **`0.25`** | M3 | Rechaza stops menores que el 25 % del OR; +257,72 de neto y −241,94 de DD in-sample. |

**No cambia:** `risk.max_sl_ticks=300`, `strategy.tp_rr=2.0`, `or_retracement_pct=0.382`, `entry_trigger=touch`, `risk_per_trade_pct=1.0`, `max_daily_loss_pct=3.0`, feed adjusted/`data/bars.csv`, replay 8×, `live_enabled=false`.

---

## 2. Configuración completa (mismo esquema que el config vivo)

```json
{
  "instrument": "MNQ",
  "reference_symbol": "NQ",
  "comparison_symbol": "ES",
  "mode": "paper",
  "orb": {
    "start": "09:00",
    "end": "10:00",
    "timezone": "America/New_York",
    "max_width_pct": 1.2
  },
  "smt": {
    "enabled": true,
    "pivot_depth": 5,
    "window_minutes": 60,
    "tolerance_ticks": 8,
    "min_break_ticks": 2,
    "validity_minutes": 120,
    "detect_tf": "1m",
    "require_recovery": true
  },
  "strategy": {
    "name": "YED ORB+SMT",
    "confirm_tf": "15m",
    "require_close_breakout": true,
    "breakout_buffer_ticks": 2,
    "min_range_ticks": 10,
    "setup_validity_minutes": 210,
    "use_smt": true,
    "allow_reentry_after_false_breakout": false,
    "entry_reference": "or_retracement",
    "or_retracement_pct": 0.382,
    "retest_depth": 1.0,
    "retest_tolerance_ticks": 24,
    "require_recovery_close": true,
    "entry_trigger": "touch",
    "sl_mode": "structural",
    "sl_buffer_ticks": 4,
    "atr_period": 14,
    "atr_sl_mult": 1.2,
    "tp_rr": 2.0,
    "structural_depth": 3
  },
  "risk": {
    "initial_capital": 25000.0,
    "risk_per_trade_pct": 1.0,
    "max_daily_loss_pct": 3.0,
    "max_daily_profit_pct": 0.0,
    "max_trades_per_day": 3,
    "max_concurrent_positions": 1,
    "max_contracts": 5,
    "max_sl_ticks": 300,
    "min_stop_or_ratio": 0.25,
    "trade_window_start": "09:00",
    "trade_window_end": "15:30",
    "entry_exclusion_start": "",
    "entry_exclusion_end": "",
    "close_at_session_end": true,
    "session_close_time": "15:55",
    "cooldown_minutes": 5,
    "no_trade_after_consecutive_losses": 0
  },
  "execution": {
    "tick_size": 0.25,
    "tick_value": 0.5,
    "point_value": 2.0,
    "slippage_ticks": 1,
    "commission_per_contract_side": 0.62,
    "fill_model": "next_open",
    "simulate_partial_fills": false,
    "partial_fill_ratio": 0.6,
    "max_slippage_ticks": 4
  },
  "feed": {
    "provider": "csv",
    "csv_path": "data/bars.csv",
    "series_mode": "adjusted",
    "exclude_roll_sessions": true,
    "replay_speed": 8.0,
    "loop_sessions": true,
    "start_date": "",
    "latency_ms": 0
  },
  "live": {
    "broker": "none",
    "environment": "demo",
    "account_ref": "",
    "data_feed": "",
    "live_enabled": false,
    "live_confirmation": ""
  }
}
```

---

## 3. Justificación valor por valor

| Clave | Valor candidato | Mejora | Evidencia y lectura |
|---|---|---|---|
| `execution.fill_model` | `next_open` | M5 | La brecha `signal_price`→`next_open` es **3.069,04** (precio 2.818,50 + sizing 250,54). No es alpha: es un fill que no existe. Reportado: 4.550,66 → 1.481,62. |
| `risk.max_contracts` | `5` | M4 | Pérdida teórica 300 t × 0,50 × 8 = **1.200** (4,8 %) > límite diario **750** (3 %). Con 5: **750 = 3,0 %**. Medido en solitario: +18,62 / DD −60,68. Con M3 no añade P&L (los qty>5 ya están filtrados): es cota, no palanca. |
| `risk.min_stop_or_ratio` | `0.25` | M3 | 43 trades (rechaza 29), neto **1.739,34** (+257,72), DD **1.812,52** (−241,94), OOS −681,66 (neutro), ex-W4 −564,56 (+555,80). |
| `risk.max_sl_ticks` | `300` | sin cambio | 200 deja **13,26** (−1.468,36) y DD 2.169,90. No tocar. |
| `strategy.tp_rr` | `2.0` | sin cambio | TP3 same-feed 3.518,16 pero **ejecutable 645,62**, OOS −1.130,34, DD 2.487,12. El bloque de salidas ya suma +111,50. |
| `strategy.entry_reference` | `or_retracement` | sin cambio | `or_mid`/`close` deja **118,06** (−1.363,56) y OOS −2.075,00. El coste de entrada se ataca con M1, no revirtiendo. |
| `strategy.entry_trigger` | `touch` | sin cambio | Igual que arriba: el bundle 50/close no mejora el agregado. |
| `strategy.or_retracement_pct` | `0.382` | sin cambio | 0,33 es la candidata previa (R33), pero no se deriva de esta reconciliación y exige forward; no entra aquí. |
| `risk.risk_per_trade_pct` | `1.0` | sin cambio | El 1 % se mantiene como objetivo; M2 (motor) lo hace real al fill. Sin M2, el máximo realizado es 2,625 %. |
| `risk.max_daily_loss_pct` | `3.0` | sin cambio | Con `max_contracts=5`, el máximo teórico por trade es exactamente 750 = 3 %. |
| `strategy.setup_validity_minutes` | `210` | sin cambio | 150 deja −1.033,74 (−2.515,36). |
| `strategy.retest_tolerance_ticks` | `24` | sin cambio | 12 deja 1.322,74 (−158,88). |
| `feed.series_mode` / `csv_path` | `adjusted` / `data/bars.csv` | sin cambio | Sin A/B nativo; el offset de roll es invariante en la muestra. |
| `feed.replay_speed` | `8.0` | sin cambio | Solo cambia tiempo de pared; 8× vs 1× dio delta 0,00. |
| `execution.max_slippage_ticks` | `4` | sin cambio | Acota el slippage simulado; **no** es un filtro de entrada. M1 requiere una regla nueva. |
| `live.live_enabled` | `false` | sin cambio | No hay forward; no se activa LIVE. |

---

## 4. Qué se espera ganar/perder (hipótesis in-sample)

Ledger `next_open`, 72 trades, 25.000 USD, 1×, W1–W6. La fila "contrafactual M3" es la recomposición aritmética; la fila "corrida real" es el motor sobre W1–W6 (`RUN_CANDIDATO_3CLAVES_20261205.md`). La fila "+ M2" sigue siendo aritmética: M2 no está implementado.

| Escenario | Neto | Δ neto | DD | Δ DD | OOS | Ex-W4 | Máx. riesgo/trade | Peor pérdida | Trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva (decisión, `next_open`) | 1.481,62 | — | 2.054,46 | — | −668,00 | −1.120,36 | **2,625 %** | −456,72 | 72 |
| Candidato (contrafactual M3) | 1.739,34 | +257,72 | 1.812,52 | −241,94 | −681,66 | −564,56 | 1,488 % | −371,20 | 43 |
| **Candidato (corrida real, 2026-12-05)** | **1.853,58** | **+371,96** | **1.698,28** | **−356,18** | −681,66 | −450,32 | 1,488 % | −371,20 | 43 |
| **Candidato + M2 (estimación, no ejecutada)** | **2.041,30** | **+559,68** | **1.689,02** | **−365,44** | −325,16 | −26,34 | **0,988 %** | **−243,48** | 43 |

La fila "+ M2" es **aritmética sobre los 43 trades**: no modela cancelaciones, slots ni compounding y **no se ha ejecutado**. Su separación frente a una corrida real es, precisamente, lo que debe medir la prueba de motor de §6.

**Lectura.**
- La corrida real recupera **+371,96 USD** y **−356,18 de DD** frente a la viva, más que los +257,72 del contrafactual: la diferencia (+114,24) está toda en W3, donde el motor libera un slot al rechazar una señal y toma otra entrada que la aritmética no podía ver. W1/W2/W4/W5/W6 coinciden al céntimo.
- Sigue **sin** bajar el riesgo máximo por debajo del 1 %: el trade de 1,488 % pasa el filtro. Para el 1 % real hace falta M2; su fila (+560 / 0,988 %) es una estimación aritmética, no una corrida.
- El OOS sigue **negativo** en todos los escenarios (−668 / −682 / −682 real). En la corrida real son solo **6 trades** (17 en la viva): el neto similar es más concentrado, no una mejora.
- `max_contracts=5` no añade P&L con M3 (los qty>5 ya están filtrados: 0 ops >5 en la corrida real). Se mantiene por la cota teórica, no por el neto.

**Rango observado:** neto **+371,96 USD** (corrida real config-only); DD **−356,18**; riesgo máximo **1,488 %**; peor pérdida **−371,20**. La estimación con M2 (+559,68 / 0,988 %) no está ejecutada. Fuera de muestra: **no cuantificable con la evidencia actual**.

---

## 5. Alcance: qué cumple y qué no (sin M2)

**Cumple.** En la corrida real supera a la viva en **neto** (1.853,58 vs 1.481,62), **DD** (1.698,28 vs 2.054,46), **PF** (1,42) y **peor trade** (−371,20 vs −456,72), con el control E0 reproducido. Es un brazo de paper válido y reproducible.

**No cumple su objetivo de riesgo del 1 %.**

| Métrica | Objetivo | Real (43 trades) |
|---|---:|---:|
| Riesgo máximo por trade | ≤ 1,00 % | **1,488 %** |
| Trades > 1 % | 0 | **9/43** |
| `realized_vs_planned` máximo | ≤ 1,0× | **1,583×** |
| Peor pérdida | — | −371,20 |

- **M4 no lo corrige:** el trade de 1,488 % ocurre con **qty 5**, exactamente el nuevo tope; `max_contracts` no re-dimensiona ese trade.
- La fila "+ M2 = 0,988 %" es **aritmética**, no una corrida en motor: no prueba que el motor mantenga el 1 %.

**Clasificación.** Brazo de **paper etiquetado** ("objetivo de riesgo no cumplido") o, si se prefiere una alternativa estrictamente config-only, **M5 + M4** (medición honesta + cota de cola) sin presentar M3 como mejora demostrada. **No se promueve a producción, no se aplica al 8765 y no sustituye al registro de no-cambio.**

---

## 6. Prueba de motor de M2 — especificación, no ejecutada

**Estado (actualizado 2026-12-05):** **implementado y corrido** bajo la autorización `M2-SIZING-20261205-01`, en W1–W4 y coste 1×/2×. Resultados en `RUN_M2_SIZING_20261205.md` y `RUN_M2_SIZING_20261205.json`. E0/E5/E6 **pasan**; **E4 falla** en la base pre-registrada (capital inicial: 1,038 % y 4 ops >1 %), aunque sobre la equity anterior al trade el máximo es 0,982 % con 0 ops >1 %. Por A4 no hay forward ni promoción. El 8765 sigue intacto. Cualquier corrida nueva requiere autorización explícita previa.

### 6.1 Qué se mide

Contraste primario: `next_open + size at fill` − `next_open + size at signal`, con la **misma selección de señales**, feed y coste. Factorial completo `{next_open, signal_price} × {size at signal, size at fill}` para separar medición (M5) de sizing (M2); `signal_price + size at fill` es diagnóstico, no primario.

### 6.2 Cálculo del tamaño al fill efectivo

1. Antes de la entrada y con la equity **anterior** al trade (sin look-ahead): `risk_budget = equity × risk_per_trade_pct / 100`.
2. Al conocer el fill: `stop_ticks_fill = |fill_eff − stop| / tick_size`, con `fill_eff` incluyendo el slippage adverso que ya modela el motor.
3. `qty = min(max_contracts, floor(risk_budget / (stop_ticks_fill × tick_value)))`.
4. `risk_amount = qty × stop_ticks_fill × tick_value`; se conservan `planned_qty` y `planned_risk_amount` para el ratio realizado/planificado.
5. Stop, target y comisión por contrato **no** cambian; solo cambia el tamaño. El target sigue anclado a la geometría de la señal, no se recalcula desde el fill.

### 6.3 Cancelaciones y omisiones (qty ≤ 0)

- Si `qty < 1` (stop demasiado ancho para el presupuesto): **se cancela la entrada** (`size_at_fill_zero`), no se abre con 1 contrato; se registra el P&L no tomado y la señal no se re-arma.
- Si el fill no existe (límite de M1, si se combina): `no_fill_limit`, sin consumo de slot.
- Toda cancelación libera el slot y puede habilitar una señal posterior del mismo día: es efecto a medir, no ruido.

### 6.4 Efecto de slots y re-simulación

- El motor debe re-simular **trayectoria, stops, targets, gaps, cierres de sesión y re-entradas** con el qty nuevo: la equity cambia, el presupuesto de las señales siguientes cambia y el compounding es real.
- Se registran **sustituciones de slot** (señal rechazada → trade posterior el mismo día), `day_slot_index` y el P&L perdido por no-fill.
- No se fija el conjunto de 72 trades: la selección puede cambiar por cancelaciones y por slot. La comparación con el candidato de 3 claves debe reportar trades, qty total y fees, no solo neto.

### 6.5 Comparación planificada

| Brazo | Papel |
|---|---|
| `C0` viva + `next_open` | Control; debe reproducir 72 / 1.481,62 / DD 2.054,46 / OOS −668,00 |
| `C3` candidato 3 claves (M5+M3+M4) | Base real ya corrida: 1.853,58 / DD 1.698,28 / OOS −681,66 / 43 trades |
| `C3+M2` | Contraste primario: ¿el 1,488 % baja a ≤1,00 % y a qué coste en neto, DD, OOS y W4? |
| `M2` sobre `C0` | Aísla sizing de selección |
| `+ M2` aritmético (0,988 % / 2.041,30) | **Solo referencia**, no corrida: mide la desviación del motor frente a la estimación |

Métricas por brazo: neto, DD, DD 2×, PF, peor pérdida, riesgo máximo, ops >1 % y >2 %, `realized_vs_planned` máximo, fees, trades, qty máxima, `size_at_fill_zero`, `no_fill_limit`, sustituciones de slot y W4 share.

### 6.6 Gates

E0 (control exacto), E4 (riesgo máximo ≤1,00 %, 0 ops >1 %, peor pérdida y DD mejores que C0), E5 (2×) y E6 (selección conservada salvo cancelaciones) del `PROTOCOLO_AISLAMIENTO_M1_M2.md`. Si E0 falla se aborta; si E4 falla, M2 no se adopta aunque el neto suba. La solicitud formal, con alcance, gates y reglas de aborto, está en `SOLICITUD_AUTORIZACION_M2_20261205.md`; sin registro de autorización no se ejecuta nada.

---

## 7. Condiciones para cambiar el veredicto

**M1** deja de ser "potencial no adoptable" solo si se cumplen **todas**:

1. corrida de **motor real** con la regla de límite implementada (no contrafactual);
2. **meseta 6–10 ticks**: delta a 6 y 10 dentro de ±20 % del de 8 (E3);
3. **W4 ≤ 70 %** del neto (G6) y max-window ≤70 % (G7);
4. **OOS > 0** en forward limpio (G2/G3), no W5+W6;
5. **forward ≥ 60 fills** (G10) con IC95 inferior > 0 (G12).

**Candidato** deja de ser "paper etiquetado" solo si se cumplen **todas**:

1. **M2 implementado y corrido en motor** (no la fila aritmética);
2. riesgo máximo **≤ 1,00 %** y 0 ops >1 % (E4);
3. **OOS > 0** en forward limpio;
4. **W4 ≤ 70 %**;
5. **DD 2× ≤ 2.000** (hoy 2.284,92 en la viva; el candidato no se ha estresado a 2×).

Este documento no concede esa autorización; solo fija las condiciones.

---

## 8. Qué NO incluye este candidato

- **M1 (limit de entrada a 8 ticks):** requiere motor y forward pre-registrado; su +1.036,90 es el mayor de la lista y el de mayor sobreajuste.
- **M2 (sizing al fill):** es motor; la fila "+ M2" solo estima su efecto, no está implementada.
- **R33 (0,33):** candidata previa, fuera de esta reconciliación; exigiría su propio pre-registro.
- **LIVE:** prohibido sin forward y sin autorización.

---

## 9. Cómo se validaría antes de aplicar

1. **Pre-registro** con esta config como brazo C y la viva como control, mismo feed/coste, `next_open`.
2. **Ablación de una clave** (`fill_model`, `max_contracts`, `min_stop_or_ratio`) y después la combinación; **piloto 742 / confirmatorio 5.002** con G0–G12 (G4/G5 DD ≤ 2.000, G12 IC95 inferior > 0).
3. **Coste 2× y TCA** (el DD 2× actual, 2.284,92, ya incumple 2.000); un solo cambio por corrida, y cualquier cambio de feed/coste tras la primera captura anula el forward.

**Estado:** hipótesis. No se aplica. El 8765 sigue en `1b981d…` y el registro de no-cambio sigue vigente.
