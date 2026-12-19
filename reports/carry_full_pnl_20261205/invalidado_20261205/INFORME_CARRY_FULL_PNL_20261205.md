# Carry delta-neutral BTCUSDT — P&L neto consolidado (OOS unico)

**Pre-registro:** `CARRY-FULL-PNL-20261205-01` rev. 4 + AMEND-01, firmado.  
**Freeze:** `FREEZE_CARRY_FULL_PNL_20261205.json` `11bc9a85c6bd7539413e95fa5daedc7f5633a491f07484ab657d216b794753f5`.  
**Ventana:** 2022-01-01T00:00:00Z .. 2024-12-16T00:00:00Z (3241 marcas).  
**Naturaleza:** backtest OOS pre-registrado; no autoriza live.

## 1. Datos y gates

| Paso | Resultado | Evidencia |
|---|---|---|
| Serie spot 8h | 5.385 filas, 88 archivos (2026-11 diario) | `SERIE_SPOT_8H_2022_2026.csv` |
| Serie perp 8h | 5.385 filas, 59 archivos | `SERIE_PERP_8H_2022_2026.csv` |
| Gate v1 funding | PASS exit 0 | `GATE_V1.log` |
| Gate v2 full | PASS exit 0 | `GATE_V2.log` |
| Freeze | previo al OOS | `FREEZE_CARRY_FULL_PNL_20261205.json` |

## 2. P&L

| Concepto | USD |
|---|---:|
| Funding sobre notional perp | 6,222.33 |
| Residual de basis | 0.00 |
| Costes 1x | −75.00 |
| **Neto 1x** | **6,469.93** |
| Costes 2x | −150.00 |
| **Neto 2x** | **6,394.93** |
| Retorno sobre 50.000 | 12.94% |
| DD máximo | 35.56 (0.07%) |

## 3. Gates

| Gate | Resultado | Valor |
|---|---|---|
| E1_net_positive | PASS | {"pass": true, "value_usd": 6469.925958409614, "threshold": 0.0} |
| E2_cost_stress | PASS | {"pass": true, "value_usd": 6394.925958409614, "threshold": 0.0} |
| E3_drawdown | FAIL | {"pass": false, "dd_usd": 35.561418022727594, "dd_pct": 0.07112283604545519, "limit_pct": 10.0, "liquidation": true} |
| E4_liquidation_distance | FAIL | {"pass": false, "min_pct": 0.6197151044393475, "min_mark_utc": "2024-12-15T16:00:00Z", "threshold_pct": 5.0} |
| E5_shock_5pct | FAIL | {"pass": false, "liquidations": 37, "first_mark_utc": "2024-11-22T00:00:00Z"} |
| E6_yearly | PASS | {"pass": true, "positive_years": 3, "years": 3, "threshold": 3} |
| E7_funding_positive | PASS | {"pass": true, "value_usd": 6147.333653418619, "threshold_usd": 0.0} |
| E8_funding_go_sensitivity | PASS | {"pass": true, "net_go_usd": 8300.672304990996, "threshold_usd": 0.0} |

**Veredicto: NO-GO** (fallan: E3_drawdown, E4_liquidation_distance, E5_shock_5pct)

## 4. Trayectoria

- r_T = 2.260297; s_T = 2.260297; b_T = 0.000000; f_T = 0.248893.
- Distancia de liquidación mínima: 0.62% en 2024-12-15T16:00:00Z.
- Distancia al entrar (0+): 98.87%.
- Máximo múltiplo admitido por E4: 2.1297; liquidación en 2.2362.
- Liquidación: {"mark_utc": "2024-12-16T00:00:00Z", "marks_survived": 3240, "wallet_at_liquidation": -322.5923049909952, "liquidation_wallet_writeoff_usd": -322.5923049909952, "liquidation_pnl_pct_over_entry": 126.02970383363848, "liquidation_basis_pct": 0.0, "perp_close": 104463.99, "spot_close": 104463.99}.

## 5. Atribución anual

| Año | Funding | Δ basis | Costes | Neto |
|---|---:|---:|---:|---:|
| 2022 | 695.07 | 0.00 | −37.50 | 657.57 |
| 2023 | 1,334.52 | 0.00 | −0.00 | 1,334.52 |
| 2024 | 4,192.74 | 0.00 | −37.50 | 4,477.84 |

## 6. Límites

- Precios open de velas 8h; no order book ni fills reales.
- Funding con el open 8h como proxy del mark price en el timestamp.
- Una entrada y una salida; sin rebalanceo; delta deriva con el basis.
- Margen aislado; sin cross-margin, ADL ni fondo de seguro.
- La primera marca incluye el primer funding por convencion y se reporta aislada.
- OOS de backtest; no autoriza despliegue.
