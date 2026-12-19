# Paso 7 — matriz 2×2×2 y factorial 2⁵

**Fecha:** 2026-12-01  
**Datos:** `data/bars.csv` · W1–W6 · 362 sesiones · 2025-01-10 → 2026-06-30  
**Coste primario:** 0,62 USD/lado + 1 tick por lado = 2,24 USD/contrato ida y vuelta  
**Estado:** in-sample; no forward; sizing corregido y probado contra el ledger; no se toca el 8765.

---

## 0. Respuesta corta

La matriz de 8 celdas deja su mejor neto en **manual|signal_price|dynamic** con **4.550,66 USD**, DD **1.330,82**, PF **1,58**. El factor **fill** es el que más separa: el efecto principal es **-1.443,38 USD** (p=0.0018, Holm=0.0090). El tamaño y las reglas no alcanzan significación tras corregir por 7 contrastes. El mejor neto con fill ejecutable (`next_open`) es **manual|next_open|fixed** con **1.915,32 USD**, DD **1.415,76**, PF **1,32**. A coste 2×, **8/8 celdas** de la matriz siguen positivas.

La reconstrucción de qty usa la regla real del bot (`abs(meta.signal_entry - stop) / 0.25 * 0.5`, sin redondear) y cuadra al céntimo con los dos ledgers publicados: **72/72 trades, 0 diferencias de qty y 0 de PnL** en `signal_price` y en `next_open`. La celda manual / `signal_price` / dinámica pasa de 4 428,40 a **4 550,66 USD**; las otras 7 celdas de la matriz no se mueven y el factorial qty=1 tampoco.

El factorial completo 2⁵ tiene **24/32 celdas con neto positivo** y **23/32 que sobreviven a coste 2×**. La mejor celda es **fx_14** (SL300 · TP3 · retr0,3 · retest12 · val210) con **2.439,98 USD**, DD **684,00**, PF **1,72** y k de coste **15,92**; la peor es **fx_29** con **-779,00 USD**. Ningún efecto principal sobrevive Holm; la única interacción que sobrevive es TP×VALIDITY (**-118,53 USD**), pequeña y no accionable.

**Lectura:** el fill `signal_price` sigue inflando el resultado; el tamaño fijo de 250 USD/cap 2 mejora el DD en las cuatro celdas y el neto en las dos `next_open`, pero no de forma significativa; el bundle manual no demuestra ser superior al original. No hay una combinación promocionable: el paso 7 sirve para descartar promociones, no para adoptar una.

---

## 1. Diseño ejecutado

### 1.1 Matriz 2×2×2

| Eje | Nivel 0 | Nivel 1 |
|---|---|---|
| Fill | `signal_price` | `next_open` |
| Tamaño | dinámico 1% equity, cap 8 | fijo 250 USD, cap 2 |
| Reglas | vivas: SL300/TP2/retr.382/retest24/val210/or_retracement/touch | original: SL200/TP3/retest12/val150/or_mid/close |

Cada celda se corre a 1 contrato y el tamaño se aplica después; el P&L por contrato es lineal y se validó contra el lock. La regla de qty es `floor(equity * 1% / (abs(signal_entry - stop) / 0.25 * 0.5))`, con `signal_entry` sin redondear y cap 8. La celda manual / `next_open` / dinámica reproduce **72 ops, 1 481,62 USD, DD 2 054,46, PF 1,17**; la celda manual / `signal_price` / dinámica reproduce **72 ops, 4 550,66 USD, DD 1 330,82, PF 1,58**. Ambas cuadran trade a trade con el ledger publicado, sin diferencias de qty ni de PnL. La rederivación se ejecutó con `--analyze-only` sobre los 210 JSON congelados: no se repitieron las simulaciones qty=1 porque la corrección solo afecta al post-proceso de sizing, no al motor.

**Caso ancla `2026-05-26-long-1779804000`:** `signal_entry` 30.507,25, stop 30.476,13; distancia exacta **124,48 ticks**, riesgo **62,24 USD/contrato**, equity previo **24.896,02** y presupuesto 1 % **248,96** → **4 contratos**. Con el redondeo viejo (124,50 ticks, 62,25 USD/contrato) habrían sido **3 contratos**.

### 1.2 Factorial 2⁵

| Factor | Nivel 0 | Nivel 1 |
|---|---:|---:|
| SL (`max_sl_ticks`) | 300 | 200 |
| TP (`tp_rr`) | 2,0 | 3,0 |
| Retracement (`or_retracement_pct`) | 0,382 | 0,30 |
| Retest (`retest_tolerance_ticks`) | 24 | 12 |
| Validez (`setup_validity_minutes`) | 210 | 150 |

32 celdas, 31 contrastes, qty=1, `next_open`, coste 1×. Así se mide el edge por contrato sin mezclar fill ni tamaño.

**Cobertura real:** **35 configuraciones únicas × 6 ventanas = 210 JSON**. La matriz aporta 4 claves base (8 celdas), el factorial 32 celdas (192 ventanas-celda) y hay 1 solape (`manual|next_open` = `fx_00`): 4 + 32 − 1 = 35. Cada clave tiene W1–W6 exactamente una vez: **sí**; no hay ventanas vacías ni duplicadas.

### 1.3 Controles

| Control | Resultado |
|---|---|
| Base qty=1 ops | 72 (esperado 72) |
| Base qty=1 neto | 988,72 USD (esperado 988,72) |
| Lock dinámico next_open | 72 ops, 1.481,62 USD, DD 2.054,46, PF 1,17 |
| Lock dinámico signal_price | 72 ops, 4.550,66 USD, DD 1.330,82, PF 1,58 |
| Ledger signal_price | 72/72 trades, qty diffs 0, PnL diffs 0 |
| Ledger next_open | 72/72 trades, qty diffs 0, PnL diffs 0 |
| Original qty=1 | 38 ops, 378,88 USD (esperado 378,88) |
| Todos | **OK** |

---

## 2. Matriz 2×2×2

| Reglas | Fill | Tamaño | Ops | Neto 1× | DD | PF | Neto 2× | k coste | Fill factible |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| manual | signal_price | dynamic | 72 | 4.550,66 | 1.330,82 | 1,58 | 3.946,80 | 10,41 | 59,7% |
| manual | signal_price | fixed | 72 | 3.290,32 | 1.247,26 | 1,59 | 2.994,64 | 12,13 | 59,7% |
| manual | next_open | fixed | 72 | 1.915,32 | 1.415,76 | 1,32 | 1.619,64 | 7,48 | 100,0% |
| original | signal_price | dynamic | 38 | 1.683,02 | 2.320,74 | 1,30 | 1.286,54 | 5,24 | 57,9% |
| manual | next_open | dynamic | 72 | 1.481,62 | 2.054,46 | 1,17 | 1.006,74 | 4,12 | 100,0% |
| original | signal_price | fixed | 38 | 1.044,76 | 1.042,80 | 1,37 | 874,52 | 7,14 | 57,9% |
| original | next_open | fixed | 38 | 757,76 | 988,24 | 1,27 | 587,52 | 5,45 | 100,0% |
| original | next_open | dynamic | 38 | 640,52 | 2.217,24 | 1,11 | 244,04 | 2,62 | 100,0% |

**Notas de la tabla**

- `Neto 2×` de la matriz usa el tamaño reoptimizado a coste 2×; el `net_2x_linear` del JSON de costes usa la ruta de qty de 1×.
- `Fill factible` solo aplica a `signal_price`: porcentaje de entradas cuyo precio de señal estaba dentro de la vela de fill. En `next_open` es 100% por construcción.
- La reconstrucción determinista de qty usa `abs(meta.signal_entry - stop) / 0.25 * 0.5`, sin el redondeo de `meta.stop_ticks`. Cuadra al céntimo con los dos ledgers publicados: **72/72 trades, 0 diferencias de qty y 0 de PnL** en `signal_price` y `next_open`. La única celda que cambia es `manual|signal_price|dynamic`; el diff de la sección 2.2 muestra el antes/después y las otras 7 celdas quedan idénticas.

### 2.1 Efectos de la matriz

| Efecto | Neto USD | p bilateral | Holm | BH |
|---|---:|---:|---:|---:|
| FILL | -1.443,38 | 0.0018 | 0.0090 | 0.0042 |
| SIZE | 336,91 | 0.4846 | 1.0000 | 0.5654 |
| RULES | 1.777,96 | 0.3436 | 1.0000 | 0.4810 |
| FILLxSIZE | -612,38 | 0.0000 | 0.0000 | 0.0000 |
| FILLxRULES | -778,63 | 0.0006 | 0.0036 | 0.0021 |
| SIZExRULES | 76,40 | 0.8292 | 1.0000 | 0.8292 |
| FILLxSIZExRULES | -234,63 | 0.1286 | 0.5144 | 0.2250 |

Sobreviven Holm el fill, la interacción fill×tamaño y la interacción fill×reglas. El fill no es uniforme: el sizing fijo y el bundle de reglas amortiguan parte de la inflación, pero no la eliminan. Los efectos principales de tamaño y reglas no alcanzan significación: el punto favorece al manual, pero el IC incluye cero.

### 2.2 Impacto de la corrección de qty

La corrección solo mueve **1 de las 8 celdas**: `manual|signal_price|dynamic`. Las otras 7 quedan idénticas. El factorial no se mueve porque usa qty=1 y no pasa por el sizing derivado.

| Celda | Campo | Antes | Después |
|---|---|---:|---:|
| manual|signal_price|dynamic | Neto 1× | 4.428,40 | 4.550,66 |
| manual|signal_price|dynamic | PF | 1,56 | 1,58 |
| manual|signal_price|dynamic | Fees | 266,60 | 267,84 |
| manual|signal_price|dynamic | Expectancy | 61,51 | 63,20 |
| manual|signal_price|dynamic | RDD | 3,33 | 3,42 |
| manual|signal_price|dynamic | Contratos | 215 | 216 |
| manual|signal_price|dynamic | Top-3 share | 34,12% | 33,20% |
| manual|signal_price|dynamic | Coste 1× | 481,60 | 483,84 |
| manual|signal_price|dynamic | Gross pre-coste | 4.910,00 | 5.034,50 |
| manual|signal_price|dynamic | Neto 1× (coste) | 4.428,40 | 4.550,66 |
| manual|signal_price|dynamic | k coste | 10,20 | 10,41 |
| manual|signal_price|dynamic | Aumento máx. coste | 919,52% | 940,53% |
| manual|signal_price|dynamic | Neto 2× lineal (qty 1×) | 3.946,80 | 4.066,82 |

El **DD no cambia en ninguna de las 8 celdas**; el PF solo cambia en la celda movida (1,56 → 1,58). El resto de métricas de esa celda se mueve por el contrato adicional del 2026-05-26.

| Efecto | Antes | Después | Δ | Holm antes | Holm después |
|---|---:|---:|---:|---:|---:|
| FILL | -1.412,82 | -1.443,38 | -30,56 | 0.0108 | 0.0090 |
| SIZE | 306,35 | 336,91 | +30,56 | 1.0000 | 1.0000 |
| RULES | 1.747,40 | 1.777,96 | +30,56 | 1.0000 | 1.0000 |
| FILLxSIZE | -581,82 | -612,38 | -30,56 | 0.0000 | 0.0000 |
| FILLxRULES | -748,07 | -778,63 | -30,56 | 0.0170 | 0.0036 |
| SIZExRULES | 45,84 | 76,40 | +30,56 | 1.0000 | 1.0000 |
| FILLxSIZExRULES | -204,07 | -234,63 | -30,56 | 1.0000 | 0.5144 |

Todos los efectos de la matriz se desplazan exactamente 30,56 USD porque la única celda que cambia pesa 1/4 en cada contraste; el signo y la significación no cambian. El factorial conserva **24/32** celdas positivas, **23/32** a coste 2×, `fx_14` en 2 439,98 USD, **ningún efecto principal Holm** y **TP×VALIDITY** como única interacción superviviente. Ninguna conclusión cualitativa del informe cambia.

---

## 3. Factorial 2⁵

### 3.1 Mejores y peores celdas

| Celda | SL | TP | Retr | Retest | Validez | Ops | Neto | DD | PF | Neto 2× | k coste |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fx_14 | 300 | 3 | 0,3 | 12 | 210 | 73 | 2.439,98 | 684,00 | 1,72 | 2.276,46 | 15,92 |
| fx_06 | 300 | 2 | 0,3 | 12 | 210 | 73 | 2.257,98 | 511,84 | 1,70 | 2.094,46 | 14,81 |
| fx_04 | 300 | 2 | 0,3 | 24 | 210 | 68 | 2.079,68 | 745,58 | 1,70 | 1.927,36 | 14,65 |
| fx_12 | 300 | 3 | 0,3 | 24 | 210 | 68 | 1.763,18 | 826,02 | 1,54 | 1.610,86 | 12,58 |
| fx_05 | 300 | 2 | 0,3 | 24 | 150 | 55 | 1.687,80 | 628,88 | 1,67 | 1.564,60 | 14,70 |
| fx_10 | 300 | 3 | 0,382 | 12 | 210 | 73 | 1.526,48 | 766,48 | 1,43 | 1.362,96 | 10,34 |
| fx_08 | 300 | 3 | 0,382 | 24 | 210 | 72 | 1.385,72 | 723,40 | 1,39 | 1.224,44 | 9,59 |
| fx_07 | 300 | 2 | 0,3 | 12 | 150 | 54 | 1.211,54 | 463,20 | 1,43 | 1.090,58 | 11,02 |
| fx_13 | 300 | 3 | 0,3 | 24 | 150 | 55 | 1.208,30 | 755,06 | 1,42 | 1.085,10 | 10,81 |
| fx_15 | 300 | 3 | 0,3 | 12 | 150 | 54 | 1.157,04 | 615,30 | 1,39 | 1.036,08 | 10,57 |
| fx_28 | 200 | 3 | 0,3 | 24 | 210 | 36 | -232,14 | 953,84 | 0,88 | -312,78 | -1,88 |
| fx_17 | 200 | 2 | 0,382 | 24 | 150 | 35 | -362,40 | 863,96 | 0,81 | -440,80 | -3,62 |
| fx_19 | 200 | 2 | 0,382 | 12 | 150 | 35 | -365,90 | 867,46 | 0,79 | -444,30 | -3,67 |
| fx_25 | 200 | 3 | 0,382 | 24 | 150 | 35 | -374,90 | 1.054,46 | 0,81 | -453,30 | -3,78 |
| fx_29 | 200 | 3 | 0,3 | 24 | 150 | 25 | -779,00 | 1.034,54 | 0,50 | -835,00 | -12,91 |

La mejor celda por neto es **fx_14**; la peor es **fx_29**. La tabla incluye las 10 mejores y las 5 peores; el ranking completo está en el JSON.
**Concentración de fx_14:** W1 aporta 1.632,72 USD y W4 1.336,36; juntas superan el neto total. Tiene **3/6 ventanas negativas** (W2, W3, W6). Es un resultado de dos bloques, no un edge distribuido.

### 3.2 Efectos principales

| Efecto | Neto USD | R media | p bilateral | Holm | Ventanas mismo signo |
|---|---:|---:|---:|---:|---:|
| SL | -1.215,71 | -0.1375 | 0.0146 | 0.4380 | 3/6 |
| TP | 16,22 | -0.0025 | 0.9508 | 1.0000 | 3/6 |
| RETR | 504,94 | +0.0587 | 0.1658 | 1.0000 | 6/6 |
| RETEST | 145,71 | +0.0400 | 0.6466 | 1.0000 | 2/6 |
| VALIDITY | -720,83 | -0.1462 | 0.0398 | 1.0000 | 4/6 |

Ninguno de los cinco efectos principales sobrevive Holm. El de SL es el mayor (-1.215,71 USD, p=0.0146, Holm=0.4380); el de retracement es +504,94 USD con 6/6 ventanas positivas, pero p=0.1658. El signo de TP es positivo, el de retest positivo y el de validez negativo. Con 362 sesiones y 32 celdas, el diseño no tiene potencia para separar efectos pequeños; los signos son descriptivos, no una recomendación.

### 3.3 Interacciones más grandes

| Interacción | Neto USD | p bilateral | Holm |
|---|---:|---:|---:|
| SLxRETR | -519,97 | 0.1328 | 1.0000 |
| TPxRETR | -289,28 | 0.0250 | 0.7000 |
| TPxRETEST | 175,97 | 0.0170 | 0.4930 |
| SLxVALIDITY | 157,26 | 0.0280 | 0.7560 |
| RETRxRETESTxVALIDITY | -127,51 | 0.0722 | 1.0000 |
| TPxVALIDITY | -118,53 | 0.0000 | 0.0000 |
| RETRxRETEST | 109,20 | 0.3952 | 1.0000 |
| SLxTP | -107,47 | 0.4746 | 1.0000 |

Solo **TP×VALIDITY** sobrevive Holm (0,0000), con **-118,53 USD**: es una interacción pequeña y no una palanca de rentabilidad por sí sola. Las demás no sobreviven; las de orden alto tienen magnitud comparable al ruido de una muestra de 362 sesiones. No se usa ninguna interacción para rescatar un efecto principal.

---

## 4. Break-even de costes

| Celda | Coste 1× | Gross pre-coste | k | Aumento máximo | Neto 2× lineal | ¿Soporta 2×? |
|---|---:|---:|---:|---:|---:|---|
| original|next_open|dynamic | 396,48 | 1.037,00 | 2,62 | 161,6% | 244,04 | sí |
| manual|next_open|dynamic | 474,88 | 1.956,50 | 4,12 | 312,0% | 1.006,74 | sí |
| original|signal_price|dynamic | 396,48 | 2.079,50 | 5,24 | 424,5% | 1.286,54 | sí |
| original|next_open|fixed | 170,24 | 928,00 | 5,45 | 445,1% | 587,52 | sí |
| original|signal_price|fixed | 170,24 | 1.215,00 | 7,14 | 613,7% | 874,52 | sí |
| manual|next_open|fixed | 295,68 | 2.211,00 | 7,48 | 647,8% | 1.619,64 | sí |
| manual|signal_price|dynamic | 483,84 | 5.034,50 | 10,41 | 940,5% | 4.066,82 | sí |
| manual|signal_price|fixed | 295,68 | 3.586,00 | 12,13 | 1112,8% | 2.994,64 | sí |

En la matriz, **8/8 celdas** mantienen neto positivo a coste 2× con la ruta de qty de 1×. En el factorial, **23/32**. El coste no es el problema principal: el problema es que el edge por contrato es pequeño y el fill lo infla.

---

## 5. Qué se puede concluir

1. **El fill sigue siendo el factor dominante.** La diferencia entre `signal_price` y `next_open` es grande y significativa; cualquier lectura de rentabilidad con `signal_price` está inflada. La matriz no rehabilita el headline de la config viva.
2. **El tamaño fijo 250 USD/cap 2 mejora el DD en las cuatro celdas y el neto en las dos celdas `next_open`**, pero el efecto principal de tamaño no es significativo. No se puede presentar como una mejora confirmada; sí como candidato para un A/B pre-registrado.
3. **El bundle manual no demuestra superioridad sobre el original.** El punto favorece al manual, pero el IC amplio y la falta de significación impiden atribuirlo a las reglas.
4. **Ninguna celda del factorial 2⁵ es promocionable.** Hay celdas con neto positivo y k>2, pero ninguna tiene un efecto corregido que la respalde ni consistencia suficiente. El mejor neto es una combinación in-sample, no una regla.
5. **No tocar el 8765.** Este paso no cambia configuración, DB, proceso ni feed. La decisión sigue siendo mantener la config viva como está y no promover ninguna variante sin forward.

### 5.1 Qué probar después

- Un A/B forward de **tamaño fijo 250 USD/cap 2** contra la config viva, sin cambiar reglas ni fill, con `next_open` y contabilidad de no-fills.
- Si se quiere atacar el fill, un modelo causal posterior a la confirmación (límite pasivo o next_open con latencia) y no un `signal_price` maquillado.
- El factorial 2⁵ no justifica una corrida forward por sí solo: sus efectos son demasiado pequeños para la muestra. Usarlo para descartar niveles, no para elegir el mejor.

### 5.2 Alcance y supuestos

- 362 sesiones in-sample; no hay forward ni H1.
- 32 celdas y 31 contrastes: la multiplicidad es alta y la potencia baja. Los p son bootstrap percentil, no exactos.
- La reconstrucción de tamaño desde qty=1 está probada contra los dos ledgers publicados: **72/72 trades, 0 diferencias de qty y 0 de PnL** en `signal_price` y `next_open`. No hay deuda de qty: la regla usa `signal_entry` sin redondear, como el motor.
- La matriz original usa `max_contracts` del eje de tamaño (8 o 2), no 5; la original canónica de 5 contratos se usa solo como referencia qty=1, no como celda.
- No se abrió la DB del 8765, no se hizo HTTP, no se reinició el proceso y no se escribió configuración.

---

## 6. Artefactos

| Archivo | Contenido |
|---|---|
| `PRE_REGISTRO_PASO7_20261201.md` | Diseño congelado antes de la corrida |
| `run_paso7_20261201.py` | Runner de las 210 ventanas-celda |
| `matrix_2x2x2_20261201.json` | Celdas, efectos y controles de la matriz |
| `factorial_2x5_20261201.json` | 32 celdas, 31 efectos, ranking y consistencia |
| `cost_breakeven_20261201.json` | Coste 1×/2× y k de equilibrio |
| `diff_qtyfix_20261201.json` | Evidencia del cambio antes/después de la regla de qty |
| `raw_paso7_20261201.json` | Trades crudos y hashes |
| `verify_paso7_20261201.py` | Verificador independiente |
| `SHA256SUMS` | Hashes del paquete |

