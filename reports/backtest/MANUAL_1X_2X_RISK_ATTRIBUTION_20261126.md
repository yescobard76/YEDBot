> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Atribución corregida 1x/2x — manual 10/300/210/24 (W1–W6)

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha:** 2026-11-26  
**Alcance:** 72 operaciones reales ya volcadas de la manual `10/300/210/24`, W1–W6.  
**Fuentes:** `reports/autoloop/_delta_dump_manual_base.json` (`52a70dbc1b83a94c29e52c805b6ff7260f649e838138f07b8bdb3dd97438ab63`), `reports/autoloop/_delta_x2_manual_base.json` (`aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171`).  
**Config:** `data/config.json` (`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`).  
**Restricciones:** solo recomputación sobre los dumps existentes; no se ejecutó backtest, paper, captura ni se tocó el 8765, su configuración o el holdout. Todo es **in-sample**.

---

## 1. Veredicto: el qty es consecuencia del riesgo fijo, no una palanca

### 1.1 Fórmula del motor

En `server/risk.py` (`RiskManager.size`):

```python
risk_budget = equity * risk_per_trade_pct / 100
per_contract = max(stop_ticks, 1.0) * tick_value
qty = floor(risk_budget / per_contract)
qty = min(qty, max_contracts)
risk_amount = qty * per_contract
```

El sizing usa los **ticks de stop de la señal**, no el P&L posterior. En los 72 dumps:

- `qty == meta.planned_qty` en **72/72** operaciones.
- `qty × stop_ticks_plan × 0.5` coincide con `planned_risk_amount` (diferencia máxima **$0.21**, solo redondeo; ninguna >$0.50).
- `qty × distancia_plan` para qty 2–9: mediana **112.5 puntos**, media **111.18**, CV **9.6 %** (n=55). Es aproximadamente constante, como exige el sizing por riesgo.
- No es constante en los extremos: qty 1 no puede fraccionarse (mediana 69.0 puntos) y qty 10 está limitado por `max_contracts` (mediana 110.0); el producto global tiene CV 17.5 %.
- El **riesgo efectivo** (`risk_amount` con el fill real) se desvía en 9 operaciones por diferencias entrada-stop; 4 al alza (>1.25×), incluida 2026-05-26 (qty 7, riesgo planificado $217.84, efectivo $1,229.34). Eso no cambia que el qty se decidiera por el stop planificado.

### 1.2 Pérdida del SL: no es constante en dólares, sí aproximadamente en R

- 43 SL: pérdida neta total **−$9.065,06** en 1x; media **−$210,82**, mediana **−$232,48**, rango **−$8,96 a −$285,18**.
- En 2x: **−$9.443,62**, media **−$219,62**.
- La mayoría de los SL quedan en **≈ −1 R** respecto al riesgo efectivo; las excepciones son stops muy ajustados o con desviación de fill (por ejemplo 2025-03-04: −$8,96).
- **La hipótesis “cada stop pierde los mismos dólares” es falsa en dólares**, pero es esencialmente correcta en riesgo normalizado; la dispersión viene del tamaño entero, el stop planificado y el fill, no de que qty 2 sea una palanca independiente.

### 1.3 Tabla por qty: producto riesgo y pérdida media del SL

| qty | n | mediana stop pts (plan) | mediana qty×stop pts | mediana riesgo plan $ | mediana riesgo efectivo $ | SL n | SL neto medio 1x $ |
|---|---|---|---|---|---|---|---|
| 1 | 12 | 69.00 | 69.00 | 138.00 | 136.25 | 4 | -142.49 |
| 2 | 23 | 53.25 | 106.50 | 213.00 | 207.00 | 14 | -206.41 |
| 3 | 10 | 37.75 | 113.25 | 226.50 | 224.25 | 7 | -195.08 |
| 4 | 6 | 29.26 | 117.05 | 234.12 | 243.12 | 4 | -179.46 |
| 5 | 4 | 24.23 | 121.12 | 242.20 | 244.70 | 3 | -249.53 |
| 6 | 3 | 19.00 | 114.00 | 228.12 | 234.36 | 3 | -256.44 |
| 7 | 5 | 17.05 | 119.35 | 238.70 | 242.20 | 3 | -251.35 |
| 8 | 2 | 15.30 | 122.40 | 244.72 | 256.72 | 1 | -265.92 |
| 9 | 2 | 13.12 | 118.12 | 236.34 | 231.84 | 2 | -249.66 |
| 10 | 5 | 11.00 | 110.00 | 220.20 | 225.20 | 2 | -242.40 |

**Veredicto explícito:** qty es **consecuencia** del presupuesto de riesgo y de la distancia al stop. **“qty 2 concentra la pérdida” era un artefacto de sizing/agrupación**: qty 2 tiene 14 SL porque hay 23 operaciones en ese tramo, no porque cada SL de qty 2 sea especialmente caro. El SL medio de qty 2 (−$206,41) es similar al de qty 3 (−$195,08) y qty 4–5 (−$209,49); solo qty 1 es más barato por el mínimo de 1 contrato y qty 6–10 algo más caro por el presupuesto/stop.

### 1.4 Tabla por operación: qty, distancia, riesgo y pérdida del SL

`stop_pts_plan = meta.stop_ticks × 0.25`; `stop_pts_real = |entry_price − stop|`; `qty×stop_plan` en puntos; `SL_loss` solo existe si la salida fue `stop_loss`. `R` es el `r_multiple` del dump 1x.

| # | fecha | W | dir | qty | stop pts plan | stop pts real | qty×stop plan | riesgo plan $ | riesgo efectivo $ | salida | SL loss $ | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2025-01-13 | W1 | long | 1 | 72.75 | 63.00 | 72.75 | 145.50 | 126.00 | Tiempo | — | 2.98 |
| 2 | 2025-01-15 | W1 | long | 7 | 17.12 | 16.12 | 119.88 | 239.68 | 225.68 | SL | -236.18 | -1.01 |
| 3 | 2025-01-16 | W1 | short | 1 | 66.75 | 67.25 | 66.75 | 133.50 | 134.50 | Tiempo | — | 2.37 |
| 4 | 2025-01-23 | W1 | long | 2 | 48.75 | 48.50 | 97.50 | 195.00 | 194.00 | Tiempo | — | 2.24 |
| 5 | 2025-01-24 | W1 | short | 2 | 44.25 | 93.00 | 88.50 | 177.00 | 372.00 | TP | — | 0.90 |
| 6 | 2025-01-27 | W1 | long | 5 | 22.45 | 22.69 | 112.25 | 224.40 | 226.90 | SL | -236.20 | -1.01 |
| 7 | 2025-01-31 | W1 | long | 4 | 30.38 | 30.63 | 121.50 | 243.04 | 245.04 | SL | -252.96 | -1.01 |
| 8 | 2025-02-06 | W1 | long | 2 | 54.00 | 45.25 | 108.00 | 216.00 | 181.00 | SL | -184.48 | -1.01 |
| 9 | 2025-02-11 | W1 | long | 10 | 9.95 | 10.44 | 99.50 | 198.80 | 208.80 | SL | -227.40 | -1.03 |
| 10 | 2025-02-13 | W1 | long | 3 | 33.38 | 33.87 | 100.12 | 200.22 | 203.22 | TP | — | 2.94 |
| 11 | 2025-02-14 | W1 | long | 2 | 49.75 | 50.00 | 99.50 | 199.00 | 200.00 | Tiempo | — | 1.33 |
| 12 | 2025-02-19 | W1 | short | 2 | 53.50 | 54.25 | 107.00 | 214.00 | 217.00 | SL | -220.48 | -1.00 |
| 13 | 2025-02-20 | W1 | short | 10 | 11.68 | 11.67 | 116.75 | 233.40 | 233.40 | TP | — | 2.98 |
| 14 | 2025-03-04 | W1 | short | 4 | 27.05 | 3.46 | 108.20 | 216.32 | 27.68 | SL | -8.96 | -0.14 |
| 15 | 2025-03-12 | W1 | short | 5 | 26.40 | 27.14 | 132.00 | 263.90 | 271.40 | SL | -281.20 | -1.01 |
| 16 | 2025-03-17 | W1 | short | 7 | 18.15 | 19.39 | 127.05 | 253.96 | 271.46 | SL | -285.18 | -1.02 |
| 17 | 2025-03-21 | W1 | long | 7 | 17.05 | 17.30 | 119.35 | 238.70 | 242.20 | TP | — | 2.93 |
| 18 | 2025-03-25 | W1 | long | 2 | 57.25 | 57.50 | 114.50 | 229.00 | 230.00 | Tiempo | — | 1.13 |
| 19 | 2025-03-27 | W1 | long | 8 | 15.40 | 16.40 | 123.20 | 246.40 | 262.40 | TP | — | 2.74 |
| 20 | 2025-05-12 | W2 | short | 7 | 15.97 | 15.74 | 111.83 | 223.86 | 220.36 | SL | -232.68 | -1.02 |
| 21 | 2025-05-16 | W2 | short | 4 | 25.25 | 25.00 | 101.00 | 202.00 | 200.00 | SL | -206.96 | -1.01 |
| 22 | 2025-05-20 | W2 | long | 1 | 69.25 | 69.75 | 69.25 | 138.50 | 139.50 | SL | -141.24 | -1.00 |
| 23 | 2025-05-22 | W2 | long | 2 | 49.00 | 48.75 | 98.00 | 196.00 | 195.00 | Tiempo | — | -0.46 |
| 24 | 2025-06-17 | W2 | long | 2 | 55.00 | 55.50 | 110.00 | 220.00 | 222.00 | SL | -225.48 | -1.00 |
| 25 | 2025-06-18 | W2 | long | 10 | 9.35 | 10.09 | 93.50 | 186.80 | 201.80 | TP | — | 2.68 |
| 26 | 2025-06-24 | W2 | long | 1 | 70.50 | 82.50 | 70.50 | 141.00 | 165.00 | Tiempo | — | 0.87 |
| 27 | 2025-06-25 | W2 | short | 3 | 36.50 | 37.25 | 109.50 | 219.00 | 223.50 | TP | — | 2.91 |
| 28 | 2025-07-07 | W3 | short | 2 | 44.00 | 44.25 | 88.00 | 176.00 | 177.00 | TP | — | 2.97 |
| 29 | 2025-07-08 | W3 | short | 3 | 41.25 | 41.50 | 123.75 | 247.50 | 249.00 | SL | -254.22 | -1.01 |
| 30 | 2025-07-11 | W3 | long | 1 | 67.75 | 68.50 | 67.75 | 135.50 | 137.00 | Tiempo | — | 0.64 |
| 31 | 2025-07-15 | W3 | short | 4 | 31.00 | 30.50 | 124.00 | 248.00 | 244.00 | TP | — | 3.06 |
| 32 | 2025-07-16 | W3 | short | 2 | 58.75 | 59.25 | 117.50 | 235.00 | 237.00 | SL | -240.48 | -1.00 |
| 33 | 2025-07-23 | W3 | short | 2 | 57.50 | 57.25 | 115.00 | 230.00 | 229.00 | SL | -232.48 | -1.00 |
| 34 | 2025-07-24 | W3 | short | 3 | 41.25 | 19.00 | 123.75 | 247.50 | 114.00 | SL | -119.22 | -1.01 |
| 35 | 2025-07-30 | W3 | long | 3 | 36.50 | 36.25 | 109.50 | 219.00 | 217.50 | SL | -222.72 | -1.01 |
| 36 | 2025-08-11 | W3 | long | 2 | 43.25 | 57.25 | 86.50 | 173.00 | 229.00 | SL | -232.48 | -1.00 |
| 37 | 2025-08-14 | W3 | long | 4 | 29.25 | 91.00 | 117.00 | 234.00 | 728.00 | Tiempo | — | -0.03 |
| 38 | 2025-08-27 | W3 | long | 1 | 67.00 | 67.25 | 67.00 | 134.00 | 134.50 | Tiempo | — | 1.31 |
| 39 | 2025-09-03 | W3 | long | 2 | 46.50 | 46.25 | 93.00 | 186.00 | 185.00 | SL | -188.48 | -1.01 |
| 40 | 2025-09-04 | W3 | short | 2 | 52.75 | 43.25 | 105.50 | 211.00 | 173.00 | SL | -176.48 | -1.01 |
| 41 | 2025-09-08 | W3 | long | 9 | 13.12 | 12.88 | 118.12 | 236.34 | 231.84 | SL | -249.66 | -1.03 |
| 42 | 2025-09-09 | W3 | short | 9 | 13.12 | 12.88 | 118.12 | 236.34 | 231.84 | SL | -249.66 | -1.03 |
| 43 | 2025-09-19 | W3 | short | 2 | 45.00 | 45.00 | 90.00 | 180.00 | 180.00 | SL | -183.48 | -1.01 |
| 44 | 2025-09-29 | W3 | long | 2 | 58.50 | 59.00 | 117.00 | 234.00 | 236.00 | SL | -239.48 | -1.00 |
| 45 | 2025-10-03 | W4 | short | 2 | 46.75 | 41.75 | 93.50 | 187.00 | 167.00 | TP | — | 3.47 |
| 46 | 2025-10-15 | W4 | long | 1 | 66.50 | 66.25 | 66.50 | 133.00 | 132.50 | SL | -134.24 | -1.00 |
| 47 | 2025-10-21 | W4 | long | 1 | 67.00 | 67.50 | 67.00 | 134.00 | 135.00 | Tiempo | — | 0.74 |
| 48 | 2025-10-24 | W4 | long | 2 | 55.50 | 56.00 | 111.00 | 222.00 | 224.00 | Tiempo | — | 0.75 |
| 49 | 2025-10-29 | W4 | short | 1 | 68.75 | 67.75 | 68.75 | 137.50 | 135.50 | TP | — | 3.06 |
| 50 | 2025-11-20 | W4 | long | 1 | 74.25 | 74.25 | 74.25 | 148.50 | 148.50 | SL | -150.24 | -1.00 |
| 51 | 2025-11-28 | W4 | long | 3 | 40.25 | 39.75 | 120.75 | 241.50 | 238.50 | Tiempo | — | 2.59 |
| 52 | 2025-12-05 | W4 | long | 2 | 53.25 | 22.50 | 106.50 | 213.00 | 90.00 | SL | -93.48 | -1.01 |
| 53 | 2025-12-10 | W4 | long | 1 | 74.00 | 74.25 | 74.00 | 148.00 | 148.50 | Tiempo | — | 2.12 |
| 54 | 2025-12-16 | W4 | short | 2 | 56.25 | 56.50 | 112.50 | 225.00 | 226.00 | SL | -229.48 | -1.00 |
| 55 | 2025-12-24 | W4 | long | 5 | 26.00 | 26.25 | 130.00 | 260.00 | 262.50 | TP | — | 2.95 |
| 56 | 2025-12-26 | W4 | short | 2 | 58.75 | 43.25 | 117.50 | 235.00 | 173.00 | Tiempo | — | 0.69 |
| 57 | 2026-01-05 | W5 | long | 10 | 11.78 | 12.03 | 117.75 | 235.60 | 240.60 | SL | -257.40 | -1.02 |
| 58 | 2026-01-13 | W5 | short | 6 | 19.00 | 19.51 | 114.00 | 228.12 | 234.12 | SL | -244.44 | -1.01 |
| 59 | 2026-01-21 | W5 | long | 6 | 18.93 | 22.43 | 113.55 | 227.16 | 269.16 | SL | -280.44 | -1.01 |
| 60 | 2026-02-19 | W5 | long | 5 | 21.38 | 22.13 | 106.88 | 213.80 | 221.30 | SL | -231.20 | -1.02 |
| 61 | 2026-03-19 | W5 | long | 3 | 39.00 | 39.00 | 117.00 | 234.00 | 234.00 | SL | -239.22 | -1.01 |
| 62 | 2026-03-23 | W5 | long | 6 | 19.52 | 19.53 | 117.15 | 234.36 | 234.36 | SL | -244.44 | -1.01 |
| 63 | 2026-04-06 | W6 | short | 3 | 36.50 | 9.50 | 109.50 | 219.00 | 57.00 | SL | -62.22 | -1.03 |
| 64 | 2026-04-07 | W6 | short | 3 | 37.25 | 37.50 | 111.75 | 223.50 | 225.00 | SL | -230.22 | -1.01 |
| 65 | 2026-04-16 | W6 | long | 8 | 15.20 | 15.69 | 121.60 | 243.04 | 251.04 | SL | -265.92 | -1.02 |
| 66 | 2026-04-21 | W6 | long | 1 | 70.75 | 71.25 | 70.75 | 141.50 | 142.50 | SL | -144.24 | -1.00 |
| 67 | 2026-04-23 | W6 | long | 2 | 56.75 | 57.25 | 113.50 | 227.00 | 229.00 | SL | -232.48 | -1.00 |
| 68 | 2026-05-07 | W6 | long | 2 | 51.00 | 51.75 | 102.00 | 204.00 | 207.00 | SL | -210.48 | -1.00 |
| 69 | 2026-05-19 | W6 | short | 4 | 29.27 | 30.28 | 117.10 | 234.24 | 242.24 | SL | -248.96 | -1.01 |
| 70 | 2026-05-22 | W6 | long | 10 | 11.00 | 11.26 | 110.00 | 220.20 | 225.20 | TP | — | 2.89 |
| 71 | 2026-05-26 | W6 | long | 7 | 15.55 | 87.81 | 108.85 | 217.84 | 1229.34 | TP | — | -0.00 |
| 72 | 2026-06-17 | W6 | short | 3 | 38.25 | 38.75 | 114.75 | 229.50 | 232.50 | SL | -237.72 | -1.01 |

### 1.5 Desviaciones de riesgo efectivo

| fecha | qty | riesgo plan $ | riesgo efectivo $ | ratio | stop pts plan | stop pts real | salida |
|---|---|---|---|---|---|---|---|
| 2025-01-24 | 2 | 177.00 | 372.00 | 2.102 | 44.25 | 93.00 | TP |
| 2025-03-04 | 4 | 216.32 | 27.68 | 0.128 | 27.05 | 3.46 | SL |
| 2025-07-24 | 3 | 247.50 | 114.00 | 0.461 | 41.25 | 19.00 | SL |
| 2025-08-11 | 2 | 173.00 | 229.00 | 1.324 | 43.25 | 57.25 | SL |
| 2025-08-14 | 4 | 234.00 | 728.00 | 3.111 | 29.25 | 91.00 | Tiempo |
| 2025-12-05 | 2 | 213.00 | 90.00 | 0.423 | 53.25 | 22.50 | SL |
| 2025-12-26 | 2 | 235.00 | 173.00 | 0.736 | 58.75 | 43.25 | Tiempo |
| 2026-04-06 | 3 | 219.00 | 57.00 | 0.260 | 36.50 | 9.50 | SL |
| 2026-05-26 | 7 | 217.84 | 1229.34 | 5.643 | 15.55 | 87.81 | TP |

---

## 2. Atribución corregida de pérdida y ganancia

### 2.1 Totales y coste

| Concepto | 1x | 2x |
|---|---:|---:|
| Bruto antes de coste | 2.609,00 | 2.609,00 |
| Slippage efectivo | 252,50 | 505,00 |
| Comisión | 333,56 | 667,12 |
| **Coste total** | **586,06** | **1.172,12** |
| **Neto** | **2.022,94** | **1.436,88** |
| PF | 1,22 | 1,15 |
| Max DD | 2.891,66 | 3.023,82 |
| Coste / bruto | 22,46 % | 44,93 % |

El 2x no cambia el bruto: **todo el −$586,06** es aumento de coste; el neto cae 28,97 %.

### 2.2 Por tipo de salida

| salida | n | WR % | bruto0 $ | coste 1x | neto 1x | PF 1x | coste 2x | neto 2x | PF 2x |
|---|---|---|---|---|---|---|---|---|---|
| SL | 43 | 0.0 | -8686.50 | 378.56 | -9065.06 | 0.00 | 757.12 | -9443.62 | 0.00 |
| TP | 14 | 92.86 | 8006.50 | 162.26 | 7844.24 | 645.03 | 324.52 | 7681.98 | 316.35 |
| Tiempo | 15 | 86.67 | 3289.00 | 45.24 | 3243.76 | 28.62 | 90.48 | 3198.52 | 26.01 |

- **SL:** 43 ops, **−$9.065,06** en 1x; **98,6 % de todas las pérdidas**. Es la pérdida.
- **TP:** 14 ops, **+$7.844,24**; **70,7 % del beneficio positivo**. Es la ganancia.
- **Tiempo (`session_close`):** 15 ops, **+$3.243,76**, 13/15 ganadoras; **29,3 %** del beneficio positivo. No es una fuga; no apoya una exclusión horaria.

### 2.3 Stops por ventana W1–W6

| ventana | n | SL n | SL neto 1x $ | neto 1x $ | neto 2x $ |
|---|---|---|---|---|---|
| W1 | 19 | 9 | -1933.04 | 2735.34 | 2551.18 |
| W2 | 8 | 4 | -806.36 | 418.30 | 352.60 |
| W3 | 17 | 12 | -2588.84 | -1088.22 | -1203.94 |
| W4 | 12 | 4 | -607.44 | 2461.48 | 2414.46 |
| W5 | 6 | 6 | -1497.14 | -1497.14 | -1577.78 |
| W6 | 10 | 8 | -1632.24 | -1006.82 | -1099.64 |

La pérdida por stops no está en una sola ventana: W3 (12 SL, −$2.588,84), W1 (9, −$1.933,04), W6 (8, −$1.632,24) y W5 (6, −$1.497,14) concentran lo negativo; W4 y W2 son positivas pese a tener stops.

### 2.4 Stops por dirección

| dirección | n | SL n | SL neto 1x $ | neto 1x $ | neto 2x $ | SL medio 1x $ |
|---|---|---|---|---|---|---|
| Larga | 44 | 24 | -5120.54 | 1614.94 | 1251.38 | -213.36 |
| Corta | 28 | 19 | -3944.52 | 408.00 | 185.50 | -207.61 |

No hay una asimetría direccional relevante: SL medio **−$213,36** en largos y **−$207,61** en cortos. La diferencia de neto viene del número de stops y de la distribución de TP, no de un sesgo de qty.

### 2.5 Stops por zona de entrada (hora ET del `entry_ts`)

| hora ET | n | SL n | SL neto 1x $ | neto 1x $ | neto 2x $ |
|---|---|---|---|---|---|
| 10:00 | 9 | 5 | -994.66 | 851.46 | 806.42 |
| 11:00 | 29 | 17 | -3569.94 | 1391.34 | 1208.68 |
| 12:00 | 17 | 13 | -2803.02 | -2022.34 | -2221.18 |
| 13:00 | 9 | 4 | -908.86 | 544.34 | 471.68 |
| 14:00 | 7 | 3 | -726.36 | 1320.36 | 1240.22 |
| 15:00 | 1 | 1 | -62.22 | -62.22 | -68.94 |

La zona 11:00–12:00 es la más castigada (30 stops, −$6.372,96 combinados), pero también hay stops en 10:00, 13:00 y 14:00. Es una **zona descriptiva**, no una regla causal: no se propone recortar horas con estos datos.

### 2.6 Payoff de TP frente a coste de SL y win rate de equilibrio

| Métrica | 1x | 2x |
|---|---:|---:|
| TP neto medio | **+560,30** | **+548,71** |
| SL neto medio | **−210,82** | **−219,62** |
| Payoff TP/SL | **2,66×** | **2,50×** |
| Coste medio TP | 11,59 | 23,18 |
| Coste medio SL | 8,80 | 17,61 |
| Ganancia media global (26) | **+431,45** | **+424,34** |
| Pérdida media global (46) | **−199,88** | **−208,61** |
| **Break-even global** | **31,66 %** | **32,96 %** |
| Break-even solo TP/SL | 27,34 % | 28,59 % |
| Win rate real | **36,11 %** (26/72) | **36,11 %** |
| Margen sobre break-even global | **+4,45 pp** | **+3,15 pp** |

La estrategia es rentable porque el TP medio cubre **2,66×** la pérdida media del SL y el win rate real supera el break-even global (31,66 %/32,96 %). Si se mirase solo TP/SL, el break-even condicionado sería 27,34 %/28,59 %; el win rate real también lo supera. El 2x reduce el payoff a 2,50× y el margen global a 3,15 pp; no lo elimina. El problema no es el coste del SL medio (solo $8,80), sino **la frecuencia y geometría de los 43 SL**.

### 2.7 Palancas reales (resumen)

1. **Frecuencia de stops:** 43 SL, −$9.065,06, el 98,6 % de las pérdidas. La palanca es **evitar stops**, no reducir qty.
2. **Geometría/distancia del stop:** los stops >200 ticks se asocian a peor P&L; el cap `max_sl_ticks=200` es la primera prueba (P1).
3. **Relación payoff TP/SL:** 2,66× en 1x y 2,50× en 2x; el win rate real (36,11 %) supera el break-even global (31,66 %/32,96 %) por 4,45/3,15 pp. El margen es real pero estrecho en 2x.
4. **Calidad/timing de entrada:** las entradas tardías (>90 min) empeoran PF/DD, aunque el filtro P2 no sube el P&L 1x. Es una palanca de calidad, no de rentabilidad absoluta en esta muestra.

**El qty no es una palanca independiente:** es la consecuencia aritmética de `riesgo / distancia al stop`. Cambiarlo solo escala el riesgo; no cambia la frecuencia ni la geometría de los stops.

---

## 3. What-if sobre las mismas 72 operaciones

**Método:** filtros deterministas aplicados a los trades ya realizados, usando solo features conocidas al entrar (`meta.stop_ticks`, `meta.entry_delay_min`). Un trade filtrado no genera P&L ni coste. PF y max DD se recalculan sobre la secuencia filtrada con capital inicial 25.000; no se re-simulan barras ni se cambia el stop/TP de los trades conservados. **In-sample, no validación.**

| escenario | n | SL | TP | Tiempo | neto 1x | PF 1x | DD 1x | coste 1x | neto 2x | PF 2x | DD 2x | coste 2x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 72 | 43 | 14 | 15 | 2022.94 | 1.220 | 2891.66 | 586.06 | 1436.88 | 1.150 | 3023.82 | 1172.12 |
| SL200 (max_sl_ticks=200) | 46 | 28 | 13 | 5 | 2415.54 | 1.381 | 2304.46 | 502.96 | 1912.58 | 1.286 | 2425.42 | 1005.92 |
| DELAY90 (entry_delay_min<=90) | 50 | 29 | 8 | 13 | 1876.44 | 1.314 | 1655.64 | 311.06 | 1565.38 | 1.253 | 1736.28 | 622.12 |
| SL200 + DELAY90 | 28 | 15 | 8 | 5 | 2905.10 | 1.871 | 1278.92 | 239.90 | 2665.20 | 1.765 | 1352.84 | 479.80 |

### Propuestas priorizadas

#### P1 — Cap de geometría de stop: `risk.max_sl_ticks: 300 → 200`

**Regla exacta:** rechazar toda señal cuyo `stop_ticks` planificado sea **>200 ticks** (50 puntos). No se reajusta el stop de los trades aceptados; se elimina la entrada.

- Conserva 46/72 operaciones; elimina 26.
- 1x: **+$2.415,54**, PF **1,381**, DD **$2.304,46**, coste **$502,96**.
- 2x: **+$1.912,58**, PF **1,286**, DD **$2.425,42**, coste **$1.005,92**.
- Frente a base: **+$392,60** en 1x y **+$475,70** en 2x; PF +0,16/+0,14; DD −$587,20/−$598,40.
- **Riesgo de sobreajuste: moderado.** Es un único parámetro, ya existente en la configuración original/P2; pero el corte 200 se elige después de ver estos 72 trades y elimina 26. No es una validación.

#### P2 — Calidad de entrada: `entry_delay_min ≤ 90`

**Regla exacta:** no aceptar una entrada si han transcurrido **más de 90 minutos** desde el breakout hasta el trigger. Es un filtro nuevo, no un parámetro actual de `config`; requeriría implementación explícita.

- Conserva 50/72; elimina 22.
- 1x: **+$1.876,44**, PF **1,314**, DD **$1.655,64**, coste **$311,06**.
- 2x: **+$1.565,38**, PF **1,253**, DD **$1.736,28**, coste **$622,12**.
- Frente a base: **−$146,50** en 1x, **+$128,50** en 2x; mejora PF y DD, pero **no mejora el P&L 1x**. Por eso no es la primera palanca si el objetivo es rentabilidad absoluta.
- **Riesgo de sobreajuste: alto.** El umbral 90 salió de escanear los mismos datos; 22 trades eliminados; es una regla plausible de “no entrar tarde”, pero está seleccionada ex post.

#### P3 — Combinación `SL200 + DELAY90`

**Regla exacta:** `stop_ticks ≤ 200` **y** `entry_delay_min ≤ 90`.

- Conserva 28/72.
- 1x: **+$2.905,10**, PF **1,871**, DD **$1.278,92**, coste **$239,90**.
- 2x: **+$2.665,20**, PF **1,765**, DD **$1.352,84**, coste **$479,80**.
- **Riesgo de sobreajuste: muy alto.** Dos filtros, 28 trades y umbrales elegidos mirando el resultado. Es una hipótesis para una muestra nueva, no una conclusión.

### Lo que NO priorizaría

- **No cambiar qty por “qty 2”: no es una palanca causal.** Reducir qty solo reduce el tamaño de un riesgo que ya está determinado por el stop; no mejora la calidad del stop.
- **No añadir otra exclusión horaria.** Las salidas por tiempo son +$3.243,76 y el patrón de stops por hora no separa una regla robusta.
- **No tocar el 8765 ni el holdout** con estos resultados in-sample.

---

## 4. Único cambio a probar primero y validación fuera de W1–W6

**Primero: `risk.max_sl_ticks: 300 → 200`.** Frente a la base, es el cambio más simple: mejor P&L y PF en 1x y 2x, menor DD y menos coste, y no requiere inventar un umbral de entrada nuevo. Aun así, es in-sample.

**Métrica de validación fuera de W1–W6 (no ejecutada aquí):**

- Muestra forward nueva, pre-registrada e independiente de W1–W6 y del holdout H1; mínimo **55 operaciones**.
- Criterio principal: **PF neto a coste 2x** debe superar el PF del control 2x por **≥0,10** en la misma muestra (base 2x: 1,15; propuesta in-sample: 1,286).
- Guardarraíl: **max DD 2x ≤ max DD del control 2x** y **PF 1x ≥ PF 1x del control**.
- Si no se cumple, no se adopta. No se usa el holdout ni se reutiliza esta muestra.

---

## 5. Reproducibilidad

```python
import json
from pathlib import Path

d1 = json.loads(Path("reports/autoloop/_delta_dump_manual_base.json").read_text())
d2 = json.loads(Path("reports/autoloop/_delta_x2_manual_base.json").read_text())

def key(t):
    return (t["window"], t["session"], t["entry_ts"], t["exit_ts"],
            t["direction"], int(t["qty"]))

a = dict()
for t in d1["trades"]:
    a[key(t)] = t
b = dict()
for t in d2["trades"]:
    b[key(t)] = t
assert set(a) == set(b) and len(a) == len(b) == 72

# El slippage 1x se obtiene del diferencial de bruto 1x-2x.
# coste = comisión + slippage; neto = bruto0 - coste.
```

- Mismas 72 operaciones, mismas salidas y mismo qty en 1x/2x.
- `gross0 = gross_pnl_1x + (gross_pnl_1x - gross_pnl_2x)`.
- `coste_1x = fees_1x + slip_1x`; `coste_2x = fees_2x + 2*slip_1x`.
- Los filtros usan `meta.stop_ticks` y `meta.entry_delay_min`, disponibles en el dump.

---

## 6. Límites

- Todo el análisis es **in-sample W1–W6 (72 operaciones)**; no hay forward ni holdout.
- Los what-if son filtros sobre trades ya realizados; no re-simulan barras ni cambios de stop/TP en los trades conservados.
- El cap `max_sl_ticks=200` es una regla implementable, pero su umbral se evalúa aquí después de observar los datos.
- El filtro `entry_delay_min<=90` requeriría código nuevo y no está implementado.
- No se ha modificado el 8765, su configuración, la DB, el holdout ni ningún artefacto de ejecución.
