# Plan de mejoras priorizado por rentabilidad

**Fecha:** 2026-12-05  
**Base:** `RECONCILIACION_RIESGO_COMUNES.json` (72 trades, `next_open`, W1–W6, 362 sesiones, 25.000 USD, 1×, raw).  
**Naturaleza:** solo lectura. No se ejecutó ningún motor; los importes son **recomposición aritmética de trades ya simulados** (cambia qty o selección, no precios/stops/targets/camino). No es un backtest.  
**Proceso:** 8765 intacto, PID 16016, config `1b981d…`.  
**Regla de lectura:** todos los deltas son **in-sample** y no se suman entre mejoras: los escenarios se solapan. La columna Confianza descuenta el sobreajuste; no es una probabilidad.

---

## Resumen

| # Δneto | Mejora | Tipo | Δ neto | Δ DD | OOS W5+W6 | Máx. riesgo/trade | Confianza | Prioridad adopción | Coste |
|---:|---|---|---:|---:|---:|---:|---|---:|---|
| **1** | **M1** · Filtro de entrada: limit a 8 ticks de slippage | rentabilidad | **+1.036,90** | **−963,58** | −387,60 (mejor) | 0,960 % | **baja** | **5** | motor |
| **2** | **M2** · Sizing al fill (1 % sobre distancia realizada) | riesgo + rentabilidad | **+457,22** | **−266,84** | −872,54 (peor) | **0,996 %** | media (riesgo) | **2** | motor |
| **3** | **M3** · `min_stop_or_ratio` 0,0 → 0,25 | rentabilidad / riesgo | **+257,72** | **−241,94** | −681,66 (neutro) | 1,488 % | media-baja | **4** | config |
| **4** | **M4** · `max_contracts` 8 → 5 | cola / riesgo | **+18,62** | **−60,68** | −627,26 (mejor) | 2,625 % | alta (riesgo) | **3** | config |
| **5** | **M5** · `fill_model` `signal_price` → `next_open` | validez | 0 real; **−3.069,04 reportado** | 0 | 0 | sin cambio | alta | **1** | config |

**Hay dos rankings y no coinciden.** La columna `# Δneto` ordena por impacto in-sample; la columna `Prioridad adopción` ordena por confianza, dependencias y coste. **M1 lidera el primero y cierra el segundo.**

### Ranking por Δneto in-sample

1. **M1** +1.036,90 (neto 2.518,52 / DD 1.090,88 / OOS −387,60 / ex-W4 +622,62 / riesgo 0,960 %)
2. **M2** +457,22
3. **M3** +257,72 (+371,96 en la corrida real del paquete, **no aislado**)
4. **M4** +18,62
5. **M5** 0 real (−3.069,04 reportado)

Es un ranking de **potencial aritmético**: no descuenta sobreajuste, ni efecto de slots, ni la falta de motor.

### Prioridad de adopción

| Prioridad | Mejora | Por qué en este puesto |
|---:|---|---|
| **1** | **M5** `fill_model` → `next_open` | Sin medición honesta no se puede evaluar nada más. Config, coste trivial, sin sobreajuste. |
| **2** | **M2** sizing al fill | Única palanca que hace real el 1 %; sin ella el candidato no cumple su propio objetivo de riesgo. Requiere motor. |
| **3** | **M4** `max_contracts` 8 → 5 | Cota operativa barata (1.200 → 750) y **sin ligadura con M3**: se aplica y se verifica sola. Va antes que M3 porque no depende de una ablación pendiente. |
| **4** | **M3** `min_stop_or_ratio` 0,25 | El +371,96 del paquete **no es una ablación aislada de M3**: la corrida real da W4 124,3 %, ex-W4 −450,32 y OOS −681,66 con 6 trades. Necesita su propia corrida de una clave. |
| **5** | **M1** límite de entrada | Mayor Δneto y mayor sobreajuste; exige motor nuevo y forward pre-registrado. Se paga al final, no al principio. |

**Orden de implementación: M5 → M2 → M4 → M3 → M1.** Se invierten M3 y M4 respecto al ranking de impacto porque M4 es una cota verificable de una sola clave, mientras que el beneficio atribuido a M3 está contaminado por la sustitución de slots y por W4.

---

## M1. Filtro de entrada por slippage máximo (limit a 8 ticks)

**Qué cambia.** La entrada deja de ser un `next_open` incondicional: se coloca un límite en el precio de señal ±8 ticks y, si la apertura siguiente está peor, el trade se descarta. No es una clave del esquema actual: requiere una regla de entrada en el motor (o un `max_entry_slippage` nuevo). No confundir con `execution.max_slippage_ticks`, que solo acota el slippage simulado del stop.

**Mecanismo.** El análisis reconciliado muestra que el fill realista es adverso en 53/72 trades y que el precio de entrada aporta **2.818,50 USD** de la brecha de 3.069,04; en las 32 comunes, la entrada aporta **−3.422,00**. Un límite corta precisamente los fills que se alejan del nivel de señal, que son los que convierten una señal buena en una entrada mala.

**Evidencia numérica.**
- Mediana de slippage adverso: **11,5 ticks**; media 19,57; P90 64; máximo 209.
- Con límite de 8 ticks: **31 trades** (de 72), neto **2.518,52**, DD **1.090,88**, OOS **−387,60**, ex-W4 **+622,62**, W4 75,28 %, riesgo máximo **0,960 %**, peor pérdida **−244,44**.
- Delta: **+1.036,90** de neto y **−963,58** de DD frente al ledger de decisión (1.481,62 / 2.054,46).
- El barrido 4–48 ticks da **+37,92 a +1.036,90** de neto y DD **649,36 a 1.663,52** (mejora de **−390,94 a −1.405,10**); no es monótono: 8 ticks es un pico (2.518,52), 12 baja a 2.142,98, 32 vuelve a 2.500,64 y 48 se desploma a 1.519,54.

**Impacto esperado (rango).** Neto **+38 a +1.037 USD** in-sample; DD **−391 a −1.405 USD**; riesgo máximo **0,938–1,554 %** en el barrido (**0,960 %** en el umbral 8); peor pérdida **−244,44** en 4/8 y hasta **−397,44** en 48. Fuera de muestra: **no cuantificable con la evidencia actual**; el OOS sigue negativo (−387,60) y el filtro deja 4/6 ventanas positivas, pero falla el gate de concentración (W4 75,28 %).

**Coste / complejidad.** Motor: nueva regla de límite de entrada y su tratamiento de no-fill. Complejidad media-alta; cambia el número de trades y libera slots (no modelados aquí).

**Riesgo de sobreajuste.** **Alto.** El umbral 8 se elige sobre la misma muestra; el barrido no es monótono; se descartan 41/72 trades; W4 sigue en 75,28 % (por encima del gate 70 %) y el OOS es negativo. No se promociona sin forward pre-registrado y sin una ablación del umbral.

**Por qué M1 no es la prioridad #1 de adopción (límites de confianza).**

- **Barrido no monótono.** 4–48 ticks da +37,92 a +1.036,90; 8 es un pico (2.518,52), 12 baja a 2.142,98 (+661,36), 32 vuelve a 2.500,64 (+1.019,02) y 48 se desploma a 1.519,54 (**+37,92**, ≈ +0,15 % sobre 25.000 en 362 sesiones ≈ **+0,11 %/año** en el extremo bajo). Un umbral cuyo vecino rinde 40 % menos no es una regla: es un ajuste.
- **31 trades, 41/72 descartados.** El 57 % de la muestra desaparece; cualquier IC sobre 31 operaciones es ancho y el resultado depende de unas pocas.
- **Concentración.** W4 aporta **75,28 %** del neto (gate ≤70 %): el edge no está distribuido, está en una ventana.
- **Selección/régimen.** El filtro corta precisamente los fills peores (mediana adversa **11,5 ticks**), así que mide una mezcla de calidad de ejecución y de régimen, no una regla de entrada independiente.
- **Aritmética, no motor.** No re-simula camino, stops, targets, re-entradas ni el **efecto de slots** de rechazar 41 señales (máx. 3/día). El +1.036,90 puede subir o bajar al correrlo.
- **Frecuencia.** 31/362 = **0,086 fills/sesión** → **≈64 fills en 742 sesiones**, apenas por encima de G10=60: el piloto apenas tiene potencia para confirmar nada.

**Evidencia JSON:** `counterfactuals.entry_slip_guard.selected.delta_net`, `counterfactuals.entry_slip_guard.selected.net`, `counterfactuals.entry_slip_guard.selected.dd`, `counterfactuals.entry_slip_guard.selected.oos`, `counterfactuals.entry_slip_guard.selected.ex_w4`, `counterfactuals.entry_slip_guard.selected.max_risk_pct`, `counterfactuals.entry_slip_guard.selected.max_loss_usd`, `counterfactuals.entry_slip_guard.thresholds`, `fill_gap.price_effect`, `fill_gap.entry_slippage_ticks.median`.

---

## M2. Sizing al fill: 1 % sobre la distancia realizada, no sobre el precio de señal

**Qué cambia.** El qty se calcula **después** del fill: `qty = min(max_contracts, floor(1 % × equity / (|entry_real − stop| × 0,5)))`. Hoy se calcula con el stop del precio de señal; cuando `next_open` llena peor, la distancia al stop crece y el riesgo realizado supera el 1 %. Es un cambio de motor, no una clave de config.

**Mecanismo.** El riesgo por contrato es la distancia entrada–stop. Si el fill se aleja 12 ticks, el riesgo por contrato sube y el qty debería bajar. La evidencia muestra que el sizing actual no lo hace: el riesgo realizado/planificado llega a **2,808×** y el máximo realizado a **2,625 %**.

**Evidencia numérica.**
- Riesgo actual: medio 0,966 %, máximo **2,625 %**, **26/72** por encima del 1 %, **3** por encima del 2 %; peor pérdida −456,72.
- Con sizing al fill: máximo **0,996 %**, **0/72** por encima del 1 %, peor pérdida **−253,68**, qty total 184 (frente a 212).
- Neto **1.938,84** (**+457,22**), DD **1.787,62** (**−266,84**), ex-W4 **−487,36** (+633,00), OOS **−872,54** (−204,54, empeora).
- No cambia la selección: 72 trades; solo cambia el tamaño.

**Impacto esperado (rango).** Neto **+457 USD** in-sample (cota **0 a +457**: sin cambio de qty a sizing completo; no hay barrido de este parámetro); DD **−267 USD**; riesgo máximo **0,996 %** (desde 2,625 %); peor pérdida **−254** (desde −457). El OOS empeora: es una mejora de **riesgo**, no una prueba de alpha.

**Coste / complejidad.** Motor: recalcular qty tras el fill y revalidar el riesgo antes de enviar. Complejidad media; afecta al camino de equity y a las fees.

**Riesgo de sobreajuste.** **Bajo** en la regla (es estructural, no un umbral ajustado); **medio** en el resultado (el +457 depende de qué trades ganan). La regla no garantiza más rentabilidad; garantiza que el 1 % sea real.

**Evidencia JSON:** `counterfactuals.size_at_fill.delta_net`, `counterfactuals.size_at_fill.net`, `counterfactuals.size_at_fill.dd`, `counterfactuals.size_at_fill.oos`, `counterfactuals.size_at_fill.ex_w4`, `counterfactuals.size_at_fill.max_risk_pct`, `counterfactuals.size_at_fill.max_loss_usd`, `counterfactuals.size_at_fill.qty_total`, `risk.harness_next_open.risk_pct.max`, `risk.harness_next_open.realized_vs_planned.max`.

---

## M3. `min_stop_or_ratio` 0,0 → 0,25

**Qué cambia.** `risk.min_stop_or_ratio = 0.25`: se rechazan las entradas cuyo stop estructural sea menor que el 25 % del rango del Opening Range. Es una clave existente del esquema; hoy está en 0,0 (sin filtro).

**Mecanismo.** Los stops muy estrechos respecto al OR son los que más sufren el ruido y los que peor relación riesgo/recorrido tienen. El filtro elimina esa cola sin tocar la geometría de entrada ni el TP.

**Evidencia numérica.**
- Rechaza **29/72** trades; quedan **43**.
- Neto **1.739,34** (**+257,72**), DD **1.812,52** (**−241,94**), OOS **−681,66** (−13,66, prácticamente neutro), ex-W4 **−564,56** (+555,80), W4 132,46 %.
- Riesgo máximo **1,488 %**, 9/72 por encima del 1 %, peor pérdida **−371,20**.
- Sensibilidad: 0,20 → 1.453,90 / DD 2.102,44 (+47,98); 0,25 → 1.739,34 / 1.812,52; 0,30 → 1.952,00 / 1.812,52. El 0,30 es mejor in-sample, pero es un umbral post-hoc; el 0,25 es el nivel pre-especificado en la evidencia P2.
- **Corrida real (2026-12-05):** el candidato completo (M5+M3+M4) ejecutado en el motor da **1.853,58 / DD 1.698,28**, no 1.739,34 / 1.812,52. El +114,24 está todo en W3: al rechazar una señal se libera el slot y el motor toma otra entrada que la aritmética no modelaba. OOS, peor pérdida y riesgo máximo no cambian. Ver `RUN_CANDIDATO_3CLAVES_20261205.md`.
- **El +371,96 del paquete no es M3 aislado.** La corrida real mezcla M5+M3+M4; W4 sube a **124,3 %** del neto, ex-W4 **−450,32** y el OOS sigue **−681,66** con solo **6 trades** (17 en la viva). Es un resultado más concentrado, no una mejora de selección demostrada.

**Impacto esperado (rango).** Neto **−28 a +470 USD** in-sample según umbral (0,25 seleccionado: **+258**); DD **−242 a +48**; riesgo máximo 1,488 % (1,806 % en 0,20); peor pérdida −371,20. OOS neutro.

**Coste / complejidad.** Config: una clave (`risk.min_stop_or_ratio`). Complejidad baja; no requiere motor nuevo.

**Riesgo de sobreajuste.** **Medio.** El 0,25 tiene soporte previo (P2 10/200), pero la base es distinta (8/300/TP2) y el umbral se evalúa sobre la misma muestra. El 0,30 no debe adoptarse solo porque el barrido lo prefiera.

**Evidencia JSON:** `counterfactuals.min_stop_or.selected.delta_net`, `counterfactuals.min_stop_or.selected.net`, `counterfactuals.min_stop_or.selected.dd`, `counterfactuals.min_stop_or.selected.oos`, `counterfactuals.min_stop_or.selected.ex_w4`, `counterfactuals.min_stop_or.selected.n`, `counterfactuals.min_stop_or.selected.max_risk_pct`, `counterfactuals.min_stop_or.selected.max_loss_usd`, `counterfactuals.min_stop_or.thresholds`.

---

## M4. `max_contracts` 8 → 5: alinear la cola con el límite diario

**Qué cambia.** `risk.max_contracts = 5`. No es una palanca de rentabilidad: es una cota estructural de la cola.

**Mecanismo.** Con 8 contratos y `max_sl_ticks=300`, la pérdida teórica de un trade es **300 × 0,50 × 8 = 1.200 USD (4,8 %)**, superior al límite diario del 3 % (**750 USD**). Con 5 contratos, el máximo teórico es **750 USD = 3,0 %**, exactamente el límite diario. El sizing ya evita casi siempre ese extremo, pero la configuración no lo garantiza.

**Evidencia numérica.**
- `max_contracts=5`: neto **1.500,24** (**+18,62**), DD **1.993,78** (**−60,68**), OOS **−627,26** (+40,74), ex-W4 **−1.101,74** (+18,62), qty 199.
- Riesgo máximo realizado: **2,625 %** (sin cambio: el trade de 2,625 % usa qty 5); peor pérdida −456,72.
- Teórico: 1.200 → **750**; el exceso sobre el límite diario desaparece.
- **Aviso:** combinado con M3, `max_contracts=5` no añade P&L (los qty >5 ya están filtrados); su valor es la cota, no el +18,62.

**Impacto esperado (rango).** Neto **0 a +18,62 USD** (cap5; el +62,52 de cap10 no se recomienda por cola); DD **−61 USD**; riesgo máximo por trade **sin cambio** en la muestra (2,625 %); pérdida teórica máxima **750 USD** (−450 frente a 1.200). No presentarlo como mejora de rentabilidad.

**Coste / complejidad.** Config: una clave. Trivial.

**Riesgo de sobreajuste.** **Bajo** (cota estructural). El +18,62 no debe usarse como evidencia de alpha.

**Evidencia JSON:** `counterfactuals.cap_five.delta_net`, `counterfactuals.cap_five.net`, `counterfactuals.cap_five.dd`, `counterfactuals.cap_five.oos`, `risk.theoretical.max_loss_300_ticks_x8`, `risk.theoretical.daily_loss_limit_usd`, `risk.theoretical.single_max_loss_exceeds_daily_limit`.

---

## M5. `fill_model` `signal_price` → `next_open`: hacer honesta la medición

**Qué cambia.** `execution.fill_model = next_open`. El motor deja de llenar en el nivel de la señal y llena en la apertura de la barra siguiente, que es lo que ya usa el ledger de decisión.

**Mecanismo.** `signal_price` no es un fill: es un supuesto. La brecha entre ambos brazos es precio más sizing inducido, no alpha; la DB nativa añade sizing compuesto. Ninguno de esos importes es cobrable.

**Evidencia numérica.**
- Brecha total **3.069,04**; precio **2.818,50** (91,8 %); sizing **250,54** (8,2 %); residuo 0,00.
- DB vs harness `signal_price`: **333,22 = 333,72 sizing − 0,50 ejecución**; 69/72 trades idénticos al tick.
- Reported: 4.550,66 → 1.481,62 (−3.069,04); DB 4.883,88 → 1.481,62 (−3.402,26).
- Si se aplica sola, el riesgo **medido** sube de 1,001 % (DB/`signal_price`) a 2,625 % y el DD de 1.330,82 a 2.054,46: no empeora el riesgo real, deja de ocultarse. Para volver al 1 % hace falta M2.

**Impacto esperado (rango).** Real **0 USD**; reportado **−3.069,04** (vs `signal_price`) o **−3.402,26** (vs DB). No es una pérdida de mercado: es la desaparición de un P&L que nunca se habría cobrado. Riesgo máximo medido **2,625 %** (vs 1,001 % con `signal_price`); con M2, **0,996 %**.

**Coste / complejidad.** Config: una clave. Trivial de aplicar, pero **re-baselina toda la evidencia**: cualquier comparación histórica con `signal_price` deja de ser válida.

**Riesgo de sobreajuste.** **Ninguno** (es realismo, no una regla ajustada). El riesgo es de gobernanza: si se aplica sin M2, el riesgo realizado seguirá pareciendo del 1 % cuando no lo es.

**Evidencia JSON:** `fill_gap.gap`, `fill_gap.price_effect`, `fill_gap.sizing_effect`, `db_vs_signal_price.delta`, `db_vs_signal_price.sizing_effect`, `db_vs_signal_price.execution_effect`.

---

## Alcance del candidato config-only (M5 + M3 + M4, sin M2)

**Qué sí cumple.** La corrida real supera a la viva en neto (**1.853,58** vs 1.481,62), DD (**1.698,28** vs 2.054,46), PF (**1,42**) y peor trade (**−371,20** vs −456,72). Es un brazo de paper válido y reproducible (control E0 reproducido).

**Qué no cumple.** Su objetivo declarado de riesgo del **1 %**:

- máximo realizado **1,488 %** (objetivo ≤1,00 %);
- **9/43** trades por encima del 1 %;
- ratio realizado/planificado hasta **1,583**;
- **M4 no lo corrige**: el trade de 1,488 % ocurre con **qty 5**, exactamente el nuevo tope; bajar `max_contracts` no re-dimensiona ese trade;
- la fila "+ M2 = 0,988 %" es **aritmética, no corrida en motor**.

**Clasificación.** Brazo de **paper etiquetado** ("objetivo de riesgo no cumplido") o, si se quiere una alternativa estrictamente config-only, **M5 + M4** (medición honesta + cota de cola), sin presentar M3 como mejora demostrada. **No se promueve a producción, no se aplica al 8765 y no sustituye al registro de no-cambio.**

---

## Condiciones para cambiar el veredicto

**M1** deja de ser "potencial no adoptable" solo si se cumplen **todas**:

1. corrida de **motor real** con la regla de límite implementada (no contrafactual);
2. **meseta 6–10 ticks**: el delta a 6 y 10 dentro de ±20 % del de 8 (gate E3);
3. **W4 ≤ 70 %** del neto (G6) y max-window ≤70 % (G7);
4. **OOS > 0** en forward limpio (G2/G3), no W5+W6;
5. **forward ≥ 60 fills** (G10) con IC95 inferior > 0 (G12).

**Candidato** deja de ser "paper etiquetado" solo si se cumplen **todas**:

1. **M2 implementado y corrido en motor** (no la fila aritmética);
2. riesgo máximo **≤ 1,00 %** y 0 ops >1 % (E4);
3. **OOS > 0** en forward limpio;
4. **W4 ≤ 70 %**;
5. **DD 2× ≤ 2.000** (hoy 2.284,92 en la viva; el candidato no se ha estresado a 2×).

Cualquier corrida de motor para M1 o implementación/ejecución de M2 requiere **autorización explícita previa**. Este documento no la concede.

---

## Lo que NO hay que cambiar

| Clave / idea | Valor actual | Por qué no | Evidencia |
|---|---|---|---|
| `strategy.entry_reference` / `entry_trigger` a `or_mid` / `close` | `or_retracement` / `touch` | Revertir la geometría cuesta más de lo que recupera: el bundle original deja **118,06** (−1.363,56) y OOS **−2.075,00**. La entrada de la viva es peor en las comunes (−3.422), pero compra 40 señales extra; el problema se ataca con M1, no revirtiendo. | `common_32.buckets.entrada`; TABLAS/`viva_entry_orig` |
| `strategy.tp_rr` 2,0 → 3,0 | 2,0 | El titular same-feed (**3.518,16**) no es ejecutable: queda **645,62**, OOS **−1.130,34**, DD **2.487,12**. El bloque de salidas ya suma **+111,50** en las comunes; TP no es el agujero. | `common_32.buckets`; TABLAS/`viva_tp3` |
| `risk.max_sl_ticks` 300 → 200 | 300 | Bajar el stop deja **13,26** (−1.468,36) y DD 2.169,90. | TABLAS/`viva_stop200` |
| `strategy.setup_validity_minutes` 210 → 150 | 210 | Deja **−1.033,74** (−2.515,36) y DD 2.748,02. | TABLAS/`viva_validity150` |
| `strategy.retest_tolerance_ticks` 24 → 12 | 24 | Deja **1.322,74** (−158,88); el DD mejora, el neto no. | TABLAS/`viva_retest12` |
| `risk.max_contracts` 8 → 10 | 8 | Solo añade **+62,52** con 2 contratos más y **más cola**; no compensa el riesgo. | TABLAS/`viva_10c` |
| Aprobar con el 2× | — | El 2× de la viva tiene DD **2.284,92 > 2.000**; no es una aprobación. | `risk.drawdown_2x.dd` |
| Usar `signal_price` o la DB (4.883,88) como prueba | — | Brecha de **3.069,04**; la DB no es un fill independiente. | `fill_gap.gap` |
| Adoptar R33 (0,33) sin forward | — | Es la única candidata previa con evidencia, pero sigue siendo in-sample y exige pre-registro; no se deriva de esta reconciliación. | pre-registro v1.1 |
| Cambiar la config viva ahora | `1b981d…` | El registro de no-cambio sigue vigente; nada de este plan está validado fuera de muestra. | `docs/DECISION_RECORD_NO_CAMBIO_8765_2026-12-05.md` |

---

## Para convertirlo en una decisión

1. **M5 + M2** primero: sin fill realista y sin riesgo al fill, cualquier mejora se mide sobre una ficción.
2. **M4 como cota** (una clave, sin ligadura) y después **ablación de una sola clave para M3**, con el mismo feed, coste y ledger `next_open`.
3. **Forward pre-registrado** para M1: umbral fijado antes de ver resultados, piloto de 742 sesiones y confirmatorio de 5.002; gates G0–G12 del pre-registro v1.1.
4. **Coste 2× y TCA** en cada brazo; el DD 2× actual (2.284,92) ya incumple 2.000.
5. **Un solo cambio por corrida** y un registro nuevo que sustituya al de no-cambio si algo pasa.

Nada de esto se ejecutó aquí. El 8765 no se tocó.

---

## Límites

- Los contrafactuales **no re-simulan** stops, targets, camino ni re-entradas; solo recomponen qty/selección sobre los 72 trades existentes.
- El filtro M1 cambia el número de trades y podría liberar slots (máx. 3/día); ese efecto **no** está modelado.
- Los umbrales 8 ticks y 0,25 se eligen sobre la misma muestra: **sobreajuste in-sample**.
- El 2× no se recalcula; el OOS es W5+W6 de la misma muestra, no un holdout.
- La DB es paper/replay; no hay P&L real.
- Cualquier implementación requiere autorización explícita y un run nuevo; este documento no autoriza ninguno.
