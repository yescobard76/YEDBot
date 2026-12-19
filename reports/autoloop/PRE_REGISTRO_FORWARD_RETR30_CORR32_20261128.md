# Pre-registro forward — `retr30` con corrección por 32 variantes

**Versión:** 1.1  
**Fecha:** 2026-11-28  
**Hipótesis:** `H-FWD-RETR30-CORR32-01`  
**Lock:** `reports/autoloop/pre_registro_forward_retr30_corr32_20261128.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Sustituye:** la compuerta nominal de `PRE_REGISTRO_FORWARD_RETR30_20261128.md` (v1.0) para el contraste corregido. El v1.0 queda como histórico, no ejecutado y no confirmatorio.

> **Esto es una hipótesis, no una adopción.** Este documento congela un diseño
> de validación; no demuestra que `retr30` sea rentable, no autoriza promoción,
> no cambia la configuración viva y no toca el 8765. No crea ventana, perfiles,
> captura, CSV, DB, replay ni análisis; no ejecuta backtest, forward ni paper;
> no consulta el 8765 por HTTP; no lee H1. Un `PASA_A_CONFIRMATORIO` solo
> habilitaría otro pre-registro independiente.

---

## 0. Respuesta corta

Se pre-registra una réplica forward de **una sola palanca**:
`strategy.or_retracement_pct` de **0,382 a 0,30** sobre la configuración manual
viva, con **`next_open`**, costes **1× primario** y **2× obligatorio**, y una
**corrección Bonferroni por las 32 variantes preespecificadas**.

La corrección cambia el umbral de forma material:

| Elemento | v1.0 (nominal) | v1.1 (corregido) |
|---|---:|---:|
| p bilateral por contraste | < 0,05 | **p corregido < 0,05** |
| p bruto exigido | < 0,05 | **< 0,0015625** (= 0,05 / 32) |
| N80 | 1.286,5 sesiones | **2.628,44 sesiones** |
| Muestra objetivo | 1.287 sesiones | **2.629 sesiones** |
| Duración esperada | ≈5,2 años | **≈10,63 años** |
| Ops esperadas | ≈242 | **≈494** |

**No se adopta nada.** El histórico de `retr30` tiene p bilateral **0,1396**,
IC95 % **[−962,15; +6.526,19]** (incluye cero) y procede de 32 variantes
preespecificadas. Con Bonferroni, ese p histórico sería
`min(1; 32 × 0,1396) = 1,0`; el test de familia Romano-Wolf da **0,642836**
(unilateral) para `retr30` y **0/32 supervivientes**. La corrección no crea
evidencia: solo fija de antemano cuánta haría falta.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward nueva, con el mismo feed y `next_open`:

> ¿`retr30` (`or_retracement_pct=0,30`) supera a la configuración manual viva
> (`L`, `or_retracement_pct=0,382`) en neto a 1×, con **p bilateral corregido
> por 32 variantes < 0,05**, y mantiene **DD < 2.000 USD** en 1× y 2×?

La comparación contra la original canónica `C` se reporta solo como benchmark
histórico/descriptivo. No es un tercer brazo ni un gate de rescate.

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1× = net(R) − net(L) > 0` y
  `p_corr = min(1; 32 × p_raw) < 0,05`.
- **H2 (riesgo):** `DD_1× < 2.000 USD` y `DD_2× < 2.000 USD`, con datos
  completos.
- **H3 (costes):** `Δnet_2× > 0`; el 2× no cambia la dirección.
- **H0:** `Δnet_1× ≤ 0`, o `p_corr ≥ 0,05`, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 en
  cualquiera de los dos regímenes, con datos completos.

No hay hipótesis secundaria que pueda rescatar H1. No se declara “ganador” por
un bloque, un mes, un subgrupo ni un cambio de parámetro.

### 1.3 Qué significa el resultado

- **`PASA_A_CONFIRMATORIO`** solo habilita un nuevo pre-registro confirmatorio
  e independiente. **No adopta `retr30`, no cambia la config viva y no autoriza
  LIVE.**
- **`NO_CONFIRMADO`** deja la hipótesis sin confirmar; no se alarga la muestra
  para “llegar” a significación.
- **`DESCARTA`** retira la variante para esta muestra; no se reintenta con otra
  ventana, otro umbral ni un subgrupo.

---

## 2. Brazos y diferencia exacta

### 2.1 Configuración congelada

| Campo | L — control manual | R — `retr30` |
|---|---:|---:|
| `risk.max_contracts` | 8 | 8 |
| `risk.max_sl_ticks` | 300 | 300 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 |
| `risk.max_trades_per_day` | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 |
| `risk.min_stop_or_ratio` | 0,0 | 0,0 |
| `strategy.setup_validity_minutes` | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 24 | 24 |
| `strategy.tp_rr` | 2,0 | 2,0 |
| `strategy.entry_reference` | `or_retracement` | `or_retracement` |
| `strategy.entry_trigger` | `touch` | `touch` |
| `strategy.or_retracement_pct` | **0,382** | **0,30** |
| `execution.fill_model` | **`next_open`** | **`next_open`** |
| `mode` | `paper` | `paper` |
| `live.live_enabled` | `false` | `false` |

**Diferencia R − L:** exactamente **una clave**:
`strategy.or_retracement_pct: 0,382 → 0,30`. No se cambia TP, entrada,
contratos, stop, horario, sizing, feed ni coste base.

### 2.2 Original canónica `C`

`C` es la original 5/200/150/12, TP 3R, `or_mid`/`close`, documentada en el
informe autoritativo. Se conserva como **benchmark histórico de misión**, no
como brazo de este forward. Un contraste forward `R − C` requeriría otro
pre-registro y otro brazo; no se improvisa aquí.

### 2.3 Lo que no es un brazo

- La config viva real con `fill_model=signal_price` **no es L**.
- `profiles/backtest_real/config.json` tal cual **no es C**; C requiere el
  parche 150/12.
- No se prueba `retr30 + tp30`, `retr25`, `retr35`, `tp25`, `risk080`, filtros
  horarios, cambio de contratos ni ninguna combinación.
- No se usan W1–W6, H1, 2024 ni burn-in para este forward.

---

## 3. Familia de 32 variantes y corrección

### 3.1 Familia congelada

La familia son las **32 variantes preespecificadas** de
`reports/autoloop/family_test_32_20261128.json`. No se añaden, quitan ni
reordenan después de ver el forward.

```text
next_open_retr35
next_open_retr25
next_open_retr30
next_open_retr30_tp30
next_open_tp30
next_open_retr30_risk080
next_open_tp25
next_open_slbuf2
next_open_minstop_025
next_open_retest16
next_open_slbuf6
next_open_sl250
next_open_mc7
next_open_mc6
next_open_maxwidth_10
next_open_risk060_tp25
next_open_timestop120
next_open_risk080
limit60
next_open_excl_1200_1400
limit30
next_open_risk070
next_open_risk060
next_open_timestop30
limit30_risk070
limit30_risk060_minstop025
next_open_timestop60
limit15
limit30_risk060
next_open_smt_off
limit30_risk060_timestop60
next_open_valid150
```

**Excluidas de la familia:**

- `original_next_open`, `live_next_open` y `live_signal_price`: son baselines,
  no candidatas.
- `next_open_maxwidth_06`: es **post-hoc** y sería la 33.ª. No entra en la
  corrección; incluirla exigiría otro pre-registro con `m=33` y otro N80. No se
  puede usar para rescatar un resultado.

### 3.2 Corrección primaria

La corrección primaria es **Bonferroni sobre `m=32`**:

```text
p_corr = min(1; 32 × p_raw)
```

- `p_raw` es el p bilateral del bootstrap por sesiones de `Δnet_1×`.
- El gate es `p_corr < 0,05`.
- Equivalentemente, `p_raw < 0,0015625`.
- El p bruto se reporta siempre, pero **no sustituye** al corregido.
- No se cambia el método bootstrap ni la semilla para “cuadrar” el resultado.

Bonferroni es conservador pero no requiere modelar la dependencia entre las 32
variantes ni ejecutar las otras 31 en forward. La familia está congelada, así
que `m=32` no es una elección posterior.

### 3.3 Diagnósticos, no gates

- **Holm-Bonferroni:** si se dispone de los 32 p forward, se reporta como
  sensibilidad. No cambia el gate Bonferroni.
- **Romano-Wolf / White Reality Check:** se reporta si se ejecuta la familia
  completa; tampoco sustituye al gate.
- **Histórico:** `retr30` tiene p bilateral 0,1396; Bonferroni histórico
  `min(1; 32 × 0,1396) = 1,0`; Romano-Wolf de familia `0,642836` (unilateral).
  Ninguno pasa. Son motivación y límites, no validación forward.

---

## 4. Muestra, potencia y ventana

### 4.1 N80 con la corrección

Con el efecto y el error estándar históricos de `retr30` (362 sesiones):

| Dato | Valor |
|---|---:|
| Efecto histórico `R − L` 1× | **+2.809,48 USD** |
| SE bootstrap histórico | **1.890,51 USD** |
| `sd_sesión = SE / √362` | **99,3629996069 USD** |
| `Δ_sesión = 2.809,48 / 362` | **7,7609944751 USD** |
| α bilateral corregido | **0,0015625** |
| `z_α` | **3,1628179656** |
| `z_β` (potencia 80 %) | **0,8416212336** |
| N80 exacto | **2.628,4398733793 sesiones** |
| Muestra objetivo | **2.629 sesiones** (`ceil`) |
| Potencia al objetivo | **≈0,8001** |
| Ops esperadas | **493,8453 ≈ 494** |
| Duración esperada | **≈10,63 años** (2.629 / 247,3) |

Fórmula:

```text
N80 = ((z_α + z_β) × sd_sesión / Δ_sesión)²
```

La potencia es una **aproximación normal basada en el efecto y el SE
históricos**. No es una garantía fuera de muestra: si el efecto forward es
menor o la varianza mayor, la potencia será menor aunque se alcancen 2.629
sesiones. El N80 de 1.286,5 del v1.0 era para α=0,05 nominal; **no sirve** para
la compuerta corregida.

### 4.2 Ventana y regla de parada

| Elemento | Regla |
|---|---|
| Inicio | primera sesión elegible desde **2026-12-01** |
| Fin | al cerrar la **2.629.ª sesión elegible** |
| Fecha de fin | no se fija por calendario; se determina por conteo |
| Duración esperada | ≈10,63 años |
| Bloques | F1–F6: **438/438/438/438/438/439** sesiones (suma 2.629) |
| Rolls | excluidos y no contados |
| Festivos | excluidos según calendario de mercado |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |
| Integridad | una sesión incompleta no cuenta y no se imputa |

La regla de fin por **conteo de sesiones elegibles**, no por fecha, evita que
un calendario con festivos o rolls distintos cambie el tamaño muestral. El
conteo se cierra una sola vez; no se añaden sesiones después de llegar a 2.629.

**Muestras prohibidas:** H1 (`2026-07-01 → 2026-10-30`), W1–W6
(`2025-01-10 → 2026-06-30`), 2024 y burn-in. No hay backfill, barras
sintéticas, ajustadas ni series distintas por brazo.

### 4.3 Solapamiento

La ventana comienza en la misma zona que otros locks forward ya
pre-registrados. **Solo un plan puede ejecutarse sobre esta muestra.** Este
v1.1 sustituye al v1.0 para la compuerta corregida; si el v1.0 se ejecutara,
el v1.1 queda `ANULA` por muestra compartida y por diseño superado. Si este
v1.1 se ejecuta, el v1.0 no es una confirmación independiente. No se recicla
la muestra.

---

## 5. Costes 1× y 2×

| Régimen | Comisión por contrato/lado | Slippage | Uso |
|---|---:|---:|---|
| **1×** | 0,62 USD | 1 tick | primario |
| **2×** | 1,24 USD | 2 ticks | robustez obligatoria |

El 2× duplica comisión y slippage, no el precio ni el tamaño. Se aplica a las
mismas señales y sesiones; no es un feed ni una muestra distinta.

---

## 6. Gates y decisión

### 6.1 Gates congelados

| Gate | Umbral | Régimen |
|---|---|---:|
| `Δnet(R − L)` | **> 0** | 1× |
| `p_raw` bilateral | **< 0,0015625** | 1× |
| `p_corr = min(1; 32 × p_raw)` | **< 0,05** | 1× |
| `Δnet(R − L)` | **> 0** | 2× |
| DD de R | **< 2.000 USD** | 1× |
| DD de R | **< 2.000 USD** | 2× |
| Sesiones evaluables | **= 2.629** | ambos |
| Datos/2× | completos y medidos | ambos |

El DD es **estrictamente menor** que 2.000: exactamente 2.000 no pasa. El p es
**bilateral**; no se cambia a unilateral después de ver el resultado. El 2× no
tiene un gate de p propio: su p se reporta como sensibilidad, no como un
segundo intento de significación.

No hay gates de PF, expectativa, win rate, bloques positivos ni número mínimo
de operaciones. Se reportan como descriptivos. El único mínimo muestral es el
conteo completo de 2.629 sesiones; si no se alcanza o falta el 2×, el estado es
`INCONCLUSO`.

### 6.2 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | 2.629 sesiones, 2× completo y todos los gates de §6.1 | habilita un nuevo pre-registro confirmatorio; **no** adopta ni toca el 8765 |
| **NO_CONFIRMADO** | `Δnet_1× > 0`, DD < 2.000 en 1×/2×, pero `p_corr ≥ 0,05` | no se adopta; queda como hipótesis no confirmada, sin alargar la muestra |
| **DESCARTA** | datos completos y `Δnet_1× ≤ 0`, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 | se retira la variante; no se rescata |
| **INCONCLUSO** | faltan sesiones, falta 2×, cobertura/integridad incompleta o p no evaluable | no se adopta; no se amplía la ventana |
| **ANULA** | H1/W1–W6/2024/burn-in, backfill, cambio de config/feed/coste, análisis múltiple, muestra compartida o cambio de la familia de 32 | se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO >
PASA_A_CONFIRMATORIO`. La falta de datos no se convierte en `DESCARTA`.

### 6.3 Parada de seguridad

Se detiene la captura si el DD de R alcanza **2.000 USD o más** en 1× o 2× con
datos completos. Es una parada de seguridad, no una mirada de eficacia: no se
declara éxito ni se cambia el tamaño muestral. No hay otras miradas
intermedias de eficacia.

---

## 7. Estadística

1. **Unidad:** sesión. `net(s)` es la suma de operaciones cerradas de esa
   sesión; **0** si no hay operación.
2. **Emparejamiento:** R y L se alinean por fecha. Si falta una sesión en un
   brazo, se reporta y no se imputa; la muestra no está completa.
3. **Bootstrap:** bloque de **20 sesiones**, **10.000 remuestreos**, semilla
   **20250102**, IC95 % por percentiles 2,5/97,5; mínimo **9.500** réplicas
   válidas. Es el mismo método de la evidencia histórica.
4. **p bruto bilateral:** `p_raw = min(1, 2 × min(P(Δ* ≤ 0), P(Δ* ≥ 0)))`,
   con la distribución bootstrap.
5. **p corregido:** `p_corr = min(1; 32 × p_raw)`. El gate es
   `p_corr < 0,05`; equivalentemente `p_raw < 0,0015625`. Se reportan ambos.
6. **Multiplicidad:** solo la familia congelada de 32 variantes
   preespecificadas. La 33.ª post-hoc (`next_open_maxwidth_06`) queda fuera; no
   se usa para rescatar. Holm/Romano-Wolf son diagnósticos, no gates.
7. **Un solo análisis final**, al cerrar la sesión 2.629. No se analiza
   eficacia antes. No se cambia la ventana, el feed, los costes ni la semilla.

---

## 8. Fase 0 — condiciones para ejecutar

Nada de esto se hace en este acto:

1. Materializar L y R en perfiles nuevos e inmutables, con el override común
   de feed, `paper`, `live=false` y `next_open`.
2. Verificar que R − L es **exactamente una clave** y que los hashes canónicos
   coinciden.
3. Extender el arnés a dos brazos y añadir un test sintético de alineación,
   costes 1×/2×, bootstrap determinista y cálculo `p_corr = 32 × p_raw`.
4. Verificar que la captura empieza en la primera sesión elegible y que no
   incluye H1, W1–W6, 2024 ni burn-in.
5. Preflight del 2×, snapshot de código/config y lock one-shot.
6. Sólo entonces se podría iniciar captura/replay. Sin fase 0,
   `can_execute=false`.

---

## 9. Integridad de este acto

- No se consultó el 8765 por HTTP.
- No se abrió ni escribió la DB del 8765.
- No se reinició, paró ni reconfiguró el 8765.
- No se tocó `profiles/live_8765`, `data/config.json` ni H1.
- No se creó ventana, perfil, captura, CSV, DB ni análisis.
- No se ejecutó forward, replay, backtest nuevo ni paper.
- No se modificó ningún lock previo. El único documento previo actualizado es
  `DECISION_RETR30_8765_20261128.md`, para reflejar este v1.1; no cambia cifras
  de producción ni autoriza nada.
- Los archivos de este pre-registro viven en `reports/autoloop/`.
- La config viva conserva SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

**Estado final:** `pre_registered_not_executed`, `can_execute=false`. No hay
autorización para ejecutar, promover ni cambiar el 8765.

---

## 10. Trazabilidad y hashes

| Elemento | Fuente / valor |
|---|---|
| Cambio 0,382 → 0,30 y una sola clave | `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` §6.2; `RETR30_FORWARD_EVIDENCE_20261128.md` |
| `next_open`, 1×/2× | Instrucción del usuario; `INFORME_FINAL...` §6.2; pre-registro v1.0 |
| 32 variantes preespecificadas | `family_test_32_20261128.json`; `RETR30_FORWARD_EVIDENCE_20261128.md` |
| p histórico 0,1396; IC95 % [−962,15; +6.526,19] | `propuestas_rentabilidad_20261126.json`, `ranking[name=next_open_retr30]` |
| N80 nominal 1.286,5 | `audit_8765_20261128/retr30_forward_evidence_20261128.json`, bloque `power` |
| N80 corregido 2.628,4398733793 | Cálculo de §4.1 con α=0,05/32; `ceil` = 2.629 |
| DD estricto < 2.000 en 1×/2× | Instrucción del usuario; evidencia histórica 1.683,42 / 1.750,84 |
| p corregido | Instrucción del usuario; Bonferroni `m=32`, fórmula de §3.2 |
| Original `C` histórica | `INFORME_FINAL...` §5 y §6; `profiles/backtest_real/config.json` con parche 150/12 |

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` |
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` |
| `reports/autoloop/family_test_32_20261128.json` | `bf3a3b34a098ff8c6897094dac3484c7dfa9848b88e7cae9a4fcaf8f134f70c3` |
| `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `d2b9312fabe61029bf6a6cfb96ea74e72804639821201b3de6a6c022fa027c86` |
| `reports/autoloop/RETR30_FORWARD_EVIDENCE_20261128.md` | `ccb068059985bd548fdc2ca446dfcfa60043681e8e9ac2829466aed6351548fc` |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` |
| `reports/autoloop/run_propuestas_rentabilidad_20261126.py` | `69713ba20261760f0b6302b10ee8adb0c02ed16c9f4bb16b06b74cce13339fe0` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` (v1.0) | `91a668b72b2aaae2528e4cc785f5d2a6f9b08ef9187981a90ece1f8c5123ef61` |
| `reports/autoloop/pre_registro_forward_retr30_20261128.lock.json` (v1.0) | `1ebcf375c560a65bd3a6368f495b32e164e5aeb0340a363dc784fc4e451b2b24` |

**No se ha inventado ningún umbral nuevo:** el 0,05 y el 2.000 son los del
diseño; `0,0015625 = 0,05/32` es la corrección solicitada; 2.629 es
`ceil(2.628,4398733793)`.

---

## 11. Límites

- El p histórico de `retr30` es **0,1396**; el IC95 % incluye cero. El forward
  es necesario; no se presenta como confirmación.
- La variante salió de 32 preespecificadas. El p histórico **no sobrevive** a
  Bonferroni (`1,0`) ni al test de familia (`0,642836`). La corrección v1.1
  congela el gate, pero no crea evidencia.
- 2.629 sesiones son **≈10,63 años**; no hay garantía de que el efecto
  histórico se mantenga. Si el efecto es menor, la potencia cae.
- La corrección Bonferroni es conservadora; Holm/Romano-Wolf podrían ser más
  potentes, pero no se usan para rebajar el gate. Cualquier cambio de método
  sería otro pre-registro.
- `next_open` es una modelización, no un fill real de bróker.
- No se ejecutó nada; sin fase 0 no existe un lock ejecutable.

---

## 12. Relación con v1.0 y otros locks

- **v1.0** (`H-FWD-RETR30-01`) queda como pre-registro histórico con compuerta
  nominal `p<0,05` y N80 1.286,5. **No se ejecuta como confirmatorio** bajo
  este diseño corregido.
- **v1.1** (este documento) sustituye solo la compuerta y el tamaño muestral
  para la corrección por 32. Mantiene una sola palanca, `next_open`, 1×/2× y la
  misma familia de 32.
- El **pre-registro sombra R/T** y el **forward causal de tres brazos** son
  diseños separados; no son confirmaciones independientes de este. Solo un plan
  puede ejecutarse sobre la misma muestra.
- **No hay adopción, promoción ni cambio del 8765** en ninguno de estos
  documentos.
