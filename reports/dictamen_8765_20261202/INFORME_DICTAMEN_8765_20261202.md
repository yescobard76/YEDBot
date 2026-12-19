# Dictamen 8765 — estado vivo, rentabilidad y mejoras

**Captura:** `2026-12-02T04:18:20Z` (`2026-12-01 22:18:20 -06`).
**Endpoint:** `http://127.0.0.1:8765`.
**Proceso:** PID **16016**.
**Configuración viva:** `profiles/live_8765/config.json`.
**Naturaleza:** diagnóstico y propuesta; no se modificó la configuración, no se tocó el proceso y no se enviaron órdenes.

**Veredicto en una frase:** el proceso está vivo, pero el motor está **detenido**; su P&L de **4.883,88 USD** es un replay paper con `signal_price`, no una cuenta viva. En la comparación con la misma lente `next_open`, la configuración manual da **1.481,62 USD** frente a **661,44** de la original (**+820,18**, +124,00 %), pero el IC95 % incluye cero (p=**0,7262**) y el ledger ejecutable se invierte a **-1.476,38 USD**. Por tanto, **no se demuestra que sea más rentable; con fills ejecutables es menos rentable**.

---

## 1. Qué se capturó y qué está pasando de verdad

### 1.1 Proceso, listener y cadena de configuración

La captura se hizo con `capture_20261202.py`, que solo ejecuta `GET` contra la API, lee archivos y abre SQLite en `mode=ro` y `query_only=ON`. El manifiesto está en `capture_manifest.json`; sus seis comprobaciones dan `true`.

| Elemento | Evidencia |
|---|---|
| Listener | `127.0.0.1:8765 LISTENING 16016` (`netstat_8765.txt`) |
| Proceso | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| PID / padre | **16016** / 8524 |
| Arranque | **2026-11-25 17:16:56 -06** (`CreationDate` 1795648616827) |
| Tarea programada | `YEDBot-8765`, estado **Ready** (3), acción `powershell.exe -File logs\start_8765_task.ps1` |
| Cadena | tarea → `start_8765_task.ps1` → `start_8765_task.cmd` → uvicorn |
| Perfil fijado por el lanzador | `YED_PROFILE_DIR=...\profiles\live_8765`, `YED_CONFIG_PATH=...\profiles\live_8765\config.json`, `YED_DB_PATH=...\profiles\live_8765\yedbot.db` |

La tarea figura **Ready**; el proceso HTTP sigue vivo. El estado de la tarea no demuestra por sí solo que el motor esté corriendo: el motor se lee en `/api/status`, y allí está detenido.

### 1.2 Estado que reporta la API

| Campo | Valor |
|---|---|
| `/api/health` | `status=ok`, versión 1.0.0 |
| `/api/status.status` | **`stopped`** |
| Modo | **`paper`** |
| Instrumento | MNQ; referencia NQ; comparación ES |
| Posición | **ninguna** (`position=null`; `orders=[]`) |
| Sesión que muestra | **2026-06-30** |
| Equity / P&L acumulado | **29.883,88 / 4.883,88 USD** |
| Drawdown máximo mostrado | **1.330,82 USD** (4,77 %) |
| Trades / win rate / PF | **72 / 47,22 % / 1,55** |
| Trades de hoy | 0 |
| Bloqueo | `"Motor detenido"` |
| Último trade | **2026-06-17 14:57 ET** (`exit_ts=1781722620`) |
| Evento final | `"Fin de los datos disponibles; motor detenido"` (2026-11-26 01:24 ET) |

La API y la DB coinciden: 72 trades, neto 4.883,88, fees 295,12, qty total 238, último `exit_ts` 1781722620; `engine_state.status=stopped`, `position=null`, equity 29.883,88, sesión 2026-06-30. El `experiment.paper` de la DB guarda `config_sha256=479d9e35…` y `sessions=362`.

**Lectura correcta:** el 8765 no está operando el mercado de diciembre de 2026. Terminó un replay sobre datos hasta el 30 de junio de 2026 y quedó detenido. El P&L que muestra es el resultado de ese replay, no un forward vivo.

### 1.3 Configuración efectiva y procedencia

`/api/config.settings` **coincide exactamente** con `profiles/live_8765/config.json` (misma estructura y valores; la comprobación `api_settings_equals_config_file` es `true`). El hash del archivo es **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; el hash canónico es **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`**, y es el mismo que guarda la DB en `experiment.paper`.

| Parámetro | Manual viva | Original establecida |
|---|---:|---:|
| Contratos máximos | **8** | 5 |
| Stop máximo | **300 ticks** | 200 ticks |
| Validez del setup | **210 min** | 150 min |
| Tolerancia de retest | **24 ticks** | 12 ticks |
| Referencia de entrada | **`or_retracement` 0,382** | `or_mid` (50 %) |
| Disparador | **`touch`** | `close` |
| Take profit | **2R** | 3R |
| Fill del harness | **`signal_price`** | `next_open` |
| Riesgo por trade | 1 % | 1 % |
| Trades/día | 3 | 3 |
| Capital inicial | 25.000 | 25.000 |
| Comisión | 0,62 USD/lado | 0,62 USD/lado |

El diff completo contra el lock original tiene **11 hojas cambiadas, 5 añadidas, 60 iguales y 0 ausentes**. Además de las anteriores, cambian el feed (`data/bars.csv` ajustado frente a `data/real/bars_mnq_nq_es_1m.csv` crudo en el lock) y la velocidad de replay; no afectan al contraste de estrategia pero sí a la procedencia.

**Artefacto de origen:** la configuración servida sale de `profiles/live_8765/config.json`, fijada por el lanzador de la tarea. No sale de `data/config.json` (hash `9bf4f9c7…`): ese archivo es la base del brazo original congelado, no la config viva.

### 1.4 Discrepancias y datos no observables

| Punto | Tratamiento |
|---|---|
| Variables de entorno del PID 16016 | Windows no las expone. La ruta se prueba por la tarea, el lanzador, la igualdad API/archivo y el hash canónico de la DB; **no** por lectura directa del entorno. |
| Momento exacto de carga de la config | El proceso arrancó a las 17:16:56 -06; el archivo tiene mtime **18:37:37 -06**; el log registra `PUT /api/config` 200 y `POST /api/bot/start` 200, pero **sin body ni timestamp**. No se puede afirmar la hora exacta de carga; sí que el estado actual API/archivo/DB coincide. |
| `/api/trades` sin periodo | Devuelve **0** porque filtra por el día actual; `?period=all&limit=100` devuelve **72**. No es una pérdida de datos. |
| `data/config.json` | No es la config viva. Se usa solo como base del brazo original congelado. |
| Feed del lock original | El lock declara `data/real/bars_mnq_nq_es_1m.csv` y `series_mode=raw`; el artefacto original congelado (`_fresh_original_1x.json`) se ejecutó con `data/config.json` (`data/bars.csv` ajustado) más el patch 5/200/150/12. Los parámetros de estrategia/riesgo coinciden, pero la procedencia del feed **no es idéntica**. Se usa el artefacto congelado porque es el original materializado; queda como límite. |
| Broker / cuenta viva | `live.broker=none`, `live.live_enabled=false`. No hay broker ni forward. |
| Reset de estadísticas | El log muestra `POST /api/stats/reset` seguido de `POST /api/bot/start`; la DB contiene 72 trades. Es consistente con un replay reiniciado, no con una sesión de mercado continua. |

### 1.5 Evidencia de la captura

| Archivo | Contenido | SHA-256 |
|---|---|---|
| `api_health.json` | health | `9edac19513988e44904c9ab3569a77cb91abb176fb8f5f69b51ffe03f74d2c5c` |
| `api_config.json` | settings efectivos | `0cdaf6940bbf66e2db83dddbc6fd7abeaea7b9c01f3d9330bad27d5313236490` |
| `api_status.json` | estado, sesión, posición, eventos | `7619ecccb65287867ae4b9639f3a6d6e05e27dfb3c26966ecf0e4c7b76f86656` |
| `api_stats.json` | 72 trades y métricas | `a1ba9a0834cc0fd3bcf7f58ac62c60e2d274ed6a36db724aab50a376493af242` |
| `api_trades_default.json` | 0 trades del día | `70804bbd372c676ef3c7c9864d611ccc68315fc217b126d7cffc5c283e37016b` |
| `api_trades_all.json` | 72 trades | `e98688c63a5e675a47f9e25195295080065d9066edf38b881806afe847559c21` |
| `process.json` | PID, comando, tarea | `d15fb490313f787324cc8c9fadda11efca6b5f79abf61ffc8087d0a26150783a` |
| `launcher_evidence.json` | variables del lanzador | `9d4e427be4170b27cbf96c13dc09ea07c752d49d8ab324e1f2c5e266d6a04ac4` |
| `netstat_8765.txt` | listener | `5021001f7bdc696fe980646f4ce8cc98121cb815444951060f15f37a75fb04c6` |
| `capture_manifest.json` | manifiesto y checks | ver `SHA256SUMS` |

Hashes de los artefactos de origen: config `1b981d24…d945f81c`; DB `4b56cb4e…dedab07a`; `data/bars.csv` `1cc455e9…f0af8a`; lock `55d89872…f353c`; original `c6092b31…08767b`.

---

## 2. Cómo se mide la rentabilidad

La comparación principal usa el **mismo dataset** (`data/bars.csv`, 362 sesiones, 2025-01-10 a 2026-06-30, W1–W6, sin holdout), el mismo capital inicial de 25.000 USD por ventana y la misma lente de fill **`next_open`** para ambos brazos. No se mezcla el P&L de la DB (`signal_price`, equity compuesto) con el backtest.

- **Brazo manual:** 72 trades generados con la config viva, repreciados a `next_open`.
- **Brazo original:** 38 trades del artefacto congelado `_fresh_original_1x.json`, config base `data/config.json` más patch 5 contratos/200 ticks/150 min/12 ticks, `or_mid`/`close`, TP 3R y `next_open`.
- **All-record:** techo teórico; impone fill en todas las señales.
- **Ejecutable:** solo cuenta el fill si el nivel de señal se tocó antes de la salida. Es la lente que decide.
- **Contabilidad del bot:** `signal_price` se usa solo para explicar el 4.883,88 del dashboard; no es una comparación válida.

La serie de la DB y el harness no son el mismo ledger: DB = 4.883,88 con 238 contratos; harness `signal_price` = 4.550,66 con 216 contratos. La diferencia **+333,22** es sizing/equity (22 contratos y 27,28 USD de fees extra), no fill.

---

## 3. Resultados

### 3.1 All-record `next_open` (misma muestra y misma lente)

| Brazo | Señales | Neto USD | Retorno 25k | PF | DD USD | DD % | Win rate | Expectancy | Fees | Riesgo medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Manual viva** | 72 | **1.481,62** | 5,93 % | **1,1691** | **2.054,46** | 7,78 % | **47,22 %** | **20,58** | 262,88 | **241,61** |
| **Original** | 38 | **661,44** | 2,65 % | 1,1328 | 1.967,82 | 7,14 % | 31,58 % | 17,41 | 178,56 | 212,29 |
| **Δ manual − original** | +34 | **+820,18** | +3,28 pp | **+0,0363** | **+86,64** | +0,64 pp | **+15,64 pp** | **+3,17** | +84,32 | +29,32 |

El manual gana **+124,00 %** sobre el neto original, pero con **86,64 USD más de drawdown**, **84,32 USD más de fees** y **29,32 USD más de riesgo medio**. Es un resultado con más tamaño y más actividad, no una ventaja gratuita.

### 3.2 Ledger ejecutable (solo fills que el nivel tocó)

| Brazo | Señales | Fills | Fill rate | Neto USD | Retorno 25k | PF | DD USD | Win rate | Expectancy | Fees | Riesgo medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Manual viva** | 72 | **63** | 87,50 % | **-806,24** | -3,22 % | **0,9080** | **2.676,36** | 39,68 % | **-12,80** | 218,24 | 221,17 |
| **Original** | 38 | **37** | 97,37 % | **+670,14** | 2,68 % | **1,1348** | 1.967,82 | 32,43 % | **18,11** | 172,36 | 194,29 |
| **Δ manual − original** | +34 | +26 | -9,87 pp | **-1.476,38** | -5,90 pp | **-0,2268** | **+708,54** | +7,25 pp | **-30,91** | +45,88 | +26,88 |

**9 de 72** señales manuales nunca fueron llenables antes de la salida; en la original, **1 de 38**. Las 9 no llenables aportan **+2.287,86** con `next_open` (9/9 take-profit); al quitarlas, el manual pasa de +1.481,62 a **-806,24**. En la original, 1 de 38 señales no es llenable y el brazo queda en +670,14.

**Conclusión del ledger ejecutable:** el punto estimado no solo deja de ser favorable; es **negativo**. La ventaja headline es, en gran parte, el precio de fill que el nivel nunca ofreció.

### 3.3 Robustez con costes 2×

| Coste 2× | Manual | Original | Δ |
|---|---:|---:|---:|
| All-record: neto / PF / DD | **1.014,74** / 1,1126 / **2.284,92** | **347,38** / 1,0667 / 2.064,14 | **+667,36** |
| Ejecutable: neto / PF / DD | **-1.192,48** / 0,8677 / **2.873,22** | **364,78** / 1,0703 / 2.064,14 | **-1.557,26** |

El 2× no rescata la ventaja: el delta all-record baja a +667,36 y el ejecutable sigue negativo; el DD manual supera 2.000 en ambos ledgers (2.284,92 y 2.873,22), mientras el original queda en 2.064,14.

### 3.4 Tamaño del efecto frente al ruido

| Contraste | Δ USD | SE | t | IC95 % | p bilateral | N80 sesiones | Potencia actual | ¿Superioridad? |
|---|---:|---:|---:|---|---:|---:|---:|---|
| **Manual − original, all-record** | **+820,18** | 2.330,05 | 0,352 | **[-3.660,63; +5.409,84]** | **0,7262** | **23.312** | **5,39 %** | **No** |
| Sensibilidad 362 sesiones | +820,18 | — | — | [-3.646,70; +5.451,06] | 0,7266 | — | — | No |
| **Manual − original, ejecutable** | **-1.476,38** | 2.165,27 | -0,682 | **[-5.693,71; +2.798,35]** | **0,4974** | n/a | n/a | No |
| **Efecto fill (`signal_price` − `next_open`)** | **+3.069,04** | — | — | **[+1.363,67; +4.883,31]** | **<0,0001** | — | — | **Sí, sesgo de medición** |

El delta all-record es **0,352 errores estándar**. El IC95 % va de -3.660 a +5.410: no distingue una pérdida relevante de una ganancia relevante. Para detectar 820 USD al 80 % harían falta **23.312 sesiones** (≈92,5 años a 252 sesiones/año); con 368 sesiones la potencia es **5,39 %**. El tamaño estandarizado es **d≈0,018**, trivial frente al ruido. En el ledger ejecutable el punto es negativo y el IC sigue cruzando cero.

---

## 4. De dónde sale el +820,18 y qué parte es configuración, mercado o periodo

### 4.1 Puente por `signal_id`

| Cohorte | n | Neto manual | Neto original | Δ manual − original |
|---|---:|---:|---:|---:|
| Señales comunes | **32** | **-661,56** | **+2.019,18** | **-2.680,74** |
| Solo manual | **40** | **+2.143,18** | — | +2.143,18 |
| Solo original (evitadas) | **6** | — | **-1.357,74** | +1.357,74 |
| **Total** | — | **1.481,62** | **661,44** | **+820,18** |

Identidad: `-2.680,74 + 2.143,18 + 1.357,74 = +820,18`.

El manual **no gana en las 32 señales que ambos toman**: pierde 2.680,74. Gana por **cobertura/frecuencia**: 40 señales que la original no toma aportan +2.143,18, y evita 6 que la original pierde (-1.357,74). Eso es **selección in-sample**, no una ventaja causal de gestión.

### 4.2 El fill que no existe y el sizing

| Concepto | Valor |
|---|---:|
| Neto con `signal_price` (harness) | **4.550,66** |
| Neto con `next_open` | **1.481,62** |
| **Efecto fill** | **+3.069,04** |
| Por trade | +42,63 |
| Operaciones que empeoran al repreciar | **53/72** |
| Operaciones que mejoran | 19/72 |
| Bootstrap del efecto fill | IC [+1.363,67; +4.883,31], p<0,0001 |

El efecto fill **no es una casualidad muestral**: es una desviación sistemática de medición y no se puede cobrar. La DB (4.883,88) añade además **+333,22** por sizing/equity sobre el harness `signal_price` (238 vs 216 contratos), no por fill.

El puente aparente del dashboard es:

`4.883,88 − 661,44 = +4.222,44 = fill +3.069,04 (72,68 %) + sizing +333,22 (7,89 %) + config/selección +820,18 (19,42 %)`.

Es una **identidad contable**, no una atribución causal. El 80,57 % del “extra” del dashboard viene de fill y sizing, no de la estrategia.

### 4.3 Ventanas: el periodo pesa

| Ventana | Manual | Original | Δ |
|---|---:|---:|---:|
| W1 (2025-01-10 a 2025-03-31) | +359,88 | +364,82 | -4,94 |
| W2 (2025-04-01 a 2025-06-30) | +71,48 | +268,40 | -196,92 |
| W3 (2025-07-01 a 2025-09-30) | -883,72 | -110,46 | -773,26 |
| W4 (2025-10-01 a 2025-12-31) | **+2.601,98** | **+2.034,12** | **+567,86** |
| W5 (2026-01-02 a 2026-03-31) | -376,06 | -1.036,52 | +660,46 |
| W6 (2026-04-01 a 2026-06-30) | -291,94 | -858,92 | +566,98 |
| **Total** | **1.481,62** | **661,44** | **+820,18** |

W4 aporta **2.601,98 = 175,62 %** del neto manual (y **307,53 %** del original); el delta de W4 es **567,86 = 69,24 %** del delta total. Sin W4, el manual queda en **-1.120,36** y el original en **-1.372,68**: el delta se reduce a **+252,32**. El manual tiene neto positivo en W1, W2 y W4 (3/6 ventanas); **solo bate a la original en W4, W5 y W6** (3/6), y pierde W1, W2 y W3.

### 4.4 Separación razonada

- **Mercado:** no hay un mercado distinto. Ambos brazos usan la misma serie, las mismas 362 sesiones y el mismo capital. El “efecto mercado” no se puede invocar para explicar el delta: está controlado por diseño.
- **Periodo:** sí hay dependencia de régimen. W4 concentra el 69,24 % del delta y el 175,62 % del neto manual; al excluirla, la ventaja cae a +252,32. W5/W6 también explican parte del resultado: el manual pierde menos que la original en ambas. No es una ventaja estable a lo largo de las seis ventanas.
- **Configuración:** el 100 % del delta contable es atribuible a las diferencias de configuración/selección, porque las fechas son las mismas. Pero **no es un 100 % de “mejor gestión”**: en las 32 señales comunes el manual pierde 2.680,74; la ganancia viene de 40 señales extra y de evitar 6 malas. Es cobertura/selección in-sample, no una regla causal.
- **Medición:** el fill aporta +3.069,04 de forma sistemática (53/72 operaciones empeoran al repreciar). Es un sesgo del harness, no alpha. El sizing compuesto añade +333,22 en la DB. Ninguno de los dos es rentabilidad cobrable.
- **Inferencia:** con p=0,7262, IC que cruza cero y potencia 5,39 %, la muestra **no permite afirmar** que la configuración manual sea superior. El único efecto estadísticamente distinguible es el fill, y su dirección es “el número estaba inflado”.

---

## 5. Veredicto

**La configuración manual no es demostrablemente más rentable que la original.**

- En el techo all-record con `next_open` gana **+820,18 USD** (+124,00 %), pero la diferencia es estadísticamente indistinguible de cero (p=0,7262; IC95 % [-3.660,63; +5.409,84]; N80 23.312 sesiones) y empeora el DD (+86,64), las fees (+84,32) y el riesgo medio (+29,32).
- En el ledger ejecutable **pierde -1.476,38 USD**, con PF 0,9080 frente a 1,1348 y **708,54 USD más de DD**. Nueve señales manuales nunca fueron llenables y explican +2.287,86 del techo.
- El resultado del dashboard (**4.883,88**) no es comparable: incluye **+3.069,04** de fill irreal y **+333,22** de sizing; el resto es el +820,18 condicionado al periodo.
- La ventaja agregada es **cobertura/selección in-sample** (+3.500,92), no mejor ejecución en las señales comunes (donde pierde -2.680,74), y se concentra en W4 (69,24 % del delta). Sin W4, solo quedan +252,32.

En términos de decisión: **no promover la config manual como “más rentable”; si se opera con fills realistas, la evidencia disponible la sitúa por debajo de la original.**

---

## 6. Mejoras ordenadas por impacto en rentabilidad

La prioridad es rentabilidad, no elegancia del verificador. Aun así, la primera acción es dejar de medir con un fill que no existe; sin eso, cualquier mejora parece unos 3.000 USD mejor de lo que es.

| # | Medida | Cambio exacto | Evidencia medida | Coste / riesgo | Decisión |
|---:|---|---|---|---|---|
| **0** | **Medir con fill ejecutable** | `execution.fill_model: signal_price → next_open`; reportar ledger ejecutable | El fill infla **+3.069,04** (53/72 empeoran; p<0,0001); el ejecutable manual es **-806,24**, no +1.481,62 | Coste cero de estrategia; riesgo: ninguno, solo cambia la medición | **Prerrequisito inmediato; no es una mejora de edge** |
| **1** | **`retr30`** | `strategy.or_retracement_pct: 0,382 → 0,30`; nada más | All-record **4.291,10** (**+2.809,48**), PF 1,67, DD **1.683,42** (-371,04); ejecutable **+4.007,20** (64 fills; neto implícito 3.200,96); OOS ejecutable **+2.065,88**; p all **0,1396**; p ejecutable nominal 0,0402; **p familiar 0,6428**; W4 **83,56 %** del neto | Un parámetro; risk de overfit alto; W4 domina; no deployment-ready | **Centro de la vecindad, no el máximo; lock de referencia, no el A/B primario (§6.1)** |
| **2** | **Sizing fijo 250 USD / cap 2** | `qty=max(1,min(2,floor(250/risk_per_contract)))`; no cambia entrada/salida/fill | All-record **1.915,32** (**+433,70**), PF 1,32, DD **1.415,76** (-638,70); ejecutable **200,64** (**+1.006,88**), DD **1.580,16** (-1.096,20); p **0,4846** | Cambio de sizing, no de edge; recorta la cola y el riesgo medio de 241,61 a 150,18; lock existente sin ejecutar | **Segunda, como overlay de riesgo/DD** |
| **3** | **`excl_1130`** | `risk.entry_exclusion_start=11:30`, `end=12:30`; nada más | All-record **2.862,74** (**+1.381,12**), PF 1,74, DD **811,48** (-1.242,98), p **0,4268**; ejecutable **no medido** | Quita 28 de 72 operaciones; no es trial independiente viable | **Solo overlay de DD dentro del trial de `retr33`/`retr34`** |
| **4** | **`tp30`** | `strategy.tp_rr: 2,0 → 3,0` | All-record **3.518,16** (**+2.036,54**), pero ejecutable **+645,62** y **OOS -1.130,34**; p 0,0998 | La ventaja se cae al ejecutable; OOS negativo | **No priorizar; solo contraste si la vecindad `retr33`/`retr34` falla** |
| **5** | **`mc5`** | `risk.max_contracts: 8 → 5` | All-record 1.500,24 (**+18,62**), DD 1.993,78 (-60,68), p 0,8804 | No aporta neto; solo recorta cola | **No tocar** |

### 6.1 Vecindad 0,28–0,34: 0,30 no es el máximo

La tabla anterior conserva `retr30` porque es el punto ya pre-registrado, no porque 0,30 sea el óptimo. La rejilla de 0,28 a 0,34 en pasos de 0,01 —7 puntos, mismas 362 sesiones, mismo `next_open`, coste 1× y 2×— muestra un escalón entre 0,30 y 0,31, un máximo puntual en **0,33** y un **0,34** que cede 161,30 USD de neto a 1× (283,08 a 2×) pero depende mucho menos de W4. Fuente: `retr_neighborhood_20261202.json` (hash en §7.3).

**Tabla única: siete puntos, 1× y 2× (all-record, `next_open`)**

| Retroceso | Trades | Neto 1× | Neto 2× | ex-W4 1× | ex-W4 2× | W4 % neto 1× | W4 % neto 2× | OOS 1× | OOS 2× |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **0,28** | 68 | 3.521,18 | 3.218,86 | -88,34 | -335,18 | 102,51 % | 110,41 % | +141,46 | +95,92 |
| **0,29** | 67 | 4.185,24 | 3.869,98 | +533,22 | +273,44 | 87,26 % | 92,93 % | +779,72 | +731,44 |
| **0,30** | 68 | 4.291,10 | 3.951,70 | +705,32 | +423,14 | 83,56 % | 89,29 % | +610,04 | +546,58 |
| **0,31** | 71 | 5.910,48 | 5.541,46 | +1.859,68 | +1.553,36 | 68,54 % | 71,97 % | +484,30 | +418,60 |
| **0,32** | 74 | 6.168,82 | 5.777,64 | +2.069,02 | +1.740,54 | 66,46 % | 69,87 % | +77,80 | +11,60 |
| **0,33** | 72 | 6.429,92 | 6.146,82 | +2.292,08 | +2.080,64 | 64,35 % | 66,15 % | +509,28 | +447,06 |
| **0,34** | 73 | 6.268,62 | 5.863,74 | +2.803,34 | +2.456,18 | 55,28 % | 58,11 % | +543,30 | +476,10 |

**Soporte de riesgo y significación (misma corrida)**

| Retroceso | PF 1× / 2× | DD 1× / 2× | p nominal 1× / 2× | IC95 % Δ 1× | IC95 % Δ 2× |
|---:|---|---|---|---|---|
| **0,28** | 1,60 / 1,54 | 1.825,84 / 1.910,18 | 0,3156 / 0,2734 | [-2.072,30; +6.031,51] | [-1.879,15; +6.168,72] |
| **0,29** | 1,71 / 1,64 | 1.829,92 / 1.917,12 | 0,1624 / 0,1348 | [-1.171,79; +6.498,22] | [-972,74; +6.614,08] |
| **0,30** | 1,67 / 1,60 | 1.683,42 / 1.750,84 | 0,1396 / 0,1166 | [-962,15; +6.526,19] | [-798,11; +6.645,80] |
| **0,31** | 1,89 / 1,81 | 1.432,68 / 1.504,28 | 0,0028 / 0,0018 | [+1.396,35; +7.637,43] | [+1.535,72; +7.690,69] |
| **0,32** | 1,90 / 1,82 | 1.435,18 / 1.506,78 | 0,0004 / <0,0001 | [+2.032,10; +7.608,59] | [+2.150,97; +7.660,26] |
| **0,33** | 1,96 / 1,91 | 1.438,12 / 1.384,76 | 0,0002 / 0,0002 | [+1.946,41; +8.144,61] | [+2.185,22; +8.250,66] |
| **0,34** | 1,98 / 1,89 | 1.516,40 / 1.589,80 | 0,0004 / 0,0002 | [+1.780,86; +8.133,55] | [+1.851,64; +8.188,47] |

**Lectura**

- **0,30 no es el máximo.** 0,30 queda en 4.291,10 (1×) / 3.951,70 (2×), por detrás de 0,31–0,34 en los dos regímenes.
- **0,33 es el máximo puntual en 1× y 2×.** 6.429,92 / 6.146,82, por delante de 0,34 (6.268,62 / 5.863,74) y de 0,30 (4.291,10 / 3.951,70). Frente a 0,30, el delta es +2.138,82 (1×) y +2.195,12 (2×).
- **0,34 es el preferido por robustez, no por neto.** Mayor neto ex-W4 (2.803,34 / 2.456,18; +511,26 / +375,54 sobre 0,33), menor peso de W4 (55,28 % / 58,11 % del neto frente a 64,35 % / 66,15 % de 0,33 y 83,56 % / 89,29 % de 0,30) y OOS ligeramente superior (543,30 / 476,10 frente a 509,28 / 447,06). Cuesta más drawdown: 1.516,40 / 1.589,80 frente a 1.438,12 / 1.384,76 de 0,33 (+78,28 / +205,04); su PF solo gana a 1× (1,98 vs 1,96; a 2× 1,89 vs 1,91).
- **El peor ex-W4 es 0,28** (-88,34 / -335,18), no 0,29. El mejor OOS es 0,29 (779,72 / 731,44), pero su ex-W4 (+533,22 / +273,44) queda muy por debajo de 0,34: **el mejor OOS no coincide con el mejor ex-W4**.
- **Los 161,30 USD extra de 0,33 sobre 0,34 se componen de +672,56 en W4 y -511,26 fuera de W4** (a 2×: +658,62 y -375,54). El vecindario no es liso: 0,32 se despeña en OOS a 77,80 (1×) y 11,60 (2×), mientras 0,31 y 0,33 se recuperan. Elegir 0,33 sobre 0,34 compra neto con dependencia de W4, no una meseta estable.
- **Cautela OOS.** W5+W6 son 12–14 operaciones ya usadas para seleccionar: **no son un holdout limpio**. Los p 0,0002–0,0028 son nominales y no corrigen el escaneo de 7 umbrales; Bonferroni ×7 deja 0,33 en 0,0014 y 0,34 en 0,0028 (1×), pero es una cota conservadora que tampoco arregla la reutilización del OOS.
- **Falta el ledger ejecutable.** La rejilla no repite el audit de fills de `reprice_20261201`; el delta ejecutable de 0,33 y 0,34 **no está medido**. Antes de un A/B hay que repreciar sus fills con el mismo haircut que se aplicó a `retr30`.

**Recomendación actualizada.** **0,30 no es el máximo.** **0,33 es el máximo puntual en 1× y 2×** (6.429,92 / 6.146,82). **0,34 es el preferido por robustez**: mejor ex-W4 (2.803,34 / 2.456,18), menor concentración en W4 (55,28 % / 58,11 % del neto), OOS ligeramente superior (543,30 / 476,10) y mayor DD (1.516,40 / 1.589,80). Se lleva 0,33 como contraste de máximo puntual en el mismo A/B pre-registrado; `retr30` queda como lock de referencia, no como óptimo. No se adopta ningún valor: siguen sin forward y sin corrección familiar limpia, y la config del 8765 no se toca.

**Por qué el sizing va segundo:** no mejora el edge, pero es la única palanca, además de la vecindad `retr33`/`retr34`, con **neto y DD mejores en el ledger ejecutable** (+1.006,88 y -1.096,20). Su p 0,4846 impide llamarlo mejora demostrada.

**Por qué `tp30` no va segundo:** su +2.036,54 all-record se queda en +645,62 ejecutable y su OOS es **-1.130,34**. La mayor parte de su ventaja también era fill.

**Cómo se validaría, sin promoción automática:**

- `retr33` / `retr34`: primero repreciar fills con el audit de `reprice_20261201` (el delta ejecutable no está medido). Después, A/B 1×/2×, `next_open`, misma serie y ventanas; 742 sesiones o forward; N80 667 ejecutable; exigir Δ neto ejecutable >0, p<0,05 con corrección familiar, IC95 % inferior >0, DD≤2.000, W4≤70 % del neto, 5/6 ventanas y OOS>0. **0,34 primario por robustez; 0,33 contraste de máximo.** Parar si Δ≤0, p≥0,05, IC cruza cero, DD>2.000 o W4>70 %.
- `retr30`: no gasta forward propio; queda como referencia pre-registrada y centro de la vecindad.
- Sizing fijo: usar el lock existente `pre_registro_ab_sizing_fijo_250_cap2_20261202` (sigue `ab_executed=false`, `can_execute=false`): forward 20–30 señales/6 meses; +300 USD vs `next_open`, PF≥1,25, DD≤1.800, IC90 pareado>0; matar si no cumple o si se concentra en W4/top-3>80 %.
- `excl_1130`: solo overlay dentro del trial de `retr33`/`retr34`; DD<1.000, Δ neto>0, OOS>0.
- `tp30`: sin trial propio mientras la vecindad `retr33`/`retr34` siga viva; exigir ejecutable>0, OOS>0, DD<2.000 y p<0,05.

**No se aplica nada en el 8765.** No se reinició, no se paró, no se reconfiguró y no se enviaron órdenes. Cualquier promoción requiere autorización explícita y un forward pre-registrado; este informe no la autoriza.

---

## 7. Reproducibilidad

### 7.1 Comandos

```bash
cd /ruta/al/repo/YEDBot

# 1) Captura read-only del 8765 (requiere el proceso vivo)
PYTHONDONTWRITEBYTECODE=1 python reports/dictamen_8765_20261202/capture_20261202.py

# 2) Verificación sin HTTP: recarga captura, DB mode=ro y ledgers congelados
PYTHONDONTWRITEBYTECODE=1 python reports/dictamen_8765_20261202/verify_20261202.py

# 3) Vecindad 0,28–0,34 (read-only; ~27 min, 16 variantes)
PYTHONDONTWRITEBYTECODE=1 python reports/dictamen_8765_20261202/retr_neighborhood_20261202.py

# 4) Tabla markdown desde el JSON (valida los controles)
PYTHONDONTWRITEBYTECODE=1 python reports/dictamen_8765_20261202/table_neighborhood_20261202.py

# 5) Coherencia §6.1 ↔ JSON congelado (falla si una edición manual desincroniza cifras)
PYTHONDONTWRITEBYTECODE=1 python reports/dictamen_8765_20261202/check_table_20261202.py

# 6) Integridad de esta captura congelada
#    (si se repiten 1/3, la evidencia lleva timestamps nuevos: regenerar SHA256SUMS)
sha256sum -c reports/dictamen_8765_20261202/SHA256SUMS

# 7) HEAD esperado
git rev-parse HEAD   # 58beff9
```

`capture_20261202.py` solo hace `GET` y abre la DB en `mode=ro`; escribe únicamente los archivos de evidencia de este directorio. `verify_20261202.py` no hace HTTP, no ejecuta el motor y solo escribe `verification_20261202.json`. Los hashes de `SHA256SUMS` son los de esta captura congelada; una recaptura cambia los timestamps y exige regenerarlos, pero los valores verificados deben ser los mismos.

**Nota sobre `SHA256SUMS`.** El manifiesto fija la captura (`2026-12-02T04:18:20Z`) y las versiones del informe y de los dos scripts de vecindad anteriores a la revisión de §6.1. Por eso `sha256sum -c` devuelve `INFORME_DICTAMEN_8765_20261202.md: FAILED`: el informe se revisó después (tabla única de siete puntos, comprobador §6.1 y esta nota) y su hash ya no coincide con el congelado. Las entradas de `retr_neighborhood_20261202.py` y `table_neighborhood_20261202.py` también aparecen `FAILED` por el refactor posterior; las otras 15 entradas, incluido `retr_neighborhood_20261202.json` (`f5346857…`), siguen en `OK`. No es corrupción ni un fallo de la captura: el manifiesto se deja intacto a propósito para preservar la trazabilidad, y regenerarlo convertiría esta revisión en una captura nueva. El JSON de vecindad no se toca.

### 7.2 Qué se recalcula y qué no

- **Se recalcula:** neto y fees del ledger manual desde `reprice_20261201.json`; neto original desde `_fresh_original_1x.json`; ledger ejecutable desde los `signal_id` no llenables; puente de señales; ventanas; puente live; métricas del ranking.
- **No se reejecuta:** el motor ni el replay. Los ledgers son los congelados del 2026-11-29/12-01; el original es un artefacto congelado, no una cuenta viva. Reconstruir los ledgers exige los runners de `reports/reprice_fill_audit_20261201/` y `reports/cierre_mision_8765_20261129/`, que no se ejecutaron para los ledgers de este dictamen. La única re-simulación nueva es la vecindad §6.1 (`retr_neighborhood_20261202.py`), que corre el harness sobre las mismas 362 sesiones y no toca el motor del 8765.
- **No se usa holdout:** W1–W6 ya se usaron para seleccionar; no hay forward.

### 7.3 Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/reprice_fill_audit_20261201/reprice_20261201.json` | `10874d47ab8e0c586042930d77507a3264e3f4633fb17fc96086dc2cf5a746e7` |
| `reports/reprice_fill_audit_20261201/fill_audit_haircuts_20261201.json` | `62c0ab86d2725d6159d8c4cca652c40aa2bdc7c6c82564674517f6392a69bb3a` |
| `reports/cierre_mision_8765_20261202/comparison_8765_20261202.json` | `12228967b92c39c5ca98c5e76fd1e6523f063137d25b382d659656c7492ce716` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/dictamen_8765_20261202/retr_neighborhood_20261202.json` | `f5346857575acf3d1a08747b67a7a9e7d62fe9749cfab53c96d7006a4df07cc6` |
| `logs/start_8765_task.ps1` | `30d147594ffc39df6d264fa49462aa0b09c4e885b9a569f9ebb3bd01db73482c` |
| `logs/start_8765_task.cmd` | `518b41fc056623a4b95ddff6af5ee0cd5c3f43888bfc11ea75ae37ac97c4f90a` |

El detalle de la captura y de la verificación está en `capture_manifest.json` y `verification_20261202.json`; los hashes de los entregables están en `SHA256SUMS`.

---

## 8. Límites y controles de no mutación

1. **No es causal:** la manual cambia 16 hojas a la vez (fill, tamaño, stop, TP, entrada, validez, retest y feed). El delta no se puede atribuir a una sola palanca.
2. **Selección:** el ledger ejecutable excluye 9 señales manuales nunca llenables; es una muestra condicionada, no un backtest exento de sesgo.
3. **In-sample:** W1–W6 ya se usaron para seleccionar; W5–W6 no es un holdout virgen. No hay forward ejecutado.
4. **Multiplicidad:** `retr30` tiene p nominal 0,0402 en ejecutable, pero p familiar 0,6428; no sobrevive a la corrección familiar. El scan de 7 umbrales añade otra capa: sus p 0,0002–0,0028 son nominales y el OOS W5+W6 ya estaba usado. Bonferroni ×7 deja 0,33 en 0,0014, pero es una cota conservadora que no arregla la reutilización del holdout.
5. **Original:** es un backtest local, no una cuenta viva; no se reejecutó con el haircut all-in. El coste all-in de 515,50 es del manual.
6. **Sizing fijo ejecutable:** es aritmética sobre el audit de fills, no un ledger del motor; el 1.915,32 oficial es all-record y conserva los 9 no-fills.
7. **DB paper:** no hay broker; `signal_price` no es un fill real. El 4.883,88 del dashboard no es una cuenta cobrable.
8. **Potencia:** N80 y potencia usan la SE del bootstrap y una aproximación normal; son orientativos, no garantías. El bootstrap percentil no es un test exacto.
9. **Entorno:** `YED_PROFILE_DIR` no se pudo leer del proceso; la identidad se prueba por la tarea, el lanzador, API == archivo y el hash de `experiment.paper`.
10. **Sesiones:** el bootstrap del cierre usa 368 sesiones de la serie roll-adjusted y la sensibilidad de 362 de `data/bars.csv`; los puntos coinciden y los p/IC difieren en la tercera/decimal. Se reportan ambos, no se mezclan.

**Controles ejecutados:** solo `GET` al 8765 (6 peticiones), 0 órdenes, config y DB solo lectura, SQLite `mode=ro` + `query_only=ON`, motor no ejecutado, holdout no usado, proceso no reiniciado/parado, sin commit. Los hashes de config (`1b981d24…`), DB (`4b56cb4e…`) y `data/bars.csv` (`1cc455e9…`) son idénticos antes y después. El working tree ya tenía `M profiles/live_8765/config.json` antes de este trabajo; el archivo no cambió durante la captura. **No se modificó la configuración ni el bot en marcha.**
