# Propuesta de mejoras del 8765 priorizada por rentabilidad

> **Actualización 2026-12-03 — fill límite real.** `limit60`/`limit60_chase` ya estaban rechazados; el fill límite nuevo en 0,33/0,34 confirma que la orden límite **NO es una mejora validada**: llena **14/15** (no 15/15), sube el total a **7.219,34 / 6.172,02** pero baja OOS a **97,28 / −145,70** y fillable **−381,08 / −732,58**; todo el gain nuevo es W1–W4 in-sample. La alternativa que conserva OOS es el baseline `next_open` + haircut (**4.406,18 / 3.748,36**; OOS **509,28 / 543,30**). No aplicar; sólo forward. Ver `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` §3.6.1.

**Run:** `PROPUESTA-MEJORAS-8765-20261202`
**Fecha:** 2026-12-02
**Naturaleza:** solo lectura. No se escribió config, no se escribió la DB, no se ejecutó el motor vivo, no se enviaron órdenes y no se tocó el proceso de `127.0.0.1:8765`. La re-ejecución usó el replay congelado y la DB en `mode=ro` + `query_only`.

---

## 0. Veredicto

**La configuración manual del 8765 no ha demostrado ser más rentable que la original.**

- En el modelo **all-record** (`next_open`, 72 señales manuales vs 38 originales) la manual gana **+820,18 USD**: **1.481,62** vs **661,44**. Pero el IC95% del delta es **[-3.660,63; 5.409,84]**, **p=0,7262**, potencia **5,39 %** y N80 **23.312 sesiones**. No es significativo.
- En el **ledger ejecutable** (solo fills que el nivel de señal tocó antes de la salida) la manual pierde **-806,24** y la original gana **+670,14**: delta **-1.476,38 USD**, **p=0,4974**, IC95% **[-5.693,71; 2.798,35]**. La ventaja se invierte.
- El **efecto fill** `signal_price` -> `next_open` es **3.069,04 USD** (67,44 % del headline). El `signal_price` no es un fill real y no sirve para decidir.

**Propuestas priorizadas por rentabilidad medida:**

| # | Propuesta | Δ neto all-record | Δ neto ejecutable | Decisión |
|---:|---|---:|---:|---|
| 1 | `retr30`: retroceso 0,382 -> 0,30 | **+2.809,48** | **+4.007,20** | Primera candidata a A/B; **no aplicar aún** |
| 2 | Sizing fijo 250 USD / cap 2 | **+433,70** | **+1.006,88** | Segunda palanca; forward A/B |
| 3 | `excl_1130`: excluir 11:30-12:30 | **+1.381,12** | **no medido** | Solo overlay de DD |

**No se aplica nada en vivo en este turno.** Las dos primeras tienen locks pre-registrados con `can_execute=false` y no ejecutados. La tercera no tiene ledger ejecutable. La propuesta es análisis y validación, no promoción.

---

## 1. Base de medición y configuración viva

### 1.1 Qué número es cada cosa

| Capa | Neto | PF | DD | Trades | Lectura |
|---|---:|---:|---:|---:|---|
| DB paper del 8765 | **4.883,88** | 1,5499 | 1.330,82 | 72 | Contabilidad paper con `signal_price` y sizing compuesto; **no es un fill de broker** |
| Harness `signal_price` | 4.550,66 | 1,58 | 1.330,82 | 72 | Techo contable; 62/72 fills a +1 tick, ninguno favorable |
| Harness `next_open` | **1.481,62** | 1,17 | 2.054,46 | 72 | **Baseline ejecutable** de decisión |
| Original `next_open` | **661,44** | 1,13 | 1.967,82 | 38 | Referencia establecida |

La DB paper difiere del harness `signal_price` en **333,22 USD** por sizing/equity compuesto, no por fills. El **fill gap** `signal_price` -> `next_open` es **3.069,04 USD**: 51/72 entradas empeoran y el slippage paper es **39,72 USD/trade** (18,5694 ticks). Por eso la comparación primaria se hace con `next_open` en ambos brazos.

### 1.2 Config viva relevante

| Parámetro | Valor vivo | Original | Nota |
|---|---:|---:|---|
| `execution.fill_model` | `signal_price` | `next_open` | La manual reporta un fill que no es ejecutable |
| `risk.max_contracts` | 8 | 5 | Cap más alto en la manual |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 | Mismo presupuesto porcentual |
| `risk.max_sl_ticks` | 300 | 200 | Stop máximo más ancho |
| `strategy.setup_validity_minutes` | 210 | 150 | Más tiempo para armar |
| `strategy.retest_tolerance_ticks` | 24 | 12 | Más tolerancia de retest |
| `strategy.tp_rr` | 2,0 | 3,0 | Target más corto |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | Referencia de entrada distinta |
| `strategy.entry_trigger` | `touch` | `close` | Disparo distinto |
| `strategy.or_retracement_pct` | 0,382 | n/a | Añadido en la manual |

La comparación no es causal: la manual tiene **11 cambios de configuración + 5 campos añadidos** y genera **72 señales**; la original genera **38**. No es un same-signal.

---

## 2. Comparación manual vs original

### 2.1 All-record (`next_open` en ambos)

| Brazo | Neto | PF | DD | Trades | Win rate | Expectancy |
|---|---:|---:|---:|---:|---:|---:|
| Manual viva | **1.481,62** | 1,1691 | 2.054,46 | 72 | 47,22 % | 20,58 |
| Original | **661,44** | 1,1328 | 1.967,82 | 38 | 31,58 % | 17,41 |
| **Delta** | **+820,18** | +0,0363 | +86,64 | +34 | — | — |

Bootstrap pareado por sesión: **p=0,7262**, IC95% **[-3.660,63; 5.409,84]**, N80 **23.312 sesiones**, potencia **5,39 %**. El intervalo cruza cero con holgura.

### 2.2 Ledger ejecutable

| Brazo | Neto | PF | DD | Fills | No-fills | Fill rate |
|---|---:|---:|---:|---:|---:|---:|
| Manual viva | **-806,24** | 0,908 | 2.676,36 | 63 | 9 | 87,50 % |
| Original | **+670,14** | 1,1348 | 1.967,82 | 37 | 1 | 97,37 % |
| **Delta** | **-1.476,38** | -0,2268 | +708,54 | -26 | +8 | -9,87 pp |

Bootstrap: **p=0,4974**, IC95% **[-5.693,71; 2.798,35]**. El signo es negativo y el intervalo también cruza cero: no se puede afirmar que la original sea superior, pero tampoco la manual.

### 2.3 Respuesta directa a la misión

**¿La configuración manual actual en el 8765 es más o menos rentable que la original establecida?**

- **En el punto all-record, más:** +820,18 USD.
- **En el ledger ejecutable, menos:** -1.476,38 USD.
- **Con la evidencia disponible, no se puede afirmar superioridad:** p=0,7262 all-record y p=0,4974 ejecutable; ambos IC95% cruzan cero.
- **La lectura operativa:** la manual tiene más señales y más expectancy bruta, pero su fill rate es peor (87,50 % vs 97,37 %) y el coste de fill se come la ventaja. La original es más robusta en ejecución, aunque su muestra es de 38 señales.

**Conclusión:** la config manual no está validada como más rentable. El +820,18 es un punto in-sample, no un resultado demostrado; el -1.476,38 ejecutable impide presentarlo como mejora.

---

## 3. Evidencia de guardas y bloqueos

### 3.1 Guardas activas

| Guarda | Valor | Señales bloqueadas | P&L `signal_price` | P&L `next_open` | Lectura |
|---|---:|---:|---:|---:|---|
| `max_trades_per_day` | 3 | **0** | 0,00 | 0,00 | Nunca se alcanza: máximo real **1 trade/día** |
| Pérdida diaria | 3 % / **-750 USD** | **0** | 0,00 | 0,00 | Nunca se activa: peor día **-304,44** |
| `cooldown_minutes` | 5 | **0** | 0,00 | 0,00 | Nunca se dispara: no hay días con 2 trades |
| Ventana de entrada | **15:30** | **2** | **-84,44** | **-82,44** | Mantener: las dos entradas tardías pierden |
| Posterior a `session_close_time` | **15:55** | **1** | **+33,80** | **+46,30** | Mantener: una sola positiva no justifica aflojar |
| **Total** | — | **3** | **-50,64** | **-36,14** | — |

### 3.2 Las 3 señales bloqueadas

| Fecha | Señal | Hora ET | Dirección | Qty | `signal_price` | `next_open` | Salida |
|---|---|---|---:|---:|---:|---:|---|
| 2025-06-04 | `2025-06-04-long-1749060900` | 15:51 | long | 2 | **-23,48** | **+4,52** | `session_close` |
| 2025-07-28 | `2025-07-28-short-1753724700` | 15:54 | short | 4 | **-60,96** | **-86,96** | `session_close` |
| 2025-10-06 | `2025-10-06-long-1759772700` | 15:57 | long | 5 | **+33,80** | **+46,30** | `session_close` |
| **Total** | — | — | — | — | **-50,64** | **-36,14** | — |

Las tres fechas tenían **0 trades baseline**, así que no desplazan ninguna operación existente. Aun así, la suma es marginal y no es una cartera encadenada.

### 3.3 Cierre de sesión: no son bloqueos

`session_close_time=15:55` no es una guarda de entrada: cierra posiciones ya abiertas. En la DB paper hay **10 trades cerrados por `session_close`**, con **+1.452,18 USD** realizados (**8 ganadores, 2 perdedores**; peor **-80,74**; mejor **+355,52**). En el harness `next_open` los mismos 10 suman **+1.080,66** (peor -120,96; mejor +310,52). Esos 10 **no** son señales bloqueadas y no entran en el P&L contrafactual anterior.

### 3.4 Lectura de las guardas

- **Mantener el corte 15:30.** Las 3 bloqueadas suman **-50,64** en `signal_price` y **-36,14** en `next_open`; permitir las 2 de 15:30-15:54 habría perdido **-84,44 / -82,44**. La única positiva es la de 15:57 (**+33,80 / +46,30**), con **n=1**. No hay evidencia para aflojar; si se quisiera probar “solo >=15:55”, habría que marcarlo como **no medido** y validarlo aparte.
- **`max_trades_per_day=3` no se alcanza.** El máximo real es **1 trade/día** en **72 sesiones con trades**. Subirlo no tiene efecto medido; no es una palanca de rentabilidad.
- **La pérdida diaria de -750 no se activa.** El peor día realizado es **-304,44** y la peor operación individual también **-304,44**. Nunca se llega al límite. No se toca: no hay stress test que justifique cambiarlo.
- **El cooldown de 5 min nunca se dispara.** No hay días con dos trades ni una segunda señal dentro de 5 minutos. No se toca.
- **El cierre de 15:55 aporta +1.452,18 en DB paper**, pero es una muestra de 10 trades con 8 ganadores; no prueba que 15:55 sea la hora óptima. No se cambia sin medir.

---

## 4. Propuestas priorizadas

**Regla de orden:** primero el **delta neto ejecutable medido**; las propuestas sin ledger ejecutable se marcan y no se colocan por delante de una palanca medida. El orden alternativo por all-record se muestra al final de la tabla.

| # | ID | Cambio exacto | Actual | Propuesto | Δ neto all | Δ neto exec | DD | p | Estado |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | `retr30` | `strategy.or_retracement_pct` | 0,382 | **0,30** | **+2.809,48** | **+4.007,20** | 1.683,42 | 0,1396 | Medido; no validado |
| 2 | `fixed_sizing_250_cap2` | `sizing.mode` + `sizing.fixed_risk_usd` + `risk.max_contracts` | 1 % equity / cap 8 | **250 USD fijos / cap 2** | **+433,70** | **+1.006,88** | 1.415,76 | 0,4846 | Medido in-sample |
| 3 | `excl_1130` | `risk.entry_exclusion_start/end` | `""` / `""` | **11:30 / 12:30** | **+1.381,12** | **no medido** | **811,48** | 0,4268 | All-record; exec no medido |

**Nota de orden:** si se ordenara solo por all-record, `excl_1130` sería #2 (+1.381,12 > +433,70). Se mantiene #3 porque su ledger ejecutable no está medido y no se debe comparar un número all-record contra un delta ejecutable medido. `tp30` tendría +2.036,54 all-record, pero está descartada por su ledger ejecutable y su OOS (ver sección 6).

### 4.1 P1 — `retr30`: retroceso 0,382 -> 0,30

**Cambio exacto:** `strategy.or_retracement_pct: 0,382 -> 0,30` (38,2 % -> 30,0 %). Ningún otro cambio.

**Evidencia all-record:**

| Métrica | Lock actual | `retr30` | Delta |
|---|---:|---:|---:|
| Neto | 1.481,62 | **4.291,10** | **+2.809,48** |
| PF | 1,17 | 1,67 | +0,50 |
| DD | 2.054,46 | **1.683,42** | **-371,04** |
| Trades | 72 | 68 | -4 |
| p bootstrap | — | **0,1396** | IC95% **[-962,15; 6.526,19]** |
| All-in | 955,12 | **4.051,60** | **+3.096,48** (supervivencia 110,22 %) |
| Ventanas >0 | 3/6 | **5/6** | — |
| W4 / top-3 | 175,62 % / 96,51 % | **83,56 % / 33,65 %** | — |

**Evidencia ejecutable:** 64 fills, neto **3.200,96**, delta **+4.007,20** vs el ledger manual (-806,24), DD delta **-762,68**, **p=0,0402** nominal, OOS **+2.065,88**, N80 **667 sesiones**. El p familiar reportado es **0,6428**: el 0,0402 nominal no sobrevive a la corrección por 32 hipótesis. El OOS histórico W5-W6 (+610,04 all-record) tiene 12 operaciones y no es un holdout limpio.

**Decisión:** primera candidata a un **A/B pre-registrado** `next_open` 1x/2x. **No aplicar en vivo.** Gate: OOS>0, DD<2.000, p<0,05 con corrección familiar, W4<=70 % del neto y 5/6 ventanas. Si falla, no se adopta.

**Riesgo:** menos trades (68 vs 72), 83,56 % del neto en W4, IC95% cruza cero y a 2x baja a **3.951,70** (DD 1.750,84). Si el edge dependía del 38,2 %, el 30,0 % puede entrar peor fuera de muestra.

### 4.2 P2 — Sizing fijo 250 USD / cap 2

**Cambio exacto:**

| Campo | Actual | Propuesto |
|---|---:|---:|
| `sizing.mode` | `dynamic_equity_pct` | **`fixed_risk_usd`** |
| `sizing.fixed_risk_usd` | n/a | **250,0** |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 (no se usa en modo fijo) |
| `risk.max_contracts` | 8 | **2** |
| Fórmula de qty | `min(8, floor(equity*1%/riesgo))` | **`max(1, min(2, floor(250/riesgo)))`** |

No es solo `max_contracts=2`: la variante medida usa **riesgo fijo 250 USD**. Requiere implementación en el motor; el config vivo no tiene sección `sizing`. Es la política de referencia de `server/forward/lsrrs.py`, no un campo listo para editar en el 8765.

**Evidencia all-record:** neto **1.915,32**, delta **+433,70**, PF **1,32**, DD **1.415,76** (**-638,70**), 72 trades, 5/6 ventanas, top-3 **68,63 %**, riesgo medio **150,18**. Bootstrap: **p=0,4846**, IC95% **[-631,25; 1.229,72]**. A 2x: **1.619,64**, PF 1,26, DD 1.469,52.

**Evidencia ejecutable:** 63 fills, neto **200,64**, delta **+1.006,88** vs el ledger manual (-806,24), DD **1.580,16**, qty media **1,8095**. Es aritmética sobre el audit de fills, no un ledger del motor; reproduce 1.916,32 en los 72 (1 USD de redondeo).

**Decisión:** segunda palanca. Forward A/B de **20-30 señales o 6 meses**; gate **+300 USD** vs `next_open`, PF>=1,25, DD<=1.800, IC90 pareado>0. Matar si la mejora se concentra en W4/top-3>80 % o si el sizing fijo no reduce el DD.

**Riesgo:** si el mercado tiende, el cap 2 deja upside sobre la mesa; el efecto no es significativo (p=0,4846); top-3 68,63 % y W4 sigue dominando. No es un edge de entrada, solo una política de tamaño.

### 4.3 P3 — `excl_1130`: excluir 11:30-12:30

**Cambio exacto:** `risk.entry_exclusion_start: "" -> "11:30"`; `risk.entry_exclusion_end: "" -> "12:30"`. Nada más.

**Evidencia all-record:** neto **2.862,74**, delta **+1.381,12**, PF **1,74**, DD **811,48** (**-1.242,98**), 44 trades (quita 28), 5/6 ventanas, W4 63,29 %, top-3 47,68 %. All-in **2.229,74**, delta **+1.274,62**, supervivencia 92,29 %. Bootstrap: **p=0,4268**, IC95% **[-2.126,31; 4.762,04]**. OOS all-record **+1.003,02**.

**Evidencia ejecutable:** **no medida**. No hay ledger de fills para esta variante. No se inventa un número ejecutable.

**Decisión:** tercera, solo como **overlay de DD** dentro del trial de `retr30`; no lanzar un trial independiente (N80 de 4.600 sesiones no es viable). Gate: DD<1.000, delta neto>0, OOS>0; matar si DD>=1.000 o delta<=0.

**Riesgo:** quita 28 de 72 trades; si el régimen de 11:30-12:30 cambia, deja dinero fuera. Su p es 0,4268 y el +1.381,12 all-record no está confirmado en fills.

---

## 5. Propuestas no medidas

| ID | Cambio | Por qué no se mide | Decisión |
|---|---|---|---|
| `selective_no_fill_chase` | Límite al nivel de señal + persecución a mercado solo con condición ex-ante | No hay selector ex-ante; el oracle de los 9 no-fills es **2.305,62** a `next_open`, pero los otros 63 trades suman **-824,00**. La persecución incondicional da **1.313,80** (**-167,82** vs `next_open`) y solo 3 chases posibles | **No implementar** sin selector validado |
| `latency_reduction` | Entrar antes del retest completo | En paper `latency_ms=0`; no hay broker ni latencia de red. El `trigger+60` es lookahead | **No implementar**; no es medible en paper |

Estas propuestas no entran en el ranking por rentabilidad porque no tienen una medición causal defendible. Se marcan explícitamente como **no medidas**.

---

## 6. Descartes con números

| ID | Cambio | Resultado | Motivo |
|---|---|---:|---|
| `tp30` | `strategy.tp_rr: 2,0 -> 3,0` | all **3.518,16** (+2.036,54), exec delta **+645,62**, OOS **-1.130,34** | Degradada: el ledger ejecutable y el OOS no la sostienen; solo 4/6 ventanas y top-3 63,75 % |
| `mc5` | `risk.max_contracts: 8 -> 5` | all **1.500,24** (+18,62), p **0,8804**, DD 1.993,78 | No es palanca de rentabilidad; +18,62 no compensa el riesgo ni la pérdida de upside |
| `msl200` | `risk.max_sl_ticks: 300 -> 200` | delta **-1.468,36**, DD +115,44 | Destruye neto y empeora el DD |
| `validity90` | `strategy.setup_validity_minutes: 210 -> 90` | delta **-2.289,26** | Destruye neto; el p bajo pertenece a una variante perdedora |
| `risk080` | `risk.risk_per_trade_pct: 1,0 -> 0,8` | delta **-303,44**, DD -488,78 | Baja el DD pero cuesta más neto del que protege |
| `retest12` | `strategy.retest_tolerance_ticks: 24 -> 12` | delta **-158,88**, DD -176,92 | Empeora el neto; la mejora de DD no compensa |
| `limit60` | Límite al nivel de señal, cancelar a los 60 min | neto **1.223,98**, delta **-257,64**, DD 1.991,50 | Negativo vs `next_open`; 11 no-fills |
| `limit60_chase` | Límite 60 min + persecución a mercado | neto **1.313,80**, delta **-167,82**, DD 1.991,50 | Negativo vs `next_open`; solo 3 chases posibles |
| `signal_price` | Usar `execution.fill_model=signal_price` como base | contable **4.550,66** vs ejecutable **1.481,62**; efecto **3.069,04** | No es un fill real: 67,44 % del headline desaparece con `next_open` |

También se rechazan `minstop025` (+371,96, p=0,8350) y `trigger_close` (+266,70, p=0,8142) por concentración (top-3 73,87 % y 84,87 %) y pocas ventanas positivas (2/6 y 3/6): no son mejoras robustas.

---

## 7. Riesgos y límites

### 7.1 Lo que no sostienen 72 trades y 3 señales bloqueadas

- **No sostienen superioridad estadística.** El IC95% del delta manual-original es **[-3.660,63; 5.409,84]**, p=0,7262, potencia 5,39 % y N80 23.312 sesiones. El +820,18 es un punto, no un resultado demostrado.
- **No sostienen un edge de la guarda de 15:30.** Las 3 bloqueadas son 2 perdedoras y 1 ganadora; el total **-50,64 / -36,14** describe esta muestra. Con n=3 no se puede generalizar ni afirmar que la guarda “salva” la estrategia.
- **No sostienen que max_trades, pérdida diaria o cooldown sobren.** Nunca se activan porque la muestra tiene máximo 1 trade/día y peor día -304,44; no hay un día de estrés que las pruebe.
- **No sostienen que 15:55 sea la hora óptima.** Las 10 salidas suman +1.452,18 en DB paper con 8 ganadores y 2 perdedores; es una muestra pequeña y concentrada.
- **No sostienen que `retr30` esté listo.** Es in-sample, 83,56 % del neto en W4, p familiar 0,6428 y a 2x baja a 3.951,70.
- **No sostienen que el sizing fijo sea un edge.** p=0,4846, IC95% [-631,25; 1.229,72], top-3 68,63 %, y se deriva aritméticamente del audit de fills.
- **No sostienen `excl_1130` en ejecución.** No tiene ledger ejecutable; su +1.381,12 all-record puede no sobrevivir a los fills y quita 28 trades.
- **No sostienen `tp30`.** Aunque all-record sea +2.036,54, el ledger ejecutable y el OOS no la sostienen.

### 7.2 Qué propuestas podrían empeorar el resultado

- **`retr30`:** si el edge dependía del 38,2 %, entrar al 30,0 % puede llenar peor o entrar en señales de menor calidad; a 2x el neto cae a 3.951,70 y el 83,56 % depende de W4.
- **Sizing fijo 250/cap 2:** en un régimen de tendencia, el cap 2 reduce el upside; el efecto es in-sample y no significativo. No es solo `max_contracts=2`; implementarlo mal (sin riesgo fijo) cambia la variante medida.
- **`excl_1130`:** quita 28 trades; si el régimen de 11:30-12:30 cambia, deja dinero fuera. Sin ledger ejecutable, el +1.381,12 puede ser un espejismo de fills.
- **`tp30`:** subir el target a 3R baja la win rate y su OOS ejecutable es -1.130,34; no adoptar.
- **Aflojar 15:30:** las 2 entradas de 15:30-15:54 pierden -84,44 / -82,44; permitirlas empeora esta muestra.
- **Subir `max_trades_per_day`, bajar la pérdida diaria o quitar el cooldown:** no hay evidencia; podría aumentar el riesgo sin mejorar el neto.
- **Volver a `signal_price`:** infla el P&L en 3.069,04 y no es ejecutable; es la peor decisión de medición posible.

---

## 8. No mutación

| Control | Antes | Después | Estado |
|---|---|---|---|
| Config `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Igual |
| DB `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` | Igual |
| Datos `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Igual |
| Proceso | PID **16016**, `127.0.0.1:8765` | PID **16016**, listener activo | Vivo |
| Arranque | `2026-11-25T17:16:56.8276027-06:00` | Igual | Sin reinicio |
| DB abierta | `ro` + `query_only` | Sin escrituras | OK |
| Motor / órdenes / HTTP | No ejecutado / 0 / 0 | Sin cambios | OK |
| Holdout | No usado | No usado | OK |
| Commit | No | No | OK |

El proceso se comprobó con PowerShell (`Win32_Process`) y `netstat`: PID 16016, `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765`, escuchando en `127.0.0.1:8765`.

---

## 9. Artefactos y reproducción

| Artefacto | Uso |
|---|---|
| `PROPUESTA_MEJORAS_8765_20261202.md` | Este informe |
| `proposal_metrics_20261202.json` | Cifras estructuradas, fuentes y hashes |
| `replay_recheck_20261202.json` | Re-ejecución del análisis sobre el replay congelado |
| `recheck_replay_20261202.py` | Runner read-only que reutiliza el bruto y recalcula agregados/bootstrap |
| `verify_propuesta_20261202.py` | Verificador independiente |
| `run.log` | Salida del recheck |
| `verify.log` | Salida del verificador |
| `SHA256SUMS` | Hashes de los artefactos |

```bash
cd C:/Users/<user>/Freebuff/projects/YEDBot
PYTHONDONTWRITEBYTECODE=1 python reports/propuesta_mejoras_8765_20261202/recheck_replay_20261202.py
PYTHONDONTWRITEBYTECODE=1 python reports/propuesta_mejoras_8765_20261202/verify_propuesta_20261202.py
cd reports/propuesta_mejoras_8765_20261202
sha256sum -c SHA256SUMS
```

El recheck pasó **13/13** comprobaciones internas y reprodujo el lock en **1.481,62 / 72 trades**, `retr30` en **4.291,10** y `excl_1130` en **2.862,74**. El verificador independiente pasó **314/314**: contrasta el Markdown y el JSON contra el replay, la comparación, los bloqueos, la DB en solo lectura y el proceso vivo.

Si se vuelve a ejecutar el recheck, reescribe `replay_recheck_20261202.json` y `run.log`; en ese caso hay que regenerar `SHA256SUMS`. El verificador solo lee y no cambia artefactos.

---

## 10. Cierre

La configuración manual del 8765 **no está demostrada como más rentable** que la original: gana +820,18 en el punto all-record, pero no es significativo y pierde -1.476,38 cuando se exige fill ejecutable. Las dos palancas con mejora medida de neto y DD son **`retr30`** (+2.809,48 all-record; DD -371,04) y el **sizing fijo 250/cap 2** (+433,70; DD -638,70); `retr30` tiene la mayor rentabilidad esperada pero no está validada. **No se aplica nada en vivo**: primero un A/B pre-registrado, después una decisión. El 8765 queda intacto, con la misma config, DB y datos, y el proceso vivo.
