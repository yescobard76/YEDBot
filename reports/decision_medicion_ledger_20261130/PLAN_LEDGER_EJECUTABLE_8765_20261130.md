# Plan del ledger ejecutable por trade — config manual del 8765

**Run:** `PLAN-LEDGER-8765-20261130` · **Schema:** `plan-ledger-8765-20261130-v1`  
**Esquema machine-readable:** `ledger_schema_8765_20261130.json` · **Validación:** `jsonschema 4.26.0`, Draft 2020-12 (ver §6.2)  
**Fecha:** 2026-11-30 · **Estado:** `planned_not_executed` · **Can execute:** `false`  
**Depende de:** `reports/decision_medicion_ledger_20261130/DECISION_RECORD_MEDICION_20261130.md`  
**Naturaleza:** contrato de implementación. **No se ha creado ningún ledger, CSV, JSONL, DB, perfil ni snapshot.** No se consultó el 8765, no se abrió su SQLite, no se ejecutó forward/replay/backtest/paper y no hay commit.

---

## 0. Objetivo

Construir un ledger reproducible **por señal/trade** para la config manual del 8765 que permita auditar, de abajo arriba, por qué el resultado primario es **−806,24 USD** y no el headline **+4.883,88**.

El ledger debe:

1. Conservar las **72 señales** originales, incluidas las 9 que no son ejecutables.
2. Separar **63 fills ejecutables** de **9 no-fills**.
3. Producir **1× y 2×** con las mismas señales y qty.
4. Cuadrar al céntimo con las cifras ya auditadas.
5. Ser determinista: mismos inputs → mismos bytes.
6. No ser un forward, no ser una nueva simulación y no tocar el 8765.

---

## 1. Universo y fuentes

### 1.1 Universo

| Elemento | Valor |
|---|---:|
| Señales publicadas | **72** |
| Fills ejecutables | **63** |
| No-fills | **9** |
| Fill rate | **87,5 %** |
| No-fill rate | **12,5 %** |
| Grupos de fill | 49 `fillable_at_fill_bar`; 14 `fillable_later`; 9 `never_fillable_before_exit` |
| Periodo | `2025-01-15` → `2026-06-17` |
| Sesiones activas con señal | **72** (una señal por sesión en esta muestra) |
| Sesiones con fill | **63** |
| Sesiones no-trade | **9** (solo no-fill; neto 0, no se eliminan) |
| Sesiones W1–W6 | 362; 290 sin señal no se materializan en el P&L por sesión |
| Modo | paper/replay histórico; motor `stopped` |

### 1.2 Fuentes de solo lectura

| Fuente | Uso | SHA-256 |
|---|---|---|
| `reports/autoloop/fill_audit_8765_20261126.json` | 72 señales, grupos, `signal_price`, no-fills | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` | filas L 1×/2× `next_open`, precios de fill/salida, qty, fees, net | `624066755a85edcf7d45ebaac448bcefad8a2f31659b858ad4826ac762fb085a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | agregados 1×, harness signal y original | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | agregados 2× | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` |
| `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | modelo de coste, qty, MOC, fórmulas | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f` |
| `docs/protocolo_backtest.lock.json` | baseline original, ventanas, gates | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/cierre_nucleo_8765_20261130/CIERRE_NUCLEO_8765_20261130.md` | veredicto y cifras de control | `5341bcebbc1e14383acc8d2924a6c2ca9329c8dcf38bae7708616a3e1fa6445d` |
| `profiles/live_8765/config.json` | hash de la config auditada; **no se abre** | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |

**No se abre `profiles/live_8765/yedbot.db`.** El `fill_audit` ya contiene los 72 registros por trade y la DB hash está en sus inputs (`4b56cb4e…`). Si falta un campo, el builder **se detiene**; no consulta el 8765 ni regenera la DB.

---

## 2. Arquitectura: tres capas, no una

El error a evitar es mezclar el headline live, el contrafactual `next_open` y el ledger primario. El plan separa tres capas:

| Capa | Archivo | Filas | Base de PnL | Uso |
|---|---|---:|---|---|
| **Observada** | `ledger_live_observed_8765.csv` | 72 | `signal_price`, qty live | Reconciliación con +4.883,88; **no promoción** |
| **Primaria** | `ledger_primary_next_open_8765.csv` / `.jsonl` | 72 (63 activas) | `next_open`, 1×/2× | **Base de decisión**; −806,24 |
| **Control** | `ledger_control_original_8765.csv` | 38 (37 activas) | `next_open`, original | Comparación; +670,14 |

La capa primaria es la única que puede alimentar gates. La observada explica el headline; la control da el contraste.

### 2.1 Capa primaria

- Filtrar de `ledger_exec_v2_phase0.jsonl`:
  - `arm = "L"`
  - `model = "next_open"`
  - `cost_regime = "1x"` o `"2x"`
  - `cap_ticks = null`
- Deben salir **72 filas por régimen**, con 72 `signal_id` únicos.
- **No usar `is_fill` de fase 0 como estado final.** Fase 0 llena las 72 porque modela entrada a mercado; el estado ejecutable se deriva del `fill_audit`:
  - `never_fillable_before_exit` → `NO_FILL`;
  - el resto → `EXECUTABLE`.
- Para los 9 `NO_FILL`: `fill_price_1x/2x = null`, `exit_price_1x/2x = null`, `exit_reason = null`, `qty_primary = 0`, `fees_primary = 0`, `net_primary = 0`. Se conserva `pnl_next_open_counterfactual` como diagnóstico.
- Para los 63: usar `fill_price_1x/2x`, `exit_price_1x/2x`, `exit_reason`, `qty`, `fees`, `gross_pnl`, `net_pnl`, `r_multiple` de fase 0.

### 2.2 Capa observada

- 72 filas de `fill_audit.per_trade`.
- `pnl_live_signal` y `fees_live` suman **4.883,88** y **295,12**; `qty_live` suma **238**.
- `signal_price` se conserva, pero la columna `gate_eligible` es **false**.
- No se usa para calcular DD primario ni gates.

### 2.3 Capa control

- 38 filas C de fase 0, `model=next_open`.
- 37 ejecutables; el único no-fill de la original es una pérdida de −8,70 y queda fuera del control ejecutable.
- `pnl_primary` suma **670,14**; `pnl_publicado` **661,44**; DD **1.967,82**; qty 144.
- Solo se usa para comparar; no se re-ejecuta.

### 2.4 Capa de sesión (agregado derivado)

- Se deriva de la capa primaria; **no es una fuente de PnL independiente**.
- **72 sesiones activas**, una señal por sesión en esta muestra.
- **63 sesiones con fill** y **9 sesiones no-trade** (solo no-fill).
- `session_id` = fecha ET de `fill_ts`; para no-fill, fecha ET de `entry_ts`/señal. En las **63 filas ejecutables**, fill y exit caen el mismo día; las 9 no-fill usan la fecha de señal.
- Suma de `net_1x` = **−806,24**; `net_2x` = **−1.192,48**; fees 218,24/436,48.
- Las 9 sesiones no-trade conservan su fila, `signals=1`, `fills=0`, `no_fills=1`, `net=0`; **no se borran ni se imputan**.
- Las 290 sesiones de W1–W6 sin señal no se materializan; el ledger de sesión es de sesiones activas. Si se añadieran, serían ceros y no cambiarían el neto ni el DD realizado.

---

## 3. Esquema de la capa primaria

Un CSV UTF-8 y un JSONL canónico con las mismas filas. Los importes se guardan como decimal con 2 decimales; los precios con 4; los ticks con 4; los timestamps como epoch UTC y como ISO-8601 ET en columnas separadas.

### 3.1 IDs canónicos

| Objeto | Regla | Ejemplo |
|---|---|---|
| `signal_id` | Copiado de la fuente; inmutable; único | `2025-01-15-long-1736953200` |
| `trade_id` | `L-<signal_id>` | `L-2025-01-15-long-1736953200` |
| `fill_id` | `F-<signal_id>` si `EXECUTABLE`; null si `NO_FILL` | `F-2025-01-15-long-1736953200` |
| `no_fill_id` | `NF-<signal_id>` si `NO_FILL`; null si `EXECUTABLE` | `NF-2025-01-24-short-1737731700` |
| `session_id` | Fecha ET `YYYY-MM-DD` de `fill_ts`; para no-fill, de `entry_ts` | `2025-01-15` |

- `trade_id`, `fill_id`, `no_fill_id` y `session_id` son deterministas: no se derivan de un índice de fila ni del orden de lectura.
- `signal_id` es la clave de join entre `fill_audit` y fase 0. Si no hay match 1:1, el build falla.
- `session_id` debe ser único por sesión activa. En esta muestra: 72 sesiones, una señal por sesión; 63 con fill y 9 no-trade.

### 3.2 Campos del trade

| Campo | Tipo | Fuente | Regla |
|---|---|---|---|
| `trade_id` | string | derivado | `L-<signal_id>` |
| `signal_id` | string | ambas | clave única; 72 |
| `session_id` | date | fase 0 | `YYYY-MM-DD`; fecha ET |
| `fill_id` | string/null | derivado | `F-<signal_id>` o null |
| `no_fill_id` | string/null | derivado | `NF-<signal_id>` o null |
| `window` | string | fase 0 / audit | W1–W6 |
| `symbol` | string | config | `MNQ` |
| `direction` | enum | ambas | `long` / `short` |
| `trigger_ts` | int | audit | epoch UTC |
| `entry_ts` | int | ambas | epoch UTC |
| `exit_ts` | int/null | fase 0 | null si no-fill |
| `signal_price` | decimal(4) | audit | nivel de señal |
| `next_open_raw` | decimal(4) | audit | open de la vela de entrada, sin slip |
| `fill_ts` | int/null | fase 0 | null si no-fill |
| `fill_price_1x` | decimal(4)/null | fase 0 | `open + dir × 1 tick`; null si no-fill |
| `fill_price_2x` | decimal(4)/null | fase 0 | `open + dir × 2 ticks`; null si no-fill |
| `exit_price_1x` | decimal(4)/null | fase 0 | precio de salida 1×; null si no-fill |
| `exit_price_2x` | decimal(4)/null | fase 0 | precio de salida 2×; null si no-fill |
| `exit_reason` | enum/null | fase 0 | `stop_loss`, `take_profit`, `session_close`; null si no-fill |
| `fill_status` | enum | derivado | `EXECUTABLE` / `NO_FILL` |
| `fill_group` | enum | audit | 49/14/9 |
| `fillable_at_entry` | bool | audit | grupo 49 |
| `fillable_later_ts` | int/null | audit | grupo 14 |
| `never_fillable` | bool | audit | grupo 9 |
| `no_fill_reason` | string/null | derivado | `never_fillable_before_exit` |
| `qty_live` | int | audit | 238 total |
| `qty_next_open` | int | fase 0 | 212 total |
| `qty_primary` | int | derivado | qty de fase 0 si `EXECUTABLE`; 0 si `NO_FILL` |
| `fees_live` | decimal(2) | audit | 295,12 total |
| `fees_primary_1x` | decimal(2) | fase 0 | 218,24 total; 0 en no-fill |
| `fees_primary_2x` | decimal(2) | fase 0 | 436,48 total; 0 en no-fill |
| `gross_primary_1x` | decimal(2) | fase 0 | 0 en no-fill |
| `gross_primary_2x` | decimal(2) | fase 0 | 0 en no-fill |
| `net_primary_1x` | decimal(2) | fase 0 | **−806,24** total; 0 en no-fill |
| `net_primary_2x` | decimal(2) | fase 0 | **−1.192,48** total; 0 en no-fill |
| `pnl_live_signal` | decimal(2) | audit | **+4.883,88** total; solo capa observada |
| `pnl_next_open_counterfactual_1x` | decimal(2) | fase 0 | suma 2.287,86 en los 9 no-fill; diagnóstico |
| `pnl_next_open_counterfactual_2x` | decimal(2) | fase 0 | suma 2.207,22 en los 9 no-fill; diagnóstico |
| `r_multiple_1x` | decimal(4)/null | fase 0 | null en no-fill |
| `r_multiple_2x` | decimal(4)/null | fase 0 | null en no-fill |
| `dd_contribution_1x` | decimal(2) | derivado | contribución a la curva 1× ordenada por `exit_ts` |
| `dd_contribution_2x` | decimal(2) | derivado | contribución a la curva 2× ordenada por `exit_ts` |
| `entry_slip_ticks_1x` | int | coste | 1 |
| `entry_slip_ticks_2x` | int | coste | 2 |
| `exit_slip_ticks_1x` | int | coste | 1 |
| `exit_slip_ticks_2x` | int | coste | 2 |
| `moc_ticks_1x` | int | coste | 0 legacy; 1 en sensibilidad |
| `moc_ticks_2x` | int | coste | 0 legacy; 2 en sensibilidad |
| `fill_model` | enum | fase 0 | `next_open` |
| `gate_eligible` | bool | derivado | true solo si `EXECUTABLE`; el 1× es la base de decisión y el 2× el gate de robustez |
| `source_sha256` | string | manifiesto | hash del input correspondiente |
| `builder_version` | string | derivado | `ledger-8765-20261130-v1` |

### 3.3 Campos de sesión

Una fila por sesión activa; 72 filas. Es un agregado de la capa primaria, no un PnL nuevo.

| Campo | Tipo | Regla |
|---|---|---|
| `session_id` | date | `YYYY-MM-DD` ET; único; 72 |
| `window` | enum | W1–W6 |
| `signals` | int | 1 en esta muestra; `signals = fills + no_fills` |
| `fills` | int | 1 si hay fill; 0 si no-trade |
| `no_fills` | int | 1 si no-fill; 0 si fill |
| `fill_rate` | number | `fills / signals`; 1,0 o 0,0 en esta muestra |
| `gross_1x` | decimal(2) | suma de `gross_primary_1x` de la sesión |
| `fees_1x` | decimal(2) | suma de fees primarios 1× |
| `net_1x` | decimal(2) | suma de `net_primary_1x`; 0 en no-trade |
| `gross_2x` | decimal(2) | suma de `gross_primary_2x` |
| `fees_2x` | decimal(2) | suma de fees primarios 2× |
| `net_2x` | decimal(2) | suma de `net_primary_2x`; 0 en no-trade |
| `wins` | int | trades de la sesión con net 1× > 0 |
| `losses` | int | trades de la sesión con net 1× < 0 |
| `no_trade` | bool | true si `fills = 0` |
| `fill_ids` | array[string] | exactamente `fills` IDs |
| `no_fill_ids` | array[string] | exactamente `no_fills` IDs |
| `equity_after_1x` | decimal(2) | equity acumulada tras la sesión, ordenada por fecha |
| `peak_after_1x` | decimal(2) | máximo de equity hasta la sesión |
| `drawdown_after_1x` | decimal(2) | `peak_after_1x − equity_after_1x` |
| `equity_after_2x` | decimal(2) | ídem 2× |
| `peak_after_2x` | decimal(2) | ídem 2× |
| `drawdown_after_2x` | decimal(2) | ídem 2× |
| `source_sha256` | string | SHA-256 canónico de las filas de trade de la sesión |
| `reconciliation_status` | enum | `MATCH` / `MISMATCH` / `PENDING` |

**Columnas prohibidas en la capa primaria:** `pnl_live_signal` no puede sumarse al neto; `signal_price` no puede ser `fill_price_1x`/`fill_price_2x`; `is_fill` de fase 0 no puede ser el estado final; no se permite una fila por régimen (el trade es una fila con ambos PnL).

### 3.4 Modos del contrato

El schema tiene un discriminador explícito para que un fixture no pueda pasar por el ledger histórico:

| `mode` | `fixture` / `synthetic` | Trades / sesiones | Conteos | Totales | Uso |
|---|---|---|---|---|---|
| `HISTORICAL` | `false` / `false` | 72 / 72 | 63 fills, 9 no-fills; 63 sesiones fill, 9 no-trade | **const** −806,24 / −1.192,48; fees 218,24/436,48; DD 2.676,36/2.873,22 | Ledger real; único modo que puede alimentar promoción |
| `FIXTURE` | `true` / `true` | 2 / 2 | 1 fill, 1 no-fill; 1 sesión fill, 1 no-trade | sintéticos; **no** son los históricos | Prueba de contrato; **no es un ledger** |

- `HISTORICAL` exige 72 trades y 72 sesiones; rechaza un fixture de 2 filas.
- `FIXTURE` exige 2 trades y 2 sesiones; no puede llevar 72 filas ni sustituir al ledger.
- Los totales históricos están fijados como `const` solo en la rama `HISTORICAL`. El fixture usa totales sintéticos y se marca `fixture=true`, `synthetic=true`.

---

## 4. Reglas de derivación

### 4.1 Identidad y join

1. Cargar `fill_audit.per_trade`; construir `signal_id -> row`.
2. Cargar fase 0 y filtrar `L/next_open/1x` y `L/next_open/2x`.
3. Assert: 72 filas por régimen, 72 IDs únicos, y el conjunto de IDs es idéntico al del audit.
4. Assert: cada `signal_id` del audit aparece exactamente una vez en cada régimen.
5. Si falla cualquier assert: **parar**, no regenerar ni imputar.

### 4.2 Estado de fill

1. `no_fill_ids = {signal_id | audit.group == "never_fillable_before_exit"}`; assert 9.
2. `fill_status = NO_FILL` si `signal_id in no_fill_ids`; si no, `EXECUTABLE`.
3. `fill_group` y `never_fillable` se copian del audit.
4. Los 9 no-fill deben ser todos `exit_reason=take_profit` en el audit; si no, el builder falla y reporta.
5. Los 9 no-fill no tienen `fill_ts`, `fill_price_1x`, `fill_price_2x`, `exit_ts`, `exit_price_1x`, `exit_price_2x`, `exit_reason`, `qty_primary`, `fees_primary`, `net_primary`.

### 4.3 PnL y costes

Para cada fila ejecutable:

```text
gross_1x = (exit_price_1x - fill_price_1x) * sign * qty_primary * 2.00
fees_1x  = 0.62 * 2 * qty_primary = 1.24 * qty_primary
net_1x   = gross_1x - fees_1x

gross_2x = (exit_price_2x - fill_price_2x) * sign * qty_primary * 2.00
fees_2x  = 1.24 * 2 * qty_primary = 2.48 * qty_primary
net_2x   = gross_2x - fees_2x
```

- `fill_price_1x/2x` ya incluyen el slippage de entrada de fase 0; no se suma otra vez.
- `exit_price_1x/2x` ya incluyen el slippage de salida de fase 0; no se suma otra vez.
- `qty_2x = qty_1x = qty_primary` por señal; assert.
- Redondeo: `round_half_even` a 2 decimales; fixture obligatorio en `.125`.
- Los no-fill: `gross = fees = net_primary = 0`; `qty_primary = 0`.

### 4.4 Drawdown

```text
orden = sort(rows_executables, key=(exit_ts, signal_id))
equity = 0
peak = 0
mdd = 0
for row in orden:
    equity += row.net_primary_1x
    peak = max(peak, equity)
    mdd = max(mdd, peak - equity)
```

- Solo filas ejecutables; los no-fill no añaden 0 a la curva (no cambian nada, pero se excluyen para evitar ambigüedad).
- Mismo cálculo para 2×.
- No se usa MTM intratrade, no se anualiza.
- Debe dar **2.676,36** (1×) y **2.873,22** (2×).

### 4.5 Métricas

```text
PF = sum(net > 0) / abs(sum(net < 0))
win_rate = wins / n
expectancy = net / n
```

- 1×: n=63, wins=25, losses=38, PF=0,9080, win=39,68 %, expectancy=−12,80.
- 2×: n=63, wins=25, losses=38, PF=0,8677, win=39,68 %, expectancy=−18,93.
- No se excluyen outliers; el drop-top-k es un diagnóstico separado.

### 4.6 Capa observada

- `pnl_live_signal` y `fees_live` se copian del audit, sin recalcular.
- `qty_live` se copia del audit.
- `gate_eligible=false` en todas las filas.
- Suma: 4.883,88; 295,12; 238 contratos.
- El 63 restante a `signal_price` deja **+855,00**; se reporta como diagnóstico, no como primario.

### 4.7 Agregación de sesión

1. Agrupar las 72 filas primarias por `session_id`.
2. Assert: 72 sesiones, una fila por sesión, `signals=1` en cada una.
3. `signals = fills + no_fills`; `fill_rate = fills / signals`; `no_trade = (fills == 0)`.
4. `gross_*`, `fees_*`, `net_*` = suma de las filas de la sesión; en no-trade, 0.
5. `wins`/`losses` = conteo de `net_primary_1x > 0` / `< 0`; no-trade no cuenta como loss.
6. `fill_ids` = IDs `F-...` de los fills; `no_fill_ids` = IDs `NF-...` de los no-fills; longitudes exactas.
7. Ordenar por `session_id`; acumular `equity_after_1x/2x`, `peak_after`, `drawdown_after`.
8. Assert: suma de `net_1x` = **−806,24**; suma de `net_2x` = **−1.192,48**; fees 218,24/436,48; 63 sesiones con fill y 9 no-trade; DD 2.676,36/2.873,22.
9. Las 9 sesiones no-trade se conservan con `net=0`, `no_trade=true` y su `no_fill_id`; **no se eliminan**.
10. Las 290 sesiones W1–W6 sin señal no se materializan; si se añadieran, serían ceros y no cambiarían el neto ni el DD realizado.

---

## 5. Ladder de reconciliación

| Paso | Filas | Neto | Fees | Qty | Explicación |
|---|---:|---:|---:|---:|---|
| DB live `signal_price` | 72 | **+4.883,88** | 295,12 | 238 | Cuenta paper; no promoción |
| Harness `signal_price` | 72 | **+4.550,66** | 267,84 | 216 | Δ 333,22 = sizing/equity |
| `next_open` todos | 72 | **+1.481,62** | 262,88 | 212 | Δ 3.069,04 = fill |
| **Primario 1×** | **63** | **−806,24** | **218,24** | **176** | Δ 2.287,86 = 9 no-fills |
| **Primario 2×** | **63** | **−1.192,48** | **436,48** | **176** | coste 2× |
| Original ejecutable | 37 | **+670,14** | 172,36 | — | control |
| Original publicada | 38 | +661,44 | 178,56 | 144 | control |

**Identidad global:** `4.883,88 − (−806,24) = 5.690,12 = 333,22 + 3.069,04 + 2.287,86`.

**No-fills:** 9; 38 contratos live; +4.028,88 a `signal_price`; 9/9 TP; contrafactual `next_open` +2.287,86 (1×) / +2.207,22 (2×), 36 contratos. No entran en el primario.

**Nivel sesión:** 72 sesiones activas, una señal por sesión; **63 con fill** y **9 no-trade**; suma exacta del primario 1× **−806,24** y 2× **−1.192,48**; fees 218,24/436,48. Las 9 no-trade quedan con neto 0 y su `no_fill_id`; no se eliminan.

---

## 6. Tests de aceptación

El builder no se considera terminado hasta que **todos** pasan. Si uno falla, el ledger queda `INVALID` y no se usa.

| ID | Test | Esperado |
|---|---|---|
| **T1** | Filas primarias | 72 filas; 72 `signal_id` únicos |
| **T2** | Estado | 63 `EXECUTABLE` + 9 `NO_FILL`; fill rate 87,5 % |
| **T3** | Primario 1× | neto −806,24; fees 218,24; qty 176; DD 2.676,36 |
| **T4** | Primario 2× | neto −1.192,48; fees 436,48; qty 176; DD 2.873,22 |
| **T5** | `next_open` todos | 1× +1.481,62; 2× +1.014,74; fees 262,88/525,76; qty 212/212 |
| **T6** | No-fill | 9; primario 0; contrafactual 2.287,86 (1×) / 2.207,22 (2×); 0 fees primarios |
| **T7** | Live | +4.883,88; fees 295,12; qty 238; 72 filas |
| **T8** | Harness signal | +4.550,66; fees 267,84; qty 216 |
| **T9** | Original | 38/38 +661,44; 37/37 +670,14; DD 1.967,82 |
| **T10** | Identidad neto | `net = gross − fees` en todas las filas, tolerancia 0,01 |
| **T11** | Identidad fee | `fees_1x = 1,24 × qty`; `fees_2x = 2,48 × qty`; tolerancia 0,01 |
| **T12** | Qty 2× | `qty_2x == qty_1x` por señal; sin excepción en L |
| **T13** | Fill identity | Fase 0: `fill_price_1x = round(open + dir × 1 tick)`; `fill_price_2x = round(open + dir × 2 ticks)`; 72/72 cada uno. Primario: 63/63 ejecutables |
| **T14** | No-fill integrity | no-fill sin `fill_ts`, `fill_price_1x/2x`, `exit_ts`, `exit_price_1x/2x`, `fees`, `net`; 9/9 |
| **T15** | Orden y hash | orden determinista `(entry_ts, signal_id)`; dos builds → mismo SHA-256 |
| **T16** | Fixture de datos del builder | 3 filas sintéticas (TP, SL, no-fill) con `.125`; **no** es el fixture de contrato de 2 sesiones de §6.2 |
| **T17** | Prohibiciones | ninguna fila primaria con `signal_price` como fill; ninguna fila no-fill con PnL primario |
| **T18** | Fuentes | 0 llamadas a 8765; 0 DB 8765 abierta; 0 H1/742; 0 forward/replay/backtest/paper |
| **T19** | Sesiones | 72 sesiones; una señal por sesión; 72 `session_id` únicos |
| **T20** | Sesiones fill/no-trade | 63 con fill + 9 no-trade; no-trade con `net=0`, `no_trade=true` y un `no_fill_id` |
| **T21** | Suma por sesión | `net_1x` −806,24; `net_2x` −1.192,48; fees 218,24/436,48 |
| **T22** | Conteos de sesión | `signals=fills+no_fills`; `fill_rate=fills/signals`; `fill_ids`/`no_fill_ids` exactos |
| **T23** | DD por sesión | curvas por fecha: DD 2.676,36 (1×) y 2.873,22 (2×) |
| **T24** | Fecha de sesión | `session_id` = fecha ET de fill/exit; 63/63 ejecutables mismo día; 9 no-fill usan fecha de señal |

### 6.1 Tests negativos obligatorios

- Si un no-fill tiene `net_primary != 0` → **falla**.
- Si un no-fill tiene `fill_id` no nulo → **falla** (C3).
- Si una fila primaria usa `signal_price` como `fill_price_1x`/`fill_price_2x` → **falla**.
- Si `qty_2x != qty_1x` en L → **falla**.
- Si el join produce 71/73 IDs o duplicados → **falla**.
- Si el neto no cuadra al céntimo → **falla**; no se “redondea para que pase”.
- Si una sesión no-trade tiene `net != 0` o `no_trade=false` → **falla**.
- Si `session.signals != fills + no_fills` o los arrays de IDs no cuadran → **falla**.
- Si la suma de sesiones no es −806,24 / −1.192,48 → **falla**.
- Si hay dos filas con el mismo `session_id` → **falla**.
- Si el builder necesita consultar el 8765 o abrir la DB → **falla**; se detiene y reporta.

### 6.2 Validación del contrato (pre-ledger)

Estos cuatro checks validan el **contrato**, no datos históricos. **No se suman a `checks_total=24`:** T1–T24 son la aceptación del ledger; C1–C4 son la puerta previa del schema. El manifiesto del ledger conserva `checks_total=24`.

| ID | Check | Resultado |
|---|---|---|
| **C1** | Schema contra meta-schema Draft 2020-12 | **PASS** con `jsonschema 4.26.0`; `Draft202012Validator.check_schema` sin errores |
| **C2** | Fixture positivo: 2 sesiones (1 fill + 1 no-fill), ambos regímenes 1×/2×, IDs canónicos | **PASS**, 0 errores; suma de sesiones 10,00 / 8,00 (sintética) |
| **C3** | Fixture negativo: `NO_FILL` con `fill_id` no nulo | **REJECT**, 1 error: `/trades/1/fill_id`, `const`, esperado `null` |
| **C4** | Guard de modo: `HISTORICAL` con 2 sesiones | **REJECT**; el fixture no puede pasar por el ledger de 72 |

**Validador:** `jsonschema 4.26.0` sobre Python 3.12.10, Draft 2020-12. Se instaló en un venv temporal fuera del proyecto; no se añadió dependencia al proyecto. Comando reproducible:

```text
python reports/decision_medicion_ledger_20261130/validate_ledger_contract_8765.py
```

**Evidencia:** `reports/decision_medicion_ledger_20261130/contract_validation_8765_20261130.json`. El script no crea ni escribe filas del ledger.

**Camino histórico:** la rama `HISTORICAL` fija por `const` los conteos 72/63/9 y los totales −806,24 / −1.192,48, fees 218,24/436,48 y DD 2.676,36/2.873,22. JSON Schema no puede sumar arrays; la igualdad `suma de sesiones = total` se verifica en T21 y §4.7, y en el chequeo semántico del fixture. El schema no impone una suma contradictoria: solo fija el total esperado del modo histórico.

| Artefacto | SHA-256 |
|---|---|
| `ledger_schema_8765_20261130.json` | `67b57f02b6490a246e525dc43eab6f2d0fbb20d14317a495bf1da206f6731d6c` |
| `fixtures/ledger_fixture_positive_20261130.json` | `b4a066bc911f09e7f84ff7dbf71afdb3435dd036472eff8dd328d78693b01055` |
| `fixtures/ledger_fixture_negative_20261130.json` | `12cfee5f9c7de1c61121d854aae4ca0ac7fdbe8c244ada243b4b088a2a5e7a61` |
| `validate_ledger_contract_8765.py` | `cfca60356a873c11b78c6efbb133aaf3e9ffaa045530db7064f4417a9c58830a` |
| `contract_validation_8765_20261130.json` | `bcd0d6196dec738ba8dabd0da1e329f8faefe3e07fde1fec9eee32fc72137d1b` |

---

## 7. Entregables

El schema, los fixtures y el validador ya existen como contrato. Los outputs de datos se crearán solo cuando se autorice la implementación:

| Archivo | Contenido |
|---|---|
| `ledger_primary_next_open_8765.csv` | 72 filas; 63 activas; 1×/2×; columnas del §3 |
| `ledger_primary_next_open_8765.jsonl` | misma data canónica, una fila por línea |
| `ledger_sessions_primary_8765.csv` | 72 sesiones; 63 fill + 9 no-trade; P&L 1×/2× |
| `ledger_sessions_primary_8765.jsonl` | misma data de sesión, canónica |
| `ledger_live_observed_8765.csv` | 72 filas; `signal_price`; solo reconciliación |
| `ledger_control_original_8765.csv` | 38 filas; 37 activas; control |
| `ledger_schema_8765_20261130.json` | JSON Schema de trade, session y manifest; modos `HISTORICAL` / `FIXTURE` |
| `fixtures/ledger_fixture_positive_20261130.json` | Fixture sintético de contrato: 2 sesiones, 1 fill + 1 no-fill; **no es ledger** |
| `fixtures/ledger_fixture_negative_20261130.json` | Fixture negativo: `NO_FILL` con `fill_id`; **no es ledger** |
| `validate_ledger_contract_8765.py` | C1–C4; no construye ni escribe el ledger |
| `contract_validation_8765_20261130.json` | Evidencia de C1–C4; no contiene datos reales |
| `ledger_reconciliation_8765.json` | ladder §5, invariantes, conteos, hashes |
| `ledger_manifest_8765.json` | schema, versiones, inputs, outputs, hashes, `status` |
| `build_ledger_executable_8765.py` | builder determinista; sin estrategia; solo lee fuentes |
| `verify_ledger_executable_8765.py` | T1–T24 + sidecar |
| `LEDGER_EXECUTABLE_8765_20261130.md` | informe de ejecución y veredicto |
| `ledger_executable_8765.sha256` | hashes de outputs |

**No se crea ningún perfil, DB, CSV de barras, snapshot, forward ni lock de ejecución.**

---

## 8. Fases de implementación

| Fase | Trabajo | Gate |
|---|---|---|
| **L0** | Congelar inventario y hashes; confirmar fuentes; no tocar 8765 | 8 fuentes con hash; 0 HTTP/DB |
| **L1** | Extraer L 1×/2× de fase 0; join con audit; 72/72 IDs | T1, T2, T18 |
| **L2** | Aplicar no-fill overlay; columnas primarias y contrafactuales | T3, T6, T14, T17 |
| **L3** | Costes, qty, 2× overlay, fees, R | T4, T10–T13 |
| **L4** | DD, PF, win rate, expectancy, ladder y agregación de sesión | T5, T7–T9, T19–T23 |
| **L5** | Fixture, determinismo, sidecar, verificación | T15, T16, T24; C1–C4; 100 % |
| **L6** | Revisión humana y firma; **stop** | No forward; no 8765 |

**No se pasa a L1 sin L0; no se pasa a L6 si T1–T24 no están en verde.**

---

## 9. Fuera de alcance

- **No** consulta el 8765 por HTTP.
- **No** abre `profiles/live_8765/yedbot.db`.
- **No** reinicia, para ni reconfigura el 8765.
- **No** ejecuta forward, replay, backtest ni paper.
- **No** lee H1, 2024, 742 ni burn-in.
- **No** crea una muestra nueva.
- **No** promueve `retr30`, `p1_reset` ni `validity_240`.
- **No** decide fee all-in, MOC final ni slippage live.
- **No** hace commit ni push.

---

## 10. Dependencias y pendientes

El ledger se puede construir con los defaults del decision record, pero **no se puede usar para promover** hasta resolver:

- **P1 fee all-in:** 0,62/lado puede no incluir exchange/clearing/regulatoria.
- **P2 MOC:** histórico 0; sensibilidad 1/2; falta decidir si entra en el gate.
- **P3 slippage live:** no calibrado; el `62/72` es identidad de redondeo, no market impact.
- **P4 DD/PF:** ratificar DD < 2.000 y el rol de PF.
- **P5 N80/familia:** `retr30` nominal 1.287 vs corregido 2.629.
- **P6 muestra post-742:** un solo lock; `retr30` es prioridad, no asignación.
- **P7 reinicio/forward:** decisión separada; el motor está `stopped`.
- **P8 strict-touch:** si se quiere excluir los 14 `fillable_later`, es una sensibilidad nueva, no un cambio silencioso del 63.

**Estado final del plan:** `planned_not_executed`; no se ha creado el ledger. El contrato ya pasó C1–C4 con `jsonschema 4.26.0`; el fixture de 2 sesiones es sintético y no sustituye al ledger. Cualquier implementación debe empezar por L0 y detenerse en L6 sin ejecutar estrategia. El JSON Schema está en `ledger_schema_8765_20261130.json`; el plan, el esquema y los fixtures son solo especificación, no datos históricos.
