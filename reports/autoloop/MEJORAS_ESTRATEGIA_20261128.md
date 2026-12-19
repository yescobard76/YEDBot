# Mejoras de estrategia priorizadas por rentabilidad ajustada a riesgo

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha:** 2026-11-28  
**Estado:** propuestas de **validación**, no de producción.  
**Decisión vigente:** la manual 8765 **no continúa**; se vuelve a la original **en paper**, sin LIVE. Ninguna propuesta de este documento cambia esa decisión ni autoriza tocar el 8765.  
**Base:** valoración **4/10** aportada por el usuario, informe autoritativo `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` y artefactos primarios citados.

> Ninguna de las propuestas está implementada. Ninguna pasa todavía los gates de ruido y DD. Las cifras medidas se citan con su artefacto; los mecanismos causales y las ganancias futuras se marcan como **hipótesis no medida**.

---

## 0. Resumen y orden

Se prioriza por **Δneto medido / DD** y se penaliza la incertidumbre (p, N80, estado del artefacto), no por facilidad de implementación.

| # | Mejora | Fallo principal que ataca | Δnet 1× medido | DD 1× / 2× | Δ/DD 1× | N80 sesiones / ops | Estado de evidencia |
|---|---|---|---:|---:|---:|---:|---|
| **1** | **`retr30`** (`or_retracement_pct` 0,382 → 0,30) | Ruido del baseline y DD | **+2.809,48** | **1.683,42 / 1.750,84** | **1,67** | **1.286,5 / 241,7** | Preespecificada; p 0,1396; OOS +610,04; no confirmada |
| **2** | **`excl_1130`** (excluir entradas 11:30–12:30) | DD 2× y DD 1×; exposición a mediodía | **+1.381,12** | **811,48 / 870,46** | **1,70** | **4.600 / 560** | Sensibilidad; p 0,4268; N80 **provisional**, no operativo |
| **3** | **`tp30`** (`tp_rr` 2,0 → 3,0) | Ruido y DD 1× | **+2.036,54** | **1.756,52 / no medido** | **1,16** | **1.101,7 / 219,1** | Preespecificada; p 0,0998; OOS +1,00; 2× ausente |

**Condición 0, no contada como mejora de rentabilidad:** **guardrail `next_open`**. Ataca la sobreestimación del fill `signal_price` (3.069,04 USD; 78,91 % del delta aparente). No sube el neto: evita contabilizar como edge un fill no ejecutable. Su N80 de referencia es 27.071,7 sesiones / ≈5.384 ops.

**Por qué `retr30` va primero aunque `excl_1130` tenga un ratio algo mayor:** `retr30` es preespecificada, tiene OOS positivo, N80 1.286,5 y p 0,1396; `excl_1130` tiene p 0,4268, N80 4.600 y su N80 es provisional/not operational. El ratio solo no compensa esa incertidumbre.

**Lo que no se propone:** `retr34`/`retr35` de la sensibilidad post-hoc y `min_stop` no entran como mejoras: `retr35` tiene OOS −258,40 aunque p 0,0114; `min_stop` no tiene N80 publicado; `retr34` es post-hoc y no tiene N80. Se dejan como huecos, no como resultados.

---

## 1. Gates de referencia y fallo del baseline

### 1.1 Ruido

| Comparación | Valor medido | Fuente |
|---|---:|---|
| Manual `next_open` vs original, Δnet | **+820,18 USD** | `INFORME_FINAL...` §4.2/§5.1 |
| p bilateral | **0,7288** | mismo informe |
| IC95 % del delta | **[−3.695,94; +5.247,44]** | mismo informe |
| N80 | **27.071,7 sesiones** | `power_forward_3brazos_20261126.json` |
| Ops esperadas al N80 | **≈5.384** | `INFORME_FINAL...` §7 |

El IC cruza cero y el N80 es **74,8×** las 362 sesiones disponibles; el +820,18 no es una mejora demostrada.

### 1.2 Drawdown

| Configuración | DD 1× | DD 2× | Gate `< 2.000` |
|---|---:|---:|---|
| Manual `next_open` | **2.054,46** | **2.284,92** | **Falla ambos** |
| Original | **1.967,82** | **2.064,14** | Pasa 1×; **falla 2×** |
| Manual `signal_price` | 1.330,82 | 1.371,14 | Pasa DD, pero el fill no es ejecutable y el ruido sigue fallando |

### 1.3 Fill

`signal_price` produce **4.550,66 USD**; `next_open`, **1.481,62 USD**. La diferencia es **3.069,04 USD**, el **78,91 %** del delta aparente de **3.889,22 USD** frente a la original. No es una ganancia de estrategia: es un supuesto de ejecución no ejecutable (`INFORME_FINAL...` §5.1–§5.2).

---

## 2. Mejora 1 — `retr30`

### (a) Fallo concreto que ataca

Ataca el **ruido** del baseline manual (p 0,7288; IC que cruza cero; N80 27.071,7) y su **DD** (2.054,46 en 1× y 2.284,92 en 2×). La variante cambia una sola clave: `strategy.or_retracement_pct: 0,382 → 0,30`.

### (b) Magnitud ya medida y qué es hipótesis

| Dato medido | Valor | Fuente |
|---|---:|---|
| Ops / neto 1× | 68 / **+4.291,10** | `propuestas_rentabilidad_20261126.json`, `ranking[2]` |
| Baseline manual `next_open` | +1.481,62 | mismo JSON, `references.live_next_open_1x.net` |
| Δnet 1× | **+2.809,48** | `ranking[2].delta_live_net` |
| Δnet 2× | **+2.936,96** | `RETR30_FORWARD_EVIDENCE_20261128.md` |
| DD 1× / 2× | **1.683,42 / 1.750,84** | `ranking[2].dd` / `dd_2x` |
| p bilateral / IC95 % | **0,1396 / [−962,15; +6.526,19]** | `ranking[2].bootstrap.vs_live_next_open` |
| OOS W5–W6 1× / 2× | **+610,04 / +546,58** | `improvement_proposals_20261126.json` |
| N80 / ops | **1.286,5 / 241,7** | `audit_8765_20261128/retr30_forward_evidence_20261128.json#power` |

**Hipótesis no medida:** que el 30 % de retroceso produzca mejores entradas *hacia adelante* y no sea solo una particularidad de W1–W6. El p 0,1396 no confirma; el OOS de 12 ops no es independiente; la variante sale de 32 preespecificadas. La magnitud forward no está medida.

### (c) Mecanismo por el que subiría el neto

Entrar en un retroceso del 30 % en lugar del 38,2 % debería permitir precios de entrada más cercanos al OR y más señales ejecutables, aumentando el neto por operación y la frecuencia. **Es un mecanismo plausible, no una causalidad demostrada**: el artefacto mide el resultado de la regla, no separa entrada, selección y timing.

### (d) Métrica y umbral que la refutarían

- **Δnet(R − L) > 0** a 1× y 2×.
- **p bilateral < 0,05** a 1×, bootstrap por sesiones, bloque 20, 10.000 réplicas, semilla 20250102.
- **DD 1× y 2× < 2.000 USD** estrictos; margen medido actual: **316,58 / 249,16 USD**.
- **N80: 1.286,5 sesiones / 241,7 ops**; muestra entera **1.287 sesiones** (ceil) en el pre-registro dedicado.
- Si falta 2×, la muestra o la integridad: **INCONCLUSO**, no se alarga ni se imputa.

### (e) Coste, riesgo e implementación

- **Un solo cambio de configuración**; se puede materializar en un perfil separado y un arnés de dos brazos sin tocar el 8765 vivo.
- **Duración:** ≈5,2 años a 247,3 sesiones/año; 1.287 sesiones.
- **Riesgo:** selección de 32 variantes, p no confirmatorio y concentración W3/W4; el pre-registro ya existe y no autoriza LIVE.
- **No modifica** `profiles/live_8765`, `data/config.json`, DB ni H1.

---

## 3. Mejora 2 — `excl_1130` (exclusión 11:30–12:30)

### (a) Fallo concreto que ataca

Ataca el **DD** (la manual falla 2.054,46/2.284,92) y la exposición a la franja de mediodía; también busca mejorar el neto evitando pérdidas de esa ventana. No ataca por sí sola el ruido: su p es 0,4268.

### (b) Magnitud medida y hueco

| Dato medido | 1× | 2× | Fuente |
|---|---:|---:|---|
| Ops | 44 | 44 | `live_base_bootstrap_20261126.json` |
| Neto | **2.862,74** | **2.591,98** | mismo JSON |
| Δnet vs manual | **+1.381,12** | **+1.577,24** | mismo JSON |
| DD | **811,48** | **870,46** | mismo JSON |
| p bilateral / IC95 % | **0,4268 / [−2.126,31; +4.762,04]** | **0,3718 / [−1.926,98; +5.006,64]** | mismo JSON |
| N80 / ops | **4.600 / 560** | — | `forward_power_exclusions_live_20261127.json` |

**Hueco declarado:** el N80 de 4.600 es `provisional_not_operational`; faltan los **44 trades T2 1×** (entry/exit/qty/pnl/fees) y los ledgers 2×. La reconstrucción por resta de ventana no identifica la serie (diferencia −17,76 USD). El N80 puede cambiar al recuperar el ledger; **no se presenta como exacto**.

**Hipótesis no medida:** que la exclusión reduzca el DD y aumente el neto en forward; el punto es positivo, pero p 0,4268, 4/6 ventanas positivas y W1/W4 negativas no lo confirman.

### (c) Mecanismo por el que subiría el neto

Evitar entradas en la franja 11:30–12:30 reduciría operaciones de baja calidad y pérdidas de mediodía; el artefacto muestra **-1.242,98 USD de DD** a 1× y **+1.381,12 de neto** frente a la base. El mecanismo es **hipótesis de selección de régimen**, no una relación causal demostrada.

### (d) Métrica y umbral que la refutarían

- **Δnet > 0** a 1× y 2×; **p bilateral < 0,05**.
- **DD 1× y 2× < 2.000**; margen medido: **1.188,52 / 1.129,54 USD**.
- **N80: 4.600 sesiones / 560 ops** (provisional; no operativo hasta recuperar el ledger).
- Si no se recupera el ledger o falta 2×: **INCONCLUSO**; no se rellena con una reconstrucción aproximada.

### (e) Coste, riesgo e implementación

- **Dos claves** de exclusión horaria; se puede probar en un perfil separado sin tocar el 8765.
- **Duración:** ≈18,6 años a 247,3 sesiones/año; N80 provisional.
- **Riesgo:** selección de ventana, dependencia W6, N80 no operativo y falta de ledger; **no es una propuesta implantable** hasta cerrar el hueco.
- **No modifica** el 8765, su config, DB ni H1.

---

## 4. Mejora 3 — `tp30`

### (a) Fallo concreto que ataca

Ataca el **ruido** y el **DD 1×** de la manual: sube el objetivo de 2R a 3R para capturar movimientos mayores, pero no corrige por sí solo el 2×, que no está medido.

### (b) Magnitud medida y qué es hipótesis

| Dato medido | Valor | Fuente |
|---|---:|---|
| Ops / neto 1× | 72 / **+3.518,16** | `propuestas_rentabilidad_20261126.json`, `ranking` |
| Δnet 1× | **+2.036,54** | mismo JSON |
| DD 1× | **1.756,52** | mismo JSON |
| DD 2× | **no medido** | `dd_2x=null` |
| p bilateral / IC95 % | **0,0998 / [−408,48; +4.568,04]** | mismo JSON |
| OOS W5–W6 | **+1,00 USD** (PF 1,00) | `INFORME_FINAL...` §6.3 |
| N80 / ops | **1.101,7 / 219,1** | `pre_registro_shadow_retr30_tp30_20261128.lock.json` |

**Hipótesis no medida:** que un TP mayor capture más cola positiva en forward; el OOS +1,00 y el p 0,0998 no lo confirman. El 2× no existe: no se puede afirmar que respete DD.

### (c) Mecanismo por el que subiría el neto

Aumentar el TP de 2R a 3R deja correr las ganadoras y eleva el beneficio medio por operación, a costa de una tasa de acierto menor. El artefacto mide el agregado; la relación causal con la cola forward es **hipótesis**.

### (d) Métrica y umbral que la refutarían

- **Δnet > 0** a 1×; **p bilateral < 0,05**.
- **DD 1× < 2.000**; margen medido: **243,48 USD**. **DD 2× < 2.000** obligatorio, pero **sin medición actual**: si falta, `INCONCLUSO`.
- **N80: 1.101,7 sesiones / 219,1 ops**.
- Si el 2× no se mide o el OOS forward no es positivo: no se promueve.

### (e) Coste, riesgo e implementación

- **Una clave** (`tp_rr`), implementable en perfil/arnés separado sin tocar el 8765.
- **Duración:** ≈4,5 años; falta la corrida 2×.
- **Riesgo:** OOS prácticamente nulo, p 0,0998 y ausencia de 2×; no es una mejora demostrada.

---

## 5. Condición 0 — Guardrail `next_open` (no es una mejora de neto)

No se cuenta entre las tres mejoras de rentabilidad. Es una condición obligatoria de comparabilidad: sin ella, las tres anteriores se sobreestiman.

### (a) Fallo concreto que ataca

El fill **`signal_price`** aporta **3.069,04 USD (78,91 %)** del delta aparente de 3.889,22 frente a la original. Es un supuesto no ejecutable que sobreestima la rentabilidad y podría hacer escalar una estrategia sin edge.

### (b) Magnitud medida

| Dato | Valor | Fuente |
|---|---:|---|
| Neto manual `signal_price` | **4.550,66** | `INFORME_FINAL...` §4.2 |
| Neto manual `next_open` | **1.481,62** | mismo informe |
| Diferencia atribuible al fill | **3.069,04** | 4.550,66 − 1.481,62 |
| Porcentaje del delta aparente | **78,91 %** | `INFORME_FINAL...` §5.1 |
| N80 del contraste manual-original | **27.071,7 sesiones / ≈5.384 ops** | `power_forward_3brazos...`; `INFORME_FINAL...` §7 |

No hay una ganancia neta que medir: el guardrail **no sube** el neto; evita contabilizar como estrategia lo que es fill.

### (c) Mecanismo por el que protegería la rentabilidad

Fijar `next_open` en toda evaluación impide que un fill favorable artificial se atribuya al edge y evita asignar capital a una mejora inexistente. Su efecto es **evitar una pérdida por decisión**, no generar un ingreso.

### (d) Métrica y umbral que lo refutarían

- Toda evaluación forward debe usar **`next_open`**; cualquier resultado basado en `signal_price` se declara **no comparable** y se rechaza.
- **p bilateral < 0,05** y **DD < 2.000** en 1×/2× sobre la serie `next_open`.
- **N80: 27.071,7 sesiones / ≈5.384 ops** para el contraste manual-original; no se usa un forward corto para declarar edge.
- Si el delta `next_open` no es positivo o el p no alcanza 0,05: no se promueve.

### (e) Coste, riesgo e implementación

- **No requiere cambiar el 8765**: es una regla de evaluación/arnés; se puede aplicar en perfiles y reportes read-only.
- **Coste:** reduce el neto reportado en 3.069,04 USD respecto a `signal_price`; puede hacer menos atractivas las propuestas, que es precisamente el objetivo.
- **Riesgo:** no corrige el DD 2× de la original; no crea edge; no sustituye un forward.

---

## 6. Huecos de medición y propuestas no incluidas

| Elemento | Hueco | Consecuencia |
|---|---|---|
| `tp30` 2× | No medido (`dd_2x=null`); no hay N80 2× | No puede aprobar DD 2×; queda `INCONCLUSO` |
| `excl_1130` | N80 **provisional**, sin los 44 trades T2 1× ni ledgers 2× | No es objetivo operativo; hay que recuperar el ledger y recalcular |
| Original 2× | DD 2.064,14 > 2.000 | El rollback es paper, no validación; no hay LIVE |
| `min_stop` | Sin N80 publicado | No se propone; no se inventa muestra |
| `retr34` / `retr35` | Post-hoc / OOS negativo; sin N80 | No se proponen; `retr35` OOS −258,40 pese a p 0,0114 |
| `retr30` 2× forward | Histórico 2× +546,58; no forward 2× | La propuesta se valida con 1.287 sesiones y 1×/2× pre-registrados |

**Nada de esto se rellena con una cifra estimada.** Los N80 que no existen se declaran huecos.

---

## 7. Consistencia con la decisión de rollback

- La manual **no continúa**; se vuelve a la original **en paper**.
- **Ninguna** de las tres mejoras se implementa ahora; todas son pre-registro/validación. El guardrail es una condición de medición, no una propuesta de neto.
- **No se autoriza LIVE** ni se promociona la original: su DD 2× es 2.064,14 > 2.000.
- `retr30` tiene pre-registro forward propio; no cambia la decisión ni toca el 8765.
- El guardrail `next_open` es obligatorio para no repetir la sobreestimación del fill.

---

## 8. Verificación de cifras, fuentes y estado protegido

### 8.1 Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `aa96479da34e02cc580225124c0bec3eeaf7831dfc15de17a3e22ab59f28aa6b` |
| `power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` |
| `live_base_bootstrap_20261126.json` | `f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792` |
| `forward_power_exclusions_live_20261127.json` | `8f9e507269c3691316e7da7ebc647a71c1d061c4f81dce4f2305363b707a27eb` |
| `propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` |
| `improvement_proposals_20261126.json` | `2e2d5424c3411067ad3db2f376fa59401944f45ac2bbc7d66e03780d62aea75f` |
| `pre_registro_shadow_retr30_tp30_20261128.lock.json` | `7ecb0f097dca115fc621e4c44ae9987827f91a8aac7d2aec073a460d2b84c4b1` |
| `DECISION_MANUAL_8765_20261128.md` | `df5c1511f41f823c64804eb8ffec5c6c20fe2a6722122d949fab3dc02d3009ce` |

### 8.2 Estado protegido

| Recurso | Estado / hash |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `data/bars.csv` (contiene el tramo H1) | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| H1 | No abierto ni ejecutado; `holdout_used=false` en `propuestas` e `improvement`; no hay archivo H1 independiente |
| 8765 | Sin peticiones HTTP en esta pasada; sin forward/paper/LIVE |
| `git status` de config | `M profiles/live_8765/config.json` preexistente; no fue escrito por esta pasada |

### 8.3 Comprobaciones aritméticas

- `4.550,66 − 1.481,62 = 3.069,04`; `3.069,04 / 3.889,22 = 78,91 %`.
- Margen DD: `2.000 − 1.683,42 = 316,58`; `2.000 − 1.750,84 = 249,16`; `2.000 − 1.756,52 = 243,48`; `2.000 − 811,48 = 1.188,52`; `2.000 − 870,46 = 1.129,54`.
- `Δ/DD`: `2.809,48 / 1.683,42 = 1,67`; `2.936,96 / 1.750,84 = 1,68`; `1.381,12 / 811,48 = 1,70`; `1.577,24 / 870,46 = 1,81`; `2.036,54 / 1.756,52 = 1,16`.
- N80: `retr30` 1.286,5; `tp30` 1.101,7; `excl` 4.600 provisional; manual-original 27.071,7.
- Los `p`, IC y DD se copian de los artefactos; no se re-derivan de memoria.

---

## 9. Conclusión

La prioridad es **`retr30`**, seguida de **`excl_1130`** como hipótesis de reducción de DD con un hueco de medición serio y **`tp30`** como tercera validación condicionada al 2×. El **guardrail `next_open`** es una condición no negociable de todas las evaluaciones, no una cuarta mejora de neto.

Ninguna es una mejora demostrada. La decisión vigente se mantiene: **manual fuera; original en paper; ninguna configuración apta para LIVE**.
