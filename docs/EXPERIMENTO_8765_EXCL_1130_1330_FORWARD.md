# Pre-registro forward — 8765: exclusión 11:30–13:30

**Versión:** 1.1  
**Fecha:** 2026-11-26  
**Hipótesis:** `H-8765-EXCL-1130-1330-FORWARD-v1`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Lock de pre-registro:** [`experimento_8765_excl_1130_1330_forward.lock.json`](experimento_8765_excl_1130_1330_forward.lock.json).  
**Muestra elegida:** forward prospectivo `2026-12-01` → `2029-11-30`; **H1 no se usa**.  
**Recomendación:** `11:30–13:30` sobre la viva `8/300`; no se usa `12:00–14:00` en este lock.

> Este documento congela el diseño de un único contraste para la línea viva del
> 8765. No crea captura ni feed, no materializa perfiles, no ejecuta backtests,
> paper, replay ni forward, no modifica el 8765, su configuración, su DB ni
> `data/config.json`, y no lee ni ejecuta el holdout H1. No autoriza LIVE.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward independiente, ¿la configuración viva del 8765 con
exclusión de entradas `11:30–13:30 ET` obtiene más rentabilidad que la misma
configuración viva sin exclusión, con el mismo fill conservador `next_open`,
sin empeorar el drawdown absoluto ni depender de un solo bloque?

### 1.2 Hipótesis

**H-rent (rentabilidad):** el candidato `T` obtiene un `Δnet_usd = net(T) − net(C)`
positivo y el límite inferior de su IC95 % por sesión es mayor que cero.

**H-calidad (calidad):** el candidato conserva expectativa positiva por operación,
profit factor suficiente y actividad mínima; no gana solo por una operación
extrema.

**H-riesgo (riesgo):** el candidato cumple `DD ≤ 2.000 USD` en el régimen exacto **y**
en el régimen 2×. El gate se aplica al candidato; el control es el benchmark y
no necesita cumplirlo.

**H0:** `Δnet ≤ 0`, IC95 % que incluye cero sin fallo claro, `DD > 2.000` en
cualquiera de los dos regímenes, o muestra insuficiente. No se promociona “el
que menos pierde” ni se rescata con subgrupos.

> **No confundir** las subhipótesis `H-rent`, `H-calidad` y `H-riesgo` con
> **H1**, el holdout sellado `2026-07-01 → 2026-10-30`. H1 no se lee ni se usa
> en este experimento.

### 1.3 Por qué este candidato y no otro

El informe `research/INFORME_8765_RENTABILIDAD_20261126.md` midió, en W1–W6 y
con el mismo runner:

| Brazo | Ops | Neto 1× | DD 1× | Neto 2× | DD 2× |
|---|---:|---:|---:|---:|---:|
| Viva `8/300/210/24`, TP 2, `or_retracement`/`touch`, `next_open` | 72 | 1.481,62 | 2.054,46 | 1.014,74 | 2.284,92 |
| Viva + exclusión 11:30–13:30, `next_open` | 31 | **2.327,26** | **710,50** | **2.163,02** | **766,50** |

- Delta frente a la viva justa: **+845,64 USD** (IC [−2.671,93; +4.252,25],
  p = 0,6248) y **+1.148,28** en 2× (IC [−2.371,25; +4.575,84], p = 0,5106).
- 5/6 deltas por ventana positivos frente a la viva justa; el único negativo
  es W4.
- **No es una mejora demostrada:** reduce de 72 a 31 operaciones, su ventaja
  desaparece frente al fill `signal_price` (−1.292,40 USD frente a la viva
  `signal_price`) y la muestra histórica es in-sample.

Es la **mejor candidata nominal y de drawdown** de la línea viva, y es un
cambio de una sola palanca: dos campos de exclusión horaria. P1 se prueba en
otro pre-registro (`docs/P1_5_200_210_24_FORWARD.md`) y no se mezcla aquí.

#### 1.3.1 Por qué no se elige `excl_1200_1400`

`excl_1200_1400` es una hipótesis válida, pero pertenece a **otra base**:
manual `10/300/210/24` (`data/config.json`), no la viva `8/300`. En W1–W6 dio
46 ops / **+3.500,94 USD** / DD **1.835,30**, p = 0,2794, 4/6 ventanas
positivas y W6 concentra el 63,22 % del delta; su neto sin las tres mejores
operaciones sigue siendo positivo (**+1.289,28**), pero el tramo 12:00–12:30
concentra 9/9 stops y el placebo de ±30 minutos cambia el signo. Es una
candidata **exploratoria y sobreajustada**, y no es un cambio directo a la
viva de 8 contratos. Su pre-registro separado sigue en
`docs/EXCL_1200_1400_FORWARD.md`; **no se modifica ni se ejecuta aquí**.

La exclusión `11:30–13:30` es la que se midió sobre la **base viva** `8/300`:
31 ops / **+2.327,26** / DD **710,50** a 1×, y 31 ops / **+2.163,02** / DD
**766,50** a 2×, con 5/6 deltas positivos. Tampoco es significativa (p =
0,6248 / 0,5106) y su concentración es un riesgo: en la variante manual
equivalente, las cinco mejores operaciones explican el 104,6 % del neto. Se
elige porque es **la única candidata medida sobre la línea viva**, no porque
sea una mejora demostrada. El forward es precisamente la prueba que falta.

---

## 2. Decisión de muestra: forward, no H1

### 2.1 Por qué no H1

H1 (`2026-07-01` → `2026-10-30`) es un holdout sellado de aproximadamente cuatro
meses. No se ha leído ni ejecutado. Con las tasas in-sample:

- control vivo: 72/362 = **19,9 %** de sesiones con operación;
- candidato: 31/362 = **8,6 %**.

En ~87 sesiones de H1 se esperarían aproximadamente **17 operaciones de control
y 7 del candidato**, por debajo de los mínimos de 100 y 60. El resultado estaría
condenado a `INCONCLUSO` y consumiría la única muestra holdout. **H1 no se toca
en este experimento.**

### 2.2 Forward elegido

| Elemento | Valor |
|---|---|
| Ventana | `2026-12-01` → `2029-11-30` |
| Sesiones de calendario | 754 |
| Rolls excluidos | 12 |
| Sesiones evaluadas | **742** |
| Bloques | F1–F6, seis bloques de seis meses |
| Burn-in | `2026-11-23` → `2026-11-30`, excluido |
| Naturaleza | Captura prospectiva + replay ciego; no paper en tiempo real |
| H1 | **sellado, no leído, no ejecutado** |

| Bloque | Desde | Hasta | Sesiones calendario | Rolls excluidos | Sesiones evaluadas |
|---|---:|---:|---:|---:|---:|
| F1 | 2026-12-01 | 2027-05-31 | 124 | 2 | 122 |
| F2 | 2027-06-01 | 2027-11-30 | 127 | 2 | 125 |
| F3 | 2027-12-01 | 2028-05-31 | 125 | 2 | 123 |
| F4 | 2028-06-01 | 2028-11-30 | 127 | 2 | 125 |
| F5 | 2028-12-01 | 2029-05-31 | 124 | 2 | 122 |
| F6 | 2029-06-01 | 2029-11-30 | 127 | 2 | 125 |
| **Total** | **2026-12-01** | **2029-11-30** | **754** | **12** | **742** |

Rolls previstos: `2026-12-10`, `2027-03-11`, `2027-06-09`,
`2027-09-09`, `2027-12-09`, `2028-03-09`, `2028-06-08`,
`2028-09-07`, `2028-12-07`, `2029-03-08`, `2029-06-07`, `2029-09-13`.

### 2.3 Independencia y exclusividad

La ventana forward **no tiene ningún resultado ejecutado**. Está pre-registrada
por otros planes del repo, así que la independencia exige una regla explícita:

> **Solo uno de los planes que comparten esta ventana puede ejecutarse.** Si
> otro forward se ejecuta primero sobre `2026-12-01` → `2029-11-30`, este
> experimento queda **VOID** y no se presenta como confirmación independiente.

No se reutiliza W1–W6, H1, el 2024 externo, el burn-in ni una muestra ya usada
por otro lock como confirmación. La ventana se fija antes de capturar y no se
desplaza si la captura empieza tarde.

---

## 3. Brazos congelados

### 3.1 Control C — viva sin exclusión

Copia forward de solo lectura de la config viva, con el fill cambiado a
`next_open` **en ambos brazos** para que la comparación no dependa del supuesto
`signal_price`:

```text
base: profiles/live_8765/config.json
      sha256 = 1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c
mode: paper
risk.max_contracts = 8
risk.max_sl_ticks = 300
strategy.setup_validity_minutes = 210
strategy.retest_tolerance_ticks = 24
strategy.tp_rr = 2.0
strategy.entry_reference = or_retracement
strategy.entry_trigger = touch
execution.fill_model = next_open       # override común de medición
risk.entry_exclusion_start = ""        # control sin exclusión
risk.entry_exclusion_end = ""
live.live_enabled = false
feed.series_mode = raw
feed.loop_sessions = false
```

### 3.2 Candidato T — viva + exclusión 11:30–13:30

Exactamente el mismo perfil y feed, con **un solo cambio de estrategia**:

```text
risk.entry_exclusion_start = "11:30"
risk.entry_exclusion_end   = "13:30"
```

Semántica: se excluye una **entrada nueva** cuyo `entry_ts` en
`America/New_York` cae en `[11:30, 13:30)`. No se excluyen salidas, no se
cierran posiciones abiertas y no se altera el cierre de sesión. El control no
tiene exclusión.

### 3.3 Diferencia exacta

```text
risk.entry_exclusion_start:  ""    -> "11:30"
risk.entry_exclusion_end:    ""    -> "13:30"
```

No se cambia nada más: 8 contratos, SL 300, TP 2, `or_retracement`/`touch`,
210/24, capital, límites diarios, cooldown, comisiones, slippage, feed ni
timestamps. **`signal_price` no se usa en ninguno de los dos brazos.**

### 3.4 Benchmark secundario B — original establecida

Para contexto, no para el gate primario:

```text
profiles/backtest_real/config.json
sha256 = 8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f
+ patch en memoria: setup_validity_minutes=150, retest_tolerance_ticks=12
= 5/200/150/12, TP 3.0, or_mid/close, next_open
```

El benchmark B se reporta, pero **no se compara como si tuviera el mismo
tamaño**: C y T usan 8 contratos; B usa 5. La comparación primaria es T − C.

### 3.5 Perfiles futuros, no creados ahora

En fase 0 se materializarán dos perfiles forward inmutables y de solo lectura:

```text
profiles/forward_8765_excl_control/config.json
profiles/forward_8765_excl_candidate/config.json
```

No se copia ni se edita `profiles/live_8765/config.json`. El perfil vivo actual
solo se usa como fuente de lectura; la copia forward es la que se congela.

---

## 4. Datos necesarios

### 4.1 Fuente y ventana

| Elemento | Requisito |
|---|---|
| Proveedor | Databento `GLBX.MDP3` |
| Esquema | `ohlcv-1m` |
| Raíces | `MNQ`, `NQ`, `ES` |
| Contratos | `Z26, H27, M27, U27, Z27, H28, M28, U28, Z28, H29, M29, U29, Z29` |
| Total contratos | **39** (13 por raíz) |
| Rolls | **36** (12 por raíz) |
| Sesiones de roll excluidas | **12** |
| Serie | `raw`, sin ajuste |
| Zona/sesión | `America/New_York`; RTH 09:00–15:59 ET; cierre anticipado oficial |
| Ventana | `2026-12-01` → `2029-11-30`; 742 sesiones evaluadas |
| Burn-in | `2026-11-23` → `2026-11-30`, excluido |
| Feed de replay | CSV forward raw, `loop_sessions=false`, `exclude_roll_sessions=true`, `replay_speed=1.0` |

### 4.2 Captura

- Una sesión por archivo, **después del cierre** (16:05 ET o el cierre oficial).
- Append-only; manifiesto por sesión con `captured_at_et`, fuente, `sha256`,
  filas, símbolos, contratos, expiries y validación.
- Sin backfill, sin barras sintéticas, sin interpolación y sin descargar
  sesiones pasadas para “completar”.
- Cualquier sesión perdida se registra y cuenta para el mínimo de sesiones; no
  se rellena.
- El feed se sella antes del análisis; el hash del CSV queda en el lock de
  ejecución.

### 4.3 Bloqueos actuales de fase 0

Este diseño **no está ejecutable todavía**:

1. `server/market/databento_fetch.py` tiene `QUARTERS` hasta `Z26` (24
   contratos); este experimento necesita `Z26–Z29` (39 contratos, 36 rolls).
   Hay que parametrizar el universo sin tocar la estrategia.
2. `DATABENTO_API_KEY` no está configurada en este entorno.
3. No existe captura prospective ni CSV forward sellado para esta ventana.
4. No existe un runner one-shot, preflight ni lock de ejecución para esta
   hipótesis.
5. No existen los perfiles forward C/T; hay que materializarlos y verificarlos
   con hashes canónicos.
6. La ventana está compartida con otros pre-registros: solo uno puede
   ejecutarse. Sin resolver esa exclusividad, no hay confirmación independiente.

---

## 5. Endpoint primario y análisis

### 5.1 Endpoint primario

```text
Δnet_usd = net_profit_usd(T) − net_profit_usd(C)
```

- **Unidad de observación:** sesión (suma de trades cerrados de la sesión).
- **Unidad de remuestreo:** sesión, porque puede haber hasta tres trades por
  día; no se remuestrean trades independientes.
- **Bootstrap:** percentil por sesión, **10.000 réplicas**, semilla
  **20261126**, IC95 % bilateral y p unilateral `H0: Δnet ≤ 0`.
- **Mínimo de réplicas válidas:** 9.500.
- **PASS E1:** `Δnet_usd > 0` y límite inferior del IC95 % `> 0`.

No hay endpoints primarios múltiples ni búsqueda de subgrupos. El neto incluye
comisiones y slippage; se reporta en USD, no en “puntos” ni en porcentaje
ambiguo.

### 5.2 Regímenes de coste

| Régimen | Comisión/lado | Slippage/lado | Uso |
|---|---:|---:|---|
| Exacto | 0,62 USD | 1 tick | Primario |
| Estrés 2× | 1,24 USD | 2 ticks | Gate obligatorio de DD |

Ambos regímenes usan el mismo dataset, timestamps y brazos. El 2× es una corrida
de reprecio exacta, no una estimación.

### 5.3 Métricas secundarias

Se reportan por brazo: ops, neto USD, PF, expectancy USD y R, total R, win rate,
DD USD y %, RDD, mejor/peor trade, `drop_best_3`, top-trade share, resultados
por bloque F1–F6, por mes, por dirección y por hora de entrada. El benchmark B
se reporta aparte.

---

## 6. Gates

### 6.1 Integridad

| ID | Gate | Si falla |
|---|---|---|
| I1 | Protocolo, lock, perfiles C/T y feed con SHA-256 verificados; solo los dos campos de exclusión difieren | `VOID` |
| I2 | Ventana exacta `2026-12-01` → `2029-11-30`; cero W1–W6, H1, 2024 o burn-in en el análisis | `VOID` |
| I3 | 39 contratos, 36 rolls, 12 sesiones de roll excluidas, 3 símbolos alineados, RTH completo y sin huecos estructurales | `VOID` o `INCONCLUSO` |
| I4 | Captura prospective, una sesión por archivo, manifiesto y hash, append-only, sin backfill/sintético | `VOID` |
| I5 | Simetría C/T: mismo feed, timestamps, costes y sizing; solo exclusión distinta; `signal_price` ausente en ambos | `VOID` |
| I6 | Una sola mirada de eficacia; sin análisis intermedio, sin búsqueda de parámetros y sin subgrupos de rescate | `VOID` |
| I7 | Determinismo: replay del 10 % dos veces produce los mismos `signal_id` y trades | `VOID` |
| I8 | H1 no leído ni ejecutado; el centinela de holdout sigue intacto | `VOID` |

### 6.2 Muestra

| ID | Mínimo | Si no se cumple |
|---|---|---|
| S1 | ≥720/742 sesiones; ningún mes <80 %; ningún hueco >5 sesiones | `INCONCLUSO` |
| S2 | ≥100 trades cerrados en C y ≥60 en T | `INCONCLUSO` |
| S3 | ≥5/6 bloques con ≥10 trades en C y ≥5 en T | `INCONCLUSO` |
| S4 | ≥5 trades cortos en T | `INCONCLUSO_SHORT` |
| S5 | T opera en ≥18/36 meses; máximo 4 meses consecutivos sin trades | `INCONCLUSO` |

**Conteos esperados (estimación de trabajo, no promesa):**

| Brazo | Tasa W1–W6 | Esperado en 742 sesiones |
|---|---:|---:|
| C, viva justa | 72/362 = 19,9 % | **~148** |
| T, con exclusión | 31/362 = 8,6 % | **~64** |
| H1, si se usara (~87 sesiones) | — | **~17 C / ~7 T** |

Los mínimos son coherentes con el forward de 742 sesiones y **no** con H1.
No se baja un mínimo después de ver los datos.

### 6.3 Eficacia y calidad

| ID | Gate | Obligatorio |
|---|---|---|
| E1 | `Δnet_usd > 0` y límite inferior IC95 % > 0 | **Sí** |
| E2 | `PF_T_exacto ≥ 1,10` y `expectancy_R_T_exacto > 0` y `net_T_exacto > 0` | **Sí** |
| E3 | `PF_T_2x ≥ 1,10` y `net_T_2x > 0` | **Sí** |
| G1 | `DD_T_exacto ≤ 2.000 USD` **y** `DD_T_2x ≤ 2.000 USD` | **Sí** |
| R1 | `drop_best_3_net_T > 0` y `top_trade_share_gross_T ≤ 50 %` | **Sí** |
| R2 | `Δnet > 0` en ≥4/6 bloques | **Sí** |
| R3 | `DD_T_exacto ≤ DD_C_exacto` y `DD_T_2x ≤ DD_C_2x` | Informativo |
| R4 | cobertura de cortos y meses de S4/S5 | Informativo |

El gate G1 es independiente del neto: un resultado positivo no compensa un
DD superior a 2.000 USD. E2/E3 exigen que el candidato no sea solo un filtro
que reduce operaciones y pierde calidad.

### 6.4 Regla de decisión

- **PASS:** pasan integridad, muestra, E1, E2, E3, G1, R1 y R2. PASS **no
  autoriza LIVE**, no cambia el 8765 y solo habilita una decisión posterior.
- **FAIL:** integridad y muestra pasan, pero E1/E2/E3/G1/R1/R2 fallan con
  evidencia clara. Se mantiene el control.
- **INCONCLUSO:** fallan S1–S5, el IC de E1 incluye cero sin fallo claro, o
  faltan cortos. No se promociona.
- **VOID:** se lee H1, la captura no es prospective, hay backfill/sintético,
  cambia el código, perfil, lock o feed, se ejecuta más de una mirada de
  eficacia, o se ejecuta otro plan sobre la misma ventana.
- **FAIL_DD_STOP / FAIL_DD_STOP_2X:** se activa la parada de riesgo de §6.5;
  no hay PASS ni se reanuda la muestra. El resultado se reporta como FAIL, no
  como INCONCLUSO, aunque la muestra quede truncada.

No hay “casi PASS”, no se cambia el umbral después de ver los resultados y no
se rescata el candidato con un subgrupo.

### 6.5 Regla de parada

La parada es de **seguridad, integridad y viabilidad**, no de eficacia. No hay
análisis intermedio de `Δnet`, PF ni expectancy, ni parada por un resultado
favorable. Solo se vigilan el drawdown y la integridad; el análisis de eficacia
es único y se hace al final.

| Código | Condición pre-registrada | Acción | Resultado |
|---|---|---|---|
| `STOP-DD` | DD realizado del candidato, coste exacto, desde el pico hasta el cierre de una sesión, **≥ 2.000 USD** | No abrir más entradas; las posiciones abiertas siguen su SL/TP original; análisis final sobre la muestra truncada | `FAIL_DD_STOP` |
| `STOP-DD-2X` | Si existe un libro 2× diario en paralelo: mismo umbral **≥ 2.000 USD** | Igual que `STOP-DD` | `FAIL_DD_STOP_2X` |
| `STOP-DATA` | Menos de 720 sesiones evaluables posibles al `2029-11-30`; **>5 sesiones consecutivas** perdidas; o un mes con <80 % de sesiones | Detener captura; no rellenar ni extrapolar | `INCONCLUSO` |
| `STOP-INTEGRITY` | Cambia el fingerprint del 8765, el diff C/T no es exactamente los dos campos, cambia código/perfil/feed/lock, se lee H1, hay backfill/sintético o se ejecuta otro plan sobre la ventana | Abortar sin análisis de eficacia | `VOID` |
| `STOP-LIVE` | Cualquier broker, orden real o `live_enabled=true` | Abortar | `VOID` |
| `STOP-TIME` | Se alcanza `2029-11-30` o se completan 742 sesiones | Análisis final único; no se amplía la ventana | `PASS`/`FAIL`/`INCONCLUSO` según gates |

- **Aviso, no parada:** DD exacto ≥ **1.500 USD** genera revisión operativa,
  pero no detiene el experimento.
- **Sin parada por beneficio:** un resultado intermedio positivo no autoriza
  PASS ni permite cerrar antes; eso inflaría el error tipo I.
- **Sin rescate:** después de `STOP-DD` no se reinicia, no se cambia el sizing,
  no se añade una segunda muestra y no se abre H1. Un `FAIL_DD_STOP` no se
  convierte en `INCONCLUSO` por haber parado antes.
- **2×:** si no hay libro 2× diario, el gate 2× se evalúa solo al final; no se
  inventa un stop intraday que el arnés no puede calcular.
- **Terminal:** cualquier parada es definitiva para esta hipótesis y no consume
  H1 ni autoriza LIVE.

---

## 7. Qué se necesita antes de ejecutar

### 7.1 Fase 0

1. Materializar C y T como perfiles forward inmutables, con hashes canónicos y
   `next_open` en ambos.
2. Verificar que el diff C/T es exactamente los dos campos de exclusión.
3. Parametrizar la captura para 39 contratos Z26–Z29 y 36 rolls.
4. Implementar captura prospective con manifiesto, SHA-256, append-only y sin
   backfill.
5. Implementar preflight, runner one-shot y lock de ejecución; ningún resultado
   de eficacia antes de la ejecución.
6. Resolver la exclusividad de la ventana: solo un plan puede ejecutarse.
7. Añadir tests de determinismo con fixtures sintéticos; **nunca** usando
   W1–W6 ni H1.
8. Verificar el fingerprint del 8765 antes y después: mismo PID y mismos hashes
   de `data/config.json` y `profiles/live_8765/config.json`.

### 7.2 Lo que no se necesita y está prohibido

- No se necesita ni se permite abrir H1.
- No se usan W1–W6 como validación; solo son motivación in-sample.
- No se usa 2024 externo ni burn-in para elegir.
- No se usa `signal_price` en ningún brazo.
- No se usa el feed ajustado `data/bars.csv` para el forward; debe ser raw.
- No se toca el 8765, su DB, su config ni `data/config.json`.
- No se ejecuta paper en tiempo real ni LIVE.

---

## 8. Riesgos y limitaciones del diseño

1. **Potencia:** el candidato espera ~64 trades y el control ~148. Los IC del
   forward pueden ser anchos; un resultado `INCONCLUSO` es posible aunque el
   punto sea positivo.
2. **Muestra compartida:** la ventana 2026–2029 está pre-registrada por otros
   planes. Sin exclusividad, no es una confirmación independiente.
3. **Régimen distinto:** el forward 2026–2029 puede tener otro régimen de
   volatilidad, horquillas y rolls; no se asume que W1–W6 se repita.
4. **Reducción de actividad:** la exclusión recorta un 57 % las operaciones en
   la muestra histórica; puede afectar la cobertura de cortos y la consistencia
   mensual.
5. **Fill:** `next_open` es conservador pero no garantiza ejecución real; no se
   usa `signal_price` para maquillar el resultado.
6. **Selección:** la candidata se eligió después de ver W1–W6; este forward es
   una prueba de confirmación, no una validación independiente de la búsqueda.

---

## 9. Estado y artefactos

- **Estado:** `pre_registered_not_executed`.
- **`can_execute`:** `false`.
- **Lock:** `docs/experimento_8765_excl_1130_1330_forward.lock.json`; es un
  **lock de pre-registro**, no un lock de ejecución.
- **Forward ejecutado:** no.
- **Captura/feed/perfiles:** no creados.
- **Backtest/paper/replay:** no ejecutados para este diseño.
- **8765:** no tocado; PID, config y DB sin cambios.
- **H1:** sellado; no leído, no ejecutado, no usado.
- **Commit:** ninguno.

Este documento y su lock congelan el diseño. La creación de un lock de
ejecución, los perfiles forward, la captura, el feed y el runner queda para una
fase posterior y requiere autorización explícita. Un futuro PASS no autoriza
LIVE ni cambia la configuración viva por sí solo.

---

## 10. Referencias

- `research/INFORME_8765_RENTABILIDAD_20261126.md` — motivación in-sample,
  ablación 1×/2× y ranking de mejoras.
- `profiles/live_8765/config.json` — fuente de C; hash `1b981d…`; no se edita.
- `profiles/backtest_real/config.json` — base de B; hash `8fd7…`.
- `reports/backtest/_manual_common.py` — `ORIGINAL_FREQUENCY_PATCH` y runner.
- `reports/backtest/_windows.py` — W1–W6; solo motivación.
- `docs/P1_5_200_210_24_FORWARD.md` — pre-registro separado de P1, no se
  modifica ni se mezcla.
- `docs/EXCL_1200_1400_FORWARD.md` — pre-registro separado de la exclusión
  12:00–14:00 sobre la base manual 10/300, no se modifica ni se mezcla.
- `docs/experimento_8765_excl_1130_1330_forward.lock.json` — lock de
  pre-registro de este diseño; no es un lock de ejecución.
- `reports/autoloop/bootstrap_delta_candidates_20261126.json` — evidencia
  in-sample de `excl_1200_1400`; no es validación forward.
- `docs/FORWARD_OPERACION.md` — operación forward aislada; no se ejecuta aquí.
