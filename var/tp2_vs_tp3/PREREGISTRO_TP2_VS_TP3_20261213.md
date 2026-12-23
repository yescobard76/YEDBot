# Pre-registro — TP3 vs TP2 vs TP3,5 sobre el perfil 7061d5fd

**Fecha:** 2026-12-13 (UTC)  
**Estado:** sellado antes de la primera pasada. No se reajusta después.  
**Perfil:** `profiles/live_8765/config.json`  
**SHA-256 del perfil:** `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv`  
**SHA-256 de los datos:** `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`  
**Rango:** 2023-01-10 09:00 ET → 2026-06-30 15:59 ET. 856 sesiones evaluables.  
**Exclusiones:** 14 sesiones de roll, las mismas que ya excluye el dataset (2023-03-09, 2023-06-08, 2023-09-07, 2023-12-07, 2024-03-07, 2024-06-13, 2024-09-12, 2024-12-12, 2025-03-13, 2025-06-12, 2025-09-11, 2025-12-11, 2026-03-12, 2026-06-10). Los 8 cierres tempranos del calendario se conservan truncados, como en el dataset.  
**Fuera de alcance:** 2026-07-01 en adelante, H1, holdout, LIVE, forward, DB viva y motor en vivo. Este estudio es read-only sobre la configuración y los datos.

## 1. Pregunta

¿La salida TP3 mejora a la salida TP2 del perfil actual, y TP3,5 aporta algo, con las mismas señales, las mismas entradas y los mismos costes?

## 2. Brazos

| Brazo | `strategy.tp_rr` | Papel |
|---|---:|---|
| `tp3` | 3,0 | Baseline de la comparación |
| `tp2` | 2,0 | Configuración viva actual |
| `tp35` | 3,5 | Referencia intermedia |

Los tres brazos comparten **todas** las demás claves del perfil 7061d5fd. Solo cambia `strategy.tp_rr`.

Parámetros congelados relevantes: `entry_reference=or_retracement`, `or_retracement_pct=0,382`, `require_recovery_close=true`, `smt.require_recovery=true`, `session_close_time=15:55`, `max_sl_ticks=350`, `risk_per_trade_pct=2,0`, `max_contracts=15`, `max_trades_per_day=5`, `max_concurrent_positions=1`, `cooldown_minutes=5`, comisión 0,94 USD/contrato/lado, 1 tick/lado, `tick_size=0,25`, `point_value=2,0`.

## 3. Entradas

1. Una sola pasada del motor con el brazo `tp3` sobre las 856 sesiones. Esa pasada genera el cohorte de señales y entradas.
2. El cohorte se congela con: `signal_id`, `entry_ts`, dirección, cantidad, `stop`, `signal_entry` y `planned_risk_amount`.
3. Los tres brazos usan **exactamente** ese cohorte. No se añade, quita ni reordena ninguna entrada.
4. Cada entrada se simula aislada desde su vela de entrada hasta el cierre de su sesión. No hay reentrada, bloqueo por posición abierta ni efecto de una salida sobre la entrada siguiente.
5. Entrada: open de la vela de 1 minuto siguiente a la señal + 1 tick adverso. Es el libro `next_open`.

Este método aísla la salida. Es el mismo criterio del estudio previo de salidas y evita confundir el efecto del TP con un cambio en la selección de entradas.

## 4. Salidas y costes

- Stop: nivel `stop` del cohorte. Si la vela abre más allá, fill al open.
- TP: `signal_entry ± tp_rr × |signal_entry − stop|`.
- Si una vela toca stop y TP, se aplica stop primero.
- Cierre de sesión: 15:55 ET, o la última vela si la sesión es corta, al close con 1 tick adverso.
- No hay break-even, trailing, parcial, cierre por tiempo ni objetivo móvil. La columna "tiempo" debe salir 0.
- Coste bruto: P&L de precio con entrada al open y salida al nivel, sin comisión ni deslizamiento.
- Coste neto 1×: comisión 0,94 por contrato y lado + 1 tick por lado (0,50 USD por tick y contrato).
- Coste neto 2×: la misma comisión + 2 ticks por lado.
- El motor usa `fill_model=next_open`, `commission_per_contract_side=0.94`, `slippage_ticks=1`, `max_slippage_ticks=4`, `simulate_partial_fills=false`.

## 5. Métricas

Por brazo y por año (2023, 2024, 2025, 2026 hasta junio):

- operaciones, ganadoras, perdedoras, win rate;
- PF bruto;
- PF neto 1×;
- PF neto 2×;
- neto USD 1× y 2×;
- R medio 1×;
- DD máxima en R sobre la curva de `r_1x` ordenada por `exit_ts`;
- salidas por TP, stop y cierre de sesión; "tiempo" = 0;
- cuántas llegan a +1R, +1,5R y +2R según `mfe_r`;
- de las que llegan a +1R, cuántas acaban en pérdida neta;
- giveback: para cada operación con `mfe_r ≥ 1,0`, `max(0, mfe_r − r_1x)`; se reportan total R, media R y número de operaciones.

`r_1x = pnl_1x / risk_amount`, con `risk_amount` del fill efectivo. `mfe_r` es la excursión favorable máxima del motor sobre el riesgo inicial.

## 6. Puerta

- Si los tres brazos quedan por debajo de **PF neto 1× 1,335**, se declara el cierre de la línea de salidas con ese número y no se propone ningún cambio de TP.
- Si algún brazo supera 1,335, se reporta, pero no se promociona nada: la puerta formal del proyecto sigue en 80 operaciones y este estudio no es forward ni holdout.
- No se elige un TP por el mejor año ni por el mejor subperiodo. La lectura principal es el total 2023-2026 y la estabilidad por año.

## 7. Reproducibilidad

- Medidor: `var/tp2_vs_tp3/measure_tp2_vs_tp3.py`.
- Verificador independiente: `var/tp2_vs_tp3/verify_tp2_vs_tp3.py`.
- Tests: `tests/test_tp2_vs_tp3_20261213.py`.
- Informe: `reports/backtest/TP2_VS_TP3_20261213.md`.
- Salidas: `var/tp2_vs_tp3/resultados.json`, `var/tp2_vs_tp3/trades_por_brazo.csv`, `var/tp2_vs_tp3/scan_tp3_trades.csv`.
- Una sola pasada por brazo. Sin reajuste posterior de parámetros, datos, costes ni cohorte.
- No se toca la config viva, el motor, la DB, la ventana del 8765 ni la prueba limpia. No hay commits.
