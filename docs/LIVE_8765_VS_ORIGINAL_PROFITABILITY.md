> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md`.  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Valoración de rentabilidad: config viva del 8765 vs original canónica

**Fecha:** 2026-11-26  
**Modo:** estrictamente read-only. No se ejecutó ningún backtest, replay, captura ni forward; no se modificó la config viva, `data/config.json`, la DB, el proceso del 8765 ni el holdout H1.  
**Alcance de la comparación:** W1–W6, 362 sesiones, `2025-01-10 09:00` → `2026-06-30 15:59` ET, dataset `data/bars.csv` (`sha256 1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`). Fuente del alcance: `[L1] scope` y `[F] harness`.

> **Resultado en una frase:** en el punto estimado, la config viva gana en neto a la original en los dos regímenes de coste y con los dos supuestos de fill; pero la ventaja con el fill comparable es modesta (+820,18 USD a 1×; +667,36 USD a 2×), no es estadísticamente concluyente y va acompañada de peor drawdown. No hay evidencia para promoverla.

> **Nota de neto:** el `stats` operativo del runtime continuo es **4.883,88 USD**; no es la cifra de la comparación. La comparación paired y homogénea usa **4.550,66 USD**; el puente exacto está en §3.3.

---

## 1. Hallazgo principal de vigencia: la config viva no es la que dicen los artefactos antiguos

La configuración efectivamente cargada por el 8765 el 2026-11-26 es:

- `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**.
- `risk.max_contracts=8`, `risk.max_sl_ticks=300`, `strategy.setup_validity_minutes=210`, `strategy.retest_tolerance_ticks=24`.
- `strategy.tp_rr=2.0`, `entry_reference=or_retracement`, `entry_trigger=touch`.
- `execution.fill_model=signal_price`.
- `mode=paper`, `live.live_enabled=false`.

La consulta read-only a `GET http://127.0.0.1:8765/api/config` devolvió los mismos valores económicos; la evidencia previa `[EVID]` registra `api_config_matches_file=true`. El hash del JSON servido por la API no es el hash del fichero porque la API serializa un subconjunto de campos, no porque haya una config distinta.

### 1.1. Diferencia con los artefactos anteriores

Varios artefactos de la foto del 2026-11-25 describen la viva como `10/300`, TP 3, `or_mid`/`close`, `next_open`, e incluso afirman que `profiles/live_8765/config.json` y `data/config.json` eran idénticos:

- `reports/backtest/8765_state_config_check.json` → `configs.identical=true`, `max_contracts=10`.
- `reports/backtest/8765_live_config_check_20261125.json` → `effective_settings.max_contracts=10`.
- `reports/backtest/config_diff_8765_vs_original.json` → `definition.live` dice “byte-identical” y `hashes.live_8765=9bf4…`.

Eso **ya no es cierto**. El diff concreto entre lo que declaraban esos artefactos y la viva actual es:

| Clave | Artefactos antiguos (`9bf4…`, 2026-11-25) | Viva actual (`1b98…`, 2026-11-26) |
|---|---:|---:|
| `risk.max_contracts` | 10 | **8** |
| `risk.max_sl_ticks` | 300 | 300 (sin cambio) |
| `strategy.setup_validity_minutes` | 210 | 210 (sin cambio) |
| `strategy.retest_tolerance_ticks` | 24 | 24 (sin cambio) |
| `strategy.tp_rr` | 3,0 | **2,0** |
| `strategy.entry_reference` | `or_mid` | **`or_retracement`** |
| `strategy.entry_trigger` | `close` | **`touch`** |
| `execution.fill_model` | `next_open` | **`signal_price`** |

La base de las columnas de TP y fill es que `[CONFIGDIFF]` declara la viva antigua **byte-idéntica** a `data/config.json` (`9bf4…`), y ese fichero contiene `tp_rr=3.0`, `entry_reference=or_mid`, `entry_trigger=close` y `fill_model=next_open`. Los tres artefactos antiguos coinciden en `10/300/210/24`; el resto se lee de la base idéntica.

**Consecuencia:** cualquier tabla antigua que use “la manual 10/300” o que llame “viva” a `data/config.json` no describe al 8765 actual. `data/config.json` conserva el hash `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` y sigue siendo la base histórica `10/300/210/24`, TP 3, `or_mid`/`close`, `next_open`; **no es la config viva ni la original canónica**.

### 1.2. El 8765 atiende, pero el motor está detenido

La consulta read-only a `GET /api/status` devolvió HTTP 200 con `mode=paper`, `status=stopped` y sesión `2026-06-30`. El evento de parada está en `[DB] events` (id 1456): `Fin de los datos disponibles; motor detenido`. La lista `events` de `/api/status` termina en el id 1426 y no incluye ese último evento de la DB; no se usa para fechar la parada. Por tanto:

- el **servidor HTTP** sigue escuchando y sirviendo la config;
- el **motor de replay** no está corriendo en este momento;
- la config cargada es la viva; el SHA-256 de bytes de su fichero es `1b98…` (§1.3).

El motor terminó por **fin de datos**, no por un cambio de config: `[DB] kv['engine_state'].status=stopped`, `position=null`, último `exit_ts` 2026-06-17 18:57Z. `[DB] kv['experiment.paper'].config_sha256 = 479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` es el hash canónico del objeto de trading (`sha256-canonical-config-v1`), **no** el SHA-256 del fichero `profiles/live_8765/config.json` (`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`); §1.3 detalla ambos. El valor canónico calculado desde la config viva es el mismo que el registrado; eso acredita los mismos parámetros de trading/riesgo, mientras que `feed`, `live` y `mode` se verifican aparte con `/api/config`/`[EVID]`. El `stats` actual (72 ops, 4.883,88, DD 1.330,82) es el neto continuo; se reconcilia con el 4.550,66 paired en §3.3.

No se arrancó, paró ni reinició el proceso.

### 1.3. Los dos hashes de configuración no son el mismo

Hay dos valores distintos, con rutas y objetos distintos:

| Identificador | Valor completo | Qué cubre | Obtención |
|---|---|---|---|
| SHA-256 de `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Bytes exactos del fichero: formato, orden, espacios, `feed`, `live`, `mode` | `hashlib.sha256(Path("profiles/live_8765/config.json").read_bytes()).hexdigest()` |
| `[DB] kv['experiment.paper'].config_sha256` | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` | Objeto `Settings` canónico: `model_dump(mode="json")` sin `feed`, `live` ni `mode`; JSON ordenado, separadores `,`/`:`, UTF-8 | `server.experiments.config_sha256(Settings.model_validate(json.loads(Path("profiles/live_8765/config.json").read_text())))` |

- `config_sha256(settings)` = `settings_sha256(canonical_config(settings))` (`server/experiments.py`); `settings_sha256` usa `_canonical_json` = `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")` y SHA-256 (`server/confirmatory.py`); el algoritmo registrado es `sha256-canonical-config-v1`.
- El JSON canónico de la viva mide **1.487 bytes**; sus claves de primer nivel son `instrument`, `reference_symbol`, `comparison_symbol`, `orb`, `smt`, `strategy`, `risk`, `execution` (8; no están `feed`, `live`, `mode`).
- El valor de la DB se lee con `json.loads(sqlite3.connect("file:profiles/live_8765/yedbot.db?mode=ro", uri=True).execute("select value from kv where key='experiment.paper'").fetchone()[0])["config_sha256"]`; devuelve `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`.
- El valor `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` calculado desde la config viva es el mismo que el registrado por el runtime. Eso acredita los mismos parámetros de trading/riesgo; **no** acredita que el fichero fuera byte-idéntico, porque el hash canónico excluye `feed`, `live`, `mode` y el formato.
- **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` no es el SHA-256 de `profiles/live_8765/config.json`; ese es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.** Son hashes de objetos distintos y no se intercambian.
- Las abreviaturas `9bf4…`, `1b98…`, `8fd7…` y `87b8…` de las tablas de §1.1/§2 son referencias a los valores completos de §1.3/§7.1; no son hashes adicionales.

---

## 2. Las dos configuraciones que se comparan

| Parámetro | Viva del 8765 | Original canónica |
|---|---|---|
| Contratos máximos | **8** | **5** |
| Stop máximo | **300 ticks** | **200 ticks** |
| Validez del setup | **210 min** | **150 min** |
| Tolerancia de retest | **24 ticks** | **12 ticks** |
| TP | **2,0 R** | **3,0 R** |
| Entrada | **`or_retracement` + `touch`** | **`or_mid` + `close`** |
| Fill | **`signal_price`** | **`next_open`** |
| Modo | `paper`, `live_enabled=false` | perfil de backtest; sin live |
| Hash / referencia | `1b981d…` | `8fd7cfa2…` + parche canónico `150/12`; canónico efectivo `87b8b9f1…` |

La original se reconstruye desde `profiles/backtest_real/config.json` (`sha256 8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`) y el parche canónico de frecuencia `setup_validity_minutes=150`, `retest_tolerance_ticks=12`; el hash canónico efectivo registrado es `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`. Fuente: `[F] config.original` y `[CONFIGDIFF] hashes.original_trading_canonical`. El bloque “live” de `[CONFIGDIFF]` está obsoleto y no se usa.

### 2.1. Por qué hay dos filas para la viva

La viva se sirve con `signal_price`, mientras que la original usa `next_open`. Para separar estrategia de supuesto de ejecución, el artefacto `[L1]` contiene:

- `manual_live`: la viva tal como se sirve (`signal_price`);
- `manual_next_open`: exactamente la misma config, solo cambiando el fill a `next_open`.

La fila comparable con la original es **`manual_next_open`**. La fila `signal_price` reproduce el supuesto de fill del 8765 bajo el mismo harness paired; **no es la foto del runtime continuo** (esa es 4.883,88, §3.3). No es una comparación limpia frente a la original: el fill aporta **+3.069,04 USD** de neto y **−723,64 USD** de DD frente a `next_open` a 1×. Fuente: `[CIERRE] §3.4` y `[L1] aggregate.manual_live` vs `aggregate.manual_next_open`.

### 2.2. Costes y datos

- Coste base 1×: comisión **0,62/lado** y slippage **1 tick**.
- Estrés 2×: comisión **1,24/lado** y slippage **2 ticks**.
- Capital inicial: **25.000 USD**; riesgo configurado **1 %/operación**.
- Dataset y ventanas idénticos en los brazos comparados; `holdout_used=false`.
- Fuente: `[F] harness.costs`, `[L1] scope`, `[X2]` y `[F] harness`.

No se ejecutó ninguna simulación nueva para este documento.

---

## 3. Comparación lado a lado

### 3.1. Coste 1× (comisión 0,62/lado, slippage 1 tick)

| Brazo | Fill | Ops | Neto USD | PF | Expectancy USD/op | DD USD | DD en R | Win rate | Fees USD | Fuente |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|
| Original `5/200/150/12`, TP 3, `or_mid`/`close` | `next_open` | 38 | **661,44** | **1,13** | **17,41** | **1.967,82** | **sin evidencia** | **31,58 %** | **178,56** | `[L1] aggregate.original` |
| Viva `8/300/210/24`, TP 2, `or_retracement`/`touch` | `signal_price` | 72 | **4.550,66** | **1,58** | **63,20** | **1.330,82** | **sin evidencia** | **47,22 %** | **267,84** | `[L1] aggregate.manual_live` |
| Viva, mismo fill comparable | `next_open` | 72 | **1.481,62** | **1,17** | **20,58** | **2.054,46** | **sin evidencia** | **47,22 %** | **262,88** | `[L1] aggregate.manual_next_open` |

Notas de la tabla:

- Todos los campos de cada fila salen del objeto `aggregate.<brazo>` del fichero citado; `net_pnl` es el nombre exacto del campo 1×.
- **DD en R: sin evidencia.** No existe `max_drawdown_r` en `[L1]`, `[X2]` ni `[F]`. No se deriva del campo `rdd`: `rdd` es neto/DD en USD, no un drawdown en R. Tampoco se usa `dd_r` de `reports/backtest/filter025_gates.json`, porque pertenece a otra comparación histórica (`10/300` frente al filtro 0,25), no a estos brazos.
- La fila `signal_price` cumple el gate de DD, pero **no es comparable**: cambia el fill respecto a la original. La fila `next_open` es la que se usa para el veredicto de estrategia.

> Las dos filas de la viva son **control paired** (`[L1] aggregate.manual_live` y `manual_next_open`), no el `stats` continuo del runtime. Este último es 4.883,88 y se reconcilia en §3.3.

### 3.2. Coste 2× (comisión 1,24/lado, slippage 2 ticks)

| Brazo | Fill | Ops | Neto USD | PF | Expectancy USD/op | DD USD | DD en R | Win rate | Fees USD | Fuente |
|---|---|---:|---:|---:|---:|---:|---|---:|---|---|
| Original `5/200/150/12` | `next_open` | 38 | **347,38** | **1,07** | **9,14** | **2.064,14** | **sin evidencia** | **31,58 %** | **sin evidencia** | `[X2] aggregate.original` |
| Viva `8/300/210/24` | `signal_price` | 72 | **3.954,80** | **1,49** | **54,93** | **1.371,14** | **sin evidencia** | **47,22 %** | **sin evidencia** | `[X2] aggregate.live_signal_price` |
| Viva, mismo fill comparable | `next_open` | 72 | **1.014,74** | **1,11** | **14,09** | **2.284,92** | **sin evidencia** | **47,22 %** | **sin evidencia** | `[X2] aggregate.live_next_open` |

Notas:

- `[X2]` usa los campos `net`, `pf`, `dd`, `expectancy` y `win_rate`; no usa `net_pnl`/`max_drawdown`.
- **Fees 2×: sin evidencia.** El artefacto `[X2]` no guarda fees. No se estiman ni se prorratean desde 1×.
- **DD en R: sin evidencia** por la misma razón que en 1×.
- El stress 2× reduce el neto de todos los brazos. Impacto 1×→2×: original **−314,06**, viva `signal_price` **−595,86**, viva `next_open` **−466,88**. Fuente: `[F] cost_impact_x1_to_x2`.

> Las filas 2× son **control paired**; no existe un runtime continuo 2×. El 4.883,88 es solo 1× y se reconcilia en §3.3.

### 3.3. Reconciliación del neto del runtime: 4.550,66 vs 4.883,88

**Respuesta corta.** Para la comparación con la original, el número autoritativo es **4.550,66 USD**. El **4.883,88 USD** es el neto operativo del runtime continuo y es correcto como ledger, pero **no es comparable** con la original ni con el 2×. No es un artefacto stale ni una foto parcial: es una corrida distinta con otra secuencia de equity. La diferencia es **+333,22 USD** y se reconstruye al céntimo: **22 contratos extra (+362,50 bruto, +27,28 fees, +335,22 neto)** y **2 fills de un tick (−2,00 neto)**; 48 trades son idénticos.

**Cobertura y fuentes.**

| Fuente | Ruta | Generado / estado | Ops | Neto | Bruto | Fees | Contratos | DD | PF | Expectancy |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control paired 1× (`[CUR]`; `[L1]` lo copia) | `logs/current_vs_original_20261126.json`; `reports/autoloop/live_manual_vs_original_20261126.json` | `[CUR]` 2026-11-26T00:49:55Z; `[L1]` 01:25:13Z | 72 | **4.550,66** | 4.818,50 | 267,84 | 216 | 1.330,82 | 1,58 | 63,20 |
| Runtime continuo (`[DB]`) | `profiles/live_8765/yedbot.db` (read-only) | 72 trades; último exit 2026-06-17 18:57Z; sesión 2026-06-30; evento de parada 2026-11-26 06:24:22Z | 72 | **4.883,88** | 5.179,00 | 295,12 | 238 | 1.330,82 | 1,55 | 67,83 |

**Campos de la tabla.** En el control, `Ops`, `Neto`, `Fees`, `DD`, `PF` y `Expectancy` salen de `[CUR] aggregate.current.stats`; `Bruto` es `net + fees` (4.550,66 + 267,84 = 4.818,50), no el campo `gross_profit` (12.400,26, que es la suma de PnL neto de los ganadores). En la DB, `Ops` es `count(trades)` y `Neto`, `Bruto`, `Fees` y `Contratos` son `sum(pnl)`, `sum(gross_pnl)`, `sum(fees)` y `sum(qty)`; `PF` y `Expectancy` son aritmética sobre esos trades (`13.764,86 / 8.880,98 = 1,55`; `4.883,88 / 72 = 67,83`) y `DD` es el de la equity (`[DB] equity` y `/api/status`). Los contratos del control son `fees / 1,24 = 216`; la equity curve del control está en `[CUR] aggregate.current.stats.equity_curve` (73 puntos).

- Ambos conjuntos tienen **72 trades cerrados**, el mismo rango `2025-01-15 → 2026-06-17`, y **72/72 exits emparejados 1:1 por `exit_ts`**. `[CUR]` no expone `signal_id`, pero la secuencia de 72 exits coincide con la DB; los PnL de control se derivan de `[CUR]` y difieren en 24 trades, como se detalla abajo. Los `signal_id` completos están en `[DB]`. No hay trades posteriores, duplicados ni una posición abierta: `[DB] kv['engine_state'].position=null` y el último `exit_ts` es el del último trade. El `stopped` es fin de datos, no un corte de la serie.
- Ambos son **neto cerrado**, no equity: la equity final del runtime es `25.000 + 4.883,88 = 29.883,88`; la curva acumulada del control termina en `25.000 + 4.550,66 = 29.550,66`.
- `[L1]` **no es un snapshot del runtime**: su bloque `live_state` es una foto de API de 12 trades (1.902,18) y no se usa; su `aggregate.manual_live` es una re-simulación completa de 72 trades. Se generó a las 01:25Z, antes de que el runtime terminara (a las 03:45Z la API iba por 48 trades; el probe read-only de la DB a las 03:56Z veía 50). No es stale: es otra corrida.
- `[DB] kv['experiment.paper'].config_sha256 = 479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` es el hash canónico del objeto de trading (`sha256-canonical-config-v1`), **no** el SHA-256 de `profiles/live_8765/config.json` (`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`); §1.3 detalla ambos. El valor canónico calculado desde la config viva es el mismo que el registrado; eso acredita los mismos parámetros de trading/riesgo, mientras que `feed`, `live` y `mode` se verifican aparte. La config actual **sí** produjo las 72 cifras en la parte cubierta por el hash; el motor detenido no es un cambio de config.

**Por qué difieren: reset por ventana vs equity continua.**

`reports/backtest/_manual_common.py::run_windows` ejecuta cada ventana W1–W6 en un proceso separado; `server/backtest.py::_simulate` inicializa `equity = settings.risk.initial_capital` (25.000) en cada llamada. Por eso el control reinicia el capital en cada ventana; la curva de `[CUR]` acumula los PnL de esas ventanas simuladas con 25.000 de sizing, no es una cuenta única compuesta. El runtime del 8765 es **una sola** `_simulate` continua: arrastra la equity de W1 a W2 y compone el tamaño. La firma es exacta: en W1 no hay ninguna diferencia de contratos (solo los dos ticks); el primer `+1 contrato` aparece el **2025-05-28**, ya en W2, después de que el runtime arrastrara el resultado de W1 (1.484,16 neto; el control reinicia en 25.000). Es el mismo mecanismo documentado en `reports/backtest/RUNTIME_VS_CONTROL_RECONCILIATION.md`, aunque aquel artefacto usaba otra config (`10/300`) y otros totales.

**Puente exacto.**

| Concepto | Ops | Δ bruto | Δ fees | Δ neto |
|---|---:|---:|---:|---:|
| Operaciones con +1 contrato | 22 | +362,50 | +27,28 | **+335,22** |
| Operaciones con 1 tick de diferencia | 2 | −2,00 | 0,00 | **−2,00** |
| Operaciones idénticas | 48 | 0,00 | 0,00 | 0,00 |
| **Total** | **72** | **+360,50** | **+27,28** | **+333,22** |

Comprobaciones: `4.818,50 + 360,50 = 5.179,00`; `267,84 + 27,28 = 295,12`; `4.550,66 + 333,22 = 4.883,88`; `216 + 22 = 238` contratos; `238 × 1,24 = 295,12` fees. La cantidad del control se reconstruye del incremento de su `equity_curve` y de la fee `1,24/contrato`; el total 216 = `267,84 / 1,24` cierra exacto.

**Los 24 trades que difieren.** `Δ neto = runtime − control`. Fecha ET; el `signal_id` completo está en `[DB]`; `[CUR]` aporta el PnL de control por `exit_ts`.

| Fecha ET | Señal | Qty control→runtime | PnL control | PnL runtime | Δ neto | Causa |
|---|---|---:|---:|---:|---:|---|
| 2025-01-15 | long | 6→6 | −253,44 | −256,44 | −3,00 | 1 tick |
| 2025-01-31 | long | 2→2 | −194,48 | −193,48 | +1,00 | 1 tick |
| 2025-05-28 | short | 5→6 | 413,80 | 496,56 | +82,76 | +1 contrato |
| 2025-07-11 | long | 1→2 | 90,26 | 180,52 | +90,26 | +1 contrato |
| 2025-07-24 | short | 2→3 | −180,48 | −270,72 | −90,24 | +1 contrato |
| 2025-08-11 | long | 2→3 | −178,48 | −267,72 | −89,24 | +1 contrato |
| 2025-08-27 | long | 1→2 | 177,76 | 355,52 | +177,76 | +1 contrato |
| 2025-11-28 | long | 2→3 | 363,52 | 545,28 | +181,76 | +1 contrato |
| 2025-12-24 | long | 3→4 | 410,28 | 547,04 | +136,76 | +1 contrato |
| 2025-12-31 | short | 4→5 | 429,04 | 536,30 | +107,26 | +1 contrato |
| 2026-01-05 | long | 4→5 | −224,96 | −281,20 | −56,24 | +1 contrato |
| 2026-01-13 | short | 6→7 | −241,44 | −281,68 | −40,24 | +1 contrato |
| 2026-02-27 | long | 5→6 | 438,80 | 526,56 | +87,76 | +1 contrato |
| 2026-03-19 | long | 1→2 | −131,74 | −263,48 | −131,74 | +1 contrato |
| 2026-04-07 | short | 5→6 | −253,70 | −304,44 | −50,74 | +1 contrato |
| 2026-04-09 | short | 1→2 | −136,24 | −272,48 | −136,24 | +1 contrato |
| 2026-04-16 | long | 4→5 | 441,04 | 551,30 | +110,26 | +1 contrato |
| 2026-04-17 | long | 3→4 | 402,78 | 537,04 | +134,26 | +1 contrato |
| 2026-04-23 | long | 2→3 | −192,48 | −288,72 | −96,24 | +1 contrato |
| 2026-04-29 | long | 3→4 | −200,22 | −266,96 | −66,74 | +1 contrato |
| 2026-05-07 | long | 1→2 | −132,24 | −264,48 | −132,24 | +1 contrato |
| 2026-05-19 | short | 3→4 | −204,72 | −270,96 | −66,24 | +1 contrato |
| 2026-05-22 | long | 3→4 | −219,72 | −292,96 | −73,24 | +1 contrato |
| 2026-06-17 | short | 1→2 | 255,76 | 511,52 | +255,76 | +1 contrato |
| **Suma** | | | | | **+333,22** | |

**Efecto en el veredicto.** No cambia el neto de la comparación: sigue siendo **4.550,66**; los márgenes válidos son los de §4.1: `signal_price` **+3.889,22 / +3.607,42** y `next_open` **+820,18 / +667,36** (1×/2×). Si se sustituyera el neto por 4.883,88, el margen 1× `signal_price` sería **+4.222,44**, pero sería una comparación no homogénea (runtime continuo contra original por ventanas) y **no se usa**; no hay runtime continuo `next_open` ni runtime continuo 2×, así que no se propaga a 2×. El veredicto no se invierte: **la viva gana el punto, no la demostración**. La condición de cambio sigue siendo la de §5.2: si se exige `next_open` y DD≤2.000, la viva no es admisible a 1× (DD 2.054,46); si se exige significación o forward, no hay superioridad demostrada.

**Dato que faltaría para usar 4.883,88 en el veredicto.** Un artefacto paired que ejecute la original con la misma secuencia de equity continua (sin reset por ventana) y, para 2×, un runtime continuo 2×. No existe en el repo; no se estima ni se promedia. Por eso 4.883,88 queda como discrepancia operativa declarada, no como cifra de la comparación.

### 3.4. Auditoría de trazabilidad de las tablas

- **1×:** cada fila de §3.1 se contrastó con `[L1] aggregate.<brazo>`: `trades`, `net_pnl`, `profit_factor`, `expectancy`, `max_drawdown`, `win_rate`, `fees`. La P1 de §6.1 sale de `[L1] aggregate.p1_5_200_210_24`; su 2× de `[P1X2] comparison[id=p1_5_200].x2`.
- **2×:** cada fila de §3.2 se contrastó con `[X2] aggregate.<brazo>`: `trades`, `net`, `pf`, `dd`, `win_rate`, `expectancy`. `[X2]` no guarda `fees`; por eso **fees 2× = sin evidencia**.
- **Deltas y gate:** `[F] deltas_1x_vs_original`, `deltas_2x_vs_original` y `cost_impact_x1_to_x2`; el umbral PM5 (2.000) sale de `[PM5] §5.2`; los DD de P1 salen de `[L1]`/`[P1X2]` y su fallo a 2× de `[CIERRE] §9.9`.
- **Mejoras:** `[MSL] arms` (stop 200), `[SETUP] results.setup_validity_240`, `[BE] arms.filter.total` / `arms.be_1r.total` / `comparison.next_vs_baseline`, `[P1X2] comparison[id=stop_or_025]`, `[CONC] baseline_p2.topk.3`, `[CONC2] presets.setup_validity_240`; los valores citados existen en esas rutas. El top-3 70,08 % → 64,18 % y el cohorte 3.026,88 → 3.163,38 de §6.4 se citan de `[CIERRE] §10.6`, no de `[BE]`.
- **Sin evidencia:** `max_drawdown_r` no existe en `[L1]`, `[X2]` ni `[F]`; no se deriva de `rdd`. `fees` 2× no existe en `[X2]`. La corrida `8→10` de contratos no existe; se marca **sin evidencia** en §6.6. No se estima ni se promedia nada.

---

## 4. Deltas y gate de drawdown

### 4.1. Delta de la viva frente a la original

| Comparación | Δ Neto USD | Δ Neto relativo | Δ PF | Δ DD USD | Fuente |
|---|---:|---:|---:|---:|---|
| Viva `signal_price`, 1× | **+3.889,22** | **+587,99 %** | **+0,45** | **−637,00** | `[F] deltas_1x_vs_original.live_signal_price` |
| Viva `next_open`, 1× | **+820,18** | **+124,00 %** | **+0,04** | **+86,64** (peor) | `[F] deltas_1x_vs_original.live_next_open` |
| Viva `signal_price`, 2× | **+3.607,42** | **+1.038,47 %** | **+0,42** | **−693,00** | `[F] deltas_2x_vs_original.live_signal_price` |
| Viva `next_open`, 2× | **+667,36** | **+192,11 %** | **+0,04** | **+220,78** (peor) | `[F] deltas_2x_vs_original.live_next_open` |

Los porcentajes son aritmética sobre `[F]` (delta / neto original del mismo régimen); no son una métrica adicional del artefacto.

### 4.2. Gate PM5: DD máximo ≤ 2.000 USD

| Brazo | Régimen | DD USD | ¿Cumple? | Margen |
|---|---|---:|---|---:|
| Original | 1× | 1.967,82 | **Sí** | +32,18 |
| Viva `signal_price` | 1× | 1.330,82 | **Sí** | +669,18 |
| Viva `next_open` | 1× | 2.054,46 | **No** | −54,46 |
| Original | 2× | 2.064,14 | **No** | −64,14 |
| Viva `signal_price` | 2× | 1.371,14 | **Sí** | +628,86 |
| Viva `next_open` | 2× | 2.284,92 | **No** | −284,92 |
| P1 `5/200/210/24` | 1× | 1.947,82 | **Sí** | +52,18 |
| P1 `5/200/210/24` | 2× | 2.044,14 | **No** | **−44,14** |

Fuentes: DD de la original y la viva, `[L1]`/`[X2]`; DD de P1, `[L1] aggregate.p1_5_200_210_24` y `[P1X2] comparison[id=p1_5_200].x2`; umbral PM5 (`DD ≤ 2.000`), `[PM5] §5.2`; fallo de P1 a 2× por 44,14, `[CIERRE] §9.9`. El margen es `2.000 − DD`.

**Lo importante del gate:** la única fila de la viva que lo cumple en ambos regímenes es `signal_price`. Con el fill comparable `next_open`, la viva lo incumple a 1× por **54,46 USD** y a 2× por **284,92 USD**. La original lo cumple a 1× por 32,18 USD y lo incumple a 2× por 64,14 USD. La P1 incumple a 2× por **44,14 USD**, exactamente el hallazgo que ya estaba congelado.

### 4.3. Significación disponible

- **Viva `signal_price` vs original, 1×:** bootstrap móvil por sesión de `[B]` → delta puntual **3.889,22**, IC95 % **[−687,32; +8.814,49]**, `p_two_sided=0,0996`, `contains_zero=true`. No es significativo al 5 %.
- **Viva `signal_price` vs original, 2×:** `[B] x2.session_bootstrap=null`; solo hay sensibilidad por ventanas de 6 bloques (`p=0,0024`), que **no** es un bootstrap por sesión y no se usa como prueba principal.
- **Viva `next_open`:** `[B]` no contiene un bootstrap por sesión para este brazo. El informe de cierre `[CIERRE] §3.2` reporta `p=0,501` e IC95 % **[−1.865,60; +3.018,68]** (R2-S); no hay un JSON de sesión equivalente en el repositorio para recalcularlo aquí. Se cita como reporte previo, no como bootstrap reproducido en este turno.

---

## 5. Veredicto

### 5.1. Respuesta directa

**Según la evidencia disponible, la config viva `8/300/210/24` es más rentable que la original `5/200/150/12` en el punto estimado:**

- con el **mismo fill** que la original (`next_open`): **+820,18 USD** a 1× y **+667,36 USD** a 2×;
- **tal como se sirve** (`signal_price`): **+3.889,22 USD** a 1× y **+3.607,42 USD** a 2×.

El margen comparable es, por tanto, **+820,18 USD (+124,00 %)** en el régimen base y **+667,36 USD (+192,11 %)** en el stress 2×. En el control paired con el fill servido (`signal_price`), el margen es **+3.889,22** y **+3.607,42 USD**, pero **3.069,04 USD del margen 1× son solo el cambio de fill**, no una mejora de la estrategia.

**El 4.883,88 no entra en este margen.** Es el neto operativo continuo de la DB; si se usara contra la original, el margen 1× `signal_price` sería **+4.222,44**, pero la comparación no sería homogénea (equity continua frente a ventanas con reset). No hay runtime continuo `next_open` ni 2×, así que no se propaga. El puente exacto y la condición de cambio están en §3.3 y §5.2.

### 5.2. Lo que el veredicto no dice

**No está demostrado que la viva sea superior de forma robusta.** Las razones son concretas:

1. **El fill explica la mayor parte del resultado grande.** Con `next_open`, el margen cae de +3.889,22 a **+820,18** a 1×; el DD empeora **+86,64** y supera PM5 por **54,46**.
2. **En 2× el DD comparable empeora +220,78** y queda en **2.284,92**, por encima de 2.000. La original también falla (2.064,14), pero la viva comparable falla por más margen.
3. **La significación no está establecida:** el único bootstrap por sesión disponible para la viva es el de `signal_price` (`p=0,0996`, IC con cero); para `next_open` el reporte previo da `p=0,501` con IC que cruza cero. No hay bootstrap 2× por sesión.
4. **La comparación es in-sample**, en la misma muestra W1–W6 usada para seleccionar y revisar variantes; no hay forward. El holdout H1 sigue sellado.
5. **La viva cambia varios parámetros a la vez** (contratos, stop, TP, entrada, trigger, fill); el delta no atribuye la mejora a una palanca concreta.

**Condición que cambiaría el veredicto:**

- Si se exige el fill comparable `next_open` **y** el gate DD ≤ 2.000 como condición de admisibilidad, la viva **no es admisible** a 1× (DD 2.054,46) y la original sí lo es (1.967,82); el veredicto de “más rentable” se convierte en “más neto, pero no admisible”. A 2× ninguna de las dos es admisible.
- Si se exige significación estadística o validación forward, **ninguna** de las dos tiene una superioridad demostrada; la respuesta deja de ser “la viva es mejor” y pasa a “no hay evidencia suficiente”.
- Si `signal_price` no es realizable en la práctica, la ventaja grande desaparece y queda el margen comparable de +820,18/+667,36, con peor DD.
- Si se acepta `signal_price` como fill real, la viva es la mejor en punto en ambos regímenes, pero sigue sin validación forward y con el sesgo de haber sido medida en la misma muestra.

En resumen: **la viva gana el punto; no gana la demostración.** Para una decisión de promoción, la evidencia actual no alcanza.

---

## 6. Mejoras priorizadas por rentabilidad y riesgo

**Criterio de orden:** primero las que tienen evidencia directa en el mismo harness y atacan el neto/DD con un mecanismo identificable; después las que son una sola palanca; al final las que tienen señal nominal alta pero riesgo alto de selección o muestra pequeña. Ninguna se adopta en este turno. Ninguna requiere tocar el 8765 ahora.

### 6.1. Prioridad 1 — Reset P1: `5/200/210/24`, TP 3, `or_mid`/`close`, `next_open`

**Qué cambia:** `max_contracts 8→5`, `max_sl_ticks 300→200`, `tp_rr 2,0→3,0`, `entry_reference or_retracement→or_mid`, `entry_trigger touch→close`; se mantienen `setup_validity_minutes=210`, `retest_tolerance_ticks=24` y `fill_model=next_open`.

**Mecanismo esperado:** menos contratos y stop más corto recortan la cola de pérdida y el DD; TP 3 aumenta el beneficio por ganador; `or_mid`/`close` exige confirmación y reduce entradas de menor calidad. El resultado es un paquete con menos operaciones (46 vs 72) y mayor expectancy.

**Evidencia a favor:** `[L1] aggregate.p1_5_200_210_24` → **46 ops, 1.992,26 USD, PF 1,37, DD 1.947,82, win 32,61 %, expectancy 43,31, fees 218,24**. Frente a la viva `next_open` (`1.481,62`, DD `2.054,46`): **+510,64 USD y −106,64 DD** a 1×. Frente a la original: **+1.330,82 USD y −20,00 DD**. A 2×, `[P1X2] comparison[id=p1_5_200].x2` → **46 ops, 1.607,02 USD, PF 1,28, DD 2.044,14**; frente a la viva `next_open` 2×: **+592,28 USD y −240,78 DD**. La P1 es la única candidata con una corrida directa en el mismo harness que la comparación viva/original.

**Evidencia en contra:** frente a la base histórica `10/300`, la P1 **no gana neto** (`1.992,26` vs `2.022,94`; **−30,68**); su ventaja es de DD/RDD, no de rentabilidad absoluta. A 2× **incumple PM5 por 44,14 USD** (`2.044,14 > 2.000`). Los p-valores disponibles **frente a esa base `10/300`** no son significativos (`0,9978` a 1× y `0,8830` a 2× en `[P1X2]`), y el `best_window_share_pct` es extremo. Sigue siendo in-sample.

**Riesgo:** paquete de cinco cambios; no se puede atribuir el delta a una sola palanca. Reduce operaciones de 72 a 46. El DD queda a 52,18 USD del límite a 1× y lo supera a 2×; cualquier pequeño empeoramiento lo invalida. Puede estar seleccionada por la misma muestra.

**Verificación barata:** no hace falta una corrida nueva para confirmar las cifras: ya están en `[L1]` y `[P1X2]`. Antes de comprometerla, la verificación útil es un **forward pre-registrado** con los dos gates (DD exacto y DD 2× ≤ 2.000), sin H1 y sin reutilizar esta muestra. Si se quiere una comprobación adicional barata, reutilizar el bootstrap por sesión de P1 y añadir el gate 2×; no lanzar H1.

**Estado:** mejor candidata con evidencia directa, pero **gated/no adoptable** por el fallo de DD a 2×.

### 6.2. Prioridad 2 — Aislar `max_sl_ticks: 300→200` sobre la viva

**Qué cambia:** solo `risk.max_sl_ticks 300→200`; entrada, TP, contratos y fill sin cambios (`next_open` para la prueba).

**Mecanismo esperado:** un stop máximo más corto recorta las pérdidas de las operaciones con stops anchos y reduce el DD; en la base histórica elimina 26 operaciones y sube la expectancy.

**Evidencia a favor:** `[MSL] arms.manual_base` vs `arms.msl200_base` → **72→46 ops**, neto **2.022,94→2.471,78** (**+448,84**), DD **2.891,66→2.304,46** (**−587,20**), PF **1,22→1,39**. A 2×: `arms.manual_costx2` vs `arms.msl200_costx2` → **1.436,88→1.971,06** (**+534,18**), DD **3.023,82→2.425,42** (**−598,40**). Es una palanca única y barata de medir.

**Evidencia en contra:** **no está medida sobre la viva `8/300`**, sino sobre la base histórica `10/300`; es un análogo, no un resultado de la config actual. A 2× el DD **2.425,42** sigue por encima de 2.000 (falla por **425,42**). En el proxy P2 de 46 ops (`[CONC] baseline_p2.topk.3`), el top-3 concentra **2.219,92 USD = 89,81 %** del neto (2.471,78) y el neto ex-top-3 es solo **251,86**; recorta stops que podrían recuperar. La muestra es pequeña y in-sample.

**Riesgo:** puede mejorar el DD a costa de cortar ganadores; el resultado de `10/300` no se extrapola sin una corrida en la viva. La concentración no desaparece.

**Verificación barata:** una corrida acotada de la viva `8/300` con `max_sl_ticks=200`, `next_open`, W1–W6, 1× y 2×; comparar las mismas ventanas y el gate DD. Sin H1, sin forward y sin tocar el 8765. Si no supera el DD 2×, se descarta.

**Estado:** hipótesis fuerte de riesgo, no de rentabilidad demostrada; **no adoptar**.

### 6.3. Prioridad 3 — `setup_validity_minutes: 210→240`

**Qué cambia:** solo `strategy.setup_validity_minutes 210→240`; todo lo demás fijo.

**Mecanismo esperado:** da más tiempo al setup para madurar, aumenta la cobertura de señales válidas (51 vs 38 en la base original) y puede subir el neto sin aumentar el tamaño de posición.

**Evidencia a favor:** `[SETUP] results.setup_validity_240` → **51 ops, 1.695,96 USD, PF 1,2833, DD 1.583,44**; frente a la original (`661,44`, DD `1.967,82`) es **+1.034,52 USD** y **−384,38 DD**. La evidencia de `[CIERRE]` sobre la base original muestra 6/6 ventanas activas y una dependencia del top trade menor que la de otras variantes.

**Evidencia en contra:** la evidencia mide **150→240 sobre la base original `5/200/150/12`**, no **210→240 sobre la viva `8/300`**; la viva ya está en 210, así que el tramo 210→240 es una extrapolación. El `setup_validity_240` es un preset de una rejilla y puede estar seleccionado; el top trade pesa **45,3 %** del neto y el ex-top es **+927,16** (`[CONC2] presets.setup_validity_240`; también en `[CIERRE]`). No se localizó en el artefacto citado un 2× específico de esta variante; no se extrapola.

**Riesgo:** sobreajuste por búsqueda de presets; una validez mayor puede meter entradas tardías y degradar la calidad; no hay medición en la viva actual ni stress 2×.

**Verificación barata:** una corrida 210→240 sobre la viva, `next_open`, W1–W6, 1× y 2×; exigir ≥24 ops y al menos 5/6 trimestres activos antes de considerarla. Sin H1.

**Estado:** hipótesis de cobertura; **no adoptar** sin la ablación en la viva.

### 6.4. Prioridad 4 — Overlay `BE a 1R` (stop a entrada desde la vela siguiente a +1R)

**Qué cambia:** gestión de la posición: mover el stop a la entrada cuando el precio alcanza +1R, desde la vela siguiente; sin parciales. No es un parámetro puro de config; requeriría implementación si se validara.

**Mecanismo esperado:** reduce la pérdida de operaciones que llegaron a +1R y se dieron la vuelta; disminuye el DD de caja y la concentración de ganadores.

**Evidencia a favor:** `[BE] comparison.next_vs_baseline` → **+136,50 USD** de neto y **−630,32 USD** de DD de caja; el cohorte filtrado pasa de **3.026,88** a **3.163,38** y el top-3 baja de **70,08 % a 64,18 %** según `[CIERRE]`. Es un efecto de gestión, no de selección de señales.

**Evidencia en contra:** el cohorte tiene **14 ops**; W5 y W6 tienen **0** operaciones (`[BE] verification.trades_by_window`). No está medido en la viva `8/300`, ni a 2×, ni en el conjunto completo. El +136,50 es pequeño frente al ruido y puede cortar dos ganadores. Requiere código de gestión, por lo que no es una prueba de config pura.

**Riesgo:** muestra mínima; puede empeorar el neto si los ganadores que se cortan son los que pagan la cola; introduce una regla nueva que no está en la config viva.

**Verificación barata:** aplicar el overlay a la viva `next_open` y a P1, W1–W6, 1× y 2×, con ≥24 ops antes de evaluar; sin H1. Es una corrida de implementación, no de este turno.

**Estado:** hipótesis secundaria; **no adoptar**.

### 6.5. Prioridad 5 — `min_stop_or_ratio: 0,00→0,25`

**Qué cambia:** filtrar entradas cuyo stop, relativo al ancho del opening range, sea inferior a 0,25; no cambia el resto de la config.

**Mecanismo esperado:** evita stops demasiado ajustados al OR, que producen salidas por ruido; debería subir la esperanza en R y reducir el DD.

**Evidencia a favor:** `[P1X2] comparison[id=stop_or_025]` → 1× **43 ops, 3.809,60 USD, PF 1,92, DD 1.660,04**; 2× **43 ops, 3.630,20 USD, PF 1,86, DD 1.706,58**. Frente a la base `10/300` en cada régimen (1× 2.022,94; 2× 1.436,88): **+1.786,66 / +2.193,32 USD** y **−1.231,62 / −1.317,24 DD**. Es el mayor beneficio nominal de la lista.

**Evidencia en contra:** `p_two_sided=0,3324` a 1× y **0,2388** a 2×; IC95 % que cruza cero en ambos. W5 queda con **0 operaciones** (`[P1X2] regimes.x1.results[id=stop_or_025].windows.W5.var_trades=0`; idéntico en `x2`). Es una de las 25 variantes del estudio (`[CONC] variants_25.n=25`) y el filtro no se midió sobre la viva `8/300`; el neto ex-top-3 y la concentración no desaparecen. La propia evidencia lo deja como hipótesis no adoptada.

**Riesgo:** **muy alto de selección/sobreajuste**: muestra pequeña, W5 vacío, cambio de selección de trades y un p-valor que no sobrevive corrección. El beneficio nominal no es un beneficio esperado.

**Verificación barata:** una corrida de la viva `8/300` con `min_stop_or_ratio=0,25`, `next_open`, 1× y 2×; comprobar el R del cohorte rechazado (debe ser ≤0), la cobertura 5/6 y el gate DD. Sin H1 y sin forward.

**Estado:** **no adoptar**; solo hipótesis diagnóstica.

### 6.6. Lo que no se propone y por qué

- **No se proponen las exclusiones horarias** (`11:30–12:30`, `12:00–14:00`): están retiradas por sobreajuste y no superan la puerta de selección (`[CIERRE]` §9.7 y §10.7).
- **No se propone subir contratos** (`8→10`): es apalancamiento, no edge. No hay una corrida `8→10` en el mismo harness; `[P1X2] contracts_5` solo muestra que bajar de 10 a 5 reduce neto (1.543,42 vs 2.022,94) y DD (2.535,02 vs 2.891,66). El efecto de subir 8→10 no está medido: **sin evidencia**.
- **No se proponen `tp_rr` o `entry_reference` por separado** como mejoras independientes: están dentro del bundle P1 y confundidos con sizing/stop. Para atribuirlos haría falta una ablación factorial 2×2; no se presenta como recomendación sin ella.
- **No se propone `signal_price` como mejora**: es el supuesto de fill que infla el resultado; la comparación honesta es `next_open`.

---

## 7. Coherencia con el estado congelado

- **Forward P1:** no se ejecutó. `[LOCK] execution_gate.can_execute=false` y `[LOCK] execution_gate.forward_executed=false`. El estado es `pre_registered_not_executed`.
- **Protocolo:** `docs/P1_5_200_210_24_FORWARD.md` SHA-256 **`9b2f02329d99d5da065e7ce1575d7af647f6e83005a618235e22fdeef6164606`**, idéntico a `[LOCK] protocol_sha256`.
- **Lock:** `docs/p1_5_200_210_24_forward.lock.json` SHA-256 **`471da855eacc1d9b83d1116cfa53cb30ff02ad6968b606538d5aa253d32742f2`**.
- **Directorio de resultados:** `reports/backtest/p1_5_200_210_24_forward/` **no existe**. Búsqueda en todo el workspace de directorios que contengan `p1_5_200_210_24_forward`: **ninguno**. El forward distinto que ya existía en `data/forward/2026-12-01_p1_filter025/` no es este P1 y no se tocó.
- **Holdout H1:** `[LOCK] holdout` → `status=sealed_not_executed`, `executed=false`, `used_for_decision=false`, **`bars_read=false`**. No se abrió.
- **Config viva:** no se modificó; SHA-256 de bytes del fichero actual **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**.
- **`data/config.json`:** no se modificó; hash actual **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`**.
- **Código y config de estrategia:** no se cambiaron. Este turno solo modificó este documento.
- **8765:** no se arrancó, paró, reinició ni reinició el replay; no se escribió en su DB; se hicieron GET read-only a `/api/config` y `/api/status` y consultas SQLite en modo `ro` a `profiles/live_8765/yedbot.db`.

### 7.1. Verificación final ejecutada

| Comprobación | Resultado |
|---|---|
| `profiles/live_8765/config.json` SHA-256 | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (sin cambio) |
| `data/config.json` SHA-256 | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` (sin cambio) |
| `[LOCK] protocol_sha256` | `9b2f02329d99d5da065e7ce1575d7af647f6e83005a618235e22fdeef6164606` (sin cambio) |
| `[LOCK]` fichero SHA-256 | `471da855eacc1d9b83d1116cfa53cb30ff02ad6968b606538d5aa253d32742f2` (sin cambio) |
| `[DB] kv['experiment.paper'].config_sha256` | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` = hash canónico del objeto de trading (`sha256-canonical-config-v1`); **no** es el SHA-256 del fichero `profiles/live_8765/config.json` (`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`) |
| `[DB] kv['engine_state']` | `status=stopped`, `position=null`, último `exit_ts` 2026-06-17 18:57Z; sin trades posteriores |
| `[LOCK] execution_gate` | `can_execute=false`, `forward_executed=false` |
| `[LOCK] holdout.bars_read` | `false` |
| `reports/backtest/p1_5_200_210_24_forward/` | no existe |
| `GET /api/config` | HTTP 200; valores económicos coinciden con el fichero (`max_contracts=8`, `max_sl_ticks=300`, `setup=210`, `retest=24`, `tp_rr=2.0`, `or_retracement`, `touch`, `signal_price`) |
| `GET /api/status` | HTTP 200; `status=stopped`; sesión `2026-06-30`; su lista `events` termina en el id 1426 y no incluye la parada; evento de parada en `[DB] events` id 1456 |

**Expresiones de verificación.** `sha256_file(p) = hashlib.sha256(Path(p).read_bytes()).hexdigest()`.

- `sha256_file("profiles/live_8765/config.json")` = `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- `sha256_file("data/config.json")` = `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.
- `sha256_file("profiles/backtest_real/config.json")` = `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`.
- `json.loads(Path("reports/backtest/config_diff_8765_vs_original.json").read_text())["hashes"]["original_trading_canonical"]` = `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`.
- `sha256_file("data/bars.csv")` = `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`.
- `sha256_file("docs/P1_5_200_210_24_FORWARD.md")` = `9b2f02329d99d5da065e7ce1575d7af647f6e83005a618235e22fdeef6164606`; `json.loads(Path("docs/p1_5_200_210_24_forward.lock.json").read_text())["protocol_sha256"]` = `9b2f02329d99d5da065e7ce1575d7af647f6e83005a618235e22fdeef6164606`.
- `sha256_file("docs/p1_5_200_210_24_forward.lock.json")` = `471da855eacc1d9b83d1116cfa53cb30ff02ad6968b606538d5aa253d32742f2`.
- `[DB] kv['experiment.paper'].config_sha256`: ver la expresión y el valor completo en §1.3.

### 7.2. Límites y datos que faltan

- **DD en R:** sin evidencia directa para la viva y la original. No hay `max_drawdown_r` en `[L1]`, `[X2]` ni `[F]`. No se sustituye por `rdd` (neto/DD USD) ni por `dd_r` de otra comparación histórica.
- **Fees 2×:** sin evidencia en `[X2]`; no se estiman.
- **Bootstrap `next_open`:** no hay un JSON por sesión en el repositorio; el `p=0,501` y su IC se citan del reporte `[CIERRE]`, no se recalculan aquí.
- **Forward / vivo:** no existe. Todo es replay in-sample; no hay PnL real.
- **Runtime actual:** `GET /api/status` muestra `stats` de la sesión viva con **72 ops, neto 4.883,88, PF 1,55, DD 1.330,82, fees 295,12**. Es el neto **operativo continuo** de `[DB]`, no el neto paired: el runtime compone equity a través de W1–W6, mientras que `[L1]`/`[CUR]` reinician 25.000 USD por ventana. La diferencia **+333,22** está reconciliada al céntimo en §3.3 (22 contratos extra + 2 ticks). La fuente de la comparación sigue siendo **4.550,66**, no el `stats` continuo. No es un artefacto stale: es otra base contable.
- **`data/config.json`:** es la base histórica `10/300`, no la original canónica `5/200/150/12`. La original se reconstruye con el parche `150/12`; no se debe tratar `data/config.json` como “la original”.

---

## 8. Fuentes citadas

| Código | Fichero | Uso |
|---|---|---|
| `[L1]` | `reports/autoloop/live_manual_vs_original_20261126.json` | Agregados 1× de original, viva `signal_price`, viva `next_open` y P1; ventanas; alcance; constraints |
| `[CUR]` | `logs/current_vs_original_20261126.json` | Control paired 1×: 72 trades, equity curve de 73 puntos, agregado 4.550,66; base del puente §3.3 |
| `[DB]` | `profiles/live_8765/yedbot.db` (read-only) | Runtime continuo: 72 trades, 4.883,88, fees 295,12; solo lectura |
| `[X2]` | `reports/autoloop/live_vs_original_x2_20261126.json` | Agregados 2×; sensibilidad a coste 2× |
| `[F]` | `reports/autoloop/live_vs_original_final_20261126.json` | Deltas, coste 1×→2×, harness, config original/viva, constraints |
| `[B]` | `reports/autoloop/live_vs_original_bootstrap_20261126.json` | Bootstrap por sesión de la viva `signal_price` 1×; ventanas 2× |
| `[P1X2]` | `reports/autoloop/bootstrap_delta_candidates_20261126.json` | P1 y `stop_or_025` a 1×/2×; p-valores e IC |
| `[CONC]` | `reports/autoloop/filter025_selection_concentration.json` | `baseline_p2.topk.3`: 2.219,92 / 251,86 / 89,81 % |
| `[CONC2]` | `reports/backtest/concentration_continuous_audit.json` | `setup_validity_240`: top trade 45,3 %, ex-top 927,16 |
| `[MSL]` | `reports/backtest/_manual_msl200_costs_w1_w6.json` | `max_sl_ticks 300→200` a 1×/2× |
| `[SETUP]` | `reports/backtest/block_bootstrap.json` | `setup_validity_240`: 51 ops, 1.695,96, DD 1.583,44 |
| `[BE]` | `reports/backtest/be_intrabar_sensitivity.json` | Overlay BE 1R: +136,50 neto, −630,32 DD de caja, 14 ops |
| `[EVID]` | `reports/autoloop/8765_live_evidence_20261126.json` | Proceso 8765, API, hashes de config, DB y constraints |
| `[LOCK]` | `docs/p1_5_200_210_24_forward.lock.json` | Estado del forward, gate, H1 |
| `[CIERRE]` | `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` | Contexto, fill, gates, P1, ventanas retiradas, puente de señales |
| `[PM5]` | `docs/M_SL200_CIERRE_MISION_2026-11-25.md` | `§5.2`: definición del gate PM5 (`DD ≤ 2.000`) |
| `[CONFIGDIFF]` | `reports/backtest/config_diff_8765_vs_original.json` | Solo `hashes.original_trading_canonical`; su bloque live está obsoleto |

**Declaración final:** este documento es análisis y recomendaciones. No ejecuta el forward pre-registrado, no lanza backtests/replays/capturas, no modifica la config viva del 8765 ni `data/config.json`, no escribe en la DB ni toca el proceso, y no abre H1. El lock sigue con `can_execute=false`; la config viva y `data/config.json` conservan exactamente los hashes previos; no existe el directorio de resultados del forward nuevo.
