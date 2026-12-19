# Valoración única — config viva del 8765 vs original establecida

> **FUENTE CANÓNICA (2026-12-03).** Este documento sustituye a `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` y a `docs/LIVE_8765_VS_ORIGINAL_PROFITABILITY.md` para la comparación entre la config viva y la original. Los documentos anteriores se conservan como históricos.

**Fecha:** 2026-12-03  
**Naturaleza:** valoración de solo lectura. No se editó `profiles/live_8765/config.json`, no se abrió la DB en escritura (solo lectura SQLite `mode=ro` + `query_only=ON`), no se enviaron órdenes, no se reinició ni se tocó el proceso del 8765 y no se accedió al holdout H1.  
**Alcance:** W1–W6, 362 sesiones, `2025-01-10` → `2026-06-30`, `data/bars.csv` ajustado, capital inicial 25.000 USD.  
**Fuentes primarias:** `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` (`[J]`) y su informe (`[R]`); el ledger del original se deriva en `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` (`[C]`) con el mismo clasificador, porque `[J]` **no contiene un brazo original**. Los parámetros se leen de los ficheros de config (`[F]`).  
**Actualización 2026-12-03 (fill límite):** se incorpora el fill límite real de 0,33/0,34 (`[L]`, `[Lr]`), calibrado contra los 145 trades `next_open`. El resultado revierte la propuesta anterior: **llena 14/15, no evita 15/15**, y **no conserva el OOS**. La orden límite queda como candidata a forward, no como mejora validada.

---

## 0. Resumen ejecutivo

### 0.1 La respuesta

| Lectura | Viva 8765 | Original | Δ (viva − original) |
|---|---:|---:|---:|
| `next_open`, sin haircut | **+1.481,62** (72 ops) | **+661,44** (38 ops) | **+820,18** |
| Ejecutable, tras eliminar no-fills | **−806,24** (63 ops) | **+670,14** (37 ops) | **−1.476,38** |
| All-in (latencia + slip + MOC) | **−936,24** (63 ops) | **+1.198,14** (37 ops) | **−2.134,38** |
| OOS (W5+W6), ejecutable | **−1.455,84** | **−1.886,74** | **+430,90** |
| No-fills | **9 / +2.287,86** | **1 / −8,70** | — |

**La viva no mejora a la original en el ledger ejecutable.** Su ventaja aparente en `next_open` (+820,18) se convierte en una desventaja de −1.476,38 al eliminar los fills que nunca se tocaron. La causa es exacta y identificable: los 9 no-fills de la viva son take-profits que suman **+2.287,86**; al quitarlos, `1.481,62 − 2.287,86 = −806,24`. La original solo tiene **un** no-fill, que además es perdedor (−8,70), por lo que su ledger apenas cambia: `661,44 + 8,70 = 670,14`.

La dirección es robusta en las tres lecturas (ejecutable, all-in y drawdown), pero la magnitud no es estadísticamente concluyente: bootstrap del delta ejecutable **p = 0,4960**, IC 95 % **[−5.611,57; +2.780,08]**, con 63 vs 37 operaciones y sin forward. La conclusión defendible es: **la ventaja de la viva es un artefacto de fills no ejecutables, no una ventaja de estrategia; la original es la mejor base ejecutable de las dos, pero ninguna está validada hacia adelante** (ambas pierden en OOS).

**No confundir dos comparaciones.** La viva 8765 es la config 0,382 y tiene **9 no-fills**; su comparación con la original está en §3.1–3.5. Las variantes **0,33/0,34** son mejoras de la manual, no la viva; sus cifras (4.406,18 / 3.748,36 de baseline y 7.219,34 / 6.172,02 con límite) están en §3.6 y §3.6.1. El **14/15** es de esas variantes, no de la viva.

### 0.2 Qué parte es robusta y qué depende de pocas operaciones

| Afirmación | Confianza | Por qué |
|---|---|---|
| El haircut de fills invierte el signo de la comparación | **Alta** | Aritmética exacta: 9 no-fills = +2.287,86; `1.481,62 − 2.287,86 = −806,24`; la original solo pierde 1 no-fill de −8,70. |
| La viva tiene peor drawdown ejecutable (2.676,36 vs 1.967,82) y peor all-in (−936,24 vs +1.198,14) | **Alta** | Coherente en las tres lecturas; no depende de una sola operación. |
| La original es “mejor” en magnitud | **Baja/media** | Delta −1.476,38 con p 0,4960 e IC que cruza cero; 37 ops; in-sample. |
| La viva es mejor en OOS (+430,90) | **Baja** | Ambos OOS negativos; W5/W6 se usaron para seleccionar la vecindad de retracement; no es holdout limpio. |
| 0,33 es la mejor alternativa medida | **Media/baja** | +1.205,22 vs retr30 pero p 0,2754 y OOS 509,28 < 610,04; 85,86 % del neto en W4. |
| 0,34 es una alternativa preferible | **Muy baja** | Su neto depende de +1.890,86 de fills posteriores; all-in +153,40 vs retr30; p 0,7086. |
| La orden límite rescata los no-llenables y conserva el edge | **Rechazada** | Llena 14/15, no 15/15; total 7.219,34 / 6.172,02 pero OOS 97,28 / −145,70 y fillable −381,08 / −732,58; todo el gain nuevo es W1–W4. No validada; sólo forward. |

### 0.3 Recomendación ejecutiva (una sola)

**No cambiar el 8765.** La config manual del 8765 **no supera a la original establecida en el ledger ejecutable**: −806,24 vs +670,14 (con `next_open`: +1.481,62 vs +661,44); su ventaja aparente es un artefacto de 9 fills no ejecutables (+2.287,86), no una ventaja de estrategia. La alternativa medida que **conserva OOS positivo** es el **ledger ejecutable `next_open` con 0,33** (4.406,18 total / **509,28** OOS), con 0,34 como contraste (3.748,36 / **543,30**); se propone aplicar ese **ledger ejecutable (no la orden límite)** y llevar 0,33 a forward, **no a producción**. La **orden límite en `signal_entry` NO está validada**: llena **14/15** (no 15/15), sube el total a 7.219,34 / 6.172,02 pero baja el OOS a **97,28 / −145,70** y el bloque fillable a −381,08 / −732,58; todo el gain nuevo es W1–W4 in-sample. Queda como **candidata a forward**, nunca como mejora validada ni como filtro de no-llenables.

**Secuencia operativa:** (1) no promover la viva; (2) corregir el ledger/ejecución y usar la original como control; (3) tratar 0,33 `next_open` + haircut como candidata, no como ganadora; (4) abrir un forward A/B (viva, retr30, 0,33) antes de cualquier cambio de config; el holdout H1 sigue sellado.

### 0.4 Fill límite: 14/15, no 15/15

El modelo de fill límite real se calibró contra los 145 trades `next_open`: **143/145 exactos** y **2/145 tolerados** con 1,00 USD por el cierre NQ/MNQ; **0 mismatches**. La orden se arma en `retest+60`, sólo llena si el precio toca/atraviesa `signal_entry` antes de `breakout+210` (capado a 15:55) y el P&L sale del precio de fill, no de `next_open` ni de `entry_price`.

| Variante | Fills | No-fill | Neto límite | OOS | Δ total | Δ OOS | Fillable | Δ fillable | Never | Never neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **0,33** | 70 | 2 | **7.219,34** | **97,28** | +2.813,16 | **−412,00** | 4.025,10 | **−381,08** | **7/7** | 3.194,24 |
| **0,34** | 70 | 3 | **6.172,02** | **−145,70** | +2.423,66 | **−689,00** | 3.015,78 | **−732,58** | **7/8** | 3.156,24 |

Baseline auditado: **4.406,18 / 3.748,36** total; OOS **509,28 / 543,30**. El límite **llena 14 de los 15** “never”: 0,33 **7/7** y 0,34 **7/8**; sólo `2025-05-23-long` (0,34) no toca antes de expirar. Los 14 tocan el nivel **1–104 minutos antes de `entry_ts`**; el label anterior sólo miraba desde la entrada del motor. Los 2 fillables cancelados por validez (`2025-09-16-short`, `2025-09-25-long`) suman **−299,42**, así que no tomarlos no es edge positivo. El total sube por los 14 fills pre-entrada (3.194,24 / 3.156,24), todos W1–W4; el bloque fillable y el OOS caen en ambas variantes. La sensibilidad conservadora mantiene el signo: 6.834,76 / 5.810,26 total y 35,98 / −195,60 OOS.

**Lectura:** la orden límite no es un filtro de no-llenables ni una mejora validada; es un cambio de timing con coste OOS. En 0,34 el OOS es negativo. Si se explora, sólo 0,33 tiene un OOS positivo (97,28), todavía por debajo del baseline (509,28), y debe ir a forward. El modelo es OHLC 1m, sin ticks, cola ni parciales, y es un reprecio trade a trade, no un backtest path-dependent completo.

---

## 1. Las dos configuraciones

### 1.1 Identidad y hashes

| Objeto | Valor | Uso |
|---|---|---|
| `profiles/live_8765/config.json` | SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Config que sirve el 8765; coincide con el snapshot del JSON `[J]`. |
| Snapshot `reports/reprice_fill_audit_20261201/live_config_snapshot_20261201.json` | `1b981d24…f81c` | Base congelada usada por `[J]`. |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Perfil base de la original; se le aplica el parche `150/12`. |
| Original canónica efectiva | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` | Hash canónico citado por los documentos previos; la original no existe como fichero separado. |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | **Snapshot histórico, no es la config viva ni la original**. No usar para describir el 8765. |

La config viva es `8/300/210/24`, TP 2,0, `or_retracement`/`touch`, `signal_price`. La original es `5/200/150/12`, TP 3,0, `or_mid`/`close`, `next_open`. El resto de la estrategia (ORB, SMT, riesgo 1 %, 3 trades/día, una posición, comisiones 0,62/lado, slippage 1 tick, ventana 09:00–15:30, cierre 15:55, `min_stop_or_ratio=0`) es idéntico.

### 1.2 Diff campo a campo

El diff recursivo de las dos configuraciones devuelve **9 hojas distintas**: 8 de estrategia/ejecución y 1 de entorno. Fuente: `[F]`.

| # | Clave | Viva 8765 | Original | Canal | Lectura |
|---:|---|---:|---:|---|---|
| 1 | `execution.fill_model` | `signal_price` | `next_open` | Ejecución | La viva valora al precio de señal; la original, a la apertura siguiente. |
| 2 | `risk.max_contracts` | 8 | 5 | Sizing | Más tamaño máximo en la viva. |
| 3 | `risk.max_sl_ticks` | 300 | 200 | Stop / elegibilidad | La viva acepta stops más profundos. |
| 4 | `strategy.entry_reference` | `or_retracement` | `or_mid` | Precio / selección | Distinto nivel de entrada. |
| 5 | `strategy.entry_trigger` | `touch` | `close` | Timing / fill | La viva entra al tocar; la original exige cierre. |
| 6 | `strategy.setup_validity_minutes` | 210 | 150 | Selección | La viva mantiene el setup 60 min más. |
| 7 | `strategy.retest_tolerance_ticks` | 24 | 12 | Selección | La viva tolera el doble de retest. |
| 8 | `strategy.tp_rr` | 2,0 | 3,0 | Salida | Distinto objetivo de beneficio. |
| 9 | `feed.replay_speed` | 8,0 | 4,5 | Entorno | Solo cambia tiempo de pared; no se le atribuye P&L en este documento. |

`feed.provider` es `csv` en ambas y no es una diferencia efectiva. El diff anterior de 10 filas incluía `feed.provider` como control de harness; las diferencias económicas reales son las 8 primeras más el reloj.

**Origen de la original:** `profiles/backtest_real/config.json` (5 contratos, SL 200, TP 3, `or_mid`/`close`, `next_open`, replay 4,5) más el parche en memoria `setup_validity_minutes=150` y `retest_tolerance_ticks=12`. No se edita el fichero. El `data/config.json` histórico contiene 210/24 y no es la original; se usa solo como base de la lista de trades verificada `[C]`, a la que se aplica el parche 5/200/150/12.

---

## 2. Método y procedencia

### 2.1 Ledger común

Se usa el mismo clasificador de `reprice_retr33_34_20261202.py` para ambas configuraciones:

- nivel de fill: `meta.signal_entry`;
- largo llena si `low <= nivel`; corto si `high >= nivel`;
- se comprueba la vela de `entry_ts` y, si no, `entry_ts+60 .. exit_ts+60`;
- si el nivel no se toca nunca antes del exit, el trade es `never_fillable_before_exit` y se elimina;
- el resto conserva el P&L `next_open` del motor: **no se re-simula el fill ni se cambia el precio**;
- all-in: se entra una barra después en la apertura, con 2 ticks de slip adicional, comisión 1,24 por contrato (ida y vuelta) y 2 ticks de MOC. Es un escenario de estrés, no una cota.

Es un ledger de **disponibilidad de fill**, no un P&L de ejecución real: no modela cola, parciales ni prioridad. La comparación es homogénea entre las dos configs, pero no es una promesa de broker.

### 2.2 Por qué el original se deriva y no se estima

`[J]` contiene la viva (`manual`/`lock`), `retr30`, `retr33` y `retr34`, pero **no contiene un brazo original**. Para no inventar la cifra, el ledger original se deriva de la lista de 38 trades ya verificada de `reports/autoloop/_fresh_original_1x.json` (`[C]`), aplicando exactamente el mismo clasificador y el mismo estrés all-in. No se ejecutó un backtest nuevo ni se re-simuló el fill.

La derivación se calibrationa contra dos anclas:

| Ancla | Esperado | Derivado | ¿Cuadra? |
|---|---:|---:|---|
| Original `next_open`: ops / neto / PF / DD | 38 / 661,44 / 1,13 / 1.967,82 | 38 / 661,44 / 1,1328 / 1.967,82 | Sí |
| Viva `next_open`: ops / neto | 72 / 1.481,62 | 72 / 1.481,62 | Sí |
| Viva ejecutable: ops / neto / PF / DD / no-fill | 63 / −806,24 / 0,9080 / 2.676,36 / 9 | 63 / −806,24 / 0,9080 / 2.676,36 / 9 | Sí |
| Viva all-in ejecutable | −936,24 | −936,24 | Sí |

El runner `[C]` falla si cualquiera de estas anclas no coincide; la corrida terminó con exit 0. El agregado original `661,44 / 38 / PF 1,13 / DD 1.967,82` es el mismo que el de la original canónica de los documentos previos, lo que acredita que la lista de trades es la correcta.

### 2.3 Costes, ventanas y bootstrap

- Ventanas W1–W6, 362 sesiones, `data/bars.csv` (SHA-256 `1cc455e9…0af8a`), serie ajustada para el clasificador (SHA-256 `1c80da8b…d3e5f`).
- Coste base del motor: 0,62/lado y 1 tick de slippage; el all-in añade el estrés descrito.
- Bootstrap pareado por bloques de 20 sesiones, 10.000 remuestreos, semilla 20250102, 362 sesiones.
- Holdout H1 (`2026-07-01` → `2026-10-30`) **no usado**. La serie termina el `2026-06-30`.

### 2.4 Límites

- **Híbrido:** el ledger exige toque de límite pero valora al `next_open`; la viva real usa `entry_trigger=touch` y `fill_model=signal_price`. Por eso el número ejecutable no es el P&L nativo de la viva.
- **No-fills:** se eliminan, no se imputan. Es la decisión conservadora: un trade cuyo nivel nunca se tocó no es ejecutable.
- **W5/W6:** se usaron para seleccionar la vecindad 0,28–0,34; los p-valores son nominales y no corrigen el escaneo.
- **Sin forward:** todo es in-sample; el holdout sigue sellado.

---

## 3. Rentabilidad

### 3.1 `next_open`, sin haircut

| Brazo | Ops | Neto USD | PF | DD USD | Acierto | Expectancy | Fees |
|---|---:|---:|---:|---:|---:|---:|---:|
| Viva | 72 | **+1.481,62** | 1,1691 | 2.054,46 | 47,22 % | 20,58 | 262,88 |
| Original | 38 | **+661,44** | 1,1328 | 1.967,82 | 31,58 % | 17,41 | 178,56 |
| Δ viva − original | +34 | **+820,18** | +0,0363 | +86,64 | +15,64 pp | +3,17 | +84,32 |

Fuente: `[J] baselines.manual.next_open` para la viva; `[C] arms.original.next_open` para la original. En esta lectura la viva gana por más señales y más tamaño, no por mejor ejecución de las mismas señales (la descomposición de señales comunes es de los documentos previos y no se re-mide aquí).

### 3.2 Ejecutable, tras eliminar no-fills

| Brazo | Ops | Neto USD | PF | DD USD | Acierto | Expectancy | Fees | OOS | W4 | Ex-W4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva | 63 | **−806,24** | 0,9080 | 2.676,36 | 39,68 % | −12,80 | 218,24 | −1.455,84 | 2.247,46 | −3.053,70 |
| Original | 37 | **+670,14** | 1,1348 | 1.967,82 | 32,43 % | 18,11 | 172,36 | −1.886,74 | 2.034,12 | −1.363,98 |
| Δ viva − original | −26 | **−1.476,38** | −0,2268 | +708,54 | +7,25 pp | −30,91 | +45,88 | +430,90 | +213,34 | −1.689,72 |

Fuente: `[J] baselines.manual.executable` para la viva; `[C] arms.original.executable` para la original. El OOS es el neto de W5+W6 tras el mismo haircut.

Lectura: la viva conserva más operaciones (63 vs 37) y mejor acierto, pero su expectancy ejecutable es negativa y su DD es 708,54 USD mayor. La original gana en neto, PF, expectancy y DD. En OOS la viva es menos mala (+430,90), pero ambas son negativas.

### 3.3 No-fills y grupos de fill

| Brazo | Ops | No-fill n (%) | P&L no-fill | Solo fill en vela de entrada | Fills posteriores | Ejecutable |
|---|---:|---:|---:|---:|---:|---:|
| Viva | 72 | **9 (12,5 %)** | **+2.287,86** | 49 / +286,58 | 14 / −1.092,82 | −806,24 |
| Original | 38 | **1 (2,63 %)** | **−8,70** | 34 / +1.575,78 | 3 / −905,64 | +670,14 |

Fuente: `[J]` y `[C]`. Los 9 no-fills de la viva son **todos take-profit**; el único no-fill de la original también es take-profit, pero perdedor (−8,70, señal `2026-05-26-long-1779804000`).

Este es el hallazgo central: la viva debe +2.287,86 de su neto `next_open` a trades que nunca tocaron su nivel de entrada. Al eliminarlos, el neto pasa de +1.481,62 a −806,24. La original apenas cambia porque su único no-fill es una pérdida pequeña. **No se deben filtrar los no-fills como “malos trades”**: son los mejores trades en el papel, pero no son ejecutables; el problema es el modelo de fill, no la selección.

### 3.4 All-in

| Brazo | Ops | Neto all-in | DD | OOS all-in | Barras faltantes |
|---|---:|---:|---:|---:|---:|
| Viva | 63 | **−936,24** | 2.770,36 | −1.245,34 | 0 |
| Original | 37 | **+1.198,14** | 1.358,30 | −1.031,24 | 0 |
| Δ viva − original | −26 | **−2.134,38** | +1.412,06 | −214,10 | — |

Fuente: `[J] baselines.manual.allin_executable` y `[C] arms.original.allin_executable`. El all-in no es monótono: en esta muestra la original mejora respecto a su ejecutable y la viva empeora. Es un escenario de estrés, no una cota inferior ni una predicción.

### 3.5 Dependencia de W4

| Brazo | Neto ejecutable | W4 | Ex-W4 | W4 / neto |
|---|---:|---:|---:|---:|
| Viva | −806,24 | 2.247,46 | −3.053,70 | −278,76 % |
| Original | +670,14 | 2.034,12 | −1.363,98 | 303,54 % |

Fuente: `[J]` y `[C]`. Ambas dependen de W4, pero la viva tiene un ex-W4 mucho más negativo (−3.053,70 vs −1.363,98): fuera de W4, la viva pierde 1.689,72 USD más que la original. La concentración en W4 es un riesgo de régimen, no una prueba de robustez.

### 3.6 Contraste entre variantes de retracement

Las variantes `retr30`, `retr33` y `retr34` son la config viva con `or_retracement_pct` cambiado y `fill_model=next_open`; no son la original.

| Brazo | Ejecutable | Ops | PF | DD | No-fill n / P&L | OOS | W4 | Ex-W4 | All-in | Solo fill entrada | Fills posteriores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva 0,382 | **−806,24** | 63 | 0,9080 | 2.676,36 | 9 / +2.287,86 | −1.455,84 | 2.247,46 | −3.053,70 | −936,24 | 49 / +286,58 | 14 / −1.092,82 |
| `retr30` | **3.200,96** | 64 | 1,4978 | 1.913,68 | 4 / +1.090,14 | 610,04 | 3.585,78 | −384,82 | 3.047,96 | 41 / +776,44 | 23 / +2.424,52 |
| **0,33** | **4.406,18** | 65 | 1,6575 | 1.724,38 | 7 / +2.023,74 | 509,28 | 3.783,32 | +622,86 | 3.908,68 | 54 / +4.287,92 | 11 / +118,26 |
| **0,34** | **3.748,36** | 65 | 1,5840 | 1.809,62 | 8 / +2.520,26 | 543,30 | 3.110,76 | +637,60 | 3.201,36 | 49 / +1.857,50 | 16 / +1.890,86 |

Fuente: `[J] variants`; los grupos y no-fills salen del mismo JSON y del informe `[R]`. Todos los no-fills de estas variantes son take-profit.

Deltas:

| Comparación | Delta ejecutable | p dos colas | IC 95 % | OOS |
|---|---:|---:|---|---:|
| `retr30` vs viva | **+4.007,20** | — (no calculado) | — | — |
| **0,33** vs viva | **+5.212,42** | <0,0001 | +2.456,59 .. +8.178,83 | 509,28 |
| **0,34** vs viva | **+4.554,60** | <0,0001 | +1.885,95 .. +7.769,86 | 543,30 |
| **0,33** vs `retr30` | **+1.205,22** | **0,2754** | −747,03 .. +3.619,55 | 509,28 vs 610,04 |
| **0,34** vs `retr30` | **+547,40** | **0,7086** | −1.896,06 .. +3.269,52 | 543,30 vs 610,04 |
| **0,33** vs **0,34** | **+657,82** | **0,4750** | −2.483,46 .. +1.053,74 (0,34−0,33) | −34,02 |

Lectura:

- **0,33 es el mayor neto ejecutable medido** (+4.406,18) y el más robusto al supuesto de fill: 4.287,92 de su neto vienen de fills en la vela de entrada y solo 118,26 de fills posteriores. También es el único, junto con 0,34, con ex-W4 positivo.
- **Pero no supera a `retr30` con significación** (+1.205,22, p 0,2754), **no gana en OOS** (509,28 vs 610,04) y concentra el **85,86 %** del neto en W4. La ventaja sale de una vecindad elegida con W1–W6, no de un holdout limpio.
- **0,34 es más frágil**: 1.857,50 de su neto viene de fills en la vela de entrada y 1.890,86 de fills posteriores; su all-in solo supera a `retr30` en +153,40. No hay evidencia para preferirla sobre 0,33.
- **0,33 vs 0,34** no es concluyente: +657,82 con p 0,475; W4 +672,56 para 0,33; 496,52 de esa diferencia son el no-fill extra de 0,34; ex-W4, 0,34 es +14,74 mejor. La diferencia es de disponibilidad de fill, no una ventaja robusta de señal.
- **Concentración en W4:** 0,33 el 85,86 %, 0,34 el 82,99 % y `retr30` el 112,02 % (ex-W4 negativo). Las tres dependen de W4; el menor share de 0,34 no la hace más robusta porque su ex-W4 positivo depende de fills posteriores.

### 3.6.1 Fill límite real: 14/15, no 15/15

El fill límite se mide sobre las mismas 145 señales, con la orden armada en `retest+60`, válida hasta `breakout+210` (capado a 15:55) y fill al tocar/atravesar `signal_entry`. El P&L se recalcula desde el precio de fill, no desde `next_open` ni `entry_price`; las salidas usan `ExecutionEngine._manage_position`. Calibración: **143/145 exactos** y 2/145 tolerados a 1,00 USD por el cierre NQ/MNQ; **0 mismatches**.

| Variante | Fills | No-fill | Neto límite | OOS | Δ total | Δ OOS | Neto fillable | Δ fillable | Never | Never neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **0,33** | 70 | 2 | **7.219,34** | **97,28** | +2.813,16 | **−412,00** | 4.025,10 | **−381,08** | **7/7** | 3.194,24 |
| **0,34** | 70 | 3 | **6.172,02** | **−145,70** | +2.423,66 | **−689,00** | 3.015,78 | **−732,58** | **7/8** | 3.156,24 |
| Baseline 0,33 | 65 | 7 | 4.406,18 | 509,28 | — | — | 4.406,18 | — | — | 2.023,74 |
| Baseline 0,34 | 65 | 8 | 3.748,36 | 543,30 | — | — | 3.748,36 | — | — | 2.520,26 |

El límite **llena 14 de los 15** “never”: 0,33 **7/7** y 0,34 **7/8**; sólo `2025-05-23-long` (0,34) no toca antes de expirar. Los 14 tocan el nivel **1–104 minutos antes de `entry_ts`**; el label anterior sólo miraba desde la entrada del motor, por eso el “15/15 evitados” era un artefacto. Los 2 fillables cancelados por validez (`2025-09-16-short`, `2025-09-25-long`) suman **−299,42**; no tomarlos no es edge positivo. El total sube por los 14 fills pre-entrada (3.194,24 / 3.156,24), todos W1–W4; el bloque fillable y el OOS caen en ambas. La sensibilidad conservadora mantiene el signo: 6.834,76 / 5.810,26 total y 35,98 / −195,60 OOS.

**Limitaciones:** OHLC 1m, no ticks; el toque de mecha cuenta; se asume fill completo sin cola ni parciales; el gap se llena al open en el caso base y al nivel en el conservador; la vela de fill sólo se evalúa si el fill fue al open. Es un **reprecio trade a trade** de las 145 señales, no un backtest path-dependent completo (no re-ejecuta `max_trades_per_day`, cooldown, solapamiento, límites diarios ni sizing/equity). Qty/stop/target quedan fijos. W5/W6 no es un holdout limpio; no hay forward/LIVE.

### 3.7 Incertidumbre

| Comparación | Delta | IC 95 % | p | Ops | Lectura |
|---|---:|---|---:|---:|---|
| Viva − original, ejecutable | **−1.476,38** | −5.611,57 .. +2.780,08 | **0,4960** | 63 / 37 | No significativo; el signo favorece a la original. |
| Viva − original, `next_open` | **+820,18** | −3.646,70 .. +5.451,06 | **0,7266** | 72 / 38 | No significativo; el signo favorece a la viva. |
| 0,33 − `retr30`, ejecutable | **+1.205,22** | −747,03 .. +3.619,55 | **0,2754** | 65 / 64 | No significativo. |
| 0,34 − `retr30`, ejecutable | **+547,40** | −1.896,06 .. +3.269,52 | **0,7086** | 65 / 64 | No significativo. |
| 0,33 − 0,34, ejecutable | **+657,82** | −2.483,46 .. +1.053,74 (0,34−0,33) | **0,4750** | 65 / 65 | No significativo. |

Fuente: `[C] comparisons` para la comparación viva/original; `[J] variants.*.bootstrap_*` y `[R] §3` para las variantes. Los p-valores son descriptivos, no gates de promoción; no corrigen las comparaciones múltiples.

La inversión de signo **no es un problema de muestra**: es una identidad contable. Los 9 no-fills de la viva valen +2.287,86 y su `next_open` es +1.481,62; al eliminarlos queda −806,24. La incertidumbre estadística aplica a la diferencia restante entre dos estrategias, no al hecho de que un fill no ejecutable no se puede cobrar.

### 3.8 Lo que no está medido

| Dato | Estado |
|---|---|
| Original con `signal_price` (su P&L nativo comparable a la viva nativa) | **No medido** en `[J]` ni en `[C]`. |
| Original con 0,33/0,34 | **No medido**. |
| Coste 2× (1,24/lado + 2 ticks) para el ledger ejecutable | **No medido**; el all-in es otro estrés, no 2×. |
| Forward o H1 | **No medido**; H1 sellado. |
| Sensibilidad a sizing, stop 200/300, TP 2/3 aislados | **No medido en este documento**; no se les asigna cifra. |
| P&L real de broker, cola, parciales | **No medido**; el ledger es de disponibilidad. |

---

## 4. Veredicto

### 4.1 La viva empeora a la original en el ledger ejecutable

La config viva gana en `next_open` (+820,18) porque el motor le asigna 9 take-profits que nunca tocaron su nivel de entrada. Esos 9 trades suman +2.287,86; al eliminarlos, la viva queda en **−806,24**. La original, que solo pierde un no-fill de −8,70, queda en **+670,14**. La diferencia ejecutable es **−1.476,38** para la viva; la all-in, **−2.134,38**. El drawdown también es peor (2.676,36 vs 1.967,82) y el PF ejecutable es 0,9080 frente a 1,1348.

**Por tanto: la viva no mejora a la original; su ventaja aparente es un artefacto de fills no ejecutables.** La inversión del signo es contabilidad de fills; además, incluso entre los fills que sí se tocan, la viva rinde menos (286,58 vs 1.575,78), así que la diferencia restante también favorece a la original.

### 4.2 Magnitud y robustez

- **Robusto:** el signo del haircut y la causa (9 no-fills, todos TP, +2.287,86); el peor DD ejecutable de la viva; el peor all-in de la viva; el hecho de que la original solo tiene 1 no-fill perdedor. Estas conclusiones no dependen de una operación concreta.
- **No robusto:** la magnitud exacta de −1.476,38 (p 0,4960; IC cruza cero; 63/37 ops) y la afirmación de que la original sea mejor “hacia adelante”. La original también pierde en OOS (−1.886,74) y su all-in positivo es un escenario, no una validación.
- **Depende de pocas operaciones:** la ventaja de 0,33 sobre `retr30` (+1.205,22; p 0,2754), la de 0,34 (+547,40; p 0,7086) y el OOS de ambas. 0,33 tiene 65 ops y 7 no-fills; 0,34, 65 y 8; la original, 37 y 1.
- **Régimen:** las dos configuraciones dependen de W4. La viva tiene ex-W4 −3.053,70; la original, −1.363,98. La original pierde menos fuera de W4 en la muestra, pero W4 sigue siendo el motor del resultado.

### 4.3 Lectura operativa

- **No cambiar el 8765** con esta evidencia. La viva no es una mejora demostrada; el ledger ejecutable la deja perdedora.
- **Usar la original como control** en cualquier A/B futuro: es la base ejecutable menos mala y evita optimizar contra un baseline inflado por no-fills.
- **0,33 no es una promoción, es una candidata.** Su +5.212,42 vs la viva es grande, pero su incremental sobre `retr30` no es significativo y su OOS es inferior. Necesita forward pre-registrado.
- **La orden límite tampoco es la excepción.** Llena 14/15, no 15/15; el total sube a 7.219,34 / 6.172,02 pero el OOS cae a 97,28 / −145,70 y el bloque fillable pierde −381,08 / −732,58. Todo el gain nuevo es W1–W4. Queda como candidata a forward, no como mejora validada.
- **La alternativa que conserva OOS es el baseline `next_open` + haircut:** 4.406,18 / 3.748,36 total y 509,28 / 543,30 OOS; 0,33 es la candidata, 0,34 el contraste. No es una promoción sin forward.
- **El holdout H1 sigue sellado.** Ninguna conclusión de este documento lo usa.

---

## 5. Mejoras priorizadas por rentabilidad esperada

El orden no es “lo que más neto nominal da”, sino “lo que más cambia el P&L esperado después de corregir el ledger”. Cada propuesta se ancla en una cifra de `[J]`, `[C]` o `[R]`; las que no tienen medición se marcan como hipótesis y no se les asigna delta.

### 5.1 Ranking

| # | Mejora | Tipo | Efecto medido | Mecanismo | Coste / riesgo | Confianza |
|---:|---|---|---|---|---|---|
| 1 | **Ledger ejecutable + benchmark original** | **Causa de la pérdida** | Elimina +2.287,86 de P&L no ejecutable; viva −806,24 vs original +670,14; all-in −936,24 vs +1.198,14 | Valorar solo fills que se tocan; separar límite real, mercado e híbrido; comparar contra la original, no contra la viva | Código de ejecución y forward; riesgo de cola/parciales | **Alta** en el diagnóstico; media en el resultado del fix |
| 2 | **0,33 `next_open` + haircut (alternativa medida)** | **Mejora medida, no validada** | 4.406,18 total; **509,28 OOS**; PF 1,6575; DD 1.724,38; ex-W4 +622,86 | Retroceso más superficial: más fills/entradas en W1–W4 y mejor precio; se valora el ledger ejecutable, no el límite | Cambio de config + forward; riesgo de sobreajuste y régimen W4 | **Media/baja**; es la alternativa que conserva OOS, no una ganadora |
| 3 | **Forward A/B viva / `retr30` / 0,33** | **Gate** | Sin delta asignado; resuelve OOS y selección | Medir en prospectivo lo que el in-sample no separa | Tiempo y disciplina; no toca el 8765 | **Alta** en la necesidad; baja en el resultado |
| 4 | **Orden límite en `signal_entry`** | **Rechazada**; no ataca la causa | **NO validada.** Total 7.219,34 / 6.172,02; OOS **97,28 / −145,70**; fillable **−381,08 / −732,58**; llena **14/15**, no 15/15; todo el gain nuevo es W1–W4 | Cambio de timing: límite en el nivel desde el retest; captura 14 toques pre-entrada pero recorta los fills originales y el OOS | Modelo OHLC sin cola/parciales; no path-dependent; sólo forward, nunca producción | **Rechazada como mejora; candidata a forward** |
| 5 | **Score de selección/régimen** | **Solo reduce daño** | **Medido 2026-12-03:** W5–W6 7 ops, −363,08 vs −1.455,84 (**+1.092,76**), DD 659,20 vs 1.717,60; R² LOO −0,061; no promovible | Filtrar por SMT, anchura OR, retest/stop, hora y gap; el filtro reduce pérdida pero no la elimina | I+D y sobreajuste; W4 domina el train y W5/W6 ya se usaron para la vecindad | **Baja**; mejora parcial, no confirmatoria |

**Orden y tipo.** El ledger va primero porque **corrige la causa** de que la viva parezca rentable; sin esa corrección, cualquier comparación de neto está inflada y el orden de las demás propuestas cambia. Si se ordena solo por neto nominal medido, **0,33 sería primero** (4.406,18; OOS 509,28), pero no es una mejora validada. El forward es un **gate**, no P&L; la orden límite se **rechaza** porque empeora OOS; el score **solo reduce daño** (−363,08, todavía negativo). Las cinco no son sumables y ninguna autoriza a tocar el 8765.

### 5.2 #1 — Corregir el ledger de fills y el benchmark

**Mecanismo.** El P&L debe reconocer solo trades cuyo nivel de entrada se tocó. Hoy la viva se compara en `next_open` y parece ganar +820,18; al exigir toque, pierde −806,24. El primer paso no es elegir otro parámetro, sino medir con un ledger ejecutable y usar la original como control. Después, separar tres modelos: límite real (con cola/parciales), mercado y el híbrido actual. El `all-in` ya muestra que la conclusión no es un artefacto de un solo supuesto: la original queda +1.198,14 y la viva −936,24.

**Evidencia a favor.** Los 9 no-fills de la viva son todos take-profit y suman +2.287,86; la identidad `1.481,62 − 2.287,86 = −806,24` es exacta. La original solo tiene 1 no-fill, perdedor (−8,70), y su neto ejecutable (670,14) es casi su `next_open` (661,44). El DD y el all-in confirman la dirección.

**Evidencia en contra.** El ledger es un híbrido: exige toque pero valora a `next_open`; no modela cola ni prioridad. Si en ejecución real el límite se llenara en algunos de esos 9 trades, el resultado podría mejorar; pero el clasificador dice que el precio nunca tocó el nivel, así que no se puede cobrar sin un supuesto adicional. El all-in no es una cota inferior.

**Riesgo/coste.** Implementar un modelo de límite real (cola, parciales, adverse selection) y un forward que lo valide. El riesgo es sobreoptimizar el modelo de ejecución; el coste es tiempo de desarrollo y una muestra prospectiva.

**Confianza.** Alta en que este es el primer problema a corregir; media en que el fix, por sí solo, convierta a la viva en rentable. No se le asigna un delta prospectivo.

### 5.3 #2 — 0,33 `next_open` + haircut como candidata (alternativa que conserva OOS)

**Mecanismo.** Un retroceso del 33 % (frente al 38,2 % de la viva) sitúa el nivel más cerca del precio de ruptura: se toca antes y con más probabilidad; en la muestra mejora el neto de W1–W4 y conserva 65 operaciones ejecutables frente a 63. El resultado es el mayor neto ejecutable de las variantes: 4.406,18, con PF 1,6575 y DD 1.724,38.

**Evidencia a favor.** +5.212,42 vs la viva (p <0,0001), +1.205,22 vs `retr30`; ex-W4 positivo (+622,86); 4.287,92 de su neto vienen de fills en la vela de entrada (solo 118,26 de fills posteriores), por lo que es la menos dependiente del supuesto de fill; 7 no-fills, todos TP, +2.023,74.

**Evidencia en contra.** Frente a `retr30`, el incremental no es significativo (p 0,2754; IC −747,03..+3.619,55) y el OOS es peor (509,28 vs 610,04). El 85,86 % del neto está en W4; la vecindad 0,28–0,34 se eligió usando W1–W6, así que W5/W6 no es un holdout limpio. 0,33 vs 0,34 tampoco es concluyente (+657,82; p 0,475).

**Riesgo/coste.** Un cambio de config es reversible, pero promoverlo sin forward sería sobreajuste. El coste es un A/B prospectivo con 0,33 como tratamiento, `retr30` como control y la original como referencia; el riesgo es que W4 no se repita.

**Confianza.** Media/baja. Es la mejor candidata medida, no una ganadora validada. No se debe tocar el 8765 con esta evidencia.

**Con fill límite (no validado).** 0,33 llena **7/7** de sus “never”, sube el total a **7.219,34** pero baja el OOS a **97,28** y el fillable en **−381,08**; 0,34 llena 7/8, total 6.172,02, OOS **−145,70**, fillable **−732,58**. No es la alternativa que conserva OOS; ver §3.6.1.

### 5.4 #3 — Forward A/B antes de cualquier cambio

**Mecanismo.** El in-sample no puede separar 0,33 de `retr30` (p 0,2754) ni demostrar que la original sea mejor a futuro (p 0,4960). Un forward pre-registrado, en un runner separado del 8765, con las tres ramas y los mismos costes, es la única forma de convertir estas diferencias en evidencia.

**Evidencia a favor.** 0,33 gana en neto ejecutable pero pierde OOS (509,28 vs 610,04); la original gana el ledger ejecutable pero pierde OOS (−1.886,74 vs −1.455,84); ambos OOS son negativos. La selección de la vecindad usó W5/W6, por lo que el “OOS” actual no es limpio. El forward es la única medida no contaminada que queda sin abrir H1.

**Evidencia en contra.** No hay garantía de que el forward confirme ninguna de las dos; el tiempo de espera puede ser largo y el régimen puede cambiar. El coste es operativo, no de capital si se hace en paper.

**Riesgo/coste.** Bajo para el 8765 si se usa un proceso/perfil separado; el riesgo es de disciplina (cambiar reglas después de ver resultados). Confidence alta en la necesidad, baja en el resultado.

### 5.4b #4 — Orden límite en `signal_entry` (NO validada; sólo forward)

**Qué se midió.** La orden límite real en `signal_entry`, armada en `retest+60`, válida hasta `breakout+210`, con el P&L desde el fill. Calibración 143/145 exactos + 2 tolerados; 0 mismatches. El modelo es OHLC 1m, sin cola ni parciales, y trade a trade (no path-dependent).

**Resultado.** 0,33: **7.219,34** total / **97,28** OOS; 0,34: **6.172,02** / **−145,70**. Frente al baseline 4.406,18 / 3.748,36 y OOS 509,28 / 543,30, el total sube **+2.813,16 / +2.423,66** pero el OOS cae **−412,00 / −689,00** y el fillable **−381,08 / −732,58**. Llena **14/15** (0,33 7/7; 0,34 7/8; sólo `2025-05-23-long` queda fuera), no 15/15. Los 14 fills pre-entrada son W1–W4; no hay never en OOS. La sensibilidad conservadora da 6.834,76 / 5.810,26 y OOS 35,98 / −195,60: el signo no cambia.

**Decisión.** **NO es una mejora validada ni un filtro de no-llenables.** Es un cambio de timing con coste OOS; el total in-sample es mayor, pero el edge fillable y el OOS se recortan. No aplicar a la config viva ni a producción. Si se explora, sólo 0,33 (OOS 97,28, todavía por debajo del baseline) y en un forward pre-registrado; 0,34 no (OOS negativo).

**Riesgo/coste.** Modelo sin cola/parciales y sin estado completo de la estrategia; los 14 fills pre-entrada podrían cambiar el estado de la sesión. Requiere forward con fills reales y dos regímenes de coste.

### 5.5 #5 — Score de selección/régimen (medido; no promovible)

**Mecanismo.** Se probó un score que puntúa SMT, anchura del OR, retest/stop, hora y gap para evitar las operaciones que concentran el riesgo en W4 y mejorar ex-W4/OOS. La motivación es que la viva tiene ex-W4 −3.053,70 y la original −1.363,98; 0,33 concentra el 85,86 % en W4 y su OOS es inferior a `retr30`.

**Evidencia a favor.** La concentración en W4 y el ex-W4 negativo son consistentes en las dos configs y en las variantes; hay espacio medible para una selección mejor.

**Evidencia en contra.** El score ya está medido (2026-12-03) y **no es una mejora validada**: en W5–W6 el filtro deja 7 ops y −363,08 USD, todavía negativo; el delta +1.092,76 reduce la pérdida pero no la elimina. El R² leave-one-window-out es **−0,0612** (RMSE 1,4262 vs nulo 1,3845): no hay skill predictivo fuera de ventana. El bootstrap del delta tiene IC95 % [−1,14, +2.251,11] y p=0,051, no confirmatorio. W4 concentra 2.247,46 de los 649,60 del train (9 ops, 88,9 % de acierto), así que el ajuste puede capturar ese régimen. W5/W6 ya se usaron para la vecindad 0,28–0,34; esta validación es limpia para el score, no para todo el proceso.

**Resultado medido (2026-12-03).** Ridge sobre `r_multiple`, alpha 30 elegido por leave-one-window-out en W1–W4, umbral `score > 0` fijado antes de W5–W6. Train 49 fills / +649,60; OOS 14 fills / −1.455,84. Filtrado OOS: 7 ops / −363,08, PF 0,5982, DD 659,20; excluidas 7 ops / −1.092,76. W5: −104,88 vs −376,06; W6: −258,20 vs −1.079,78. En W1–W6 completo el filtro da +2.971,48, pero eso es in-sample y no se puede usar como validación. Artefactos y detalle: `reports/selection_score_20261203/INFORME_SELECCION_20261203.md`; modelo `6a9a9b14…4098b8`; validación `selection_validation_20261203.json` (SHA-256 `1f30e50f24416e447f32b3084baac0ac63c99aac1d032d9947be0809786162b5`).

**Riesgo/coste.** Alto de sobreajuste; coste de investigación y un forward propio. **Confianza baja**: la mejora puntual no es confirmatoria y el score no tiene skill CV. No aplicar al 8765; no congelar como filtro operativo.

### 5.6 Lo que no se propone

| Propuesta | Por qué no |
|---|---|
| **Promover 0,34 como primaria** | 3.748,36 ejecutable, pero 1.890,86 dependen de fills posteriores; all-in solo +153,40 vs `retr30`; p 0,7086. Es un contraste, no una mejora. |
| **Filtrar los no-fills** | Los no-fills de la viva (+2.287,86), 0,33 (+2.023,74) y 0,34 (+2.520,26) son take-profits; filtrarlos eliminaría los mejores trades del papel y ocultaría el problema de fill. La corrección es el ledger, no el filtro. |
| **Promover la orden límite como “filtro que evita los no-llenables”** | **No los evita: llena 14/15.** Sube el total (7.219,34 / 6.172,02) pero baja OOS (97,28 / −145,70) y fillable (−381,08 / −732,58); todo el gain nuevo es W1–W4 in-sample. Es **NO validada**; sólo candidata a forward, nunca producción. |
| **Usar la orden límite en 0,34 como primaria** | OOS **−145,70**, fillable **−732,58**, 7/8 never; no hay evidencia para preferirla. Si se explora el límite, sólo 0,33 y en forward. |
| **Cambiar el 8765 ahora** | La viva es perdedora en el ledger ejecutable; cualquier cambio sin forward invalidaría la comparación y el hash. No hay evidencia para promover 0,33 ni para volver a la original como “ganadora”. |
| **Añadir sizing, stop o TP con cifras de este documento** | No están medidos en `[J]`/`[C]`; no se les asigna delta. Cualquier propuesta de ese tipo requiere una corrida propia. |

### 5.7 Secuencia recomendada

1. **Congelar** este documento y el ledger `[C]` como referencia; no tocar el 8765.
2. **Adoptar el ledger ejecutable `next_open` + haircut** como medición y usar la original como control; el fill límite queda como experimento aparte, no como el fix. Reproducir la identidad de los 9 no-fills de la viva.
3. **Forward A/B** con tres ramas: viva actual, `retr30` y 0,33; la original como control histórico. Sin H1.
4. **Solo si 0,33 supera a `retr30` en el forward** (no solo en neto, también en OOS/DD y con muestra suficiente), abrir una propuesta de cambio de config.
5. **Descartar 0,34** como primaria y **no filtrar no-fills** en ninguna fase.
6. **No aplicar la orden límite** al 8765: no evita 15/15 (llena 14), recorta OOS/fillable y sólo 0,33 tiene un OOS positivo (97,28) todavía inferior al baseline. Si se investiga, forward separado y pre-registrado, nunca producción.
7. **No aplicar el score de selección** al 8765 mientras no tenga skill CV positivo y un OOS rentable: la mejora puntual W5–W6 (+1.092,76) reduce la pérdida pero deja −363,08 y no es confirmatoria. El modelo queda sólo como artefacto de auditoría.

---

## 6. Integridad de esta pasada

| Comprobación | Valor |
|---|---|
| `profiles/live_8765/config.json` SHA-256 | **`1b981d24…f81c`** (sin cambios) |
| Snapshot del JSON | `1b981d24…f81c` (coincide) |
| Listener 8765 | `127.0.0.1:8765` **LISTENING**, PID **16016** (observado al cierre) |
| Reinicio / parada / API de control | **No**; no se llamó a `/api/start`, `/api/stop` ni se enviaron órdenes. Solo GET de lectura a `/api/status` y `/api/config` (anexo A). |
| DB del 8765 | **Leída en `mode=ro` + `query_only=ON`**; SHA-256 antes/después idéntico (`4b56cb4e…b07a`). No se escribió. |
| Holdout H1 | **No usado** |
| Config editada | **No**; solo se leyó |
| Órdenes enviadas | **Ninguna** |
| Fill límite | Verificado con `[Lv]`: 143/145 exactos + 2 tolerados; no toca config/DB/proceso |

El proceso tenía una conexión establecida desde el PID local 4652 en el momento de la comprobación; no se interactuó con ella. El hash de la config es el ancla `1b98…`, no el `9bf4…` histórico de `data/config.json`.

---

## 7. Fuentes y reproducción

| Ref. | Artefacto | SHA-256 | Uso |
|---|---|---|---|
| `[J]` | `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb…8564ac` | Viva, `retr30`, 0,33, 0,34; calibración; bootstrap. |
| `[R]` | `reports/reprice_retr33_34_20261202/REPRECIO_RETR33_34_20261202.md` | `3f1b5cab…7d610` | Contexto, sensibilidad at-fill-only, caveats. |
| `[L]` | `reports/no_fill_filter_20261203/limit_fill_20261203.json` | `0de4741b…32b92` | Fill límite 0,33/0,34: 145 registros, calibración, total/OOS, sensibilidad conservadora. |
| `[Lm]` | `reports/no_fill_filter_20261203/limit_fill_20261203.py` | `8e9e65e1…a55fd` | Modelo de fill límite; reutiliza `ExecutionEngine._manage_position`. |
| `[Lr]` | `reports/no_fill_filter_20261203/FILTRO_NO_LLENABLES_20261203.md` | `8f2fffe5…4fd02` | Informe del fill límite y recomendación revertida. |
| `[Lv]` | `reports/no_fill_filter_20261203/verify_report_20261203.py` | `12ae5031…7e5cb` | Verificador único: cifras, 14/15, búsqueda negativa, hash y PID. |
| `[C]` | `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | `912a1b03…613aeb7` | Ledger ejecutable del original y comparación con la viva. |
| `[C]` runner | `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.py` | `2657950e…1c9aa3` | Derivación reproducible; importa el clasificador de `[J]`. |
| `[C]` fuente | `reports/autoloop/_fresh_original_1x.json` | `c6092b31…08767b` | 38 trades originales verificados; agregado 661,44 / 1,13 / 1.967,82. |
| `[F]` | `profiles/live_8765/config.json` | `1b981d24…f81c` | Parámetros de la viva. |
| `[F]` | `profiles/backtest_real/config.json` | `8fd7cfa2…df4f` | Base de la original + parche 150/12. |
| `[F]` | `data/config.json` | `9bf4f9c7…e29479f` | Snapshot histórico; **no** es la viva. |
| Dataset | `data/bars.csv` | `1cc455e9…0af8a` | Ventanas y P&L del motor. |
| Serie ajustada | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b…d3e5f` | Clasificación de fills. |
| Raw | `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` | `a2950000…5f5112` | Trades `lock`/`retr30` congelados. |
| Calendario | `reports/autoloop/_delta_calendar.json` | `51cafe6d…a7363` | 362 sesiones para el bootstrap. |

**Reproducción:**

```bash
python reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.py --calibrate-only
python reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.py
python reports/no_fill_filter_20261203/limit_fill_20261203.py
python reports/no_fill_filter_20261203/verify_report_20261203.py
```

El primer comando valida la calibración de la viva y de `retr30` contra el JSON; el segundo deriva el ledger original, comprueba las anclas y escribe `[C]`. El tercero reejecuta el fill límite (calibración 143/145 + 2 tolerados) y el cuarto verifica cifras, 14/15, ausencia de afirmaciones positivas de la orden límite, hash y PID. Ninguno abre la DB, envía órdenes ni toca el proceso del 8765.

**Limitación final:** todas las cifras son in-sample, de un replay paper, con un ledger de disponibilidad de fill. El fill límite es un reprecio trade a trade, OHLC 1m, sin cola/parciales ni estado completo de la estrategia. No son una garantía de rentabilidad futura ni una validación forward.

---

## 8. Mapa documental

| Documento | Estado |
|---|---|
| **Este documento** | **Fuente canónica (2026-12-03)** para la comparación viva vs original y las mejoras. |
| `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` | Histórico; marcado como superado. Conserva R1/R2/R3 y el detalle pre-reprecio. |
| `docs/LIVE_8765_VS_ORIGINAL_PROFITABILITY.md` | Histórico; su comparación `next_open`/`signal_price` no incorpora el haircut. |
| `docs/CONFIG_8765_RENTABILIDAD.md` | Histórico; describe la config 10/300, no la viva 1b98. |
| `docs/CIERRE_ANALISIS_8765_VS_ORIGINAL_2026-11-25.md` | Histórico; comparación 10/300 vs original, sin haircut. |
| `reports/reprice_retr33_34_20261202/` | Artefacto numérico verificado de la viva y las variantes de retracement. |
| `reports/valoracion_8765_vs_original_20261203/` | Derivación y JSON del ledger original. |
| `reports/no_fill_filter_20261203/` | **Actual (2026-12-03):** fill límite real 0,33/0,34, 14/15, OOS caído y verificación única. No es una mejora validada. |
| `reports/mejoras_priorizadas_20261129/`, `reports/objetivo_central_8765_20261129/`, `reports/autoloop/FILL_AUDIT_8765_20261126.md`, `reports/autoloop/exec_v2_phase0_20261129/`, `reports/cierre_mision_8765_20261129/`, `reports/plan_mejoras_8765_20261202/`, `reports/propuesta_mejoras_8765_20261202/` | Históricos o propuestas; llevan la **nota de supersesión 2026-12-03** con 14/15, OOS y **NO validada**. No usar sus cifras de `limit_passive` como recomendación actual. |

`data/config.json` (`9bf4…`) es un snapshot histórico y no debe usarse para describir la config que corre en el 8765 ni la original. La config viva es `1b98…`.

---

## 9. Anexo A — Captura en vivo del 8765 (2026-12-03)

> **Qué añade este anexo.** Verifica la configuración efectiva del proceso que sigue escuchando en el 8765 y separa tres lecturas que no son intercambiables: (a) el P&L nativo de la DB/API, (b) el ledger homogéneo `next_open` y (c) el ledger ejecutable tras quitar no-fills. Las cifras de §3 no cambian; este anexo documenta su captura y los huecos de evidencia.

### 9.1 Proceso y configuración efectiva (dato medido)

| Comprobación | Resultado | Fuente |
|---|---|---|
| Proceso | PID **16016**, `python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `Get-CimInstance Win32_Process` (consulta de solo lectura) |
| API | `/api/status` 200, `status=stopped`, `mode=paper`, instrumento `MNQ` | `[V] api.status` |
| Arranque del proceso | **2026-11-25 17:16:56 −06:00** (23:16:56 UTC) | `[LV] process.start_time_utc` |
| mtime del fichero | **2026-11-26 00:37:37 UTC** (18:37:37 −06:00), posterior al arranque | `[LV] process.config_mtime_utc` |
| Config efectiva | `profiles/live_8765/config.json` SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | `[V] config.sha256_file` |
| Hash canónico | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** | `[V] config.sha256_canonical` |
| ¿API = fichero? | **Sí**, `api.settings == config.json` y `status.settings == config.json`, **76/76 hojas**, sin claves de diferencia | `[V] config.api_matches_file`, `status_settings_matches_file`; `[LV] api.fields_compared`, `api.diffs` |
| ¿Config stale por arrancar antes del mtime? | **No.** `/api/config` devuelve `engine.settings`, no una relectura del fichero; esa copia coincide 76/76 y el log registra `PUT /api/config 200` (línea 20). El PUT actualiza settings y guarda el fichero (`server/engine.py:511-515`); el log no fecha el PUT, así que no se afirma que el mtime venga de ahí | `[LV] process.put_config_log`, `conclusion` |
| ¿DB = config? | **Sí**, `experiment.paper.config_sha256 = 479d9e35…527c8` | `[V] experiment.matches` |
| DB | `mode=ro`; SHA-256 antes y después **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`**, 72 trades, equity 29.883,88 | `[V] db.sha256_before/after`, `db.trade_count`, `db.last_equity` |
| Último trade | `5dddc0f379af`, short MNQ, 2 contratos, salida TP, P&L 511,52 | `[V] db.last_trade` |
| Sesión visible | replay hasta **2026-06-30**; no es una sesión prospectiva | `[V] api.session` |

La configuración efectiva es **8 contratos, SL 300 ticks, validez 210 min, retest 24 ticks, retroceso 0,382, `touch`, `signal_price`, TP 2R**, riesgo 1 % por trade, máximo 3 trades/día, una posición concurrente, ventana 09:00–15:30, cierre 15:55, feed CSV ajustado y 362 sesiones. No es la config de 10 contratos del snapshot histórico: esa es la del brazo `live` de `live_vs_original_mission.json`, no la del proceso actual.

El proceso arrancó **antes** del mtime del fichero, pero **no está usando una config vieja**: `/api/config` sirve `engine.settings`, no lee el JSON, y la copia servida coincide **76/76** con el fichero; el log del PID registra un `PUT /api/config 200`. El PUT es el camino que muta `engine.settings` y reescribe el fichero; el log no permite fechar ese PUT, pero la igualdad endpoint/disco medida al cierre es la que importa. La procedencia también casa: el raw `[J]`, el snapshot `1b98…`, el modelo del score y el fichero actual declaran el mismo SHA. Por tanto, la config que genera los resultados del informe es **`1b98…`**, no el arranque inicial ni `data/config.json` (`9bf4…`, histórico).

### 9.2 Baseline original y advertencia sobre el JSON

`reports/backtest/live_vs_original_mission.json` (SHA-256 **`d615e7a8b59ccf89419aa4d9604375c730a5a923e5981fdd769cfd0a62ff686c`**) sigue siendo la referencia registrada de la original, pero **no es un snapshot actual del 8765**:

| Brazo del JSON | Ops | Neto | PF | Win | Expectancy | Fees | DD | Holding |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aggregate.original` (usar como baseline) | 38 | **+661,44** | 1,13 | 31,58 % | 17,41 | 178,56 | 1.967,82 | 4.215 s |
| `aggregate.live` (histórico, **no usar como 8765 actual**) | 72 | +2.022,94 | 1,22 | 36,11 % | 28,10 | 333,56 | 2.891,66 | 4.945 s |

El `aggregate.live` del JSON corresponde a `data/config.json` (10 contratos, `live_config` **`9bf4f9c7…e29479f`**) y su `config_diff` solo enumera 5 diferencias (contratos, SL, validez, retest y replay). La config viva actual tiene 8 contratos y 9 diferencias; usar ese `live` para describir el 8765 sería un error de fuente. La comparación actual se hace con `[V]` y `[C]`, no con `aggregate.live`.

### 9.3 Comparación de rentabilidad (medido)

La lectura nativa de la DB/API no es directamente comparable con la original: la viva nativa usa `signal_price`, mientras el baseline original está valorado a `next_open`. Por eso se muestran las tres lecturas y se decide con la ejecutable.

| Lectura | Brazo | Ops | Neto USD | PF | Win | Expectancy | Fees | DD USD | Holding medio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Nativa DB/API (`signal_price`) | Viva 8765 | 72 | **+4.883,88** | 1,55 | 47,22 % | 67,83 | 295,12 | 1.330,82 | 5.036 s (83,9 min) |
| Baseline registrado (`next_open`) | Original | 38 | +661,44 | 1,13 | 31,58 % | 17,41 | 178,56 | 1.967,82 | 4.215 s (70,3 min) |
| Homogénea (`next_open`) | Viva 8765 | 72 | **+1.481,62** | 1,1691 | 47,22 % | 20,58 | 262,88 | 2.054,46 | — |
| Homogénea (`next_open`) | Original | 38 | **+661,44** | 1,1328 | 31,58 % | 17,41 | 178,56 | 1.967,82 | — |
| **Ejecutable** (quita no-fills) | **Viva 8765** | **63** | **−806,24** | **0,9080** | **39,68 %** | **−12,80** | **218,24** | **2.676,36** | — |
| **Ejecutable** (quita no-fills) | **Original** | **37** | **+670,14** | **1,1348** | **32,43 %** | **18,11** | **172,36** | **1.967,82** | — |
| All-in (estrés) | Viva 8765 | 63 | **−936,24** | — | — | — | — | 2.770,36 | — |
| All-in (estrés) | Original | 37 | **+1.198,14** | — | — | — | — | 1.358,30 | — |

Fuentes: nativa, `[V] api.stats`; homogénea y ejecutable, `[J] baselines.manual.next_open/executable` y `[C] arms.original.next_open/executable`; all-in, `[J]` y `[C]`. Los fees bajan al quitar los no-fills porque esos trades no pagan comisión en el ledger ejecutable.

**Deltas:** `next_open` **+820,18** a favor de la viva; ejecutable **−1.476,38**; all-in **−2.134,38**; OOS ejecutable **+430,90** (viva −1.455,84 vs original −1.886,74, ambos negativos). Los 9 no-fills de la viva son todos TP y suman **+2.287,86**; el único no-fill de la original es perdedor (−8,70). La identidad `1.481,62 − 2.287,86 = −806,24` es la razón del cambio de signo.

**Exposición temporal:** la viva tiene 72 trades y 5.036 s de holding medio; la original 38 y 4.215 s. Es una diferencia de frecuencia y duración, no una ventaja de expectancy: en la lectura ejecutable la viva baja a 63 trades y expectancy −12,80, frente a 18,11 de la original. No se dispone de un ledger de exposición por sesión para comparar tiempo-en-mercado agregado; no se inventa.

### 9.4 Lectura y decisión

1. **La config del 8765 está viva y es la que se describe arriba**, pero su P&L nativo (+4.883,88) no es comparable con la original (+661,44) porque el modelo de fill es distinto y el baseline no tiene el mismo haircut.
2. En la comparación homogénea `next_open`, la viva gana +820,18, pero esa ventaja es exactamente la suma de 9 take-profits que **no tocan su nivel de entrada**. Al exigir fill, la viva queda en **−806,24** y la original en **+670,14**.
3. Por tanto, **la original es la mejor base ejecutable de las dos** en esta muestra, pero la diferencia no es estadísticamente concluyente (p 0,4960; IC 95 % −5.611,57..+2.780,08; 63/37 ops) y ambas pierden en OOS. No se promueve ningún cambio de config.

### 9.5 Evidencia forward: no existe para el 8765

`data/forward/` contiene ventanas P1 (`2026-12-01_p1_filter025`, `2026-12-01_p1_dd2000`), un test de tarea y varios harness. **No contiene un ledger forward de `live_8765` ni una ventana con su config 8/300/210/24.** La preparación de P1 incluso declara `live_8765_touched=false`; sus 378 sesiones objetivo son de P1, no del 8765.

Por eso el 8765 **no tiene forward**: sus 72 trades son replay/paper in-sample (W1–W6, 362 sesiones), no una muestra prospectiva. No se puede afirmar que sea rentable hacia adelante.

**Muestra necesaria.** El único tamaño pre-registrado en el repo para un forward de retracement es el de `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json`: **1.287 sesiones evaluables** (5,2 años), con 742 sesiones como corte de futilidad y solo **56,7 %** de potencia a ese corte (N80 1.286,5). Ese N80 es de **`retr30` L/R** (delta +2.809,48; SE 1.890,51), **no** de “8765 vs original”; no se reutiliza aquí.

**N80 propio de 8765 vs original (calculado 2026-12-03).** Con las **362 sesiones** del calendario, delta ejecutable pareado por sesión (0 si no hay operación), diferencia total **−1.476,38 USD**, media **−4,0784/sesión** y SD muestral **112,2648/sesión**, el N80 es **5.947,2 sesiones** (`ceil` **5.948**) para α bilateral 0,05 y potencia 80 % (aproximación normal). Hay **68** sesiones con delta distinto de cero (30 positivas, 38 negativas) y **294** ceros. Es un cálculo **descriptivo a posteriori**, no un lock: el efecto es negativo, así que dimensiona cuánto haría falta para detectar la diferencia observada, no una muestra para promover la viva. Si se condiciona a las 68 sesiones activas, el N80 baja a **1.124,2** (`ceil` 1.125), pero **no es el primario** porque condiciona en actividad observada. Para esta comparación no hay un N pre-registrado; 1.287 sigue siendo el objetivo de `retr30`, no de 8765 vs original. Artefacto reproducible: `reports/valoracion_8765_vs_original_20261203/n80_live_vs_original_20261203.json`; generador: `.../n80_live_vs_original_20261203.py`.

### 9.6 Diagnóstico del fallo preexistente de `test_forward_validation`

La suite completa de forward da **108 passed, 2 failed** (1 warning de Starlette/httpx). Los dos fallos son exactamente `test_sources_and_profiles_match_the_report_hashes` y `test_development_source_is_verifiable_json_and_does_not_use_holdout`, ambos por la misma aserción de hash:

| Objeto | SHA-256 |
|---|---|
| `reports/backtest/live_vs_original_mission.json` (estado actual) | `d615e7a8b59ccf89419aa4d9604375c730a5a923e5981fdd769cfd0a62ff686c` |
| `reports/backtest/forward_validation.json#integrity.live_vs_original_source` (esperado por el test) | `40377a5daf096444acdd46c69f3da9c5d57233430625b261aa2caa378f0dab37` |

No es un fallo de código ni de la suite: el JSON fuente fue modificado **antes** de esta tarea (Git lo marca `M`), y el informe `forward_validation.json` quedó congelado con el hash anterior. El propio `reports/autoloop/power_forward_3brazos_20261126.json` ya registra `mission_sha256 = d615e7a8…`; el desfase es de datos, no de esta pasada. Reconstruir `forward_validation.json` con el generador actual haría pasar el hash, pero también reescribiría un artefacto congelado y mantendría supuestos obsoletos: su `manual_8765.contract_limit` sigue leyendo **10** de `data/config.json`, mientras la config viva tiene **8**. No se toca ni se “arregla” el test; se deja documentado. No se restauró ningún dato a ciegas.

### 9.7 Regeneración legítima del snapshot de `retr30`

El snapshot anterior estaba obsoleto porque congelaba el hash de código previo a los cambios intencionados de `server/` y `tests/`. `prepare_retr30_fase0.py` **no sobrescribe** un directorio existente; por eso se preservó el directorio completo como histórico y se materializó uno nuevo por el procedimiento del repo:

1. Se movió `reports/fase0_retr30_20261130/` a `reports/fase0_retr30_20261130_history/20261203_pre_refresh/` (snapshot antiguo `198e61c9…ae69`, intacto).
2. Se ejecutó `python scripts/prepare_retr30_fase0.py --prepare`; terminó con **56/56 checks**, `can_execute=false`, sin ventana, feed ni DB.
3. Se ejecutó `python -m pytest tests/test_forward_retr30_fase0.py -q`: **15 passed**; la salida literal está en `tests_retr30_fase0.log`.
4. Se regeneró `SHA256SUMS` y se verificó con `sha256sum -c`: todos los artefactos OK.

| Artefacto nuevo | SHA-256 |
|---|---|
| `FASE0_RETR30_SNAPSHOT.json` | `216e11cc6923f7e9f0197232ee725ca7400443aff46233554c1514c0bb07b8cd` |
| `FASE0_RETR30.json` (manifiesto) | `4dd9544f6640a960ab6cf40788f08b9b71fc0379e5108efaccfe200cc5df7943` |
| `verification_retr30_fase0.json` | `ca3c864b262c172cf6dfc58f79a06e2b0ae008551f92288803e24ba407d0900e` |
| `tests_retr30_fase0.log` | `0b82745ad1631da413af63e532a3ecaf33694f2ca738b25117d6be3540fcbe55` |
| Código congelado | `c6a8527bd2e42792a0103e060e8839115a8ab5abb09d1295b7ed385f2806a05a` |

No se creó ninguna ventana nueva, no se escribió DB, no se lanzó el A/B y no se hizo commit ni push.

### 9.8 Fuente de esta captura

| Ref. | Artefacto | SHA-256 | Uso |
|---|---|---|---|
| `[V]` | `reports/valoracion_8765_vs_original_20261203/live_capture_20261203.json` | `7dff7ee81363984b52553c9219509be4ca698ad48012bb59149fd83a4130b29e` | Config, API, DB, hashes y parámetros efectivos. |
| `[V]` runner | `reports/valoracion_8765_vs_original_20261203/capture_live_20261203.py` | `c8e08bdf89d429bd6ac992f0af046ec77c92b50ec8672d55fa88e63086fdf6fa` | GET + SQLite `mode=ro`; no escribe. |
| `[LV]` | `reports/selection_score_20261203/live_config_check_20261203.json` | `2f63ba5eb5b47203daf5244aba420ee47b55a37a88f3166022b48f2ffee92d3e` | Arranque, mtime, PUT, 76/76 y procedencia; GET read-only. |
| `[N]` | `reports/valoracion_8765_vs_original_20261203/n80_live_vs_original_20261203.json` | `fc50512f5aa7a452864e8c794d1ef6f1311bd2baa0928b24fb4456c584ad3fb0` | N80 propio 8765−original, 362 deltas pareados por sesión; read-only. |
| `[B]` | `reports/backtest/live_vs_original_mission.json` | `d615e7a8…ff686c` | Solo `aggregate.original`; su `live` es histórico 10c. |
| `[C]` | `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | `912a1b03…613aeb7` | Original ejecutable/all-in y comparaciones. |
| `[J]` | `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb…8564ac` | Viva homogénea, variantes 0,33/0,34 y bootstrap. |

La captura `[V]` solo hizo GET a la API local y consultas SQLite de lectura; no llamó a endpoints de control, no envió órdenes y no modificó el proceso. El hash de config del 8765 se comprobó antes y después: **`1b98…f81c`**, sin cambios.

### 9.9 Cómo se validarían las propuestas con `retr33`/`retr34`/`retr30`

| Propuesta | Comparación ya medida | Validación propuesta | Criterio de promoción |
|---|---|---|---|
| **Retracement de apertura** (0,33/0,34 vs 0,382) | `[J]`: 0,33 **4.406,18** / OOS 509,28; 0,34 **3.748,36** / OOS 543,30; `retr30` **3.200,96** / OOS 610,04. 0,33−retr30 **+1.205,22** (p 0,2754); 0,34−retr30 **+547,40** (p 0,7086). | Repetir el ledger ejecutable `next_open` + haircut en los tres brazos, con los mismos costes y ventanas; `retr33`/`retr34` como contrastes, `retr30` como control. No añadirlos al lock `retr30` (L/R) sin un pre-registro nuevo. | Solo si el incremental sobre `retr30` es positivo y consistente en OOS/DD; hoy no lo es. No promover 0,34; 0,33 sigue siendo candidata. |
| **Riesgo/fill** (quitar el P&L no ejecutable) | `[J]`/`[C]`: la viva pasa de +1.481,62 a **−806,24** al eliminar 9 no-fills (+2.287,86); la original pasa de +661,44 a +670,14 (1 no-fill, −8,70). | Aplicar el mismo clasificador a `retr30`, `retr33` y `retr34` y comparar `signal_price` nativo, `next_open` y ejecutable; dos regímenes de coste. | El fill es una condición de medición, no un parámetro a optimizar: se adopta el ledger ejecutable antes de comparar retracements. No subir contratos ni tocar el 8765 por este hallazgo. |
| **Forward** | No hay ledger forward del 8765; el lock `retr30` fija **1.287 sesiones** y 742 solo da 56,7 % de potencia. | Forward pre-registrado L/R (`retr30`) con 1.287 sesiones; si se quiere 0,33, lock separado. La original queda como control histórico, no como brazo forward. | Solo lectura al cerrar la sesión 1.287; no hay parada por éxito ni extensión ad hoc. |

Ninguna de estas validaciones se ejecutó en esta pasada: no se creó ninguna ventana nueva, no se escribió feed y no se lanzó el A/B. La tabla solo fija qué comparación haría falta y con qué evidencia existente se contrastaría.
