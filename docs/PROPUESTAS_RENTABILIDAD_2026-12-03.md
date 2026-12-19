# Propuestas de rentabilidad — 8765 vs original establecida

**Fecha:** 2026-12-03  
**Naturaleza:** análisis en solo lectura. No se editó `profiles/live_8765/config.json`, no se abrió la DB, no se hizo HTTP al 8765, no se reinició ni se tocó el proceso, no se enviaron órdenes y no se accedió al holdout H1.  
**Config viva:** `profiles/live_8765/config.json`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.  
**Informe base:** [`VALORACION_8765_VS_ORIGINAL_2026-12-03.md`](VALORACION_8765_VS_ORIGINAL_2026-12-03.md).  
**Cierre de referencia:** [`INFORME_CIERRE_RENTABILIDAD_8765_20261203.md`](../reports/cierre_rentabilidad_8765_20261203/INFORME_CIERRE_RENTABILIDAD_8765_20261203.md).

---

> **Corrección 2026-12-04:** este documento usa el clasificador de fills armado en `entry_ts`. El “9 no-fills”, `−806,24`, `+670,14` ejecutable y `p 0,4960` quedaron invalidados al armar el toque en `trigger_ts`: 0 no-fills, viva `+1.481,62`, original `+661,44`, `p 0,7266`; 0,33 corregido es `6.429,92`, W4 `64,35 %`, ex-W4 `+2.292,08`, OOS `+509,28`. Ver [`INFORME_COMPARACION.md`](../reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md) y [`VEREDICTO_RENTABILIDAD_8765_2026-12-04.md`](VEREDICTO_RENTABILIDAD_8765_2026-12-04.md). No usar estas cifras para decidir.

## 0. Resumen ejecutivo y ranking

La config viva **no demuestra ser más rentable que la original** en el ledger ejecutable: **−806,24 vs +670,14** (p 0,4960). Su titular de `signal_price` (4.883,88) incluye 9 no-fills que aportan **+2.287,86** y no son ejecutables. La conclusión no cambia: la viva no se promociona y la original queda como control, no como ganadora validada (OOS −1.886,74).

La mejor candidata medida es **0,33**, pero su resultado depende del ledger:

| Rank | Propuesta | Ledger | Neto 1× | Δ vs viva, mismo ledger | Ex-W4 | OOS | W4 % |
|---:|---|---|---:|---:|---:|---:|---:|
| **1** | **0,33 mercado** | todas las señales a `next_open` | **6.429,92** | **+4.948,30** | **2.292,08** | **509,28** | **64,35 %** |
| **2** | **0,33 híbrido** | ejecutable, sin no-fills | **4.406,18** | **+5.212,42** | **622,86** | **509,28** | **85,86 %** |
| **3** | **0,30 (`retr30`) híbrido** | ejecutable, sin no-fills | **3.200,96** | **+4.007,20** | **−384,82** | **610,04** | **112,02 %** |
| **4** | **TP3 (`tp_rr=3,0`) ejecutable** | ejecutable, sin no-fills; publicado entre paréntesis | **645,62** (3.518,16) | **+1.451,86** (2.036,54) | N/M | **−1.130,34** (+1,00 publicado) | N/M |

**Ranking final por rentabilidad esperada:** **0,33 mercado > 0,33 híbrido > 0,30 híbrido > TP3 ejecutable**.  
No se ordena por número de señales: 0,33 mercado tiene 72, 0,33 híbrido 65, 0,30 64 y TP3 72; TP3 queda último por su neto ejecutable y su OOS, no por frecuencia.

**Advertencia del #1:** 0,33 mercado es #1 solo si se acepta que **todas** las señales llenan a `next_open`. Los 7 no-fills que separan mercado de híbrido valen **+2.023,74**; sin fills reales, el resultado cae a 4.406,18 y W4 sube a 85,86 %. Con ledger ejecutable estricto, el #1 es **0,33 híbrido** y 0,33 mercado baja a #1 condicional.

**El forward de 742 sesiones solo puede pagar el contraste 0,33−0,382** (455 corregidas en híbrido / 589 en mercado). **No puede pagar** 0,33−0,30 (5.002 / 2.209), TP3−viva (2.251 / 2.370) ni 0,30−viva (1.743–2.629). Un forward de 742 no es un gate corregido para ninguna propuesta de alpha; solo es un pilot de ejecución y futilidad.

---

## 1. Base de comparación y método

### 1.1 Viva vs original

| Lectura | Viva 8/300 | Original 5/200/150/12 | Delta |
|---|---:|---:|---:|
| Neto `next_open` | +1.481,62 | +661,44 | +820,18 |
| Neto ejecutable | **−806,24** | **+670,14** | **−1.476,38** |
| PF ejecutable | 0,9080 | 1,1348 | −0,2268 |
| DD ejecutable | 2.676,36 | 1.967,82 | +708,54 |
| OOS ejecutable | −1.455,84 | −1.886,74 | +430,90 |
| All-in | −936,24 | +1.198,14 | −2.134,38 |
| No-fills | 9 / +2.287,86 | 1 / −8,70 | — |

El contraste ejecutable no es concluyente (p 0,4960; IC95 % [−5.611,57; +2.780,08]), pero la carga de la prueba está en la viva: su ventaja `next_open` es un artefacto de fills, no alpha. La original tampoco es una ganadora forward: pierde en OOS y en all-in OOS. Es el **control menos malo**, no una promesa.

### 1.2 Los tres ledgers que no se mezclan

- **`signal_price`:** P&L nativo del harness; incluye trades que nunca tocan su nivel. **No es ejecutable.**
- **Mercado:** todas las señales se valoran a `next_open`; asume fill completo en todas. Es el techo de la señal.
- **Híbrido/ejecutable:** se eliminan las señales `never_fillable_before_exit`; es el suelo conservador y el ledger que decide.

La diferencia 0,33 mercado − 0,33 híbrido es **2.023,74**: exactamente el P&L de los 7 no-fills. No es una mejora de señal ni un edge nuevo.

### 1.3 N80: definición y bootstrap

N80 es el número de sesiones para **80 % de potencia** contra `Δ=0`, manteniendo el efecto y el `SE` observados:

```text
N80 = sesiones * ((z_alfa + z_80) * SE_bootstrap / |Δ|)^2
```

- Bootstrap circular de bloques: **20 sesiones**, **10.000 réplicas**, semilla **20250102**, **362 sesiones**, delta pareado por sesión.
- **Nominal:** α = 0,05 a dos colas.
- **Corregido 32:** α = 0,05/32, el gate del registro canónico; factor 2,043× sobre el nominal.
- `SE` = desviación estándar de las réplicas bootstrap del total; no es la SE implícita del IC.
- `N80` se redondea al alza; `ops` usa la frecuencia observada (65/362 para 0,33 híbrido, 64/362 para 0,30, 72/362 para TP3).

El N80 es una proyección, no una garantía. Si el efecto forward es menor, el N80 crece con el cuadrado de la reducción.

---

## 2. N80 específico ya calculado

| Contraste | Δ USD | SE bootstrap | p | N80 nominal | N80 corregido 32 | Ops corregidas | 742 / N80 corregido |
|---|---:|---:|---:|---:|---:|---:|---:|
| **0,33 híbrido − 0,30 híbrido** | +1.205,22 | 1.118,76 | 0,2754 | **2.449** | **5.002** | **898** | **14,8 %** |
| 0,33 mercado − 0,30 mercado | +2.138,82 | 1.319,28 | 0,0774 | 1.082 | 2.209 | 439 | 33,6 % |
| **0,33 híbrido − 0,382 ejecutable** | +5.212,42 | 1.458,28 | <0,0001 | **223** | **455** | **82** | **163,1 %** |
| 0,33 mercado − 0,382 mercado | +4.948,30 | 1.575,23 | 0,0002 | 288 | 589 | 117 | 126,1 % |
| **TP3 − viva, publicado** | +2.036,54 | 1.268,19 | 0,0998 | **1.102** | **2.251** | **448** | **33,0 %** |
| **TP3 − viva, ejecutable** | +1.451,86 | 927,50 | 0,1170 | **1.160** | **2.370** | **471** | **31,3 %** |

**Reconciliación:** el pre-registro de 0,33−0,30 cita 2.427 nominales usando la SE implícita del IC (1.113,94); con la SD del bootstrap (1.118,76) salen 2.449. La diferencia es <1 % y no cambia la conclusión. El 2.427 **no es corregido**; el corregido es 5.002. El 1.287 del lock es el N80 de `retr30` frente a la viva, no el de 0,33−0,30.

**Nota de semilla:** la tabla usa seed 20250102 (p 0,0774 para 0,33 mercado−0,30). El artefacto `robustness_20261203.json` usa seed 20261203 y da p 0,0816; el N80 se mueve ≤1 sesión. Para 0,33 híbrido−0,30, p 0,2754 es el mismo en ambos.

---

## 3. Ranking y presupuesto de cada propuesta

### 3.1 #1 — 0,33 mercado (candidata principal, condicional a fills)

**Cambio:** `strategy.or_retracement_pct=0.33` y orden a mercado a `next_open`; el resto de la config viva no cambia.

| Métrica | Valor |
|---|---:|
| Neto 1× | **6.429,92** |
| Δ vs viva mercado | **+4.948,30** |
| Ex-W4 | **2.292,08** |
| OOS W5+W6 | **509,28** |
| W4 / neto | **64,35 %** |
| DD / PF | 1.438,12 / 1,9585 |
| Señales | 72 |

**Presupuesto N80:**

- Contra 0,30: **2.209 corregidas / 439 ops**; p 0,0774. 742 es **33,6 %** → **no paga**.
- Contra 0,382: **589 corregidas / 117 ops**; p 0,0002. 742 es **126,1 %** → **paga**, pero solo como gate de ejecución, no como prueba de edge.
- Contra 0,382 en híbrido: 455 / 82; también paga.

**Riesgo:** el ledger mercado no tiene auditoría de fills reales. Si la orden a mercado no llena en apertura, subastas o halts, el resultado se acerca al híbrido (4.406,18), no al mercado. No se promociona sin forward con fills reales.

### 3.2 #2 — 0,33 híbrido (ejecutable conservador)

**Cambio:** el mismo 0,33, pero el ledger elimina los 7 no-fills; es el suelo conservador.

| Métrica | Valor |
|---|---:|
| Neto 1× | **4.406,18** |
| Δ vs viva ejecutable | **+5.212,42** |
| Ex-W4 | **622,86** |
| OOS W5+W6 | **509,28** |
| W4 / neto | **85,86 %** |
| DD / PF | 1.724,38 / 1.6575 |
| Señales / fills | 72 / 65 |

**Presupuesto N80:**

- Contra 0,30: **5.002 corregidas / 898 ops**; p 0,2754. 742 es **14,8 %** → **no paga**.
- Contra 0,382: **455 corregidas / 82 ops**; p <0,0001. 742 es **163,1 %** → **paga**, pero es el baseline roto, no una prueba de 0,33.
- El total de 0,33 híbrido frente a 0,30 no es significativo (p 0,2754; IC95 % [−747,03; +3.619,55]).
- Ex-W4 622,86 con p 0,734: el nivel absoluto fuera de W4 no se distingue de cero. W4 85,86 % incumple el gate de 70 %.

### 3.3 #3 — 0,30 (`retr30`) híbrido (control/alternativa OOS)

**Cambio:** `or_retracement_pct=0.30`; sin otros cambios. Es el control de 0,33, no una segunda oportunidad.

| Métrica | Valor |
|---|---:|
| Neto 1× | **3.200,96** |
| Δ vs viva ejecutable | **+4.007,20** |
| Ex-W4 | **−384,82** |
| OOS W5+W6 | **610,04** |
| W4 / neto | **112,02 %** |
| DD / PF | 1.913,68 / 1,4978 |
| Señales / fills | 68 / 64 |

**Presupuesto N80 (existente, no es el 0,33−0,30):**

- `retr30` vs viva, fill-adjusted corregido: **1.743 / 303 ops**.
- `retr30` vs viva, publicado corregido: **2.629 / 494 ops**.
- 742 es **28,2–42,6 %** → **no paga**.
- Su OOS es mejor que el de 0,33 (610,04 vs 509,28), pero su ex-W4 es negativo y su W4 es 112,02 %. Es alternativa OOS/control, no primaria.

### 3.4 #4 — TP3 (`tp_rr=3,0`) ejecutable

**Cambio:** `strategy.tp_rr=3.0`; sin otros cambios.

| Ledger | Ops | Neto | Δ vs viva | OOS |
|---|---:|---:|---:|---:|
| Publicado (`next_open`) | 72 | 3.518,16 | +2.036,54 | +1,00 |
| **Ejecutable** | 65 | **645,62** | **+1.451,86** | **−1.130,34** |

El titular publicado incluye 7 no-fills que aportan **+2.872,54**; al excluirlos, la ventaja cae a 645,62 y el OOS es negativo. **No se rankea por el publicado.**

**Presupuesto N80:**

- Publicado: **2.251 corregidas / 448 ops**; p 0,0998; 742 es **33,0 %** → **no paga**.
- Ejecutable: **2.370 corregidas / 471 ops**; p 0,1170; 742 es **31,3 %** → **no paga**.
- No sostiene un trial propio mientras 0,33/0,30 sigan vivos; si se contrasta, exigir ejecutable >0, OOS >0, DD <2.000 y p<0,05.

### 3.5 Overlay de sizing 250 USD / cap 2 (fuera del ranking de alpha)

No es una propuesta de señal ni compite por rentabilidad: **+1.006,88 ejecutable**, **DD −638,70**, p **0,4846**. Es composición de tamaño, no edge. No tiene N80 propio; si se prueba, va como overlay de riesgo sobre una candidata ya validada, con su lock de 20–30 señales/6 meses y gates de +300 USD, PF ≥1,25, DD ≤1.800 e IC90 pareado >0. No se suma a 0,33 sin una medición conjunta.

---

## 4. Qué puede pagar y qué no el forward de 742

### 4.1 Cobertura directa

| Contraste | N80 corregido | 742 / N80 | ¿Paga? |
|---|---:|---:|---|
| 0,33 híbrido − 0,382 ejecutable | 455 | 163,1 % | **Sí** |
| 0,33 mercado − 0,382 mercado | 589 | 126,1 % | **Sí** |
| 0,33 mercado − 0,30 mercado | 2.209 | 33,6 % | **No** |
| 0,33 híbrido − 0,30 híbrido | 5.002 | 14,8 % | **No** |
| TP3 − viva publicado | 2.251 | 33,0 % | **No** |
| TP3 − viva ejecutable | 2.370 | 31,3 % | **No** |
| `retr30` − viva | 1.743–2.629 | 28,2–42,6 % | **No** |

**Única frase operativa:** 742 paga **0,33−0,382** y nada más. No paga la comparación que decide (0,33−0,30) ni TP3. No se puede presentar un forward de 742 como confirmatorio de 0,33.

### 4.2 Condición numérica para que 742 sea suficiente

Con α corregido, a 742 sesiones el MDE80 es `2,7973 × SE` (porque `z_suma_corr=4,0044` y `sqrt(362/742)=0,6985`):

| Contraste | Δ actual | SE | MDE80 a 742 | Δ/SE actual | ¿742 paga? |
|---|---:|---:|---:|---:|---|
| 0,33 híbrido − 0,30 híbrido | 1.205,22 | 1.118,76 | **3.130** | **1,08** | **No** |
| 0,33 mercado − 0,30 mercado | 2.138,82 | 1.319,28 | **3.690** | 1,62 | **No** |
| 0,33 híbrido − 0,382 ejecutable | 5.212,42 | 1.458,28 | **4.079** | 3,57 | **Sí** |
| 0,33 mercado − 0,382 mercado | 4.948,30 | 1.575,23 | **4.406** | 3,14 | **Sí** |
| TP3 − viva publicado | 2.036,54 | 1.268,19 | **3.548** | 1,61 | **No** |
| TP3 − viva ejecutable | 1.451,86 | 927,50 | **2.595** | 1,57 | **No** |

Para que 742 sea suficiente en 0,33−0,30 híbrido, el delta forward debe ser **≥3.130 USD** o el SE debe caer a **≤431** (desde 1.118,76, una reducción del 61,5 %). En mercado, el umbral es **≥3.690** o **SE≤765**. En TP3 ejecutable, **≥2.595** o **SE≤519**. Esas reducciones de SE no son creíbles con la información actual: el delta de 0,33−0,30 está repartido en 36 de 59 señales comunes, no en unos pocos outliers.

---

## 5. Palancas de mercado que se descartan

| Palanca | Por qué se descarta |
|---|---|
| **`signal_price` / no-fills como P&L** | No es ejecutable. La viva debe +2.287,86 a 9 no-fills; 0,33 debe +2.023,74 a 7. Contarlos convierte un artefacto de fill en una mejora falsa. |
| **Mezclar híbrido y mercado** | La diferencia 0,33 mercado − híbrido es 2.023,74, exactamente los no-fills. No es alpha; sin auditoría de fills reales no se puede cobrar el mercado. |
| **0,382 como test de 0,33** | 0,33−0,382 da 223/455 y 742 lo paga, pero el 0,382 ejecutable es −806,24 y su ex-W4 −3.053,70. Es un **baseline roto**; sirve como gate de ejecución, no como prueba de edge. |
| **Orden límite real 0,33** | Total 7.219,34, pero OOS 97,28 y 2× OOS 49,06; 98,6 % del total está en W1–W4. No pasa la retención OOS (305,02). |
| **TP3 publicado** | 3.518,16 es el titular; el ejecutable es 645,62 y el OOS −1.130,34. 7 no-fills aportan +2.872,54. No se rankea por el publicado. |
| **0,34 como primaria** | Total 3.748,36; ex-W4 637,60; OOS 543,30; casi empate con 0,33, pero no lo supera y añade otra celda/ familia. Es contraste de robustez, no primaria. |
| **0,30 como primaria** | OOS 610,04 es el mejor, pero ex-W4 −384,82 y W4 112,02 % en híbrido. Es control/alternativa OOS, no la primaria. |
| **Sizing 250/cap 2 como edge** | +1.006,88 y DD −638,70, pero p 0,4846; es composición de tamaño, no alpha. Solo overlay de riesgo. |
| **SL, contratos, validez, retest, trigger** | Sin efecto aislado concluyente; no se pueden sumar como causas ni rankear como mejoras. |
| **W4 como prueba** | 0,33 híbrido tiene 85,86 % del neto en W4; su ex-W4 622,86 tiene p 0,734. W4 es un riesgo de régimen, no una validación. |

---

## 6. Propuesta concreta para atacar el cuello de botella (N80 ≈5.000)

### 6.1 V1 — Forward secuencial con futilidad en 742 y confirmatorio en 5.002

No se puede reducir honestamente 5.002 a 742. Lo que sí se puede hacer es **no gastar 5.002 sesiones si el pilot de 742 no es prometedor**:

1. **Etapa 1 — 742 sesiones.** Objetivo primario: **0,33 vs 0,382 ejecutable** (N80 455; 742 paga). Es un gate de ejecución, no de edge. Objetivo secundario: **futilidad de 0,33 vs 0,30**.
2. **Regla de futilidad:** si el delta de 0,33−0,30 a 742 es **<3.130 USD** (híbrido) o **<3.690 USD** (mercado), **parar**. La potencia condicional al efecto observado sería <80 %; no se compran 4.260 sesiones más. Si es **≥3.130/3.690**, continuar.
3. **Etapa 2 — hasta 5.002 sesiones** (4.260 adicionales), solo si la Etapa 1 pasa. Presupuesto: **898 ops** híbridas / **439 ops** mercado. Análisis único al cierre, α corregido 0,05/32, sin alargar la muestra.
4. **Condición de rentabilidad:** 0,33 solo es adoptable si la Etapa 2 muestra **ex-W4 absoluto >0** (no solo delta), **W4 ≤70 %**, **OOS 1× y 2× >0**, **DD ≤2.000**, **PF ≥1,10**, **5/6 bloques positivos**, **top trade ≤50 %** y **≥60 ops**. Si falla, se retira; no se rescata con 0,34, límite o TP3.

Esta es la propuesta que ataca el cuello de botella: **convierte 742 en un pilot de futilidad, no en un gate corregido**, y reserva las 5.002 para el único caso en que el efecto observado justifica el gasto.

### 6.2 V2 — Sustituir el contraste fácil por una secuencia de dos preguntas

- **Pregunta 1 (742):** ¿0,33 mejora la **ejecución** frente al 0,382 roto? N80 455/589; sí se puede pagar. Si falla, no hay nada que confirmar.
- **Pregunta 2 (5.002):** ¿0,33 mejora la **señal** frente a 0,30? N80 5.002/898; solo se paga si la Etapa 1 pasa y el delta de 0,33−0,30 a 742 es ≥3.130.
- **No** se usa la Pregunta 1 como promoción. La Pregunta 1 es un filtro de ejecución; la Pregunta 2 es la confirmación.

Alternativa exploratoria: un **test de tendencia/dosis-respuesta** pre-registrado sobre la rejilla 0,28–0,34, en lugar de un pairwise 0,33−0,30. Condición numérica: el efecto/SE de la tendencia a 362 sesiones debe ser **≥2,80** para que 742 tenga 80 % de potencia corregida. Con el pairwise actual (1,08) y una rejilla no monótona, es improbable; se admite solo como análisis secundario, nunca como primario.

### 6.3 V3 — Reducción de varianza/SE (evaluada y no suficiente por sí sola)

- **Diseño:** parear 0,33 y 0,30 por sesión y estratificar por régimen/volatilidad del OR; estimar el delta estratificado con bootstrap de bloques.
- **Condición para que 742 baste:** el SE pooled debe caer de 1.118,76 a **≤431** (61,5 % de reducción) manteniendo el delta de 1.205,22. Es un listón muy alto.
- **Evidencia en contra:** el delta no está en unos pocos outliers; 36 de 59 señales comunes tienen delta distinto, y el neto común aporta +1.376,70. Un recorte de outliers o una estratificación descriptiva no reduce el SE lo suficiente.
- **Veredicto:** la reducción de varianza sirve para explicar heterogeneidad, **no** para rescatar 742 como confirmatorio. No se propone como primaria.

---

## 7. Qué NO hacer

1. **No usar 1.287 sesiones como gate corregido de 0,33−0,30.** Es 25,7 % del N80 corregido (5.002); el 53 % de potencia que cita el pre-registro es nominal, no corregido.
2. **No reutilizar el 1.287 del lock como si fuera el N80 de 0,33−0,30.** Ese lock es `retr30` frente a la viva; el contraste 0,33−0,30 es otro y necesita 2.449 nominal / 5.002 corregido.
3. **No mezclar ledger híbrido y mercado.** La diferencia es 2.023,74 de no-fills; no es alpha. Si se propone orden a mercado, exigir auditoría de fills reales y reportar ambos ledgers.
4. **No promocionar 0,33 con el test 0,33−0,382.** N80 223/455 es fácil porque el 0,382 es un baseline roto (−806,24; ex-W4 −3.053,70). Es un gate de ejecución, no una prueba de edge.
5. **No contar no-fills ni usar `signal_price` como P&L.** 9 no-fills de la viva (+2.287,86) y 7 de 0,33 (+2.023,74) no son cobrables.
6. **No usar 742 para afirmar 0,33−0,30 o TP3.** 742 es 14,8 % del N80 corregido de 0,33−0,30 híbrido y 31,3 % del de TP3 ejecutable.
7. **No rankear por número de señales ni por el titular publicado.** 0,33 mercado tiene 72 señales, TP3 72, 0,33 híbrido 65; el orden es por neto ejecutable/efecto y SE, no por frecuencia.
8. **No usar W4 como prueba.** 0,33 híbrido tiene 85,86 % del neto en W4; ex-W4 622,86 con p 0,734. W4 es concentración, no validación.
9. **No hacer múltiples intentos (0,33, 0,34, límite, TP3) sin corrección.** Aumenta la familia y convierte un p 0,05 en ruido; el α corregido 0,05/32 ya es el gate.
10. **No tocar la config ni el 8765.** No se ejecuta forward, backtest, replay, captura, DB ni órdenes en esta misión. No se edita `profiles/live_8765/config.json` ni el lock R33.
11. **No llamar “validada” a la original.** Tiene +670,14 ejecutable, pero OOS −1.886,74 y all-in OOS −1.031,24; es el control menos malo, no una ganadora forward.
12. **No usar `data/config.json` ni `profiles/backtest_real/config.json` como si fueran la viva o la original.** La original canónica es `docs/protocolo_backtest.lock.json#settings`; las copias físicas están contaminadas con 210/24 o 10/300.

---

## 8. Verificación

**Leído de vuelta:** el informe se releyó después de escribirlo. La tabla N80 se contrastó con los artefactos y con el bootstrap recalculado en esta sesión:

- 0,33−0,30 híbrido: **2.449 nominal / 5.002 corregido / 898 ops**.
- 0,33−0,30 mercado: **1.082 / 2.209 / 439 ops**.
- 0,33−0,382 híbrido: **223 / 455 / 82 ops**.
- 0,33−0,382 mercado: **288 / 589 / 117 ops**.
- TP3−viva publicado: **1.102 / 2.251 / 448 ops**.
- TP3−viva ejecutable: **1.160 / 2.370 / 471 ops**.
- `retr30`−viva: **1.743–2.629 / 303–494 ops** (existente; no es el 5.002 de 0,33−0,30).

**Comprobaciones de no mutación:** config viva con hash `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, el mismo de la captura; PID 16016 escuchando en `127.0.0.1:8765`; **0** peticiones HTTP, **0** aperturas de DB, **0** órdenes y **0** reinicios. El `git status` muestra `M` en `profiles/live_8765/config.json` porque la config viva difiere de HEAD; **no es una escritura de esta pasada**. Solo se añadió este informe; no se modificaron config, locks, perfiles, ventanas, feeds ni artefactos de bootstrap.

**Comprobación de cifras:** 12/12 valores N80 (nominal y corregido) recalculados desde Δ/SE coinciden; las 6 filas de la tabla §2 y los 6 valores de `ops` coinciden con los artefactos citados. La tabla de MDE usa `2,7973 × SE`, con `z_suma_corr=4,0044` y `sqrt(362/742)=0,6985`.

**Fuentes de los cálculos:** `reports/no_fill_filter_20261203/trades_retr33_34_20261203.json`; `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json`; `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json`; `reports/autoloop/_delta_calendar.json`; `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl`; `reports/cierre_mision_8765_20261129/cierre_mision_8765_20261129.json`; `reports/n80_canonico_20261129/n80_canonico_20261129.json`; `reports/strategy_improvement_proposal_20261203/robustness_20261203.json`.

---

## 9. Cierre

**Ranking final:** **0,33 mercado > 0,33 híbrido > 0,30 híbrido > TP3 ejecutable**. El sizing 250/cap2 queda fuera: es overlay de riesgo, no alpha.

**Decisión:** no se toca la config ni el 8765. Si se gasta un forward, que sea **secuencial**: 742 como gate de ejecución/futilidad y 5.002 como confirmatorio de 0,33−0,30. El 742 solo paga 0,33−0,382; no paga la comparación que decide.
