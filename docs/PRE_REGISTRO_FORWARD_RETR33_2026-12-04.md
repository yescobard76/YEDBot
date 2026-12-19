# Pre-registro del forward de 0,33 — ledger ejecutable, ventana 742 → 5.002 y gates del plan vigente

**Versión:** 1.0  
**Fecha:** 2026-12-04  
**Hipótesis:** `H-FWD-RETR33-2026-12-04`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Documento padre:** `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` §6.2; `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §3.11 y §4.2.  
**Sustituye para ejecución a:** `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md` (queda histórico; no se edita).  
**Naturaleza:** diseño y lock lógico. Este acto **no** crea datos, perfiles, captura, CSV, DB, ventana, replay, backtest ni forward; **no** consulta el 8765; **no** escribe configuración; **no** abre el holdout H1; **no** envía órdenes; **no** autoriza promoción ni LIVE. El único efecto es este documento.

---

## 0. Respuesta corta

Se pre-registra el forward de **`or_retracement_pct = 0,33`** sobre la config viva congelada, con **ledger ejecutable `next_open`**, contra el control **0,30**, y con los gates del plan vigente:

| Gate | Regla |
|---|---|
| W4 / concentración | W4 literal (bloque B4) **≤ 70 %** del neto; además, el bloque de mayor contribución **≤ 70 %** |
| OOS 1× / 2× | OOS 1× **> 0** y OOS 2× **> 0** |
| DD | DD 1× **≤ 2.000** y DD 2× **≤ 2.000** |
| PF | PF 1× **≥ 1,10** |
| Bloques | **≥ 5/6** bloques con neto positivo |
| Operaciones | **≥ 60 ops** por brazo |
| Fills | **100 %** de señales clasificadas y **fill rate conciliado**; sin imputaciones |

La ventana es prospectiva: empieza en la **primera sesión elegible ≥ 2026-12-07**, tiene un **pilot de 742 sesiones** y un **confirmatorio de 5.002 sesiones elegibles** desde el mismo inicio. El pilot solo puede **parar por futilidad o daño**; no declara éxito. El análisis final es único, a las 5.002 sesiones, y no se alarga.

La evidencia histórica corregida que motiva la hipótesis es **in-sample** y no se usa como confirmación: 0,33 hace **72 ops, +6.429,92, PF 1,96, DD 1.438,12, W4 64,35 %, ex-W4 +2.292,08, OOS +509,28**; 0,30 hace **68 ops, +4.291,10, PF 1,67, DD 1.683,42, W4 83,56 %, ex-W4 +705,32, OOS +610,04**. El delta histórico `0,33 − 0,30` es **+2.138,82** y procede de un único corte in-sample; W5/W6 se usaron para elegir la vecindad.

**No se usan** como base de este forward el `4.406,18` híbrido, los 65 fills, el `−806,24`, el `+670,14` ejecutable ni los 9/7 no-fills del clasificador antiguo: eran el haircut armado en `entry_ts`. El clasificador vigente arma el toque en `trigger_ts` y deja **0 no-fills primarios en las 15 variantes**. El ledger de este forward es el ejecutable real: si una señal no llena, se excluye; no se imputa, no se cuenta como TP y no se usa `signal_price`.

---

## 1. Pregunta, hipótesis y familia de contrastes

### 1.1 Pregunta

En una muestra forward nueva, disjunta de W1–W6, H1, 2024, el burn-in y la ventana P1 ya reservada:

> ¿`0,33` conserva un neto positivo y ejecutable, supera el riesgo y la concentración del plan, y sigue batiendo a `0,30` —la única palanca que cambia es el retroceso— con fills reales conciliados?

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1×(0,33 − 0,30) > 0` en el forward de 5.002 sesiones, con IC95 % inferior **> 0** y p unilateral **< 0,05/32** (familia de 32 celdas del plan). Es el contraste confirmatorio.
- **H2 (despliegue):** `net_1×(0,33) > 0`, `PF_1× ≥ 1,10`, `DD_1× ≤ 2.000`, `DD_2× ≤ 2.000`, `OOS_1× > 0` y `OOS_2× > 0`.
- **H3 (concentración):** W4 literal (B4) **≤ 70 %** del neto, bloque de mayor contribución **≤ 70 %**, y ex-W4 > 0.
- **H4 (robustez):** **≥ 5/6** bloques con neto positivo; **≥ 60 ops** por brazo; fill rate conciliado al 100 %.
- **H0:** `Δnet_1× ≤ 0`, IC que incluye cero, p ≥ 0,05/32, o fallo de riesgo, concentración, calidad, bloques, operaciones o conciliación. No se promociona “el que menos pierde”.

### 1.3 Familia y multiplicidad

| Contraste | Papel | Alfa |
|---|---|---:|
| `0,33 − 0,30`, neto ejecutable 1× | **primario confirmatorio** | 0,05/32 unilateral |
| `0,33` vs 0,382 (viva) | secundario de despliegue, descriptivo | sin alfa |
| `0,33` vs original histórica | contexto, no forward | sin alfa |
| Bloques, OOS, DD, PF y fills | gates operativos pre-registrados | sin alfa adicional |

Solo hay **un** contraste confirmatorio. Los gates operativos no son tests de superioridad y no se corrigen entre sí: son condiciones conjuntivas. No se añaden brazos, celdas, subgrupos ni bloques después de ver los datos. El 0,34 no se usa como rescate; si 0,33 falla, no se promociona 0,34.

---

## 2. Ventana forward

### 2.1 Definición congelada

| Elemento | Regla |
|---|---|
| Inicio | Primera sesión elegible **≥ 2026-12-07**; si no hay sesión, la siguiente hábil |
| Pilot | Primeras **742 sesiones elegibles** desde el inicio |
| Confirmatorio | **5.002 sesiones elegibles** desde el mismo inicio; incluye las 742 del pilot |
| Fin | Cierre de la **5.002.ª** sesión elegible; regla por conteo, no por fecha |
| Bloques | 6 bloques consecutivos: B1–B4 de **834** sesiones; B5–B6 de **833**; total 5.002 |
| OOS | **B5 + B6** (1.666 sesiones), definido antes de la primera captura |
| W4 literal | **B4** (cuarto bloque), reportado y sujeto al gate ≤ 70 % |
| Concentración adicional | Bloque de **mayor contribución** al neto, sujeto al mismo 70 % |
| Rolls | Excluidos y no contados |
| Festivos | Excluidos |
| Sesión incompleta | No cuenta; no se imputa |
| Holdout H1 | Sellado; no se usa |
| W1–W6 / 2024 / burn-in | No se reutilizan |

La fecha de inicio es **posterior a este pre-registro** para que la muestra sea estrictamente prospectiva. No se reutiliza la ventana `2026-12-01_p1_filter025` ni la ventana de 742 del plan de tres brazos: son dominios separados. La fecha exacta de la primera sesión se congela en el lock de ejecución antes de la primera captura; no se elige después de ver resultados.

El pre-registro anterior de 0,33 usaba 1.287 sesiones desde `2029-12-17`; **no se hereda**: su ledger híbrido y su N80 quedaron obsoletos. La ventana de este documento es la del plan vigente: 742 de pilotaje y 5.002 confirmatorias desde el mismo inicio.

### 2.2 Por qué 5.002 y por qué un pilot de 742

El plan vigente fija **5.002 sesiones / 898 ops** para el contraste 0,33−0,30 y usa **742** como pilot común de ejecución/futilidad. 742 es el **14,8 %** de 5.002 y **no** confirma el edge; solo evita gastar las 4.260 sesiones restantes si el resultado es claramente no prometedor.

Con la frecuencia histórica de 0,33 (72/362) se esperan ~**148 ops** en 742 y ~**995 ops** en 5.002; con 0,30 (68/362), ~**139** y ~**939**. El mínimo de **60 ops por brazo** es un gate de integridad, no una razón para alargar la muestra.

### 2.3 Costes y ejecución

| Parámetro | 1× | 2× |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 USD | 1,24 USD |
| Slippage por lado | 1 tick | 2 ticks |
| Tick / tick value / point value | 0,25 / 0,50 / 2,00 | igual |
| `max_slippage_ticks` | 4 | 4 |
| `execution.fill_model` | **`next_open`** | `next_open` |
| `mode` / `live` | `paper`, `live_enabled=false`, broker `none` | igual |
| `feed.loop_sessions` | `false` | `false` |
| `feed.exclude_roll_sessions` | `true` | `true` |
| `feed.series_mode` | `raw` | `raw` |

No se usa `signal_price` en el ledger primario. El 2× no cambia señales, tamaño ni geometría; solo comisiones y slippage.

---

## 3. Brazos y configuración congelada

### 3.1 Brazos

| Brazo | `or_retracement_pct` | Papel |
|---|---:|---|
| `R33` | **0,33** | tratamiento primario |
| `R30` | **0,30** | control, única diferencia de una tecla |

Ambos brazos clonan la config viva y aplican solo:

```text
strategy.or_retracement_pct = <0,33 | 0,30>
execution.fill_model = next_open
mode = paper
live.live_enabled = false
live.broker = none
feed.loop_sessions = false
feed.exclude_roll_sessions = true
feed.series_mode = raw
```

No se cambia stop, TP, validez, retest, sizing, SMT, ORB, cooldown, horario ni contratos. La comparación `R33 − R30` es de **una sola palanca**.

### 3.2 Fuente y hashes

| Elemento | Ruta / valor |
|---|---|
| Config viva fuente | `profiles/live_8765/config.json` |
| SHA-256 de la config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Config canónica | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` |
| Raw de referencia | `data/real/bars_mnq_nq_es_1m.csv` |
| SHA-256 del raw | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Holdout H1 | `2026-07-01 → 2026-10-30`, sellado |

Los perfiles forward se crearán **solo en fase 0**, después de la autorización explícita; este documento no los crea. El hash de la config viva se verifica antes y después de la captura. Cualquier cambio de config, código, feed o coste después de la primera captura **ANULA** el forward.

---

## 4. Ledger y clasificación de fills

### 4.1 Ledger primario

- **Señal elegible:** señal de `R33` o `R30` en una sesión elegible.
- **Fill:** ejecución real de al menos 1 contrato en la ventana de fill pre-registrada; la cantidad ejecutada es la que cuenta.
- **No-fill:** señal sin ejecución; **se excluye del P&L**, no se imputa, no se convierte en TP ni en stop.
- **P&L:** `(exit − entry_observed) × dirección × qty × 2,00 − fees`, con el precio de ejecución observado y slippage adverso del régimen.
- **Ledger ejecutable:** solo fills; los no-fills se reportan aparte como puente contable, nunca como neto.
- **Sin look-ahead:** la decisión de fill usa solo datos ≤ `entry_ts + 60 s`.
- **Una sola pasada:** no se cambia la ventana de fill, el slippage, el tamaño ni el modelo después de ver fills.

### 4.2 Conciliación obligatoria

Cada señal debe quedar exactamente en una categoría:

```text
fillable_at_fill_bar
fillable_later
never_fillable_before_exit
```

La suma debe ser **100 %** de las señales, con **0 imputadas** y **0 conversiones artificiales**. La conciliación se hace por `signal_id` entre:

1. la captura forward,
2. el ledger de fills,
3. el ejecutor/replay que produjo el P&L.

**Gate de conciliación:** 0 señales sin clasificar, 0 duplicadas, 0 fills inventados y 0 diferencias entre captura y ledger. Si hay cualquier discrepancia no explicada, el estado es `INCONCLUSO` o `ANULA`, nunca PASS. El `fill_rate` se reporta por brazo y régimen; **no se usa para rescatar** un neto bajo ni se cuenta como P&L.

Si la cobertura mensual es **< 80 %**, faltan **> 5 sesiones consecutivas**, hay **> 10 %** de señales `unclassifiable` o el fill rate no se puede conciliar, el forward es `INCONCLUSO`; no se imputan datos.

---

## 5. Gates del plan vigente

Todos se evalúan **una sola vez** al cierre de la 5.002.ª sesión elegible, sobre el ledger ejecutable 1× salvo donde se indique 2×.

| # | Gate | Regla exacta | Si falla |
|---:|---|---|---|
| G0 | Neto | `net_1×(R33) > 0` | `DESCARTA` |
| G1 | PF | `PF_1×(R33) ≥ 1,10` | `DESCARTA` |
| G2 | OOS 1× | `net_1×(R33, B5+B6) > 0` | `DESCARTA` |
| G3 | OOS 2× | `net_2×(R33, B5+B6) > 0` | `DESCARTA` |
| G4 | DD 1× | `DD_1×(R33) ≤ 2.000` | `DESCARTA` |
| G5 | DD 2× | `DD_2×(R33) ≤ 2.000` | `DESCARTA` |
| G6 | W4 literal | `net(B4) / net(total) ≤ 70 %` | `STOP`; no se rescata |
| G7 | Concentración | bloque de mayor contribución / neto ≤ 70 % | `STOP`; no se rescata |
| G8 | Ex-W4 | `net(total) − net(B4) > 0` | `STOP` |
| G9 | Bloques | `≥ 5/6` bloques con `net > 0` | `DESCARTA`; se retira la candidata |
| G10 | Operaciones | `≥ 60 ops` en R33 y `≥ 60` en R30 | `INCONCLUSO` |
| G11 | Fills | 100 % clasificadas y conciliadas; `fill_rate` reportado | `INCONCLUSO` o `ANULA` |
| G12 | Primario | IC95 % inferior de `Δnet_1×(R33−R30) > 0` y p unilateral `< 0,05/32` | `NO_CONFIRMADO` |

**Notas de interpretación**

- **W4 literal:** en el forward no existe el W4 histórico; se usa **B4**, el cuarto bloque pre-registrado, para conservar la etiqueta del plan. Además se aplica el gate de **mayor bloque** (G7), que es el equivalente conservador: si cualquier bloque concentra >70 %, no pasa aunque B4 no sea el peor.
- **Ex-W4:** se calcula contra B4. El gate G8 exige que el resto del forward sea positivo en absoluto, no solo “menos negativo”.
- **DD:** se mide sobre la curva de fills con capital 25.000, peak-to-trough, con la convención del runner. `DD = 2.000` exacto **no pasa** si la regla es ≤ 2.000; se usa el valor observado sin redondear.
- **PF:** ganancia bruta / |pérdida bruta| de los fills. Si no hay pérdidas, el PF no es evaluable y el estado es `INCONCLUSO`, no PASS.
- **Ops:** se cuentan fills, no señales. Los no-fills no cuentan como operaciones.
- **Fill rate:** se reporta, pero el gate es de **conciliación**, no un umbral de rentabilidad. Un fill rate bajo no se compensa con P&L teórico.

---

## 6. Regla de parada

### 6.1 Mirada intermedia: 742 sesiones

Hay **una sola** mirada intermedia, al cierre de la **742.ª** sesión elegible. Es una mirada de **seguridad y futilidad**, no de eficacia. No se declara PASS ni se cambia el tamaño muestral.

Se detiene la captura si ocurre cualquiera:

1. **Daño:** `DD_1× ≥ 2.000` o `DD_2× ≥ 2.000` con datos completos → `DESCARTA` por riesgo.
2. **Futilidad:** `Δnet_1×(0,33 − 0,30) < 3.690` (ledger `next_open` de 0,33; umbral de mercado del plan) → `INCONCLUSO` por futilidad; no se gastan las 4.260 sesiones restantes. El umbral **3.130** del ledger híbrido antiguo **no se usa**: el `4.406,18`/65 fills quedó invalidado por el clasificador en `trigger_ts`.
3. **Futilidad direccional:** `Δnet_1× ≤ 0` y p unilateral > 0,50 → `INCONCLUSO` por futilidad.
4. **Integridad:** cobertura mensual <80 %, >5 sesiones consecutivas faltantes, cambio de hash de config/feed/código, feed distinto por brazo, fills no conciliados o `unclassifiable` >10 % → `ANULA` o `INCONCLUSO`, según la causa.

No hay parada por éxito. Un resultado intermedio positivo **no** se reporta como PASS; se espera al final.

### 6.2 Cierre final: 5.002 sesiones

- Se analiza **una sola vez** al cierre de la 5.002.ª sesión elegible.
- No se añaden sesiones, bloques, brazos, umbrales ni subgrupos después.
- Si no se alcanzan 5.002 sesiones, faltan ops, falta el 2× o falta la conciliación de fills → `INCONCLUSO`; **no se amplía** la ventana.
- Si falla cualquier gate G0–G12 → se aplica la consecuencia de la tabla; **no se rescata** con 0,34, 0,30, TP3, límite, filtro W4-only, “quitar no-fills” ni “contar no-fills”.
- Si el estado es `ANULA` o `INCONCLUSO`, no se reutiliza la muestra para un nuevo intento; se documenta y se diseña otra muestra limpia.

### 6.3 Secuencia de análisis

1. Cerrar la captura y congelar el CSV con hash.
2. Verificar que R33 y R30 usaron el mismo feed, periodo, costes y ventana.
3. Producir señales y fills por brazo.
4. Aplicar el clasificador de fills y el ledger 1×/2×; conciliar por `signal_id`.
5. Verificar G10–G11 y la integridad de la muestra.
6. Evaluar G0–G9 y G12; emitir **un solo estado** y un solo informe.
7. No reabrir la muestra ni repetir el análisis con otro corte.

---

## 7. Estados de decisión

| Estado | Condición | Acción |
|---|---|---|
| **PASA** | Todos los gates G0–G12 | Habilita un **nuevo** pre-registro de despliegue; **no** toca el 8765 ni autoriza LIVE |
| **NO_CONFIRMADO** | Gates operativos OK, pero G12 (IC/p) falla | No se adopta; no se alarga la muestra |
| **DESCARTA** | `net_1× ≤ 0`, PF < 1,10, OOS 1×/2× ≤ 0, DD > 2.000, < 5/6 bloques o riesgo de ruina | Se retira la variante; no se rescata |
| **INCONCLUSO** | < 60 ops, muestra incompleta, 2× ausente, cobertura < 80 %, fills no conciliados o p no evaluable | No se adopta; no se amplía |
| **ANULA** | H1/W1–W6/2024/burn-in/P1 reutilizados, backfill, cambio de config/feed/coste/código, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA`. La falta de datos no se convierte en `DESCARTA`; un `PASA` no se convierte en deployment sin un nuevo pre-registro.

---

## 8. Evidencia histórica y límites

### 8.1 Contexto corregido (in-sample, no confirmación)

| Brazo | Ops | Neto 1× | PF | DD | W4 % | Ex-W4 | OOS |
|---|---:|---:|---:|---:|---:|---:|---:|
| `0,33` | 72 | **+6.429,92** | 1,96 | 1.438,12 | **64,35 %** | **+2.292,08** | **+509,28** |
| `0,30` | 68 | +4.291,10 | 1,67 | 1.683,42 | 83,56 % | +705,32 | +610,04 |
| `0,33 − 0,30` | — | **+2.138,82** | — | — | — | — | — |

Son cifras de W1–W6, con 0 no-fills primarios y `next_open`. **No** son forward: W5/W6 se usaron para elegir la vecindad 0,28–0,34, y la Gate 2 anterior quedó invalidada. El `4.406,18` híbrido, los 65 fills, el `−806,24` y el `+670,14` ejecutable **no se usan** en este pre-registro.

### 8.2 Límites declarados

1. **In-sample:** la vecindad se eligió con W1–W6; el forward es la única validación limpia.
2. **W4:** el 64,35 % histórico de 0,33 pasa el umbral, pero el forward debe reproducirlo; no se asume.
3. **Potencia:** el plan usa 5.002 sesiones; el pilot de 742 no confirma el edge, solo evita gastar el resto si es fútil.
4. **Fills:** el ledger forward depende de datos reales de ejecución; el modelo OHLC no prueba cola, parciales ni prioridad.
5. **Original:** el benchmark original es histórico; no se reejecuta en este forward.
6. **Tiempo:** 5.002 sesiones son ~20 años a ~252 sesiones/año; el pilot de 742 permite parar antes. No hay atajo que preserve potencia.
7. **Sin datos:** no hay feed, perfiles, captura, harness ni lock de ejecución; `can_execute=false`.
8. **Sin promoción:** un PASS solo habilita un nuevo pre-registro; no cambia la config viva ni el 8765.

---

## 9. Fase 0: lo que habría que construir antes de ejecutar

Nada de esto se hace en este acto.

### 9.1 Perfiles

Dos perfiles nuevos e inmutables, planificados:

```text
profiles/fwd_retr33_20261204/config.json
profiles/fwd_retr30_20261204/config.json
```

Cada uno clona `profiles/live_8765/config.json` y aplica solo:

```text
strategy.or_retracement_pct = 0,33 | 0,30
execution.fill_model = next_open
mode = paper
live.live_enabled = false
live.broker = none
feed.provider = csv
feed.csv_path = data/forward/retr33_20261204/bars_forward.csv
feed.series_mode = raw
feed.exclude_roll_sessions = true
feed.loop_sessions = false
feed.replay_speed = 1.0
feed.start_date = ""
```

No se edita `profiles/live_8765/config.json`; se lee y se clona. El hash de cada perfil se calcula en fase 0, no ahora.

### 9.2 Captura y replays

- Una sola captura forward de barras, `data/forward/retr33_20261204/bars_forward.csv`; el archivo **no existe** todavía.
- Dos replays offline sobre la misma captura; ningún brazo envía órdenes, abre broker, escribe DB o llama al 8765.
- No se usan barras ajustadas, sintéticas, backfill ni series distintas por brazo.
- El motor no se ejecuta en este acto.

### 9.3 Verificador de fase 0

Antes de `can_execute=true`, un verificador debe comprobar:

1. Los dos perfiles difieren de la fuente solo en las claves permitidas.
2. R33 − R30 es exactamente `or_retracement_pct: 0,30 → 0,33`.
3. Ambos usan el mismo `csv_path`, `next_open`, `paper` y `live=false`.
4. El hash de `profiles/live_8765/config.json` no cambió.
5. La captura empieza en la primera sesión ≥ `2026-12-07` y no contiene H1, W1–W6, 2024, burn-in ni la ventana P1.
6. El ledger clasifica el 100 % de las señales y concilia el neto con el motor dentro de tolerancia cero para fills conservados.
7. Ambos brazos tienen ≥ 60 ops esperadas y el 2× es reproducible.

Si algo falla, el plan sigue `can_execute=false`.

---

## 10. Prohibiciones y controles de este acto

1. **No** se ejecuta backtest, replay, forward, paper ni LIVE.
2. **No** se crea ventana, perfil, captura, CSV, DB ni orden.
3. **No** se consulta el 8765 por HTTP ni se toca su proceso.
4. **No** se modifica `profiles/live_8765/config.json`, su DB, `data/`, H1, W1–W6, 2024, burn-in ni la ventana P1.
5. **No** se modifica ningún lock o documento previo; este pre-registro solo declara que el documento de 0,33 del 2026-12-03 queda histórico.
6. **No** se promociona 0,33 ni se autoriza LIVE.
7. **No** se hace commit ni push.
8. **No** se reejecuta la vecindad 0,28–0,34 ni se usan sus cifras como forward.

**Controles de cierre:** hash de config antes/después, listener 8765 `127.0.0.1:8765` sin cambios, sin órdenes, sin DB, sin reinicio y sin H1. El estado es `pre_registered_not_executed`; `can_execute=false`.

---

## 11. Fuentes

| Fuente | Uso |
|---|---|
| `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` §6.2 | Gates G0–G6 y presupuesto 742 → 5.002 |
| `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §3.11, §4.2 | Secuencia, G5 y reglas de parada |
| `reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md` | Ledger corregido, W4/ex-W4 y OOS |
| `reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md` | Tablas reproducibles y auditoría legacy |
| `docs/VEREDICTO_RENTABILIDAD_8765_2026-12-04.md` | Veredicto no concluyente y límites |
| `docs/FORWARD_OPERACION.md` | Separación 8765/forward y ventana forward |
| `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md` | Diseño anterior; queda histórico, no se ejecuta |
| `docs/VALIDACION_BLOQUES.md` | Definición de bloques y bootstrap pareado |

---

## 12. Resumen machine-readable (para materializar el lock)

```json
{
  "schema": "forward-retr33-preregistration-v1",
  "status": "pre_registered_not_executed",
  "can_execute": false,
  "date": "2026-12-04",
  "hypothesis": "H-FWD-RETR33-2026-12-04",
  "supersedes_for_execution": "docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md",
  "arms": {
    "treatment": {"or_retracement_pct": 0.33},
    "control": {"or_retracement_pct": 0.30}
  },
  "window": {
    "start_rule": "first eligible session >= 2026-12-07",
    "pilot_sessions": 742,
    "confirmatory_sessions": 5002,
    "blocks": [
      {"id": "B1", "sessions": 834},
      {"id": "B2", "sessions": 834},
      {"id": "B3", "sessions": 834},
      {"id": "B4", "sessions": 834},
      {"id": "B5", "sessions": 833},
      {"id": "B6", "sessions": 833}
    ],
    "oos_blocks": ["B5", "B6"],
    "holdout_h1": "sealed"
  },
  "costs": {
    "commission_per_contract_side_1x": 0.62,
    "commission_per_contract_side_2x": 1.24,
    "slippage_ticks_1x": 1,
    "slippage_ticks_2x": 2
  },
  "gates": {
    "net_1x_min_exclusive": 0,
    "pf_1x_min": 1.10,
    "oos_1x_min_exclusive": 0,
    "oos_2x_min_exclusive": 0,
    "dd_1x_max": 2000.0,
    "dd_2x_max": 2000.0,
    "w4_b4_share_max": 0.70,
    "max_block_share_max": 0.70,
    "ex_w4_min_exclusive": 0,
    "positive_blocks_min": 5,
    "ops_min_per_arm": 60,
    "fill_reconciliation": "100_percent_exact",
    "primary_ci_lower_min_exclusive": 0,
    "primary_p_one_sided_max": 0.0015625
  },
  "stopping": {
    "pilot_742": {
      "dd_stop": 2000.0,
      "futility_delta_1x_below": 3690.0,
      "old_hybrid_threshold_not_used": 3130.0,
      "no_success_at_interim": true
    },
    "final_5002": "one_shot_no_extension",
    "integrity_failure": "VOID_OR_INCONCLUSIVE",
    "h1": "sealed"
  }
}
```

---

**Veredicto de este acto:** diseño congelado, **no ejecutado**. `0,33` queda como candidata única de un forward prospectivo con pilot de futilidad y confirmatorio de 5.002 sesiones; no está confirmada, no se adopta y no se toca el 8765.
