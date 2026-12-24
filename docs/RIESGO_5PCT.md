# Riesgo 5% por operación

Cambio aplicado el 2026-12-24 en `data/config.json`:

| Campo | Antes | Ahora |
|---|---:|---:|
| `risk.risk_per_trade_pct` | 1.0 | **5.0** |
| `risk.max_contracts` | 10 | 10 (sin cambio) |

El resto de la configuración no cambia. No se tocó código del motor.

## Por qué

El dueño pidió más ganancia y aceptó más riesgo. Con 5% por operación y el tope de 10 contratos, la simulación en los datos de desarrollo (2025-01-10 → 2026-06-30, 72 operaciones, 1.42 años) da:

- Ganancia neta: **+$12,872.68** = **$9,035/año** = **5.66x** la base de $1,595/año.
- Profit factor 1.40; Sharpe 0.94.
- Pérdida máxima: **$8,558.40** (18.4% del pico; 34.2% del capital inicial de $25,000).
- Peor racha: 13 pérdidas seguidas = **-$8,386.20** (33.5% del capital inicial).
- Comisiones: $890.32.

## Riesgo que se acepta

- Bootstrap (10,000 caminos): el drawdown máximo P95 es **54% del pico**; hay **5.0%** de probabilidad de tocar ≤ 50% del capital inicial; hay **19%** de probabilidad de terminar por debajo del capital inicial.
- La ventaja de la estrategia **no está probada** (DSR 0.77 < 0.95, HLZ t 0.73 < 3.0, PBO 1.0). Si la ventaja real es cero, el 5% multiplica la pérdida por 5.
- LIVE sigue bloqueado. La puerta forward sigue sellada hasta 2027-06-14.

## Lo que no se debe hacer

- No subir `risk.max_contracts` por encima de 10. Con 20–50 el drawdown sube a 29–41% del pico y la racha de 13 pérdidas llega a 65–109% del capital inicial.
- No activar `risk.vol_sizing_enabled`: la investigación no mostró ventaja.
- No contar el profit factor ni el Sharpe más altos como una ventaja nueva: es un efecto del tope de 10 contratos.

## Cómo revertir

Poner `risk.risk_per_trade_pct` en `1.0` en `data/config.json`. No hace falta tocar código.

## Prueba

`tests/test_riesgo_5pct.py` revisa el valor de la config, el tamaño de posición a 5% y el tope de 10 contratos.
