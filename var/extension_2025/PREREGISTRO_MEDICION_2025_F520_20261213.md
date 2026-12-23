# Preregistro — medición de `f520` sobre 2025

**Fecha:** 2026-12-13, antes de ejecutar el motor.
**Pregunta:** ¿la config `f520` gana en 2025 porque tiene ventaja, o porque 2025 le favorece?
**Ámbito:** solo 2025. No se toca 2023-2024, no se re-mide, no se abren H1 ni holdout, no se cambian parámetros, no se promociona a LIVE.

## 1. Entradas y hashes

| Entrada | Ruta | SHA-256 |
|---|---|---|
| Datos 1m MNQ/NQ/ES | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Config viva `f520` | `profiles/live_8765/config.json` | `f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421` |
| Lock de protocolo | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |

Si cualquiera de estos hashes cambia antes o durante la medición, la corrida se aborta; no se parchea el resultado.

## 2. Bloque, sesiones y exclusiones

- **Rango:** 2025-01-10 → 2025-12-31, solo sesiones RTH completas.
- **Serie:** `adjusted`, la misma que declara `f520` y la que usó el panel. El ajuste de roll se aplica por contrato activo; el verificador lo reconstruye desde el CSV crudo sin importar el motor.
- **Sesiones disponibles en 2025:** 241 después de excluir los rolls.
- **Rolls excluidos:** 2025-03-13, 2025-06-12, 2025-09-11, 2025-12-11 (4).
- **Cierres tempranos excluidos:** 2025-07-03, 2025-11-28, 2025-12-24 (3).
- **Sesiones evaluables:** 238.
- **Sin look-ahead:** solo velas cerradas hasta la entrada; `next_open` estricto; ninguna vela posterior al `exit_ts`; nada de 2026, H1 ni holdout.
- **Comparación con el panel:** el panel usó `signal_price`, comisión 0,62 y 1 tick. Aquí se usa `next_open`, 0,94 y 1 tick (2 ticks en el brazo 2×). Las diferencias de precio/cantidad/P&L se reportan, no se corrigen.

## 3. Configuración efectiva

Se parte de `f520` sin tocar riesgo ni estrategia. Solo se fuerza el libro de ejecución y el feed:

- `execution.fill_model = next_open`
- `execution.commission_per_contract_side = 0.94`
- `execution.slippage_ticks = 1`
- `execution.max_slippage_ticks = 4`
- `execution.simulate_partial_fills = false`
- `feed.provider = csv`, `feed.csv_path = data/bars.csv`, `feed.series_mode = adjusted`
- `feed.exclude_roll_sessions = true`, `feed.loop_sessions = false`, `feed.replay_speed = 1.0`
- Riesgo intacto: 2 % por operación, 6 % pérdida diaria, 5 operaciones/día, 15 contratos, 350 ticks de stop, ventana 09:00-15:45, cierre 16:05.
- Estrategia intacta: `or_mid`, TP 3R, `touch`, validez 210 min, tolerancia 24 ticks, SMT sin recuperación, sin reentrada tras falso breakout.
- El cierre 16:05 se aplica sobre la última vela RTH (15:59); no se sustituye por 15:55.

## 4. Contabilidad

- MNQ: tick 0,25 puntos; 0,50 USD/tick; 2,00 USD/punto.
- **Bruto:** `(salida − entrada) × 2,00 × qty × signo`, sin comisión ni deslizamiento.
- **Neto 1×:** bruto − `2 × 0,94 × qty` − `2 × 1 × 0,50 × qty`.
- **Neto 2×:** igual, con 2 ticks por lado: − `2 × 2 × 0,50 × qty`.
- **Riesgo:** `qty × |entrada − stop| / 0,25 × 0,50`.
- **R:** P&L neto / riesgo. El R medio y la DD máxima en R se calculan sobre operaciones ordenadas por `exit_ts`.
- **PF:** suma de P&L positivos / valor absoluto de la suma de P&L negativos. Se reporta PF bruto y PF neto 1× y 2×.
- **Ganadoras:** P&L neto 1× > 0. Las operaciones con P&L exactamente 0 no son ganadoras.
- **No-fills:** si el nivel de señal no se toca entre entrada y salida, la operación se conserva en el bruto diagnóstico pero se excluye de la métrica auditada, igual que en 2023-2024.

## 5. Métricas obligatorias de 2025

Operaciones auditadas, ganadoras, PF bruto, PF neto 1×, PF neto 2×, R medio 1× y 2×, DD máxima en R 1× y 2×, peor racha, neto 1× y 2×. Además:

- **Meses positivos:** suma del neto 1× por mes de entrada; enero cuenta desde 2025-01-10. Se reportan los 12 meses y cuántos acaban > 0.
- **Concentración:** porcentaje del beneficio bruto aportado por las 1, 3 y 5 mejores ganadoras; porcentaje del neto total aportado por la mejor semana ISO y el mejor día; número de semanas y días con neto > 0.
- **Panel:** las 39 operaciones `f520` del archivo `backups/reset_20261212_215642/yedbot.db` (primeras 39 por `entry_ts`), comparadas una a una por `signal_id`, dirección, entrada/salida, qty, stop, target y P&L. Se distingue "misma señal" de "mismo fill".

## 6. Comparación 2023 / 2024 / 2025

2023 y 2024 se toman del resultado ya sellado (`trades_2023_2024_repo.csv` y `medicion_2023_2024_repo.json`), sin volver a correr el motor. Se recalculan con las mismas fórmulas de PF bruto, PF neto, R, DD y ganadoras. La tabla final usa el mismo método en los tres años.

## 7. Regla de decisión, fijada antes de ver el resultado

`f520` **se queda como candidata en paper (nunca LIVE)** solo si se cumplen las cinco condiciones:

1. PF neto 2025 1× > 1,00.
2. PF neto 2025 2× > 1,00.
3. Al menos 6 de los 12 meses de 2025 con neto 1× > 0.
4. Las 5 mejores ganadoras aportan ≤ 75 % del beneficio bruto de 2025.
5. PF neto combinado 2023-2025 1× > 1,00.

Si falla cualquiera, el veredicto es **no se queda**: 2025 no basta para declarar ventaja; se reporta exactamente qué condición falló. Si las cinco pasan, se queda en paper y se exige forward nuevo antes de cualquier LIVE. En ningún caso se cambia la config del 8765 durante esta medición: sigue `f520`, `paper`, motor arrancado.

## 8. Verificación independiente

`verify_2025.py` no importará `server.backtest` ni el medidor. Leerá `data/bars.csv` directamente, reconstruirá la serie ajustada y replicará entrada, stop, target, salida, costes, riesgo, R, P&L y agregados de todas las operaciones. Debe dar **PASS** con 0 discrepancias. También comprobará que ninguna entrada ocurre antes de su señal y que no se usa ninguna vela posterior al `exit_ts`.

## 9. Salidas

`medicion_2025_f520.json`, `trades_2025_f520.csv`, `REPORTE_MEDICION_2025_F520.md`, `VERIFICACION_MEDICION_2025_F520.txt`, `SHA256SUMS_MEDICION_2025_F520.txt` y tests en `tests/test_extension_measurement_2025.py`.
