> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Reconciliación runtime 8765 vs control W1–W6 — +246,44 USD

## Veredicto

La diferencia queda cerrada **sin residuo**:

```text
Runtime paper 8765        +2.269,38
Control W1–W6             +2.022,94
Diferencia                 +246,44
```

Descomposición exacta:

```text
19 operaciones con +1 contrato:
  bruto                 +271,50
  fees                   +23,56
  neto                  +247,94

4 operaciones con diferencia de 1 tick:
  bruto                   −1,50
  fees                     0,00
  neto                    −1,50

Total:
  bruto                 +270,00
  fees                   +23,56
  neto                  +246,44
```

No hay operaciones perdidas, duplicadas ni PnL “fantasma”. Las **72 señales coinciden por `signal_id`**, las entradas son idénticas y el R total es el mismo (13,19). La diferencia es **sizing por capital compuesto en el runtime** más **cuatro fills de un tick**.

---

## 1. Universo y fuentes

| Pata | Fuente | Ops | Neto | Bruto | Fees | Equity final |
|---|---|---:|---:|---:|---:|---:|
| **Runtime 8765** | `profiles/live_8765/yedbot.db`, tabla `trades`, 72 filas, `mode=paper`; lectura `mode=ro` | 72 | **+2.269,38** | +2.626,50 | 357,12 | 27.269,38 |
| **Control W1–W6** | `reports/autoloop/progreso.json`, `manual_base.trades`; misma config `10/300/210/24` | 72 | **+2.022,94** | +2.356,50 | 333,56 | 25.000 + neto agregado |

Comprobaciones de identidad:

- **72/72** `signal_id` del control existen en el runtime; **0** solo-control y **0** solo-runtime.
- **72/72** entradas idénticas en precio.
- **72/72** misma dirección y mismo `exit_reason` (`stop_loss`, `take_profit` o `session_close`).
- **R total:** 13,19 en ambas patas; diferencias de R solo en 4 trades y suman 0,00.
- **Win rate:** 36,11 % en ambas.
- **Cantidad total:** control 269 contratos; runtime 288; delta **+19 contratos**, exactamente las 19 operaciones con `qty+1`.

El control no es M-SL200: es la **manual `10/300/210/24`** sin cambios. El runtime usa la misma configuración, pero su secuencia de equity es distinta.

---

## 2. Puente por concepto

| Concepto | Ops | Δ bruto | Δ fees | Δ neto |
|---|---:|---:|---:|---:|
| Operaciones con +1 contrato | 19 | **+271,50** | **+23,56** | **+247,94** |
| Operaciones con 1 tick de diferencia | 4 | **−1,50** | 0,00 | **−1,50** |
| Operaciones idénticas | 49 | 0,00 | 0,00 | 0,00 |
| **Total** | **72** | **+270,00** | **+23,56** | **+246,44** |

Las fees adicionales son exactamente **19 × 1,24 USD = 23,56 USD**: un contrato extra por operación, a 0,62 USD por lado. No hay cambio de tarifa.

---

## 3. Puente por ventana

| Ventana | Control | Runtime | Δ neto | Ops con qty+1 | Ops con tick |
|---|---:|---:|---:|---:|---:|
| W1 | +2.735,34 | +2.732,34 | **−3,00** | 0 | 3 |
| W2 | +418,30 | +333,32 | **−84,98** | 2 | 0 |
| W3 | −1.088,22 | −923,14 | **+165,08** | 8 | 0 |
| W4 | +2.461,48 | +2.840,26 | **+378,78** | 3 | 1 |
| W5 | −1.497,14 | −1.671,60 | **−174,46** | 4 | 0 |
| W6 | −1.006,82 | −1.041,80 | **−34,98** | 2 | 0 |
| **Total** | **+2.022,94** | **+2.269,38** | **+246,44** | **19** | **4** |

**W1 no tiene ninguna operación con +1 contrato**: solo las 3 diferencias de tick. El primer `qty+1` aparece en **W2**, después de que el runtime haya acumulado el resultado de W1. Eso es la firma del distinto tratamiento de capital.

---

## 4. Detalle trade a trade de las 23 diferencias

`Δ neto = runtime − control`. `Δ bruto` y `Δ fees` también son runtime − control. Las 49 operaciones restantes son idénticas.

| Fecha ET | Ventana | Señal | Qty control→runtime | PnL control | PnL runtime | Δ neto | Δ bruto | Δ fees | Causa |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 2025-01-15 | W1 | `2025-01-15-long-1736953200` | 7→7 | −236,18 | −239,68 | **−3,50** | −3,50 | 0,00 | tick 0,25 |
| 2025-01-31 | W1 | `2025-01-31-long-1738335600` | 4→4 | −252,96 | −250,96 | **+2,00** | +2,00 | 0,00 | tick 0,25 |
| 2025-02-13 | W1 | `2025-02-13-long-1739459700` | 3→3 | +593,28 | +591,78 | **−1,50** | −1,50 | 0,00 | tick 0,25 |
| 2025-05-12 | W2 | `2025-05-12-short-1747059300` | 7→8 | −232,68 | −265,92 | **−33,24** | −32,00 | +1,24 | +1 contrato |
| 2025-05-16 | W2 | `2025-05-16-short-1747405800` | 4→5 | −206,96 | −258,70 | **−51,74** | −50,50 | +1,24 | +1 contrato |
| 2025-07-07 | W3 | `2025-07-07-short-1751899500` | 2→3 | +523,52 | +785,28 | **+261,76** | +263,00 | +1,24 | +1 contrato |
| 2025-07-11 | W3 | `2025-07-11-long-1752242400` | 1→2 | +85,76 | +171,52 | **+85,76** | +87,00 | +1,24 | +1 contrato |
| 2025-08-11 | W3 | `2025-08-11-long-1754920800` | 2→3 | −232,48 | −348,72 | **−116,24** | −115,00 | +1,24 | +1 contrato |
| 2025-08-27 | W3 | `2025-08-27-long-1756304100` | 1→2 | +175,26 | +350,52 | **+175,26** | +176,50 | +1,24 | +1 contrato |
| 2025-09-03 | W3 | `2025-09-03-long-1756909800` | 2→3 | −188,48 | −282,72 | **−94,24** | −93,00 | +1,24 | +1 contrato |
| 2025-09-08 | W3 | `2025-09-08-long-1757341800` | 9→10 | −249,66 | −277,40 | **−27,74** | −26,50 | +1,24 | +1 contrato |
| 2025-09-09 | W3 | `2025-09-09-short-1757428200` | 9→10 | −249,66 | −277,40 | **−27,74** | −26,50 | +1,24 | +1 contrato |
| 2025-09-19 | W3 | `2025-09-19-short-1758294900` | 2→3 | −183,48 | −275,22 | **−91,74** | −90,50 | +1,24 | +1 contrato |
| 2025-10-15 | W4 | `2025-10-15-long-1760536800` | 1→2 | −134,24 | −268,48 | **−134,24** | −133,00 | +1,24 | +1 contrato |
| 2025-10-21 | W4 | `2025-10-21-long-1761061500` | 1→2 | +98,76 | +197,52 | **+98,76** | +100,00 | +1,24 | +1 contrato |
| 2025-10-29 | W4 | `2025-10-29-short-1761750900` | 1→2 | +412,76 | +825,52 | **+412,76** | +414,00 | +1,24 | +1 contrato |
| 2025-11-28 | W4 | `2025-11-28-long-1764345600` | 3→3 | +614,28 | +615,78 | **+1,50** | +1,50 | 0,00 | tick 0,25 |
| 2026-01-13 | W5 | `2026-01-13-short-1768316400` | 6→7 | −244,44 | −285,18 | **−40,74** | −39,50 | +1,24 | +1 contrato |
| 2026-01-21 | W5 | `2026-01-21-long-1769008500` | 6→7 | −280,44 | −327,18 | **−46,74** | −45,50 | +1,24 | +1 contrato |
| 2026-02-19 | W5 | `2026-02-19-long-1771515900` | 5→6 | −231,20 | −277,44 | **−46,24** | −45,00 | +1,24 | +1 contrato |
| 2026-03-23 | W5 | `2026-03-23-long-1774278000` | 6→7 | −244,44 | −285,18 | **−40,74** | −39,50 | +1,24 | +1 contrato |
| 2026-04-16 | W6 | `2026-04-16-long-1776351600` | 8→9 | −265,92 | −299,16 | **−33,24** | −32,00 | +1,24 | +1 contrato |
| 2026-05-26 | W6 | `2026-05-26-long-1779804000` | 7→8 | −12,18 | −13,92 | **−1,74** | −0,50 | +1,24 | +1 contrato |

CSV completo de las **72** operaciones: `reports/backtest/runtime_vs_control_trade_reconciliation.csv`.

---

## 5. Por qué aparece el +1 contrato

### 5.1 El control reinicia 25.000 USD en cada ventana

`research/auto_loop.py` ejecuta el control **ventana a ventana**:

```python
for key, start, end, days in WINDOWS:
    ...
    result = _simulate(cfg, sessions, source, f"{vid}-{key}", dataset)
    entry["trades"].extend(result["trades"])
```

Y `server/backtest.py::_simulate` inicializa:

```python
equity = settings.risk.initial_capital  # 25.000
```

Por tanto, W2, W3, W4, W5 y W6 **no heredan** el PnL de la ventana anterior. El control recalcula el tamaño con la equity reiniciada.

### 5.2 El runtime compone la equity

La DB del runtime tiene una sola secuencia de 72 trades, con equity final **27.269,38**. El `+1 contrato` empieza justo en W2, cuando el runtime ya lleva el resultado de W1. Primer cruce:

| Ventana | Primer `qty+1` | Equity control antes | Equity runtime antes | Gap | Qty |
|---|---|---|---:|---:|---:|---:|
| W2 | 2025-05-12 | 25.000,00 | 27.732,34 | **+2.732,34** | 7→8 |
| W3 | 2025-07-07 | 25.000,00 | 28.065,66 | **+3.065,66** | 2→3 |
| W4 | 2025-10-15 | 25.577,52 | 27.720,04 | **+2.142,52** | 1→2 |
| W5 | 2026-01-13 | 24.742,60 | 29.725,38 | **+4.982,78** | 6→7 |
| W6 | 2026-04-16 | 24.707,56 | 28.018,74 | **+3.311,18** | 8→9 |

### 5.3 La regla de tamaño

`server/risk.py::RiskManager.size` usa:

```python
risk_budget = max(equity, 0.0) * risk_per_trade_pct / 100
per_contract = max(stop_ticks, 1.0) * tick_value
qty = math.floor(risk_budget / per_contract)
qty = min(qty, max_contracts)
```

Con 1 % de riesgo y la equity más alta del runtime, el presupuesto cruza un múltiplo entero adicional de `per_contract` en 19 ocasiones. **15 de las 19** se reconstruyen exactamente con `floor(1 % equity / per_contract)` usando la equity previa; las otras 4 tienen una regla adicional de sizing/stop planificado (por ejemplo, gap stop), pero todas ocurren después del primer cruce y aportan su importe exacto al puente.

No es un cap de `max_contracts`: el máximo observado es 10 y ningún `qty+1` supera ese límite.

### 5.4 Las 4 diferencias de tick

Son operaciones con **misma qty** y mismo `exit_reason`, pero el precio de salida del runtime difiere en **0,25 puntos** (1 tick) del control:

- 2025-01-15: salida 22.990,00 vs 22.989,75 → **−3,50**.
- 2025-01-31: salida 23.535,00 vs 23.535,25 → **+2,00**.
- 2025-02-13: salida 23.750,50 vs 23.750,25 → **−1,50**.
- 2025-11-28: salida 26.556,00 vs 26.556,25 → **+1,50**.

Neto: **−1,50**. No cambian la tesis de sizing; son ruido de fill/redondeo de un tick.

---

## 6. Qué queda descartado

- **No faltan ni sobran trades:** 72/72 por `signal_id`.
- **No hay diferencias de entrada:** los 72 precios de entrada coinciden.
- **No hay diferencias de dirección ni de motivo de salida.**
- **No hay diferencias de R:** total 13,19 en ambas; solo 4 trades con 0,01 de redondeo.
- **No hay una comisión distinta:** 0,62/lado en ambas; las fees extra son exactamente las de los 19 contratos adicionales.
- **No es una comparación homogénea de equity:** el control es la suma de seis ejecuciones que reinician capital; el runtime es una ejecución continua. El delta de +246,44 es real en neto, pero **no debe interpretarse como una ventaja de estrategia**: es el efecto de componer sobre una base de capital mayor.

---

## 7. Límites

- Lectura **solo lectura** de `profiles/live_8765/yedbot.db`; no se escribió, reinició ni tocó el 8765.
- No se usó el holdout.
- No se modificó código, configuración, DB ni `queue.json`.
- Esta reconciliación explica el **neto**; no reconstruye el delta de DD (+207,70) ni el PF (1,23 vs 1,22), que también dependen de la secuencia de equity y del sizing.
- El runtime sigue siendo un replay paper histórico, no un forward.

---

## 8. Reproducción

```bash
# 1) CSV de las 72 operaciones emparejadas
#    (generado en solo lectura desde la DB y el artefacto de control)
ls -l reports/backtest/runtime_vs_control_trade_reconciliation.csv

# 2) Totales de la DB del runtime, sin escribir
python - <<'PY'
import sqlite3
con = sqlite3.connect('file:profiles/live_8765/yedbot.db?mode=ro', uri=True)
for row in con.execute('select count(*), round(sum(pnl),2), round(sum(gross_pnl),2), round(sum(fees),2) from trades'):
    print(row)
PY

# 3) Totales del control
python - <<'PY'
import json
from pathlib import Path
rows = json.loads(Path('reports/autoloop/progreso.json').read_text(encoding='utf-8'))['manual_base']['trades']
print(len(rows), round(sum(t['pnl'] for t in rows),2), round(sum(t['gross_pnl'] for t in rows),2), round(sum(t['fees'] for t in rows),2))
PY
```

**Fuentes:** `profiles/live_8765/yedbot.db` (read-only), `reports/autoloop/progreso.json` (`manual_base`), `reports/autoloop/resultados.jsonl` (`manual_base`), `server/risk.py`, `server/backtest.py`, `research/auto_loop.py`, `reports/backtest/_windows.py`.
