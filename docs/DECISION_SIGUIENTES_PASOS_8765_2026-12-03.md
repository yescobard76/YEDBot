# Decisión — siguientes pasos de la línea 8765, ordenados por valor

**Fecha:** 2026-12-03  
**Naturaleza:** documento de decisión, **solo escritura**. No se lanzó backtest, replay, simulación, forward ni orden alguna **desde este turno**; no se abrió la DB; no se hizo HTTP al 8765; no se reinició, paró ni reconfiguró el proceso; no se escribió configuración; no se abrió ni deselló el holdout H1. La inspección fue de solo lectura: confirmó que el 8765 sigue vivo y sin reinicios y describió un forward paralelo ajeno que estaba escribiendo en `data/forward/` (ver §7.2).  
**Proceso:** PID **16016**, `127.0.0.1:8765`, arranque **2026-11-25T17:16:56.8276027−06:00** (23:16:56 UTC), `paper`, `stopped`, `live_enabled=false`, broker `none`.  
**Config viva:** `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**.  
**Original canónica:** `docs/protocolo_backtest.lock.json#settings`, SHA-256 de archivo **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`**; canónico **`87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`**.  
**Holdout H1:** `2026-07-01 → 2026-10-30`, **sellado**. No se usó.

> **Corrección 2026-12-04:** este documento usa el clasificador de fills armado en `entry_ts`. El “9 no-fills”, `−806,24`, `+670,14` ejecutable y `p 0,4960` quedaron invalidados al armar el toque en `trigger_ts`: 0 no-fills, viva `+1.481,62`, original `+661,44`, `p 0,7266`. Ver [`INFORME_COMPARACION.md`](../reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md) y [`VEREDICTO_RENTABILIDAD_8765_2026-12-04.md`](VEREDICTO_RENTABILIDAD_8765_2026-12-04.md). No usar estas cifras para decidir.

> **Regla de orden.** El orden es por **valor esperado de decisión por unidad de coste**, no por neto nominal. Las propuestas 1 y 2 son las puertas de entrada del plan previo: sin ellas no se gastan las ~5.002 sesiones. Las propuestas **3, 5, 6, 7 y 8** son los enfoques nuevos; 4, 9, 10 y 11 ya figuraban en el plan previo. La 11 es el forward que solo se paga después de las puertas.

---

## 0. Decisión en una página

1. **No promover la config viva del 8765.** En el ledger ejecutable pierde **−806,24** frente a **+670,14** de la original; el delta es **−1.476,38**. Su titular `next_open` **+1.481,62** no es cobrable: incluye **9 no-fills** que valen **+2.287,86**.
2. **La original es el control, no una ganadora validada.** Gana el ledger ejecutable, pero su OOS es **−1.886,74** y su all-in OOS **−1.031,24**. No se usa como prueba de rentabilidad futura.
3. **0,33 es una candidata, no una promoción.** 0,33 híbrido da **4.406,18** y 0,33 mercado **6.429,92**, pero frente a 0,30 híbrido el delta **+1.205,22** tiene **p 0,2754** y exige **N80 5.002 / 898 ops**. El piloto de 742 solo paga 0,33−0,382 (**455 / 82**), no 0,33−0,30.
4. **La entrada es obligatoria:** (1) replay nativo de la original y 2×2 feed×config; (2) auditoría de fill y ledger ejecutable. Sin ambas, cualquier gasto de 5.002 sesiones compra una comparación mal medida.
5. **H1 no se abre para “ver si ayuda”.** Solo un one-shot pre-registrado, después de las puertas 1–2 y de las pruebas baratas, y sin capacidad para confirmar 0,33−0,30: 85 sesiones no sustituyen 5.002.
6. **La decisión de gastar 5.002 es del usuario.** Este documento ordena y pone gates; no autoriza el gasto, no cambia la config y no toca el 8765.

---

## 1. Evidencia que manda

### 1.1 Proceso y configuración efectiva

| Comprobación | Valor |
|---|---|
| PID | **16016** |
| Comando | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Arranque | **2026-11-25T17:16:56.8276027−06:00**; `CreationDate` 2026-11-25T17:16:56.8276020−06:00 |
| Listener | `TCP 127.0.0.1:8765 0.0.0.0:0 LISTENING 16016` |
| Estado | `paper`, `stopped`, `live_enabled=false`, broker `none` |
| Config | `8` contratos, SL `300`, validez `210`, retest `24`, retracement **0,382**, `touch`, `signal_price`, TP `2,0 R` |
| Hash de archivo | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** |
| Hash canónico | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** |

La config no es la de 10 contratos de documentos históricos. La referencia canónica de la viva es la de 8/300/210/24 y hash `1b98…f81c`; `data/config.json` (`9bf4…e29479f`) es un snapshot histórico y no describe el proceso actual.

### 1.2 Viva vs original: el desajuste de ledger

| Lectura | Viva 8765 | Original | Delta |
|---|---:|---:|---:|
| `next_open`, ops / neto | 72 / **+1.481,62** | 38 / **+661,44** | +34 / **+820,18** |
| No-fills, ops / P&L | **9 / +2.287,86** | **1 / −8,70** | — |
| Ejecutable, ops / neto | 63 / **−806,24** | 37 / **+670,14** | −26 / **−1.476,38** |
| PF ejecutable | 0,9080 | 1,1348 | −0,2268 |
| DD ejecutable | 2.676,36 | 1.967,82 | +708,54 |
| OOS W5+W6 | −1.455,84 | −1.886,74 | +430,90 |
| All-in | −936,24 | +1.198,14 | −2.134,38 |
| W4 | **+2.247,46** | **+2.034,12** | +213,34 |
| Fuera de W4 | **−3.053,70** | **−1.363,98** | **−1.689,72** |

**Identidad de la viva:** `1.481,62 − 2.287,86 = −806,24`. Los 9 no-fills son todos take-profit y no son ejecutables. **Identidad de la original:** `661,44 + 8,70 = 670,14`; su único no-fill es una pérdida pequeña. El delta ejecutable **−1.476,38** tiene **p 0,4960** e **IC95 % [−5.611,57; +2.780,08]**: no es concluyente en magnitud, pero la carga de la prueba está en la viva y no la supera.

**W4:** la viva gana **+2.247,46** con **9 fills** (8W/1L) y pierde **−3.053,70** con los otros **54 fills**. La original gana **+2.034,12** con **4 fills** y pierde **−1.363,98** con **33**. Ambas dependen de W4; la viva tiene un agujero ex-W4 **1.689,72** mayor.

**Concentración de los 63 fills de la viva:** HHI **0,0188**, N efectivo **53,1**; top-5 **29,2 %** del GP; sin los 3 mejores ganadores el neto cae a **−2.236,08**. No depende de un solo trade, pero el signo es frágil a la cola. Los 9 no-fills están más concentrados: top-5 **76,7 %**, solo 1 en W4 (**+354,52**), fuera de W4 **+1.933,34**.

### 1.3 El problema de fills: 63/9, 37/1 y el puente de 2.023,74

| Grupo | Ops | Neto | W4 | Fuera W4 |
|---|---:|---:|---:|---:|
| 63 fills viva | 63 | **−806,24** | +2.247,46 | −3.053,70 |
| 9 no-fills viva | 9 | +2.287,86 | +354,52 | +1.933,34 |
| 37 fills original | 37 | **+670,14** | +2.034,12 | −1.363,98 |
| 1 no-fill original | 1 | −8,70 | 0 | −8,70 |
| 0,33 híbrido | 65 | **4.406,18** | 3.783,32 | +622,86 |
| 0,33 no-fills | 7 | **+2.023,74** | — | — |
| 0,30 híbrido | 64 | **3.200,96** | 3.585,78 | −384,82 |
| 0,30 no-fills | 4 | +1.090,14 | — | — |

**Puente mercado−híbrido de 0,33:** **6.429,92 − 4.406,18 = 2.023,74**, exactamente el P&L de sus **7 no-fills**. No es alpha de señal; es el valor de ejecutar a mercado en vez de exigir toque. El mercado asume fill completo en las 72 señales; el híbrido elimina las 7 que nunca tocaron su nivel.

**Conciliación de la cifra “7 fills vs 16 no-fills”.** Esa formulación **no coincide con los artefactos medidos**. El ledger de la viva tiene **63 fills y 9 no-fills**; 0,33 tiene **65 fills y 7 no-fills**; la original tiene **37 fills y 1 no-fill**. No hay un grupo de 7 fills y 16 no-fills. **16 es el número de filas del diff**, no de no-fills. Tampoco existe un “9 vs 16”: la comparación viva/original es 9 vs 1, y 0,33/0,30 es 7 vs 4. Se deja constancia para no fijar una conclusión sobre una base errónea.

### 1.4 Tesis 0,33 vs 0,30: W1–W6, pairwises y potencia

**Agregado y ventanas.** W1–W6 son 362 sesiones (`2025-01-10 → 2026-06-30`), con `data/bars.csv` ajustado y el mismo clasificador de fills. El contraste que decide es **0,33 híbrido − 0,30 híbrido**:

| Ventana | 0,33 híbrido | 0,30 híbrido | Δ híbrido | 0,33 mercado | 0,30 mercado | Δ mercado |
|---|---:|---:|---:|---:|---:|---:|
| W1 | 1.359,72 | 600,66 | **+759,06** | 2.284,08 | 1.362,98 | **+921,10** |
| W2 | −32,32 | 86,90 | **−119,22** | 303,20 | 86,90 | **+216,30** |
| W3 | −1.213,82 | −1.682,42 | **+468,60** | −804,48 | −1.354,60 | **+550,12** |
| W4 | 3.783,32 | 3.585,78 | **+197,54** | 4.137,84 | 3.585,78 | **+552,06** |
| W5 | 506,60 | 387,12 | **+119,48** | 506,60 | 387,12 | **+119,48** |
| W6 | 2,68 | 222,92 | **−220,24** | 2,68 | 222,92 | **−220,24** |
| **Total** | **4.406,18** | **3.200,96** | **+1.205,22** | **6.429,92** | **4.291,10** | **+2.138,82** |

El delta híbrido es positivo en **4/6** ventanas; el de mercado, en **5/6**. Pero el total híbrido depende de W4: **3.783,32 de 4.406,18 = 85,86 %**; el de 0,30 es **112,02 %** (ex-W4 **−384,82**). En mercado, W4 es **64,35 %** para 0,33 y **83,56 %** para 0,30. La ventaja de 0,33 no es un problema de una sola ventana, pero sí de concentración.

**Pairwises y N80:**

| Contraste | Delta | p | IC95 % | N80 corregido / ops | 742 / N80 |
|---|---:|---:|---|---:|---:|
| **0,33 híbrido − 0,30 híbrido** | **+1.205,22** | **0,2754** | [−747,03; +3.619,55] | **5.002 / 898** | **14,8 %** |
| 0,33 mercado − 0,30 mercado | +2.138,82 | 0,0816 | [−208,52; +4.944,43] | 2.209 / 439 | 33,6 % |
| **0,33 híbrido − 0,382 ejecutable** | **+5.212,42** | **<0,0001** | [+2.456,59; +8.178,83] | **455 / 82** | **163,1 %** |
| 0,33 mercado − 0,382 mercado | +4.948,30 | 0,0002 | — | 589 / 117 | 126,1 % |
| 0,33 híbrido − 0,34 híbrido | +657,82 | 0,4750 | — | — | — |
| 0,34 híbrido − 0,30 híbrido | +547,40 | 0,7086 | — | — | — |

**Lectura:** el único contraste que 742 paga es **0,33−0,382** (baseline roto: −806,24 ejecutable, ex-W4 −3.053,70). **No paga 0,33−0,30**: 742 es **14,8 %** de las 5.002 necesarias. A 742, el MDE80 es **3.130 USD** en híbrido y **3.690 USD** en mercado; si el delta observado es menor, la potencia condicional es <80 % y se para. Para que 742 bastara en híbrido, el SE tendría que caer de **1.118,76** a **≤431** (61,5 %), algo que la distribución actual no respalda: 36 de 59 señales comunes tienen delta distinto y el neto común aporta **+1.376,70**.

**0,34 no es una segunda oportunidad.** Total **3.748,36**, OOS **543,30**, W4 **82,99 %**, ex-W4 **637,60**; frente a 0,33, **+657,82** con p **0,4750**. Es contraste de robustez, no primaria. **0,30** tiene el mejor OOS (**610,04**) pero ex-W4 **−384,82** y W4 **112,02 %**; es control/fallback. **TP3 ejecutable** es **645,62** y OOS **−1.130,34**; se descarta.

### 1.5 Ablación: 16 filas, solo fill y retracement con efecto separable

| Palanca | Efecto medido | Veredicto |
|---|---:|---|
| **Fill `signal_price` → `next_open`** | Infla **+3.069,04**; 53/72 trades empeoran al repreciar | **Causa del espejismo, no alpha** |
| **Retracement 0,33** | 0,33 híbrido **4.406,18**; +5.212,42 vs viva ejecutable; OOS 509,28 | **Única palanca de estrategia con efecto medido; candidata** |
| Retracement 0,34 | 3.748,36; +4.554,60; OOS 543,30 | Robustez, no primaria |
| Retracement 0,30 | 3.200,96; +4.007,20; OOS 610,04 | Control/fallback |
| TP3 (`tp_rr=3,0`) | 3.518,16 publicado; **645,62 ejecutable**; OOS −1.130,34 | Descartado |
| `max_sl_ticks` 300→200 | **−1.468,36**; DD +115,44 | Descartado |
| `max_contracts` 8→5 | +18,62; p 0,8804 | Sin efecto |
| `setup_validity_minutes` 210→90 | **−2.289,26** | Descartado |
| `retest_tolerance_ticks` 24→12 | −158,88 | Descartado |

El diff tiene **16 filas: 11 valores cambiados + 5 claves añadidas**, sin claves eliminadas. La ablación no suma 16 efectos: fill y retracement son los únicos separables; referencia/trigger, validez/retest, SL/contratos, TP3 y las claves añadidas están entrelazados, son inertes o empeoran. No se puede presentar “16 cambios” como una explicación aditiva del P&L.

### 1.6 Medido, inferido y límites

- **Medido:** viva 72 trades, 63 fills/9 no-fills, −806,24; original 38 trades, 37 fills/1 no-fill, +670,14; W4/ex-W4; concentración; 0,33/0,30/0,34; TP3; SL/contratos/validez/retest.
- **Inferido:** la original **no se reejecutó con su feed raw**. Su +670,14 es un ledger homogéneo con `data/bars.csv` adjusted y el mismo clasificador, no una corrida nativa. Por eso la propuesta 1 es una puerta, no un detalle.
- **No medido:** forward, H1, fills reales con cola/parciales, subastas, halts, y el P&L nativo de la original con `signal_price`.
- **Holdout:** H1 (`2026-07-01 → 2026-10-30`) sigue **sellado**. W5/W6 se usaron para elegir la vecindad 0,28–0,34; no son un holdout limpio.

---

## 2. Tabla de propuestas ordenadas por valor

**Valor = capacidad de cambiar la decisión (promover, no promover, gastar o no gastar) por unidad de coste.** Las puertas 1–2 van primero porque evitan comprar 5.002 sesiones sobre una comparación mal medida. Las propuestas **3, 5, 6, 7 y 8** están marcadas **NUEVO** porque no estaban en el plan anterior de 8 pasos; 4, 9, 10 y 11 ya figuraban como ideas/puertas y se conservan por continuidad.

| # | Propuesta | Nuevo | Qué se gana | Coste (sesiones / cómputo / tiempo) | Riesgo sobre baseline sellado / original | Ganancia de información | Gate que decide | No vale la pena si |
|---:|---|---|---|---|---|---|---|---|
| **1** | **Replay nativo de la original + 2×2 feed×config** | Puerta 1 (plan previo) | Cierra la mayor inferencia no medida: si la original reproduce **38 ops / +661,44 / PF 1,1328 / DD 1.967,82** y si el edge es config o feed | **1.448 session-runs** (4 brazos × 362); 2–4 h CPU; 2–4 días de ingeniería | **Bajo sobre el baseline:** no lo modifica. **Alto sobre la original:** si no reproduce, invalida la comparación y todo el plan | **Muy alta:** separa config, feed y clasificador; evita atribuir a 0,33 lo que es un artefacto de datos | Reproducir **38/38 ops**, neto ±1 USD, PF ±0,01 y DD ±1 %; si no, **STOP** y reconstruir baseline | El feed raw no está disponible, el replay no es determinista o el coste de reconstrucción supera el valor de la duda |
| **2** | **Auditoría de fill y ledger ejecutable** | Puerta 2 (plan previo) | Cuantifica el puente **2.023,74** de 0,33 y el **2.287,86** de la viva; decide mercado vs híbrido y si el techo de mercado es cobrable | **20–40 sesiones shadow**; 1–2 h CPU; 1–2 semanas; datos tick/quote | **Bajo sobre el baseline:** no lo toca. **Medio sobre la original:** puede reducir el techo de mercado, no su ledger | **Muy alta:** convierte el supuesto de fill en una distribución observada; evita gastar 5.002 en un edge no ejecutable | Fill rate ≥90 % (65/72) y neto ejecutable ≥**4.406,18**; si no, se usa híbrido y **no** se compra el techo de 6.429,92 | No hay ticks/cuotas, el shadow no puede medir fills o el fill rate queda por debajo del gate sin explicación |
| **3** | **Trades de la original como control pareado** | **NUEVO** | Descompone cobertura vs selección/ejecución: compara 0,33, viva y original sobre las **mismas señales** y fechas; identifica si la diferencia es más cobertura o mejor trade | **0 sesiones nuevas**; minutos de cómputo; 1–2 días | **Bajo:** solo usa 38 trades originales y 72 de la viva; no toca baseline ni config | **Alta y barata:** responde “¿0,33 gana por señal o por tener más señales?” sin abrir H1 | Delta pareado en señales comunes **>0** y no explicado solo por cobertura; si es ≤0, el edge es frecuencia, no selección | Las señales comunes no se pueden identificar de forma fiable o la muestra común queda por debajo de ~20 ops |
| **4** | **Holdout H1 one-shot pre-registrado** | No (ya en plan previo) | Chequeo limpio de 85 sesiones sobre 0,33, 0,30 y original; puede **vetar** antes del forward, no confirmar 0,33−0,30 | **255 session-runs** (85 × 3); 1 día CPU; 1 semana de preparación; **un solo uso** | **Medio:** no toca el baseline, pero si se mira dos veces o se ajusta después, H1 deja de ser holdout; la original no se modifica | **Media:** 85 sesiones no tienen potencia para 5.002; detecta signo, DD y fallos groseros, no una diferencia fina | Signo y DD: si 0,33 no supera a 0,30 o el DD se dispara, **STOP**; si es positivo, **no promueve**, solo no veta | Se usa para elegir parámetros, se reutiliza o se pretende convertirlo en confirmatorio de 0,33−0,30 |
| **5** | **Block bootstrap / OOS sintético de la serie de trades** | **NUEVO** | Distribución del delta y del DD bajo dependencia temporal, sin datos nuevos; estima probabilidad de que 0,33 supere a 0,30 y de que el resultado sea positivo fuera de W4 | **0 sesiones nuevas**; 10.000 remuestreos; 1–2 h CPU; 2–3 días | **Bajo sobre el baseline:** no lo modifica. **Riesgo de inferencia:** el bootstrap no crea independencia ni corrige el escaneo | **Alta/media:** cuantifica fragilidad y concentración; no sustituye un OOS real | Si el IC95 % del delta incluye 0, la probabilidad de signo positivo es <80 % o no hay 5/6 bloques positivos, **no se compra** el forward | Se presenta como OOS real, no se respeta la dependencia por bloques o el resultado no cambia ninguna decisión |
| **6** | **Replicación en otro instrumento/activo** | **NUEVO** | N efectivo barato y test de externalidad: si 0,33 funciona en otro futuro líquido, el edge no es solo MNQ; si no, es específico | **724–1.086 session-runs** (362 × 2–3 instrumentos); 1–2 días CPU; 1–3 semanas de datos/limpieza | **Bajo sobre el baseline:** no lo toca. **Medio sobre la original:** no la valida; añade otra familia de datos | **Alta si hay datos:** prueba de especificidad y de estabilidad; **NQ/ES correlacionan**, así que el N efectivo no es 2–3× | Mismo signo y magnitud dentro del IC; si desaparece o se invierte, el edge es MNQ-específico y no se generaliza | Los datos/contratos no son comparables, el coste de datos es alto o la correlación deja el N efectivo casi igual |
| **7** | **Familia de estrategia alternativa** | **NUEVO** | Test de si el edge 0,33 es específico de esta estrategia o una propiedad genérica del mercado/ejecución; evita sobreajustar la conclusión a una sola familia | **724–1.086 session-runs** (362 × 2–3 familias); 2–4 semanas; alto esfuerzo de investigación | **Bajo sobre el baseline:** no lo toca. **Alto de selección:** añade familias y multiplica pruebas; exige corrección | **Media:** si otra familia también mejora con 0,33, el hallazgo es más general; si no, es específico y más frágil | Si la familia alternativa no muestra el mismo efecto, se etiqueta “específico de esta estrategia”; si lo muestra, se revisa con corrección múltiple; si no hay efecto, se descarta | Se usa para buscar otra celda ganadora sin pre-registro, o el coste de desarrollo supera la información que aporta |
| **8** | **Sizing condicionado por régimen, no filtro de entrada** | **NUEVO** | Mejora el perfil neto/DD sin eliminar señales: tamaño según volatilidad/anchura del OR/ATR, con features **ex-ante**; no es un filtro W4-only | **0 sesiones nuevas**; 1–2 días; bootstrap y análisis de sensibilidad | **Medio:** si cambia el sizing, el P&L deja de ser comparable con el baseline; no toca la config ni la original | **Media:** puede reducir DD y cola; el riesgo de overfit es alto porque W4 domina el train | A/B separado: **+300 USD** vs `next_open`, PF ≥1,25, DD ≤1.800, IC90 pareado >0; si no, descartar | Se elige el régimen mirando W4, no hay features ex-ante o el sizing solo embellece el backtest |
| **9** | **Alpha de ejecución / marketable limit** | No (ya en plan previo) | Separa el alpha de señal del de ejecución; prueba si una orden límite/marketable captura fills sin sacrificar OOS | **20–40 sesiones shadow**; 1–2 semanas; datos tick/quote; 1–2 h CPU | **Bajo sobre el baseline:** no lo toca. **Medio sobre la original:** no la valida; el modelo de fill es la fuente de riesgo | **Media:** el límite 0,33 ya midió **7.219,34** total pero **OOS 97,28** y **fillable −381,08**; 14/15, no 15/15. No es una mejora validada | OOS >0 y fillable >0, con fill rate y cola/parciales; si el OOS cae por debajo de **509,28** o el fillable es negativo, se descarta como primaria | Se usa el total in-sample (7.219,34) como prueba, se ignoran cola/parciales o se aplica al 8765 sin forward |
| **10** | **VOI / criterios de kill explícitos** | No (ya en plan previo) | Decide si las 5.002 sesiones valen la pena **antes** de gastarlas: EVSI, coste de oportunidad y regla de retirada; evita “gastar por gastar” | **0 sesiones**; 1–2 días; sin cómputo pesado | **Bajo:** no toca baseline ni original; el riesgo es que las assumptions dominen | **Alta para la decisión:** convierte el problema en “¿qué compra 5.002 sesiones?” y fija el kill | EVSI > coste de 5.002 y la decisión cambia con el resultado; si no, **no se gasta** y se elige la mejor alternativa barata | El VOI se usa para justificar una decisión ya tomada o las assumptions son tan inciertas que no discriminan |
| **11** | **Forward shadow secuencial 742 → 5.002** | No (ya en plan previo) | Única evidencia forward real: 742 como pilot de ejecución/futilidad y 5.002 como confirmatorio de 0,33−0,30; no toca el 8765 | **5.002 sesiones** (742 + 4.260); 898 ops; meses; 10.000 remuestreos; alto coste operativo | **Alto:** no toca el baseline sellado, pero consume el presupuesto y puede producir un falso positivo si no se pre-registra; la original queda como control | **Máxima si se ejecuta bien:** resuelve lo que el in-sample no separa; **nula si se para en 742** | 742: delta 0,33−0,30 ≥**3.130** híbrido o ≥**3.690** mercado; si no, **STOP**. 5.002: ex-W4 >0, W4 ≤70 %, OOS 1×/2× >0, DD ≤2.000, PF ≥1,10, 5/6 bloques, ≥60 ops | 742 no alcanza el umbral, el presupuesto no está aprobado, o se cambia el análisis después de ver los datos |

---

## 3. Fichas de decisión

### 3.1 #1 — Replay nativo de la original + 2×2 feed×config

**Qué se gana.** Cierra la inferencia más grande del expediente: la original no se reejecutó con su feed raw; su +670,14 se derivó con `data/bars.csv` adjusted y el mismo clasificador. El 2×2 separa **config** (viva vs original) de **feed** (raw vs adjusted) y comprueba si el signo sobrevive. Sin esto, no se sabe si 0,33 mejora una estrategia o un artefacto de datos.

**Coste.** 4 brazos × 362 sesiones = **1.448 session-runs**; 2–4 h de CPU; 2–4 días de ingeniería y revisión. No consume forward ni H1.

**Riesgo.** Sobre el baseline sellado: **bajo**, no se modifica. Sobre la original: **alto**, porque si el replay no reproduce 38 ops / +661,44 / PF 1,1328 / DD 1.967,82, la comparación entera queda invalidada y hay que reconstruirla antes de cualquier otra propuesta.

**Información.** **Muy alta.** Es la diferencia entre “la original es el control” y “la original es una lista de trades derivada”. También revela si el edge de 0,33 es config o feed.

**Gate.** Reproducir **38/38 ops**, neto ±1 USD, PF ±0,01 y DD ±1 %. Si falla, **STOP**; no se pasa a la puerta 2 ni a H1.

**No vale la pena si.** El feed raw no está disponible, el replay no es determinista o la reconstrucción cuesta más que la duda que resuelve. En ese caso, se declara la limitación y no se usa la original como “validada”.

### 3.2 #2 — Auditoría de fill y ledger ejecutable

**Qué se gana.** Convierte el puente **2.023,74** (0,33 mercado−híbrido) y el **2.287,86** (viva no-fills) en una distribución observada: fill rate, slippage, cola, parciales, subastas y halts. Decide si el techo de mercado es cobrable o si el suelo híbrido es el único número honesto.

**Coste.** **20–40 sesiones shadow**; 1–2 h de CPU; 1–2 semanas de ingeniería y captura; datos tick/quote. No se envían órdenes reales.

**Riesgo.** Sobre el baseline: **bajo**, no se toca. Sobre la original: **medio**, porque un fill rate bajo puede reducir el techo de mercado y cambiar la conclusión de 0,33, pero no valida la original hacia adelante.

**Información.** **Muy alta.** Es la puerta que evita gastar 5.002 sesiones en un edge que solo existe en el papel. El límite 0,33 ya mostró el peligro: 7.219,34 total, pero **OOS 97,28** y **fillable −381,08**; 14/15, no 15/15.

**Gate.** Fill rate ≥**90 %** (65/72) y neto ejecutable ≥**4.406,18**. Si no, se usa el híbrido y **no** se compra el techo de 6.429,92.

**No vale la pena si.** No hay ticks/cuotas, el shadow no puede medir fills o el fill rate queda por debajo del gate sin una explicación pre-registrada.

### 3.3 #3 — Trades de la original como control pareado (NUEVO)

**Qué se gana.** Descompone la diferencia en **cobertura** (más señales) y **selección/ejecución** (mejor trade en la misma señal). Compara 0,33, viva y original en las mismas fechas y, cuando sea posible, en las mismas señales. Es la forma barata de saber si 0,33 gana por tener más oportunidades o por elegir mejor.

**Coste.** **0 sesiones nuevas**; minutos de cómputo; 1–2 días de análisis. Usa los 38 trades originales y los 72 de la viva ya verificados.

**Riesgo.** **Bajo** para el baseline y la original: solo lectura. El riesgo es de muestra: pocas señales comunes y solapamiento; no prueba causalidad.

**Información.** **Alta y barata.** Si el delta pareado es ≤0, el edge es frecuencia/cobertura y no una mejor señal; eso cambia el diseño del forward y evita 5.002 sesiones mal dirigidas.

**Gate.** Delta pareado **>0** en señales comunes y no explicado solo por cobertura. Si es ≤0, se etiqueta “edge de frecuencia” y se replantea el trial.

**No vale la pena si.** Las señales comunes no se pueden identificar de forma fiable o la muestra común queda por debajo de ~20 ops.

### 3.4 #4 — Holdout H1 one-shot pre-registrado (ya en plan previo)

**Qué se gana.** Un chequeo limpio de **85 sesiones** (`2026-07-01 → 2026-10-30`) sobre 0,33, 0,30 y original. No confirma 0,33−0,30 —85 sesiones no tienen la potencia de 5.002— pero puede **vetar** un resultado que no se sostiene y detectar un DD o un fallo grosero.

**Coste.** **255 session-runs** (85 × 3); 1 día de CPU; 1 semana de preparación y revisión; **un solo uso**. No se ajusta nada después de abrir.

**Riesgo.** **Medio.** No toca el baseline, pero si se mira dos veces, se elige el umbral después o se reutiliza para otra hipótesis, H1 deja de ser holdout. La original no se modifica.

**Información.** **Media.** Detecta signo y estabilidad, no una diferencia fina. Es un veto barato, no una confirmación.

**Gate.** Si 0,33 no supera a 0,30 o el DD se dispara, **STOP**. Si es positivo, **no promueve**; solo no veta y se pasa al forward.

**No vale la pena si.** Se usa para elegir parámetros, se reutiliza o se pretende convertir en confirmatorio de 0,33−0,30.

### 3.5 #5 — Block bootstrap / OOS sintético (NUEVO)

**Qué se gana.** Una distribución del delta y del DD bajo dependencia temporal, sin datos nuevos. Estima la probabilidad de que 0,33 supere a 0,30, de que el resultado sea positivo fuera de W4 y de que el DD se mantenga. Sirve para decidir si el forward tiene sentido, no para sustituirlo.

**Coste.** **0 sesiones nuevas**; 10.000 remuestreos; 1–2 h de CPU; 2–3 días de análisis y pre-registro.

**Riesgo.** **Bajo** sobre el baseline y la original. El riesgo es de inferencia: el bootstrap no crea independencia, no corrige el escaneo y puede dar una falsa sensación de OOS.

**Información.** **Alta/media.** Cuantifica fragilidad y concentración; si el IC95 % incluye 0 o no hay 5/6 bloques positivos, evita comprar 5.002 sesiones.

**Gate.** IC95 % del delta, probabilidad de signo positivo y 5/6 bloques. Si el IC incluye 0 o la probabilidad es <80 %, **no se compra** el forward.

**No vale la pena si.** Se presenta como OOS real, no se respeta la dependencia por bloques o el resultado no cambia ninguna decisión.

### 3.6 #6 — Replicación en otro instrumento/activo (NUEVO)

**Qué se gana.** N efectivo barato y test de externalidad: si 0,33 funciona en otro futuro líquido, el edge no es solo MNQ; si no, es específico. Ayuda a distinguir una propiedad del mercado de una celda de MNQ.

**Coste.** **724–1.086 session-runs** (362 × 2–3 instrumentos); 1–2 días de CPU; 1–3 semanas de datos, contratos y limpieza. No toca el 8765.

**Riesgo.** **Bajo** sobre el baseline. **Medio** sobre la original: no la valida; añade otra familia de datos. **NQ/ES correlacionan**, así que el N efectivo no es 2–3× y la réplica puede ser más cara de lo que parece.

**Información.** **Alta si hay datos.** Test de especificidad y estabilidad; puede evitar generalizar un resultado MNQ-específico.

**Gate.** Mismo signo y magnitud dentro del IC. Si desaparece o se invierte, se etiqueta “MNQ-específico” y no se generaliza.

**No vale la pena si.** Los datos/contratos no son comparables, el coste de datos es alto o la correlación deja el N efectivo casi igual.

### 3.7 #7 — Familia de estrategia alternativa (NUEVO)

**Qué se gana.** Test de si el edge 0,33 es específico de esta estrategia o una propiedad genérica del mercado/ejecución. Evita sobreajustar la conclusión a una sola familia y ayuda a decidir si el hallazgo es “alpha” o “una celda”.

**Coste.** **724–1.086 session-runs** (362 × 2–3 familias); 2–4 semanas; alto esfuerzo de investigación y revisión.

**Riesgo.** **Bajo** sobre el baseline. **Alto de selección:** añade familias y multiplica pruebas; exige corrección múltiple y pre-registro.

**Información.** **Media.** Si otra familia también mejora con 0,33, el hallazgo es más general; si no, es específico y más frágil.

**Gate.** Si la familia alternativa no muestra el mismo efecto, se etiqueta “específico de esta estrategia”; si lo muestra, se revisa con corrección múltiple; si no hay efecto, se descarta.

**No vale la pena si.** Se usa para buscar otra celda ganadora sin pre-registro o el coste de desarrollo supera la información que aporta.

### 3.8 #8 — Sizing condicionado por régimen (NUEVO)

**Qué se gana.** Mejora el perfil neto/DD sin eliminar señales: tamaño según volatilidad, anchura del OR o ATR, con features **ex-ante**. No es un filtro W4-only; no cambia la entrada.

**Coste.** **0 sesiones nuevas**; 1–2 días; bootstrap, análisis de sensibilidad y pre-registro.

**Riesgo.** **Medio:** si cambia el sizing, el P&L deja de ser comparable con el baseline; no toca la config ni la original. El riesgo de overfit es alto porque W4 domina el train.

**Información.** **Media.** Puede reducir DD y cola, pero no crea edge; hay que demostrar que no es una forma de ocultar W4.

**Gate.** A/B separado: **+300 USD** vs `next_open`, PF ≥1,25, DD ≤1.800, IC90 pareado >0. Si no, descartar.

**No vale la pena si.** Se elige el régimen mirando W4, no hay features ex-ante o el sizing solo embellece el backtest.

### 3.9 #9 — Alpha de ejecución / marketable limit (ya en plan previo)

**Qué se gana.** Separa el alpha de señal del de ejecución. Prueba si una orden límite/marketable captura fills sin sacrificar OOS y si el fillable se mantiene positivo. El límite 0,33 ya midió **7.219,34** total, pero **OOS 97,28** y **fillable −381,08**; llena **14/15**, no 15/15. No es una mejora validada.

**Coste.** **20–40 sesiones shadow**; 1–2 semanas; datos tick/quote; 1–2 h de CPU. No se envían órdenes reales.

**Riesgo.** **Bajo** sobre el baseline. **Medio** sobre la original: no la valida; el modelo de fill (cola, parciales, adverse selection) es la fuente de riesgo.

**Información.** **Media.** Puede encontrar alpha de ejecución independiente, pero el resultado actual es negativo: el total sube in-sample y el OOS/fillable caen. No se adopta como primaria.

**Gate.** OOS >0 y fillable >0, con fill rate y cola/parciales. Si el OOS cae por debajo de **509,28** o el fillable es negativo, se descarta como primaria.

**No vale la pena si.** Se usa el total in-sample (7.219,34) como prueba, se ignoran cola/parciales o se aplica al 8765 sin forward.

### 3.10 #10 — VOI / criterios de kill (ya en plan previo)

**Qué se gana.** Decide si las 5.002 sesiones valen la pena **antes** de gastarlas: EVSI, coste de oportunidad y regla de retirada. Evita “gastar por gastar” y fija qué resultado haría abandonar.

**Coste.** **0 sesiones**; 1–2 días; sin cómputo pesado.

**Riesgo.** **Bajo** sobre el baseline y la original. El riesgo es que las assumptions del VOI dominen y den una falsa precisión.

**Información.** **Alta para la decisión.** Convierte el problema en “¿qué compra 5.002 sesiones?” y fija el kill.

**Gate.** EVSI > coste de 5.002 y la decisión cambia con el resultado. Si no, **no se gasta** y se elige la mejor alternativa barata.

**No vale la pena si.** El VOI se usa para justificar una decisión ya tomada o las assumptions son tan inciertas que no discriminan.

### 3.11 #11 — Forward shadow secuencial 742 → 5.002 (ya en plan previo)

**Qué se gana.** La única evidencia forward real: 742 como pilot de ejecución/futilidad y 5.002 como confirmatorio de 0,33−0,30. No toca el 8765; usa un runner/perfil separado.

**Coste.** **5.002 sesiones** (742 + 4.260); **898 ops**; meses; 10.000 remuestreos; alto coste operativo y de disciplina.

**Riesgo.** **Alto:** no toca el baseline sellado, pero consume el presupuesto y puede producir un falso positivo si no se pre-registra. La original queda como control.

**Información.** **Máxima si se ejecuta bien:** resuelve lo que el in-sample no separa. **Nula si se para en 742:** 742 solo paga 0,33−0,382; no paga 0,33−0,30.

**Gate.** 742: delta 0,33−0,30 ≥**3.130** híbrido o ≥**3.690** mercado; si no, **STOP**. 5.002: ex-W4 >0, W4 ≤70 %, OOS 1×/2× >0, DD ≤2.000, PF ≥1,10, 5/6 bloques, ≥60 ops.

**No vale la pena si.** 742 no alcanza el umbral, el presupuesto no está aprobado o se cambia el análisis después de ver los datos.

---

## 4. Secuencia recomendada y reglas de parada

### 4.1 Secuencia

**Fase 0 — Puerta de entrada (obligatoria, antes de cualquier gasto de 5.002).**
1. **#1 Replay nativo de la original + 2×2 feed×config.** Si no reproduce 38/38, +661,44, PF 1,1328 y DD 1.967,82, **STOP**.
2. **#2 Auditoría de fill y ledger ejecutable.** Si el fill rate no llega a 90 % o el neto ejecutable de 0,33 cae por debajo de 4.406,18, **STOP** y se queda el híbrido.

**Fase 1 — Información barata, sin sesiones nuevas.**
3. **#3 Control pareado original.** Delta pareado >0; si ≤0, el edge es cobertura y se replantea.
4. **#5 Block bootstrap / OOS sintético.** IC y 5/6 bloques; si no, no se compra forward.
5. **#10 VOI / kill criteria.** EVSI > coste; si no, no se gastan 5.002.

**Fase 2 — OOS limpio y validez externa.**
6. **#4 H1 one-shot**, solo después de 1–2 y con pre-registro; veto, no confirmación.
7. **#6 Replicación en otro instrumento**, si hay datos comparables; mismo signo o se etiqueta MNQ-específico.
8. **#7 Familia alternativa**, con corrección múltiple; si no, se etiqueta específica.

**Fase 3 — Ejecución y sizing.**
9. **#8 Sizing por régimen**, solo con features ex-ante y gates de DD/PF.
10. **#9 Alpha de ejecución / marketable limit**, solo si el fillable y el OOS se mantienen positivos.

**Fase 4 — Forward.**
11. **#11 Shadow secuencial:** 742 primero; si el delta 0,33−0,30 no alcanza **3.130** (híbrido) o **3.690** (mercado), **STOP**. Si alcanza, 5.002 y análisis único con α corregido 0,05/32.

**Las propuestas 1 y 2 del plan previo siguen siendo la puerta de entrada.** No se reordenan, no se sustituyen por H1, no se saltan con 742 y no se financian las 5.002 sin ellas.

### 4.2 Reglas de parada

1. **G0 — Replay nativo:** si no reproduce **38/38 ops, +661,44, PF 1,1328, DD 1.967,82** (tolerancia ±1 USD, ±0,01 PF, ±1 % DD), **STOP** y reconstruir baseline.
2. **G1 — Fill:** si el fill rate es <90 % o el neto ejecutable de 0,33 es <4.406,18, **STOP**; se usa híbrido y no se cobra el techo de mercado.
3. **G2 — 742:** si el delta 0,33−0,30 es <**3.130** híbrido o <**3.690** mercado, **STOP**; no se compran las 4.260 sesiones restantes.
4. **G3 — H1:** si el one-shot no supera a 0,30 o el DD se dispara, **STOP**; si es positivo, no promueve, solo no veta.
5. **G4 — Concentración:** si W4 >70 % del neto o ex-W4 ≤0, **STOP**; no se rescata con 0,34, límite o TP3.
6. **G5 — Múltiples pruebas:** si no se corrige la familia (α 0,05/32) o se añaden celdas después de ver resultados, **STOP**; el p 0,05 nominal no es un gate.
7. **G6 — Confirmatorio:** si a 5.002 el PF <1,10, DD >2.000, OOS 1×/2× ≤0, <5/6 bloques positivos o <60 ops, se **retira** la candidata. No se alarga la muestra para buscar significación.

**No se rescata un fallo con:** 0,34, orden límite, TP3, filtro W4-only, “quitar no-fills”, “contar no-fills” ni “0,33−0,382”. Esas son las salidas que el expediente ya midió y descartó.

---

## 5. Lo que no haría y por qué

| No haría | Por qué |
|---|---|
| **Promover la viva del 8765** | Pierde **−806,24** ejecutable vs **+670,14**; su +1.481,62 depende de 9 no-fills por **+2.287,86**. No es una mejora, es un artefacto de fill. |
| **Cambiar la config viva ahora** | No hay forward ni ledger ejecutable validado; cambiar el hash rompería la comparación y no hay evidencia para promover 0,33. |
| **Abrir H1 “para ver”** | H1 es un one-shot; si se usa para elegir o se reutiliza, se pierde. No tiene potencia para 0,33−0,30. |
| **Gastar 5.002 antes de las puertas 1–2** | La comparación original es derivada, no nativa, y el fill de 0,33 no está auditado. Serían 5.002 sesiones sobre una base mal medida. |
| **Usar 742 como confirmatorio de 0,33−0,30** | 742 es **14,8 %** de 5.002; solo paga 0,33−0,382 (455/82). No es un gate de edge. |
| **Usar 0,33−0,382 como prueba de edge** | El 0,382 ejecutable es **−806,24** y su ex-W4 **−3.053,70**; es un baseline roto. El contraste es un gate de ejecución, no de alpha. |
| **Contar no-fills o usar `signal_price`** | 9 no-fills de la viva (**+2.287,86**) y 7 de 0,33 (**+2.023,74**) no son ejecutables. Contarlos convierte un artefacto en una mejora falsa. |
| **Filtro W4-only / regla de régimen in-sample** | W4 es una ventana de 63 sesiones elegida in-sample; 9 fills de la viva y 4 de la original concentran el resultado. Sería overfit y no hay evidencia forward. |
| **0,34 como primaria** | 3.748,36, OOS 543,30, pero W4 82,99 %, ex-W4 637,60 y p 0,4750 frente a 0,33. Es robustez, no una segunda oportunidad. |
| **TP3, SL 300→200, contratos 8→5, validez 210→90, retest 24→12** | TP3 ejecutable **645,62** y OOS **−1.130,34**; SL **−1.468,36**; contratos +18,62 (p 0,8804); validez **−2.289,26**; retest −158,88. No hay una palanca de rentabilidad ahí. |
| **Orden límite como “fix” de no-llenables** | Llena **14/15**, no 15/15; total 7.219,34 pero OOS **97,28** y fillable **−381,08**. Es cambio de timing con coste OOS, no una mejora validada. |
| **Escanear 0,28–0,34 y elegir la mejor celda** | La vecindad ya se eligió con W1–W6; añadir celdas multiplica pruebas y convierte el p 0,05 en ruido. Si se hace, tendencia/dosis-respuesta pre-registrada y corrección. |
| **Llamar “validada” a la original** | +670,14 ejecutable, pero OOS **−1.886,74** y all-in OOS **−1.031,24**. Es el control menos malo, no una ganadora forward. |
| **Tocar el 8765, enviar órdenes o escribir config** | La misión es de solo lectura; el 8765 está en `paper`, `stopped`, `live_enabled=false`, y cualquier orden o reinicio invalidaría la evidencia y la comparación. |

---

## 6. Decisiones que quedan exclusivamente en manos del usuario

| Decisión | Opciones | Recomendación del análisis | Qué se necesita |
|---|---|---|---|
| **Autorizar la puerta 1** (replay nativo + 2×2) | Sí / no / esperar | **Sí**, antes de cualquier otra cosa | Confirmación explícita; no se ejecuta en este turno |
| **Autorizar la puerta 2** (fill audit shadow) | Sí / no / esperar | **Sí**, después de la puerta 1 | Confirmación y acceso a ticks/cuotas |
| **Abrir H1 one-shot** | Sí, una vez / no, mantener sellado | Solo si 1–2 y las pruebas baratas pasan; **no** para confirmar 0,33−0,30 | Pre-registro firmado y compromiso de un solo uso |
| **Gastar 742** | Sí / no | Solo si 1–2 y H1 no vetan; es pilot de ejecución/futilidad | Presupuesto y runner separado del 8765 |
| **Gastar las 5.002** | Sí / no / condicionado al pilot | Solo si 742 alcanza 3.130/3.690; si no, **no** | Presupuesto, pre-registro y α 0,05/32 |
| **Objetivo** | Neto / DD / robustez / OOS | El neto solo no basta: exigir ex-W4 >0 y W4 ≤70 % | Prioridad explícita |
| **Aceptar la dependencia de W4** | Sí / no | No como validación; solo como riesgo declarado | Decisión de política de riesgo |
| **Cambiar la config viva o crear forward** | Sí / no / más adelante | **No ahora**; solo después de gates y con un trial separado | Autorización explícita; no se toca el 8765 en este documento |
| **Replicar en otro instrumento / familia** | Sí / no | Solo si el edge sobrevive a 1–2 y H1; el coste es alto | Datos, contratos y presupuesto |
| **Retirar la línea si falla el confirmatorio** | Sí / no | **Sí**; el kill criteria debe estar escrito antes | Compromiso de no alargar la muestra |

---

## 7. Evidencia de no ejecución

### 7.1 Proceso del 8765: mismo PID y mismo arranque

| Comprobación | Valor observado | Comparación |
|---|---|---|
| PID | **16016** | Igual que la captura previa |
| Arranque | **2026-11-25T17:16:56.8276027−06:00** | Igual que `reports/valoracion_8765_actual_20261129/valoracion_8765_actual_vs_original_20261129.json` (`2026-11-25T17:16:56.8276027−06:00`) |
| `CreationDate` | 2026-11-25T17:16:56.8276020−06:00 | Coherente; sin reinicio |
| Listener | `127.0.0.1:8765` LISTENING, PID 16016 | Sin cambio |
| Estado | `paper`, `stopped`, `live_enabled=false`, broker `none` | Sin órdenes, sin motor activo |
| Hash de config | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Igual que la captura; no se escribió |
| Hora de inspección inicial | **2026-12-03 07:58:29 −06:00** | Solo lectura |

No se llamó a `/api/start`, `/api/stop`, `/api/config` ni a ningún endpoint de control. No se abrió la DB. No se envió ninguna orden desde el 8765 ni desde este turno. No se reinició, paró ni reconfiguró el proceso.

### 7.2 Sin artefactos nuevos **por este turno**; el forward paralelo sí escribió

Se tomó un manifiesto de todos los archivos bajo `reports/` y `data/` **antes** de escribir este documento. El manifiesto posterior se tomó a las **08:04:46 −06:00**:

| Manifiesto | SHA-256 | Archivos |
|---|---|---:|
| Previo (07:58) | `b487fe86dc86b6402472dca422220a6632d155a83fbf4cbeb4cdae97d4b41617` | 1.572 |
| Posterior (08:04:46) | `52383d4dedf23b5a102e19429e21983297957cc917e143cfa6758a0a4d191883` | 1.572 |

**El hash cambió y no se oculta.** Un **forward paralelo ajeno a este turno**, `data/forward/2026-12-01_p1_filter025` (PID **13132**, arrancado a las **08:00:01**, con supervisores/arms en 8775/8776), escribió **11 archivos existentes** mientras se redactaba este documento:

```text
data/forward/2026-12-01_p1_filter025/logs/panel.out
data/forward/2026-12-01_p1_filter025/autorun.jsonl
data/forward/2026-12-01_p1_filter025/autorun_state.json
data/forward/2026-12-01_p1_filter025/arms/treatment/ledger.jsonl
data/forward/2026-12-01_p1_filter025/arms/treatment/supervisor.jsonl
data/forward/2026-12-01_p1_filter025/arms/treatment/heartbeat.json
data/forward/2026-12-01_p1_filter025/arms/treatment/logs/arm-treatment.log
data/forward/2026-12-01_p1_filter025/arms/control/ledger.jsonl
data/forward/2026-12-01_p1_filter025/arms/control/supervisor.jsonl
data/forward/2026-12-01_p1_filter025/arms/control/heartbeat.json
data/forward/2026-12-01_p1_filter025/arms/control/logs/arm-control.log
```

No se creó ningún **path** nuevo: **1.572 → 1.572** archivos. Los 11 son archivos existentes modificados por ese forward. **No fue iniciado, tocado, reiniciado ni detenido por este turno**; no se inspeccionó su contenido ni se usaron sus cifras. El PID **16016** del 8765 no es el proceso que escribe esos archivos: el forward tiene PID **13132** y sus arms/supervisores en 8775/8776. A las **08:06:25 −06:00** el forward seguía escribiendo heartbeats/ledgers; el manifiesto posterior es una foto, no un estado final.

**Por tanto, la certificación honesta es:** este turno **no lanzó** backtest, replay, simulación, forward ni orden; **no escribió** config, DB, estrategia ni baseline; **no tocó** el 8765; y **no creó** un path nuevo de resultados o trades. Pero **no se puede certificar la ausencia global de registros nuevos** en `data/forward/`, porque el forward paralelo siguió escribiendo. El único path nuevo de este turno es este documento: `git status --short` lo muestra como `?? docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md`.

### 7.3 H1 sigue sellado

- H1 es `2026-07-01 → 2026-10-30`, **85 sesiones**.
- No se leyó, no se abrió, no se deselló y no se ejecutó ningún backtest sobre H1.
- No se creó ningún artefacto con nombres `h1`, `holdout` o similar en este turno.
- W5/W6 no son H1: se usaron para elegir la vecindad 0,28–0,34 y no son un holdout limpio.

### 7.4 Qué se ejecutó y qué no

**Sí se ejecutó (solo lectura):** `Get-Process`, `Get-CimInstance`, `netstat`, `tasklist`, `sha256sum`, `find`, `git status` y lecturas de archivos del repo.

**No se ejecutó desde este turno:** backtest, replay, simulación, forward, bootstrap nuevo, captura HTTP, apertura de DB, orden, reinicio, parada, reconfiguración, escritura de config, edición de estrategia o baseline, ni acceso a H1. El forward paralelo `2026-12-01_p1_filter025` (PID 13132) no fue iniciado, tocado ni detenido por este turno; siguió escribiendo por su cuenta.

---

## 8. Fuentes y reproducción

Este documento no ejecuta ninguna reproducción. Las fuentes primarias para una futura ejecución son:

| Fuente | Uso |
|---|---|
| `docs/INFORME_FINAL_8765_RENTABILIDAD_2026-12-03.md` | Informe final verificado; agregados, diff, W4, concentración y plan. |
| `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` | Valoración canónica; ledger original, all-in, fills y límites. |
| `docs/PROPUESTAS_RENTABILIDAD_2026-12-03.md` | N80, ranking, presupuesto de 742 y descartes. |
| `reports/strategy_improvement_proposal_20261203/strategy_improvement_proposal_20261203.md` | Desglose W1–W6, pairwises y robustness. |
| `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | Ledger original y comparación. |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | Viva, 0,30, 0,33, 0,34; bootstrap. |
| `reports/no_fill_filter_20261203/limit_fill_20261203.json` | Fill límite 0,33/0,34; 14/15 y OOS. |
| `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` | 72 trades lock; 63 fills/9 no-fills. |
| `reports/autoloop/_fresh_original_1x.json` | 38 trades originales; 37 fills/1 no-fill. |
| `docs/protocolo_backtest.lock.json` | Original canónica `#settings`; H1 y reglas. |

Los comandos de reproducción existentes están en `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` §7. **No se ejecutaron en este turno.**

---

## 9. Cierre

La línea 8765 no tiene una mejora demostrada: la viva pierde **−806,24** en el ledger ejecutable y su titular depende de **+2.287,86** de no-fills. La original es el control menos malo (**+670,14**), no una ganadora forward (**OOS −1.886,74**). La única candidata con efecto medido es **0,33**, pero su ventaja sobre 0,30 es **+1.205,22 con p 0,2754** y necesita **5.002 sesiones / 898 ops**; 742 solo paga 0,33−0,382 y no la confirma.

**La secuencia no cambia:** primero replay nativo de la original + 2×2 y auditoría de fill; después control pareado, block bootstrap y VOI; luego H1 one-shot y validez externa; al final, si todo pasa, 742 como pilot de futilidad y 5.002 como confirmatorio. **No se toca el 8765, no se abre H1 y no se gasta nada en este turno.**
