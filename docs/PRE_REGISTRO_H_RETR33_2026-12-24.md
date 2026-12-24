# Pre-registro H-RETR33-2026-12-24 — `or_retracement_pct = 0,33` frente a la config viva

**Versión:** 1.1
**Fecha:** 2026-12-24
**Hipótesis:** `H-RETR33-2026-12-24`
**Estado:** pre-registrado, **no ejecutado**. Lock de ejecución:
`docs/pre_registro_h_retr33_20261224.lock.json` (SHA-256 de este documento v1.1 y de la
configuración congelada). No autoriza corridas, no cambia la config viva, no toca
`data/config.json`, no abre el holdout y no activa LIVE.
**Base:** config viva `profiles/live_8765/config.json` (SHA-256
`bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`), `paper`,
`live_enabled=false`, broker `none`, `next_open`.
**Investigación que lo motiva:** [INVESTIGACION_RENTABILIDAD_2026-12-24.md](INVESTIGACION_RENTABILIDAD_2026-12-24.md)
(borrador #1, §6).
**Protocolo de referencia:** [PROTOCOLO_BACKTEST.md](PROTOCOLO_BACKTEST.md) v1.2.

> **Revisión 1.1 (pre-ejecución, 2026-12-24):** se suben G6 y H4 de `max_drawdown`
> ≤ 2.000 / 2.500 USD a **≤ 8.750 USD (35 % de 25.000) en 1× y en 2×**. Motivo: alinear
> el gate de drawdown con el criterio de ranking de la investigación (§5.1: DD ≤ 35 %
> del capital inicial) y con la postura de riesgo que aceptó el dueño. Es una revisión
> **antes de ejecutar**: no se usó muestra nueva ni se vieron resultados nuevos. El
> resto de las puertas G y H no cambia. La v1.0 (G6 ≤ 2.000 USD, H4 ≤ 2.500 USD) queda
> como historial en el registro de cambios.

> Este pre-registro no demuestra que `0,33` sea rentable. Fija de antemano qué se va a
> medir, sobre qué muestra nueva, con qué umbrales y qué resultado obliga a rechazarlo.
> Su valor es que impide cambiar las reglas después de ver el backtest.

---

## 0. Respuesta corta

Se pre-registra una prueba confirmatoria de **`or_retracement_pct = 0,33`** frente a la
config viva **`0,382`**, con el resto de la configuración idéntico. La muestra es
**externa y nueva**: no usa W1–W6, no usa el holdout H1 de 85 sesiones (que sigue
**sellado** y no se abre), no usa 2024, no usa el burn-in y no reutiliza los forwards
existentes.

| Elemento | Regla |
|---|---|
| Endpoint primario | `Δnet_1×(0,33 − 0,382)` en USD, con `next_open`, `raw`, comisión 0,62/lado y slippage 1 tick |
| Brazos | Control `0,382` y tratamiento `0,33`; única diferencia: `strategy.or_retracement_pct` |
| Desarrollo | 250 sesiones evaluadas nuevas (≈ 1 año), 6 bloques de 42/42/42/42/41/41 |
| Holdout nuevo | Las 85 sesiones evaluadas siguientes, selladas hasta que el desarrollo pase todas las G |
| Holdout H1 existente | `2026-07-01 → 2026-10-30`, 85 sesiones: **sigue sellado y no se abre** |
| Decisión | PASS solo si pasan todas las G y todas las H; si no, se mantiene la config viva (`0,382`) |
| Rescate | `0,34` y `0,30` **no** se usan como rescate; no se reutiliza la muestra |

La evidencia que motiva la hipótesis es **in-sample** y no se usa como confirmación. En
desarrollo con la config viva `bb8d` (362 sesiones W1–W6, 2025-01-10 → 2026-06-30):

| Variante | Ops | Neto USD | PF | DD USD | ex-W4 | OOS W5+W6 | Sin top-5 | Coste 2× PF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `base` (`0,382`) | 83 | +469,16 | 1,02 | 6.329,52 | −3.696,20 | −1.956,20 | −4.751,74 | 0,95 |
| `retr33` (`0,33`) | 91 | +10.927,90 | 1,42 | 5.517,24 | +524,22 | −1.374,54 | +4.095,76 | 1,38 |
| `retr34` (`0,34`) | 86 | +11.942,26 | 1,50 | 5.110,54 | +2.441,68 | −594,60 | +5.277,88 | 1,45 |
| `retr30` (`0,30`) | 88 | +9.352,68 | 1,41 | 4.563,50 | −31,62 | −1.924,62 | +3.019,78 | — |

**Lectura honesta:** `retr33` sobrevive al coste 2× (PF 1,38, +9.643,42) y al drop-top-5
(+4.095,76), pero el OOS es negativo (−1.374,54), el ex-W4 es débil (+524,22) y la
muestra es in-sample. Por eso hace falta una muestra externa nueva y este pre-registro.

---

## 1. Reglas de pre-registro

1. Todo lo fijado aquí (ventana, configuración, métricas y umbrales) se decide **antes**
   de mirar el primer resultado de la muestra nueva.
2. El documento se congela con su SHA-256 en el lock de ejecución. Cualquier cambio
   sustantivo posterior exige **versión nueva** y una **muestra nueva**; no se puede
   reutilizar la muestra de esta versión.
3. El holdout nuevo **no se ejecuta** hasta que el desarrollo pase todas las puertas
   duras G1–G14. Si el desarrollo falla, el holdout queda sellado y no se inspecciona.
4. El holdout nuevo se ejecuta **una sola vez**. Solo se admite una segunda ejecución si
   la primera falló por un defecto técnico documentado (archivo corrupto, excepción),
   nunca para cambiar parámetros ni para "repetir por si acaso". Ambas se reportan.
5. No se optimizan parámetros en esta versión. Solo hay dos brazos y un endpoint
   confirmatorio. No se añaden celdas, subgrupos, bloques ni filtros después de ver los
   datos.
6. Los datos, la configuración efectiva, los hashes y los resultados crudos se archivan
   con cada ejecución. El CSV del proveedor no se versiona ni se redistribuye.
7. El holdout H1 existente (`2026-07-01 → 2026-10-30`, 85 sesiones) **no se abre** en
   este pre-registro. Es una muestra ya reservada y sellada; no se usa para confirmar ni
   para descartar `retr33`.

---

## 2. Pregunta y endpoint confirmatorio

**Pregunta:** en una muestra externa nueva, ¿`or_retracement_pct = 0,33` mejora el neto
ejecutable y el perfil de riesgo frente a la config viva (`0,382`), con las mismas
señales, costes y `next_open`?

**Endpoint primario único:** `Δnet_1×(0,33 − 0,382)` en USD, con `fill_model = next_open`,
`series_mode = raw`, comisión 0,62 USD por contrato y lado, y slippage 1 tick. Es el
único test inferencial.

**Hipótesis nula (H0):** `Δnet_1× ≤ 0`, o el IC95 % incluye cero, o falla una puerta
operativa.

**Hipótesis alternativa (H1):** `Δnet_1× > 0`, con límite inferior del IC95 % > 0 y
p unilateral < 0,025 (alfa 0,05 / 2 brazos).

No se añaden brazos, celdas, subgrupos ni bloques después de ver los datos. `0,34` y
`0,30` no se usan como rescate. Si `0,33` falla, no se promociona `0,34` ni `0,30` con
esta muestra.

**Familia y multiplicidad:**

| Contraste | Papel | Alfa |
|---|---|---:|
| `Δnet_1×(0,33 − 0,382)` | **primario confirmatorio** | 0,025 unilateral |
| `0,33` vs `0,34` | descriptivo, no rescate | sin alfa |
| `0,33` vs `0,30` | descriptivo, no rescate | sin alfa |
| Puertas G y H | condiciones operativas conjuntas | sin alfa adicional |

Solo hay **un** contraste confirmatorio. Las puertas operativas no son tests de
superioridad y no se corrigen entre sí: son condiciones conjuntivas.

---

## 3. Datos y ventanas

### 3.1 Muestra externa nueva

| Elemento | Regla |
|---|---|
| Origen | Datos nuevos adquiridos con Databento (crédito de 125 USD) o el proveedor que elija el dueño |
| Inicio | Primera sesión elegible **≥ 2027-01-04**. Si la compra de datos ocurre después de esa fecha, la primera sesión hábil siguiente a la compra. La fecha exacta se congela en el lock antes de la primera corrida |
| Desarrollo | **250 sesiones evaluadas** (≈ 1 año), 6 bloques: B1–B4 de 42 sesiones y B5–B6 de 41 sesiones (total 250) |
| Holdout nuevo | Las **85 sesiones evaluadas siguientes** al desarrollo, selladas hasta que el desarrollo pase todas las G |
| Total de la muestra nueva | **335 sesiones evaluadas** (≈ 16 meses) |
| Rolls / festivos / cierres cortos | Excluidos como en `PROTOCOLO_BACKTEST.md` v1.2; no se imputan |
| Contratos | Trimestrales H/M/U/Z; regla de roll de `PROTOCOLO_BACKTEST.md` §2.2 |
| Validación | D1–D8 de `PROTOCOLO_BACKTEST.md` §2.4; `ok=true`, `aligned=true`, 0 huecos intra-sesión |
| Prohibido | Reutilizar W1–W6, H1, 2024, burn-in o los forwards existentes; interpolar; derivar MNQ de NQ; ajustar fechas después de ver resultados |

**Por qué esta ventana:** empieza después de este pre-registro y después del holdout H1,
así que es estrictamente prospectiva. El desarrollo de 250 sesiones da una muestra
comparable a la del protocolo v1.2 (362 sesiones) sin reutilizar ningún dato ya visto.
El holdout nuevo de 85 sesiones replica el tamaño del holdout H1, pero es una muestra
distinta y se sella hasta que el desarrollo pase todas las puertas.

**No hay rango alternativo:** si el proveedor no entrega exactamente el rango, **no se
sustituye por otro**: se redacta una versión nueva. No se usa el CSV 2023-2026
(`data/real/bars_mnq_nq_es_1m_2023_2026.csv`, SHA `871ca198…`) ni `data/bars.csv`
(2025-2026, SHA `1cc455e9…`), porque ya se usaron para seleccionar la hipótesis.

### 3.2 Bloques del desarrollo

| Bloque | Sesiones evaluadas | Papel |
|---|---:|---|
| B1 | 42 | Consistencia |
| B2 | 42 | Consistencia |
| B3 | 42 | Consistencia |
| B4 | 42 | Consistencia |
| B5 | 41 | Consistencia |
| B6 | 41 | Consistencia |
| **Total** | **250** | Desarrollo |

Los bloques son consecutivos y se definen por conteo de sesiones evaluadas, no por
fechas. El holdout nuevo son las 85 sesiones evaluadas inmediatamente posteriores a la
250.ª sesión del desarrollo.

### 3.3 Adquisición y validación

Se sigue el procedimiento de `PROTOCOLO_BACKTEST.md` §2.3–§2.6:

1. Pedir el esquema `definition` de `GLBX.MDP3` con simbología `parent` (`MNQ.FUT`,
   `NQ.FUT`, `ES.FUT`) para el rango completo.
2. Construir el calendario de contratos con la regla de roll de §2.2 y pedir `ohlcv-1m`
   solo para los contratos necesarios.
3. Convertir `ts_event` a `America/New_York` y quedarse con las velas RTH 09:00–15:59 ET
   (o cierre anticipado oficial).
4. Descartar barras en días no hábiles según el calendario del proyecto.
5. Escribir el CSV largo con cabecera
   `timestamp,symbol,open,high,low,close,volume,contract,expiry`; aplicar el relleno de
   minutos aislados de §2.5 y guardar el CSV auxiliar de rellenos.
6. Validar con `python -m server.market.csv_data <ruta> --series raw`.
7. Archivar el SHA-256 del CSV, `dataset_id`, `series_id` y el manifiesto del validador.

**Reglas de aceptación del dataset:** D1–D8 de `PROTOCOLO_BACKTEST.md` §2.4. Si D1–D8 no
se cumplen, no hay backtest: se corrige la adquisición o se cambia de proveedor. No se
"arregla" el CSV borrando sesiones ni rellenando precios.

**Preprocesado permitido:** el de `PROTOCOLO_BACKTEST.md` §2.5 (UTC → ET, filtro RTH,
eliminar días no hábiles, normalizar contrato, añadir `expiry`, rellenar minuto aislado
con barra plana y registrarlo). **Prohibido:** interpolar, derivar MNQ de NQ, usar series
continuas ajustadas del proveedor, reagregar desde 5m, descartar sesiones para "cuadrar"
el rango, retocar OHLC/volumen/expiraciones a mano o elegir fechas después de ver
resultados.

### 3.4 Huella y congelación

Antes de la primera ejecución se registran:

- SHA-256 del CSV y del CSV de rellenos;
- `dataset_id`, `series_id` y `file_hash` del manifiesto del validador;
- rango efectivo (`selected_range`) y lista de sesiones usadas;
- plan de rolls y contrato activo por sesión;
- hash de este pre-registro y de la configuración congelada;
- versión del código (hash del árbol de trabajo; si no hay git, hash de los archivos
  `server/` y `tests/`).

Todo va en `reports/backtest/dataset_manifest.json`, común a todas las ventanas. El rango
efectivo de cada ventana se guarda en su JSON de resultados. Sin ese manifiesto, la
ejecución no cuenta.

---

## 4. Configuración congelada

### 4.1 Brazos

Los dos brazos clonan la config viva `bb8d` y solo cambian `strategy.or_retracement_pct`:

| Parámetro | Control | Tratamiento |
|---|---:|---:|
| `strategy.or_retracement_pct` | **0,382** | **0,33** |
| `strategy.entry_reference` | `or_retracement` | igual |
| `strategy.entry_trigger` | `touch` | igual |
| `strategy.require_recovery_close` | `true` | igual |
| `smt.require_recovery` | `true` | igual |
| `strategy.tp_rr` | 2,0 | igual |
| `strategy.setup_validity_minutes` | 210 | igual |
| `strategy.retest_tolerance_ticks` | 24 | igual |
| `risk.risk_per_trade_pct` | 2,0 | igual |
| `risk.max_daily_loss_pct` | 6,0 | igual |
| `risk.max_trades_per_day` | 5 | igual |
| `risk.max_contracts` | 15 | igual |
| `risk.max_sl_ticks` | 350 | igual |
| `risk.trade_window_end` | 15:45 | igual |
| `risk.session_close_time` | 15:55 | igual |
| `execution.fill_model` | `next_open` | igual |
| `execution.commission_per_contract_side` | 0,62 | igual |
| `execution.slippage_ticks` | 1 | igual |
| `feed.series_mode` | `raw` | igual |
| `feed.exclude_roll_sessions` | `true` | igual |

No se cambia stop, TP, validez, retest, sizing, SMT, ORB, cooldown, horario ni
contratos. La comparación `0,33 − 0,382` es de **una sola palanca**.

**Flag de la app:** `strategy.retr33_enabled` (apagado por defecto) es un atajo de la
interfaz que hace que la estrategia use `entry_reference = or_retracement` y
`or_retracement_pct = 0,33` sin cambiar el resto de la configuración. En este pre-registro
los brazos se definen por los valores explícitos de la tabla y el flag queda **apagado en
ambos brazos**, para que la única diferencia sea `or_retracement_pct`.

### 4.2 Coste 2×

| Parámetro | 1× | 2× |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 USD | 1,24 USD |
| Slippage por lado | 1 tick | 2 ticks |
| `max_slippage_ticks` | 4 | 4 |
| `execution.fill_model` | `next_open` | `next_open` |
| `feed.series_mode` | `raw` | `raw` |
| `feed.exclude_roll_sessions` | `true` | `true` |

El 2× no cambia señales, tamaño ni geometría; solo comisiones y slippage. Es una puerta
de robustez, no un brazo nuevo.

### 4.3 Rangos de parámetros

En esta versión **no se explora ninguno**. No hay búsqueda en rejilla, ni optimización,
ni selección de la mejor combinación. Solo se comparan los dos brazos fijados arriba.

---

## 5. Métricas

Se calculan con `server/stats.py` sobre operaciones **cerradas**, netas de comisiones y
slippage. La curva de equity es de P&L cerrado; el drawdown abierto se reporta aparte.

| Métrica | Definición / campo |
|---|---|
| Operaciones | `trades` |
| Win rate | `win_rate` |
| Profit factor | `profit_factor` = beneficio bruto / \|pérdida bruta\| |
| Expectativa USD | `expectancy` = P&L neto / operaciones |
| Expectativa R | media de `r_multiple` |
| R total | `total_r` |
| P&L neto | `net_profit` |
| Comisiones | `fees` |
| Drawdown máximo | `max_drawdown` y `max_drawdown_pct` (cerrado) |
| Drawdown abierto | `max_open_drawdown` y `max_open_drawdown_pct` |
| Sharpe / Sortino | diarios, anualizados a 252 (`sharpe`, `sortino`) |
| Rachas | `best_win_streak`, `worst_loss_streak` |
| MFE / MAE | `avg_mfe_r`, `avg_mae_r` |
| Duración media | `avg_duration_sec` |
| Por dirección | `by_direction` (largos y cortos por separado) |
| Por tipo de señal | `by_signal` |
| Por mes | `monthly` |
| Por hora / día | `by_hour`, `by_weekday` |
| Barras ambiguas | `ambiguous_bars` y `diagnostics.ambiguous_bars` |
| Días operados | `days_traded` |

Métricas derivadas que se calculan en el informe (no están en `compute_stats`):

- **IC bootstrap** de la esperanza en R y del `Δnet_1×`: 10.000 remuestreos con
  reemplazo de las operaciones (no de sesiones), semilla fija `20250102`, percentiles
  2,5 / 10 / 90 / 97,5.
- **Sensibilidad a costes:** comisión 1,24 USD por lado y slippage 2 ticks (máximo 4).
- **Drop-best:** P&L neto tras eliminar las 5 mejores operaciones.
- **Concentración:** peso de las 5 mejores operaciones sobre el beneficio bruto, del
  mejor bloque sobre el P&L neto y del mejor mes sobre el P&L neto.
- **Operaciones por sesión** y porcentaje de sesiones operadas.
- **Impacto de las barras ambiguas:** P&L de las operaciones afectadas y porcentaje sobre
  el total.

---

## 6. Criterios de aceptación

Los umbrales son **puertas de promoción a un pre-registro de despliegue**, no una prueba
de rentabilidad. Se fijan antes de ver resultados y no se relajan después.

### 6.1 Puertas duras — desarrollo (250 sesiones)

| ID | Criterio | Umbral |
|---|---|---|
| G1 | Integridad del dataset | D1–D8; **250/250** sesiones evaluadas; 0 huecos intra-sesión; rolls correctos |
| G2 | Determinismo | Repetir el primer bloque produce operaciones idénticas |
| G3 | Raw vs adjusted | Mismas operaciones en el primer bloque con ambos modos |
| G4 | Muestra | ≥ **60** operaciones cerradas por brazo; ≥ **15** largos y ≥ **15** cortos |
| G5 | Edge neto | PF ≥ **1,10** y expectativa ≥ **+0,05 R** en el brazo `0,33` |
| G6 | Riesgo | `max_drawdown` ≤ **8.750 USD** (35 % de 25.000) en 1× y en 2× |
| G7 | Consistencia | ≥ **5/6** bloques con neto positivo en `0,33`; ningún bloque con ≥ 15 ops y PF < 0,70 |
| G8 | Robustez a costes | PF ≥ **1,10** con coste 2× en `0,33` |
| G9 | Robustez a outliers | P&L neto > 0 tras eliminar las 5 mejores operaciones en `0,33` |
| G10 | Concentración | Top 5 operaciones ≤ **50 %** del beneficio bruto; mejor bloque ≤ **70 %** del P&L neto; ex-mejor-bloque > 0 |
| G11 | Estadística | Límite inferior del IC bootstrap al **80 %** de la esperanza en R > 0 en `0,33` |
| G12 | Cortos | PF de cortos ≥ **0,95** y expectativa de cortos ≥ **−0,05 R** (con ≥ 15 cortos) |
| G13 | Ambigüedad | Barras ambiguas ≤ **5 %** de las operaciones |
| G14 | Integridad de resultados | Cada operación tiene `signal_id`, contrato y `expiry`; sin duplicados ni posiciones huérfanas |

Si G4 no se cumple por muestra insuficiente (menos de 60 operaciones, o menos de 15 en
una dirección), el resultado es **INCONCLUSO**, no aprobado: la muestra no permite
distinguir la estrategia de la nada.

**Nota honesta sobre G6:** la v1.0 fijó 2.000 USD (8 % de 25.000), más estricto que el
criterio de ranking de la investigación (§5.1: DD ≤ 35 % = 8.750 USD); con ese umbral,
`retr33` ya habría fallado G6 en desarrollo (DD 5.517,24). La v1.1 (pre-ejecución, sin
muestra nueva) sube G6 a 8.750 USD (35 %) en 1× y en 2× para alinearlo con §5.1 y con la
postura de riesgo que aceptó el dueño. No se relajó después de ver resultados.

### 6.2 Puertas del holdout nuevo (85 sesiones)

| ID | Criterio | Umbral |
|---|---|---|
| H1 | Integridad | D1–D8; **85/85** sesiones evaluadas; 0 huecos intra-sesión |
| H2 | Muestra | ≥ **18** operaciones en `0,33` |
| H3 | Edge | PF ≥ **1,00** y expectativa ≥ **0,00 R** en `0,33` |
| H4 | Riesgo | `max_drawdown` ≤ **8.750 USD** (35 % de 25.000) en 1× y en 2× |
| H5 | Sin cambios | Configuración, dataset y código idénticos a los del desarrollo |

Si H2 queda entre 12 y 17 operaciones, el holdout es **INCONCLUSO**. Si queda por debajo
de 12, también. En ambos casos no se promueve con este pre-registro.

### 6.3 Resultado global

| Desarrollo | Holdout nuevo | Resultado |
|---|---|---|
| Todas las G cumplidas | Todas las H cumplidas | **APTO para un pre-registro de despliegue** (no cambia la config viva por sí solo) |
| Todas las G cumplidas | H3 o H4 fallan | **RECHAZADO** |
| Todas las G cumplidas | Holdout inconcluso | **INCONCLUSO**; no se promueve |
| Alguna G falla | No se ejecuta | **RECHAZADO** o **INCONCLUSO** según G4 |

"APTO para un pre-registro de despliegue" no significa apto para LIVE. El modo LIVE sigue
bloqueado por falta de adaptador de broker y no se habilita con este pre-registro.

---

## 7. Regla de decisión

- **PASS:** todas las G y todas las H → se abre un pre-registro de despliegue nuevo. No se
  cambia la config viva en el mismo acto. No se activa LIVE.
- **FAIL:** se mantiene la config viva (`0,382`). No se prueba `0,34` ni `0,30` como
  rescate. No se reutiliza la muestra.
- **INCONCLUSO:** no se promociona; se decide si se amplía la muestra con datos nuevos o
  se cierra la línea.
- **Prohibido:** abrir el holdout nuevo antes de que el desarrollo pase todas las G;
  cambiar parámetros después de ver resultados; usar W1–W6 o H1 como confirmación; tocar
  `server/strategy/strategy.py` o el lock E-ATR-1; activar LIVE; reutilizar los forwards
  existentes; usar el CSV 2023-2026 o `data/bars.csv`.

### 7.1 Qué rechaza la hipótesis

La hipótesis se rechaza si ocurre cualquiera de estas condiciones:

1. **Endpoint primario:** `Δnet_1×(0,33 − 0,382) ≤ 0`, o el IC95 % incluye cero, o
   p unilateral ≥ 0,025.
2. **Puerta G4:** menos de 60 operaciones por brazo, o menos de 15 largos o 15 cortos →
   `INCONCLUSO` (no PASS).
3. **Puerta G5:** PF < 1,10 o expectativa < +0,05 R en `0,33`.
4. **Puerta G6:** DD > 8.750 USD en 1× o en 2×.
5. **Puerta G7:** menos de 5/6 bloques positivos, o un bloque con ≥ 15 ops y PF < 0,70.
6. **Puerta G8:** PF < 1,10 con coste 2×.
7. **Puerta G9:** neto ≤ 0 tras quitar las 5 mejores operaciones.
8. **Puerta G10:** top-5 > 50 % del bruto, mejor bloque > 70 % del neto, o
   ex-mejor-bloque ≤ 0.
9. **Puerta G11:** límite inferior del IC bootstrap al 80 % de la esperanza en R ≤ 0.
10. **Puerta G12:** PF de cortos < 0,95 o expectativa de cortos < −0,05 R.
11. **Puerta G13:** barras ambiguas > 5 % de las operaciones.
12. **Puerta G14:** operación sin `signal_id`, contrato o `expiry`, duplicada o huérfana.
13. **Holdout:** H1 falla, H2 < 18 ops (o 12–17 → INCONCLUSO), H3 PF < 1,00 o
    expectativa < 0,00 R, H4 DD > 8.750 USD, o H5 cambios de config/dataset/código.
14. **Integridad de datos:** D1–D8 no se cumplen → no hay backtest; se corrige la
    adquisición o se cambia de proveedor. No se sustituye el rango en silencio.

Si `0,33` falla, no se rescata con `0,34` ni `0,30`. El siguiente candidato, si se
quiere, sería `tp35` o `window13_15`, cada uno con su propio pre-registro y sin apilar.

---

## 8. Evidencia que motiva la hipótesis y límites honestos

### 8.1 Números de la investigación 2026-12-24

Todos son **in-sample, solo desarrollo, no confirmatorios**. No se corrigió por
comparaciones múltiples. No se usó bootstrap. No se abrió el holdout H1.

**Con la config viva `bb8d` en `data/bars.csv` (W1–W6, 362 sesiones, 2025-01-10 →
2026-06-30):**

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | WR % | R medio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `base` (`0,382`) | 83 | +469,16 | 1,30 % | 1,02 | 6.329,52 | 25,3 % | 43,4 % | 0,07 | −3.696,20 | −1.956,20 | −4.751,74 |
| `retr33` (`0,33`) | 91 | +10.927,90 | 28,72 % | 1,42 | 5.517,24 | 22,1 % | 47,2 % | 0,23 | +524,22 | −1.374,54 | +4.095,76 |
| `retr34` (`0,34`) | 86 | +11.942,26 | 31,24 % | 1,50 | 5.110,54 | 20,4 % | 48,8 % | 0,22 | +2.441,68 | −594,60 | +5.277,88 |
| `retr30` (`0,30`) | 88 | +9.352,68 | 24,76 % | 1,41 | 4.563,50 | 18,3 % | 48,9 % | 0,19 | −31,62 | −1.924,62 | +3.019,78 |

**Coste 2× (comisión 1,24/lado, slippage 2 ticks):**

| Variante | Ops | Neto USD | CAGR | PF | DD USD | DD % inicio | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `base_cost2x` | 83 | −1.274,68 | −3,58 % | 0,95 | 6.858,72 | 27,4 % | −5.050,80 | −2.405,60 | −6.102,98 |
| `retr33_cost2x` | 91 | +9.643,42 | 25,50 % | 1,38 | 5.705,50 | 22,8 % | −277,86 | −1.495,22 | +3.087,16 |
| `retr34_cost2x` | 86 | +10.926,36 | 28,71 % | 1,45 | 5.267,14 | 21,1 % | +1.562,72 | −970,74 | +4.535,62 |

**Por ventana con capital reiniciado (W1–W6):**

| Variante | Ops | Neto USD | PF | DD USD | ex-W4 | OOS W5+W6 | Sin top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `base` | 83 | +1.092,68 | 1,05 | 5.794,14 | −3.383,46 | −1.969,58 | −4.154,52 |
| `retr33` | 91 | +10.887,24 | 1,53 | 4.291,96 | +1.499,40 | −1.147,72 | +5.348,60 |
| `retr34` | 86 | +11.079,84 | 1,58 | 3.964,28 | +2.615,10 | −737,00 | +5.618,70 |

**Muestra 2023-2026 del perfil manual anterior (citada, no reproducida en este equipo
porque el CSV 2023-2026 no está):** `retr33` 72 ops, +6.429,92 USD, PF 1,96, DD
1.438,12, W4 64,35 % del neto, ex-W4 +2.292,08, OOS +509,28. `retr34` 73 ops, +6.268,62,
PF 1,98. `retr30` 68 ops, +4.291,10, PF 1,67, W4 83,56 %.

### 8.2 Lo que la evidencia permite y no permite

- **Permite** elegir `0,33` como hipótesis primaria y fijar este pre-registro antes de
  ver la muestra nueva.
- **No permite** declarar `0,33` confirmado: W1–W6 se usaron para seleccionar, el OOS
  W5+W6 es negativo (−1.374,54), el ex-W4 es débil (+524,22) y la muestra es in-sample.
- **No permite** prometer la meta 5x: en dev `retr33` da 7.607 USD/año = 23,3x la base
  anual de 326,6 USD/año, pero es in-sample y el OOS es negativo. No es una promesa.
- **No permite** usar `0,34` como rescate: la meseta 0,33–0,34 es real in-sample, pero
  `0,34` también tiene OOS negativo (−594,60) y no se prueba en la misma muestra.
- **No permite** usar el holdout H1 ni W1–W6 como confirmación: H1 sigue sellado y W1–W6
  ya se usaron para elegir.
- **No permite** comparar con la original histórica como si fuera una cuenta viva: es un
  backtest histórico, no una cuenta real.
- **No permite** usar el 2× all-record como si fuera ejecutable: el 2× ejecutable se mide
  en la muestra nueva.

### 8.3 Caveats honestos

- **In-sample:** todos los números de §8.1 son de desarrollo y no confirmatorios. No se
  corrigió por comparaciones múltiples. No se usó bootstrap en la pasada de investigación.
- **OOS negativo:** `retr33` pierde −1.374,54 USD en W5+W6 y su ex-W4 es solo +524,22.
  La mayor parte del neto está concentrada en W4 (en 2023-2026, W4 aporta 64,35 % del
  neto; en dev, la mayor parte del neto también).
- **Coste 2× y drop-top-5:** `retr33` sobrevive a coste 2× (PF 1,38, +9.643,42) y a
  quitar las 5 mejores operaciones (+4.095,76) en dev, pero con coste 2× el ex-W4 pasa a
  −277,86 y el OOS a −1.495,22. Son pruebas in-sample, no confirmación.
- **La base no sobrevive al coste 2×:** `base_cost2x` da −1.274,68 y PF 0,95. Eso no
  valida a `retr33`; solo muestra que la config viva tampoco tiene un edge robusto.
- **Meseta 0,33–0,34:** `0,34` sale algo mejor en dev (PF 1,50, ex-W4 +2.441,68, OOS
  −594,60), pero no se usa como rescate. `0,30` ya pierde el ex-W4 (−31,62) y el OOS
  (−1.924,62).
- **Datos 2023-2026:** el CSV 2023-2026 (`871ca198…`) no está en este equipo. Los
  números 2023-2026 se citan de la investigación; no se repitieron aquí. Solo está
  `data/bars.csv` (2025-2026, `1cc455e9…`), que es la muestra de desarrollo W1–W6.
- **Forward:** la compuerta forward del test vivo sigue sellada hasta 2027-06-14. Los 22
  pre-registros forward existentes no son ejecutables y el memo de potencia dice que el
  forward de 5.002 sesiones no vale la pena. Este pre-registro no reutiliza ninguno.
- **Holdout H1:** `2026-07-01 → 2026-10-30` (85 sesiones) sigue sellado y no se abre en
  este pre-registro.
- **G6 y H4 (revisados en v1.1):** con el umbral de v1.0 (DD ≤ 2.000 USD en dev y
  ≤ 2.500 USD en holdout), `retr33` ya habría fallado G6 en dev (DD 5.517,24). La v1.1,
  antes de ejecutar y sin muestra nueva, alineó G6 y H4 con el criterio de ranking §5.1
  (DD ≤ 35 % = 8.750 USD) y la postura de riesgo que aceptó el dueño. No se relajó
  después de ver resultados.
- **No se promete rentabilidad.** Si `retr33` falla en la muestra nueva, la respuesta
  honesta es que la línea ORB en MNQ no tiene un edge demostrado con esta configuración.

---

## 9. Procedimiento de ejecución (cuando exista la muestra nueva)

1. Adquirir y validar el CSV nuevo con D1–D8. Archivar hashes y manifiesto.
2. Crear dos perfiles aislados (control y tratamiento) que clonen `bb8d` y solo cambien
   `strategy.or_retracement_pct` (0,382 y 0,33). El flag `retr33_enabled` queda apagado
   en ambos.
3. Verificar que `settings.model_dump()` coincide con la configuración congelada del lock
   de ejecución. Si no coincide, se aborta.
4. Ejecutar el desarrollo (250 sesiones) en 1× y 2×, con `next_open`, `raw`, comisión
   0,62/lado y slippage 1 tick. Repetir el primer bloque para G2 y probar `adjusted` para
   G3.
5. Calcular métricas, bootstrap, drop-best-5, concentración y puertas G1–G14.
6. Si alguna G falla: no se ejecuta el holdout; se reporta `RECHAZADO` o `INCONCLUSO`
   según G4 y se mantiene la config viva.
7. Si todas las G pasan: ejecutar el holdout nuevo (85 sesiones) **una sola vez**, sin
   cambiar nada, y evaluar H1–H5.
8. Emitir un solo estado (`APTO para pre-registro de despliegue`, `RECHAZADO` o
   `INCONCLUSO`) y un solo informe. No se reabre la muestra ni se repite el análisis con
   otro corte.

---

## 10. Registro de cambios

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| 1.0 | 2026-12-24 | Versión inicial pre-registrada | Desarrolla el borrador #1 de `INVESTIGACION_RENTABILIDAD_2026-12-24.md` §6; fija muestra externa nueva, holdout nuevo sellado, brazos, umbrales y regla de decisión |
| 1.1 | 2026-12-24 | Revisión pre-ejecución: G6 y H4 pasan a `max_drawdown` ≤ 8.750 USD (35 % de 25.000) en 1× y en 2× | Alinea con el criterio de ranking §5.1 de `INVESTIGACION_RENTABILIDAD_2026-12-24.md` y la postura de riesgo aceptada por el dueño; sin muestra nueva ni resultados vistos. v1.0 queda como historial |

Reglas:

- Antes de ejecutar: cualquier corrección exige versión nueva y regenerar el lock.
- Después de ver resultados de desarrollo y antes del holdout: solo se admiten
  correcciones técnicas que no cambien la definición del endpoint; se documentan y se
  regenera la versión.
- Después de ver el holdout: no se admite ningún cambio dentro de esta versión. Cualquier
  mejora es una versión nueva con una muestra nueva.

---

## 11. Limitaciones

- El backtest usa velas de 1 minuto y ejecución a la apertura siguiente; no modela libro
  de órdenes, cola ni latencia variable. El slippage es fijo y acotado.
- En velas ambiguas se asume el peor caso (SL primero). Es conservador, pero no sustituye
  a datos de tick.
- No hay parciales, ni órdenes nativas, ni rechazos de broker.
- La regla de roll es de calendario, no de volumen. Es determinista, pero puede diferir
  del momento en que el mercado real cambia de liquidez.
- La muestra esperada (~60–100 operaciones por brazo) da intervalos de confianza amplios.
  Un resultado positivo no prueba una ventaja duradera; uno negativo no descarta una
  variante mejor.
- El bootstrap remuestrea operaciones, no sesiones: no corrige la dependencia entre las
  hasta cinco operaciones de un mismo día. El IC debe leerse como una cota optimista de
  la precisión.
- El tamaño se fija al 2 % del capital con un máximo de 15 contratos; cambios de capital
  cambian el tamaño y los resultados en USD.
- Los datos son para investigación personal; no se redistribuyen.
- Nada de esto valida el camino Short más allá de lo que muestre la muestra. La variante
  bajista de SMT sigue sin validación estadística independiente.
- Este pre-registro no cambia la config viva, no toca `data/config.json`, no abre el
  holdout H1 y no activa LIVE.
