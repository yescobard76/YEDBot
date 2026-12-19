# Pre-registro ejecutable — Puertas 1 y 2 (replay nativo + auditoría de fill)

**Versión:** 1.0  
**Fecha:** 2026-12-04  
**Estado:** `diagnostic_executed` — `C_base` y `L_base` corridos offline sobre W1–W6; **Puerta 2 no ejecutada**; `can_execute=false` para promoción/LIVE.  
**Documento padre:** `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md`, §3.1 (Puerta 1), §3.2 (Puerta 2), §4.2 (G0/G1).  
**Naturaleza:** diseño y lock lógico. Esta revisión **sí** ejecuta un backtest diagnóstico offline sobre datos archivados (`C_base` vs viva), pero **no** crea captura, ticks, DB, replay en vivo ni forward; **no** consulta el 8765; **no** escribe configuración; **no** abre H1; **no** envía órdenes; **no** autoriza promoción ni LIVE. Los resultados diagnósticos están en `reports/rentabilidad_8765_vs_original_20261204/INFORME.md`.

---

## 0. Qué decide cada puerta

| Puerta | Pregunta | PASS | FAIL | Después |
|---|---|---|---|---|
| **1 — Reproducción `C_base` + sensibilidades de feed (2×2 opcional)** | ¿La original canónica reproduce su ledger archivado de 38 ops sobre `data/bars.csv` adjusted? ¿Y `C_raw`/`C_adj` cambian el resultado? | Reproduce **38/38 firmas, +661,44 `next_open`, PF 1,1328, DD 1.967,82** | `C_base` no reproduce, o falla integridad | Si `C_base` PASS, se pasa a la Puerta 2; `C_raw`/`C_adj` y el 2×2 son sensibilidades opcionales y **no bloquean** la Puerta 2. Si `C_base` FAIL, no se puede afirmar “viva vs original”; se reconstruye el baseline. |
| **2 — Auditoría de fill y ledger ejecutable** | ¿La estrategia 0,33 llena al menos **65/72** señales y conserva **≥4.406,18** ejecutables, en vez de depender del techo de 6.429,92? | **PASS-FILL:** fill rate **≥90 %** y neto ejecutable **≥4.406,18**. **PASS-TECHO:** además, riesgo 2× y calibración shadow pasan | Fill rate <90 % o neto <4.406,18 (FAIL-FILL); o PASS-FILL pero riesgo 2×/shadow falla (FAIL-RISK) | Si PASS-FILL, se usa el híbrido si no hay techo; si PASS-TECHO, el techo de mercado queda **elegible para el siguiente pre-registro**, no promovido. Si FAIL-FILL, se usa el híbrido 4.406,18 y **no** se compra 6.429,92. |

**Regla de secuencia:** `C_base` primero. Sin PASS de `C_base` no se presenta la comparación como “viva vs original”, pero la Puerta 2 es independiente y puede ejecutarse si se autoriza. El 2×2 completo no es un prerequisito de la Puerta 2. Sin PASS de la Puerta 2 no se abre H1, no se gastan 5.002 sesiones y no se cambia el 8765.

---

## 1. Protocolo común congelado

### 1.1 Ventanas

| Puerta | Ventana | Sesiones / señales | Primer / último | Holdout |
|---|---|---|---:|---|
| 1 | W1–W6 | **362 sesiones**: W1 54, W2 61, W3 63, W4 63, W5 60, W6 61 | `2025-01-10 09:00` → `2026-06-30 15:59` | Holdout H1 **sellado**; no se usa |
| 2 | Auditoría histórica | **72 señales** del ledger 0,33, las mismas de W1–W6 | `signal_ts` / `entry_ts` exactos del ledger | Holdout H1 **sellado**; no se usa |
| 2 | Shadow de calibración | **30 sesiones consecutivas** (dentro del rango 20–40 del plan) | Primera sesión hábil ≥ `2026-12-07`; fechas exactas se congelan antes de la primera captura | Holdout H1 **sellado**; no se usa |

No se eligen ventanas, meses, bloques ni señales después de ver resultados. No se ejecuta W4-only, ni W5/W6 como OOS limpio, ni el holdout H1. La muestra de la Puerta 1 es exactamente W1–W6; la de la Puerta 2 es exactamente el ledger de 72 señales 0,33; el shadow de 30 sesiones es **calibración**, no una muestra sustituta.

### 1.2 Datos y hashes

| Elemento | Ruta | SHA-256 | Uso |
|---|---|---|---|
| Feed raw | `data/real/bars_mnq_nq_es_1m.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Brazos `*_raw` y auditoría de fills |
| Feed roll-adjusted | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` | Brazos `*_adj` |
| `data/bars.csv` | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | **Feed del baseline archivado:** byte-idéntico al raw, pero se carga con `series_mode=adjusted`; el loader reconstruye los offsets. Es el feed de `C_base`. |
| Original lock | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | Autoridad de settings de la original |
| Original canonical | `#settings` del lock | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` | 5/200/150/12, TP3, `or_mid`/`close`, `next_open` |
| Perfil original | `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Base + `ORIGINAL_FREQUENCY_PATCH` |
| Config viva | `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Brazo `L*`; solo lectura |
| Config viva canónica | `#settings` de la viva | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` | 8/300/210/24, TP2, `or_retracement`/`touch`, `signal_price` |

**Construcción de la original:** `C_base` usa `docs/protocolo_backtest.lock.json#settings` (5/200/150/12, TP3, `or_mid`/`close`, `next_open`) y el feed `data/bars.csv` cargado como `adjusted`. `profiles/backtest_real/config.json` + `ORIGINAL_FREQUENCY_PATCH` queda como procedencia histórica, no como feed del gate. La viva se usa con `next_open` y el mismo feed.

**Corrección de etiqueta:** el ledger archivado de 38 ops se produjo con `data/bars.csv` cargado como `adjusted`, no con raw. `C_base` es el primario y reproduce ese feed. `C_raw` y `C_adj` son sensibilidades de feed: si difieren, el hallazgo es dependencia del ajuste de roll, no un fallo del motor. `data/bars.csv` no es el archivo roll-adjusted real `1c80da…`; `C_adj` usa ese archivo como sensibilidad.

### 1.3 Costes y ejecución comunes

| Parámetro | 1× | 2× (solo Puerta 2) |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 USD | 1,24 USD |
| Slippage por lado | 1 tick | 2 ticks |
| Tick / tick value / point value | 0,25 / 0,50 / 2,00 | igual |
| `max_slippage_ticks` | 4 | 4 |
| `execution.fill_model` | **`next_open`** en `C_base`/`L_base` y en las sensibilidades | `next_open` en el ledger auditado |
| `mode` / `live` | `paper`, `live_enabled=false`, broker `none` | igual |
| `feed.loop_sessions` | `false` | `false` |
| `feed.replay_speed` | `2,5` en los brazos; inerte, no es tratamiento | `2,5` |
| `feed.exclude_roll_sessions` | `true` | `true` |

**Regla de no contaminación:** `C_base`, `L_base` y las sensibilidades fijan `next_open`. El `signal_price` nativo de la viva **no** entra en la comparación principal ni en el 2×2 opcional; ya se midió y es la fuente del espejismo (+3.069,04). Si se incluyera, el factor “config” mezclaría estrategia y fill. La Puerta 2 audita fills reales; no usa `signal_price` ni cuenta no-fills.

### 1.4 Integridad mínima (se verifica antes de analizar)

- Los hashes de 1.2 coinciden; si no, `VOID`.
- W1–W6 tienen exactamente 54/61/63/63/60/61 sesiones y 362 en total; si no, `VOID`.
- El ledger 0,33 tiene exactamente 72 señales, 65 fills y 7 no-fills; si no, `VOID`.
- El código del runner y los módulos de estrategia/ejecución se congelan por hash o commit antes de la primera corrida **válida**; un aborto sin JSON/MD no cuenta como corrida y solo admite correcciones de serialización que no cambien settings/feed/ventanas/brazos. Cualquier cambio posterior a la primera corrida válida `VOID`.
- No se lee H1; `C_base` usa `data/bars.csv` adjusted; no se usa `signal_price`; no se añaden ni quitan señales.
- La Puerta 1 se ejecuta en un proceso separado; no abre la DB, no llama a la API del 8765, no escribe en `profiles/live_8765/`.

---

## 2. Puerta 1 — Reproducción `C_base` + sensibilidades de feed (2×2 opcional)

### 2.1 Pregunta e hipótesis

**Pregunta:** ¿la original canónica `5/200/150/12`, TP3, `or_mid`/`close`, `next_open`, sobre `data/bars.csv` con `series_mode=adjusted`, reproduce exactamente el ledger archivado de `38 ops / +661,44 / PF 1,1328 / DD 1.967,82`? ¿Y `C_raw`/`C_adj` cambian el resultado? El 2×2 completo es una sensibilidad opcional, no un prerequisito de la Puerta 2.

- **HG1-P (primaria):** `C_base` reproduce 38/38 firmas y las métricas archivadas.
- **HG1-F (feed, descriptiva):** `C_raw − C_base ≠ 0` y/o `C_adj − C_base ≠ 0`; no es un gate.
- **HG1-C (config, descriptiva):** `L_base − C_base ≠ 0` sobre el mismo feed; no es un gate.
- **HG1-I (interacción, opcional):** `(L_adj − L_raw) − (C_adj − C_raw) ≠ 0`; solo si se ejecuta el 2×2.
- **H0-G1-P:** `C_base` está fuera de tolerancias; el baseline no se reproduce.
- **H0-G1-2x2:** efecto feed = 0, efecto config = 0 o interacción = 0; no se rechaza con el bootstrap y no bloquea la Puerta 2.

La Puerta 1 **no es un test de superioridad**: es una comprobación de reproducción. El 2×2 es diagnóstico; no promueve ninguna config.

### 2.2 Brazos: 2 principales + sensibilidades opcionales

| Brazo | Config | Feed | Fill | Papel |
|---|---|---|---|---|
| `C_base` | Original canónica 5/200/150/12, TP3, `or_mid`/`close` | `data/bars.csv` adjusted | `next_open` | **Primario de reproducción** |
| `L_base` | Viva 8/300/210/24, TP2, `or_retracement`/`touch` | `data/bars.csv` adjusted | `next_open` | Comparación principal viva-vs-original |
| `C_raw` | Original canónica | Raw `1cc455…` | `next_open` | Sensibilidad feed |
| `C_adj` | Original canónica | Roll-adjusted `1c80da…` | `next_open` | Sensibilidad feed |
| `L_raw` | Viva | Raw `1cc455…` | `next_open` | Sensibilidad opcional |
| `L_adj` | Viva | Roll-adjusted `1c80da…` | `next_open` | Sensibilidad opcional |

**Exactitud de los brazos:** `C_base` y `L_base` comparten ventanas, costes, `next_open`, replay 2,5, `loop_sessions=false` y `exclude_roll_sessions=true`. La comparación principal son **2 brazos × 362 = 724 session-runs**. `C_raw`, `C_adj`, `L_raw` y `L_adj` son sensibilidades opcionales y no bloquean la Puerta 2. La config viva se usa con `execution.fill_model=next_open`; no se usa su `signal_price` nativo. El efecto config es un **paquete** de varias hojas; no se atribuye a una palanca individual.

### 2.3 Métricas y objetivo de reproducción

**Primarias (`C_base`):**

| Métrica | Objetivo | Tolerancia | Regla |
|---|---:|---|---|
| Operaciones | **38** | exacta, 38/38 | Cualquier 37 o 39 = FAIL |
| Neto `next_open` | **+661,44** | **±1,00 USD** | `abs(neto − 661,44) ≤ 1,00` |
| Profit factor | **1,1328** | **±0,01** | `abs(PF − 1,1328) ≤ 0,01` |
| Max drawdown | **1.967,82** | **±1 %** = **±19,68 USD** | `abs(DD − 1967,82) ≤ 19,68` |

**Secundarias de reproducción:**

- 37 fills ejecutables, **+670,14** ejecutable, 1 no-fill **−8,70**, mismo clasificador (`meta.signal_entry`; largo `low <= nivel`, corto `high >= nivel`; no tocar antes del exit).
- Fees, win rate, expectancy y distribución por ventana se reportan, pero no sustituyen las cuatro primarias.
- La Puerta 1 no se declara PASS por “casi”: las cuatro primarias deben pasar.

**Definiciones:** neto = PnL bruto − fees; PF = ganancia bruta / |pérdida bruta|; DD = máximo peak-to-trough de la curva de trades concatenados con capital 25.000, la misma convención del runner canónico. No se redefine ninguna métrica después de ver resultados.

### 2.4 2×2 opcional: métricas y análisis

Para cada brazo: ops, neto, PF, DD, win rate, expectancy, fills/no-fills y neto por ventana. Se reportan:

- `Δ_feed_raw = C_raw − C_base` y `Δ_feed_adj = C_adj − C_base` (sensibilidades).
- `Δ_config = L_base − C_base` sobre el mismo feed; `L_raw`/`L_adj` son opcionales.
- `interacción = (L_adj − L_raw) − (C_adj − C_raw)` solo si se ejecuta el 2×2.
- Bootstrap de bloques por sesión, bloque 20, 10.000 remuestras, semillas `20250102` y `20261121`, IC95 %; emparejado por sesión.
- Si el signo de `L − C` cambia entre raw y adj, se etiqueta **`FEED-SENSITIVE`** y se reporta; es un hallazgo descriptivo que **no bloquea** la Puerta 2 ni cambia el gate de fills.

### 2.5 Nulos y multiplicidad

| Familia | Contraste | H0 | Alternativa | Prueba | Corrección |
|---|---|---|---|---|---|
| Primaria | `C_base` vs ledger archivado | Fuera de tolerancia | Dentro de tolerancia | Equivalencia determinista (4/4) | Ninguna: es una sola comprobación |
| 2×2 | `Δ_feed` | 0 | ≠ 0 | Bootstrap bilateral | Holm sobre 3 |
| 2×2 | `Δ_config` | 0 | ≠ 0 | Bootstrap bilateral | Holm sobre 3 |
| 2×2 | Interacción | 0 | ≠ 0 | Bootstrap bilateral | Holm sobre 3 |

- La primaria **no usa p-value**: es un gate de reproducción con tolerancias congeladas. El nulo es “fuera de tolerancia”; el PASS es “las cuatro dentro”.
- Si se ejecuta el 2×2, tiene **tres contrastes**; se aplica **Holm–Bonferroni** con α familiar 0,05. Se reportan p crudos y ajustados; solo los ajustados se usan para cualquier afirmación de feed/config/interacción.
- Si se ejecuta, el 2×2 es **descriptivo**: ningún resultado promueve una config, rescata `C_base` ni sustituye la Puerta 2. Un p ajustado <0,05 no es una promoción. El 2×2 **no bloquea** la Puerta 2.
- No se añaden brazos, celdas, subgrupos ni ventanas después de ver los datos. Cualquier contraste extra es descriptivo y no elegible; Holm no lo rescata.

### 2.6 PASS / FAIL / STOP de la Puerta 1

- **PASS:** `C_base` cumple 38/38 firmas, ±1 USD, ±0,01 PF y ±1 % DD; integridad completa. Las sensibilidades de feed se reportan, pero no cambian el PASS.
- **FAIL:** `C_base` no reproduce el ledger o no produce 37 fills/+670,14 con el mismo clasificador.
- **STOP-1A:** FAIL de `C_base` → **STOP de la comparación “viva vs original”**; no se abre H1 ni se gastan 5.002. La Puerta 2 es independiente y puede ejecutarse por separado si se autoriza, pero no se presenta como “vs original” sin baseline reproducido.
- **STOP-1B:** hash/sesiones/código no coinciden, falta una ventana, el replay no es determinista o se sustituyó el feed de `C_base` → `VOID`.
- **STOP-1C:** `C_base` PASS pero `C_raw`/`C_adj` marcan `FEED-SENSITIVE` (el signo de `L−C` cambia entre feeds) → se reporta como sensibilidad; **no bloquea** la Puerta 2.
- **STOP-1D:** se añade, quita o cambia un brazo, una ventana, un coste o el fill después de la primera corrida → `VOID`.

**Resultado de la corrida válida (2026-12-04):** `C_base` **PASS de reproducción**: 38/38 firmas, máximo |Δ| = 0; +661,44 USD; PF 1,13; DD 1.967,82. `L_base`: 72 ops, +1.481,62 USD, PF 1,17, DD 2.054,46. La Puerta 2 sigue **no ejecutada**.

### 2.7 Comando real y rutas de la revisión `C_base`

**Runner real:** `reports/backtest/run_cbase_vs_manual_20261204.py` (creado y ejecutado en esta revisión). Corre offline, no abre la DB, no llama a la API, no reinicia el 8765, no escribe configuración y no usa H1.

**Fuentes y rutas (sin perfiles nuevos):**

| Brazo | Fuente | Feed | Fill |
|---|---|---|---|
| `C_base` | `docs/protocolo_backtest.lock.json#settings` | `data/bars.csv`, `series_mode=adjusted` | `next_open` |
| `L_base` | `profiles/live_8765/config.json` + `execution.fill_model=next_open` | `data/bars.csv`, `series_mode=adjusted` | `next_open` |
| `C_raw` | `C_base` + feed raw | `data/real/bars_mnq_nq_es_1m.csv` | `next_open` |
| `C_adj` | `C_base` + feed roll-adjusted | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` | `next_open` |

`C_raw`, `C_adj`, `L_raw` y `L_adj` son **sensibilidades opcionales**. No forman parte del comando primario y no bloquean la Puerta 2. El 2×2 completo no es un prerequisito de la Puerta 2.

Comando primario (2 brazos × W1–W6, 12 ejecuciones):

```bash
python reports/backtest/run_cbase_vs_manual_20261204.py --workers 6
```

Salidas:

- `reports/rentabilidad_8765_vs_original_20261204/resultados.json`
- `reports/rentabilidad_8765_vs_original_20261204/INFORME.md`

**Qué hace el runner:** carga `C_base` y `L_base` con el mismo feed archivado; ejecuta W1–W6 con `allow_holdout=False`; reconcilia `C_base` firma a firma contra `reports/backtest/p2_w1_w6_confirm.json` (`signal_id`, entrada, salida, dirección, qty, precios, P&L, `exit_reason`); reporta métricas agregadas y por ventana, señales comunes y bootstrap por sesión; aborta si cambian los hashes de lock/config/feed/ledger, si las sesiones no suman 362 o si la última sesión alcanza H1.

**Nota de ejecución:** la primera invocación abortó con `TypeError` al serializar el PF `None` de W4; no escribió JSON/MD ni se usó para elegir parámetros. Se corrigió el formateo y se añadió caché por ventana; settings, feed, ventanas, costes y brazos no cambiaron. La corrida válida reprodujo **38/38 firmas y +661,44**; el fallo fue de presentación, no de datos.

**Sensibilidades:** se ejecutan aparte, con el patrón de `reports/backtest/compare_raw_adjusted_w4_w6.py`, solo si hace falta interpretar el efecto del ajuste de roll. No cambian el PASS de `C_base` ni el gate de la Puerta 2.

---

## 3. Puerta 2 — Auditoría de fill y ledger ejecutable

### 3.1 Pregunta e hipótesis

**Pregunta:** en las **72 señales** de 0,33, con datos tick/quote y una orden a mercado en la apertura siguiente, ¿se llena al menos **65/72 (90 %)** y el ledger ejecutable conserva **≥4.406,18** a 1×, sin contar no-fills ni usar `signal_price`?

- **HG2-P (primaria):** `fill_rate ≥ 0,90` **y** `net_exec_1x ≥ 4.406,18`.
- **HG2-R (riesgo):** `net_exec_2x > 0` **y** `DD_2x ≤ 2.000`.
- **HG2-C (calibración):** el fill rate del shadow de 30 sesiones no difiere del audit histórico en más de **10 pp**.
- **H0-G2-P:** `fill_rate < 0,90` **o** `net_exec_1x < 4.406,18`.
- **H0-G2-R:** `net_exec_2x ≤ 0` **o** `DD_2x > 2.000`.
- **H0-G2-C:** `|fill_rate_shadow − fill_rate_audit| > 0,10` → no se puede usar el shadow para validar el modelo; `INCONCLUSO/STOP`.

La Puerta 2 **no es un test de significación**: es un gate de ejecución con umbrales congelados. Un fill rate de 65/72 es el mínimo; no se declara “estadísticamente significativo”.

### 3.2 Muestra y ventanas

- **Auditoría histórica:** las **72 señales** del ledger `retr33` (base viva + `or_retracement_pct=0,33`, `next_open`), exactamente las mismas de W1–W6. Ledger de referencia: `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_retracement.json`, variante `retr33` (72 trades). Los agregados y los 7 IDs no-fill legacy están en `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json#variants.retr33`; `raw_resultados_comparacion.json` no contiene `retr33`. Se congelan `signal_ts`, `entry_ts`, dirección, nivel, stop, target y cantidad antes de la primera captura. 72 señales, 65 fills, 7 no-fills, 4.406,18 híbrido, 1.724,38 DD, PF 1,6575.
- **Datos tick/quote:** deben cubrir cada `signal_ts`/`entry_ts` y la ventana de fill; si no cubren al menos el 90 % de las 72 señales, la Puerta 2 es **INCONCLUSO/STOP**. No se sustituyen por barras de 1 minuto ni por `signal_price`.
- **Shadow de calibración:** **30 sesiones consecutivas**, primera sesión hábil ≥ `2026-12-07`; se congelan las fechas exactas antes de la primera captura. No se eligen sesiones, horas ni regímenes. El shadow no es la muestra del gate; es la validación del modelo de fill.
- **Holdout H1:** sellado; no se usa. **W5/W6:** no son holdout limpio; no se usan para elegir el gate.

### 3.3 Reglas de fill (congeladas)

1. La señal 0,33 es una **orden a mercado** para la apertura siguiente (`next_open`); no es `signal_price`, no es límite y no es “si toca”.
2. Para cada señal, la ventana de fill es **0–60 segundos** desde `entry_ts` (apertura/primera barra). Se usan trades y quotes reales; no se sintetizan fills.
3. **Fill:** si hay ejecución ≥1 contrato dentro de la ventana, la señal cuenta como fill. Si la cantidad es parcial, se usa la cantidad llenada; el event fill rate cuenta la señal como fill si llenó ≥1 contrato; el quantity fill rate usa contratos llenados / planificados.
4. **No-fill:** si no hay ejecución en la ventana, o hay halt/auction sin print, o el libro no permite ejecutar, la señal es no-fill y **no aporta P&L**. No se cuenta como TP, no se reprecio, no se usa el precio teórico.
5. **Precio:** precio observado de la ejecución (VWAP de prints de la ventana) con slippage adverso de 1 tick por lado; si el precio observado ya es peor, se usa el observado. En 2×, slippage 2 ticks.
6. **Costes:** 0,62 USD por contrato y lado (1×); 1,24 USD (2×); fees se restan del neto.
7. **Parciales y cola:** se reportan distribución de cantidad llenada, partials, tiempo hasta fill, y markout 1/5/15 min. No se inventan fills para completar la cantidad.
8. **Subastas/halts:** se registran como evento; si impiden la ejecución, no-fill. Si el print de apertura es ambiguo, se marca `unclassifiable`; >10 % de señales unclassifiable → STOP/INCONCLUSO.
9. **Sin look-ahead:** el fill se decide solo con datos ≤ `entry_ts + 60 s`; no se usan barras posteriores para decidir si “habría llenado”.
10. **Una sola pasada:** no se prueba otra ventana, otro slippage, otro tamaño ni otro umbral después de ver los fills. Cualquier cambio invalida el lock.

### 3.4 Métricas

**Primarias (1×):**

| Métrica | Definición | Gate |
|---|---|---:|
| Event fill rate | señales con ≥1 contrato llenado / 72 | **≥0,90 (≥65/72)** |
| Neto ejecutable | Σ cantidad llenada × (salida − entrada) × 2,00 − fees; no-fills = 0 | **≥4.406,18** |
| PF ejecutable | ganancia bruta / |pérdida bruta| de los fills | reportar; no sustituye el neto |
| DD ejecutable | peak-to-trough de la curva de fills, capital 25.000 | reportar; gate de riesgo 2× |
| Win rate / expectancy | sobre fills, no sobre señales | reportar |
| No-fills | 72 − fills | reportar; no se cuentan como P&L |

**Riesgo 2×:** mismo ledger, comisión 1,24/lado y slippage 2 ticks; `net_2x > 0` y `DD_2x ≤ 2.000` para que el techo de mercado sea elegible.

**Secundarias descriptivas:** quantity fill rate, partials, slippage realizado vs modelado, tiempo hasta fill, markout 1/5/15 min, fill rate por hora/OR/régimen, y diferencia shadow−audit. Los subgrupos se reportan con IC; no rescatan el primario.

**Techo de mercado:** 6.429,92 es el máximo teórico con las 72 señales llenas al precio de modelo; **no** es el gate. El gate es 4.406,18 (suelo híbrido). Si el audit llena ≥90 % pero el neto es <4.406,18, FAIL; si llena ≥90 % y neto ≥4.406,18, hay **PASS-FILL**; el techo solo queda **elegible** con PASS-TECHO (riesgo 2× + shadow), nunca promovido.

### 3.5 Nulos y multiplicidad

| Familia | H0 | Alternativa | Regla | Corrección |
|---|---|---|---|---|
| Primaria fill | `fill_rate < 0,90` | `≥0,90` | 65/72 o más | Ninguna: un solo gate de proporción |
| Primaria neto | `net_1x < 4.406,18` | `≥4.406,18` | umbral determinista | Ninguna: co-primaria conjuntiva |
| Riesgo 2× | `net_2x ≤ 0` o `DD_2x > 2.000` | ambos pasan | umbral determinista | Ninguna: condición conjuntiva del techo |
| Calibración shadow | `|shadow − audit| > 0,10` | ≤0,10 | descriptivo | Ninguna; si falla, STOP/INCONCLUSO |
| Subgrupos | efecto = 0 | ≠0 | bootstrap/IC | Holm dentro de cada familia (hora, OR, etc.) |

- Las dos primarias (fill rate y neto) son **co-primarias conjuntivas**: deben pasar ambas; no hay alfa que repartir y no se corrige por multiplicidad entre ellas.
- El 2× es una **segunda condición conjuntiva** de riesgo; no es un test de superioridad. Si falla, el techo no es elegible.
- Los subgrupos (hora, OR, dirección) son descriptivos; si se hace una afirmación inferencial, se aplica **Holm** dentro de esa familia. No pueden rescatar el primario ni cambiar el gate.
- No se añaden señales, subgrupos, umbrales ni ventanas después de ver los fills. Cualquier análisis extra es descriptivo y no elegible.

### 3.6 PASS / FAIL / STOP de la Puerta 2

- **PASS-FILL:** `fill_rate ≥65/72` y `net_1x ≥4.406,18`. Es el gate de la Puerta 2; sin él, no hay techo. La Puerta 2 no espera al 2×2 completo; su gate es absoluto y no depende de la comparación viva-vs-original.
- **PASS-TECHO:** PASS-FILL + `net_2x >0` + `DD_2x ≤2.000` + shadow sin diferencia >10 pp. El techo de mercado queda elegible para el siguiente pre-registro; **no** se promueve.
- **FAIL-FILL:** `fill_rate <65/72` o `net_1x <4.406,18` → se usa el híbrido 4.406,18; **no** se compra 6.429,92.
- **FAIL-RISK:** PASS-FILL pero `net_2x ≤0`, `DD_2x >2.000` o shadow difiere >10 pp → el techo no es elegible; se queda el híbrido, se reporta el riesgo y no se promociona.
- **STOP-2A:** no hay ticks/cuotas para ≥90 % de las 72 señales → **INCONCLUSO/STOP**; el shadow no sustituye la auditoría.
- **STOP-2B:** >10 % de señales `unclassifiable` (halt, auction, quote ambiguo, sin print) → **STOP/INCONCLUSO**; no se imputan fills.
- **STOP-2C:** shadow vs audit difieren >10 pp → **STOP**; recalibrar el modelo, no mezclar.
- **STOP-2D:** se cambia una señal, un coste, la ventana de 60 s, el fill model o el tamaño después de la primera observación → `VOID`.
- **STOP-2E:** se usa `signal_price`, se cuentan no-fills, se reprecian las señales o se “completan” parciales → `VOID`.

### 3.7 Comando y ruta de la auditoría de fills (fase 0; no ejecutado)

**Ledger exacto.** La fuente de las 72 señales es `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_retracement.json`, variante `retr33` (`trades`, 72 elementos; SHA-256 `42ac9c2d18e6a7dd173483c1619e169d9b38fa769a44c23cb77dd87685c3c32c`). La configuración 0,33 congelada es `reports/comparacion_viva_vs_original_raw_20261204/viva_retr33_raw_next_open.json` (SHA-256 `b26fdcc1c796bb7cf502e95063ce8eee8388b7ece909a6815540462fa88eec41`). Los agregados y los 7 IDs no-fill legacy están en `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json#variants.retr33.legacy_entry_haircut` (SHA-256 `b08eea03174ecbfa50cf1a820cf1efed3565161d1b9acea795fea39392a41243`): 7 IDs, neto 2.023,74; `6.429,92 − 2.023,74 = 4.406,18`.

| Artefacto | Ruta | SHA-256 | Uso |
|---|---|---|---|
| Ledger 72 señales | `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_retracement.json#variants.retr33` | `42ac9c2d…c32c` | Entrada; no se añade ni quita ninguna señal |
| Config 0,33 | `reports/comparacion_viva_vs_original_raw_20261204/viva_retr33_raw_next_open.json` | `b26fdcc1…ec41` | Settings y niveles de la señal |
| Control legacy 65/7 | `reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json#variants.retr33` | `b08eea03…1243` | Cross-check, no input de fills |
| Quotes tick | `data/real/quotes/` | — | **No existe a 2026-12-04**; si falta o cubre <65/72, `STOP-2A` |
| Runner | `reports/autoloop/run_gate2_fill_audit_20261204.py` | — | **Ruta prevista; no existe todavía** |
| Salida | `reports/autoloop/gate2_fill_audit_20261204.json` | — | Resultado 1× y 2× en un solo JSON |

Comando congelado:

```bash
python reports/autoloop/run_gate2_fill_audit_20261204.py \
  --ledger reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_retracement.json \
  --variant retr33 \
  --config reports/comparacion_viva_vs_original_raw_20261204/viva_retr33_raw_next_open.json \
  --quotes-root data/real/quotes \
  --fill-window-seconds 60 \
  --expected-signals 72 \
  --cross-check reports/comparacion_viva_vs_original_raw_20261204/resultados_comparacion.json \
  --out reports/autoloop/gate2_fill_audit_20261204.json
```

**Guardas obligatorias del runner:** leer exactamente 72 trades y 72 `signal_id` únicos; usar solo prints/quotes con `entry_ts <= t <= entry_ts + 60 s`; no sustituir por barras de 1 minuto, `signal_price`, límites ni reprecios; contar como fill solo si se ejecuta ≥1 contrato; no-fills con P&L 0; parciales con la cantidad llenada; aplicar 1× (0,62/lado, 1 tick) y 2× (1,24/lado, 2 ticks) en la misma pasada. Debe contrastar el resultado con los 7 IDs legacy, pero **no** usarlos para decidir fills. Si `data/real/quotes` no existe o la cobertura es <65/72, debe salir con `STOP-2A` y no escribir un PASS.

**Shadow de 30 sesiones:** no se lanza con este comando. Requiere captura tick/quote desde la primera sesión hábil `>= 2026-12-07` y un runner de captura que tampoco existe; sus fechas y su comando se congelan antes de la primera captura, no después de ver fills. Este documento solo deja la regla, no una captura.

**Scripts que no son la Puerta 2:** `reports/autoloop/fill_audit_8765_20261126.py` audita fills de la DB paper contra `signal_price`; `reports/autoloop/audit_fills_retr30_tp30_20261128.py` usa barras de 1 minuto y el criterio `never_fillable_before_exit`; `reports/no_fill_filter_20261203/limit_fill_20261203.py` modela órdenes límite, no una orden a mercado `next_open`. Ninguno cumple la ventana tick/quote de 60 s ni sustituye este runner.

---

## 4. Secuencia, paradas globales y no rescate

### 4.1 Secuencia

1. **Puerta 1A:** `C_base` W1–W6; si FAIL, STOP de la comparación “viva vs original”; si PASS, baseline reproducido.
2. **Puerta 2:** auditoría de las 72 señales, independiente del 2×2; shadow de 30 sesiones solo para el techo. Si FAIL-FILL o FAIL-RISK, híbrido y no techo; si PASS-TECHO, elegible para el siguiente pre-registro.
3. **Puerta 1B (opcional):** `C_raw`/`C_adj`/`L_raw`/`L_adj` y 2×2 descriptivo; no bloquean la Puerta 2.
4. **Después:** solo un PASS de `C_base` y un PASS-TECHO de la Puerta 2 habilitan discutir el holdout H1 one-shot / 742 / 5.002; **no** los autorizan automáticamente. El holdout H1 sigue sellado.

### 4.2 Paradas globales

- Cualquier fallo de integridad (hash, sesiones, 72 señales, código, feed, holdout H1) → `VOID/STOP`.
- Cualquier cambio de config, código, feed, coste, ventana, umbral o fill después de la primera corrida → `VOID`; no se “arregla” y se vuelve a mirar.
- Cualquier lectura del holdout H1 → `VOID`.
- Cualquier intención de rescatar un FAIL con 0,34, TP3, filtro horario, `signal_price`, no-fills, 6.429,92 o “el que menos pierde” → **NO**; el gate es el gate.
- Si `C_base` falla, no se presenta la comparación como “viva vs original” y no se abre H1; la Puerta 2 puede ejecutarse por separado si se autoriza, sin usar el baseline como si estuviera reproducido.
- Si la Puerta 2 falla, no se compra el techo de 6.429,92; se queda el híbrido 4.406,18 y se reporta el FAIL.

### 4.3 Qué **no** autoriza este pre-registro

No autoriza ejecutar nada, ni paper, ni LIVE, ni forward, ni el holdout H1, ni cambiar el 8765, ni crear perfiles/captura/DB, ni promocionar 0,33. `can_execute=false` hasta autorización explícita del usuario. La Puerta 1 y la Puerta 2 son **gates de información**, no una estrategia aprobada.

---

## 5. Evidencia de no ejecución y estado del 8765

- **8765:** PID **16016**, `127.0.0.1:8765`, arranque **2026-11-25T17:16:56.8276027−06:00**, `paper`, `stopped`, `live_enabled=false`, broker `none`.
- **Config viva:** `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**; no se escribió, no se reinició, no se paró, no se reconfiguró.
- **No se abrió** la DB, no se llamó a la API, no se enviaron órdenes, no se creó captura ni feed, no se ejecutó replay en vivo ni forward. Esta revisión **sí** ejecutó un backtest offline `C_base` vs viva sobre datos archivados; salida en `reports/rentabilidad_8765_vs_original_20261204/`.
- **Resultado diagnóstico:** `C_base` **PASS 38/38** (máximo |Δ| = 0; +661,44; PF 1,13; DD 1.967,82); `L_base` 72 ops, +1.481,62, PF 1,17, DD 2.054,46. Informe: `reports/rentabilidad_8765_vs_original_20261204/INFORME.md`; detalle firma a firma: `reconciliation.csv`.
- **Holdout H1** (`2026-07-01 → 2026-10-30`) sigue **sellado**; no se leyó ni se deselló.
- **Este documento** era el único artefacto del acto original; el bloque §7 se materializó después en `docs/pre_registro_puertas_1_2_20261204.lock.json` (`schema=gates-1-2-preregistration-v1`, `can_execute=false`). Esta revisión redefine `C_base` como primario, añade el runner real y el informe de la campaña; no modifica el lock ni el bloque §7.

---

## 6. Fuentes

| Fuente | Uso |
|---|---|
| `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §3.1, §3.2, §4.2 | Definición de Puerta 1/2 y G0/G1 |
| `docs/INFORME_COMPARACION.md` / `reports/comparacion_viva_vs_original_raw_20261204/` | Ledger 0,33, 72 señales, 4.406,18, 6.429,92, W1–W6 |
| `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` | Original +670,14, ledger y límites |
| `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` | Contexto de gates y fills |
| `reports/reejecucion_original_raw_20261204/` | Reejecución previa de la original raw; contexto, **no** confirmación de este pre-registro |
| `reports/backtest/_manual_common.py` | `load_original()`, `ORIGINAL_FREQUENCY_PATCH`, `run_windows`, `aggregate` |
| `reports/backtest/_windows.py` | W1–W6 y validación de sesiones |
| `reports/backtest/run_cbase_vs_manual_20261204.py` | Runner offline `C_base` vs viva y reconciliación firma a firma |
| `reports/rentabilidad_8765_vs_original_20261204/INFORME.md` | Veredicto, Δ por ventana y mejoras priorizadas |
| `docs/protocolo_backtest.lock.json` | Settings canónicos de la original |
| `data/real/bars_mnq_nq_es_1m.csv` / `..._roll_adjusted.csv` | Feed raw / adj y hashes |

---

> **Nota de vigencia (revisión 2026-12-04):** el bloque §7 se conserva **byte-idéntico** como lock histórico. Su `primary_arm: "C_raw"` y sus cuatro brazos quedan **históricos**; la definición operativa revisada es `C_base` como primario y `C_raw`/`C_adj` como sensibilidades opcionales (§2.1–§2.7). No se usa §7 para decidir el primario de la Puerta 1.

## 7. Resumen machine-readable (para materializar el lock de ejecución)

```json
{
  "schema": "gates-1-2-preregistration-v1",
  "status": "pre_registered_not_executed",
  "can_execute": false,
  "date": "2026-12-04",
  "parent": "docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md",
  "gate_1": {
    "purpose": "native replay + 2x2 feed x config",
    "window": ["W1", "W2", "W3", "W4", "W5", "W6"],
    "sessions": 362,
    "arms": ["C_raw", "C_adj", "L_raw", "L_adj"],
    "fixed_fill": "next_open",
    "primary_arm": "C_raw",
    "primary_target": {
      "trades": 38,
      "net_next_open": 661.44,
      "pf": 1.1328,
      "dd": 1967.82,
      "tolerances": {"net_usd": 1.0, "pf": 0.01, "dd_pct": 1.0}
    },
    "secondary_reproduction": {"fills": 37, "net_exec": 670.14, "no_fills": 1, "no_fill_pnl": -8.7},
    "multiplicity": {"primary": "none", "secondary_2x2": "holm_3", "alpha": 0.05}
  },
  "gate_2": {
    "purpose": "fill audit and executable ledger",
    "signals": 72,
    "historical_fills": 65,
    "historical_no_fills": 7,
    "net_hybrid_1x": 4406.18,
    "market_ceiling_not_gate": 6429.92,
    "fill_window_seconds": 60,
    "shadow_sessions": 30,
    "shadow_start_rule": "first valid session >= 2026-12-07",
    "primary_gate": {"fill_rate_min": 0.90, "net_1x_min": 4406.18},
    "risk_gate": {"net_2x_min_exclusive": 0, "dd_2x_max": 2000.0},
    "multiplicity": {"primary": "none_conjunctive", "subgroups": "holm_within_family", "alpha": 0.05}
  },
  "stopping": {
    "gate_1_fail": "STOP; rebuild baseline; no gate 2; no H1; no 5002",
    "gate_1_feed_sensitive": "STOP before gate 2 pending decision",
    "gate_2_fail_fill": "use hybrid 4406.18; do not buy 6429.92",
    "gate_2_fail_risk": "market ceiling not eligible",
    "any_integrity_failure": "VOID",
    "h1": "sealed"
  },
  "source_hashes": {
    "live_config": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
    "original_lock": "55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c",
    "original_canonical": "87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708",
    "raw_bars": "1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a",
    "adjusted_bars": "1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f"
  }
}
```
