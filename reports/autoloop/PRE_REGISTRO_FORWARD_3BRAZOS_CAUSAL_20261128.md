# Pre-registro forward mínimo de tres brazos con fill causal — C / L / R

**Versión:** 1.0  
**Fecha:** 2026-11-28  
**Hipótesis:** `H-FWD-3BRAZOS-CAUSAL-20261128`  
**Lock:** `reports/autoloop/pre_registro_forward_3brazos_causal_20261128.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela **solo el diseño** de un forward de tres brazos.
> **No** crea ventana, perfiles, captura, CSV, DB, replay ni análisis; **no**
> ejecuta backtest, forward, paper ni simulación; **no** consulta por HTTP el
> 8765; **no** toca su configuración, su DB, `data/config.json`, `data/bars.csv`
> ni H1. No autoriza promoción ni LIVE. No modifica ningún lock previo.

---

## 0. Respuesta corta

El forward mínimo que puede responder a la misión sin convertirse en otra
búsqueda de parámetros tiene **tres brazos**:

| Brazo | Papel | Configuración |
|---|---|---|
| **C** | referencia original | 5/200/150/12, TP 3R, `or_mid`/`close` |
| **L** | control manual vivo | 8/300/210/24, TP 2R, `or_retracement`/`touch`, 0,382 |
| **R** | candidato | L con **una sola clave**: `or_retracement_pct` 0,382 → 0,30 |

La diferencia **R − L es exactamente una clave**. C no es un segundo
candidato: es el ancla de misión y el control de deriva.

**Contraste confirmatorio único:** `R − L` con `next_open`, 1×, p bilateral
< 0,05. La muestra objetivo es **1.287 sesiones evaluables**, el entero
inmediatamente superior al **N80 = 1.286,5** ya pre-registrado. A 742 sesiones
la potencia es solo **56,7 %**; por eso 742 es un corte de futilidad, no una
prueba de eficacia.

**Fill:** `next_open` es el fill primario, causal y siempre ejecutable. El
**límite causal TTL 60** se mide en los tres brazos como **lente obligatorio de
ejecutabilidad y no-fills**, no como un segundo contraste potenciado. El
`signal_price` queda prohibido como fill primario: sus 9 fills fantasma
concentran el 82,5 % del neto de la DB.

**Riesgo:** R debe mantener **DD < 2.000 USD en 1× y en 2×**. L y C se
reportan, pero no se usan para rescatar a R. El 2× no se deduce del 1×: se
reejecuta con coste 2×.

**Parada:** futilidad en 120, 362 y 742 sesiones; análisis final **una sola
vez** al cerrar la sesión 1.287. No hay parada por éxito, no se amplía la
ventana y no se rescata un subgrupo.

---

## 1. Pregunta, hipótesis y decisión

### 1.1 Pregunta

> En una muestra forward nueva, con el mismo feed, el mismo calendario y un
> fill causal, ¿`retr30` (R) supera a la configuración manual viva (L) con
> p bilateral < 0,05, y mantiene el DD < 2.000 USD en 1× y 2×?

La pregunta de misión —L frente a la original C— se reporta en la misma
ventana como **contraste descriptivo**. No se añade como segundo gate ni se
usa para rescatar R.

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1×(R − L) > 0` y p bilateral < 0,05 con
  `next_open`.
- **H2 (riesgo):** `DD_1×(R) < 2.000` y `DD_2×(R) < 2.000`, con datos
  completos.
- **H3 (ejecutabilidad):** con límite causal TTL 60, R tiene
  `fill_rate ≥ 80 %`, `no_fill_rate ≤ 20 %`, `net(R) > 0` y
  `net(R) − net(L) > 0`. H3 es un **gate operativo**, no un test de
  superioridad potenciado.
- **H0:** falla H1, H2 o H3 con datos completos; o hay un breach de protocolo.

No hay hipótesis secundaria que pueda rescatar H1. `L − C` y `R − C` son
descriptivos; no se declaran ganadores por un bloque, un mes, un subgrupo ni
un cambio de parámetro.

### 1.3 Por qué estos tres brazos y no otros

- **R = `retr30`:** es el único candidato de una sola clave con evidencia
  fuera de muestra positiva y DD histórico por debajo de 2.000 en 1× y 2×:
  +4.291,10 USD, PF 1,67, DD 1.683,42 / 1.750,84, OOS +610,04. Ya tiene
  N80 publicado (1.286,5) y un pre-registro previo que este documento
  sustituye, no duplica.
- **C = original:** es la referencia de la misión. Sin C en la misma ventana,
  la comparación L − C queda condenada a cifras históricas y a un OOS
  reutilizado.
- **No P1:** la palanca de frecuencia 5/200/210/24 tiene N80 2.447,2
  sesiones (≈9,9 años) y MDE 4.953,93 a 742. El forward de tres brazos
  C/L/P1 ya documentó que no está potenciado. R tiene mejor resolución.
- **No `late+tight`:** las 9 señales tardías con stop/OR ≤ 0,25 son un
  hallazgo **post hoc**, n=9, p=0,0415 sin corregir; exigirían un filtro
  nuevo y no son un candidato pre-registrado. Quedan como hipótesis para una
  sombra posterior, no como tercer brazo.
- **No `tp30`, `risk080`, `mc6/7`, filtros horarios ni combinaciones:** ya
  están descartados o dominados; meterlos convertiría el forward en una
  búsqueda de 32 variantes otra vez.
- **No un cuarto brazo T:** la sombra R/T de 742 sesiones no está potenciada
  (R−L 56,7 %; T−L ≈63,3 %) y `retr30_tp30` tiene DD 2.374,48 > 2.000. El
  mínimo útil es C/L/R.

### 1.4 Contexto histórico que motiva el diseño

Cifras ya persistidas, 1× salvo donde se indique; **no son resultados del
forward**:

| Brazo | Neto 1× | PF 1× | DD 1× | Neto 2× | PF 2× | DD 2× | OOS 1× |
|---|---:|---:|---:|---:|---:|---:|---:|
| C original | 661,44 | 1,13 | 1.967,82 | 347,38 | 1,07 | 2.064,14 | −1.895,44 |
| L manual | 1.481,62 | 1,17 | 2.054,46 | 1.014,74 | 1,11 | 2.284,92 | −668,00 |
| R `retr30` | **4.291,10** | **1,67** | **1.683,42** | **3.951,70** | **1,60** | **1.750,84** | **+610,04** |

Lectura: L gana +820,18 a C en 1×, pero **incumple DD < 2.000 en 1× y 2×** y
pierde en OOS. C también incumple en 2×. R es el único que históricamente
pasa el guardarraíl de DD en ambos regímenes. El OOS W5–W6 se reutilizó en la
selección de variantes: **no es un holdout limpio** y no se usa como prueba
forward.

---

## 2. Brazos y diferencia exacta

### 2.1 Configuración congelada

| Campo | C | L | R |
|---|---:|---:|---:|
| `risk.max_contracts` | 5 | 8 | 8 |
| `risk.max_sl_ticks` | 200 | 300 | 300 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 | 1,0 |
| `risk.max_trades_per_day` | 3 | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 | 1 |
| `risk.min_stop_or_ratio` | 0,0 | 0,0 | 0,0 |
| `strategy.setup_validity_minutes` | 150 | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 12 | 24 | 24 |
| `strategy.tp_rr` | 3,0 | 2,0 | 2,0 |
| `strategy.entry_reference` | `or_mid` | `or_retracement` | `or_retracement` |
| `strategy.entry_trigger` | `close` | `touch` | `touch` |
| `strategy.or_retracement_pct` | — (`or_mid`) | **0,382** | **0,30** |
| `mode` | `paper` | `paper` | `paper` |
| `live.live_enabled` | `false` | `false` | `false` |

**Diferencia R − L:** exactamente
`strategy.or_retracement_pct: 0,382 → 0,30`. No se cambia TP, entrada,
contratos, stop, horario, sizing, feed ni coste base.

**C no es la config del 8765.** C es la original canónica 5/200/150/12, TP 3R,
`or_mid`/`close`, reconstruida para el forward. L es la config manual viva,
pero con el fill override del protocolo; **no** es la viva que reporta
`signal_price`.

### 2.2 El fill no es un brazo

Los tres brazos se evalúan con dos lentes de ejecución:

1. **`next_open` (primario):** mercado al open de la primera vela en
   `entry_ts`, con 1 tick adverso. Siempre llena; los no-fills son 0 por
   construcción.
2. **`limit60` (lente de ejecutabilidad):** límite pasivo en el nivel de
   señal, armado en `entry_ts`, válido 60 minutos; si no toca, no hay trade.

No se añaden brazos `limit30`, `limit15`, `signal_price`, `tp30` ni
`risk080`. Los modelos de fill son lentes, no estrategias.

---

## 3. Fill causal y contabilidad de no-fills

### 3.1 Línea temporal causal

```text
cierre de la vela de trigger
        │
        ├─ se calcula la señal con precios ≤ cierre (sin look-ahead)
        │
        └─ entry_ts = cierre + 60 s
                │
                ├─ next_open: fill al open de la primera vela ≥ entry_ts
                │
                └─ limit60: orden límite en el nivel de señal,
                            válida [entry_ts, entry_ts + 60 min]
```

- La orden **no existe antes de `entry_ts`**.
- No se usa el precio de la vela del trigger como fill.
- No se usa `signal_price` como fill primario ni como sensibilidad principal.
- El nivel de señal está dentro de la vela del trigger en 72/72 casos
  históricos; eso no lo hace ejecutable. La auditoría de fills encontró
  **9/72 fills fantasma**, todos TP, que concentran **4.028,88 de 4.883,88
  (82,5 %)** del neto de la DB.

### 3.2 `next_open` — fill primario

- **Precio:** open de la primera vela con timestamp ≥ `entry_ts`.
- **Slippage:** 1 tick adverso en entrada; 1 tick adverso en salida.
- **No-fills:** 0 por construcción; toda señal tiene un open siguiente.
- **Gap:** si el open ya está más allá del stop o del target, se aplica la
  regla de gap del motor y se marca `gap_fill`; no se descarta en silencio.
  Si el motor no puede resolverlo sin look-ahead, la sesión es `INCONCLUSO`.
- **Datos faltantes:** una barra ausente no se imputa; la sesión no cuenta y
  se reporta. Si la ausencia supera el 1 % de las sesiones, el forward es
  `INCONCLUSO`.

`next_open` es causal y siempre ejecutable, pero **no es pasivo**: paga el
spread/slippage de entrar a mercado. Es el fill correcto para potenciar la
eficacia; el límite pasivo se mide aparte porque cambia qué trades existen.

### 3.3 `limit60` — lente obligatoria de ejecutabilidad

- **Nivel:** el nivel de entrada de la señal de cada brazo.
- **Inicio:** `entry_ts` (cierre del trigger + 60 s).
- **TTL:** 60 minutos exactos desde `entry_ts`.
- **Long:** llena si la vela toca `low ≤ nivel`; si el open ya está por
  debajo del nivel, llena al open (mejor precio, sin slippage adverso).
- **Short:** llena si la vela toca `high ≥ nivel`; si el open ya está por
  encima del nivel, llena al open.
- **Sin persecución:** si no toca en 60 minutos, la orden se cancela. **No**
  se reemplaza por una orden a mercado, **no** se rearma y **no** se llena
  más tarde.
- **Una señal, una orden.** Un no-fill consume la señal y aporta P&L = 0 en
  el ledger primario.
- **Cancelaciones:** `not_touched`, `setup_expired`, `session_end`,
  `missing_bar`. No se inventa un fill posterior.

### 3.4 Contabilidad obligatoria de no-fills

Cada señal debe dejar un registro por brazo y por lente:

| Campo | Uso |
|---|---|
| `signal_id`, `arm`, `session`, `direction` | identidad y pareo |
| `level`, `order_ts`, `expiry_ts` | nivel y ventana causal |
| `touched_ts`, `fill_ts`, `fill_price`, `qty` | fill real |
| `no_fill_reason` | `not_touched`, `setup_expired`, `session_end`, `missing_bar` |
| `counterfactual_next_open_pnl` | qué habría hecho el no-fill a mercado |
| `counterfactual_signal_price_pnl` | solo atribución; **no ejecutable** |
| `gap_fill` | open fuera del corredor stop-target |

El P&L de un no-fill **no se imputa** al brazo: es 0. El contrafactual se
reporta para medir selección adversa, no para sumarlo al neto.

### 3.5 Evidencia histórica de no-fills (L)

Mismos 72 signals de L, W1–W6, 1×. El TTL cambia qué fills existen:

| Modelo | Fills | No-fills | Fill rate | Neto 1× | DD 1× | OOS 1× |
|---|---:|---:|---:|---:|---:|---:|
| `next_open` | 72 | 0 | 100,0 % | 1.481,62 | 2.054,46 | −668,00 |
| `limit15` | 47 | 25 | 65,3 % | 350,08 | 1.908,40 | −374,18 |
| `limit30` | 53 | 19 | 73,6 % | 898,02 | 1.398,50 | −764,12 |
| `limit60` | 63 | 9 | 87,5 % | 1.143,50 | 1.811,44 | −880,34 |
| `signal_price` | 72* | 0* | 100,0 %* | 4.550,66 | 1.330,82 | +251,26 |

\* `signal_price` no es ejecutable: 9 de esos 72 fills nunca existieron y
concentran el 82,5 % del neto de la DB. Se muestra solo para contraste; no es
un modelo admisible.

Lectura:

- `limit60` es el límite menos malo: 87,5 % de fill rate, 9 no-fills, y
  conserva +1.143,50. Aun así, **pierde 338,12 frente a `next_open`** y su
  OOS es peor (−880,34 vs −668,00). El ahorro de entrada no compensa los
  trades que no existen.
- `limit30` y `limit15` tienen tasas de no-fill del 26,4 % y 34,7 %: cambian
  la estrategia, no solo el precio.
- El **R limit60 no está medido**. No se imputa desde L ni desde `next_open`.
  El forward lo mide; si no se mide, el candidato no es evaluable.

### 3.6 Gate de ejecutabilidad

Para R, al cierre de 362, 742 y 1.287 sesiones:

- `fill_rate(limit60) ≥ 80 %` y `no_fill_rate ≤ 20 %`;
- `net(R, limit60) > 0`;
- `net(R, limit60) − net(L, limit60) > 0`;
- `gap_fill` en `next_open` ≤ 5 %.

H3 **no se potencia**: es un gate operativo. Si R solo funciona con
`signal_price` o con los fills que el límite no consigue, no es desplegable
aunque H1 sea significativa.

---

## 4. Muestra, ventana y potencia

### 4.1 Ventana

| Elemento | Regla |
|---|---|
| Inicio | primera sesión elegible desde **2026-12-01** |
| Fin | al cerrar la **1.287.ª sesión elegible** |
| Fecha de fin | no se fija por calendario; se determina por conteo |
| Duración esperada | ≈ **5,2 años** (1.287 / 247,3 sesiones por año) |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |
| Bloques | F1–F6: 214/215/214/215/214/215 sesiones (suma 1.287) |
| Rolls | excluidos y no contados |
| Festivos | excluidos según calendario de mercado |
| Integridad | una sesión incompleta no cuenta y no se imputa |

**1.287 sesiones es el mínimo confirmatorio**, no un capricho: es el `ceil`
de N80 = 1.286,5. **742 sesiones es solo un corte de futilidad**; a ese
tamaño la potencia es 56,7 % y no se declara éxito ni fracaso de eficacia.

No se usa **H1** (`2026-07-01 → 2026-10-30`), **W1–W6**
(`2025-01-10 → 2026-06-30`), **2024**, burn-in, backfill, barras sintéticas
ni ajustadas. No hay series distintas por brazo.

### 4.2 Solapamiento con otros locks

Este diseño **sustituye** al pre-registro R/L de 1.287 sesiones; no se suma a
él. Si otro lock consume la misma muestra, el segundo queda `ANULA` por
muestra compartida. No se reciclan sesiones, no se mezclan ventanas y no se
ejecutan dos análisis finales sobre el mismo periodo.

### 4.3 Potencia del contraste primario

Unidad: **sesión**. Para cada brazo, `net(s)` es la suma del P&L neto de las
operaciones cerradas en la sesión `s`; `net(s)=0` si no hay operación.
`d(s) = net_R(s) − net_L(s)`; el estimando es `Δ = Σ_s d(s)`.

Fórmulas, con `α` bilateral 5 %, potencia 80 %, `z_α = 1,959964`,
`z_β = 0,841621`:

```text
N80   = ((z_α + z_β) · σ_d / |μ|)^2
MDE_N = (z_α + z_β) · σ_d · sqrt(N)
```

| Dato | Valor |
|---|---:|
| Δ histórico R − L (362 sesiones) | **+2.809,48 USD** |
| μ histórico por sesión | **+7,760994 USD** |
| σ_d por sesión (bootstrap pre-registrado) | **99,363 USD** |
| N80 | **1.286,5 sesiones** |
| Muestra objetivo | **1.287 sesiones** |
| Potencia a 742 | **56,7 %** |
| MDE total a 742 | **7.582,81 USD** |
| MDE total a 1.287 | **9.984,81 USD** |
| Potencia a 1.287 | **≈80 %** |

**Aclaración importante:** N80 no significa “detectar 2.809,48 USD en 1.287
sesiones”. 2.809,48 es el total histórico de 362 sesiones; la media es
7,761 USD/sesión. Si esa media persistiera, a 1.287 sesiones el total
esperado sería ≈9.985 USD, y el MDE a ese N es ≈9.985. Lo que se potencia es
la **media por sesión**, no el total histórico.

El bootstrap del análisis final será **moving block de 20 sesiones**, 10.000
remuestreos, semilla **20261201**, percentil 2,5/97,5, p bilateral
`2 · min(P(Δ*≤0), P(Δ*≥0))`. La unidad es la sesión completa, no la
operación.

### 4.4 El contraste de misión L − C no está potenciado

| Contraste | Δ histórico | μ/sesión | σ/sesión | N80 | Lectura |
|---|---:|---:|---:|---:|---|
| L − C | +820,18 | +2,265691 | 120,915272 | **27.071,7** (α=0,025) | descriptivo; no alcanzable |
| R − C | +3.629,66 | +10,026685 | 127,007502 | 1.525,1 (α=0,025) | descriptivo; no es gate |

L − C necesitaría ≈110 años para el efecto histórico. Aunque se bajara a
α=0,05, el N80 sería ≈22.355. **No se presenta L − C como confirmatorio**:
se reporta con IC y se usa para responder a la misión, no para promover L.
Si la prioridad fuera confirmar L − C, este forward no sería viable y habría
que decirlo antes de ejecutarlo.

---

## 5. Drawdown 1× y 2×

### 5.1 Definición

- Capital inicial: **25.000 USD por brazo**, sin transferencias entre brazos.
- Sizing nativo de cada brazo (`risk_per_trade_pct=1,0`, `max_contracts`).
- DD = máxima caída desde un pico de **equity cerrada por sesión**, en USD;
  DD % = USD / 25.000.
- No se usa mark-to-market intradía para el gate, para que sea comparable con
  la evidencia persistida. Es una limitación declarada, no una virtud.
- El 2× se reejecuta con comisión 1,24/lado y 2 ticks; **no se deduce del
  1×**, porque el slippage puede cambiar fills y qty.

### 5.2 Evidencia histórica y gate

| Brazo | DD 1× | DD 2× | ¿Pasa DD < 2.000? |
|---|---:|---:|---|
| C | 1.967,82 | 2.064,14 | 1× sí; **2× no** |
| L | 2.054,46 | 2.284,92 | **1× no; 2× no** |
| R | 1.683,42 | 1.750,84 | **1× sí; 2× sí** |

Gate: **R debe mantener DD < 2.000 USD en 1× y 2×** al cierre de 362, 742 y
1.287 sesiones, con datos completos. Si lo cruza, `STOP_DD` y `DESCARTA`.

L y C se reportan, pero **no se usan para relajar el gate de R**. Que L ya
haya incumplido DD en 1× y 2× es un hallazgo de misión, no un permiso para
aceptar lo mismo en R. El DD histórico de R (1.750,84 en 2×) deja solo
**249,16 USD de margen**; no es una garantía y el forward puede cruzarlo.

---

## 6. Reglas de futilidad y parada

### 6.1 Precedencia

```text
ANULA > INCONCLUSO > DESCARTA > PASA_A_CONFIRMATORIO
```

- **ANULA:** breach de protocolo; el forward no se rescata.
- **INCONCLUSO:** datos insuficientes o gate no evaluable; no se declara
  fracaso.
- **DESCARTA:** futilidad, DD, calidad o ejecutabilidad fallidas con datos
  completos.
- **PASA_A_CONFIRMATORIO:** todos los gates; **no** autoriza LIVE.

**Matiz operativo:** la precedencia no borra un fallo ya medido. Si el DD 1×
es completo y ≥ 2.000, es `DESCARTA` aunque falte el 2×; `INCONCLUSO` solo
aplica cuando el dato que falta impide evaluar el gate que decidiría. La
falta de un régimen no rescata un gate completo que ya falló.

### 6.2 Cortes

| Corte | Regla | Resultado |
|---|---|---|
| **Continuo** | breach de protocolo, feed, config, lock o hash | `ANULA` |
| **Continuo** | pérdida acumulada de R ≤ −2.000 USD con datos completos | `STOP_FUTILIDAD`, `DESCARTA` |
| **Continuo** | DD de R ≥ 2.000 USD con datos completos | `STOP_DD`, `DESCARTA` |
| **M1 — 120 sesiones** | net(R) ≤ −1.500 USD con ≥5 ops | `STOP_FUTILIDAD`, `DESCARTA` |
| **M1** | DD(R) ≥ 2.000 USD | `STOP_DD`, `DESCARTA` |
| **M1** | <5 ops o 2× no medido | `INCONCLUSO`; no se descarta |
| **M2 — 362 sesiones** | Δ(R−L) ≤ −1.000 USD | `STOP_FUTILIDAD`, `DESCARTA` |
| **M2** | DD(R) ≥ 2.000 USD | `STOP_DD`, `DESCARTA` |
| **M2** | PF(R) < 1,00 o expectativa R ≤ 0 | `STOP_CALIDAD`, `DESCARTA` |
| **M2** | <30 ops o 2× no medido | `INCONCLUSO`; no se descarta |
| **M3 — 742 sesiones** | Δ(R−L) ≤ −1.000 USD | `STOP_FUTILIDAD`, `DESCARTA` |
| **M3** | DD(R) ≥ 2.000 USD | `STOP_DD`, `DESCARTA` |
| **M3** | `fill_rate(limit60) < 80 %` o `no_fill_rate > 20 %` | `STOP_EJECUCION`, `DESCARTA` |
| **M3** | <60 ops o 2× no medido | `INCONCLUSO`; no se descarta |
| **Final — 1.287** | un solo análisis; gates de §7 | según matriz |

### 6.3 Reglas de interpretación

- **No hay parada por éxito.** Un resultado positivo en 742 no se declara
  ganador; se continúa a 1.287 para preservar el tamaño y evitar selección.
- **No se amplía la ventana** para cazar potencia. Si no se llega a 1.287
  sesiones evaluables por calendario o feed, es `INCONCLUSO`; no se imputa.
- **No se cambia ningún parámetro** después de T0: ni `or_retracement_pct`,
  ni TP, ni stop, ni sizing, ni fill, ni coste. Un cambio es `ANULA`.
- **No se rescata** con un subgrupo, un bloque, un mes, un mejor trade o un
  análisis alternativo. El análisis final es uno.
- **Si R se detiene** por futilidad, DD o ejecución, se detiene el forward
  entero y se reportan C/L como datos incompletos. No se sigue recolectando
  para “ver si L/C mejoran”.
- **Si C o L cruzan DD**, se reporta y se sigue evaluando R. Un benchmark
  roto no invalida el gate de R, pero impide presentar la comparación como
  si ambos fueran sanos.
- **Si falta el 2×** en un corte, el corte es `INCONCLUSO`, no `DESCARTA`.
  Al final, sin 2× no hay `PASA_A_CONFIRMATORIO`.

---

## 7. Gates finales y matriz de decisión

### 7.1 Gates obligatorios de R

| Gate | Umbral |
|---|---|
| Neto R − L, `next_open`, 1× | **> 0** y **p bilateral < 0,05** |
| DD R 1× | **< 2.000 USD** |
| DD R 2× | **< 2.000 USD** |
| Neto R 2× | **> 0** |
| PF R 1× | **≥ 1,10** |
| PF R 2× | **≥ 1,10** |
| Expectativa R 1× | **> 0** |
| `drop-best-3` R 1× | **> 0** |
| Mejor trade / bruto R | **≤ 50 %** |
| Operaciones R | **≥ 60** |
| Cortos R | **≥ 5** |
| `limit60` R | neto **> 0**, R−L **> 0**, fill **≥ 80 %**, no-fill **≤ 20 %** |
| `gap_fill` R `next_open` | **≤ 5 %** |
| Bloques F1–F6 | ≥ 4/6 positivos: **informativo**, no rescata DD |

`drop-best-3 > 0` es exigente: históricamente R lo cumple (+2.847,02), L
apenas (+51,78) y C no (−1.459,68). Es un gate de concentración, no una
segunda prueba de eficacia.

### 7.2 Matriz de decisión

| Condición | Resultado |
|---|---|
| Breach de protocolo, feed, config, lock o hash | **ANULA** |
| <60 ops, 2× no medido, datos incompletos o fill rate no evaluable | **INCONCLUSO** |
| R−L > 0 pero p ≥ 0,05, sin futilidad | **INCONCLUSO** (sin resolución) |
| R−L ≤ 0 y p ≥ 0,05, sin futilidad | **INCONCLUSO** (no se descarta por ruido) |
| R−L ≤ −1.000 en M2/M3, o DD/calidad/ejecución fallan con datos completos | **DESCARTA** |
| R−L > 0, p < 0,05, DD < 2.000 en 1×/2×, H3 y calidad | **PASA_A_CONFIRMATORIO** |

`PASA_A_CONFIRMATORIO` significa “candidato apto para un siguiente
pre-registro independiente”, **no** “desplegar”, **no** “LIVE” y **no**
“cambiar el 8765”.

---

## 8. Fase 0: el arnés actual no soporta tres brazos

Este diseño **no se puede ejecutar con el arnés actual**:

- el orquestador está cableado a `control`/`treatment`; no hay tercer brazo;
- el pre-registro previo documenta que `server/forward/init_window.py` impone
  `max_contracts=5` y `max_sl_ticks=200` a todos los brazos y
  `min_stop_or_ratio=0,25` al brazo `treatment`; no acepta un perfil base por
  brazo;
- no existe un ledger por brazo con `fill_model`, `no_fill_reason` y
  contrafactuales;
- el 2× no está integrado como régimen obligatorio del mismo forward.

**Fase 0 (no ejecutada, `can_execute=false`)** debe entregar, antes de
cualquier ventana:

1. orquestación de tres brazos con perfil base independiente;
2. ledger por brazo y por fill, con los campos de §3.4;
3. `next_open` y `limit60` sobre el mismo calendario y feed;
4. coste 1× y 2× reejecutado, no derivado;
5. verificación de hashes de config, feed, lock y código;
6. prueba de humo con un fixture sintético que incluya fills, no-fills,
   `gap_fill`, `session_end` y `missing_bar`;
7. aborto si un brazo no es `paper`, `live=false` o si el feed difiere.

La fase 0 es una prueba de capacidad del arnés, **no** un backtest de la
estrategia. No usa W1–W6, H1, 2024 ni el 8765.

---

## 9. Integridad y artefactos

### 9.1 Restricciones respetadas al escribir este diseño

- **8765:** no consultado por HTTP, no reiniciado, no tocado.
- **Config:** `profiles/live_8765/config.json` no leído ni escrito en esta
  pasada; su hash persistido es
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **DB:** `profiles/live_8765/yedbot.db` no abierta ni escrita; hash
  persistido `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`.
- **Datos:** `data/config.json` y `data/bars.csv` no modificados; hashes
  persistidos `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`
  y `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`.
- **H1:** no leído ni usado.
- **Git:** sin commit ni push.

### 9.2 Fuentes y hashes

| Artefacto | Uso | SHA-256 |
|---|---|---|
| `reports/autoloop/improvement_proposals_20261126_1x.json` | C, L, R 1×; trades diarios | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | N80, potencia, DD 2× de R | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` |
| `reports/autoloop/power_forward_3brazos_20261126.json` | N80 y MDE de L−C | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` |
| `reports/autoloop/_delta_calendar.json` | calendario de 362 sesiones | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| `reports/autoloop/FILL_AUDIT_8765_20261126.md` | fills fantasma y no-fills | `dffd487233555fc7c4d64c8e1a9e1c580ae8add8b37788f3835bc764b108b1a9` |
| `reports/autoloop/EJECUTABILIDAD_8765_2026-11-27.md` | límite causal y fill rate | `0c2474636c3c872fa51caab0f658ae3b173cd045670bc3a85d62de82f34f4693` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` | N80 1.286,5 y gates previos | `91a668b72b2aaae2528e4cc785f5d2a6f9b08ef9187981a90ece1f8c5123ef61` |
| `reports/autoloop/PRE_REGISTRO_SHADOW_RETR30_TP30_20261128.md` | M1/M2 y potencia 742 | `b145d31aa38c30d532d9955ef985971ed6a7a0e513ed5a9d5c255f2a8f5de17b` |

### 9.3 Reproducción

- `R − L`: `retr30_forward_evidence_20261128.json` → bloque `power`
  (`delta_session_usd`, `sd_session_usd`, `n80_sessions`, `mde80_at_362_usd`).
- `L − C`: `power_forward_3brazos_20261126.json` →
  `contrasts.L_minus_C`.
- Los trades diarios de C/L/R: `improvement_proposals_20261126_1x.json`;
  calendario de 362 sesiones: `_delta_calendar.json`.
- No se ejecutó ningún backtest, replay, bootstrap nuevo ni análisis de la
  forward. Las cifras son aritmética sobre artefactos ya persistidos.

---

## 10. Límites declarados

- **Duración:** 1.287 sesiones ≈ 5,2 años. Es el precio de 80 % de potencia
  para el efecto histórico; no se puede acortar sin renunciar a la
  confirmación.
- **2×:** es un stress de coste, no una réplica del bróker. No modela cola,
  latencia, rechazos ni parciales.
- **Fill:** el límite causal se evalúa con barras de 1 minuto, no con libro
  de órdenes. Un toque de mecha no garantiza cola; el modelo es optimista en
  ese sentido y conservador en no perseguir precio.
- **DD:** equity cerrada por sesión; el DD intradía real puede ser mayor.
- **L − C:** no está potenciado. Un IC que incluye cero no prueba igualdad;
  solo muestra que el forward no tiene resolución para esa pregunta.
- **OOS histórico:** W5–W6 se reutilizó en la selección de 33 variantes; no
  es un holdout limpio. El forward nuevo es la única muestra independiente.
- **R limit60:** no medido históricamente. El forward lo mide; no se imputa.
- **Un instrumento, una configuración, un periodo:** no generaliza a otros
  mercados, regímenes ni tamaños de cuenta.

---

## 11. Veredicto

El diseño queda congelado, **no ejecutado**. Es mínimo en brazos —C, L, R— y
máximo en honestidad: un solo contraste confirmatorio potenciado, un fill
primario causal, una lente obligatoria de no-fills, DD estricto en 1× y 2× y
reglas de futilidad que impiden convertir un piloto en una promoción.

No se toca el 8765, su config, su DB, `data/config.json`, `data/bars.csv` ni
H1. No hay commit. La siguiente acción no es ejecutar: es una fase 0 de
capacidad del arnés y una autorización explícita del usuario.
