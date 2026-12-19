# Auditoría de rentabilidad — bot vivo del puerto 8765

**Fecha:** 2026-11-29  
**Proceso:** PID 16016 · `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info`  
**Alcance:** solo lectura sobre la API, la configuración y una copia temporal de la SQLite. No se reinició, paró, reconfiguró ni escribió el 8765. No se ejecutó captura, motor, replay ni backtest. No se abrió H1, no se tocó la ventana de 742 sesiones ni el dossier de fase 0. Sin commit ni push.

---

## 0. Resumen ejecutivo

**La configuración manual del 8765 no está demostrada como más rentable que la original y su cifra principal no es ejecutable.** El dashboard muestra **72 trades, +4.883,88 USD, PF 1,55 y DD 1.330,82**, pero esos registros usan `execution.fill_model=signal_price`: **9 de los 72 fills nunca fueron ejecutables** en el nivel registrado y aportan **4.028,88 USD (82,49 % del neto)**, todos ganadores a take-profit. Al repreciar los mismos registros a `next_open` y excluir esos 9 no-fills, quedan **63 trades y −806,24 USD** (PF 0,908; DD 2.676,36), frente a la original ejecutable **+670,14 USD** (37 fills; PF 1,135; DD 1.967,82). El delta ejecutable es **−1.476,38 USD**, con un IC95 % que incluye cero; el punto estimado es negativo.

La muestra es un **replay histórico paper**, no una cuenta viva: 72 trades entre el **2025-01-15 11:34 ET** y el **2026-06-17 14:57 ET**, sobre 362 sesiones (2025-01-10 a 2026-06-30). El motor está `stopped`; el replay empezó el **2026-11-25 19:37:49 ET** y terminó el **2026-11-26 01:24:22 ET** con “Fin de los datos disponibles”. **No hay evidencia live ni forward**. La muestra es demasiado pequeña para concluir que la diferencia sea permanente, pero sí basta para rechazar los 4.883,88 como rentabilidad ejecutable y para **no promover** esta configuración.

La config viva **P1** es la lectura literal: **1 % del equity corriente con cap 8**, exactamente como `profiles/live_8765/config.json`, y en el ledger ejecutable deja **−806,24 USD a 1×** y **−1.192,48 a 2×**, con DD 2.676,36 y 2.873,22. La variante que sí pasa 1× y 2× es **P1-F, con 250 USD fijos y máximo 2 contratos** (1 % del capital inicial de 25.000, **no** 1 % del equity corriente), que recupera **+1.316,86 USD a 1×** y **+1.459,22 USD a 2×** frente a P1, y baja el DD a 1.492,80 (1×) y 1.537,10 (2×), sin cambiar el edge por operación. **P1 y P1-F no son intercambiables.** Antes de creer cualquier otra mejora hay que **corregir el modelo de fill y contabilizar los no-fills**. La entrada `retr30` tiene el mayor upside medido, pero su OOS es ≈0 y todavía no es promocionable.

---

## 1. Qué está corriendo realmente y de dónde sale cada valor

### 1.1 Identidad del proceso

| Evidencia | Valor |
|---|---|
| PID / listener | **16016** / `127.0.0.1:8765` |
| Inicio | 2026-11-25 17:16:56 local (-0600); 18:16:56 ET |
| `/api/health` | `ok`, versión **1.0.0** |
| Estrategia | **YED ORB+SMT v1.0.0** |
| `/api/status` | **stopped**, **paper**, MNQ/NQ/ES |
| Feed | CSV histórico `data/bars.csv`, **151.530 velas 1m**, serie ajustada, 6 rolls excluidos |
| Dataset | `f2e9a2c5dff56b79195dcc19cc79b2dd9b2245ebfde6e7956471967a31f3f2b3` |
| Broker | `none`; `live.live_enabled=false` |
| Config en disco | `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**, mtime 2026-11-25 18:37:37 -0600 (19:37:37 ET) |
| Config canónica de la API | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** |
| Hash de config en la DB | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** (`kv.experiment.paper.config_sha256`) |

La igualdad entre la config servida, el archivo físico y el hash guardado en la DB es la prueba de que los 72 trades se generaron con la configuración efectiva actual, no con una configuración anterior. Además, el replay arrancó a las 19:37:49 ET, **12 segundos después** de la última escritura del archivo (19:37:37 ET).

### 1.2 Configuración efectiva (valores que usa el proceso)

| Bloque | Valor efectivo | Fuente |
|---|---|---|
| Instrumento / referencias | MNQ; NQ; ES | `/api/config.settings` = `profiles/live_8765/config.json` |
| Timeframe de confirmación | 15m; SMT detectado en 1m | ídem |
| Opening Range | 09:00–10:00 ET; ancho máximo 1,2 % | ídem |
| SMT | activo; pivote 5; ventana 60m; tolerancia 8 ticks; ruptura mínima 2; validez 120m; recuperación requerida | ídem |
| Entrada | `or_retracement` al **38,2 %** del OR; retest depth 1,0; tolerancia 24 ticks; trigger **touch**; recuperación requerida | ídem |
| Breakout | cierre confirmado; buffer 2 ticks; rango mínimo 10 ticks; sin reentrada tras falso breakout | ídem |
| Salida | SL estructural, profundidad 3, buffer 4 ticks; ATR 14 × 1,2; **TP 2,0R** | ídem |
| Riesgo | 25.000 USD iniciales; **1 % del equity corriente** (no 250 USD fijos: el riesgo observado llega a 294 USD); pérdida diaria máxima 3 %; máximo 3 trades/día; 1 posición; **máximo 8 contratos**; **máximo 300 ticks de SL** | ídem |
| Sesión | ventana de entradas 09:00–15:30 ET; cierre 15:55 ET; cooldown 5m; sin bloqueo por rachas | ídem |
| Ejecución | tick 0,25; tick value 0,50; point value 2,00; slip 1 tick; comisión 0,62/lado; **`fill_model=signal_price`**; sin fills parciales; slip máximo 4 | ídem |
| Feed | `csv`; `data/bars.csv`; serie `adjusted`; excluye rolls; replay 8,0 velas/s; loop activo; latencia 0 | ídem |
| Modo | paper; live deshabilitado; broker none | ídem |

La configuración completa tiene 76 claves. Frente a los defaults canónicos solo cambian las **10 claves** de la tabla comparativa de §3; las otras 66 son idénticas y se listan en el Apéndice A. La versión de estrategia es la que reporta la API, **1.0.0**; `server/config.py` no ha cambiado desde el commit `fb36a26` y el proceso se mantiene en paper.

### 1.3 Lo que está declarado pero no se usa

| Archivo | Qué declara | Por qué no es la config efectiva |
|---|---|---|
| `data/config.json` | 10 contratos, SL 300, validez 210, retest 24, TP 3, `or_mid`/`close`, `next_open` | La API sirve 8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`. Su DB (`data/yedbot.db`) tiene solo 23 trades y +1.974,00; no coincide con `/api/stats`. |
| `profiles/backtest_real/config.json` | 5 contratos, SL 200, validez **210**, retest **24**, TP 3, `or_mid`/`close` | Es el archivo físico del baseline, pero la original canónica usa **150/12**; el archivo fue contaminado con 210/24 y el harness aplica un parche en memoria. No es lo que corre. |
| `GET /api/config.defaults` | 5/200/**150/12**, TP 3, `or_mid`/`close`, `next_open` | Es la referencia original, no la config viva. Su hash canónico es `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`. |

---

## 2. Baseline original establecido

### 2.1 Configuración y procedencia

La original canónica **C** es: **5 contratos, SL 200 ticks, validez 150 minutos, tolerancia de retest 12 ticks, TP 3R, `or_mid`/`close`, `next_open`**, con el mismo 1 % de riesgo, 25.000 USD, ventana 09:00–15:30 y cierre 15:55. El hash canónico de esos defaults es **`87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`**.

| Valor / artefacto | Ruta exacta | Commit | Nota |
|---|---|---|---|
| Defaults 5/200/150/12, TP3, `or_mid`/`close`, `next_open` | `server/config.py` (clase `Settings` y `StrategyConfig`/`RiskConfig`/`ExecutionConfig`) | **`fb36a26591d1c66137f1f5e652acbf73cc32bf39`** | Fuente de los defaults que sirve `/api/config.defaults`. |
| Perfil físico 5/200/210/24 | `profiles/backtest_real/config.json` | **`fb36a26591d1c66137f1f5e652acbf73cc32bf39`** | Contiene 210/24; **no** es la original canónica sin el parche. SHA-256 `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`. |
| Parche 150/12 | `reports/backtest/_manual_common.py` → `ORIGINAL_FREQUENCY_PATCH` | **`fb36a26591d1c66137f1f5e652acbf73cc32bf39`** (archivo modificado en working tree) | Es la corrección que convierte el perfil físico en C. |
| Pre-registro del brazo C | `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` | **`58beff959b057dc30fb0784bc75861f8f372bdb5`** (modificado en working tree) | Declara C: 5/200/150/12, TP3, `or_mid`/`close`. |
| P&L original 38 ops / +661,44 / DD 1.967,82 | `reports/backtest/live_vs_original_mission.json` → `aggregate.original` | **`296f77082a0d139980f574e6641d821adee1ebfe`** (modificado en working tree) | Backtest sobre las mismas 362 sesiones; no hay DB live de la original. |

**Lectura importante:** la original no es un proceso vivo ni una cuenta; es una simulación con el mismo dataset. Su resultado publicado es **38 trades, +661,44 USD, PF 1,13, win rate 31,58 %, expectancy 17,41 USD, fees 178,56, DD 1.967,82**. Al excluir su único fill no ejecutable (una pérdida de −8,70), la base ejecutable queda en **37 fills, +670,14, PF 1,1348, DD 1.967,82**.

### 2.2 Lo que la original declara frente a lo que produjo

| Vista | Ops/fills | Neto | PF | Win rate | Expectancy | DD | Fees |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original publicada (`next_open`) | 38/38 | **661,44** | 1,13 | 31,58 % | 17,41 | **1.967,82** | 178,56 |
| Original ejecutable (sin 1 no-fill) | 38/37 | **670,14** | 1,1348 | 32,43 % | 18,11 | **1.967,82** | 172,36 |

No se presenta la original como “rentable” en términos absolutos: su PF es 1,13 y su DD es alto para 25.000 USD. Se usa como **control** y como referencia de ejecución comparable.

---

## 3. Config viva frente a la original, parámetro a parámetro

### 3.1 Clases

- **Inocua:** no cambia señales, sizing, precios ni P&L (solo entorno o velocidad de replay).
- **Material:** cambia selección, precio, tamaño, riesgo o salida; su efecto no está aislado con una ablación de una sola clave.
- **Regresión:** empeora de forma demostrable la ejecutabilidad o la calidad del resultado en esta muestra.

### 3.2 Las 10 diferencias

| Parámetro | Viva | Original | Clase | Evidencia / efecto |
|---|---:|---:|---|---|
| `execution.fill_model` | `signal_price` | `next_open` | **Regresión** | 9/72 fills nunca ejecutables; 4.028,88 USD (82,49 % del neto), 9/9 TP. DB 4.883,88 → `next_open` 1.481,62 → ejecutable 63 ops **−806,24**. La DB registra el modelo, no un fill independiente: 62/72 slips exactos de +1 tick, ninguno favorable. |
| `risk.max_contracts` | **8** | **5** | **Material** | Qty 1–8; 11/72 trades usan >5 contratos; 238 contratos totales. El DD ejecutable sube a 2.676,36. No hay ablación aislada de esta clave; el efecto de sizing de la variante P1-F (250 USD fijos/cap 2) es +1.316,86 USD y DD 1.492,80; la config viva P1 (1 % del equity/cap 8) deja −806,24 USD a 1× y −1.192,48 a 2×. |
| `risk.max_sl_ticks` | **300** | **200** | **Material** | 24/72 trades tienen stop >200 ticks; 12 >250; máximo 299. Esos 24 dejan +1.710,92 en la DB, así que **no** se puede concluir que 300 sea peor solo por el stop; falta ablación. |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | **Material** | Los 72 usan retroceso 38,2 %. En las 32 señales comunes el precio de entrada empeora −3.422,00 y la selección aporta +1.266,34 ejecutable; el neto combinado sigue negativo. |
| `strategy.entry_trigger` | `touch` | `close` | **Material** | 72 señales vs 38; entra antes, con más fills potenciales y 9 no-fills. No es una mejora de calidad por sí misma. |
| `strategy.setup_validity_minutes` | **210** | **150** | **Material** | 13/72 entradas llegan después de 150m (máximo 205m); amplía la ventana y duplica señales. No hay variante aislada 210 vs 150. |
| `strategy.retest_tolerance_ticks` | **24** | **12** | **Material** | Relaja el retest y aumenta la selección; 72 vs 38 señales. No hay variante aislada 24 vs 12. |
| `strategy.tp_rr` | **2,0** | **3,0** | **Material** | 26 TP / 36 SL / 10 cierres. Sube el win rate (47,22 % vs 31,58 %) pero baja el payoff (1,73 vs 2,45); el PF ejecutable es 0,908 vs 1,135. El cambio de salida no compensa el precio de entrada. |
| `feed.provider` | `csv` | `simulated` (default) / `csv` (perfil) | **Inocua / entorno** | La comparación C/L usa la misma serie; no cambia la lógica ni el P&L de la comparación. |
| `feed.replay_speed` | **8,0** | 2,5 (default) / 4,5 (perfil) | **Inocua** | Solo cambia el tiempo de pared del replay. El replay real tardó de 19:37:49 a 01:24:22 ET (2026-11-25/26); no afecta señales ni precios. |

**Conteo:** 1 regresión, 7 materiales y 2 inocuas = 10 diferencias. Las otras 66 claves son idénticas.

**Matiz sobre `or_retracement_pct`:** vale **0,382 en ambos** lados, por eso no aparece como diferencia. En la original es inerte porque `entry_reference=or_mid`; en la viva está activo. La diferencia efectiva es la referencia de entrada, no el porcentaje.

### 3.3 Lo que no se puede aislar

- `max_sl_ticks` 300 vs 200: no hay ledger de una sola clave; el stop cambia selección, precio y tamaño a la vez.
- `setup_validity_minutes` 210 vs 150 y `retest_tolerance_ticks` 24 vs 12: no hay variantes aisladas; solo el bundle C/L.
- `entry_reference`, `entry_trigger` y `tp_rr`: la descomposición mide precio/salida/selección del bundle, no cada clave por separado.
- `fill_model`: la DB viva no es una prueba independiente del fill; registra el mismo `signal_price` del motor.

---

## 4. Rentabilidad de la config viva con sus propios registros

### 4.1 Procedencia y reconciliación

Se copió `profiles/live_8765/yedbot.db` (SHA-256 `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`; WAL `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626`) a un directorio temporal **fuera del repo**, con la API de backup de SQLite en modo solo-lectura. La copia reproduce exactamente `/api/stats`: 72 trades, 4.883,88, 295,12 de fees y 1.330,82 de DD. La DB `data/yedbot.db` no coincide (23 trades, +1.974,00) y no es la activa.

**No es P&L real:** es paper/replay. El motor está `stopped`; los eventos de la DB muestran el inicio del replay el **2026-11-25 19:37:49 ET** (“Estadísticas reiniciadas — 72 operaciones eliminadas — equidad inicial 25.000 USD”) y el fin el **2026-11-26 01:24:22 ET** (“Fin de los datos disponibles; motor detenido”). El periodo de mercado de los trades es **2025-01-15 11:34 ET a 2026-06-17 14:57 ET**, sobre 362 sesiones; 72 días de operación, un trade por día.

### 4.2 Métricas de la DB viva

| Métrica | Valor |
|---|---:|
| Trades | **72** |
| Periodo de mercado | 2025-01-15 → 2026-06-17 |
| Neto | **+4.883,88 USD** |
| Gross profit / gross loss | +13.764,86 / −8.880,98 |
| Fees | **295,12** (6,04 % del neto; 2,14 % del gross profit) |
| Wins / losses | 34 / 38 |
| Win rate | **47,22 %** |
| Payoff (avg win / avg loss) | 404,85 / 233,71 = **1,73** |
| Profit factor | **1,55** |
| Expectancy | **+67,83 USD/trade** |
| Avg R / total R | 0,31 / 22,17 |
| Max drawdown | **1.330,82 USD (4,77 % del pico)** |
| Max open drawdown | 1.020,00 (4,08 %) |
| Mejor / peor trade | +551,30 / −304,44 |
| Año 2025 | 55 trades, **+4.894,48** (50,9 % win) |
| Año 2026 | 17 trades, **−10,60** (35,3 % win) |
| Salidas | 36 stop-loss, 26 take-profit, 10 cierre de sesión |

El neto se concentra en 2025; 2026 está prácticamente plano y negativo. Con 17 trades de 2026 no se puede concluir “decadencia”, pero sí es una señal de que el edge no está distribuido de forma estable.

### 4.3 Distribución por hora de entrada

| Hora ET | Trades | Neto | Wins | Win rate |
|---:|---:|---:|---:|---:|
| 10:00 | 7 | +661,90 | 4 | 57,1 % |
| 11:00 | 27 | +301,24 | 11 | 40,7 % |
| **12:00** | **19** | **−692,04** | **6** | **31,6 %** |
| 13:00 | 13 | +3.596,56 | 10 | 76,9 % |
| 14:00 | 6 | +1.016,22 | 3 | 50,0 % |

La franja **11:30–12:30** acumula 29 trades y **−537,22 USD** (34,5 % win). Es un patrón concreto, pero se detecta después de ver la muestra y los subgrupos son pequeños; se propone solo como hipótesis a validar, no como filtro adoptado.

### 4.4 El fill que sostiene el resultado

La DB no contiene fills independientes: contiene el modelo `signal_price` del motor, con +1 tick de slippage. La auditoría de fills encontró:

| Grupo | Trades | Neto DB | Wins | % del neto |
|---|---:|---:|---:|---:|
| Ejecutable en la vela del fill | 49 | +705,50 | 20 | 14,45 % |
| Ejecutable más tarde, antes de la salida | 14 | +149,50 | 5 | 3,06 % |
| **Nunca ejecutable antes de la salida** | **9** | **+4.028,88** | **9** | **82,49 %** |
| **Total** | **72** | **+4.883,88** | **34** | **100 %** |

Los 9 no-fills son todos take-profit:

| Señal | Dir. | Qty | Entrada | Salida | P&L |
|---|---|---:|---:|---:|---:|
| `2025-01-24-short-1737731700` | short | 2 | 23.745,50 | 23.628,50 | +465,52 |
| `2025-02-13-long-1739459700` | long | 8 | 23.633,00 | 23.663,75 | +482,08 |
| `2025-06-24-long-1750775400` | long | 2 | 23.649,00 | 23.760,00 | +441,52 |
| `2025-08-14-long-1755181800` | long | 5 | 25.245,00 | 25.291,25 | +456,30 |
| `2025-08-26-long-1756217700` | long | 8 | 24.818,25 | 24.842,50 | +378,08 |
| `2025-11-11-short-1762874100` | short | 2 | 26.658,50 | 26.564,50 | +373,52 |
| `2026-04-16-long-1776351600` | long | 5 | 26.952,00 | 27.007,75 | +551,30 |
| `2026-05-14-long-1778769000` | long | 2 | 30.175,50 | 30.274,00 | +391,52 |
| `2026-05-26-long-1779804000` | long | 4 | 30.507,50 | 30.569,25 | +489,04 |
| **Total** | | **38** | | | **+4.028,88** |

Los 63 trades restantes, incluso a `signal_price`, dejan **+855,00** (25 ganadores; 36 stops, 17 TP, 10 cierres). El edge que queda después de quitar los fills imposibles es muy pequeño y no sobrevive a un fill ejecutable.

### 4.5 Comparación con la original

| Vista | Ops/fills | Neto | PF | Win rate | Expectancy | DD | Fees |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Viva, DB paper (`signal_price`)** | 72/72 | **+4.883,88** | 1,55 | 47,22 % | +67,83 | **1.330,82** | 295,12 |
| Viva, mismo ledger a `next_open` (publicado) | 72/72 | +1.481,62 | 1,1691 | 47,22 % | +20,58 | 2.054,46 | 262,88 |
| **Viva, ejecutable (sin 9 no-fills)** | **72/63** | **−806,24** | **0,9080** | 39,68 % | **−12,80** | **2.676,36** | 218,24 |
| Original publicada (`next_open`) | 38/38 | +661,44 | 1,13 | 31,58 % | +17,41 | 1.967,82 | 178,56 |
| Original ejecutable (sin 1 no-fill) | 38/37 | **+670,14** | 1,1348 | 32,43 % | +18,11 | 1.967,82 | 172,36 |

- **Delta publicado** (viva `next_open` − original): **+820,18 USD**; p 0,7262; IC95 % [−3.660,63; +5.409,84]; no significativo. La auditoría de fills cita p 0,501 con otro bootstrap; el signo de la conclusión no cambia.
- **Delta ejecutable** (viva sin no-fills − original sin no-fill): **−1.476,38 USD**; p 0,4974; IC95 % [−5.693,71; +2.798,35]; incluye cero.
- **DD ejecutable:** la viva empeora **+708,54 USD** frente a la original (2.676,36 vs 1.967,82).
- **Señales comunes:** en las 32 señales que ambos brazos toman, a `next_open` la viva deja **−661,56** y la original **+2.019,18**: delta **−2.680,74** (IC95 % [−5.467,84; −195,42]). La ventaja agregada de la viva no viene de ejecutar mejor las mismas señales, sino de señales extra y del fill.
- **Diferencia DB vs harness:** 4.883,88 vs 4.550,66 a `signal_price` no es fill: es sizing/capital compuesto (238 vs 216 contratos; +27,28 de fees). No se debe usar la DB como prueba de fills.

### 4.6 ¿La muestra permite concluir?

**No permite concluir superioridad ni una desventaja permanente.** Son 72 trades (viva) y 38 (original), 362 sesiones in-sample, con parámetros elegidos después de ver la muestra; no hay H1, no hay forward ejecutado y el 742 no está potenciado para este efecto. El IC95 % del delta ejecutable incluye cero y el del publicado también. El N80 citado para +820,18 es de **23.312 sesiones**; 742 no alcanza.

**Sí permite concluir dos cosas más limitadas y suficientes para decidir:**

1. **Los 4.883,88 no son una rentabilidad ejecutable**: 9 fills nunca existieron y explican el 82,49 % del neto; el mismo ledger a `next_open` y sin no-fills deja −806,24.
2. **No hay evidencia de que la config manual bata a la original**: el punto ejecutable es negativo, el DD es peor y la ventaja publicada no es significativa. No se promociona.

---

## 5. Mejoras priorizadas por rentabilidad

La prioridad combina impacto medido, esfuerzo y riesgo. Ninguna es “deployment-ready”: las cifras son in-sample o de fase 0 y no hay forward ejecutado. Las medidas de sizing y de fill se calculan sobre el mismo ledger; las de señal se citan del cierre/fase 0 y no se re-simulan aquí.

### 5.1 Ranking

| # | Propuesta | Observación concreta | Cambio | Impacto medido / esperado | Esfuerzo | Riesgo | Cómo se mide |
|---:|---|---|---|---|---|---|---|
| **P0** | **Corregir el fill y contabilizar no-fills** | 9/72 fills nunca ejecutables; 4.028,88 = 82,49 % del neto; todos TP. DB 4.883,88 → `next_open` 1.481,62 → ejecutable −806,24. | `fill_model=next_open` o límite causal después de la confirmación; registrar no-fills; no cambiar señales. | Quita 4.028,88 de P&L ficticio; revela −806,24. No “suma” rentabilidad: hace que cualquier mejora se mida de verdad. | Bajo/medio | Bajo (honestidad); alto para el headline | Mismos 72 IDs; fill rate; neto/PF/DD con y sin no-fills; gate: fill rate ≥80 %, neto ejecutable >0, OOS >0. |
| **P1** | **Sizing viva: 1 % del equity corriente con cap 8 (exactamente la config del 8765)** | `profiles/live_8765/config.json`: `risk_per_trade_pct=1.0`, `max_contracts=8`; `RiskManager.size` aplica `min(qty, max_contracts)` sin override del runner. Con equity 29.883,88 el presupuesto es **298,84** y el cap efectivo es **8**. | `risk_budget = max(equity_actual, 0) × 1 %`; `qty = min(floor(risk_budget / (stop_ticks × tick_value)), 8)`. | **0 vs la viva (es la viva)**: 1× **−806,24**, DD **2.676,36**; 2× **−1.192,48**, DD **2.873,22**; 63 ops, 9 no-fills. | — | **Baseline: neto negativo en 1×/2×; no es una mejora** | Recalcular sobre el mismo ledger ejecutable; 1×/2×; no se cambia el cap 8. |
| **P1-F** | **Variante P1-F: 250 USD fijos con máximo 2 contratos (no es 1 % del equity)** | 11/72 trades usan >5 contratos; máximo 8; 238 contratos. DD ejecutable 2.676,36. | `qty = max(1, min(2, floor(250 / (|fill−stop|×2))))`; misma señal, stop y TP. **250 = 1 % de 25.000 inicial, no 1 % del equity corriente.** | **+1.316,86 USD a 1×** y **+1.459,22 a 2×** frente al sizing dinámico: de −806,24 a **+510,62** (1×) y de −1.192,48 a **+266,74** (2×); DD 2.676,36→**1.492,80** y 2.873,22→**1.537,10**; R 2.211; RDD 0,234; riesgo planificado máximo 249/250. | Bajo | Bajo/medio (menos upside, menos DD); pasa 2× | Mismo ledger ejecutable; USD, DD, R, RDD; 1×/2×; gate: DD ≤2.000, neto >0, no-fill sin cambios. |
| **P2** | **Entrada retr30 + P1-F (250 USD fijos/cap 2)** | La entrada actual 38,2/touch genera 72 señales y 9 no-fills; 12:00 pierde −692,04. Retr30 genera 64 ejecutables, 4 no-fills. | `or_retracement_pct: 0,382 → 0,30`; conservar 8/300/210/24 y TP2; sizing 250 fijos/cap 2 (no equity-escalado). | **+2.725,82 USD** vs manual dinámica; USD 250 **1.919,58**; R 12,497; RDD 1,348; OOS **−0,066 R** (≈0). | Medio | Alto: búsqueda de parámetros, OOS plano, 64 ops | Pre-registrar forward nuevo; next_open; 1×/2×; RDD; OOS >0; p con corrección familiar; gate: OOS >0 y DD ≤2.000. |
| **P3** | **Retr30 + límite pasivo + P1-F (250 USD fijos/cap 2)** | Mayor RDD medida (2,369); 63/68 fills, 5 no-fills; USD 250 4.568,70; OOS +2,232. | Cambia el modelo de fill a límite pasivo; no es solo una señal. | El mayor upside, pero **no es ejecutable sin forward**: 5 no-fills y fill pasivo por toque. | Medio/alto | Alto: modelo de fill distinto; selección in-sample | Forward con contabilidad de no-fills y dos regímenes de coste; gate: fill ≥80 %, OOS >0, p<0,05. |
| **P4** | **Excluir 11:30–12:30 + P1-F (250 USD fijos/cap 2)** | 12:00: 19 trades, −692,04 (31,6 % win); 11:30–12:30: 29, −537,22. | `entry_exclusion_start=11:30`, `end=12:30`; sizing 250 fijos/cap 2. | USD 250 **842,62**; R 3,166; RDD 0,545; pero **solo +121,98 es edge**; OOS −0,155; 68,21 % del R publicado sigue siendo no-fill. | Bajo | Alto: corte post-hoc, 36 ops | Forward; comparar edge vs sizing por separado; gate: edge >0, OOS >0, p<0,05; no adoptar por el total. |
| **P5** | **A/B de stop 200 vs 300 y TP2 vs TP3** | 24 stops >200, 12 >250, máximo 299; esos 24 dejan +1.710,92, así que 300 no es obviamente peor. TP3 sobre L: 65 ops, USD 250 1.091,40, OOS **−5,816**; stop200 aislado: 36 ops, +652,62, OOS −482,6. | No cambiar aún; correr ablaciones de una sola clave. | No hay efecto causal aislado; el TP3 y el stop200 no pasan OOS. | Medio | Alto | Ledger nuevo con una sola clave; next_open; OOS; gate: mejora >0 y DD ≤2.000. |

### 5.2 P1: 1 % del equity corriente con cap 8; P1-F: 250 USD fijos

La config viva calcula `risk_budget = max(equity_actual, 0) × 1 %` y aplica `qty = min(floor(risk_budget / (stop_ticks × tick_value)), max_contracts)`. El archivo `profiles/live_8765/config.json` fija `risk_per_trade_pct=1.0` y `max_contracts=8`; `server/risk.py` aplica ese cap y el runner no lo sobreescribe. Con el equity actual de 29.883,88 USD, el presupuesto es **298,84 USD** y el cap efectivo es **8**. **P1 es exactamente esa regla:**

`qty = min(floor((equity_actual × 1 %) / (stop_ticks × tick_value)), 8)`

En el ledger ejecutable —63 ops, 9 no-fills— P1 deja **−806,24 USD a 1×** y **−1.192,48 USD a 2×**; DD **2.676,36** y **2.873,22**. Es la misma cifra que la viva porque P1 **es** la viva; no es una mejora. El **+1.316,86 USD** que se citaba antes **no pertenece a P1**: pertenece a **P1-F**, la variante de 250 USD fijos y cap 2, que sí deja +510,62 a 1× y +266,74 a 2×, con DD 1.492,80 y 1.537,10.

| Política | Fórmula | Neto 1× | DD 1× | Neto 2× | DD 2× | Veredicto |
|---|---|---:|---:|---:|---:|---|
| **Viva actual** | `equity_actual × 1 %`, cap 8 | **−806,24** | **2.676,36** | **−1.192,48** | **2.873,22** | baseline |
| **P1** | `equity_actual × 1 %`, cap 8 | **−806,24** | **2.676,36** | **−1.192,48** | **2.873,22** | idéntica a la viva; control |
| **P1-F** | `250` fijos, cap 2 | **+510,62** | **1.492,80** | **+266,74** | **1.537,10** | pasa 1×/2× |

**No son intercambiables.** P1 coincide con la config viva (1 % del equity, cap 8). P1-F es una política de presupuesto fijo distinta y no debe presentarse como “1 % del equity”. El pre-registro de validación declara `fixed_risk_usd=250` solo para P1-F; P1 es el control vivo, no un brazo de sizing fijo.

### 5.3 Lo que se rechaza (medido, no recomendado)

| Propuesta | Resultado | Motivo |
|---|---:|---|
| TP 3,0R sobre la manual | 65 ops, USD 250 1.091,40, OOS −5,816 | OOS negativo; no compensa el precio de entrada. |
| SL 200 aislado | 36 ops, +652,62, OOS −482,6 | OOS negativo; el stop>200 actual tenía +1.710,92, no es un lastre simple. |
| P1 (5/200/210/24, TP3, or_mid/close) | 46 ops, +510,64 vs manual, OOS −1.875,44 | OOS negativo y DD 2× >2.000; no es mejora de neto. |
| Solo cortos / no jueves / filtro de ancho del OR | OOS −1,985 / −3,290 / −4,451 | Cortes post-hoc, muestras pequeñas, OOS negativo. |
| `min_stop_or_ratio=0,25` sobre la viva | +371,96, p 0,835, OOS −13,66 | No significativo; históricamente era otra base (10/300). |

### 5.4 Protocolo de medición común

Para que una mejora pase de hipótesis a candidata:

1. **Misma serie y mismos costes**: 0,62/lado + 1 tick; 1× y 2×; `next_open` como fill primario; los no-fills se cuentan, no se imputan.
2. **Pareado por sesión**, no por trade suelto; bootstrap por sesión; IC95 % y p; corregir por familia si se prueban varias variantes.
3. **OOS**: W5–W6 o una ventana forward nueva; no elegir la ventana después de ver el resultado. El 742 actual no está potenciado para un efecto de ~0,8–1,3k USD y **no se toca**.
4. **Gates**: neto ejecutable >0, PF ≥1,10, DD ≤2.000 en 1× y 2×, OOS >0, fill rate ≥80 %, y ninguna dependencia de 1–2 trades. Si falla OOS o DD, se mata; no se “rescata” con otro filtro.
5. **Separar edge de sizing**: reportar USD 1 contrato (edge) y USD con la regla de qty; el total no debe ocultar que el sizing explica la mayor parte.

El pre-registro de validación de **P1-F** (250 USD fijos/cap 2) y `retr30` está en **`reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.md`** y su lock en **`...lock.json`**. Está en estado `pre_registered_not_executed`, con `can_execute=false`. **P1 no es un brazo de ese pre-registro**: es la config viva de control (1 % del equity, cap 8); no se puede mezclar con P1-F ni atribuirle las cifras de 250 fijos.

---

## 6. Verificación de no intervención

| Comprobación | Resultado |
|---|---|
| Proceso 8765 | PID **16016** sigue vivo; listener `127.0.0.1:8765`; `/api/health` `ok`; `/api/status` `stopped`, `paper` |
| Config inicio/fin | `profiles/live_8765/config.json` SHA-256 **`1b981d…f81c`** sin cambios; mtime 2026-11-25 18:37:37 -0600 (19:37:37 ET); canónica `479d9e…`; `/api/config.settings` idéntica al archivo |
| DB activa | `profiles/live_8765/yedbot.db` SHA-256 **`4b56cb4e…`**, WAL **`310d859f…`**, mtime 2026-11-26 00:24; copia leída en `mode=ro` en un directorio temporal fuera del repo; no se escribió la original |
| `/api/stats` inicio/fin | 72 trades, +4.883,88, fees 295,12, DD 1.330,82, sin cambios |
| `data/config.json` | SHA-256 **`9bf4f9c7…79f`**, mtime 2026-11-22; no es la config viva; sin cambios |
| `data/yedbot.db` | SHA-256 **`af5bce15…fd7d`**, mtime 2026-11-23; 23 trades; no es la DB activa; sin cambios |
| `data/bars.csv` | SHA-256 **`1cc455e9…af8a`**, mtime 2026-11-19; sin cambios |
| Fase 0 / 742 | `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` SHA-256 **`bc233512…a44c`**, mtime 2026-11-28; no se modificó ni se ejecutó |
| H1 | No se abrió, leyó, escribió ni usó |
| Databento | No se abrió ninguna conexión |
| Motor / captura / replay / backtest | No se ejecutó ninguno; solo GET de la API y lectura de la copia SQLite |
| Git | HEAD **`58beff959b057dc30fb0784bc75861f8f372bdb5`**; sin commit ni push; el informe es el único archivo nuevo de esta auditoría |
| `data/forward/…` | `git status` muestra modificaciones preexistentes en `data/forward/2026-12-01_p1_filter025`; no fueron causadas por esta auditoría y no se tocaron |

**Nota sobre el working tree:** `profiles/live_8765/config.json` ya figuraba como `M` antes de esta sesión; su hash y mtime no cambiaron. Las modificaciones de `data/forward/…` y de otros informes también son preexistentes. Esta auditoría no escribió en el repositorio fuera de `reports/auditoria_8765_rentabilidad_20261129/`; las copias de la API y de la SQLite se hicieron en un temporal fuera del repo.

---

## 7. Fuentes y hashes

| Artefacto | Uso | SHA-256 / commit |
|---|---|---|
| `/api/config.settings` | Config efectiva | canónica `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` |
| `/api/config.defaults` | Original canónica | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` |
| `profiles/live_8765/config.json` | Config física viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | Ledger paper de 72 trades | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `profiles/live_8765/yedbot.db-wal` | WAL de la DB viva | `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626` |
| `server/config.py` | Defaults originales | commit `fb36a26591d1c66137f1f5e652acbf73cc32bf39` |
| `profiles/backtest_real/config.json` | Perfil físico original (210/24) | commit `fb36a26`; SHA-256 `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `reports/backtest/_manual_common.py` | Parche 150/12 | commit `fb36a26` (working tree modificado) |
| `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` | Pre-registro C | commit `58beff9` (working tree modificado) |
| `reports/backtest/live_vs_original_mission.json` | P&L original 38/661,44/DD 1.967,82 | commit `296f770` (working tree modificado) |
| `reports/autoloop/fill_audit_8765_20261126.json` | 9 no-fills / 4.028,88 / 82,49 % | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/cierre_mision_8765_20261129/cierre_mision_8765_20261129.md` | Cierre ejecutable 63/−806,24 vs 37/670,14 | `60ac516fc2807a9276e471f990df126c2b20c39c8dd125cba0062697f4b63ad2` |
| `reports/mejoras_priorizadas_20261129/mejoras_priorizadas_20261129.md` | Sizing 250 fijos/cap 2, retr30, midday, passive | `4ec0b92ac2e5cd8ac50550171eed997ff169952a156a8bdb1efbf0482c607c1e` |
| `data/bars.csv` | Dataset | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` | Dossier 742 (no tocado) | `bc233512dde5349ababe3779ca1698e3cfab186b0fbb05868a518c8a858fa44c` |

---

## Apéndice A — tabla completa de las 76 claves

La tabla se construyó en este acto desde `GET /api/config`: **76 claves en `settings` y 76 en `defaults`**, con **0 faltantes** en ambos sentidos. **Valor vivo** es la configuración efectiva del proceso 8765; **Valor original** es el default canónico. Hay **6 claves con cadena vacía literal** en ambas fuentes; se muestran como `(vacío)`, no como celdas en blanco. Ninguna fila usa el signo de interrogación ni un valor inventado.

**Leyenda de fuentes**

- **L** — `GET /api/config.settings` del proceso vivo; idéntica a `profiles/live_8765/config.json` (SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`); config canónica de la API `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`.
- **O** — `GET /api/config.defaults`; defaults de `server/config.py` en el commit `fb36a26`; config canónica `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`.
- **§3.2** — la tabla de diferencias de este informe.
- **físico** — `profiles/backtest_real/config.json` en `fb36a26` (5/200/210/24), con el parche histórico 150/12; no es la config viva. Para `feed.provider` y `feed.replay_speed`, el perfil físico usa `csv`/4.5, el default original usa `simulated`/2.5 y la viva usa `csv`/8.
- **fill_audit** — `reports/autoloop/fill_audit_8765_20261126.json`, SHA-256 `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0`.
- **`(vacío)`** — cadena vacía literal presente tanto en `settings` como en `defaults`; no es un dato ausente.

`strategy.or_retracement_pct` vale **0,382 en ambas** configuraciones y es **inerte en O** porque la original usa `entry_reference=or_mid`; solo se activa en la viva, que usa `entry_reference=or_retracement`. Por eso es idéntica y no una diferencia.

| N.º | Clave | Valor vivo | Valor original | Clase | Fuente |
|---:|---|---|---|---|---|
| 1 | `instrument` | `MNQ` | `MNQ` | inocua (idéntica) | L/O |
| 2 | `reference_symbol` | `NQ` | `NQ` | inocua (idéntica) | L/O |
| 3 | `comparison_symbol` | `ES` | `ES` | inocua (idéntica) | L/O |
| 4 | `mode` | `paper` | `paper` | inocua (idéntica) | L/O |
| 5 | `orb.start` | `09:00` | `09:00` | inocua (idéntica) | L/O |
| 6 | `orb.end` | `10:00` | `10:00` | inocua (idéntica) | L/O |
| 7 | `orb.timezone` | `America/New_York` | `America/New_York` | inocua (idéntica) | L/O |
| 8 | `orb.max_width_pct` | `1.2` | `1.2` | inocua (idéntica) | L/O |
| 9 | `smt.enabled` | `true` | `true` | inocua (idéntica) | L/O |
| 10 | `smt.pivot_depth` | `5` | `5` | inocua (idéntica) | L/O |
| 11 | `smt.window_minutes` | `60` | `60` | inocua (idéntica) | L/O |
| 12 | `smt.tolerance_ticks` | `8` | `8` | inocua (idéntica) | L/O |
| 13 | `smt.min_break_ticks` | `2` | `2` | inocua (idéntica) | L/O |
| 14 | `smt.validity_minutes` | `120` | `120` | inocua (idéntica) | L/O |
| 15 | `smt.detect_tf` | `1m` | `1m` | inocua (idéntica) | L/O |
| 16 | `smt.require_recovery` | `true` | `true` | inocua (idéntica) | L/O |
| 17 | `strategy.name` | `YED ORB+SMT` | `YED ORB+SMT` | inocua (idéntica) | L/O |
| 18 | `strategy.confirm_tf` | `15m` | `15m` | inocua (idéntica) | L/O |
| 19 | `strategy.require_close_breakout` | `true` | `true` | inocua (idéntica) | L/O |
| 20 | `strategy.breakout_buffer_ticks` | `2` | `2` | inocua (idéntica) | L/O |
| 21 | `strategy.min_range_ticks` | `10` | `10` | inocua (idéntica) | L/O |
| 22 | `strategy.setup_validity_minutes` | `210` | `150` | material | L/O; §3.2 |
| 23 | `strategy.use_smt` | `true` | `true` | inocua (idéntica) | L/O |
| 24 | `strategy.allow_reentry_after_false_breakout` | `false` | `false` | inocua (idéntica) | L/O |
| 25 | `strategy.entry_reference` | `or_retracement` | `or_mid` | material | L/O; §3.2 |
| 26 | `strategy.or_retracement_pct` | `0.382` | `0.382` | inocua (idéntica) | L/O; inerte en O |
| 27 | `strategy.retest_depth` | `1` | `1` | inocua (idéntica) | L/O |
| 28 | `strategy.retest_tolerance_ticks` | `24` | `12` | material | L/O; §3.2 |
| 29 | `strategy.require_recovery_close` | `true` | `true` | inocua (idéntica) | L/O |
| 30 | `strategy.entry_trigger` | `touch` | `close` | material | L/O; §3.2 |
| 31 | `strategy.sl_mode` | `structural` | `structural` | inocua (idéntica) | L/O |
| 32 | `strategy.sl_buffer_ticks` | `4` | `4` | inocua (idéntica) | L/O |
| 33 | `strategy.atr_period` | `14` | `14` | inocua (idéntica) | L/O |
| 34 | `strategy.atr_sl_mult` | `1.2` | `1.2` | inocua (idéntica) | L/O |
| 35 | `strategy.tp_rr` | `2` | `3` | material | L/O; §3.2 |
| 36 | `strategy.structural_depth` | `3` | `3` | inocua (idéntica) | L/O |
| 37 | `risk.initial_capital` | `25000` | `25000` | inocua (idéntica) | L/O |
| 38 | `risk.risk_per_trade_pct` | `1` | `1` | inocua (idéntica) | L/O |
| 39 | `risk.max_daily_loss_pct` | `3` | `3` | inocua (idéntica) | L/O |
| 40 | `risk.max_daily_profit_pct` | `0` | `0` | inocua (idéntica) | L/O |
| 41 | `risk.max_trades_per_day` | `3` | `3` | inocua (idéntica) | L/O |
| 42 | `risk.max_concurrent_positions` | `1` | `1` | inocua (idéntica) | L/O |
| 43 | `risk.max_contracts` | `8` | `5` | material | L/O; §3.2 |
| 44 | `risk.max_sl_ticks` | `300` | `200` | material | L/O; §3.2 |
| 45 | `risk.min_stop_or_ratio` | `0` | `0` | inocua (idéntica) | L/O |
| 46 | `risk.trade_window_start` | `09:00` | `09:00` | inocua (idéntica) | L/O |
| 47 | `risk.trade_window_end` | `15:30` | `15:30` | inocua (idéntica) | L/O |
| 48 | `risk.entry_exclusion_start` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |
| 49 | `risk.entry_exclusion_end` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |
| 50 | `risk.close_at_session_end` | `true` | `true` | inocua (idéntica) | L/O |
| 51 | `risk.session_close_time` | `15:55` | `15:55` | inocua (idéntica) | L/O |
| 52 | `risk.cooldown_minutes` | `5` | `5` | inocua (idéntica) | L/O |
| 53 | `risk.no_trade_after_consecutive_losses` | `0` | `0` | inocua (idéntica) | L/O |
| 54 | `execution.tick_size` | `0.25` | `0.25` | inocua (idéntica) | L/O |
| 55 | `execution.tick_value` | `0.5` | `0.5` | inocua (idéntica) | L/O |
| 56 | `execution.point_value` | `2` | `2` | inocua (idéntica) | L/O |
| 57 | `execution.slippage_ticks` | `1` | `1` | inocua (idéntica) | L/O |
| 58 | `execution.commission_per_contract_side` | `0.62` | `0.62` | inocua (idéntica) | L/O |
| 59 | `execution.fill_model` | `signal_price` | `next_open` | regresión | L/O; §3.2; fill_audit |
| 60 | `execution.simulate_partial_fills` | `false` | `false` | inocua (idéntica) | L/O |
| 61 | `execution.partial_fill_ratio` | `0.6` | `0.6` | inocua (idéntica) | L/O |
| 62 | `execution.max_slippage_ticks` | `4` | `4` | inocua (idéntica) | L/O |
| 63 | `feed.provider` | `csv` | `simulated` | inocua | L/O; físico |
| 64 | `feed.csv_path` | `data/bars.csv` | `data/bars.csv` | inocua (idéntica) | L/O |
| 65 | `feed.series_mode` | `adjusted` | `adjusted` | inocua (idéntica) | L/O |
| 66 | `feed.exclude_roll_sessions` | `true` | `true` | inocua (idéntica) | L/O |
| 67 | `feed.replay_speed` | `8` | `2.5` | inocua | L/O; físico |
| 68 | `feed.loop_sessions` | `true` | `true` | inocua (idéntica) | L/O |
| 69 | `feed.start_date` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |
| 70 | `feed.latency_ms` | `0` | `0` | inocua (idéntica) | L/O |
| 71 | `live.broker` | `none` | `none` | inocua (idéntica) | L/O |
| 72 | `live.environment` | `demo` | `demo` | inocua (idéntica) | L/O |
| 73 | `live.account_ref` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |
| 74 | `live.data_feed` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |
| 75 | `live.live_enabled` | `false` | `false` | inocua (idéntica) | L/O |
| 76 | `live.live_confirmation` | `(vacío)` | `(vacío)` | inocua (idéntica) | L/O; vacío literal |

**Conteo de filas:** 76. **Conteo por clase:** 66 `inocua (idéntica)` + 2 `inocua` + 7 `material` + 1 `regresión` = **76**. Las 10 diferencias de §3.2 son las 7 materiales, las 2 inocuas de feed y la regresión de fill; las otras 66 son idénticas.

---

## Apéndice B — cómo reproducir la lectura

1. `GET http://127.0.0.1:8765/api/config`, `/api/status`, `/api/stats` (solo lectura).
2. Copiar `profiles/live_8765/yedbot.db` a un temporal fuera del repo con `sqlite3` backup en `mode=ro`; no abrir la original para escritura.
3. Consultar `trades` (72 filas), `kv` (`engine_state`, `experiment.paper`) y `events` (inicio/fin del replay).
4. Contrastar el neto/fees/DD con `/api/stats`; la igualdad exacta identifica la DB activa.
5. Para el contrafactual de fill, usar el ledger de 72 IDs y la auditoría `reports/autoloop/fill_audit_8765_20261126.json`; no re-simular ni ejecutar motor/replay.

**Cierre:** la config viva sigue igual y el 8765 no fue intervenido. El resultado headline no es una rentabilidad ejecutable; la original ejecutable es mejor en esta muestra. **P1 es la config viva** (1 % del equity, cap 8) y es el baseline negativo; la variante de sizing que pasa 1×/2× es **P1-F** (250 USD fijos/cap 2). Nada de esto es una promoción ni una prueba forward.
