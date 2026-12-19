# Auditoría de fills `retr30` / `tp30` y ranking `next_open + no-fill`

**Fecha:** 2026-11-28T21:42:34+00:00  
**Estado:** solo lectura; forward no ejecutado; no se tocaron `8765`, config, DB ni H1.

## 1. Respuesta corta

- **`retr30` (R): 4/68 no ejecutables (5,88 %).** Aportan +1.090,14 de P&L `next_open`; al excluirlos quedan **64 ops, neto +3.200,96, PF 1.4978, DD 1.913,68, OOS +610,04**.
- **`tp30` (T): 7/72 no ejecutables (9,72 %).** Aportan +2.872,54; al excluirlos quedan **65 ops, neto +645,62, PF 1.0704, DD 2.487,12, OOS -1.130,34**.
- **La viva `next_open` (contrafactual):** 9/72 no ejecutables; su neto pasa de +1.481,62 a **-806,24**. El baseline `next_open` de la viva estaba inflado por esos 9 trades.
- **Original `next_open`:** 1/38 no ejecutables (-8,70); neto ajustado **+670,14**.
- **`retr30_tp30`:** 3/68 no ejecutables; neto ajustado +2.917,78. Se muestra solo como diagnóstico: la combinación está **prohibida** por el pre-registro shadow.

## 2. Método exacto

Se replicó `fill_audit_8765_20261126.py`:

- `level = meta.signal_entry`;
- largo llena si `low <= level`; corto si `high >= level`;
- primero en la vela de `entry_ts`; si no, en `entry_ts+60 ... exit_ts+60`;
- `never_fillable_before_exit` = nunca toca el nivel en esa ventana.

**`next_open + no-fill`**: se conserva el P&L `next_open` de todos los trades ejecutables (`fillable_at_fill_bar` y `fillable_later`) y se **elimina** el trade si es `never_fillable_before_exit`. No se re-simula el fill, no se cambia el precio de entrada y no se añaden operaciones. Es una corrección conservadora del ranking, no un backtest nuevo.

La etiqueta **no ejecutable** es la de la auditoría: el nivel de señal no se tocó en la ventana; no afirma que un market order a `next_open` no pudiera llenarse. Es el mismo criterio con el que se detectaron los 9 fills fantasma de la viva.

La serie usada es `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv`, la misma de la auditoría viva; cubre 2025-01-10 → 2026-06-30, sin H1.

## 3. Calibración contra la viva

La regla reproduce exactamente los grupos publicados de la viva (72 ops):

| Grupo | Trades | Neto `next_open` |
|---|---:|---:|
| `fillable_at_fill_bar` | 49 | +286,58 |
| `fillable_later` | 14 | -1.092,82 |
| `never_fillable_before_exit` | 9 | +2.287,86 |

Coincidencia: **49/14/9** y netos **286,58 / -1.092,82 / 2.287,86**; `matches_existing_fill_audit = true`.

## 4. No ejecutables en R y T

| Brazo | Ops | No ejecutables | % | P&L no-fill | Neto `next_open` | Neto ex no-fill |
|---|---:|---:|---:|---:|---:|---:|
| R · `retr30` | 68 | **4** | 5,88 % | +1.090,14 | +4.291,10 | **+3.200,96** |
| T · `tp30` | 72 | **7** | 9,72 % | +2.872,54 | +3.518,16 | **+645,62** |
| Viva `next_open` | 72 | **9** | 12,50 % | +2.287,86 | +1.481,62 | **-806,24** |
| Original `next_open` | 38 | **1** | 2,63 % | -8,70 | +661,44 | **+670,14** |

Detalle de los trades eliminados:

| Brazo | Señal | Lado | P&L | Ventana | Salida |
|---|---|---|---:|---|---|
| R | `2025-01-24-short-1737731700` | short | +368,52 | W1 | take_profit |
| R | `2025-02-13-long-1739459700` | long | +393,80 | W1 | take_profit |
| R | `2025-08-08-long-1754662500` | long | -5,22 | W3 | take_profit |
| R | `2025-09-23-short-1758643200` | short | +333,04 | W3 | take_profit |
| T | `2025-01-24-short-1737731700` | short | +564,52 | W1 | take_profit |
| T | `2025-02-13-long-1739459700` | long | +446,08 | W1 | take_profit |
| T | `2025-06-24-long-1750775400` | long | +284,52 | W2 | session_close |
| T | `2025-08-26-long-1756217700` | long | +446,08 | W3 | take_profit |
| T | `2026-04-16-long-1776351600` | long | +625,04 | W6 | take_profit |
| T | `2026-05-14-long-1778769000` | long | +265,52 | W6 | session_close |
| T | `2026-05-26-long-1779804000` | long | +240,78 | W6 | take_profit |

En R, 3 de los 4 no-fill son ganadores y uno es una pérdida mínima de -5,22; los 4 caen en 2025, por eso el OOS de R no cambia. En T los 7 son ganadores y 3 caen en W6, por eso el OOS ajustado pasa de +1,00 a negativo.

## 5. Ranking reordenado

Regla: ordenar por **neto `next_open` después de eliminar `never_fillable_before_exit`**. `#` es el orden completo; `Antes` es el puesto del ranking previo. `Δ orig.` compara con el original ajustado (+670,14), no con la viva sin corregir.

| # | Antes | Candidato | No-fill | Ops | Neto | PF | DD | OOS | Δ orig. | Estado previo |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 2 | `next_open_retr25` | 6 (8,70 %) | 63 | +4.012,30 | 1.6802 | 1.876,02 | -478,82 | +3.342,16 | descartada |
| 2 | 3 | `next_open_retr30` | 4 (5,88 %) | 64 | +3.200,96 | 1.4978 | 1.913,68 | +610,04 | +2.530,82 | candidata no adoptada |
| 3 | 4 | `next_open_retr30_tp30` ⛔ | 3 (4,41 %) | 65 | +2.917,78 | 1.3974 | 2.786,24 | +613,54 | +2.247,64 | PROHIBIDA por pre-registro |
| 4 | 1 | `next_open_retr35` | 10 (13,70 %) | 63 | +2.524,92 | 1.3635 | 1.775,90 | -566,44 | +1.854,78 | descartada |
| 5 | 6 | `next_open_retr30_risk080` | 4 (5,88 %) | 64 | +2.087,34 | 1.4237 | 1.202,52 | -91,04 | +1.417,20 | descartada |
| 6 | 20 | `limit60` | 0 | 63 | +1.143,50 | 1.1573 | 1.811,44 | -880,34 | +473,36 | descartada |
| 7 | 22 | `limit30` | 0 | 53 | +898,02 | 1.1416 | 1.398,50 | -764,12 | +227,88 | descartada |
| 8 | 8 | `next_open_maxwidth_06` † | 7 (13,46 %) | 45 | +868,44 | 1.1564 | 2.102,44 | -1.456,30 | +198,30 | post-hoc; descartada |
| 9 | 10 | `next_open_minstop_025` | 3 (6,98 %) | 40 | +834,02 | 1.1876 | 1.698,28 | -681,66 | +163,88 | descartada |
| 10 | 5 | `next_open_tp30` | 7 (9,72 %) | 65 | +645,62 | 1.0704 | 2.487,12 | -1.130,34 | -24,52 | descartada |
| 11 | 26 | `limit30_risk070` | 0 | 53 | +549,26 | 1.13 | 928,64 | -548,74 | -120,88 | descartada |
| 12 | 27 | `limit30_risk060_minstop025` | 0 | 33 | +499,64 | 1.2329 | 629,94 | -368,18 | -170,50 | descartada |
| 13 | 29 | `limit15` | 0 | 47 | +350,08 | 1.0608 | 1.908,40 | -374,18 | -320,06 | descartada |
| 14 | 30 | `limit30_risk060` | 0 | 53 | +304,38 | 1.0797 | 912,12 | -469,76 | -365,76 | descartada |
| 15 | 32 | `limit30_risk060_timestop60` | 0 | 53 | +95,38 | 1.0317 | 805,62 | -340,76 | -574,76 | descartada |
| 16 | 7 | `next_open_tp25` | 7 (9,72 %) | 65 | +3,86 | 1.0004 | 2.369,12 | -1.307,34 | -666,28 | descartada |
| 17 | 17 | `next_open_risk060_tp25` | 7 (9,72 %) | 65 | -106,46 | 0.9792 | 1.371,72 | -761,50 | -776,60 | descartada |
| 18 | 11 | `next_open_retest16` | 9 (12,16 %) | 65 | -317,90 | 0.9638 | 2.553,82 | -1.566,32 | -988,04 | descartada |
| 19 | 9 | `next_open_slbuf2` | 10 (13,89 %) | 62 | -369,00 | 0.9562 | 2.594,84 | -1.162,88 | -1.039,14 | descartada |
| 20 | 24 | `next_open_risk060` | 9 (12,50 %) | 63 | -409,50 | 0.9178 | 1.444,50 | -874,50 | -1.079,64 | descartada |
| 21 | 19 | `next_open_risk080` | 9 (12,50 %) | 63 | -422,60 | 0.938 | 1.981,30 | -1.265,42 | -1.092,74 | descartada |
| 22 | 21 | `next_open_excl_1200_1400` | 4 (10,00 %) | 36 | -475,88 | 0.9055 | 1.863,04 | -812,60 | -1.146,02 | descartada |
| 23 | 23 | `next_open_risk070` | 9 (12,50 %) | 63 | -535,82 | 0.9081 | 1.690,64 | -992,72 | -1.205,96 | descartada |
| 24 | 15 | `next_open_mc6` | 9 (12,50 %) | 63 | -733,76 | 0.9155 | 2.603,88 | -1.455,84 | -1.403,90 | descartada |
| 25 | 13 | `next_open_sl250` | 9 (15,00 %) | 51 | -754,12 | 0.9039 | 2.438,92 | -1.290,88 | -1.424,26 | descartada |
| 26 | 14 | `next_open_mc7` | 9 (12,50 %) | 63 | -770,00 | 0.9117 | 2.640,12 | -1.455,84 | -1.440,14 | descartada |
| 27 | 12 | `next_open_slbuf6` | 9 (12,68 %) | 62 | -818,76 | 0.9068 | 2.634,62 | -1.463,84 | -1.488,90 | descartada |
| 28 | 16 | `next_open_maxwidth_10` | 9 (12,86 %) | 61 | -998,30 | 0.8845 | 2.984,64 | -1.339,62 | -1.668,44 | descartada |
| 29 | 18 | `next_open_timestop120` | 9 (12,50 %) | 63 | -1.001,24 | 0.8695 | 2.298,34 | -1.455,84 | -1.671,38 | descartada |
| 30 | 28 | `next_open_timestop60` | 10 (13,89 %) | 62 | -1.328,02 | 0.7917 | 2.009,84 | -1.326,84 | -1.998,16 | descartada |
| 31 | 25 | `next_open_timestop30` | 11 (15,28 %) | 61 | -1.461,08 | 0.716 | 2.163,08 | -448,84 | -2.131,22 | descartada |
| 32 | 31 | `next_open_smt_off` | 6 (7,59 %) | 73 | -1.658,10 | 0.8466 | 3.725,86 | -1.586,22 | -2.328,24 | descartada |
| 33 | 33 | `next_open_valid150` | 4 (6,90 %) | 54 | -2.106,58 | 0.7338 | 3.438,06 | -2.053,42 | -2.776,72 | descartada |

⛔ combinación prohibida por el pre-registro shadow (no es candidata). † variante post-hoc (`maxwidth_06`), fuera del ranking pre-registrado.

### Top 5 elegible (sin la combinación prohibida)

| # | Candidato | No-fill | Ops | Neto | PF | DD | OOS |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `next_open_retr25` | 6/69 | 63 | +4.012,30 | 1.6802 | 1.876,02 | -478,82 |
| 2 | `next_open_retr30` | 4/68 | 64 | +3.200,96 | 1.4978 | 1.913,68 | +610,04 |
| 3 | `next_open_retr35` | 10/73 | 63 | +2.524,92 | 1.3635 | 1.775,90 | -566,44 |
| 4 | `next_open_retr30_risk080` | 4/68 | 64 | +2.087,34 | 1.4237 | 1.202,52 | -91,04 |
| 5 | `limit60` | 0/63 | 63 | +1.143,50 | 1.1573 | 1.811,44 | -880,34 |

## 6. Lectura

- El ajuste **no cambia** la conclusión de significancia: `retr30` sigue con p=0,1396 y el IC95 incluye cero; no se recalcularon bootstrap ni gates. El ranking es descriptivo.
- `retr30` es el único del top-5 elegible con OOS positivo y DD < 2.000 después del ajuste; `retr25` y `retr35` caen por OOS negativo, y `retr30_risk080` también tiene OOS negativo.
- `tp30` cae del 5.º al 10.º puesto y queda **por debajo del original ajustado**: su ventaja dependía casi por completo de 7 trades que el nivel de señal nunca tocó.
- El contrafactual `next_open` de la viva queda negativo después de quitar los 9 no-fill. Eso no demuestra que la viva pierda en real —es una auditoría de fills, no un P&L de broker—, pero sí invalida usar ese baseline sin corregir para comparar candidatos.

## 7. Límites

- La auditoría es de **nivel tocado**, no de cola de ejecución ni de fills reales; no modela slippage adicional.
- `fillable_later` se conserva: el nivel se tocó después, aunque el modelo `next_open` entre antes.
- El P&L de los conservados es el del harness `next_open`; no se re-simuló nada.
- No se aplicó ningún gate nuevo ni se cambió el pre-registro; M2 y la decisión shadow siguen como estaban.
- No se ejecutó forward, replay, paper ni backtest nuevo. No se leyó H1.
- `never_fillable_before_exit` no es una medida de fills reales: es el criterio de nivel no tocado de la auditoría.

## 8. Artefactos

Leídos por esta auditoría:

- `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` — `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f`
- `reports/autoloop/improvement_proposals_20261126.json` — `f69c60ec39a9e93a4b1c04784f6ae255949cf833387a780460b538a2f8322765`
- `reports/autoloop/propuestas_rentabilidad_20261126.json` — `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7`
- `reports/autoloop/width06_1x_20261126.json` — `ae3038d9d0181afcbb82c53e7fb97ec74d38d66a292cc7bc25c86f8e3c4b8864`
- `reports/autoloop/fill_audit_8765_20261126.json` — `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0`
- `reports/autoloop/audit_fills_retr30_tp30_20261128.json`
- `reports/autoloop/AUDITORIA_FILLS_RETR30_TP30_20261128.md`

Referencias declaradas por `improvement_proposals` que **no** fueron leídas por este script: `data/bars.csv`, `profiles/live_8765/config.json` y `data/config.json`. Sus hashes provienen de los metadatos del JSON fuente, no de una lectura de este script.

