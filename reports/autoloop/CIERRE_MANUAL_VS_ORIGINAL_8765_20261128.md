# Cierre de misión: configuración manual viva en 8765 frente a la original establecida

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha de cierre:** 2026-11-28 05:22 UTC
**Ámbito:** configuración servida por el proceso 8765, su estado paper y los artefactos persistidos de rentabilidad.
**Modo:** solo lectura. No se envió ninguna orden, no se reinició el proceso, no se escribió en `profiles/live_8765/config.json`, en la DB ni en H1, y no se ejecutó modelo v2, backtest, replay ni forward/paper nuevos. La única escritura de este encargo es este informe y su sidecar `.sha256`.

---

## 0. Resumen ejecutivo

### 0.1 Qué se encontró

- El proceso **PID 16016** sigue vivo y escuchando en `127.0.0.1:8765`; el motor está **`stopped`**, en **`paper`**, sin posición y sin órdenes. La configuración se sirve, pero **no está operando** en este momento.
- La configuración servida por `GET /api/config` es **idéntica** a `profiles/live_8765/config.json` y al snapshot `reports/autoloop/audit_8765_20261128/config.json`. El hash crudo de la respuesta es `ca7629…c6a3`.
- Frente a la original efectiva hay **9 hojas diferentes**: 8 económicas y 1 operativa (`feed.replay_speed`).
- En la comparación limpia con el mismo fill (`next_open`), la manual gana **+820,18 USD** nominales sobre 25.000 USD en 362 sesiones, pero **pierde +86,64 USD de drawdown**, el PF sube sólo **+0,04** y el resultado **no es estadísticamente distinguible de cero** (`p=0,7288`; IC95 % `[−3.695,94; +5.247,44]`; N80 `27.071,7` sesiones).
- El número llamativo del dashboard (**+4.883,88 USD**) no es una mejora de estrategia: usa `signal_price`, un supuesto de ejecución no ejecutable, y el 82,5 % de ese neto procede de 9 fills fantasma. El `signal_price` del harness (**+4.550,66**) sobrestima el resultado limpio en **+3.069,04** (78,91 % del delta aparente).
- **Veredicto:** la configuración manual **no demuestra una mejora robusta de rentabilidad**; es **nominalmente mejor, estadísticamente indistinguible y peor en drawdown**. No se demuestra que sea peor en retorno, pero tampoco que sea mejor.
- La mejor propuesta de rentabilidad es **`retr30`** (`or_retracement_pct 0,382 → 0,30`), con **+2.809,48 USD** históricos y OOS positivo, pero `p=0,1396`, OOS reutilizado y sólo 12 operaciones OOS: **exige muestra nueva/forward y no es accionable ya**.
- La única acción de medida **accionable ya** es dejar de decidir con `signal_price` y usar `next_open`; no cambia el capital ni la configuración, pero evita atribuir al edge **+3.069,04** que son supuesto de fill.

**Fuente y régimen del resumen:** §5.2–§5.7; W1–W6, 25.000 USD, `next_open`; el live paper es `signal_price` y no es comparable; no hay forward. Las cifras son condicionales al dataset histórico.

### 0.2 Cifras clave (1×, W1–W6, 362 sesiones, 25.000 USD)

| Métrica | Original efectiva | Manual `next_open` | Delta manual − original |
|---|---:|---:|---:|
| Operaciones | 38 | 72 | +34 |
| Neto USD | 661,44 | 1.481,62 | **+820,18 (+124,0 %)** |
| Profit factor | 1,13 | 1,17 | +0,04 |
| Drawdown USD | 1.967,82 | 2.054,46 | **+86,64 (peor)** |
| Expectativa USD/op | 17,41 | 20,58 | +3,17 |
| OOS W5–W6 USD | −1.895,44 | −668,00 | +1.227,44 |
| OOS ops | 13 | 17 | +4 |

**Fuente y régimen de la tabla:** original en `resultados_original.jsonl` y `live_vs_original_final_20261126.json`; manual en `live_manual_vs_original_20261126.json`; W1–W6, 362 sesiones, 25.000 USD, `next_open`. Las filas OOS son W5–W6 reutilizado; **no son un forward**. Esta tabla es una comparación **condicional** al dataset histórico, no una medición forward de ninguna de las dos configs.

### 0.3 Propuestas en orden de prioridad

| # | Propuesta | Impacto punto | Confianza | Estado |
|---|---|---|---:|---|
| P0 | Medir y decidir con `next_open`, no con `signal_price` | 0 USD directos; evita **+3.069,04** de sobreestimación | Alta (ya medido) | **Accionable ya**, sin muestra nueva |
| P1 | `retr30`: `or_retracement_pct 0,382 → 0,30` | **+2.809,48 USD** vs manual `next_open`; DD 1.683,42 | Baja/media; `p=0,1396` | **Exige muestra nueva/forward** |
| P2 | Filtro tardío-tight (`entry_delay >150` y `stop/OR ≤0,25`) | Subconjunto de 9 ops: **+2.319,70 USD**; incremental vs manual **+838,08** | Muy baja; post hoc, n=9 | **Exige muestra nueva; hipótesis** |
| P3 | Modelo de ejecución v2 (límite marketable/pasivo, fills causales) | No medido; los límites ingenuos ya probados quedan por debajo de `next_open` | Baja | **Exige fase 0/muestra nueva** |
| P4 | `tp30`, `retr35`, `retr25`, `risk080`, `P1`, `min_stop`, `maxwidth_06` | Puntos atractivos, pero OOS negativo o DD peor | Negativa | **Descartadas** |

---

## 1. Qué se leyó y qué no se tocó

### 1.1 Lecturas realizadas

- `GET /api/health`: `status=ok`, versión `1.0.0`.
- `GET /api/status`: estado actual del motor, riesgo y posición.
- `GET /api/config`: `settings` activos, `defaults` y `mode`.
- `GET /api/stats`: 72 operaciones paper y agregados.
- Lectura de archivos: `profiles/live_8765/config.json`, `profiles/backtest_real/config.json`, `data/config.json`, `data/bars.csv`, y los artefactos de `reports/autoloop/` citados en §8.
- Comparación en memoria de `settings` contra la original efectiva; no se generó un archivo de diff nuevo.

### 1.2 Restricciones respetadas

| Restricción | Estado |
|---|---|
| POST/órdenes/cambios en 8765 | No se hizo ninguno |
| Restart del proceso 16016 | No se hizo |
| Escritura en config viva, DB o H1 | No se hizo |
| Edición de `data/config.json`, `data/bars.csv` o H1 | No se hizo |
| Modelo v2, backtest, replay, forward/paper nuevos | No se ejecutó |
| Lectura de la DB | No se abrió; las cifras DB se citan de artefactos persistidos y de `/api/stats` |
| Escritura permitida | Sólo este informe y su `.sha256` |

---

## 2. Configuración manual viva: estado y vigencia

### 2.1 Proceso y estado actual

| Campo | Valor leído |
|---|---|
| Proceso | `python`, PID **16016**, inicio **2026-11-25 17:16:56** (hora local del proceso) |
| Listener | `127.0.0.1:8765` |
| `/api/health` | `ok`, versión `1.0.0` |
| `/api/status` | `status=stopped`, `mode=paper`, `instrument=MNQ` |
| Sesión | `session_date=null` en la lectura actual y en el snapshot; última operación del ledger: **2026-06-17** |
| Posición/órdenes | `position=null`, `orders=[]` |
| Equity / P&L acumulado | **29.883,88 / +4.883,88 USD** |
| Drawdown máximo | **1.330,82 USD** (4,77 %) |
| `risk.blocked_reason` | **“Motor detenido”** |
| `/api/stats` | **72 ops, +4.883,88, PF 1,55, DD 1.330,82, win rate 47,22 %, fees 295,12** |

**Interpretación:** el proceso está vivo y sirve la configuración, pero el motor no está operando. “Corriendo ahora” significa **servidor activo**, no **forward en curso**. El dataset de la muestra llega al 2026-06-30, pero la última operación registrada es del **2026-06-17**; no hay operaciones nuevas desde entonces.

### 2.2 Config servida, archivo y snapshot

| Comprobación | Resultado |
|---|---|
| Hash crudo de `GET /api/config` | **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** |
| `GET /api/config.settings` == `profiles/live_8765/config.json` | **True** |
| `GET /api/config.settings` == `audit_8765_20261128/config.json.settings` | **True** |
| Hash del archivo vivo | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** |
| mtime del archivo vivo | **2026-11-26T00:37:37.678701+00:00** |
| Hash del snapshot API | **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** |

`settings` es la sección activa. `defaults` no es la configuración viva y no debe usarse como tal.

### 2.3 Desde cuándo está activa

- El archivo vivo tiene **mtime 2026-11-26 00:37:37 UTC**.
- El proceso arrancó **2026-11-25 17:16:56 (hora local)**, es decir, **antes** del mtime del archivo.
- No hay un timestamp de recarga en `/api/status`, `/api/config` ni en los logs consultados.
- La configuración ya era exactamente ésta en el snapshot del **2026-11-28** (hash crudo idéntico).

**Conclusión:** la configuración está vigente **al menos desde el snapshot del 2026-11-28**; el archivo se modificó el **2026-11-26**; el proceso arrancó el **2026-11-25**. **No consta el instante exacto de carga/recarga**, y no se infiere que estuviera activa desde el 25 ni desde el 26. Tampoco hay timestamps por parámetro: la vigencia conocida es la de la hoja completa, no la de cada cambio.

---

## 3. Original establecida

### 3.1 Definición registrada

La original establecida en los artefactos de la misión es:

```text
5/200/150/12, TP 3.0R, entry_reference=or_mid, entry_trigger=close, fill=next_open
```

No se reconstruye de memoria: está registrada en:

| Artefacto | Contenido |
|---|---|
| `profiles/backtest_real/config.json` | Perfil base del backtest; hash `8fd7cfa2…df4f` |
| `reports/autoloop/resultados_original.jsonl` | Fila `original_5_200_150_12`: 38 ops, **+661,44**, PF **1,13**, DD **1.967,82**; hash `bee126…9214` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | Referencia fija y comparación R3; hash `41012333…a340` |
| `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | Informe autoritativo previo; hash `aa9647…aa6b` |

### 3.2 Parche canónico 150/12

`profiles/backtest_real/config.json` contiene físicamente **210/24** en `strategy.setup_validity_minutes` y `strategy.retest_tolerance_ticks`. El runner aplica en memoria el parche canónico:

```text
risk.max_contracts = 5
risk.max_sl_ticks = 200
strategy.setup_validity_minutes = 150
strategy.retest_tolerance_ticks = 12
```

Por eso el diff correcto se hace contra la **original efectiva 150/12**, no contra el archivo crudo. Leer el archivo sin el parche produce un diff distinto y no representa la referencia que generó la fila `original_5_200_150_12`.

### 3.3 Original no es una config viva

La original **no está servida por el 8765** y **no tiene muestra live/paper propia**. Es una referencia de backtest persistida. No existe una ejecución paper de la original en el 8765 que pueda compararse con el dashboard como si fuera el mismo experimento.

**Declaración de registro y vigencia:** la original **sí está registrada** en los artefactos de §3.1; no es el caso de una config no registrada y no se reconstruye de memoria. **No tiene fecha de activación en 8765 porque nunca se sirvió allí.** La fila de referencia `original_5_200_150_12` consta generada con `ts=2026-11-25T01:36:42+00:00` en `resultados_original.jsonl`; eso fecha el artefacto, no una activación. Por tanto, “desde cuándo está activa la original” no consta: no está activa en 8765; sólo consta cuándo se registró la referencia.

`data/config.json` es un archivo separado (hash `9bf4f9c7…479f`); no se usó como original en este cierre ni se modificó.

---

## 4. Diferencia exacta y auditable

### 4.1 Método

Comparación de hojas de `GET /api/config.settings` contra `profiles/backtest_real/config.json` **después del parche canónico 150/12**, aplanando objetos a rutas `seccion.clave`. La comprobación de este cierre devolvió **9 hojas**. No se escribió ningún archivo de diff.

### 4.2 Las 9 diferencias

| # | Ruta | Manual viva | Original efectiva | Tipo | ¿Económica? | Fuente |
|---:|---|---|---|---|---|---|
| 1 | `execution.fill_model` | `signal_price` | `next_open` | Ejecución/contabilidad | **Sí** (supuesto de fill) | `GET /api/config.settings` vs original efectiva |
| 2 | `feed.replay_speed` | `8.0` | `4.5` | Operativa | No | Ídem |
| 3 | `risk.max_contracts` | `8` | `5` | Sizing | **Sí** | Ídem |
| 4 | `risk.max_sl_ticks` | `300` | `200` | Riesgo/stop | **Sí** | Ídem |
| 5 | `strategy.entry_reference` | `or_retracement` | `or_mid` | Entrada | **Sí** | Ídem |
| 6 | `strategy.entry_trigger` | `touch` | `close` | Entrada | **Sí** | Ídem |
| 7 | `strategy.retest_tolerance_ticks` | `24` | `12` | Entrada | **Sí** | Ídem |
| 8 | `strategy.setup_validity_minutes` | `210` | `150` | Entrada/frecuencia | **Sí** | Ídem |
| 9 | `strategy.tp_rr` | `2.0` | `3.0` | Salida | **Sí** | Ídem |

**Vigencia de la manual:** al menos desde el snapshot del 2026-11-28; archivo con mtime 2026-11-26; proceso arrancado 2026-11-25; instante exacto de carga/recarga no registrado (§2.3). **Vigencia de la original:** no aplica como config viva; no está servida por 8765; su referencia se registró con `ts=2026-11-25T01:36:42+00:00` en `resultados_original.jsonl` (§3.3). **Vigencia por parámetro:** no hay timestamp individual; la vigencia conocida es la de la hoja completa, no la de cada cambio.

### 4.3 Sin diferencias

No difieren, entre otros:

- `strategy.or_retracement_pct = 0.382` (la propuesta `retr30` cambiaría este valor; hoy no está cambiado).
- `risk.risk_per_trade_pct = 1.0`, `risk.max_trades_per_day = 3`, `risk.max_concurrent_positions = 1`, `risk.min_stop_or_ratio = 0.0`.
- ORB: `09:00–10:00`, `America/New_York`, `max_width_pct = 1.2`.
- SMT: enabled, `pivot_depth=5`, `window_minutes=60`, `tolerance_ticks=8`, `min_break_ticks=2`, `validity_minutes=120`, `detect_tf=1m`, `require_recovery=true`.
- `strategy.confirm_tf=15m`, `require_close_breakout=true`, `breakout_buffer_ticks=2`, `min_range_ticks=10`, `use_smt=true`, `allow_reentry_after_false_breakout=false`, `retest_depth=1.0`.
- Comisiones/slippage y resto de `feed` y `execution`, salvo las hojas listadas.

### 4.4 Advertencia sobre `defaults`

`GET /api/config` devuelve `settings`, `defaults` y `mode`. `settings` es lo que el motor tiene cargado; `defaults` no es la config viva. Además, `defaults` **no coincide con el archivo crudo** `profiles/backtest_real/config.json` ni **exactamente con la original efectiva**: sus valores 150/12 para `setup_validity_minutes`/`retest_tolerance_ticks` sí coinciden con la original, pero difiere en `feed.provider` (`simulated` vs `csv`) y `feed.replay_speed` (`2.5` vs `4.5`). Por eso la original se construye del perfil + parche canónico, no de `defaults`. No se debe usar `defaults` como “config actual” ni como original completa.

---

## 5. Valoración de rentabilidad

### 5.1 Etiquetas y comparabilidad

| Etiqueta | Qué es | Fill | Muestra | Uso |
|---|---|---|---|---|
| **Original** | Backtest de la original efectiva, fila `original_5_200_150_12` | `next_open` | 38 ops, W1–W6 | Baseline reconstruido; **no live** |
| **Manual `next_open`** | Re-run de la config manual con fill ejecutable | `next_open` | 72 ops, W1–W6 | **Comparación justa** |
| **Manual `signal_price`** | Re-run de la config manual con fill teórico | `signal_price` | 72 ops, W1–W6 | Sólo contabilidad; no ejecutable |
| **Live paper 8765** | Ledger paper servido por `/api/stats` | `signal_price` del motor | 72 ops | **No comparable** con la original |
| **Original live/paper** | No existe | — | — | **Hueco** |
| **Forward de cualquiera** | No existe | — | — | **Hueco** |

La comparación válida es **Manual `next_open` vs Original `next_open`**. Ninguna de las dos tiene forward. La muestra W1–W6 es la misma en ambos brazos, pero fue usada para seleccionar variantes; el OOS W5–W6 también fue reutilizado.

### 5.2 Comparación principal 1×

| Brazo | Ops | Neto USD | PF | DD USD | Expectativa USD/op | Win rate | Fuente |
|---|---:|---:|---:|---:|---:|---:|---|
| Original `next_open` | 38 | **661,44** | 1,13 | **1.967,82** | 17,41 | 31,58 % | `improvement_proposals_20261126_1x.json` / `resultados_original.jsonl` |
| Manual `next_open` | 72 | **1.481,62** | 1,17 | **2.054,46** | 20,58 | 47,22 % | `live_manual_vs_original_20261126.json` / `improvement_proposals_20261126_1x.json` |
| Manual `signal_price` | 72 | 4.550,66 | 1,58 | 1.330,82 | 63,20 | 47,22 % | `improvement_proposals_20261126_1x.json` |
| Live paper 8765 | 72 | **4.883,88** | 1,55 | **1.330,82** | 67,83 | 47,22 % | `GET /api/stats` + auditoría DB persistida |

**Delta limpio manual − original:** **+820,18 USD** (+124,0 % sobre 661,44), **+3,28 % del capital inicial**, **+2,27 USD/sesión**. PF **+0,04**; DD **+86,64 peor**; expectativa **+3,17 USD/op**. El live paper no entra en el delta: es otra ruta de ejecución y no tiene original live.

**Naturaleza del resultado:** es un **backtest condicional a W1–W6**, no una medición forward. La original no tiene muestra live/paper propia y ninguna de las dos tiene forward; por eso el +820,18 se presenta como **estimación condicional**, no como resultado medido en producción. La fuente y el régimen están en la columna `Fuente` y en §5.1; las cifras OOS son W5–W6 reutilizado.

### 5.3 Estrés de costes 2×

**Fuente y régimen:** `live_vs_original_x2_20261126.json`; W1–W6, coste 2×, 25.000 USD. No es una comparación pareada por operación.

| Brazo | Ops | Neto USD | PF | DD USD | OOS W5–W6 USD | OOS ops |
|---|---:|---:|---:|---:|---:|---:|
| Original `next_open` | 38 | **347,38** | 1,07 | **2.064,14** | −2.018,38 | 13 |
| Manual `next_open` | 72 | **1.014,74** | 1,11 | **2.284,92** | −780,00 | 17 |
| Delta manual − original | +34 | **+667,36** | +0,04 | **+220,78** | +1.238,38 | +4 |

La comparación 2× **no es pareada**: 17 ops manuales frente a 13 originales; el delta es agregado, no un contraste por operación. A 2× **ambos incumplen el gate de DD < 2.000 USD**: original 2.064,14 y manual 2.284,92. El manual gana menos que a 1× y conserva peor DD. No hay evidencia de que el edge sobreviva al estrés de costes con margen de riesgo.

### 5.4 Incertidumbre y potencia

**Fuente y régimen:** `power_forward_3brazos_20261126.json`; bootstrap por sesión (bloque 20, 10.000 remuestras), W1–W6. Son cifras derivadas, no observadas en un forward.

| Medida | Valor |
|---|---:|
| Delta 1× | +820,18 USD |
| `p` two-sided | **0,7288** |
| IC95 % del delta | **[−3.695,94; +5.247,44]** |
| N80 | **27.071,7 sesiones** |
| Ops equivalentes al N80 | **≈5.384 ops** al ritmo actual (72/362) |
| MDE80 a 362 sesiones | ≈9.888,63 USD (referencia del informe previo) |

El IC95 % incluye cero y es muy ancho: contiene una pérdida de 3.696 USD y una ganancia de 5.247 USD. El punto estimado +820,18 es **3,28 % del capital** en 362 sesiones, pero la incertidumbre es **varias veces mayor que el efecto**. No hay potencia para afirmar una mejora; tampoco para afirmar inferioridad en retorno.

### 5.5 Out-of-sample W5–W6

**Fuente y régimen:** `live_manual_vs_original_20261126.json` (1×), `live_vs_original_x2_20261126.json` (2×) y `improvement_proposals_20261126_1x.json` para `signal_price`; W5–W6, reutilizado en selección, no holdout limpio.

| Brazo | 1× OOS | 2× OOS | Ops OOS 1×/2× |
|---|---:|---:|---:|
| Original | **−1.895,44** | **−2.018,38** | 13 / 13 |
| Manual `next_open` | **−668,00** | **−780,00** | 17 / 17 |
| Manual `signal_price` | +251,26 | +17,00 | 17 / 17 |

- Ambos brazos **pierden** en OOS. El manual pierde menos (+1.227,44 a 1×; +1.238,38 a 2×), pero **no gana**.
- El `signal_price` cambia el signo del OOS a +251,26 (1×) y +17,00 (2×). Es exactamente el tipo de artefacto que produce un fill teórico: no es evidencia de edge.
- W5–W6 fue reutilizado en la selección de variantes; **no es un holdout limpio**.

### 5.6 De dónde viene el delta: puente aritmético

**Fuente y régimen:** `live_manual_vs_original_20261126.json` para el puente 1× y `COBERTURA_SENALES_8765_20261128.md`/`coverage_signals_8765_20261128.json` para tardías/tight; W1–W6, 362 sesiones, 25.000 USD, `next_open`. Son P&L históricos, no forward.

El delta de +820,18 se descompone sin imputar P&L:

| Componente | Ops | Neto manual | Neto original | Contribución al delta |
|---|---:|---:|---:|---:|
| Señales comunes | 32 | **−661,56** | **+2.019,18** | **−2.680,74** |
| Sólo manual | 40 | **+2.143,18** | 0 | **+2.143,18** |
| Sólo original | 6 | 0 | **−1.357,74** | **+1.357,74** (evitar sus pérdidas) |
| **Total** | 72 / 38 | **1.481,62** | **661,44** | **+820,18** |

Lectura:

- En las **32 señales que ambos toman**, la manual rinde **−2.680,74 menos** que la original. No es una mejora de entrada en señales compartidas.
- La ventaja aparente viene de **40 señales extra** (+2.143,18) y de **evitar 6 pérdidas originales** (+1.357,74). Es **cobertura y evitación**, no mejor ejecución.
- De las 40 extra: **13 tardías** aportan **+2.479,06** y **27 tempranas** pierden **−335,88**. Sin las 13 tardías, la manual `next_open` queda en **−997,44**.
- Las **9 tardías-tight** aportan **+2.319,70**; sin ellas, la manual queda en **−838,08**. Ese subconjunto es **post hoc, n=9**, con `p=0,0415` sin corregir, top-3 52,46 % y top-5 80,66 %. No es una descomposición causal preespecificada.
- El signo positivo del total es, por tanto, **frágil y concentrado**: no es un edge ancho.

### 5.7 Por qué el número live no es comparable

**Fuente y régimen:** `GET /api/stats` y auditoría DB persistida para el ledger live; `improvement_proposals_20261126_1x.json` para el harness `signal_price`; `COBERTURA_SENALES_8765_20261128.md` para los fills fantasma. Régimen: paper replay, no forward.

| Hecho | Cifra | Implicación |
|---|---:|---|
| Neto live paper | +4.883,88 | No es un forward; es el ledger paper del motor con `signal_price` |
| Neto harness `signal_price` | +4.550,66 | Tampoco es ejecutable |
| Efecto fill (`signal_price` − `next_open`) | **+3.069,04** | **78,91 %** del delta aparente contra la original |
| Fills fantasma | **9** | **+4.028,88**, **82,5 %** del neto DB |
| Diferencia DB vs harness `signal_price` | +333,22 | No se usa en el puente; el puente pareado es R3 |

El dashboard **no demuestra** que la config manual gane +4.883,88: demuestra que el motor paper, con un supuesto de fill favorable y 9 fills no ejecutables, registró ese número. Para decidir, se usa `next_open`.

### 5.8 Muestras y regímenes ausentes

| Elemento | Estado | Consecuencia |
|---|---|---|
| Original live/paper | **No existe** | No se puede comparar dashboard contra dashboard |
| Forward de la manual | **No existe** | El +820,18 es backtest, no validación |
| Forward de la original | **No existe** | Tampoco hay baseline forward |
| OOS independiente | **No existe**; W5–W6 reutilizado | El OOS positivo de `retr30` no confirma |
| H1 (2026-07-01 → 2026-10-30) | **No se abrió** | Sigue intacto; no hay muestra de confirmación |
| Modelo v2 | **No ejecutado** | Sin evidencia de fills reales |
| Atribución causal por parámetro | **No identificada** | Los brazos no son factoriales; no se aísla 210 vs 150, 24 vs 12, touch vs close, etc. |

No se imputa P&L ni se rellenan muestras. Cuando no hay muestra, el resultado se presenta como **condicional**, no como medición.

### 5.9 Veredicto

**La configuración manual es nominalmente mejor, estadísticamente indistinguible y peor en drawdown. No demuestra una mejora robusta de rentabilidad.**

- **Mejora:** no demostrada. `+820,18` con `p=0,7288`, IC95 % que cruza cero y N80 de 27.071,7 sesiones no sostiene una mejora. El PF apenas cambia (+0,04).
- **Empeora:** no demostrado en retorno; el signo es positivo. **Sí empeora en DD** (+86,64 a 1×; +220,78 a 2×), y a 2× ambos incumplen el gate de 2.000.
- **Indistinguible:** es la lectura correcta para el retorno. El efecto es grande en porcentaje (+124 %) pero pequeño en USD y ruidoso; la evidencia no permite separarlo de cero.
- **Parte no atribuida:** el puente aritmético explica el **100 % del delta** (+820,18); **no hay un monto de P&L sin atribuir**. Lo que **no está atribuido es la causa**: no se aísla cuánto aporta cada parámetro (210 vs 150, 24 vs 12, touch vs close, `or_retracement` vs `or_mid`, sizing, TP) porque los brazos no son factoriales. Tampoco está atribuida la **validez externa**: no hay forward ni original live. El +2.143,18 de las 40 extra no es homogéneo: 13 tardías lo sostienen y 27 tempranas lo reducen. Cualquier reparto causal por parámetro sería una conjetura, no una medición.

Si se obliga a una decisión binaria con el criterio “mejora demostrada”: **no**. Con el criterio “empeora el retorno”: **no demostrado**. Con el criterio “es indistinguible y añade DD”: **sí**.

---

## 6. Propuestas priorizadas por rentabilidad

> **Regla:** esta lista es de **validación**, no una autorización para cambiar el 8765. Ninguna propuesta se aplica en este encargo. La prioridad es por impacto esperado en rentabilidad; cuando el p-valor/IC no permite afirmar, se declara. “Accionable ya” significa sin muestra nueva y sin cambio de estrategia; “exige muestra nueva” significa que no debe adoptarse con la evidencia actual.

### 6.1 Prioridad 0 — medir con `next_open` (accionable ya, no es alpha)

| Campo | Valor |
|---|---|
| Regla | Toda evaluación, dashboard y decisión usa **`next_open`**; `signal_price` queda sólo como contabilidad |
| Cambio de config | **Ninguno** |
| Evidencia | Efecto fill **+3.069,04** (78,91 % del delta aparente); 9 fills fantasma = **82,5 %** del neto DB; OOS `signal_price` +251,26 vs `next_open` −668,00 |
| Fuente | `live_manual_vs_original_20261126.json` (R3) y `improvement_proposals_20261126_1x.json`; W1–W6, 1×; no forward |
| Impacto en P&L | **0 directo**; cambia el neto reportado de 4.550,66 a **1.481,62** y el DD de 1.330,82 a **2.054,46** |
| Riesgo | Ninguno de capital; riesgo de decisión: revela que el edge es menor |
| Validación | Ya medido en W1–W6; no requiere muestra nueva |
| Estado | **Accionable ya**, sin tocar 8765 |

No es una mejora de estrategia; es la condición para no atribuir al edge lo que es un supuesto de ejecución. **Si sólo se hace una cosa ahora, es ésta.**

### 6.2 Prioridad 1 — `retr30` (primera validación, no adopción)

| Campo | Valor |
|---|---|
| Parámetro | `strategy.or_retracement_pct` |
| Valor actual → propuesto | **0,382 → 0,30** |
| Otros cambios | Ninguno; mismo `next_open` |
| Muestra | **68 ops**, 1×; 12 ops OOS |
| Fuente | `audit_8765_20261128/retr30_forward_evidence_20261128.json` y `propuestas_rentabilidad_20261126.json`; W1–W6, `next_open`; OOS reutilizado |
| Neto 1× | **4.291,10 USD**; delta vs manual `next_open` **+2.809,48**; PF **1,67** |
| DD 1× / 2× | **1.683,42 / 1.750,84 USD**; ambos < 2.000 |
| OOS W5–W6 | **+610,04** (1×) / **+546,58** (2×) |
| Señal | **`p=0,1396`**; IC95 % **[−962,15; +6.526,19]**; no significativo |
| Potencia | N80 **1.286,5 sesiones** / **≈242 ops**; el OOS de 12 ops no confirma |
| Concentración | W3 −1.354,60; W4 concentra 3.585,78; OOS 12 ops |
| Riesgo | p no concluyente; OOS reutilizado; 2× cerca del gate; sin forward; una sola tecla pero interactúa con entrada/TP/sizing |
| Validación futura | Pre-registro de 3 brazos C/L/R, `next_open`, 1×/2×, N80 ≈1.287 sesiones; OOS independiente; DD <2.000; p<0,05 corregido; fills/no-fills |
| Estado | **Exige muestra nueva/forward; no accionable ya** |

Es la **mejor candidata de rentabilidad** de la lista: mayor delta punto, OOS positivo y DD menor que la manual. Pero **no es una mejora demostrada**: el p-valor es 0,1396, el OOS se usó en selección y la muestra OOS es mínima. El pre-registro `PRE_REGISTRO_FORWARD_3BRAZOS_CAUSAL_20261128.md` ya existe; **no se ejecutó**.

### 6.3 Prioridad 2 — filtro tardío-tight (hipótesis post hoc, no adopción)

| Campo | Valor |
|---|---|
| Regla propuesta | Tomar sólo entradas con `entry_delay >150 min` **y** `stop/OR ratio ≤0,25`; requiere código, no es un parámetro existente |
| Muestra | **9 ops** de 72; subconjunto, no estrategia completa |
| Fuente | `COBERTURA_SENALES_8765_20261128.md` y `coverage_signals_8765_20261128.json`; post hoc, W1–W6 |
| P&L del subconjunto | **+2.319,70 USD**; **incremental vs manual `next_open`: +838,08** (sin las 9, manual = −838,08) |
| Métricas | avg R **+0,937**; 8/9 ganadoras; 6/6 ventanas positivas; OOS **+1.332,14** |
| Señal | `p=0,0415` **sin corregir**; post hoc; top-3 52,46 %; top-5 80,66 % |
| Riesgo | Sobreajuste por n=9 y selección; thresholds elegidos después de ver datos; puede eliminar la mayoría de operaciones; sin 2×/DD; sin forward |
| Validación futura | Pre-registrar thresholds exactos y N80; forward/shadow independiente; 1×/2×; DD; corregir por múltiples comparaciones; confirmar sólo si sobrevive fuera de muestra y con n suficiente |
| Estado | **Exige muestra nueva; hipótesis, no evidencia confirmatoria** |

El +2.319,70 **no es un delta incremental**: es el P&L de las 9 operaciones del subconjunto. Si se aplicara como filtro, el portafolio resultante tendría ese neto, no “manual + 2.319,70”. El incremental correcto es **+838,08**, y la confianza es muy baja.

### 6.4 Prioridad 3 — modelo de ejecución v2 (fase 0, no estrategia)

| Campo | Valor |
|---|---|
| Regla | Reemplazar el fill teórico por un modelo causal: límite marketable con cap, límite pasivo con TTL, no-fill contabilizado y selección adversa |
| Evidencia histórica | Los límites ingenuos ya probados quedan **por debajo** de `next_open`: TTL15 **350,08**; TTL30 **898,02**; TTL60 **1.143,50** (63 ops, 9 no-fills) vs `next_open` **1.481,62** |
| Fuente | `improvement_proposals_20261126_1x.json`; W1–W6, 1×; no v2 ejecutado |
| Impacto | **No medido** para v2; la evidencia de límites simples es negativa |
| Riesgo | No-fills, selección adversa, menor neto; complejidad operativa |
| Validación | Fase 0 con datos tick a tick; reconstruir fills; comparar ambos brazos con `next_open`; después forward; confirmar sólo si mejora neto **y** DD sin no-fills ocultos |
| Estado | **Exige fase 0/muestra nueva; no accionable ya** |

No es una fuente de alpha por sí misma; es una condición para que el P&L sea ejecutable. No se ejecutó el modelo v2.

### 6.5 Descartes explícitos

**Fuente de los descartes:** `propuestas_rentabilidad_20261126.json` y `improvement_proposals_20261126_1x.json`; W1–W6, 1×, `next_open`. No son propuestas: se excluyen por OOS negativo, DD peor o falta de señal, y **no se les asigna medición futura** porque no se recomienda abrirlos.

| Candidato | Cambio | Punto vs manual | Por qué no |
|---|---|---:|---|
| `retr35` | `or_retracement_pct 0,382 → 0,35` | +3.803,38 | OOS **−258,40**; PF OOS 0,85; el punto no compensa el OOS negativo |
| `retr25` | `0,382 → 0,25` | +3.735,28 | OOS **−217,04**; no sobrevive fuera de muestra |
| `tp30` | `tp_rr 2,0 → 3,0` | +2.036,54 | OOS **+1,00** (PF 1,00); DD 1.756,52; dominado por `retr30` (menor neto, mayor DD, OOS plano) |
| `retr30_tp30` | 0,30 + TP 3,0 | +2.445,00 | DD **2.374,48**, peor que el gate; no |
| `risk080` | riesgo 1,0 → 0,80 % | +1.432,84 | OOS **−91,04**; sólo reduce DD, no crea edge |
| `P1` | 5/200/210/24, TP3, `or_mid/close` | +510,64 | OOS **−1.875,44**; no se propone |
| `min_stop` | `min_stop_or_ratio 0 → 0,25` | +371,96 | OOS **−681,66**; sin señal |
| `maxwidth_06` | `max_width_pct 1,2 → 0,6` | +940,12 | OOS **−1.403,02**; post hoc |
| `excl_1200` | exclusión 12:00–14:00 | Negativo en la viva 8/300 | No se transfiere entre bases |
| `mc7`, `mc6`, `sl250` | 7/6 contratos; 250 ticks | −19,28 / −38,56 / +52,12 | Apalancamiento/riesgo, no edge |

No cambiar `max_contracts` ni `max_sl_ticks` aisladamente con esta muestra: son sizing/riesgo, no alpha; el DD ya falla a 2×. No promover `tp30`, `retr35`, `retr25`, `excl_1130` ni `min_stop` sin forward.

### 6.6 Recomendación de decisión

1. **Para rentabilidad:** no promover la configuración manual. No hay mejora demostrada. Mantener la original como baseline y **no subir tamaño**. La única candidata con punto y OOS positivos es `retr30`, pero **exige forward**; no es accionable ya.
2. **Para drawdown:** la original tiene menor DD a 1× (1.967,82 vs 2.054,46) y a 2× (2.064,14 vs 2.284,92), pero menor neto y peor OOS. Un rollback a original es una **decisión de riesgo**, no una mejora de rentabilidad: baja el neto 1× en **−820,18** y empeora el OOS (−1.895,44 vs −668,00). La decisión previa de rollback sigue siendo defendible si el criterio es DD, pero **no se reclasifica como mejora de rentabilidad**.
3. **Acción inmediata sin muestra:** corregir la medida a `next_open` (P0) y **no usar** +4.883,88 ni +4.550,66 como prueba de edge. No cambiar la config del 8765 en este encargo.
4. **Si se autoriza muestra nueva:** ejecutar el pre-registro de `retr30` (3 brazos C/L/R) antes de cualquier adopción. El filtro tardío-tight y v2 van después, con pre-registro propio.

---

## 7. Huecos y límites

- **Sin forward:** ni la manual ni la original tienen forward. El +820,18 es backtest; el live paper es un replay con `signal_price`.
- **Sin original live:** no hay ejecución paper de la original en el 8765; el dashboard no se compara con la original como si fuera el mismo experimento.
- **OOS reutilizado:** W5–W6 se usó en la selección de variantes; no es holdout limpio.
- **H1 intacto:** 2026-07-01 → 2026-10-30 no se abrió; no hay confirmación fuera de la muestra histórica.
- **Atribución causal:** no se aísla el efecto de cada uno de los 9 parámetros; los brazos no son factoriales. El puente explica el **total**, no la causa.
- **Subconjuntos post hoc:** 13 tardías y 9 tardías-tight se identificaron después de ver los datos; no son una regla preespecificada.
- **Vigencia:** no hay timestamp de recarga ni por parámetro; sólo se sabe que la config actual estaba en el snapshot del 28 y que el archivo se modificó el 26.
- **Estado actual:** motor `stopped`; `session_date=null`; no hay operaciones nuevas. “Corriendo” = servidor activo, no forward.
- **DB/H1:** no se abrieron en este turno. Las cifras DB se citan de artefactos persistidos y de `/api/stats`; no se imputó P&L.
- **Modelo v2:** no ejecutado; no hay evidencia de fills reales.
- **Muestra pequeña:** 38 ops originales, 72 manuales, 12/17 OOS; cualquier inferencia es frágil.

---

## 8. Fuentes y hashes

**Enlaces locales a las fuentes principales:** [config viva](../../profiles/live_8765/config.json) · [perfil original](../../profiles/backtest_real/config.json) · [snapshot API](audit_8765_20261128/config.json) · [snapshot estado](audit_8765_20261128/status.json) · [snapshot stats](audit_8765_20261128/stats.json) · [R3](live_manual_vs_original_20261126.json) · [2×](live_vs_original_x2_20261126.json) · [final](live_vs_original_final_20261126.json) · [potencia](power_forward_3brazos_20261126.json) · [retr30](audit_8765_20261128/retr30_forward_evidence_20261128.json) · [cobertura](COBERTURA_SENALES_8765_20261128.md) · [informe previo](INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md) · [decisión previa](DECISION_MANUAL_8765_20261128.md) · [pre-registro](PRE_REGISTRO_FORWARD_3BRAZOS_CAUSAL_20261128.md).

| Fuente | SHA-256 | Uso |
|---|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Config viva |
| `reports/autoloop/audit_8765_20261128/config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` | Snapshot crudo de `/api/config` |
| `reports/autoloop/audit_8765_20261128/status.json` | `f23e20738a3a29baecc040c78007bd683198b4be3382646be82fc20c5d21e142` | Snapshot de estado |
| `reports/autoloop/audit_8765_20261128/stats.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` | Snapshot de stats |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | Base original (210/24; parche 150/12 en memoria) |
| `reports/autoloop/resultados_original.jsonl` | `bee126582f5ec13c2dd8f014dca275408676195bcbf873ee9cb05ab436029214` | Fila `original_5_200_150_12` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Dataset W1–W6; no modificado |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | Archivo separado; no usado como original |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` | R3, agregados 1× y diff |
| `reports/autoloop/live_vs_original_x2_20261126.json` | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` | Agregados 2× |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` | 1×/2×, deltas y config |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` | N80, p e IC |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` | `retr30` 1×/2×/OOS/potencia |
| `reports/autoloop/COBERTURA_SENALES_8765_20261128.md` | `839524a39d9eb4583844113b156dab287eeb64583d2abfc43ec024a34d97df1d` | Cobertura y tardías/tight |
| `reports/autoloop/coverage_signals_8765_20261128.json` | `be1f3898ada0d4f5157c7c1e28f7234bc33f44be67aea9704d890eca695735c9` | Datos de cobertura |
| `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `aa96479da34e02cc580225124c0bec3eeaf7831dfc15de17a3e22ab59f28aa6b` | Informe autoritativo previo |
| `reports/autoloop/DECISION_MANUAL_8765_20261128.md` | `df5c1511f41f823c64804eb8ffec5c6c20fe2a6722122d949fab3dc02d3009ce` | Decisión previa de rollback/gates |
| `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_CAUSAL_20261128.md` | `62c7481f6d4922e52ec02a11312473c44dce322bf6cbcff5e74f2a1e215aada6` | Pre-registro C/L/R |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` | Variantes 1× y fills |
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` | Ranking de 33 variantes |

---

## 9. Verificación de este informe

- La comparación de las 9 hojas se ejecutó **en memoria** contra `GET /api/config.settings`; no se escribió ningún archivo de diff.
- `GET /api/config` crudo se verificó con `curl -sS http://127.0.0.1:8765/api/config | sha256sum` y coincide con el snapshot: **`ca7629…c6a3`**.
- `settings` coincide con `profiles/live_8765/config.json` y con el snapshot; `defaults` no se usó como config viva.
- No se envió POST, no se reinició el proceso 16016, no se escribió en la config viva, la DB ni H1.
- No se ejecutó modelo v2, backtest, replay ni forward/paper nuevos.
- Este informe se cerró con su sidecar `.sha256`; la comprobación `sha256sum -c` se ejecutó después de la última edición y devolvió **OK**.
- Los hashes de las fuentes de §8 se calcularon con `sha256sum`; no se modificaron.

## 10. Checklist de las cinco piezas exigidas

| Pieza | Dónde está en este informe |
|---|---|
| (a) Diferencias exactas, valor manual vs original, vigencia y declaración sobre la original registrada | §3.1, §3.3, §4.2 |
| (b) Rentabilidad con fuente y régimen por cifra; resultado condicional donde falta muestra propia | §0.2, §5.1–§5.7 |
| (c) Veredicto con tamaño del efecto, incertidumbre y parte del delta no atribuida | §5.9 |
| (d) Propuestas ordenadas con parámetro/regla, cambio, evidencia o hipótesis, riesgo, medición y estado | §6.1–§6.6 |
| (e) Fuentes leídas con rutas y hashes | §8 |

**Estado del encargo:** cerrado con los huecos declarados en §5.8 y §7. No hay una mejora de rentabilidad demostrada; la única acción inmediata es corregir la medida a `next_open`. Cualquier cambio de estrategia (`retr30`, filtro tardío-tight, v2) requiere muestra nueva y autorización explícita.
