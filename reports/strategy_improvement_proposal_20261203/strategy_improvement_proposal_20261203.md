# Propuesta de mejoras de la estrategia 8765 priorizada por rentabilidad

**Fecha:** 2026-12-03  
**Ámbito:** config manual viva `profiles/live_8765/config.json` frente a la original canónica `docs/protocolo_backtest.lock.json#settings`.  
**Naturaleza:** análisis read-only sobre config, locks y artefactos ya producidos. No se abrió la DB, no se consultó ni reinició el 8765, no se tocó la config y no se ejecutó forward/LIVE.  
**Hash de config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

---

## 0. Respuesta corta

La configuración viva **no es más rentable que la original en el ledger ejecutable**: con `next_open` gana +820,18 USD (1.481,62 vs 661,44), pero el IC95 % incluye cero (p=0,7262) y con el ledger ejecutable se invierte a **−806,24 vs +670,14** (p=0,4974). La ganancia titular de la viva (`signal_price`, 4.550,66) es en gran parte un **sesgo de medición de +3.069,04 USD**, no alpha capturable.

La variante más rentable **robusta** es:

> **`or_retracement_pct = 0,33` con orden a mercado en `next_open` (todos los fills), manteniendo el resto de la config viva.**

- Neto 1×: **6.429,92 USD**; OOS 1×: **+509,28**; 2×: **5.999,84 / OOS +446,56**.
- Ex-W4: **+2.292,08**; W4: **64,35 %** del neto; DD: **1.438,12**; PF: **1,9585**.
- Frente a la viva `next_open`: **+4.948,30**; frente a la viva ejecutable: **+7.236,16**.

No se recomienda el **límite real**: su total es mayor (7.219,34), pero su OOS cae a **97,28** y su 2× OOS a **49,06**; la ventaja total es W1–W4 (p=0,0018) y no se repite en OOS (p=0,394). No se recomienda `retr30` como primaria: su OOS es el mejor (610,04), pero el **83,56 %** del neto viene de W4. No se recomienda `0,34`: su total es 6.268,62, inferior en 161,30 (p=0,8954), y su ventaja de OOS es ruido (p=0,9104).

**No se promociona nada ahora.** La config viva se queda como está; la candidata 0,33 mercado requiere un **pre-registro forward nuevo** (el lock R33 existente prueba el híbrido/ejecutable, no el mercado) y debe pasar los gates de §5.

---

## 1. Estado de partida

### 1.1 Qué está corriendo y cuál es la original

La última captura read-only del proceso, el 2026-12-02, vio:

| Elemento | Valor |
|---|---|
| PID / listener | 16016 / `127.0.0.1:8765` |
| Modo | `paper`; `live_enabled=false`; broker `none` |
| Estado | `stopped` (el motor no está operando) |
| Config API = archivo | `true`; hash `1b981d24…f81c` |
| DB paper observada | 72 trades, +4.883,88 USD, PF 1,5499, DD 1.330,82 (4,77 %) |

No se volvió a consultar el 8765 en este acto. El hash se verificó de nuevo y sigue siendo `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

La **original canónica** es la del lock `docs/protocolo_backtest.lock.json#settings`, no la copia física `profiles/backtest_real/config.json`: esa copia está contaminada con 210/24 y no debe usarse tal cual. Los valores canónicos son 5 contratos, 1 %, SL 200 ticks, validez 150 min, retest 12 ticks, `or_mid`/`close`, TP 3R, `next_open`, dataset raw.

### 1.2 Las 16 diferencias reales

El diff vivo vs original tiene **76 hojas vivas, 71 originales, 60 iguales, 11 cambiadas y 5 añadidas = 16 diferencias**. La tabla siguiente asigna a cada una el efecto que la evidencia previa permite afirmar; cuando no hay medición aislada, se dice **N/M** en lugar de inventar una cifra.

| # | Clave | Original | Vivo | Tipo | Efecto medido | Estado |
|---:|---|---|---|---|---|---|
| 1 | `execution.fill_model` | `next_open` | `signal_price` | cambiado | **+3.069,04 USD** all-record; 53 trades peores, 19 mejores; p=0,0000. Es sesgo de medición, no alpha. | medido |
| 2 | `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | `data/bars.csv` | cambiado | **N/M aislado**; cambia el dataset, no es palanca de estrategia. | entorno |
| 3 | `feed.replay_speed` | 2,5 | 8,0 | cambiado | **0 USD**; solo cambia el reloj de replay. | inerte |
| 4 | `feed.series_mode` | `raw` | `adjusted` | cambiado | **N/M aislado**; raw vs adjusted es procedencia de datos. | entorno |
| 5 | `risk.entry_exclusion_end` | — | `""` | añadido | **0**; cadena vacía, no excluye. | inerte |
| 6 | `risk.entry_exclusion_start` | — | `""` | añadido | **0**; cadena vacía, no excluye. | inerte |
| 7 | `risk.max_contracts` | 5 | 8 | cambiado | **+185,18 USD** estático al pasar de 8 a 5 (L*), 1×. No es un efecto dinámico. | estático |
| 8 | `risk.max_sl_ticks` | 200 | 300 | cambiado | **Contradictorio**: 25 stops >200 dan −883,60 ejecutable; 14 >250 dan −450,32; la DB da +1.710,92 para >200. Sin neto aislado concluyente. | no medido |
| 9 | `risk.min_stop_or_ratio` | — | 0,0 | añadido | **0**; no filtra ninguna señal. | inerte |
| 10 | `strategy.entry_reference` | `or_mid` | `or_retracement` | cambiado | **Entrelazado** con trigger: 32 señales comunes; precio −3.422 y selección +1.266,34; neto combinado no positivo. No se aísla. | entrelazado |
| 11 | `strategy.entry_trigger` | `close` | `touch` | cambiado | **38 vs 72 señales**; 9 no-fills manuales. Sin neto aislado del trigger. | no medido |
| 12 | `strategy.or_retracement_pct` | — | 0,382 | añadido | **Vecindad medida**: 0,30 → +2.809,48; 0,33 → +4.948,30; 0,34 → +4.787,00 USD vs vivo `next_open` all-record. | medido parcial |
| 13 | `strategy.retest_depth` | — | 1,0 | añadido | **N/M aislado**; no hay corrida que separe su efecto. | no medido |
| 14 | `strategy.retest_tolerance_ticks` | 12 | 24 | cambiado | **38 vs 72 señales**; sin neto aislado de la tolerancia. | no medido |
| 15 | `strategy.setup_validity_minutes` | 150 | 210 | cambiado | **13 entradas** con retraso >150 min (máx. 205); sin neto aislado. | no medido |
| 16 | `strategy.tp_rr` | 3,0 | 2,0 | cambiado | **Proxy** T_tp30: 1.091,40 USD con USD_250 a 1× y OOS −5,816 R; el TP 3R exacto sobre L* no está medido. | proxy |

**Lectura de cobertura:** solo **5 de 16** diferencias tienen algún efecto medido (fill, contratos estático, TP proxy, referencia entrelazada y retracement en vecindad); **5** no tienen efecto aislado (SL, trigger, retest depth, tolerancia y validez); **4** son inertes (min stop, dos exclusiones vacías y replay); **2** son de entorno/datos (csv path y serie). Por tanto, **no se puede atribuir la diferencia de rentabilidad viva vs original a una suma causal de las 16 hojas**. La única palanca con efecto directo y estadísticamente distinguible es el fill; la única palanca de estrategia medida en vecindad es el retracement.

### 1.3 Rentabilidad viva vs original

| Métrica | Viva | Original | Delta |
|---|---:|---:|---:|
| Neto `signal_price` (headline) | 4.550,66 | — | — |
| Neto `next_open` all-record | 1.481,62 | 661,44 | **+820,18** (p=0,7262; IC95 % [−3.660,63; +5.409,84]) |
| Neto ejecutable | **−806,24** | **+670,14** | **−1.476,38** (p=0,4974) |
| DD ejecutable | 2.676,36 | 1.967,82 | +708,54 |
| PF ejecutable | 0,9080 | 1,1348 | −0,2268 |
| OOS ejecutable (W5–W6) | −1.455,84 | −1.886,74 | +430,90 |
| 2× ejecutable | −1.192,48 | +364,78 | −1.557,26 |
| Trades ejecutables | 63/72 | 37/38 | — |

La conclusión de esta sección es doble:

1. **La viva no demuestra superioridad**: el +820,18 de `next_open` no es significativo (p=0,7262) y el ejecutable es negativo (−806,24) frente al original positivo (+670,14).
2. **La viva tampoco es claramente peor**: el delta ejecutable −1.476,38 tiene p=0,4974; la muestra no permite afirmar superioridad en ninguna dirección. Lo que sí es claro es que **el titular de 4.550,66/4.883,88 no es comparable**: el fill `signal_price` infla el resultado en +3.069,04 USD y no es capturable.

---

## 2. Veredicto de rentabilidad y regla de decisión

### 2.1 Ledger por tipo de orden

El ledger de tipos de orden ya ejecutado da, en 1× y 2×:

| Variante | Mercado 1× | Híbrido 1× | Límite 1× | OOS mercado | OOS híbrido | OOS límite | 2× mercado | 2× híbrido | 2× límite |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,33 | 6.429,92 | 4.406,18 | **7.219,34** | 509,28 | 509,28 | 97,28 | 5.999,84 | 4.029,86 | 6.908,68 |
| 0,34 | 6.268,62 | 3.748,36 | 6.172,02 | 543,30 | 543,30 | −145,70 | 5.849,74 | 3.387,72 | 5.874,04 |
| `retr30` | 4.291,10 | 3.200,96 | 5.190,10 | **610,04** | **610,04** | 215,04 | 3.932,70 | 2.873,92 | 4.926,20 |

Definiciones del ledger:

- **Mercado**: todas las señales se ejecutan a `next_open`; no hay haircut de fill. Es el modelo de una orden a mercado.
- **Híbrido**: toque desde `entry_ts` hasta `exit_ts+60`, valorado a `next_open`; es el ledger ejecutable con no-fills fuera.
- **Límite real**: entrada en `signal_entry` desde `retest+60` hasta `breakout+210`/15:55, re-simulada; es una orden límite, no una orden a mercado.

**Mejor total absoluto:** 0,33 límite, 7.219,34.  
**Mejor OOS absoluto:** `retr30` mercado/híbrido, 610,04.  
**Mejor combinación robusta:** 0,33 mercado, 6.429,92 total / 509,28 OOS / 2.292,08 ex-W4 / W4 64,35 % / DD 1.438,12.

### 2.2 Regla de decisión explícita

La regla no es “depende”. Es esta, fijada antes de elegir:

1. **Ledger de promoción:** se decide con el ledger del **tipo de orden que se propone ejecutar**. La propuesta es una **orden a mercado a `next_open`**, así que el ledger primario es **mercado**. El híbrido es el ledger de una orden límite/touch y el límite real es otro experimento de ejecución; no se mezclan. El mercado es el **techo ejecutable** de la señal; el híbrido es el **suelo conservador**; el límite es una **orden distinta**.
2. **Gates duros** (deben pasar los tres primeros y el DD):
   - OOS 1× > 0.
   - OOS 2× > 0.
   - Ex-W4 > 0 (el neto no puede depender de W4).
   - W4 ≤ 70 % del neto 1×.
   - DD 1× ≤ 2.000 USD.
3. **Retención de OOS:** OOS 1× ≥ **50 % del mejor OOS** de la familia (610,04 → **305,02**). Es una regla de promoción, no un p-valor: evita promover un total que solo existe in-sample. Sin este piso, el límite 0,33 (OOS 97,28) ganaría por total y sería una trampa.
4. **Máximo total 1×** entre los que pasan 1–3. Si dos candidatos están dentro del ruido de OOS (p>0,05 y IC con cero), el total y el perfil W4/DD deciden.

Aplicación:

| Variante | Total 1× | OOS 1× | OOS 2× | Ex-W4 | W4 % | DD 1× | ¿Pasa? |
|---|---:|---:|---:|---:|---:|---:|---|
| **0,33 mercado** | **6.429,92** | **509,28** | **446,56** | **2.292,08** | **64,35** | **1.438,12** | **Sí** |
| 0,34 mercado | 6.268,62 | 543,30 | 476,10 | 2.803,34 | 55,28 | 1.516,40 | Sí, pero total inferior |
| `retr30` mercado | 4.291,10 | 610,04 | 545,08 | 705,32 | 83,56 | 1.683,42 | No: W4 >70 |
| 0,33 límite | 7.219,34 | 97,28 | 49,06 | 3.011,50 | 58,29 | 999,42 | No: retención OOS 15,9 % |
| 0,33 híbrido | 4.406,18 | 509,28 | 446,56 | 622,86 | 85,86 | 1.724,38 | No: W4 >70; dominado |
| 0,34 límite | 6.172,02 | −145,70 | −197,90 | 2.664,24 | 56,83 | 1.515,20 | No: OOS <0 |
| `retr30` límite | 5.190,10 | 215,04 | 166,08 | 1.509,82 | 70,91 | 1.331,42 | No: retención OOS 35,2 % |

### 2.3 Resultado

**Gana 0,33 mercado.** No es el mejor total absoluto ni el mejor OOS absoluto; es el **mejor total entre los que pasan los gates de OOS, ex-W4, W4 y DD**.

- **Contra el límite real:** el límite gana +789,42 de total (7.219,34 vs 6.429,92), pero pierde −412,00 de OOS (97,28 vs 509,28) y su 2× OOS es 49,06. Su ventaja total está en W1–W4 (7.122,06 de 7.219,34 = 98,6 %); W5–W6 solo aporta 97,28. No pasa la retención de OOS. **El límite real no se adopta.**
- **Contra `retr30`:** su OOS es 610,04, +100,76 sobre 0,33 mercado, pero esa diferencia es ruido (p=0,7546; IC95 % [−420,23; +707,79]). En cambio, su W4 es 83,56 % y su total es 4.291,10, muy inferior. **`retr30` es la alternativa OOS, no la primaria.**
- **Contra el híbrido:** 0,33 híbrido tiene el mismo OOS (509,28), pero 2.023,74 menos de total, 286,26 más de DD y 0,3010 menos de PF. El mercado lo domina. **El híbrido es el fallback pre-registrado, no la recomendación.**
- **Contra 0,34:** 0,34 mercado tiene +34,02 de OOS (p=0,9104) y +511,26 de ex-W4, pero −161,30 de total (p=0,8954) y +78,28 de DD. Es un **casi empate**; se elige 0,33 por total y DD. Si el operador prioriza diversificación de W4 por encima de total, 0,34 mercado es una alternativa defendible, pero no cambia la primaria.

---

## 3. Robustez de la recomendación

### 3.1 Desglose W1–W6

| Ventana | 0,33 límite | 0,33 mercado | `retr30` mercado |
|---|---:|---:|---:|
| W1 | 2.526,58 | 2.284,08 | 1.362,98 |
| W2 | 396,70 | 303,20 | 86,90 |
| W3 | −9,06 | −804,48 | −1.354,60 |
| W4 | 4.207,84 | 4.137,84 | 3.585,78 |
| W5 | 356,60 | 506,60 | 387,12 |
| W6 | −259,32 | 2,68 | 222,92 |
| **Total** | **7.219,34** | **6.429,92** | **4.291,10** |
| W1–W4 | 7.122,06 | 5.920,64 | 3.681,06 |
| W5–W6 (OOS) | 97,28 | 509,28 | 610,04 |
| W4 % del neto | 58,29 % | 64,35 % | 83,56 % |

Para referencia, el **0,33 híbrido** tiene W1 1.359,72; W2 −32,32; W3 −1.213,82; W4 3.783,32; W5 506,60; W6 2,68; total 4.406,18; W4 85,86 %; ex-W4 +622,86. El **`retr30` híbrido** tiene W1 600,66; W2 86,90; W3 −1.682,42; W4 3.585,78; W5 387,12; W6 222,92; total 3.200,96; W4 112,02 %; ex-W4 −384,82. Es decir, el `retr30` que parece mejor por OOS **empeora** al quitarle los no-fills: su versión ejecutable depende todavía más de W4.

### 3.2 Bootstrap por bloques

Método: 362 sesiones, P&L diario, bloques de 20 sesiones, 10.000 remuestreos, semilla 20261203. La unidad es la sesión de salida. Los contrastes clave:

| Contraste | Punto | IC95 % | p bilateral | Lectura |
|---|---:|---|---:|---|
| 0,33 límite − `retr30` mercado, total | +2.928,24 | [60,77; 5.816,94] | **0,0450** | señal, no ruido |
| 0,33 límite − `retr30` mercado, W1–W4 | +3.441,00 | — | **0,0018** | toda la ventaja es in-sample |
| 0,33 límite − `retr30` mercado, W5–W6 | −512,76 | [−1.778,75; 465,44] | **0,3940** | no se repite en OOS |
| 0,33 mercado − `retr30` mercado, total | +2.138,82 | [−208,52; 4.944,43] | 0,0816 | no significativo |
| 0,33 mercado − `retr30` mercado, W5–W6 | −100,76 | [−420,23; 707,79] | 0,7546 | ruido |
| 0,33 mercado − 0,34 mercado, total | +161,30 | [−1.780,82; 2.217,18] | 0,8954 | ruido |
| 0,33 mercado − 0,34 mercado, W5–W6 | −34,02 | [−1.283,32; 1.443,02] | 0,9104 | ruido |
| 0,33 mercado − 0,33 híbrido, total | +2.023,74 | [416,30; 3.815,16] | **0,0088** | señal in-sample = no-fills |
| 0,33 híbrido − `retr30` híbrido, total | +1.205,22 | — | 0,2754 | ruido |
| 0,33 híbrido − `retr30` híbrido, W5–W6 | −100,76 | — | 0,7546 | ruido |
| 0,33 híbrido − 0,34 híbrido, total | +657,82 | — | 0,4750 | ruido |
| 0,33 híbrido − 0,34 híbrido, W5–W6 | −34,02 | — | 0,9104 | ruido |

### 3.3 Veredicto señal/ruido

1. **La brecha entre el mejor total (0,33 límite) y el mejor OOS (`retr30`) no es ruido en total, pero sí es in-sample.** El total +2.928,24 tiene p=0,045; sin embargo, +3.441,00 está en W1–W4 (p=0,0018) y el OOS es −512,76 (p=0,394). **El límite no es una mejora forward; es una optimización de la primera parte de la muestra.** Por eso no se recomienda, aunque su total sea el mayor.
2. **La ventaja OOS de `retr30` sobre 0,33 mercado es ruido** (+100,76; p=0,7546). Su ventaja total también es ruido (+2.138,82; p=0,0816). Lo que sí es distinto es el **perfil de riesgo**: 83,56 % de W4 y 4.291,10 de total, frente a 64,35 % y 6.429,92 de 0,33 mercado.
3. **La diferencia 0,33 vs 0,34 es ruido en total y OOS** (p=0,8954 y p=0,9104). No hay evidencia para preferir 0,34 por rentabilidad; 0,33 gana por total y DD, y 0,34 por ex-W4/W4. Es un casi empate; la primaria es 0,33.
4. **La diferencia mercado vs híbrido es señal in-sample** (+2.023,74; p=0,0088), pero es exactamente el **puente de no-fills**: el mercado cobra 7 fills que el híbrido excluye. No es un edge nuevo de la señal; es el valor de ejecutar a mercado en vez de esperar un toque. Si la orden a mercado es real, el puente es real; si no, no.
5. **La recomendación no es una prueba de superioridad estadística.** 0,33 mercado es el **mejor punto robusto** entre los que pasan los gates; su ventaja sobre `retr30` no es significativa. Se afirma como **candidata a pre-registro**, no como edge confirmado.

**Consecuencia:** la prueba **debilita** la lectura “`retr30` es el ganador por OOS” (su OOS no es distinguible y su W4 es 83,56 %) y **rechaza** la lectura “el límite es el ganador por total” (su total es in-sample). La recomendación cambia a **0,33 mercado**, que es el mejor total con perfil W4/OOS aceptable.

---

## 4. Propuestas priorizadas por impacto en rentabilidad

| # | Cambio exacto | Magnitud esperada | Coste / riesgo | Estado |
|---:|---|---|---|---|
| 0 | `execution.fill_model: signal_price → next_open` | Elimina **+3.069,04** de inflación de medición; no es alpha. Es prerequisito de #1/#2. | Cambia todas las entradas; no crea edge. | Medido; no es propuesta de rentabilidad por sí solo. |
| 1 | `strategy.or_retracement_pct: 0,382 → 0,33` **y** orden a mercado en `next_open` (todos los fills). Sin otros cambios. | Total **6.429,92**; OOS **509,28**; 2× **5.999,84 / 446,56**; ex-W4 **2.292,08**; W4 **64,35 %**; DD **1.438,12**; PF **1,9585**. Δ vs vivo `next_open`: **+4.948,30**; Δ vs vivo ejecutable: **+7.236,16**. | W4 64,35 % (pasa 70 %); asume fills a mercado en todas las señales, sin subastas/parciales; no está en el lock R33 (que es híbrido). | **Pendiente de validar**; requiere pre-registro nuevo. |
| 2 | `strategy.or_retracement_pct: 0,382 → 0,30` **y** orden a mercado en `next_open`. | Total **4.291,10**; OOS **610,04**; 2× **3.932,70 / 545,08**; ex-W4 **705,32**; W4 **83,56 %**; DD **1.683,42**. Δ vs vivo `next_open`: **+2.809,48**; Δ vs ejecutable: **+5.097,34**. | W4 83,56 % >70 %; el OOS +100,76 sobre 0,33 es ruido (p=0,7546); no primaria. | **Pendiente**; solo si se prioriza OOS y se acepta W4. |
| 3 | Overlay de sizing fijo 250 USD / cap 2 contratos sobre la candidata. | **+433,70** all-record; **+1.006,88** ejecutable; DD **−638,70**. | p=0,4846; no es edge; requiere código/overlay y no se suma ciegamente a #1. | **Pendiente, no edge**; solo control de riesgo. |

### 4.1 Detalle de la propuesta #1 (primaria)

**Cambio exacto:**

```text
strategy.or_retracement_pct = 0.33
execution.fill_model = next_open
tipo de orden = mercado a next_open (todas las señales)
```

No se cambia nada más: se mantienen 8 contratos, 1 %, SL 300, validez 210, retest 24, `touch`, TP 2R, feed `data/bars.csv` adjusted y el resto de la config viva. La orden a mercado no es un campo nuevo de config: es la política de ejecución que el ledger “mercado” modela; el `fill_model=next_open` es el precio de referencia.

**Por qué es la primaria:** es el mayor total (6.429,92) entre las variantes que pasan OOS>0, OOS 2×>0, ex-W4>0, W4≤70 % y DD≤2.000. Su OOS 509,28 está por encima del piso de retención 305,02; su W4 64,35 % deja margen; su 2× 5.999,84 conserva el signo y 446,56 de OOS.

**Riesgo:** el supuesto de fill a mercado en todas las señales es el punto crítico. El híbrido, que es el mismo 0,33 con no-fills fuera, baja a 4.406,18; la diferencia de 2.023,74 es el valor de los 7 no-fills. Si la orden a mercado no llena en apertura, subastas o halts, el resultado se acerca al híbrido, no al mercado. Por eso la propuesta no se promociona sin un pre-registro que mida fills reales.

### 4.2 Detalle de la propuesta #2 (`retr30`)

Es la alternativa si el operador decide que **OOS es el criterio principal** y acepta W4. Su OOS 610,04 es el mejor, pero su total 4.291,10 es 2.138,82 inferior al de 0,33 mercado y su W4 83,56 % incumple el gate de 70 %. El OOS +100,76 no es significativo (p=0,7546). **No es la primaria.**

### 4.3 Detalle de la propuesta #3 (sizing)

El sizing fijo 250/cap2 no cambia la señal; solo reduce tamaño y DD. El +433,70 all-record / +1.006,88 ejecutable y el DD −638,70 son un efecto de **composición de tamaño**, no de edge; p=0,4846. Se propone solo como **overlay de riesgo** si se adopta #1 o #2, no como mejora de rentabilidad por sí mismo.

### 4.4 Lo que no se propone

- **Límite real 0,33**: total 7.219,34, pero OOS 97,28 y 2× OOS 49,06; total in-sample (W1–W4 98,6 %). No pasa retención de OOS.
- **Límite real 0,34 / `retr30` límite**: OOS −145,70 / 215,04; no pasan.
- **Híbrido 0,33**: mismo OOS que mercado, pero 2.023,74 menos de total, 286,26 más de DD y 0,3010 menos de PF. Es el fallback del lock R33, no la recomendación.
- **0,34 mercado**: casi empate (total −161,30, OOS +34,02, ambos ruido), pero no supera a 0,33 en total/DD; se puede considerar si se prioriza W4 (55,28 % vs 64,35 %).
- **`tp30` / `mc5` / `signal_price` / rejilla exacta**: no son mejoras confirmadas; `signal_price` es sesgo, `tp30` es proxy y `mc5` es estático.

---

## 5. Límites y condiciones para promover un cambio

### 5.1 Lo que este informe no prueba

1. **In-sample:** W1–W6 se usaron para seleccionar; W5–W6 no es un holdout virgen. No hay forward, no hay live y el H1 sigue sellado.
2. **Mercado es un modelo:** asume fill a `next_open` en todas las señales, sin subastas, halts, parciales ni cola. No es un fill de bróker. El híbrido es el suelo conservador; el límite es otra orden.
3. **Barras de 1 minuto:** no hay ticks, libro ni microestructura; el DD y el PF dependen del OHLC.
4. **Cobertura de las 16 diferencias:** solo 5 tienen algún efecto medido; 11 no tienen efecto aislado, son inertes o son datos. No se puede descomponer causalmente la diferencia viva−original.
5. **Original física contaminada:** `profiles/backtest_real/config.json` tiene 210/24; la original canónica es el lock 150/12. No se usa la copia física.
6. **Potencia:** la muestra de 362 sesiones es corta para un edge de este tamaño; los p-valores de los contrastes de 0,33 vs `retr30`/0,34 no son significativos.

### 5.2 Condiciones para promover 0,33 mercado

No se toca la config ahora. Para promover:

1. **Pre-registro nuevo específico de mercado.** El lock existente `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md` prueba **R33 con `next_open` ejecutable/híbrido** (no-fills fuera), no mercado con todos los fills. No se edita ese lock; se crea uno nuevo con:
   - un brazo 0,33 mercado y un control 0,30 mercado;
   - la misma captura, costes 1×/2×, feed y ventana post-742 de 1.287 sesiones;
   - ledger de fills de mercado (todas las señales; reportar subastas/halts/parciales como no-fills reales, no imputar);
   - `can_execute=false` hasta que la fase 0 esté verificada.
2. **Muestra y potencia:** 1.287 sesiones post-742; la referencia de ~53 % de potencia y N80 ~2.427 sesiones es la del lock R33 híbrido (0,33−0,30). El brazo mercado debe recalcular su potencia en fase 0, porque su efecto y su varianza no son idénticos a los del híbrido. Un PASS solo habilita un **confirmatorio nuevo**; no adopta.
3. **Gates duros:** OOS 1× >0; OOS 2× >0; ex-W4 >0; W4 ≤70 %; DD 1×/2× ≤2.000; PF ≥1,10; expectancy >0; top trade ≤50 %; 5/6 bloques positivos; 4/6 con delta >0; ≥60 ops; integridad de fills 100 % conciliada; sin cambio de hash de config/feed/código.
4. **Paper/live:** 20 sesiones paper con la orden a mercado antes de considerar live; live solo tras confirmatorio y aprobación explícita. `live_enabled` sigue `false`.
5. **Kill-switch:** detener si DD ≥2.000 (1× o 2×), net 2× ≤0, OOS ≤0, ex-W4 ≤0, W4 >70 %, fill rate de mercado anómalo (subastas/halts no registrados), o cambio de hash de config/feed/código. No se alarga la muestra para rescatar un fallo.

### 5.3 Qué haría cambiar la recomendación

- Si el forward de 0,33 mercado **falla W4>70 % o DD>2.000**, se retira; no se rescata con 0,34 ni con el límite.
- Si el forward de 0,33 mercado es positivo pero **`retr30` mantiene OOS y mejora W4≤70 %**, `retr30` pasa a primaria; hoy no lo es (W4 83,56 %).
- Si el operador exige **ex-W4 máximo**, 0,34 mercado (ex-W4 2.803,34; W4 55,28 %) es la alternativa; su total es 161,30 inferior y la diferencia es ruido.
- Si se decide que el **límite real** es la orden correcta, su total 7.219,34 y su W4 58,29 % son atractivos, pero su OOS 97,28/2× 49,06 lo descalifican; no se promociona sin una muestra forward que repita el OOS.

---

## 6. Trazabilidad

| Artefacto | Uso | SHA-256 |
|---|---|---|
| `profiles/live_8765/config.json` | Config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | Original canónica | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/order_type_ledger_20261203/order_type_ledger_20261203.json` | Ledger mercado/híbrido/límite | `7039ebf8f89ffc843fbfe9faac2c2b7b45ac8fdf94d711b6f237e4c352027034` |
| `reports/no_fill_filter_20261203/limit_fill_20261203.json` | Fills límite real | `0de4741b0012abf54ab2830f28674c4686f59b3c9b8620b13990543d46932b92` |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | Baselines y no-fills | `810b15eb58392898f6dea504b4241dafb59b1698329350036034cc3bf18564ac` |
| `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` | `retr30` raw | `a2950000de9e3eed408065e47499d262226568f9a38bee99921db5eb785f5112` |
| `reports/no_fill_filter_20261203/trades_retr33_34_20261203.json` | Trades 0,33/0,34 | `552f57f6e7d15b1e7fc7adb2929feecc607b49310f3bcf77bf8d19780264ea17` |
| `reports/cierre_mision_8765_20261202/comparison_8765_20261202.json` | Viva vs original, diff y fill | `12228967b92c39c5ca98c5e76fd1e6523f063137d25b382d659656c7492ce716` |
| `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md` | Lock R33 híbrido, no ejecutado | `2beceeef302c3da3b4fe850255491d0802073219adb336a52ffe13e4aa82f28c` |
| `reports/ablacion_10_diferencias_20261129/matriz_ablacion_10_diferencias_20261129.json` | Matriz de ablación (diseño, efectos parciales) | — |
| `reports/strategy_improvement_proposal_20261203/config_diff_20261203.json` | Diff 16 filas con efecto | `37bc1107b239db05f4fa4a3fac5afade72a6a29087ae9db0ba2fc2108b73ba02` |
| `reports/strategy_improvement_proposal_20261203/robustness_20261203.json` | W1–W6 y bootstrap | `674e29272a178a352880e62e195d03bf4681cfec3eb23b51008896ad93fed95b` |
| `reports/strategy_improvement_proposal_20261203/hybrid_oos_20261203.json` | Bootstrap OOS de las variantes híbridas | `14a122e7b3c228d8e27890cf94e7ac3d0c8a5a4dbeaab0a9f3fa600669c30029` |

**Reproducción:** `analyze_robustness_20261203.py`, `analyze_hybrid_oos_20261203.py` y `build_config_diff_20261203.py` en esta carpeta; no reejecutan la estrategia. El bootstrap usa `research.validate_delta.block_bootstrap` con 20 sesiones, 10.000 remuestreos y semilla 20261203.

---

## 7. Cierre

**Recomendación única:** **0,33 con orden a mercado en `next_open`**, manteniendo el resto de la config viva. Es la configuración más rentable **robusta** de la evidencia disponible: 6.429,92 de total, 509,28 de OOS, 2.292,08 ex-W4 y 64,35 % de W4. No es el mejor total absoluto (el límite 0,33 da 7.219,34, pero su OOS es 97,28 y no se repite) ni el mejor OOS absoluto (`retr30` da 610,04, pero su W4 es 83,56 % y su OOS no es distinguible).

**No se cambia la config, no se abre la DB, no se consulta/reinicia el 8765 y no se ejecuta forward/LIVE.** La candidata requiere un pre-registro nuevo de ejecución a mercado; el lock R33 existente prueba el híbrido, no el mercado. Hasta que ese forward pase los gates de §5, la config viva se queda como está.

**Condición de kill-switch:** DD ≥2.000, net 2× ≤0, OOS ≤0, ex-W4 ≤0, W4 >70 % o integridad de fills rota → se detiene la candidata; no se rescata con 0,34, híbrido o límite.
