# Pre-registro del forward de la familia 0,33 / 0,34 — 0,33 primaria, 0,34 robustez, 0,30 fallback

**Versión:** 1.0  
**Fecha:** 2026-12-04  
**Hipótesis:** `H-FWD-FAM-033-034-2026-12-04`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Documento padre:** `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md`; `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` §6.2; `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §3.11 y §4.2.  
**Sustituye para ejecución a:** `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md` en lo relativo a esta familia. El documento anterior queda **histórico** y no se edita.  
**Naturaleza:** diseño y lock lógico. Este acto **no** crea datos, perfiles, captura, CSV, DB, ventana, replay, backtest, paper ni forward; **no** consulta el 8765; **no** escribe configuración; **no** abre el holdout H1; **no** envía órdenes; **no** autoriza promoción ni LIVE. El único efecto es este documento.

---

## 0. Respuesta corta

Se pre-registra el forward de la **familia de retracement 0,33 / 0,34 / 0,30** sobre la config viva congelada, con el mismo feed, ventana, costes y ledger ejecutable para los tres brazos:

| Brazo | `or_retracement_pct` | Papel | Regla de elegibilidad |
|---|---:|---|---|
| **R33** | **0,33** | **primaria** | G0–G12 + robustez R34 (G13) |
| **R34** | **0,34** | **robustez** | G0–G11 + G13; no es co-primaria ni rescate |
| **R30** | **0,30** | **fallback / control** | G0–G11 + G14; solo si R33 y R34 fallan |

- **R33 es la única que puede habilitar un pre-registro de despliegue.** R34 y R30 solo pueden habilitar un **pre-registro nuevo**; no se promocionan directamente.
- La ventana es **posterior a H1** (`2026-07-01 → 2026-10-30`, 85 sesiones, sellado): empieza en la **primera sesión elegible ≥ 2026-12-07**, con **pilot de 742 sesiones** y **confirmatorio de 5.002 sesiones elegibles**. El pilot solo puede parar por daño, futilidad o integridad; **no declara éxito**.
- El contraste confirmatorio es **R33 − R30**. R34 es un **gate de robustez**; R30 es **fallback condicionado**. No se añade alfa por tener tres brazos.
- La evidencia histórica es **in-sample y no confirmatoria**: R33 +6.429,92 / PF 1,96 / DD 1.438,12 / W4 64,35 %; R34 +6.268,62 / PF 1,98 / DD 1.516,40 / W4 55,28 % (4/6 bloques); R30 +4.291,10 / PF 1,67 / DD 1.683,42 / W4 83,56 %.
- **No se promociona nada ahora.** `can_execute=false`; no se toca el 8765 ni `profiles/live_8765/config.json`.

---

## 1. Pregunta, hipótesis y familia de contrastes

### 1.1 Pregunta

En una muestra forward nueva, disjunta de W1–W6, H1, 2024, burn-in y la ventana P1 ya reservada:

> ¿La primaria **R33** conserva un neto positivo y ejecutable, supera riesgo y concentración, y sigue batiendo a **R30** con fills reales conciliados? ¿La vecindad se sostiene en **R34** como robustez, y **R30** es un fallback viable si las dos anteriores fallan?

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1×(R33 − R30) > 0`, IC95 % inferior **> 0** y p unilateral **< 0,05/32** (familia de 32 celdas del plan). Es el **único** contraste confirmatorio.
- **H2 (despliegue R33):** `net_1×(R33) > 0`, `PF_1×(R33) ≥ 1,10`, `DD_1× ≤ 2.000`, `DD_2× ≤ 2.000`, `OOS_1× > 0` y `OOS_2× > 0`.
- **H3 (concentración R33):** B4/W4 **≤ 70 %** del neto, bloque de mayor contribución **≤ 70 %**, y ex-B4 **> 0**.
- **H4 (calidad R33):** **≥ 5/6** bloques con neto positivo; **≥ 60 ops** por brazo; fill rate conciliado al **100 %**.
- **H5 (robustez R34):** R34 pasa G0–G11, `Δnet_1×(R34 − R30) > 0` y `net_1×(R34) ≥ 0,95 × net_1×(R33)` cuando `net_1×(R33) > 0`. Es un **gate de robustez**, no una prueba de superioridad con alfa.
- **H6 (fallback R30):** R30 pasa G0–G11; solo es elegible si R33 y R34 fallan. Es un **fallback condicionado**, no una promoción.
- **H0:** R33 no supera G12, falla un gate operativo, R34 no es robusto o R30 no es un fallback válido. No se promociona “el que menos pierde”.

### 1.3 Familia y multiplicidad

| Contraste | Papel | Alfa / regla |
|---|---|---:|
| `R33 − R30`, neto ejecutable 1× | **primario confirmatorio** | 0,05/32 unilateral |
| `R34 − R30`, neto ejecutable 1× | robustez; **no** confirmatorio | determinista, sin alfa |
| `R30` frente a G0–G11 | fallback; **no** confirmatorio | determinista, sin alfa |
| Bloques, OOS, DD, PF, ops y fills | gates operativos pre-registrados | sin alfa adicional |

- Solo **R33 − R30** es una prueba inferencial. R34 y R30 son **gates deterministas** de elegibilidad; no se presentan como superioridad estadística.
- No se añaden brazos, celdas, subgrupos, bloques ni ventanas después de ver los datos. La familia de 32 celdas del plan no se amplía.
- **R34 no rescata a R33.** Si R33 falla, R34 solo puede habilitar un pre-registro nuevo. **R30 no rescata a R33 ni a R34**; es el fallback pre-registrado de última instancia.
- Si R33 pasa pero R34 falla, el estado es **FRAGIL_R33**: no se promociona R33 y no se baja automáticamente a R30.

---

## 2. Ventana forward posterior a H1

### 2.1 Definición congelada

| Elemento | Regla |
|---|---|
| Holdout H1 | `2026-07-01 → 2026-10-30`, **85 sesiones**, sellado; no se lee ni se usa |
| Inicio | Primera sesión elegible **≥ 2026-12-07**; si no hay sesión, la siguiente hábil |
| Pilot | Primeras **742 sesiones elegibles** desde el inicio |
| Confirmatorio | **5.002 sesiones elegibles** desde el mismo inicio; incluye las 742 del pilot |
| Fin | Cierre de la **5.002.ª** sesión elegible; regla por conteo, no por fecha |
| Bloques | B1–B4 de **834** sesiones; B5–B6 de **833**; total 5.002 |
| OOS | **B5 + B6** (1.666 sesiones), definido antes de la primera captura |
| B4 / “W4 literal” | Cuarto bloque; se reporta y se somete al gate ≤ 70 % |
| Concentración adicional | Bloque de mayor contribución al neto, mismo umbral 70 % |
| Rolls / festivos / sesión incompleta | Excluidos; no cuentan; no se imputan |
| H1 / W1–W6 / 2024 / burn-in / P1 | No se reutilizan |

La ventana empieza **después de H1** y también después del tramo `2026-10-31 → 2026-12-04`, que **no se usa**. El inicio `2026-12-07` es una regla prospectiva: no se elige después de ver resultados. No se reutiliza la ventana `2026-12-01_p1_dd2000` ni la ventana de 742 del plan de tres brazos; son dominios separados.

### 2.2 Por qué 5.002 y por qué un pilot de 742

El plan vigente fija **5.002 sesiones** para el contraste principal y **742** como pilot común de ejecución, daño y futilidad. 742 es el **14,8 %** de 5.002; **no confirma** el edge y no declara PASS. Con la frecuencia histórica de R33 (72/362), se esperan ~**148 ops** en 742 y ~**995** en 5.002; R34 (73/362), ~**150** y ~**1.008**; R30 (68/362), ~**139** y ~**939**. El mínimo de **60 ops por brazo** es un gate de integridad, no una razón para alargar la muestra.

5.002 sesiones son ~20 años a ~252 sesiones/año; 742 son ~3 años. No hay atajo que preserve la potencia. Si no se alcanzan las 5.002, el estado es `INCONCLUSO`; no se amplía.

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
| `R33` | **0,33** | primaria |
| `R34` | **0,34** | robustez |
| `R30` | **0,30** | fallback / control |

Los tres brazos clonan la config viva y aplican **solo**:

```text
strategy.or_retracement_pct = <0,33 | 0,34 | 0,30>
execution.fill_model = next_open
mode = paper
live.live_enabled = false
live.broker = none
feed.loop_sessions = false
feed.exclude_roll_sessions = true
feed.series_mode = raw
```

No se cambia stop, TP, validez, retest, sizing, SMT, ORB, cooldown, horario ni contratos. La comparación de la familia es de **una sola palanca**: el porcentaje de retracement. R33 − R34 y R34 − R30 no son contrastes confirmatorios; solo describen la vecindad.

### 3.2 Fuente y hashes

| Elemento | Ruta / valor |
|---|---|
| Config viva fuente | `profiles/live_8765/config.json` |
| SHA-256 de la config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Config viva canónica | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` |
| Raw de referencia | `data/real/bars_mnq_nq_es_1m.csv` |
| SHA-256 del raw | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Holdout H1 | `2026-07-01 → 2026-10-30`, 85 sesiones, sellado |

Los perfiles forward se crearán **solo en fase 0**, después de autorización explícita; este documento no los crea. El hash de la config viva se verifica antes y después de la captura. Cualquier cambio de config, código, feed o coste después de la primera captura **ANULA** el forward.

---

## 4. Ledger y clasificación de fills

### 4.1 Ledger primario

- **Señal elegible:** señal de R33, R34 o R30 en una sesión elegible.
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

La suma debe ser **100 %** de las señales, con **0 imputadas** y **0 conversiones artificiales**. La conciliación se hace por `signal_id` entre la captura forward, el ledger de fills y el ejecutor/replay que produjo el P&L.

**Gate de conciliación:** 0 señales sin clasificar, 0 duplicadas, 0 fills inventados y 0 diferencias entre captura y ledger. Si hay cualquier discrepancia no explicada, el estado es `INCONCLUSO` o `ANULA`, nunca PASS. El `fill_rate` se reporta por brazo y régimen; **no se usa para rescatar** un neto bajo ni se cuenta como P&L.

Si la cobertura mensual es **< 80 %**, faltan **> 5 sesiones consecutivas**, hay **> 10 %** de señales `unclassifiable` o el fill rate no se puede conciliar, el forward es `INCONCLUSO`; no se imputan datos.

---

## 5. Gates

Todos se evalúan **una sola vez** al cierre de la 5.002.ª sesión elegible, sobre el ledger ejecutable 1× salvo donde se indique 2×. Los gates G0–G11 se aplican a **cada brazo**; G12 solo a la primaria; G13 a R34; G14 a R30.

| # | Gate | Regla exacta | Aplica a | Si falla |
|---:|---|---|---|---|
| G0 | Neto | `net_1× > 0` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G1 | PF | `PF_1× ≥ 1,10` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G2 | OOS 1× | `net_1×(B5+B6) > 0` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G3 | OOS 2× | `net_2×(B5+B6) > 0` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G4 | DD 1× | `DD_1× ≤ 2.000` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G5 | DD 2× | `DD_2× ≤ 2.000` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G6 | B4 / W4 literal | `net(B4) / net(total) ≤ 70 %` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G7 | Concentración | bloque de mayor contribución / neto ≤ 70 % | R33, R34; R30 se reporta | Esa rama no es elegible |
| G8 | Ex-B4 | `net(total) − net(B4) > 0` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G9 | Bloques | `≥ 5/6` bloques con `net > 0` | R33, R34; R30 se reporta | Esa rama no es elegible |
| G10 | Operaciones | `≥ 60 ops` | R33, R34, R30 | `INCONCLUSO` |
| G11 | Fills | 100 % clasificadas y conciliadas; `fill_rate` reportado | R33, R34, R30 | `INCONCLUSO` o `ANULA` |
| G12 | Primario | IC95 % inferior de `Δnet_1×(R33−R30) > 0` y p unilateral `< 0,05/32` | R33−R30 | `NO_CONFIRMADO` |
| G13 | Robustez R34 | G0–G11 de R34 + `Δnet_1×(R34−R30) > 0` + `net_1×(R34) ≥ 0,95 × net_1×(R33)` si R33 > 0 | R34 | `FRAGIL_R33` / R34 no elegible |
| G14 | Fallback R30 | G0–G11 de R30; solo si G12 y G13 fallan | R30 | R30 no elegible |

**Notas de interpretación**

- **B4 / W4 literal:** en el forward no existe el W4 histórico; se usa **B4**, el cuarto bloque pre-registrado. G7 es el equivalente conservador: si cualquier bloque concentra >70 %, no pasa aunque B4 no sea el peor.
- **Ex-B4:** se calcula contra B4. G8 exige que el resto del forward sea positivo en absoluto, no solo “menos negativo”.
- **DD:** se mide sobre la curva de fills con capital 25.000, peak-to-trough, con la convención del runner. `DD ≤ 2.000` pasa; `> 2.000` falla; se usa el valor observado sin redondear.
- **PF:** ganancia bruta / |pérdida bruta| de los fills. Si no hay pérdidas, el PF no es evaluable y el estado es `INCONCLUSO`, no PASS.
- **Ops:** se cuentan fills, no señales. Los no-fills no cuentan como operaciones.
- **Fill rate:** se reporta, pero el gate es de **conciliación**, no un umbral de rentabilidad. Un fill rate bajo no se compensa con P&L teórico.
- **R30 control:** G0–G9 de R30 se reportan, pero no son requisito para que R33 pase G12; sí lo son G10–G11 (comparación válida). Para que R30 sea fallback, debe pasar G0–G11.
- **G13:** el ratio 0,95 solo se exige si R33 tiene neto positivo. Si R33 ≤ 0, R34 puede ser robusto si pasa G0–G11 y `Δnet(R34−R30) > 0`; no se usa un ratio contra un neto no positivo.
- **G12/G13/G14 no se corrigen entre sí:** G12 es el único test con alfa; G13/G14 son gates deterministas. No se añade alfa por la familia de tres brazos.

---

## 6. Estados de decisión

| Estado | Condición | Acción |
|---|---|---|
| **PASA_R33** | R33 pasa G0–G12; R34 pasa G13; R30 pasa G10–G11 | Habilita un **nuevo** pre-registro de despliegue de R33; **no** toca el 8765 ni autoriza LIVE |
| **FRAGIL_R33** | R33 pasa G0–G12; R30 pasa G10–G11; pero R34 no pasa G13 | No se promociona R33; se documenta la fragilidad; **no** se baja a R30 |
| **ROBUSTEZ_R34** | R33 no pasa G12 o G0–G11; R34 pasa G0–G11 y G13; R30 pasa G10–G11 | R34 solo habilita un **pre-registro nuevo**; no se promociona directamente |
| **FALLBACK_R30** | R33 y R34 no pasan; R30 pasa G0–G11 | R30 solo habilita un **pre-registro de fallback nuevo**; no se promociona directamente |
| **NO_PASA** | Ninguna rama cumple su condición | Se mantiene la config viva 0,382; no se promociona nada |
| **INCONCLUSO** | <60 ops, muestra incompleta, 2× ausente, cobertura <80 %, fills no conciliados o p no evaluable | No se adopta; **no se amplía** |
| **ANULA** | H1/W1–W6/2024/burn-in/P1 reutilizados, backfill, cambio de config/feed/coste/código, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO`; después, la primera condición positiva en el orden `PASA_R33 > FRAGIL_R33 > ROBUSTEZ_R34 > FALLBACK_R30 > NO_PASA`. Si falla G10 o G11 en cualquier brazo, el estado es `INCONCLUSO` o `ANULA` antes de evaluar estos estados; `PASA_R33`, `FRAGIL_R33` y `ROBUSTEZ_R34` exigen R30 con G10–G11 válidos. Un `PASA_R33` no se convierte en deployment sin un nuevo pre-registro. Un `ROBUSTEZ_R34` o `FALLBACK_R30` **no** es una promoción: solo abre un pre-registro nuevo con muestra limpia.

---

## 7. Regla de parada

### 7.1 Mirada intermedia: 742 sesiones

Hay **una sola** mirada intermedia, al cierre de la **742.ª** sesión elegible. Es una mirada de **seguridad, futilidad e integridad**, no de eficacia. No se declara PASS ni se cambia el tamaño muestral.

Se detiene la captura si ocurre cualquiera:

1. **Daño primario/robustez:** `DD_1× > 2.000` o `DD_2× > 2.000` en **R33 o R34** con datos completos → `DESCARTA` por riesgo; no se continúa. El umbral es estrictamente mayor; `DD = 2.000` no dispara la parada y se evalúa con el gate final `≤ 2.000`.
2. **Futilidad primaria:** `Δnet_1×(R33 − R30) < 3.690` (umbral del plan, ledger `next_open`) → `INCONCLUSO` por futilidad; no se gastan las 4.260 sesiones restantes. El umbral **3.130** del ledger híbrido antiguo **no se usa**.
3. **Futilidad direccional:** `Δnet_1× ≤ 0` y p unilateral > 0,50 → `INCONCLUSO` por futilidad.
4. **Integridad:** cobertura mensual <80 %, >5 sesiones consecutivas faltantes, cambio de hash de config/feed/código, feed distinto por brazo, fills no conciliados o `unclassifiable` >10 % → `ANULA` o `INCONCLUSO`, según la causa.

**R30 en el pilot:** si R30 sufre daño de DD, **R30 queda inelegible como fallback**, pero sigue siendo el control para G12/G13 si su ledger es válido. No se cambia el control ni se sustituye por R34.

No hay parada por éxito. Un resultado intermedio positivo **no** se reporta como PASS; se espera al final. Si el pilot para por futilidad, **no se evalúan R34 ni R30 como rescate**; el fallback no se mira después de una parada por futilidad.

### 7.2 Cierre final: 5.002 sesiones

- Se analiza **una sola vez** al cierre de la 5.002.ª sesión elegible.
- No se añaden sesiones, bloques, brazos, umbrales ni subgrupos después.
- Si no se alcanzan 5.002 sesiones, faltan ops, falta el 2× o falta la conciliación de fills → `INCONCLUSO`; **no se amplía** la ventana.
- Si falla cualquier gate G0–G14 → se aplica la consecuencia de la tabla; **no se rescata** con R34, R30, TP3, límite, filtro B4-only, “quitar no-fills” ni “contar no-fills”.
- Si el estado es `ANULA` o `INCONCLUSO`, no se reutiliza la muestra para un nuevo intento; se documenta y se diseña otra muestra limpia.

### 7.3 Secuencia de análisis

1. Cerrar la captura y congelar el CSV con hash.
2. Verificar que R33, R34 y R30 usaron el mismo feed, periodo, costes y ventana.
3. Producir señales y fills por brazo.
4. Aplicar el clasificador de fills y el ledger 1×/2×; conciliar por `signal_id`.
5. Verificar G10–G11 y la integridad de la muestra.
6. Evaluar G0–G9 para R33 y R34; G12; G13; G14 si aplica.
7. Emitir **un solo estado** y un solo informe.
8. No reabrir la muestra ni repetir el análisis con otro corte.

---

## 8. Fase 0: lo que habría que construir antes de ejecutar

Nada de esto se hace en este acto.

### 8.1 Perfiles

Tres perfiles nuevos e inmutables, planificados:

```text
profiles/fwd_r33_20261204/config.json
profiles/fwd_r34_20261204/config.json
profiles/fwd_r30_20261204/config.json
```

Cada uno clona `profiles/live_8765/config.json` y aplica solo:

```text
strategy.or_retracement_pct = 0,33 | 0,34 | 0,30
execution.fill_model = next_open
mode = paper
live.live_enabled = false
live.broker = none
feed.provider = csv
feed.csv_path = data/forward/familia_r33_r34_20261204/bars_forward.csv
feed.series_mode = raw
feed.exclude_roll_sessions = true
feed.loop_sessions = false
feed.replay_speed = 1.0
feed.start_date = ""
```

No se edita `profiles/live_8765/config.json`; se lee y se clona. El hash de cada perfil se calcula en fase 0, no ahora.

### 8.2 Captura y replays

- Una sola captura forward de barras, `data/forward/familia_r33_r34_20261204/bars_forward.csv`; el archivo **no existe** todavía.
- Tres replays offline sobre la misma captura; ningún brazo envía órdenes, abre broker, escribe DB o llama al 8765.
- No se usan barras ajustadas, sintéticas, backfill ni series distintas por brazo.
- El motor no se ejecuta en este acto.

### 8.3 Verificador de fase 0

Antes de `can_execute=true`, un verificador debe comprobar:

1. Los tres perfiles difieren de la fuente solo en las claves permitidas.
2. Los tres perfiles difieren entre sí solo en `or_retracement_pct`: `0,33`, `0,34` y `0,30`.
3. Los tres usan el mismo `csv_path`, `next_open`, `paper` y `live=false`.
4. El hash de `profiles/live_8765/config.json` no cambió.
5. La captura empieza en la primera sesión ≥ `2026-12-07` y no contiene H1, W1–W6, 2024, burn-in ni la ventana P1.
6. El ledger clasifica el 100 % de las señales y concilia el neto con el motor dentro de tolerancia cero para fills conservados.
7. Los tres brazos tienen ≥ 60 ops esperadas y el 2× es reproducible.

Si algo falla, el plan sigue `can_execute=false`.

---

## 9. Evidencia histórica y límites

### 9.1 Contexto corregido (in-sample, no confirmación)

| Brazo | Ops | Neto 1× | PF | DD | W4 % | Ex-W4 | OOS | Bloques + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **R33** | 72 | **+6.429,92** | 1,96 | 1.438,12 | **64,35 %** | **+2.292,08** | **+509,28** | **5/6** |
| **R34** | 73 | +6.268,62 | 1,98 | 1.516,40 | 55,28 % | +2.803,34 | +543,30 | 4/6 |
| **R30** | 68 | +4.291,10 | 1,67 | 1.683,42 | 83,56 % | +705,32 | +610,04 | 5/6 |

- Deltas históricos: `R33 − R30 = +2.138,82`; `R34 − R30 = +1.977,52`; `R34 − R33 = −161,30`.
- **R33** es la primaria: pasa los gates aplicables en la muestra histórica a 1×. **R34** falla G9 (4/6) pese a su mejor W4/ex-W4; por eso es robustez, no co-primaria. **R30** falla G6 (W4 83,56 %) y no puede ser fallback sin volver a pasar los gates en forward.
- Son cifras de W1–W6, con 0 no-fills primarios y `next_open`. **No** son forward: W5/W6 se usaron para elegir la vecindad 0,28–0,34, y la Gate 2 anterior quedó invalidada.

### 9.2 Coste 2× y límites

- El estrés de coste 2× (1,24/lado + 2 ticks) está medido para R33 y la original: R33 +6.146,82 / PF 1,91 / DD 1.384,76 / OOS +447,06; original +347,38 / PF 1,07 / DD 2.064,14 / OOS −2.018,38. **R34 y R30 a 2× no están medidos**; el forward los medirá.
- El ranking se mantiene a coste 2×, pero R33 falla G9 por W6 (−37,14; 4/6). Es una cautela, no una confirmación; el forward debe medir G9 con datos nuevos.
- La vecindad es in-sample; el forward es la única validación limpia. El pilot de 742 no confirma el edge.
- El ledger forward depende de fills reales; el modelo OHLC no prueba cola, parciales ni prioridad.
- 5.002 sesiones son ~20 años; el pilot de 742 permite parar antes por futilidad/daño.

---

## 10. Prohibiciones y controles de este acto

1. **No** se ejecuta backtest, replay, forward, paper ni LIVE.
2. **No** se crea ventana, perfil, captura, CSV, DB ni orden.
3. **No** se consulta el 8765 por HTTP ni se toca su proceso.
4. **No** se modifica `profiles/live_8765/config.json`, su DB, `data/`, H1, W1–W6, 2024, burn-in ni la ventana P1.
5. **No** se modifica ningún lock o documento previo; este pre-registro solo declara que el documento de 0,33 del 2026-12-04 queda histórico para esta familia.
6. **No** se promociona R33, R34 ni R30; no se autoriza LIVE.
7. **No** se hace commit ni push.
8. **No** se reejecuta la vecindad 0,28–0,34 ni se usan sus cifras como forward.

**Controles de cierre:** hash de config antes/después, listener 8765 `127.0.0.1:8765` sin cambios, sin órdenes, sin DB, sin reinicio y sin H1. El estado es `pre_registered_not_executed`; `can_execute=false`.

---

## 11. Resumen machine-readable (para materializar el lock)

```json
{
  "schema": "forward-family-r33-r34-preregistration-v1",
  "status": "pre_registered_not_executed",
  "can_execute": false,
  "date": "2026-12-04",
  "hypothesis": "H-FWD-FAM-033-034-2026-12-04",
  "supersedes_for_execution": "docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md",
  "arms": {
    "R33": {"or_retracement_pct": 0.33, "role": "primary"},
    "R34": {"or_retracement_pct": 0.34, "role": "robustness"},
    "R30": {"or_retracement_pct": 0.30, "role": "fallback_control"}
  },
  "window": {
    "holdout_h1": {
      "id": "H1",
      "start": "2026-07-01",
      "end": "2026-10-30",
      "sessions": 85,
      "sealed": true
    },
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
    "end_rule": "close of 5002nd eligible session",
    "no_extension": true
  },
  "costs": {
    "commission_per_contract_side_1x": 0.62,
    "commission_per_contract_side_2x": 1.24,
    "slippage_ticks_1x": 1,
    "slippage_ticks_2x": 2,
    "max_slippage_ticks": 4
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
    "primary_p_one_sided_max": 0.0015625,
    "robustness_delta_min_exclusive": 0,
    "robustness_net_ratio_min": 0.95,
    "fallback_requires_primary_and_robustness_fail": true
  },
  "decision_states": [
    "PASA_R33",
    "FRAGIL_R33",
    "ROBUSTEZ_R34",
    "FALLBACK_R30",
    "NO_PASA",
    "INCONCLUSO",
    "ANULA"
  ],
  "stopping": {
    "pilot_742": {
      "dd_stop_primary_or_robustness": 2000.0,
      "dd_stop_comparison": ">",
      "futility_delta_1x_below": 3690.0,
      "directional_p_above": 0.50,
      "r30_dd_effect": "fallback_ineligible_control_remains",
      "no_success_at_interim": true
    },
    "final_5002": "one_shot_no_extension",
    "h1": "sealed"
  },
  "integrity": {
    "same_feed_all_arms": true,
    "same_window_all_arms": true,
    "same_costs_all_arms": true,
    "no_signal_price": true,
    "no_no_fill_imputation": true,
    "no_h1": true,
    "no_live_8765": true
  }
}
```

---

## 12. Fuentes

| Fuente | Uso |
|---|---|
| `docs/PRE_REGISTRO_FORWARD_RETR33_2026-12-04.md` | Diseño base de ventana, gates, ledger y stopping; queda histórico para esta familia |
| `docs/PLAN_MEJORAS_RENTABILIDAD_8765_2026-12-04.md` §6.2 | Presupuesto 742 → 5.002 y gates del plan |
| `reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md` | Decisión y tabla de cinco brazos |
| `reports/comparacion_viva_vs_original_raw_20261204/TABLAS.md` | Agregado, ventanas, palancas, regímenes, bootstrap y haircut |
| `reports/coste2x_original_retr33_20261204/INFORME_COSTE2X_20261204.md` | Estrés de coste 2× de R33 y original |
| `docs/PRE_REGISTRO_PUERTAS_1_2_2026-12-04.md` | H1, ledger de fills y conciliación |
| `docs/DECISION_SIGUIENTES_PASOS_8765_2026-12-03.md` §3.11, §4.2 | Secuencia y reglas de parada |
| `docs/FORWARD_OPERACION.md` | Separación 8765/forward |

---

**Veredicto de este acto:** diseño congelado, **no ejecutado**. R33 es la primaria; R34 es robustez; R30 es fallback/control. Nada se promociona, no se toca el 8765 y `can_execute=false`.
