# Valoración de rentabilidad — config viva del 8765 vs original establecida

**Fecha:** 2026-12-06 · **Estudio:** `8765-VS-ORIGINAL-20261206-01` · **Run:** `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z`

**Naturaleza:** simulación determinista sobre la serie histórica del kit, ejecutada una sola vez bajo cerradura one-shot. No se tocó el proceso del 8765, ni su config, ni su DB, ni el paquete v3.

## 1. Veredicto

**MEJOR EN NETO, PEOR EN RIESGO.** La config viva deja **+822.18 USD** (+124.8% sobre el neto original) frente a la original, con una esperanza **+3.23 USD/op** y un drawdown **+86.64 USD** (PF +0.04, +34 operaciones).

El diferencial de neto (+822.18 USD, +3.29 pp sobre capital) viene de +34 operaciones más: la esperanza solo cambia +3.23 USD/op. No es una ventaja de ejecución demostrada.

El IC95% bootstrap por bloques de la diferencia de esperanza es **[-109.41; +115.17] USD/op**: incluye cero, así que la diferencia **no es concluyente** con esta muestra.

Regla preregistrada: MEJOR EN NETO, PEOR EN RIESGO. No se promueve ningún cambio a la config viva.

## 2. Configuración viva fijada por hash

La config efectiva **no** se tomó de un archivo supuesto: se leyó de `GET /api/config` del proceso PID **16016** (arranque 2026-11-25T17:16:56), que sirve `engine.settings`.

| Evidencia | Valor |
|---|---|
| `GET /api/config` → `settings` (canónico) | `d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae` |
| Archivo vivo, SHA-256 de bytes | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Archivo vivo, canónico (objeto) | `d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae` |
| Copia del estudio, bytes | `04df7bfaabb650b577b9e9cfbfb5377f1ae7a7697ec28d9ca4ccaf461fb29d4f` |
| Copia del estudio, canónico | `d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae` |
| `settings` de la API == archivo vivo | **True** |
| Respuesta cruda `GET /api/config` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| `GET /api/status` | modo `paper`, estado `stopped` |
| Listener | `127.0.0.1:8765` |
| Evidencia de proceso | `logs/8765_20261206/PROCESS_EVIDENCE.json` (`e1a6dc628e3ec10bf239cf982574a9254961b6278bd24f8cb4bc24afde23b840`) |

La igualdad API==archivo se comprobó campo a campo; el canónico de la API, el del archivo vivo y el de la copia coinciden. La copia usada por el run es `configs/manual.json` (bytes distintos por indentación, mismo objeto).

## 3. Configuración original de referencia

| Artefacto | Ruta | SHA-256 |
|---|---|---|
| Original canónica (protocolo, feed raw) | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | `fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49` |
| Original efectiva ejecutada (feed adjusted) | `reports/cierre_mision_8765_vs_original_20261205/ORIGINAL_EFFECTIVE.json` | `7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a` |
| Copia del estudio | `research-kit/estudios/8765_vs_original_20261206/configs/original.json` | `7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a` |
| Lock del protocolo | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |

Parámetros canónicos: **5 contratos, SL 200 ticks, validez 150 min, retest 12 ticks, TP 3R, `or_mid`/`close`, `next_open`**. La copia ejecutada coincide con la canónica en `strategy`, `risk`, `execution`, `orb` y `smt`; solo difiere el `feed`, que se normaliza a la serie del kit en el run.

## 4. Diff parámetro a parámetro

Diff calculado sobre `Settings.model_dump()` (no sobre texto), 11 claves distintas:

| Clave | Viva | Original | ¿Se normaliza para medir? |
|---|---|---|---|
| `execution.fill_model` | signal_price | next_open | sí (normalizado en el run) |
| `feed.csv_path` | data/bars.csv | data/real/bars_mnq_nq_es_1m.csv | sí (normalizado en el run) |
| `feed.replay_speed` | 8 | 2.5 | sí (normalizado en el run) |
| `feed.series_mode` | adjusted | raw | sí (normalizado en el run) |
| `risk.max_contracts` | 8 | 5 | no |
| `risk.max_sl_ticks` | 300 | 200 | no |
| `strategy.entry_reference` | or_retracement | or_mid | no |
| `strategy.entry_trigger` | touch | close | no |
| `strategy.retest_tolerance_ticks` | 24 | 12 | no |
| `strategy.setup_validity_minutes` | 210 | 150 | no |
| `strategy.tp_rr` | 2 | 3 | no |

Las claves de `feed` y `execution.fill_model` se igualan en el run para que la comparación mida la estrategia y no la diferencia de feed/fill. Las de `strategy` y `risk` se dejan como están: son parte de lo que se compara.

## 5. Método ejecutado

- Dataset: `research-kit/Data_Hist_MNQ/bars_mnq_nq_es_1m_roll_adjusted.csv` (`1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f`), 1m roll-adjusted, 362 sesiones, 2025-01-10 → 2026-06-30.
- Ventanas: W1–W6 (54/61/63/63/60/61 sesiones), las mismas para todos los brazos.
- Motor: `server.backtest._simulate` + `prepare_dataset`, el mismo del paquete v3; identidad del código `5a325b956dda021899e5adc2ff8e814c05c0459dc65bfb37392f4ea5b787b436` (`compute_code_hash` sobre `server/` y `tests/`). El sello del estudio fija además `server_tree_sha256` = `7d9697c10221df81a9a1460e42ce7d2ff654face6598cd09ef1dbd6cb077f583`.
- Normalización: `next_open` en ambos brazos; costes nativos 0,62 USD/lado y 1 tick; capital 25.000 USD.
- Run único: claim `659a8007a598ba80f6b794f89ed4cfcd71a62e3ff40e7263de0a34f981161cfb`, sello `4bc1a1c1d025957ba42d2e9855e6273b435b86dfab4c5534d266705713863c27`, resultados `edc0aa6acde1e5ece9068615b65b14fa563c035e744eebc5d8a89459330c196a`.
- Agregación: ledger de las seis ventanas concatenado y métricas recalculadas con `compute_stats`; cada ventana se simuló con capital 25.000 USD (convención del repo).
- Costes: comisión = suma de `fees` del ledger; slippage = Σ cantidad × 2 lados × ticks × 0,25 × 2,0 (va embebido en el precio de fill, no es una medida independiente).

## 6. Métricas comparables

| Brazo | Ops | Neto USD | Retorno acumulado | DD máx USD | DD % | PF | Win % | Esperanza USD/op | Comisión | Slippage | Coste total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva 8765 8/300/210/24 TP2 or_retracement/touch | 72 | 1,481.12 | 5.92% | 2,054.46 | 7.79% | 1.17 | 47.2% | 20.57 | 262.88 | 212.00 | 474.88 |
| Original 5/200/150/12 TP3 or_mid/close | 38 | 658.94 | 2.64% | 1,967.82 | 7.14% | 1.13 | 31.6% | 17.34 | 178.56 | 144.00 | 322.56 |

Ablaciones (una clave por brazo, desde la viva):

| Brazo | Ops | Neto USD | DD USD | PF | Esperanza | Coste total |
|---|---:|---:|---:|---:|---:|---:|
| Viva + TP 3R | 72 | 3,510.16 | 1,756.52 | 1.38 | 48.75 | 483.84 |
| Viva + SL 200 ticks | 48 | 12.76 | 2,169.90 | 1.00 | 0.27 | 394.24 |
| Viva + validez 150 / retest 12 | 59 | -1,199.44 | 3,121.98 | 0.85 | -20.33 | 349.44 |
| Viva + or_mid/close | 72 | 116.56 | 2,546.54 | 1.01 | 1.62 | 573.44 |
| Viva + 5 contratos | 72 | 1,500.24 | 1,993.78 | 1.18 | 20.84 | 445.76 |
| Viva + min_stop_or_ratio 0.25 | 43 | 1,854.58 | 1,698.28 | 1.42 | 43.13 | 185.92 |

Esperanza con IC95% bootstrap por bloques (20 operaciones, 10.000 remuestreos):

| Brazo | Esperanza | IC95% |
|---|---:|---|
| Viva 8765 8/300/210/24 TP2 or_retracement/touch | 20.57 | [-26.90; +64.11] |
| Original 5/200/150/12 TP3 or_mid/close | 17.34 | [-89.35; +114.25] |
| **Diferencia (viva − original)** | **+3.23** | **[-109.41; +115.17]** |

Estrés de costes 2× (comisión 1,24/lado, slippage 2 ticks):

| Brazo | Neto | DD | PF | Esperanza |
|---|---:|---:|---:|---:|
| Viva + costes 2x | 1,014.24 | 2,284.92 | 1.11 | 14.09 |
| Original + costes 2x | 344.88 | 2,064.14 | 1.07 | 9.08 |

Con costes 2× la diferencia viva−original es **+669.36 USD**; el signo **mantiene** respecto al caso base.

## 7. Mejoras priorizadas por impacto medido

Hay 3 ablaciones con delta positivo; la mayor es **Viva + TP 3R** (+2,029.04 USD). Ninguna se aplica.

| Ablación | Parámetro | Δ neto vs viva | Δ DD | Δ esperanza | IC95% Δ esperanza | Riesgo |
|---|---|---:|---:|---:|---|---|
| Viva + TP 3R | `strategy.tp_rr`: 2 → 3 | +2,029.04 | -297.94 | +28.18 | [-49.03; +85.64] | requiere validación aparte |
| Viva + min_stop_or_ratio 0.25 | `risk.min_stop_or_ratio`: 0 → 0.25 | +373.46 | -356.18 | +22.56 | [-57.31; +91.22] | requiere validación aparte |
| Viva + 5 contratos | `risk.max_contracts`: 8 → 5 | +19.12 | -60.68 | +0.27 | [-66.53; +69.15] | bajo (cota de cola; no cambia la selección) |
| Viva + or_mid/close | `strategy.entry_reference`: or_retracement → or_mid, `strategy.entry_trigger`: touch → close | -1,364.56 | +492.08 | -18.95 | [-98.57; +53.25] | requiere validación aparte |
| Viva + SL 200 ticks | `risk.max_sl_ticks`: 300 → 200 | -1,468.36 | +115.44 | -20.30 | [-98.51; +39.30] | requiere validación aparte |
| Viva + validez 150 / retest 12 | `strategy.setup_validity_minutes`: 210 → 150, `strategy.retest_tolerance_ticks`: 24 → 12 | -2,680.56 | +1,067.52 | -40.90 | [-124.79; +7.36] | requiere validación aparte |

Lectura: las cifras son **in-sample** y con la misma serie; un delta positivo no es una promoción. `manual_c5` es la única de riesgo bajo (cota de cola que no cambia la selección); el resto exige ventana propia antes de tocarse. No se aplicó ninguna.

## 8. Límites y lo no determinable

- **1 minuto, no tick.** No se puede afirmar nada sobre la cola intrabar, el fill real ni la latencia.
- **Simulación, no paper.** El motor es el mismo, pero los fills son modelados (`next_open`).
- **La config viva declara `signal_price`.** Se normalizó a `next_open`; el efecto de `signal_price` no es medible sin tick y no se usa como ventaja.
- **In-sample.** W1–W6 no son forward; no hay holdout en este estudio.
- **Original nativa sobre serie raw.** No se ejecutó en su feed nativo para que la comparación fuera same-series; esa diferencia queda fuera de la medición.
- **Coste de slippage estimado desde la config** (2 lados), no medido contra quotes.
- **No determinable con lo disponible:** fills reales, latencia, tick de las salidas TP2 y persistencia fuera de muestra.

## 9. Reproducción y hashes

El run **no se puede repetir** por diseño (claim one-shot). La reproducción es verificar hashes y recalcular métricas desde los ledgers:

```bash
cd research-kit/estudios/8765_vs_original_20261206
sha256sum -c SHA256SUMS.txt
python ../../../scripts/analyze_kit_study_20261206.py
```

| Artefacto | Ruta | SHA-256 |
|---|---|---|
| Config viva (copia) | `research-kit/estudios/8765_vs_original_20261206/configs/manual.json` | `04df7bfaabb650b577b9e9cfbfb5377f1ae7a7697ec28d9ca4ccaf461fb29d4f` |
| Original (copia) | `research-kit/estudios/8765_vs_original_20261206/configs/original.json` | `7361f0fa02dc86366782aa26fd7b0de9d70a2aea66c180249919d405f21d5f3a` |
| Pre-registro | `research-kit/estudios/8765_vs_original_20261206/PREREG.md` | `f06be0ec1bf0510c9d856862ab2b8776696247a83eb5c1b5ace75741660082b1` |
| Sello del estudio | `research-kit/estudios/8765_vs_original_20261206/SEAL.json` | `4bc1a1c1d025957ba42d2e9855e6273b435b86dfab4c5534d266705713863c27` |
| Manifiesto | `research-kit/estudios/8765_vs_original_20261206/SHA256SUMS.txt` | `3198961c4ad575030f9b6d284ee15e207d17d741d045e36e064a9a064a753e54` |
| Sello de insumo | `research-kit/estudios/8765_vs_original_20261206/INPUT_SEAL.json` | `15d474ea4cc8b8b979f13b0bb41cc3ed109e00bf3974c2b5974a56e0dcb210ce` |
| Claim | `research-kit/estudios/8765_vs_original_20261206/RUN_CLAIM.json` | `659a8007a598ba80f6b794f89ed4cfcd71a62e3ff40e7263de0a34f981161cfb` |
| Run seal | `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z/RUN_SEAL.json` | `a026bd5581d027b002349b29370c9340bda68e399b5621263115bd562e790b7a` |
| Resultados | `research-kit/estudios/8765_vs_original_20261206/runs/20261206T204301Z/RESULTS.json` | `edc0aa6acde1e5ece9068615b65b14fa563c035e744eebc5d8a89459330c196a` |
| Dataset | `research-kit/Data_Hist_MNQ/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |
| API config (crudo) | `logs/8765_20261206/api_config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| Evidencia de proceso | `logs/8765_20261206/PROCESS_EVIDENCE.json` | `e1a6dc628e3ec10bf239cf982574a9254961b6278bd24f8cb4bc24afde23b840` |

## 10. Estado del proyecto

- Manifiesto v3: **30/30 OK**.
- Parche de revisión: `641fe7a20fc7666779068b341743bab0a449dd04285a4ea17d1c934d534a5f31` (sin cambios).
- 8765: PID **16016**, listener `127.0.0.1:8765` (True).
- Test del kit: **21/21 OK**.

Ninguna mejora se aplicó a la config viva. No se modificó el paquete v3 ni el proceso del 8765.
