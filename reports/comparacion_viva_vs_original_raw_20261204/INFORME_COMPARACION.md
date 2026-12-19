# Comparación viva 8765 vs original — versión corta

**Fecha:** 2026-12-04  
**Protocolo:** raw `data/real/bars_mnq_nq_es_1m.csv` (`1cc455e9…0af8a`), W1–W6, **362 sesiones**, `2025-01-10..2026-06-30`, `next_open`; clasificador armado en `trigger_ts`, conciliación por `signal_id`; **0 no-fills primarios**; `signal_price` nativo (+4.550,66) excluido.  
**Naturaleza:** comparación **in-sample y no confirmatoria**. Este acto es solo reescritura documental: no se ejecutó ninguna corrida, no se tocó la config ni el 8765.

## Decisión

**No cambiar el 8765.** La viva no demuestra superioridad sobre la original: +820,18 en el punto estimado, pero IC95 [−3.646,70; +5.451,06] y p = 0,7266. La única candidata a forward es **0,33**: es la única que pasa los gates aplicables en esta muestra (5/6 bloques, W4 64,35 %, OOS +509,28). **0,34** mejora W4/ex-W4, pero falla G9 (4/6); no es plan B automático. **0,30** queda fuera por W4 83,56 %. Ninguna se promueve ahora.

## Tabla

| Brazo | Ops | Neto | PF | DD | W4 | W4 % | Ex-W4 | OOS | Fill |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original (control) | 38 | +661,44 | 1,13 | 1.967,82 | 2.034,12 | 307,53 % | −1.372,68 | −1.895,44 | 100 % |
| Viva 8765 | 72 | +1.481,62 | 1,17 | 2.054,46 | 2.601,98 | 175,62 % | −1.120,36 | −668,00 | 100 % |
| **0,33 (candidata)** | 72 | **+6.429,92** | **1,96** | **1.438,12** | **4.137,84** | **64,35 %** | **+2.292,08** | **+509,28** | 100 % |
| 0,34 (alternativa) | 73 | +6.268,62 | 1,98 | 1.516,40 | 3.465,28 | 55,28 % | +2.803,34 | +543,30 | 100 % |
| 0,30 (descartada) | 68 | +4.291,10 | 1,67 | 1.683,42 | 3.585,78 | 83,56 % | +705,32 | +610,04 | 100 % |

W4 % = W4/neto; puede superar 100 % si el ex-W4 es negativo. Bloques positivos: original 3/6; viva 3/6; 0,33 5/6; 0,34 4/6; 0,30 5/6. OOS = W5+W6. Agregado en `TABLAS.md:9-10,17-19`; W4/ex-W4/OOS desde `resultados_comparacion.json` (`variants.*.by_window`).

## Ahora / Siguiente / No

| Horizonte | Acción |
|---|---|
| **Ahora** | No tocar `profiles/live_8765/config.json` ni el proceso; no promover 0,33, 0,34 ni 0,30; cerrar esta comparación como in-sample. |
| **Siguiente** | Ejecutar, solo con autorización, el forward **0,33 vs 0,30** bajo `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md` (`can_execute=false`), gates G0–G12, pilot 742 / confirmatorio 5.002; 0,34 solo con pre-registro propio. |
| **No** | No cambiar la viva 8/300/210/24, TP2, 0,382; no reiniciar el 8765; no abrir H1; no usar `signal_price`, el haircut de `entry_ts` ni los 9 no-fills; no reutilizar la Gate 2 anterior; no añadir al ranking las palancas descartadas. |

**Estrés de coste 2×:** con 1,24/lado + 2 ticks el ranking se mantiene, pero 0,33 falla G9 por W6 (−37,14; 4/6). No cambia la decisión: el forward debe medir G9 con datos nuevos. Detalle en `reports/coste2x_original_retr33_20261204/INFORME_COSTE2X_20261204.md`.

## Anexo

El detalle completo está en **`TABLAS.md`**: agregado, por ventana, atribución de palancas, regímenes, bootstrap y auditoría del haircut legado. Este informe no duplica esas tablas.

- `TABLAS.md`: `9e785491eff6cff4865b3bd1d20337aa2f6f6ac4bd1a1726662f12d93efccd7a`
- `resultados_comparacion.json`: `b08eea03174ecbfa50cf1a820cf1efed3565161d1b9acea795fea39392a41243`
- `profiles/live_8765/config.json`: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`
- raw: `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`
