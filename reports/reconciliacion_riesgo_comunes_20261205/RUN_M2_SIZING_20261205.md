# Corrida M2 — sizing al fill (W1–W4, 1× y 2×)

**Fecha:** 2026-12-05  
**Autorización:** `M2-SIZING-20261205-01`  
**Estado:** corrida aislada; **sin promoción**, sin forward y sin tocar el 8765.  
**Alcance:** brazos C0, M2, C3 y C3+M2 en W1–W4. W5–W6 en cuarentena, no ejecutados.

---

## 1. Verificación E0 (control)

- W1–W4: **55 trades**, neto **2.149,62**, 241 sesiones; trade a trade contra el ledger: **OK**.
- Ledger completo heredado (W1–W6): 72 trades, 1.481,62, DD 2.054,46, OOS −668,00, 362 sesiones: **OK** (run sellado; W5–W6 no se re-ejecutan).
- **E0: PASA**.

## 2. Resultados por brazo

| Brazo | Trades | Neto | Δ vs C0 | DD | PF | Peor | Riesgo máx. | Ops >1 % | Qty máx. | Fees | Qty0 al fill |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `C0_1x` | 55 | 2.149,62 | +0,00 | 2.054,46 | 1,33 | -456,72 | 2,625 % | 19 | 8 | 200,88 | 0 |
| `M2_1x` | 55 | 2.894,92 | +745,30 | 1.787,62 | 1,53 | -266,20 | 1,038 % | 4 | 7 | 176,08 | 0 |
| `C3_1x` | 37 | 2.535,24 | +385,62 | 1.698,28 | 1,72 | -371,20 | 1,488 % | 8 | 5 | 91,76 | 0 |
| `C3M2_1x` | 37 | 2.567,98 | +418,36 | 1.689,02 | 1,78 | -243,48 | 1,038 % | 2 | 5 | 90,52 | 0 |
| `C0_2x` | 55 | 1.794,74 | +0,00 | 2.284,92 | 1,27 | -463,44 | 2,635 % | 19 | 8 | 401,76 | 0 |
| `M2_2x` | 55 | 2.718,28 | +923,54 | 1.738,80 | 1,50 | -277,40 | 1,044 % | 5 | 6 | 344,72 | 0 |
| `C3_2x` | 37 | 2.375,48 | +580,74 | 1.747,06 | 1,66 | -382,40 | 1,492 % | 8 | 5 | 183,52 | 0 |
| `C3M2_2x` | 37 | 2.411,46 | +616,72 | 1.740,04 | 1,72 | -247,96 | 1,044 % | 2 | 5 | 181,04 | 0 |

**SE pre-registrada:** SE = stdev(pnl de los trades de C0 en el mismo régimen de coste, ddof=1) * sqrt(n_trades de C0). Se calcula con el control, no con M2.

| Brazo | SE total |
|---|---:|
| `C0_1x` | 2.216,22 |
| `M2_1x` | 2.106,84 |
| `C3_1x` | 1.701,01 |
| `C3M2_1x` | 1.651,71 |
| `C0_2x` | 2.219,28 |
| `M2_2x` | 2.083,79 |
| `C3_2x` | 1.703,31 |
| `C3M2_2x` | 1.651,72 |

### Neto por ventana

| Brazo | W1 | W2 | W3 | W4 |
|---|---:|---:|---:|---:|
| `C0_1x` | 359,88 | 71,48 | -883,72 | 2.601,98 |
| `M2_1x` | 1.120,80 | 156,44 | -1.010,04 | 2.627,72 |
| `C3_1x` | 1.050,16 | -52,88 | -765,94 | 2.303,90 |
| `C3M2_1x` | 1.223,92 | -13,66 | -911,44 | 2.269,16 |
| `C0_2x` | 220,76 | 20,46 | -1.000,94 | 2.554,46 |
| `M2_2x` | 1.000,10 | 114,38 | -978,14 | 2.581,94 |
| `C3_2x` | 1.016,32 | -79,26 | -833,88 | 2.272,30 |
| `C3M2_2x` | 1.188,34 | -33,32 | -979,38 | 2.235,82 |

## 3. Gates

| Gate | Brazo | Resultado | Detalle |
|---|---|---|---|
| E4 | `M2_1x` | **FALLA** | max_risk_le_1pct=FALLO; zero_ops_over_1pct=FALLO; worst_better_than_-456.72=OK; dd_le_2054.46=OK; dd_le_control=OK; net_not_worse_than_1se=OK |
| E4 | `C3M2_1x` | **FALLA** | max_risk_le_1pct=FALLO; zero_ops_over_1pct=FALLO; worst_better_than_-456.72=OK; dd_le_2054.46=OK; dd_le_control=OK; net_not_worse_than_1se=OK |
| E5 | `M2_2x` | **PASA** | net_positive=OK; delta_within_1se=OK; dd_2x_le_2000=OK |
| E5 | `C3M2_2x` | **PASA** | net_positive=OK; delta_within_1se=OK; dd_2x_le_2000=OK |
| E6 | `M2_1x vs C0_1x` | **PASA** | comunes 55; cancelaciones 0; sustituciones 0; inexplicadas 0 |
| E6 | `C3M2_1x vs C3_1x` | **PASA** | comunes 37; cancelaciones 0; sustituciones 0; inexplicadas 0 |

### 3.1 Riesgo sobre equity corriente (diagnóstico)

| Brazo | Máx. % de equity previa | Ops >1 % | Equity previa en el máximo |
|---|---:|---:|---:|
| `C0_1x` | 2,6052 % | 19 | 25.188,56 |
| `M2_1x` | 0,9820 % | 0 | 25.356,56 |
| `C3_1x` | 1,4651 % | 8 | 25.390,52 |
| `C3M2_1x` | 0,9545 % | 0 | 26.820,66 |
| `C0_2x` | 2,6396 % | 19 | 24.954,12 |
| `M2_2x` | 0,9944 % | 0 | 25.343,12 |
| `C3_2x` | 1,4693 % | 8 | 25.386,04 |
| `C3M2_2x` | 0,9671 % | 0 | 26.678,32 |

El gate E4 se mide sobre **capital inicial** (convención pre-registrada). M2 dimensiona con la **equity anterior al trade**: por eso el mismo riesgo puede superar el 1 % del capital inicial sin superar el 1 % de la equity corriente. No se cambia el umbral después de ver el resultado (A6).

### 3.2 Atribución del delta por cambio de qty

| Contraste | Qty sube | Qty baja | Igual | Δ por subir | Δ por bajar | Δ total | Identidad |
|---|---:|---:|---:|---:|---:|---:|---|
| `C0_1x->M2_1x` | 7 | 18 | 30 | 562,86 | 182,44 | 745,30 | OK |
| `C3_1x->C3M2_1x` | 6 | 8 | 23 | 306,58 | -273,84 | 32,74 | OK |
| `C0_2x->M2_2x` | 7 | 19 | 29 | 539,22 | 384,32 | 923,54 | OK |
| `C3_2x->C3M2_2x` | 6 | 8 | 23 | 289,66 | -253,68 | 35,98 | OK |

### 3.3 Concentración (diagnóstico, no gate de esta corrida)

| Brazo | W4 share |
|---|---:|
| `C0_1x` | 121,0 % |
| `M2_1x` | 90,8 % |
| `C3_1x` | 90,9 % |
| `C3M2_1x` | 88,4 % |
| `C0_2x` | 142,3 % |
| `M2_2x` | 95,0 % |
| `C3_2x` | 95,7 % |
| `C3M2_2x` | 92,7 % |

El protocolo E2 exige W4 ≤70 %; no forma parte de los gates E0/E4/E5/E6 de esta autorización.

## 4. Auditoría de sustituciones de slot (E6)

| Brazo | Señal cancelada (qty 0) | Sesión | Stop ticks al fill | Sustituida por | P&L contrafactual (referencia) |
|---|---|---|---:|---|---:|
| — | Sin cancelaciones `size_at_fill_zero` | — | — | — | — |

El P&L contrafactual es el del mismo `signal_id` en el brazo de control sin M2, a su qty; es referencia, no una simulación del trade cancelado.

## 5. Veredicto

- **E0:** PASA.
- **E4:** FALLA (adopción de M2).
- **E5 (2×):** PASA.
- **E6 (trazabilidad):** PASA.
- **Apto para forward:** **no**. Esta corrida no promueve nada: el 8765 sigue en `1b981d…` y `paper`.
- **Por qué falla E4:** el gate se mide sobre capital inicial (máx. 1,038 %; 4 ops >1 %). Sobre la equity anterior al trade, el máximo es 0,9820 % con 0 ops >1 %. No se cambia el umbral después de ver el resultado (A6): la discrepancia es de base de medida y exige un pre-registro nuevo.

## 6. Límites

- W5–W6 no se ejecutan por cuarentena. El OOS de E0 se hereda del run sellado con el mismo C0; no es un OOS nuevo.
- El DD y el peor trade se miden en W1–W4, mientras los umbrales absolutos (2.054,46 y −456,72) vienen del ledger W1–W6. Se reporta además la comparación pareada contra C0 en el mismo horizonte.
- El P&L no tomado por cancelación no se simula: se reporta el contrafactual del control como referencia.

## 7. Constricciones verificadas

- `live_config_written`: **False**
- `db_opened`: **False**
- `api_called`: **False**
- `process_8765_touched`: **False**
- `orders_sent`: **False**
- `holdout_accessed`: **False**
- `canonical_modified`: **False**
- `m1_implemented`: **False**
- `w5_w6_executed`: **False**
- `trades_persisted`: **True**
