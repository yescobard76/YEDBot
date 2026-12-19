# Corrida aislada con coste 2× — original vs 0,33

**Fecha:** 2026-12-04  
**Alcance:** 362 sesiones W1–W6, raw `data/real/bars_mnq_nq_es_1m.csv`, `next_open`, sin H1.  
**Coste 2×:** comisión **1,24/lado** (vs 0,62) y **2 ticks** de slippage (vs 1), aplicados en una re-simulación real del motor. No es tamaño 2× ni un reprice.  
**Aislamiento:** no se escribió config, no se abrió DB, no se llamó al 8765, no se tocó su proceso y no se creó ventana forward.

## 1. Resultado por brazo

| Brazo | Ops | Neto | PF | DD | W4 | W4 % | Ex-W4 | OOS | Fill % |
|---|---|---|---|---|---|---|---|---|---|
| original | 38 | 661.44 | 1.13 | 1967.82 | 2034.12 | 307.53 | -1372.68 | -1895.44 | 100.00 |
| original coste 2x | 38 | 347.38 | 1.07 | 2064.14 | 2009.74 | 578.54 | -1662.36 | -2018.38 | 100.00 |
| retr33 | 72 | 6429.92 | 1.96 | 1438.12 | 4137.84 | 64.35 | 2292.08 | 509.28 | 100.00 |
| retr33 coste 2x | 72 | 6146.82 | 1.91 | 1384.76 | 4066.18 | 66.15 | 2080.64 | 447.06 | 100.00 |

La fila base es el 1× ya auditado (`TABLAS.md:9` y `:18`). La fila `coste 2x` es la corrida de este acto.

**Calibración:** la original a coste 2× reproduce exactamente **38 ops, +347,38, PF 1,07 y DD 2.064,14** de `reports/autoloop/_fresh_original_2x.json` (`cost_mult=2`, mismo patch 1,24/2). La re-simulación es consistente con el ledger previo.

## 2. Ranking

| Métrica | Original | 0,33 | ¿0,33 sigue mejor? |
|---|---|---|---|
| Neto | 347.38 | 6146.82 | sí |
| PF | 1.07 | 1.91 | sí |
| OOS | -2018.38 | 447.06 | sí |
| Ex-W4 | -1662.36 | 2080.64 | sí |
| DD | 2064.14 | 1384.76 | sí |
| W4 % | 578.54 | 66.15 | sí |

**Ranking se mantiene**: 0,33 sigue superando a la original en neto, PF, OOS, ex-W4, DD y W4 %.

Impacto del coste: la original cae **−314,06** (−47,5 %; PF 1,13 → 1,07) y 0,33 cae **−283,10** (−4,4 %; PF 1,96 → 1,91). El ranking no cambia, pero 0,33 es mucho menos sensible al coste.

## 3. Gates del pre-registro aplicables al coste 2×

| Gate | 0,33 | Original |
|---|---|---|
| G0_net>0 | PASS | PASS |
| G1_pf>=1.10 | PASS | FAIL |
| G2_oos>0 | PASS | FAIL |
| G4_dd<=2000 | PASS | FAIL |
| G6_w4<=70 | PASS | FAIL |
| G7_max_block<=70 | PASS | FAIL |
| G8_ex_w4>0 | PASS | FAIL |
| G9_blocks>=5/6 | FAIL | FAIL |
| G10_ops>=60 | PASS | FAIL |
| G11_fills_100 | PASS | PASS |

**Gates NO se mantienen** para 0,33. A 1× pasaba los 10 gates aplicables; a coste 2× falla solo **G9_blocks>=5/6**. Los bloques positivos son 4/6: W3 (−781,48) y **W6 (−37,14)** son negativos; a 1× W6 era +2,68. El fallo es marginal en W6, pero el gate es binario (≥5/6).

G10 se exige a 0,33 y 0,30; la columna original es solo referencia (38 ops). No evaluados: **G3** (OOS 2× de tamaño) y **G5** (DD 2× de tamaño), porque esta corrida escala coste, no tamaño; **G12** (0,33 vs 0,30) no aplica porque aquí se compara 0,33 vs original. Los gates se evalúan sobre la muestra histórica, no sobre la ventana forward: es diagnóstico, no confirmación.

## 4. Integridad

- Config viva: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` antes y `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` después; sin cambios.
- Raw: `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`.
- Sesiones: 362; primera 2025-01-10 09:00; última 2026-06-30 15:59; H1 no tocado.
- No-fills primarios: original 0, 0,33 0.
- Salidas: `reports\coste2x_original_retr33_20261204\raw_coste2x_20261204.json`, `reports\coste2x_original_retr33_20261204\analisis_coste2x_20261204.json`.

## 5. Lectura

El coste 2× reduce el neto de ambos brazos, pero la comparación se mantiene en la dirección observada a 1×. **El ranking se mantiene; el gate G9 no**: 0,33 deja de cumplir 5/6 bloques por W6 (−37,14). La conclusión sigue siendo **in-sample y no confirmatoria**: no sustituye al forward de 0,33 ni evalúa los gates de tamaño 2×.
