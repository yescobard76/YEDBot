> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Informe final — configuración manual del 8765, rentabilidad y mejoras

> **Documento histórico.** Ya no es el entregable final: la fuente canónica vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md`. Se conserva por trazabilidad; la decisión vigente está en ese cierre.

**Fecha original:** 2026-11-25; **edición de consolidación:** 2026-11-26.  
**Alcance:** W1–W6, 362 sesiones, `2025-01-10 → 2026-06-30`, `data/bars.csv` `1cc455e9…af8a`.  
**Holdout:** H1 `2026-07-01 → 2026-10-30` **no leído, no ejecutado, no usado para elegir nada**.  
**8765:** reobservado de nuevo en solo lectura para esta edición: listener PID **16016** en `127.0.0.1:8765`, sin arrancar, parar, reiniciar ni modificar.  
**Commit:** ninguno. HEAD actual `146d99b`; no se creó commit en este turno.  
**Estructura:** primera pasada §0–§6; segunda pasada §7–§11; cierre único §12; §12.1 contiene la sensibilidad corregida del bootstrap y §12.4 el edge vs. sobreajuste con la retirada de las ventanas.  
**Lectura recomendada:** §1.0 es la única foto de la config viva y la única tabla de referencia viva vs original; §9.5.1 es el veredicto de selección (**0/2, H1 sellado**); §12 es la única lista final de mejoras y la decisión; §12.4 explica por qué las tres ventanas horarias quedan retiradas. Las cifras de significación del delta usan el bootstrap corregido de `reports/autoloop/bootstrap_block_sensitivity_20261126.json`; el antiguo `p=0,1966` queda solo como traza del cálculo heredado de 380 sesiones (x2/B20 corregido = **0,2080**). Las secciones históricas están marcadas y no son recomendaciones.

---

## 0. Resumen ejecutivo

1. **Estado actual (2026-11-26T02:54:08Z):** el 8765 **sí atiende**. Hay listener `127.0.0.1:8765` PID **16016** (`python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info`), `/api/health` responde `ok`, `mode=paper`, `live_enabled=false`. La API sirve **`8/300/210/24`**, TP **2,0**, `entry_reference=or_retracement`, `entry_trigger=touch`, `fill_model=signal_price`, sin exclusiones horarias. `profiles/live_8765/config.json` tiene hash **`1b981d…`**; `data/config.json` sigue siendo **`9bf4f9c7…e29479f`** (`10/300`, TP 3, `or_mid`/`close`, `next_open`) y **no es la config viva**. La foto histórica sin listener de 2026-11-25 se conserva en §1.1–1.4, §7.1–7.5 y §11.1; no describe el estado actual.
2. **Histórico (base 10/300, no la viva):** **`excl_1200_1400` reproduce exactamente** 46 ops / +3.500,94 / PF 1,65 / DD 1.835,30 (match 4/4, `delta_net=0,00`, EXIT=0). Frente a la original `5/200/150/12`: **+2.839,50 USD (+429,3 %)**, PF **+0,52**, DD **−132,52**, RDD **+1,5715**. Pero **+1.361,50 de ese delta es la config manual, no la exclusión**; la exclusión aporta **+1.478,00** frente a la manual.
3. **Histórico (base 10/300, no la viva):** **la mejora de la exclusión no es un edge distribuido:** el **99,6 %** de su delta sale de evitar las pérdidas de **W5+W6** (+1.472,16); W1 pierde **−506,18** y W2 **−61,20**. El PF agregado 1,65 se apoya en W4 (PF 10,44, 9 ops) y W1 (PF 3,54, 11 ops). Sin W4 el neto cae a 815,26; sin W1 y W4 es **−1.413,90**.
4. **Caveat histórico y corrección del bootstrap:** todo es in-sample y sin forward. El coste x2 **ya está calculado** (anexo C): la exclusión a 2x da 3.186,38 con Δ +1.749,50, pero el delta **no es significativo**. Con el bootstrap corregido (exactamente 362 sesiones por réplica, bloque 20): x1 p **0,2794**, IC [−1.275,88; +4.157,26]; x2 p **0,2080**, IC [−993,33; +4.460,26]. La sensibilidad 10/20/40 da en x2 0,2494 / 0,2080 / **0,1802**; el mínimo probado sigue muy por encima de 0,05 y todos los IC contienen cero. Solo **26 de las 362 sesiones** tienen delta distinto de cero. El antiguo **0,1966** usaba 380 sesiones por réplica y no es la cifra vigente. El DD 1.835,30 < 2.000 cumple PM5 con holgura; no se promueve.
5. **Propuestas históricas, no adoptables (anexo C):** las tres candidatas **reproducen sus cifras al céntimo**. Al doblar costes (comisión 1,24/lado y slippage 2 ticks) **los tres deltas crecen** —`excl_1200_1400` +1.478,00 → +1.749,50; `min_stop_or_ratio=0,25` +1.786,66 → +2.193,32; `excl_1130_1230` +1.317,96 → +1.554,90— y los p corregidos son (0,2794 → **0,2080**; 0,3324 → 0,2388; 0,4142 → 0,3364); el **0,1966** heredado de 380 sesiones queda sustituido por **0,2080** y no se usa en las tablas; **ninguno de los seis intervalos excluye el cero**. `excl_1130_1330` queda **descartada** por concentración (LOO −316,26). **Ninguna se promueve**, ni a 1x ni a 2x: el resultado de coste refuerza esa conclusión. La corrida de normalización `5/300/210/24` (§9.8) muestra además que la ventaja de la manual sobre 5 contratos es **tamaño** (+479,52), no edge, y que esa variante queda **dominada por P1**. El análisis intradía de §9.7 cierra el caso: el delta de las ventanas es **un solo bloque de 9 operaciones (12:00–12:30 ET, 9/9 stops)** y cambia de signo al desplazar la ventana 30 min, así que **las tres ventanas se retiran de la lista de propuestas y se descartan por sobreajuste**. La mejor situada por p y LOO sigue siendo `excl_1200_1400`, sin significación, pero **no se gasta forward dedicado**: solo se deja como diagnóstico la franja de 12:00–12:30, sin validarla ni llevarla. **P1 —que no era una propuesta de rentabilidad sino de presupuesto de riesgo— domina a la manual y a `5/300` en neto, DD y RDD a 2x, pero es gated/no adoptable:** su DD a 2x (2.044,14) incumple PM5 por 44,14. **§9.5.1 deja 0/2; H1 no se gasta y ninguna de estas variantes es adoptable.**
6. **Verificación histórica (§11, corrida propia 2026-11-25 22:57–23:08 UTC).** En esa foto no había listener en el 8765; la manual y la original se re-simularon sobre las mismas 362 sesiones con los mismos costes. El estado actual (con listener y config viva 8/300) está en §1.0. A 1x: manual **72 ops / 2.022,94 / PF 1,22 / DD 2.891,66**; original **38 / 661,44 / 1,13 / DD 1.967,82**. A 2x: manual **1.436,88 / DD 3.023,82**; original **347,38 / DD 2.064,14**. El +1.361,50 de neto de la manual **no es significativo** (p 0,473; IC95 [−5.361,29; +2.162,64]; LOO −2.339,26) y su DD **incumple PM5 en ambos regímenes**; con coste estresado tampoco la original cumple. La ventaja de la manual es frecuencia y tamaño, no calidad.
7. **Segunda pasada (§7–§11).** Añade la verificación a nivel de proceso, el repaso de los seis vídeos, la descomposición intradía/placebo, la normalización `5/300`, P1 a 2× y la reproducción manual vs original. **No cambia la foto viva:** §1.0 sigue siendo la referencia y §9.5.1 deja **0/2**. Los cierres de §6 y §10 son **parciales**; el cierre único es **§12**.

---

## 1. Estado del bot en el puerto 8765 ahora

### 1.0 Estado observado ahora (2026-11-26T02:54:08Z, solo lectura)

**Proceso y origen de la config.** Listener `127.0.0.1:8765`, PID **16016**, argumentos `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info`; `/api/health` devuelve `{"status":"ok"}` y `/api/status` confirma `mode=paper`. La configuración servida por `/api/config` coincide con `profiles/live_8765/config.json` (**hash de archivo `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**); no coincide con `data/config.json` (`9bf4f9c7…e29479f`). El proceso no se tocó: solo se hicieron peticiones HTTP de lectura y se leyó el fichero.

**Respuesta directa:** la config manual viva es **`8/300/210/24`**, TP **2,0 R**, `entry_reference=or_retracement`, `entry_trigger=touch`, `fill_model=signal_price`, `min_stop_or_ratio=0,00`, sin exclusiones, comisión **0,62/lado** y slippage **1 tick**, en `paper`. **No es `data/config.json`** (`10/300`, TP 3, `or_mid`/`close`, `next_open`).

| Parámetro vivo | Valor observado |
|---|---|
| Modo / live / broker | `paper` / `live_enabled=false` / `none` |
| Instrumento / referencia / comparación | **MNQ** / **NQ** / **ES** |
| Sesión / ORB | **09:00–15:30 ET** / **09:00–10:00 ET**; cierre **15:55**; `America/New_York` |
| Contratos / SL máximo | **8** / **300 ticks** |
| Validez / retest | **210 min** / **24 ticks** |
| TP / entrada / trigger | **2,0 R** / `or_retracement` / `touch` |
| `min_stop_or_ratio` | `0,00` |
| Límites | 3 trades/día; 1 posición concurrente; pérdida diaria 3 % |
| Exclusiones horarias | `entry_exclusion_start=""`, `entry_exclusion_end=""` |
| Comisión / slippage | **0,62/lado** / **1 tick** |
| Fill / feed | `signal_price` / CSV `data/bars.csv`, `replay_speed=8`, `loop_sessions=true` |

**Rentabilidad viva vs original establecida.** La valoración usa el artefacto ya existente `reports/autoloop/live_manual_vs_original_20261126.json` (misma config viva `1b981d…`, mismo `data/bars.csv`, W1–W6, 362 sesiones, 492,2 s, `holdout_used=false`). Coste uniforme **0,62/lado + 1 tick**; la columna `Fill` distingue el supuesto de ejecución. Los **deltas son de cada fila frente a la original**, no entre las dos filas vivas.

| Config | Fill | Ops | Neto | Expectativa | PF | DD | Δ ops | Δ neto | Δ PF | Δ DD | Fees |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, TP 3, `or_mid`/`close` | `next_open` | 38 | 661,44 | 17,41 | 1,13 | 1.967,82 | — | — | — | — | 178,56 |
| **Manual viva `8/300/210/24`, TP 2, `or_retracement`/`touch`** | **`signal_price`** | 72 | **4.550,66** | **63,20** | **1,58** | **1.330,82** | **+34** | **+3.889,22** | **+0,45** | **−637,00** | 267,84 |
| Manual viva, mismo fill comparable | `next_open` | 72 | **1.481,62** | **20,58** | **1,17** | **2.054,46** | **+34** | **+820,18** | **+0,04** | **+86,64** | 262,88 |

La fila `signal_price` **no es una comparación limpia**: el cambio de fill aporta **+3.069,04** de neto y **−723,64** de DD frente a `next_open`; el resto del delta mezcla varios parámetros. La fila `next_open` es la comparable con la original: **+820,18 de neto, PF +0,04, DD +86,64 peor**; no es significativa (p 0,501, sensibilidad por ventana de 6 bloques en `logs/current_next_open_significance_20261126.json`; no es bootstrap por sesión) y el DD incumple PM5. La config viva **no está medida a coste 2×** en este artefacto; no se estima. **Esta es la foto operativa de referencia; la tabla completa de cierre con win rate, expectancy y rango de operaciones está en §12.5.** Las tablas de §2, §7.4 y §11.4 son históricas (`10/300` o variantes), no la config viva.

**Mejoras:** la lista final, priorizada y con estados, está en **§12**. Resumen: ninguna de las variantes de rentabilidad probadas supera §9.5.1; H1 sigue sellado; P1 solo es una mejora de riesgo, no adoptable. No se repiten aquí tablas ni recomendaciones históricas.

> **Nota de vigencia:** los apartados **1.1–1.4**, **7.1–7.5** y **11.1** documentan la foto de 2026-11-25, cuando no había listener. Se conservan como historial; el estado actual es este §1.0.

### 1.1 Comprobación en solo-lectura (histórico 2026-11-25)

Comandos ejecutados y salida:

```text
PS> Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
# (sin filas) → NO_LISTENER_8765

$ netstat -ano | grep ":8765" | grep LISTENING
sin listener 8765

PS> Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match '8765' } |
    Select-Object ProcessId, CommandLine
# solo el propio shell de la comprobación; ningún python.exe / run.py del bot

$ ls profiles/live_8765/*.pid
# no existe
```

- `socket.connect(("127.0.0.1", 8765))` no completa: `listening=false`.
- `netstat` no devuelve ninguna línea con `:8765`.
- No hay PID file en `profiles/live_8765/`.
- **Conclusión:** no hay listener ni proceso que atienda el 8765. No hay nada que parar ni reiniciar; no se ha tocado la DB.

Evidencia machine-readable: `reports/backtest/8765_state_now.json` (`f6fc155d…22ad1`), capturado en la misma sesión. Campos clave: `listening=false`, `netstat_8765_lines=[]`, `pid_files=[]`, `config_identical=true`, `holdout.accessed=false`.

### 1.2 Qué configuración quedaría activa al arrancar (histórico 2026-11-25)

El 8765 tiene dos rutas de arranque documentadas; ambas cargan **la misma config byte a byte** y solo cambian la DB:

| Ruta | Comando | Config efectiva | DB efectiva |
|---|---|---|---|
| `start.bat` | `.venv\Scripts\python.exe run.py` | `data/config.json` | `data/yedbot.db` |
| Lanzador manual | `YED_PORT=8765 YED_PROFILE_DIR=profiles/live_8765 YED_OPEN=0 python -u run.py` | `profiles/live_8765/config.json` | `profiles/live_8765/yedbot.db` |

- Host por defecto: `127.0.0.1`; puerto por defecto: `8765`.
- En la foto histórica, `profiles/live_8765/config.json` era idéntico a `data/config.json` (`9bf4f9c7…e29479f`). **Hoy ya no:** el perfil vivo es `1b981d…` y sirve `8/300/210/24`; ver §1.0.
- **En esa foto**, la config lista para arrancar no era la original `5/200/150/12`; era la manual `10/300/210/24`.

### 1.3 Identificación exacta de la configuración manual (histórico 2026-11-25)

Leída de `data/config.json` (idéntica en `profiles/live_8765/config.json`):

| Bloque | Parámetro | Valor |
|---|---|---|
| Universo | Instrumento / referencia / comparación | `MNQ` / `NQ` / `ES` |
| ORB | Ventana / zona horaria / ancho máximo | `09:00–10:00` ET / `America/New_York` / `1,2 %` |
| Ventana de trading | Entrada / cierre de sesión | `09:00–15:30` / `15:55` |
| Filtros | SMT | `enabled=true`, pivote 5, ventana 60 min, tolerancia 8 ticks, rotura mínima 2 ticks, validez 120 min, `1m`, exige recuperación |
| Filtros | Rotura / rango / reentrada | Exige cierre de rotura; buffer 2 ticks; rango mínimo 10 ticks; **sin reentrada** tras falso breakout |
| Setup | Validez / referencia de entrada | `setup_validity_minutes=210`; `entry_reference=or_mid`; retroceso `0,382` |
| Setup | Retest | Profundidad `1,0`; tolerancia **24 ticks**; exige cierre de recuperación |
| Setup | Stop / objetivo | SL estructural, buffer 4 ticks, ATR 14 × `1,2`; TP `3,0 R`; profundidad estructural 3 |
| Riesgo | Capital / riesgo por trade | `25.000 USD` / `1,0 %` |
| Riesgo | Límites diarios | Pérdida máxima `3 %`; beneficio máximo `0 %` (sin tope); **3 trades/día**; 1 posición concurrente |
| Riesgo | Contratos / stop | **`max_contracts=10`**; **`max_sl_ticks=300`**; `min_stop_or_ratio=0,00` |
| Riesgo | Ventana / exclusiones | `09:00–15:30`; `entry_exclusion_start/end` **vacías**; cooldown 5 min; sin parada por racha |
| Ejecución | Tick / valor | `0,25` / `0,50 USD`; `point_value=2,0` |
| Ejecución | Costes / fill | Comisión **0,62/lado**; slippage **1 tick**; `next_open`; sin fills parciales; slippage máximo 4 ticks |
| Feed | Fuente / modo | `csv` `data/bars.csv`; `series_mode=adjusted`; excluye sesiones de roll; `replay_speed=8,0`; `loop_sessions=true` |
| Live | Modo / broker | `paper`; `broker=none`; `live_enabled=false` |

**Hash de la config histórica:** fichero `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; canónico de trading (`server.experiments.config_sha256`) `d3cff10d7842af4ab29c571c1fb8554841dfc128b9454df55eb53933286dcd10`. En esa foto el hash era el mismo en las dos rutas; **hoy la viva es `1b981d…` (`8/300`)** y está en §1.0.

### 1.4 Integridad durante el trabajo (histórico 2026-11-25)

- No se abrió SQLite (`data/yedbot.db` ni `profiles/live_8765/yedbot.db`).
- No se arrancó ni paró ningún proceso del 8765; la comprobación fue `Get-NetTCPConnection`, `netstat`, `Get-CimInstance` y lectura de ficheros.
- El hash del fichero de config es idéntico al inicio y al cierre; no se escribió en `data/config.json` ni en `profiles/live_8765/config.json`.
- No se creó ningún commit.

---

## 2. Rentabilidad de `excl_1200_1400` frente a la original establecida (histórico, base 10/300; no es la viva)

> **Histórico, no adoptable.** Esta sección compara una variante sobre la base `10/300`, no la config viva `8/300`. La única tabla de referencia viva vs original es §1.0. `excl_1200_1400` está **gated/no adoptable** por §9.5.1 (RC25 0,5470; p individual 0,2838).

### 2.1 Qué se validó

Variante: manual `10/300/210/24` con `risk.entry_exclusion_start="12:00"` y `risk.entry_exclusion_end="14:00"`. Único cambio frente a la manual: esas dos claves; todo lo demás se hereda de `data/config.json`.

Validación ejecutada en proceso aislado, sin puertos, sin DB y sin 8765:

```text
$ python research/verify_variant.py --id excl_1200_1400
[W1] 54 sesiones, 11 ops, net 2229.16
[W2] 61 sesiones, 4 ops, net 357.10
[W3] 63 sesiones, 13 ops, net -739.20
[W4] 63 sesiones, 9 ops, net 2685.68
[W5] 60 sesiones, 4 ops, net -959.30
[W6] 61 sesiones, 5 ops, net -72.50
{"id": "excl_1200_1400", "trades": 46, "net": 3500.94, "pf": 1.65, "dd": 1835.3, "rdd": 1.9076,
 "match": {"trades": true, "net": true, "pf": true, "dd": true}}
EXIT=0
```

- `match` 4/4; `delta_net=0,00`; 522,6 s; el control reproduce la referencia de `resultados.jsonl`.
- Evidencia: `reports/autoloop/resultados.jsonl` (fila `excl_1200_1400`); la corrida de control reprodujo esa referencia 4/4.

**Nota de fuentes:** `resultados.jsonl` contiene la fila **`manual_base`** (72 ops), que es la referencia directa de la exclusión, pero **no contiene la fila de la original `5/200/150/12`**. La original se cita de `reports/backtest/p2_w1_w6_confirm.json` (`aggregate.original.stats`) y `reports/backtest/block_bootstrap.json` (`results.baseline`), que es de donde salen las cifras publicadas en `MANUAL_8765_RENTABILIDAD_ACTUAL.md`. Se usan ambas referencias para no confundir “mejora vs original” con “efecto de la exclusión”.

### 2.2 Tabla A — `excl_1200_1400` vs original establecida

| Métrica | Original `5/200/150/12` | `excl_1200_1400` | Δ absoluto | Δ relativo |
|---|---:|---:|---:|---:|
| Ops | 38 | **46** | **+8** | **+21,05 %** |
| Neto | 661,44 | **3.500,94** | **+2.839,50** | **+429,29 %** |
| PF | 1,13 | **1,65** | **+0,52** | **+46,02 %** |
| DD | 1.967,82 | **1.835,30** | **−132,52** | **−6,73 %** |
| DD % | 7,141 % | **6,399 %** | **−0,742 pp** | **−10,39 %** |
| R medio | 0,13 | **0,40** | **+0,27** | **+207,69 %** |
| RDD (neto/DD) | 0,3361 | **1,9076** | **+1,5715** | **+467,57 %** |

Fuentes: original, `p2_w1_w6_confirm.json` / `block_bootstrap.json`; variante, `resultados.jsonl`. PF y R medio redondeados a 2 decimales; RDD a 4.

### 2.3 Tabla B — atribución: variante vs manual (`manual_base`)

| Métrica | `manual_base` | `excl_1200_1400` | Δ absoluto | Δ relativo |
|---|---:|---:|---:|---:|
| Ops | 72 | **46** | **−26** | **−36,11 %** |
| Neto | 2.022,94 | **3.500,94** | **+1.478,00** | **+73,06 %** |
| PF | 1,22 | **1,65** | **+0,43** | **+35,25 %** |
| DD | 2.891,66 | **1.835,30** | **−1.056,36** | **−36,53 %** |
| DD % | 9,793 % | **6,399 %** | **−3,394 pp** | **−34,66 %** |
| R medio | 0,18 | **0,40** | **+0,22** | **+122,22 %** |
| RDD | 0,6996 | **1,9076** | **+1,2080** | **+172,67 %** |

**Descomposición del delta vs original:**

```text
Original 661,44
  + config manual (10/300/210/24, sin exclusión)   +1.361,50  → 2.022,94
  + exclusión 12:00–14:00                          +1.478,00  → 3.500,94
  = +2.839,50 vs original
```

- La manual sola ya aporta **+1.361,50** y **+34 ops**, pero **empeora el DD en +923,84**. Ese delta manual-vs-original **no es estadísticamente distinguible del ruido**: bootstrap por bloques, IC 95 % `[−3.056,32; +6.965,66]`, p `0,6544` (incluye cero).
- La exclusión aporta **+1.478,00** y **−1.056,36 de DD** frente a la manual, pero es un delta **puntual, no demostrado**. El bootstrap corregido da x1 p **0,2794**, IC [−1.275,88; +4.157,26], y x2 p **0,2080**, IC [−993,33; +4.460,26]; el mínimo probado en bloques 10/20/40 es **0,1802**. Solo **26/362 sesiones** aportan delta distinto de cero. El antiguo `0,1966` usaba 380 sesiones por réplica y queda sustituido.

### 2.4 Ventanas de `excl_1200_1400` y concentración

| Ventana | Sesiones | Ops (manual→var) | Neto var | PF var | DD var | Δ neto vs manual |
|---|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 19 → 11 | 2.229,16 | 3,54 | 420,68 | **−506,18** |
| W2 | 61 | 8 → 4 | 357,10 | 1,83 | 432,44 | **−61,20** |
| W3 | 63 | 17 → 13 | −739,20 | 0,65 | 1.835,30 | **+349,02** |
| W4 | 63 | 12 → 9 | 2.685,68 | 10,44 | 150,24 | **+224,20** |
| W5 | 60 | 6 → 4 | −959,30 | 0,00 | 959,30 | **+537,84** |
| W6 | 61 | 10 → 5 | −72,50 | 0,90 | 472,38 | **+934,32** |
| **Total** | **362** | **72 → 46** | **3.500,94** | **1,65** | **1.835,30** | **+1.478,00** |

Lectura honesta:

- **El 99,6 % del delta de la exclusión es evitación de pérdidas de W5+W6:** +537,84 (W5) + 934,32 (W6) = **+1.472,16** de +1.478,00. W6 sola explica el **63,2 %**. W3 añade +349,02; W4 +224,20; W1 resta −506,18 y W2 −61,20.
- **No es un filtro que mejore todas las entradas:** en W1 recorta 8 operaciones y **pierde 506,18**; en W2 recorta 4 y pierde 61,20. En W4 recorta 3 y **gana 224,20** (corta perdedoras), pero no es el motor del resultado.
- **El PF 1,65 está sostenido por W1 y W4:** W1 PF 3,54 (11 ops), W4 PF 10,44 (9 ops). W3 PF 0,65, W5 PF 0,00 y W6 PF 0,90. Sin W4 el neto baja a **815,26**; sin W1 y W4 es **−1.413,90**.
- **Concentración:** W1+W4 = **4.914,84**, el **140,4 %** del neto; W3+W5+W6 = **−1.771,00**, el **−50,6 %**; W2 = 357,10, el 10,2 %.
- **DD:** el máximo agregado (1.835,30) coincide con el de W3, la ventana que pierde −739,20 con PF 0,65. W5 añade 959,30 de DD. La exclusión baja el DD porque recorta la pérdida de W6 (−1.006,82 → −72,50) y parte de W5/W3, no porque gane más en las ventanas positivas.
- **Coste x2:** **calculado en el anexo C.** La manual pierde −586,06 al pasar a 1,24/lado + 2 ticks (2.022,94 → 1.436,88); `excl_1200_1400` pierde −314,56 (3.500,94 → 3.186,38) y su delta **sube** de +1.478,00 a +1.749,50. El filtro 0,25 pierde −179,40. Detalle en §9.2.1.
- **In-sample:** las 46 operaciones son las mismas 362 sesiones usadas para descubrir la exclusión. No hay forward, no hay holdout y no hay corrección por múltiples ventanas probadas.

### 2.5 Veredicto de la variante

`excl_1200_1400` **reproduce exactamente** la cifra publicada y mejora en punto a la original en neto, PF, DD, DD %, R medio y RDD. Son **deltas puntuales, no efectos demostrados**: +1.361,50 vienen de la config manual (no significativa) y +1.478,00 de la exclusión, que a su vez es **99,6 % evitación de W5/W6** y depende de W1/W4 para el PF. El bootstrap corregido de la exclusión da x1 p **0,2794**, IC [−1.275,88; +4.157,26], y x2 p **0,2080**, IC [−993,33; +4.460,26]; el mínimo de la sensibilidad es **0,1802** y solo **26/362** sesiones tienen delta distinto de cero. Es una **candidata histórica, gated/no adoptable**: §9.5.1 no la deja pasar y no hay forward. No se toca el 8765 ni se cambia la config.

---

## 3. Propuestas históricas de mejora (gated/no adoptables)

> **Actualización 2026-11-26.** Esta sección conserva el ranking previo. Tras §9.5.1, **ninguna de estas propuestas es adoptable**: `min_stop 0,25`, `11:30–13:30` y las exclusiones no superan la puerta de selección. **0/2 hipótesis pasan; H1 sigue sellado.** La única lista final es §12.

Criterio histórico de orden: **RDD (neto/DD)** como medida de rentabilidad por unidad de riesgo, corregido por **número de operaciones/participación** y por **concentración por ventana**. Todas se aplican sobre la manual `10/300/210/24`; ninguna toca el 8765, la DB ni el holdout. Los datos son W1–W6 (in-sample). **No hay validación forward ni out-of-sample en esta sección.**

### 3.1 #1 — Excluir 11:30–12:30 (`excl_1130_1230`) — histórico; gated/no adoptable

**Qué se cambia:** `risk.entry_exclusion_start="11:30"`, `risk.entry_exclusion_end="12:30"`; el resto de la manual queda igual.

| Ops | Neto | PF | DD | DD % | R medio | RDD |
|---:|---:|---:|---:|---:|---:|---:|
| 48 | **3.340,90** | **1,67** | **1.259,18** | 4,31 % | 0,40 | **2,6532** |

**Por qué (ventanas, vs manual):** +1.317,96 de neto, con **W2 +439,64**, **W5 +959,30** y **W6 +671,44**, compensando **W1 −289,56**, **W3 −113,06** y **W4 −349,80**. Recorta 24 operaciones (72→48) y **1.632,48 de DD** (2.891,66→1.259,18); es la mejor RDD de la lista y conserva 48 ops (más que `excl_1130_1330`).

**Riesgo:** W3 sigue perdiendo **−1.201,28** con PF 0,18; W1+W4 son el **136,4 %** del neto; W5/W6 siguen negativas; el delta a coste x2 es +1.554,90 y sigue sin significación (p 0,3364); la ventana de 2 horas puede ser específica del régimen 2025–2026.

**Estado: no adoptable.** El reprecio x2 y el bootstrap ya están hechos, pero el p 0,3364 no supera la puerta de selección; no se pre-registra ni se ejecuta un forward nuevo y no se usa H1. Se conserva solo como registro histórico.

**¿Primera a ejecutar?** **Ya no.** El anexo C la deja en tercer lugar: su delta es el más débil de los tres en los dos regímenes (p 0,4142 a 1x y 0,3364 a 2x) y el más concentrado en W5. Se conserva el análisis anterior como registro del ranking previo a la validación. La mejor situada por p y LOO es `excl_1200_1400`, pero §9.7 descarta las ventanas como candidatas a forward.

### 3.2 #2 — Excluir 11:30–13:30 (`excl_1130_1330`) — histórico; gated/no adoptable (RC 0,5470; p canónica 0,5468)

**Qué se cambia:** `risk.entry_exclusion_start="11:30"`, `risk.entry_exclusion_end="13:30"`.

| Ops | Neto | PF | DD | DD % | R medio | RDD |
|---:|---:|---:|---:|---:|---:|---:|
| 36 | **3.203,82** | **1,90** | **1.376,54** | 4,98 % | 0,47 | **2,3274** |

**Por qué:** +1.180,88 de neto, con **W5 +1.497,14** (se elimina por completo) y **W6 +934,32**, más **W2 +532,12**; compensa **W1 −1.045,82**, **W4 −448,56** y **W3 −288,32**. Es el **PF más alto** (1,90) y el DD 1.376,54; elimina la ventana más tóxica (W5) sin llegar al 12:00–14:00.

**Riesgo:** solo **36 operaciones** (la muestra más pequeña de las cuatro); W5 queda en **0 ops** y W3 tiene 9 ops con PF 0,06; la mejora depende de W5/W6 y de W2, y renuncia a gran parte de W1/W4. In-sample; el reprecio 2× ya existe: **2.975,14 / DD 1.421,08 / RDD 2,0936 / Δ +1.538,26**, sin backtest nuevo.

**Estado: no adoptable.** §9.5.1 la deja con RC25 **0,5470**, p individual **0,5648** (reality check) y Bonferroni **1,0**; la p canónica de §9.9.1 es **0,5468** (1×) / **0,4406** (2×), con LOO **−316,26** / **−39,52** y ambos IC conteniendo cero. No se pre-registra forward y H1 no se toca.

### 3.3 #3 — Manual + `min_stop_or_ratio=0,25` — histórico; gated/no adoptable (Bonferroni 1,0)

**Qué se cambia:** `risk.min_stop_or_ratio: 0,00 → 0,25`; el resto de la manual igual.

| Régimen | Ops | Neto | PF | DD | DD % | R medio | RDD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exacto (0,62 / 1) | 43 | **3.809,60** | **1,92** | **1.660,04** | 5,805 % | 0,48 | **2,2949** |
| Coste x2 (1,24 / 2) | 43 | **3.630,20** | **1,86** | **1.706,58** | 5,984 % | 0,46 | **2,1272** |

**Por qué (ventanas x2, manual→filtro):** **W5 +1.577,78** (6→0 ops), **W3 +571,56**, **W6 +501,24**, **W4 0,00** (12→12), compensando **W1 −416,34** y **W2 −40,92**; total **+2.193,32**. Es el mayor neto a coste x2, con PF 1,86 y DD 1.706,58; además ya tiene reprecio x2 y un lock histórico pre-registrado, no ejecutable (`H-LIVE-FILTER-STOP-OR-025`).

**Riesgo:** **W5 concentra el 71,9 %** del delta x2 (83,8 % a coste base); **W5 queda en 0 ops**; el filtro rechaza 29 de 72 y cambia el sizing (todas las aceptadas tienen qty ≤5, 0 ops con qty >5), así que el delta mezcla selección y tamaño; 43 ops; in-sample. El lock existe pero **no es ejecutable** (`can_execute=false`, sin captura ni `DATABENTO_API_KEY`).

**Estado: no adoptable.** El lock sigue `can_execute=false`; no se ejecuta la fase 0 ni el forward. §9.5.1 lo deja en **1,0** corregido sobre la manual y **0,15** sobre P2; además el delta mezcla selección y sizing. No se toca H1 ni el 8765.

### 3.4 #4 — Excluir 12:00–14:00 (`excl_1200_1400`) — histórico; gated/no adoptable

**Qué se cambia:** `risk.entry_exclusion_start="12:00"`, `risk.entry_exclusion_end="14:00"`.

| Ops | Neto | PF | DD | DD % | R medio | RDD |
|---:|---:|---:|---:|---:|---:|---:|
| 46 | **3.500,94** | 1,65 | 1.835,30 | 6,399 % | 0,40 | 1,9076 |

**Por qué:** es el **mayor neto** de las variantes de ventana y ya está **verificado** (EXIT=0, match 4/4). Δ vs manual +1.478,00, con W5 +537,84, W6 +934,32, W3 +349,02 y W4 +224,20, compensando W1 −506,18 y W2 −61,20. DD 1.835,30 < 2.000.

**Riesgo:** el **140,4 %** del neto está en W1+W4; W4 PF 10,44 con 9 ops; W1 pierde 506,18; W3 y W5 son negativas; el 99,6 % del delta es evitación de W5/W6; in-sample. A coste x2 el delta sube a +1.749,50 y el p corregido baja a **0,2080** (IC [−993,33; +4.460,26]; mínimo de sensibilidad 0,1802), pero sigue sin significación. Solo **26/362** sesiones tienen delta distinto de cero.

**Estado: no adoptable.** Verificada a 1x y 2x, pero RC25 **0,5470**, p individual **0,2838** y delta concentrado en un bloque intradía de 9 stops. No se lleva a forward, H1 sigue sellado y no se toca el 8765.

### 3.5 Ranking y decisión

> **Histórico y superado por §9.4 y §9.5.1.** Ninguna de las candidatas supera la puerta de significación ni la de selección; `excl_1200_1400` es la mejor situada por p y LOO, pero también queda **gated/no adoptable**. El análisis intradía de §9.7 descarta las ventanas. La tabla siguiente **no es una lista de recomendaciones**.

| # | Cambio | Ops | Neto | PF | DD | RDD | Δ neto vs manual | Riesgo principal |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| **1** | **11:30–12:30** | **48** | **3.340,90** | **1,67** | **1.259,18** | **2,6532** | **+1.317,96** | W3 −1.201,28; W1/W4 136,4 %; x2 en §9.2.1 |
| 2 | 11:30–13:30 | 36 | 3.203,82 | **1,90** | 1.376,54 | 2,3274 | +1.180,88 | 36 ops; W5=0; W3 PF 0,06; 2×: 2.975,14 / DD 1.421,08; 2× en §9.9.1 |
| 3 | `min_stop_or_ratio=0,25` | 43 | 3.630,20 (x2) | 1,86 | 1.706,58 | 2,1272 (x2) | +2.193,32 (x2) | W5=0; 71,9 % del Δ x2; sizing |
| 4 | 12:00–14:00 | 46 | 3.500,94 | 1,65 | 1.835,30 | 1,9076 | +1.478,00 | W1/W4 140,4 %; W3/W5 negativas; x2 en §9.2.1 |

**Todas las filas de esta tabla son GATED/no adoptables; el orden es histórico y no una recomendación.** Los p de esta sección son los corregidos; ninguno es significativo. La sensibilidad de `excl_1200_1400` con bloques 10/20/40 da un mínimo de **0,1802**, y el antiguo `0,1966` usaba 380 sesiones por réplica; queda sustituido por **0,2080**.

- **Por neto puro**, el orden sería: `manual+0,25` (3.809,60 base / 3.630,20 x2), `excl_1200_1400` (3.500,94), `excl_1130_1230` (3.340,90), `excl_1130_1330` (3.203,82).
- **Por rentabilidad/riesgo (RDD)**, el orden es el de la tabla: **`excl_1130_1230` primero** (histórico; no implica adopción).
- **Orden previo a la validación:** `excl_1130_1230` primero, por RDD. Tras el bootstrap del delta (§9.6) el orden se invierte a favor de `excl_1200_1400`: los tres fallan la significación, y entre ellos el de `12:00–14:00` es el menos frágil.

### 3.6 Descartadas (para que no se repitan)

`rr_2_5` (1.462,18), `rr_3_5` (977,44), `validity_180` (1.154,30), `contracts_7` (1.669,48), `sl_250` (728,06), `sl_buffer_8` (1.822,38), `tol_18` (1.960,38), `daily_loss_2` y `range_min_15` (2.022,94, sin efecto). Ninguna de estas variantes descartadas supera a la manual. `excl_1100_1300` tiene RDD 4,98 pero solo **26 ops** y W5=0 (demasiado pequeña para promover); `excl_1130_1330+sl_200` tiene 17 ops. Los únicos efectos nominales observados vienen de **exclusiones horarias** (y del filtro 0,25); ninguno es adoptable tras §9.5.1, y no vienen de tocar SL, TP, validez, contratos o límites diarios.

---

## 4. Cumplimiento y verificación

| Restricción | Cómo se cumple | Evidencia |
|---|---|---|
| No arrancar/parar/modificar el 8765 | Solo comprobaciones de solo lectura; la foto histórica no tenía listener y la actual sí (PID 16016); no se tocó el proceso ni SQLite | `reports/autoloop/live_manual_vs_original_20261126.json`; API `/api/config`; §1.0 |
| Config sin cambios | Viva `1b981d…` y base `data/config.json` `9bf4f9c7…e29479f` al inicio y al cierre; no se escribió ninguna | `profiles/live_8765/config.json`; `data/config.json`; §1.0 |
| No leer/evaluar el holdout H1 | W1–W6 únicamente; H1 no aparece en ninguna ventana; los artefactos de reprecio/bootstrap declaran `holdout_executed=false` / `holdout_read=false` según corresponda | `verificacion.json`; `_manual_stopor025_costx2_w1_w6.json`; `block_bootstrap.json` |
| Sin commits nuevos | HEAD `146d99b`; no se ejecutó `git commit` en este turno | `git log -1` |
| No recalcular backtests innecesarios | Se usan `resultados.jsonl`, `verificacion.json`, `p2_w1_w6_confirm.json`, `block_bootstrap.json` y el reprecio x2 existente | Sección 5 |

**Comprobaciones que no se hicieron en la primera pasada:** no se ejecutó el forward, no se abrió el holdout, no se probó una captura Databento y no se ejecutó el coste x2 de las exclusiones. **Actualizado en el anexo C:** el coste x2 sí se ejecutó después (§9.2.1); los tres deltas crecen, pero ninguno alcanza significación.

### 4.1 Cambios realizados en la primera pasada

- **Nuevo:** `reports/informe_8765_rentabilidad.md` (este informe).
- **Nuevo:** `reports/backtest/8765_state_now.json` (testigo de estado del 8765, solo lectura).
- **Corregido:** `docs/MANUAL_FILTER_STOP_OR_025_FORWARD.md` y `docs/manual_filter_stop_or_025.lock.json` citaban `_live_filter025_costx2_w1_w6.json`, que **no existe**; el artefacto real del reprecio x2 es `_manual_stopor025_costx2_w1_w6.json`. Se corrigió la ruta y se actualizó `protocol_sha256` del lock (`cecbebc5…95047`). El lock sigue válido y `can_execute=false`.
- **Sin cambios:** `data/config.json`, `profiles/live_8765/config.json`, DB, 8765, holdout, protocolo v1.2. Sin commit.

---

## 5. Fuentes y hashes

| Fuente | Uso | SHA-256 |
|---|---|---|
| `data/config.json` | Base histórica `10/300` (no es la viva) | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `profiles/live_8765/config.json` | **Config viva actual `8/300`** | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | Comparación viva vs original (§1.0) | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/backtest/8765_state_now.json` | Estado histórico del puerto (2026-11-25) | `f6fc155d619d5c5d77db31f8dc86396bb5bab31ed8a4839fe436f66851922ad1` |
| `reports/autoloop/verificacion.json` | Última verificación: `excl_1130_1230` | `93f09ee6b36086e8ad1e27c6ddef5393134066ddb8137706bba1da268197b719` |
| `reports/autoloop/resultados.jsonl` | `manual_base` y variantes | `84e89705eb03ffa160b1b89fa0abacccb7efceb97ef10f4eced6f64c570661b7` |
| `reports/backtest/p2_w1_w6_confirm.json` | Original 38 ops | `3b2d654a6298b181c0ad1161a038e7f8f95eaa70de26c211f2e3d2f82b9e9312` |
| `reports/backtest/block_bootstrap.json` | Bootstrap original | `1c97fea73d69384642d828f10065a26236780ede0e8d9286dd230ab249180da2` |
| `reports/backtest/_manual_stopor025_costx2_w1_w6.json` | Manual+0,25 a coste x2 | `de21edc9376eab83f0782064eea6162055a47668322614c3ee355ebb68260fc0` |
| `reports/backtest/_live_filter025_w1_w6.json` | Manual+0,25 exacto | `10e428a3fffab43f43f0790cf3e594275dc6ceb12ff447c119ea8a607dd85c12` |
| `reports/backtest/MANUAL_8765_RENTABILIDAD_ACTUAL.md` | Manual vs original, bootstrap | `6782998046d65cee6487f3669daf097ae263c61f7cc9fca11db01cbe82c63fa1` |
| `data/bars.csv` | Dataset W1–W6 | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/autoloop/queue.json` | Patches de variantes | `ca76815a028190cc4a72c837d43fc13e0fe6780a2623b4cff0f12fc4ddb6f354` |
| `docs/MANUAL_FILTER_STOP_OR_025_FORWARD.md` | Plan del filtro 0,25 | `cecbebc5b69e5b051dc2dc48a7c4d32892a27ec35e2750b8c1c8d34f68c95047` |
| `docs/manual_filter_stop_or_025.lock.json` | Lock del filtro 0,25 | `9b172eca1154cae9b29e6c05cc24eb8f519b150f6290393e2c0d63e4ae6d006d` |

### 5.1 Artefactos nuevos de la segunda pasada

Esta subsección amplía la tabla de hashes con los artefactos producidos en la segunda pasada. Los `.log` de las corridas acompañan a cada JSON y no se duplican aquí; los dumps intermedios que no figuran se resumen en los JSON de validación correspondientes.

| Fuente nueva | Uso | SHA-256 |
|---|---|---|
| `reports/backtest/8765_process_check_20261125.json` | Comandos y estado del 8765, solo lectura | `9b1472406d347bf9c74cae0791cfd34b1cc43886f490190e012bc13222eaa166` |
| `reports/autoloop/validacion_delta_20261125.json` | Validación de variantes y bootstrap | `d1d0e8af1df939e8055f16438cf298c37bac297deef41599d522925a3a1aa64b` |
| `reports/autoloop/coste_1x_2x_20261125.json` | Reprecio 1×/2× de las variantes | `cef56abc2268a2bc8f1dc59c6c337d708f8fa8724432e41304a48cc8a8cab090` |
| `reports/autoloop/reality_check_25.json` | Reality Check N=25 (§9.5.1) | `ec0289800c7e2162937a107c7047e12c8911bec4029e627eb6a472c4541a72db` |
| `reports/autoloop/filter025_selection_concentration.json` | Selección y concentración del filtro 0,25 | `f170445cee6bc17dbf9a2029f50fd4633596380d4e1a397e183a3f741566fbe1` |
| `reports/autoloop/franjas_intradia_20261125.json` | Franjas intradía y placebo de ±30 min | `072de4f7f447c071c465165a63c955d98eb0ecbfe8aa60e58af7f99ac2dd79ec` |
| `reports/autoloop/validacion_contracts_5_20261125.json` | Normalización `5/300/210/24` (corrida base; p canónica en `bootstrap_delta_candidates_20261126.json`) | `42a76c3d6b7670232cb8565107eb354932f935e9d7c262453370c35d8f413843` |
| `reports/autoloop/validacion_p1_20261125.json` | P1 `5/200/210/24` a 1×/2× (corrida base; p/IC canónicos en `bootstrap_delta_candidates_20261126.json`) | `e5a5fc3bb0c47290f1214f9c1717768c1852281d2dbec80cf69f402ace336afc` |
| `reports/autoloop/tabla_9_9_1_audit_20261126.json` | Auditoría por celda de §9.9.1 (14 filas; sin backtest) | `662ac0964c870a26f4ff3d804c025ccc41806d182e1bb029ac8f415ab2c2d48f` |
| `reports/autoloop/audit_tabla_9_9_1.py` | Generador reproducible de la auditoría | `b3e42e16b7dcab2a46670c0b871073a631a85e4cd83a9f77f9e9d1f385c30d00` |
| `reports/autoloop/check_informe_8765_consistency.py` | Comprobación automática del informe completo | `a84de8c2bcf08adab60e73f7f736bf3009a5d3dcc4b02a2fdacb724bab48205f` |
| `reports/autoloop/informe_8765_consistency_check_20261126.json` | Salida PASS de la comprobación (14 filas; 9 dominantes) | `02331cc4a4d496e420a8dc20b9d8edeb5311ac549466594bf4be3cf8292a1cd3` |
| `reports/autoloop/validacion_delta_cost_regimes_20261126.json` | Reprecio 1×/2× y cotas | `f8e6141036249900a0d0e5d160df829cb8698390b9d92ab9f1584bcfb07e5b2b` |
| `reports/autoloop/_delta_dump_contracts_5.json` | Operaciones de `5/300/210/24` | `fc9f49fc925d4a33caf32a653b5594ddcf8b618803016cde97319680e329d285` |
| `reports/autoloop/_delta_x2_contracts_5.json` | Operaciones de `5/300/210/24` a 2× | `2163d27037751deada7d9906ca2394947be73e325286f88b7f5b884a48bf1cd4` |
| `reports/autoloop/_delta_dump_p1_5_200.json` | Operaciones de P1 a 1× | `a0697b8e4027424257464b5e86e61c5fa5058c3d3bdd5762bc215c6f5fd65a80` |
| `reports/autoloop/_delta_x2_p1_5_200.json` | Operaciones de P1 a 2× | `96c9d76e749a43199dc43d65d4a8f613b41127c8302661ec4269f5a5e84e39c0` |
| `reports/autoloop/_delta_x2_p1_5_200_final_20261126.json` | Re-ejecución de P1 a 2× (46 ops, reproduce el dump anterior) | `28b7d67ede664cf75dbc8bf05de28a35880cd704dd9a5e087b862f4649dcc5e5` |
| `reports/autoloop/_delta_dump_manual_5_300_210_24.json` | Dump de la normalización de tamaño | `91067efbee38ccee1997842f171046ad336cf31297ab8c7d68f252a6b8f17345` |
| `reports/autoloop/_delta_x2_manual_base.json` | Reproducción de la base a 2× | `aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171` |
| `reports/autoloop/_delta_x2_excl_1200_1400_rerun.json` | Re-ejecución de `12:00–14:00` a 2× | `98275f5753f6a7b364d98814413638092fbcc1f4c505dbef478379223249750b` |
| `reports/autoloop/_delta_x2_excl_1130_1230_rerun.json` | Re-ejecución de `11:30–12:30` a 2× | `5c48d53a5f682a8df4217f77e072a223d5c3aceecb506fea63b6f4646d695581` |
| `reports/autoloop/bootstrap_block_sensitivity_20261126.json` | Sensibilidad 10/20/40 y mínimo 0,1802 | `fb4423cfdbc26a36010cd3130d687b99918217c2aca97c3acb6758867245f4e8` |
| `reports/autoloop/BOOTSTRAP_BLOCK_SENSITIVITY_20261126.md` | Informe de la sensibilidad del bootstrap | `e37894a4992e93163a9646e2dfb7d7f7891cb117bbec8f753ad19109dd4e6bf0` |
| `research/bootstrap_block_sensitivity.py` | Runner de la sensibilidad | `f22c4c4801e7dc832d3fa79d73826b17d5355e7f5a213238ef6b48281f34135f` |

---

## 6. Qué queda abierto (sin propuestas adoptables)

> **No hay ninguna propuesta abierta.** Las variantes de esta sección están cerradas para adopción; se listan solo para que no se confundan con una recomendación. La lista final es §12.

1. **`excl_1200_1400`:** verificada a 1x y 2x; es la mejor situada en los dos regímenes por p (0,2794 → 0,2080) y LOO (+543,68 → +778,36), con 4/6 ventanas positivas, pero **sin significación en ninguno**: los dos IC incluyen cero. **Descartada como candidata a forward en §9.7** (su delta es un bloque de 9 stops): no se lleva.
2. **`min_stop_or_ratio=0,25`:** verificada a 1x y a 2x (3.630,20, coincide con `_manual_stopor025_costx2_w1_w6.json`); su delta también crece con el coste (+1.786,66 → +2.193,32; p 0,3324 → 0,2388). El lock histórico sigue `can_execute=false`. **No se promueve**: confusor de sizing y sin significación.
3. **`excl_1130_1230`:** verificada a 1x y 2x (2.991,78), pero es la de peor p en ambos regímenes (0,4142 → 0,3364) y la más concentrada en W5. **Descartada junto con las otras ventanas (§9.7).**
4. **`excl_1130_1330`:** **descartada** por concentración (LOO −316,26). No se lleva a forward; su 2× ya está repreciado en §9.9.1 (**2.975,14 / DD 1.421,08 / RDD 2,0936**), sin backtest nuevo.
5. **Holdout H1:** sigue sellado; no se ha leído. No se abre para decidir nada de esto.
6. **8765:** en la observación actual (2026-11-26T02:54:08Z) **sí hay proceso/listener** (PID 16016); ver §1.0. No se tocó. Las comprobaciones sin listener de §7.1 y §11.1 son históricas (2026-11-25) y no describen el estado actual. Las variantes se prueban en el runner aislado, no en el puerto.

**Cierre parcial de la primera pasada:** no hay promoción, no hay cambio de config, no hay commit y no hay forward. Ninguna de las propuestas supera el bootstrap del delta ni la puerta de selección §9.5.1; `excl_1200_1400` no se lleva. La lista final con estados y condiciones es §12; H1 sigue sellado. **El cierre único del informe está en §12, después de la segunda pasada (§7–§11).**

---

# Anexos (segunda pasada, 2026-11-25)

Estos anexos se añaden después del cierre parcial de la primera pasada (§6). Añaden (A) la verificación a nivel de proceso del 8765, (B) el repaso de seis vídeos con su veredicto, y (C) la lista de mejoras atada a los parámetros leídos, **con la validación del delta ejecutada**. El cierre único del informe está en §12.

Evidencia machine-readable: `reports/backtest/8765_process_check_20261125.json` (comandos y salidas del 8765), `reports/autoloop/validacion_delta_20261125.json` y `.log` (validación), `reports/autoloop/_delta_dump_*.json` (operaciones por variante).

En esta pasada **sí se ejecutaron** comandos de solo lectura y backtests en proceso aislado; **no se arrancó, paró ni reconfiguró el bot** y no se envió ninguna orden. Los números de las secciones 2–3 se mantienen y ahora están reproducidos.

---

## 7. Anexo A — Configuración del 8765: comprobación a nivel de proceso (histórico 2026-11-25)

> **Histórico.** Esta sección describe la foto sin listener de 2026-11-25. **No es el estado actual:** el 8765 está atendiendo con PID 16016 y config viva `8/300`; ver §1.0.

### 7.1 Comprobación a nivel de sistema operativo (histórico 2026-11-25)

Los sondeos HTTP del turno anterior **no eran prueba suficiente**: un `chrome-error` o un `Failed to fetch` solo demuestran que ese cliente no completó la carga (proxy de preview, origen opaco, caché de página de error). No demuestran que no haya un socket escuchando. La comprobación válida es la tabla de sockets y la de procesos.

| # | Comando (solo lectura) | Salida |
|---|---|---|
| C1 | `Get-NetTCPConnection -LocalPort 8765 -State Listen` | sin filas |
| C2 | `netstat -ano \| grep -E ":8765[^0-9]"` | `NO_8765_LINES` |
| C3 | `netstat -ano \| grep LISTENING \| grep -E ":(87[0-9][0-9])"` | solo `127.0.0.1:8778` (pid 3120) y `127.0.0.1:8790` (pid 10672) |
| C4 | `Get-CimInstance Win32_Process \| ? CommandLine -match 'run\.py\|8765\|YED_\|yedbot'` | solo el propio `bash.exe`/`powershell.exe` de la comprobación |
| C5 | `Get-CimInstance Win32_Process \| ? Name -match '^python'` | 11 procesos; **ninguno** ejecuta `run.py` |
| C6 | `ls profiles/live_8765/*.pid data/*.pid` | `No such file or directory` |

**Resultado histórico: no había ningún proceso atendiendo el 8765 el 2026-11-25.** No había socket en LISTEN, ni proceso con `run.py`/`8765` en su línea de comandos, ni PID file. **Hoy sí hay listener** (PID 16016, `8/300`): ver §1.0. Esta evidencia no describe el estado actual.

Lo que sí corre en la máquina es otro artefacto, y conviene decirlo para que no se confunda con el bot:

| Puerto | Proceso |
|---|---|
| 8775 / 8776 | `server.forward.supervisor` + `server.forward.arm` del arnés `2026-12-01_p1_filter025` (control / treatment) |
| 8778 | `server.forward.panel` |
| 8790 | `mnq_research.cli serve` |
| 8090 | `supervisor.py` de otro worktree |

Ninguno de ellos es el 8765 ni carga `data/config.json`.

### 7.2 Qué se puede y qué no se puede afirmar (histórico 2026-11-25)

- **Se puede afirmar:** que en el instante de la comprobación no había listener ni proceso en 8765, con la salida de C1–C6 como evidencia.
- **No se puede afirmar:** qué estaba corriendo "ahora" en el 8765. No hay nada que inspeccionar. Si el operador lo vio abierto antes, ese proceso ya no existe.
- **Fuente de esa foto:** `data/config.json`, con hash `9bf4f9c7…e29479f`. **Hoy no es la config viva:** el perfil `profiles/live_8765/config.json` sirve `8/300` con hash `1b981d…`; ver §1.0.

Evidencia machine-readable: `reports/backtest/8765_process_check_20261125.json` (comandos y salidas). El testigo HTTP anterior (`8765_live_config_check_20261125.json`) se conserva como registro de por qué ese método no bastaba.

### 7.3 Parámetros exactos leídos del fichero (histórico 2026-11-25)

En esa foto, `data/config.json` y `profiles/live_8765/config.json` coincidían campo a campo (`10/300`). **Hoy no coinciden:** la viva es `8/300`; ver §1.0. Valores históricos:

| Bloque | Parámetro | Valor leído |
|---|---|---|
| Universo | `instrument` / `reference_symbol` / `comparison_symbol` | `MNQ` / `NQ` / `ES` |
| Modo | `mode` | `paper` |
| ORB | `orb.start` / `orb.end` / `orb.max_width_pct` | `09:00` / `10:00` / `1.2` |
| SMT | `enabled` / `pivot_depth` / `window_minutes` / `tolerance_ticks` / `min_break_ticks` / `validity_minutes` | `true` / `5` / `60` / `8` / `2` / `120` |
| Setup | `setup_validity_minutes` | **`210`** |
| Setup | `retest_tolerance_ticks` / `retest_depth` | **`24`** / `1.0` |
| Setup | `entry_reference` / `or_retracement_pct` | `or_mid` / `0.382` |
| Setup | `sl_mode` / `sl_buffer_ticks` / `atr_period` / `atr_sl_mult` | `structural` / `4` / `14` / `1.2` |
| Setup | `tp_rr` / `structural_depth` | `3.0` / `3` |
| Riesgo | `initial_capital` / `risk_per_trade_pct` | `25000.0` / `1.0` |
| Riesgo | `max_contracts` | **`10`** |
| Riesgo | `max_sl_ticks` | **`300`** |
| Riesgo | `min_stop_or_ratio` | `0.0` |
| Riesgo | `max_trades_per_day` / `max_concurrent_positions` | `3` / `1` |
| Riesgo | `max_daily_loss_pct` / `max_daily_profit_pct` | `3.0` / `0.0` |
| Riesgo | `trade_window_start` / `trade_window_end` | `09:00` / `15:30` |
| Riesgo | `entry_exclusion_start` / `entry_exclusion_end` | **`""` / `""`** |
| Riesgo | `cooldown_minutes` / `no_trade_after_consecutive_losses` | `5` / `0` |
| Ejecución | `tick_size` / `tick_value` / `point_value` | `0.25` / `0.5` / `2.0` |
| Ejecución | `commission_per_contract_side` / `slippage_ticks` / `max_slippage_ticks` | `0.62` / `1` / `4` |
| Ejecución | `fill_model` / `simulate_partial_fills` | `next_open` / `false` |
| Feed | `provider` / `csv_path` | `csv` / `data/bars.csv` |
| Feed | `series_mode` / `exclude_roll_sessions` | `adjusted` / `true` |
| Feed | `replay_speed` / `loop_sessions` | **`8.0` / `true`** |
| Live | `broker` / `environment` / `live_enabled` | `none` / `demo` / **`false`** |

### 7.4 Diferencias exactas frente a la original establecida (histórico, base 10/300)

> **No es la comparación viva.** Esta tabla usa la base histórica `10/300`; la comparación de la config viva `8/300` con la original está en §1.0.

La original `5/200/150/12` solo difiere en **cuatro claves** de esa base histórica; todo lo demás es idéntico, incluida la ausencia de exclusión horaria.

| Clave | Original | Manual `10/300` (histórica) | Δ | Efecto mecánico |
|---|---:|---:|---|---|
| `risk.max_contracts` | 5 | **10** | ×2 | duplica el techo de tamaño; el sizing por 1 % sigue mandando, pero el tope deja de recortar |
| `risk.max_sl_ticks` | 200 | **300** | +100 | admite stops más anchos: más setups válidos y más riesgo por operación |
| `strategy.setup_validity_minutes` | 150 | **210** | +60 | el setup sigue vigente 3,5 h en vez de 2,5 h: entradas más tardías |
| `strategy.retest_tolerance_ticks` | 12 | **24** | ×2 | retest más laxo: acepta toques peores |
| `risk.entry_exclusion_start/end` | `""` | `""` | igual | sin filtro horario, igual que la original |

### 7.5 ¿Explican estas diferencias el rendimiento observado? (histórico, base 10/300)

Sí lo explican **mecánicamente**, pero no lo justifican **estadísticamente**:

| Métrica | Original | Manual `10/300` (histórica) | Δ |
|---|---:|---:|---:|
| Ops | 38 | **72** | +34 (+89,5 %) |
| Neto | 661,44 | **2.022,94** | +1.361,50 (+205,8 %) |
| PF | 1,13 | 1,22 | +0,09 |
| R medio | 0,13 | 0,18 | +0,05 |
| DD | 1.967,82 | **2.891,66** | +923,84 (+46,9 %) |
| DD % | 7,141 % | 9,793 % | +2,652 pp |
| RDD | 0,3361 | 0,6996 | +0,3635 |

- **El grueso del delta es frecuencia y tamaño, no calidad:** +34 operaciones y R medio que sube solo 0,05; PF +0,09. Los cuatro parámetros hacen que el bot **entre más y más tarde**, no que elija mejor.
- **El coste es drawdown:** +923,84 de DD, un +46,9 %, y DD % del 7,141 % al 9,793 %. Se gana más asumiendo bastante más riesgo, no explotando una ventaja nueva.
- **No es significativo:** bootstrap por bloques, IC 95 % `[−3.056,32; +6.965,66]`, p `0,6544`; el intervalo contiene cero. La config de disco **no es una mejora demostrada frente a la original**, es un cambio de agresividad dentro del ruido.
- **Y no es en vivo:** `feed.provider=csv`, `replay_speed=8.0`, `loop_sessions=true`. En esa foto, si el 8765 hubiera arrancado, habría reproducido `data/bars.csv` en bucle a 8×, en `paper`, con `broker=none`. Cualquier cifra del dashboard es un replay de las **mismas 362 sesiones** con las que se ajustó todo. No hay PnL real que valorar, y por eso no se puede hablar de rentabilidad realizada.

**Veredicto del anexo A (histórico):** en esa foto no había proceso atendiendo el 8765; la base de disco era `10/300/210/24` y, frente a la original, ganaba +205,8 % de neto a cambio de +46,9 % de DD, sin significación y sobre replay. **Hoy el 8765 sirve `8/300`; la comparación vigente es §1.0 y no hay ningún cambio que promover.**

---

## 8. Anexo B — Los seis vídeos: veredicto con evidencia

### 8.1 Métodos de extracción intentados

Se intentaron tres vías: `read_url` sobre la página de YouTube (**6/6**: metadatos, capítulos y descripción; transcripción completa en **4/6**); el proxy `r.jina.ai` (**2/2 sin transcripción**: devuelve la página, pero YouTube responde `401 Unauthorized` y no sirve transcripción); y los enlaces de la descripción (`tr.ee/*`, `s3.amazonaws.com/*`, `pastefy.app`, `paste.debian.net`, `minara.ai`, `t.me`), **leídos íntegros 6/6**, que es donde viviría cualquier regla. Los dos vídeos sin transcripción son `5i5lkg1vhlE` y `a2fCgb0wJag`; en ambos se leyó el **código y la guía enlazados**, que es el contenido operativo real: no queda ninguna duda sobre si contienen reglas.

### 8.2 Qué contiene cada uno

| # | Vídeo | Extracción | Contenido real | ¿Regla testeable? |
|---|---|---|---|---|
| 1 | `5i5lkg1vhlE` — Owen Parker | capítulos + guía enlazada | `tr.ee/M02dkf` → Telegraph "ETH Arbitrage Trading Bot": desplegar contenedor en un "Cloud IDE" de terceros, pegar `bot.py` de `pastefy.app`, desplegar contrato propio, **fondear con ≥2 ETH**, `start_bot()`/`stop_bot()`/`withdraw_liquidity()` | **NO** |
| 2 | `rN7pXgjnam0` — Peter Rush | transcripción completa | Sandwich/MEV: "pagar más gas para colarse delante y soltar una venta detrás". `s3.amazonaws.com/aiguide-page` sirve un `MultiHopSwap` de Uniswap V3 cuyo propio NatSpec dice *"No owner, no admin, no pause, no rescue"* | **NO** |
| 3 | `a2fCgb0wJag` — David Web3Developer | metadatos + guía enlazada | `tr.ee/1sxwXY` → Telegraph con `paste.debian.net/plainh/33f5a388`, que es **el mismo `MultiHopSwap`**, y `s3.amazonaws.com/open-contract/open`, un clon de Remix (compilador 0.8.4, `Injected Provider`) | **NO** |
| 4 | `qklXQosyZKI` — Miles High Club | transcripción + landing | Publicidad de Minara. La landing muestra **una regla explícita**: "Weekly Strongest 3 — 3 monedas más fuertes del top 30, semanal; vende cualquier posición −8 % desde entrada"; backtest 90 d, +40,7 % vs B&H +12,1 %, DD 10,30 %, Sharpe 1,84 | **NO para este bot** (cripto semanal, 90 días, dato del vendedor) |
| 5 | `atW53M8223I` — Peter Rush | transcripción completa | **Guion idéntico al #2**, re-subido con otro título; mismo `s3.amazonaws.com/aiguide-page` | **NO** |
| 6 | `wYmr5mKeUGo` — Setya Misteri | transcripción completa | 45 ops, 36/9, media ganada 105 vs media perdida 151, apuestas 100–200 sobre 500. `t.me/Tradex_ai_pocketbot` es solo una página de lanzamiento: sin reglas, sin precio, sin historial | **NO** |

### 8.3 Veredicto

**0 de 6 aportan una regla testeable para este bot.** Ninguno define entrada, stop, tamaño, salida ni filtro horario en los términos que el proyecto necesita (MNQ, ticks, R, ventana ET). La única regla explícita de todo el lote es la de Minara (momentum semanal + stop del 8 %), y no es trasladable: otro activo, otro marco temporal, 90 días de un solo tramo y cifras del propio vendedor.

Dos precisiones que evitan conclusiones por ausencia de datos:

- **El código publicado no hace lo que el vídeo dice.** El `MultiHopSwap` de los vídeos 2, 3 y 5 no tiene `owner`, ni `pause`, ni `rescue`, y **no puede front-run**: un contrato no lee la mempool. Es un envoltorio de swaps, no un bot de sandwich. El relato es falso incluso respecto a su propio código.
- **El riesgo real no está en el contrato, está en el contenedor.** La guía del vídeo 1 pide pegar `bot.py` en un "Cloud IDE" ajeno (`sfo3.digitaloceanspaces.com/cloudfast/workspace`) y fondear ≥2 ETH; ese `bot.py` (leído en `pastefy.app`) configura `PRIVATE_KEY` y un `owner` con `sweepFunds()` — el alias exacto de `withdraw_liquidity`. El código es un ejecutor de arbitraje real, pero corre con tu clave en infraestructura de terceros. Ese es el punto de extracción.

Ninguna de estas piezas se puede importar al proyecto: son otro mercado (on-chain, nivel de bloque), otra unidad de riesgo y otra latencia.

---

## 9. Anexo C — Mejoras históricas priorizadas, atadas a los parámetros de la config de disco (no adoptables)

### 9.1 De dónde sale la lista

La base histórica `manual 10/300/210/24` —**no** la config viva actual `8/300`— es la que se usó para todas las variantes de la sección 3: `max_contracts=10`, `max_sl_ticks=300`, `setup_validity_minutes=210`, `retest_tolerance_ticks=24` y `entry_exclusion_start/end` vacías. Las variantes no cambian de base, y la validación de §9.6 se ejecutó contra ella (`sha256 9bf4f9c7…e29479f`). **Ninguna es adoptable tras §9.5.1.**

Las palancas con delta nominal positivo en W1–W6 fueron **dos**, pero ninguna supera la puerta de selección: `risk.entry_exclusion_start/end` y `risk.min_stop_or_ratio`. Tocar `tp_rr`, `sl_buffer_ticks`, `setup_validity_minutes`, `max_contracts` o los límites diarios ya se probó y **no superó a la manual** (sección 3.6).

### 9.2 Criterio y prueba de concentración

Además de RDD, cada variante histórica pasó tres filtros:

1. **Regla W1/W4:** si el delta vive solo en W1 y W4, queda fuera. Ninguna lo hace: en W1 y W4 **todas pierden**.
2. **Leave-one-window-out sobre el delta:** se quita una ventana y se mira si el delta sigue positivo. Se exige sobrevivir a quitar **cualquiera** de las seis.
3. **Bootstrap de bloques sobre el delta** pareado por sesión: bloques móviles circulares de 20 sesiones (`ceil(sqrt(362))`), 10.000 remuestreos, semilla 20250102, IC 95 %.

#### 9.2.1 Tabla histórica: base y tres variantes a coste 1x y 2x (no adoptables)

Mismo motor, mismo dataset, mismo pareado por sesión. `1x` es la config de disco (0,62/lado, 1 tick de slippage); `2x` es el preset de coste que ya usa el repo (1,24/lado, 2 ticks).

| Régimen | Id | Ops | Neto | R medio | Δ neto | p (Δ) | IC 95 % del Δ | LOO mín | Semanas + |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| **1x** | **base (manual)** | 72 | 2.022,94 | 0,18 | — | — | — | — | — |
| 1x | `12:00–14:00` | 46 | 3.500,94 | 0,40 | +1.478,00 | 0,2794 | [−1.275,88; +4.157,26] | +543,68 | 4/6 |
| 1x | `min_stop_or_ratio=0,25` | 43 | 3.809,60 | 0,48 | +1.786,66 | 0,3324 | [−1.972,43; +5.265,76] | +289,52 | 3/6 |
| 1x | `11:30–12:30` | 48 | 3.340,90 | 0,40 | +1.317,96 | 0,4142 | [−2.032,79; +4.463,96] | +358,66 | 3/6 |
| **2x** | **base (manual)** | 72 | 1.436,88 | 0,16 | — | — | — | — | — |
| 2x | `12:00–14:00` | 46 | 3.186,38 | 0,38 | +1.749,50 | **0,2080** | [−993,33; +4.460,26] | **+778,36** | 4/6 |
| 2x | `min_stop_or_ratio=0,25` | 43 | 3.630,20 | 0,46 | +2.193,32 | 0,2388 | [−1.561,53; +5.690,59] | +615,54 | 3/6 |
| 2x | `11:30–12:30` | 48 | 2.991,78 | 0,38 | +1.554,90 | 0,3364 | [−1.810,29; +4.755,86] | +550,80 | 3/6 |

**Bootstrap corregido de esta tabla.** Los p e IC usan exactamente 362 sesiones por réplica y recortan el último bloque; el artefacto de coste anterior, con 380 sesiones por réplica, citaba 0,2656/0,1966 y queda reemplazado por 0,2794/0,2080. La sensibilidad completa 10/20/40 y el mínimo **0,1802** están en §12.1.

**Reprecio 2× solicitado (1,24/lado + 2 ticks, W1–W6).** Base `manual 10/300/210/24`, la base de la comparación; **no** es la config viva `8/300` del 8765. El coste se re-simula con el mismo motor; no se mezcla con las filas 1x.

| Brazo (2x) | Ops | Neto | PF | DD | Δ neto vs base | Δ PF | Δ DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| base manual 10/300 | 72 | 1.436,88 | 1,15 | 3.023,82 | — | — | — |
| 12:00–14:00 | 46 | 3.186,38 | 1,58 | 1.880,10 | **+1.749,50** | **+0,43** | **−1.143,72** |
| 11:30–12:30 | 48 | 2.991,78 | 1,58 | 1.330,86 | **+1.554,90** | **+0,43** | **−1.692,96** |

El coste 2× reduce el neto de la base **−586,06** y el de las exclusiones **−314,56** y **−349,12**; aun así, sus deltas netos siguen siendo **+1.749,50** y **+1.554,90**. No cambia el veredicto: ambas siguen **NO PROMOVER** y sin significación. Artefactos: `_delta_x2_manual_base.json`, `_delta_x2_excl_1200_1400_rerun.json`, `_delta_x2_excl_1130_1230_rerun.json` y `validacion_delta_cost_regimes_20261126.json`. No se tocó el 8765 ni el holdout.

Controles de reproducción: la base a 2x da **72 / 1.436,88 / PF 1,15 / DD 3.023,82**, idéntica a `EXPECTED_BASE_COSTX2`; `min_stop_or_ratio=0,25` a 2x da **43 / 3.630,20 / PF 1,86 / DD 1.706,58**, idéntica a `_manual_stopor025_costx2_w1_w6.json`.

**Mensaje único.** Los tres deltas **sobreviven y de hecho se amplían** al doblar costes, así que el delta **no es un artefacto de coste** (aunque eso, por sí solo, tampoco es prueba de edge: §9.7); pero **ninguno alcanza significación estadística, ni a 1x ni a 2x** (los seis IC incluyen cero), de modo que la conclusión operativa sigue siendo **no promover nada**. La palanca de rentabilidad de este bot **no está en estas exclusiones horarias**.

**Lectura del contraste.**

- **Los tres deltas crecen al doblar costes, no se erosionan:** +271,50 (`12:00–14:00`), +406,66 (`0,25`) y +236,94 (`11:30–12:30`). El mecanismo es simple: los filtros recortan 24–29 operaciones de 72, y cada operación que desaparece deja de pagar comisión y slippage. La base pierde **−28,97 %** de su neto al pasar a 2x (2.022,94 → 1.436,88); las variantes pierden **−8,99 %**, **−4,71 %** y **−10,45 %**. La exclusión no es un artefacto de costes.
- **Los p mejoran en los tres** (0,2794→0,2080; 0,3324→0,2388; 0,4142→0,3364) y el LOO mejora en los tres (+543,68→+778,36; +289,52→+615,54; +358,66→+550,80). El orden **no se invierte**: se refuerza.
- **Pero ninguno de los seis intervalos excluye el cero**, ni a 1x ni a 2x. El mejor caso, `12:00–14:00` a 2x, sigue con IC [−993,33; +4.460,26]. Con 43–48 operaciones el diseño no tiene potencia para separar deltas de 1.500–2.200 USD de la variabilidad por bloques.
- **Conclusión:** el contraste de coste **refuerza la decisión de no promover nada** y deja claro que la palanca de rentabilidad de este bot **no está en estas exclusiones horarias**. Que el delta sobreviva a 2x descarta que sea un artefacto de coste, pero no lo convierte en evidencia suficiente.

`excl_1130_1330` no entra en la tabla de §9.2.1, que solo compara tres candidatas; sí figura en §9.9.1, donde su 2× ya está repreciado (**2.975,14 / DD 1.421,08 / RDD 2,0936 / Δ +1.538,26**) sin backtest nuevo. Sigue descartada por concentración (LOO −316,26).

**Cambio respecto a la sección 3:** `excl_1130_1330` **sale de la lista**. Su delta es 126,8 % de una sola ventana, al quitarla se vuelve −316,26, tiene 36 operaciones y W5 con 0 ops.

### 9.3 Lista histórica (rentabilidad por unidad de riesgo; gated/no adoptable)

> **No es una lista de recomendaciones.** §9.5.1 deja **0/2** y H1 sellado; estas variantes se conservan solo como evidencia medida in-sample.

**`excl_1130_1230`.** Mejor DD y mejor RDD de los tres; **el delta más débil y sin significación** (p 0,4142 a 1x, 0,3364 a 2x).

```json
"risk": { "entry_exclusion_start": "11:30", "entry_exclusion_end": "12:30" }
```

| Ops | Neto | PF | DD | DD % | R medio | RDD | Δ vs manual |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 48 | **3.340,90** | 1,67 | **1.259,18** | 4,31 % | 0,40 | **2,6532** | +1.317,96 |

- **Efecto esperado:** +1.317,96 de neto y −1.632,48 de DD frente a la manual de disco a 1x, recortando 24 de 72 operaciones. Es el **DD más bajo** de las tres (1.259,18) y la mejor RDD (2,6532).
- **A 2x:** 48 ops / **2.991,78** / R medio 0,38 / DD 1.330,86; delta **+1.554,90**, p 0,3364, IC [−1.810,29; +4.755,86], LOO mínimo +550,80. Sobrevive al coste, pero sigue sin superar el bootstrap.
- **Riesgo:** W3 sigue perdiendo −1.201,28 con PF 0,18; el 72,8 % del delta está en W5 (64,6 % a 2x); es la de peor p en ambos regímenes.
- **Estado:** gated/no adoptable. `match` 4/4, x2 y bootstrap hechos, pero p 0,3364 y RC25 0,5470 no pasan; **no se lleva a forward**. No se toca el 8765.

**`excl_1200_1400` (histórico, gated).** El mejor situado: mejor p, mejor leave-one-out y 4/6 ventanas positivas. **Sin significación en ningún régimen** (IC 1x [−1.275,88; +4.157,26]; 2x [−993,33; +4.460,26]).

```json
"risk": { "entry_exclusion_start": "12:00", "entry_exclusion_end": "14:00" }
```

46 ops / 3.500,94 / PF 1,65 / DD 1.835,30 / RDD 1,9076 / Δ +1.478,00 a 1x. Es el **mayor neto de las exclusiones puras**, el de mejor p (0,2794), mejor leave-one-out (+543,68) y **4 de 6 ventanas positivas**.

**A 2x:** 46 ops / **3.186,38** / R medio 0,38 / DD 1.880,10; delta **+1.749,50**, p **0,2080**, IC [−993,33; +4.460,26], LOO **+778,36**. Es el que mejor se comporta al doblar costes: mejor p de los seis casos y la menor pérdida relativa (−8,99 % frente al −28,97 % de la base). **Sin significación en ninguno de los dos regímenes.**

Riesgo: 99,6 % del delta en W5+W6 a 1x (55,5 % en la mejor ventana a 2x), DD 1.835,30–1.880,10 cerca del límite de 2.000, W4 PF 10,44 con 9 ops. **Estado: gated/no adoptable; no se lleva a forward.**

**`manual + min_stop_or_ratio=0,25`.** Mayor neto absoluto, pero con confusión de sizing.

```json
"risk": { "min_stop_or_ratio": 0.25 }
```

43 ops / **3.809,60** base (Δ +1.786,66) y **3.630,20** a coste x2 (Δ +2.193,32) / PF 1,92 base / DD 1.660,04 / RDD 2,2949 base y 2,1272 x2. Ya tiene reprecio x2 y lock pre-registrado. Riesgo: W5 pasa de 6 a 0 ops y aporta el **83,8 %** del delta base; el filtro cambia el sizing (todas las aceptadas con qty ≤5), así que el delta mezcla selección y tamaño; el lock está en `can_execute=false` y falta la captura prospectiva. Bootstrap del Δ base: p 0,3324, IC [−1.972,43; +5.265,76]; LOO mínimo +289,52. **A 2x:** 43 ops / 3.630,20 / R medio 0,46 / DD 1.706,58; p 0,2388, IC [−1.561,53; +5.690,59], LOO +615,54.

**Estado: gated/no adoptable.** No se ejecuta la fase 0 ni el forward descrito en `docs/MANUAL_FILTER_STOP_OR_025_FORWARD.md`; el lock sigue `can_execute=false` y H1 no se toca.

### 9.4 Ranking histórico y respuesta directa

Los tres candidatos se re-ejecutaron a 1x y a 2x con la base de disco (`sha256 9bf4f9c7…e29479f`). **Ninguno supera el bootstrap del delta en ninguno de los dos regímenes**: los seis intervalos contienen cero. El orden, por tanto, **no es una promoción ni una cola de forwards: ninguna se lleva**.

Criterio de orden, aplicado igual a los dos regímenes: **primero el p del bootstrap del delta** (más bajo = relativamente mejor; ninguno es significativo), **después el leave-one-window-out**. Con ese criterio el orden es el mismo a 1x y a 2x, que es justo lo que se busca en una decisión de coste.

| # | Cambio exacto | p 1x | p 2x | LOO 1x | LOO 2x | Δ 2x | Estado |
|---:|---|---:|---:|---:|---:|---:|---|
| **1** | `12:00–14:00` | **0,2794** | **0,2080** | +543,68 | **+778,36** | +1.749,50 | **GATED/no adoptable**: mejor p y LOO, sin significación |
| 2 | `min_stop_or_ratio=0,25` | 0,3324 | 0,2388 | +289,52 | +615,54 | **+2.193,32** | **GATED/no adoptable**: mayor neto, delta concentrado en W5 |
| 3 | `11:30–12:30` | 0,4142 | 0,3364 | +358,66 | +550,80 | +1.554,90 | **GATED/no adoptable**: mejor DD/RDD, peor p |
| — | `11:30–13:30` | 0,5468 | 0,4406 | **−316,26** | **−39,52** | +1.538,26 | **DESCARTADA/gated** por concentración |

**Qué cambia respecto al ranking anterior y qué no.** `12:00–14:00` se mantiene primero y mejora su p relativo al doblar costes (0,2080 frente a 0,2388 y 0,3364). El cambio es en el segundo puesto: **`min_stop_or_ratio=0,25` adelanta a `11:30–12:30`**, porque su delta aguanta mejor el coste (+406,66 frente a +236,94) y su p es mejor en los dos regímenes. `11:30–12:30` conserva el mejor DD y la mejor RDD de nivel (1.259,18 / 2,6532 a 1x), pero **su delta es el más débil de los tres a 1x y a 2x**, y es el que más depende de W5.

**Ninguna se promueve, ni a 1x ni a 2x.** Los seis intervalos cruzan cero. El contraste de costes no cambia esa conclusión: la refuerza. Que los tres deltas crezcan al doblar costes demuestra que no son un artefacto de coste, pero no los convierte en significativos. El análisis intradía de §9.7 muestra además que el delta de las dos ventanas sale de un único bloque de 30 minutos; por eso este ranking **no se traduce en ninguna recomendación de forward**: las tres ventanas se descartan como candidatas.

**Si el criterio fuese neto puro**, el orden sería `min_stop_or_ratio=0,25` (3.809,60 a 1x / 3.630,20 a 2x), `12:00–14:00` (3.500,94 / 3.186,38) y `11:30–12:30` (3.340,90 / 2.991,78). Se descarta como criterio porque el mayor neto es también el que mezcla selección y sizing y el que concentra el 71,9–83,8 % de su delta en W5.

### 9.5 Lo que no entra (ruido o ya descartado)

- **`excl_1130_1330`:** fuera por leave-one-window-out negativo (−316,26) y 36 ops.
- **`excl_1100_1300`:** RDD 4,98 pero 26 ops y W5=0; demasiado pequeña.
- **Cualquier ajuste de `tp_rr`, `sl_buffer_ticks`, `setup_validity_minutes`, `max_contracts`, límites diarios o `min_range_ticks`:** ya probado, ninguna supera a la manual (sección 3.6). Insistir sería sobreajuste.
- **`excl_1130_1330 + sl_200`:** 17 ops, ruido.
- **Añadir trades en W1/W4:** es exactamente el patrón que la regla excluye; ninguna propuesta de esta lista lo hace.

### 9.5.1 Test de selección antes de H1: Reality Check N=25 y bootstrap por sesión

> **Puerta vigente.** Este veredicto prevalece sobre §3, §9.3, §9.4 y la lista histórica de §11.6. **0/2 hipótesis pasan; H1 sigue sellado.**

**Alcance.** Se aplica el test de selección ya materializado en `reports/autoloop/reality_check_25.json` (25 variantes, W1–W6, 362 sesiones, bloques móviles de 20 sesiones, 10.000 remuestras, semilla 20250102) a los dos candidatos que seguían abiertos: `excl_1130_1330` y el filtro `min_stop_or_ratio=0,25`. No se reejecutó ningún backtest, no se tocó el 8765 y no se abrió H1.

**Resultado de familia.** El Reality Check con las 25 variantes da **p = 0,5470**; el contraste absoluto contra cero da **p = 0,2244**. El mejor candidato nominal es `excl_1200_1400` (p individual 0,2838), y aun así no supera la familia. El RC25 es un p **de familia**, no un p por candidato: sirve para decidir si alguna de las 25 destaca, no para rescatar a una concreta.

| Candidato | Base | Ops | Neto | p nominal | Corrección N=25 | RC25 familia | Veredicto H1 |
|---|---|---:|---:|---:|---:|---:|---|
| **`excl_1130_1330`** | manual `10/300` | 36 | **3.203,82** | **0,5648** (individual; canónica §9.9.1 **0,5468 / 0,4406**) | **1,0** (Bonferroni) | **0,5470** | **NO** |
| **`min_stop_or_ratio=0,25`** | manual `10/300` (candidato de §9.3) | 43 | **3.809,60** 1x / **3.630,20** 2x | **0,3324 / 0,2388** (Δ) | **1,0** (Bonferroni) | n/a: no está en las 25 | **NO** |
| **`min_stop_or_ratio=0,25`** | P2 `10/200` (test de selección) | 17 aceptadas | **4.202,20** | **0,0060** (selección, una cola) | **0,15** (×25) | **0,5470** (referencia de familia) | **NO** |

**`excl_1130_1330`.** 36 ops, neto **3.203,82**, PF **1,90**, DD **1.376,54**, RDD **2,3274**; Δ neto **+1.180,88**. Su p individual es **0,5648**, Bonferroni con 25 pruebas lo lleva a **1,0**, y el RC25 de familia es **0,5470**. Además, su RDD tiene IC 95 % **[−0,35; 12,74]** y el ΔRDD **[−1,00; 9,90]**, ambos con cero; el neto sin top-3 es **1.105,14**. Ya estaba descartada por LOO **−316,26** (§9.5); el test de selección confirma que **no se lleva a H1**. El 2× ya está repreciado (2.975,14 / DD 1.421,08 / RDD 2,0936); no se reejecutó backtest.

**Filtro `0,25`.** No forma parte de las 25 variantes, así que no se le puede asignar un p de familia RC25 propio. Se testea en sus dos bases ya existentes, sin mezclarlas:

- **Sobre la manual `10/300` (43 ops, el candidato de §9.3):** p del Δ **0,3324** a 1x y **0,2388** a 2x; corregido por 25 pruebas, **1,0**. No hay evidencia de selección; W5 pasa de 6 a 0 ops y el filtro cambia el sizing, así que el delta mezcla selección y tamaño.
- **Sobre P2 `10/200` (17 aceptadas, test de selección):** p de selección **0,0060** nominal, pero la corrección por las 25 variantes lo deja en **0,15** (0,156 si se cuenta el propio filtro, N=26). El neto sin top-3 es **2.045,08**, con IC 95 % **[−1.002,06; 5.854,85]**, que incluye cero; la cobertura es 4/6 trimestres y W5/W6 quedan sin operaciones. **No se promueve.**

**Puerta H1.** Ninguno de los dos candidatos pasa la puerta de selección: `excl_1130_1330` tiene RC25 **0,5470** y p individual **0,5648** (reality check; p canónica §9.9.1 **0,5468**); el filtro 0,25 externo queda en **1,0** sobre la manual o **0,15** en el test de selección P2. **0/2 pasan.** H1 sigue **sellado y no ejecutado**; no se gasta en ninguna de las dos hipótesis.

**Fuentes y hashes.** `reality_check_25.json` (`ec028980…72db`), `filter025_selection_concentration.json` (`f170445c…fbe1`) y `coste_1x_2x_20261125.json` (`cef56abc…b090`). Los tres declaran `holdout_used=false`; el RC25 no reejecuta backtests y el test del filtro usa solo operaciones ya registradas.

### 9.6 Validación histórica ejecutada (reproducción, bootstrap y leave-one-window-out)

**Método.** `research/validate_delta.py` re-ejecuta W1–W6 en proceso aislado con la config de disco y guarda cada operación con su sesión y su ventana. Es el equivalente de `research/verify_variant.py`; se usa éste porque `verify_variant` escribe un único `verificacion.json` compartido y no expone las operaciones necesarias para parear el delta por sesión. **Ocho corridas** (cuatro configuraciones × dos regímenes de coste) en dos tandas paralelas de ~17 min, mismo dataset (`data/bars.csv`), misma config (`9bf4f9c7…e29479f`), sin DB y sin puertos.

**Modelo de coste aplicado.** El motor cobra `fees = commission_per_contract_side * 2 * qty` (ida y vuelta por contrato, `server/execution.py:359`) y aplica un slippage adverso de `min(slippage_ticks, max_slippage_ticks) * tick_size` en entrada y salida (`execution.py:50-52`). Base = 0,62/lado + 1 tick. `2x` = 1,24/lado + 2 ticks: **el preset que ya usa el repo** (`queue.json` id `cost_x2` y `_manual_stopor025_costx2_w1_w6.py`), con los dos componentes escalados a la vez y la misma vara para base y variantes. No se resta coste a posteriori: el slippage mueve el precio de fill, cambia `qty` (sizing por 1 %) y puede alterar si toca SL/TP, así que **cada régimen re-simula** las cuatro configuraciones.

**Reproducción (control).** Las cuatro corridas coinciden al céntimo con los artefactos publicados:

| Régimen | Id | Ops | Neto | PF | DD | RDD | Referencia | ¿Coincide? |
|---|---|---:|---:|---:|---:|---:|---|---|
| 1x | `manual_base` | 72 | 2.022,94 | 1,22 | 2.891,66 | 0,6996 | `resultados.jsonl` | Sí |
| 1x | `excl_1200_1400` | 46 | 3.500,94 | 1,65 | 1.835,30 | 1,9076 | `resultados.jsonl` | Sí |
| 1x | `excl_1130_1230` | 48 | 3.340,90 | 1,67 | 1.259,18 | 2,6532 | `resultados.jsonl` + `verificacion.json` | Sí |
| 1x | `stop_or_025` | 43 | 3.809,60 | 1,92 | 1.660,04 | 2,2949 | `_live_filter025_w1_w6.json` | Sí |
| 2x | `manual_base` | 72 | 1.436,88 | 1,15 | 3.023,82 | 0,4752 | `EXPECTED_BASE_COSTX2` | Sí |
| 2x | `excl_1200_1400` | 46 | 3.186,38 | 1,58 | 1.880,10 | 1,6948 | sin referencia previa | — |
| 2x | `excl_1130_1230` | 48 | 2.991,78 | 1,58 | 1.330,86 | 2,2480 | sin referencia previa | — |
| 2x | `stop_or_025` | 43 | 3.630,20 | 1,86 | 1.706,58 | 2,1272 | `_manual_stopor025_costx2_w1_w6.json` | Sí |

**Sensibilidad por semanas (delta vs base, mismo dataset, 1x y 2x lado a lado):**

| Ventana | `11:30–12:30` 1x | 2x | `12:00–14:00` 1x | 2x | `0,25` 1x | 2x |
|---|---:|---:|---:|---:|---:|---:|
| W1 | −289,56 | −220,12 | −506,18 | −410,86 | −566,42 | −416,34 |
| W2 | +439,64 | +464,28 | −61,20 | −17,40 | −87,96 | −40,92 |
| W3 | −113,06 | −43,62 | +349,02 | +398,04 | +524,28 | +571,56 |
| W4 | −349,80 | −338,60 | +224,20 | +234,90 | 0,00 | 0,00 |
| W5 | +959,30 | +1.004,10 | +537,84 | +573,68 | +1.497,14 | +1.577,78 |
| W6 | +671,44 | +688,86 | +934,32 | +971,14 | +419,62 | +501,24 |
| **Total** | **+1.317,96** | **+1.554,90** | **+1.478,00** | **+1.749,50** | **+1.786,66** | **+2.193,32** |
| Ventanas positivas | 3/6 | 3/6 | 4/6 | 4/6 | 3/6 | 3/6 |
| Mejor ventana | W5, 72,8 % | W5, 64,6 % | W6, 63,2 % | W6, 55,5 % | W5, 83,8 % | W5, 71,9 % |
| LOO mínimo | +358,66 | +550,80 | **+543,68** | **+778,36** | +289,52 | +615,54 |
| IC 95 % del Δ | [−2.032,79; +4.463,96] | [−1.810,29; +4.755,86] | [−1.275,88; +4.157,26] | [−993,33; +4.460,26] | [−1.972,43; +5.265,76] | [−1.561,53; +5.690,59] |
| p (dos colas) | 0,4142 | 0,3364 | **0,2794** | **0,2080** | 0,3324 | 0,2388 |

**Bootstrap.** Bloques móviles circulares sobre la serie de delta diario pareado (misma sesión en base y variante), 20 sesiones por bloque, 10.000 remuestreos, semilla 20250102. Se corrieron dos denominadores: las 362 sesiones del calendario (días sin operaciones = 0) y solo las 72 sesiones activas. Ambos coinciden en la conclusión: **ningún intervalo excluye el cero**. Los p son percentiles de dos colas, no p exactos.

**Corrección de construcción.** Cada réplica usa exactamente 362 sesiones; el último bloque se recorta. El cálculo anterior del artefacto de coste usaba 380 (19×20) y daba 0,2656/0,1966; la tabla usa los p corregidos 0,2794/0,2080. La sensibilidad 10/20/40, con mínimo 0,1802, está en §12.1.

**Lectura.** Ninguna de las tres propuestas es demostrable con esta muestra, ni a 1x ni a 2x. Las tres sobreviven a quitar cualquier ventana en ambos regímenes, lo que descarta que el efecto viva en un solo bloque **del calendario** —justo lo que sí ocurría con `excl_1130_1330`—, y los tres deltas **crecen** al doblar costes, lo que descarta que sean un artefacto de coste. Pero el bootstrap dice que un delta de 1.300–2.200 USD es indistinguible de cero con 43–48 operaciones. La conclusión operativa es **no promover ninguna**; el análisis intradía de §9.7 descarta además las ventanas como candidatas a forward.

Artefactos 1x: `reports/autoloop/validacion_delta_20261125.json`, `.log`, `_delta_dump_*.json`, `_delta_calendar.json`. Artefactos 1x/2x: `reports/autoloop/coste_1x_2x_20261125.json` (tabla, bootstrap y LOO de los dos regímenes, más el `cost_model`), `coste_1x_2x_20261125.log` y `coste_1x_2x_CORRIDAS.log` (fórmula, las ocho corridas y el análisis), `_delta_x2_*.json` y `_delta_x2_*.log`.

#### 9.6.1 Verificación por re-ejecución de las filas 2x de las dos exclusiones

Las filas a 2x de las **dos exclusiones** (`12:00–14:00` y `11:30–12:30`) en §9.2.1, §9.3, §9.4 y §9.6 **no son dumps heredados**: se re-ejecutaron el **2026-11-25 de 22:40:50 a 22:48:14 UTC** con el mismo harness y el coste aplicado por *override* en memoria (`--mult 2` → `cost_patch {commission_per_contract_side: 1.24, slippage_ticks: 2}`), sin escribir ninguna config. La fila 2x de `min_stop_or_ratio=0,25` **no forma parte de esta re-ejecución**: viene de otra corrida (`reports/backtest/_manual_stopor025_costx2_w1_w6.py`) y se contrasta contra su propio artefacto, no contra estas dos corridas.

```bash
python research/validate_delta.py dump --id excl_1200_1400 --out reports/autoloop/_delta_x2_excl_1200_1400_rerun.json --mult 2
python research/validate_delta.py dump --id excl_1130_1230 --out reports/autoloop/_delta_x2_excl_1130_1230_rerun.json --mult 2
```

Metadatos de las corridas nuevas: `cost_mult: 2`, `cost_patch {1.24, 2}`, `config_sha256 9bf4f9c7…e29479f` (idéntico al de disco), 6 ventanas W1–W6 con 54/61/63/63/60/61 = 362 sesiones.

| Comprobación | `12:00–14:00` | `11:30–12:30` |
|---|---|---|
| Ops | 46 = 46 | 48 = 48 |
| Neto | 3.186,38 = 3.186,38 | 2.991,78 = 2.991,78 |
| PF | 1,58 = 1,58 | 1,58 = 1,58 |
| DD | 1.880,10 = 1.880,10 | 1.330,86 = 1.330,86 |
| R medio | 0,38 = 0,38 | 0,38 = 0,38 |
| Ventanas W1–W6 | idénticas una a una | idénticas una a una |
| Operaciones (entrada, salida, precio, qty, pnl, R) | 46/46 idénticas | 48/48 idénticas |
| JSON completo | igual salvo `seconds` (tiempo de ejecución) e `id` (uuid) | igual salvo `seconds` e `id` |

Delta por ventana reproducido: `12:00–14:00` W1 −410,86 / W2 −17,40 / W3 +398,04 / W4 +234,90 / W5 +573,68 / W6 +971,14 = **+1.749,50**; `11:30–12:30` W1 −220,12 / W2 +464,28 / W3 −43,62 / W4 −338,60 / W5 +1.004,10 / W6 +688,86 = **+1.554,90**. Coinciden con §9.6 y con la baseline manual a 2x (1.436,88 / 72 ops / DD 3.023,82).

**Conclusión:** las filas 2x de las dos exclusiones en §9.2.1, §9.3, §9.4 y §9.6 quedan **verificadas por re-ejecución**; no hubo discrepancia que corregir en ellas. La fila 2x de `min_stop_or_ratio=0,25` queda **fuera de esta re-ejecución** y conserva su referencia de corrida propia. `data/config.json` conserva `9bf4f9c7…e29479f`; la config viva `profiles/live_8765/config.json` conserva `1b981d…`; el 8765 no se tocó y H1 no se ejecutó.

Artefactos nuevos: `_delta_x2_excl_1200_1400_rerun.json` / `.log` y `_delta_x2_excl_1130_1230_rerun.json` / `.log`.

### 9.7 ¿Edge real o sobreajuste? (detalle histórico; resumen y decisión en §12.4)

**Pregunta.** Las tres exclusiones horarias mejoran el neto in-sample. ¿Capturan un efecto del mercado o recortan un tramo elegido después de ver la muestra?

**Método.** `research/intraday_buckets.py` lee las 72 operaciones ya volcadas de `manual_base` (`_delta_dump_manual_base.json`), convierte `entry_ts` a hora ET y agrupa por franjas de 30 minutos. No re-simula, no usa DB ni procesos. Artefacto: `reports/autoloop/franjas_intradia_20261125.json`.

**PnL por franja de 30 min (hora de entrada, ET):**

| Franja ET | Ops | PnL | Media | Win |
|---|---:|---:|---:|---:|
| 10:00–10:30 | 2 | +1.033,32 | +516,66 | 100 % |
| 10:30–11:00 | 7 | −181,86 | −25,98 | 29 % |
| 11:00–11:30 | 14 | +664,04 | +47,43 | 50 % |
| 11:30–12:00 | 15 | +727,30 | +48,49 | 33 % |
| **12:00–12:30** | **9** | **−2.007,26** | **−223,03** | **0 %** |
| 12:30–13:00 | 8 | −15,08 | −1,88 | 25 % |
| 13:00–13:30 | 4 | +153,90 | +38,47 | 50 % |
| 13:30–14:00 | 5 | +390,44 | +78,09 | 40 % |
| 14:00–14:30 | 3 | +829,44 | +276,48 | 67 % |
| 14:30–15:00 | 4 | +490,92 | +122,73 | 50 % |
| 15:00–15:30 | 1 | −62,22 | −62,22 | 0 % |
| **Total** | **72** | **+2.022,94** | +28,10 | 36,11 % |

**El bloque que se lleva todo el delta es 12:00–12:30.** Es el único tramo con pérdida material: los otros negativos son 10:30–11:00 (−181,86), 12:30–13:00 (−15,08) y 15:00–15:30 (−62,22), y ninguno se acerca. 9 operaciones, **9/9 `stop_loss`**, −2.007,26, 0 % de acierto, media −223,03 y R medio −1,02. Las 9 caen en **9 sesiones distintas** (2025-02-11 → 2026-05-07) repartidas en W1, W2, W3, W4 y W6: no es un día malo, es un patrón de 15 meses.

**Los dos candidatos son recortes del mismo bloque, y además regalan beneficio.**

- `11:30–12:30` = +727,30 (15 ops de 11:30–12:00) − 2.007,26 = **−1.279,96**.
- `12:00–14:00` = −2.007,26 + 529,26 (17 ops de 12:30–14:00) = **−1.478,00**.

Ninguna excluye "una franja mala": cada una excluye el bloque de 9 stops **y** una hora rentable. Excluir solo `12:00–12:30` daría 4.030,20 con 63 operaciones, más que cualquiera de las dos. Cuanto más se estrecha la ventana alrededor del bloque malo, mejor "funciona": es el gradiente de sobreajuste, no un efecto de familia. El "4 de 4 ventanas vecinas mejoran" del registro del autoloop (`reports/autoloop/resumen.md`), que parecía robustez familiar, es trivial bajo esta luz: las cuatro cubren el mismo bloque.

**Placebo de ±30 min.** Misma regla, ventana de 2 h desplazada media hora:

| Ventana 2 h | Ops | PnL |
|---|---:|---:|
| 10:30–12:30 | 45 | −797,78 |
| 11:00–13:00 | 46 | −631,00 |
| 11:30–13:30 | 36 | −1.141,14 |
| **12:00–14:00** | 26 | **−1.478,00** |
| **12:30–14:30** | 20 | **+1.358,70** |
| 13:00–15:00 | 16 | +1.864,70 |

Media hora cambia el signo y unos 2.837 USD. Una regla estructural no debería depender del borde.

**Por qué ganar a 2x no valida la regla.** Un filtro que elimina operaciones perdedoras *in-sample* siempre mejora al subir costes, porque esas operaciones ya pagaban su comisión y su slippage. El contraste 1x/2x de §9.2.1 mide la sensibilidad al coste del libro que queda, no la validez de la regla que lo seleccionó. Que los deltas crezcan a 2x es un hecho, pero **no** es evidencia de edge: la evidencia tendría que venir de fuera de muestra.

**Contrapeso honesto.** 9/9 stops con mecanismo verosímil (el tramo de menor liquidez del mediodía; entradas ORB+retest que se giran) no es ruido blanco. Bajo la win rate base del 36,11 %, la probabilidad de 0 aciertos en 9 es 1,8 %; habiendo probado ~25 variantes, la probabilidad de encontrar al menos una franja así por azar ronda el 36 %. Con n=9 y p 0,20–0,40 en el contraste de la regla, no alcanza para promover nada.

**Comparación con no cambiar nada y con P1.**

| Opción | Ops | Neto 1x | Neto 2x | DD | RDD 1x | Evidencia |
|---|---:|---:|---:|---:|---:|---|
| No cambiar nada `10/300/210/24` | 72 | **2.022,94** | 1.436,88 | 2.891,66 | 0,6996 | — (DD > 2.000: falla PM5) |
| P1 `5/200/210/24` | 46 | 1.992,26 | **1.607,02** | **1.947,82** | 1,0228 | Un juego de parámetros, sin búsqueda de ventana; domina a 2x (§9.9) |
| `12:00–14:00` | 46 | 3.500,94 | 3.186,38 | 1.835,30 | 1,9076 | p 0,2794 / 0,2080; delta = un bloque de 30 min |
| `11:30–12:30` | 48 | 3.340,90 | 2.991,78 | 1.259,18 | 2,6532 | p 0,4142 / 0,3364; delta = el mismo bloque |
| `min_stop_or_ratio=0,25` | 43 | 3.809,60 | 3.630,20 | 1.660,04 | 2,2949 | p 0,3324 / 0,2388; confusor de sizing |

Los p de esta tabla son los corregidos; el rango de sensibilidad de `12:00–14:00` es **0,1802–0,2494** y el antiguo `0,1966` usaba 380 sesiones por réplica; queda sustituido por **0,2080**. P1 no sube neto: pierde 30,68 (−1,5 %) y compra 943,84 de DD (−32,6 %). Es una decisión de presupuesto de riesgo, no de rentabilidad. Datos de P1: `docs/pre_registro_sl200_10c_vs_p1.lock.json`, bloque `historical_motivation.p1`.

**Decisión operativa.**

1. **Descartar las tres ventanas horarias** (`11:30–12:30`, `12:00–14:00`, `11:30–13:30`) como candidatas a promoción. Su delta es un único bloque de 9 operaciones y no sobrevive al placebo.
2. **No gastar un forward dedicado** (los locks van a 3 años) en una regla cuyo signo depende de mover el reloj 30 minutos.
3. **No validar ni llevar `12:00–12:30`**: queda solo como diagnóstico. No se pre-registra una regla nueva, no se usa el arnés forward y no se abre H1. Cualquier reapertura exigiría un pre-registro independiente y una muestra nueva; esta no sirve.
4. **No hay cambio que hacer hoy.** P1 es una mejora de **riesgo** histórica, no de rentabilidad, y queda **gated/no adoptable**: a 1x deja el DD en 1.947,82 (< 2.000) a cambio de 30,68 de neto; a 2x gana 170,14 de neto, pero su DD 2.044,14 **incumple PM5** (§9.9). `min_stop_or_ratio=0,25` tampoco se promueve.
5. **También se descarta `5/300/210/24`** (§9.8): 1.543,42 con DD 2.535,02, dominada por P1.
6. **El 8765 no se toca**: ni config, ni proceso, ni órdenes.

### 9.8 Normalización de tamaño: la corrida exacta `5/300/210/24`

Faltaba el artefacto para separar tamaño de stop. Ejecutado con el mismo harness (`research/validate_delta.py dump --id contracts_5 --patch '{"risk":{"max_contracts":5}}'`), W1–W6, 362 sesiones, misma config de disco (`9bf4f9c7…e29479f`) y mismos costes (0,62/lado + 1 tick; y el régimen 2x aparte). No se añadió ningún id a `queue.json`: el parche va en línea y queda grabado en el dump.

**La secuencia es idéntica:** las 72 operaciones coinciden una a una en `entry_ts`, `exit_ts`, precio y motivo de salida; solo cambia el tamaño. **17 operaciones se recortan** (de 6–10 contratos a 5); las otras 55 mantienen su tamaño, y 21 acaban en 5 porque 4 ya lo tenían.

| Config | Ops | Neto 1x | DD | RDD 1x | Neto 2x | DD 2x |
|---|---:|---:|---:|---:|---:|---:|
| `10/300/210/24` (manual) | 72 | 2.022,94 | 2.891,66 | 0,6996 | 1.436,88 | 3.023,82 |
| **`5/300/210/24` (nueva)** | 72 | **1.543,42** | **2.535,02** | **0,6088** | **1.131,32** | **2.642,54** |
| `5/200/210/24` (P1) | 46 | 1.992,26 | 1.947,82 | 1,0228 | **1.607,02** | **2.044,14** |
| `10/200/210/24` (M-SL200) | 46 | 2.471,78 | 2.304,46 | 1,0726 | 1.971,06 | 2.425,42 |

Bootstrap del delta `5/300` vs manual: **1x −479,52** (p 0,5118; IC [−1.910,07; +819,39]; LOO mínimo −736,44; 2/6 ventanas positivas); **2x −305,56** (p 0,6734; IC [−1.644,91; +953,46]). El IC es más estrecho que el de las exclusiones porque aquí no cambia la selección: solo el tamaño. Fuente canónica: `bootstrap_delta_candidates_20261126.json` → `comparison[id=contracts_5].x1|x2`; la corrida anterior `validacion_contracts_5_20261125.json` queda sustituida.

**Qué cierra la normalización.**

- **Tamaño (10→5, mismo SL300): −479,52 de neto y −356,64 de DD, pero el RDD empeora (0,6996 → 0,6088).** Reducir contratos no mejora la eficiencia; reduce los dos lados.
- **Stop (300→200, mismos 5 contratos): +448,84 de neto y −587,20 de DD; RDD 0,6088 → 1,0228.** Ahí está toda la mejora de P1.
- Los dos efectos son **aditivos en neto**: 2.022,94 − 479,52 = 1.543,42; 1.543,42 + 448,84 = 1.992,26 = P1; 2.022,94 + 448,84 = 2.471,78 = M-SL200.

**Veredicto:** la ventaja de la manual sobre un libro de 5 contratos con las mismas reglas es **tamaño, no edge** (+479,52). Y `5/300/210/24` **no sirve como propuesta**: está dominada por P1 (más neto, menos DD, mejor RDD) y su DD 2.535,02 incumple PM5 igual que la manual. En el eje tamaño/stop, la palanca de eficiencia es SL 200; las exclusiones horarias y `0,25` son palancas distintas y tampoco se adoptan. **No queda ninguna variante de sizing adoptable; P1 también está gated.**

Artefactos: `reports/autoloop/bootstrap_delta_candidates_20261126.json` (p/IC canónicos; `comparison[id=contracts_5]`), `reports/autoloop/validacion_contracts_5_20261125.json` y `.log` (corrida base), `_delta_dump_contracts_5.json`, `_delta_x2_contracts_5.json`, `_delta_contracts_5.log`, `_delta_x2_contracts_5.log`.

### 9.9 P1 a coste 2x: ¿sobrevive la mejora de riesgo? (gated/no adoptable)

Corrida exacta de P1 (`5/200/210/24`) en el mismo harness, W1–W6, 362 sesiones y misma config de disco (`9bf4f9c7…e29479f`), a 1x y a 2x: `research/validate_delta.py dump --id p1_5_200 --patch '{"risk":{"max_contracts":5,"max_sl_ticks":200}}'` (con y sin `--mult 2`). No se tocó `queue.json`.

**Control de reproducción:** a 1x devuelve **46 ops / 1.992,26 / PF 1,37 / DD 1.947,82 / RDD 1,0228**, idéntico al lock `docs/pre_registro_sl200_10c_vs_p1.lock.json`.

**Re-ejecución 2× (2026-11-26):** el mismo runner, con la misma base `9bf4…` y `--mult 2`, devuelve **46 ops / 1.607,02 / PF 1,28 / DD 2.044,14 / RDD 0,7862**. Las 46 operaciones coinciden una a una con `_delta_x2_p1_5_200.json`; el dump nuevo es `_delta_x2_p1_5_200_final_20261126.json`.

| Config | Ops | Neto 1x | DD 1x | RDD 1x | Neto 2x | DD 2x | RDD 2x |
|---|---:|---:|---:|---:|---:|---:|---:|
| Manual `10/300/210/24` | 72 | 2.022,94 | 2.891,66 | 0,6996 | 1.436,88 | 3.023,82 | 0,4752 |
| **P1 `5/200/210/24`** | 46 | 1.992,26 | **1.947,82** | **1,0228** | **1.607,02** | **2.044,14** | **0,7862** |
| `5/300/210/24` | 72 | 1.543,42 | 2.535,02 | 0,6088 | 1.131,32 | 2.642,54 | 0,4281 |

**Estadística del delta de P1 frente a la manual:**

| Métrica | 1x | 2x |
|---|---:|---:|
| Δ neto | −30,68 | **+170,14** |
| p (dos colas) | 0,9978 | 0,8830 |
| IC 95 % | [−2.708,45; +2.540,14] | [−2.515,19; +2.751,93] |
| LOO mínimo | −880,50 | −719,00 |
| Ventanas positivas | 4/6 | 4/6 |
| Δ por ventana (2x) | — | W1 −974,56; W2 +51,28; W3 +889,14; W4 −474,76; W5 +274,84; W6 +404,20 |

**El efecto sobrevive y el signo del neto se invierte a favor de P1.**

- **Coste:** la manual pierde **586,06** al pasar a 2x (2.022,94 → 1.436,88); P1 pierde **385,24** (1.992,26 → 1.607,02). El filtro recorta 26 operaciones y con ello la factura de costes.
- **Neto vs manual:** −30,68 a 1x → **+170,14 a 2x**. A coste base P1 cambiaba neto por DD; a coste doble gana en las dos cosas.
- **DD:** la ventaja crece en absoluto, de −943,84 a **−979,68**.
- **RDD:** 1,0228 vs 0,6996 a 1x (+0,3232) y **0,7862 vs 0,4752** a 2x (+0,3110).
- **Dominancia a 2x:** P1 supera a la manual en **neto, DD y RDD**, y también a `5/300/210/24` en las tres (+475,70 de neto, −598,40 de DD, +0,3581 de RDD). Las tres ventanas horarias también superan a la manual a 2x en neto, DD y RDD, pero están **descartadas por sobreajuste**. La tabla 9.9.1 muestra el conjunto: P1 no es la única que domina en métricas; su diferencia es de estatus, porque no está retirada por sobreajuste, aunque sigue gated por PM5.

#### 9.9.1 Tabla única 1x/2x: manual, tres ventanas, 0,25, 5/300 y P1

Misma base `10/300/210/24`, W1–W6, 362 sesiones y capital 25.000. `Δ neto`, `p`, `IC95 %` y `LOO` son frente a la manual del **mismo régimen**; `LOO` es el peor margen al quitar una ventana. `Domina` exige las tres a la vez: neto > manual, DD < manual y RDD > manual; no incorpora significación ni PM5. No se interpola ningún hueco. Esta tabla es la referencia única para comparar dominancia; las tablas parciales de §9.2–§9.9 quedan como detalle de cada corrida.

| Variante | Rég. | Ops | Neto | DD | RDD | Δ neto | p | IC95 % Δ | LOO | Domina |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| Manual `10/300/210/24` | 1x | 72 | 2.022,94 | 2.891,66 | 0,6996 | — | — | — | — | Ref. |
| Manual `10/300/210/24` | 2x | 72 | 1.436,88 | 3.023,82 | 0,4752 | — | — | — | — | Ref. |
| `excl_1130_1230` | 1x | 48 | 3.340,90 | 1.259,18 | 2,6532 | +1.317,96 | 0,4142 | [−2.032,79; +4.463,96] | +358,66 | Sí |
| `excl_1130_1230` | 2x | 48 | 2.991,78 | 1.330,86 | 2,2480 | +1.554,90 | 0,3364 | [−1.810,29; +4.755,86] | +550,80 | Sí |
| `excl_1200_1400` | 1x | 46 | 3.500,94 | 1.835,30 | 1,9076 | +1.478,00 | 0,2794 | [−1.275,88; +4.157,26] | +543,68 | Sí |
| `excl_1200_1400` | 2x | 46 | 3.186,38 | 1.880,10 | 1,6948 | +1.749,50 | 0,2080 | [−993,33; +4.460,26] | +778,36 | Sí |
| `excl_1130_1330` | 1x | 36 | 3.203,82 | 1.376,54 | 2,3274 | +1.180,88 | 0,5468 | [−2.952,95; +5.020,05] | −316,26 | Sí |
| `excl_1130_1330` | 2x | 36 | 2.975,14 | 1.421,08 | 2,0936 | +1.538,26 | 0,4406 | [−2.577,33; +5.409,53] | −39,52 | Sí |
| `min_stop_or_ratio=0,25` | 1x | 43 | 3.809,60 | 1.660,04 | 2,2949 | +1.786,66 | 0,3324 | [−1.972,43; +5.265,76] | +289,52 | Sí |
| `min_stop_or_ratio=0,25` | 2x | 43 | 3.630,20 | 1.706,58 | 2,1272 | +2.193,32 | 0,2388 | [−1.561,53; +5.690,59] | +615,54 | Sí |
| `5/300/210/24` | 1x | 72 | 1.543,42 | 2.535,02 | 0,6088 | −479,52 | 0,5118 | [−1.910,07; +819,39] | −736,44 | No |
| `5/300/210/24` | 2x | 72 | 1.131,32 | 2.642,54 | 0,4281 | −305,56 | 0,6734 | [−1.644,91; +953,46] | −580,40 | No |
| P1 `5/200/210/24` | 1x | 46 | 1.992,26 | 1.947,82 | 1,0228 | −30,68 | 0,9978 | [−2.708,45; +2.540,14] | −880,50 | No |
| P1 `5/200/210/24` | 2x | 46 | 1.607,02 | 2.044,14 | 0,7862 | +170,14 | 0,8830 | [−2.515,19; +2.751,93] | −719,00 | Sí |

**Trazabilidad por fila y celda.**

- `manual`: `reports/autoloop/bootstrap_delta_candidates_20261126.json` → `regimes.x1.base` y `regimes.x2.base` (`trades`, `net`, `dd`, `rdd`).
- `excl_1130_1230`, `excl_1200_1400`, `0,25`, `5/300` y P1: mismo artefacto → `comparison[id=<id>].x1|x2` (`ops`, `net`, `dd`, `rdd`, `delta_net`, `p_two_sided`, `ci95`, `loo_worst_margin`). Ids: `excl_1130_1230`, `excl_1200_1400`, `stop_or_025`, `contracts_5`, `p1_5_200`.
- `excl_1130_1330`: `ops`, `net`, `dd`, `rdd` en `reports/autoloop/resultados.jsonl` → `id=excl_1130_1330` (1x) e `id=excl_1130_1330+cost_x2` (2x); `delta_net` = `net` de la variante − `net` de `bootstrap_delta_candidates_20261126.json` → `regimes.x1.base` / `regimes.x2.base`, y queda registrado en `tabla_9_9_1_audit_20261126.json` → `rows["excl_1130_1330.x1"]` / `rows["excl_1130_1330.x2"]`, campo `delta_net`; `p`, `ci95` y `loo_worst_margin` en esas mismas filas. Ese artefacto cita `progreso.json` (`excl_1130_1330.trades`, `excl_1130_1330+cost_x2.trades`, `manual_base.trades`, `cost_x2.trades`) y `_delta_calendar.json` (362 sesiones); el bootstrap usa bloque 20, 10.000 réplicas, seed 20250102. `reality_check_25.json` daba p 0,5648 a 1x (otro remuestreo); no se usa en la tabla.
- `Domina`: recalculado de `net`, `dd` y `rdd` de la propia fila contra la manual del mismo régimen. `tabla_9_9_1_audit_20261126.json` → `dominant_rows` (9 filas) y `dominant_count`. No hay `n/d`; en la manual, `—` significa “no aplica” porque es la referencia, no un dato ausente.

**Nota de fuentes sustituidas.** `validacion_p1_20261125.json` y `validacion_contracts_5_20261125.json` son corridas previas con otro bootstrap; sus p/IC no se usan en esta tabla. La corrida canónica es `bootstrap_delta_candidates_20261126.json` (362 sesiones exactas). No se ejecutó ningún backtest nuevo.

**Los dos p de `11:30–13:30` 1x.** La celda **0,5468** se lee en `tabla_9_9_1_audit_20261126.json` → `rows["excl_1130_1330.x1"].p_two_sided`, generado por `audit_tabla_9_9_1.py::block_bootstrap` (exact_n de 362 sesiones, bloque 20, 10.000 réplicas, seed 20250102; percentil de dos colas no recentrado). El **0,5648** se lee en `reality_check_25.json` → `variants[id="excl_1130_1330"].individual_p_two_sided`; su `method.individual_p` es un bootstrap **recenteado** de dos colas para el Reality Check N=25. No es la misma estimación: la tabla usa 0,5468 para que las 14 filas compartan el mismo bootstrap exact_n; 0,5648 queda como p histórica del RC25 y no se usa para dominancia.

**Comprobación automática.** `python reports/autoloop/check_informe_8765_consistency.py` devuelve **PASS**: 14 filas, 0 discrepancias de celda y 9 dominantes; la salida completa, con la lista de afirmaciones revisadas, está en `reports/autoloop/informe_8765_consistency_check_20261126.json`. El script no ejecuta backtests; si alguna cifra de la tabla o una frase de dominancia deja de cuadrar, termina con código 1. **Evidencia de mutación:** las cinco clases de incoherencia se probaron sobre una copia restaurada; resultados, códigos de salida y checks están en `reports/autoloop/informe_8765_mutation_test_20261126.json`.

**Lectura de dominancia.** Las tres ventanas y `0,25` superan a la manual en las tres métricas en ambos regímenes; `5/300` no; P1 solo a 2x. **P1 no es la única que domina.** Su particularidad es de estatus: no está retirada por sobreajuste, pero su DD 2.044,14 incumple PM5; las ventanas están retiradas y `0,25` sigue siendo una hipótesis no adoptada. La tabla evita afirmar una unicidad que las métricas desmienten.

**Lo que el 2x no sostiene.**

- **Significación:** el Δ de P1 frente a la manual **no es distinguible de cero** ni a 1x (p 0,9978) ni a 2x (p 0,8830). El IC a 2x va de −2.515,19 a +2.751,93 y el LOO mínimo es **−719,00**: quitar W3 (su mejor ventana, +889,14) invierte el signo. La ventaja de P1 es de **riesgo**, no de neto demostrable.
- **PM5:** a 1x el DD 1.947,82 cumple por 52,18; a 2x **2.044,14 incumple por 44,14**. El beneficio de DD sobrevive, pero el umbral absoluto de 2.000 **no** resiste el coste duplicado.

**Veredicto:** P1 es una **mejora de riesgo histórica, no una recomendación de rentabilidad ni una adopción**. A 2x domina a la manual y a `5/300` en neto, DD y RDD, y su ventaja de riesgo se amplía, pero no es significativa en neto y su cumplimiento de PM5 es marginal a 1x y **falla a 2x**. Queda **gated/no adoptable**; cualquier reapertura exigiría un forward nuevo pre-registrado con el gate `DD ≤ 2.000` **con coste estresado**, no H1 y no esta muestra.

Artefactos: `reports/autoloop/bootstrap_delta_candidates_20261126.json` (p/IC canónicos), `reports/autoloop/validacion_p1_20261125.json` y `.log` (corrida base), `_delta_dump_p1_5_200.json`, `_delta_x2_p1_5_200.json`, `_delta_p1_5_200.log`, `_delta_x2_p1_5_200.log`.

---

## 10. Anexo D — Cumplimiento de la segunda pasada (resumen)

La tabla general de cumplimiento está en §4 y no se repite. En esta segunda pasada se mantuvieron las mismas restricciones: comandos de solo lectura (`Get-NetTCPConnection`, `netstat`, `Get-CimInstance`, `ls`), lectura de ficheros y backtests en proceso aislado; no se arrancó, paró ni reinició el 8765, no se escribió config, no se abrió la DB y no se envió ninguna orden; ninguna propuesta se aplicó al 8765 (siguen siendo parches descritos, no ejecutados); no se recalcularon backtests innecesarios. H1 no se leyó ni se usó y no hubo commit.

Los controles con cifras están en sus secciones: coste con el mismo motor re-simulado a 1,24/lado + 2 ticks, con la base a 2x en **1.436,88** y el filtro 0,25 en **3.630,20** (§9.2.1); descomposición por franjas de 30 min y placebo de ±30 min, con decisión de descartar las tres ventanas y dejar `12:00–12:30` solo como diagnóstico, sin forward (§9.7); `5/300/210/24` con las mismas 72 operaciones y solo cambio de tamaño (§9.8); P1 a 2x, corrida exacta `5/200/210/24` con 1,24/lado + 2 ticks: **1.607,02 / PF 1,28 / DD 2.044,14**, que domina a manual y `5/300` en neto, DD y RDD pero queda gated (§9.9); re-ejecución de las dos exclusiones el 2026-11-25 22:40–22:48 UTC con **46/46 y 48/48** operaciones idénticas, mismas cifras y ventanas (§9.6.1); y comparación manual vs original de 22:57–23:08 UTC, cuatro corridas EXIT 0, 362 sesiones, coste 1x/2x, base `10/300` y no la viva `8/300`, con la manual 1x reproduciendo el dump previo operación a operación y la original 1x reproduciendo `p2_w1_w6_confirm.json` al céntimo (§11). La exigencia estadística —RDD, regla W1/W4, leave-one-window-out y bootstrap de bloques sobre el delta a 1x/2x— se aplicó en §9.2–§9.6; se descarta la variante que no sobrevive a quitar una ventana y no se promueve ninguna que no supere el bootstrap en algún régimen. La inspección a nivel de proceso, el bootstrap del delta y el contraste de coste 1x/2x **sí** se ejecutaron; se recalculó el bootstrap de `excl_1130_1330` sobre los trades ya existentes, sin reejecutar backtest; no se ejecutó el forward.

**Cierre parcial de la segunda pasada (histórico):** en esa foto no había proceso atendiendo el 8765; la base de disco era `10/300/210/24`. **Hoy el 8765 sirve `8/300`** (PID 16016), y su comparación vigente es §1.0. Ninguno de los seis vídeos aporta una regla testeable. **Ninguna propuesta de rentabilidad supera el bootstrap del delta ni la puerta de selección**; las tres ventanas se descartan y **P1 queda gated/no adoptable**: a 2x gana 170,14 de neto, pero su DD 2.044,14 incumple PM5. No hay cambio que hacer hoy, no hay forward y H1 sigue sellado. **El cierre único del informe está en §12.**

---

## 11. Verificación histórica — manual vs original con corrida propia (2026-11-25; base 10/300)

> **Histórico, no la config viva.** Esta sección re-simula la base `10/300`, no la viva `8/300`. La comparación vigente de la config viva con la original está en §1.0; la tabla de §11.4 no es una segunda tabla de referencia.

Esta sección se ejecutó el **2026-11-25 entre 22:57:42 y 23:08:02 UTC** y es evidencia histórica: las dos configuraciones se re-simularon con el mismo harness, la misma ventana (W1–W6, 362 sesiones) y los mismos costes. No se usaron dumps heredados para las cifras de §11.4.

### 11.1 Estado del 8765: sin listener (histórico 2026-11-25)

```text
$ date -u +%FT%TZ; netstat -ano | grep ":8765"
2026-11-25T22:5xZ
(sin filas)
```

- **No hay proceso vivo** que inspeccionar: cero filas para el 8765 antes y después de la corrida.
- Último rastro persistido en `profiles/live_8765/yedbot.db` (solo lectura): evento **729**, `WARNING/data`, **"Fin de los datos disponibles; motor detenido"**, `ts=1795512516293` → **2026-11-24T09:28:36Z**. El replay terminó ahí.
- El `kv.engine_state` de esa DB todavía dice `"status": "running"` con sesión `2026-06-30`: es el **estado obsoleto** que el motor dejaba al agotarse el feed (corregido en código; la DB no se reescribe porque no hay proceso que lo ejecute). No se abrió en escritura.
- Config que habría cargado un arranque en esa foto: `9bf4f9c7…e29479f` en `data/config.json`, base `10/300`. **Hoy la viva es `1b981d…` (`8/300`) y el proceso está activo**; ver §1.0. `feed.provider=csv`, `replay_speed=8.0`, `loop_sessions=true`, `paper`, `broker=none`, `live_enabled=false`: no hay PnL real, todo es replay de las mismas 362 sesiones.

### 11.2 Diferencias de configuración (histórico, base 10/300 vs original)

| Clave | Original `5/200/150/12` | Manual `10/300/210/24` (histórica) | Δ |
|---|---:|---:|---|
| `risk.max_contracts` | 5 | 10 | ×2 |
| `risk.max_sl_ticks` | 200 | 300 | +100 |
| `strategy.setup_validity_minutes` | 150 | 210 | +60 |
| `strategy.retest_tolerance_ticks` | 12 | 24 | ×2 |

Todo lo demás es idéntico, incluidas las dos claves de exclusión horaria vacías. La original no existe como perfil: se aplicó **en memoria** con `--patch`; los dos ficheros de config no se tocaron.

### 11.3 Corrida de este turno

```bash
python research/validate_delta.py dump --id manual_base --patch '{}' --out reports/autoloop/_fresh_manual_1x.json
python research/validate_delta.py dump --id original --patch '{"risk":{"max_contracts":5,"max_sl_ticks":200},"strategy":{"setup_validity_minutes":150,"retest_tolerance_ticks":12}}' --out reports/autoloop/_fresh_original_1x.json
# los dos anteriores, repetidos con --mult 2 → _fresh_manual_2x.json / _fresh_original_2x.json
python research/validate_delta.py analyze --calendar reports/autoloop/_delta_calendar.json \
  --dumps reports/autoloop/_fresh_manual_1x.json reports/autoloop/_fresh_original_1x.json \
          reports/autoloop/_fresh_manual_2x.json reports/autoloop/_fresh_original_2x.json \
  --out reports/autoloop/_fresh_analysis.json
```

Cuatro procesos en paralelo (8 núcleos), **EXIT 0 los cuatro**, 10m20s. `config_sha256 9bf4f9c7…` en los cuatro dumps, `cost_mult 1/2`, `holdout_used: false`.

**Controles de reproducción:**

- `_fresh_manual_1x` es **idéntico** a `_delta_dump_manual_base.json`: mismo `aggregate`, mismas `windows` y las 72 operaciones campo a campo (entrada, salida, precio, qty, pnl, R).
- `_fresh_original_1x` reproduce **exactamente** `p2_w1_w6_confirm.json` / `block_bootstrap.json`: 38 ops / 661,44 / PF 1,13 / DD 1.967,82 / DD% 7,141 / R 0,13 / WR 31,58.
- `_fresh_manual_2x` reproduce la base 2x publicada: 72 / 1.436,88 / PF 1,15 / DD 3.023,82.

### 11.4 Tabla comparativa histórica (base 10/300; no es la viva)

| Métrica | Original 1x | Manual 1x | Δ manual−original | Original 2x | Manual 2x | Δ manual−original |
|---|---:|---:|---:|---:|---:|---:|
| Operaciones | 38 | 72 | +34 (+89,5 %) | 38 | 72 | +34 |
| Neto (USD) | 661,44 | 2.022,94 | **+1.361,50 (+205,8 %)** | 347,38 | 1.436,88 | **+1.089,50 (+313,6 %)** |
| Profit factor | 1,13 | 1,22 | +0,09 | 1,07 | 1,15 | +0,08 |
| DD máximo | 1.967,82 | 2.891,66 | **+923,84 (+46,9 %)** | 2.064,14 | 3.023,82 | **+959,68 (+46,5 %)** |
| DD % | 7,141 % | 9,793 % | +2,652 pp | 7,543 % | 10,386 % | +2,843 pp |
| Win rate | 31,58 % | 36,11 % | +4,53 pp | 31,58 % | 36,11 % | +4,53 pp |
| Expectativa/op | 17,41 | 28,10 | +10,69 | 9,14 | 19,96 | +10,82 |
| R medio | 0,13 | 0,18 | +0,05 | 0,11 | 0,16 | +0,05 |
| RDD (neto/DD) | 0,3361 | 0,6996 | +0,3635 | 0,1683 | 0,4752 | +0,3069 |
| Comisiones | 178,56 | 333,56 | +155,00 | 357,12 | 667,12 | +310,00 |
| Acierto medio | 470,14 | 431,45 | −38,69 | 462,90 | 424,34 | −38,56 |
| Fallo medio | −191,55 | −199,88 | −8,33 | −200,29 | −208,61 | −8,32 |

Desglose por ventana (neto, manual − original):

| Ventana | Sesiones | Ops orig→man | Neto orig 1x | Neto man 1x | Δ 1x | Neto orig 2x | Neto man 2x | Δ 2x |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 8→19 | 364,82 | 2.735,34 | **+2.370,52** | 295,64 | 2.551,18 | **+2.255,54** |
| W2 | 61 | 4→8 | 268,40 | 418,30 | +149,90 | 235,80 | 352,60 | +116,80 |
| W3 | 63 | 9→17 | −110,46 | −1.088,22 | **−977,76** | −175,42 | −1.203,94 | **−1.028,52** |
| W4 | 63 | 4→12 | 2.034,12 | 2.461,48 | +427,36 | 2.009,74 | 2.414,46 | +404,72 |
| W5 | 60 | 5→6 | −1.036,52 | −1.497,14 | −460,62 | −1.088,04 | −1.577,78 | −489,74 |
| W6 | 61 | 8→10 | −858,92 | −1.006,82 | −147,90 | −930,34 | −1.099,64 | −169,30 |
| **Total** | **362** | **38→72** | **661,44** | **2.022,94** | **+1.361,50** | **347,38** | **1.436,88** | **+1.089,50** |

Lectura:

- La manual gana por **frecuencia y tamaño**, no por calidad: +34 operaciones, win rate +4,53 pp, pero **acierto medio peor (−38,69)** y **fallo medio peor (−8,33)**; el PF sube solo +0,09.
- El delta se concentra en **W1 (+2.370,52 a 1x; +2.255,54 a 2x)** y se compensa en parte en **W3 (−977,76 / −1.028,52)**. El resto de ventanas aporta poco y en signos opuestos.
- El coste x2 **no erosiona el delta de neto** (+1.361,50 → +1.089,50, −20 %), pero **sí agranda el DD** (+923,84 → +959,68) y la factura de comisiones (+155,00 → +310,00).

### 11.5 Significación y gate de drawdown estresado

Bootstrap de bloques (10.000 remuestreos, semilla 20250102, 362 sesiones, pareado por sesión, original − manual), calculado en este turno sobre los dumps nuevos:

| Régimen | Δ neto (original−manual) | p dos colas | IC 95 % | LOO mínimo | Ventanas + |
|---|---:|---:|---|---:|---:|
| 1x | −1.361,50 | 0,4730 | [−5.361,29; +2.162,64] | −2.339,26 | 3/6 |
| 2x | −1.089,50 | 0,5662 | [−5.047,60; +2.410,84] | −2.118,02 | 3/6 |

Los dos intervalos contienen cero y el LOO invierte el signo al quitar la mejor ventana: **la ventaja de neto de la manual no es distinguible del ruido**. El p 0,6544 citado en §2.3 proviene de otra ejecución del bootstrap (`resumen.json`, bloque `live_vs_original`), no de esta; el de aquí, con el calendario completo de 362 sesiones, es 0,473/0,566 y la conclusión no cambia.

Gate PM5 (`DD ≤ 2.000`):

| Config | DD 1x | ¿Pasa? | DD 2x | ¿Pasa? |
|---|---:|---|---:|---|
| Original `5/200/150/12` | 1.967,82 | **Sí** (margen 32,18) | 2.064,14 | **No** (−64,14) |
| Manual `10/300/210/24` | 2.891,66 | **No** (−891,66) | 3.023,82 | **No** (−1.023,82) |
| P1 `5/200/210/24` (§9.9, corrida previa) | 1.947,82 | **Sí** (52,18) | 2.044,14 | **No** (−44,14) |

**El gate condiciona la conclusión:** a coste base la original cumple y la manual no; con coste estresado **ninguna de las tres cumple**. La manual no es una mejora: compra más neto con un DD que incumple PM5 en los dos regímenes, y a 2x el incumplimiento supera los 1.000 USD.

### 11.6 Lista histórica retirada — ver §12

La tabla y las recomendaciones que había aquí se han retirado para no duplicar la decisión. **La única lista vigente, priorizada por rentabilidad y con estados, es §12.** Esta sección no contiene propuestas adoptables.

### 11.7 Qué es robusto y qué es marginal (histórico, base 10/300)

- **Robusto (mecánico y consistente en los dos regímenes):** la manual opera +34 veces y paga +155,00/+310,00 de comisiones; su DD es +923,84/+959,68 (+46,9 %/+46,5 %) y **falla PM5 en ambos regímenes**. Es la consecuencia directa de los cuatro parámetros, no una hipótesis.
- **Marginal dentro del ruido:** el neto de la manual (+1.361,50/+1.089,50) y los de las tres variantes (+1.317,96 a +2.193,32). Todos los p son > 0,19, todos los IC contienen cero y el LOO invierte el signo al quitar la mejor ventana. Ninguna es una ventaja demostrada.
- **Sin evidencia ninguna:** el forward y el vivo. No hay PnL real; todo es replay in-sample de 362 sesiones con `loop_sessions=true`.

### 11.8 Cumplimiento y artefactos

- Sin arrancar, parar ni tocar el 8765: PID **16016**, config viva `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; `data/config.json` conserva `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; sin commits ni push.
- Suite del motor: los 12 ficheros que importan `TradingEngine` o prueban el motor → **342 passed, 0 failed** (verificado al final de esta sección).
- Artefactos: `_fresh_manual_1x.json`, `_fresh_original_1x.json`, `_fresh_manual_2x.json`, `_fresh_original_2x.json`, sus `.log`, `_fresh_analysis.json` y `_fresh_runs_meta.log`, todos en `reports/autoloop/`.

---

## 12. Cierre final — sensibilidad, valoración y lista de mejoras

> **Este es el informe final único de la misión.** `reports/autoloop/INFORME_8765_LIVE_VS_ORIGINAL_20261126.md`, `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` y `reports/backtest/MANUAL_8765_RENTABILIDAD_ACTUAL.md` quedan como evidencia de apoyo. Aquí se consolidan la comparación viva vs original, la valoración de rentabilidad y las propuestas, con las cifras de significación corregidas.

### 12.1 Significación corregida: el delta no está demostrado

El bootstrap del delta de `excl_1200_1400` se ha repetido con los dumps existentes para bloques de **10, 20 y 40 sesiones**, con **exactamente 362 sesiones por réplica** y recorte del último bloque. El detalle está en `reports/autoloop/bootstrap_block_sensitivity_20261126.json` y `reports/autoloop/BOOTSTRAP_BLOCK_SENSITIVITY_20261126.md`; no se ejecutó ningún backtest.

| Régimen | Bloque | n* | Δ neto | IC95 % | p | P(Δ*≤0) |
|---|---:|---:|---:|---:|---:|---:|
| x1 | 10 | 362 | 1.478,00 | [−1.627,93; +4.263,98] | 0,3228 | 0,1614 |
| x1 | 20 | 362 | 1.478,00 | [−1.275,88; +4.157,26] | **0,2794** | 0,1397 |
| x1 | 40 | 362 | 1.478,00 | [−1.125,69; +3.864,13] | 0,2628 | 0,1314 |
| x2 | 10 | 362 | 1.749,50 | [−1.361,68; +4.580,32] | 0,2494 | 0,1247 |
| x2 | 20 | 362 | 1.749,50 | [−993,33; +4.460,26] | **0,2080** | 0,1040 |
| x2 | 40 | 362 | 1.749,50 | [−811,35; +4.144,34] | **0,1802** | 0,0901 |

**Lectura obligatoria.** Ningún bloque ni régimen produce `p < 0,05`; los seis IC95 % contienen cero. El **mínimo probado es 0,1802** (x2, bloque 40) y el rango x2 es **0,1802–0,2494**. Solo **26 de las 362 sesiones** tienen delta distinto de cero (72 sesiones activas); el resto son ceros. Por tanto, el delta de `excl_1200_1400` es una **magnitud puntual, no un efecto demostrado**, y no debe usarse como base única de una propuesta.

**Trazabilidad del `0,1966`.** El artefacto de coste citaba `p=0,1966` para x2 con bloque 20, pero usaba **380 sesiones por réplica** (19 bloques completos de 20). Se reproduce al céntimo con ese cálculo heredado, no con el bootstrap de 362. La cifra vigente es **0,2080** con IC95 % [−993,33; +4.460,26]; el `0,1966` solo se conserva como traza y no se cita como resultado actual.

### 12.2 Valoración de la config viva frente a la original

La configuración que atiende el 8765 es la manual **`8/300/210/24`**, TP 2R, `or_retracement`/`touch`, `signal_price`, sin exclusiones, en `paper`. La original establecida es **`5/200/150/12`**, TP 3, `or_mid`/`close`, `next_open`.

| Configuración | Fill | Ops | Neto 1× | PF | DD | Δ neto vs original |
|---|---|---:|---:|---:|---:|---:|
| Original `5/200/150/12` | `next_open` | 38 | 661,44 | 1,13 | 1.967,82 | — |
| **Viva `8/300/210/24`** | **`signal_price`** | **72** | **4.550,66** | **1,58** | **1.330,82** | **+3.889,22** |
| Viva, fill comparable | `next_open` | 72 | **1.481,62** | **1,17** | **2.054,46** | **+820,18** |

La tabla completa con win rate, expectancy y rango de operaciones está en §12.5; esta tabla conserva solo el punto y el fill.

**Valoración.** En punto, la viva `signal_price` gana neto, PF y DD a la original; con el fill comparable `next_open` el neto cae a 1.481,62 y el DD empeora a 2.054,46. El cambio de fill aporta **+3.069,04** de neto y **−723,64** de DD, así que no es una diferencia limpia de estrategia. El delta viva−original **no está establecido**: el bootstrap por sesión de la fila `signal_price` (`reports/autoloop/live_vs_original_bootstrap_20261126.json`) da p **0,0996** e IC95 % [−687,32; +8.814,49], y la fila `next_open` p **0,501** (bootstrap por ventana de 6 bloques, `logs/current_next_open_significance_20261126.json`; no es bootstrap por sesión); ambos contienen cero. A 2× el punto `signal_price` es 3.954,80 (DD 1.371,14) y el `next_open` 1.014,74 (DD 2.284,92); no hay IC por sesión a 2×. En consecuencia, no se presenta la ventaja como rentabilidad ejecutable ni como efecto demostrado.

**Decisión operativa:** mantener la viva en `paper`, sin promoverla a real y sin revertir a la original. No hay evidencia suficiente para un cambio; la comparación de punto no sustituye una validación fuera de muestra y el resultado depende del fill.

### 12.3 Lista de mejoras: qué depende del delta y qué se sostiene por otras métricas

**Criterio.** No se ordena por `p` como si el delta fuese una prueba: **ningún delta de esta misión es significativo**. Se separan primero las decisiones que no dependen de ese delta y después las hipótesis de estrategia, ordenadas solo por **magnitud puntual**, con su dependencia explícita. Ninguna propuesta es adoptable con la evidencia actual.

#### A. Decisiones y guardarraíles que no dependen de un delta significativo

| Prioridad | Medida | Evidencia | ¿Depende del delta? | Decisión |
|---:|---|---|---|---|
| 1 | Mantener la config viva `8/300/210/24` en `paper`; no revertir ni promover | La viva gana en punto a la original (`4.550,66` vs `661,44`; DD `1.330,82` vs `1.967,82`), pero el delta viva−original no es significativo y el resultado depende de `signal_price` | **No**: se apoya en riesgo, fill y ausencia de evidencia; no en un delta probado | Mantener; no tocar el 8765 |
| 2 | Validar toda propuesta futura con `next_open` como estrés de fill | La viva cae de `4.550,66` a `1.481,62` a 1× y de `3.954,80` a `1.014,74` a 2×; el DD de `next_open` supera PM5 a 2× | **No**: depende de coste/ejecución, no del delta | Obligatorio antes de cualquier promoción |
| 3 | No abrir H1 ni gastar un forward dedicado | 0/2 hipótesis pasan; todos los p corregidos son > 0,18 y ningún IC excluye cero | **No**: es una regla de evidencia, no una apuesta por el delta | H1 sigue sellado |

#### B. Hipótesis de estrategia vigentes (sin ventanas horarias)

| # | Cambio | Punto 1× / 2× | Evidencia no-delta | ¿Depende del delta? | Veredicto |
|---:|---|---:|---|---|---|
| 1 | `risk.min_stop_or_ratio` 0,00 → **0,25** | 43 ops / **3.809,60** / 1,92 / DD 1.660,04; 2×: 43 / **3.630,20** / 1,86 / DD 1.706,58 | Menos DD que la manual, pero W5 pasa de 6 a 0 ops y concentra 83,8 % (1×) / 71,9 % (2×) del delta; el filtro cambia el sizing | **Sí, principal**: p 0,3324 / 0,2388; ambos IC incluyen 0; selección y sizing confundidos | **No adoptar** |
| 2 | **P1** `5/200/210/24` | 46 / **1.992,26** / 1,37 / DD 1.947,82; 2×: 46 / **1.607,02** / 1,28 / DD 2.044,14 | Es una decisión de presupuesto de riesgo: a 1× pierde −30,68; a 2× gana 170,14 pero **incumple PM5** (DD 2.044,14 > 2.000) | **No**: se apoya en riesgo, no en el delta; p 0,9978 / 0,8830 no significativo | **No adoptar** |
| 3 | `5/300/210/24` | 72 / **1.543,42** / DD 2.535,02; 2×: 72 / **1.131,32** / DD 2.642,54 | Pierde neto y empeora DD; la ventaja de la manual sobre 5 contratos es tamaño, no edge | **No**: p 0,5118 / 0,6734 | **Descartar** |

#### C. Ventanas horarias retiradas — descartadas por sobreajuste, no son propuestas

| Ventana | Ops / resultado | p 1× / 2× | Estado | Motivo |
|---|---:|---|---|---|
| **12:00–14:00** | 46 / **3.186,38** a 2×; Δ +1.749,50 | 0,2794 / **0,2080** | **Retirada** | Recorta el bloque de 9 stops **y** una hora rentable; 99,6 % del delta en W5/W6; placebo cambia el signo |
| **11:30–12:30** | 48 / **2.991,78** a 2×; Δ +1.554,90 | 0,4142 / 0,3364 | **Retirada** | Recorta el mismo bloque; W5 concentra 72,8 % (1×) / 64,6 % (2×); placebo cambia el signo |
| **11:30–13:30** | 36 / **3.203,82** a 1×; 2×: 36 / **2.975,14**; Δ +1.180,88 / +1.538,26 | 0,5468 / 0,4406 | **Retirada** | 36 ops, LOO −316,26; el bloque de 9 stops manda; el 2× no cambia la lectura |
| **12:00–12:30** | 9 / **−2.007,26** (PnL del tramo) | — | **Solo diagnóstico** | 9/9 stops en 9 sesiones; no es una regla, no se valida ni se lleva a forward |

**Las tres exclusiones no vuelven a la lista de propuestas.** Se conservan en esta tabla solo para dejar constancia de por qué se retiran; `12:00–12:30` queda como diagnóstico, no como candidato. El detalle de 30 minutos, el placebo y los 9 stops está en §12.4.

**Fuentes de los p de esta tabla.** `min_stop`, `5/300` y P1 usan `bootstrap_delta_candidates_20261126.json` (362 sesiones exactas); las corridas previas de P1 y `5/300` quedan sustituidas. Las ventanas retiradas conservan sus p en la tabla C; la sensibilidad de `12:00–14:00` está en §12.1 y no forma parte de la lista de propuestas.

**Lo que la tabla obliga a decir.**

- **La única candidata de rentabilidad que queda en B es `min_stop 0,25`; P1 es una hipótesis de riesgo y `5/300` no domina.** Depende de un delta **no significativo** (p 0,3324 / 0,2388; IC con cero), cambia el sizing y no se adopta.
- **Las tres ventanas horarias quedan fuera de la lista de propuestas.** No se sostienen por el delta ni por el DD: su mejora es el mismo bloque de 9 stops y el placebo de ±30 min cambia el signo; `12:00–12:30` solo es diagnóstico (§12.4).
- **Lo que sí se sostiene sin el delta es un guardarraíl, no una mejora de rentabilidad:** mantener la viva en `paper`, exigir `next_open` y no abrir H1. Son decisiones de riesgo y evidencia, no una promesa de alpha.
- **P1 y `5/300` no son mejoras de rentabilidad:** P1 es presupuesto de riesgo y falla PM5 a 2×; `5/300` pierde neto y DD. No se reabren.
- **El bloque 20 no es una excusa ni una prueba:** la sensibilidad 10/20/40 deja el p entre 0,1802 y 0,2494 y ningún IC excluye cero. El antiguo `0,1966` es el cálculo heredado de 380 sesiones, no la cifra vigente (**0,2080**).

**Condición de reapertura (no cumplida por ninguna).** Una propuesta solo podría volver a la mesa si: (i) supera una puerta de selección con p corregido **< 0,05**; (ii) confirma en un forward/OOS pre-registrado; y (iii) mantiene **DD ≤ 2.000 a coste 2×**. H1 no es un atajo. Hoy no hay candidato que cumpla (i).

### 12.4 Edge vs. sobreajuste: un bloque de 9 stops, no una regla

**Pregunta y método.** Las tres exclusiones horarias mejoran el neto in-sample de la base histórica **`10/300`**, no de la viva `8/300`. ¿Capturan un efecto del mercado o recortan un tramo elegido después de ver la muestra? El detalle ya está calculado en §9.7 y en `reports/autoloop/franjas_intradia_20261125.json`; aquí se consolida la lectura. No se re-simula ni se ejecuta ningún backtest.

**Tabla de 30 minutos (hora de entrada, ET):**

| Franja ET | Ops | PnL | Media | Win |
|---|---:|---:|---:|---:|
| 10:00–10:30 | 2 | +1.033,32 | +516,66 | 100 % |
| 10:30–11:00 | 7 | −181,86 | −25,98 | 29 % |
| 11:00–11:30 | 14 | +664,04 | +47,43 | 50 % |
| 11:30–12:00 | 15 | +727,30 | +48,49 | 33 % |
| **12:00–12:30** | **9** | **−2.007,26** | **−223,03** | **0 %** |
| 12:30–13:00 | 8 | −15,08 | −1,88 | 25 % |
| 13:00–13:30 | 4 | +153,90 | +38,47 | 50 % |
| 13:30–14:00 | 5 | +390,44 | +78,09 | 40 % |
| 14:00–14:30 | 3 | +829,44 | +276,48 | 67 % |
| 14:30–15:00 | 4 | +490,92 | +122,73 | 50 % |
| 15:00–15:30 | 1 | −62,22 | −62,22 | 0 % |
| **Total** | **72** | **+2.022,94** | +28,10 | 36,11 % |

**9 stops en 9 sesiones.** El tramo **12:00–12:30** concentra 9 operaciones, **9/9 `stop_loss`**, **−2.007,26 USD**, 0 % de acierto, media −223,03 y R medio −1,02. Las 9 entradas caen en **9 sesiones distintas**: `2025-02-11`, `2025-03-12`, `2025-05-12`, `2025-09-08`, `2025-09-09`, `2025-12-05`, `2026-04-07`, `2026-04-23` y `2026-05-07`, repartidas en W1, W2, W3, W4 y W6. No es un día malo: es un patrón de 15 meses. Con la win rate base de 36,11 %, la probabilidad de 0 aciertos en 9 es 1,8 %; tras ~25 variantes, la probabilidad de encontrar al menos una franja así por azar ronda el 36 %.

**Placebo de ventanas desplazadas ±30 min.** Misma regla de 2 h, movida media hora; la columna es el PnL del tramo, no el de la estrategia:

| Ventana 2 h | Ops | PnL del tramo |
|---|---:|---:|
| 10:30–12:30 | 45 | −797,78 |
| 11:00–13:00 | 46 | −631,00 |
| 11:30–13:30 | 36 | −1.141,14 |
| **12:00–14:00** | 26 | **−1.478,00** |
| **12:30–14:30** | 20 | **+1.358,70** |
| 13:00–15:00 | 16 | +1.864,70 |

**Lectura.** El bloque de 9 stops es el único tramo con pérdida material; los otros negativos son 10:30–11:00 (−181,86), 12:30–13:00 (−15,08) y 15:00–15:30 (−62,22). Las tres ventanas retiradas recortan ese bloque **y** una hora rentable: `11:30–12:30` regala los +727,30 de 11:30–12:00; `12:00–14:00` regala los +529,26 de 12:30–14:00; `11:30–13:30` recorta el bloque y también tramos positivos. Excluir solo `12:00–12:30` daría 4.030,20 con 63 operaciones, más que cualquiera de las dos ventanas de 2 h: cuanto más se estrecha la ventana alrededor del bloque malo, mejor "funciona". Eso es el gradiente de sobreajuste, no un efecto de familia. El antiguo **4 de 4** de `reports/autoloop/resumen.md` —ya corregido— es trivial bajo esta luz: las cuatro variantes cubren el mismo bloque. Media hora de desplazamiento cambia el signo y unos **2.837 USD**; una regla estructural no debería depender del borde.

**Decisión.** Las tres exclusiones (`11:30–12:30`, `12:00–14:00`, `11:30–13:30`) quedan **retiradas de la lista de propuestas y descartadas por sobreajuste**; no se validan ni se llevan a forward. `12:00–12:30` queda **solo como diagnóstico**: no se convierte en regla, no se pre-registra y no se aplica al 8765. El 8765 y su config no se tocan.

### 12.5 Entregable final: comparación normalizada, límites y prioridades

**Base y ventana.** La comparación usa la misma ventana **2025-01-10 09:00 → 2026-06-30 15:59 ET**, **362 sesiones** W1–W6, el mismo dataset `data/bars.csv` (`1cc455…`), **MNQ**, capital inicial **25.000 USD**, riesgo configurado **1 %/operación** y coste **0,62/lado + 1 tick**. Las operaciones vivas caen entre **2025-01-15 y 2026-06-17** (**72 ops**); las originales, entre **2025-01-15 y 2026-06-17** (**38 ops**). La viva usa `signal_price`; la original, `next_open`. Para separar estrategia de fill se incluye una fila de la viva con `next_open`. No se re-ejecutó el backtest: las cifras salen de `reports/autoloop/live_manual_vs_original_20261126.json`, `reports/autoloop/live_vs_original_x2_20261126.json` y `logs/current_vs_original_20261126.json`.

| Configuración | Fill | Ops | Rango de operaciones | Neto 1× | PF | Win rate | Expectancy | DD máx. | DD % |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, TP 3, `or_mid`/`close` | `next_open` | 38 | 2025-01-15 → 2026-06-17 | 661,44 | 1,13 | 31,58 % | 17,41 | 1.967,82 | 7,14 % |
| **Viva `8/300/210/24`, TP 2, `or_retracement`/`touch`** | **`signal_price`** | **72** | 2025-01-15 → 2026-06-17 | **4.550,66** | **1,58** | **47,22 %** | **63,20** | **1.330,82** | **4,80 %** |
| Viva, fill comparable | `next_open` | 72 | 2025-01-15 → 2026-06-17 | **1.481,62** | **1,17** | **47,22 %** | **20,58** | **2.054,46** | **7,78 %** |

**Deltas frente a la original:**

| Comparación | Δ ops | Δ neto | Δ PF | Δ win rate | Δ expectancy | Δ DD |
|---|---:|---:|---:|---:|---:|---:|
| Viva `signal_price` | +34 | **+3.889,22** | +0,45 | +15,64 pp | +45,79 | **−637,00** |
| Viva `next_open` (fill comparable) | +34 | **+820,18** | +0,04 | +15,64 pp | +3,17 | **+86,64** |

El cambio de fill aporta **+3.069,04 de neto** y **−723,64 de DD**; por eso la fila `signal_price` no es una comparación limpia. La fila `next_open` es la que se usa para valorar el paquete: gana **+820,18 USD**, **+0,04 PF** y **+15,64 pp de win rate**, pero solo **+3,17 USD/op** de expectancy y **+86,64 USD más de DD**. El DD de esa fila (**2.054,46**) incumple PM5 en 1×; la viva real solo lo cumple porque usa el fill más favorable.

**Estrés 2× (misma ventana y mismas 72/38 ops).** Original: **347,38 / PF 1,07 / 31,58 % / 9,14 / DD 2.064,14**. Viva `signal_price`: **3.954,80 / 1,49 / 47,22 % / 54,93 / DD 1.371,14**. Viva `next_open`: **1.014,74 / 1,11 / 47,22 % / 14,09 / DD 2.284,92**. A 2×, la original y la viva con fill comparable incumplen el límite de DD de 2.000; solo la fila `signal_price` lo cumple, y no es comparable. La significación disponible es la de `signal_price` (`p 0,0996`, IC95 % [−687,32; +8.814,49], contiene cero); para `next_open` solo hay una sensibilidad por ventana de 6 bloques (`p 0,501`, IC95 % [−1.865,60; +3.018,68]), no un bootstrap por sesión, y no se estima uno nuevo.

**Limitaciones explícitas.**

- **Muestra original pequeña:** 38 operaciones en 362 sesiones, con solo 4–9 por ventana; el agregado es descriptivo y no permite inferencia estable por ventana. La viva tiene 72 operaciones: más muestra, pero sigue siendo una sola realización in-sample.
- **No hay holdout ni forward:** ambas patas son replay histórico; no hay P&L real ni evidencia fuera de muestra. No se abrió H1.
- **No es una comparación de un solo parámetro:** la viva cambia TP (2 vs 3), entrada (`or_retracement`/`touch` vs `or_mid`/`close`), validez (210 vs 150), retest (24 vs 12), contratos (8 vs 5) y SL (300 vs 200). El +820,18 de la fila comparable es del **paquete**, no de una palanca aislada.
- **Riesgo no perfectamente normalizado:** el riesgo configurado es 1 % en ambas y el riesgo medio es cercano (207,75 vs 212,29 USD), pero el máximo difiere (265,56 vs 878,10 USD); la expectancy USD no es perfectamente comparable, y el avg R (0,31 vs 0,13) se usa como contraste.
- **Sin dump de las variantes sobre la viva exacta:** `min_stop`, P1 y `5/300` se midieron sobre la base histórica `10/300`, no sobre la viva `8/300` TP 2/`signal_price`; no se extrapola el efecto.

**Hipótesis históricas de mejora, ordenadas por impacto puntual (no por significación).** Ninguna es un cambio aplicado ni una recomendación adoptable.

| # | Medida | Evidencia de los dumps | Efecto esperado | Riesgo/coste | Estado |
|---:|---|---|---|---|---|
| 1 | `risk.min_stop_or_ratio` 0,00 → **0,25** | Base `10/300`: 43 ops; 1× **3.809,60**, PF **1,92**, DD **1.660,04**; 2× **3.630,20**, PF **1,86**, DD **1.706,58**; Δ vs base **+1.786,66 / +2.193,32**; W5 queda con 0 ops | Mayor neto y menor DD en la muestra | p **0,3324 / 0,2388**, IC con cero; cambia filtro y sizing; no hay dump sobre la viva `8/300` | **No adoptar; solo validar** |
| 2 | **P1** `5/200/210/24` | 46 ops; 1× **1.992,26**, PF 1,37, DD 1.947,82; 2× **1.607,02**, PF 1,28, DD **2.044,14** | Presupuesto de riesgo, no mejora de rentabilidad | A 1× pierde **−30,68**; a 2× gana +170,14 pero **falla PM5** (2.044,14 > 2.000) | **No adoptar** |
| 3 | `5/300/210/24` | 72 ops; 1× **1.543,42**, PF 1,19, DD 2.535,02; 2× **1.131,32**, PF 1,13, DD 2.642,54 | Reduce tamaño; pierde neto y empeora DD | Δ **−479,52 / −305,56**; la ventaja de la manual sobre 5 contratos es tamaño, no edge | **Descartar** |

No hay una cuarta hipótesis de rentabilidad que la muestra sostenga. Las tres filas de arriba quedan como **hipótesis históricas cerradas**, no como recomendaciones ni cambios de config. P1 no domina a 1×; a 2× domina en métricas pero está gated por PM5; `5/300` no domina en ningún régimen; además, P1 y `5/300` se midieron solo sobre la base histórica `10/300`, no sobre la viva `8/300`. Cualquier validación sobre la viva exigiría un dump nuevo que aquí no existe y no se ejecuta; no se presenta ningún efecto como medido sobre la config viva.

**Filtros descartados por la muestra.**

| Filtro | Evidencia concreta | Efecto in-sample | Motivo | Estado |
|---|---|---|---|---|
| **Reloj 12:00–12:30 / ventanas de 2 h** | 9 ops, **9/9 `stop_loss`**, **−2.007,26**, 0 % win; `12:00–14:00`, `11:30–12:30` y `11:30–13:30` | `12:00–14:00`: **+1.478,00** 1× / **+1.749,50** 2×; `11:30–12:30`: +1.317,96 / +1.554,90; `11:30–13:30`: +1.180,88 1× / +1.538,26 2× | p **0,208–0,5468**; IC con cero; placebo ±30 min cambia el signo; `12:30–13:00` tiene condiciones parecidas y 4/8 no-stops; elegir el bloque después de verlo es sobreajuste | **Descartado** |
| **Retraso ruptura→entrada ≥52 min** | Las 9 del bloque tienen **52–116 min** (9/9 por encima de la mediana global de 52); fuera del bloque, **28** cumplen ≥52 y suman **+1.771,80**, con **13/28 no-stops** | No hay un 0/9 fuera del bloque; el retraso no reproduce el resultado | La condición existe fuera y no basta; además está mecánicamente ligada a la hora de entrada | **Descartado** |
| **Distancia de retesteo ≥288 ticks** | **8/9** del bloque superan 288; el grupo comparable fuera del bloque (`delay≥52` y `retest≥288`) son **17 ops, −46,46, 5/17 no-stops**; `12:30–13:00` tiene 4/8 no-stops | El retesteo largo tampoco separa el 0/9 | Es un descriptor del mismo retesteo tardío, no una regla independiente; n=9 y comparación post hoc | **Descartado** |

Fuente del bloque y de los filtros de retraso/retesteo: `reports/autoloop/condiciones_9_stops_20261126.json`, derivado solo de `_delta_dump_manual_base.json` (hash `52a70d…`), sin backtest ni holdout. El filtro de reloj se apoya en `franjas_intradia_20261125.json` y en §12.1/§12.3.

**Condiciones de validación (no son mejoras de rentabilidad).** Mantener la viva en **`paper`**, sin pasarla a real ni revertir a la original; exigir `next_open` como estrés de fill; exigir **DD ≤ 2.000 a 2×**; pre-registrar cualquier prueba y no abrir H1. Ninguna propuesta de esta sección se aplica al 8765.

**Cierre de no intervención.** El 8765 sigue en `paper`, PID **16016**, con `profiles/live_8765/config.json` (`1b981d…`) y **`8/300/210/24`**; no se reinició, no se escribió config ni DB y no se tocó el holdout. Esta consolidación **no ejecutó backtests**: solo leyó los artefactos existentes y generó el JSON derivado de condiciones. Sin commit ni push. **0/2 hipótesis pasan; H1 sigue sellado; no hay forward ni cambio de config.**

---

## 13. Ablación one-at-a-time de las cuatro claves (W1–W6)

**Añadido posterior al cierre de §12.5; no modifica ninguna cifra anterior.** La fila **Manual** es la base histórica `10/300/210/24` que produce los +1.361,50 / +923,84, **no** la viva `8/300` TP 2 de §12.5. No se tocaron `data/config.json`, `profiles/live_8765`, la DB ni el proceso del 8765; H1 no se abrió.

**Diseño.** Misma ventana W1–W6, `2025-01-10 → 2026-06-30`, **362 sesiones**, `data/bars.csv` (`1cc455…`), capital inicial 25.000 USD. Original `5/200/150/12`; cada brazo cambia **una sola** clave y mantiene las otras tres en el original. La manual `10/300/210/24` se toma de los dumps frescos del mismo harness como referencia del paquete completo. Costes: 1× `0,62/lado + 1 tick`; 2× `1,24/lado + 2 ticks`. `Δ` positivo en DD significa **empeoramiento**.

### 13.1 Coste 1×

| Variante | Clave cambiada | Ops | Neto | Δ neto vs original | DD | Δ DD vs original | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| **Original `5/200/150/12`** | — | 38 | 661,44 | — | 1.967,82 | — | 1,13 |
| Solo contratos `5→10` | `risk.max_contracts` | 38 | 562,62 | −98,82 | 2.325,20 | +357,38 | 1,10 |
| Solo SL `200→300` | `risk.max_sl_ticks` | 60 | −537,48 | −1.198,92 | 2.541,52 | +573,70 | 0,93 |
| Solo validez `150→210` | `strategy.setup_validity_minutes` | 46 | 1.816,52 | **+1.155,08** | 1.501,52 | **−466,30** | 1,33 |
| Solo tolerancia `12→24` | `strategy.retest_tolerance_ticks` | 38 | 1.469,68 | +808,24 | 1.781,62 | −186,20 | 1,31 |
| **Manual `10/300/210/24`** | las cuatro | 72 | **2.022,94** | **+1.361,50** | **2.891,66** | **+923,84** | 1,22 |

### 13.2 Coste 2×

| Variante | Clave cambiada | Ops | Neto | Δ neto vs original | DD | Δ DD vs original | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| **Original `5/200/150/12`** | — | 38 | 347,38 | — | 2.064,14 | — | 1,07 |
| Solo contratos `5→10` | `risk.max_contracts` | 38 | 153,24 | −194,14 | 2.448,40 | +384,26 | 1,02 |
| Solo SL `200→300` | `risk.max_sl_ticks` | 60 | −921,46 | −1.268,84 | 2.649,04 | +584,90 | 0,89 |
| Solo validez `150→210` | `strategy.setup_validity_minutes` | 46 | 1.430,54 | **+1.083,16** | 1.609,04 | **−455,10** | 1,25 |
| Solo tolerancia `12→24` | `strategy.retest_tolerance_ticks` | 38 | 1.156,36 | +808,98 | 1.866,74 | −197,40 | 1,23 |
| **Manual `10/300/210/24`** | las cuatro | 72 | **1.436,88** | **+1.089,50** | **3.023,82** | **+959,68** | 1,15 |

### 13.3 Los efectos individuales no suman el paquete manual

| Régimen | Δ manual real | Suma de los 4 efectos individuales | Residual / interacción |
|---|---:|---:|---:|
| 1× neto | +1.361,50 | +665,58 | +695,92 |
| 1× DD | +923,84 | +278,58 | +645,26 |
| 2× neto | +1.089,50 | +429,16 | +660,34 |
| 2× DD | +959,68 | +316,66 | +643,02 |

El residual es `Δ manual − suma de los cuatro efectos`; no es un quinto brazo, sino la interacción/no linealidad del paquete. Por eso el total manual **no se puede atribuir a una sola clave**.

### 13.4 Lectura

- **Neto: la mayor asociación individual es la validez `150→210`.** A 1× aporta **+1.155,08** con PF 1,33 y reduce el DD en **466,30**; a 2× aporta **+1.083,16** y reduce el DD en **455,10**. La tolerancia `12→24` es la segunda: **+808,24 / +808,98** y **−186,20 / −197,40** de DD. Los signos se mantienen en los dos regímenes.
- **Contratos y SL no son mejoras aisladas en esta muestra.** Contratos `5→10` deja el neto en **−98,82 / −194,14** y empeora el DD en **+357,38 / +384,26**. SL `200→300` es el peor brazo individual: **−1.198,92 / −1.268,84** de neto y **+573,70 / +584,90** de DD. Ambos signos también se repiten a 2×.
- **DD: el mayor empeoramiento individual es el SL**, seguido de contratos; validez y tolerancia lo reducen. El DD manual acaba en **+923,84 / +959,68**, mucho más que la suma de los cuatro efectos (**+278,58 / +316,66**): el deterioro del paquete es sobre todo interacción, no una clave aislada.
- **No hay una clave única que explique el +1.361,50 ni el +923,84.** La validez explica la mayor parte del neto individual, pero la suma de los cuatro efectos es solo **+665,58** a 1× (residual **+695,92**) y **+429,16** a 2× (residual **+660,34**). La conclusión es de **asociación condicionada al resto del paquete**, no de causalidad aislada.
- **Concentración por ventana.** La ganancia de validez se concentra en W1 y W6; la de tolerancia, sobre todo en W1 y W6, con W5 negativo. La manual completa mejora W1 y W4, pero empeora W3, W5 y W6 frente a la original. Es una mejora **no uniforme** en el tiempo, no un edge repartido por las seis ventanas.
- **Prioridad si se prioriza rentabilidad:** las dos claves de frecuencia son las únicas con efecto individual positivo y estable en 1× y 2×; contratos y SL no deben presentarse como mejoras por sí solos. Esto **no autoriza** a cambiar la config: el paquete manual no está descompuesto de forma aditiva y todo es in-sample.

### 13.5 Controles y límites

- **Referencias reproducidas:** original **661,44 / 1.967,82** y manual **2.022,94 / 2.891,66** a 1×; **347,38 / 2.064,14** y **1.436,88 / 3.023,82** a 2×. Coinciden con las cifras publicadas.
- **Aislamiento:** cada brazo se validó con un diff de **una sola clave** antes de simular; los cuatro brazos se ejecutaron en memoria, sin escribir configs. `data/config.json` (`9bf4f9c7…`) y `profiles/live_8765/config.json` (`1b981d24…`) no cambiaron; no se abrió la DB del 8765.
- **Holdout:** todas las sesiones terminan el **2026-06-30**; H1 (`2026-07-01 → 2026-10-30`) no se leyó.
- **Límite:** W1–W6 in-sample, una sola realización, 38–72 operaciones; no hay bootstrap nuevo, significación ni forward. No se adopta ningún cambio ni se toca el 8765.
- **Evidencia:** `reports/backtest/four_key_ablation_w1_w6.json` y `reports/backtest/FOUR_KEY_ABLATION_W1_W6.md`; runner: `reports/backtest/run_four_key_ablation.py`.

---

## 14. Propuestas de mejora priorizadas por rentabilidad

**Base de comparación.** Todas las cifras de propuesta de este apartado se miden **frente a la original `5/200/150/12`**, en W1–W6, 362 sesiones, 25.000 USD, con 1× `0,62/lado + 1 tick` y 2× `1,24/lado + 2 ticks`; `Δ DD` positivo significa empeoramiento. La **manual** de §13 es la base histórica `10/300/210/24`, no la viva `8/300` TP 2. **En §14 no se re-simuló nada**; la medición nueva de §15 es posterior y no altera estas cifras.

### 14.1 Qué está medido, sin ambigüedad

El JSON `four_key_ablation_w1_w6.json` y la tabla de §13 miden directamente **seis brazos**: original, contratos, SL, validez, tolerancia y manual completa. **No contienen un brazo combinado de frecuencia.** El brazo B `5/200/210/24` —validez 210 y tolerancia 24, manteniendo 5 contratos y SL 200— **sí está medido directamente**, pero en los artefactos P1 existentes, no en el JSON de ablación ni en la tabla de §13:

| Brazo | Medido en | Fuente | 1× net / DD / ops | 2× net / DD / ops |
|---|---|---|---|---|
| Original `5/200/150/12` | JSON/§13 | `four_key_ablation_w1_w6.json` | 661,44 / 1.967,82 / 38 | 347,38 / 2.064,14 / 38 |
| Validez `150→210` | JSON/§13 | ídem | 1.816,52 / 1.501,52 / 46 | 1.430,54 / 1.609,04 / 46 |
| Tolerancia `12→24` | JSON/§13 | ídem | 1.469,68 / 1.781,62 / 38 | 1.156,36 / 1.866,74 / 38 |
| Contratos `5→10` | JSON/§13 | ídem | 562,62 / 2.325,20 / 38 | 153,24 / 2.448,40 / 38 |
| SL `200→300` | JSON/§13 | ídem | −537,48 / 2.541,52 / 60 | −921,46 / 2.649,04 / 60 |
| Manual completa `10/300/210/24` | JSON/§13 | ídem | 2.022,94 / 2.891,66 / 72 | 1.436,88 / 3.023,82 / 72 |
| **B frecuencia `5/200/210/24`** | **Directo, fuera de JSON/§13** | P1: `_delta_dump_p1_5_200.json` y `_delta_x2_p1_5_200_final_20261126.json` | **1.992,26 / 1.947,82 / 46** | **1.607,02 / 2.044,14 / 46** |
| Suma validez+tolerancia (Δ, no brazo) | **No es un brazo** | Aritmética de §13 | **Δ +1.963,32 / Δ −652,50 / —** | **Δ +1.892,14 / Δ −652,50 / —** |

La fila B es la **medición directa** del paquete de frecuencia: 46 operaciones, `next_open`, base `10/300/210/24` con patch de riesgo `5/200`, coste 1×/2×. **B incumple el límite de DD a 2×: 2.044,14 > 2.000.** A 1× sí lo cumple: 1.947,82 ≤ 1.967,82. La fila “suma” es solo aritmética de los dos brazos individuales; **no es B y no se usa para decir que B cumple**. Las cifras de B no se presentan como si estuvieran en el JSON de ablación: no está allí; se verifican en P1. Las filas restantes coinciden exactamente con el JSON/§13. Frente a la manual completa, B directo pierde **−30,68** de neto y mejora **−943,84** de DD a 1×; a 2× gana **+170,14** y mejora **−979,68** de DD (fuente: `validacion_p1_20261125.json`).

### 14.2 Ranking de propuestas

Orden por **magnitud puntual de neto de las alternativas de frecuencia/individuales**, no por significación. La manual completa queda fuera del ranking por su DD y por cambiar cuatro claves. Ningún resultado es un efecto demostrado ni una promoción.

| # | Propuesta | Clave(s) que toca | Ops | Δ neto 1× | Δ DD 1× | Δ neto 2× | Δ DD 2× | PF 1×/2× | Estado frente al plan |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | **Frecuencia B `5/200/210/24`** | validez `150→210` + tolerancia `12→24`; mantiene contratos 5 y SL 200 | 46 | **+1.330,82** | **−20,00** | **+1.259,64** | **−20,00** | 1,37 / 1,28 | **No cumple DD 2×: 2.044,14 > 2.000.** A 1× sí: 1.947,82 ≤ 1.967,82. **No se promueve.** |
| 2 | **Solo validez** | `strategy.setup_validity_minutes` `150→210` | 46 | **+1.155,08** | **−466,30** | **+1.083,16** | **−455,10** | 1,33 / 1,25 | Medido; no validado. Alternativa escalonada. |
| 3 | **Solo tolerancia** | `strategy.retest_tolerance_ticks` `12→24` | 38 | **+808,24** | **−186,20** | **+808,98** | **−197,40** | 1,31 / 1,23 | Medido; no validado. Alternativa escalonada. |

**La suma de las dos claves de frecuencia no es la fila 1.** Su valor aritmético es **+1.963,32 / −652,50** a 1× y **+1.892,14 / −652,50** a 2×, pero al ejecutar la combinación directa B el resultado real es **+1.330,82 / −20,00** y **+1.259,64 / −20,00**. La diferencia entre la suma y B es la interacción de las dos claves; el único resultado que cuenta para promover o descartar es el directo. B sigue siendo la propuesta principal entre las alternativas de frecuencia/individuales por su neto directo y por su menor DD frente a la manual; a 1× su neto es 30,68 inferior al de la manual y a 2× es 170,14 superior, pero **no cumple el gate de DD a 2× y no se promueve**.

**Por qué la frecuencia es la candidata principal.** B directo supera a la original en **+1.330,82 / +1.259,64** de neto y reduce el DD **−20,00 / −20,00**. Frente a la manual completa, B pierde solo **−30,68** a 1×, gana **+170,14** a 2× y reduce el DD **−943,84 / −979,68**; su PF es 1,37 / 1,28 frente a 1,22 / 1,15. El residual no aditivo del paquete manual es **+695,92 / +660,34** de neto y **+645,26 / +643,02** de DD; el DD del paquete manual es **+923,84 / +959,68**. Ambos son compatibles con que contratos y SL añadan riesgo sin conservar el neto de frecuencia. Eso no convierte la suma en un resultado: B directo ya muestra que la interacción se lleva **632,50** de neto y **632,50** de DD frente a la suma, y aun así incumple el límite de 2.000 a 2×.

**Riesgo y límite de B.** Medición directa, in-sample, 46 operaciones; DD 2× **2.044,14**, 44,14 por encima del límite PM5; no hay significación ni forward; la viva `8/300` no se usa como medición de B. Las filas 2 y 3 son más simples, pero tienen menos neto y concentran la mejora en W1/W6; tampoco son adoptables sin validación.

### 14.3 Contratos, SL y el resto del paquete manual

**Contratos y SL no se promueven aisladamente.** En la ablación ambos tienen neto negativo y DD peor en los dos regímenes:

| Elemento | Δ neto 1× | Δ DD 1× | Δ neto 2× | Δ DD 2× | Decisión |
|---|---:|---:|---:|---:|---|
| Contratos `5→10` | **−98,82** | **+357,38** | **−194,14** | **+384,26** | No promover aislado |
| SL `200→300` | **−1.198,92** | **+573,70** | **−1.268,84** | **+584,90** | No promover aislado |
| Manual completa `10/300/210/24` | **+1.361,50** | **+923,84** | **+1.089,50** | **+959,68** | No adoptar; solo referencia |

Si se ordenara solo por neto a 1×, la manual completa (+1.361,50) quedaría por encima de B (+1.330,82); no entra en el ranking porque cambia cuatro claves, su DD empeora **+923,84 / +959,68** y no es una propuesta de frecuencia. Su neto positivo no justifica contratos ni SL: el residual es **+695,92 / +660,34** de neto y el DD del paquete es mucho mayor que el de B. **Condición para que contratos o SL tengan sentido:** solo después de que una frecuencia validada pase su gate, con un A/B separado y pre-registrado —contratos `5` vs `8/10` y SL `200` vs `300`— que muestre **neto marginal positivo a 2× y DD ≤ 2.000**; si no, se descartan. No se infiere su bondad de que estén presentes en el paquete manual.

**Resto del paquete manual.** El paquete histórico `10/300/210/24` queda **cerrado y no se replica**: contratos y SL ya están cubiertos arriba; TP 3, `or_mid`/`close`, `next_open`, `min_stop_or_ratio=0` y la ausencia de exclusiones no se midieron de forma aislada en §13. Para aislar la frecuencia, el control debe mantener **TP 3, `or_mid`/`close` y `next_open`**, no cambiarlos a la vez. La viva `8/300` TP 2, `or_retracement`/`touch`, `signal_price` es **otro paquete** y no se usa como evidencia de estas claves.

### 14.4 Plan de validación falsable `FREQ-1` (no ejecutado)

**Estado:** `FREQ-1` no se ejecuta. B ya está medido directamente en P1, y esa medición **falla** el gate de DD a 2×. El plan queda como criterio pre-registrado para una futura variante, no como una corrida pendiente.

**Brazos:** A original `5/200/150/12`; B `5/200/210/24`; C manual completa `10/300/210/24`. Misma ventana W1–W6, 362 sesiones, `data/bars.csv`, 25.000 USD, 1× y 2×, fill **`next_open`**, TP 3 y entrada `or_mid`/`close` en A, B y C. No se abre H1, no se toca la DB ni el 8765 y no se cambia ninguna config.

**Resultado directo ya disponible y criterios:**

| Criterio | Umbral | B directo | ¿Pasa? |
|---|---:|---:|---|
| Δ neto B−A, 1× | ≥ **+981,66** (50 % de +1.963,32) | **+1.330,82** | Sí |
| Δ neto B−A, 2× | ≥ **+946,07** (50 % de +1.892,14) | **+1.259,64** | Sí |
| DD B, 1× | ≤ **1.967,82** (DD original) | **1.947,82** | Sí |
| DD B, 2× | ≤ **2.000,00** (PM5) | **2.044,14** | **No** |
| Ops B | **40–60** | **46** | Sí |
| DD B vs C, 1× | ≤ **2.391,66** (2.891,66 − 500) | **1.947,82** | Sí |
| DD B vs C, 2× | ≤ **2.523,82** (3.023,82 − 500) | **2.044,14** | Sí |
| Neto B vs C, 1× | ≥ **1.522,94** (2.022,94 − 500) | **1.992,26** | Sí |
| Neto B vs C, 2× | ≥ **936,88** (1.436,88 − 500) | **1.607,02** | Sí |

La lógica del umbral de neto es explícita: B debe conservar **al menos la mitad** de la suma de los dos efectos individuales; los umbrales `+981,66` y `+946,07` son exactamente esa mitad. La regla del 50 % y el margen fijo de 500 (USD en neto, puntos de DD frente a C) son **convenciones pre-registradas, no parámetros estimados** de los datos; los umbrales resultantes son aritmética de esas reglas. El límite de DD 2× ≤ 2.000 y el rango de 40–60 operaciones también son **gates fijados a priori**. B los supera, pero **el gate de DD a 2× es obligatorio y no se cumple**: 2.044,14 > 2.000. Por tanto, **B no se promueve tal como está**. Si una futura variante baja el DD a 2× por debajo de 2.000 sin perder los umbrales anteriores, podría reconsiderarse; no se recalibran umbrales después de ver el resultado. No se ejecuta ninguna simulación en este apartado.

### 14.5 Base viva y verificación de la config del 8765

**La comparación con la viva no está medida para estas claves.** La viva es `8/300/210/24`, TP 2, `or_retracement`/`touch`, `signal_price`; B es `5/200/210/24` con TP 3, `or_mid`/`close` y `next_open`. Los artefactos de la viva comparan el **paquete completo** contra la original, no el efecto aislado de `150→210` o `12→24`. Como además cambian TP, entrada, fill, contratos y SL, **no se extrapola** ninguna mejora de §14.2 a la viva: queda **no medida**.

La configuración viva documentada en §1.0 se comprobó de nuevo contra el proceso que atiende ahora el 8765, solo con lecturas HTTP:

| Elemento | Documentado en §1.0 | Observado ahora | Coincide |
|---|---|---|---|
| Proceso | PID 16016, `127.0.0.1:8765` | PID 16016, listener y `/api/health` 200 | Sí |
| Instrumentos | MNQ / NQ / ES | `instrument=MNQ`, `reference_symbol=NQ`, `comparison_symbol=ES` | Sí |
| Contratos / SL | 8 / 300 ticks | `max_contracts=8`, `max_sl_ticks=300` | Sí |
| TP | 2,0 R | `tp_rr=2.0` | Sí |
| Sesión / ORB | 09:00–15:30 ET / 09:00–10:00 ET; cierre 15:55 | `trade_window_start=09:00`, `trade_window_end=15:30`, `session_close_time=15:55`, ORB `09:00–10:00`, `America/New_York` | Sí |
| Validez / retest | 210 min / 24 ticks | `setup_validity_minutes=210`, `retest_tolerance_ticks=24` | Sí |
| Modo / fill | `paper` / `signal_price` | `/api/status` `mode=paper`; `fill_model=signal_price` | Sí |
| Config viva | `profiles/live_8765/config.json` `1b981d…` | hash **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Sí |
| Config histórica | `data/config.json` `9bf4…` | hash **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f** | Sí |

`/api/config.settings` es **idéntico** a `profiles/live_8765/config.json` (0 diferencias). Frente a `data/config.json` difiere exactamente en `execution.fill_model`, `risk.max_contracts`, `strategy.entry_reference`, `strategy.entry_trigger` y `strategy.tp_rr`; por eso `data/config.json` sigue siendo la base histórica `10/300`, no la viva. Se añadieron a §1.0 las filas de instrumento y sesión que faltaban; los valores ya documentados no cambiaron.

**Integridad.** Solo se hicieron `GET /api/health`, `/api/status` y `/api/config`; no se reinició ni paró el proceso, no se escribió en la DB y no se modificó ninguna configuración. Los hashes de `profiles/live_8765/config.json` y `data/config.json` son los mismos al inicio y al cierre. No se ejecutó ningún backtest en este apartado y H1 (`2026-07-01 → 2026-10-30`) sigue sin abrirse.

## 15. Interacción de `min_stop_or_ratio=0,25` con la exclusión 12:00–14:00 (W1–W6)

**Medición nueva, no una inferencia.** Se ejecutaron dos corridas del harness `research/validate_delta.py dump` sobre la base manual `data/config.json` (`10/300/210/24`, TP 3, `or_mid`/`close`, `next_open`), W1–W6, 362 sesiones y `data/bars.csv`, a 1× (`0,62/lado + 1 tick`) y 2× (`1,24/lado + 2 ticks`). El brazo combinado aplica, en memoria, `risk.min_stop_or_ratio=0,25` y `risk.entry_exclusion_start=12:00` / `risk.entry_exclusion_end=14:00`. No se escribió ninguna config, no se usó la DB, no se tocó el 8765 y no se abrió H1. La base y los dos brazos individuales se tomaron de sus dumps existentes; solo el combinado es una corrida nueva en este apartado. El `config_sha256` de las ocho fuentes es `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.

| Brazo | Ops | Neto 1× | PF 1× | DD 1× | RDD 1× | Neto 2× | PF 2× | DD 2× | RDD 2× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Base manual `10/300/210/24` | 72 | 2.022,94 | 1,22 | 2.891,66 | 0,6996 | 1.436,88 | 1,15 | 3.023,82 | 0,4752 |
| Solo filtro `min_stop_or_ratio=0,25` | 43 | 3.809,60 | 1,92 | 1.660,04 | 2,2949 | 3.630,20 | 1,86 | 1.706,58 | 2,1272 |
| Solo exclusión `12:00–14:00` | 46 | 3.500,94 | 1,65 | 1.835,30 | 1,9076 | 3.186,38 | 1,58 | 1.880,10 | 1,6948 |
| **Combinado: filtro + exclusión** | **33** | **3.683,42** | **2,17** | **1.835,30** | **2,0070** | **3.541,34** | **2,10** | **1.880,10** | **1,8836** |

### 15.1 Aditividad del delta conjunto

El delta de cada brazo se calcula contra la base. Si los dos efectos fueran aditivos, el combinado debería sumar el delta del filtro y el de la exclusión. **No ocurre:** el delta conjunto es menor que esa suma en los dos regímenes.

| Régimen | Δ filtro vs base | Δ exclusión vs base | Suma individual | Δ combinado vs base | Interacción (conjunto − suma) | Neto esperado si fuera aditivo | Retenido | Perdido |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | **+1.786,66** | **+1.478,00** | **+3.264,66** | **+1.660,48** | **−1.604,18** | 5.287,60 | **50,86 %** | **49,14 %** |
| 2× | **+2.193,32** | **+1.749,50** | **+3.942,82** | **+2.104,46** | **−1.838,36** | 5.379,70 | **53,37 %** | **46,63 %** |

En niveles: el combinado da **3.683,42** a 1× y **3.541,34** a 2×, frente a los **5.287,60** y **5.379,70** que habría dado la suma aditiva. La diferencia es la interacción negativa: **−1.604,18 / −1.838,36**. Se conserva aproximadamente la mitad del efecto individual, no el efecto completo.

**El DD no se suma.** El combinado tiene **DD 1.835,30 / 1.880,10**, exactamente el DD de la exclusión sola en ambos regímenes, y peor que el del filtro solo (**1.660,04 / 1.706,58**). El resultado conjunto es, por tanto, **no aditivo en neto y no aditivo en DD**; el DD no debe presentarse como la suma de los DD individuales.

### 15.2 Lectura y estado

- **La combinación no domina al filtro solo:** pierde **126,18** de neto a 1× y **88,86** a 2×, y empeora el DD en **+175,26 / +173,52**. El filtro 0,25 solo obtiene más neto y menos DD que la combinación.
- La combinación sí supera a la exclusión sola en neto (**+182,48 / +354,96**), pero no recupera el delta del filtro ni su ventaja de DD.
- Por ventanas, el combinado da **W1 1.317,12 / W2 564,06 / W3 −739,20 / W4 2.685,68 / W5 0 / W6 −144,24**. La interacción es negativa en W1, W3, W5 y W6, positiva en W2 y nula en W4.
- El bootstrap del **brazo combinado frente a la base**, no de la interacción, da **p 0,4456** a 1× y **p 0,3456** a 2×; los IC95 % son **[−2.928,88; +5.765,52]** y **[−2.443,18; +6.202,63]**, ambos con cero. El LOO mínimo es **163,34 / 526,68** y hay **5/6** ventanas positivas. No se calculó un p específico para el contraste de interacción.

**Estado:** el resultado es una medición in-sample de una sola realización, no una promoción. **No se promueve la combinación ni se cambia la conclusión de §12/§14.** No hay forward, no se modificó la config viva, no se tocó el 8765 y H1 (`2026-07-01 → 2026-10-30`) sigue sin abrirse.

**Artefactos nuevos:** `reports/autoloop/_delta_dump_stopor025_excl_1200_1400.json` (1×), `reports/autoloop/_delta_x2_stopor025_excl_1200_1400.json` (2×), `reports/autoloop/interaccion_stopor025_excl_1200_1400_20261126.json` y `reports/autoloop/validacion_interaccion_stopor025_excl_1200_1400_20261126.json`. Los dumps base e individuales reutilizados son `_delta_dump_manual_base.json`, `_delta_x2_manual_base.json`, `_delta_dump_stop_or_025.json`, `_delta_x2_stop_or_025.json`, `_delta_dump_excl_1200_1400.json` y `_delta_x2_excl_1200_1400_rerun.json`. No se re-simularon la base ni los brazos individuales; solo se ejecutó el combinado. No se abrió H1; el 8765 permanece en `paper`.

---

## 16. Validación forward 12:00–12:30 — no ejecutada

**Solicitud.** Validar gratis la franja 12:00–12:30 con el arnés forward que ya captura esas horas, sin gastar un forward dedicado y sin tocar H1 ni el 8765.

**Resultado.** La validación **no se ejecutó**: no hay una captura forward con barras, sesiones u operaciones que cubra 12:00–12:30. Las dos ventanas pre-registradas son esqueletos; la ventana `2026-12-01` empieza después de la fecha de este informe (`2026-11-26`), así que una captura prospective de esas horas no puede existir todavía. No se inventaron métricas, no se reutilizó W1–W6, no se usó el burn-in ni el holdout H1, y no se consumió ningún forward dedicado.

| Comprobación | Estado observado |
|---|---|
| `data/forward/2026-12-01_p1_filter025/capture/manifest.json` | `status=skeleton_awaiting_capture`; `sessions.count=0`; `bars.rows=0` |
| `data/forward/2026-12-01_p1_filter025/capture/bars_forward.csv` | 60 bytes; solo cabecera; 0 filas; SHA-256 `a8935f0aaef4d05b59706ffad239252bccb44e7530b3019e9fd24e3ac033b70d` |
| `data/forward/2026-12-01_p1_filter025/arms/control/signals.jsonl` y `data/forward/2026-12-01_p1_filter025/arms/treatment/signals.jsonl` | 0 bytes; sin sesiones; no hay operaciones que analizar |
| `data/forward/2026-12-01_p1_dd2000/capture/manifest.json` | `status=skeleton_awaiting_capture`; `sessions.count=0`; CSV de 60 bytes con 0 filas |
| `data/forward/HARNESS-*` | Ventanas de prueba del arnés: sin feed y 0 operaciones; no son desempeño ni forward |
| `data/real/bars_mnq_nq_es_1m.csv` | Termina el `2026-06-30`; cubre W1–W6, no la ventana forward |
| `reports/backtest/forward_validation.json` | 0 sesiones forward disponibles; H1 no ejecutado |

**Lectura.** No hay ninguna cifra forward que añadir. `12:00–12:30` sigue siendo solo el diagnóstico in-sample de §9.7/§12.4 (9 operaciones, 9/9 `stop_loss`, −2.007,26 USD) y **no se convierte en regla, no se pre-registra y no se aplica al 8765**. Las decisiones y cifras de §12.4, §14 y §15 quedan intactas.

**Integridad.** `data/config.json` conserva `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` y `profiles/live_8765/config.json` conserva `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; el 8765 sigue en `paper`, PID **16016**, sin reinicio, parada ni escritura. No se ejecutó ningún backtest, no se abrió la DB y H1 (`2026-07-01 → 2026-10-30`) sigue sellado. El único cambio de este apartado es documental.
