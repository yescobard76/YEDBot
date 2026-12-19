# Ablación del drag residual: entrada, stop, sizing y setup

**Respuesta corta:** el drag residual de **−2.032,42** lo explican **entrada + sizing**. La entrada sola ya recupera **2.189,70 (107,7 %)** y deja el fijo **por encima** de la original; añadir sizing reproduce **exactamente** la original en los 38 trades originales y deja **drag 0** en el fijo, pero baja el neto. **Stop 200 no conviene**: elimina 9 de las 32 señales comunes. **Setup 150 tampoco se incluye**: deja la muestra completa en **−208,16** y el DD en **3.264,06**.

## 1. Diseño y perímetro

- Baseline del test: **config viva + TP3 + retest12 + `next_open` + coste 1×**. Es el baseline que dejó el residual de −2.032,42.
- Cada brazo cambia **una sola palanca** respecto de ese baseline:
  - `entry`: `or_retracement/touch` → `or_mid/close` (dos claves, una sola regla de entrada).
  - `stop`: `risk.max_sl_ticks` 300 → 200.
  - `sizing`: `risk.max_contracts` 8 → 5.
  - `setup`: `strategy.setup_validity_minutes` 210 → 150.
- **TP3 y retest12 se mantienen en su valor original (3 y 12) en todos los brazos.** Respecto de la config viva, por tanto, los brazos incluyen también TP3+retest12; el cambio adicional es exactamente una palanca.
- Combinación final: **entrada + sizing**, las dos que mejoran el fijo sin dejar negativa la muestra completa. Stop se descartó por pérdida de señales; setup por neto/DD.
- W1–W6, 2025-01-10 → 2026-06-30, 362 sesiones, capital 25.000, coste 1×.

## 2. Resultado principal: n iguales

Primario: intersección **variante ∩ base TP3+retest12 ∩ original**. No se compara 31 contra 32.

| Brazo | n | Neto brazo | Base TP3+retest12 | Original | Recuperación | % del drag | Drag residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Entrada `or_mid/close`** | 31 | **+2.380,16** | +190,46 | +2.222,88 | **+2.189,70** | **107,7 %** | **+157,28** |
| **Entrada + sizing** | 31 | **+2.222,88** | +190,46 | +2.222,88 | **+2.032,42** | **100,0 %** | **0,00** |
| Sizing 5 | 31 | +386,88 | +190,46 | +2.222,88 | +196,42 | 9,7 % | −1.836,00 |
| Setup 150 | 31 | +255,20 | +190,46 | +2.222,88 | +64,74 | 3,2 % | −1.967,68 |
| Stop 200 | **23** | **−475,92** | −540,66 | +1.978,70 | +64,74 | 2,6 %* | **−2.454,62** |

\\* Stop cambia el perímetro: sólo conserva 23 de las 32 comunes. Su 2,6 % es sobre el drag del subconjunto de 23 (−2.519,36), no sobre los −2.032,42 globales; su residual contra la original de 23 es −2.454,62. No es comparable 1:1 con los brazos de 31.

### El caso de entrada

- **n=31:** +2.380,16 contra +2.222,88 del original; **+157,28 por encima** y **107,7 %** del drag recuperado.
- **n=32 literal:** +2.094,98 contra +2.019,18; **+75,80 por encima**.
- La entrada **restaura la señal que retest12 había eliminado**; por eso tiene 32. El n=31 es el perímetro pareado con la base.

### El caso de entrada + sizing

- **n=32:** +2.019,18, exactamente la original; **drag 0**.
- **n=31:** +2.222,88, exactamente la original; **drag 0**.
- **38/38 trades originales idénticos campo a campo** (`qty`, `entry_price`, `stop`, `exit_price`, `pnl`, `exit_reason`) entre la combinación y la original. No es sólo una suma que coincide: reproduce los trades originales.
- La muestra completa tiene **69 trades**: los 38 originales exactos más 31 señales nuevas; el neto completo es +1.030,36, no +661,44.

## 3. Literal de 32, aparte (no es el resultado principal)

| Brazo | n | Neto brazo en 32 | Original 32 | Drag literal |
|---|---:|---:|---:|---:|
| Base TP3+retest12 | 31 | +190,46 | +2.019,18 | −1.828,72 |
| Entrada | 32 | **+2.094,98** | +2.019,18 | **+75,80** |
| Entrada + sizing | 32 | **+2.019,18** | +2.019,18 | **0,00** |
| Sizing 5 | 31 | +386,88 | +2.019,18 | −1.632,30 |
| Setup 150 | 31 | +255,20 | +2.019,18 | −1.763,98 |
| Stop 200 | 23 | −475,92 | +2.019,18 | −2.495,10 |

La tabla literal mezcla n; se incluye sólo para trazabilidad. El resultado principal es la tabla n contra n de §2.

## 4. Muestra completa: contexto

| Brazo | Ops | Neto | PF | DD |
|---|---:|---:|---:|---:|
| Baseline TP3+retest12 | 73 | +3.940,52 | 1,44 | 1.518,72 |
| Entrada | 69 | +1.518,28 | 1,17 | 2.147,86 |
| Entrada + sizing | 69 | +1.030,36 | 1,12 | 2.075,22 |
| Sizing 5 | 73 | +3.446,32 | 1,40 | 1.761,34 |
| Stop 200 | 48 | +2.515,64 | 1,37 | 969,40 |
| Setup 150 | 59 | **−208,16** | 0,97 | **3.264,06** |
| Viva (referencia) | 72 | +1.481,62 | 1,17 | 2.054,46 |
| Original (referencia) | 38 | +661,44 | 1,13 | 1.967,82 |

**Ninguna palanca supera el neto completo del baseline TP3+retest12.** Entrada mejora el fijo pero reduce la muestra completa; sizing conserva más neto completo pero sólo recupera 9,7 % del drag. La comparación completa no es pareada y no debe usarse sola.

## 5. Ranking de mejoras

### Por recuperación del drag y neto fijo

| Puesto | Brazo | n | Recuperación | % drag | Neto fijo | Neto completo |
|---:|---|---:|---:|---:|---:|---:|
| 1 | **Entrada** | 31 | **+2.189,70** | **107,7 %** | **+2.380,16** | +1.518,28 |
| 2 | **Entrada + sizing** | 31 | **+2.032,42** | **100,0 %** | +2.222,88 | +1.030,36 |
| 3 | Sizing 5 | 31 | +196,42 | 9,7 % | +386,88 | **+3.446,32** |
| 4 | Setup 150 | 31 | +64,74 | 3,2 % | +255,20 | −208,16 |
| 5 | Stop 200 | 23 | +64,74 | 2,6 %* | −475,92 | +2.515,64 |

### Por neto completo

1. Sizing 5: **+3.446,32** (pero sólo 9,7 % del drag; fijo +386,88).
2. Stop 200: +2.515,64 (pero n=23, fijo negativo y pierde 9 señales).
3. Entrada: +1.518,28 (mejor fijo, +107,7 % del drag).
4. Entrada + sizing: +1.030,36 (drag 0 exacto).
5. Setup 150: −208,16.

## 6. Qué palanca NO conviene tocar

**Stop 200.** Elimina **9 de las 32** señales comunes (`2025-03-17`, `2025-05-22`, `2025-07-07`, `2025-09-03`, `2025-09-19`, `2025-10-03`, `2025-12-26`, `2026-03-19`, `2026-06-17`), deja el fijo en **−475,92** y el drag contra la original de 23 en **−2.454,62**. Su mejora de +64,74 sobre el subconjunto de 23 no compensa la pérdida de perímetro.

**Setup 150 tampoco se incluye:** mejora el fijo +64,74, pero la muestra completa queda **−208,16** y el DD sube a **3.264,06**. No es una palanca de rentabilidad.

## 7. Propuesta priorizada

1. **Entrada `or_mid/close`** es la mejora que explica el drag: +2.189,70 recuperados y fijo por encima del original. Es la candidata a validar en forward, **no a promover**.
2. **Entrada + sizing 5** sólo si el objetivo es paridad exacta: deja **0** de drag y reproduce los 38 trades originales, pero su neto completo es +1.030,36 y su fijo +2.222,88, por debajo de entrada sola.
3. **Sizing 5 solo** no es suficiente: recupera 9,7 %; su buen neto completo no arregla las 32.
4. **No tocar stop 200 ni setup 150** en esta dirección.

**Nada se promueve.** El baseline TP3+retest12 sigue siendo el de mayor neto completo; esta ablación sirve para entender y proponer, no para cambiar la config viva.

## 8. Integridad y límites

- **Perfil vivo:** SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, idéntico antes y después en los seis artefactos. Sin escritura.
- **Sin HTTP al 8765, sin reinicio, sin abrir la DB.**
- **Sin H1:** `allow_holdout=False`; última sesión 2026-06-30; `holdout_used=false`; H1 2026-07-01 → 2026-10-30 no usado.
- **Sin búsqueda de parámetros:** sólo los valores enumerados; combinación elegida entre las palancas que mejoraron y no dejaron la muestra completa negativa.
- **Límite:** W1–W6 in-sample, descriptivo, sin p-valor ni intervalo. n=31 (o 23 en stop); no es una prueba de superioridad fuera de muestra.

## 9. Fuentes

- JSON de análisis: `reports/autoloop/common_drag_levers_analysis_20261128.json` (SHA-256 `2afdc0ef45a00b68a20ae448208e4bda03efdab7eccb040288b1721e492c9153`).
- Brazos crudos: `reports/autoloop/common_drag_levers_20261128/{base,entry,stop,sizing,setup,combo}.json`.
- Runner: `reports/autoloop/run_common_drag_levers_20261128.py`.
- Analizador: `reports/autoloop/analyze_common_drag_levers_20261128.py`.
- Base anterior: `reports/autoloop/common_drag_management_20261128.json` (SHA-256 `00796e9ed0d1fef08b8609c34cfe206a742e61d405f74b4f1df98323283a9d19`).
- Fuente persistida 1×: `reports/autoloop/improvement_proposals_20261126_1x.json` (SHA-256 `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247`).

## 10. Agregado IS/OOS de comunes, extra y selección

Sin re-simular: se usan los trades ya emparejados. Definiciones:

- **Comunes:** IDs presentes en ambos brazos.
- **Extra:** IDs sólo del brazo analizado.
- **Selección:** IDs sólo de la referencia (la señal que el brazo deja fuera).
- **IS:** W1–W4. **OOS:** W5–W6. **W4** y **fuera de W4** (W1–W3 + W5–W6) se separan para ver la concentración.

### Entrada `or_mid/close` vs base TP3+retest12

54 comunes, 15 extra de la entrada y 19 de selección de la base.

| Categoría | n | Neto total | IS W1–W4 | OOS W5–W6 | W4 | Fuera de W4 |
|---|---:|---:|---:|---:|---:|---:|
| Comunes, base | 54 | −1.061,90 | −350,24 | −711,66 | +2.402,14 | −3.464,04 |
| Comunes, entrada | 54 | +2.926,88 | +3.876,52 | **−949,64** | +2.711,16 | +215,72 |
| **Delta comunes** | — | **+3.988,78** | **+4.226,76** | **−237,98** | +309,02 | +3.679,76 |
| **Extra entrada** | 15 | **−1.408,60** | −480,30 | **−928,30** | −293,68 | −1.114,92 |
| **Selección base** | 19 | **+5.002,42** | +4.471,48 | **+530,94** | +358,60 | +4.643,82 |

Sumas de control: base = −1.061,90 + 5.002,42 = **+3.940,52**; entrada = +2.926,88 − 1.408,60 = **+1.518,28**.

### Entrada + sizing vs original

38 comunes exactas, 31 extra y 0 de selección.

| Categoría | n | Neto total | IS W1–W4 | OOS W5–W6 | W4 | Fuera de W4 |
|---|---:|---:|---:|---:|---:|---:|
| Comunes, combo/original | 38 | +661,44 | +2.556,88 | −1.895,44 | +2.034,12 | −1.372,68 |
| **Extra combo** | 31 | **+368,92** | +476,32 | **−107,40** | +383,36 | −14,44 |
| Selección original | 0 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |

Suma de control: +661,44 + 368,92 = **+1.030,36**.

### Lectura

- **La selección positiva de la base sí sobrevive fuera de W4:** las 19 señales que la entrada deja fuera aportan **+5.002,42**, con **+530,94 en OOS** y sólo +358,60 en W4. No es un artefacto de W4. Pero **la entrada no las toma**.
- **La entrada no captura esa selección:** sus 15 extra pierden **−1.408,60**, de los cuales **−928,30 son OOS** con 0 ganadoras y 5 perdedoras. Sus comunes mejoran +3.988,78 en total, pero el delta OOS es **−237,98**. Por eso el +2.380,16 del fijo no se traduce en un OOS positivo.
- **La extra de la combinación contra la original no sobrevive:** +368,92 en total, pero **−107,40 en OOS** y −14,44 fuera de W4. El positivo está en IS/W4 (+383,36 en W4).
- **Conclusión:** en esta descomposición, la única selección positiva que sobrevive OOS es la de la base que la entrada descarta; la selección que añade la entrada es negativa OOS, y la extra de la combinación tampoco sobrevive. No hay evidencia de que el edge de selección de la entrada sea OOS. W5–W6 se usa como OOS interno, pero ya se había usado en la selección previa: no es un holdout independiente.

## 11. Fuentes y hashes de la descomposición

- JSON: `reports/autoloop/common_selection_is_oos_20261128.json` (SHA-256 `ee324f7b2c0565e9a5de6576fedc9edb5a900f071901e23c2a0e480642bb768c`).
- Script: `reports/autoloop/analyze_common_selection_is_oos_20261128.py`.
- Sin re-simulación, sin HTTP al 8765, sin DB y sin H1; sólo lectura de los JSON de los brazos y de la fuente persistida 1×.
