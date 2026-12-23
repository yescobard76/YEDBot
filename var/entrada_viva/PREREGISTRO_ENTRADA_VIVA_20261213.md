# Pre-registro — entrada viva, A y B (MNQ)

**Fecha:** 2026-12-13. **Sellado antes de ejecutar la corrida nueva `signal_price`.**

## 1. Regla viva congelada

La config es `profiles/live_8765/config.json`, SHA-256
`7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.

- `entry_reference = or_retracement` (línea 31).
- `or_retracement_pct = 0.382` (línea 32).
- `retest_tolerance_ticks = 24` (línea 34).
- `require_recovery_close = true` (línea 35).
- `entry_trigger = touch` (línea 36).
- `fill_model = signal_price` (línea 70).

En código:

- OR de 09:00 a 10:00 ET, high/low redondeados al tick: `server/strategy/orb.py:51-61`.
- Referencia: `ORH − 0,382 × ancho` (largo) o `ORL + 0,382 × ancho` (corto): `server/strategy/strategy.py:599-606`.
- Toque: la primera vela desde la ruptura en la que `low <= ref + 24 ticks` (largo) o `high >= ref − 24 ticks` (corto): `server/strategy/strategy.py:323-332`.
- Recuperación: una vela posterior al toque que cierre `>= ref + 0,5` (largo) o `<= ref − 0,5` (corto): `server/strategy/strategy.py:375-385`.
- Entrada: con `entry_trigger=touch`, el precio es el cierre del toque y el instante es `toque + 60 s`; la señal se emite después de la recuperación: `server/strategy/strategy.py:391-399` y `446-452`.
- Fill con `signal_price`: el motor llena al `signal.entry_price` (cierre del toque) más 1 tick de deslizamiento, en la primera barra posterior al armado: `server/execution.py:183-186`.

## 2. Dos lecturas, una económica

1. **Viva ejecutable:** misma señal de retesteo, pero fill al open de la barra siguiente a la recuperación (`next_open`). Es la que usa el libro de 297 operaciones. Es la lectura económica principal.
2. **Viva de código/config:** `signal_price`, fill al cierre del toque. Se mide para comprobar la fidelidad del motor, no como resultado operable: el precio es anterior a la recuperación que autoriza la entrada.

No se cambia la regla, el 38,2 %, la tolerancia, el toque, la recuperación, el 1R, los TPs ni el periodo.

## 3. Datos, costes y periodo

- Datos: `data/real/bars_mnq_nq_es_1m_2023_2026.csv`, SHA-256
  `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.
- Periodo: 2023-01-10 → 2026-06-30, 856 sesiones.
- MNQ, tick 0,25 = 0,50 USD, valor punto 2,00 USD.
- Comisión 0,94 USD por contrato y lado, slippage 1 tick por lado. Es el mismo modelo de costes de A, B y el baseline 297; la config viva tiene 0,62 USD/lado, pero no se cambia para que las tres columnas sean comparables.
- 1R = 400 USD; `qty = floor(400 / (stop_ticks × 0,50))`.
- Stop estructural y TP 2,0R de la config; sin reelección.

## 4. Comparaciones

- **A:** mercado en la ruptura, 246 señales, resultados ya sellados en `var/entrada_limite/`.
- **B:** límite en la ruptura, 213 llenadas de 246, resultados ya sellados en `var/entrada_limite/`.
- **Viva:** 297 operaciones de `var/mes_micro/trades_MNQ.csv`; la corrida `signal_price` se mide con el mismo motor y los mismos costes.

Las muestras no son idénticas: A/B parten de 246 señales; la viva, de 297. Se declara en la tabla y no se emparejan operaciones que no existen.

## 5. Regla de honestidad intra-barra

No se reordena el precio dentro de una vela. El motor decide con la secuencia stop/objetivo que ya usa el baseline; si una vela toca ambos, la ambigüedad se resuelve en contra (stop primero) y se cuenta. El toque solo existe si el precio lo hace; no se rellena por proximidad.

## 6. Criterio de lectura

- El PF que decide es el **neto en R** de la viva ejecutable.
- `signal_price` se reporta aparte. Si mejora el PF, no se interpreta como edge: es un fill no ejecutable.
- Si la corrida `signal_price` no reproduce el mismo conjunto de señales, se declara y no se fuerza.

## 7. Prohibiciones

Sin look-ahead, sin ajustar el 38,2 %, sin reelección de filtros, sin commits, sin push, sin LIVE, sin tocar motor, config, base, 8765 ni OOS.
