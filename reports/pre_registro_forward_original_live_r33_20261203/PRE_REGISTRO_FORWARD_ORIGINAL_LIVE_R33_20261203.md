# Pre-registro forward de tres brazos — original, viva(`next_open`) y 0,33

**Versión:** 1.0  
**Fecha:** 2026-12-03  
**Hipótesis:** `H-FWD-3ARM-ORIGINAL-LIVE-R33`  
**Lock:** `reports/pre_registro_forward_original_live_r33_20261203/pre_registro_forward_original_live_r33_20261203.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela **solo el diseño** de un forward de tres brazos:
> original `C`, viva `L` con fill común `next_open`, y candidata `R33`
> (`or_retracement_pct=0,33`). **No** crea ventana, perfiles, captura, CSV,
> DB, replay, backtest ni forward; **no** consulta el 8765 por HTTP; **no**
> toca su configuración, su DB, `data/`, H1, la ventana de 742, W1–W6, 2024
> ni el burn-in. **No** modifica ningún lock o documento previo. **No**
> autoriza promoción, paper en tiempo real ni LIVE. El único efecto de este
> acto son este documento y su lock.

---

## 0. Respuesta corta

Se pre-registra un forward prospectivo con **tres brazos** sobre una sola
captura y el mismo ledger:

| Brazo | Configuración | Papel |
|---|---|---|
| **C** | original canónica `5/200/150/12`, TP 3R, `or_mid`/`close`, `next_open` | control histórico |
| **L** | viva `8/300/210/24`, TP 2R, `or_retracement=0,382`/`touch`, `next_open` | referencia de despliegue |
| **R33** | L con **`or_retracement_pct=0,33`** | candidata primaria |

La comparación limpia es **`R33 − L`**, que cambia **una sola clave**. La
original `C` se incluye como **benchmark absoluto**, no como una palanca
única: `C − L` cambia siete claves y no se usa para el contraste primario.

La ventana es **nueva y futura**: warm-up `2026-12-07 → 2026-12-11`, primera
sesión objetivo **`2026-12-14`**, **742 sesiones evaluables**, fin por conteo.
No se reutiliza la ventana `FWD8765-2026-12-01-A`, que ya empezó en el pasado,
ni las ventanas P1 de `2026-12-01`.

**Gate de promoción, en una frase:** `R33` debe superar a `L` en neto
ejecutable 1× con `p` unilateral `< 0,025` e IC95 % inferior `> 0`, superar
también a `C` en el punto estimado, y pasar DD, costes 2×, calidad, fills y
robustez. Un PASS **no** cambia el 8765: solo habilita un nuevo pre-registro
de confirmación.

---

## 1. Pregunta, hipótesis y familia de contrastes

### 1.1 Pregunta

En una muestra forward nueva, con el mismo feed, los mismos costes y el mismo
`next_open` en los tres brazos:

1. ¿La candidata **`R33`** obtiene más neto ejecutable que la viva **`L`**,
   cambiando solo el porcentaje de retroceso?
2. ¿`R33` conserva el riesgo y la calidad, y supera también a la original
   **`C`** en el punto estimado?
3. ¿La ventaja, si existe, sobrevive al coste 2×, al haircut de fills y a la
   concentración por bloque?

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1×(R33 − L) > 0`, con `p` unilateral de bootstrap
  `< 0,025` y límite inferior del IC95 % `> 0`.
- **H2 (co-criterio de riesgo):** `Δ expectancy R(R33 − L) > 0`; si el neto
  sube pero la expectancy por riesgo no, la diferencia es sizing, no edge.
- **H3 (benchmark):** `net_1×(R33) > 0`, `net_1×(R33) > net_1×(C)` y
  `net_1×(R33) > net_1×(L)` en el punto estimado. `R33 − C` es descriptivo,
  no confirmatorio.
- **H4 (riesgo/calidad):** `DD(R33) ≤ 2.000` en 1× y 2×; `DD(R33)` no peor
  que `C` ni que `L`; `net_2×(R33) > 0`; `PF_1× ≥ 1,10`; `PF_2× ≥ 1,10`;
  `drop-best-3 > 0`; `at-fill-only > 0`.
- **H5 (robustez):** `R33` positivo en **5/6 bloques**; `Δ(R33 − L) > 0` en
  **4/6 bloques**; W4 **≤ 70 %** del neto; top trade **≤ 50 %** del bruto.
- **H0:** `Δnet_1×(R33 − L) ≤ 0`, o `p ≥ 0,025`, o IC que incluye cero, o
  fallo de DD/costes/calidad/fills/robustez, o muestra incompleta. No se
  promociona “el que menos pierde”.

### 1.3 Familia y multiplicidad

| Contraste | Papel | Alfa |
|---|---|---:|
| `R33 − L` neto ejecutable 1× | **primario confirmatorio** | 0,025 unilateral |
| `R33 − C` neto ejecutable 1× | benchmark descriptivo | sin alfa |
| `L − C` neto ejecutable 1× | benchmark descriptivo | sin alfa |
| `R33 − L` expectancy R | co-criterio del primario | sin alfa propio |
| `R33 − C` y `L − C` expectancy R | apoyo descriptivo | sin alfa |

No hay Holm porque **solo hay un contraste confirmatorio**. Los contrastes
contra `C` no rescatan el primario: si `R33` no supera a `L`, no se promueve
aunque bata a `C`. La original es un **benchmark de misión**, no un segundo
intento.

**Por qué `C` sí es un brazo y no un contraste de una palanca:** la decisión
de promoción exige que la candidata sea mejor que la referencia original en
el punto estimado; excluirla del forward dejaría esa pregunta sin medir en la
misma muestra. Se incluye como brazo de benchmark, pero no se le asigna alfa
ni se usa para convertir un fallo de `R33 − L` en un “empate”.

---

## 2. Brazos y diferencia exacta

### 2.1 Configuración congelada

Todos los brazos comparten feed, timestamps, ventana, ORB, SMT, riesgo base,
comisiones, slippage y `next_open`. Solo cambian las claves de la tabla:

| Campo | C — original | L — viva con fill justo | R33 — candidata |
|---|---:|---:|---:|
| `risk.max_contracts` | 5 | 8 | 8 |
| `risk.max_sl_ticks` | 200 | 300 | 300 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 | 1,0 |
| `risk.max_daily_loss_pct` | 3,0 | 3,0 | 3,0 |
| `risk.max_trades_per_day` | 3 | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 | 1 |
| `risk.min_stop_or_ratio` | 0,0 | 0,0 | 0,0 |
| `strategy.setup_validity_minutes` | 150 | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 12 | 24 | 24 |
| `strategy.tp_rr` | 3,0 | 2,0 | 2,0 |
| `strategy.entry_reference` | `or_mid` | `or_retracement` | `or_retracement` |
| `strategy.entry_trigger` | `close` | `touch` | `touch` |
| `strategy.or_retracement_pct` | 0,382 (inactivo) | 0,382 | **0,33** |
| `execution.fill_model` | `next_open` | `next_open` | `next_open` |
| `mode` | `paper` | `paper` | `paper` |
| `live.live_enabled` | `false` | `false` | `false` |
| `live.broker` | `none` | `none` | `none` |

El resto de la estrategia es idéntico: MNQ/NQ/ES, ORB 09:00–10:00 ET, SMT
activo, confirmación 15m, ruptura con buffer 2 ticks, rango mínimo 10 ticks,
ventana 09:00–15:30, cierre 15:55, cooldown 5 min, sin reentrada tras falso
breakout, comisión 0,62/lado, slippage 1 tick, sin fills parciales y
`min_stop_or_ratio=0`.

### 2.2 Diff exacto

Verificado con los tres Settings y un override común de feed, `paper`,
`live=false`, `next_open` y `replay_speed=1.0`:

- **`C − L`: 7 claves.**
  - `risk.max_contracts: 5 → 8`
  - `risk.max_sl_ticks: 200 → 300`
  - `strategy.setup_validity_minutes: 150 → 210`
  - `strategy.retest_tolerance_ticks: 12 → 24`
  - `strategy.tp_rr: 3,0 → 2,0`
  - `strategy.entry_reference: or_mid → or_retracement`
  - `strategy.entry_trigger: close → touch`
- **`L − R33`: 1 clave.**
  - `strategy.or_retracement_pct: 0,382 → 0,33`
- **`C − R33`: 8 claves.**
  - Las 7 de `C − L`, más `strategy.or_retracement_pct: 0,382 → 0,33`.
  - En `C`, `or_retracement_pct` está **inactivo** porque
    `entry_reference=or_mid`; la diferencia efectiva de estrategia sigue
    siendo la de `C − L`, no una palanca de 0,382→0,33.

No hay diferencias de SMT, ORB, horario, sizing, cooldown, riesgo diario,
comisiones ni feed después del override. `feed.replay_speed` se normaliza a
**1,0** en los tres brazos para que no sea una diferencia efectiva.

### 2.3 Qué es y qué no es cada brazo

- **`C` no es `profiles/backtest_real/config.json` tal cual.** Ese archivo
  contiene `210/24`; la original se reconstruye con el parche en memoria
  `setup_validity_minutes=150` y `retest_tolerance_ticks=12`. No se edita el
  archivo.
- **`L` no es el 8765 nativo con `signal_price`.** `L` es la estrategia viva
  con el fill común `next_open`; su resultado nativo (`+4.883,88`) no se usa
  como brazo porque no es comparable con `C` y está inflado por fills no
  ejecutables. `L` es el mismo concepto que el brazo `L` del pre-registro de
  tres brazos original/live/P1.
- **`R33` no es `retr30` (0,30).** Es 0,33, la celda que conserva OOS
  positivo en la evidencia histórica, pero con un forward nuevo.
- **No hay brazos adicionales:** no se prueba 0,30, 0,34, P1, P2, TP 3R con
  la viva, filtros horarios, cambio de contratos, break-even ni ninguna
  combinación. Tampoco se prueba el fill límite.

---

## 3. Reglas del forward

1. **Una sola captura prospective** de barras, un solo feed y un solo
   calendario para los tres brazos.
2. **Tres replays offline** sobre la misma captura; ningún brazo abre broker,
   envía órdenes, escribe DB, arranca paper en tiempo real ni llama al 8765.
3. **Mismo feed, mismos timestamps, mismas sesiones y mismo `next_open`** en
   `C`, `L` y `R33`. La única diferencia de ejecución es la derivada de la
   configuración; no se permite un fill distinto por brazo.
4. **Sin búsqueda de parámetros, sin añadir/quitar brazos, sin cambiar el
   umbral, el sizing, el TP, el stop, el feed, los costes ni la ventana**
   después de la primera captura.
5. **Sin miradas intermedias de eficacia.** Solo hay una mirada de seguridad
   a 371 sesiones (50 %) para DD, sin leer el primario. El análisis de
   eficacia es único, al cierre de la sesión 742.
6. **Sin subgrupos de rescate:** no se promociona por mes, bloque, dirección,
   hora, SMT, anchura del OR ni cola. Los bloques se reportan, no se usan para
   cambiar el gate.
7. **Sin backfill, sintéticos, datos ajustados ni sesiones imputadas.** Las
   sesiones rolls, festivos y barras incompletas se excluyen y no se rellenan.
8. **Sin H1, W1–W6, 2024, burn-in ni la ventana de 742 antigua.** Cualquier
   lectura de esas muestras invalida el forward.
9. **Un solo análisis final**, un solo estado y un solo informe. El lock es
   one-shot: no se reabre la muestra para un segundo intento.

---

## 4. Ventana, muestra y mínimos

### 4.1 Ventana nueva

La ventana `FWD8765-2026-12-01-A` **no se usa**: su primera sesión ya está en
el pasado y no se puede capturar prospective sin backfill. Se crea una
ventana nueva:

| Elemento | Regla |
|---|---|
| `window_id` | **`FWD3ARM-2026-12-14-A`** |
| Warm-up | **2026-12-07 → 2026-12-11**, excluido |
| Primera sesión objetivo | **2026-12-14** |
| Sesiones evaluables | **742** |
| Fin | cierre de la **742.ª** sesión elegible; fecha exacta se materializa en T0 |
| Fin esperado | ~2029-12-14 (no es una fecha contractual) |
| Bloques | **F1–F6: 122 / 125 / 123 / 125 / 122 / 125** (suma 742) |
| Contratos / rolls | 39 contratos, 36 rolls; **12 rolls excluidos** |
| Festivos | excluidos |
| Sesión incompleta | no cuenta y no se imputa |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |

La regla de fin es por **conteo de sesiones elegibles**, no por fecha. El
calendario exacto y los límites de cada bloque se fijan en T0; no se cambian
después de la primera captura.

**Ventanas prohibidas:** H1 (`2026-07-01 → 2026-10-30`), W1–W6
(`2025-01-10 → 2026-06-30`), 2024, burn-in, `FWD8765-2026-12-01-A`,
`2026-12-01_p1_filter025`, `2026-12-01_p1_dd2000`, `HARNESS-*` y cualquier
ventana de 742 ya consumida.

### 4.2 Mínimos de muestra

- **≥ 720 / 742** sesiones evaluadas.
- Ningún mes con cobertura **< 80 %**; ningún hueco **> 5 sesiones**.
- **≥ 60 operaciones cerradas por brazo** (`C`, `L`, `R33`).
- **≥ 5/6 bloques** con **≥ 6 operaciones** por brazo.
- **≥ 5 cortos por brazo**; si no, `INCONCLUSO_SHORT`.
- **≥ 12/36 meses** con operaciones; máximo **4 meses consecutivos** sin
  operaciones.
- Cualquier falta estructural es `INCONCLUSO` o `ANULA`; no se rellena con
  backfill ni se amplía la muestra.

### 4.3 Operaciones esperadas

Con las tasas históricas W1–W6 sobre 362 sesiones:

| Brazo | Señales históricas | Operaciones esperadas en 742 |
|---|---:|---:|
| C | 38 | ~77,9 |
| L | 72 | ~147,6 |
| R33 | 72 | ~147,6 |

Son estimaciones de trabajo, no promesas. El mínimo de 60 por brazo es un
gate de integridad, no una regla para alargar la ventana.

---

## 5. Costes

| Régimen | Comisión/lado | Slippage/lado | Tick value | Uso |
|---|---:|---:|---:|---|
| **1×** | **0,62 USD** | **1 tick** | 0,50 USD | primario |
| **2×** | **1,24 USD** | **2 ticks** | 0,50 USD | gate obligatorio de costes/DD |
| **All-in** | 1,24 USD | 2 ticks + MOC 2 ticks + latencia 1 barra | 0,50 USD | estrés, no primario |

- `tick_size=0,25`, `tick_value=0,50`, `point_value=2,0`.
- No hay funding/swap: es un futuro; el coste explícito es comisión más
  slippage.
- El 2× duplica comisión y slippage, **no** el precio, el tamaño ni las
  señales. Se aplica a las mismas operaciones y sesiones.
- El all-in se aplica sobre los fills conservados; no es una cota inferior ni
  una predicción.
- Capital de referencia: **25.000 USD por bloque**, sin arrastrar equity entre
  bloques; el neto total es la suma de los seis bloques y el DD es el máximo
  DD de bloque. No se recalcula el sizing por equity dentro del bloque.

---

## 6. Ledger ejecutable

### 6.1 Endpoint primario 1×

```text
ledger_1x = next_open − never_fillable_before_exit
```

Reglas, idénticas al clasificador de `reprice_retr33_34_20261202`:

- Nivel de entrada: `meta.signal_entry`.
- Largo llena si `low <= level`; corto si `high >= level`.
- Ventana: la vela de `entry_ts` y, si no, `entry_ts+60 … exit_ts+60`.
- Si el nivel no se toca antes de la salida, la señal es
  `never_fillable_before_exit` y **se elimina** del ledger; no se imputa, no se
  convierte en trade y no recibe P&L.
- P&L del trade conservado: `(exit − next_open) × dirección × qty × 2,0 −
  fees`, con el `next_open` del motor y el slippage de 1 tick por lado.
- Comisión base: **0,62 USD/contrato/lado**.
- No se re-simula el motor para el ledger: se clasifican las señales y se
  aplica el P&L `next_open` ya producido por el replay.

**Limitación declarada:** es un ledger híbrido de **disponibilidad de fill**;
exige toque pero valora a `next_open`, no al precio del toque. No modela cola,
prioridad ni parciales.

### 6.2 Lentes obligatorias

| Lente | Definición | Uso |
|---|---|---|
| **1× ejecutable** | 0,62/lado, 1 tick, no-fills fuera | **primario** |
| **2× ejecutable** | 1,24/lado, 2 ticks, mismos fills | gate de costes y DD |
| **All-in** | latencia 1 barra, slip 2 ticks, MOC 2 ticks, 1,24/lado | estrés |
| **At-fill-only** | solo fills en la vela de entrada; excluye `fillable_later` | dependencia de fills |
| **Next-open all** | todos los trades, sin haircut | contexto, no primario |

El 2× no cambia las señales ni el tamaño. El at-fill-only responde a una
pregunta distinta: si la ventaja desaparece al excluir fills posteriores, el
edge depende de una fillibilidad que el forward debe reproducir.

### 6.3 Contabilidad de no-fills

Cada señal debe quedar clasificada exactamente una vez como:

- `fillable_at_fill_bar`,
- `fillable_later`,
- `never_fillable_before_exit`.

La suma debe ser **100 %** de las señales, con **0 imputadas** y **0
conversiones artificiales**. Un no-fill no es un trade perdedor ni un trade
ganador: se excluye del ledger ejecutable y su P&L potencial solo se reporta
como contexto. Los no-fills se reportan por brazo, bloque y régimen.

---

## 7. Estadística y potencia

### 7.1 Unidad y emparejamiento

- **Unidad:** sesión. `net(s)` es la suma del P&L neto de las operaciones
  cerradas en la sesión `s`; `0` si no hay operación.
- `d(s) = net_R33(s) − net_L(s)`, emparejado por fecha. El estimando es
  `Δ = Σ_s d(s)` sobre las 742 sesiones.
- `C` se alinea por la misma fecha; si falta una sesión en un brazo, se
  elimina de los tres (borrado pareado) y se reporta. No se imputa.
- **Bootstrap:** 10.000 remuestreos de **bloques de 20 sesiones**, semilla
  **20261214**, IC95 % por percentiles 2,5/97,5; mínimo 9.500 réplicas
  válidas.
- **p primario:** unilateral, `H0: Δnet(R33 − L) ≤ 0`; se exige `< 0,025`.
  No se cambia a bilateral después de ver el resultado.
- **Un solo contraste confirmatorio:** `R33 − L`. `R33 − C` y `L − C` son
  descriptivos; no tienen alfa ni se usan para rescatar el primario.

### 7.2 Potencia

Con la evidencia histórica in-sample:

| Contraste | Efecto histórico | SE total aprox. | N80 aprox. | ¿742 basta? |
|---|---:|---:|---:|---|
| `R33 − L` | +5.212,42 | 1.459,78 | **~270 sesiones** | **Sí**, para el efecto histórico |
| `L − C` | +820,18 | 2.292,57 | **~26.884 sesiones** | **No**; solo descriptivo |
| `R33 − C` | +3.736,04 (punto) | no medido con rigor | no calculado | **No**; descriptivo |

`R33 − L` es el único contraste con potencia suficiente para el efecto
histórico a 742 sesiones. `L − C` no se puede presentar como confirmatorio:
742 sesiones solo detectan efectos del orden de **10,1k USD** para ese
contraste. `R33 − C` es un benchmark de punto, no una prueba de superioridad.

La potencia es una aproximación normal basada en el efecto y el SE históricos;
no garantiza el forward. El efecto de 0,33 se seleccionó mirando W1–W6, así
que el forward sigue siendo la única validación limpia.

### 7.3 Lectura prohibida

- No se declara “ganador” por un bloque, mes, subgrupo o cola.
- No se cambia el umbral, el sizing, el TP, el stop, el feed, la semilla ni la
  ventana después de ver los datos.
- No se alarga la muestra para buscar potencia.
- No se usa el OOS histórico W5–W6 como holdout limpio: fue reutilizado en la
  selección de la vecindad 0,28–0,34.
- No se compara el forward con la evidencia histórica como si fuera la misma
  muestra.

---

## 8. Gates y criterio de promoción

### 8.1 Integridad y muestra

| Gate | Regla |
|---|---|
| Hashes | protocolo, lock y los tres perfiles verificados; sin cambios después de T0 |
| Diff | `C−L` = 7 claves; `L−R33` = 1 clave; sin otras diferencias |
| Feed | mismo CSV, mismos timestamps, misma ventana y mismo `next_open` en los tres brazos |
| Ventana | 742 sesiones, warm-up y bloques exactos; cero H1/W1–W6/2024/burn-in/742 antigua |
| Datos | 39 contratos, 36 rolls, 12 rolls excluidos, 3 símbolos alineados, ORB completo, sin huecos injustificados |
| Captura | prospective, manifiesto por sesión, `captured_at_et` del mismo día, sin backfill ni sintéticos, SHA-256 por archivo |
| Determinismo | replay del 10 % dos veces con los mismos `signal_id` y operaciones |
| No-fills | 100 % de señales conciliadas; 0 imputadas; 0 duplicadas/huérfanas |
| One-shot | `analysis.json` no existe antes; un solo análisis de eficacia |

Si falla integridad: **`ANULA`**. Si falla la muestra mínima: **`INCONCLUSO`**.

### 8.2 Gates de promoción

```text
PASS_R33 =
  integridad & muestra &
  Δnet_1x(R33 − L) > 0 &
  p_unilateral(R33 − L) < 0,025 &
  IC95%_inferior(R33 − L) > 0 &
  Δexpectancy_R(R33 − L) > 0 &
  net_1x(R33) > 0 &
  net_1x(R33) > net_1x(C) &
  net_1x(R33) > net_1x(L) &
  DD_1x(R33) <= 2.000 &
  DD_2x(R33) <= 2.000 &
  DD(R33) <= min(DD(C), DD(L)) &
  net_2x(R33) > 0 &
  PF_1x(R33) >= 1,10 &
  PF_2x(R33) >= 1,10 &
  expectancy_R(R33) > 0 &
  drop_best_3_net(R33) > 0 &
  top_trade_share_gross(R33) <= 50% &
  at_fill_only(R33) > 0 &
  W4_share(R33) <= 70% &
  5/6 bloques con net(R33) > 0 &
  4/6 bloques con Δnet(R33 − L) > 0 &
  operaciones_cerradas(R33) >= 60
```

El DD es **estrictamente menor o igual** a 2.000; 2.000 exacto no pasa. El
`DD(R33) <= min(DD(C), DD(L))` exige que la candidata no empeore el riesgo de
ninguna de las dos referencias. El W4 se mide sobre el neto ejecutable de
`R33`; si el forward reproduce el 85,86 % histórico, **no pasa**.

### 8.3 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASS_R33** | Todos los gates de §8.1 y §8.2 | Habilita un **nuevo** pre-registro/decision memo; **no** cambia el 8765, no autoriza LIVE |
| **KEEP_LIVE** | Integridad/muestra OK; `R33` no pasa el primario, benchmark, DD o calidad, sin fallo catastrófico | Se mantiene la viva; no se promociona `R33` |
| **REVIEW_ORIGINAL** | `L` y `R33` muestran evidencia clara y negativa frente a `C` | Solo un memo separado puede considerar la original; este lock no la adopta |
| **FAIL** | Integridad/muestra OK, pero `Δnet(R33 − L) ≤ 0` o DD/calidad fallan con evidencia clara | No se promociona; no se rescata con subgrupos |
| **INCONCLUSO** | Faltan mínimos, IC incluye cero sin fallo claro, faltan cortos, cobertura incompleta o p no evaluable | No se adopta; no se amplía la muestra |
| **ANULA** | H1/W1–W6/2024/burn-in/742 antigua, backfill, sintéticos, cambio de config/feed/coste, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > FAIL > REVIEW_ORIGINAL > KEEP_LIVE >
PASS_R33`. La falta de datos no se convierte en `FAIL`; el estado por defecto
es **no cambiar el 8765**.

### 8.4 Lo que no se hace con el resultado

- No se promociona `R33` automáticamente.
- No se promociona `C` si `R33` falla.
- No se promociona `L` si `R33` falla y `L` solo empata con `C`.
- No se rescata un bloque, mes, dirección, hora o cola.
- No se cambia el umbral, el sizing, el TP, el stop, el feed, el coste ni la
  semilla después de ver los datos.
- No se toca la config viva, la DB, el 8765 ni H1.

---

## 9. Regla de parada

### 9.1 Mirada de seguridad a 371 sesiones

Hay **una sola** mirada intermedia, al cierre de la sesión **371** (50 %). Es
de **seguridad**, no de eficacia:

- Si `DD(R33) >= 2.000` en 1× o 2× con datos completos, se detiene la captura
  y el estado es **`FAIL`** por riesgo.
- Si hay un problema de integridad (feed distinto, hash cambiado, hueco
  estructural, no-fills no conciliados), se detiene y se declara **`ANULA`** o
  **`INCONCLUSO`**, según la causa.
- No se declara éxito, no se cambia el tamaño muestral y no se lee el primario
  en la mirada intermedia.

### 9.2 Cierre final

- Un solo análisis al cierre de la **742.ª** sesión elegible.
- No se añaden sesiones, bloques ni brazos.
- Si no se alcanzan 742 sesiones, faltan operaciones o falta el 2×:
  **`INCONCLUSO`**. No se amplía la ventana.
- Si el estado es `ANULA` o `INCONCLUSO`, no se reutiliza la muestra para un
  nuevo intento; se documenta y se diseña otra muestra limpia.

---

## 10. Fase 0: lo que habría que construir antes de ejecutar

Nada de esto se hace en este acto. El lock queda `can_execute=false`.

### 10.1 Perfiles previstos

```text
profiles/fwd_3arm_C_original/config.json
profiles/fwd_3arm_L_live/config.json
profiles/fwd_3arm_R33/config.json
```

- **C:** `profiles/backtest_real/config.json` + parche `150/12`; no se edita el
  archivo fuente.
- **L:** clon de `profiles/live_8765/config.json` con `fill_model=next_open` y
  el feed común.
- **R33:** clon de L con `strategy.or_retracement_pct=0.33`.
- Override común: `mode=paper`, `live.live_enabled=false`, `live.broker=none`,
  `feed.provider=csv`, `feed.csv_path` de la captura,
  `feed.series_mode=raw`, `feed.exclude_roll_sessions=true`,
  `feed.loop_sessions=false`, `feed.replay_speed=1.0`, `feed.start_date=""`.

Hashes canónicos con ese override común:

| Brazo | Hash canónico |
|---|---|
| C | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` |
| L | `7d98aab329937ddb6fc6bd9179b9b94ce332c3b74bc89fcfd6f113f43bedac1b` |
| R33 | `e56519e2666c22858026000332a4c7dc34ab61a3d02a3ca4ac41f1df0242d7ea` |

### 10.2 Arnés y verificador

El arnés actual está cableado a dos brazos (`control`/`treatment`). Antes de
ejecutar hay que:

1. Extenderlo a **tres brazos** con perfiles, puertos y ledger separados.
2. Verificar que `C−L` son exactamente 7 claves y `L−R33` exactamente 1.
3. Verificar que los tres usan el mismo feed, la misma ventana y `next_open`.
4. Verificar que `profiles/live_8765/config.json` conserva
   `1b981d24…f81c`; no se escribe.
5. Verificar que la captura empieza en `2026-12-14`, tras el warm-up, y no
   contiene H1/W1–W6/2024/burn-in/742 antigua.
6. Verificar el 2×, el all-in, el at-fill-only y la contabilidad de no-fills
   con 0 imputaciones.
7. Verificar el determinismo con un replay del 10 % de las sesiones.

Solo después de fase 0 y de autorización explícita se podría crear la
captura. **Este documento no crea la ventana, los perfiles, el CSV ni el
análisis.**

---

## 11. Relación con otros locks

| Lock / plan | Relación |
|---|---|
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` (`H-FWD-3ARM-ORIGINAL-LIVE-P1`) | Mismo concepto de tres brazos, pero el candidato era P1. Este plan **lo sustituye para ejecución** al reemplazar P1 por R33 y usar una T0 nueva. No se edita el lock antiguo. |
| `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md` | Usa la muestra post-742 de 1.287 sesiones, disjunta de esta ventana de 742. No se toca; ambos pueden ejecutarse por separado, pero solo uno por muestra. |
| `reports/pre_registro_retr30_20261130/` | Muestra post-742, disjunta. No se toca. |
| `FWD8765-2026-12-01-A` (742 antigua) | **No se usa**: su primera sesión ya está en el pasado. No se reutiliza ni se rellena. |
| `2026-12-01_p1_filter025` y `2026-12-01_p1_dd2000` | **No se usan**: son otros planes y otro feed. |
| H1 (`2026-07-01 → 2026-10-30`) | **No se lee ni se ejecuta**; sigue sellado. |

La muestra de 742 de este plan es nueva y no se comparte con los planes
post-742. Si otro lock consume esta misma ventana, este plan queda `ANULA`
por muestra compartida.

---

## 12. Integridad de este acto

- **No** se consultó el 8765 por HTTP en este acto.
- **No** se abrió ni escribió la DB del 8765.
- **No** se reinició, paró ni reconfiguró el 8765.
- **No** se modificó `profiles/live_8765/config.json`; conserva SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **No** se modificó `data/config.json`, `profiles/backtest_real/config.json`,
  `data/bars.csv` ni H1.
- **No** se creó ventana, perfil, captura, CSV, DB ni orden.
- **No** se ejecutó forward, replay, backtest, paper ni LIVE.
- **No** se modificó ningún lock o documento previo.
- **No** se hizo commit ni push.

Los únicos archivos nuevos son este documento y su lock, dentro de
`reports/pre_registro_forward_original_live_r33_20261203/`.

---

## 13. Fuentes, hashes y límites

### 13.1 Fuentes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| Config canónica original `C` | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` |
| Config canónica `L` | `7d98aab329937ddb6fc6bd9179b9b94ce332c3b74bc89fcfd6f113f43bedac1b` |
| Config canónica `R33` | `e56519e2666c22858026000332a4c7dc34ab61a3d02a3ca4ac41f1df0242d7ea` |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb58392898f6dea504b4241dafb59b1698329350036034cc3bf18564ac` |
| `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | `912a1b03f9a94b4c75c067522254bf2f86a8db1fe86b8db4df242ef6f613aeb7` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` | `ea3c4ceedb676fb36142b45818e9828d37cec14a094e6ac8fa9ba9a5a485d09d` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |

### 13.2 Evidencia histórica que motiva el diseño

Todo es **in-sample**, W1–W6, 362 sesiones, ledger ejecutable `next_open`:

| Brazo | Señales | Fills | Neto 1× | PF | DD | OOS |
|---|---:|---:|---:|---:|---:|---:|
| C | 38 | 37 | **+670,14** | 1,1348 | 1.967,82 | −1.886,74 |
| L | 72 | 63 | **−806,24** | 0,9080 | 2.676,36 | −1.455,84 |
| R33 | 72 | 65 | **+4.406,18** | 1,6575 | 1.724,38 | +509,28 |

- `L − C` = **−1.476,38** (p 0,4960; IC incluye cero).
- `R33 − L` = **+5.212,42** (p < 0,0001 histórico; IC
  `[+2.456,59; +8.178,83]`).
- `R33 − C` = **+3.736,04** en el punto, descriptivo.
- `R33` tiene **7 no-fills** (+2.023,74) y el **85,86 %** del neto en W4;
  por eso el gate de W4 ≤ 70 % es exigente y puede fallar aunque el neto sea
  positivo.
- Los 9 no-fills de `L` son TP y suman +2.287,86; la identidad
  `1.481,62 − 2.287,86 = −806,24` es la causa de que el PnL nativo no sea
  comparable con `C`.

### 13.3 Límites declarados

1. **In-sample:** 0,33 se eligió mirando W1–W6; el forward es la única
   validación limpia.
2. **W4:** el 85,86 % histórico del neto de R33 viene de W4; el gate del 70 %
   puede fallar aunque el neto sea positivo.
3. **Potencia:** `R33−L` tiene N80 ~270 y 742 es suficiente para el efecto
   histórico; `L−C` no está potenciado (N80 ~26.884) y solo es descriptivo.
4. **Ledger híbrido:** exige toque pero valora a `next_open`; no modela cola,
   prioridad ni parciales. No es una promesa de bróker.
5. **Original:** `C` es un backtest histórico, no una cuenta viva; su
   inclusión como brazo forward mide la misma muestra prospectiva, no la
   valida retroactivamente.
6. **Sin forward:** no hay feed, CSV, perfiles, ventana ni harness de tres
   brazos; `can_execute=false`.
7. **Sin H1:** el holdout H1 sigue sellado; no se usa para este diseño.
8. **Sin promoción:** un PASS solo habilita un nuevo pre-registro; no cambia
   el 8765 ni autoriza LIVE.

---

## 14. Checklist de autorización

Antes de ejecutar, todo debe ser sí:

- [ ] El usuario autoriza explícitamente la captura forward y los tres replays.
- [ ] Fase 0 completada: perfiles C/L/R33, feed, harness de tres brazos y
      ledger verificados.
- [ ] `C−L` = 7 claves y `L−R33` = 1 clave, sin otras diferencias.
- [ ] Los tres perfiles usan el mismo feed, la misma ventana y `next_open`.
- [ ] `profiles/live_8765/config.json` conserva `1b981d24…f81c`.
- [ ] La captura empieza en `2026-12-14`, tras el warm-up, y no contiene
      H1/W1–W6/2024/burn-in/742 antigua.
- [ ] No hay otro lock consumiendo esta ventana de 742.
- [ ] Ledger 1×/2×/all-in/at-fill y no-fills verificados con 0 imputaciones.
- [ ] `can_execute=true` solo después de la fase 0; este documento no lo pone.
- [ ] La mirada intermedia es solo a 371 sesiones y solo por seguridad/DD.
- [ ] El análisis final es único, a 742 sesiones, sin alargar.
- [ ] Un PASS no se convierte en deployment sin un nuevo pre-registro.

---

**Veredicto de este acto:** diseño congelado, **no ejecutado**. `R33` queda
como candidata primaria de un forward de tres brazos con la original como
benchmark absoluto y la viva como referencia de despliegue. No está
confirmada, no se adopta y no se toca el 8765.
