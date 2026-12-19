# Pre-registro D2 — BTCUSDT tendencia diaria, ejecución 4H

**Fecha:** 2026-12-08 · **Motivo:** D1 (señal 1H/ejecución 15m) quedó dominada por costes: 909 operaciones y 9.581 USD de fees sobre 10k de notional. D2 es una hipótesis distinta, no una optimización de D1.

## Reglas

- **Tendencia:** EMA50 vs EMA200 en velas **diarias** (UTC), última vela cerrada.
- **Señal:** cierre diario > máximo de las 20 velas diarias previas (largo) o < mínimo de las 20 previas (corto).
- **Ejecución:** open de la vela **4H** siguiente al cierre diario (04:00 UTC; 4h de retardo), una posición.
- **Stop:** 2,0 × ATR14 diario; **target 4R**; **time stop 20 días**.
- **Costes:** taker 5 pb/lado, slippage 2 pb/lado, funding real 8h.
- **Tamaño:** notional fijo 10.000 USDT; sin compounding; 1×.
- **Ventanas:** dev 2022–2023, val 2024, OOS 2025-01→2026-11. Warmup 2021-10..2021-12.
- **Stop-first** si una vela 4H toca stop y target; gaps al open.

## Variantes pre-registradas

`trend_off`, `donchian55`, `atr15`, `atr25`, `tp3`, `tp5`, `trail2r` (sin TP fijo; trailing 2 ATR tras +2R), `time10`, `time30`, `vol_filter` (ATR diario/close 1%–8%), `slope` (pendiente EMA50 diaria de 3 velas), `long_only`, `combo_long_slope`, `funding_filter`, `be1r`.

## Selección

Misma regla que D1: en dev se reportan todas; a validación pasan neto > baseline, PF ≥ 1,10, ≥ 20 operaciones y DD ≤ 1,25× baseline. En validación se elige como máximo una, y se evalúa una vez en OOS. Promoción solo con OOS neto > 0, PF ≥ 1,10 y DD ≤ 20% del notional. Si falla, **NO-GO**.

## Límites

- Una señal diaria implica pocas operaciones; el OOS tiene poca potencia estadística.
- El retardo de 4h es deliberadamente conservador; no se prueba entrar al close diario.
- No se modifica el 8765 ni se mezcla con su baseline MNQ.
