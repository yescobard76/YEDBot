# Auditoría efectiva del bot vivo en 8765 frente a la baseline original

**Run:** `AUDITORIA-8765-EFECTIVA-20261130` · **Schema:** `audit-live-8765-effective-v1`  
**Captura:** `2026-11-30T02:10:02Z` · **Estado:** `complete_readonly` · `can_execute=false`  
**Naturaleza:** solo lectura. Se usaron únicamente `GET /api/health`, `/api/config`, `/api/status`, `/api/stats` y `/api/trades?period=all`; la SQLite se abrió con `mode=ro` y `PRAGMA query_only=ON`. No se escribió configuración ni DB, no se reinició ni paró el 8765, no se enviaron órdenes, no se tocó el feed y no se ejecutó forward, T0, captura, replay, backtest ni paper sobre el 8765. El único rerun local posterior fue el de H3 para persistir su serie `delta_by_session`; no tocó el 8765. Sin commit ni push.

## 0. Resultados centrales

### 0.1 Veredicto de rentabilidad: 8765 vs original

**Ventana:** ambos conjuntos cubren **W1–W6**, **362 sesiones**, del `2025-01-15` al `2026-06-17`. Todas las cifras de la tabla salen de `audit_facts.json`; la apertura por ventana se agrega desde `profiles/live_8765/yedbot.db#trades` y `reports/autoloop/_fresh_original_1x.json#windows`, y el verificador la reproduce. La última columna da la ruta exacta.

**Convención de signo:** Δ = 8765 − original. En drawdown, un Δ negativo significa **menos** drawdown (mejor). Δ relativo sobre la base original; win rate y DD % se expresan en puntos porcentuales (pp).

| Métrica | 8765 (manual) | Original | Δ (8765 − original) | Δ relativo | Campo en `audit_facts.json` |
|---|---:|---:|---:|---:|---|
| Neto USD | **+4.883,88** | **+661,44** | **+4.222,44** | **+638,37 %** | `db.metrics.net_profit` / `baseline.original_1x.computed.net_profit`; delta `comparison.raw_delta_net_current_minus_original` |
| Operaciones | **72** | **38** | +34 | +89,47 % | `db.metrics.trades` / `baseline.original_1x.computed.trades` |
| Win rate | **47,22 %** | **31,58 %** | +15,64 pp | +49,53 % | `db.metrics.win_rate` / `baseline.original_1x.computed.win_rate` |
| Profit factor | **1,55** | **1,13** | +0,42 | +37,17 % | `db.metrics.profit_factor` / `baseline.original_1x.computed.profit_factor` |
| Expectancy USD/trade | **67,83** | **17,41** | +50,42 | +289,60 % | `db.metrics.expectancy` / `baseline.original_1x.computed.expectancy` |
| Max DD USD | **1.330,82** | **1.967,82** | −637,00 | −32,37 % | `db.metrics.max_drawdown` / `baseline.original_1x.computed.max_drawdown` |
| Max DD % | **4,77 %** | **7,141 %** | −2,371 pp | −33,20 % | `db.metrics.max_drawdown_pct` / `baseline.original_1x.computed.max_drawdown_pct` |
| Contratos | **238** | **144** | +94 | +65,28 % | `db.qty` / `baseline.original_1x.qty` |
| Fees USD | **295,12** | **178,56** | +116,56 | +65,28 % | `db.metrics.fees` / `baseline.original_1x.computed.fees` |
| Equity final USD | **29.883,88** | **25.661,44** | +4.222,44 | +16,45 % | `db.final_equity` / `baseline.original_1x.final_equity` |
| Sesiones | **362** | **362** | 0 | 0 % | `comparison.current_sessions` / `baseline.windows` |
| Neto por contrato (derivado) | **20,52** | **4,59** | +15,93 | +346,75 % | `db.metrics.net_profit / db.qty` y equivalente original |
| Fill model | **`signal_price`** | **`next_open`** | distinto | — | `config.settings.execution.fill_model` / `baseline.settings.execution.fill_model`; `comparison.same_fill_model=false` |
| p / IC95% bootstrap (actual − original) | **no calculable** | **no calculable** | — | — | Sin ledger manual `next_open` ni pares por sesión; ver §0.4 |

**Apertura por ventana (neto USD):**

| Ventana | 8765 (manual) | Original | Δ | Trades 8765 / original |
|---|---:|---:|---:|---:|
| W1 | **1.484,16** | **364,82** | **+1.119,34** | 19 / 8 |
| W2 | **374,74** | **268,40** | **+106,34** | 8 / 4 |
| W3 | **−78,18** | **−110,46** | **+32,28** | 18 / 9 |
| W4 | **3.113,76** | **2.034,12** | **+1.079,64** | 10 / 4 |
| W5 | **−530,02** | **−1.036,52** | **+506,50** | 5 / 5 |
| W6 | **519,42** | **−858,92** | **+1.378,34** | 12 / 8 |
| **Total** | **4.883,88** | **661,44** | **+4.222,44** | **72 / 38** |

**Lectura por ventana:** el delta es positivo en **6/6** ventanas. W3 y W5 siguen siendo negativas en absoluto para ambos, pero el manual pierde menos; W1, W2, W4 y W6 son netamente positivas. La mayor contribución al delta está en W6 (+1.378,34) y W1 (+1.119,34), no solo en W4.

**Conclusión.** La config manual está **por encima** de la original en la contabilidad paper persistida: gana **+4.222,44 USD (+638,37 %)**, con mayor win rate, profit factor y expectancy, y menor drawdown absoluto y relativo. **No hay ninguna métrica de resultado en la que esté por debajo**; las fees (+116,56) y los contratos (+94) son mayores por operar más tamaño, no un deterioro de la ventaja por operación.

**Pero esa superioridad no es concluyente como rentabilidad de estrategia.** El manual está persistido con `fill_model=signal_price` y la original con `next_open` (`comparison.same_fill_model=false`); el delta mezcla fill, **16 diferencias de config** (11 cambiadas + 5 añadidas), **72 vs 38 trades** y **238 vs 144 contratos**. El propio campo de la captura dice `comparison.verdict=INCONCLUSO`.

**Veredicto en una frase:** **por encima en contabilidad persistida, no concluyente en rentabilidad comparable.**

### 0.2 Casos en los que el dato no permite concluir

- **Mismo fill:** no existe un PnL manual `next_open` en `audit_facts.json`; el único PnL manual es `db.metrics`, producido bajo `signal_price`, y `comparison.same_fill_model=false`.
- **2× del manual:** no está medido; solo existe `baseline.original_2x` (347,38 USD, DD 2.064,14).
- **Atribución por parámetro:** `diff.counts` = 11 cambiados + 5 añadidos; la captura no contiene ablaciones aisladas.
- **Significancia del contraste actual vs original:** **no calculable**. No hay `p-value` ni IC95% bootstrap del 8765 actual frente a la original: el manual está en `signal_price`, la original en `next_open`, no existe un ledger manual `next_open` y los trades no están pareados por sesión. No se estima. Los p/IC95 de §0.4 son de H1/H2/H3 contra la base `live_next_open`, no del 8765 actual.
- **Fuera de muestra:** H1 está sellado y no se usó; `baseline.windows` solo contiene W1–W6. Las candidatas de §5 tienen, como máximo, un OOS pequeño W5–W6; ninguna está validada OOS de forma concluyente.
- **Prospectivo:** `db.engine_state.status=stopped`; los 72 trades (`db.trade_count`) son paper/replay, no forward.

### 0.3 Mejoras priorizadas

La lista completa, con evidencia, magnitud, riesgo y reversión, está en **§5**. El orden por Δ neto esperado a 1× frente a la base `live_next_open` es:

1. **H1 `retr30`**: +2.809,48 USD; p 0,1396; OOS 1× +610,04 (12 ops, **recomputado**); OOS 2× +546,58 (**recomputado desde la serie 2×**); **provisional**.
2. **H2 `tp30`**: +2.036,54 USD; p 0,0998; OOS 1× +1,00 (17 ops, **recomputado**); OOS 2× −108,50 (**recomputado desde la serie 2×**); **provisional**.
3. **H3 `excl_1130`**: +1.381,12 USD (**recomputado desde la serie persistida**; sin inferencia de contratos); p 0,4268; sin OOS pre-registrado; **provisional**.

**Ninguna está validada fuera de muestra de forma concluyente.** H1 y H2 tienen un OOS pequeño y H3 no tiene OOS. El fill `next_open` (P0), el estrés de costes 2× (P1) y el reset de exposición (P2) son precondiciones o pruebas de robustez, no mejoras de rentabilidad, y se separan en §5.2–§5.4.

### 0.4 Bootstrap: disponible y límite del contraste

| Contraste | Δ neto 1× | p | IC95% | OOS | Estado |
|---|---:|---:|---|---|---|
| H1 `retr30` vs base `live_next_open` | **+2.809,48** | **0,1396** | **[−962,15; 6.526,19]** | **+610,04** (12 ops, recomputado); 2× **+546,58** (recomputado desde la serie 2×) | provisional |
| H2 `tp30` vs base `live_next_open` | **+2.036,54** | **0,0998** | **[−408,48; 4.568,04]** | **+1,00** (17 ops, recomputado); 2× **−108,50** (recomputado desde la serie 2×) | provisional |
| H3 `excl_1130` vs base `live_next_open` | **+1.381,12** | **0,4268** | **[−2.126,31; 4.762,04]** | **no existe**; serie x1/x2 persistida | provisional, sin OOS |

**Método de cada cifra.** Todas se recalculan desde una serie de deltas por sesión persistida en el artefacto:

| Familia | Etiqueta | Cómo se obtiene |
|---|---|---|
| H1/H2 a 1× y OOS 1×: neto, ventanas, OOS 1× y bootstrap | **RECOMPUTADO** | `delta_by_session` 1× derivada de sus trades; no se copia el agregado |
| H1/H2 OOS 2×: +546,58 / −108,50 | **RECOMPUTADO** | base OOS 2× + `delta_by_session` 2×; bootstrap 2× recalculado desde la serie |
| H3 a 1× y 2×: 44 ops, 2.862,74 / 2.591,98, fees 153,76 / 307,52, p/IC95% y ventanas | **RECOMPUTADO** | `delta_by_session` persistida en `live_base_bootstrap_20261126.json`; el verificador no reejecuta y no infiere contratos |

La serie H3 se generó una vez con un rerun local W1–W6 de base+`excl_1130_1230`; no se tocó el 8765.

**El contraste 8765-actual vs original no tiene p/IC95 calculable.** La base de esta tabla es `live_next_open` (la estrategia original repreciada), no el PnL manual `signal_price`; sus deltas **no se suman** al +4.222,44 de §0.1. No se imputa un p-value al contraste actual-vs-original.

## 1. Proceso real, listener y salud

**Fuente primaria:** `evidence/process.json` (captura del PID 16016), `evidence/http_meta.json`, `evidence/health.json`, `evidence/status.json` y `evidence/db_summary.json`.

| Elemento | Valor observado | Fuente |
|---|---|---|
| PID / PPID | **16016** / 8524 | `evidence/process.json#pid`, `#ppid` |
| Estado del proceso | **running** | `evidence/process.json#status` |
| Ejecutable | `C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe` | `evidence/process.json#exe` |
| Comando | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `evidence/process.json#cmdline` |
| cwd | `C:\Users\<user>\Freebuff\projects\YEDBot` | `evidence/process.json#cwd` |
| Arranque | **2026-11-25T23:16:56.827603Z** · `2026-11-25T17:16:56.827603-06:00` (máquina) · `2026-11-25T18:16:56.827603-05:00` (ET) | `evidence/process.json#start_utc`, `#start_local_machine`, `#start_et` |
| Entorno de perfil | **`YED_PROFILE_DIR=profiles/live_8765`**; `YED_CONFIG_PATH` y `YED_DB_PATH` no están definidos | `evidence/process.json#env_selected` |
| Listener | `127.0.0.1:8765` LISTEN | `evidence/process.json#listener`; `netstat -ano` |
| Archivos abiertos | `profiles/live_8765/yedbot.db`, `yedbot.db-wal`, `yedbot.db-shm`, `logs/server_8765_20261125.log` | `evidence/process.json#open_files` |
| `/api/health` | HTTP **200**, `{"status":"ok","version":"1.0.0","time":1796004602370}` | `evidence/http_meta.json#health`, `evidence/health.json` |
| `/api/status` | HTTP **200**, `status=stopped`, `mode=paper`, sesión `2026-06-30`, `position=null` | `evidence/http_meta.json#status`, `evidence/status.json` |
| Uptime en la captura | **355.269,91 s** (4 d 2 h 41 min 9,9 s) | `health.time − process.start_epoch` |
| Dataset del estado | `data/bars.csv`, SHA-256 **`1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`** | `evidence/status.json#data` |

**Lectura correcta:** el listener y la API están vivos y responden; el motor no está operando. El estado persistido `kv.engine_state` confirma `status=stopped`, `position=null`, `session_date=2026-06-30`, `equity=29.883,88` y `emergency=false` (`evidence/db_summary.json#engine_state`). No hay forward activo en este proceso.

## 2. Configuración efectiva en ejecución

**Fuente primaria:** `GET /api/config` (cuerpo HTTP 200, SHA-256 **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`**) y `GET /api/status.settings`. **Corroboración, no fuente primaria:** `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**, mtime `2026-11-25T18:37:37.678701-06:00`.

Igualdades comprobadas:

- `GET /api/config.settings` **==** `GET /api/status.settings`: **True**.
- `GET /api/config.settings` **==** `profiles/live_8765/config.json` (objeto completo): **True**.
- `GET /api/config.settings` SHA-256 canónico: **`d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae`**.
- El `config.json` es un objeto de settings en la raíz, no un wrapper `{"settings": ...}`; por eso se compara contra `.settings` de la API.

**Caveat de identidad:** el fichero tiene mtime posterior al arranque y el log de la instancia registra un `PUT /api/config`; el cuerpo exacto de ese PUT no queda en el log. La fuente de verdad efectiva es la API del proceso, que coincide con el fichero **ahora**. La causalidad del cambio de fichero no se reconstruye y no se necesita para el diff.

### 2.1 Valores concretos

| Área | Valores efectivos | Clave de fuente |
|---|---|---|
| Universo / modo | `MNQ`; referencia `NQ`; comparación `ES`; `mode=paper`; `live.live_enabled=false`; broker `none`; entorno `demo` | `settings.instrument`, `settings.reference_symbol`, `settings.comparison_symbol`, `settings.mode`, `settings.live.*` |
| Feed | `provider=csv`; `csv_path=data/bars.csv`; `series_mode=adjusted`; `exclude_roll_sessions=true`; `replay_speed=8.0`; `loop_sessions=true`; `start_date=""`; `latency_ms=0` | `settings.feed.*` |
| Timeframe / ORB | señal 1m; confirmación 15m; ORB `09:00–10:00` ET; `max_width_pct=1.2`; SMT detect `1m` | `settings.strategy.confirm_tf`, `settings.smt.detect_tf`, `settings.orb.*` |
| SMT | `enabled=true`; pivote 5; ventana 60 min; tolerancia 8 ticks; ruptura mínima 2; validez 120 min; recuperación requerida | `settings.smt.*` |
| Entrada / retest | `entry_reference=or_retracement`; `or_retracement_pct=0.382`; `retest_depth=1.0`; `retest_tolerance_ticks=24`; `setup_validity_minutes=210`; `entry_trigger=touch` | `settings.strategy.*` |
| Filtros de señal | `require_close_breakout=true`; `breakout_buffer_ticks=2`; `min_range_ticks=10`; `use_smt=true`; sin reentrada tras falso breakout; recuperación de cierre requerida | `settings.strategy.*` |
| Stop / TP | `sl_mode=structural`; `sl_buffer_ticks=4`; ATR 14 × 1,2; `tp_rr=2.0`; `structural_depth=3` | `settings.strategy.*` |
| Sizing / riesgo | capital 25.000; riesgo 1%; pérdida diaria máx 3%; beneficio diario máx 0; 3 trades/día; 1 concurrente; **max 8 contratos**; **max SL 300 ticks**; `min_stop_or_ratio=0.0` | `settings.risk.*` |
| Ventanas / cierre | operativa `09:00–15:30`; sin exclusiones (`entry_exclusion_start/end=""`); cierre de sesión `15:55`; `close_at_session_end=true`; cooldown 5; sin corte por pérdidas consecutivas | `settings.risk.*` |
| Costes | tick 0,25; tick value 0,5; point value 2,0; **slippage 1 tick**; **comisión 0,62/lado**; max slippage 4; sin fills parciales | `settings.execution.*` |
| Fill | **`fill_model=signal_price`**; `simulate_partial_fills=false`; `partial_fill_ratio=0.6` | `settings.execution.*` |
| Semilla | **no existe campo de semilla en la config efectiva**. La semilla `20250102` del lock es de bootstrap del protocolo, no del motor | `settings` (ausente); `docs/protocolo_backtest.lock.json#bootstrap.seed` |
| Ventanas / holdout | no hay `start_date/end_date` explícitos; el estado tiene 362 sesiones W1–W6 y `loop_sessions=true`; H1 no se usó; no hay forward | `settings.feed.start_date`, `evidence/db_summary.json#events`, lock `holdout` |
| Locks / hipótesis activas | **ningún lock forward cargado en el perfil vivo**; `mode=paper`; `live_enabled=false`; `retr30` está pre-registrado fuera del proceso y no se aplica; H1 sellado; 742/post-742 no iniciados | `settings.mode`, `settings.live.live_enabled`, perfil `profiles/live_8765` |
| Flags manuales | `loop_sessions=true`, `replay_speed=8.0`, `fill_model=signal_price`, `max_contracts=8`, `max_sl_ticks=300`, `tp_rr=2.0`, `or_retracement_pct=0.382` | `settings.feed.*`, `settings.execution.*`, `settings.risk.*`, `settings.strategy.*` |

### 2.2 Estado persistido del proceso

**Fuente:** `profiles/live_8765/yedbot.db` abierta con `file:...?mode=ro` y `PRAGMA query_only=ON`; resumen en `evidence/db_summary.json`.

| Elemento | Valor |
|---|---|
| DB | `profiles/live_8765/yedbot.db`; SHA-256 `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`; tamaño 319.488 bytes |
| Tablas | `trades`, `equity`, `events`, `kv`, `backtest_runs`, `backtest_results`, `backtests`, `backtest_ledger_outbox`, `schema_migrations`, `sqlite_sequence` |
| Trades | **72**, todos `mode=paper`; 72 filas de equity; 725 eventos |
| Rango de entradas | `2025-01-15T11:34:00-05:00` → `2026-06-17T14:54:00-04:00` |
| Rango de salidas | `2025-01-15T11:52:00-05:00` → `2026-06-17T14:57:00-04:00` |
| `engine_state` | `session_date=2026-06-30`, `status=stopped`, `position=null`, `equity=29883.88`, `day_start_equity=29883.88`, `last_exit_ts=1781722620`, `emergency=false` |
| Backtests persistidos | `backtest_runs=0`, `backtest_results=0`, `backtests=0`, `backtest_ledger_outbox=0` |
| Sesiones | **362** eventos de sesión `INFO` |

## 3. Diff parámetro a parámetro contra la baseline original

**Baseline de parámetros:** `docs/protocolo_backtest.lock.json`, protocolo **1.2**, congelado **2026-11-20**, SHA-256 **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`**, estado `frozen-not-executed`.  
**Baseline económico:** `reports/autoloop/_fresh_original_1x.json`, SHA-256 **`c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b`**; 38 trades, +661,44, DD 1.967,82.  
**Fuente actual de cada valor:** `GET /api/config#settings.<ruta>`; el fichero `profiles/live_8765/config.json` coincide con la API y se usa solo como corroboración.

### 3.1 Resumen

| Estado | Nº de hojas |
|---|---:|
| IGUAL | **60** |
| CAMBIADO | **11** |
| AÑADIDO | **5** |
| AUSENTE | **0** |
| Total | **76** |

Cada hoja actual aparece exactamente una vez. Todo `CAMBIADO` muestra los dos valores; todo `AÑADIDO` está marcado como ausente en la baseline y con su valor efectivo.

### 3.2 Cambios y añadidos

| Parámetro | Original | Actual | Estado | Fuente original | Fuente actual |
|---|---|---|---|---|---|
| `execution.fill_model` | `next_open` | `signal_price` | **CAMBIADO** | `docs/protocolo_backtest.lock.json#settings.execution.fill_model` | `GET /api/config#settings.execution.fill_model` |
| `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | `data/bars.csv` | **CAMBIADO** | `...#settings.feed.csv_path` | `...#settings.feed.csv_path` |
| `feed.replay_speed` | `2.5` | `8.0` | **CAMBIADO** | `...#settings.feed.replay_speed` | `...#settings.feed.replay_speed` |
| `feed.series_mode` | `raw` | `adjusted` | **CAMBIADO** | `...#settings.feed.series_mode` | `...#settings.feed.series_mode` |
| `risk.entry_exclusion_end` | no existía | `""` | **AÑADIDO** | — | `...#settings.risk.entry_exclusion_end` |
| `risk.entry_exclusion_start` | no existía | `""` | **AÑADIDO** | — | `...#settings.risk.entry_exclusion_start` |
| `risk.max_contracts` | `5` | `8` | **CAMBIADO** | `...#settings.risk.max_contracts` | `...#settings.risk.max_contracts` |
| `risk.max_sl_ticks` | `200` | `300` | **CAMBIADO** | `...#settings.risk.max_sl_ticks` | `...#settings.risk.max_sl_ticks` |
| `risk.min_stop_or_ratio` | no existía | `0.0` | **AÑADIDO** | — | `...#settings.risk.min_stop_or_ratio` |
| `strategy.entry_reference` | `or_mid` | `or_retracement` | **CAMBIADO** | `...#settings.strategy.entry_reference` | `...#settings.strategy.entry_reference` |
| `strategy.entry_trigger` | `close` | `touch` | **CAMBIADO** | `...#settings.strategy.entry_trigger` | `...#settings.strategy.entry_trigger` |
| `strategy.or_retracement_pct` | no existía | `0.382` | **AÑADIDO** | — | `...#settings.strategy.or_retracement_pct` |
| `strategy.retest_depth` | no existía | `1.0` | **AÑADIDO** | — | `...#settings.strategy.retest_depth` |
| `strategy.retest_tolerance_ticks` | `12` | `24` | **CAMBIADO** | `...#settings.strategy.retest_tolerance_ticks` | `...#settings.strategy.retest_tolerance_ticks` |
| `strategy.setup_validity_minutes` | `150` | `210` | **CAMBIADO** | `...#settings.strategy.setup_validity_minutes` | `...#settings.strategy.setup_validity_minutes` |
| `strategy.tp_rr` | `3.0` | `2.0` | **CAMBIADO** | `...#settings.strategy.tp_rr` | `...#settings.strategy.tp_rr` |

**Lectura de los añadidos:** `entry_exclusion_start/end=""`, `min_stop_or_ratio=0.0` y `retest_depth=1.0` son defaults/extensiones sin efecto visible en la baseline; `or_retracement_pct=0.382` sí está activo porque `entry_reference=or_retracement`. No se atribuye PnL a ninguno de los añadidos por separado.

**Dataset:** `data/bars.csv` y `data/real/bars_mnq_nq_es_1m.csv` tienen el mismo SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`. El cambio de `csv_path` no cambia bytes; `series_mode` raw→adjusted sí es una diferencia de configuración, pero su efecto económico no se midió en este acto.

### 3.3 Las 60 hojas iguales

Ninguna difiere de la baseline. Se agrupan por área para que el conteo sea auditable; los valores están en `audit_facts.json#diff.items`.

- **Ejecución (8):** `execution.commission_per_contract_side`, `execution.max_slippage_ticks`, `execution.partial_fill_ratio`, `execution.point_value`, `execution.simulate_partial_fills`, `execution.slippage_ticks`, `execution.tick_size`, `execution.tick_value`.
- **Feed (5):** `feed.exclude_roll_sessions`, `feed.latency_ms`, `feed.loop_sessions`, `feed.provider`, `feed.start_date`.
- **Riesgo (12):** `risk.close_at_session_end`, `risk.cooldown_minutes`, `risk.initial_capital`, `risk.max_concurrent_positions`, `risk.max_daily_loss_pct`, `risk.max_daily_profit_pct`, `risk.max_trades_per_day`, `risk.no_trade_after_consecutive_losses`, `risk.risk_per_trade_pct`, `risk.session_close_time`, `risk.trade_window_end`, `risk.trade_window_start`.
- **Estrategia (13):** `strategy.allow_reentry_after_false_breakout`, `strategy.atr_period`, `strategy.atr_sl_mult`, `strategy.breakout_buffer_ticks`, `strategy.confirm_tf`, `strategy.min_range_ticks`, `strategy.name`, `strategy.require_close_breakout`, `strategy.require_recovery_close`, `strategy.sl_buffer_ticks`, `strategy.sl_mode`, `strategy.structural_depth`, `strategy.use_smt`.
- **SMT (8):** `smt.detect_tf`, `smt.enabled`, `smt.min_break_ticks`, `smt.pivot_depth`, `smt.require_recovery`, `smt.tolerance_ticks`, `smt.validity_minutes`, `smt.window_minutes`.
- **ORB (4):** `orb.end`, `orb.max_width_pct`, `orb.start`, `orb.timezone`.
- **Live (6):** `live.account_ref`, `live.broker`, `live.data_feed`, `live.environment`, `live.live_confirmation`, `live.live_enabled`.
- **Raíz (4):** `comparison_symbol`, `instrument`, `mode`, `reference_symbol`.

### 3.4 DESCONOCIDO / no determinable

1. **Semilla del motor vivo:** no existe campo `seed` en `GET /api/config.settings`. La semilla `20250102` del lock es de bootstrap del protocolo (`bootstrap.seed`), no una semilla cargada por el motor. **DESCONOCIDO/no aplica.**
2. **Ventana explícita del proceso:** `feed.start_date=""`; no hay `end_date` en settings. La ventana efectiva se infiere de los 362 eventos de sesión y del rango de trades. **No hay una ventana declarada en config.**
3. **Lock/hipótesis activa:** no hay un lock forward cargado en `profiles/live_8765`; el proceso está en `paper` y `live_enabled=false`. `retr30` está pre-registrado fuera del proceso; **no está aplicado**. H1, 742 y post-742 no están activos en este proceso.
4. **Cuerpo exacto del `PUT /api/config`:** el log no guarda el body; la API actual y el fichero coinciden, pero la secuencia causal del cambio de mtime no se reconstruye. No afecta al diff actual.
5. **Atribución causal por parámetro:** los 11 cambios y 5 añadidos forman un bundle; con los datos vivos no se puede separar `max_contracts`, `max_sl_ticks`, `tp_rr`, `entry_reference`, `entry_trigger`, `retest` y `validity`. **No se presenta como medición aislada.**
6. **PnL manual con el mismo fill que la original:** no hay un ledger `next_open` del manual en la DB viva. La DB solo contiene trades paper ejecutados bajo la config efectiva `signal_price`. **No disponible.**

## 4. Rentabilidad: manual persistido vs original

### 4.1 Fuentes y observaciones

| Dimensión | Manual actual | Original 1× |
|---|---|---|
| Fuente de PnL | `profiles/live_8765/yedbot.db`, tabla `trades` | `reports/autoloop/_fresh_original_1x.json`, `aggregate` + `trades` |
| Fuente de config | `GET /api/config.settings` | `docs/protocolo_backtest.lock.json#settings` + patch 5/200/150/12 de `_fresh_original_1x.json` |
| Fill | **`signal_price`** | **`next_open`** |
| Trades | **72** | **38** |
| Sesiones | 362 (W1–W6) | 362 (W1–W6) |
| Entradas | `2025-01-15T11:34:00-05:00` → `2026-06-17T14:54:00-04:00` | `2025-01-15T11:46:00-05:00` → `2026-06-17T14:47:00-04:00` |
| Salidas | `2025-01-15T11:52:00-05:00` → `2026-06-17T14:57:00-04:00` | `2025-01-15T11:52:00-05:00` → `2026-06-17T14:47:00-04:00` |
| Contratos | **238** | **144** |
| Comisión | 0,62/lado = **1,24/round-trip** | 0,62/lado = **1,24/round-trip** |
| Estado del motor | `stopped`; replay terminado en 2026-06-30 | backtest histórico; no forward |

La DB viva **no contiene** `backtest_runs` ni un ledger manual `next_open`; contiene el replay paper del manual con su configuración efectiva. El JSON original es un backtest local ya existente; no se reejecutó.

### 4.2 Qué se compara y qué no

La tabla de métricas está en **§0.1**. Aquí solo se fija la comparabilidad:

- Ambas series cubren las mismas **362 sesiones W1–W6** (`comparison.current_sessions`, `baseline.windows`), con entradas entre `2025-01-15` y `2026-06-17` (`db.entry_range_et`, `baseline.original_1x.entry_range_et`).
- El manual es **`signal_price`**; la original **`next_open`** (`config.settings.execution.fill_model`, `baseline.settings.execution.fill_model`). No es el mismo modelo de fill.
- El manual tiene **72 trades y 238 contratos**; la original **38 y 144** (`db.metrics.trades`, `db.qty`, `baseline.original_1x.computed.trades`, `baseline.original_1x.qty`). El tamaño no está normalizado.
- Hay **11 cambios y 5 añadidos** de configuración (`diff.counts`); el efecto no está aislado por parámetro.
- La DB viva no contiene `backtest_runs` (`db.backtest_counts` todos 0) ni un ledger manual `next_open`; el JSON original es un backtest local existente y no se reejecutó.

### 4.3 Estrés 2× de la original (dato existente, no nuevo)

| Variante | Trades | Neto 2× | DD 2× | Fees 2× |
|---|---:|---:|---:|---:|
| Original 2× | 38 | **347,38** | **2.064,14** | 357,12 |
| Manual 2× | — | **no medido** | — | — |

El 2× de la original es un backtest local existente (`reports/autoloop/_fresh_original_2x.json`). **No se ejecutó** un 2× del manual ni del bot vivo; no se presenta una cifra estimada. La original 2× ya supera el gate de DD 2.000 usado en el proyecto.

**Nota de trazabilidad:** la cifra 2× usada es `baseline.original_2x.computed.fees=357,12`; el campo legacy `baseline.original_2x.fees_from_qty=178,56` aplica la tarifa 1× y **no se usa** en este informe. La captura se deja intacta.

### 4.4 Veredicto de suficiencia

**INCONCLUSO.**

Razones, en orden:

1. **Fill distinto:** el manual persistido es `signal_price`; la original es `next_open`. El +4.883,88 no es un PnL ejecutable comparable con +661,44. El delta bruto **+4.222,44** no se interpreta como mejora.
2. **16 diferencias de config** (11 cambiadas + 5 añadidas) en un solo bundle; no hay aislamiento causal por parámetro.
3. **Muestra no independiente:** ambas usan W1–W6, 362 sesiones in-sample; H1 está sellado y no se usó. 72 vs 38 trades no permiten un contraste causal válido con este diseño.
4. **Datos ausentes:** no hay ledger manual `next_open` en la DB viva; no hay un 2× del manual; no hay p/IC95 del contraste actual-vs-original. Los p/IC95 de H1/H2/H3 están en §0.4 y §5, pero son contra la base `live_next_open`, no contra el 8765 actual.
5. **El proceso está detenido:** no hay forward generando observaciones nuevas; los 72 trades son el resultado de un replay, no una validación prospectiva.

Por tanto: **el manual es rentable en su propia contabilidad paper, pero no está demostrado que sea más rentable que la original.** La muestra es insuficiente para promoverlo.

## 5. Mejoras a la estrategia ordenadas por impacto en rentabilidad

**Criterio de orden:** Δ neto esperado a 1× frente a la base `live_next_open` (la estrategia original repreciada), **no** el headline 8765-actual vs original. Las tres candidatas no están en `audit_facts.json`. **Método:** H1/H2 a 1× y 2× se **recomputan** desde sus series `delta_by_session` persistidas; el OOS 2× también se recalcula usando la base 2×. H3 se **recomputa** desde su serie persistida, **sin inferir contratos**; la serie se generó una vez con un rerun local W1–W6 y el verificador no reejecuta (§6.1). Sus deltas **no se suman** al +4.222,44 de §0.1: son cambios de señal sobre la base, no sobre la config viva.

**Estado OOS:** **ninguna está validada fuera de muestra de forma concluyente**. H1 y H2 tienen un OOS pequeño (W5–W6) y H3 no tiene OOS pre-registrado; las tres son **provisionales**. La etiqueta “validada OOS” no se usa para ninguna.

### 5.1 Ranking de mejora de señal (provisional)

| # | Candidata | Cambio | Δ neto 1× vs base | p | IC95% | OOS | Ventanas | Estado |
|---:|---|---|---:|---:|---|---|---|---|
| **1** | **H1 `retr30`** | `strategy.or_retracement_pct` 0,382 → 0,30 | **+2.809,48** | **0,1396** | **[−962,15; 6.526,19]** | **+610,04** (12 ops, recomputado); 2× **+546,58** (recomputado desde la serie 2×) | 5/6 Δ>0; W3 neto **−1.354,60** (Δ −470,88), W4 neto **+3.585,78** (Δ +983,80) | provisional; OOS pequeño |
| **2** | **H2 `tp30`** | `strategy.tp_rr` 2,0 → 3,0 | **+2.036,54** | **0,0998** | **[−408,48; 4.568,04]** | **+1,00** (17 ops, recomputado); 2× **−108,50** (recomputado desde la serie 2×) | 3/6 Δ>0; W2 −58,50, W3 −187,50, W4 −10,50 | provisional; OOS plano y 2× negativo |
| **3** | **H3 `excl_1130`** | `risk.entry_exclusion_start/end` = `11:30` / `12:30` | **+1.381,12** | **0,4268** | **[−2.126,31; 4.762,04]** | **no existe**; serie x1/x2 persistida | 4/6 Δ>0; W1 −282,60, W4 −790,04, W6 +1.271,62 | provisional; sin OOS |

**Prioridad explícita:** **H1 > H2 > H3** por Δ neto esperado. H2 tiene el p más bajo y un OOS 1× plano; su 2× OOS es negativo, así que no desplaza a H1. H3 tiene el p más alto y no tiene OOS; queda tercera aunque su DD sea menor. Si el criterio fuera significancia, H2 iría primero; se prioriza **rentabilidad esperada**, no significancia.

**Fuentes:** `improvement_proposals_20261126.json#ranking[name=next_open_retr30|next_open_tp30].bootstrap.vs_live_next_open*.delta_by_session` y `#phase_1x/phase_2x.variants.*.aggregate` (solo ops/fees/net agregados, **sin ledgers de trades**); `live_base_bootstrap_20261126.json#regimes.x1/x2.candidates[id=excl_1130_1230].delta_by_session`. Hashes en §7 y trazabilidad en `HASH_REFERENCES_20261130.json`.

#### 5.1.1 H1 — `retr30`

- **Qué cambia:** `strategy.or_retracement_pct` de **0,382 a 0,30**; una sola clave.
- **Evidencia:** 68 ops / 362 sesiones / 32 variantes; p **0,1396**; IC95% **[−962,15; 6.526,19]**; OOS 1× **+610,04** (12 ops, **recomputado desde la serie 1×**); OOS 2× **+546,58** (12 ops, **recomputado desde la serie 2×**); ventanas 5/6 con Δ>0, pero W3 neto **−1.354,60** (Δ −470,88) y W4 neto **+3.585,78** (Δ +983,80).
- **Magnitud esperada:** **+2.809,48 USD a 1× vs base**; no es adicional al +4.222,44 del headline. El IC incluye cero.
- **Riesgo / qué puede empeorar:** selección entre 32 variantes; p 0,1396 no sobrevive corrección familiar; OOS de solo 12 ops; concentración en W4 y W3 negativa; no hay forward.
- **Condición de reversión:** volver a `or_retracement_pct=0,382` si la réplica `next_open` da Δ≤0, si el OOS W5–W6 es ≤0 o si el DD supera 2.000.
- **Estado OOS:** OOS pequeño positivo; **provisional, no validada**.

#### 5.1.2 H2 — `tp30`

- **Qué cambia:** `strategy.tp_rr` de **2,0 a 3,0**; una sola clave.
- **Evidencia:** 72 ops / 362 sesiones / 32 variantes; p **0,0998**; IC95% **[−408,48; 4.568,04]**; OOS 1× **+1,00** (17 ops, **recomputado desde la serie 1×**); OOS 2× **−108,50** (17 ops, **recomputado desde la serie 2×**); ventanas 3/6 con Δ>0 (W1 +1.624,04, W2 −58,50, W3 −187,50, W4 −10,50, W5 +225,00, W6 +444,00).
- **Magnitud esperada:** **+2.036,54 USD a 1× vs base**; el OOS 1× es esencialmente plano y el 2× OOS es negativo.
- **Riesgo / qué puede empeorar:** el IC incluye cero; el OOS no confirma la magnitud; el 2× pierde 108,50; 17 ops OOS; selección entre 32.
- **Condición de reversión:** volver a `tp_rr=2,0` si el OOS 1× es ≤0, si el OOS 2× sigue <0 o si la réplica `next_open` da Δ≤0.
- **Estado OOS:** OOS plano y 2× negativo; **provisional, no validada**.

#### 5.1.3 H3 — `excl_1130`

- **Qué cambia:** `risk.entry_exclusion_start="11:30"` y `risk.entry_exclusion_end="12:30"`; excluye entradas de 11:30–12:30.
- **Evidencia:** serie `delta_by_session` **persistida** en `live_base_bootstrap_20261126.json`, generada una vez con un rerun local W1–W6 de base+`excl_1130_1230`; el verificador **no reejecuta y no infiere contratos**: 44 ops / 362 sesiones; p **0,4268**; IC95% **[−2.126,31; 4.762,04]**; **no hay OOS pre-registrado**; 4/6 ventanas positivas, W1 **−282,60**, W4 **−790,04**, W6 **+1.271,62**. La serie reproduce 44 ops, 2.862,74, fees 153,76 y 2.591,98 / 307,52 a 2×; verificada en §6.1.
- **Magnitud esperada:** **+1.381,12 USD a 1× vs base**; el p más alto de las tres y sin OOS.
- **Riesgo / qué puede empeorar:** no hay confirmación fuera de muestra; W1 y W4 negativas; 44 ops; p 0,4268; el IC es el más ancho en relación con el efecto.
- **Condición de reversión:** quitar `entry_exclusion_start/end` (volver a `""`) si la réplica `next_open` o el forward da Δ≤0, o si W1/W4 no mejoran.
- **Estado OOS:** **sin OOS**; **provisional, no validada**.

### 5.2 P0 — `execution.fill_model`: `signal_price` → `next_open` (precondición, no rankeada)

- **Evidencia:** `config.settings.execution.fill_model=signal_price`; `baseline.settings.execution.fill_model=next_open`; `comparison.same_fill_model=false`; `db.trade_count=72`; `baseline.original_1x.computed.trades=38`.
- **Razonamiento:** todo el PnL manual persistido se produjo con `signal_price`; la original usa `next_open`. El **+4.222,44** de `comparison.raw_delta_net_current_minus_original` mezcla el fill con 16 diferencias de config y distinto tamaño. Sin un ledger manual `next_open`, no existe una cifra comparable.
- **Impacto esperado:** no aumenta el neto; cambia la medición y probablemente reduce el headline. Es la única acción que permite saber si la ventaja sobrevive.
- **Riesgo/coste:** el resultado puede caer por debajo de la original; no es una mejora de señal y exige reejecutar el manual.
- **Condición de reversión:** si el reprecio `next_open` no supera a la original, no se promueve ningún cambio y el +4.222,44 no se usa para decidir; se mantiene el PnL actual solo como paper de medición.
- **Validación:** **sí**, obligatoria antes de cualquier conclusión: mismo W1–W6, `next_open`, 1×, y después 2×.

### 5.3 P1 — `execution.commission_per_contract_side` 0,62 → 1,24 y `execution.slippage_ticks` 1 → 2 ticks (estrés, no rankeada)

- **Evidencia:** `db.metrics.fees=295,12` (238 × 1,24); `baseline.original_1x.computed.fees=178,56` (144 × 1,24); `baseline.original_2x.computed.net_profit=347,38`; `baseline.original_2x.computed.max_drawdown=2.064,14`.
- **Razonamiento:** en la original, duplicar costes baja el neto de 661,44 a 347,38 (**−314,06**) y sube el DD a 2.064,14 (>2.000). El 2× del manual no está en la captura, así que no se sabe si su +4.883,88 sobrevive.
- **Impacto esperado:** negativo sobre el neto; puede invalidar el headline. Es una prueba de robustez, no alpha.
- **Riesgo/coste:** ninguno operativo; el coste es de decisión: un resultado frágil obliga a descartar la ventaja.
- **Condición de reversión:** si el 2× del manual deja el neto ≤0 o el DD >2.000, se descarta el headline y no se promueve; el 1× queda solo como referencia.
- **Validación:** **sí**, antes de promover cualquier cambio.

### 5.4 P2 — Exposición: `risk.max_contracts` 8 → 5 y `risk.max_sl_ticks` 300 → 200 (riesgo, no rankeada)

- **Evidencia:** `db.qty=238` frente a `baseline.original_1x.qty=144`; `db.metrics.fees=295,12` frente a `178,56`; `db.metrics.max_drawdown=1.330,82` frente a `1.967,82`; neto por contrato 20,52 frente a 4,59.
- **Razonamiento:** el manual usa un 65 % más de contratos y paga 116,56 más de fees, pero su DD es menor. Recortar contratos reduce el neto de forma aproximadamente proporcional al tamaño y también el DD; **no es una mejora de rentabilidad**, es un cambio de riesgo.
- **Impacto esperado:** negativo en neto; positivo en DD. No recomendado si el objetivo es maximizar el neto.
- **Riesgo/coste:** sacrifica neto; el efecto no está aislado porque `max_sl_ticks` cambia a la vez.
- **Condición de reversión:** si el objetivo es maximizar el neto, mantener 8/300; si se recorta, restaurar 8/300 cuando el DD deje de ser la restricción.
- **Validación:** **sí**, y solo después de P0 y P1.

### 5.5 Descartadas por no tener evidencia aislada verificada

| Candidata | Por qué no se propone |
|---|---|
| `strategy.setup_validity_minutes` 210 → 240 (`validity_240`) | No está en `audit_facts.json` y no tiene bootstrap verificado en este acto; requiere pre-registro propio. |
| `p1_reset` (5 cambios) | No está en `audit_facts.json`; sus 5 cambios no se miden en esta captura ni tienen bootstrap aislado. |
| `strategy.entry_reference` / `entry_trigger` | No está en `audit_facts.json` como cambio aislado; cambian junto con fill, contratos, SL, TP, retest y validez. |
| `strategy.retest_tolerance_ticks` 24 → 12; `setup_validity_minutes` 210 → 150 | Parte del bundle; la captura no permite atribuir. |
| `feed.series_mode` raw → adjusted | Figura en `diff` como cambio, pero no hay medición económica en `audit_facts.json`. |
| `feed.replay_speed` 2,5 → 8,0 | Operativo; no hay campo de PnL asociado. |
| MOC / slippage adicional | No hay campo en la captura. |

### 5.6 Orden de validación y reversión

**Especificación del reprecio exacto:** `DISENO_REPRECIO_MISMO_FILL_20261130.md` (no ejecutada; §7 define los gates y §8 lo que deja de ser aproximado).

1. **P0, primero:** reejecutar el manual con **`next_open`**, misma ventana W1–W6, 1×; comparar contra `baseline.original_1x`. Si no supera a la original, no se promueve nada.
2. **P1, después:** añadir **2×** al manual; exigir que el signo del neto se mantenga y que el DD no supere 2.000.
3. **Solo entonces, una candidata por vez:** H1, H2 y H3 en ese orden, contra la base `live_next_open`, con OOS pre-registrado y ablación de una sola clave. No se suman entre sí.
4. **Reversión:** aplicar la condición de cada candidata (§5.1) y la de P0/P1/P2 (§5.2–§5.4); revertir es volver al valor anterior, no compensar con otra clave.
5. No promover nada sin OOS/forward; H1 sigue sellado y W1–W6 no es confirmación. No se toca el 8765 ni se hace commit.

## 6. Verificación, límites y estado

### 6.1 Checks ejecutados

**Resultado del verificador local:** **143/143 checks en verde** (`verification_audit_live_8765_20261130.json`).

- [x] Proceso: PID 16016, `running`, listener 8765, comando/cwd/arranque, env `YED_PROFILE_DIR`, archivos DB/WAL/SHM abiertos.
- [x] API: `/api/health`, `/api/config`, `/api/status`, `/api/stats` y `/api/trades?period=all` responden **HTTP 200**; solo GET.
- [x] Config efectiva: `api.settings == status.settings`; `api.settings == disk config`; hashes registrados.
- [x] DB: abierta `mode=ro` y `query_only=ON`; 72 trades paper, 72 equity, 362 sesiones, `engine_state` stopped, 0 backtests nuevos.
- [x] Métricas actuales: recomputadas desde `trades`; coinciden con `/api/stats`; fees 238×1,24; DD 1.330,82.
- [x] Baseline: 38 trades; neto, fees, qty, DD y ventana reproducidos desde `_fresh_original_1x.json`; 2× desde `_fresh_original_2x.json`.
- [x] H1/H2 a 1× y 2×: **recomputados desde `delta_by_session`** persistida en `improvement_proposals_20261126.json`, **sin leer trades**: H1 68 ops, neto 4.291,10 / 3.951,70, Δ +2.809,48 / +2.936,96, fees 198,40 / 396,80; H2 72 ops, neto 3.518,16 / 3.171,80, Δ +2.036,54 / +2.157,06, fees 267,84 / 533,20; bootstrap de bloques por sesión, ventanas, OOS 1× y OOS 2× recalculados. H1 p 0,1396 / IC [−962,15; 6.526,19] / OOS 610,04 (12); H2 p 0,0998 / IC [−408,48; 4.568,04] / OOS 1,00 (17).
- [x] H1/H2 OOS 2×: **recalculado** como base OOS 2× + serie 2×: H1 +546,58 (12 ops) y H2 −108,50 (17 ops); ya no se copia el agregado `ranking[*].oos_2x` ni se usa como validación de fuente.
- [x] H3: **recomputado desde la serie `delta_by_session` persistida**, no reejecutado por el verificador y **sin inferir contratos**: 44 ops, 2.862,74, fees 153,76; p 0,4268 / IC [−2.126,31; 4.762,04]; ventanas W1–W6 y 4/6 positivas; 2× 2.591,98 / fees 307,52 / Δ +1.577,24; sin OOS pre-registrado. La serie H3 se generó una vez con un rerun local W1–W6 de base+`excl_1130_1230`.
- [x] Diff: 76 hojas; 60 iguales, 11 cambiadas, 5 añadidas, 0 ausentes. El verificador **recompone el diff** con `audit_common.diff_settings` y lo compara con `audit_facts.json`.
- [x] Comparativa §0: métricas actual/original, Δ absoluto y relativo, apertura por W1–W6 (6/6 deltas positivos) y límite explícito del p/IC95 actual-vs-original.
- [x] Veredicto §0: cada métrica comparada (valor actual, original y delta) se contrasta campo a campo contra `audit_facts.json`; también las ventanas, el fill y los casos no concluyentes.
- [x] Mejoras §5: ranking H1>H2>H3 por Δ neto; cada candidata cita cambio, p, IC95, OOS/ventanas, muestra, magnitud, riesgo y reversión; P0/P1/P2 se separan como precondición/estrés/riesgo no rankeados.
- [x] Mantenimiento: builder y verificador comparten `audit_common.py` (rutas, hashes, diff canónico y lectura SQLite `mode=ro`).
- [x] Informe: cada una de las 76 rutas del diff aparece y los valores están enlazados a `audit_facts.json`.
- [x] Sin forward/T0/captura/replay/paper ni órdenes sobre el 8765; sin config/DB writes; el único backtest fue el rerun local de H3 que generó su serie; sin commit.

**Actualización (2026-11-30):** se añadió la serie `delta_by_session` a los dos artefactos de bootstrap y el verificador pasó a recalcular H1/H2/H3 desde ella. H1/H2 1× y 2× se recomputan desde sus series **sin leer los ledgers de trades**; bases, ops y fees salen de agregados persistidos en el mismo artefacto. El OOS 2× se recalcula con la base OOS 2×. H3 se recomputa desde la serie persistida, sin inferir contratos; el verificador no reejecuta. El builder **no se reejecutó**: `audit_facts.json` sigue siendo la captura original del 2026-11-30. El único rerun nuevo es el local de H3 que generó su serie; no tocó el 8765. La comprobación independiente `recompute_bootstrap_series_20261130.py` pasa **43/43** y no lee trades.

### 6.2 Límites

- **No se reejecutó** ningún backtest, replay, fill audit ni forward durante la verificación. Las cifras originales son artefactos locales existentes; las del manual son trades persistidos por el bot vivo. **H3 sí tuvo un rerun local único** para generar su serie `delta_by_session`; el verificador la consume y no infiere contratos (§5.1.3, §6.1).
- **No hay PnL manual `next_open`** en la DB viva; no se inventa ni se extrapola.
- **No se calculó p/IC95 del contraste “manual vs original”**: no hay ledger manual `next_open` ni pares por sesión. Los p/IC95 de H1/H2/H3 son contra `live_next_open`, no contra la original; no se extrapolan.
- **No se verificó** la causa del `PUT /api/config` de las 18:37; la API actual y el fichero coinciden.
- **No se verificó** que 0,62/lado sea all-in; el informe usa exactamente el coste configurado.
- **No se tocó** H1, 742, post-742, el feed, el broker ni el proceso.

### 6.3 Estado de la config viva

La config del 8765 **no se modificó durante esta auditoría**. El hash del fichero de perfil es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; el body de `/api/config` es `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`. La DB se leyó en modo read-only y su hash también quedó invariante durante la captura. El árbol de trabajo **ya contenía cambios ajenos a este turno** (incluido `profiles/live_8765/config.json` respecto a HEAD y archivos bajo `data/forward/`); esta auditoría no escribió en ellos y no hizo commit ni push. El único directorio nuevo atribuible a este turno es `reports/auditoria_8765_viva_20261130/`.

## 7. Fuentes y hashes

| Fuente | SHA-256 / valor |
|---|---|
| `reports/auditoria_8765_viva_20261130/audit_facts.json` | snapshot consolidado |
| `reports/auditoria_8765_viva_20261130/verification_audit_live_8765_20261130.json` | **143/143 checks** |
| `reports/auditoria_8765_viva_20261130/evidence/config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| `reports/auditoria_8765_viva_20261130/evidence/stats.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` |
| `reports/auditoria_8765_viva_20261130/evidence/trades_all.json` | `ccb00dde25b969100deb54eca8f3199b02cbb3b1aeeb6bd183f6e74846fb1368` |
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/autoloop/_fresh_original_2x.json` | `a6886e452fd0cb116fee5de8d4aba4a1f48a8abd1c2463af3591c91bc8f15c9a` |
| `reports/autoloop/improvement_proposals_20261126.json` | `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73` |
| `reports/autoloop/improvement_proposals_20261126.json.sha256` | `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73` |
| `reports/autoloop/live_base_bootstrap_20261126.json` | `ce1a74b3cfb9da52199601cce384d179d6e746d15bf63c71b767143935679c96` |
| `reports/autoloop/live_base_bootstrap_20261126.json.sha256` | `ce1a74b3cfb9da52199601cce384d179d6e746d15bf63c71b767143935679c96` |
| `reports/auditoria_8765_viva_20261130/independent_series_recompute_20261130.json` | **43/43 checks** |
| `reports/auditoria_8765_viva_20261130/generator_idempotence_20261130.json` | 2 pasadas idénticas; H3 omitido; sin caché |
| `reports/auditoria_8765_viva_20261130/HASH_REFERENCES_20261130.json` | registro de referencias antiguas/nuevas |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |

**Trazabilidad de hashes (2026-11-30):** los dos artefactos de bootstrap cambiaron al añadir `delta_by_session`. Sus hashes nuevos son `0ed9a1be…` y `ce1a74b3…`; ambos sidecars, el cierre de misión, la verificación de cifras y el verificador de esta auditoría ya los usan. Los informes, locks y artefactos históricos que citan `f69c60ec…` o `f509de01…` son **snapshots inmutables** y se dejan intactos para no reescribir la evidencia de su fecha; el registro `HASH_REFERENCES_20261130.json` enumera cada referencia, su motivo y los verificadores activos que sí se actualizaron. Ningún verificador activo exige los hashes antiguos.

**Cierre:** el 8765 está vivo como servidor, detenido como motor. Su configuración efectiva es la manual de `profiles/live_8765`; difiere de la original en 11 parámetros y 5 añadidos. La contabilidad paper actual gana +4.883,88 y está **por encima** en todas las métricas de resultado, pero no demuestra superioridad frente a la original: **INCONCLUSO** en rentabilidad comparable por fill distinto, bundle de parámetros y falta de muestra independiente. No se inició ningún forward ni se modificó el bot.
