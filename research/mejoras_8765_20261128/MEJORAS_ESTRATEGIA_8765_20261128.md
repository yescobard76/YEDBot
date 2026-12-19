# Mejoras de estrategia del 8765 — auditoría read-only

**2026-11-28** · Datos: 72 operaciones paper, 362 sesiones, 151.530 velas, W1–W6. **H1 no usado.** No se envió ninguna orden a `/api/bot/*`, no se reinició el proceso y no se escribió en `profiles/`, `data/config.json`, la DB, H1 ni locks. El 8765 terminó la auditoría en **`stopped`**, paper, con **72 operaciones y +4.883,88 USD** históricos.

Artefactos reproducibles: [`analysis.py`](analysis.py), [`validate_report.py`](validate_report.py), [`segments.json`](segments.json), [`candidates.json`](candidates.json), [`recomputed_key_1x.json`](recomputed_key_1x.json), [`recomputed_1x.json`](recomputed_1x.json), [`recomputed_custom.json`](recomputed_custom.json) y [`verification.json`](verification.json). La segmentación se recalcula desde SQLite en modo read-only; los grupos de fill se re-derivan de las barras MNQ del CSV, no sólo del `fill_audit`; las cinco series clave se re-simularon con W1–W6 (`recomputed_key_1x.json`), las 22 variantes estándar de descartes en `recomputed_1x.json` y las dos post-hoc en `recomputed_custom.json`. `next_open_risk080` no forma parte de las 22: se conserva como contraste del artefacto 1x y no se cuenta como fresco. El artefacto 1x (`improvement_proposals_20261126_1x.json`, SHA-256 `07dde1be…e06e247`) se usa como contraste de valores esperados y para esa fila no re-simulada; no se cuenta como medición fresca. La medición 2× de `tp30` se añadió con el mismo harness al artefacto `improvement_proposals_20261126_2x.json` (SHA-256 `942096ca…f22e768`) y el combinado se regeneró (`f69c60ec…f8322765`); el detalle está en `TP30_2X_OOS_20261128.md`.

---

## 0. Veredicto

**No adoptar ninguna mejora ahora.** La única candidata que combina mejor neto, OOS positivo y DD < 2.000 en 1× y 2× es **`retr30`** (`or_retracement_pct 0,382 → 0,30`), pero su p bilateral es **0,1396**, el IC incluye cero y salió de una familia de 32 variantes no de referencia (35 filas del artefacto 1x). Es **hypothesis-generating**, no una ganancia probada.

La segunda es **`tp30`** (`tp_rr 2,0 → 3,0`), con **+2.036,54 USD** y p **0,0998** a 1×, pero su OOS es **+1,00 USD** a 1× y **−108,50 USD** a 2×: el doble coste lo gira negativo. A 2× el neto baja a **+3.171,80**, PF 1,34 y DD 1.850,06. La tercera es **`retr30 + riesgo 0,80 %`**, que baja el neto pero reduce el DD; es control de riesgo, no una mejora de rentabilidad.

**Antes de cambiar cualquier parámetro hay que corregir la medición de fills:** 9 de las 72 operaciones nunca fueron ejecutables en el nivel señalado, aportan el **82,49 %** del neto nominal y el subconjunto ejecutable con `next_open` es **negativo**. Cualquier ranking de parámetros es condicional a ese supuesto.

---

## 1. Vara de medir

| Serie | Ops | Neto | PF | DD | Lectura |
|---|---:|---:|---:|---:|---|
| DB paper, `signal_price` | 72 | **+4.883,88** | 1,55 | 1.330,82 | P&L nominal observado; no ejecutable |
| Manual 8/300, **`next_open`** | 72 | **+1.481,62** | 1,17 | **2.054,46** | vara principal de la misión |
| Original 5/200/150/12, `next_open` | 38 | **+661,44** | 1,13 | 1.967,82 | referencia establecida |
| **Delta manual − original** | — | **+820,18** | +0,04 | +86,64 | **p = 0,7288**; IC incluye cero |

La configuración manual viva se comprobó como **8/300/210/24**, TP 2R, `or_retracement_pct 0,382`, `touch` y `signal_price`; su SHA-256 es `1b981d24…d945f81c`. La original establecida es **5/200/150/12**. La diferencia entre el `signal_price` de la DB (**+4.883,88**) y el `next_open` re-simulado (**+1.481,62**) es **−3.402,26 USD**, **4,15 veces** el delta aparente de +820,18: el resultado nominal está dominado por el supuesto de fill, no por una ventaja demostrada. El artefacto 1x contiene además un `live_signal_price` re-simulado de +4.550,66 (coste distinto al de la DB) cuya diferencia con `next_open` es 3.069,04; no se usa para la fila nominal. Los artefactos contienen otras variantes para el mismo delta: p **0,501** (bootstrap clásico por ventana) y p **0,3644** (percentil one-sided por sesión; su bilateral derivado es **0,7288**). Cualquiera de las tres es > 0,05; la conclusión no cambia.

**Por qué conviven 0,7288, 0,501 y 0,3644.** El **0,7288** es el valor fijado por la misión para el delta manual−original: es el bilateral derivado del percentil one-sided por sesión **0,3644** (`2 × 0,3644`), y se conserva como vara externa. El **0,501** es el bootstrap clásico por ventana del mismo delta en `fill_audit_8765_20261126.json` / `valoracion_manual_vs_original_20261127.json`; no es un delta distinto. Sus diferencias son de método (ventana vs sesión; una vs dos colas), no una contradicción: los tres incluyen cero y ninguno es < 0,05. El p **0,1396** de `retr30` es otra comparación —`retr30` contra la base `next_open`— y por eso no debe compararse con 0,7288 como si midiera lo mismo.

### El hallazgo que domina todo

| Grupo de fill | Ops | Neto `signal_price` | PF | Neto `next_open` |
|---|---:|---:|---:|---:|
| `fillable_at_fill_bar` | 49 | +705,50 | 1,10 | +286,58 |
| `fillable_later` | 14 | +149,50 | 1,07 | **−1.092,82** |
| `never_fillable_before_exit` | 9 | **+4.028,88** | ∞ (9/9) | **+2.287,86** |
| **Total** | **72** | **+4.883,88** | **1,55** | **+1.481,62** |

Las **9 operaciones no ejecutables** explican **4.028,88 / 4.883,88 = 82,49 %** del neto nominal; las 63 ejecutables suman sólo **+705,50 +149,50 = +855,00** a `signal_price` y **−806,24** a `next_open`. La reproducción cruda desde las 151.530 velas MNQ da exactamente **49/14/9** y los mismos netos; la ventana de fill es inclusiva (`entry_ts ≤ vela ≤ exit_ts`) porque el toque de la vela de salida ocurre antes del cierre registrado por el motor. Con `< exit_ts` el mismo CSV daría 49/13/10 y no reproduciría la auditoría; la convención inclusiva es la publicada y está fijada en `validate_report.py`. Como comparación agregada —no pareada—, esas 63 ejecutables quedan **−1.467,68** por debajo de la original (+661,44). En otras palabras: **la ventaja de +820,18 contra la original no sobrevive a exigir un fill causal**. `limit30` (53 fills, +898,02) y `limit60` (63 fills, +1.143,50) siguen por debajo de `next_open` y tienen OOS negativo; el “edge” es mayoritariamente un artefacto de asumir que se llena un límite que el mercado no tocó.

No se afirma que `retr30` o `tp30` eliminen ese problema: las re-simulaciones de candidatos usan `next_open`, pero no tienen auditoría de no-fill por variante. Es una validación pendiente, no un detalle.

---

## 2. Segmentación de las 72 operaciones

Todas las cifras siguientes son descriptivas, `signal_price` y en la muestra completa; no son una nueva re-simulación causal. El JSON contiene los 17 meses y todos los cortes.

### 2.1 Ventanas y meses

| Ventana | Ops | Neto | PF | Win rate | % del neto |
|---|---:|---:|---:|---:|---:|
| W1 | 19 | +1.484,16 | 1,64 | 47,37 % | 30,39 % |
| W2 | 8 | +374,74 | 1,38 | 37,50 % | 7,67 % |
| W3 | 18 | −78,18 | 0,97 | 38,89 % | −1,60 % |
| W4 | 10 | **+3.113,76** | 3.244,50 | 90,00 % | **63,76 %** |
| W5 | 5 | **−530,02** | 0,50 | 20,00 % | −10,85 % |
| W6 | 12 | +519,42 | 1,26 | 41,67 % | 10,64 % |

El neto está **concentrado en W4** (10 operaciones, 90 % de acierto). W3 y W5 son negativas; W1 y W4 sostienen el resultado. Los peores meses son **septiembre 2025** (−1.120,56; 7 ops; PF 0,16) y **enero 2026** (−793,10; 3 ops; 0/3); marzo 2025 también pierde (−418,02; 7 ops). Los mejores son diciembre 2025 (+1.162,90; 4 ops), febrero 2025 (+1.064,02; 7 ops), octubre 2025 (+1.032,06; 4 ops) y agosto 2025 (+922,18; 4 ops). Todos son bloques pequeños: no se puede convertir “W4 es buena” o “septiembre es malo” en una regla sin OOS.

### 2.2 Hora de entrada

| Hora ET | Ops | Neto | PF | Win rate |
|---|---:|---:|---:|---:|
| 10:00–10:59 | 7 | +661,90 | 2,05 | 57,14 % |
| 11:00–11:59 | 27 | +301,24 | 1,08 | 40,74 % |
| 12:00–12:59 | 19 | **−692,04** | 0,78 | 31,58 % |
| 13:00–13:59 | 13 | **+3.596,56** | 7,15 | 76,92 % |
| 14:00–15:30 | 6 | +1.016,22 | 2,88 | 50,00 % |

La hora 12 es la única franja claramente negativa, pero 19 operaciones y un corte post-hoc no bastan para declararla estructural. La hora 13 concentra cuatro de las nueve operaciones no ejecutables, así que su PF 7,15 está contaminado por el mismo problema de fill. Los filtros horarios medidos confirman la ambigüedad: **11:30–12:30** sube +1.381,12 (PF 1,74; DD 811,48) pero p **0,4268** y sólo 4/6 ventanas positivas; **12:00–14:00** baja **−538,90**.

### 2.3 Dirección, tamaño, duración, stop y volatilidad

| Corte | Grupo | Ops | Neto | PF | Win rate |
|---|---|---:|---:|---:|---:|
| Dirección | Largo | 42 | +3.217,64 | 1,65 | 50,00 % |
| Dirección | Corto | 30 | +1.666,24 | 1,42 | 43,33 % |
| Tamaño | 1–2 contratos | 32 | +2.853,08 | 1,96 | 56,25 % |
| Tamaño | 3–4 | 24 | **+279,82** | 1,07 | 33,33 % |
| Tamaño | 5–6 | 12 | +1.414,42 | 1,88 | 50,00 % |
| Tamaño | 7–8 | 4 | +336,56 | 1,64 | 50,00 % |
| Duración | ≤30 min | 29 | +1.487,98 | 1,36 | 41,38 % |
| Duración | 31–120 min | 23 | **+487,74** | 1,14 | 34,78 % |
| Duración | 121–360 min | 20 | +2.908,16 | 3,21 | 70,00 % |
| Stop | ≤100 ticks | 13 | +944,58 | 1,51 | 46,15 % |
| Stop | 101–200 | 35 | +2.228,38 | 1,48 | 42,86 % |
| Stop | 201–300 | 24 | +1.710,92 | 1,71 | 54,17 % |
| OR width | ≤0,30 % | 11 | +1.625,32 | 2,68 | 63,64 % |
| OR width | 0,30–0,60 % | 41 | +2.572,58 | 1,51 | 48,78 % |
| OR width | 0,60–0,90 % | 16 | +886,60 | 1,41 | 37,50 % |
| OR width | >0,90 % | 4 | **−200,62** | 0,72 | 25,00 % |

El tamaño 3–4 y la duración 31–120 min son los segmentos más débiles, pero **no son reglas de entrada limpias**: el tamaño depende del riesgo/estructura y la duración es una consecuencia de la salida. No se propone “operar sólo 1–2 contratos” ni “cortar a 120 min” a partir de esto; los tests causales de time-stop y sizing están en la tabla de descartes. El OR >0,90 % es negativo con sólo 4 operaciones; el filtro de anchura se probó y falló OOS.

### 2.4 Concentración de pérdidas y ganancias

- **36 stops** suman **−8.799,28**; el peor es **−304,44** y el stop medio **−244,42**. Las 5 peores pérdidas son sólo **16,32 %** de la pérdida bruta; las 10 peores, **31,62 %**. No hay una cola catastrófica: el problema no es una pérdida extrema aislada.
- Las **26 TP** suman **+12.230,98**, y los **9 no-fillable** aportan **+4.028,88**. El beneficio sí está concentrado: W4 = **63,76 %** del neto y los 9 no-fillable = **82,49 %** del P&L nominal. No es un edge ancho; es un resultado dependiente de pocas operaciones y de fills favorables.
- **Todos los días tienen exactamente 1 operación** (72 días, 72 ops). El límite actual de 3 por día no se usa: un cap de 1, 2 o 3 deja exactamente las mismas 72 operaciones. No hay mejora por “limitar operaciones diarias” en esta muestra.

---

## 3. Candidatos medidos y ranking

La línea base es **`next_open` 72 ops / +1.481,62 / PF 1,17 / DD 2.054,46**. La columna “Δ neto” es contra esa línea. Todos los candidatos usan el mismo CSV, ventanas, costes 1× y `next_open`.

| # | Regla exacta | Ops | Neto | PF | DD | Δ neto | Δ PF | Δ DD | p | OOS | 2× |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | `strategy.or_retracement_pct: 0,382 → 0,30` | 68 | **4.291,10** | 1,67 | **1.683,42** | **+2.809,48** | +0,50 | **−371,04** | 0,1396 | **+610,04** (12) | 3.951,70 / 1,60 / DD 1.750,84 |
| 2 | `strategy.tp_rr: 2,0 → 3,0` | 72 | **3.518,16** | 1,38 | 1.756,52 | **+2.036,54** | +0,21 | **−297,94** | 0,0998 | +1,00 (17) | 3.171,80 / 1,34 / DD 1.850,06; OOS −108,50 |
| 3 | `or_retracement_pct 0,30` + `risk_per_trade_pct 1,0 → 0,80` | 68 | 2.914,46 | 1,59 | **1.090,00** | +1.432,84 | +0,42 | **−964,46** | 0,3366 | −91,04 (12) | 2.657,42 / 1,52 / DD 1.140,50 |

**#1 `retr30`.** Es la mejor combinación de neto, OOS y DD entre las 32 variantes no de referencia. Reduce el número de operaciones (68) y mejora el PF de 1,17 a 1,67; el DD baja 371,04 en 1× y 534,08 en 2×. Pero el IC95 % es **`[−962,15; +6.526,19]`**, incluye cero, y el OOS son 12 operaciones con W3 −1.354,60 y W4 +3.585,78. **N80 ≈ 1.286,5 sesiones ≈ 5,2 años**; no es un cambio para aplicar ahora. Validación: pre-registro forward con una sola clave, `next_open`, 1×/2×, DD < 2.000 y p < 0,05; no tocar el 8765.

**#2 `tp30`.** Es la mejora más simple: no cambia entradas ni tamaño; sólo el target. Sube el neto +2.036,54 y baja el DD 297,94 en 1×; a 2× queda en **+3.171,80 / PF 1,34 / DD 1.850,06**, así que **sí pasa el gate de DD**. Pero el OOS es **+1,00 USD** a 1× (PF 1,00) y **−108,50** a 2× (PF 0,95): no hay persistencia y el coste duplicado elimina el OOS nulo. El bootstrap 2× vs la viva da p **0,0814**. Validación: no se promueve; queda como hipótesis.

**#3 `retr30 + riesgo 0,80 %`.** Baja el neto a 2.914,46 (aún +1.432,84 sobre la base) y reduce el DD a 1.090,00 en 1× y 1.140,50 en 2×. El OOS es −91,04 y p 0,3366; no es una mejora de rentabilidad, es un **control de riesgo** que podría combinarse con la primera si el forward demuestra el edge. No se adopta.

---

## 4. Descartes explícitos

| Candidato | Ops | Neto | PF | DD | Δ neto | p | OOS (ops) | Por qué se descarta | Fuente |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `retr35` | 73 | 5.285,00 | 1,76 | 1.385,82 | +3.803,38 | 0,0114 | **−258,40** (15) | OOS negativo; p no sobrevive a 32 comparaciones | Fresca |
| `retr25` | 69 | 5.216,90 | 1,88 | 1.731,24 | +3.735,28 | 0,1182 | **−217,04** (11) | OOS negativo; IC incluye cero | Fresca |
| `retr30 + tp30` | 68 | 3.926,62 | 1,53 | **2.374,48** | +2.445,00 | 0,2534 | +613,54 (12) | DD > 2.000 y p alto | Fresca |
| `tp25` | 72 | 2.491,90 | 1,28 | 1.787,56 | +1.010,28 | 0,2366 | **−215,50** (17) | OOS negativo; inferior a TP30 | Fresca |
| `sl_buffer_ticks 4 → 2` | 72 | 2.196,42 | 1,26 | **2.002,94** | +714,80 | 0,3182 | −43,48 (17) | DD justo por encima de 2.000 | Fresca |
| `min_stop_or_ratio 0 → 0,25` | 43 | 1.853,58 | 1,42 | 1.698,28 | +371,96 | **0,835** | **−681,66** (6) | p alto; OOS negativo; sólo 3/6 ventanas | Fresca |
| `retest_tolerance 24 → 16` | 74 | 1.768,98 | 1,20 | 1.978,66 | +287,36 | n/d | **−848,72** (17) | OOS negativo | Fresca |
| `max_sl_ticks 300 → 250` | 60 | 1.533,74 | 1,20 | 1.817,02 | +52,12 | n/d | −503,04 (13) | Efecto casi nulo y OOS negativo | Fresca |
| `max_width_pct 1,2 → 1,0` | 70 | 1.289,56 | 1,15 | 2.362,74 | **−192,06** | n/d | −551,78 (16) | Empeora neto y DD | Fresca |
| `max_width_pct 1,2 → 0,6` | 52 | 2.421,74 | 1,44 | 1.816,06 | +940,12 | 0,4288 | **−1.403,02** (8) | Post-hoc; OOS negativo | Fresca post-hoc |
| `excl_1200_1400` | 40 | 942,72 | 1,19 | 1.863,04 | **−538,90** | n/d | −413,56 (7) | El signo es negativo en la viva 8/300 | Fresca |
| `excl_1130_1230` | 44 | 2.862,74 | 1,74 | 811,48 | +1.381,12 | **0,4268** | **+1.003,02** (10) | Sólo 4/6 ventanas; W1/W4 empeoran vs base | Fresca post-hoc |
| `time_stop 30/60/120` | 72 | 566,12 / 415,62 / 1.208,62 | 1,11 / 1,06 / 1,16 | 1.440,16 / 1.778,16 / 1.754,44 | −915,50 / −1.066,00 / −273,00 | n/d | +356,76 / −539,00 / −668,00 (17) | Sólo 30 min tiene OOS positivo; no compensa el neto | Fresca (3) |
| `risk_per_trade 0,6` | 72 | 809,46 | 1,16 | 1.067,40 | −672,16 | 0,5418 | −471,70 (17) | Baja neto; sólo reduce DD | Fresca |
| `risk_per_trade 0,7` | 72 | 838,42 | 1,14 | 1.282,28 | −643,20 | n/d | −490,16 (17) | Baja neto; sólo reduce DD | Fresca |
| `risk_per_trade 0,8` | 72 | 1.178,18 | 1,17 | 1.565,68 | −303,44 | n/d | −745,10 (17) | Baja neto; sólo reduce DD | **1x (no re-simulada)** |
| `max_contracts 6/7` | 72 | 1.443,06 / 1.462,34 | 1,17 | 2.044,50 / 2.049,48 | −38,56 / −19,28 | n/d | −668,00 (17) | DD > 2.000; no mejora | Fresca (2) |
| `limit15/30/60` | 47/53/63 | 350,08 / 898,02 / 1.143,50 | 1,06 / 1,14 / 1,16 | 1.908,40 / 1.398,50 / 1.811,44 | −1.131,54 / −583,60 / −338,12 | n/d | −374,18 / −764,12 / −880,34 (11/13/14) | El no-fill empeora el neto y el OOS | Fresca (3) |
| `SMT off` | 79 | 258,66 | 1,02 | 3.092,26 | −1.222,96 | n/d | −851,66 (19) | Destruye neto y DD | Fresca |
| `validity 150` | 58 | −1.033,74 | 0,87 | 2.748,02 | −2.515,36 | n/d | −2.000,14 (13) | Neto negativo y DD > 2.000 | Fresca |
| BE / trailing | — | — | — | — | — | — | — | No medido sobre la viva 8/300; P2+BE no es transferible; no se propone | — |

**Procedencia.** Las **22 variantes estándar** y las **2 post-hoc** están re-simuladas desde el CSV (`recomputed_1x.json` / `recomputed_custom.json`). `risk_per_trade 0,8` es la única fila de descartes que **no** forma parte de esas 22: se conserva del artefacto 1x (`improvement_proposals_20261126_1x.json`) y queda marcada como **1x (no re-simulada)**. `verification.json` enumera `fresh_standard` (22), `fresh_custom` (2) y `artifact_1x_only` (1); no se mezclan en los conteos. Los p de las dos post-hoc (`max_width_pct 0,6` y `excl 11:30–12:30`) se conservan de los contrastes publicados; sus agregados y OOS sí son frescos.

`n/d` significa que esa fila no tiene bootstrap pareado publicado; no se rellena con cero ni se compara con 0,7288. Los p de candidatas son siempre `candidata − next_open`, no el delta manual−original.

También se descarta **subir contratos** (7/8 ya está en el límite; 6/7 no mejora) y **limitar operaciones por día**: los 72 días tienen una sola operación; 1, 2 o 3 es indistinguible.

---

## 5. Qué es robusto y qué es hipótesis

**Robusto (mecánico):**
- El neto nominal del 8765 es **+4.883,88** y el `next_open` es **+1.481,62**; la diferencia de **3.402,26** es fill (el artefacto 1x con coste distinto da 3.069,04 para su `live_signal_price`; no se mezcla con la DB).
- **9/72** operaciones no eran ejecutables; aportan **82,49 %** del neto nominal; las 63 ejecutables suman **−806,24** a `next_open`.
- El límite de 3 operaciones/día no está activo: hay exactamente 1 por día.
- Los 36 stops son ≈ −1R; no hay una pérdida extrema que explique el resultado.
- La comparación manual-original **+820,18** es pequeña frente al ruido y tiene p > 0,05 en todas las variantes de bootstrap disponibles.

**Hipótesis, no prueba:**
- Que `retr30` o `tp30` repitan en forward. `retr30` p **0,1396**, IC incluye cero, OOS 12 ops, N80 ≈ **1.286,5 sesiones / 5,2 años**.
- Que la hora 12 sea estructuralmente mala o la hora 13 buena. Son cortes post-hoc con n 19/13, contaminados por no-fill y sin corrección por comparaciones.
- Que el tamaño 1–2 o la duración ≤30 min sean “mejores”: son endógenos (riesgo/estructura y salida), no reglas de entrada.
- Que un filtro de volatilidad `OR ≤0,60 %` sea robusto: +940,12 en la muestra, pero **OOS −1.403,02** y p 0,4288.
- Que `tp30` mantenga el OOS a 2×: **medido y no se sostiene** (OOS −108,50); que `retr30` sobreviva a no-fill: **no medido**.

Ninguna propuesta tiene forward, H1 o una muestra OOS mayor que W5–W6. La familia de 32 variantes no de referencia (35 filas en el artefacto 1x, incluidas las tres de referencia) no está corregida por comparaciones múltiples; incluso `retr35` (p 0,0114) falla OOS. No se presenta ninguna como ganancia probada.

---

## 6. Ranking final (rentabilidad esperada / esfuerzo / riesgo)

**P0 — antes de tocar parámetros:** corregir el fill. Medir `next_open` y, además, el **no-fill causal**; separar las 9 operaciones no ejecutables. Sin esto, cualquier mejora está sobrestimada. Esto no es una mejora de estrategia: es la condición para evaluarla.

1. **`retr30` — `strategy.or_retracement_pct 0,382 → 0,30`.**
   Evidencia: 68 ops, **+4.291,10**, PF 1,67, DD 1.683,42 (**−371,04** vs base); **+2.809,48** vs `next_open`; 2× **+3.951,70**, DD 1.750,84; OOS **+610,04**; p 0,1396. Esfuerzo: una clave. Riesgo: alta selección (32 no de referencia), OOS 12 ops, concentración W4, sin no-fill. Validación: forward pre-registrado, una sola clave, `next_open`, 1×/2×, DD < 2.000, p < 0,05 y N80 ≈ 1.286,5 sesiones. **No adoptar ahora.**

2. **`tp30` — `strategy.tp_rr 2,0 → 3,0`.**
   Evidencia: 72 ops, **+3.518,16**, PF 1,38, DD 1.756,52 (**−297,94** vs base) a 1×; a 2× **+3.171,80**, PF 1,34, DD 1.850,06; **+2.036,54** vs viva 1× y **+2.157,06** vs viva 2×. OOS **+1,00** a 1× y **−108,50** a 2×; p 0,0998 / 0,0814. Esfuerzo: una clave; no cambia entradas. Riesgo: OOS nulo/negativo, mismo problema de fill y 17 ops OOS. Validación: no se promueve; **no adoptar ahora.**

3. **`retr30 + risk_per_trade_pct 1,0 → 0,80`.**
   Evidencia: 68 ops, **+2.914,46**, PF 1,59, DD **1.090,00** (**−964,46** vs base); 2× **+2.657,42**, DD 1.140,50; **+1.432,84**; OOS −91,04; p 0,3366. Esfuerzo: dos claves. Riesgo: no mejora el neto frente a `retr30`; es un overlay de riesgo. Validación: sólo después de que `retr30` pase forward; **no adoptar ahora.**

**Descartados para el ranking:** `retr35`, `retr25`, `retr30+tp30`, `tp25`, `slbuf2`, `min_stop`, `retest16`, `sl250`, `maxwidth 1,0/0,6`, `excl 12–14`, `excl 11:30–12:30`, time-stops, sizing 0,6/0,7/0,8, contratos 6/7, límites causales, SMT off y validez 150. Los motivos están en la tabla anterior; ninguno supera a la vez neto, OOS, DD y ruido.

---

## 7. Estado final comprobado

| Comprobación | Resultado |
|---|---|
| `/api/status` | **`stopped`**, `paper`, sesión `2026-06-30` |
| Posición / órdenes | `null` / `[]` |
| Operaciones | **72** |
| Neto histórico | **+4.883,88 USD** |
| Health | `ok` |
| Config viva | SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** |
| DB | SHA-256 **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`** |
| H1 / locks | No leídos / no modificados |
| `/api/bot/*` | Ninguna llamada |
| Reinicio / config / DB | Ninguno |

### 7.1 Reproducibilidad y contraste

| Comprobación | Resultado |
|---|---|
| `fill_audit` vs DB | 72 `signal_id`, mismos 49/14/9, netos `signal_price` 705,50 / 149,50 / 4.028,88 |
| CSV crudo vs `fill_audit` | 0 discrepancias; 49/14/9 y 82,49 % del neto |
| W1–W6 desde DB | 19/8/18/10/5/12; +1.484,16 / +374,74 / −78,18 / +3.113,76 / −530,02 / +519,42; suma +4.883,88 |
| Línea base `next_open` | 72 / +1.481,62 / 1,17 / 2.054,46; original 38 / +661,44 / 1,13 / 1.967,82 |
| Efecto fill/costes | +4.883,88 − (+1.481,62) = **+3.402,26** |
| `retr30` | 68 / +4.291,10 / 1,67 / 1.683,42 / OOS +610,04 / p 0,1396 |
| `tp30` | 72 / +3.518,16 / 1,38 / 1.756,52 / OOS +1,00 / p 0,0998; 2× 72 / +3.171,80 / 1,34 / 1.850,06 / OOS −108,50 |
| `retr30 + riesgo 0,80 %` | 68 / +2.914,46 / 1,59 / 1.090,00 / OOS −91,04 / p 0,3366 |
| Descartes | 22 estándar frescas + 2 post-hoc frescas; `next_open_risk080` se conserva del 1x y no se cuenta como fresca |
| Entorno | `stopped`, paper, 72 ops, +4.883,88; hashes `1b981…`, `4b56…`, `1cc455…` |

Las tres filas del ranking se re-simularon desde el CSV con W1–W6 y `next_open` en `recomputed_key_1x.json` (5 series, 0 fallos, 379,1 s). Las **22 variantes estándar de descartes** se re-simularon en `recomputed_1x.json` (23 variantes incluyendo la base, W1–W6, 0 fallos, 1.745,3 s). Las **dos post-hoc** (`max_width_pct 0,6` y `excl 11:30–12:30`) se re-simularon con el mismo harness en `recomputed_custom.json` (6 ventanas, 0 fallos). `next_open_risk080` es la única fila de descartes que **no** se re-simuló: se conserva del artefacto 1x (`07dde1be…e06e247`) y se marca como tal. En total, las **27 series frescas** (3 shortlist + 22 estándar + 2 post-hoc) y la base se ejecutaron desde el CSV; la fila 1x se usa sólo como contraste y no se cuenta como fresca. `validate_report.py` falla si una fila fresca publicada no coincide y escribe `verification.json`; `p_values.json` y `table_p_values.json` guardan los p y la semilla/bloques usados.

El único trabajo de escritura fue crear este informe, `analysis.py`, `validate_report.py`, `recompute_candidates.py`, `recompute_custom.py`, `recompute_common.py`, `segments.json`, `candidates.json`, `recomputed_key_1x.json`, `recomputed_1x.json`, `recomputed_custom.json`, `p_values.json`, `table_p_values.json` y `verification.json` bajo `research/mejoras_8765_20261128/`; no se escribió en rutas del bot. El 8765 sigue exactamente como estaba: **detenido, paper, 72 operaciones, +4.883,88 USD históricos**.
