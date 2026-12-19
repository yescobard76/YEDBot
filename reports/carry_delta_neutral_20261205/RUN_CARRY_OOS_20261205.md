# OOS de carry delta-neutral — resultado

**Run:** `CARRY-DN-OOS-20261205-01`  
**Timestamp:** 2026-12-05T05:12:30Z  
**Pre-registro:** `CARRY-DN-OOS-20261205-01` (`989ca8c0a400fb67…`)  
**Decisión:** **GO**

## 1. Entradas verificadas

- Manifiesto SHA-256: `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408`
- Funding SHA-256: `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3`
- Ventana: 2022-01-01T00:00:00Z .. 2026-11-30T16:00:00Z (5385 slots)
- Gate: exit 0 (PASS)

## 2. Métricas reales

| Métrica | Valor |
|---|---:|
| Slots | 5385 |
| Suma de rates | 0.3221233500 |
| Funding bruto | 8,053.08 USD (32.21 %) |
| Coste 1x | 75.00 USD |
| Neto 1x | 7,978.08 USD (31.91 %) |
| Neto 2x | 7,903.08 USD (31.61 %) |
| Drawdown máximo | 103.12 USD (0.41 %) |
| Anualizado 1x | 6.49 % |
| Años con funding > 0 | 5/5 |
| Slots negativos | 821 |

## 3. Gates

| ID | Nombre | Estado | Detalle |
|---|---|---|---|
| C1 | `manifest_integrity` | **PASS** | gate: manifiesto y SHA-256 OK |
| C2 | `coverage` | **PASS** | gate: 5385/5385 slots |
| C3 | `spacing` | **PASS** | gate: 8 h exactas, sin duplicados |
| C4 | `rate_sanity` | **PASS** | gate: |rate| máximo 0.0011917200 |
| C5 | `net_positive` | **PASS** | neto 1x 7,978.08 USD (31.91 % del notional) |
| C6 | `drawdown` | **PASS** | DD máximo 103.12 USD (0.41 %); límite 3.00 % |
| C7 | `yearly_stability` | **PASS** | 5/5 años con funding bruto > 0; mínimo 3 |
| C8 | `cost_stress` | **PASS** | neto 2x 7,903.08 USD (31.61 %) |

## 4. Desglose anual (funding bruto)

| Año | Slots | Bruto USD | Neto USD |
|---|---:|---:|---:|
| 2022 | 1095 | 1,041.23 | 966.23 |
| 2023 | 1095 | 1,966.43 | 1,966.43 |
| 2024 | 1098 | 2,989.22 | 2,989.22 |
| 2025 | 1095 | 1,281.61 | 1,281.61 |
| 2026 | 1002 | 774.60 | 774.60 |

## 5. Limitaciones

- Solo se modela la pata de funding; no hay precios spot/perp ni P&L de basis.
- No se modelan margen, colateral, liquidación ni riesgo de contraparte.
- Una única entrada y salida; sin rebalanceo ni reinversión.
- El resultado es carry de funding neto de costes, no el retorno total de la estrategia.

## 6. Aislamiento

- 8765: intacto (PID 16016).
- M2: DETENIDO bajo A4.
- Línea 0,22: cerrada (15m y 1h).
