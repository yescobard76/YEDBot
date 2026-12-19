# Pre-registro de validación — sizing 1 %/2 (P1-F: 250 USD fijos, cap 2) y `retr30`

**Versión:** 1.0  
**Fecha:** 2026-11-29  
**Hipótesis:** `H-FWD-SIZING-RETR30-01`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Lock:** `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json`  
**Informe base:** `reports/auditoria_8765_rentabilidad_20261129/INFORME.md`

> Este documento congela únicamente el diseño de una validación forward de dos
> palancas: el **sizing 1 %/2** —P1-F: **250 USD fijos = 1 % del capital inicial
> de 25.000, cap 2**, no 1 % del equity corriente— y la entrada **`retr30`**
> (`or_retracement_pct` 0,382 → 0,30). **No** crea ventana, perfiles, captura,
> CSV, DB, replay, backtest ni paper; **no** consulta el 8765 por HTTP; **no**
> toca su configuración, su DB, `data/`, H1 ni la ventana de 742. No autoriza
> promoción ni LIVE. No modifica ningún lock o documento previo.

---

## 0. Respuesta corta

Se pre-registra un **factorial 2×2** con cuatro brazos:

| Brazo | Señal | Sizing | Papel |
|---|---|---|---|
| **L** | `or_retracement_pct=0,382` | dinámico 1 % del equity, cap 8 | control |
| **S** | `0,382` | **250 USD fijos, cap 2** | validar sizing 1 %/2 (P1-F) |
| **R** | `0,30` | dinámico 1 % del equity, cap 8 | validar retr30 |
| **RS** | `0,30` | **250 USD fijos, cap 2** | candidato (P1-F + P2) |

**Definición cerrada:** en este protocolo, **“sizing 1 %/2” = P1-F = 250 USD
fijos** (1 % de 25.000 inicial) **con cap 2**. No es 1 % del equity corriente;
esa es P1, la config viva, que es el brazo de control `L` con cap 8.

El contraste primario de **retr30** es `R − L` a 1×, con **p bilateral < 0,05**;
es el mismo N80 y el mismo método del pre-registro forward de `retr30` ya
existente. El **sizing** se valida con un gate de riesgo `S` frente a `L`, no
con un segundo p. El candidato `RS` debe además conservar neto positivo,
DD < 2.000 en 1×/2× y `RS − S > 0` en 1×/2× (consistencia de punto, sin p).

La muestra objetivo es **1.287 sesiones evaluables**, en una ventana **posterior
al cierre de la ventana de 742** (que termina el 2029-11-30): warm-up
2029-12-03 → 2029-12-14 y primera sesión objetivo 2029-12-17. No se usa 742, H1,
W1–W6, 2024 ni burn-in. **No se ejecuta nada en este acto.**

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward nueva, con el mismo feed, `next_open`, costes 1×/2× y
sin mirar el resultado antes del final:

> ¿La entrada `retr30` (`or_retracement_pct=0,30`) supera a la entrada manual
> (`0,382`) en neto 1×, con p bilateral < 0,05, y mantiene DD < 2.000 USD en
> 1× y 2×; y el sizing 1 %/2 (P1-F: 250 USD fijos, cap 2) conserva neto
> positivo y DD < 2.000 USD, sin destruir la señal?

La comparación de la original canónica `C` es un **benchmark histórico
descriptivo**; no es un brazo forward ni un gate de este protocolo.

### 1.2 Hipótesis

- **H1 (retr30, primaria):** `Δnet(R − L) > 0` a 1×, con p bilateral < 0,05.
- **H2 (riesgo retr30):** `DD(R) < 2.000` a 1× y 2×; `Δnet(R − L) > 0` a 2×.
- **H3 (sizing 1 %/2, P1-F):** `S` tiene neto > 0 y `DD(S) < 2.000` a 1×/2×;
  `S − L > 0` a 1×/2×; `S` conserva los mismos no-fills que `L` (misma señal).
- **H4 (candidato):** `RS` tiene neto > 0 y `DD(RS) < 2.000` a 1×/2×;
  `RS − S > 0` a 1×/2×. Es consistencia de punto, **no** un segundo p.
- **H0:** falla H1 o H2, o falla H3, o falla H4, con datos completos.

No se declara “ganador” por un bloque, mes, subgrupo ni cambio de parámetro.
No hay hipótesis secundaria que pueda rescatar H1.

---

## 2. Brazos y diferencia exacta

### 2.1 Configuración común

| Campo | Valor común |
|---|---|
| `risk.initial_capital` | 25.000 |
| `risk.risk_per_trade_pct` | 1,0 (solo se usa en los brazos dinámicos) |
| `risk.max_sl_ticks` | 300 |
| `risk.max_trades_per_day` | 3 |
| `risk.max_concurrent_positions` | 1 |
| `risk.min_stop_or_ratio` | 0,0 |
| `strategy.setup_validity_minutes` | 210 |
| `strategy.retest_tolerance_ticks` | 24 |
| `strategy.tp_rr` | 2,0 |
| `strategy.entry_reference` | `or_retracement` |
| `strategy.entry_trigger` | `touch` |
| `execution.fill_model` | **`next_open`** |
| `mode` | `paper` |
| `live.live_enabled` | `false` |

El feed es el mismo CSV ajustado para los cuatro brazos; no hay feeds,
ventanas, barras ni costes distintos por brazo.

### 2.2 Los cuatro brazos

| Brazo | `or_retracement_pct` | Política de qty | `risk.max_contracts` | Rol |
|---|---:|---|---:|---|
| **L** | 0,382 | `floor(equity × 1 % / riesgo_contrato)`, cap 8 | 8 | control |
| **S** | 0,382 | `max(1, min(2, floor(250 / riesgo_contrato)))` | 2 | sizing |
| **R** | 0,30 | dinámico 1 % del equity, cap 8 | 8 | retr30 |
| **RS** | 0,30 | **250 USD fijos**, cap 2 | 2 | candidato |

`riesgo_contrato = |fill − stop| × 2,00 USD/punto = stop_ticks × 0,50
USD/tick`. **250 USD es 1 % de 25.000 inicial, no 1 % del equity corriente.** Con el equity vivo de 29.883,88, 1 % serían 298,84 USD; los brazos
`S` y `RS` siguen usando **250 fijos** y no reescalan.

**Correspondencia con el informe:** `L` es **P1**, la config viva (1 % del equity con cap 8); `S` y `RS` son **P1-F**, el sizing 1 %/2 (250 USD fijos, cap 2). El candidato `RS` es **P1-F + P2**.

### 2.3 Diferencias

- `L → S`: solo cambia la política de sizing (`fixed_risk_usd=250`, cap 2);
  misma señal, mismo stop, mismo TP.
- `L → R`: solo cambia `strategy.or_retracement_pct` 0,382 → 0,30; mismo
  sizing dinámico.
- `S → RS`: solo cambia `strategy.or_retracement_pct` 0,382 → 0,30; mismo
  sizing fijo.
- `R → RS`: solo cambia la política de sizing; misma señal retr30.
- `L → RS`: cambian las dos palancas; es el candidato del informe (P1-F + P2).

El sizing fijo **no existe hoy como campo de `Settings`**: `RiskManager.size`
usa `equity × risk_per_trade_pct/100`. La fase 0 debe añadir una política
determinista `fixed_risk_usd=250` y cap 2 en el arnés/perfil de validación; no
se implementa ni se toca `server/risk.py` en este acto.

### 2.4 Lo que no es un brazo

- La config viva real con `execution.fill_model=signal_price` **no es L**.
- `profiles/backtest_real/config.json` tal cual no es la original `C`; `C`
  requiere el parche 150/12 ya documentado.
- No se prueba `retr25`, `retr35`, `tp30`, `tp25`, `risk080`, filtros horarios,
  stop 200, límite pasivo ni ninguna combinación adicional.
- No se usan W1–W6, H1, 2024, burn-in pre-742 ni la ventana de 742.

---

## 3. Evidencia histórica y potencia

### 3.1 Referencia in-sample (no forward)

Los cuatro brazos se midieron sobre el mismo ledger ejecutable `next_open` de
fase 0. Son cifras **in-sample**, no una confirmación:

| Brazo | Ops | Neto 1× | DD 1× | Neto 2× | DD 2× | No-fills |
|---|---:|---:|---:|---:|---:|---:|
| L | 63 | **−806,24** | 2.676,36 | −1.192,48 | 2.873,22 | 9 |
| S | 63 | **+510,62** | 1.492,80 | +266,74 | 1.537,10 | 9 |
| R | 64 | **+3.200,96** | 1.913,68 | +2.891,42 | 1.980,36 | 4 |
| RS | 64 | **+1.919,58** | 1.835,24 | +1.817,64 | 1.762,00 | 4 |

Deltas históricos 1×: `S − L = +1.316,86`; `R − L = +4.007,20`;
`RS − S = +1.408,96`; `RS − R = −1.281,38`. La interacción es material:
`(RS − R) − (S − L) = −2.598,24`. Por eso **no se agrupan los brazos en un
“efecto principal”**: el sizing ayuda a L pero resta a R, y retr30 ayuda más
con sizing dinámico que con sizing fijo. El protocolo mide los cuatro brazos,
no un promedio engañoso.

La referencia de potencia del pre-registro previo usa `R − L = 2.809,48` y
SE 1.890,51; el ledger de mejoras da `R − L = 4.007,20`. No se recalcula el
N80 en este acto: se conserva el **N80 ya congelado de 1.286,5** del
pre-registro previo, que es la referencia conservadora (un efecto mayor
requeriría menos sesiones, no más).

### 3.2 N80 y tamaño objetivo

La referencia de potencia es la del pre-registro forward de `retr30`:

| Dato | Valor |
|---|---:|
| Efecto histórico `R − L` 1× | **+2.809,48 USD** |
| SE bootstrap histórico | **1.890,51 USD** |
| N80 | **1.286,5 sesiones** |
| Ops esperadas al N80 | **241,7 ≈ 242** |
| Potencia al objetivo | **≈ 80,0 %** |

**Muestra objetivo: 1.287 sesiones evaluables**, `ceil(1.286,5)`. La potencia
es una aproximación normal basada en el efecto y el SE históricos; no garantiza
el forward. `RS − S` tiene un efecto histórico menor (1.408,96) y **no está
potenciado** por estas 1.287 sesiones: se usa solo como **consistencia de
punto**, no como segundo contraste de significación. Si se quisiera un p para
`RS − S`, haría falta otro pre-registro con su propio N80.

### 3.3 Ventana

| Elemento | Regla |
|---|---|
| Warm-up | **2029-12-03 → 2029-12-14**, excluido |
| Inicio objetivo | primera sesión elegible desde **2029-12-17** |
| Fin | al cerrar la **1.287.ª sesión elegible** |
| Fecha de fin | no se fija por calendario; se determina por conteo |
| Duración esperada | ≈ 5,2 años |
| Bloques | F1–F6: 214/215/214/215/214/215 (suma 1.287) |
| Rolls | excluidos y no contados |
| Festivos | excluidos según calendario |
| Integridad | sesión incompleta no cuenta y no se imputa |

La ventana empieza **después** del cierre de la ventana de 742
(2026-12-01 → 2029-11-30). **No se usa 742**, ni su warm-up, ni sus sesiones
finales; el warm-up de este protocolo es posterior. Tampoco se usan H1
(2026-07-01 → 2026-10-30), W1–W6 (2025-01-10 → 2026-06-30), 2024 ni burn-in.

La regla de fin por **conteo de sesiones elegibles**, no por fecha, evita que
un calendario con festivos o rolls distintos cambie el tamaño muestral. El
conteo se cierra una sola vez; no se añaden sesiones después de 1.287.

### 3.4 Solapamiento

La muestra es **posterior y disjunta** de la ventana de 742. No se reutiliza
ninguna sesión de 742. Si otro lock ya usa esta muestra, este protocolo queda
`ANULA` por muestra compartida; no se recicla ni se acorta para “llegar” a un
resultado.

---

## 4. Costes 1× y 2×

| Régimen | Comisión por contrato/lado | Slippage | Uso |
|---|---:|---:|---|
| **1×** | 0,62 USD | 1 tick | primario |
| **2×** | 1,24 USD | 2 ticks | robustez obligatoria |

El 2× duplica comisión y slippage, no el precio ni el tamaño. Se aplica a las
mismas señales y sesiones; no es un feed ni una muestra distinta. Los no-fills
se cuentan y no se imputan; `L` y `S` comparten los mismos IDs de no-fill,
mientras `R` y `RS` pueden tener otro conjunto (4 históricos).

### 4.1 Contabilidad de no-fills

Un **no-fill** es una señal válida que no produce entrada; no es una operación
perdedora, no es un cero artificial y **no se imputa**. La sesión con no-fill
se registra con `net(s)=0` y `no_trade=true`, pero el ID se conserva para medir
la tasa de ejecución. No se elimina la sesión ni se rellena con el precio de
señal.

| Brazo | Señales históricas | No-fills históricos | Fill rate histórico |
|---|---:|---:|---:|
| **L** (P1, cap 8) | 72 | 9 | 63/72 = **87,5 %** |
| **S** (P1-F, cap 2) | 72 | 9 | 63/72 = **87,5 %** |
| **R** (retr30, cap 8) | 68 | 4 | 64/68 = **94,1 %** |
| **RS** (P1-F + retr30) | 68 | 4 | 64/68 = **94,1 %** |

Reglas congeladas:

- `L` y `S` comparten **los mismos IDs** de no-fill: misma señal, mismo feed,
  mismo `next_open`; solo cambia el sizing.
- `R` y `RS` comparten **los mismos IDs** entre sí; pueden diferir de `L/S`
  porque la señal `retr30` cambia.
- El forward reporta por brazo y por régimen 1×/2×: `signals`, `fills`,
  `no_fills`, `no_fill_ids`, `fill_rate` y `net` de las sesiones con fill.
- Los no-fills **no** se convierten en trades, no se les asigna P&L y no se
  excluyen de la tasa de ejecución. La comparación de neto usa las mismas
  sesiones y los no-fills como sesiones sin operación.
- Un no-fill no es un fallo del protocolo; un **registro incompleto** de
  no-fills sí lo es y lleva a `INCONCLUSO`.
- El número de no-fills forward no tiene por qué ser 9/4; esos valores son la
  referencia histórica. El gate es de **contabilidad completa**, no de que el
  conteo coincida exactamente con el histórico.

---

## 5. Gates y decisión

### 5.1 Gates congelados

**Gate de sizing (S frente a L; sin p):**

| Gate | Umbral | Régimen |
|---|---|---:|
| Neto de S | **> 0** | 1× y 2× |
| `S − L` | **> 0** | 1× y 2× |
| DD de S | **< 2.000 USD** | 1× y 2× |
| No-fills de S | **= no-fills de L** (misma señal) | ambos |

**Gate de retr30 (R frente a L; un solo p):**

| Gate | Umbral | Régimen |
|---|---|---:|
| `R − L` | **> 0** | 1× |
| p bilateral bootstrap | **< 0,05** | 1× |
| `R − L` | **> 0** | 2× |
| DD de R | **< 2.000 USD** | 1× y 2× |

**Gate de candidato (RS; consistencia de punto, sin p):**

| Gate | Umbral | Régimen |
|---|---|---:|
| Neto de RS | **> 0** | 1× y 2× |
| `RS − S` | **> 0** | 1× y 2× |
| DD de RS | **< 2.000 USD** | 1× y 2× |

**Gate de contabilidad de no-fills (todos los brazos):**

| Gate | Umbral | Régimen |
|---|---|---:|
| No-fills identificados y conciliados | **100 %** | 1× y 2× |
| No-fills imputados o convertidos en trades | **0** | 1× y 2× |
| IDs de `S` = IDs de `L` | **sí** | 1× y 2× |
| IDs de `R` = IDs de `RS` | **sí** | 1× y 2× |

El DD es **estrictamente menor** que 2.000: exactamente 2.000 no pasa. El p es
**bilateral**; no se cambia a unilateral después de ver el resultado. No hay
gates de PF, expectativa, win rate, bloques positivos ni número mínimo de
operaciones; se reportan como descriptivos. El único mínimo muestral es el
conteo completo de 1.287 sesiones; si no se alcanza o falta el 2×, el estado es
`INCONCLUSO`.

### 5.2 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | 1.287 sesiones, 2× completo, gates de sizing + retr30 + candidato | habilita un nuevo pre-registro confirmatorio; **no** adopta ni toca 8765 |
| **NO_CONFIRMADO** | `R − L > 0`, DD < 2.000 en 1×/2×, pero p ≥ 0,05 | no se adopta; no se alarga la muestra |
| **DESCARTA** | datos completos y `R − L ≤ 0`, o `R − L 2× ≤ 0`, o DD(R) ≥ 2.000 | se retira la variante; no se rescata |
| **INCONCLUSO** | faltan sesiones, falta 2×, cobertura/integridad incompleta, contabilidad de no-fills incompleta o p no evaluable | no se adopta; no se amplía |
| **ANULA** | H1/W1–W6/2024/burn-in, 742, backfill, cambio de config/feed/coste, análisis múltiple o muestra compartida | se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA_A_CONFIRMATORIO`.
La falta de datos no se convierte en `DESCARTA`.

Si el gate de sizing falla, se retira **el sizing fijo**; `R` (retr30 con
sizing dinámico) puede seguir como hipótesis separada, pero **no se adopta**
sin su propio pre-registro y forward. Si el gate de retr30 falla, se retiran
`R` y `RS`; no se prueba otra variante para rescatar el resultado.

### 5.3 Parada de seguridad

Se detiene la captura si el DD de `S`, `R` o `RS` alcanza **2.000 USD o más**
en 1× o 2× con datos completos. Es una parada de seguridad, no una mirada de
eficacia: no se declara éxito ni se cambia el tamaño muestral. No hay otras
miradas intermedias de eficacia.

---

## 6. Estadística

1. **Unidad:** sesión. `net(s)` es la suma de operaciones cerradas de esa
   sesión; **0** si no hay operación.
2. **Emparejamiento:** los cuatro brazos se alinean por fecha. Si falta una
   sesión en un brazo, se reporta y no se imputa; la muestra no está completa.
3. **Bootstrap:** bloque de **20 sesiones**, **10.000 remuestreos**, semilla
   **20250102**, IC95 % por percentiles 2,5/97,5; mínimo **9.500** réplicas
   válidas. Es el mismo método de la evidencia histórica.
4. **p bilateral:** `p = min(1, 2 × min(P(Δ* ≤ 0), P(Δ* ≥ 0)))`, con la
   distribución bootstrap; se exige **p < 0,05** para `R − L`.
5. **No-fills:** se reportan por brazo, sesión y régimen; no se imputan. La
   ausencia de un ID o de una sesión se documenta y no se rellena. El gate de
   no-fills es de contabilidad, no de eficacia.
6. **Un solo contraste de significación:** `R − L`. El gate de sizing y la
   consistencia `RS − S` son gates de riesgo/consistencia, no segundos p. La
   interacción `(RS − R) − (S − L)` se reporta como descriptiva; no se usa para
   elegir un ganador.
7. **Un solo análisis final**, al cerrar la sesión 1.287. No se analiza
   eficacia antes. No se cambia la ventana, el feed, los costes ni la semilla.

---

## 7. Fase 0 — condiciones para ejecutar

Nada de esto se hace en este acto:

1. Implementar en el arnés una política de qty `fixed_risk_usd=250`, cap 2,
   sin cambiar `RiskManager` de producción ni la config viva.
2. Materializar L, S, R y RS en perfiles nuevos e inmutables, con override
   común de feed, `paper`, `live=false` y `next_open`.
3. Verificar las diferencias: L→S solo sizing; L→R solo `0,382 → 0,30`;
   S→RS solo retr30; R→RS solo sizing.
4. Extender el arnés a cuatro brazos y añadir tests sintéticos de alineación,
   costes 1×/2×, contabilidad de no-fills (IDs, fill rate, no imputación) y
   bootstrap determinista.
5. Verificar que la captura empieza en la primera sesión objetivo posterior al
   warm-up 2029-12-14, y que no incluye 742, H1, W1–W6, 2024 ni burn-in.
6. Preflight del 2×, snapshot de código/config y lock one-shot. Sólo entonces
   se podría iniciar captura/replay. Sin fase 0, `can_execute=false`.

---

## 8. Integridad de este acto

- No se consultó el 8765 por HTTP **para este pre-registro**.
- No se abrió ni escribió la DB del 8765.
- No se reinició, paró ni reconfiguró el 8765.
- No se tocó `profiles/live_8765`, `data/config.json`, `data/yedbot.db`,
  `data/bars.csv` ni H1.
- No se tocó la ventana de 742 ni su warm-up.
- No se creó ventana, perfil, captura, CSV, DB ni análisis nuevo.
- No se ejecutó forward, replay, backtest nuevo ni paper.
- No se modificó ningún lock ni documento previo.
- Los únicos archivos nuevos de este acto están en
  `reports/auditoria_8765_rentabilidad_20261129/`.
- La config viva conserva SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

**Estado final:** `pre_registered_not_executed`, `can_execute=false`. No hay
autorización para ejecutar, promover ni cambiar el 8765.

---

## 9. Trazabilidad

| Elemento | Fuente |
|---|---|
| Sizing fijo 250 / cap 2 (P1-F) y su diferencia con P1 (1 % del equity, cap 8) | `INFORME.md` §1.2, §5.1 P1/P1-F y §5.2; `mejoras_priorizadas_20261129.md` §3 y ficha `L_risk2` |
| `retr30` 0,382 → 0,30 | `INFORME.md` §5.1 P2; `mejoras_priorizadas_20261129.md` ficha `R_retr30` |
| N80 1.286,5 y 241,7 ops | `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` §3.1 |
| 1.287 sesiones | `ceil(1.286,5)`; misma aritmética del pre-registro previo |
| Cifras históricas L/S/R/RS | `mejoras_priorizadas_20261129.json`, costes 1×/2×, `usd_250` y `dd_usd_250` |
| 742 termina 2029-11-30 | `reports/forward_fase0_20261129/FASE0_FORWARD_742.md`; no modificado |
| `next_open`, 1×/2× | `INFORME.md` §3.2 y §5.4; pre-registro previo de retr30 |
| Original `C` | `INFORME.md` §2; `profiles/backtest_real/config.json` + parche 150/12; benchmark, no brazo |

---

## 10. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` | `bc233512dde5349ababe3779ca1698e3cfab186b0fbb05868a518c8a858fa44c` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` | `91a668b72b2aaae2528e4cc785f5d2a6f9b08ef9187981a90ece1f8c5123ef61` |

Los hashes de `INFORME.md`, `mejoras_priorizadas_20261129.md/.json`,
`server/risk.py` y el lock se fijan en el lock JSON; no se inventan aquí.

---

## 11. Límites

- La evidencia L/S/R/RS es **in-sample**; no es un forward ni una garantía.
- El p histórico de `retr30` es **0,1396** y su IC95 % incluye cero; el forward
  es necesario, no una confirmación anticipada.
- `R − L` está potenciado a 1.287 sesiones; `RS − S` no lo está y solo se usa
  como consistencia de punto. No se convierte en un segundo p.
- 1.287 sesiones son ≈5,2 años; no hay garantía de que el efecto se mantenga.
- `next_open` es una modelización, no un fill real de bróker.
- El sizing fijo requiere una política nueva en el arnés; no existe hoy como
  campo de `Settings`.
- No se ejecutó nada; sin fase 0 no existe un lock ejecutable.
