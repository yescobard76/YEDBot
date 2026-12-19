# Cierre 8765 — configuración manual vs original

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados salvo las actualizaciones de consolidación de §6.3/§8.1; esta edición añade §11.2 y se re-sella con el sidecar.

> **Consolidación 2026-11-28.** Se añade §11.2 con la configuración histórica 10/300 y la tabla de hashes que reproducen; se incorpora en §6.3 la medición 2×/OOS de `tp30` (72 ops, neto **3.171,80**, PF **1,34**, DD **1.850,06**; OOS **−108,50**, PF **0,95**). La medición 2× se hizo con el harness existente; no se ejecutó sombra, forward ni paper, y el 8765, la DB y H1 siguen intactos. §4.2 no cambia.

**Fecha del cierre:** 2026-11-28  
**Objeto:** bot MNQ ORB+SMT en `127.0.0.1:8765`, configuración manual servida frente a la configuración original establecida.  
**Naturaleza:** solo lectura. No se modificó `profiles/live_8765/config.json`, no se escribió en la DB, no se reinició ni se arrancó/detuvo el motor, no se abrió el holdout H1 y no se hizo commit.  
**Informe único de esta valoración:** este documento. Los JSON de la carpeta `reports/autoloop/audit_8765_20261128/` son evidencia cruda, no informes alternativos.  
**Autoridad única:** este es el único informe autoritativo de la comparación manual 8765 vs original a esta fecha. Los siguientes quedan **OBSOLETOS** y llevan un banner al inicio; no deben usarse para decisiones:  
- `reports/autoloop/INFORME_NUCLEO_8765_RENTABILIDAD_20261127.md`  
- `reports/autoloop/VALORACION_MANUAL_8765_20261127.md`  
- `reports/autoloop/resumen.md`  
- `reports/autoloop/IMPROVEMENT_PROPOSALS_20261126.md`  
- `reports/autoloop/STRATEGY_IMPROVEMENTS_20261126.md`  
- `reports/autoloop/MEJORAS_EXCLUSIONES_X2_2026-11-26.md`  
- `reports/autoloop/PROPUESTAS_RENTABILIDAD_20261126.md`  
Los documentos que ya llevan el banner `DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA` se conservan sólo por trazabilidad y tampoco compiten como autoridad.

---

## 0. Resumen ejecutivo

1. **El servidor está corriendo, pero el bot no está operando.** El proceso uvicorn PID **16016** sigue escuchando en `127.0.0.1:8765`; `/api/health` responde `ok`, pero `/api/status` devuelve **`stopped`**, modo **`paper`**, sin posición y sin órdenes. El dashboard muestra **PAPER TRADING** porque ése es el modo, y **BOT DETENIDO** porque el motor terminó el replay en la última sesión (`2026-06-30`). La cifra de **72 operaciones / +4.883,88 USD** es el historial paper ya completado, no una operación en curso.
2. **La configuración efectivamente cargada es la manual 8/300/210/24**, no `data/config.json` y no la original: `max_contracts=8`, `max_sl_ticks=300`, `setup_validity_minutes=210`, `retest_tolerance_ticks=24`, `tp_rr=2.0`, `entry_reference=or_retracement`, `entry_trigger=touch`, `fill_model=signal_price`. `GET /api/config` coincide con `profiles/live_8765/config.json` (SHA-256 `1b981d…f81c`).
3. **La comparación limpia no demuestra que la manual sea más rentable.** Con el mismo fill que la original (`next_open`), la manual gana **+820,18 USD** (+124,00 % sobre el neto original), pero **empeora el drawdown +86,64 USD**, el PF sube sólo **+0,04** y el delta tiene **p=0,7288**, IC95 % **[−3.695,94; +5.247,44]**; el N80 es **27.071,7 sesiones** (unas **5.384 operaciones** al ritmo actual), frente a 362 sesiones y 72 operaciones. **No hay señal suficiente.**
4. **El +4.550,66 de la manual tal como se sirve no es una mejora de estrategia:** **3.069,04 USD (78,91 %)** del delta aparente contra la original es el cambio de fill `signal_price`; con `next_open` el neto cae a **+1.481,62**.
5. **El dashboard no es una comparación válida contra el backtest original.** Live paper: **+4.883,88 / PF 1,55 / DD 4,77 % / 72 ops**. Backtest manual `signal_price`: **+4.550,66 / PF 1,58 / DD 1.330,82 / 72 ops**. Comparten conteo, win rate y DD, pero el replay vivo difiere **+333,22 USD** por ejecución y sizing path-dependent (238 contratos vivos vs 216 del backtest). No se usa para el veredicto.
6. **Mejor primera validación, no adopción:** `strategy.or_retracement_pct: 0,382 → 0,30` (`retr30`). Punto: **+2.809,48 USD a 1× / +2.936,96 a 2×** frente a la manual `next_open`; DD **1.683,42 / 1.750,84**; OOS **+610,04 / +546,58**. Pero **p=0,1396**, IC95 % incluye cero, MDE80 5.296,42 > delta y N80 ≈ **1.286,5 sesiones / 242 operaciones**. **No se aplica al 8765.**
7. **No se cambió ningún parámetro de producción.** Los hashes del perfil, de `data/config.json` y de la DB se conservaron; el PID 16016 y el estado `stopped` siguen iguales.
8. **`tp30` 2× medido (consolidación):** 72 ops, neto **+3.171,80**, PF **1,34**, DD **1.850,06**; OOS W5–W6 **−108,50**, PF **0,95**; p 2× vs viva `next_open` 2× **0,0814** e IC95 % **[−293,01; +4.699,56]**. No cambia la decisión: no adoptar ni abrir forward.

---

## 1. Qué configuración está cargada y qué está haciendo el 8765

### 1.1 Proceso

| Elemento | Valor observado | Fuente |
|---|---|---|
| Listener | `127.0.0.1:8765` LISTENING | `netstat -ano` |
| PID | **16016** | `netstat` / `Win32_Process` |
| Comando | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `Win32_Process` |
| Health | `{"status":"ok","version":"1.0.0"}` | `GET /api/health` |
| Estado del motor | **`stopped`** | `GET /api/status` |
| Modo | **`paper`** | `GET /api/status` |
| Sesión | `2026-06-30` | `GET /api/status` |
| Posición / órdenes | `null` / `[]` | `GET /api/status` |
| Sesión y datos | `data/bars.csv`, última vela `2026-06-30 15:59 ET` | dashboard / status |
| Último evento | “Fin de los datos disponibles; motor detenido” | `/api/events` |

**Discrepancia con “está corriendo ahora”:** el **servicio** está corriendo y el dashboard está accesible; el **bot** no está ejecutando el motor. `PAPER TRADING` es el modo; `BOT DETENIDO` es el estado. Los 72 trades son un replay paper terminado. No hay forward en vivo.

### 1.2 Configuración efectiva del proceso

`GET /api/config.settings` (respuesta cruda SHA-256 `ca762929…c6a3`, idéntica al snapshot canónico del 8765):

| Bloque | Valor efectivo |
|---|---|
| Modo | `paper`; `live_enabled=false`, broker `none` |
| Contratos / stop | **8 contratos**; **300 ticks** de stop máximo |
| Frecuencia | `setup_validity_minutes=210`; `retest_tolerance_ticks=24` |
| Entrada | `entry_reference=or_retracement`; `or_retracement_pct=0.382`; `entry_trigger=touch` |
| Objetivo | `tp_rr=2.0` |
| Riesgo | 1 % por operación; 3 % pérdida diaria; 3 trades/día; 1 posición concurrente; ventana 09:00–15:30; cierre 15:55 |
| Fill | **`signal_price`** |
| Datos | CSV, serie `adjusted`, rolls excluidos; replay 8× (no económico) |

**Identidad de configuración:**

| Archivo / endpoint | SHA-256 | Interpretación |
|---|---|---|
| `profiles/live_8765/config.json` | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Perfil que coincide con la API; **config servida** |
| `GET /api/config` guardado | **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** | Settings efectivos del proceso |
| `data/config.json` | **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`** | Snapshot histórico 10/300/210/24, TP 3, `or_mid/close`, `next_open`; **no es la viva** |
| `profiles/live_8765/yedbot.db` | **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`** | DB del perfil; 72 trades que cuadran al céntimo con `/api/stats` |

El `CommandLine` del PID no expone `YED_PROFILE_DIR`; la identificación no depende de adivinarlo: **`/api/config` sirve exactamente los valores del perfil 1b98…** y **`/api/stats` coincide al céntimo con la suma de `profiles/live_8765/yedbot.db`**. `data/config.json` tiene 10 contratos, TP 3 y `or_mid`, por lo que no puede ser el archivo servido.

### 1.3 Cuenta paper observada

Fuente: `GET /api/stats` (SHA-256 `4d5c14bf…2798`) y DB del perfil:

| Métrica | Valor |
|---|---:|
| Operaciones cerradas | **72** |
| Neto | **+4.883,88 USD** |
| Bruto ganador / perdedor | +13.764,86 / −8.880,98 |
| Profit factor | **1,55** |
| Win rate | **47,22 %** (34 G / 38 P) |
| Expectativa | **+67,83 USD/op** |
| Drawdown máximo | **1.330,82 USD (4,77 %)** |
| Fees | 295,12 USD |
| Duración media | **5.036 s** |
| Equidad | **29.883,88 USD** (inicial 25.000) |
| Contratos acumulados | 238 (máx. 8 por trade) |
| R total / R medio | 22,17 / 0,31 |
| Sharpe / Sortino | 3,21 / 6,16 |

La DB tiene 72 filas y suma exactamente **+4.883,88** y **295,12** de fees; no es una cifra del frontend. La primera operación (`2025-01-15`, long 6) ya lleva metadata de `or_retracement` 0,382 y `rr=2.0`, lo que confirma que el replay se ejecutó con la config manual actual.

---

## 2. Cuál es la configuración original y por qué

La original **no** es `data/config.json` ni el perfil físico sin parche. La definición canónica del repo es:

1. **Defaults de `server/config.py`** en `HEAD`:
   - `risk.max_contracts = 5`
   - `risk.max_sl_ticks = 200`
   - `strategy.setup_validity_minutes = 150`
   - `strategy.retest_tolerance_ticks = 12`
   - `strategy.tp_rr = 3.0`
   - `strategy.entry_reference = or_mid`
   - `strategy.entry_trigger = close`
   - `execution.fill_model = next_open`
2. **Perfil base `profiles/backtest_real/config.json`** (SHA-256 `8fd7cfa2…df4f`): tiene 5/200, TP 3, `or_mid/close` y `next_open`, pero su archivo físico conserva `setup_validity_minutes=210` y `retest_tolerance_ticks=24`. El runner original aplica en memoria el parche canónico **150/12** (`reports/backtest/_manual_common.py`, `ORIGINAL_FREQUENCY_PATCH`); por eso la original efectiva es **5/200/150/12**.
3. **Referencia versionada** `reports/autoloop/resultados_original.jsonl`, fila `original_5_200_150_12` (SHA-256 `bee12658…9214`): 38 ops, +661,44, PF 1,13, DD 1.967,82. El runner R3 reproduce esos valores y también las seis ventanas (`matched_by_harness=true`).

El único commit de importación del repo (`fb36a26` / `6bdab4d`) ya contiene estos defaults; no hay una versión histórica anterior que contradiga la definición. La conclusión es que **la original establecida es 5/200/150/12, TP 3, `or_mid/close`, `next_open`**, y que el perfil físico 210/24 es una deriva que se corrige en memoria, no la original.

---

## 3. Diferencias exactas manual vs original

| Parámetro | Original | Manual viva | Tipo |
|---|---:|---:|---|
| `risk.max_contracts` | 5 | **8** | Tamaño |
| `risk.max_sl_ticks` | 200 | **300** | Stop |
| `strategy.setup_validity_minutes` | 150 | **210** | Frecuencia |
| `strategy.retest_tolerance_ticks` | 12 | **24** | Frecuencia |
| `strategy.tp_rr` | 3,0 | **2,0** | Objetivo |
| `strategy.entry_reference` | `or_mid` | **`or_retracement`** | Entrada |
| `strategy.entry_trigger` | `close` | **`touch`** | Entrada |
| `execution.fill_model` | `next_open` | **`signal_price`** | Supuesto de fill |
| `feed.replay_speed` | 4,5 | **8,0** | No económica |

Son **9 diferencias; 8 económicas**. `replay_speed` no altera la secuencia (la evidencia S1 ya comparó 8× vs 1× con Δneto 0); no se usa como causa de rentabilidad.

---

## 4. Comparación numérica y comparabilidad

### 4.1 Protocolo común

- **Ventanas:** W1–W6, **362 sesiones**, `2025-01-10 09:00` → `2026-06-30 15:59`.
- **Dataset:** `data/bars.csv`, SHA-256 **`1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`**.
- **Capital inicial:** 25.000 USD.
- **Costes:** 1× = 0,62 USD/lado + 1 tick; 2× = 1,24 USD/lado + 2 ticks.
- **Holdout H1:** no usado.
- **Backtest controlado:** `reports/autoloop/live_manual_vs_original_20261126.json`, SHA-256 **`41012333…a340`**; original y manual se ejecutan sobre las mismas ventanas y el mismo dataset.
- **Verificación fresca:** W1 se reprodujo en `reports/autoloop/audit_8765_20261128/w1_compare.json`; original W1 = **364,82** (8 ops) y manual W1 = **1.486,16** (19 ops), idénticos a R3.

### 4.2 Tabla principal

| Configuración | Fill | Ops | Muestra / periodo | Neto | PF | DD USD | DD % | Expectativa | Win rate | R media | Racha máx. pérdidas | Duración media | Fees | Fuente |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Original 5/200/150/12** | `next_open` | 38 | W1–W6, 362 ses. | **+661,44** | 1,13 | 1.967,82 | 7,141 % | 17,41 | 31,58 % | 0,13 | 10 | 4.215,8 s | 178,56 | `R3` + `R1` |
| **Manual viva 8/300/210/24** | `signal_price` | 72 | W1–W6, 362 ses. | **+4.550,66** | 1,58 | 1.330,82 | 4,799 % | 63,20 | 47,22 % | 0,31 | 6 | 5.036,7 s | 267,84 | `R3` + `R1` |
| **Manual viva, mismo fill** | `next_open` | 72 | W1–W6, 362 ses. | **+1.481,62** | 1,17 | 2.054,46 | 7,784 % | 20,58 | 47,22 % | 0,15 | 6 | 5.036,7 s | 262,88 | `R3` + `R2` |
| **Dashboard live paper** | engine paper (config `signal_price`) | 72 | trades 2025-01-15→2026-06-17; W1–W6 | **+4.883,88** | 1,55 | 1.330,82 | **4,77 %** | 67,83 | 47,22 % | 0,31 | 6 | 5.036 s | 295,12 | `/api/stats` + DB |

**Fuentes de la tabla:** `R3` = `reports/autoloop/live_manual_vs_original_20261126.json`; `R1` = `logs/current_vs_original_20261126.json`; `R2` = `logs/current_next_open_20261126.json`; `API+DB` = `/api/stats` y `profiles/live_8765/yedbot.db` (solo lectura). Cada fila usa la fuente indicada para todas sus columnas; los SHA-256 están en §8.1. **`DD %` es el campo `max_drawdown_pct` del artefacto: se calcula contra el pico de equity vigente en el momento del drawdown, no contra el capital inicial de 25.000 USD.**  
**R media y racha máxima de pérdidas:** original **0,13 / 10**; manual `signal_price` **0,31 / 6**; manual `next_open` **0,15 / 6**; DB paper **0,31 / 6**. Salen de `R1`, `R2` y de la DB (read-only), respectivamente.  
**Duración media:** original **4.215,8 s/op** (`R1.derived.duration_mean`), manual `signal_price` **5.036,7 s/op** (`R1.derived.duration_mean`), manual `next_open` **5.036,7 s/op** (`R2.derived.duration_mean`) y dashboard **5.036 s/op** (`/api/stats`). Las cuatro duraciones están disponibles; no hay dato ausente que imputar. El fill no es una métrica de duración y no se usa para comparar esa columna.

**Otras métricas de la comparación controlada:**

| Métrica | Original | Manual `signal_price` | Manual `next_open` | Fuente |
|---|---:|---:|---:|---|
| Avg win / avg loss | +470,14 / −191,55 | +364,71 / −206,57 | +301,22 / −230,52 | `R1` / `R2` |
| Contratos acumulados / máx. | 144 / 5 | 216 / 8 | 212 / 8 | `R1` / `R2` |
| R total | 4,98 | 22,17 | 11,00 | `R1` / `R2` |
| Sharpe / Sortino | 0,82 / 1,58 | 3,33 / 6,46 | 1,14 / 1,83 | `R1` / `R2` |
| Neto 2× | +347,38 | +3.954,80 | +1.014,74 | `FINAL` |
| DD 2× | **2.064,14** | 1.371,14 | **2.284,92** | `FINAL` |

`FINAL` = `reports/autoloop/live_vs_original_final_20261126.json`; los agregados 1× de `R3` y las métricas de `R1`/`R2` se conservan en §8.1.

### 4.3 Qué es comparable y qué no

| Pareja | ¿Comparable? | Motivo |
|---|---|---|
| **Original vs manual `next_open`** | **Sí** | Mismo dataset, mismas 362 sesiones, mismos costes y mismo supuesto de fill; única diferencia económica es la estrategia. |
| Original vs manual `signal_price` | **No directa** | Cambia el fill y 8 parámetros a la vez. Se muestra como “tal como se sirve”, pero no como mejora de estrategia. |
| **Dashboard live vs original backtest** | **No** | Uno es una cuenta paper ejecutada por el motor vivo; el otro es el harness de backtest. No hay una ejecución “original” en vivo comparable. |
| Dashboard vs manual `signal_price` backtest | **Parcial, no idéntica** | Mismos 72 ops, win rate y DD, pero el replay vivo difiere +333,22 USD por ejecución/sizing. Se usa para reconciliar, no como evidencia independiente. |

### 4.4 Reconciliación del dashboard (por qué +4.883,88 ≠ +4.550,66)

Los conteos por ventana coinciden: W1 19, W2 8, W3 18, W4 10, W5 5, W6 12. Los netos por ventana no:

| Ventana | Live DB | Backtest manual `signal_price` | Δ live − backtest |
|---|---:|---:|---:|
| W1 | +1.484,16 | +1.486,16 | −2,00 |
| W2 | +374,74 | +291,98 | +82,76 |
| W3 | −78,18 | −166,72 | +88,54 |
| W4 | +3.113,76 | +2.687,98 | +425,78 |
| W5 | −530,02 | −389,56 | −140,46 |
| W6 | +519,42 | +640,82 | −121,40 |
| **Total** | **+4.883,88** | **+4.550,66** | **+333,22** |

La primera operación lo ilustra: el backtest sale a **22.990,00** (PnL −253,44); la DB viva sale a **22.989,75** (PnL −256,44), un tick peor. El replay vivo acumula **238 contratos** y **295,12** de fees, frente a 216 y 267,84 del backtest. Con sizing del 1 % sobre equity path-dependent, una diferencia pequeña de fill se amplifica en las ventanas siguientes. **No es una segunda estimación del edge**: es la misma estrategia ejecutada por dos motores con distinto camino de precios/sizing.

---

## 5. Veredicto de rentabilidad

### 5.1 Lo que dicen los números

- **Tal como se sirve (`signal_price`)**: +4.550,66 vs +661,44; +3.889,22 (+587,99 %), DD 1.330,82 vs 1.967,82, PF 1,58 vs 1,13. **Parece una mejora grande, pero no es limpia.** El fill aporta **+3.069,04** (78,91 % del delta) y **−723,64** de DD; la comparación cambia además entrada, TP, frecuencia y sizing. No es evidencia de una ventaja forward.
- **Con el mismo fill (`next_open`)**: +1.481,62 vs +661,44; **+820,18 (+124,00 %)**, pero **DD 2.054,46 vs 1.967,82 (+86,64 peor)**, PF **1,17 vs 1,13 (+0,04)**, expectativa **20,58 vs 17,41 (+3,17)**. El delta tiene **p=0,7288** e IC95 % **[−3.695,94; +5.247,44]**; el N80 es **27.071,7 sesiones** (~**5.384 operaciones** al ritmo actual). **No se distingue de cero.**
- **Dashboard**: +4.883,88, PF 1,55, DD 4,77 %, 72 ops. Es consistente con la cuenta paper, no con una comparación controlada; frente al backtest original daría +4.222,44 nominales, pero **no es comparable** (live paper vs harness; distinto camino de ejecución, sin original live).

**Veredicto: la configuración manual no demuestra una mejora robusta de rentabilidad respecto a la original.** En la comparación limpia sube el neto en +820,18 USD (+124 %), pero el riesgo empeora, el PF apenas cambia y la muestra no tiene potencia para sostenerlo. La lectura de +4.550,66 o +4.883,88 como “mejora” sobrestima el edge porque incluye fill favorable y/o ejecución viva no comparable. Tampoco se demuestra que sea peor: el resultado es **no concluyente**, no una prueba de inferioridad.

### 5.2 Por qué se mueve el resultado (causas concretas)

1. **Fill `signal_price`:** +3.069,04 de neto y −723,64 de DD frente a `next_open`; es el factor dominante del número aparente. No es una mejora de estrategia y no está validado con fills reales.
2. **TP 2,0 vs 3,0:** sube el win rate a 47,22 % (vs 31,58 %), pero baja el avg win a 301,22 (vs 470,14) y sube el avg loss a −230,52 (vs −191,55). El PF sólo mejora +0,04 con el mismo fill: más aciertos pequeños, no mejor asimetría.
3. **Entrada `or_retracement` + `touch`:** genera 72 ops vs 38 y 40 señales solo-manuales. El puente con `signal_price` muestra que las **32 señales comunes pierden −1.765,96** frente a la original; la ventaja aparente viene de **40 señales extra (+4.297,44)**, y las 6 solo-originales restan −1.357,74. Es **cobertura de señales**, no mejor ejecución; el puente con `next_open` no está persistido.
4. **`max_contracts 8` y `max_sl_ticks 300`:** más contratos y stops más anchos elevan el DD. Con `next_open`, el DD de la manual (2.054,46) supera al de la original (1.967,82) y a 2× llega a **2.284,92**, por encima del gate de 2.000. `mc7` −19,28, `mc6` −38,56 y `sl250` +52,12 frente a la viva no crean edge.
5. **Frecuencia 210/24 (P1):** P1 (5/200/210/24, TP3, `or_mid/close`, `next_open`) hace **46 ops**, **+1.992,26** vs original **+661,44** (**+1.330,82**), PF **1,37**, R **0,25** y DD **1.947,82** (mejor que 1.967,82). Aumenta la frecuencia sin empeorar el DD, pero no está aislada de sizing/TP y su OOS es **−1.875,44**; no se propone.
6. **`min_stop_or_ratio=0`:** no hay filtro de stop/OR; no explica la mejora y las hipótesis de filtro no se promueven (ver §6).

---

## 6. Mejoras priorizadas por rentabilidad

> **Regla:** esto es una lista de **validación**, no una autorización para cambiar el 8765. Ninguna propuesta se aplica en producción. La prioridad es por efecto punto y calidad de la evidencia; cuando el p/IC no permite afirmar, se dice.

### 6.1 Prioridad 0 — corregir la medida antes de comparar

| Cambio | Valor propuesto | Efecto | Validación |
|---|---|---|---|
| `execution.fill_model` | `signal_price` → **`next_open`** en toda evaluación | **No es ganancia**: reduce el neto reportado de 4.550,66 a **1.481,62** y sube el DD de 1.330,82 a **2.054,46**. Es la línea base honesta | Misma W1–W6, 1×/2×; no tocar el 8765 |

No es una mejora de estrategia; es la condición para no atribuir al edge lo que es un supuesto de ejecución.

### 6.2 Prioridad 1 — `retr30` (primera validación, no adopción)

| Campo | Valor |
|---|---|
| Parámetro | `strategy.or_retracement_pct` |
| Valor actual → propuesto | **0,382 → 0,30** |
| Otros cambios | Ninguno |
| Muestra | **68 ops** / 72 sesiones activas (1×) |
| Impacto 1× vs manual `next_open` | **+2.809,48 USD**; DD **1.683,42** |
| Impacto 2× | **+2.936,96 USD**; DD **1.750,84** |
| OOS W5–W6 | **+610,04** (1×) / **+546,58** (2×) |
| Señal estadística | **p=0,1396**; IC95 % **[−962,15; +6.526,19]**; MDE80 5.296,42 > delta; no pasa las 32 preespecificadas (33 con la post-hoc `maxwidth_06`) |
| Concentración | W3 −1.354,60; W4 concentra 3.585,78; OOS 12 ops |
| N80 / ops mínimas | **≈1.286,5 sesiones** / **≈242 ops** al ritmo actual (derivado; no son ops observadas) |
| Cómo validar | Pre-registrar; mismo dataset y ventanas; `next_open`; 1×/2×; corregir por 32 preespecificadas (33 con la post-hoc); OOS positivo; walk-forward/forward independiente; DD<2.000; p<0,05 |
| Decisión | **Primera validación; no adoptar ni tocar el 8765** |

Es la **mejor** de las tres variantes de las 32 preespecificadas que combinan OOS positivo y DD<2.000 (las otras son `next_open_tp30`, con +2.036,54 de delta y OOS +1,00, y `next_open_timestop30`, con delta negativo), pero su p no es concluyente y el OOS tiene sólo 12 ops. **No es una mejora demostrada.**

### 6.3 Prioridad 2 — `tp30` (validar antes de considerar)

| Campo | Valor |
|---|---|
| Parámetro | `strategy.tp_rr` |
| Valor actual → propuesto | **2,0 → 3,0** |
| Otros cambios | Ninguno |
| Muestra | **72 ops** |
| Impacto 1× vs manual `next_open` | **+2.036,54 USD**; DD **1.756,52** |
| Neto 2× / DD | **+3.171,80 USD** / **1.850,06** |
| OOS W5–W6 | **+1,00 (1×) / −108,50 (2×)**; PF 1,00 / 0,95 |
| Señal estadística | 1×: **p=0,0998**, IC95 % **[−408,48; +4.568,04]**; 2×: **p=0,0814**, IC95 % **[−293,01; +4.699,56]**; N80 ≈ **1.102 sesiones**; ambos IC incluyen cero |
| Riesgo | OOS 17 ops; 1× +1,00 y 2× −108,50; PF OOS 0,95 a 2×; win rate **44,44 %**; no hay evidencia de cola |
| Cómo validar | 2×/OOS ya medidos con el mismo harness; no promover con OOS 2× negativo; si se retoma, paper/forward separado y pre-registrado |
| Decisión | **No adoptar; hipótesis a validar** |

**Medición 2× (2026-11-28):** 72 ops, neto **+3.171,80**, PF **1,34**, DD **1.850,06**, fees **533,20**. OOS W5–W6 **−108,50** (17 ops, PF **0,95**; W5 −193,62, W6 +85,12). Frente a la viva `next_open` 2× (+1.014,74) el delta es **+2.157,06**, p **0,0814**, IC95 % **[−293,01; +4.699,56]**; frente a la original 2× (+347,38) el delta es **+2.824,42**, p **0,3256**. El agregado pasa DD<2.000, pero el OOS es negativo y el IC incluye cero. **No se adopta.**

### 6.4 Prioridad 3 — exclusión 11:30–12:30 (no vale la pena ahora)

| Campo | Valor |
|---|---|
| Parámetros | `risk.entry_exclusion_start="11:30"`; `risk.entry_exclusion_end="12:30"` |
| Muestra | 44 ops |
| Impacto 1× / 2× vs manual `next_open` | **+1.381,12 / +1.577,24 USD** |
| DD 1× / 2× | 811,48 / 870,46 |
| N80 | **4.600 sesiones** (provisional; 560 T2 / 915 C) |
| Señal | p **0,4268 / 0,3718**; IC incluye cero; solo 4/6 ventanas positivas; W1 y W4 negativas; W6 aporta +1.271,62/+1.300,74 |
| Validación | Si se quisiera rescatar: mismo protocolo, 1×/2×, forward independiente y corrección familiar; no hay potencia con 44 ops |
| Decisión | **No adoptar; conservar como hipótesis** |

### 6.5 Prioridad 4 — filtro `min_stop_or_ratio` 0,25 (no vale la pena ahora)

| Campo | Valor |
|---|---|
| Parámetro | `risk.min_stop_or_ratio` |
| Valor actual → propuesto | **0,00 → 0,25** |
| Muestra | 43 ops |
| Impacto 1× / 2× | **+371,96 / +658,92 USD** |
| DD 1× / 2× | 1.698,28 / 1.747,06 |
| Potencia | IC95 % **[−3.014,96; +3.859,02]** incluye cero; N80 no publicado; muestra 43 ops |
| Señal | p **0,835 / 0,705**; IC incluye cero; solo 3/6 ventanas positivas |
| Decisión | **No adoptar**; efecto menor que `retr30` y sin señal |

### 6.6 Descartes explícitos

| Candidato | Cambio | Motivo |
|---|---|---|
| `retr35` | `or_retracement_pct 0,382 → 0,35` | +3.803,38 de neto punto y p=0,0114, pero **OOS −258,40** y PF OOS 0,85; el p bajo no compensa un OOS negativo y no sobrevive a 32 preespecificadas (ni a 33 con la post-hoc). |
| `excl_1200` | exclusión 12:00–14:00 | En la viva 8/300 el signo es **negativo** (−538,90 a 1×; −284,30 a 2×), aunque en la manual 10/300 fuera positivo. No se transfiere entre bases. |
| `P1 reset` | 5/200/210/24, TP3, `or_mid/close`, `next_open` | Punto +510,64 vs manual `next_open`, pero OOS **−1.875,44** (W5 −1.240,22 + W6 −635,22); no se propone como mejora de la viva. |

### 6.7 Qué no recomiendo

- No cambiar `max_contracts` ni `max_sl_ticks` aisladamente con esta muestra: son apalancamiento/riesgo, no edge; el DD ya falla a 2×.
- No usar el +4.550,66 ni el +4.883,88 como prueba de mejora: el primero es `signal_price`; el segundo es replay vivo no comparable.
- No promover `retr30`, `tp30`, `excl_1130` ni `min_stop` sin forward.
- No tocar H1 (2026-07-01 → 2026-10-30).

**Riesgo de drawdown:** con 25.000 USD y 1 % de riesgo por operación, ninguna candidata introduce riesgo de ruina inmediato; el riesgo relevante es el DD y la racha. A 1×, los DD son 1.683,42 (`retr30`), 1.756,52 (`tp30`), 811,48 (`excl_1130`) y 1.698,28 (`min_stop`); a 2×, 1.750,84, no medido, 870,46 y 1.747,06. `retr30` a 2× queda cerca del gate de 2.000; `tp30` no tiene 2×. Subir contratos o riesgo por trade cambiaría estas cifras y no está autorizado.

---

## 7. Potencia, datos faltantes y límites

- **Muestra:** 38 ops originales y 72 manuales en 6 ventanas; `retr30` 68 ops; `tp30` 72; `excl_1130` 44; `min_stop` 43. Es una muestra pequeña y seleccionada in-sample.
- **Sin forward:** el 8765 está `stopped`/paper; no hay forward en vivo. La comparación manual-original es un backtest persistido, no una validación forward.
- **Sin original live:** no existe una ejecución paper del original en el 8765; el dashboard no se puede comparar con el original backtest como si fueran el mismo experimento.
- **Fill:** `signal_price` no es un fill ejecutable; `next_open` es una convención conservadora, no una garantía. No hay latencia, impacto de mercado ni fills parciales medidos.
- **Potencia:** para el contraste manual `next_open` vs original, el N80 es **27.071,7 sesiones** (109,47 años) para detectar +820,18; a 72 ops/362 sesiones son ~**5.384 operaciones**. El MDE80 a 742 sesiones es 10.154,53, muy por encima del delta. **La muestra actual no permite concluir.**
- **`retr30`:** N80 ≈ **1.286,5 sesiones / ~242 ops**; el MDE80 5.296,42 > +2.809,48. Tampoco hay señal con 68 ops.
- **Costes 2×:** la manual `next_open` tiene DD **2.284,92 > 2.000**; no pasa el gate de riesgo. La manual `signal_price` tiene 3.954,80 de neto 2×, pero sigue siendo un fill no ejecutable.
- **H1:** no leído; el holdout sigue sellado.
- **Multiplicidad:** `retr30` y `tp30` salen de las 32 variantes preespecificadas; `next_open_maxwidth_06` es una post-hoc y eleva el ranking a 33 candidatas; `excl_1130` sale de un bloque de sensibilidad de 3; `min_stop` aparece en ambos. Ningún p de las candidatas sobrevive a una corrección por 33 comparaciones.
- **Discrepancia de artefacto previo:** `reports/autoloop/VALORACION_MANUAL_8765_20261127.md` y su JSON **no pasan `python reports/autoloop/build_valoracion_manual_8765_20261127.py --check`**: imprime `MISMATCH`. El JSON actual tiene SHA-256 `754e600d…ba81` (el fuente declarado esperaba `744dfd2b…c41`), el Markdown `03fbb287…5b36`, y `power_forward_3brazos` actual es `bd68a75d…8f08` frente al `d93b8198…3875` que cita el artefacto. Por eso **no se usó como autoridad**; las cifras de este informe salen de los JSON primarios con hash verificado. El `N80 1.286,5` del artefacto previo corresponde a `retr30`, no al contraste manual-original; el N80 de éste es 27.071,7. El `--check` además devuelve código 0 pese al MISMATCH (defecto de verificación).

---

## 8. Evidencia, hashes y reproducción

### 8.1 Fuentes primarias

| Fuente | SHA-256 | Uso |
|---|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Config servida |
| `reports/autoloop/audit_8765_20261128/config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` | `GET /api/config` del 2026-11-28 |
| `reports/autoloop/audit_8765_20261128/status.json` | `f23e20738a3a29baecc040c78007bd683198b4be3382646be82fc20c5d21e142` | `GET /api/status` |
| `reports/autoloop/audit_8765_20261128/stats.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` | `GET /api/stats` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` | 72 trades; sums exactos |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | Snapshot histórico; no servido |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Base original; parche 150/12 en memoria |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Dataset W1–W6 |
| `reports/autoloop/resultados_original.jsonl` | `bee126582f5ec13c2dd8f014dca275408676195bcbf873ee9cb05ab436029214` | Fila `original_5_200_150_12` |
| `logs/current_vs_original_20261126.json` | `0b5c96beef78ac09b894adba0dea4cc12ed1d118dc6cd18b02ad4543c5c4b852` | R1: avg win/loss, duración, Sharpe/Sortino y contratos de la manual `signal_price` y original |
| `logs/current_next_open_20261126.json` | `279187ebc6c2774f7d120c32dc2be3f6825ee3214e67457cd78e7a80ee82cba6` | R2: métricas de la manual `next_open` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` | R3: original, manual `signal_price`, manual `next_open`, P1 |
| `reports/autoloop/live_vs_original_bootstrap_20261126.json` | `b044c111129e2d9b148b3c28d7d9300b76b0d3bb29b807a8c0561b271a9bf7f9` | Bootstrap manual `signal_price` vs original |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` | N80 27.071,7; p/IC de la comparación limpia |
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` | `retr30`, `retr35` |
| `reports/autoloop/live_base_bootstrap_20261126.json` | `f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792` | `excl_1130`, `min_stop` sobre la viva |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` | 1×/2× y deltas |
| `reports/autoloop/improvement_proposals_20261126_2x.json` | `942096ca46f6342b063fd6667bba2320de634fd953f4637d104d38929f22e768` | OOS 2× de `retr30`, `risk080` y `tp30` (`appended`) |
| `reports/autoloop/improvement_proposals_20261126.json` | `f69c60ec39a9e93a4b1c04784f6ae255949cf833387a780460b538a2f8322765` | Ranking combinado 1×/2×; `tp30` con `net_2x=3.171,80` |
| `reports/autoloop/TP30_2X_OOS_20261128.md` | `6d8fbe9ea5c7ab3679bee73a100181b782cc0cfbbd667018940d654d083e9ed3` | Evidencia 2×/OOS de `tp30` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` | Coste 2× y baselines |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` | Trazabilidad retr30, OOS 1×/2×, N80/potencia e integridad |
| `reports/autoloop/audit_8765_20261128/verify_retr30_forward_20261128.py` | `0cb24921e7994faa5f186460779788abc7a38d6d23d4814e9ed1d3dcc8728eb4` | Verificador read-only que reproduce las cifras |

### 8.2 Comprobaciones ejecutadas

- `GET /api/config`, `/api/status`, `/api/stats`, `/api/health` contra el PID 16016; no se llamó a ningún endpoint mutador.
- `sqlite3` en modo **read-only** sobre `profiles/live_8765/yedbot.db`: 72 filas, suma +4.883,88, fees 295,12, 238 contratos, sin escritura.
- W1 fresco (`w1_compare.json`): original 8 ops / +364,82; manual 19 ops / +1.486,16; coincide con R3.
- R3: original y manual con mismo dataset/ventanas; `matched_by_harness=true`; `constraints` declaran `config_written=false`, `db_written=false`, `holdout_accessed=false`, `process_touched=false`.
- Comparación de las 6 ventanas live vs backtest manual: mismas cuentas (19/8/18/10/5/12), delta total +333,22; documentado en §4.4.
- `sha256sum` de las fuentes; el perfil vivo y `data/config.json` conservan sus hashes.
- Consolidación 2026-11-28: `tp30` 2×/OOS medido con `run_improvement_proposals_20261126.py` (72 ops; neto 3.171,80; OOS −108,50); `sha256sum` de las fuentes y de los artefactos 2×/combinado; sin tocar el 8765, la DB ni H1.
- No se ejecutó `server.reset`, no se escribió configuración, no se abrió H1, no se reinició el motor.

### 8.3 Reproducir

```bash
# Estado vivo (solo lectura)
curl -s http://127.0.0.1:8765/api/health
curl -s http://127.0.0.1:8765/api/config
curl -s http://127.0.0.1:8765/api/status
curl -s http://127.0.0.1:8765/api/stats

# Hashes
sha256sum profiles/live_8765/config.json data/config.json \
  profiles/backtest_real/config.json data/bars.csv \
  reports/autoloop/live_manual_vs_original_20261126.json \
  reports/autoloop/resultados_original.jsonl

# W1 fresco (solo lectura; falla si las métricas no coinciden y escribe evidencia en reports/autoloop/audit_8765_20261128/)
python reports/autoloop/audit_8765_20261128/compare_w1.py
```

El checker `reports/autoloop/check_informe_8765_consistency.py` valida `reports/informe_8765_rentabilidad.md` (histórico), no este informe; por eso no se usa como validación del cierre actual.

---

## 9. Conclusión y qué queda abierto

**Conclusión:** la configuración manual **no demuestra** ser más rentable que la original. Tal como se sirve, el número es alto porque `signal_price` aporta 3.069,04 de los 3.889,22 del delta; con el fill comparable, la ventaja es +820,18 USD, el DD empeora +86,64 y el resultado no es estadísticamente distinguible de cero. El dashboard (+4.883,88) es una cuenta paper válida pero **no comparable** con el backtest original; no debe usarse para afirmar una mejora.

**Qué queda abierto:** elegir si se quiere financiar una validación forward de `retr30` con `next_open`, 1×/2×, corrección por 32 preespecificadas (33 con la post-hoc), DD<2.000 y un N80 de ~1.286,5 sesiones/242 ops; o mantener la manual sin cambios. No hay evidencia para cambiar producción ahora. No se tocó el 8765, no se reinició el motor, no se escribió en DB y no se accedió a H1.

**Decisión:** mantener la viva 8/300/210/24 en `paper`; no cambiar parámetros ni promover `retr30`, `tp30`, `excl_1130` o `min_stop` sin forward. La misión queda cerrada como medición y propuesta, no como autorización de cambio.

---

## 10. Checklist de cumplimiento del encargo

| Requisito | Dónde se cumple |
|---|---|
| Estado real del 8765 y discrepancia con el usuario | §0.1, §1.1–§1.3: servidor vivo, motor `stopped`/`paper`, config 8/300/210/24 y explicación de por qué “corriendo” se refiere al servidor y no al bot |
| Tabla comparativa manual vs original, fuente por cifra y aviso de no comparabilidad | §4.2 (columna `Fuente` y notas), §4.3 (matriz de comparabilidad), §8.1 (hashes) y §11.2 (hashes que reproducen) |
| Veredicto de rentabilidad con magnitud y causa | §5.1–§5.2: +820,18 USD comparable, DD +86,64, p=0,7288; 78,91 % del delta aparente atribuido a `signal_price` |
| Mejoras priorizadas con parámetro exacto, valor propuesto, impacto y validación/N80 | §6.1–§6.7: `retr30` 0,382→0,30, +2.809,48/+2.936,96, N80 1.286,5 sesiones/242 ops; `tp30`, `excl_1130` y `min_stop` con sus cifras y descartes |
| Duración media por operación o ausencia justificada | §4.2: 4.215,8 s, 5.036,7 s, 5.036,7 s y 5.036 s; las cuatro están disponibles en R1/R2/API |
| Sin cambios en producción | §8.2 y §9: hashes de perfil/DB/`data/config.json`, PID 16016, `stopped`, sin escritura DB/H1 y sin commit |

---

## 11. Cierre de misión

### 11.1 Resumen

**Estado/configuración:** §1–§2; config viva `1b981d…`, DB `4b56cb…`, perfil original `8fd7cf…` y fila original `bee126…`.
**Tabla exigida:** §4.2 (ops, PnL, expectancy, win rate, PF, R media, racha, DD, periodo y fuente).
**Veredicto:** §5.1; **no concluyente**: +820,18 USD, p=0,7288, IC95 % [−3.695,94; +5.247,44], N80 27.071,7.
**Atribución:** §5.2; el fill aporta 3.069,04 (78,91 %) del delta aparente.
**Ranking:** §6.2–§6.5; `retr30`, `tp30`, `excl_1130`, `min_stop`; ninguna se adopta.
**Decisión:** mantener 8/300/210/24 en `paper`, no tocar el 8765 ni H1 y no promover ninguna candidata.

### 11.2 Configuración histórica y hashes que reproducen

Esta sección recoge la tabla histórica 10/300 de `reports/informe_8765_rentabilidad.md` §11.2 y añade la verificación de hashes de este informe; la auditoría de documentos históricos de `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` §11.2 se conserva allí y no se duplica.

**Configuración histórica 10/300 (no viva).** `data/config.json` (`9bf4f9c7…29479f`) corresponde a 10/300/210/24, TP 3, `or_mid`/`close`, `next_open`; no es la configuración servida. La original establecida es 5/200/150/12, TP 3, `or_mid`/`close`, `next_open`; la histórica se diferencia en:

| Clave | Original | Histórica 10/300 |
|---|---:|---:|
| `risk.max_contracts` | 5 | 10 |
| `risk.max_sl_ticks` | 200 | 300 |
| `strategy.setup_validity_minutes` | 150 | 210 |
| `strategy.retest_tolerance_ticks` | 12 | 24 |

La configuración viva es 8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`; sus 9 diferencias están en §3. Esta tabla es histórica y no se usa para el veredicto.

**Hashes embebidos que reproducen.** Verificados con `sha256sum` el 2026-11-28. Solo se listan los que coinciden con el archivo actual; los hashes de versiones anteriores de este informe se marcan aparte.

| Referencia | Artefacto | SHA-256 | Estado |
|---|---|---|---|
| §1.2 / §3 / §8.1 | `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Coincide |
| §1.2 / §8.1 | `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | Coincide; snapshot histórico |
| §2 / §8.1 | `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Coincide |
| §4.1 / §8.1 | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Coincide |
| §4.1 / §8.1 | `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` | Coincide |
| §7 / §8.1 | `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` | Coincide |
| §6.2 / §12 | `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` | Coincide |
| §6.3 | `reports/autoloop/improvement_proposals_20261126_2x.json` | `942096ca46f6342b063fd6667bba2320de634fd953f4637d104d38929f22e768` | Coincide; incluye `next_open_tp30` |
| §6.3 | `reports/autoloop/TP30_2X_OOS_20261128.md` | `6d8fbe9ea5c7ab3679bee73a100181b782cc0cfbbd667018940d654d083e9ed3` | Coincide |
| §8.1 | `reports/autoloop/improvement_proposals_20261126.json` | `f69c60ec39a9e93a4b1c04784f6ae255949cf833387a780460b538a2f8322765` | Coincide; combinado 1×/2× |

**Hashes históricos.** `aa9647…` y `d2b931…` identifican versiones anteriores de este informe; no son el hash de esta edición consolidada. El hash vigente es el del sidecar `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md.sha256`.

---

## 12. Cierre de la pregunta `retr30` — forward pequeño

**Pregunta:** ¿el OOS y el p-valor descartan `retr30`, o sólo lo dejan sin confirmar? ¿Un forward pequeño es prueba estadística o piloto operativo?

**Respuesta:** **no lo descartan; lo dejan sin confirmar**. No adoptar ahora sigue siendo correcto; un forward pequeño sólo sirve como **piloto operativo**, no como confirmación estadística. El conteo correcto es **32 preespecificadas + 1 post-hoc = 33 candidatas** rankeadas.

### 12.1 Cifras y fuente exacta

| Dato | Valor | Fuente y localizador |
|---|---:|---|
| Operaciones / neto | **68 / +4.291,10 USD** | `reports/autoloop/propuestas_rentabilidad_20261126.json`, `ranking[2]` |
| Baseline manual `next_open` | **+1.481,62 USD** | mismo JSON, `references.live_next_open_1x.net` |
| Delta vs baseline | **+2.809,48 USD** | `ranking[2].delta_live_net`; comprobación 4.291,10 − 1.481,62 |
| DD 1× / 2× | **1.683,42 / 1.750,84 USD** | `ranking[2].dd` y `ranking[2].dd_2x` |
| p bilateral / IC95 % | **0,1396 / [−962,15; +6.526,19]** | `ranking[2].bootstrap.vs_live_next_open` |
| Bootstrap de potencia | **SE total 1.890,51; MDE80@362 5.296,42; 362 sesiones** | mismo bloque `bootstrap`; 10.000 réplicas, bloque 20, seed 20250102 (`scope.bootstrap`) |
| OOS W5–W6 1× | **+610,04 USD; 12 ops; 5 G / 7 P; 0 breakeven; win rate 41,67 %** | `reports/autoloop/improvement_proposals_20261126.json`, `phase_1x.variants.next_open_retr30.is_oos.oos` y sus `windows` |
| OOS 1× por ventana | **W5: 5 ops, +387,12; W6: 7 ops, +222,92** | mismo artefacto, `windows[4]` y `windows[5]` |
| OOS 2× `retr30` | **+546,58 USD; 12 ops; 5 G / 7 P; W5 +360,24; W6 +186,34** | `improvement_proposals_20261126.json`, `phase_2x.variants.next_open_retr30` |
| OOS 2× `retr30_risk080` | **−137,08 USD; 12 ops; 5 G / 7 P; W5 +107,66; W6 −244,74** | mismo artefacto, `phase_2x.variants.next_open_retr30_risk080` |
| Baseline 2× `live_next_open` | **−780,00 USD; 17 ops** | mismo artefacto, `phase_2x.variants.live_next_open` |
| Variantes | **33 rankeadas = 32 preespecificadas + `next_open_maxwidth_06` post-hoc** | `propuestas.ranking` (33); `improvement.phase_1x.variants` (35 corridas = 32 + 3 baselines); `width06_1x_20261126.json` |
| N80 | **1.286,5 sesiones / 241,7 ops ≈ 242** | derivado; ver §12.2 |

El OOS **no es independiente**: W5–W6 se usó en la selección de las 33 candidatas. Por eso el +610,04 no se trata como confirmación aunque sea positivo. La tasa 5/7 y el `avg_r` OOS de 0,01 están en el mismo artefacto.

### 12.2 N80 y potencia, re-derivados

Con `delta_total = 2.809,48`, `SE_total = 1.890,51`, `362` sesiones y `z = 1,959964 + 0,841621 = 2,801585`:

- `delta_sesión = 2.809,48 / 362 = 7,760994`
- `sd_sesión = 1.890,51 / √362 = 99,363`
- `N80 = ((2,801585 × 99,363) / 7,760994)² = 1.286,5 sesiones`
- Comprobación: `362 × (5.296,42 / 2.809,48)² = 1.286,5`
- Operaciones al N80: `68/362 × 1.286,5 = 241,7 ≈ 242`

La constante `1,959964 + 0,841621` está en `reports/autoloop/run_propuestas_rentabilidad_20261126.py` (línea 183), que calcula `mde80` a partir del SE bootstrap. Los escenarios de forward son **derivados**, no observados:

| Forward | Sesiones | Ops aprox. | Potencia para el efecto observado* | MDE80 total |
|---|---:|---:|---:|---:|
| 6 meses | 120 | 22,5 | **13,47 %** | 3.049,43 |
| 12 meses | 240 | 45,1 | **22,66 %** | 4.312,55 |
| 3 años | 742 | 139,4 | **56,66 %** | 7.582,81 |
| N80 | 1.286,5 | 241,7 | **80,00 %** | 9.984,81 |

\* Aproximación normal, α bilateral 5 %, con el efecto y el SE observados. No es una promesa de potencia fuera de muestra.

Un forward de 6–12 meses está muy lejos de los 242 ops necesarios para 80 % de potencia; incluso 3 años se queda en ~57 %. No puede confirmar el edge. Sí puede medir fills, slippage, comportamiento y fallos catastróficos. El N80 anterior es de 1×; **no hay bootstrap 2×**, así que no se re-deriva ni se inventa una potencia 2×.

### 12.3 Estrés de costes 2×

La corrida 2× duplica comisión (**0,62 → 1,24** por contrato/lado) y slippage (**1 → 2 ticks**) sobre el mismo W5–W6. No es un holdout nuevo.

| Variante | OOS 1× | OOS 2× | Coste OOS | PF 2× | DD OOS 2× | Ops 2× | G/P 2× | W5 2× | W6 2× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `retr30` | +610,04 | **+546,58** | **−63,46** | 1,38 | 440,78 | 12 | 5/7 | +360,24 | +186,34 |
| `retr30_risk080` | −91,04 | **−137,08** | **−46,04** | 0,89 | 451,82 | 12 | 5/7 | +107,66 | −244,74 |
| `live_next_open` (baseline) | −668,00 | **−780,00** | −112,00 | 0,67 | 1.086,08 | 17 | 6/11 | −418,62 | −361,38 |

**Lectura:** `retr30` conserva el signo positivo a 2× (**+546,58**), aunque el coste le quita 63,46; su OOS 2× supera al de `live_next_open` 2× por **+1.326,58**, pero la comparación no es pareada (12 ops vs 17). `retr30_risk080` ya era negativo a 1× y empeora a 2× (**−137,08**): el sizing reduce el DD, no crea edge. Ninguno de los dos tiene un OOS independiente.

En la muestra completa 2×: `retr30` **3.951,70** con DD **1.750,84**; `risk080` **2.657,42** con DD **1.140,50**; `live_next_open` **1.014,74** con DD **2.284,92**. `retr30` mantiene ventaja de neto y DD frente a la viva 2×, pero sigue sin alcanzar el N80 ni un holdout limpio.

### 12.4 Integridad del 8765 y H1

- **Config manual intacta:** `profiles/live_8765/config.json` SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**, igual al valor auditado. Sin escritura.
- **DB intacta:** `profiles/live_8765/yedbot.db` SHA-256 **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`**, sin escritura.
- **Proceso:** PID **16016** vivo, `uvicorn` en `127.0.0.1:8765`, inicio 2026-11-25. La comprobación fue por metadatos del proceso, **sin ninguna petición HTTP al puerto**.
- **Último estado auditado:** `stopped` / `paper` / sesión `2026-06-30` en `reports/autoloop/audit_8765_20261128/status.json`; no se reconsultó el puerto en este turno.
- **H1:** no abierto en la auditoría `retr30`. `propuestas.scope.holdout_used=false`; `width06.scope.holdout_used=false`; R3 declara `holdout_accessed=false`. La corrida de §13 sí leyó el CSV en **W1–W6** para simular; no usó el tramo 2026-07-01 → 2026-10-30 ni ejecutó el holdout.

La evidencia machine-readable está en `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` (SHA-256 `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a`); el resumen humano, en `reports/autoloop/RETR30_FORWARD_EVIDENCE_20261128.md` (SHA-256 `1e392ca33fcc112cb878752230a8a57480e28ed3345045989a6bab0878aca9f9`); el verificador read-only es `reports/autoloop/audit_8765_20261128/verify_retr30_forward_20261128.py` (SHA-256 `0cb24921e7994faa5f186460779788abc7a38d6d23d4814e9ed1d3dcc8728eb4`).

### 12.5 Veredicto final

**El p-valor y el OOS no descartan `retr30`; sólo lo dejan sin confirmar.** El p=0,1396 es la probabilidad, bajo la hipótesis nula de efecto cero, de un resultado al menos tan extremo como el observado; no es la probabilidad de que `retr30` sea malo. El IC95 % incluye cero y también un beneficio grande. El OOS 1× +610,04 y el 2× +546,58 son positivos, pero tienen 12 ops, 5/7 y fueron reutilizados en la selección: no son un holdout limpio. `retr30_risk080` no sobrevive: −91,04 a 1× y −137,08 a 2×.

**No adoptar en el 8765 ahora es correcto.** Un forward pequeño **no es prueba estadística** de rentabilidad; es un **piloto operativo** para fills, ejecución, DD y fallos. Para confirmar el edge harían falta ~1.286,5 sesiones/~242 ops (80 % de potencia) o una réplica independiente. Sin eso, la decisión sigue siendo **no adoptar y no promover**; el piloto, si se hace, debe ser separado, pre-registrado y sin regla “si sale positivo, adopto”.

## 13. Test de gestión sobre las 32 comunes — TP3 y retest12

**Pregunta:** ¿el drag de las 32 señales comunes desaparece al aplicarles la gestión original (TP3 y retest12) manteniendo el resto igual? ¿El problema es de señal o de ejecución?

**Respuesta:** **no desaparece**. La gestión original recupera sólo una parte: `TP3` deja el drag en **−2.192,22** (recupera 488,52 de 2.680,74; 18,2 %); `retest12` solo lo **empeora** a **−2.555,42** en el perímetro corregido de 31; y `TP3+retest12` lo deja en **−2.032,42** (recupera 395,30; 16,3 %). El residual es **81,8–83,7 %** del drag. No es un problema de TP3/retest12; tampoco lo arregla cambiar la selección con retest12. El grueso está en el resto de la configuración: entrada, stop, sizing y setup.

| Brazo | n | Neto fijo | Original fijo | Drag | Recuperación | Drag norm. |
|---|---:|---:|---:|---:|---:|---:|
| `tp3` | 32 | −173,04 | +2.019,18 | **−2.192,22** | +488,52 (18,2 %) | −1.732,34 |
| `retest12` | 31 | −332,54 | +2.222,88 | **−2.555,42** | −127,70 (−5,3 %) | −2.570,35 |
| `tp3_retest12` | 31 | +190,46 | +2.222,88 | **−2.032,42** | +395,30 (16,3 %) | −1.957,13 |

La comparación literal 32→31 daba −2.351,72 para `retest12` y −1.828,72 para ambos, pero estaba sesgada: `retest12` elimina `2025-03-17-short-1742224500`, perdedora en ambos brazos (viva −456,72; original −203,70). Comparar 31 trades contra 32 favorecía a la variante. La tabla usa 31 contra 31.

En la muestra completa, `tp3` hace **+3.518,16** (72 ops, PF 1,38) y `tp3_retest12` **+3.940,52** (73 ops, PF 1,44), frente a +1.481,62 del vivo. No es una comparación pareada: la original tiene 38 ops y las variantes 72/73. El buen neto completo no cierra el drag del subconjunto común.

**Veredicto:** no promover ahora. `TP3` es una palanca real y limpia (conserva las 32, +488,52 en el fijo, +2.036,54 en la muestra completa), pero no basta para paridad. `retest12` solo no se sostiene. La siguiente prueba debe aislar entrada, stop, sizing y setup sobre las mismas 32, sin H1 y sin tocar el 8765. Este contraste es **descriptivo, sin p-valor ni intervalo**: no prueba superioridad estadística.

Evidencia: `reports/autoloop/COMMON_DRAG_MANAGEMENT_20261128.md`; JSON `reports/autoloop/common_drag_management_20261128.json` (SHA-256 `00796e9ed0d1fef08b8609c34cfe206a742e61d405f74b4f1df98323283a9d19`). Config viva intacta: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; sin HTTP al 8765, sin DB y sin H1.

## 14. Ablación de palancas sobre el drag residual (2026-11-28)

**Pregunta:** ¿entrada, stop, sizing o setup explican el drag residual de −2.032,42 que dejó TP3+retest12, sobre las 32 comunes?

**Respuesta:** lo explican **entrada + sizing**. La entrada `or_mid/close` sola recupera **2.189,70 (107,7 %)** y deja el fijo **+157,28 por encima** de la original; añadir sizing **reproduce exactamente los 38 trades originales** y deja **drag 0** en el fijo, pero baja el neto. **Stop 200 no conviene** (elimina 9 de las 32 y deja el fijo en −475,92); **setup 150 tampoco** (muestra completa −208,16; DD 3.264,06).

| Brazo | n | Neto brazo | Base TP3+retest12 | Original | Recuperación | % drag | Residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| Entrada `or_mid/close` | 31 | **+2.380,16** | +190,46 | +2.222,88 | **+2.189,70** | **107,7 %** | **+157,28** |
| Entrada + sizing | 31 | **+2.222,88** | +190,46 | +2.222,88 | **+2.032,42** | **100,0 %** | **0,00** |
| Sizing 5 | 31 | +386,88 | +190,46 | +2.222,88 | +196,42 | 9,7 % | −1.836,00 |
| Setup 150 | 31 | +255,20 | +190,46 | +2.222,88 | +64,74 | 3,2 % | −1.967,68 |
| Stop 200 | 23 | −475,92 | −540,66 | +1.978,70 | +64,74 | 2,6 %* | −2.454,62 |

\* Stop pierde 9 de las 32; su porcentaje es sobre el subconjunto de 23, no sobre el global. La tabla literal de 32 está en el informe específico; no se usa como resultado principal.

**Cifras clave:** entrada n=32 literal **+2.094,98** contra +2.019,18 (+75,80); entrada+sizing n=32 **+2.019,18** exacto; sizing solo recupera 9,7 %; stop conserva 23/32 y deja el fijo negativo. La combinación **no es la mejor por neto**: entrada sola tiene **+2.380,16** de fijo y **+1.518,28** completo, frente a **+2.222,88** y **+1.030,36** de la combinación. La muestra completa del baseline TP3+retest12 sigue siendo la mayor (**+3.940,52**); ninguna palanca la supera.

**Ranking:** entrada > entrada+sizing > sizing > setup > stop por recuperación del drag; por neto completo: sizing (+3.446,32) > stop (+2.515,64, pero n=23) > entrada (+1.518,28) > combinación (+1.030,36) > setup (−208,16).

**Veredicto:** no promover nada. La entrada es la candidata a validar en forward; sizing sólo si se busca paridad exacta; **stop no se toca**; setup no se incluye. La prueba es descriptiva, W1–W6, sin p-valor, sin H1, sin HTTP al 8765, sin DB y sin escribir el perfil. SHA-256 vivo: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

Evidencia: `reports/autoloop/COMMON_DRAG_LEVERS_20261128.md`; JSON `reports/autoloop/common_drag_levers_analysis_20261128.json` (SHA-256 `2afdc0ef45a00b68a20ae448208e4bda03efdab7eccb040288b1721e492c9153`).

## 15. IS/OOS de selección, extra y comunes (2026-11-28)

**Pregunta:** ¿la selección positiva sobrevive fuera de W4? Se usan los trades ya emparejados, sin re-simular. IS = W1–W4; OOS = W5–W6; “fuera de W4” = W1–W3 + W5–W6.

**Entrada `or_mid/close` vs base TP3+retest12:** 54 comunes, 15 extra de la entrada y 19 de selección de la base.

| Categoría | n | Total | IS | OOS | W4 | Fuera W4 |
|---|---:|---:|---:|---:|---:|---:|
| Comunes, base | 54 | −1.061,90 | −350,24 | −711,66 | +2.402,14 | −3.464,04 |
| Comunes, entrada | 54 | +2.926,88 | +3.876,52 | −949,64 | +2.711,16 | +215,72 |
| Delta comunes | — | +3.988,78 | +4.226,76 | −237,98 | +309,02 | +3.679,76 |
| Extra entrada | 15 | −1.408,60 | −480,30 | −928,30 | −293,68 | −1.114,92 |
| **Selección base** | 19 | **+5.002,42** | +4.471,48 | **+530,94** | +358,60 | +4.643,82 |

**Lectura:** la **selección de la base sí sobrevive OOS** (+530,94; 3G/2P; sólo +358,60 en W4), pero **la entrada no la toma**. Las 15 extra de la entrada pierden −1.408,60, con **−928,30 OOS** (0G/5P). El delta de las comunes es +3.988,78 en total pero **−237,98 OOS**. Por eso el buen fijo de entrada no se sostiene OOS.

**Entrada+sizing vs original:** 38 comunes exactas, 31 extra, 0 selección. La extra suma **+368,92** en total, pero **−107,40 OOS** y −14,44 fuera de W4: el positivo está concentrado en IS/W4, no sobrevive OOS.

**Conclusión:** la única selección positiva que sobrevive es la de la base que la entrada descarta; la selección que añade la entrada es negativa OOS y la extra de la combinación tampoco sobrevive. W5–W6 es OOS interno, no un holdout independiente (ya usado en selección previa). Sin re-simulación, sin HTTP al 8765, sin DB y sin H1.

Evidencia: `reports/autoloop/common_selection_is_oos_20261128.json` (SHA-256 `ee324f7b2c0565e9a5de6576fedc9edb5a900f071901e23c2a0e480642bb768c`); detalle en `reports/autoloop/COMMON_DRAG_LEVERS_20261128.md` §10–11.
