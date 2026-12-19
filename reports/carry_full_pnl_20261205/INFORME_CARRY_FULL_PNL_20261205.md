# Carry delta-neutral BTCUSDT — P&L neto consolidado (OOS unico)

**Pre-registro:** `CARRY-FULL-PNL-20261205-01` rev. 4 + AMEND-01, firmado.  
**Freeze:** `FREEZE_CARRY_FULL_PNL_20261205.json` `c0b29ddf6bc7cda6926bfb9c163427a67c3e282c81f0d9c465db385c8d4824db`.  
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
| Funding sobre notional perp | 6,224.83 |
| Residual de basis | -5.89 |
| Costes 1x | −75.00 |
| **Neto 1x** | **6,469.93** |
| Costes 2x | −150.00 |
| **Neto 2x** | **6,394.93** |
| Retorno sobre 50.000 | 12.94% |
| DD máximo | 55.41 (0.11%) |

## 3. Gates

| Gate | Resultado | Valor |
|---|---|---|
| E1_net_positive | PASS | {"pass": true, "value_usd": 6469.925958409614, "threshold": 0.0} |
| E2_cost_stress | PASS | {"pass": true, "value_usd": 6394.925958409614, "threshold": 0.0} |
| E3_drawdown | FAIL | {"pass": false, "dd_usd": 55.406461025588214, "dd_pct": 0.11081292205117642, "limit_pct": 10.0, "liquidation": true} |
| E4_liquidation_distance | FAIL | {"pass": false, "min_pct": 0.5987802687509092, "min_mark_utc": "2024-12-05T08:00:00Z", "threshold_pct": 5.0} |
| E5_shock_5pct | FAIL | {"pass": false, "liquidations": 37, "first_mark_utc": "2024-11-22T00:00:00Z"} |
| E6_yearly | PASS | {"pass": true, "positive_years": 3, "years": 3, "threshold": 3} |
| E7_funding_positive | PASS | {"pass": true, "value_usd": 6149.826889034486, "threshold_usd": 0.0} |
| E8_funding_go_sensitivity | PASS | {"pass": true, "net_go_usd": 8298.179069375139, "threshold_usd": 0.0} |

**Veredicto: NO-GO** (fallan: E3_drawdown, E4_liquidation_distance, E5_shock_5pct)

## 4. Trayectoria

- r_T = 2.260533; s_T = 2.260297; b_T = -0.000236; f_T = 0.248993.
- Distancia de liquidación mínima: 0.60% en 2024-12-05T08:00:00Z.
- Distancia al entrar (0+): 98.87%.
- Máximo múltiplo admitido por E4: 2.1298; liquidación en 2.2363.
- Liquidación: {"mark_utc": "2024-12-16T00:00:00Z", "marks_survived": 3240, "wallet_at_liquidation": -325.9881382417425, "liquidation_wallet_writeoff_usd": -325.9881382417425, "liquidation_pnl_pct_over_entry": 126.0532601091049, "liquidation_basis_pct": -0.0033408641580745524, "perp_close": 104460.5, "spot_close": 104463.99}.

## 5. Atribución anual

| Año | Funding | Δ basis | Costes | Neto |
|---|---:|---:|---:|---:|
| 2022 | 694.99 | 0.93 | −37.50 | 658.41 |
| 2023 | 1,334.80 | -21.63 | −0.00 | 1,313.17 |
| 2024 | 4,195.04 | 14.82 | −37.50 | 4,498.34 |

## 6. Límites

- Precios open de velas 8h; no order book ni fills reales.
- Funding con el open 8h como proxy del mark price en el timestamp.
- Una entrada y una salida; sin rebalanceo; delta deriva con el basis.
- Margen aislado; sin cross-margin, ADL ni fondo de seguro.
- La primera marca incluye el primer funding por convencion y se reporta aislada.
- OOS de backtest; no autoriza despliegue.
