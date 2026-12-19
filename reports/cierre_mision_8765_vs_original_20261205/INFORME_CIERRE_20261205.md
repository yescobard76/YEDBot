# Cierre de misión — config viva del 8765 vs original canónica

**Generado:** 2026-12-05T05:33:38.278874+00:00  
**Alcance:** W1-W6, 362 sesiones, 2025-01-10 09:00 .. 2026-06-30 15:59; holdout desde 2026-07-01 **no usado**.  
**Naturaleza:** backtest in-sample con el mismo feed y el mismo fill para ambos brazos.

## 1. Procedencia de cada configuración

| Brazo | Fuente | SHA-256 |
|---|---|---|
| Viva (disco) | `profiles\live_8765\config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Viva (API) | `GET http://127.0.0.1:8765/api/config` | igual al disco: **True** |
| Original (base) | `profiles\backtest_real\config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| Original (lock) | `docs\protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| Original efectiva | `reports\cierre_mision_8765_vs_original_20261205\ORIGINAL_EFFECTIVE.json` | `7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a` |
| Viva efectiva | `reports\cierre_mision_8765_vs_original_20261205\LIVE_EFFECTIVE.json` | `8281de971369cad039f6ebe918b5c96b91cfe1c4fb2335e7bf15a18f7dca2837` |

La original **no** es `profiles/backtest_real/config.json` sin patch: ese archivo conserva 210/24. La original efectiva aplica 150/12 y conserva 5 contratos, stop 200, TP 3R, `or_mid`/`close`.

## 2. Diferencias efectivas

| Clave | Viva | Original |
|---|---:|---:|
| `feed.replay_speed` | `8.0` | `4.5` |
| `risk.max_contracts` | `8` | `5` |
| `risk.max_sl_ticks` | `300` | `200` |
| `strategy.entry_reference` | `or_retracement` | `or_mid` |
| `strategy.entry_trigger` | `touch` | `close` |
| `strategy.retest_tolerance_ticks` | `24` | `12` |
| `strategy.setup_validity_minutes` | `210` | `150` |
| `strategy.tp_rr` | `2.0` | `3.0` |

`execution.fill_model` se neutraliza a `next_open` en ambos brazos; `feed.csv_path`/`series_mode` se igualan al mismo `data/bars.csv` adjusted.

## 3. Resultados medidos

| Brazo | Ops | Neto USD | PF | DD USD | DD % | %Win | Expectancy | Fees | Peor racha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 38 | 661.44 | 1.13 | 1,967.82 | 7.14% | 31.58% | 17.41 | 178.56 | 10 |
| Viva | 72 | 1,481.62 | 1.17 | 2,054.46 | 7.78% | 47.22% | 20.58 | 262.88 | 6 |

**Δ viva − original:** ops +34; neto **820.18 USD**; PF +0.04; DD 86.64 USD (positivo = peor); %win +15.64 pp; expectancy 3.17 USD.

## 4. Por ventana

| Ventana | Ses. | Orig ops | Orig neto | Orig DD | Viva ops | Viva neto | Viva DD | Δ neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 8 | 364.82 | 619.42 | 19 | 359.88 | 1,391.80 | -4.94 |
| W2 | 61 | 4 | 268.40 | 378.88 | 8 | 71.48 | 673.56 | -196.92 |
| W3 | 63 | 9 | -110.46 | 1,084.80 | 18 | -883.72 | 1,816.06 | -773.26 |
| W4 | 63 | 4 | 2,034.12 | 0.00 | 10 | 2,601.98 | 120.96 | 567.86 |
| W5 | 60 | 5 | -1,036.52 | 1,036.52 | 5 | -376.06 | 515.62 | 660.46 |
| W6 | 61 | 8 | -858.92 | 931.30 | 12 | -291.94 | 787.36 | 566.98 |

## 5. Qué está medido, qué es supuesto y qué no se puede calcular

**Medido:** neto, PF, DD, win rate, expectancy, fees y trades de ambos brazos; delta agregado y por ventana. Incluye slippage de 1 tick por lado y comisión de 0.62 USD/contrato/lado.

**Supuesto:** mismo fill `next_open` para ambos (neutraliza el `signal_price` nativo de la viva); mismo feed `data/bars.csv` adjusted; sin impacto, cola, fills parciales ni latencia; cada ventana reinicia capital.

**No calculable con estos datos:** P&L ejecutado real (requiere audit tick/quote), forward (H1 sellado), significancia (bootstrap previo p=0.73/0.74, no re-ejecutado), impacto de mercado y capacidad. El carry delta-neutral es otra línea y su pata de funding no es parte de este P&L.

## 6. Lectura

La viva gana **820.18 USD** en el punto estimado, pero paga **86.64 USD** más de DD y la diferencia no es concluyente. La ventaja viene de cobertura/frecuencia, no de mejor ejecución en las señales comunes. No hay base para cambiar el 8765.

## 7. Aislamiento

- Config viva antes/después: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` / `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- 8765 consultado solo con `GET /api/config`; sin órdenes, sin reinicio, sin DB.
- M2 sigue detenido bajo A4; línea 0,22 cerrada; holdout intacto.

Resultados completos: `reports\cierre_mision_8765_vs_original_20261205\RESULTADOS_20261205.json`.
