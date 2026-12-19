# Pre-registro D3 — BTCUSDT tendencia diaria, señal 4H, ejecución 15m

**Fecha:** 2026-12-08 · **Última hipótesis de la serie.** D1 (1H/15m) quedó dominada por costes. D2 (1D/4H) tuvo señal positiva pero solo 13 operaciones en validación y 13 en OOS; no alcanza el mínimo de muestra. D3 busca el punto intermedio: más operaciones que D2, menos que D1.

## Reglas

- **Tendencia:** EMA50 vs EMA200 en velas **diarias** (UTC), última vela cerrada.
- **Señal:** cierre 4H > máximo de las 20 velas 4H previas (largo) o < mínimo de las 20 previas (corto).
- **Ejecución:** siguiente open 15m después del cierre 4H (15m de retardo), una posición.
- **Stop:** 2,0 × ATR14(4H); **target 4R**; **time stop 5 días**.
- **Costes:** taker 5 pb/lado, slippage 2 pb/lado, funding real 8h.
- **Tamaño:** notional fijo 10.000 USDT; una posición; 1×.
- **Ventanas:** dev 2022–2023, val 2024, OOS 2025-01→2026-11; warmup 2021-10..2021-12.

## Variantes pre-registradas

`trend_off`, `donchian55`, `atr15`, `atr25`, `tp3`, `tp5`, `trail2r`, `time3d`, `time10d`, `vol_filter`, `slope`, `long_only`, `funding_filter`, `be1r`, `combo_long_slope`.

## Selección

Misma regla: en dev se reportan todas; a validación pasan neto > baseline, PF ≥ 1,10, **≥ 25 operaciones** y DD ≤ 1,25× baseline. En validación se elige como máximo una; OOS una vez. Promoción solo con OOS neto > 0, PF ≥ 1,10 y DD ≤ 20% del notional. Si no hay candidata, **NO-GO**.

## Límites

- Si D3 tampoco alcanza 25 operaciones en validación, la serie completa se cierra como **NO-GO**: el instrumento no permite validar con esta frecuencia y este coste.
- No se prueban más timeframes ni combinaciones después de ver D3.
- No se toca el 8765 ni su baseline MNQ.
