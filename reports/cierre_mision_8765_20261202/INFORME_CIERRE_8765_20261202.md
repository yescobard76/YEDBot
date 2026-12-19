# Cierre de misión 8765 — configuración manual viva, comparación con la original y mejoras priorizadas

**Run:** `CIERRE-MISION-8765-20261202` · **Fecha:** 2026-12-02 · **Schema:** `cierre-mision-8765-20261202-v1`

**Naturaleza:** solo lectura sobre el 8765. Se hicieron **tres GET** (`/api/health`, `/api/status`, `/api/stats`), se abrió SQLite en `mode=ro` con `query_only=ON`, y se consultó el proceso por PowerShell. **No se enviaron órdenes, no se escribió config/DB, no se ejecutó el motor ni ningún A/B, no se reinició ni paró el proceso y no se hizo commit.** El motor de replay **no se reejecutó en este cierre**: se usan los ledgers congelados del 2026-11-29/12-01, con sus hashes.

**Veredicto en una frase:** la configuración manual que corre de verdad es la de `profiles/live_8765/config.json` (8 contratos, 1 %, SL 300, validez 210, retest 24, retroceso 0,382, `touch`, TP 2R, `signal_price`). Con la misma lente ejecutable `next_open` rinde **1.481,62 USD** frente a **661,44** de la original: **+820,18 USD (+124,00 %)**, pero el **IC95 % [−3.660,63; +5.409,84] incluye cero (p=0,7262)** y el **ledger ejecutable se invierte a −1.476,38 USD (p=0,4974)**. La muestra **no alcanza** para afirmar superioridad. La única diferencia estadísticamente distinguible es el **efecto fill de +3.069,04 USD** (p<0,0001), que es un sesgo de medición, no alpha. La primera mejora por rentabilidad es **`retr30`**; la segunda, por riesgo/DD y neto ejecutable, es el **sizing fijo 250 USD/cap 2**. Ninguna se aplica.

---

## 0. Resumen ejecutivo

| Pregunta | Respuesta |
|---|---|
| ¿Qué corre ahora? | PID **16016**, `uvicorn` en `127.0.0.1:8765`, paper, motor `stopped`; config `profiles/live_8765/config.json`, SHA-256 de archivo `1b981d24…d945f81c`, hash canónico de la app `479d9e35…6fa527c8`, idéntico al que guarda la DB paper. |
| ¿Cuál es su contabilidad? | DB paper: **72 trades, 4.883,88 USD**, PF 1,55, DD 1.330,82, win 47,22 %, expectancy 67,83; equity **29.883,88**. Es `signal_price`, no un fill ejecutable. |
| ¿Cuánto queda con `next_open`? | **1.481,62 USD**, PF 1,1691, DD 2.054,46, win 47,22 %, expectancy 20,58, 72 señales. |
| ¿Cuánto queda con fills ejecutables? | **−806,24 USD**, PF 0,9080, DD 2.676,36, 63/72 fills; la original **+670,14**, PF 1,1348, 37/38 fills. **Δ −1.476,38**. |
| ¿La manual es mejor? | **No está demostrado.** Δ all-record +820,18, pero p=0,7262, IC95 % cruza cero, N80≈23.312 sesiones y potencia actual≈5,4 %. En ejecutable el punto es negativo. |
| ¿Qué mejora proponer primero? | **`retr30`**: `or_retracement_pct` 0,382→0,30; +2.809,48 all-record, +4.007,20 ejecutable nominal, DD −371,04; pero W4=83,56 % del neto y p familiar 0,6428. Solo A/B. |
| ¿Y después? | **Sizing fijo 250/cap 2**: +433,70 all-record y +1.006,88 ejecutable recalculado, DD −638,70/−1.096,20; no es edge de entrada. Después `excl_1130` como overlay de DD; `tp30` queda degradada. |
| ¿Se tocó algo? | **No.** Cero órdenes, cero escrituras, cero reinicio; A/B de sizing con `ab_executed=false` y `can_execute=false`; `retr30` con `phase_0.executed=false` y `can_execute=false`. |

---

## 1. Qué configuración manual está corriendo de verdad en el 8765

### 1.1 Proceso, listener y fuente de verdad

| Control | Valor observado (captura 2026-12-02) |
|---|---|
| Proceso | PID **16016** |
| Comando | `C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Listener | **127.0.0.1:8765**, propietario PID 16016 |
| Arranque | **2026-11-25 17:16:56.8276027 −06:00**; sin reinicio desde entonces |
| `/api/health` | `ok`, versión `1.0.0` |
| `/api/status` | `status=stopped`, `mode=paper`, `instrument=MNQ`, `reference_symbol=NQ`, `comparison_symbol=ES` |
| Config efectiva | `profiles/live_8765/config.json`, 2.391 bytes, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**, mtime `2026-11-25T18:37:37.678701-06:00` |
| Hash canónico de la app | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** (`sha256-canonical-config-v1`, excluye `feed`, `live` y `mode`) |
| Contraste API ↔ archivo | `/api/status.settings` **coincide campo por campo** con el archivo (`api_matches_file=true`) |
| Contraste con la DB | `experiment.paper.config_sha256 = 479d9e35…6fa527c8`; **coincide** con el hash canónico de la API (`api_matches_experiment=true`) |
| `data/config.json` | SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; **no es la config viva**, es un snapshot histórico |
| DB paper | `profiles/live_8765/yedbot.db`, SHA-256 **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`**, abierta solo `mode=ro` |
| Dataset | `data/bars.csv`, SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, serie `adjusted`, 151.530 velas 1m, id `f2e9a2c5dff5` |
| Serie del replay | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv`, SHA-256 `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f`, 368 sesiones |
| Live | `live.broker=none`, `live.live_enabled=false`; no hay broker ni fills reales |

**Prueba de identidad:** el proceso no expone `YED_PROFILE_DIR` en `Win32_Process`; la identificación se apoya en tres hechos independientes: (a) la API sirve exactamente el JSON del archivo; (b) el hash canónico de esa API es el que la DB paper guardó como `experiment.paper.config_sha256`; (c) el listener 8765 pertenece al PID 16016. No se reconstruye el entorno del proceso, y eso queda como limitación, no como suposición.

### 1.2 Configuración efectiva (lo que decide)

| Bloque | Valor vivo |
|---|---|
| Instrumento / referencias | MNQ; NQ y ES para SMT |
| Modo | `paper`; `live_enabled=false`; `broker=none` |
| Sizing | `risk_per_trade_pct=1,0`; `max_contracts=8`; 1 posición concurrente; 3 trades/día; pérdida diaria 3 % (`daily_loss_limit=750`) |
| Stop | `sl_mode=structural`, `structural_depth=3`, `sl_buffer_ticks=4`, `max_sl_ticks=300` |
| Target | `tp_rr=2,0` |
| Entrada | ORB 09:00–10:00; `entry_reference=or_retracement`; `or_retracement_pct=0,382`; `retest_depth=1,0`; `retest_tolerance_ticks=24`; `entry_trigger=touch`; `setup_validity_minutes=210`; `require_recovery_close=true` |
| Filtros | `use_smt=true`; `confirm_tf=15m`; `require_close_breakout=true`; `breakout_buffer_ticks=2`; `min_range_ticks=10`; `min_stop_or_ratio=0,0`; sin exclusiones horarias (`entry_exclusion_start/end=""`) |
| Sesión | `trade_window_start=09:00`, `trade_window_end=15:30`, `session_close_time=15:55`, `cooldown_minutes=5` |
| Costes asumidos | tick 0,25 / 0,50 USD; punto 2,00 USD; `slippage_ticks=1`; comisión 0,62 USD por contrato y lado; sin fills parciales (`simulate_partial_fills=false`) |
| Fill | **`execution.fill_model=signal_price`**; `max_slippage_ticks=4` |
| Feed | `provider=csv`; `data/bars.csv`; `series_mode=adjusted`; `exclude_roll_sessions=true`; `replay_speed=8,0`; `latency_ms=0` |

### 1.3 Las 16 diferencias frente a la original establecida

La original está fijada por `docs/protocolo_backtest.lock.json`, SHA-256 **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`**: 5 contratos, SL 200, validez 150, retest 12, TP 3R, `or_mid`/`close`, `next_open`.

| # | Parámetro | Original | Vivo 8765 | Tipo |
|---:|---|---|---|---|
| 1 | `strategy.setup_validity_minutes` | 150 | **210** | cambiado |
| 2 | `strategy.entry_reference` | `or_mid` | **`or_retracement`** | cambiado |
| 3 | `strategy.or_retracement_pct` | — | **0,382** | añadido |
| 4 | `strategy.retest_depth` | — | **1,0** | añadido |
| 5 | `strategy.retest_tolerance_ticks` | 12 | **24** | cambiado |
| 6 | `strategy.entry_trigger` | `close` | **`touch`** | cambiado |
| 7 | `strategy.tp_rr` | 3,0 | **2,0** | cambiado |
| 8 | `risk.max_contracts` | 5 | **8** | cambiado |
| 9 | `risk.max_sl_ticks` | 200 | **300** | cambiado |
| 10 | `risk.min_stop_or_ratio` | — | **0,0** | añadido (inerte) |
| 11 | `risk.entry_exclusion_start` | — | **`""`** | añadido (no excluye) |
| 12 | `risk.entry_exclusion_end` | — | **`""`** | añadido (no excluye) |
| 13 | `execution.fill_model` | `next_open` | **`signal_price`** | cambiado |
| 14 | `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | **`data/bars.csv`** | cambiado |
| 15 | `feed.series_mode` | `raw` | **`adjusted`** | cambiado |
| 16 | `feed.replay_speed` | 2,5 | **8,0** | cambiado (solo reloj del replay) |

**Conteo:** 76 hojas vivas frente a 71 originales; **60 iguales, 11 cambiadas, 5 añadidas, 0 ausentes**. Las diferencias que más pesan en el resultado son fill (`signal_price`), tamaño (8), stop (300) y reglas de entrada/salida (`touch`, `or_retracement`, TP 2R, validez 210, retest 24). `replay_speed` no cambia la lógica; `min_stop_or_ratio=0` y las exclusiones vacías son inertes.

### 1.4 DB paper, última señal y equity

| Control | Valor |
|---|---|
| Trades | **72** (todos `paper`) |
| Neto DB | **4.883,88 USD**; gross profit 13.764,86; gross loss −8.880,98; fees 295,12 |
| PF / win rate / expectancy | 1,55 / 47,22 % / 67,83 USD |
| DD máximo | **1.330,82 USD** (4,77 %) |
| Equity actual | **29.883,88 USD** (capital inicial 25.000) |
| Última operación | `2026-06-17-short-1781719200`: short MNQU26, qty 2, entrada 30.408,50, salida 30.280,00, **+511,52**, `take_profit` |
| Última equity registrada | `2026-06-17`, 29.883,88 |
| Estado del motor | `stopped`; `session_date=2026-06-30`; `trades_today=0`; `position=null`; sin señal pendiente |
| Riesgo abierto | 0 USD; `blocked_reason="Motor detenido"`; `emergency=false` |
| Riesgo medio DB | 233,26 USD (`risk_amount`); 231,59 USD (`meta.planned_risk_amount`) |

**No hay tabla de señales separada.** La “última señal” verificable es la última señal ejecutada (`2026-06-17-short-1781719200`); el estado persistido no tiene posición ni orden pendiente. La DB no debe confundirse con un broker: el `neto 4.883,88` es contabilidad `signal_price` y el propio `experiment.paper` no acredita fills reales.

---

## 2. Método de la comparación

| Control | Decisión |
|---|---|
| Ventanas | W1–W6, **2025-01-10 a 2026-06-30**, sin holdout |
| Sesiones | **368** en la serie roll-adjusted usada por el ledger primario; **362** en la sensibilidad con `data/bars.csv` |
| Capital | 25.000 USD por ventana, 1× primario y 2× de robustez; no equity continuo de la DB |
| Fill primario | **`next_open`** en ambas configuraciones |
| Fill contable | `signal_price` solo como referencia del dashboard; no se usa para decidir |
| Coste ejecutable | Filtro `never_fillable_before_exit`: se excluyen las señales cuyo nivel no se tocó en ninguna barra antes de la salida |
| Coste de robustez | 2× sobre fees/slippage del harness; además, escalera all-in de latencia 1 barra + slip 2 ticks + MOC 2 ticks sobre salidas fijas |
| Bootstrap | Bloques móviles circulares por sesión, bloque 20, 10.000 remuestras, semilla **20261201** (primario); semilla 20250102 y 362 sesiones en la sensibilidad |
| Riesgo planificado | `|entry_price − stop| × qty × 2 USD/punto` en el ledger de replay; el original usa `risk_amount` de su ledger |
| Motor | No se reejecutó en este cierre; se leen los JSON congelados y se verifica que sus métricas coinciden con los informes fuente |

**Sobre “la misma base de señales”:** la serie, las ventanas y la lente de fill son las mismas, pero las reglas son distintas, así que los conjuntos de señales no pueden ser idénticos. Por eso la comparación primaria es misma muestra/periodo y, además, se reporta el **puente de señales**: 32 comunes, 40 solo-manual, 6 solo-original. El delta agregado no es causal: mezcla 16 cambios de configuración y selección in-sample.

**Dos ledgers, no uno:**

1. **All-record `next_open`:** 72 señales manuales y 38 originales, con `no_fill=0` por construcción. Es un **techo contable**, no un resultado ejecutable.
2. **Ejecutable:** solo fills que el nivel de señal tocó antes de la salida; 63/72 manuales y 37/38 originales. Es la lectura que decide.

---

## 3. Resultados

### 3.1 All-record `next_open` (mismo tramo, misma lente)

| Brazo | Señales | Fills | Neto USD | Retorno s/25k | PF | DD USD | DD % | Win rate | Expectancy | Fees | Riesgo medio | Qty media |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Manual viva** | 72 | 72 | **1.481,62** | 5,93 % | **1,1691** | **2.054,46** | 7,78 % | **47,22 %** | **20,58** | 262,88 | **241,61** | 2,944 |
| **Original** | 38 | 38 | **661,44** | 2,65 % | 1,1328 | 1.967,82 | 7,14 % | 31,58 % | 17,41 | 178,56 | 212,29 | 3,789 |
| **Δ manual − original** | +34 | +34 | **+820,18** | +3,28 pp | +0,0363 | **+86,64** | +0,64 pp | +15,64 pp | +3,17 | +84,32 | +29,32 | −0,845 |

- Δ relativo: **+124,00 %** sobre el neto original.
- El manual gana en el punto, pero **con más drawdown** (2.054,46 vs 1.967,82) y más riesgo medio (241,61 vs 212,29).
- Este ledger **no es ejecutable**: `no_fill=0` se impone por construcción. La propia DB dice 4.883,88, y el harness con la misma config y `signal_price` da 4.550,66; la diferencia DB−harness es **+333,22** por sizing/equity (238 vs 216 contratos), no por fill.
- **No mezclar riesgos:** la tabla usa el ledger de replay (212 contratos, 2,944/trade) y por eso el riesgo medio es **241,61**. La DB paper usa sizing compuesto (238 contratos, 3,306/trade) y su riesgo medio es **233,26** (`risk_amount`) o 231,59 (`planned_risk_amount`). Son dos ledgers distintos; la comparación usa el primero para que ambas configuraciones tengan la misma política de capital (25.000 por ventana).

### 3.2 Ledger ejecutable (solo fills que el nivel tocó)

| Brazo | Señales | Fills | Fill rate | Neto USD | Retorno s/25k | PF | DD USD | Win rate | Expectancy | Fees | Riesgo medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Manual viva** | 72 | **63** | 87,50 % | **−806,24** | −3,22 % | **0,9080** | **2.676,36** | 39,68 % | **−12,80** | 218,24 | 221,17 |
| **Original** | 38 | **37** | 97,37 % | **+670,14** | 2,68 % | **1,1348** | 1.967,82 | 32,43 % | **18,11** | 172,36 | 194,29 |
| **Δ manual − original** | +34 | +26 | −9,87 pp | **−1.476,38** | −5,90 pp | −0,2268 | **+708,54** | +7,25 pp | −30,91 | +45,88 | +26,88 |

- **9 de 72** señales manuales **nunca fueron llenables** antes de la salida; **1 de 38** en la original.
- Las 9 no llenables aportan **+2.287,86** con `next_open` y son **9/9 take-profit**. Al quitarlas, el manual pasa de +1.481,62 a **−806,24**; la original solo pierde una señal perdedora de −8,70 y queda en +670,14.
- **Conclusión del ledger ejecutable:** el punto estimado no solo deja de ser favorable; es **negativo**. La ventaja publicada es, en gran parte, el precio de fill que el nivel nunca ofreció.

### 3.3 Robustez 2×

| Coste 2× | Manual | Original | Δ |
|---|---:|---:|---:|
| All-record: neto / PF / DD | **1.014,74** / 1,1126 / **2.284,92** | **347,38** / 1,0667 / 2.064,14 | **+667,36** |
| All-record: win / expectancy | 47,22 % / 14,09 | 31,58 % / 9,14 | +15,64 pp / +4,95 |
| Ejecutable: neto / PF / DD | **−1.192,48** / 0,8677 / **2.873,22** | **364,78** / 1,0703 / 2.064,14 | **−1.557,26** |
| Ejecutable: win / expectancy | 39,68 % / −18,93 | 32,43 % / 9,86 | +7,25 pp / −28,79 |

El 2× no rescata la ventaja: el delta all-record baja a +667,36 y el ejecutable se mantiene negativo; el DD manual **supera 2.000 en ambos ledgers** (2.284,92 y 2.873,22), mientras el original se queda en 2.064,14.

### 3.4 Tamaño del efecto frente a su error/volatilidad

| Contraste | Δ USD | SE | t | IC95 % | p bilateral | N80 sesiones | Potencia actual | ¿Superioridad? |
|---|---:|---:|---:|---|---:|---:|---:|---|
| **Manual − original, all-record** | **+820,18** | 2.330,05 | **0,352** | **[−3.660,63; +5.409,84]** | **0,7262** | **23.312** | **5,39 %** | **No** |
| Sensibilidad 362 sesiones | +820,18 | — | — | [−3.646,70; +5.451,06] | 0,7266 | — | — | No |
| **Manual − original, ejecutable** | **−1.476,38** | 2.165,27 | **−0,682** | **[−5.693,71; +2.798,35]** | **0,4974** | n/a | n/a | **No** |
| 2× all-record | +667,36 | 2.321,82 | 0,287 | [−3.796,70; +5.224,12] | 0,7766 | 34.962 | 4,72 % | No |
| 2× ejecutable | −1.557,26 | 2.167,86 | −0,718 | [−5.775,97; +2.709,61] | 0,4752 | n/a | n/a | No |
| **Efecto fill (`signal_price` − `next_open`)** | **+3.069,04** | ~898 | **3,42** | **[+1.363,67; +4.883,31]** | **<0,0001** | — | **≈92 %** | **Sí, es sesgo de medición** |

**Lectura honesta:** el delta all-record es **0,35 errores estándar**. El IC95 % abarca desde −3.660 hasta +5.410: no distingue una pérdida relevante de una ganancia relevante. Para detectar un efecto de 820 USD al 80 % harían falta **23.312 sesiones**; a 252 sesiones/año son **≈92,5 años**. Con 368 sesiones la potencia es **5,39 %**. El tamaño del efecto estandarizado es **d≈0,018** (t/√n), es decir, trivial frente al ruido. En el ledger ejecutable el punto es negativo y el IC sigue cruzando cero.

**Por tanto: la muestra no alcanza para afirmar superioridad.** Lo único que sí se puede afirmar con esta muestra es que **el fill `signal_price` infla el resultado de forma sistemática** (+3.069,04; 53/72 operaciones empeoran) y que la ventaja headline no es ejecutable. No se puede afirmar que la manual sea más rentable que la original.

---

## 4. De dónde sale el +820,18 (y por qué no es edge)

### 4.1 Puente por `signal_id`

| Cohorte | n | Neto manual | Neto original | Δ manual − original |
|---|---:|---:|---:|---:|
| Señales comunes | **32** | **−661,56** | **+2.019,18** | **−2.680,74** |
| Solo manual | **40** | **+2.143,18** | — | +2.143,18 |
| Solo original (evitadas) | **6** | — | **−1.357,74** | +1.357,74 |
| **Total** | — | **1.481,62** | **661,44** | **+820,18** |

Identidad: `−2.680,74 + 2.143,18 + 1.357,74 = +820,18`. El manual **no gana en las 32 señales que ambos toman**: pierde 2.680,74. Gana por **cobertura/frecuencia**: 40 señales que la original no toma aportan +2.143,18, y evita 6 que la original pierde (−1.357,74). Eso es **selección in-sample**, no una ventaja causal de gestión.

### 4.2 El fill que no existe

| Concepto | Valor |
|---|---:|
| Neto con `signal_price` (harness) | **4.550,66** |
| Neto con `next_open` | **1.481,62** |
| **Efecto fill** | **+3.069,04** |
| Por trade | +42,63 |
| Operaciones que empeoran al repreciar | **53/72** |
| Operaciones que mejoran | 19/72 |
| Iguales | 0/72 |
| Bootstrap del efecto fill | IC [+1.363,67; +4.883,31], p<0,0001 |

El efecto fill **no es una casualidad muestral**: es una desviación sistemática de medición. No se puede cobrar. La DB (4.883,88) añade además +333,22 por sizing/equity sobre el harness `signal_price` (238 vs 216 contratos), no por fill.

### 4.3 Las 9 señales no llenables y el coste de ejecución

| Grupo | n | Neto `next_open` |
|---|---:|---:|
| Llenable en la barra de fill | 49 | **+286,58** |
| Llenable después | 14 | **−1.092,82** |
| **Nunca llenable antes de la salida** | **9** | **+2.287,86** |
| **Solo ejecutable (sin las 9)** | **63** | **−806,24** |

Las 9 nunca llenables son **9/9 ganadoras** y aportan **154,42 %** del neto all-record. El problema **no es de selección de señales** (filtrarlas destruye el resultado): es de **precio de fill**. `next_open` ya corrige la medición; `signal_price` no.

**Escalera de coste de ejecución** (salidas y qty registradas; solo cambia la entrada):

| Escenario | Neto USD | DD USD | Δ vs base |
|---|---:|---:|---:|
| `raw_next_open` (sin slip) | 2.023,88 | 1.783,78 | +119,00 |
| `engine_slip1` (base del motor) | **1.904,88** | 1.807,28 | 0,00 |
| `all_in` (latencia 1 barra + slip 2 + MOC 2) | **1.389,38** | 1.920,78 | **−515,50** |

El all-in cuesta **515,50 USD** frente a la base con slippage de motor; su IC es [−1.513,51; +290,01] y p=0,252, así que la dirección es adversa pero no significativa con 71 días activos. **No se suma al ledger**: las salidas son fijas y el original no se reejecutó con el mismo haircut. Es una cota del coste de ejecución, no un resultado.

---

## 5. Mejoras priorizadas por rentabilidad

**Regla de orden:** primero el **impacto neto esperado**; después, el **ledger ejecutable y el DD** como filtro de decisión. No se ordena por p-valor ni por el headline `signal_price`. La columna “Δ neto ejecutable” solo existe cuando hay un ledger auditado; “N/M” significa **no medido**, no “cero”.

| # | Propuesta | Cambio exacto | Δ neto all-record | Δ neto ejecutable | Neto / DD all-record | Δ DD | p (all) | Estado |
|---:|---|---|---:|---:|---|---:|---:|---|
| **1** | **`retr30`** | `strategy.or_retracement_pct` **0,382 → 0,30**; nada más | **+2.809,48** | **+4.007,20** (64 fills; neto implícito 3.200,96) | 4.291,10 / 1.683,42 | **−371,04** | 0,1396 | **Primera a validar; no aplicar** |
| **2** | **Sizing fijo 250/cap 2** | `qty=max(1,min(2,floor(250/risk_per_contract)))`; no cambia entrada/salida/fill | **+433,70** | **+1.006,88** (63 fills; neto 200,64) | 1.915,32 / 1.415,76 | **−638,70** | 0,4846 | **Segunda; overlay de riesgo** |
| **3** | **`excl_1130`** | `risk.entry_exclusion_start=11:30`, `entry_exclusion_end=12:30`; nada más | **+1.381,12** | N/M | 2.862,74 / **811,48** | **−1.242,98** | 0,4268 | **Overlay de DD; no trial propio** |
| **4** | `tp30` | `strategy.tp_rr` **2,0 → 3,0**; nada más | +2.036,54 | **+645,62** (65 fills) | 3.518,16 / 1.756,52 | −297,94 | 0,0998 | **Degradada: OOS ejecutable −1.130,34** |
| **5** | `mc5` | `risk.max_contracts` **8 → 5**; nada más | +18,62 | N/M | 1.500,24 / 1.993,78 | −60,68 | 0,8804 | **No tocar** |

**Nota de orden:** si se ordenara solo por all-record, `tp30` sería #2 (+2.036,54). Se degrada a #4 porque su ledger ejecutable cae a **+645,62** y su OOS ejecutable es **−1.130,34**: la mayor parte de su ventaja también es fill. El sizing fijo sube a #2 porque es la única palanca, además de `retr30`, con **neto y DD mejores en el ledger ejecutable**; no es edge de entrada, es gestión de tamaño.

### 5.1 `retr30` — la primera hipótesis por neto

- **Cambio exacto:** `strategy.or_retracement_pct: 0,382 → 0,30`. No se toca nada más.
- **Evidencia all-record:** 68 trades, **4.291,10**, PF **1,67**, DD **1.683,42** (−371,04), win **50,00 %**, expectancy **63,10**, 5/6 ventanas, top-3 33,65 %, all-in **4.051,60** (DD 1.517,42), OOS W5–W6 **+610,04**, 2× **3.951,70** (DD 1.750,84).
- **Evidencia ejecutable:** 64 fills, **+4.007,20** frente al manual ejecutable (neto implícito **3.200,96**), ΔDD **−762,68**, OOS **+2.065,88**, p nominal **0,0402**, N80 667. Es la única propuesta con un delta ejecutable grande y positivo.
- **Tamaño/error:** p all-record **0,1396**, IC95 % **[−962,15; +6.526,19]**, N80 **1.310**; potencia actual ≈31 %; **p familiar 0,6428** (32 variantes). No sobrevive multiplicidad.
- **Riesgo:** **W4 = 3.585,78 = 83,56 %** del neto, por encima del guardrail de 70 %; OOS de 12 operaciones; 5/6 ventanas; in-sample. Un resultado excelente en una sola ventana no es una estrategia validada.
- **Veredicto:** **primera candidata a A/B pre-registrado, no a producción.** Si W4 deja de dominar y el OOS se mantiene, se puede promover; si no, se descarta.

### 5.2 Sizing fijo 250 USD/cap 2 — la segunda palanca, de riesgo

- **Cambio exacto:** sustituir el sizing dinámico 1 %/cap 8 por **riesgo fijo 250 USD por trade y cap 2 contratos**: `risk_per_contract = max(|signal_entry − stop|/0,25, 1) × 0,5`; `qty = max(1, min(2, floor(250/risk_per_contract)))`. No cambia entrada, salida ni fill.
- **Evidencia all-record:** **1.915,32**, PF **1,32**, DD **1.415,76** (−638,70), expectancy 26,60, 5/6 ventanas; 2× **1.619,64**, DD **1.469,52**.
- **Evidencia ejecutable recalculada:** 63 fills, **200,64**, **+1.006,88** frente a −806,24, DD **1.580,16**, riesgo medio **151,20**, qty media **1,81**. Es aritmética sobre el audit de fills (entradas `engine_slip1`, 9 no-fills excluidos); reproduce 1.916,32 en los 72 (1 USD de redondeo frente al plan oficial 1.915,32). **No es un ledger del motor.**
- **Tamaño/error:** p **0,4846**, IC95 % **[−631,25; +1.229,72]**, 72 señales. No significativo; es una mejora de riesgo/DD, no una promesa de neto.
- **Riesgo:** corta la cola de contratos y baja el riesgo medio de 241,61 a 150,18; también recorta el bloque solo-manual (−531,72), así que no es gratis. El lock `pre_registro_ab_sizing_fijo_250_cap2_20261202` ya existe y sigue sin ejecutar.
- **Veredicto:** **segunda a validar, como overlay de sizing/DD**; no confundir con una mejora de edge.

### 5.3 `excl_1130` — el mejor perfil de DD, no la fuente de neto

- **Cambio exacto:** `risk.entry_exclusion_start=11:30`, `risk.entry_exclusion_end=12:30`; nada más.
- **Evidencia:** 44 trades, **2.862,74**, **+1.381,12**, PF **1,74**, DD **811,48** (−1.242,98), win 54,55 %, expectancy 65,06, 5/6 ventanas, top-3 47,68 %, all-in **2.229,74**, OOS **+1.003,02**, 2× **2.591,98** (DD 870,46).
- **Tamaño/error:** p **0,4268**, IC95 % **[−2.126,31; +4.762,04]**, N80 **4.600** sesiones; no es un trial independiente viable (≈18 años a 252 sesiones/año).
- **Riesgo:** quita 28 operaciones; W1/W4 negativas y W6 concentra; no está en la familia de 32. **El ledger ejecutable no se midió**; una cota con los 8 no-fills manuales daría ≈886,64 en 36 ops, pero no es un ledger auditado y no se usa para decidir.
- **Veredicto:** **solo overlay de DD dentro del trial de `retr30`**; no lanzar un A/B independiente.

### 5.4 `tp30` — por qué se degrada

- **Cambio exacto:** `strategy.tp_rr: 2,0 → 3,0`.
- **All-record:** 72 trades, **3.518,16**, +2.036,54, PF 1,38, DD 1.756,52, win 44,44 %, expectancy 48,86, 4/6 ventanas, top-3 63,75 %, all-in 2.976,16.
- **Ejecutable:** 65 fills, neto **645,62**, OOS **−1.130,34**; 7/72 señales no ejecutables. La ventaja all-record se queda en **+645,62** y el OOS ejecutable es negativo. No sostiene un trial propio mientras `retr30` siga vivo.
- **Veredicto:** **no priorizar**. Solo contraste si `retr30` falla; exigir ledger ejecutable >0, OOS >0, DD<2.000 y p<0,05.

### 5.5 Rechazos explícitos con números

| Propuesta | Cambio | Δ neto | Δ DD | Motivo |
|---|---|---:|---:|---|
| `msl200` | `max_sl_ticks` 300→200 | **−1.468,36** | **+115,44** (peor) | Destruye neto y empeora DD; el cohorte stop>200 es el 99,11 % del neto. |
| `validity90` | `setup_validity_minutes` 210→90 | **−2.289,26** | −78,54 | Destruye neto; su p=0,0886 pertenece a una variante perdedora. |
| `risk080` | `risk_per_trade_pct` 1,0→0,8 | **−303,44** | −488,78 | Baja DD, pero cuesta más neto del que protege. |
| `retest12` | `retest_tolerance_ticks` 24→12 | **−158,88** | −176,92 | Empeora neto; no compensa. |
| `mc5` | `max_contracts` 8→5 | +18,62 | −60,68 | Los contratos 6–8 apenas aportan; no es palanca de rentabilidad. |
| P1 reset | 5/200/210/24, TP3, `or_mid`/`close` | +510,64 | −106,64 | OOS **−1.875,44**; 2× DD 2.044,14; bundle de cinco cambios. |

**No tocar** el `max_sl_ticks=300`, `max_contracts=8`, `tp_rr=2,0`, validez 210, retest 24 ni el feed sin un A/B. Tampoco activar un filtro de qty>5: el cohorte qty>5 son 7 trades y −304,52; el proxy `mc5` solo añade +18,62 y tiene N80 301.298,8. Es selección in-sample, no una regla.

---

## 6. Cómo se validaría, sin promoción automática

| Propuesta | Diseño | Métrica primaria | Umbral de adopción | Parada / falsación |
|---|---|---|---|---|
| **`retr30`** | A/B 1×/2×, `next_open`, misma serie y ventanas; 742 sesiones o forward; N80 667 ejecutable / 1.310 publicado | Δ neto ejecutable de `retr30` − manual | Δ>0, p<0,05 con corrección familiar, IC95 % inferior >0, DD≤2.000, W4≤70 % del neto, 5/6 ventanas, OOS>0 | Δ≤0, p≥0,05, IC cruza cero, DD>2.000, W4>70 %, top-3≥50 %, <5/6 ventanas o all-in≤lock all-in |
| **Sizing fijo 250/cap 2** | Lock existente `pre_registro_ab_sizing_fijo_250_cap2_20261202`, 1×/2×, forward 20–30 señales/6 meses | Δ neto vs `next_open` y DD | +300 USD, PF≥1,25, DD≤1.800, IC90 pareado >0, 5/6 ventanas | <+300, PF<1,25, DD>1.800, IC90 cruza cero, mejora concentrada en W4/top-3>80 % |
| **`excl_1130`** | Solo overlay dentro del trial de `retr30`; no trial independiente | DD y Δ neto | DD<1.000, Δ neto>0, OOS>0 | DD≥1.000, Δ≤0 u OOS≤0 |
| **`tp30`** | Sin trial propio mientras `retr30` siga vivo | Δ neto ejecutable | >0, OOS>0, DD<2.000 | Cualquier incumplimiento; ya tiene OOS ejecutable −1.130,34 |

**Nada se aplica en el 8765.** No se crea un lock nuevo: ya existen el de `retr30` y el de sizing, y ambos siguen sin ejecutar. Cualquier promoción requiere decisión explícita del operador y un forward pre-registrado; este informe no la autoriza.

---

## 7. No mutación y estado de los A/B

### 7.1 Lo que se hizo

| Control | Resultado |
|---|---|
| Peticiones al 8765 | **3 GET** (`/api/health`, `/api/status`, `/api/stats`); ninguna escritura |
| Órdenes | **0** |
| Config | Solo lectura; hash antes/después **`1b981d24…d945f81c`** |
| DB | Abierta `mode=ro` + `query_only=ON`; hash antes/después **`4b56cb4e…dedab07a`** |
| Motor / replay | **No ejecutado** en este cierre; se leen ledgers congelados |
| Proceso | **No reiniciado, no parado**; PID 16016 sigue vivo |
| Holdout | **No usado** |
| Commit | **No**; HEAD `58beff9` |
| Working tree | `git status` marca `M profiles/live_8765/config.json` como modificación **preexistente** (hash y mtime idénticos antes/después); no es de este run. El directorio del informe queda `??` (sin commit). |

### 7.2 Flags de los pre-registros

| Lock | `status` | `can_execute` | `ab_executed` | `capture_started` | `phase_0.executed` |
|---|---|---|---|---|---|
| **A/B sizing fijo 250/cap 2** (`reports/pre_registro_ab_sizing_fijo_250_cap2_20261202/…lock.json`, SHA-256 `8db5d06c…fa1f4cf4`) | `pre_registered_not_executed` | **false** | **false** | **false** | — |
| **`retr30`** (`reports/pre_registro_retr30_20261130/…lock.json`, SHA-256 `75607eff…6b06d97`) | `pre_registered_not_executed` | **false** | **false (derivado)** | — | **false** |

**El A/B de sizing —el pre-registro activo con esos flags— sigue exactamente con `ab_executed=false` y `can_execute=false`.** El lock de `retr30` **no contiene el campo `ab_executed`** en su esquema; su estado ejecutable es **false** por `status=pre_registered_not_executed`, `execution_authorized=false`, `phase_0.executed=false` y los cuatro flags de `integrity` (`forward_executed`, `replay_executed`, `backtest_executed`, `paper_executed`) todos en false. Para no reescribir un pre-registro, **no se añadió el campo al lock**: se conserva su SHA-256 `75607eff…6b06d97` y la normalización queda en `locks_final_audit_20261202.json`, que marca `both_can_execute_false=true` y `both_ab_executed_false=true`, con `ab_executed_source=derived_from_immutable_status` para `retr30`. No se lanzó ningún A/B, no se capturó forward y no se promocionó nada.

---

## 8. Reproducción, fuentes y hashes

### 8.1 Comandos

```bash
cd /ruta/al/repo/YEDBot

# 1) Captura read-only del 8765 (tres GET + SQLite mode=ro + proceso)
PYTHONDONTWRITEBYTECODE=1 python reports/cierre_mision_8765_20261202/capture_live_8765_20261202.py

# 2) Comparacion y ranking desde los ledgers congelados (no rerun del motor)
PYTHONDONTWRITEBYTECODE=1 python reports/cierre_mision_8765_20261202/build_comparison_8765_20261202.py

# 3) Auditoria independiente de los dos locks (no modifica los locks)
PYTHONDONTWRITEBYTECODE=1 python reports/cierre_mision_8765_20261202/audit_locks_final_20261202.py

# 4) Verificador de cifras, hashes y flags
PYTHONDONTWRITEBYTECODE=1 python reports/cierre_mision_8765_20261202/verify_cierre_8765_20261202.py

# 5) Hashes de los entregables
sha256sum -c reports/cierre_mision_8765_20261202/SHA256SUMS

# 6) HEAD esperado
git rev-parse HEAD   # 58beff9
```

El primer comando necesita el 8765 vivo; el segundo y el tercero no. El segundo **no ejecuta el motor**: lee `reprice_20261201.json`, `improvements_next_open_20261201.json`, `cierre_mision_8765_20261129.json`, `fill_audit_haircuts_20261201.json`, `_fresh_original_1x.json`, `descomposicion_comun_8765_20261202.json` y `plan_mejoras_8765_20261202.json`.

### 8.2 Hashes de las fuentes principales

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/config.json` (no vivo) | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/cierre_mision_8765_20261129/cierre_mision_8765_20261129.json` | `12b8b3587b5abf0f71dd717b34c890b040f9523a57ae013092cc6b867c85426d` |
| `reports/reprice_fill_audit_20261201/reprice_20261201.json` | `10874d47ab8e0c586042930d77507a3264e3f4633fb17fc96086dc2cf5a746e7` |
| `reports/reprice_fill_audit_20261201/improvements_next_open_20261201.json` | `7fd29e407293b370cbdbd659a90162a2c5bae293732383d92a07ac8e46299c40` |
| `reports/reprice_fill_audit_20261201/paired_bootstrap_20261201.json` | `211799e9cd0507ae0702a886d086d024cff42cf285188d6b1f0061b14097e4ae` |
| `reports/reprice_fill_audit_20261201/fill_audit_haircuts_20261201.json` | `62c0ab86d2725d6159d8c4cca652c40aa2bdc7c6c82564674517f6392a69bb3a` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/descomposicion_comun_8765_20261202/descomposicion_comun_8765_20261202.json` | ver `SHA256SUMS` |
| `reports/plan_mejoras_8765_20261202/plan_mejoras_8765_20261202.json` | ver `SHA256SUMS` |

Los hashes de `live_capture_8765_20261202.json`, `comparison_8765_20261202.json`, `improvements_20261202.csv`, `locks_final_audit_20261202.json`, este informe y los scripts están en **`reports/cierre_mision_8765_20261202/SHA256SUMS`**.

### 8.3 Qué queda fuera de la reproducción

- No se reejecutó el motor; los ledgers de replay son los congelados del 2026-11-29/12-01. Reproducir el informe no exige rebuild; reconstruir los ledgers exige los runners de `reports/reprice_fill_audit_20261201/` (~314 s de motor) y de `reports/cierre_mision_8765_20261129/`.
- El original no tiene un archivo “vivo” separado: se define por el lock del protocolo y se materializa como brazo de replay.
- La serie primaria es roll-adjusted; la sensibilidad con `data/bars.csv` reproduce el mismo punto y cambia solo el bootstrap (362 vs 368 sesiones).

---

## 9. Límites

1. **No es causal:** la manual cambia 16 hojas a la vez (fill, tamaño, stop, TP, entrada, validez, retest, feed). El delta no se puede atribuir a una sola palanca.
2. **Selección:** el ledger ejecutable excluye las 9 señales manuales nunca llenables; es una muestra condicionada, no un backtest exento de sesgo.
3. **In-sample:** W1–W6 ya se usaron para seleccionar; W5–W6 no es un holdout virgen. No hay forward ejecutado.
4. **Multiplicidad:** `retr30` tiene p nominal 0,0402 en ejecutable, pero p familiar 0,6428; no sobrevive a 32 variantes.
5. **Original:** es un backtest local, no una cuenta viva. No se reejecutó con el haircut all-in; el coste de 515,50 es del manual.
6. **Sizing fijo ejecutable:** es aritmética sobre el audit de fills, no un ledger del motor; el 1.915,32 oficial es all-record y conserva los 9 no-fills.
7. **DB paper:** no hay broker; `signal_price` no es un fill real. El `4.883,88` del dashboard no es una cuenta cobrable.
8. **Potencia:** N80 y potencia usan la SE del bootstrap y una aproximación normal; son orientativos, no garantías. El bootstrap percentil no es un test exacto.
9. **Entorno:** `YED_PROFILE_DIR` no se pudo leer del proceso; la identidad se prueba por API == archivo y por el hash de `experiment.paper`, no por la variable de entorno.
10. **Sesiones:** 368 en la serie roll-adjusted y 362 en `data/bars.csv`; los puntos coinciden, pero los IC/p-valores de sensibilidad difieren en la tercera/decimal. Se reporta el primario y la sensibilidad, no se mezclan.

---

## 10. Conclusión

La configuración manual viva está perfectamente identificada y **no se tocó**: 8 contratos, 1 %, SL 300, validez 210, retest 24, retroceso 0,382, `touch`, TP 2R, `signal_price`, paper, motor detenido, 72 trades y equity 29.883,88. Su contabilidad headline (4.883,88; 4.550,66 en el harness) **no es ejecutable**.

Con la misma lente `next_open`, la manual gana **+820,18 USD** en el punto, pero **no se puede afirmar que sea más rentable**: p=0,7262, IC95 % que cruza cero, N80≈23.312 sesiones y potencia actual≈5,4 %. En el ledger ejecutable el punto es **−1.476,38 USD** y el DD es **708,54 USD peor**. La ventaja agregada es cobertura in-sample (+3.500,92), no mejor ejecución en las 32 señales comunes (donde pierde 2.680,74). Lo único robusto es el **efecto fill de +3.069,04** (p<0,0001), que hay que dejar de usar para decidir.

La propuesta con mayor impacto esperado es **`retr30`** (+2.809,48 all-record; +4.007,20 ejecutable nominal; DD −371,04), pero W4 concentra 83,56 % del neto y su p familiar no es significativo: **solo A/B**. La segunda es el **sizing fijo 250/cap 2** (+433,70 all-record; +1.006,88 ejecutable recalculado; DD −638,70/−1.096,20): mejora riesgo y neto ejecutable, pero no es edge de entrada. `excl_1130` es un overlay de DD; `tp30` queda degradada por su OOS ejecutable −1.130,34; `msl200`, `validity90`, `risk080` y `retest12` se rechazan con números.

**No se enviaron órdenes, no se alteró config/DB/motor/proceso y no se ejecutó ningún A/B.** El pre-registro de sizing sigue con `ab_executed=false` y `can_execute=false`; el de `retr30` sigue con `can_execute=false` y `phase_0.executed=false`. La decisión de capital y cualquier promoción siguen siendo del operador.
