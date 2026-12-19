# Drag de las 32 señales comunes: ¿desaparece con TP3 + retest12?

**Respuesta corta: no.** Aplicar la gestión original a la config viva —TP3, retest12 o ambos— **reduce el drag, pero no lo elimina**. Sobre el perímetro corregido de 31 señales, el mejor brazo deja **−2.032,42 USD** de drag bruto (**−1.957,13** normalizado a 250 $). El `TP3` solo recupera **488,52** de 2.680,74; `retest12` solo **empeora** el subconjunto fijo; y ambos recuperan **395,30**. El grueso del problema **no está en TP3 ni en retest12**.

## 1. Diseño

- Ventanas **W1–W6**, 362 sesiones, del **2025-01-10** al **2026-06-30**.
- Fill honesto **`next_open`**, coste **1×** (comisión 0,62/lado, slippage 1 tick), capital 25.000.
- Base viva: 8 contratos, SL 300, setup 210, retest 24, **TP2**, `or_retracement/touch`.
- Base original: 5 contratos, SL 200, setup 150, retest 12, **TP3**, `or_mid/close`.
- Brazos nuevos, todos sobre la base viva y cambiando sólo la gestión:
  - `tp3`: `tp_rr=3`; conserva las 32 señales.
  - `retest12`: `retest_tolerance_ticks=12`; **cambia el conjunto y pierde una de las 32**.
  - `tp3_retest12`: ambas; también pierde una.
- Los brazos base `live` y `original` se toman del dump 1× persistido; el experimento no repite esos dos brazos.
- **H1 no usado.** `CsvDataset.load` corre con `allow_holdout=False`; el dataset termina el 2026-06-30. No se consultó 2026-07-01 → 2026-10-30.

## 2. Punto de partida: las 32 comunes

| Corte | n | Neto vivo | Neto original | Drag bruto | Drag normalizado |
|---|---:|---:|---:|---:|---:|
| 32 comunes | 32 | **−661,56** | **+2.019,18** | **−2.680,74** | **−2.188,44** |
| 31 comunes sin la señal que pierde retest12 | 31 | −204,84 | +2.222,88 | −2.427,72 | −2.198,18 |

La señal que desaparece con `retest12` es `2025-03-17-short-1742224500` (W1, `stop_loss`). Era perdedora en ambos brazos: **−456,72** en la viva y **−203,70** en la original. Por eso comparar 31 trades de la variante contra 32 de la original **favorece artificialmente a la variante**: el original incluye una perdedora que la variante ya no toma. La tabla principal usa **31 contra 31** para `retest12` y ambos.

## 3. Resultado principal: mismo perímetro

| Brazo | n | Neto variante | Neto original | Drag residual | Recuperación vs base | Drag normalizado |
|---|---:|---:|---:|---:|---:|---:|
| `tp3` | 32 | **−173,04** | +2.019,18 | **−2.192,22** | **+488,52 (18,2 %)** | −1.732,34 |
| `retest12` | 31 | −332,54 | +2.222,88 | **−2.555,42** | **−127,70 (−5,3 %)** | −2.570,35 |
| `tp3_retest12` | 31 | **+190,46** | +2.222,88 | **−2.032,42** | **+395,30 (16,3 %)** | −1.957,13 |

Lectura:

- **`TP3` conserva las 32** y mejora el neto fijo de −661,56 a −173,04; recupera 488,52 del drag. Sigue negativo y deja **81,8 %** del drag bruto.
- **`retest12` solo no sirve** en el conjunto fijo: el neto empeora de −204,84 a −332,54 y el drag pasa de −2.427,72 a −2.555,42. La comparación literal 32→31 daba −2.351,72, pero estaba sesgada por la perdedora omitida.
- **Ambos** convierten el neto fijo en positivo (**+190,46**), pero siguen **2.032,42 por debajo** del original en el mismo perímetro. La comparación literal 32→31 daba −1.828,72; corregida es −2.032,42.
- En normalizado, ambos dejan **−1.957,13** y recuperan sólo **241,05** de 2.198,18 (**11,0 %**).
- El patrón 12 ganadores / 20 perdedores no cambia: el drag es de **payoff**, no de win rate.

## 4. Conjunto nuevo de cada variante

La intersección propia con la original no es el subconjunto fijo; incluye señales nuevas y no se compara 1:1 con las 32.

| Brazo | n | Drag bruto | Drag normalizado | Recuperación bruta vs 32 |
|---|---:|---:|---:|---:|
| `tp3` | 32 | −2.192,22 | −1.732,34 | +488,52 (18,2 %) |
| `retest12` | 32 | −2.617,18 | −2.563,70 | +63,56 (2,4 %) |
| `tp3_retest12` | 32 | **−2.094,18** | −1.950,47 | **+586,56 (21,9 %)** |

`retest12` cambia una señal y su nuevo conjunto sólo mejora 63,56 en bruto, pero **empeora 375,26 en normalizado**. El conjunto nuevo de ambos mejora 586,56 en bruto (**21,9 %**), todavía lejos de cerrar el drag.

## 5. Muestra completa: contexto, no comparación pareada

| Brazo | Ops | Neto | PF | DD | Delta vs vivo |
|---|---:|---:|---:|---:|---:|
| `live` | 72 | +1.481,62 | 1,17 | 2.054,46 | — |
| `original` | 38 | +661,44 | 1,13 | 1.967,82 | — |
| `tp3` | 72 | **+3.518,16** | 1,38 | 1.756,52 | **+2.036,54** |
| `retest12` | 73 | +1.322,74 | 1,15 | 1.877,54 | −158,88 |
| `tp3_retest12` | 73 | **+3.940,52** | 1,44 | 1.518,72 | **+2.458,90** |

`tp3_retest12` es el mejor neto completo y mejora al `TP3` en 422,36, pero **no es una comparación pareada**: 73 ops contra 38 de la original y 72 del vivo. La muestra completa incluye operaciones fuera de las 32 comunes; el subconjunto fijo sigue mostrando el drag. No se puede concluir “el original está superado” con esta tabla.

## 6. Por ventana, subconjunto fijo

| Ventana | Comunes | Vivo | Original | TP3 | Retest12 | Ambos | Drag vivo | Drag TP3 | Drag retest12 | Drag ambos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 7 | −179,98 | +815,54 | +440,54 | +238,76 | +609,02 | −995,52 | −375,00 | −576,78 | **−206,52** |
| W2 | 3 | +28,82 | +429,60 | −191,18 | +40,06 | −116,94 | −400,78 | −620,78 | −389,54 | **−546,54** |
| W3 | 9 | −662,24 | −110,46 | −978,24 | −661,48 | −863,24 | −551,78 | −867,78 | −551,02 | **−752,78** |
| W4 | 4 | +1.335,84 | +2.034,12 | +1.423,34 | +1.344,60 | +1.539,60 | −698,28 | −610,78 | −689,52 | **−494,52** |
| W5 | 3 | −410,42 | −601,62 | −410,42 | −520,90 | −520,90 | +191,20 | +191,20 | +80,72 | **+80,72** |
| W6 | 6 | −773,58 | −548,00 | −457,08 | −773,58 | −457,08 | −225,58 | +90,92 | −225,58 | **+90,92** |

Ambos deja drag negativo en **4 de 6** ventanas; sólo W5 y W6 quedan ligeramente positivos. W2 y W3 empeoran. No hay un cierre uniforme que permita hablar de “drag eliminado”.

## 7. ¿Es señal o ejecución?

**No es un problema de TP3 ni de retest12.** Con las mismas señales, la gestión original recupera como máximo **18,2 %** del drag (TP3) y **16,3 %** (ambos, perímetro corregido). Queda **81,8–83,7 %** sin explicar por esas dos palancas.

Tampoco es “sólo señal”: `retest12` —que cambia la generación de señales— **empeora** el subconjunto fijo y sólo mejora 2,4 % en su conjunto nuevo, con normalizado peor. Cambiar la selección no arregla el payoff.

El residual está en el resto de la configuración: **regla de entrada** (`or_retracement/touch` vs `or_mid/close`), **stop** (300 vs 200), **sizing** (8 vs 5) y **validez del setup** (210 vs 150). Este experimento no reparte ese residual entre esos bloques; para eso hace falta una ablación separada, no otra prueba de TP/retest.

Es un contraste **descriptivo, sin p-valor ni intervalo**: no prueba superioridad estadística ni una mejora estable fuera de W1–W6.

## 8. Recomendación

- **No promover `TP3` ni `retest12` al 8765 con esta evidencia.** `TP3` es la única palanca limpia que mejora (conserva las 32, +488,52 en el fijo, +2.036,54 en la muestra completa), pero deja el subconjunto fijo negativo y no cierra el drag.
- **No usar `retest12` solo:** empeora el perímetro fijo y elimina una señal. En combinación, el buen neto completo no se traslada al conjunto común.
- Próxima ablación, preespecificada y pareada sobre las 32: primero **entrada** (`or_mid/close` vs `or_retracement/touch`), después **stop** (200 vs 300), después **sizing** (5 vs 8) y **setup** (150 vs 210). Sin H1 y sin cambiar el 8765.

## 9. Integridad y fuentes

- **Config viva intacta:** SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, igual antes y después.
- **Sin HTTP al 8765, sin reinicio, sin abrir la DB y sin escribir su config.**
- **Sin H1:** W1–W6, última sesión 2026-06-30; `allow_holdout=False`.
- **Sin búsqueda de parámetros ni promoción.** Los tres brazos estaban fijados antes de correr.
- Evidencia machine-readable: `reports/autoloop/common_drag_management_20261128.json` (SHA-256 `00796e9ed0d1fef08b8609c34cfe206a742e61d405f74b4f1df98323283a9d19`).
- Runner: `reports/autoloop/run_common_drag_management_20261128.py` (SHA-256 `252a532c1a821e7a4df4679ad1b82103553415563f51a3d058ee30465d21969d`).
- Corrección 31/31: `reports/autoloop/augment_common_drag_matched_20261128.py` (SHA-256 `dd0a64fbab34f6643611df3eaabc2f32447717388cd23691fa643105eb77a42b`).
- Fuente persistida 1×: `reports/autoloop/improvement_proposals_20261126_1x.json` (SHA-256 `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247`).
- Log de la corrida: `reports/autoloop/common_drag_management_20261128.log` (SHA-256 `ecc83d0d8fd7564772b68b0c93ecdb57985b6648d3ee163e1378b894c8eed3f5`).
