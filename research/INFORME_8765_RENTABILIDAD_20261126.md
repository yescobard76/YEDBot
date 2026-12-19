> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11 y §12).  
> Se conserva por trazabilidad; sus p/IC previos a R3 están superados por §12.5. No actualizar aquí.

# Informe de rentabilidad — configuración viva del 8765 frente a la original

**Fecha de corte:** 2026-11-26 (hora local del proyecto)  
**Tipo de análisis:** solo lectura; ninguna escritura en la configuración viva, la DB, el holdout ni artefactos reales.  
**Alcance:** W1–W6, 362 sesiones, `data/bars.csv`, capital inicial 25.000 USD, modo `paper`.  
**Holdout:** H1 (`2026-07-01` → `2026-10-30`) **no leído, no ejecutado y no usado para elegir nada**.

> **Conclusión en una línea:** la configuración viva del 8765 gana en el resultado nominal (+4.550,66 USD de control pareado frente a +661,44 de la original), pero **no demuestra una superioridad robusta**. El 78,9 % de esa diferencia es el cambio de fill a `signal_price`; con el fill comparable `next_open` la ventaja baja a **+820,18 USD** (IC 95 % −3.646,70 a +5.451,06; p = 0,7266) y el drawdown **empeora** en +86,64 USD. A costes 2× la ventaja justa es +667,36 USD (p = 0,775) con +220,78 USD más de DD. La exclusión horaria 11:30–13:30 y P1 mejoran el punto, pero tampoco alcanzan significación.

---

## 1. Qué está corriendo realmente en el 8765

### 1.1 Proceso y estado

| Dato | Valor comprobado |
|---|---|
| Proceso | PID **16016** |
| Listener | `127.0.0.1:8765` |
| Comando | `python -m uvicorn server.main:app --host 127.0.0.1 --port 8765` |
| `/api/status` | `status=stopped`, `mode=paper`, sesión **2026-06-30** |
| Operaciones | **72** |
| Neto DB | **+4.883,88 USD** |
| Profit factor DB | **1,55** |
| Drawdown DB | **1.330,82 USD** (4,77 %) |
| Posición abierta | Ninguna |

El **servidor** está vivo, pero el **motor está detenido** porque terminó el CSV el 2026-06-30. Esto no es un forward posterior al dataset.

### 1.2 Prueba de que la configuración cargada es la viva actual

No se asumió que el archivo modificado fuera lo que corre. Se comprobó de tres formas independientes:

1. **API = archivo, campo por campo.**  
   `GET http://127.0.0.1:8765/api/config` devuelve `settings`; se comparó el diccionario completo contra `profiles/live_8765/config.json` y el resultado fue **`exact_match=True`**. No es una comparación de solo nueve campos: coincide todo el objeto de settings.
2. **La DB guarda el hash canónico de la config del experimento.**  
   `profiles/live_8765/yedbot.db`, clave `experiment.paper`:
   - `config_sha256` = `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`
   - `config_hash_algorithm` = `sha256-canonical-config-v1`
   - `sessions` = 362
   El hash canónico no es el SHA-256 del archivo, pero identifica la misma configuración que la API sirve.
3. **La secuencia de arranque demuestra que el motor se reinició después de escribir la config.**  
   El proceso arrancó el **2026-11-25 17:16:56** (hora local, CST). La config se escribió a las **18:37:37**. La DB registra:
   - `18:37:49` — “Estadísticas reiniciadas — 72 operaciones eliminadas — equidad inicial 25.000 USD”
   - `18:37:53` — “Motor iniciado”
   - `18:37:54` — primera sesión, `2025-01-10`
   - `2026-11-26 00:24:22` — “Fin de los datos disponibles; motor detenido”

   Por tanto, los 72 trades actuales se generaron **después** de la escritura de la config y con la configuración que la API y la DB identifican, no con la que existía al arrancar el proceso.

**Hash del archivo vivo:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`  
**SHA-256 de la DB:** `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`

---

## 2. Diferencia exacta entre la config viva y la original

### 2.1 Cómo se reconstruye la original

La “original establecida” se tomó de la base canónica del proyecto:

- `profiles/backtest_real/config.json` (tracked; SHA-256 `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`).
- Parche aplicado **en memoria**: `strategy.setup_validity_minutes=150`, `strategy.retest_tolerance_ticks=12`.
- Resultado: **5/200/150/12**, TP 3,0, `or_mid`/`close`, `next_open`.

`docs/protocolo_backtest.lock.json` confirma los mismos parámetros de estrategia (5/200/150/12, TP 3, `or_mid`/`close`, `next_open`). Su feed es `data/real/...` raw y replay 2,5; **no se usó para el P&L** porque habría mezclado otro dataset. La comparación usa el mismo `data/bars.csv` que la viva, a través de `profiles/backtest_real`.

### 2.2 Diff campo por campo: viva actual vs original

Hay **9 diferencias**, de las que **8 son económicas** y una (`replay_speed`) no afecta al P&L:

| Campo | Original | Viva actual | Naturaleza / efecto esperado |
|---|---:|---:|---|
| `risk.max_contracts` | **5** | **8** | Más tamaño; más P&L nominal y más DD |
| `risk.max_sl_ticks` | **200** | **300** | Stops más profundos; más riesgo por operación |
| `strategy.setup_validity_minutes` | **150** | **210** | Más tiempo para validar setups; más cobertura |
| `strategy.retest_tolerance_ticks` | **12** | **24** | Más tolerancia de retest; más entradas |
| `strategy.tp_rr` | **3,0** | **2,0** | Más aciertos, menor ganancia media |
| `strategy.entry_reference` | **`or_mid`** | **`or_retracement`** | Entrada más anticipada |
| `strategy.entry_trigger` | **`close`** | **`touch`** | Entrada antes de confirmación de cierre |
| `execution.fill_model` | **`next_open`** | **`signal_price`** | Supuesto de fill más favorable; **no es una regla de estrategia** |
| `feed.replay_speed` | **4,5** | **8,0** | Solo velocidad de replay; **0,00 USD de efecto medido** |

No hay otras diferencias económicas. `min_stop_or_ratio` es 0,00 en ambas; las exclusiones horarias están vacías; comisión 0,62/lado y slippage 1 tick en 1×.

### 2.3 Cambios pendientes en git: no confundir con la original

| Ruta | Estado | ¿Afecta a la estrategia? | Lectura |
|---|---|---|---|
| `profiles/live_8765/config.json` | ` M` preexistente | **Sí** | Es la config viva analizada; no se modificó en este análisis |
| `data/config.json` | ignorado por git | **No** | Base 10/300/210/24, TP 3, `or_mid`/`close`, `next_open`; **no es la viva ni la original** |
| `profiles/backtest_real/config.json` | limpio | **No** | Base de la original; no se tocó |
| `server/engine.py`, `tests/test_engine_control.py` | ` M` preexistente | No son parámetros | Código/pruebas ya modificados antes; no se editaron |
| Docs, frontend, reportes y datos forward | preexistentes | **No** | No se usaron para el veredicto ni se modificaron aquí |

El `git diff` de la config viva contra `HEAD` muestra **5 campos**, porque `HEAD` contiene la base manual 10/300/210/24, TP 3, `or_mid`/`close`, `next_open`:

| Campo | `HEAD` | Viva actual |
|---|---:|---:|
| `max_contracts` | 10 | **8** |
| `tp_rr` | 3,0 | **2,0** |
| `entry_reference` | `or_mid` | **`or_retracement`** |
| `entry_trigger` | `close` | **`touch`** |
| `fill_model` | `next_open` | **`signal_price`** |

Ese diff de 5 campos **no es** el diff contra la original: la original también tiene 5 contratos, 200 ticks de SL, 150/12 de validez/tolerancia y TP 3. El diff correcto contra la original es el de la tabla de §2.2 (9 campos).

---

## 3. Método de medición

- **Runner:** los scripts existentes `reports/backtest/_manual_common.py` (`run_windows`, `aggregate`) y `reports/backtest/_windows.py`, con `server.backtest._simulate`.
- **Dataset:** `data/bars.csv`, SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, 362 sesiones.
- **Ventanas:** W1–W6, desde 2025-01-10 hasta 2026-06-30. Cada ventana se simula con 25.000 USD iniciales y se concatenan los trades; no se usa H1.
- **Costes 1×:** comisión 0,62 por contrato y lado; slippage 1 tick.
- **Costes 2×:** comisión 1,24 por contrato y lado; slippage 2 ticks.
- **Incertidumbre:** bootstrap por sesiones, **10.000 remuestras**, bloques de `ceil(sqrt(362)) = 20` sesiones, semilla **20250102**; IC 95 % y p bilateral. El bootstrap es del **delta pareado diario**, no del neto aislado.
- **Ejecución real:** una corrida 1× con 19 brazos (1.183,3 s) y una corrida 2× con 6 brazos principales (467,0 s), en procesos separados, sin escribir en la config viva ni en las DBs. El runner temporal se eliminó al terminar.
- **Holdout:** el calendario se valida con `max(calendar) < 2026-07-01`; H1 no se leyó.

**Limitación principal:** todo es **in-sample** sobre W1–W6. La comparación es limpia en datos y método, pero no es un forward ni una prueba fuera de muestra. No hay una DB de la original en vivo: la original es un backtest canónico.

---

## 4. Rentabilidad: cifras principales

### 4.1 Control pareado, 1× (USD, 25.000 iniciales)

| Configuración | Fill | Ops | Neto USD | PF | DD USD | Win rate | Expectativa USD/op | Avg R |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, TP 3, `or_mid`/`close` | `next_open` | 38 | **661,44** | 1,13 | **1.967,82** | 31,58 % | 17,41 | 0,13 |
| Viva `8/300/210/24`, TP 2, retracement/touch | `signal_price` | 72 | **4.550,66** | 1,58 | **1.330,82** | 47,22 % | 63,20 | 0,31 |
| Viva, mismo fill que la original | `next_open` | 72 | **1.481,62** | 1,17 | **2.054,46** | 47,22 % | 20,58 | 0,15 |
| P1 `5/200/210/24`, TP 3, `or_mid`/`close` | `next_open` | 46 | **1.992,26** | 1,37 | **1.947,82** | 32,61 % | 43,31 | 0,25 |
| Viva + exclusión 11:30–13:30 | `next_open` | 31 | **2.327,26** | 1,86 | **710,50** | 54,84 % | 75,07 | 0,33 |

La **DB real** marca 72 ops / **+4.883,88 USD** / PF 1,55 / DD 1.330,82. No es una tercera señal: frente al control pareado con `signal_price` (+4.550,66) la diferencia es **+333,22 USD**, explicada por capitalización continua y sizing compuesto de la cuenta paper; el control reinicia el capital por ventana.

### 4.2 Deltas pareados, 1× e intervalos

| Comparación | Δ ops | Δ neto USD | IC 95 % del Δ neto | p bilateral | Ventanas con Δ > 0 | Δ DD USD |
|---|---:|---:|---|---:|---:|---:|
| Viva `signal_price` − original | +34 | **+3.889,22** | [−687,32; +8.814,49] | 0,0996 | 5/6 | **−637,00** |
| Viva `next_open` − original | +34 | **+820,18** | [−3.646,70; +5.451,06] | 0,7266 | 3/6 | **+86,64** |
| P1 `next_open` − original | +8 | **+1.330,82** | [−575,46; +3.694,42] | 0,2214 | 3/6 | **−20,00** |
| Viva `next_open` + exclusión − viva `next_open` | −41 | **+845,64** | [−2.671,93; +4.252,25] | 0,6248 | 5/6 | **−1.343,96** |
| Viva `signal_price` − viva `next_open` | 0 | **+3.069,04** | [+1.363,67; +4.883,31] | < 0,0001 | 5/6 | **−723,64** |
| Viva SL 200 `next_open` − viva `next_open` | −24 | **−1.468,36** | [−4.350,50; +1.035,53] | 0,2900 | 2/6 | +115,44 |
| Viva 10 contratos `next_open` − viva `next_open` | 0 | **+62,52** | [0,00; +187,56] | 0,7246 | 1/6 | −62,52 |

**Lectura:** el IC de la comparación honesta (`next_open`) incluye cero con amplitud enorme; el único delta estadísticamente contundente es el **fill** (+3.069,04), que es precisamente el que no es una regla de estrategia. P1 y la exclusión tienen puntos positivos, pero sus IC también incluyen cero.

### 4.3 Por ventana, 1× (neto USD)

| Ventana | Original | Viva `signal_price` | Viva `next_open` | P1 | Exclusión `next_open` |
|---|---:|---:|---:|---:|---:|
| W1 · 2025-01-10 → 2025-03-31 | +364,82 | +1.486,16 | +359,88 | +1.700,06 | +554,60 |
| W2 · 2025-04-01 → 2025-06-30 | +268,40 | +291,98 | +71,48 | +445,44 | +327,82 |
| W3 · 2025-07-01 → 2025-09-30 | −110,46 | −166,72 | −883,72 | −238,40 | −395,94 |
| W4 · 2025-10-01 → 2025-12-31 | +2.034,12 | +2.687,98 | +2.601,98 | +1.960,60 | +1.725,68 |
| W5 · 2026-01-02 → 2026-03-31 | −1.036,52 | −389,56 | −376,06 | −1.240,22 | −139,24 |
| W6 · 2026-04-01 → 2026-06-30 | −858,92 | +640,82 | −291,94 | −635,22 | +254,34 |
| **Total** | **+661,44** | **+4.550,66** | **+1.481,62** | **+1.992,26** | **+2.327,26** |

La ventaja nominal está muy concentrada: W1, W4 y W6 explican la mayor parte; W3 y W5 son negativas en todas las variantes. La exclusión es la que mejor reparte el resultado, pero también la que menos opera.

### 4.4 Estrés de costes 2×

| Configuración | Ops | Neto USD | PF | DD USD | Δ neto vs original | p vs original |
|---|---:|---:|---:|---:|---:|---:|
| Original | 38 | **347,38** | 1,07 | 2.064,14 | — | — |
| Viva `signal_price` | 72 | **3.954,80** | 1,49 | 1.371,14 | +3.607,42 | 0,1258 |
| Viva `next_open` | 72 | **1.014,74** | 1,11 | 2.284,92 | +667,36 | 0,7750 |
| P1 `next_open` | 46 | **1.607,02** | 1,28 | 2.044,14 | +1.259,64 | 0,2376 |
| Exclusión 11:30–13:30 `next_open` | 31 | **2.163,02** | 1,78 | 766,50 | +1.815,64 | no calculado |
| Viva SL 200 `next_open` | 48 | **−376,98** | 0,95 | 2.359,30 | −724,36 | no calculado |

En 2×:

- Viva `next_open` − original: **+667,36 USD**, IC [−3.800,12; +5.274,57], p = 0,7750; DD **+220,78**.
- P1 − original: **+1.259,64 USD**, IC [−613,74; +3.573,85], p = 0,2376; DD −20,00.
- Exclusión − viva `next_open`: **+1.148,28 USD**, IC [−2.371,25; +4.575,84], p = 0,5106; 5/6 deltas positivos; DD −1.518,42.
- P1 − viva `next_open`: **+592,28 USD** (punto; sin bootstrap específico de ese par); DD −240,78.
- SL 200 − viva `next_open`: **−1.391,72 USD**, p = 0,3154; 2/6; DD +74,38.

P1 y la exclusión siguen superando a la viva justa en 2×, pero **ninguna diferencia es significativa**. P1 incumple el umbral de DD 2.000 (2.044,14) y la viva justa lo incumple más (2.284,92); la exclusión es la única de las tres que queda claramente por debajo.

---

## 5. Atribución: qué diferencia aporta y qué no

### 5.1 Ablación one-at-a-time desde la original (1×, mismo fill `next_open`)

Cada fila cambia **una sola clave** respecto de la original. Los importes son el neto del brazo, el delta contra la original, su IC 95 % y el DD resultante.

| Cambio aislado | Ops | Neto USD | Δ neto vs original | IC 95 % | p | DD USD | Ventanas Δ > 0 |
|---|---:|---:|---:|---|---:|---:|---:|
| `max_contracts` 5 → 8 | 38 | 640,52 | −20,92 | [−960,32; +1.161,03] | 0,9006 | 2.217,24 | 2/6 |
| `max_sl_ticks` 200 → 300 | 60 | −537,48 | −1.198,92 | [−2.920,36; +675,76] | 0,2102 | 2.541,52 | 1/6 |
| `setup_validity_minutes` 150 → 210 | 46 | 1.816,52 | +1.155,08 | [−470,40; +3.227,69] | 0,2044 | 1.501,52 | 3/6 |
| `retest_tolerance_ticks` 12 → 24 | 38 | 1.469,68 | +808,24 | [−851,67; +2.985,84] | 0,4310 | 1.781,62 | 3/6 |
| `tp_rr` 3,0 → 2,0 | 38 | 843,68 | +182,24 | [−2.204,01; +2.668,57] | 0,8820 | 1.643,04 | 3/6 |
| `entry_reference` `or_mid` → `or_retracement` | 31 | −28,76 | −690,20 | [−5.877,90; +4.379,14] | 0,8108 | 2.053,10 | 3/6 |
| `entry_trigger` `close` → `touch` | 40 | −265,70 | −927,14 | [−1.985,14; +146,37] | 0,0948 | 2.592,54 | 1/6 |
| `fill_model` `next_open` → `signal_price` | 38 | 1.415,94 | +754,50 | [−410,51; +2.439,53] | 0,3354 | 2.081,82 | 3/6 |
| `replay_speed` 4,5 → 8,0 | 38 | 661,44 | **0,00** | [0,00; 0,00] | 1,0000 | 1.967,82 | 0/6 |

**No son efectos aditivos.** La suma de los ocho efectos económicos aislados es **+62,88 USD**, mientras que la diferencia real de la viva con `signal_price` es **+3.889,22 USD**. El residuo de interacción es **+3.826,34 USD**. Esto significa que no se puede decir “el SL 300 aporta X” o “el touch aporta Y” a partir de esta tabla: la combinación cambia el resultado.

Lo que sí se puede afirmar:

- **`setup 210` y `retest 24` son los cambios aislados con señal positiva más clara** (+1.155,08 y +808,24), aunque ninguno es significativo por separado.
- **`touch` y `or_retracement` aislados son negativos** (−927,14 y −690,20); el `touch` es el más cercano a una señal (p = 0,0948, solo 1/6 ventanas positivas).
- **`max_sl_ticks=300` aislado es el peor cambio económico** (−1.198,92; DD +573,70). Sin embargo, en P1 el SL 200 funciona dentro de un bundle con TP 3 y entrada original; **no se debe extrapolar a “SL 200 solo”**.
- **`TP 2` aislado es casi neutro** (+182,24, p = 0,882).
- **`max_contracts 8` aislado es neutro** (−20,92, p = 0,9006).
- **`signal_price` en el contexto de la original solo da +754,50 no significativo**, pero en el contexto de la viva da **+3.069,04** con IC que excluye cero. Es un efecto de interacción/fill, no una mejora de señal.
- **`replay_speed` es exactamente 0,00**: el 4,5 vs 8,0 es irrelevante para el P&L.

### 5.2 Descomposición del resultado nominal

| Componente | Importe USD | % del delta nominal |
|---|---:|---:|
| DB paper − original (+4.883,88 − 661,44) | +4.222,44 | 100 % |
| Capitalización continua DB vs control pareado | +333,22 | 7,9 % |
| Delta controlado viva `signal_price` − original | +3.889,22 | 92,1 % |
| Efecto fill `signal_price` − `next_open` | **+3.069,04** | **72,7 % del total DB / 78,9 % del controlado** |
| Delta justo viva `next_open` − original | **+820,18** | 19,4 % del total DB |
| Tiempo/ventana distinta | 0,00 | 0 % |

La frase “la viva gana +4.222 USD” es correcta como resultado de cuenta paper, pero **no como edge de estrategia**. Al mismo fill, la mejora es +820,18 y el DD es peor.

---

## 6. Por qué la superioridad no es robusta

1. **Significación:** el delta justo +820,18 tiene IC [−3.646,70; +5.451,06] y p = 0,7266. El delta con `signal_price` +3.889,22 tiene p = 0,0996. Ninguno permite rechazar “sin diferencia” con esta muestra.
2. **Drawdown:** con el fill justo, el DD sube de 1.967,82 a **2.054,46** (+86,64). La viva no domina en riesgo cuando se mide honestamente.
3. **Costes 2×:** la ventaja justa cae a **+667,36** (p = 0,775) y el DD sube a **2.284,92** (+220,78 frente a la original). No resiste el estrés de costes como mejora clara.
4. **Concentración:** la ventaja nominal depende de W1/W4/W6; W3 y W5 son negativas en todas las variantes. La exclusión es la que mejor reparte, pero reduce la muestra a 31 trades.
5. **Fill:** el 78,9 % del delta controlado es `signal_price`. Sin demostrar que ese fill es executable en real, la comparación no mide la estrategia.
6. **In-sample:** W1–W6 se usaron para desarrollar y elegir; no hay forward ni holdout. P1 y la exclusión son candidatas, no mejoras confirmadas.
7. **Original no es “mejor” por defecto:** la original también tiene un resultado modesto (+661,44; DD 1.967,82) y a 2× cae a +347,38. El veredicto no es “volver a la original”, sino “no promover la viva por su resultado nominal”.

---

## 7. Mejoras de estrategia priorizadas por rentabilidad

**Regla:** no se ha aplicado nada. Ninguna de estas propuestas es “en caliente”: la config se carga al iniciar el motor; un cambio de estrategia exige guardar la config y **reiniciar el motor** (o el flujo de actualización equivalente), no basta editar el archivo. El 8765 no se tocó.

### 7.1 Prioridad 0 — medición, no mejora de estrategia

| Cambio | Actual | Propuesto | Evidencia | Riesgo | Aplicación |
|---|---|---|---|---|---|
| `execution.fill_model` | `signal_price` | **`next_open`** para evaluar y para el forward | Baja el neto reportado de 4.550,66 a 1.481,62 en 1× y de 3.954,80 a 1.014,74 en 2×; elimina el 78,9 % del delta que es fill | El resultado “empeora” porque deja de contar un supuesto favorable; no es una pérdida real, es una medición más honesta | Requiere reinicio/reload del motor |

Sin este cambio, cualquier conclusión de rentabilidad está midiendo principalmente el fill.

### 7.2 Prioridad 1 — exclusión horaria 11:30–13:30

| Campo | Actual | Propuesto |
|---|---:|---:|
| `risk.entry_exclusion_start` | vacío | **`11:30`** |
| `risk.entry_exclusion_end` | vacío | **`13:30`** |
| `execution.fill_model` | `signal_price` | **`next_open`** |
| Resto | — | Sin cambios (8 contratos, TP 2, etc.) |

**Evidencia medida (1× / 2×):**

- 31 ops, **+2.327,26 / +2.163,02 USD**, PF **1,86 / 1,78**, DD **710,50 / 766,50**.
- Frente a la viva `next_open`: **+845,64 USD** (IC [−2.671,93; +4.252,25], p = 0,6248) y **+1.148,28 USD** (IC [−2.371,25; +4.575,84], p = 0,5106) en 2×.
- **5/6 deltas por ventana positivos** frente a la viva justa en ambas corridas; el único negativo es W4.
- **Pero** frente a la viva `signal_price` pierde **−1.292,40 USD** (p = 0,5332): la mejora depende de que se acepte el fill `next_open`.

**Riesgo/penalización:** reduce las operaciones un 57 % (72 → 31); muestra pequeña; no significativa; el punto positivo puede ser selección de ventana; sensible al fill. **No es una mejora confirmada: es la hipótesis con mejor punto y mejor DD.**

**Experimento mínimo:** correr P1 + exclusión con `next_open`, 1× y 2×, y exigir que supere a P1 y mantenga DD < 2.000 y 5/6 ventanas; después, forward pre-registrado. **Requiere reinicio.**

### 7.3 Prioridad 2 — P1: volver a TP 3, entrada original y SL 200, conservando 210/24

| Campo | Actual | P1 |
|---|---:|---:|
| `risk.max_contracts` | 8 | **5** |
| `risk.max_sl_ticks` | 300 | **200** |
| `strategy.tp_rr` | 2,0 | **3,0** |
| `strategy.entry_reference` | `or_retracement` | **`or_mid`** |
| `strategy.entry_trigger` | `touch` | **`close`** |
| `strategy.setup_validity_minutes` | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 24 | 24 |
| `execution.fill_model` | `signal_price` | **`next_open`** |

**Evidencia medida (1× / 2×):**

- 46 ops, **+1.992,26 / +1.607,02 USD**, PF **1,37 / 1,28**, DD **1.947,82 / 2.044,14**.
- Frente a la original: **+1.330,82 USD** (IC [−575,46; +3.694,42], p = 0,2214) en 1×; **+1.259,64** (IC [−613,74; +3.573,85], p = 0,2376) en 2×.
- Frente a la viva `next_open`: **+510,64 USD** en 1× y **+592,28** en 2× (punto; sin bootstrap específico); DD **−106,64** en 1× y **−240,78** en 2×.
- La mejora se consigue **con 5 contratos**, no con 8: es más eficiente por contrato, pero no está aislado el efecto de bajar el tamaño.

**Riesgo/penalización:** in-sample; 3/6 ventanas; W5 y W6 siguen negativas (W5 −1.240,22, W6 −635,22 en 1×); p > 0,22; en 2× el DD 2.044,14 supera el umbral de 2.000. No es una mejora confirmada.

**Experimento mínimo:** si se quiere conservar el tamaño actual, correr **P1 con 8 contratos** (una sola variable) 1×/2×; si se acepta 5, validar P1 tal cual en forward. **Requiere reinicio.**

### 7.4 Prioridad 3 — no aumentar el tamaño a 10

| Cambio | Evidencia | Lectura |
|---|---|---|
| `max_contracts` 8 → 10 | 1× `next_open`: +62,52 USD (IC [0,00; +187,56], p = 0,7246; 1/6 ventanas); `signal_price`: +64,28 (p = 0,7304) | Sin señal; el tamaño no crea edge y añade exposición |

**Riesgo:** más contratos y más DD en la mayoría de configuraciones; no lo respalda la muestra. **No aplicar.**

### 7.5 Lo que no se debe aplicar solo

| Cambio | Evidencia | Decisión |
|---|---|---|
| `max_sl_ticks` 300 → 200 aislado | 1× `next_open`: +13,26 USD, **−1.468,36** frente a la viva justa, DD 2.169,90; 2×: −376,98, DD 2.359,30 | **Rechazar como cambio aislado**; el SL 200 solo funciona dentro de P1 con TP 3/entrada original |
| `entry_trigger` `touch` aislado | −927,14 USD vs original, p = 0,0948, 1/6 ventanas | Solo tiene sentido revertirlo dentro de P1; no hay evidencia de que `touch` aporte |
| `entry_reference` `or_retracement` aislado | −690,20 USD, p = 0,8108 | Igual: no aislar |
| `tp_rr` 3 → 2 aislado | +182,24 USD, p = 0,8820 | Neutro; el TP 2 no explica la mejora |
| `setup_validity` 150 → 210 aislado | +1.155,08 USD, p = 0,2044 | Positivo pero no significativo; ya está en la viva |
| `retest_tolerance` 12 → 24 aislado | +808,24 USD, p = 0,4310 | Positivo pero no significativo; ya está en la viva |
| `setup_validity` 210 → 240 | **No medido en la viva**; la evidencia 150→240 es de otra base | Hipótesis; no recomendar sin corrida específica |
| `min_stop_or_ratio=0,25` | No medido en esta ablación | Hipótesis de otra base; no incluir en el ranking |

### 7.6 Ranking final

**Por punto estimado con fill `next_open`, en la muestra:**

1. **Exclusión 11:30–13:30** — +845,64 / +1.148,28 USD frente a la viva justa; DD 710,50 / 766,50; 5/6 deltas. **Medido, no significativo; hipótesis fuerte.**
2. **P1** — +510,64 / +592,28 USD frente a la viva justa; +1.330,82 / +1.259,64 frente a la original; DD 1.947,82 / 2.044,14. **Medido, candidato; p > 0,22.**
3. **No aumentar a 10 contratos** — +62,52 USD, p = 0,7246; sin evidencia. **No aplicar.**
4. **SL 200 aislado** — −1.468,36 / −1.391,72 USD frente a la viva justa. **Rechazar.**

**Secuencia recomendada:** si se va a invertir en una validación, empezar por **P1** como bundle estructural (es el que corrige las diferencias que la ablación señala como negativas y mantiene 210/24), y validar **P1 + exclusión** como siguiente experimento. La exclusión tiene mejor punto y DD, pero su ventaja desaparece con `signal_price` y su muestra es de 31 trades; no debe promoverse sola sin forward. Ninguna se adopta en caliente ni se aplica al 8765 en este informe.

---

## 8. Integridad y estado final

| Comprobación | Resultado |
|---|---|
| 8765 PID / listener | **16016** / `127.0.0.1:8765` |
| 8765 detenido/reiniciado | **No** |
| Config viva | `1b981d…`, hash antes y después idéntico; no editada |
| DB viva | 72 trades / +4.883,88 / hash `4b56cb4e…`; consultas `mode=ro`, `PRAGMA query_only=ON` |
| Original física | `profiles/backtest_real/config.json` `8fd7…`; parche 150/12 en memoria, sin escritura |
| `data/config.json` | `9bf4…`; ignorado; no modificado; no usado como viva/original |
| Dataset | `data/bars.csv` `1cc455e9…`; W1–W6; 362 sesiones |
| Holdout | H1 no leído, no ejecutado, no usado |
| Artefactos reales | No regenerados |
| Archivos temporales | Eliminados después de la corrida |
| Commit | Ninguno |

`git status` mantiene las modificaciones y archivos no versionados que ya existían antes de este análisis (incluida `profiles/live_8765/config.json`, docs, frontend y datos forward). **Este análisis solo añade este informe**; no ha cambiado la config viva, la DB, el holdout ni resultados reales.

---

## 9. Reproducción y fuentes

- `profiles/live_8765/config.json` — config viva, hash `1b981d…`.
- `profiles/live_8765/yedbot.db` — DB paper de solo lectura; 72 trades; `experiment.paper`.
- `profiles/backtest_real/config.json` — base de la original; hash `8fd7…`.
- `reports/backtest/_manual_common.py` — `run_windows`, `aggregate`, `ORIGINAL_FREQUENCY_PATCH`.
- `reports/backtest/_windows.py` — W1–W6 y sesiones.
- `reports/autoloop/_delta_calendar.json` — calendario de 362 sesiones; máximo 2026-06-30.
- `data/bars.csv` — dataset ajustado; hash `1cc455e9…`.
- `docs/protocolo_backtest.lock.json` — definición de la original (5/200/150/12, TP 3, `or_mid`/`close`, `next_open`).
- `reports/INFORME_8765_MANUAL_VS_ORIGINAL_DB_20261126.md` — antecedente de la DB y del replay; no sustituye las cifras de esta corrida.

**Método de cálculo:** `server.backtest._simulate` por ventana; concatenación de trades; `server.stats.compute_stats` para PF, win rate, expectativa, R y DD; neto en USD; DD en USD sobre 25.000 iniciales; bootstrap pareado por sesión con 10.000 remuestras, bloques de 20 y semilla 20250102. La original se reconstruye con `profiles/backtest_real` + parche 150/12; no se inventó una DB de la original.

**Limitación final:** este informe demuestra el comportamiento **in-sample** W1–W6 y cuantifica la dependencia del fill y de los costes. No demuestra que P1 o la exclusión funcionen en forward; para eso hace falta un periodo posterior pre-registrado o una cuenta shadow, no H1.
