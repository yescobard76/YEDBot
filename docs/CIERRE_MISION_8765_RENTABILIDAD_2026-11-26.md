> **DOCUMENTO HISTÓRICO — SUPERADO (2026-12-03).**
> La valoración vigente es `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md`, que incorpora el ledger ejecutable y corrige el signo de la comparación. Este documento se conserva por trazabilidad; sus cifras y conclusiones no deben usarse como referencia actual.
> Incorpora R3, el re-test qty=1 del filtro 0,25 (§9.9), la validación bootstrap de §12.6 y la corrección de potencia L−C/P1−C (§12.5 y §12.8). Los demás análisis figuran como históricos en §11.
> No se tocaron configs, locks ni el holdout H1.

# Cierre de misión — 8765: configuración servida vs original

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha:** 2026-11-26 (America/Mexico_City)  
**Periodo:** W1–W6, 2025-01-10 → 2026-06-30, 362 sesiones, capital inicial 25.000 USD.  
**Holdout:** 2026-07-01 → 2026-10-30 **no usado**.  
**Naturaleza:** análisis de solo lectura sobre el 8765; sin reinicio ni escritura de configuración. El reprecio tracked previo no se reejecutó; sí se añadieron el bootstrap sobre la base viva (§10.7.1–2) y el reprecio aislado x2 (§10.7.3), sin tocar el 8765 ni H1. No se hizo commit. **Edición de consolidación documental (2026-11-26):** se añaden §9.9 y §11.

> **Hallazgo de vigencia:** el 8765 **no** sirve la config `9bf4…` que comparó el informe previo. Sirve `profiles/live_8765/config.json` con hash **`1b98…`**: `8/300/210/24`, TP 2,0, `or_retracement` + `touch` y fill `signal_price`. `data/config.json` sigue siendo `9bf4…` (10/300) y es el snapshot histórico de S1, no la config actual. El perfil fue modificado externamente a las **18:37:37 -0600** del 25/11, 23 minutos después de S1; este análisis no lo escribió ni lo restauró.

---

## Entregable central — estado vivo, comparación y veredicto (R3, 2026-11-26)

Esta sección es la respuesta central y se apoya en una corrida nueva (**R3**) que releyó el proceso vivo, congeló el perfil servido y backtesteó las cuatro variantes en las mismas seis ventanas y el mismo `bars.csv` que la referencia. Las secciones siguientes conservan el análisis de soporte (R1/R2/S1); cuando hay una cifra nueva, esta sección manda.

### E1. Proceso y configuración efectiva del 8765

| Elemento | Valor observado | Evidencia |
|---|---|---|
| Proceso | **PID 16016**, `127.0.0.1:8765` **LISTENING**, `status=running` | `netstat -ano` + API; sin reinicio |
| Comando | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `Win32_Process` |
| Perfil servido | `profiles/live_8765/config.json`; SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | El proceso no recibe `--profile`; la API coincide con este perfil y la DB viva está en `profiles/live_8765/yedbot.db` |
| API `/api/config` | `logs/8765_config_live_20261126.json`; SHA-256 **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** | Valores efectivos (`settings`), no `defaults` |
| API `/api/status` | `logs/8765_status_live_20261126.json`; SHA-256 **`48dae518757c2081e9b646a5fbf4cf9e192dea98cb42045e3d3e636172b5ea3f`** | Estado de cuenta y sesión |
| API `/api/stats` | `logs/8765_stats_live_20261126.json`; SHA-256 **`9f13c75760e80d4d2243a32feb850c0c1c3abdfe481e813b9394e9c0de9692b7`** | Métricas de la cuenta paper |
| Modo | **paper**, `live_enabled=false`; no es una cuenta brokerage | `/api/config` y `/api/status` |
| `data/config.json` | SHA-256 **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`** | Snapshot antiguo; **no** es la config servida |

Parámetros efectivos relevantes (todos leídos de `settings`):

| Bloque | Valor efectivo |
|---|---|
| Mercado / referencias | **MNQ**, referencia **NQ**, comparación **ES**; `mode=paper`; `live_enabled=false` |
| Datos / timeframe | `data/bars.csv`; señal **1m**; confirmación **15m**; ORB **09:00–10:00 NY**; ancho ORB máx. **1,2 %**; replay **8×** |
| Filtros | **SMT activo** (pivote 5, ventana 60, tolerancia 8, ruptura mín. 2, validez 120 min, 1m, recuperación requerida); `min_range_ticks=10`; `min_stop_or_ratio=0`; `require_close_breakout=true`; `require_recovery_close=true`; `allow_reentry_after_false_breakout=false` |
| Entrada | `entry_reference=or_retracement`; `entry_trigger=touch`; `setup_validity_minutes=210`; `retest_tolerance_ticks=24`; `tp_rr=2,0` |
| Riesgo / sizing | **1 %** por trade; **3 %** pérdida diaria; **0** objetivo diario; **3** trades/día; **1** concurrente; **8** contratos máx.; **300** ticks SL máx.; ventana **09:00–15:30**; cierre **15:55**; cooldown **5** min |
| Ejecución | Tick **0,25**; tick value **0,50**; point value **2,00**; slippage **1 tick**; comisión **0,62/lado**; fill **`signal_price`**; `simulate_partial_fills=false`; max slip **4 ticks** |
| Cuenta | Capital inicial **25.000**; equity **26.902,18**; **12** trades; neto **+1.902,18**; DD **438,96** (**1,686 %**); sin posición; `trades_today=0`; `daily_pnl=0` |

**Lectura de la cuenta:** el estado observado es un **paper parcial** con `session_date=2025-02-28`, no la curva W1–W6. Sirve para acreditar que el proceso está vivo y qué cuenta usa, **no** para comparar equity contra el backtest de 362 sesiones.

### E2. Protocolo: mismas ventanas y mismo dataset

- **Ventanas:** W1–W6 de `reports/backtest/_windows.py`; 362 sesiones; `2025-01-10 09:00` → `2026-06-30 15:59`; capital inicial **25.000**.
- **Dataset:** `data/bars.csv`; SHA-256 **`1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`**.
- **Referencia:** `reports/autoloop/resultados_original.jsonl`; SHA-256 antes/después **`bee126582f5ec13c2dd8f014dca275408676195bcbf873ee9cb05ab436029214`**; fila `original_5_200_150_12`; **no reescrita**.
- **Variantes R3:** `original` (5/200/150/12, TP 3, `or_mid`/`close`, `next_open`); `manual_live` (perfil vivo, `signal_price`); `manual_next_open` (misma config, solo fill `next_open`); `p1_5_200_210_24` (P1, `next_open`).
- **Holdout:** **no usado** (`holdout_used=false`).
- **Fidelidad:** `signal_price` sí es expresable y se corrió. No son parámetros económicos del harness `mode=paper`, `feed.replay_speed=8` ni `loop_sessions`; `replay_speed` no cambia la secuencia (S1: 8× vs 1×, Δneto 0). `simulate_partial_fills=false`, así que no hay fills parciales que modelar. La cuenta/equity paper no forma parte del backtest; se reporta aparte.

### E3. Comprobación de la original fija

| Métrica | Fijada en `resultados_original.jsonl` | R3 observada | ¿Cuadra? |
|---|---:|---:|---|
| Trades | 38 | **38** | Sí |
| P&L neto | +661,44 | **+661,44** | Sí |
| DD máximo | 1.967,82 | **1.967,82** | Sí |
| Profit factor | 1,13 | **1,13** | Sí |

R3 también reprodujo los valores **por ventana** de la original; el runner falla si el agregado o alguna ventana no coincide (`matched_by_harness=true`).

### E4. Tabla por ventana: original vs manual

Retorno* = `neto / 25.000 × 100`; es contribución sobre capital inicial, no compuesto. El DD es el máximo de la curva de equity; el PF de la original en W4 es `∞` porque no tuvo pérdidas, y el de W5 es `0,00` porque no tuvo ganancias.

| Variante | Ventana | Trades | P&L neto | DD | PF | Retorno* |
|---|---:|---:|---:|---:|---:|---:|
| Original | W1 | 8 | 364,82 | 619,42 | 1,35 | 1,4593% |
| Manual viva | W1 | 19 | 1.486,16 | 940,38 | 1,64 | 5,9446% |
| Manual next_open | W1 | 19 | 359,88 | 1.391,80 | 1,13 | 1,4395% |
| Original | W2 | 4 | 268,40 | 378,88 | 1,71 | 1,0736% |
| Manual viva | W2 | 8 | 291,98 | 563,06 | 1,30 | 1,1679% |
| Manual next_open | W2 | 8 | 71,48 | 673,56 | 1,07 | 0,2859% |
| Original | W3 | 9 | -110,46 | 1.084,80 | 0,92 | -0,4418% |
| Manual viva | W3 | 18 | -166,72 | 1.330,82 | 0,93 | -0,6669% |
| Manual next_open | W3 | 18 | -883,72 | 1.816,06 | 0,65 | -3,5349% |
| Original | W4 | 4 | 2.034,12 | 0,00 | ∞ | 8,1365% |
| Manual viva | W4 | 10 | 2.687,98 | 0,96 | 2.800,98 | 10,7519% |
| Manual next_open | W4 | 10 | 2.601,98 | 120,96 | 22,51 | 10,4079% |
| Original | W5 | 5 | -1.036,52 | 1.036,52 | 0,00 | -4,1461% |
| Manual viva | W5 | 5 | -389,56 | 696,62 | 0,53 | -1,5582% |
| Manual next_open | W5 | 5 | -376,06 | 515,62 | 0,43 | -1,5042% |
| Original | W6 | 8 | -858,92 | 931,30 | 0,27 | -3,4357% |
| Manual viva | W6 | 12 | 640,82 | 557,86 | 1,48 | 2,5633% |
| Manual next_open | W6 | 12 | -291,94 | 787,36 | 0,82 | -1,1678% |
| **Original** | **Total** | **38** | **661,44** | **1.967,82** | **1,13** | **2,6458%** |
| **Manual viva** | **Total** | **72** | **4.550,66** | **1.330,82** | **1,58** | **18,2026%** |
| **Manual next_open** | **Total** | **72** | **1.481,62** | **2.054,46** | **1,17** | **5,9265%** |

### E5. Agregados y veredicto

| Variante | Trades | P&L neto | DD | DD % | PF | Retorno* | Fees | Win rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 38 | 661,44 | 1.967,82 | 7,14% | 1,13 | 2,6458% | 178,56 | 31,58% |
| Manual viva | 72 | **4.550,66** | **1.330,82** | **4,80%** | **1,58** | **18,2026%** | 267,84 | 47,22% |
| Manual next_open | 72 | **1.481,62** | **2.054,46** | **7,78%** | **1,17** | **5,9265%** | 262,88 | 47,22% |
| P1 5/200/210/24 | 46 | **1.992,26** | **1.947,82** | **6,75%** | **1,37** | **7,9690%** | 218,24 | 32,61% |

**Veredicto explícito:** la config manual **no demuestra una mejora robusta de rentabilidad** respecto a la original.

1. **Tal como se sirve (`signal_price`)**: +4.550,66 vs +661,44 y DD 1.330,82 vs 1.967,82. Parece mejor, pero **no es una comparación limpia**: cambia el fill y ocho parámetros económicos a la vez, y el 79 % del delta aparente (3.069,04 / 3.889,22) es solo el fill. No es evidencia forward.
2. **Con `next_open`, el mismo supuesto que la original**: +1.481,62 vs +661,44 (**+820,18**), pero **DD 2.054,46 vs 1.967,82 (+86,64 peor)**, PF **1,17 vs 1,13** y p **0,501** en el bootstrap de R2-S (IC95 % [−1.865,60; +3.018,68]; no recalculado en R3, pero los deltas por ventana son idénticos). **Sube el neto, empeora el riesgo y no es significativo.**
3. **Frente a P1 con el mismo fill**: P1 gana **+510,64** de neto y mejora **−106,64** de DD; además supera a la original en **+1.330,82** de neto y **−20,00** de DD. P1 es la mejor variante medida, pero sigue siendo **in-sample**.

**Por qué falla la lectura optimista:** las 32 señales comunes pierden **−1.765,96** frente a la original con `signal_price`; la ventaja viene de **40 señales solo-actuales** (+4.297,44), es decir, cobertura de señales, no mejor ejecución. El TP 2,0 sube el win rate (47,22 % vs 31,58 %) pero baja el avg win; los 8 contratos y el stop 300 elevan el DD. El puente equivalente con `next_open` no se guardó, así que no se puede afirmar que esas 40 señales sigan aportando con el fill comparable.

### E6. P1 reejecutada: la única mejora validada en esta corrida

P1 se reconstruyó desde el perfil original y el patch canónico `setup_validity=210`, `retest_tolerance=24`; se ejecutó en R3 con el mismo dataset, las mismas ventanas y `next_open`. **Sí está respaldada por un backtest ejecutado hoy**, no solo por S1.

| P1 | Trades | P&L neto | DD | PF | Retorno* |
|---|---:|---:|---:|---:|---:|
| W1 | 14 | 1.700,06 | 602,86 | 2,41 | 6,8002% |
| W2 | 5 | 445,44 | 465,64 | 1,96 | 1,7818% |
| W3 | 11 | -238,40 | 1.248,74 | 0,84 | -0,9536% |
| W4 | 3 | 1.960,60 | 0,00 | ∞ | 7,8424% |
| W5 | 6 | -1.240,22 | 1.240,22 | 0,00 | -4,9609% |
| W6 | 7 | -635,22 | 707,60 | 0,33 | -2,5409% |
| **Total** | **46** | **1.992,26** | **1.947,82** | **1,37** | **7,9690%** |

P1 no es transversal: gana en W1/W2/W4 y pierde en W3/W5/W6. Su ventaja agregada es real en la muestra, pero **no es un edge validado fuera de muestra**; 46 trades y selección sobre W1–W6 son el límite principal.

### E7. Mejoras priorizadas por impacto en rentabilidad

La evidencia con rationale, riesgo/efecto secundario y plan de validación está en **§5**; la **priorización final** y los descartes están en **§10**. Este es el orden de decisión y el marcado de validación:

| Prioridad | Cambio | Impacto observado / esperado | ¿Validada con backtest ejecutado? |
|---:|---|---|---|
| **1** | **P1**: `8→5` contratos, `300→200` SL, `TP 2→3`, entrada `or_retracement/touch→or_mid/close`; mantener `210/24` y `next_open` | **+510,64** neto y **−106,64** DD vs la manual con el mismo fill; **+1.330,82** y **−20,00** vs original | **Sí — R3, W1–W6, 2026-11-26**; in-sample; forward pendiente |
| **2** | `max_sl_ticks 300→200` sobre la manual, dejando lo demás igual | S1 histórico: **+448,84** neto y **−587,20** DD al bajar 300→200 en la antigua viva; no medido en la actual | **No en esta corrida**; evidencia histórica de otra config |
| **3** | `tp_rr 2,0→3,0` sobre la manual, con entrada/sizing fijos | Esperado subir avg win/neto; P1 lo incluye, pero confundido con entrada/sizing | **No aislada en esta corrida**; P1 validada como bundle |
| **4** | Revertir entrada a `or_mid` + `close` | P1/P2 usan la entrada original; la manual genera 72 trades y 40 solo-actuales | **No aislada en esta corrida**; P1 validada como bundle |
| **5** | `max_contracts 8→5` | Menos neto y menos DD; es apalancamiento, no fuente de edge | **No en esta corrida**; P1 validada como bundle |
| **6** | `min_stop_or_ratio 0→0,25` | S1 P2: +1.730,42 neto / −1.358,08 DD, pero 17 trades; **no adoptable** | **No**; muy sobreajustada y de config antigua |

**Marcado:** solo **P1** está respaldada por un backtest ejecutado en esta corrida. Las propuestas 2–5 son mecanismos plausibles, pero **no están aisladas en la config actual**; la 6 no se recomienda. No se toca el holdout 2026-07-01 → 2026-10-30.

### E8. Reproducibilidad e integridad de R3

- **Runner:** `reports/autoloop/run_live_manual_vs_original.py`; SHA-256 **`2032aca4d56710a5b25e01d211a1924e4a16a0d44984248880c1ab8455ccd936`**.
- **Salida:** `reports/autoloop/live_manual_vs_original_20261126.json`; SHA-256 **`41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340`**; 492,2 s.
- **Snapshot usado:** `logs/live_manual_profile_1b981d247b6c.json`; SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; el runner verifica que el perfil no cambió antes/después.
- **Constraints de R3:** `config_written=false`, `db_written=false`, `holdout_accessed=false`, `original_results_written=false`, `process_touched=false`, `reprice_rerun=false`, `tracked_artifacts_written=false`.
- **Proceso:** PID 16016 sigue escuchando; no se reinició. `resultados_original.jsonl` conserva `bee12658…`; `data/config.json` conserva `9bf4…`; el perfil vivo conserva `1b98…`.
- La corrida se hizo en background por el límite de 295 s del terminal; el log completo está en `logs/live_manual_vs_original_run.log` (SHA-256 `9fe3e6d882b70433edcb3c9f3957b2290d0a0f05750ad622da9cc615d7e2dac8`).

---

## Resumen ejecutivo

| Caso | Neto | DD máx. | PF | Win rate | Trades | p (bloques) | Lectura |
|---|---:|---:|---:|---:|---:|---:|---|
| Original `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open` | **+661,44** | **1.967,82** | 1,13 | 31,58 % | 38 | — | Base |
| Actual **tal como se sirve**, `signal_price` | **+4.550,66** | **1.330,82** | 1,58 | 47,22 % | 72 | 0,0022 | Mejor en muestra, pero no comparable |
| Actual con **`next_open`** (mismo fill que la original) | **+1.481,62** | **2.054,46** | 1,17 | 47,22 % | 72 | 0,501 | +820,18 neto, pero **peor DD** y no significativo |
| P1 reejecutada `5/200/210/24`, TP 3, `or_mid`/`close`, `next_open` | **+1.992,26** | **1.947,82** | 1,37 | 32,61 % | 46 | — | Mejor que la actual con el mismo fill; **validada en R3** |

- El cambio de fill `signal_price` frente a `next_open` aporta **+3.069,04 USD** de neto y **−723,64 USD** de DD. Es el **79 %** del +3.889,22 aparente frente a la original.
- Con el mismo fill que la original, la actual gana **+820,18 USD** (+124,00 %), pero el DD **empeora +86,64 USD** y el intervalo de confianza del delta incluye cero: **p = 0,501**, IC95 % **[−1.865,60; +3.018,68]**.
- **Veredicto:** la config actual **mejora el PnL reportado solo bajo `signal_price`**; **no demuestra una mejora robusta de rentabilidad/riesgo**. En la comparación justa el neto sube, pero el riesgo también y la muestra no lo distingue de cero. Además, la P1 reejecutada con el mismo fill la supera en neto y DD (+510,64 y −106,64 respectivamente). No la promovería; primero hay que corregir el fill y validar P1/ablaciones fuera de la muestra.

---

## 1. Qué configuración corre y qué cambió

### 1.1 Fuente de verdad

| Elemento | Valor actual | Papel |
|---|---|---|
| `profiles/live_8765/config.json` | SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; mtime local `2026-11-25 18:37:37 -0600` | Config **servida** por el 8765 |
| `logs/current_profile_20261126.json` | SHA-256 **`1b98…f81c`** | Copia exacta usada por las corridas R1/R2 |
| `data/config.json` | SHA-256 **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`** | Snapshot histórico S1; **no** es la config servida |
| `GET /api/config` | Guardado en `logs/8765_api_config_20261126.json`; SHA-256 **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** | Confirma los valores que sirve el proceso |
| Proceso 8765 | PID **16016**, escuchando en `127.0.0.1:8765`, `status=running` | Sin reinicio; solo lecturas |

`/api/config` devolvió, entre otros: `max_contracts=8`, `max_sl_ticks=300`, `setup_validity_minutes=210`, `retest_tolerance_ticks=24`, `tp_rr=2.0`, `entry_reference=or_retracement`, `entry_trigger=touch`, `fill_model=signal_price`, `replay_speed=8.0`.

### 1.2 Por qué el informe anterior quedó desfasado

S1 se generó a las **18:14:49 -0600** con `data/config.json = 9bf4…` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`). A las **18:37:37** el perfil servido ya era `1b98…` (8/300, TP 2, `or_retracement`/`touch`, `signal_price`). Por eso:

- **S1 no es una comparación de la config actual**; es un snapshot histórico de `9bf4` y se usa aquí solo como evidencia histórica de P1/P2/stop, nunca como cifra actual.
- La afirmación anterior de que `data/config.json` y el perfil eran idénticos ya **no es cierta**.
- El perfil está marcado `M` en git por ese cambio externo. **No escribí ese archivo**; R1/R2 verifican el mismo hash `1b98…` antes y después. No lo restauré para no intervenir un proceso vivo.

---

## 2. Diferencias de parámetros: actual vs original

Hay **9 diferencias**, de las cuales **8 son económicas**; `replay_speed` es operativa y no altera la secuencia (S1 lo comprobó: 8× vs 1×, secuencia idéntica, Δneto 0).

| Parámetro | Original establecida | Actual servida | Tipo |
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

La config actual es, por tanto, **una variante más agresiva en tamaño y stop**, **más frecuente** en validez/retest, **con TP más corto** y **entrada más anticipada**, y además **se mide con un fill más favorable**. Esa combinación es la que hay que separar: no es una sola mejora de estrategia.

---

## 3. Rentabilidad en las mismas ventanas

### 3.1 Actual tal como se sirve (`signal_price`) vs original

Fuente: R1 (`logs/current_vs_original_20261126.json`). Definiciones: neto = PnL bruto − fees; el slippage modelado ya está incorporado en el PnL bruto; DD en USD sobre la curva de equity; turnover y exposición son derivados de los trades, no métricas nativas de `server/stats.py`.

| Métrica | Original | Actual servida | Δ actual−original | Rel. |
|---|---:|---:|---:|---:|
| **PnL neto (USD)** | **661,44** | **4.550,66** | **+3.889,22** | **+587,99 %** |
| PnL bruto (USD) | 840,00 | 4.818,50 | +3.978,50 | +473,63 % |
| Fees (USD) | 178,56 | 267,84 | +89,28 | +50,00 % |
| Slippage modelado (USD) | 135,50 | 208,00 | +72,50 | +53,51 % |
| Trades | 38 | 72 | +34 | +89,47 % |
| Win rate | 31,58 % | 47,22 % | +15,64 pp | — |
| Profit factor | 1,13 | 1,58 | +0,45 | +39,82 % |
| Expectancy (USD/trade) | 17,41 | 63,20 | +45,79 | +263,01 % |
| Avg win (USD) | 470,14 | 364,71 | −105,43 | −22,43 % |
| Avg loss (USD) | −191,55 | −206,57 | −15,02 | −7,84 % |
| **Máx. drawdown (USD)** | **1.967,82** | **1.330,82** | **−637,00** | **−32,37 %** |
| Máx. drawdown (%) | 7,141 % | 4,799 % | −2,342 pp | −32,80 % |
| RDD (neto/DD) | 0,336 | 3,419 | +3,083 | — |
| Contratos (suma) | 144 | 216 | +72 | +50,00 % |
| Turnover nocional (USD) | 14.482.932,00 | 21.463.016,50 | +6.980.084,50 | +48,20 % |
| Exposición media por entrada (USD) | 190.564,32 | 149.039,11 | −41.525,21 | −21,79 % |
| Exposición máxima por entrada (USD) | 305.597,50 | 402.396,00 | +96.798,50 | +31,68 % |
| Riesgo medio por trade (USD) | 212,29 | 207,75 | −4,54 | −2,14 % |
| Riesgo máximo por trade (USD) | 878,10 | 265,56 | −612,54 | −69,76 % |
| Riesgo suma (USD) | 8.066,96 | 14.958,24 | +6.891,28 | +85,43 % |
| Duración media (s) | 4.215,8 | 5.036,7 | +820,9 | +19,47 % |
| Concurrencia máxima | 1 | 1 | 0 | — |
| Sharpe | 0,82 | 3,33 | +2,51 | +306,10 % |
| Sortino | 1,58 | 6,46 | +4,88 | +308,86 % |
| Peor racha perdedora | 10 | 6 | −4 | −40,00 % |
| Total R | 4,98 | 22,17 | +17,19 | +345,18 % |

Comprobación: `4.818,50 − 267,84 = 4.550,66`; `840,00 − 178,56 = 661,44`; `4.550,66 − 661,44 = 3.889,22`.

**Lectura:** en esta comparación la actual gana en neto, PF, win rate, DD y RDD. Pero **no es una comparación limpia**: cambia el fill y varios parámetros a la vez, y la config actual fue elegida/probada en la misma muestra. El resultado no es evidencia de una ventaja forward.

### 3.2 Actual con `next_open` (comparación justa de fill) vs original

Fuente: R2 (`logs/current_next_open_20261126.json`). Es la misma config actual, mismo snapshot `1b98…`, cambiando solo el fill a `next_open` para igualar el supuesto de la original.

| Métrica | Original | Actual `next_open` | Δ actual−original | Rel. |
|---|---:|---:|---:|---:|
| **PnL neto (USD)** | **661,44** | **1.481,62** | **+820,18** | **+124,00 %** |
| PnL bruto (USD) | 840,00 | 1.744,50 | +904,50 | +107,68 % |
| Fees (USD) | 178,56 | 262,88 | +84,32 | +47,22 % |
| Slippage modelado (USD) | 135,50 | 204,00 | +68,50 | +50,55 % |
| Trades | 38 | 72 | +34 | +89,47 % |
| Win rate | 31,58 % | 47,22 % | +15,64 pp | — |
| Profit factor | 1,13 | 1,17 | +0,04 | +3,54 % |
| Expectancy (USD/trade) | 17,41 | 20,58 | +3,17 | +18,21 % |
| Avg win (USD) | 470,14 | 301,22 | −168,92 | −35,93 % |
| Avg loss (USD) | −191,55 | −230,52 | −38,97 | −20,34 % |
| **Máx. drawdown (USD)** | **1.967,82** | **2.054,46** | **+86,64** | **+4,40 % (peor)** |
| Máx. drawdown (%) | 7,141 % | 7,784 % | +0,643 pp | +9,00 % |
| RDD (neto/DD) | 0,336 | 0,721 | +0,385 | — |
| Contratos (suma) | 144 | 212 | +68 | +47,22 % |
| Turnover nocional (USD) | 14.482.932,00 | 21.079.227,50 | +6.596.295,50 | +45,55 % |
| Exposición media por entrada (USD) | 190.564,32 | 146.381,98 | −44.182,34 | −23,19 % |
| Exposición máxima por entrada (USD) | 305.597,50 | 402.348,00 | +96.750,50 | +31,66 % |
| Riesgo medio por trade (USD) | 212,29 | 241,61 | +29,32 | +13,81 % |
| Riesgo máximo por trade (USD) | 878,10 | 656,20 | −221,90 | −25,27 % |
| Riesgo suma (USD) | 8.066,96 | 17.396,24 | +9.329,28 | +115,65 % |
| Duración media (s) | 4.215,8 | 5.036,7 | +820,9 | +19,47 % |
| Concurrencia máxima | 1 | 1 | 0 | — |
| Sharpe | 0,82 | 1,14 | +0,32 | +39,02 % |
| Sortino | 1,58 | 1,83 | +0,25 | +15,82 % |
| Peor racha perdedora | 10 | 6 | −4 | −40,00 % |
| Total R | 4,98 | 11,00 | +6,02 | +120,88 % |

Comprobación: `1.744,50 − 262,88 = 1.481,62`; `1.481,62 − 661,44 = 820,18`.

**Lectura:** con el mismo fill, la actual **sí gana más neto** (+820,18), pero **empeora el DD** (+86,64) y el PF casi no cambia (1,17 vs 1,13). La mejora de rentabilidad es modesta y no robusta; la de riesgo es negativa. El delta no es significativo: **p = 0,501**, IC95 % **[−1.865,60; +3.018,68]**, 6 bloques y 10.000 remuestreos. El bootstrap está en R2-S, con la misma semilla y método que R1; su media bootstrap es 799,53.

### 3.3 Resultado por ventana

| Ventana | Original | Actual `signal_price` | Δ signal | Actual `next_open` | Δ next |
|---|---:|---:|---:|---:|---:|
| W1 | +364,82 | +1.486,16 | **+1.121,34** | +359,88 | **−4,94** |
| W2 | +268,40 | +291,98 | **+23,58** | +71,48 | **−196,92** |
| W3 | −110,46 | −166,72 | **−56,26** | −883,72 | **−773,26** |
| W4 | +2.034,12 | +2.687,98 | **+653,86** | +2.601,98 | **+567,86** |
| W5 | −1.036,52 | −389,56 | **+646,96** | −376,06 | **+660,46** |
| W6 | −858,92 | +640,82 | **+1.499,74** | −291,94 | **+566,98** |
| **Suma** | **+661,44** | **+4.550,66** | **+3.889,22** | **+1.481,62** | **+820,18** |

La comparación justa tiene **3 ventanas negativas y 3 positivas**: W1, W2 y W3 restan; W4, W5 y W6 suman. La ganancia no es transversal. En `signal_price`, en cambio, casi todas son positivas, con W6 aportando +1.499,74; el fill vuelve a explicar buena parte del patrón.

### 3.4 Cuánto aporta el fill `signal_price`

| Concepto | `signal_price` | `next_open` | Efecto signal − next |
|---|---:|---:|---:|
| PnL neto | 4.550,66 | 1.481,62 | **+3.069,04** |
| PnL bruto | 4.818,50 | 1.744,50 | +3.074,00 |
| Fees | 267,84 | 262,88 | +4,96 |
| DD máximo | 1.330,82 | 2.054,46 | **−723,64** |
| Slippage modelado | 208,00 | 204,00 | +4,00 |
| Contratos | 216 | 212 | +4 |
| Turnover | 21.463.016,50 | 21.079.227,50 | +383.789,00 |
| Exposición media | 149.039,11 | 146.381,98 | +2.657,13 |
| Riesgo medio | 207,75 | 241,61 | −33,86 |

El fill no es un detalle: **3.069,04 de los 3.889,22** del delta aparente frente a la original son el cambio de `signal_price`; sin él, el delta cae a 820,18. Y el DD mejora 723,64 solo por el fill. Cualquier conclusión que use la config tal como se sirve está midiendo, en gran parte, un supuesto de ejecución.

### 3.5 Puente de señales con `signal_price`

| Grupo | Señales | Neto actual | Neto original | Delta |
|---|---:|---:|---:|---:|
| Comunes | 32 | 253,22 | 2.019,18 | **−1.765,96** |
| Solo actuales | 40 | 4.297,44 | — | **+4.297,44** |
| Solo originales | 6 | — | −1.357,74 | **−1.357,74** |
| **Total** | — | — | — | **+3.889,22** |

Comprobación: `−1.765,96 + 4.297,44 + 1.357,74 = 3.889,22`.

**Lectura:** en las 32 señales que ambas toman, la actual **pierde 1.765,96** frente a la original. La ventaja agregada viene de **40 señales que solo ella toma** (+4.297,44), no de ejecutar mejor las señales compartidas. Es **cobertura de señales**, no mejor ejecución. Además, ese puente es con `signal_price`; **no se guardó el puente equivalente con `next_open`**, así que no se puede afirmar que esas 40 señales sigan aportando con el fill comparable.

### 3.6 Evidencia histórica S1: la actual no es la mejor config con el mismo fill

S1 (`reports/backtest/live_vs_original_mission.json`) es el snapshot **9bf4** (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`), generado antes del cambio externo. No es la config actual y **no se regeneró**; se usa solo como evidencia histórica de P1/P2/stop.

| Config (W1–W6, `next_open`) | Neto | DD máx. | PF | Win | Trades | Fees |
|---|---:|---:|---:|---:|---:|---:|
| Original 5/200/150/12, TP 3, `or_mid`/`close` | 661,44 | 1.967,82 | 1,13 | 31,58 % | 38 | 178,56 |
| **P1: 5/200/210/24, TP 3, `or_mid`/`close`** | **1.992,26** | **1.947,82** | **1,37** | 32,61 % | 46 | 218,24 |
| P2: 10/200/210/24, TP 3, `or_mid`/`close` | 2.471,78 | 2.304,46 | 1,39 | 32,61 % | 46 | 282,72 |
| Antigua viva 10/300/210/24, TP 3, `or_mid`/`close` | 2.022,94 | 2.891,66 | 1,22 | 36,11 % | 72 | 333,56 |
| **Actual 8/300/TP 2/`or_retracement`/`touch`, `next_open`** | **1.481,62** | **2.054,46** | **1,17** | 47,22 % | 72 | 262,88 |
| Actual tal como se sirve, `signal_price` | 4.550,66 | 1.330,82 | 1,58 | 47,22 % | 72 | 267,84 |

- **P1 domina a la actual con el mismo fill**: +510,64 de neto y −106,64 de DD. También domina a la original: +1.330,82 y −20,00 de DD.
- Para P1/P2/antigua viva no reporto turnover ni exposición: S1 no los derivó y no los estimo. Su slippage tampoco está desglosado; solo fees.
- **P2** gana más neto que la actual (+990,16), pero con +250,00 de DD; no la domina en riesgo.
- La actual tiene **más win rate que P1/P2** (47,22 % vs 32,61 %), pero **menos avg win** (301,22 vs 583,67 de P2) y **más DD** que P1. El TP 2,0 sube aciertos, no necesariamente expectancy.
- La actual, frente a la antigua viva 10/300, baja neto (−541,32) y baja DD (−837,20): es un **trade-off**, no una mejora dominante.
- S1 está marcado `M` en el árbol por trabajo externo; sus cifras se citan como snapshot histórico y no como estado actual.

---

## 4. Valoración: ¿mejora o empeora?

**No hay una mejora robusta demostrada.** La respuesta depende del fill:

1. **Como se sirve (`signal_price`)**: +4.550,66 vs +661,44, DD 1.330,82 vs 1.967,82. Parece mejor en todo, pero el 79 % del delta es el fill y la config se probó en la misma muestra. No es una comparación limpia.
2. **Con `next_open`, igual que la original**: +1.481,62 vs +661,44 (+820,18), pero DD 2.054,46 vs 1.967,82 (+86,64), PF 1,17 vs 1,13 y p = 0,501. **Gana neto, pierde riesgo y no es significativo.** No se sostiene como superior.
3. **Frente a la P1 reejecutada con el mismo fill**: la actual pierde 510,64 de neto y tiene 106,64 más de DD. Es decir, **ni siquiera es la mejor variante conocida con el mismo supuesto de ejecución**.

**Por qué, ligado a los parámetros:**

- **Fill `signal_price`**: aporta +3.069,04 y −723,64 de DD; es el factor dominante y no está validado con fills reales.
- **TP 2,0**: sube el win rate a 47,22 % (vs 31,58 % de la original), pero baja el avg win a 301,22 (vs 470,14) y deja el PF en 1,17 con `next_open`; no compensa el riesgo.
- **Entrada `or_retracement` + `touch`**: genera 72 trades vs 38 y 40 señales solo-actuales; el puente con `signal_price` muestra que las comunes pierden −1.765,96. La cobertura extra no equivale a mejor ejecución; con `next_open` no se midió el puente.
- **`max_contracts=8`**: sube contratos a 212 y fees a 262,88; el riesgo medio sube a 241,61 (+13,81 %) y el DD a 2.054,46. Es apalancamiento, no edge por trade (expectancy 20,58 vs 17,41; +3,17).
- **`max_sl_ticks=300`**: la evidencia S1 muestra que 300 destruye neto y DD frente a 200 (+448,84 y −587,20 al bajar a 200, en la antigua viva); la actual mantiene 300 y el DD supera a la original.
- **Frecuencia 210/24**: ya estaba en la config anterior y S1 la midió positiva frente a 150/12 (+1.330,82 y −20,00 DD); se mantiene, pero no es lo que explica la diferencia actual.
- **`replay_speed=8`**: no tiene efecto económico; S1 verificó secuencia idéntica a 1×.

**Conclusión operativa:** la config actual **no debe promoverse** con base en el +4.550,66. Si se quiere evaluar de verdad, hay que (a) medir con `next_open`, (b) comparar con P1 y (c) validar forward. El +820,18 con `next_open` es la única mejora neta defendible, y viene con peor DD y sin significación.

---

## 5. Evidencia de mejoras (insumo de §10)

Esta tabla conserva el registro de evidencia y **no es la ordenación final**. La prioridad final, los efectos sobre concentración/cobertura y los descartes están en **§10**.

La prioridad original era por **impacto esperado robusto**, no por el número más grande en la misma muestra. El primer punto no es una mejora de estrategia: es la condición para no engañarse con el fill.

| # | Cambio exacto | Evidencia | Impacto esperado | Riesgo de sobreajuste | Validación sin holdout |
|---:|---|---|---|---|---|
| **0** | `execution.fill_model: signal_price → next_open` (medir/operar con el fill comparable) | R1 vs R2: +3.069,04 del neto y −723,64 del DD son fill; P1 y original usan `next_open` | **No es ganancia**: reduce el neto reportado de 4.550,66 a 1.481,62 y sube el DD a 2.054,46. Es la cifra honesta | Ninguno; no es selección | Misma W1–W6 y forward; no usar H1 |
| **1** | Volver a **P1**: `max_contracts 8→5`, `max_sl_ticks 300→200`, `tp_rr 2,0→3,0`, `entry_reference or_retracement→or_mid`, `entry_trigger touch→close`; mantener `setup 210`, `retest 24`, `next_open` | S1 histórico y **R3 reejecutada 2026-11-26**: P1 +1.992,26 / DD 1.947,82 / PF 1,37 / 46 trades / fees 218,24; vs actual `next_open` +510,64 neto y −106,64 DD; vs original +1.330,82 y −20,00 DD | **+510,64 neto y −106,64 DD** frente a la actual con el mismo fill (R3, misma W1–W6) | **Alto**: P1 fue elegida en la misma muestra; 46 trades; R3 confirmó in-sample, no forward | **Sí, R3 2026-11-26** (mismo dataset/ventanas/`next_open`); **2× ejecutado 2026-11-26** (1.607,02 / PF 1,28 / DD 2.044,14); faltan 6 bloques/LOBO y forward posterior a 2026-06-30; **no H1** |
| **2** | `risk.max_sl_ticks: 300→200` sobre la config actual, dejando lo demás igual | S1: bajar 300→200 en la antigua viva dio **+448,84 neto y −587,20 DD**; 26 trades con stop >200 perdieron −392,60 (no todo es positivo) | No medido en la actual; esperado **mejor DD** y posible mejor neto; no garantizado | **Alto**: evidencia de otra config (10/300) y muestra pequeña | Correr actual `next_open` con SL 200; comparar W1–W6; 2×; LOBO/rolling; forward; **no H1** |
| **3** | `strategy.tp_rr: 2,0→3,0` sobre la config actual, dejando lo demás igual | P1 (TP 3) supera a la actual (TP 2) en neto/DD con el mismo fill, pero el cambio está confundido con entrada y sizing; el win rate actual 47,22 % vs 32,61 % de P1, y avg win 301,22 vs 583,67 de P2 | No aislado; esperado **subir avg win y neto**, a costa de win rate | **Alto**: TP y entrada están correlacionados; 72 trades; sin ablación | Ablación TP 2 vs 3 con entrada/sizing fijos; `next_open`; 2×; LOBO/rolling; forward; **no H1** |
| **4** | Revertir entrada a `or_mid` + `close` (desde `or_retracement` + `touch`), dejando TP/sizing/stop | P1/P2 usan entrada original y rinden +1.992,26/+2.471,78 con 46 trades; la actual genera 72 y 40 solo-actuales; las 32 comunes pierden −1.765,96 con `signal_price` | No aislado; esperado **menos trades, más calidad media**; no se puede cuantificar sin correrlo | **Alto**: la cobertura extra puede ser valiosa con otro fill; el puente es solo `signal_price` | Ablación 2×2 de `entry_reference`/`entry_trigger`; `next_open`; 2×; LOBO/rolling; forward; **no H1** |
| **5** | `risk.max_contracts: 8→5` (o presupuesto de riesgo equivalente) | S1: P1 5 vs P2 10 dio +479,52 neto y +356,64 DD al subir a 10; es apalancamiento, no edge; P1 5 tiene mejor RDD que la actual 8 | **Menos neto y menos DD**; no es una mejora de rentabilidad por sí sola | Bajo para el edge; alto para el tamaño de muestra | Validar como presupuesto de riesgo/DD, no como fuente de alfa; forward; **no H1** |
| **6** | `risk.min_stop_or_ratio: 0,0→0,25` (filtro de stop/OR), solo como hipótesis | S1 P2: +1.730,42 neto y −1.358,08 DD con 17 trades; placebo p=0,0065 y LOBO positivo; **E9**: ΔR aceptado−rechazado +1,3602 (p=0,0060), pero corrección por 25 variantes p=0,15; neto sin top-3 +2.045,08, con IC95 % que incluye cero; **17 trades**, 4/6 trimestres y W5/W6 vacíos | Alto en la muestra, **no adoptable** con esta evidencia | **Muy alto**: 17 trades, selección, config 10/200/TP3; no es la actual | Forward dedicado; no usar H1; no promover hasta replicar en la config actual y con `next_open` |

**Lectura de esta tabla:** el orden **0 → 1 → 2 → 3 → 4 → 5 → 6** es el orden de la evidencia histórica, **no** la priorización final. La decisión cerrada y los descartes están en **§10**. El filtro (6) no se promueve: su +1.730,42 es llamativo, pero son 17 trades de una config que ya no corre y no está medido en la actual; **E9** confirma que la selección es nominal, no familiar, y que el neto sin top-k no tiene IC positivo.

**Marcado de validación (R3, 2026-11-26):** solo **P1** está respaldada por un backtest ejecutado en esta corrida; las propuestas 2–5 son mecanismos plausibles pero **no se han aislado en la config actual**, y la 6 no se recomienda. El punto 0 (medir con `next_open`) es una condición de medición, no una mejora de estrategia.

**Lo que no propongo:**

- No cambiar el 8765 ahora ni reiniciarlo; el proceso sigue vivo y la config actual ya fue modificada externamente.
- No usar el +4.550,66 como prueba de estrategia: es `signal_price`.
- No trasladar el filtro 0,25 ni las conclusiones del snapshot `9bf4` a la config actual sin reejecutar. **E9** lo deja fuera de promoción: la corrección por las 25 variantes lleva p de 0,0060 a 0,15 y el neto sin top-3 tiene IC95 % [−1.002,06; +5.854,85].
- No tocar el holdout 2026-07-01 → 2026-10-30.

---

## 6. Incertidumbre y límites

- **Tamaño de muestra:** 72 trades de la actual y 38 de la original en 6 ventanas; P1/P2 tienen 46. Es una muestra pequeña para decidir parámetros.
- **Significación:** el delta de la actual con `next_open` tiene **p = 0,501** e IC95 % que cruza cero. El p = 0,0022 de `signal_price` **no es comparable**: cambia el fill y la config fue seleccionada en la misma muestra.
- **Selección:** la config actual y P1/P2 salen de experimentos sobre W1–W6; no hay pre-registro ni forward. Cualquier “mejor” es in-sample.
- **Fill:** `signal_price` no está validado con fills reales; `next_open` es una convención más conservadora, no una garantía. No hay latencia, impacto de mercado ni fills parciales medidos.
- **Costes:** no se corrieron costes 2× en la config actual; el 2× de P1 se re-ejecutó el 2026-11-26 sobre la base histórica 10/300 y no se extrapola a la viva 8/300. El 2× de P2 sigue siendo histórico.
- **Turnover/exposición:** no son métricas nativas de `server/stats.py`; se derivaron de los trades. La duración media se reporta con decimal (5.036,7 s) porque el `stats` nativo la trunca a entero (5.036 s).
- **Puente:** el puente de 32/40/6 es solo `signal_price`; no se guardó el de `next_open`. No se afirma que las 40 señales solo-actuales sigan siendo rentables con el fill comparable.
- **Perfil externo:** el perfil cambió a las 18:37, después de S1; no fue escrito por este análisis. El árbol tiene cambios externos (`profiles/live_8765/config.json`, `server/engine.py`, datos forward, etc.); no los toqué ni hice commit.
- **S1:** es un snapshot `9bf4` y está marcado `M`; se usa como evidencia histórica, no como estado actual.
- **Conclusiones que no se sostienen:** “la actual es superior”, “el DD mejora”, “TP 2/entrada explican la ganancia”, “el filtro 0,25 funciona en la actual”, “hay ventaja forward”. Ninguna se puede afirmar con estos datos.

---

## 7. Verificación de integridad y aritmética

### 7.1 Comprobaciones

| Comprobación | Resultado |
|---|---|
| Neto actual servida = bruto − fees | `4.818,50 − 267,84 = 4.550,66` ✔ |
| Neto actual `next_open` = bruto − fees | `1.744,50 − 262,88 = 1.481,62` ✔ |
| Neto original = bruto − fees | `840,00 − 178,56 = 661,44` ✔ |
| Delta actual servida − original | `4.550,66 − 661,44 = 3.889,22` ✔ |
| Delta actual `next_open` − original | `1.481,62 − 661,44 = 820,18` ✔ |
| Efecto fill | `4.550,66 − 1.481,62 = 3.069,04` ✔ |
| Sumas por ventana, servida | `1.486,16 + 291,98 − 166,72 + 2.687,98 − 389,56 + 640,82 = 4.550,66` ✔ |
| Sumas por ventana, `next_open` | `359,88 + 71,48 − 883,72 + 2.601,98 − 376,06 − 291,94 = 1.481,62` ✔ |
| Sumas por ventana, original | `364,82 + 268,40 − 110,46 + 2.034,12 − 1.036,52 − 858,92 = 661,44` ✔ |
| Puente servida | `−1.765,96 + 4.297,44 + 1.357,74 = 3.889,22` ✔ |
| P1 vs actual `next_open` | `1.992,26 − 1.481,62 = 510,64`; `1.947,82 − 2.054,46 = −106,64` ✔ |
| P1 vs original | `1.992,26 − 661,44 = 1.330,82`; `1.947,82 − 1.967,82 = −20,00` ✔ |
| Bootstrap actual `next_open` | R2-S: media 799,53; p = 0,501; IC95 % [−1.865,60; +3.018,68] ✔ |
| Config: 9 diferencias, 8 económicas | R1 `economic_diff_count=8`; `replay_speed` no económica ✔ |
| Hash del perfil antes/después R1 | `1b98…` = `1b98…` ✔ |
| Hash del snapshot R1/R2 | `1b98…` ✔ |
| `data/config.json` | `9bf4…` sin cambios ✔ |
| `resultados_original.jsonl` | SHA-256 **`bee126582f5ec13c2dd8f014dca275408676195bcbf873ee9cb05ab436029214`**; sin cambios ✔ |
| Reprecio tracked (`reprecio_excl...`) | SHA-256 **`10a29e24b9b3a532640ceeb266fa2eb2c1fc12804684e1d3f4d261e7823df6c0`**; sin cambios; no reejecutado ✔ |
| Reprecio aislado x2 (§10.7.3) | Artefacto SHA-256 **`f880aaf01650fce987df860485ae41e72f0fb71d91021fce971e3f847a701318`**; tabla previa **`f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792`**; 3/3 agregados y 12/12 deltas por ventana de las candidatas coinciden ✔ |
| Inputs del reprecio x2 | Config viva `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, `data/config.json` `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`, `data/bars.csv` `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`; sin cambios antes/después ✔ |
| Dumps x2 manuales (§10.7) | Artefacto `x2_dumps_integrity_20261126.json` SHA-256 **`433969b7b3765822397b0cdfc02fb98db733aef60006a5b5b837303fbe1872e7`**; sidecar SHA-256 **`230e382d494ed81d7f94e9c82fff79bcb7f8e044d077f5d3b836da6733ddc07b`**; 3/3 `config_sha256 9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`, 3/3 calendario `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` (manifiesto `bbedcf2bbfcf56034f9db39b1d5a462dd4aa8e7563117baa4a50bdb931cc939f`), 3/3 agregados; válidos para la manual, **no** para la viva `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` ✔ |
| R3: original fija | 38 / +661,44 / DD 1.967,82 / PF 1,13; `matched_by_harness=true` ✔ |
| R3: perfil antes/después | `1b98…` = `1b98…` ✔ |
| R3: salida | `reports/autoloop/live_manual_vs_original_20261126.json`; SHA-256 `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` ✔ |
| Reprecio tracked previo | **no reejecutado** (`reprice_rerun=false`); el reprecio aislado x2 es un artefacto nuevo ✔ |
| Holdout | **no accedido** (`holdout_accessed=false`) ✔ |
| Config/DB escritas | **no** (`config_written=false`, `db_written=false`) ✔ |
| Proceso 8765 | PID **16016**, `127.0.0.1:8765` LISTENING, `status=running` ✔ |
| Commit | **no realizado** en esta pasada; informe, runner y artefactos quedan en el working tree |

### 7.2 Fuentes

| ID | Archivo | Hash / uso |
|---|---|---|
| R1 | `logs/current_vs_original_20261126.json` | SHA-256 `0b5c96beef78ac09b894adba0dea4cc12ed1d118dc6cd18b02ad4543c5c4b852`; actual `signal_price` vs original; 261,4 s |
| R2 | `logs/current_next_open_20261126.json` | SHA-256 `279187ebc6c2774f7d120c32dc2be3f6825ee3214e67457cd78e7a80ee82cba6`; actual `next_open`; 185,9 s |
| R2-S | `logs/current_next_open_significance_20261126.json` | SHA-256 `fe0986222863c2f8bb28974f8965b3708bf00761672c8866079e695505986fd9`; bootstrap del delta `next_open` vs original; p = 0,501; IC95 % [−1.865,60; +3.018,68] |
| API | `logs/8765_config_live_20261126.json` | SHA-256 `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`; `GET /api/config`; también `logs/8765_api_config_20261126.json` |
| API-S | `logs/8765_status_live_20261126.json` | SHA-256 `48dae518757c2081e9b646a5fbf4cf9e192dea98cb42045e3d3e636172b5ea3f`; `GET /api/status` |
| API-T | `logs/8765_stats_live_20261126.json` | SHA-256 `9f13c75760e80d4d2243a32feb850c0c1c3abdfe481e813b9394e9c0de9692b7`; `GET /api/stats` |
| C1 | `profiles/live_8765/config.json` | SHA-256 `1b98…f81c`; config servida |
| C2 | `logs/current_profile_20261126.json` | SHA-256 `1b98…f81c`; copia usada por R1/R2 |
| C3 | `data/config.json` | SHA-256 `9bf4…e29479f`; snapshot histórico, no servido |
| S1 | `reports/backtest/live_vs_original_mission.json` | SHA-256 `d615e7a8b59ccf89419aa4d9604375c730a5a923e5981fdd769cfd0a62ff686c`; snapshot histórico `9bf4`, 10/300, generado 18:14; marcado `M` por trabajo externo; **no regenerado** |
| R3 | `reports/autoloop/live_manual_vs_original_20261126.json` | SHA-256 `410123…a340`; 4 variantes × W1–W6; 492,2 s; original cuadrada |
| R4 | `reports/autoloop/reprice_exclusions_x2_20261126.json` | SHA-256 **`f880aaf01650fce987df860485ae41e72f0fb71d91021fce971e3f847a701318`**; reprecio aislado x2, base + 2 exclusiones; 256,4 s; 3/3 agregados y 12/12 deltas por ventana de las candidatas coinciden |
| R4-P | `reports/autoloop/live_base_bootstrap_20261126.json` | SHA-256 **`f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792`**; tabla actual x1/x2 usada para comparar |
| R5 | `reports/autoloop/x2_dumps_integrity_20261126.json` | SHA-256 **`433969b7b3765822397b0cdfc02fb98db733aef60006a5b5b837303fbe1872e7`**; sidecar SHA-256 **`230e382d494ed81d7f94e9c82fff79bcb7f8e044d077f5d3b836da6733ddc07b`**; dumps x2 manuales; config `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`, calendario `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363`, 3/3 agregados; `report_table_from_artifact=true`; no H1 |
| R3-P | `logs/live_manual_profile_1b981d247b6c.json` | SHA-256 `1b98…f81c`; snapshot congelado del perfil vivo usado por R3 |
| S4 | `reports/autoloop/reprecio_excl_1130_1330.jsonl` | SHA-256 `10a29…df6c0`; tracked, intacto; no reejecutado |

R1/R2/R2-S y R3 declaran: `config_written=false`, `db_written=false`, `holdout_accessed=false`, `reprice_rerun=false`, `tracked_artifacts_written=false`.

### 7.3 Estado del proceso y del árbol

- El 8765 sigue en **PID 16016** y responde `status=running`; no se reinició.
- `profiles/live_8765/config.json` está `M` por el cambio externo de las 18:37; **no lo escribí**. R1/R2/R3 confirman hash `1b98…` antes y después.
- `data/config.json` sigue `9bf4…`; no se escribió.
- El árbol contiene otros cambios externos (datos forward, `server/engine.py`, reportes, etc.) y archivos untracked; hice un commit final limitado a este informe, al runner R3 y a su salida; **no incluí ni modifiqué los cambios externos**.
- **HEAD:** el commit de este entregable se reporta en la respuesta final; el padre es `cf3903e`.

---

## 8. Respuesta corta

- **¿La config manual del 8765 mejora la original?** **Solo si se acepta `signal_price` como fill.** Tal como se sirve: +4.550,66 vs +661,44 y menor DD. Con el mismo `next_open` que la original: +1.481,62 vs +661,44 (+820,18), pero **peor DD** (2.054,46 vs 1.967,82) y **p = 0,501**. No es una mejora robusta. **P1 sí está validada en R3** y supera a la manual con el mismo fill (+510,64 neto, −106,64 DD) y a la original (+1.330,82, −20,00 DD), pero sigue siendo in-sample.
- **¿Por qué?** El 79 % del delta aparente es el fill; las 32 señales comunes pierden −1.765,96 frente a la original; la ventaja viene de 40 señales solo-actuales. TP 2 sube el win rate pero baja el avg win; 8 contratos y stop 300 suben el riesgo; la P1 reejecutada con el mismo fill supera a la actual en neto y DD.
- **¿Qué hacer primero?** Medir con `next_open` (no confiar en `signal_price`), luego probar P1 (`5/200/210/24`, TP 3, `or_mid`/`close`) y las ablaciones de stop/TP/entrada; validar con 2×, bloques/LOBO y forward. **No tocar el holdout.** El orden cerrado y los descartes están en **§10**.

---

## 9. Test de selección y concentración del filtro 0,25 — 25 variantes y neto sin top-k

**Fecha de ejecución:** 2026-11-26

**Entradas:** `_manual_filter025_w1_w6.json` (17 aceptados), `p2_w1_w6_confirm.json` (46 baseline P2 y 29 rechazados), `progreso.json` (25 variantes), `_delta_calendar.json` (362 sesiones) y `reality_check_25.json` (RC25 ya publicado).

**Naturaleza:** read-only. **No** se ejecutó ningún backtest, **no** se leyó `data/bars.csv`, **no** se abrió la DB ni la API del 8765, **no** se tocó configuración y **no** se abrió H1.

**Salida machine-readable:** `reports/autoloop/filter025_selection_concentration.json` (`f170445c…fbe1`).
**Reproducción:** `python research/filter025_selection_concentration.py`.

### 9.1 Resumen ejecutivo

**Veredicto: NO PROMOVER.** El filtro 0,25 conserva una selección **nominal** fuerte (ΔR = +1,3602; p = 0,0060), pero **no sobrevive a la corrección por las 25 variantes medidas** (p = 0,15; con 26 pruebas, 0,156). El neto sin top-3 (+2.045,08) y sin top-5 (+837,52) es positivo en el punto, pero sus IC95 % incluyen cero y la cobertura de regímenes sigue siendo incompleta: 17 aceptados, 4/6 trimestres activos y **cero operaciones en W5/W6**. **No se gasta H1, no se cambia la config y no se toca el 8765.**

### 9.2 Método y universo

- **Selección:** R medio aceptado − R medio rechazado; bootstrap por sesión con reemplazo, 10.000 remuestras, semilla `20261123`, IC percentil 95 %. El primario usa las **46 sesiones con operaciones del baseline P2** (el mismo universo del gate del filtro); la sensibilidad usa las **362 sesiones** del calendario con cero en las vacías (el universo que usa el RC25).
- **Concentración:** a los 17 aceptados se les eliminan hasta **k** mayores ganancias positivas (k = 1, 3, 5 y 6); se recalcula el neto. El bootstrap del neto sin top-k usa las 362 sesiones.
- **Familia:** 25 variantes ya medidas. El filtro **no forma parte de esas 25**; se contrasta como hipótesis externa y se corrige con Bonferroni/Holm (p × 25). Se reporta p × 26 como sensibilidad.
- **Neto sin top-k:** se reutilizan los `pnl` ya calculados; el cálculo mantiene sizing y fills sin recalcular.

### 9.3 Selección

| Endpoint | Resultado | Lectura |
|---|---:|---|
| R medio aceptado | **+1,1088 R** (17 ops) | — |
| R medio rechazado | **−0,2514 R** (29 ops) | — |
| ΔR aceptado − rechazado | **+1,3602 R** | — |
| Bootstrap 46 sesiones P2 | IC95 % **[+0,3312; +2,3548]**, **p = 0,0060** | Pasa nominal |
| Bootstrap 362 sesiones | IC95 % **[+0,2861; +2,3642]**, **p = 0,0053** | Pasa nominal; sensibilidad |
| Bonferroni/Holm 25 | **p = 0,1500** | **No pasa** |
| Bonferroni/Holm 26 (25 + filtro) | **p = 0,1560** | **No pasa** |
| Sensibilidad 362 sesiones, 25/26 | p = 0,1325 / 0,1378 | **No pasa** |

La selección bruta es real en la muestra: el cohorte aceptado gana +1,1088 R medio y el rechazado pierde −0,2514 R. Pero el filtro fue elegido después de mirar 25 variantes; con esa familia, el p nominal de 0,0060 deja de ser significativo. La conclusión no depende de usar 46 o 362 sesiones: todas las correcciones familiares quedan por encima de 0,05.

### 9.4 Concentración y neto sin top-k

| k | Top-k USD | Neto sin top-k | Top-k / neto | Top-k / bruto |
|---:|---:|---:|---:|---:|
| 1 | 768,80 | **3.433,40** | 18,30 % | 13,99 % |
| 3 | 2.157,12 | **2.045,08** | 51,33 % | 39,25 % |
| 5 | 3.364,68 | **837,52** | 80,07 % | 61,23 % |
| 6 | 3.942,20 | **260,00** | 93,81 % | 71,74 % |

- El neto del filtro es **+4.202,20**; el de P2 sin filtro es **+2.471,78** (Δ **+1.730,42**). El neto sin top-3 del filtro es **+2.045,08**, frente a **+251,86** de P2: Δ **+1.793,22**.
- **No hay colapso al quitar las 3 mejores operaciones**, pero el bootstrap por sesión del neto sin top-3 da IC95 % **[−1.002,06; +5.854,85]** y **p = 0,1152**; el de sin top-5 da **IC95 % [−1.679,30; +4.483,62]**, **p = 0,3090**. El punto es positivo; la evidencia no es concluyente.
- **Concentración trimestral:** Q1 +1.622,84 (4 ops), Q2 +554,80 (2), Q3 +63,96 (8), Q4 +1.960,60 (3); W5 y W6 **0,00**. El top-2 concentra **85,28 %** del neto (>80 %), y el top-5 del bruto **61,23 %** (>50 % de G10).
- **Comparación con las 25 variantes:** el filtro queda por encima de las 25 en neto sin top-3 (**2.045,08 vs máximo 1.289,28**) y sin top-5 (**837,52 vs máximo −40,60**). Es una referencia favorable, **no** una prueba de familia: el filtro es una selección post hoc sobre P2 y no estaba entre las 25.

### 9.5 Cobertura y regímenes

| Comprobación | Resultado |
|---|---|
| Aceptados / rechazados / baseline | **17 / 29 / 46** |
| Aceptados mínimos del gate | **17 < 24** |
| Trimestres activos | **4/6**; W5 2026-Q1 y W6 2026-Q2 vacíos |
| Meses activos | **10/18**; racha máxima sin operar **6 meses** |
| Aceptados en 2026 | **0** |

El filtro no demuestra selección en 2026: no opera. Su resultado agregado se apoya en 2025 y no cubre el régimen más reciente. Es el mismo bloqueo que ya documentaba `filter025_gates.json` (Q1, Q3, Q4 y P7), ahora confirmado con el bootstrap y el neto sin top-k.

### 9.6 Contexto de las 25 variantes

- El Reality Check N=25 ya publicado da **p = 0,547**; ninguna de las 25 variantes supera la puerta. El mejor nominal es `excl_1200_1400`.
- El filtro no es una de las 25: es una regla de selección sobre **P2 (10/200/210/24)**, no sobre la config actual **8/300/210/24**. Aunque su punto sea mejor que el de las 25, no se puede tratar como una variante más sin añadir otra prueba y otra corrección.
- Por eso el veredicto no es “el filtro es mejor que las 25”; es **“el filtro no pasa la selección familiar ni la cobertura, y no se promueve”**.

### 9.7 Veredicto operativo

1. **No promover** `min_stop_or_ratio=0,25` ni en P2 ni en la config actual.
2. **No gastar H1:** no hay una hipótesis que haya pasado selección familiar y cobertura; abrir el holdout ahora destruiría la única muestra ciega.
3. **No tocar el 8765:** sigue con la config servida; este test no escribe configuración, DB ni proceso.
4. Si se quiere insistir, la única vía es un **forward nuevo y pre-registrado** con muestra mínima (≥24 aceptados, ≥5/6 trimestres, costes exactos y 2×), no otra pasada sobre W1–W6.

### 9.8 Integridad y fuentes

| Fuente | SHA-256 |
|---|---|
| `reports/backtest/_manual_filter025_w1_w6.json` | `193a2bc1ab9885eb55ee988ca082cf51ed2975ca15f6c1421605d379c723aca7` |
| `reports/backtest/p2_w1_w6_confirm.json` | `3b2d654a6298b181c0ad1161a038e7f8f95eaa70de26c211f2e3d2f82b9e9312` |
| `reports/autoloop/progreso.json` | `1953a040861178f5091612779bb4ae98ada15163ec32c30a3ed3867ac05780c6` |
| `reports/autoloop/_delta_calendar.json` | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| `reports/autoloop/reality_check_25.json` | `ec0289800c7e2162937a107c7047e12c8911bec4029e627eb6a472c4541a72db` |
| `reports/autoloop/filter025_selection_concentration.json` | `f170445cee6bc17dbf9a2029f50fd4633596380d4e1a397e183a3f741566fbe1` |
| `research/filter025_selection_concentration.py` | `a4b8b02bdbea5da7fd20beed98c504e7a300b05feb8b42d06306c404270839cb` |

**Constraints declarados por la salida:** `backtest_executed=false`, `bars_read=false`, `holdout_used=false`, `live_8765_touched=false`. No se escribió `data/config.json`, `profiles/live_8765/config.json` ni la DB.

### 9.9 Re-test qty=1 del filtro 0,25 sobre la base 10/300 (43 ops)

**No confundir con §9.** §9 mide el filtro sobre P2 (`10/200/210/24`) y deja **17 aceptados**; este anexo mide el mismo filtro sobre la base histórica `10/300/210/24` (snapshot S1), donde acepta **43 de 72** señales. Se ejecutó después de R3 para separar **selección** de **sizing**: ambos brazos fuerzan `risk.max_contracts=1` (qty=1), con el mismo `execution.fill_model=next_open`, W1–W6 (362 sesiones) y costes 1×/2×. No se tocó el 8765, la DB ni H1.

| Coste | Base qty=1 | Filtro qty=1 | Δ selección | Δ dinámico | Interacción sizing |
|---|---:|---:|---:|---:|---:|
| 1× | 1.361,72 | **1.954,68** | **+592,96** | +1.786,66 | +1.193,70 |
| 2× | 1.208,44 | **1.865,36** | **+656,92** | +2.193,32 | +1.536,40 |

- **La selección sola es positiva:** PF 1,86/1,81 vs 1,42/1,36; DD 685,40/707,30 vs 855,84/891,18; win rate 48,8 % vs 36,1 %. Las 29 señales rechazadas suman **−592,96 / −656,92**, con avg R **−0,250 / −0,280** y PF **0,39 / 0,36**.
- **Pero solo explica el 33,2 % / 30,0 % del delta dinámico;** el 66,8 % / 70,0 % restante es interacción con sizing. El filtro no compra más contratos: el qty medio baja de **3,74** (base) a **1,98** (filtro); el sizing asigna tamaño a una muestra con mejor R.
- **Concentración:** W5+W6 aportan el **82,7 % / 79,0 %** del delta de selección. W5 pasa a 0 operaciones (evita seis pérdidas), W4 no cambia y W3/W6 siguen negativas.
- **Bootstrap de selección (post-hoc, in-sample):** 1× **+592,96**, IC95 % **[−46,81; +1.327,19]**, p **0,0694**; 2× **+656,92**, IC95 % **[+7,93; +1.409,34]**, p **0,0460** nominal. No corrige multiplicidad ni sustituye un forward; el p dinámico a 2× sigue siendo **0,2388**.

**Veredicto:** confirma el **NO PROMOVER** de §9. La selección existe en la muestra, pero es pequeña, está concentrada en W5/W6 y no se midió sobre la viva `8/300`; el delta principal sigue dependiendo del sizing. Solo tendría sentido un forward pre-registrado, nunca H1.

**Fuentes:** `reports/backtest/_filter025_sizing_control_x1.json`, `_x2.json`, `_filter025_sizing_control_bootstrap.json`, `reports/backtest/_filter025_sizing_control_w1_w6.py` y `reports/valoracion_8765_actual_20261126.md` §7.

---

## 10. Entregable de mejoras de la estrategia, priorizado por rentabilidad neta

**Cierre del entregable.** Esta sección convierte la evidencia ya medida en un plan de mejora. **No** abre H1, **no** lee el holdout y **no** toca el 8765 ni su DB/API. El único backtest nuevo es el anexo `5/300` de §10.1.1, ejecutado para cerrar la normalización de sizing; el resto son lecturas de artefactos existentes. Las propuestas se ordenan por **impacto esperado en el neto de la config actual**; cuando la evidencia viene de otra base, se marca y no se suma como si fuera un delta actual.

### 10.1 Diagnóstico que debe atacar la mejora

| Causa | Medición existente | Consecuencia |
|---|---|---|
| Dependencia de pocas operaciones | Filtro 0,25: top-3 **51,33 % del neto** (39,25 % del bruto); top-5 **80,07 % del neto**; top-5 del bruto **61,23 %** (>50 % de G10) | Quitar el top-3 deja **+2.045,08**, pero su IC95 % es **[−1.002,06; +5.854,85]**; el resultado no es estadísticamente distinguible de cero |
| Baja cobertura | Filtro 0,25: **17 operaciones**, **4/6 trimestres**, **10/18 meses**, **6 meses** sin operar y **0 aceptados en W5/W6** | El agregado se apoya en 2025; no hay evidencia en el régimen 2026 |
| Concentración temporal | Filtro 0,25: top-2 trimestres = **85,28 %** del neto; Q1 +1.622,84, Q2 +554,80, Q3 +63,96, Q4 +1.960,60 | El resultado depende de dos trimestres y no de una secuencia estable |
| Base actual no comparable | La config servida `8/300/TP2/retracement/touch/signal_price` da **+4.550,66**; con `next_open`, **+1.481,62**; original **+661,44** | El fill aporta **+3.069,04** del delta aparente; la comparación justa no es la del número grande |
| P1 ya medida | P1 `5/200/210/24`, TP 3, `or_mid`/`close`, `next_open`: **+1.992,26**, DD **1.947,82**, **46 ops**, RDD **1,0228** | Es una mejora de **DD/RDD frente a 10/300** (RDD 0,6996), no de neto: 10/300 da **2.022,94**. El desglose 5/300 está en §10.1.1; sigue in-sample |

**Lectura:** la mejora no puede ser “elegir el filtro 0,25” ni “quedarse con el top-k”. Hay que **subir el neto esperado con un cambio de estrategia medido** y, a la vez, **demostrar que el resultado no depende de tres operaciones y que opera en más regímenes**. Ninguna propuesta existente cumple las tres cosas a la vez; el plan separa esos objetivos y exige validación antes de promover.

### 10.1.1 Normalización de sizing: 5/300/210/24

**Qué se ejecutó:** un backtest nuevo, solo W1–W6 (362 sesiones), con la base `data/config.json` (10/300/210/24) y **un único cambio**: `risk.max_contracts 10→5`. Se mantienen `next_open`, `tp_rr=3`, `or_mid`/`close`, `setup=210`, `retest=24`, comisión **0,62/lado** y slippage **1 tick**. Artefacto nuevo: `reports/autoloop/_delta_dump_manual_5_300_210_24.json` (`config_sha256 9bf4…`, 72 ops, 471,9 s). **Reproduce al céntimo** el `_delta_dump_contracts_5.json` ya existente (§9.8 de `reports/informe_8765_rentabilidad.md`; `validacion_contracts_5_20261125.json`, 362 sesiones): mismo neto, DD, PF y ops. No se tocó el 8765 ni el holdout.

| Config (coste base 1x, mismas ventanas) | Ops | Neto | PF | DD | RDD | Δ neto vs 10/300 | Δ DD vs 10/300 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10/300/210/24 | 72 | 2.022,94 | 1,22 | 2.891,66 | 0,6996 | — | — |
| **5/300/210/24** | 72 | **1.543,42** | **1,19** | **2.535,02** | **0,6088** | **−479,52** | **−356,64** |
| 10/200/210/24 (P2) | 46 | 2.471,78 | 1,39 | 2.304,46 | 1,0726 | **+448,84** | **−587,20** |
| 5/200/210/24 (P1) | 46 | 1.992,26 | 1,37 | 1.947,82 | 1,0228 | **−30,68** | **−943,84** |

**Estadística del delta 10→5:** **−479,52**, p **0,4914**, IC95 % **[−1.957,90; +839,67]**, LOO mínimo **−736,44**, **2/6** ventanas positivas; no es distinguible de cero.

**Lectura 2×2:** el paso **10→5** resta **−479,52** de neto y **−356,64** de DD, tanto con SL 300 (2.022,94→1.543,42) como con SL 200 (2.471,78→1.992,26). El paso **SL 300→200** suma **+448,84** de neto y **−587,20** de DD, tanto con 10 como con 5 contratos. Los efectos son aditivos en neto/DD: `2.022,94 − 479,52 + 448,84 = 1.992,26` y `2.891,66 − 356,64 − 587,20 = 1.947,82`. P1 **no supera el neto de 10/300** (−30,68), pero baja el DD **−943,84**; su ventaja **frente a 10/300** es RDD, no neto. Frente a 5/300, el stop 200 aporta **+448,84 / −587,20**. El 5/300 **completo** frente a la config actual `next_open` queda en **+61,80** neto, pero con **DD 2.535,02 vs 2.054,46**; esa comparación mezcla sizing con TP/entrada, así que no es un efecto limpio. La comparación limpia **10/300→5/300** es **−479,52 / −356,64** y el sizing por sí solo **empeora el RDD** (0,6996→0,6088). `10/300` es la base de comparación, no una propuesta nueva.

**Reprecio 2× de P1 (2026-11-26):** ejecutado con `research/validate_delta.py` sobre la misma base `9bf4…` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`), con comisión **1,24/lado** y slippage **2 ticks**: **46 ops / 1.607,02 / PF 1,28 / DD 2.044,14 / RDD 0,7862**. Frente a la base 10/300 a 2× (1.436,88 / DD 3.023,82): **+170,14 de neto y −979,68 de DD**. Frente a P1 a 1× pierde 385,24 de neto y empeora el DD en 96,32; **incumple PM5 por 44,14**. Reproduce al céntimo el dump histórico `_delta_x2_p1_5_200.json` (46/46 operaciones idénticas). Artefacto nuevo: `reports/autoloop/_delta_x2_p1_5_200_final_20261126.json`.

### 10.2 Orden de propuestas

| # | Propuesta | Variable concreta | Evidencia numérica ya medida | Efecto esperado en neto | Concentración / cobertura | Riesgo principal | Validación sin H1 |
|---:|---|---|---|---:|---|---|---|
| **1** | **Reset P1 (más RDD que 10/300, no más neto)** | `max_contracts 8→5`; `max_sl_ticks 300→200`; `tp_rr 2,0→3,0`; `entry_reference or_retracement→or_mid`; `entry_trigger touch→close`; mantener `setup 210`, `retest 24`, `next_open` | R3: P1 **+1.992,26**, DD **1.947,82**, PF **1,37**, **46 ops**, fees 218,24. Vs actual `next_open`: **+510,64** neto y **−106,64** DD; vs original: **+1.330,82** y **−20,00** | **+510,64** vs actual; **−30,68** neto y **−943,84** DD vs 10/300 | No corrige top-k: el proxy P2 (mismos 46 ops, 10 contratos) deja top-3 **2.219,92 = 89,81 %** del neto y solo **251,86** fuera. Cobertura: **6/6 ventanas activas**, pero W5/W6 negativas | Bundle elegido in-sample; 46 ops; W5/W6 siguen perdiendo; top-k sigue alto | R3 ya ejecutada; **2× ejecutado 2026-11-26** (1.607,02 / PF 1,28 / DD 2.044,14); faltan 6 bloques/LOBO y forward posterior a 2026-06-30 |
| **2** | **Stop 200 aislado** | `max_sl_ticks 300→200`, sin cambiar lo demás | `progreso.sl_200` vs `manual_base` 10/300: **+448,84** neto; DD **2.304,46 vs 2.891,66** (**−587,20**); **46 vs 72 ops**; top-3 **2.219,92 = 89,81 %**, ex-top-3 **251,86** | **+448,84** en el análogo 10/300; no medido en 8/300 | Reduce operaciones y no arregla la concentración; cobertura 6/6 pero menos entradas. Es un recorte de cola, no una mejora de selección | Recorta stops que podrían recuperar; la base es distinta de la actual; top-k intacto | Repetir en actual `8/300` con `next_open`; 2×; LOBO/rolling; forward |
| **3** | **Extensión de validez** | `setup_validity_minutes 210→240` (la evidencia mide 150→240 sobre la original; la actual ya está en 210) | `setup_validity_240`: **51 ops** vs 38; **+1.695,96 vs +661,44** (**+1.034,52**); DD **1.583,44 vs 1.967,82** (**−384,38**); ventanas 13/7/13/4/5/9; top trade **45,3 %** del neto, ex-top **+927,16** | **+1.034,52** medido en la base original; traslado a la actual **no medido** | Mejora cobertura (6/6, +13 ops) y baja dependencia del top trade; pero W4 = **119,9 %** del neto y P2 de concentración **falla**; en `setup_validity_240`, W5 −1.036,52 y W6 −392,62 | Más setups tardíos y adversos; no es la config actual; W4 sigue explicando el resultado | Correr 210→240 sobre la actual con `next_open`; 2×; LOBO/rolling; forward |
| **4** | **BE a 1R** | `management: be_1r_next_bar`: mover el stop a la entrada desde la vela siguiente a **+1R**; sin parcial | Cohorte filtrado de 14 ops: `filter` **3.026,88** → `be_1r` **3.163,38** (**+136,50**); DD cashflow **−630,32**; top-3 **70,08 % → 64,18 %**; top-5 **108,0 % → 97,6 %** | **+136,50** en ese cohorte; no medido en actual | Mejora algo la concentración y el DD; **no** cambia cobertura (4/6, 14 ops) y no toca el problema de 2026 | Corta dos ganadores y solo hay 14 ops; evidencia de un cohorte filtrado, no de P1/actual | Repetir como overlay sobre P1 y sobre la actual, `next_open`; 2×; LOBO/rolling; forward |

**Orden:** **1 → 2 → 3 → 4**. Los deltas 2–4 no son directamente comparables con el delta 1: el 2 es un análogo 10/300, el 3 se midió sobre la original y el 4 sobre un cohorte filtrado de 14 ops. Se ordenan por **expectativa sobre la config actual**, no por el número bruto de otra base. **Ninguna se promueve hoy.**

> **Corrección 2026-11-27:** la propuesta **2 (stop 200 aislado)** queda **retirada**. La ablación 2× de `retr30` mide `S200` en 36 ops, 652,62, DD 1.515,54 y OOS −482,60; no sostiene el +448,84 de la base 10/300 a 1×. Ver §12.8.

### 10.3 Propuesta 1 — Reset P1: más RDD que 10/300 y menos DD, no más neto

**Cambio exacto:** volver a la familia P1: `max_contracts=5`, `max_sl_ticks=200`, `tp_rr=3.0`, `entry_reference=or_mid`, `entry_trigger=close`; conservar `setup_validity_minutes=210`, `retest_tolerance_ticks=24` y `fill_model=next_open`.

**Evidencia:** R3 (`live_manual_vs_original_20261126.json`) ejecutó P1 en W1–W6 con el mismo dataset y fill que la original: **1.992,26** de neto, **1.947,82** de DD, PF **1,37**, **46 ops**, fees **218,24**. Frente a la manual con `next_open` (**1.481,62**, DD **2.054,46**) son **+510,64** y **−106,64**; frente a la original (**661,44**, DD **1.967,82**) son **+1.330,82** y **−20,00**. **Normalización:** contra 10/300, P1 **no gana neto** (1.992,26 vs 2.022,94; **−30,68**) pero sí DD (**−943,84**); contra 5/300, el stop 200 aporta **+448,84** y **−587,20**. La tabla 2×2 de §10.1.1 cierra sizing y stop.

**Efecto en concentración/cobertura:** P1 opera en las **seis ventanas** (14/5/11/3/6/7 ops) y elimina el bloqueo de 4/6 del filtro, pero **W5 (−1.240,22) y W6 (−635,22) siguen negativas**. No hay top-k exacto de P1 en los artefactos; el proxy P2, con los mismos 46 ops y 10 contratos, muestra top-3 **2.219,92** y ex-top-3 **251,86**, es decir, **89,81 % del neto en tres operaciones**. P1 **no es una cura de concentración**; solo mejora el neto y el DD frente a la actual.

**Riesgo:** es un bundle de cinco cambios elegido sobre W1–W6; 46 ops es muestra pequeña; W5/W6 negativas; el top-k sigue alto. R3 confirma el resultado in-sample, no forward.

**Validación sin H1:** R3 ya está hecha y los **costes 2× ya están ejecutados** (46 ops / 1.607,02 / PF 1,28 / DD 2.044,14); faltan bootstrap por bloques/LOBO y forward posterior a 2026-06-30. No usar H1.

### 10.4 Propuesta 2 — Stop 200 aislado: recorte de cola, no de concentración

**Cambio exacto:** `risk.max_sl_ticks: 300→200`, dejando entrada, TP y sizing sin cambios. Es la versión mínima de P1 si no se quiere cambiar el bundle completo.

**Evidencia:** en `progreso.json`, `sl_200` (base 10/300) pasa de **2.022,94** a **2.471,78** (**+448,84**) y el DD de **2.891,66** a **2.304,46** (**−587,20**), con **46** operaciones frente a 72. El top-3 sigue en **2.219,92** y el neto ex-top-3 es **251,86**; el patrón de concentración no desaparece. **No está medido en la config actual 8/300**: es un análogo de la familia P2, no un resultado actual.

**Efecto en concentración/cobertura:** recorta stops profundos y reduce el número de entradas (72→46); la cobertura temporal sigue en 6/6, pero hay menos oportunidades y el top-3 sigue dominando. No sustituye a una mejora de selección.

**Riesgo:** puede cortar stops que el mercado habría respetado; la base 10/300 no es la actual 8/300; el resultado es in-sample. **Subsumido por P1** si se adopta el bundle completo.

**Validación sin H1:** repetir solo `max_sl_ticks=200` sobre la actual 8/300 con `next_open`, comparar W1–W6, 2× costes, LOBO/rolling y forward; no H1.

### 10.5 Propuesta 3 — Extensión de validez: cobertura primero

**Cambio exacto:** `strategy.setup_validity_minutes: 210→240`. La evidencia disponible mide **150→240** sobre la base original `5/200/150/12`; la actual ya está en 210, así que el tramo 210→240 es una extrapolación, no una medición directa.

**Evidencia:** `setup_validity_240` (`equity_continuous_dev.json`, `continuous_scorecard.json`) da **51 ops** frente a 38, **+1.695,96** frente a **+661,44** (**+1.034,52**), DD **1.583,44** frente a **1.967,82** (**−384,38**), con ventanas **13/7/13/4/5/9**. El top trade es **45,3 %** del neto y el neto sin él es **+927,16**; mejora la concentración por operación, pero **W4 aporta 119,9 %** del neto y la puerta P2 de concentración **falla**. En `setup_validity_240`, W5 **−1.036,52** y W6 **−392,62**.

**Efecto en concentración/cobertura:** es la única propuesta con evidencia de **más operaciones y las seis ventanas activas**; baja la dependencia del top trade, pero no elimina la dependencia de W4 y no hace rentable 2026.

**Riesgo:** más setups tardíos pueden ser adverse selection; el tramo 210→240 no está medido en la actual; el resultado de la base original no se extrapola; W4 sigue siendo el motor.

**Validación sin H1:** ejecutar 210→240 en la actual con `next_open`, 2×, 6 bloques/LOBO y forward; exigir ≥24 ops y ≥5/6 trimestres activos antes de considerar promoción. No H1.

### 10.6 Propuesta 4 — BE a 1R: reducir concentración sin prometer neto

**Cambio exacto:** `management: be_1r_next_bar`, sin parcial: cuando el precio alcanza **+1R**, mover el stop a la entrada desde la vela siguiente. No cambia entrada, sizing ni TP. **No reabre el filtro 0,25**: se propone como overlay de P1 o de la config actual; el cohorte de 14 ops es solo evidencia del mecanismo, no un candidato promocionable.

**Evidencia:** `partial_exit_1r_full.json`, cohorte filtrado de **14 ops** (distinto del cohorte de 17 del análisis E9): `filter` **3.026,88** → `be_1r` **3.163,38** (**+136,50**); mejora de DD cashflow **−630,32**; top-3 **70,08 % → 64,18 %** del neto; top-5 **108,0 % → 97,6 %**. Es un efecto **pequeño y de cohorte pequeño**, no una validación en la config actual.

**Efecto en concentración/cobertura:** reduce algo el peso del top-3/top-5; **no** cambia cobertura (4/6, 14 ops) y no crea operaciones en W5/W6. No es una solución al problema de cobertura.

**Riesgo:** corta dos ganadores (el propio artefacto lo documenta) y puede bajar el neto en la config actual; 14 ops no permiten generalizar; el cohorte filtrado no es promocionable.

**Validación sin H1:** probar BE 1R como overlay sobre P1 y sobre la actual con `next_open`, 2×, LOBO/rolling y forward; no H1.

### 10.7 Orden de descarte explícito

**Ranking homogéneo de exclusiones (W1–W6).** Las dos exclusiones pedidas se comparan **solo dentro del mismo régimen**: coste base (`0,62/lado`, `1 tick`) y estrés (`1,24/lado`, `2 ticks`). No se resta un neto 1x a una base 2x ni se ordenan mezclando regímenes. La base es `manual_base 10/300`, **no** la config 8/300 del 8765.

**Justificación por hashes (dumps x2 manuales).** La tabla 2× manual se sostiene sobre tres dumps existentes:

| Dump | SHA-256 | `config_sha256` | Sesiones | Ops / neto / DD |
|---|---|---|---:|---:|
| `_delta_x2_manual_base.json` | `aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | 362 | 72 / 1.436,88 / 3.023,82 |
| `_delta_x2_excl_1130_1230_rerun.json` | `5c48d53a5f682a8df4217f77e072a223d5c3aceecb506fea63b6f4646d695581` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | 362 | 48 / 2.991,78 / 1.330,86 |
| `_delta_x2_excl_1200_1400_rerun.json` | `98275f5753f6a7b364d98814413638092fbcc1f4c505dbef478379223249750b` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | 362 | 46 / 3.186,38 / 1.880,10 |

Los tres declaran `cost_mult=2`, comisión **1,24/lado** y slippage **2 ticks**. Sus sesiones son exactamente las **362** de W1–W6: calendario `_delta_calendar.json` SHA-256 `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363`; manifiesto de sesiones `bbedcf2bbfcf56034f9db39b1d5a462dd4aa8e7563117baa4a50bdb931cc939f`. Sus ops/neto/DD son los de la tabla y coinciden con los agregados de los dumps. El `config_sha256` de los tres es el `data/config.json` actual: `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.

La verificación está en `reports/autoloop/x2_dumps_integrity_20261126.json`, SHA-256 **`433969b7b3765822397b0cdfc02fb98db733aef60006a5b5b837303fbe1872e7`**; su sidecar `x2_dumps_integrity_20261126.json.sha256` tiene SHA-256 **`230e382d494ed81d7f94e9c82fff79bcb7f8e044d077f5d3b836da6733ddc07b`** y contiene el hash del artefacto. El campo `report_table` del artefacto deriva las tres filas de los dumps y comprueba 362 sesiones, ops, neto y DD; `report_table_from_artifact=true`. **Entregable final de ranking de estas dos exclusiones:** `reports/autoloop/MEJORAS_EXCLUSIONES_X2_2026-11-26.md`; es un derivado de esta tabla, no reejecuta backtests y no cambia la decisión de §10.2.

**Salvedad de dataset:** los dumps no incrustan `bars_sha256`; la identidad se acredita por el manifiesto exacto de las 362 sesiones y por `data/bars.csv` actual: `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, no por un hash del CSV dentro del dump.

**Salvedad de config viva:** los dumps son de la base manual `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` (10/300); **no cubren** la config viva 8/300 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (TP 2). Para la viva rige el reprecio aislado R4 (`f880aaf01650fce987df860485ae41e72f0fb71d91021fce971e3f847a701318`). No se tocó el 8765/holdout.

| Régimen | Brazo | Ops | Neto | PF | DD | Δ neto vs base | Δ PF | Δ DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x (`0,62/lado`, `1 tick`) | base 10/300 | 72 | 2.022,94 | 1,22 | 2.891,66 | — | — | — |
| 1x | 12:00–14:00 | 46 | 3.500,94 | 1,65 | 1.835,30 | **+1.478,00** | **+0,43** | **−1.056,36** |
| 1x | 11:30–12:30 | 48 | 3.340,90 | 1,67 | 1.259,18 | **+1.317,96** | **+0,45** | **−1.632,48** |
| 2x (`1,24/lado`, `2 ticks`) | base 10/300 | 72 | 1.436,88 | 1,15 | 3.023,82 | — | — | — |
| 2x | 12:00–14:00 | 46 | 3.186,38 | 1,58 | 1.880,10 | **+1.749,50** | **+0,43** | **−1.143,72** |
| 2x | 11:30–12:30 | 48 | 2.991,78 | 1,58 | 1.330,86 | **+1.554,90** | **+0,43** | **−1.692,96** |

**Lectura:** el ganador por **Δ neto** es 12:00–14:00 en ambos regímenes (+1.478,00 a 1x y +1.749,50 a 2x); 11:30–12:30 gana por **DD** en ambos (1.259,18 y 1.330,86) y por PF a 1x (1,67 vs 1,65), con PF empatado a 2x (1,58). El coste x2 reduce el neto de la base **−586,06**, de 12:00–14:00 **−314,56** y de 11:30–12:30 **−349,12**, y empeora el DD de las tres; **no cambia el orden por neto**, pero obliga a leer cada columna contra su propia base. Ambas siguen **NO PROMOVER**: RC25 p=0,547, 46/48 ops, 6/6 ventanas activas pero W5/W6 negativas. El reprecio no cambia el veredicto: el bootstrap individual a 2x da p=0,168 para 12:00–14:00 (IC95 % [−810,59; 4.192,40]) y p=0,351 para 11:30–12:30 (IC95 % [−1.748,66; 4.845,06]); ambos IC incluyen cero.

| Candidato | Por qué **no** se propone | Evidencia |
|---|---|---|
| **Filtro 0,25** | Selección nominal, pero **p corregido 0,15**; 17 ops; 4/6 trimestres; top-3 51,33 % y top-5 80,07 % del neto; W5/W6 vacíos | E9 / `filter025_selection_concentration.json` |
| **`excl_1130_1330`** | Neto alto **3.203,82** (solo 1x), pero 36 ops, **W5 = 0** y top-5 **ex-top-5 −146,74**; horario elegido in-sample | `concentracion.json`, `progreso.json` |
| **`excl_1200_1400`** | Neto **3.500,94 (1x) / 3.186,38 (2x)**; Δ **+1.749,50** contra la base 2x; PF **1,58**, DD **1.880,10**; RC25 p=0,547; 46 ops y selección temporal; W5/W6 negativas | `_delta_x2_excl_1200_1400_rerun.json`, `reality_check_25.json` |
| **`excl_1130_1230`** | Neto **3.340,90 (1x) / 2.991,78 (2x)**; Δ **+1.554,90** contra la base 2x; PF **1,58**, DD **1.330,86**; RC25 p=0,547; 48 ops; mejor DD que 12–14, pero W5/W6 negativas | `_delta_x2_excl_1130_1230_rerun.json`, `reality_check_25.json` |
| **`sl_depth_6`** | Único que pasa concentración P2 (top trade 44,5 %, ex-top **+807,12**), pero **15 ops**, W5 **0** y Tier B; no cumple cobertura | `continuous_scorecard.json`, `AUDITORIA_CONCENTRACION_CONTINUA.md` |
| **`partial_50_be`** | Baja top-3 a **51,15 %** y top-5 a **76,61 %**, pero el neto cae **−288,76** (2.738,12 vs 3.026,88); solo tendría sentido si la concentración fuera una restricción dura, no por rentabilidad | `partial_exit_1r_full.json` |
| **`entry_exclusion 11:00–13:00`** | Aumenta neto **+908,92** y baja DD **−1.402,82** (solo 1x), pero deja **32 ops** (vs 74) y **W5 = 0**; es una exclusión horaria in-sample | `entry_exclusion_11_13_compare.json` |
| **`contracts_7`, `validity_180`, `rr_2_5`, `rr_3_5`, `sl_250`, `sl_buffer_8`** | Todos tienen menos neto que su base en `progreso.json`: 1.669,48; 1.154,30; 1.462,18; 977,44; 728,06; 1.822,38, frente a 2.022,94 | `progreso.json` |
| **`range_min_15`, `daily_loss_2`** | Sin mejora medible: mismo neto y DD que la base en esta muestra | `progreso.json` |
| **Seguir con el esquema top-k/top-N** | La `manual_base` 10/300 ya tiene top-5 **178,17 %** del neto; el candidato `excl_1130_1330` lo baja a **104,58 %**, pero con 36 ops y W5 vacío. No hay evidencia de una selección top-k que mejore neto, concentración y cobertura a la vez | `concentracion.json`, `reality_check_25.json` |
| **`signal_price` como “mejora”** | Aporta **+3.069,04** del delta aparente, pero es un supuesto de fill, no una estrategia; con `next_open` el delta cae a **+820,18** y el DD empeora | R1/R2, §3.4 |
| **Abrir H1 o tocar el 8765** | No hay una hipótesis que haya pasado selección familiar y cobertura; H1 sigue sellado. El 8765 no se reinicia ni se reconfigura | E9; constraints de R3 |

### 10.7.1 Reejecución del bootstrap sobre la base viva 8/300/210/24

**Alcance.** Se reejecutó W1–W6 (**362 sesiones**, 2025-01-10 → 2026-06-30) usando `profiles/live_8765/config.json` como base: **8/300/210/24, TP 2, `or_retracement`/`touch`**. No se leyó H1, no se arrancó/paró/reconfiguró el 8765 y no se escribió su DB ni su configuración. El único artefacto nuevo es `reports/autoloop/live_base_bootstrap_20261126.json`.

**Método.** Para aislar la estrategia del fill `signal_price` que sirve el proceso vivo, se aplicó `next_open` a la base y a las tres variantes; por tanto, esta tabla **no** es el PnL nominal del 8765. Costes 1× = `0,62/lado` + `1 tick`; 2× = `1,24/lado` + `2 ticks`. El delta se calcula **pareado por sesión** contra la base de su mismo régimen. Bootstrap de bloques móviles circulares, 10.000 réplicas, bloque **20** (`ceil(sqrt(362))`), semilla **20250102**, IC95 % bilateral y p de dos colas. Importes en USD; capital inicial 25.000.

| Régimen | Brazo | Ops | Neto | PF | DD | Δ neto | IC95 % Δ | p | +W |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| 1× | **base viva** | 72 | 1.481,62 | 1,17 | 2.054,46 | — | — | — | — |
| 1× | `excl_1130_1230` | 44 | 2.862,74 | 1,74 | 811,48 | **+1.381,12** | [−2.126,31; 4.762,04] | 0,4268 | 4/6 |
| 1× | `excl_1200_1400` | 40 | 942,72 | 1,19 | 1.863,04 | **−538,90** | [−3.147,56; 2.019,84] | 0,6870 | 2/6 |
| 1× | `manual+0,25` | 43 | 1.853,58 | 1,42 | 1.698,28 | **+371,96** | [−3.014,96; 3.859,02] | 0,8350 | 3/6 |
| 2× | **base viva** | 72 | 1.014,74 | 1,11 | 2.284,92 | — | — | — | — |
| 2× | `excl_1130_1230` | 44 | 2.591,98 | 1,65 | 870,46 | **+1.577,24** | [−1.926,98; 5.006,64] | 0,3718 | 4/6 |
| 2× | `excl_1200_1400` | 40 | 730,44 | 1,14 | 1.910,08 | **−284,30** | [−2.867,39; 2.277,82] | 0,8236 | 3/6 |
| 2× | `manual+0,25` | 43 | 1.673,66 | 1,37 | 1.747,06 | **+658,92** | [−2.694,82; 4.173,97] | 0,7050 | 3/6 |

`+W` = ventanas con delta neto positivo. En 1×, `excl_1130_1230` pierde W1 (−282,60) y W4 (−790,04); `excl_1200_1400` solo gana W2 (+112,12) y W6 (+262,06); `manual+0,25` gana W1, W3 y W5, y pierde W2, W4 y W6. En 2× el patrón es el mismo salvo `excl_1200_1400`, que gana W5 por solo +19,26.

**Lectura.** **Ninguna de las tres variantes tiene evidencia de mejora**: los seis IC95 % incluyen cero y todos los p son ≥0,37. `excl_1130_1230` es la de mejor punto en ambos regímenes (**+1.381,12** y **+1.577,24**), con DD menor, pero su IC es amplio, pierde 2/6 ventanas y **no es la exclusión pre-registrada 11:30–13:30**. `excl_1200_1400` **empeora** la base viva en ambos regímenes (**−538,90** y **−284,30**): no replica el resultado positivo que había dado sobre la base manual 10/300. `manual+0,25` mejora el punto (**+371,96** y **+658,92**), pero depende de W1, solo gana 3/6 y su IC también cruza cero. La base 2× ya tiene DD **2.284,92**, por encima del límite de 2.000, así que el régimen 2× no es una mejora de riesgo.

**Decisión:** no promover ninguna de las tres; no reconfigurar el 8765; H1 sigue sellado. La exclusión 11:30–13:30 conserva su pre-registro separado y no se ejecuta por este resultado.

### 10.7.2 Combinación `manual+0,25` + exclusión 12:00–14:00

**Alcance y método.** Se probó la combinación de `risk.min_stop_or_ratio=0.25` y `entry_exclusion_start=12:00`/`entry_exclusion_end=14:00` sobre la misma base viva 8/300/210/24 de §10.7.1, con W1–W6 (362 sesiones), `next_open` común y los mismos costes 1×/2×, bootstrap de bloques, semilla e IC95 %. El artefacto es `reports/autoloop/live_base_combo_bootstrap_20261126.json`.

| Régimen | Ops | Neto | PF | DD | Δ neto vs base | IC95 % Δ | p | +W |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| 1× | 34 | 1.937,96 | 1,53 | 1.863,04 | **+456,34** | [−2.371,12; 3.426,50] | 0,7696 | 4/6 |
| 2× | 34 | 1.781,92 | 1,48 | 1.910,08 | **+767,18** | [−2.026,38; 3.765,33] | 0,6062 | 4/6 |

La base de referencia es la de §10.7.1: 1× **1.481,62** / DD **2.054,46**; 2× **1.014,74** / DD **2.284,92**. La combinación gana en W1, W2, W5 y W6, y pierde en W3 y W4. A 1× los deltas por ventana son W1 **+632,24**, W2 **+112,12**, W3 **−256,24**, W4 **−384,34**, W5 **+236,82** y W6 **+115,74**; a 2×, **+745,48**, **+140,74**, **−203,48**, **−366,68**, **+277,14** y **+173,98**.

**Lectura.** La combinación mejora el punto frente a la base y frente al filtro 0,25 aislado (+371,96/+658,92), y reduce DD; sin embargo, deja solo **34 ops**, gana **4/6** ventanas y sus dos IC95 % incluyen cero (p=0,7696 y p=0,6062). No hay evidencia de una mejora estable: el resultado positivo se concentra en W1 y la combinación no recupera W3/W4. Tampoco separa el efecto de cada componente; no es una validación de la exclusión 12:00–14:00, que aislada fue negativa en la base viva.

**Decisión:** **NO PROMOVER** la combinación; no reconfigurar el 8765; H1 sigue sellado. No se ejecuta ningún forward por este resultado.

### 10.7.3 Reprecio aislado a 2× de las exclusiones

**Alcance.** Se repreciaron en un **proceso Python de backtest separado** la base viva y las dos exclusiones a coste **2×** (`1,24/lado`, `2 ticks`), con `next_open` común y W1–W6. El proceso no usa la API, la DB ni el puerto del 8765; no se leyó H1.

| Brazo | Tabla actual 2× (§10.7.1) | Reprecio aislado 2× | Δ | Coincide |
|---|---:|---:|---:|---|
| Base viva | 72 ops; 1.014,74; PF 1,11; DD 2.284,92 | 72 ops; 1.014,74; PF 1,11; DD 2.284,92 | 0,00 | **sí** |
| `excl_1130_1230` | 44 ops; 2.591,98; PF 1,65; DD 870,46; Δ +1.577,24 | 44 ops; 2.591,98; PF 1,65; DD 870,46; Δ +1.577,24 | 0,00 | **sí** |
| `excl_1200_1400` | 40 ops; 730,44; PF 1,14; DD 1.910,08; Δ −284,30 | 40 ops; 730,44; PF 1,14; DD 1.910,08; Δ −284,30 | 0,00 | **sí** |

Los **12 deltas por ventana** de las dos candidatas (2 × 6) también coinciden al céntimo. No se recalculó el bootstrap: los IC95 % y p de §10.7.1 siguen siendo los vigentes. El reprecio **no cambia el veredicto**: `excl_1130_1230` conserva el mejor punto pero su intervalo incluye cero; `excl_1200_1400` sigue negativa; ninguna se promueve.

**Hashes nuevos:** artefacto `reports/autoloop/reprice_exclusions_x2_20261126.json` = **`f880aaf01650fce987df860485ae41e72f0fb71d91021fce971e3f847a701318`**; tabla previa `reports/autoloop/live_base_bootstrap_20261126.json` = **`f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792`**. Config viva `1b981…`, `data/config.json` `9bf4…` y `data/bars.csv` `1cc455…` sin cambios. El sidecar `reprice_exclusions_x2_20261126.json.sha256` contiene el hash del artefacto.

### 10.8 Decisión y siguiente comprobación

1. **No promover nada ahora.** El filtro 0,25, las exclusiones y la combinación 0,25 + 12:00–14:00 quedan **NO PROMOVER**; las variantes top-k no pasan RC25; y ninguna propuesta nueva tiene forward.
2. **Prioridad de I+D:** P1 → validez 240 → BE 1R; **stop 200 retirado** por la ablación 2× (§12.8). Las propuestas 3 y 4 son **pilotos de mecanismo** para cobertura/concentración, no candidatos de promoción.
3. **Criterio de éxito antes de H1:** mismo W1–W6, `next_open`, costes 2×, ≥24 operaciones, ≥5/6 trimestres activos, top-3 <50 % del neto y top-5 del bruto ≤50 %; después, forward pre-registrado. Si no se cumple, no se abre H1.
4. **El 8765 sigue intacto.** Este entregable no escribe `profiles/live_8765/config.json`, `data/config.json`, la DB ni el proceso.
5. **Ranking de exclusiones:** se lee por régimen; el 2x es estrés, no un competidor del 1x. Ninguna de las dos exclusiones pasa a propuesta por este reprecio.

### 10.9 Fuentes de esta sección

`reports/autoloop/live_manual_vs_original_20261126.json` (R3), `reports/autoloop/progreso.json` (25 variantes), `reports/autoloop/reality_check_25.json` (RC25), `reports/autoloop/concentracion.json` (top-k y W4), `reports/autoloop/filter025_selection_concentration.json` (E9), `reports/backtest/p2_w1_w6_confirm.json`, `reports/backtest/_manual_filter025_w1_w6.json`, `reports/backtest/partial_exit_1r_full.json`, `reports/backtest/equity_continuous_dev.json`, `reports/backtest/continuous_scorecard.json` y `reports/backtest/entry_exclusion_11_13_compare.json`. Para el reprecio: `reports/autoloop/validacion_delta_cost_regimes_20261126.json` (resumen x1/x2), `_delta_dump_manual_base.json`, `_delta_dump_excl_1200_1400.json`, `_delta_dump_excl_1130_1230.json` (1x) y `_delta_x2_manual_base.json`, `_delta_x2_excl_1200_1400_rerun.json`, `_delta_x2_excl_1130_1230_rerun.json` (2x). El anexo de sizing ya existente `_delta_dump_contracts_5.json` y `validacion_contracts_5_20261125.json` (5/300, W1–W6, 1x, 72 ops) se reproduce al céntimo con `_delta_dump_manual_5_300_210_24.json`, ejecutado en esta pasada; el resto son lecturas de artefactos existentes. La reejecución sobre la base viva 8/300 y sus IC95 % están en `reports/autoloop/live_base_bootstrap_20261126.json` (§10.7.1), generada por `reports/autoloop/run_live_base_bootstrap.py`; la combinación 0,25 + 12:00–14:00 está en `reports/autoloop/live_base_combo_bootstrap_20261126.json` (§10.7.2), generada por `reports/autoloop/run_live_base_combo_bootstrap.py`; el reprecio aislado x2 de las exclusiones está en `reports/autoloop/reprice_exclusions_x2_20261126.json` (§10.7.3), generado por `reports/autoloop/reprice_exclusions_x2.py`, con sidecar SHA-256; la validez de los dumps x2 manuales está en `reports/autoloop/x2_dumps_integrity_20261126.json` (§7.1), generada por `reports/autoloop/verify_x2_dumps.py`, con sidecar SHA-256. No se abrió H1 ni se tocó el 8765/holdout.

---

## 11. Gobernanza documental: fuente canónica e históricos

**Fuente canónica:** este documento (`docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md`). Cualquier cifra de rentabilidad del 8765 debe citarse desde aquí; los documentos históricos de la tabla se conservan solo por trazabilidad y llevan un aviso de histórico en su cabecera.

| Documento | Estado | Papel |
|---|---|---|
| `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` | **CANÓNICO** | Comparación 8765 vs original, R3, P1, filtro 0,25 (§9 y §9.9), mejoras y decisión |
| `docs/ANALISIS_MANUAL_8765_RENTABILIDAD_2026-11-25.md` | Histórico | Primer análisis de la manual; superado por R3 |
| `docs/CIERRE_ANALISIS_8765_VS_ORIGINAL_2026-11-25.md` | Histórico | Cierre previo a R3 |
| `docs/CONFIG_8765_RENTABILIDAD.md` | Histórico | Foto antigua del proceso/config; PID 15108 |
| `docs/LIVE_8765_VS_ORIGINAL_PROFITABILITY.md` | Histórico | Valoración read-only previa a la consolidación |
| `docs/MANUAL_8765_DECISION_MEMO.md` | Histórico | Memo de decisión anterior |
| `reports/autoloop/INFORME_8765_LIVE_VS_ORIGINAL_20261126.md` | Histórico | Evidencia de apoyo extensa de la comparación |
| `reports/backtest/DECISION_CONFIG_MANUAL_8765_VS_ORIGINAL.md` | Histórico | Decisión antigua |
| `reports/backtest/MANUAL_8765_LIVE_ASSESSMENT.md` | Histórico | Assessment de la instancia viva |
| `reports/backtest/MANUAL_8765_LIVE_AUDIT.md` | Histórico | Auditoría de la instancia viva |
| `reports/backtest/MANUAL_8765_LIVE_VS_ORIGINAL.md` | Histórico | Veredicto medido previo |
| `reports/backtest/MANUAL_8765_PROFITABILITY_CLOSURE.md` | Histórico | Cierre de misión anterior |
| `reports/backtest/MANUAL_8765_RENTABILIDAD_ACTUAL.md` | Histórico | Cierre de rentabilidad anterior |
| `reports/backtest/FILTER025_PROFITABILITY.md` | Histórico | Análisis del filtro 0,25 sobre P2 (17 ops) |
| `reports/backtest/FORWARD_VALIDATION.md` | Histórico | Narrativa forward; `insufficient_data` y holdout sellado |
| `docs/FORWARD_ORIGINAL_VS_P1.md` | Histórico | Forward original vs P1; control 5/200/210/24 |
| `reports/backtest/MANUAL_1X_2X_RISK_ATTRIBUTION_20261126.md` | Histórico | Atribución 1×/2× de la base 10/300 |
| `reports/backtest/FOUR_KEY_ABLATION_W1_W6.md` | Histórico | Ablación one-at-a-time manual vs original |
| `reports/backtest/RUNTIME_VS_CONTROL_RECONCILIATION.md` | Histórico | Reconciliación runtime 8765 vs control |
| `reports/informe_8765_rentabilidad.md` | Histórico | Informe largo de la primera pasada |
| `reports/valoracion_8765_actual_20261126.md` | Histórico | Valoración actual; su §7 se incorpora aquí como §9.9 |
| `reports/INFORME_8765_MANUAL_VS_ORIGINAL_DB_20261126.md` | Histórico | Antecedente DB/replay; su +4.883,88 y su p quedan superados por R3 y §12 |
| `research/INFORME_8765_RENTABILIDAD_20261126.md` | Histórico | Corrida previa a R3; su p/IC (0,7266) queda superado por §12.5 |


**Fuera de la consolidación de §11 y sin tocar en esa pasada:** `docs/*.lock.json`, los protocolos forward (`P1_5_200_210_24_FORWARD.md`, `EXCL_1200_1400_FORWARD.md`, `MANUAL_FILTER_STOP_OR_025_FORWARD.md`, `P2_VS_MANUAL_8765_FORWARD.md`, etc.), `docs/PERFIL_REPLAY_8765_Y_EXTENSION_BARS.md`, `scripts/WATCHDOG_8765.md` y los JSON de evidencia. No son documentos canónicos de rentabilidad ni se reescribieron. La consolidación de §12 solo añade un apéndice de enlace al pre-registro y actualiza su `protocol_sha256`; no cambia su estado ni sus cifras. `reports/autoloop/VALORACION_MANUAL_8765_20261127.md` es un resumen auxiliar generado por script (`build_valoracion_manual_8765_20261127.py`); conserva MDE80 α=0,05 (6.445,24) y queda **subordinado** a §12 (α=0,025): no es canónico ni se cita como fuente.

### 11.1 SHA-256 actual de los históricos revisados

Auditoría **read-only** del 2026-11-28. El hash es el SHA-256 del archivo completo en el momento de la revisión; no se modificó ninguno de estos documentos.

| Documento | SHA-256 actual |
|---|---|
| `reports/backtest/FILTER025_PROFITABILITY.md` | `386dfd4dd59d2a719b5c955f5419a59947cda84bc7ed629e099aade51203b958` |
| `reports/backtest/FORWARD_VALIDATION.md` | `598f432fcc27c4f5f8a686c5c38525a8cd8b837b85bf79fbd566fa15b0caf6dc` |
| `reports/backtest/MANUAL_8765_LIVE_ASSESSMENT.md` | `9d841ac1ec0edb842bda366452086e9879f708d4020b7fc1da2cfb3509ce7cf8` |
| `reports/backtest/MANUAL_8765_LIVE_AUDIT.md` | `1de55f8f130abb15463eec83f2653810b46f3530d614cc1dfb04ad27b5f13d81` |
| `reports/backtest/MANUAL_8765_LIVE_VS_ORIGINAL.md` | `6ec300d70c9af02d35f01b4ad68540eff88a1950b6e05a8222dd6dc78eddf5dd` |
| `reports/backtest/MANUAL_8765_PROFITABILITY_CLOSURE.md` | `34170f1c3c1c89ceb7f2fc3ce2a97adcf9c886477295a4061010744a566a3bfc` |
| `reports/backtest/MANUAL_8765_RENTABILIDAD_ACTUAL.md` | `530887b8d5c1ad4349f9d22128bebb1a7b4c2bae78d790499791d2b1f343fe4d` |
| `docs/FORWARD_ORIGINAL_VS_P1.md` | `db1d6112d6b72f38a451c158df04fafb522184696ef42782743719fec8b37390` |

### 11.2 Hashes embebidos que reproducen

Solo se listan referencias cuyo valor coincide con el SHA-256 actual del artefacto referenciado. Los hashes canónicos se recalcularon con `server.experiments.config_sha256`; el de la original usa el parche 150/12 en memoria.

| Documento origen | Artefacto referenciado | Hash embebido | Tipo |
|---|---|---|---|
| `FORWARD_VALIDATION.md` | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | archivo |
| `FORWARD_VALIDATION.md`; `MANUAL_8765_PROFITABILITY_CLOSURE.md` | `docs/p2_filtro_stop_or_forward.lock.json` | `d1a2c87b1a855d2040347dbc513711302fd3a4d667ffeb24ca4ae4861719fb01` | archivo |
| `FORWARD_VALIDATION.md`; `MANUAL_8765_LIVE_ASSESSMENT.md`; `MANUAL_8765_LIVE_AUDIT.md`; `MANUAL_8765_LIVE_VS_ORIGINAL.md`; `MANUAL_8765_PROFITABILITY_CLOSURE.md`; `MANUAL_8765_RENTABILIDAD_ACTUAL.md` | `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | archivo |
| `FORWARD_VALIDATION.md`; `MANUAL_8765_LIVE_ASSESSMENT.md`; `MANUAL_8765_LIVE_AUDIT.md`; `MANUAL_8765_PROFITABILITY_CLOSURE.md`; `MANUAL_8765_RENTABILIDAD_ACTUAL.md` | `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | archivo |
| `FORWARD_VALIDATION.md` | `profiles/p2_freq/config.json` | `ab161d6e53aa9825886596d597e65ee796bd6157b738f046bdc32a50f3f9aefb` | archivo |
| `FORWARD_VALIDATION.md`; `MANUAL_8765_PROFITABILITY_CLOSURE.md`; `MANUAL_8765_RENTABILIDAD_ACTUAL.md` | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | archivo |
| `MANUAL_8765_LIVE_ASSESSMENT.md`; `FORWARD_ORIGINAL_VS_P1.md` | `profiles/p1_forward_control/config.json` | `8058b7d7002de547a535a349dbe7f3557e4aaea1e92d392b064dd51b0b8b624b` | archivo |
| `MANUAL_8765_LIVE_ASSESSMENT.md` | `profiles/p1_forward_filter025/config.json` | `9bdde4dbc58d980419399e10c07b851765a66102cb52c0c4af727bfb0cecb27c` | archivo |
| `MANUAL_8765_PROFITABILITY_CLOSURE.md` | `reports/backtest/_manual_filter025_w1_w6.json` | `193a2bc1ab9885eb55ee988ca082cf51ed2975ca15f6c1421605d379c723aca7` | archivo |
| `MANUAL_8765_PROFITABILITY_CLOSURE.md` | `reports/backtest/filter025_gates.json` | `66cf5ce0dabf1ab0b646a6809f8adee4c991d1f5e4f7211f79cdea0e07f6ee5b` | archivo |
| `MANUAL_8765_PROFITABILITY_CLOSURE.md` | `data/yedbot.db` | `af5bce151fcace45367afa2351ebed9cf89c2fd0ddf75d3439d0f9d7a2a7fd7d` | archivo |
| `MANUAL_8765_LIVE_ASSESSMENT.md`; `FORWARD_ORIGINAL_VS_P1.md` | `profiles/p1_forward_control/config.json` | `5527b32cd54353c52968a47fb84471b7012846cefa06413349bcba7085e7e087` | canónico |
| `MANUAL_8765_LIVE_ASSESSMENT.md` | `profiles/p1_forward_filter025/config.json` | `061f87b8548ab53229e50455e1004bd189c5ef356521d3cf99e084f63b80e32c` | canónico |
| `MANUAL_8765_LIVE_ASSESSMENT.md`; `MANUAL_8765_LIVE_AUDIT.md` | original `5/200/150/12` (parche en memoria) | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` | canónico |
| `MANUAL_8765_RENTABILIDAD_ACTUAL.md` | `data/config.json` | `d3cff10d7842af4ab29c571c1fb8554841dfc128b9454df55eb53933286dcd10` | canónico |

**No incluidos:** `FILTER025_PROFITABILITY.md` no contiene hashes completos de 64 hex. Tampoco reproducen el lock `ad72…` (hoy `26e8…`), `9bf4…` como copia viva (hoy `1b98…`), el canónico vivo `d3cff…` (hoy `479d…`), `9fcc…` (hoy `d615…`), `adfa…` (hoy `10e4…`), `6d4c…` (hoy `7a35…`), `82e8…` (hoy `8827…`), `92ab…` (hoy `6ec3…`), `4cdd…` (hoy `9635…`) ni la DB viva `d99f…` (hoy `4b56…`). `d3cff…` solo se añade como canónico de `data/config.json`, no como canónico de la copia viva.

---

## 12. Consolidación 2026-11-27: valoración manual vs original, ruido y mejoras

**Naturaleza:** consolidación **read-only** desde artefactos persistidos. No se ejecutó backtest, forward, captura ni replay; no se leyó H1; del 8765 solo se consultaron `health`, `status` y el hash de `profiles/live_8765/config.json`; no se escribió config ni DB; no se arrancó, paró ni reinició ningún proceso. Las cifras de §3, §4 y §10 no se reescriben: esta sección las consolida, corrige la retirada de stop 200 y enlaza el JSON reproducible.

**Artefactos de esta consolidación:**

- `reports/autoloop/valoracion_manual_vs_original_20261127.json` — valoración machine-readable, con fórmulas, fuentes, hashes y contraste por sesión.
- `reports/autoloop/build_valoracion_manual_vs_original_20261127.py` — generador determinista; no abre API/DB/H1/CSV, solo lee JSON/MD persistidos.
- `reports/autoloop/IMPROVEMENT_PROPOSALS_20261126.md` — cierre de las 32 variantes y retención de `retr30`.

### 12.1 Configuración, ventana y estado observado

| Elemento | Manual servida por el 8765 | Original establecida |
|---|---|---|
| Perfil | `profiles/live_8765/config.json` · SHA-256 `1b98…f81c` | `profiles/backtest_real/config.json` · SHA-256 `8fd7…df4f`; original canónica 5/200/150/12 con parche 150/12 en memoria |
| Contratos máximos | **8** | **5** |
| Stop máximo | **300 ticks** | **200 ticks** |
| Validez / retesteo | **210 min / 24 ticks** | **150 min / 12 ticks** |
| TP | **2,0 R** | **3,0 R** |
| Entrada | **`or_retracement` 0,382 / `touch`** | **`or_mid` / `close`** |
| Fill | **`signal_price`** (contable) | **`next_open`** (ejecutable) |

**Hash de la config viva frente al lock (recalculado, no copiado).** `sha256(profiles/live_8765/config.json)` = `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; el lock `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json#source_profiles.live.file_sha256` registra exactamente el mismo valor. **Coinciden; no hay desviación del pre-registro.** El lock sigue en `status=pre_registered_not_executed`, con `can_execute=false`, y no se modificó en esta revisión. El forward pre-registrado de 742 sesiones **no está ejecutado**; la comparación siguiente es in-sample.

La comparación justa usa **`next_open`** en ambos brazos. `signal_price` se conserva solo como techo contable. La ventana persistida es **W1–W6, 362 sesiones, 2025-01-10 → 2026-06-30**, capital inicial **25.000 USD**, coste primario **0,62/lado + 1 tick** y estrés **1,24/lado + 2 ticks**. La manual tiene **72 operaciones** y la original **38**; 34 operaciones más no son 34 señales independientes: incluyen 40 señales solo-manual y 6 solo-originales (§3.5).

**Estado observado del 8765 (solo lectura, 2026-11-27):** listener `127.0.0.1:8765`, PID **16016**, `/api/health` = `ok`, `/api/status` = **`stopped`**, modo `paper`; el perfil sigue con SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`. Es decir, **el servicio está arriba pero el bot no está operando**. No se tocó el proceso ni su configuración.

### 12.2 PnL, expectativa, DD, win rate y operaciones

| Métrica (1×, W1–W6) | Original | Manual `next_open` | Manual `signal_price` | Δ manual next − original |
|---|---:|---:|---:|---:|
| **PnL neto (USD)** | **661,44** | **1.481,62** | **4.550,66** | **+820,18** |
| PnL bruto (USD) | 840,00 | 1.744,50 | 4.818,50 | +904,50 |
| Fees (USD) | 178,56 | 262,88 | 267,84 | +84,32 |
| Slippage modelado (USD) | 135,50 | 204,00 | 208,00 | +68,50 |
| Coste total fees + slippage (USD) | 314,06 | 466,88 | 475,84 | +152,82 |
| Coste / neto | 47,48 % | 31,51 % | 10,46 % | −15,97 pp |
| Operaciones | 38 | 72 | 72 | +34 |
| Win rate | 31,58 % | 47,22 % | 47,22 % | +15,64 pp |
| Profit factor | 1,13 | 1,17 | 1,58 | +0,04 |
| **Expectativa (USD/op)** | **17,41** | **20,58** | **63,20** | **+3,17** |
| Avg win / avg loss (USD) | 470,14 / −191,55 | 301,22 / −230,52 | 364,71 / −206,57 | −168,92 / −38,97 |
| **Máx. drawdown (USD)** | **1.967,82** | **2.054,46** | **1.330,82** | **+86,64 (peor)** |
| Máx. drawdown (%) | 7,141 % | 7,784 % | 4,799 % | +0,643 pp |
| RDD (neto/DD) | 0,3361 | 0,7212 | 3,4194 | +0,3851 |
| Total R | 4,98 | 11,00 | 22,17 | +6,02 |
| Contratos (suma) | 144 | 212 | 216 | +68 |
| Turnover nocional (USD) | 14.482.932,00 | 21.079.227,50 | 21.463.016,50 | +6.596.295,50 |
| Riesgo medio / suma (USD) | 212,29 / 8.066,96 | 241,61 / 17.396,24 | 207,75 / 14.958,24 | +29,32 / +9.329,28 |

**Fuente y ventana:** `reports/autoloop/live_manual_vs_original_20261126.json#aggregate` (`original`, `manual_next_open`, `manual_live`), W1–W6, 2025-01-10 → 2026-06-30, 362 sesiones; costes del harness (0,62/lado + 1 tick). `manual_live` usa `signal_price`; `manual_next_open` y `original` usan `next_open`.

**Lectura:** la manual gana **+820,18 USD** y **+3,17 USD/op** con el fill ejecutable, pero su DD es **86,64 USD peor** y el PF casi no cambia. No es una mejora dominante: gana rentabilidad de punto, pierde riesgo. Con `signal_price` gana **+3.889,22** y baja el DD **637,00**, pero ese resultado no es ejecutable.

### 12.3 Coste/slippage y exposición

El slippage modelado **ya está incorporado en el PnL bruto**; no se suma otra vez al neto. El coste total es la suma de comisiones y slippage modelado del harness.

| Coste | Original | Manual `next_open` | Manual `signal_price` |
|---|---:|---:|---:|
| Fees (USD) | 178,56 | 262,88 | 267,84 |
| Slippage modelado (USD) | 135,50 | 204,00 | 208,00 |
| Coste total (USD) | 314,06 | 466,88 | 475,84 |
| Coste por operación (USD) | 8,26 | 6,48 | 6,61 |
| Coste / PnL neto | 47,48 % | 31,51 % | 10,46 % |

La manual paga **más coste absoluto** (+152,82) porque hace 34 operaciones más y mueve 68 contratos más; sin embargo, paga **menos por operación** (−1,78) y **menos en proporción al neto** (−15,97 pp). Ese es un efecto de tamaño/frecuencia, no una prueba de mejor edge.

| Exposición | Original | Manual `next_open` | Δ |
|---|---:|---:|---:|
| Horas en mercado (suma de duraciones) | 44,50 | 100,73 | +56,23 |
| Exposición sobre 2.353 h de sesión | 1,8912 % | 4,2811 % | +2,3899 pp |
| Contract-hours | 127,8833 | 211,4833 | +83,60 |
| Exposición media por entrada (USD) | 190.564,32 | 146.381,98 | −44.182,34 |
| Exposición máxima por entrada (USD) | 305.597,50 | 402.348,00 | +96.750,50 |
| Duración media (s) | 4.215,8 | 5.036,7 | +820,9 |

La manual está **2,26× más tiempo** en mercado y mueve **1,65× más contract-hours**, pero su exposición media por entrada es menor porque reparte tamaño en más operaciones. No es una mejora de calidad por operación.

### 12.4 IS/OOS: la ventaja se concentra dentro de muestra

| Régimen | Original | Manual `next_open` |
|---|---:|---:|
| IS W1–W4: ops / neto / PF | 25 / **2.556,88** / 1,92 | 55 / **2.149,62** / 1,33 |
| OOS W5–W6: ops / neto / PF | 13 / **−1.895,44** / 0,14 | 17 / **−668,00** / 0,71 |
| OOS DD (USD) | 1.967,82 | 983,04 |

**Fuente y ventana:** `live_manual_vs_original_20261126.json#windows` (W1–W6) para IS/OOS neto, ops y PF; `improvement_proposals_20261126.json#phase_1x.variants.{original_next_open,live_next_open}.is_oos.oos.dd` para los DD OOS (1.967,82 / 983,04).

La manual **pierde menos** en OOS que la original (**+1.227,44** de delta OOS), pero **ambas pierden**. No hay evidencia de una ventaja fuera de muestra: la ganancia agregada se apoya en W4 y en el bloque IS; W5 y W6 son negativas.

### 12.5 MDE: la diferencia queda dentro del ruido

Fuente: `reports/autoloop/power_forward_3brazos_20261126.json#contrasts.L_minus_C`; bootstrap clásico de R2-S en `logs/current_next_open_significance_20261126.json`.

| Concepto | Valor |
|---|---:|
| Δ manual `next_open` − original | **+820,18 USD** |
| Media del delta por sesión | +2,265691 USD |
| SD del delta por sesión | **120,915272 USD** |
| N80 para detectar ese delta | **27.071,7 sesiones** (109,5 años a 247,3/año) |
| MDE80 a 742 sesiones | **10.154,53 USD** |
| Δ / MDE80 a 742 | **8,08 %** |
| IC95 % del delta (power) | **[−3.695,94; +5.247,44]** |
| p one-sided (power) | **0,3644** |
| IC95 % R2-S | **[−1.865,60; +3.018,68]** |
| p two-sided R2-S | **0,501** |

**La ventana de 362 sesiones no basta para separar +820,18 del ruido.** A 742 sesiones el MDE80 (**10.154,53**) es **12,38×** el delta y el N80 es **27.071,7** (α=0,025 bilateral; L−C). En el contraste P1−C el MDE80 a 742 es **4.953,93** y el N80 **2.447,2**; L−P1 queda descriptivo a α=0,05. Los dos bootstrap coinciden en la dirección: **el IC95 % incluye cero**. La diferencia **no es atribuible a la configuración** con esta muestra. El N que falta para 80 % de potencia es **27.071,7 sesiones** en L−C y **2.447,2** en P1−C; el forward de 742 **no está ejecutado**.

### 12.6 Conclusión inequívoca

> **No: la manual no mejora a la original de forma demostrable.**

- **Punto:** con `next_open`, +820,18 USD, +3,17 USD/op, +15,64 pp de win rate y PF 1,17 vs 1,13. **Pero** el DD es +86,64 peor y el delta está dentro del ruido (MDE80 a 742 10.154,53; p 0,3644 / 0,501; N80 27.071,7; α=0,025 bilateral).
- **Confianza:** ninguna evidencia de superioridad; el IC95 % incluye cero. No se puede afirmar “la manual es mejor”, “tiene edge forward” ni “el +4.550,66 es real”. Tampoco se puede afirmar que sea inferior: la conclusión es **no demostrada**, no “peor”.
- **`signal_price`:** +4.550,66 y DD 1.330,82 son el **techo contable**; 3.069,04 de los 3.889,22 del delta aparente son fill. No es una mejora de estrategia.
- **OOS:** la manual pierde menos que la original, pero sigue perdiendo (−668,00 vs −1.895,44). No hay ventaja fuera de muestra.
- **Decisión:** **NO PROMOVER**; mantener paper; no tocar el 8765 ni abrir H1.

**Actualización 2026-11-27 — validación bootstrap.** La conclusión anterior se mantiene y se refuerza: la evidencia disponible **no permite afirmar que la config manual sea más rentable que la original**. La validación sintética (`BOOTSTRAP_SYNTHETIC_COVERAGE_POWER_20261127.md`) muestra que el bootstrap iid solo tiene cobertura nominal bajo iid; con AR(1) o bloques subcubre, y el estacionario L=5/L=10 no alcanza la cobertura nominal. A 43–48 operaciones, el L=5 ya subcubre incluso bajo iid. Por tanto, los p centrados 0,0450/0,0468 y cualquier IC estacionario L=5 de esos brazos son **sensibilidades nominales, no evidencia robusta**. No cambian el veredicto ni el orden de §12.8: `retr30` sigue siendo la primera **validación**, no una adopción, y **ninguna recomendación se apoya en esos p/IC**.

### 12.7 Qué se puede y qué no se puede afirmar

| Se puede afirmar | No se puede afirmar |
|---|---|
| La manual tiene más win rate y menor coste/neto que la original en W1–W6. | Que la manual sea superior: el delta no supera el MDE y el IC95 % cruza cero. |
| La manual pierde menos en OOS que la original. | Que la ventaja sea forward o estable: W5/W6 siguen negativas y el OOS es corto. |
| El fill `signal_price` explica la mayor parte del +3.889,22 aparente. | Que el +4.550,66 o el +4.883,88 del panel sean ejecutables. |
| La manual asume más exposición y más DD absoluto. | Que el DD sea mejor o que el sizing 8/300 sea una mejora de edge. |
| `retr30` es la única variante de 32 con OOS ≥ +500 y DD<2.000. | Que `retr30` esté demostrada: p=0,1396, IC95 % incluye cero y OOS de 12 ops; no hay MDE/N80 a α=0,025 persistido para `retr30`. |

### 12.8 Mejoras priorizadas por rentabilidad esperada / riesgo

**Regla y criterio de orden.** Solo se listan **hipótesis de mejora (H1–H3)** con evidencia persistida; **ninguna se adopta hoy**. El orden es por **efecto esperado sobre el neto 1× de la viva** (H1 +2.809,48 > H2 +1.381,12 > H3 +510,64), no por el número bruto in-sample: una variante con delta 1× mayor pero OOS ≤ 0 o sin coste 2× medido baja de prioridad o se descarta (§12.8.1). Las cifras `signal_price` (+4.550,66 a 1× y +3.954,80 a 2×; `propuestas_rentabilidad_20261126.json#references`) son **techo contable, no ejecutable**, y no entran en el ranking. El veredicto no cambia: **no demostrado**; el N80 a α=0,025 es **27.071,7** sesiones en L−C y **2.447,2** en P1−C (§12.5).

| Posición | Etiqueta | Cambio concreto | Evidencia persistida (puntero y campos) | Efecto esperado | Coste / riesgo explícito | Validación antes de promover |
|---:|---|---|---|---|---|---|
| **1** | **Hipótesis H1** | **`retr30`:** `strategy.or_retracement_pct` 0,382 → **0,30**; el resto de la viva no cambia. | `propuestas_rentabilidad_20261126.json#parameters.rows` fila `next_open_retr30` (campos `net`, `dd`, `oos_net`, `delta_live_net`, `delta_live_dd`, `net_2x`, `dd_2x`, `oos_net_2x`, `bootstrap_live.p_two_sided`): 68 ops, **4.291,10**, PF **1,67**, DD **1.683,42**; OOS **+610,04** (PF 1,44, DD 423,70; 12 ops en `improvement_proposals_20261126.json#phase_1x.variants.next_open_retr30.is_oos.oos.net/trades`; W3 −1.354,60 y W4 +3.585,78 en `improvement_proposals_20261126.json#phase_1x.variants.next_open_retr30.windows[].net`); 2× **3.951,70**, PF 1,60, DD **1.750,84**, OOS 2× +546,58; Δ vs manual **+2.809,48** y **−371,04 DD**; p **0,1396**, IC95 % [−962,15; 6.526,19]. | **+2.809,48 USD** a 1× (**+2.936,96** a 2×) y **−371,04 DD**; única de 32 con OOS ≥ +500 y DD<2.000. | Si se aplica: se acepta selección entre 32 variantes; p=0,1396 e IC95 % incluye cero; OOS de solo 12 ops; W3 −1.354,60 y W4 +3.585,78 (concentración); coste 2× reduce el neto en 339,40 y sube el DD 67,42. | **No promover con esta evidencia**: p=0,1396, IC95 % incluye cero y el OOS es de 12 ops; no hay MDE/N80 a α=0,025 persistido para `retr30`. Pre-registrar el N80 que fije el forward; exigir OOS positivo, DD<2.000 y p<0,05. |
| **2** | **Hipótesis H2** | **`excl_1130_live`:** `risk.entry_exclusion_start` 11:30 y `risk.entry_exclusion_end` 12:30 sobre la viva 8/300; sin otros cambios. | `live_base_bootstrap_20261126.json#regimes.x1.candidates` y `#regimes.x2.candidates`, objeto `id=excl_1130_1230` (campos `stats.trades/net/dd`, `delta_net`, `delta_dd`, `p_two_sided`, `delta_by_window`; W1–W6, 362 sesiones): 44 ops, **+1.381,12** vs la viva a 1× y **+1.577,24** a 2×; DD **811,48/870,46**; p **0,4268/0,3718**; IC95 % incluye cero; 4/6 ventanas positivas, W1/W4 negativas; W5 +399,40/+421,80 y W6 +1.271,62/+1.300,74 (OOS positivo en ambos regímenes). | **+1.381,12 USD** a 1× (**+1.577,24** a 2×) y DD muy inferior; mejora puntual directa sobre la viva. | Si se aplica: se sacrifican 28 operaciones y la mejora depende de W6; p alto e IC cruza cero; 44 ops; no pasa las 32 variantes ni corrección familiar; sin forward. | **No promover**; solo hipótesis. Si se valida: 742 sesiones, `next_open`, 1×/2×, ≥24 ops, 4/6 ventanas y p<0,05; el N80 no está persistido y debe fijarse con la SD observada antes de promover. |
| **3** | **Hipótesis H3** | **P1 reset:** contratos 8→5, stop 300→200, TP 2→3, entrada `or_retracement`/`touch` → `or_mid`/`close`; mantener 210/24 y `next_open`. | `live_manual_vs_original_20261126.json#aggregate.p1_5_200_210_24` (campos `trades/net_pnl/profit_factor/max_drawdown/fees`; 1×) y `#windows[].variants.p1_5_200_210_24` (campos `net_pnl/trades`; OOS W1–W6) y `_delta_x2_p1_5_200_final_20261126.json#aggregate` (campos `trades/net/pf/dd`; 2×): 46 ops, **1.992,26**, PF 1,37, DD **1.947,82**, fees 218,24; vs manual **+510,64** y **−106,64 DD**; vs original +1.330,82 y −20,00; **OOS −1.875,44** (W5+W6, 13 ops); 2× **1.607,02**, PF 1,28, DD **2.044,14**; N80/MDE de `power_forward_3brazos_20261126.json#L_minus_P1` (`delta_total_usd`, `n80_sessions`, `mde_total_usd_at_742`) y `#P1_minus_C`: vs manual **61.752,9** / **9.548,54**; vs original **2.447,2** / **4.953,93**. | **+510,64 USD** y **−106,64 DD** vs manual en la muestra completa; +1.330,82 vs original. | Si se aplica: se acepta una ventaja **in-sample**: OOS −1.875,44; 2× DD 2.044,14 > 2.000; bundle de cinco cambios; 46 ops; W5/W6 negativas. | **No promover**: el OOS ya es negativo. Si se usa como control de riesgo, **2.447,2 sesiones** vs original (o **61.753** vs manual) y OOS positivo; 742 solo detecta >4.953,93/9.548,54. |

**Lectura de la lista:** **H1 (`retr30`)** es la única de las 32 variantes con OOS ≥ +500 y DD<2.000; aun así **no pasa ruido** (p=0,1396; IC95 % incluye cero; sin MDE/N80 a α=0,025 persistido). **H2 (`excl_1130_live`)** suma +1.381,12 a 1×, con OOS positivo (W5+W6) y DD 811,48, pero p=0,4268, IC cruza cero y W1/W4 negativas. **H3 (P1)** suma +510,64 frente a la viva, pero su OOS es −1.875,44 y el DD 2× supera 2.000. Ninguna es una mejora demostrada; las tres quedan como hipótesis, no como adopción. `validity 240` se conserva solo como piloto de cobertura, no como mejora de rentabilidad.

**Corrección de la lista anterior:** la propuesta **stop 200 aislado** de §10.2 queda **retirada**. La ablación 2× de `retr30` mide `S200` en **36 ops, 652,62, PF 1,15, DD 1.515,54, OOS −482,60** (normalizado OOS −670,70); no sostiene el +448,84 de la base 10/300 a 1× ni se traslada a la viva 8/300. Tampoco se proponen `retr25`, `retr35`, `retr30_tp30`, `retr30_risk080`, `tp25/tp30`, `filter025`, `excl_1200`, `smt_off`, límites causales ni time-stops: sus OOS/DD/concentración ya están medidos y no pasan. `excl_1130` se añade solo como hipótesis #2, no como promoción; `tp30` y las variantes con más delta 1× pero sin OOS/2× están en §12.8.1; el resto (`retr30_risk080`, `tp25`, `filter025`, `excl_1200`, `smt_off`, `stop 200`, time-stops) y los pilotos están en §12.8.2. `tp30` queda fuera pese a su +2.036,54 porque su OOS es +1,00 y no tiene 2× (fuente: `propuestas_rentabilidad_20261126.json#parameters.rows`, fila `next_open_tp30`, campo `oos_net`).

#### 12.8.1 Descartadas con más Δ 1× bruto que alguna de H1–H3

El orden **D1–D4** es por **Δ neto 1× bruto decreciente**; las cuatro quedan fuera del ranking de promoción por OOS/2×. La posición D es el orden de descarte, no una posición de promoción. Cada fila cita `propuestas_rentabilidad_20261126.json#parameters.rows`, la fila `name` y los campos `net`, `dd`, `oos_net`, `delta_live_net`, `delta_live_dd`, `net_2x`, `dd_2x` y `bootstrap_live.p_two_sided`.

| Posición | Etiqueta | Variante | Evidencia 1× (fila y campos) | Δ neto 1× | OOS | 2× / DD 2× | Coste / riesgo si se aplica |
|---|---|---|---|---:|---:|---|---|
| **D1** | **Hipótesis descartada** | `retr35` | `propuestas_rentabilidad_20261126.json#parameters.rows` fila `next_open_retr35`: `net` 5.285,00, `dd` 1.385,82, `delta_live_net` +3.803,38, `oos_net` −258,40, `bootstrap_live.p_two_sided` 0,0114 | +3.803,38 | **−258,40** | `net_2x=null` | Si se aplica: se sacrifica la robustez OOS (−258,40) y no hay estrés 2×; el +3.803,38 es in-sample. |
| **D2** | **Hipótesis descartada** | `retr25` | `propuestas_rentabilidad_20261126.json#parameters.rows` fila `next_open_retr25`: `net` 5.216,90, `dd` 1.731,24, `delta_live_net` +3.735,28, `oos_net` −217,04, `bootstrap_live.p_two_sided` 0,1182 | +3.735,28 | **−217,04** | `net_2x=null` | Si se aplica: OOS negativo y sin 2×; se sacrifica la robustez fuera de muestra por +3.735,28 in-sample. |
| **D3** | **Hipótesis descartada** | `retr30_tp30` | `propuestas_rentabilidad_20261126.json#parameters.rows` fila `next_open_retr30_tp30`: `net` 3.926,62, `dd` 2.374,48, `delta_live_net` +2.445,00, `oos_net` +613,54, `bootstrap_live.p_two_sided` 0,2534 | +2.445,00 | +613,54 | `net_2x=null` | Si se aplica: −364,48 de neto y +691,06 de DD frente a H1, sin 2×; se sacrifica riesgo y neto. |
| **D4** | **Hipótesis descartada** | **`tp30`** | `propuestas_rentabilidad_20261126.json#parameters.rows` fila `next_open_tp30`: `net` 3.518,16, `dd` 1.756,52, `delta_live_net` +2.036,54, `oos_net` +1,00, `bootstrap_live.p_two_sided` 0,0998 | **+2.036,54** | **+1,00** | `net_2x=null` | Si se aplica: se sacrifica la evidencia OOS (≈+1,00) por +2.036,54 in-sample; sin 2×. |

**Etiqueta:** D1–D4 son **hipótesis descartadas**, no resultados ni promociones; no se adoptan ni se les asigna N80. `tp30` no entra en H1–H3 pese a superar a H2 (+1.381,12) y H3 (+510,64) en el punto, porque su efecto fuera de muestra es ≈0.

#### 12.8.2 Resto de descartes y pilotos: posición, puntero y coste/riesgo

El orden **D5–D13** es por **Δ neto 1× bruto decreciente**; todas quedan fuera del ranking por pérdida neta, OOS negativo o falta de 2×. La posición D es el orden de descarte, no una posición de promoción. El Δ de las filas D5–D13 es `net` − 1.481,62 (`live_next_open`); para `filter025` se usa el `delta_net` del artefacto. Para `filter025` el puntero es `live_base_bootstrap_20261126.json#regimes.x1.candidates`, objeto `id=live_stop_or_025` (campos `stats.net`, `delta_net`, `p_two_sided`, `delta_by_window`); para el resto, `improvement_proposals_20261126.json#phase_1x.variants.<name>` (campos `aggregate.net`, `aggregate.dd`, `is_oos.oos.net/trades`).

| Posición | Etiqueta | Variante | Evidencia (puntero/campos) | Δ neto 1× vs viva | OOS | Coste / riesgo si se aplica |
|---|---|---|---|---:|---:|---|
| **D5** | **Hipótesis descartada** | `retr30_risk080` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_retr30_risk080`: `aggregate.net` 2.914,46, `aggregate.dd` 1.090,00, `is_oos.oos.net` −91,04 | +1.432,84 | −91,04 | Si se aplica: se pierden 1.376,64 de neto frente a H1 y se gana 593,42 de DD menos; OOS negativo y sin 2×. |
| **D6** | **Hipótesis descartada** | `tp25` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_tp25`: `aggregate.net` 2.491,90, `aggregate.dd` 1.787,56, `is_oos.oos.net` −215,50 | +1.010,28 | −215,50 | Si se aplica: OOS negativo y menos neto que H1/H2; sin 2×. |
| **D7** | **Hipótesis descartada** | `filter025` | `live_base_bootstrap_20261126.json#regimes.x1.candidates` id `live_stop_or_025`: `stats.net` 1.853,58, `delta_net` +371,96, `p_two_sided` 0,8350, `delta_by_window.W5/W6` +236,82/−250,48 | +371,96 | −13,66 (W5+W6) | Si se aplica: p 0,8350, solo 3/6 ventanas positivas; OOS −13,66; sin 2× ni forward. |
| **D8** | **Hipótesis descartada** | `timestop120` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_timestop120`: `aggregate.net` 1.208,62, `aggregate.dd` 1.754,44, `is_oos.oos.net` −668,00 | −273,00 | −668,00 | Si se aplica: pierde neto y OOS; sin 2×. |
| **D9** | **Hipótesis descartada** | `excl_1200` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_excl_1200_1400`: `aggregate.net` 942,72, `aggregate.dd` 1.863,04, `is_oos.oos.net` −413,56 | −538,90 | −413,56 | Si se aplica: pierde neto y OOS; la exclusión horaria no replica en la viva. |
| **D10** | **Hipótesis descartada** | `stop200` | `ablacion_p1_2x_20261126_analisis.json#cells.S200.aggregate` (`trades` 36, `net` 652,62, `dd` 1.515,54) y `#cells.S200.oos.actual_net` −482,60 | −829,00 | −482,60 | Si se aplica: pierde neto y OOS; no sostiene el +448,84 de la base 10/300. |
| **D11** | **Hipótesis descartada** | `timestop30` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_timestop30`: `aggregate.net` 566,12, `aggregate.dd` 1.440,16, `is_oos.oos.net` +356,76 | −915,50 | +356,76 | Si se aplica: es el único del grupo con OOS positivo, pero pierde 915,50 de neto; no es mejora de rentabilidad. |
| **D12** | **Hipótesis descartada** | `timestop60` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_timestop60`: `aggregate.net` 415,62, `aggregate.dd` 1.778,16, `is_oos.oos.net` −539,00 | −1.066,00 | −539,00 | Si se aplica: pierde neto y OOS. |
| **D13** | **Hipótesis descartada** | `smt_off` | `improvement_proposals_20261126.json#phase_1x.variants.next_open_smt_off`: `aggregate.net` 258,66, `aggregate.dd` 3.092,26, `is_oos.oos.net` −851,66 | −1.222,96 | −851,66 | Si se aplica: pierde neto y OOS, y el DD sube a 3.092,26; sin 2×. |

**Etiqueta:** D5–D13 son **hipótesis descartadas**; no se adoptan y no reciben N80. `límites causales` se menciona en §10.7.3 pero no tiene artefacto persistido en §12.8; no se lista como entrada para no inventar cifras.

**Pilotos de mecanismo (hipótesis no promovibles, fuera del ranking):**

| Posición | Etiqueta | Variante | Evidencia (puntero/campos) | Efecto medido | Coste / riesgo si se aplica |
|---|---|---|---|---|---|
| **V1** | **Hipótesis piloto** | `validity 240` | `continuous_scorecard.json#results.setup_validity_240`: `net` 1.695,96, `max_drawdown` 1.583,44, `w4_net` 2.034,12, `ex_w4` −338,16, `gates.P2_concentration=false`, `promotion=false` | +1.034,52 vs original, no vs viva | Si se aplica: W4 = 119,9 % del neto y ex-W4 −338,16; W5/W6 negativas; P2 de concentración falla; no medido en la viva. |
| **B1** | **Hipótesis piloto** | `be_1r` | `partial_exit_1r_full.json#arms.be_1r.total`: 14 ops, 3.163,38 vs `#arms.filter.total.net_profit` 3.026,88; `#comparison.be_1r.winners_cut=2`, `winner_pnl_lost=833,00`, `cashflow_dd_delta=−630,32` | +136,50 en cohorte filtrado | Si se aplica: corta 2 ganadores y pierde 833,00 de su PnL; solo 14 ops; no medido en la viva ni en H3; sin OOS/2×. |

### 12.9 Verificación, trazabilidad y límites

- **Fuentes principales y SHA-256:** `improvement_proposals_20261126.json` `2e2d5424…aea75f`; `power_forward_3brazos_20261126.json` `65461fc2…f4602`; `live_manual_vs_original_20261126.json` `41012333…efa340`; `live_vs_original_final_20261126.json` `2823cda4…f83e88`; `propuestas_rentabilidad_20261126.json` `6d845662…4bf7`; `IMPROVEMENT_PROPOSALS_20261126.md` `a7620e6e…e60f1`; `ablacion_p1_2x_20261126_analisis.json` `00d94480…537b`; `logs/current_next_open_20261126.json` `279187eb…2cba6`; `logs/current_vs_original_20261126.json` `0b5c96be…b852`.
- **Perfiles:** viva `1b981d24…f81c`; original físico `8fd7cfa2…df4f`. El original canónico aplica el parche 150/12 en memoria; no se edita el fichero.
- **JSON/runner:** `valoracion_manual_vs_original_20261127.json` y `build_valoracion_manual_vs_original_20261127.py`; `python reports/autoloop/build_valoracion_manual_vs_original_20261127.py --check` debe devolver `OK`.
- **Sidecars:** se regeneran con `sha256sum` para el JSON, el runner, este documento, el pre-registro, su lock y el JSON de valoración; se verifica con `sha256sum -c` en cada directorio.
- **Pre-registro:** se añade solo un apéndice de enlace en `docs/FORWARD_EXCLUSIONES_LIVE_20261127.md`; el lock actualiza únicamente `protocol_sha256`. **`status=pre_registered_not_executed`, `can_execute=false`, `binding_arm=T1_x1`, `operational_target=null` y `verdict=NO_FORWARD` no cambian.** T1 1× sigue con Δ −538,90, SD 81,360994, N90 31.386 y MDE80@742 6.209,01; T2 1× sigue **provisional** (Δ +1.381,12, SD 92,359768, N80 4.600, N90 6.158, MDE80@742 7.048,37).
- **Estado del 8765:** `/api/health` `ok`; `/api/status` **`stopped`**, modo paper; PID 16016; perfil sin cambios. No se escribió config ni DB, no se reinició y no se lanzó backtest/forward/captura/replay. H1 no se leyó.
- **Límite principal:** la muestra es in-sample y pequeña (72/38 ops; 17/13 OOS). `retr30` tiene 12 ops OOS y 32 variantes probadas; su p no está corregido por familia. Cualquier promoción exige forward pre-registrado, no otra pasada sobre W1–W6.
