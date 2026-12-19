# Pre-registro de ejecución — carry delta-neutral

**ID:** `CARRY-DN-OOS-20261205-01`  
**Estado:** CONGELADO  
**Congelado:** 2026-12-05T05:12:25Z  
**SHA-256:** `989ca8c0a400fb67ccf04c6d18569c224efeaf8854c07efdbd1a1736bd9c72bc`

## 1. Gate de datos

El pre-registro se congeló **después** de que el gate devolviera PASS. No se calcularon métricas económicas antes de este punto.

```
PASS C1 manifest_integrity â€” 2 archivos, SHA-256 OK, sin imputaciÃ³n
PASS C2 coverage â€” 5385/5385 slots; sonda 2026-10-31T16:00:00Z..2026-11-24T00:00:00Z completa
PASS C3 spacing â€” 5385 marcas, todas a 8 h exactas
PASS C4 rate_sanity â€” rate finito, |rate| mÃ¡ximo 0.0011917200 <= 0.02
RESULT: PASS (exit 0)
```

## 2. Entradas

- Manifiesto: `reports\carry_delta_neutral_20261205\MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json`
  - SHA-256: `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408`
- Funding: `data\carry\funding_btcusdt_8h_2022_2026.csv`
  - SHA-256: `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3`
- Ventana: `2022-01-01T00:00:00Z` .. `2026-11-30T16:00:00Z` (5385 slots de 8 h)

## 3. Estrategia congelada

- Long spot BTCUSDT + short perp BTCUSDT, notional 25.000 USD por pata.
- Una entrada y una salida; sin rebalanceo.
- El corto recibe funding positivo y paga el negativo.
- Solo se evalúa la pata de funding; no hay basis, margen ni liquidación.

## 4. Costes

- Round-trip: **30 bps** ({'spot_taker_entry': 5, 'perp_taker_entry': 5, 'spot_taker_exit': 5, 'perp_taker_exit': 5, 'slippage_per_leg': 2, 'legs': 4}).
- Estrés: **2x** (60 bps).
- Coste único al entrar; no hay coste por periodo.

## 5. Criterios C1–C8

| ID | Nombre | Regla |
|---|---|---|
| C1 | `manifest_integrity` | Manifiesto válido; cada archivo existe y su SHA-256 coincide. |
| C2 | `coverage` | 5385/5385 slots de 8 h; primera y última marca exactas. |
| C3 | `spacing` | Diferencia entre marcas = 28.800.000 ms; sin duplicados. |
| C4 | `rate_sanity` | rate finito y |rate| <= 0,02 por 8 h; intervalo 8 h. |
| C5 | `net_positive` | notional * (suma_rate - 0,0030) > 0. |
| C6 | `drawdown` | Drawdown máximo de la curva neta <= 3,00 % del notional. |
| C7 | `yearly_stability` | Al menos 3 de 5 años calendario con funding bruto > 0. |
| C8 | `cost_stress` | Neto > 0 con coste 2x (0,0060). |

## 6. Orden de ejecución

Pasada única sobre 2022-01 a 2026-11. C1–C4 los revalida el gate; C5–C8 se evalúan en orden. La primera falla detiene la corrida, marca el resto como no evaluado y produce NO-GO. Sin re-ejecución ni ajuste de umbrales.

## 7. Limitaciones

- Solo se modela la pata de funding; no hay precios spot/perp ni P&L de basis.
- No se modelan margen, colateral, liquidación ni riesgo de contraparte.
- Una única entrada y salida; sin rebalanceo ni reinversión.
- El resultado es carry de funding neto de costes, no el retorno total de la estrategia.

## 8. Aislamiento

- 8765: intacto (PID 16016).
- M2: DETENIDO bajo A4.
- Línea 0,22: cerrada (15m y 1h).
