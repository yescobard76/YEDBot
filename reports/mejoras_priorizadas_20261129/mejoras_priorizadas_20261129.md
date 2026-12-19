# Mejoras de estrategia priorizadas por R/DD-R

> **Actualización 2026-12-03 — fill límite real.** Ranking histórico previo al fill límite. La orden límite en `signal_entry` **NO está validada**: 0,33/0,34 llenan **14/15** (no 15/15), suben el total a **7.219,34 / 6.172,02** pero bajan OOS a **97,28 / −145,70** y fillable **−381,08 / −732,58**; todo el gain nuevo es W1–W4 in-sample. La fila `R + limit_passive` es una hipótesis a validar, no una mejora aplicable. La alternativa que conserva OOS es el baseline `next_open` + haircut (**4.406,18 / 3.748,36**; OOS **509,28 / 543,30**). Ver `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` §3.6.1.

**Run:** `MEJORAS-PRIORIZADAS-20261129` · **Schema:** `mejoras-priorizadas-20261129-v1`  
**Fecha:** 2026-11-29 · **Muestra:** 90 sesiones, 2025-01-14 -> 2026-06-17, sin H1.  
**Naturaleza:** solo lectura sobre el ledger y la auditoría de fase 0. No se consultó el 8765 ni su DB, no se leyó `data/bars.csv` ni H1, no se escribió config ni artefactos de fase 0. Sin commit.

## 0. Veredicto

- **Prioridad 1 (aplicar): R retr30 + sizing 1 %/2 contratos.** 12,497 R, RDD_R 1,348, USD 1c 1.735,14, USD 250 1.919,58. Recupera **2.725,82 USD** frente a la manual dinámica y **1.788,70 USD** frente a 1 contrato. Es la mejor mejora de señal que no depende de un modelo de fill pasivo; su OOS es ≈0 (−0,066 R), no positivo.
- **Prioridad 2 (validar, no aplicar aún): R retr30 + limit_passive.** 22,303 R, RDD_R 2,369, USD 250 4.568,70; es la mayor R/DD-R medida y tiene OOS positivo, pero cambia el modelo de fill (63/68, 5 no-fills) y no es deployment-ready.
- **Si la entrada manual no se puede cambiar: exclusión 11:30–12:30 + sizing 1 %/2.** 3,166 R, RDD_R 0,545, USD 250 842,62; recupera 1.648,86 USD frente a la manual dinámica, pero solo +121,98 USD son edge: el resto es sizing/mezcla.
- **Alternativa si se prioriza OOS/DD sobre R total: R + mediodía.** 11,604 R, RDD_R 1,390, USD 250 1.861,80, OOS 0,327 R; cuesta 0,893 R frente a R y el corte es post-hoc.
- **El agujero principal es sizing:** el sizing 1 %/2 sobre L recupera 1.316,86 USD frente al dinámico sin mover R (2,211 R; RDD 0,234). La mejora de edge de L es pequeña; la de R es la que cambia el R total.
- **No aplicar:** operar solo cortos, no operar jueves o filtrar por ancho del OR. Son mejoras medidas pero post-hoc, con OOS negativo; se documentan en la sección 5.

## 1. Base, normalización y método

- **Base L manual:** 8/300/210/24, TP2, `or_retracement`/`touch`, `next_open`. Set ejecutable: 63 ops (de 72 publicadas; 9 no-fills). R 2,211, RDD_R 0,234, DD-R 9,462, USD 1c 130,88, USD dinámico -806,24.
- **R neto** = `(net_pnl / qty) / (|fill − stop| × 2,00)`; incluye fees. **DD-R** = máximo drawdown de la curva de R neto por `exit_ts`. **RDD_R** = R total / DD-R.
- **USD 1c** = `net_pnl / qty`. **USD 250** = P&L con `qty = max(1, min(2, floor(250 / riesgo_1c)))`; respeta el tope de 1 % de 25.000 y no es una normalización `R × 250`.
- **Deltas:** `total = USD_250 − base`; `edge = USD_1c − base_1c`; `sizing = total − edge`. El componente sizing incluye la política de qty y, en filtros, la mezcla de qty de los trades que quedan.
- **Primario:** set ejecutable `next_open` (sin los IDs `never_fillable_before_exit`). **Sensibilidad:** publicado. **Ejecución:** `limit_passive` es un modelo de fill distinto y se marca como tal.

### 1.1 Dependencia de no-fills

| Brazo | Ops publicadas | Ops ejecutables | No-fills | R publicado | R ejecutable | R no-fill | % del R publicado |
|---|---:|---:|---:|---:|---:|---:|---:|
| L manual | 72 | 63 | 9 | 9,891 | 2,211 | 7,680 | 77,65 % |
| R retr30 | 68 | 64 | 4 | 16,089 | 12,497 | 3,592 | 22,33 % |
| R + mediodía | 49 | 47 | 2 | 12,757 | 11,604 | 1,153 | 9,04 % |
| L + mediodía | 44 | 36 | 8 | 9,961 | 3,166 | 6,794 | 68,21 % |
| TP3/tp30 | 72 | 65 | 7 | 16,555 | 8,147 | 8,408 | 50,79 % |

**Lectura:** la manual debe el 77,65 % de su R publicado a 9 no-fills; R retr30 baja al 22,33 %. El filtro de mediodía sobre L deja 8 no-fills y el 68,21 % del R publicado sigue sin ser ejecutable: mejora el set ejecutable, no la dependencia de no-fills. R+mediodía baja al 9,04 %.

## 2. Ranking de mejoras medidas (1×)

| # | Mejora | Tipo | Estado | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | R + limit_passive | execution | validate | 63 | 22,303 | 0,3540 | 1,743 | 9,416 | 2,369 | 2.427,38 | 4.568,70 | 2,232 |
| 2 | R + mediodía | edge | alternative | 47 | 11,604 | 0,2469 | 1,554 | 8,350 | 1,390 | 1.604,72 | 1.861,80 | 0,327 |
| 3 | R retr30 | edge+sizing | primary | 64 | 12,497 | 0,1953 | 1,411 | 9,274 | 1,348 | 1.735,14 | 1.919,58 | -0,066 |
| 4 | L + limit_passive | execution | control | 64 | 9,489 | 0,1483 | 1,252 | 7,379 | 1,286 | 837,14 | 1.815,42 | -5,247 |
| 5 | L + mediodía | edge+sizing | fallback | 36 | 3,166 | 0,0879 | 1,163 | 5,806 | 0,545 | 252,86 | 842,62 | -0,155 |
| — | Sizing 1 %/2 (sizing) | sizing | sizing | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 510,62 | -7,343 |
| — | 2 contratos fijo (sizing) | sizing | sizing | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 199,64 | -7,343 |
| — | 1 contrato fijo (sizing) | sizing | sizing | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 130,88 | -7,343 |

**Lectura:** R/DD-R solo ordena las mejoras de edge/ejecución. El sizing no puede mover R/DD-R: por construcción deja R y DD-R iguales y solo cambia USD y DD en USD; por eso se ordena aparte por USD recuperado. El filtro de mediodía sobre R (RDD 1,390) supera levemente a R (1,348), pero cuesta 0,893 R y es post-hoc; R sigue siendo la opción primaria por R total y simplicidad.

**Ranking bruto vs prioridad.** La tabla está ordenada por RDD_R bruto. R+limit_passive (2,369) es el primero, pero cambia el modelo de fill: pasa a validación, no a aplicación. R+mediodía (1,390) supera a R (1,348) por 0,042 RDD, pero el corte es post-hoc, elimina 17 ops y cuesta 0,893 R; se queda como alternativa. La prioridad de la sección 0 aplica un descuento explícito por sobreajuste/ejecución, no una preferencia.

## 3. Deltas frente a la manual (1×)

| Mejora | ΔR | ΔDD-R | ΔRDD_R | ΔUSD vs L dinámico | edge | sizing/mezcla | ΔUSD vs L 1c | edge | sizing/mezcla |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R + limit_passive | 20,092 | -0,046 | 2,135 | 5.374,94 | 2.296,50 | 3.078,44 | 4.437,82 | 2.296,50 | 2.141,32 |
| R + mediodía | 9,393 | -1,112 | 1,156 | 2.668,04 | 1.473,84 | 1.194,20 | 1.730,92 | 1.473,84 | 257,08 |
| R retr30 | 10,286 | -0,188 | 1,114 | 2.725,82 | 1.604,26 | 1.121,56 | 1.788,70 | 1.604,26 | 184,44 |
| L + limit_passive | 7,278 | -2,083 | 1,052 | 2.621,66 | 706,26 | 1.915,40 | 1.684,54 | 706,26 | 978,28 |
| L + mediodía | 0,956 | -3,656 | 0,312 | 1.648,86 | 121,98 | 1.526,88 | 711,74 | 121,98 | 589,76 |
| Sizing 1 %/2 | 0,000 | 0,000 | 0,000 | 1.316,86 | 0,00 | 1.316,86 | 379,74 | 0,00 | 379,74 |
| 2 contratos fijo | 0,000 | 0,000 | 0,000 | 1.005,88 | 0,00 | 1.005,88 | 68,76 | 0,00 | 68,76 |
| 1 contrato fijo | 0,000 | 0,000 | 0,000 | 937,12 | 0,00 | 937,12 | 0,00 | 0,00 | 0,00 |

**Identidad:** `total = edge + sizing` en las dos bases. El edge es el mismo en ambas; lo que cambia es el punto de partida (qty histórica vs 1 contrato). En la manual, el sizing aporta casi todo el USD recuperado; en R, el edge aporta 1.604,26 y el sizing 1.121,56. En R/L + `limit_passive`, la columna edge incluye el cambio de precio de fill y la selección de fills; no es edge de señal puro.

**Presupuesto vs qty histórica.** R histórico usa qty media 2,28 y un riesgo planificado máximo de 393,72; por eso su USD dinámico 3.200,96 no es comparable al tope de 250. El paquete 1 %/2 baja el riesgo planificado máximo a 250,00 y el USD 250 a 1.919,58, pero sigue recuperando 2.725,82 frente a L. En las filas de sizing, USD 250 es el P&L de la política indicada; en `1 contrato fijo` no se usa el tope completo.

## 4. Fichas de las mejoras principales

### R retr30 + sizing 1 %/2 contratos (`R_retr30`)

**Cambio:** Entrada retr30 (retroceso del 30 % del OR) en vez de touch; mismo 8/300/210/24 y TP2; sizing 1 % con máximo 2 contratos.  
**Mecanismo:** Esperar un retroceso antes de entrar mejora el precio y evita el primer toque; el sizing fijo al 1 % elimina la qty histórica.  
**Por qué:** 12,497 R y RDD 1,348 frente a 2,211 R y 0,234 de la manual; USD 1c 1.735,14 frente a 130,88; el 77,65 % del R publicado de L dependía de 9 no-fills, en R baja al 22,33 %. Es la mejor mejora de señal que no depende de un modelo de fill pasivo.  
**Evidencia:** next_open ejecutable, 64 ops; **sobreajuste:** medio: retr30 ya estaba en la familia de variantes y el OOS es ≈0 (−0,066 R), no positivo.

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 64 | 12,497 | 0,1953 | 1,411 | 9,274 | 1,348 | 1.735,14 | 1.919,58 | -0,066 | 2.725,82 | 1.604,26 | 1.121,56 |
| 2× | 64 | 11,025 | 0,1723 | 1,355 | 9,559 | 1,153 | 1.599,78 | 1.817,64 | -0,348 | 3.010,12 | 1.605,02 | 1.405,10 |

### R retr30 + ejecución limit_passive + sizing 1 %/2 contratos (`R_passive`)

**Cambio:** Misma señal R retr30; cambiar el fill de next_open a limit_passive; sizing 1 % de 25.000, máximo 2 contratos.  
**Mecanismo:** Orden límite pasiva en vez de fill a next_open; 63/68 fills, 5 no-fills; el precio de entrada mejora.  
**Por qué:** Es la mayor R/DD-R medida: 22,303 R y RDD 2,369; el OOS W5-W6 también es positivo (+2,232 R). Pero cambia el modelo de fill y tiene 5 no-fills: no es una señal nueva ni un resultado ejecutable sin forward.  
**Evidencia:** limit_passive persistido, 63 fills de 68; **sobreajuste:** modelo de fill / no-fill.

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 63 | 22,303 | 0,3540 | 1,743 | 9,416 | 2,369 | 2.427,38 | 4.568,70 | 2,232 | 5.374,94 | 2.296,50 | 3.078,44 |
| 2× | 63 | 21,077 | 0,3346 | 1,687 | 9,673 | 2,179 | 2.324,76 | 4.372,40 | 1,972 | 5.564,88 | 2.330,00 | 3.234,88 |

### Manual + exclusión 11:30–12:30 + sizing 1 %/2 (`L_lunch`)

**Cambio:** Manual 8/300/210/24 sin entradas 11:30–12:30 ET; sizing 1 %/2.  
**Mecanismo:** Evita la franja donde se concentran stops; el sizing fijo corrige la qty histórica.  
**Por qué:** 3,166 R y RDD 0,545 frente a 2,211 R y 0,234; USD 1c 252,86; USD 250 842,62. La mayor parte del USD recuperado es sizing/mezcla (+1.526,88 de +1.648,86), no edge (+121,98). El OOS queda ≈0 (−0,155 R) y el 68,21 % del R publicado sigue siendo no-fill.  
**Evidencia:** next_open ejecutable, 36 ops; **sobreajuste:** alto: corte horario post-hoc; 36 ops; p 0,4268/0,3718 en el cierre previo.

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 36 | 3,166 | 0,0879 | 1,163 | 5,806 | 0,545 | 252,86 | 842,62 | -0,155 | 1.648,86 | 121,98 | 1.526,88 |
| 2× | 36 | 2,239 | 0,0622 | 1,113 | 6,324 | 0,354 | 176,22 | 709,74 | -0,334 | 1.902,22 | 181,46 | 1.720,76 |

### Sizing 1 % de 25.000 con máximo 2 contratos (`L_risk2`)

**Cambio:** qty = max(1, min(2, floor(250 / (|fill−stop|×2)))); misma señal y salida.  
**Mecanismo:** Presupuesto de riesgo fijo al 1 %; no usar la qty histórica que concentraba tamaño en los peores trades.  
**Por qué:** No cambia R ni DD-R (2,211 R; RDD 0,234), pero recupera +1.316,86 USD frente al dinámico y +379,74 frente a 1 contrato; DD en USD 1.492,80 frente a 2.676,36 dinámico. Es el parche directo al agujero de sizing.  
**Evidencia:** next_open ejecutable, 63 ops; qty media 1,78; **sobreajuste:** bajo en la regla; el R subyacente sigue siendo in-sample y OOS negativo (−7,343 R).

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 510,62 | -7,343 | 1.316,86 | 0,00 | 1.316,86 |
| 2× | 63 | 0,469 | 0,0074 | 1,012 | 10,117 | 0,046 | -5,24 | 266,74 | -7,705 | 1.459,22 | 0,00 | 1.459,22 |

### Tope fijo de 1 contrato (`L_one`)

**Cambio:** qty = 1 en todos los trades.  
**Mecanismo:** Elimina la asignación de qty; el P&L es exactamente el edge por contrato.  
**Por qué:** USD 130,88 y DD 851,68; recupera +937,12 USD frente al dinámico, pero deja 379,74 USD sobre la mesa frente al sizing 1 %/2. Es la opción conservadora si el DD manda.  
**Evidencia:** next_open ejecutable, 63 ops; **sobreajuste:** bajo; R in-sample.

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 130,88 | -7,343 | 937,12 | 0,00 | 937,12 |
| 2× | 63 | 0,469 | 0,0074 | 1,012 | 10,117 | 0,046 | -5,24 | -5,24 | -7,705 | 1.187,24 | 0,00 | 1.187,24 |

## 5. Rechazadas por sobreajuste (medidas, no recomendadas)

| Mejora | Ops | R | RDD_R | USD 250 | OOS R | Motivo |
|---|---:|---:|---:|---:|---:|---|
| Operar solo cortos | 28 | 3,556 | 0,690 | 601,28 | -1,985 | Sobreajuste direccional y OOS negativo. |
| No operar los jueves | 50 | 11,377 | 1,615 | 1.772,40 | -3,290 | Sobreajuste por día de la semana; OOS negativo. |
| Filtrar ancho del OR > 0,0606 % | 38 | 5,746 | 0,949 | 889,42 | -4,451 | Umbral post-hoc; OOS negativo. |

Estas filas no son propuestas: se incluyen para documentar que el ranking bruto por R/DD-R puede coronar cortes post-hoc. Un filtro de calendario o de dirección con 13–38 operaciones y OOS negativo no es una mejora estructural.

### 5.1 Política de salida TP3 (medida, rechazada)

| Coste | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | USD 250 | OOS R | ΔUSD vs dyn | edge | sizing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x | 65 | 8,147 | 0,1253 | 1,210 | 9,561 | 0,852 | 480,40 | 1.091,40 | -5,816 | 1.897,64 | 349,52 | 1.548,12 |
| 2x | 65 | 6,352 | 0,0977 | 1,160 | 10,131 | 0,627 | 343,80 | 848,30 | -6,180 | 2.040,78 | 349,04 | 1.691,74 |

TP3 mejora el punto frente a L (8,147 R y RDD 0,852) pero el OOS es negativo y el cierre previo ya lo descartó; no supera a R. Se conserva como evidencia de que la política de salida no es el cuello de botella.

Frente a L 1c: 960,52 / 853,54 USD; edge 349,52 / 349,04 y sizing 611,00 / 504,50.

## 6. Lo que no se puede medir con este ledger

- **Garantizar fill con orden a mercado y eliminar los no-fills.** Sustituir la orden límite/touch por una orden que siempre ejecute. *No medible:* El ledger no contiene el P&L de una orden a mercado a otro precio; los modelos market_cap/limit_marketable persistidos tienen 101/98 no-fills de 144 filas y no representan un fill garantizado. Requiere re-simulación de fills.
- **Stop a breakeven, parcial en 1R o trailing.** Gestionar la salida con el recorrido intra-trade. *No medible:* El ledger solo guarda fill, stop, target y exit; no hay path intra-trade para recalcular una salida condicional. Requiere re-simulación con barras.
- **Gating por régimen de volatilidad o tendencia.** No operar en regímenes de alta volatilidad o tendencia contraria. *No medible:* El ledger no tiene etiquetas de régimen (VIX, ATR, tendencia). El ancho del OR es un proxy medible pero su corte es post-hoc; ver la tabla de rechazos.
- **Gating por semana W1-W4 / W5-W6.** Operar solo las ventanas con edge y evitar W5-W6. *No medible:* W5-W6 es el OOS; elegir no operarlas después de ver el resultado es look-ahead y no es una regla ejecutable. No se cuantifica como mejora.
- **Cambiar stop o target a niveles no persistidos.** Ajustar el stop o el TP fuera de las variantes ya simuladas. *No medible:* Cambia los fills y el path; no se puede derivar del ledger. La variante TP3 (T/tp30) sí está persistida y se mide en la tabla de rechazos.

## 7. Riesgos de sobreajuste

- **Todo es in-sample.** W1–W6 son 90 sesiones; W5–W6 se reporta como OOS, pero el filtro de mediodía y los cortes de dirección/día/ancho se eligen después de ver la muestra. L es claramente negativo en OOS (−7,343 R); L+mediodía y R quedan ≈0 (−0,155 y −0,066). Solo R pasivo y R+mediodía tienen OOS positivo, y el primero depende del modelo de fill.
- **Multiplicidad.** Se probaron muchas variantes en el cierre previo; un RDD alto en una sola variante no sobrevive a una corrección familiar. Los p del filtro de mediodía son 0,4268/0,3718; el IC incluye cero.
- **Concentración.** El filtro de mediodía quita 27 de 63 ops y el 68,21 % de su R publicado sigue siendo no-fill; no arregla la dependencia de no-fills, solo mejora el set ejecutable.
- **Modelo de fill.** `limit_passive` mezcla precio y no-fills; su ventaja no es solo edge de señal. Cualquier promoción exige forward con el mismo modelo y dos regímenes de coste.
- **Sizing.** La regla 1 %/2 es causal y simple, pero su qty media (1,78) y su DD (1.492,80) son in-sample; no hay garantía de que la relación riesgo/stop se mantenga en otro régimen.

## 8. Verificación y límites

- **Filas:** ledger 3000; config intacta: `1b981d247b6c…` (2026-11-25T18:37:37.678701-06:00), igual antes y después: True.
- **Identidad de escala:** error máximo `net1 × qty = net` 0.0. **Identidad edge+sizing:** True. **H1 excluido:** True.
- **Sin escrituras:** no se consultó el 8765 ni su DB, no se leyó `data/bars.csv` ni H1, no se modificó fase 0, no se ejecutó forward y no hay commit.
- **Límites:** no se re-simulan fills/exits; `limit_passive` es un modelo de fill distinto; el USD 250 es una política de qty entera, no una curva de equity; sin bootstrap/p en esta corrida; OOS elegido después de ver la muestra.

## 9. Reproducibilidad

```bash
python reports/mejoras_priorizadas_20261129/mejoras_priorizadas_20261129.py
sha256sum -c reports/mejoras_priorizadas_20261129/mejoras_priorizadas_20261129.md.sha256
sha256sum -c reports/mejoras_priorizadas_20261129/mejoras_priorizadas_20261129.json.sha256
sha256sum -c reports/mejoras_priorizadas_20261129/mejoras_priorizadas_20261129.py.sha256
```

