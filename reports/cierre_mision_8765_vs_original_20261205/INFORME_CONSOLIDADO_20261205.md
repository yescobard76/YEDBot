# Cierre de misión — rentabilidad de la config viva del 8765 frente a la original

**Fecha:** 2026-12-05
**Objeto:** config MANUAL que corre en `127.0.0.1:8765` (PID 16016, config viva
`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`) frente a la
config original establecida.
**Naturaleza:** backtest in-sample con el mismo feed y el mismo fill para ambos
brazos. Holdout H1 (desde 2026-07-01) **no usado**. Sin forward, sin órdenes,
sin reinicio, sin DB, sin commits.

---

## 0. Respuesta corta

1. **La viva es mejor en el punto estimado:** 72 ops y **+1.481,62 USD** frente a
   38 ops y **+661,44 USD** de la original. Δ neto **+820,18 USD (+124,0 %)**;
   PF 1,17 vs 1,13; %win 47,22 vs 31,58.
2. **Pero empeora el riesgo:** DD máximo **2.054,46 vs 1.967,82 USD**
   (+86,64; 7,78 % vs 7,14 %), y usa hasta 8 contratos (7 ops >5) frente al
   máximo de 5 de la original.
3. **La diferencia no es concluyente:** el bootstrap previo sobre el mismo
   ledger da p=0,7266/0,7354 e IC95 % que incluye cero. La ventaja viene de
   cobertura/frecuencia, no de mejor ejecución en las señales comunes.
4. **Ambos brazos dependen de W4:** neto ex-W4 negativo en los dos (−1.120,36
   viva; −1.372,68 original). No hay base para cambiar el 8765.
5. **Mejoras:** las tres palancas de rentabilidad medidas (retroceso 0,33,
   TP3, filtro 0,25) son in-sample y de riesgo medio/alto; **ninguna es de bajo
   riesgo**. La única de bajo riesgo es bajar `max_contracts` 8→5, que es
   neutra en neto (+18,62) y reduce DD (−60,68), no aumenta rentabilidad.

---

## 1. Qué es cada configuración y de dónde sale

| Brazo | Definición | Fuente | SHA-256 |
|---|---|---|---|
| **Viva (disco)** | 8 contratos / SL 300 / validez 210 / retest 24 / TP 2R / `or_retracement` 0,382 + `touch` / `signal_price` | `profiles/live_8765/config.json` | `1b981d24…f81c` |
| **Viva (API)** | mismos settings que el proceso | `GET http://127.0.0.1:8765/api/config` (200, 26,8 ms, 2026-12-05T05:24:05Z) | idéntica al disco: **sí** |
| **Original (base)** | archivo base, **no** es la original por sí solo: conserva 210/24 | `profiles/backtest_real/config.json` | `8fd7cfa2…df4f` |
| **Original (lock)** | 5 contratos / SL 200 / validez 150 / retest 12 / TP 3R / `or_mid` + `close` / `next_open` | `docs/protocolo_backtest.lock.json` | `55d89872…353c` |
| **Original efectiva** | base + patch 150/12, TP3, `or_mid`/`close`, 5/200 | `ORIGINAL_EFFECTIVE.json` | `7361f0fa…5f3a` |
| **Viva efectiva** | viva + `next_open` para el ledger común | `LIVE_EFFECTIVE.json` | `8281de97…2837` |
| **Feed** | `data/bars.csv`, adjusted | `data/bars.csv` | `1cc455e9…0f8a` |
| **Dataset base** | usado por el harness para preparar W1–W6 | `data/config.json` | `9bf4f9c7…479f` |

La original **no** se lee de un archivo ya materializado: es
`profiles/backtest_real/config.json` + `ORIGINAL_FREQUENCY_PATCH`
(`reports/backtest/_manual_common.py:44-45`), que fija 150/12 y deja 5/200,
TP3, `or_mid`/`close`, `next_open`. El lock canónico (`55d898…`) codifica los
mismos valores económicos y sirve de referencia. Sin el patch, el archivo base
tiene 210/24 y **no** es la original.

**No hay obstáculo de legibilidad:** la API respondió 200 y su config efectiva
coincide exactamente con el archivo en disco (`live_api_equals_disk: true`).

## 2. Diff económico real

| Clave | Viva | Original | ¿Cuenta? |
|---|---:|---:|---|
| `strategy.setup_validity_minutes` | 210 | 150 | Sí |
| `strategy.retest_tolerance_ticks` | 24 | 12 | Sí |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | Sí |
| `strategy.entry_trigger` | `touch` | `close` | Sí |
| `strategy.tp_rr` | 2,0 | 3,0 | Sí |
| `risk.max_contracts` | 8 | 5 | Sí |
| `risk.max_sl_ticks` | 300 | 200 | Sí |
| `execution.fill_model` | `signal_price` | `next_open` | **Neutralizado**: `next_open` en ambos |
| `feed.replay_speed` | 8,0 | 4,5 | Inerte (no cambia la secuencia) |

`feed.csv_path`/`series_mode` se igualan a `data/bars.csv` adjusted. Son **7
claves económicas** de estrategia/riesgo; el resto es igual o inactivo.

## 3. Método reproducible

- Script: `scripts/evaluar_viva_vs_original_20261205.py`.
- Comando: `python scripts/evaluar_viva_vs_original_20261205.py --workers 0`.
- Ventanas: W1–W6, **362 sesiones**, 2025-01-10 09:00 → 2026-06-30 15:59.
- Holdout: H1 desde **2026-07-01**, no leído (`holdout_used: false`).
- Feed común: `data/bars.csv`, `series_mode=adjusted`.
- Fill común: `next_open` en ambos brazos.
- Costes del motor: slippage 1 tick por lado y comisión 0.62 USD/contrato/lado.
- Capital: 25.000 USD al inicio de cada ventana; el agregado concatena trades.
- Motor: el harness existente (`_manual_common._run_window`), sin cambios.

La corrida se hizo secuencial (`--workers 0`) porque el equipo tenía ~0,5 GB de
RAM libre; un pool de 6 procesos falló con `BrokenProcessPool` antes de
producir resultados. El modo secuencial usa un solo dataset en memoria. No se
tocó el proceso 8765 ni la DB.

**Salida:** `RESULTADOS_20261205.json` (métricas, ventanas, procedencia) y
`INFORME_CIERRE_20261205.md` (volcado del script).

## 4. Resultados medidos

| Brazo | Ops | Neto USD | PF | DD USD | DD % | %Win | Expectancy | Fees | Peor racha | Máx qty |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 5/200/150/12 TP3 | 38 | 661,44 | 1,13 | 1.967,82 | 7,14 % | 31,58 % | 17,41 | 178,56 | 10 | 5 |
| Viva 8/300/210/24 TP2 | 72 | 1.481,62 | 1,17 | 2.054,46 | 7,78 % | 47,22 % | 20,58 | 262,88 | 6 | 8 |

**Δ viva − original:** ops **+34**; neto **+820,18 USD (+124,0 %)**; PF **+0,04**;
DD **+86,64 USD** (positivo = peor); %win **+15,64 pp**; expectancy **+3,17 USD**;
fees **+84,32 USD**. La viva tiene **7 ops con qty >5**; la original, 0.

### Por ventana

| Ventana | Ses. | Orig ops | Orig neto | Orig DD | Viva ops | Viva neto | Viva DD | Δ neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 8 | 364,82 | 619,42 | 19 | 359,88 | 1.391,80 | −4,94 |
| W2 | 61 | 4 | 268,40 | 378,88 | 8 | 71,48 | 673,56 | −196,92 |
| W3 | 63 | 9 | −110,46 | 1.084,80 | 18 | −883,72 | 1.816,06 | −773,26 |
| W4 | 63 | 4 | 2.034,12 | 0,00 | 10 | 2.601,98 | 120,96 | +567,86 |
| W5 | 60 | 5 | −1.036,52 | 1.036,52 | 5 | −376,06 | 515,62 | +660,46 |
| W6 | 61 | 8 | −858,92 | 931,30 | 12 | −291,94 | 787,36 | +566,98 |

La viva gana en 3 de 6 ventanas. W3 es la peor; W4–W6 concentran la ventaja.

## 5. Lectura

- **Punto estimado:** +820,18 USD a favor de la viva, +124,0 % sobre el neto
  original. Pero el neto ex-W4 es **−1.120,36** (viva) y **−1.372,68**
  (original): ambos dependen de W4 (175,62 % y 307,53 % del neto,
  respectivamente).
- **Riesgo:** la viva paga +86,64 USD más de DD absoluto y duplica la
  exposición máxima (8 vs 5 contratos). El %win y la peor racha sí mejoran
  (47,22 % vs 31,58 %; 6 vs 10).
- **Significancia:** el bootstrap previo sobre el mismo ledger (semillas
  20250102 y 20261121) da p=0,7266 y p=0,7354, IC95 % que incluye cero. No se
  re-ejecutó en esta corrida; las métricas agregadas y por ventana coinciden
  con las del reporte previo.
- **Origen de la ventaja:** en las 32 señales comunes la original gana
  +2.019,18 y la viva pierde −661,56 (Δ −2.680,74); el agregado positivo sale
  de las señales no comunes (+3.500,92). Es **cobertura/frecuencia**, no mejor
  ejecución.
- **Decisión:** no cambiar el 8765 con esta evidencia. Cualquier mejora va a
  forward pre-registrado; no se promociona nada.

## 6. Medido, supuesto y no calculable

**Medido con el harness**
- Neto, PF, DD, %win, expectancy, fees y trades de ambos brazos.
- Δ agregado y por ventana.
- Incluye slippage de 1 tick por lado y comisión de 0.62 USD/contrato/lado.

**Supuesto**
- Mismo fill `next_open` en ambos: neutraliza el `signal_price` nativo de la
  viva.
- Mismo feed `data/bars.csv` adjusted: neutraliza el raw del lock original.
- Sin impacto de mercado, cola, fills parciales ni latencia.
- Cada ventana reinicia capital a 25.000 USD; el DD agregado es de la curva
  concatenada, no de una curva continua con sizing arrastrado.

**No calculable con estos datos**
- **P&L ejecutado real:** requiere audit tick/quote. La lectura nativa de la
  viva con `signal_price` (+4.550,66 según el reporte previo) incluye 9
  no-fills y no es comparable con el `next_open` común.
- **Forward:** H1 (desde 2026-07-01) está sellado; no se usó.
- **Significancia:** solo se cita el bootstrap previo; no se recalculó aquí.
- **Impacto de mercado/capacidad:** no modelado.
- **Carry delta-neutral:** es otra línea; su pata de funding no forma parte de
  este P&L y no se mezcla con estas cifras.

## 7. Mejoras priorizadas por rentabilidad esperada

Todas las cifras de esta tabla son **ablaciones same-feed in-sample previas**,
no forward. La evidencia primaria está en
`reports/rentabilidad_8765_vs_original_20261204/INFORME.md` §7 y
`reports/reconciliacion_riesgo_comunes_20261205/RUN_M2_SIZING_20261205.json`.

| # | Cambio | Parámetro | Impacto esperado en neto | Evidencia | Riesgo | ¿Bajo riesgo? |
|---:|---|---|---:|---|---|---|
| 1 | Retroceso de entrada 0,382 → **0,33** | `strategy.or_retracement_pct` | **+4.948,30** (6.429,92 vs 1.481,62); PF 1,96; DD 1.438,12 (−616,34) | Ablación same-feed 72 ops; 7/72 no-fills; W3 sigue −804,48 | Sobreajuste alto; depende del audit de fills | **No** |
| 2 | TP 2R → **3R** | `strategy.tp_rr` | **+2.036,54** (3.518,16); PF 1,38; DD 1.756,52 (−297,94) | Ablación same-feed 72 ops; %win baja a 44,44; W3 empeora | Medio: cambia la distribución de salidas; el absoluto depende de fills | **No** (medio) |
| 3 | Filtro `min_stop_or_ratio = 0,25` | `risk.min_stop_or_ratio` | **+1.730,42** vs P2 (4.202,20 vs 2.471,78); DD −1.358,08; 46→17 ops | Probado sobre P2 10/200, **no** sobre la viva 8/300; corta 63 % de ops | Alto: concentra y no está validado en la viva | **No** |
| 4 | Bajar tamaño máximo 8 → **5** | `risk.max_contracts` | **+18,62** (casi neutro); DD −60,68; PF +0,01 | Ablación raw sobre la viva; 72 ops | Bajo: solo reduce exposición | **Sí** (riesgo, no retorno) |
| 5 | Stop máximo 300 → 200 | `risk.max_sl_ticks` | **−1.468,36** (13,26); DD +115,44; corta 24 ops | Ablación same-feed; no adoptar | Alto | No |
| 6 | Frecuencia 210/24 → 150/12 | `setup_validity_minutes`, `retest_tolerance_ticks` | **−2.515,36** (−1.033,74); DD +693,56; 58 ops | Archivado `viva_validity150`; no adoptar | Alto | No |
| 7 | Entrada `or_mid`/`close` | `entry_reference`, `entry_trigger` | **−1.363,56** (118,06); DD +492,08 | Archivado `viva_entry_orig`; no adoptar | Alto | No |
| 8 | Sizing al fill (M2) | `risk.size_at_fill=true` | **+745,30** (M2 2.894,92 vs C0 2.149,62); DD −266,84 | `RUN_M2_SIZING_20261205.json`; E4 falla 1,038 % / 4 ops >1 % | **Bloqueada bajo A4**; no adoptar sin pre-registro nuevo | No |

**Lectura de la lista:** las tres primeras son las únicas palancas de
rentabilidad con efecto medido, y **ninguna es de bajo riesgo**. La única de
bajo riesgo es la #4, que no mejora la rentabilidad: reduce el tamaño máximo y
el DD. Las #5–#7 están descartadas por pérdida de neto. M2 queda detenido bajo
A4 y no se reabre.

## 8. Aislamiento y verificación final (solo lectura)

- **8765:** PID **16016** vivo, escuchando en `127.0.0.1:8765`; consultado solo
  con `GET /api/config` (200). Sin órdenes, sin reinicio, sin DB.
- **Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`
  antes y después de la corrida.
- **M2:** detenido bajo A4; E4 falla (1,038 % sobre capital inicial, 4 ops >1 %);
  `SHA256SUMS` de M2 verifica **27/27**.
- **Línea 0,22:** cerrada por `CLOSED_ECONOMIC_NEGATIVE +
  RECONSTRUCTION_NOT_EXECUTED_V4` y NO-GO OOS; no se creó ni ejecutó nada de
  esa línea en esta corrida.
- **DB:** `profiles/live_8765/yedbot.db` y su WAL conservan mtime 2026-11-26;
  `data/yedbot.db`, 2026-11-23. No se abrió ni escribió.
- **Holdout:** el alcance termina el 2026-06-30; H1 (2026-07-01+) no se leyó.
- **JSON congelados:** M2 27/27 y carry 14/14 verifican; no se modificaron.
- **Git:** HEAD `58beff9` sin cambios; los archivos nuevos están sin trackear;
  no se ejecutó ningún commit.

## 9. Reproducción

```bash
python scripts/evaluar_viva_vs_original_20261205.py --workers 0
sha256sum -c reports/cierre_mision_8765_vs_original_20261205/SHA256SUMS
```

El script acepta `--workers N` para un pool; se usó `0` (secuencial) por la RAM
libre. La corrida es determinista con el mismo feed, configs y motor.

## 10. Archivos del cierre

- `scripts/evaluar_viva_vs_original_20261205.py`
- `reports/cierre_mision_8765_vs_original_20261205/LIVE_EFFECTIVE.json`
- `reports/cierre_mision_8765_vs_original_20261205/ORIGINAL_EFFECTIVE.json`
- `reports/cierre_mision_8765_vs_original_20261205/RESULTADOS_20261205.json`
- `reports/cierre_mision_8765_vs_original_20261205/INFORME_CIERRE_20261205.md`
- `reports/cierre_mision_8765_vs_original_20261205/INFORME_CONSOLIDADO_20261205.md`
- `reports/cierre_mision_8765_vs_original_20261205/run_sequential.log`
- `reports/cierre_mision_8765_vs_original_20261205/SHA256SUMS`
