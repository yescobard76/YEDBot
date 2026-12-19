# Pre-registro F13 — call spread 20/40 sobre BTC (fijado antes de mirar primas)

| Campo | Valor |
|---|---|
| **ID** | `CARRY-F13-CALLSPREAD-20261206-01` |
| **Fecha** | 2026-12-06 |
| **Estado** | FIJADO antes de descargar cotizaciones |
| **Estructura** | long call K1 = 1,20 × S, short call K2 = 1,40 × S, misma expiración |
| **Tenor** | expiración mensual (último viernes 08:00 UTC) más cercana a 90 días, aceptada en [60,130] días |
| **Roll** | liquidación a vencimiento y recompra con la misma regla; sin re-tuning |
| **Tamaño** | `q = 25.000 / S(roll)` BTC — cobertura 1:1 con el nocional, **no** delta-ajustada |
| **Precio de entrada** | open de la vela diaria Deribit en la fecha del roll (00:00 UTC), en BTC |
| **Precio de vencimiento** | apertura 08:00 UTC del 8 h sellado en la fecha de expiración |
| **Fuente** | Deribit `public/get_tradingview_chart_data`, instrumentos expirados, resolución 1D |

## Gates (fijados antes de ver las primas)

1. 0 liquidaciones en la ventana con la cobertura.
2. Distancia mínima ≥ 5 % en malla e intrabar.
3. Prima total ≤ 50 % del funding neto → **≤ 3.074,913444 USD**.
4. Neto sobre capital comprometido ≥ 8,0 %/año con costes 2×.

## Diagnósticos (no gates)

- Delta implícita en la entrada, por Black-76 invertida sobre la prima cotizada.
- Coste de una cobertura delta-1 (tamaño = 1/delta del spread).
- Distancia entre K1 (+20 %) y el umbral de liquidación (+2,2064 % intrabar).

## Abort

Si menos de 10 de los 12 ciclos tienen ambas patas con cotización > 0, F13 se declara **no medible** con esta fuente.

## Kill

Si la prima supera el 50 % del funding o no evita la liquidación, el call spread no es cobertura: es un coste que empeora el carry.

## Prohibiciones

Sin cambiar strikes, tenor ni tamaño después de ver las primas; sin OOS del carry; sin tocar el 8765, DB, holdout, freezes o pre-registro firmado; sin commits.
