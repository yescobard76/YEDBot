# Pre-registro forward — `retr30` (`or_retracement_pct` 0,382 → 0,30)

**Versión:** 1.0  
**Fecha:** 2026-11-28  
**Hipótesis:** `H-FWD-RETR30-01`  
**Lock:** `reports/autoloop/pre_registro_forward_retr30_20261128.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela únicamente el diseño de un forward de `retr30`.
> **No** crea ventana, perfiles, captura, CSV, DB, replay ni análisis; **no**
> ejecuta backtest, forward ni paper; **no** consulta por HTTP el 8765; **no**
> toca su configuración, su DB ni H1. No autoriza promoción ni LIVE.
> No modifica el pre-registro sombra R/T ni ningún lock previo.

---

## 0. Respuesta corta

Se pre-registra una réplica forward de **una sola palanca**: cambiar
`strategy.or_retracement_pct` de **0,382 a 0,30** en la configuración manual
viva, manteniendo todo lo demás igual y usando `next_open`.

La muestra objetivo es **1.287 sesiones evaluables**, el entero inmediatamente
superior al **N80 = 1.286,5 sesiones** de la evidencia histórica. El contraste
primario es `Δnet(R − L)` a **1×**, con **p bilateral < 0,05**; el **DD debe
ser estrictamente < 2.000 USD** en **1× y 2×**. El **2×** también debe conservar
neto positivo.

Esto **no** convierte el forward en una prueba de edge hasta que se ejecute y
se analice una sola vez al final. El p histórico de `retr30` es **0,1396** y su
IC95 % incluye cero; por eso el forward es necesario, no una confirmación
anticipada.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward nueva, con el mismo feed y el mismo `next_open`:

> ¿`retr30` (`or_retracement_pct=0,30`) obtiene un neto superior a la
> configuración manual viva (`L`, `or_retracement_pct=0,382`), con
> **p bilateral < 0,05**, y mantiene el **DD < 2.000 USD** tanto a 1× como a
> 2×?

La pregunta de misión frente a la original canónica (`C`) se reporta como
**benchmark histórico/descriptivo**; no se añade como segundo gate ni se usa
para rescatar el resultado primario.

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1× = net(R) − net(L) > 0` y su p bilateral de
  bootstrap es **< 0,05**.
- **H2 (riesgo):** `DD_1× < 2.000 USD` y `DD_2× < 2.000 USD`, con datos
  completos.
- **H3 (robustez de costes):** `Δnet_2× > 0`; el 2× no cambia la dirección.
- **H0:** `Δnet_1× ≤ 0`, o p ≥ 0,05, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 en
  cualquiera de los dos regímenes, con datos completos.

No se declara “ganador” por un subgrupo, un bloque, un mes ni un cambio de
parámetro. No hay hipótesis secundaria que pueda rescatar H1.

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

`C` se conserva como **benchmark de misión** con la configuración original
5/200/150/12, TP 3R, `or_mid`/`close`, tal como está documentada en el informe
autoritativo. **No es un tercer brazo de este forward** y no se usa para el
gate primario. Si se quisiera un contraste forward `R − C`, requeriría otro
pre-registro y otro brazo; no se improvisa aquí.

### 2.3 Lo que no es un brazo

- La config viva real con `fill_model=signal_price` **no es L**.
- `profiles/backtest_real/config.json` tal cual **no es C**; C requiere el
  parche 150/12.
- No se prueba `retr30 + tp30`, `retr25`, `retr35`, `tp25`, `risk080`, filtros
  horarios, cambio de contratos ni ninguna combinación.
- No se usan W1–W6, H1, 2024 ni burn-in para este forward.

---

## 3. Muestra y potencia

### 3.1 N80 y tamaño objetivo

La referencia histórica, calculada con las series diarias de 362 sesiones y
α bilateral 5 % / potencia 80 %, es:

| Dato | Valor |
|---|---:|
| Efecto histórico `R − L` 1× | **+2.809,48 USD** |
| SE bootstrap histórico | **1.890,51 USD** |
| N80 | **1.286,5 sesiones** |
| Ops esperadas al N80 | **241,7 ≈ 242** |
| Potencia al objetivo | **≈ 80,0 %** |

**Muestra objetivo: 1.287 sesiones evaluables**, porque una sesión es la
unidad entera y 1.287 es el `ceil(1.286,5)`. El N80 de 1.286,5 se conserva
como referencia exacta; no se redondea a 1.286.

La potencia del 80 % es una **aproximación normal basada en el efecto y el SE
históricos**, no una garantía fuera de muestra. Si el efecto forward es menor,
la potencia será menor aunque se alcancen 1.287 sesiones.

### 3.2 Ventana y regla de parada

| Elemento | Regla |
|---|---|
| Inicio | primera sesión elegible desde **2026-12-01** |
| Fin | al cerrar la **1.287.ª sesión elegible** |
| Fecha de fin | no se fija por calendario; se determina por conteo |
| Duración esperada | ≈ 5,2 años |
| Bloques | F1–F6: **214/215/214/215/214/215** sesiones (suma 1.287) |
| Rolls | excluidos y no contados |
| Festivos | excluidos según calendario de mercado |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |
| Integridad | una sesión incompleta no cuenta y no se imputa |

La regla de fin por **conteo de sesiones elegibles**, no por fecha, evita que
un calendario con festivos o rolls distintos cambie el tamaño muestral. El
conteo se cierra una sola vez; no se añaden sesiones después de llegar a
1.287.

**No se usa H1** (`2026-07-01 → 2026-10-30`), **ni W1–W6**
(`2025-01-10 → 2026-06-30`), **ni 2024**, **ni burn-in**. No hay backfill,
barras sintéticas, ajustadas ni series distintas por brazo.

### 3.3 Solapamiento

La ventana comienza en la misma zona que otros locks forward ya
pre-registrados. **Sólo un plan puede ejecutarse sobre esta muestra**: este
forward no es independiente de otro plan que consuma las mismas sesiones. Si
otro lock se ejecuta primero, éste queda `ANULA` por muestra compartida; no se
reutiliza ni se recicla.

---

## 4. Costes 1× y 2×

| Régimen | Comisión por contrato/lado | Slippage | Uso |
|---|---:|---:|---|
| **1×** | 0,62 USD | 1 tick | primario |
| **2×** | 1,24 USD | 2 ticks | robustez obligatoria |

El 2× duplica comisión y slippage, no el precio ni el tamaño. Se aplica a las
mismas señales y sesiones; no es un feed ni una muestra distinta.

---

## 5. Gates y decisión

### 5.1 Gates congelados

| Gate | Umbral | Régimen |
|---|---|---:|
| `Δnet(R − L)` | **> 0** | 1× |
| p bilateral bootstrap | **< 0,05** | 1× |
| `Δnet(R − L)` | **> 0** | 2× |
| DD de R | **< 2.000 USD** | 1× |
| DD de R | **< 2.000 USD** | 2× |
| Sesiones evaluables | **= 1.287** | ambos |
| Datos/2× | completos y medidos | ambos |

El DD es **estrictamente menor** que 2.000: un DD de exactamente 2.000 no
pasa. El p es **bilateral**; no se cambia a unilateral después de ver el
resultado. El 2× no tiene un gate de p propio: su p se reporta como
sensibilidad, no como un segundo intento de significación.

No hay gates de PF, expectativa, win rate, bloques positivos ni número mínimo
de operaciones en este protocolo. Se reportan como descriptivos. El único
mínimo muestral es el conteo completo de 1.287 sesiones; si no se alcanza o
falta el 2×, el estado es `INCONCLUSO`.

### 5.2 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | 1.287 sesiones, 2× completo y todos los gates de §5.1 | habilita un nuevo pre-registro confirmatorio; **no** adopta ni toca el 8765 |
| **NO_CONFIRMADO** | `Δnet_1× > 0`, DD < 2.000 en 1×/2×, pero p ≥ 0,05 | no se adopta; queda como hipótesis no confirmada, sin alargar la muestra |
| **DESCARTA** | datos completos y `Δnet_1× ≤ 0`, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 | se retira la variante; no se rescata |
| **INCONCLUSO** | faltan sesiones, falta 2×, cobertura/integridad incompleta o p no evaluable | no se adopta; no se amplía la ventana |
| **ANULA** | H1/W1–W6/2024/burn-in, backfill, cambio de config/feed/coste, análisis múltiple o muestra compartida | se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO >
PASA_A_CONFIRMATORIO`. La falta de datos no se convierte en `DESCARTA`.

### 5.3 Parada de seguridad

Se detiene la captura si el DD de R alcanza **2.000 USD o más** en 1× o 2× con
datos completos. Es una parada de seguridad, no una mirada de eficacia: no se
declara éxito ni se cambia el tamaño muestral. No hay otras miradas
intermedias de eficacia.

---

## 6. Estadística

1. **Unidad:** sesión. `net(s)` es la suma de operaciones cerradas de esa
   sesión; **0** si no hay operación.
2. **Emparejamiento:** R y L se alinean por fecha. Si falta una sesión en un
   brazo, se reporta y no se imputa; la muestra no está completa.
3. **Bootstrap:** bloque de **20 sesiones**, **10.000 remuestreos**, semilla
   **20250102**, IC95 % por percentiles 2,5/97,5; mínimo **9.500** réplicas
   válidas. Es el mismo método de la evidencia histórica.
4. **p bilateral:** `p = min(1, 2 × min(P(Δ* ≤ 0), P(Δ* ≥ 0)))`, con la
   distribución bootstrap; se exige **p < 0,05**.
5. **Sin multiplicidad adicional dentro del protocolo:** hay un solo
   contraste primario. La variante fue seleccionada de 32 preespecificadas
   (33 con la post-hoc); el p<0,05 es **nominal** y no borra esa historia. Se
   reporta una sensibilidad Holm/Bonferroni sobre 33 como diagnóstico, pero
   **no se fija aquí un umbral corregido**: si se exigiera, el N80 de 1.286,5
   dejaría de ser suficiente y haría falta otro pre-registro. Esta es una
   limitación declarada, no un gate escondido.
6. **Un solo análisis final**, al cerrar la sesión 1.287. No se analiza
   eficacia antes. No se cambia la ventana, el feed, los costes ni la semilla.

---

## 7. Fase 0 — condiciones para ejecutar

Nada de esto se hace en este acto:

1. Materializar L y R en perfiles nuevos e inmutables, con el override común
   de feed, `paper`, `live=false` y `next_open`.
2. Verificar que R − L es **exactamente una clave** y que los hashes canónicos
   coinciden.
3. Extender el arnés a dos brazos y añadir un test sintético de alineación,
   costes 1×/2× y bootstrap determinista.
4. Verificar que la captura empieza en la primera sesión elegible y que no
   incluye H1, W1–W6, 2024 ni burn-in.
5. Preflight del 2×, snapshot de código/config y lock one-shot.
6. Sólo entonces se podría iniciar captura/replay. Sin fase 0,
   `can_execute=false`.

---

## 8. Integridad de este acto

- No se consultó el 8765 por HTTP.
- No se abrió ni escribió la DB del 8765.
- No se reinició, paró ni reconfiguró el 8765.
- No se tocó `profiles/live_8765`, `data/config.json` ni H1.
- No se creó ventana, perfil, captura, CSV, DB ni análisis.
- No se ejecutó forward, replay, backtest nuevo ni paper.
- No se modificó ningún lock ni documento previo.
- Los únicos archivos nuevos están en `reports/autoloop/`.
- La config viva conserva SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

**Estado final:** `pre_registered_not_executed`, `can_execute=false`. No hay
autorización para ejecutar, promover ni cambiar el 8765.

---

## 9. Trazabilidad

| Elemento | Fuente |
|---|---|
| Cambio 0,382 → 0,30 y una sola clave | `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` §6.2; `RETR30_FORWARD_EVIDENCE_20261128.md` |
| `next_open`, 1×/2× | Instrucción del usuario; `INFORME_FINAL...` §6.2; pre-registro base |
| N80 1.286,5 y 241,7 ops | `audit_8765_20261128/retr30_forward_evidence_20261128.json`, bloque `power`; cálculo `N80=((z_α+z_β)·sd/δ)²` |
| 1.287 sesiones | `ceil(1.286,5)`; aritmética de muestras enteras |
| DD estricto < 2.000 en 1×/2× | Instrucción del usuario; `INFORME_FINAL...` §6.2; evidencia histórica 1.683,42 / 1.750,84 |
| p bilateral < 0,05 | Instrucción del usuario; `INFORME_FINAL...` §6.2; método bootstrap de `run_propuestas_rentabilidad_20261126.py` |
| Original `C` histórica | `INFORME_FINAL...` §5 y §6; `profiles/backtest_real/config.json` con parche 150/12 |

**No se ha inventado ningún umbral nuevo**: N80, 1.287, DD 2.000 y p 0,05 son
los solicitados o su `ceil` aritmético. La limitación de multiplicidad está
declarada, no convertida en un gate oculto.

---

## 10. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` |
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` |
| `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `aa96479da34e02cc580225124c0bec3eeaf7831dfc15de17a3e22ab59f28aa6b` |
| `reports/autoloop/RETR30_FORWARD_EVIDENCE_20261128.md` | `1e392ca33fcc112cb878752230a8a57480e28ed3345045989a6bab0878aca9f9` |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` |
| `reports/autoloop/run_propuestas_rentabilidad_20261126.py` | `69713ba20261760f0b6302b10ee8adb0c02ed16c9f4bb16b06b74cce13339fe0` |

---

## 11. Límites

- El p histórico de `retr30` es **0,1396**; el IC95 % incluye cero. El forward
  es necesario; no se presenta como confirmación.
- La variante salió de 32 preespecificadas; el p<0,05 es nominal. La
  sensibilidad corregida por 33 se reporta, pero no se usa para mover el gate
  ni el N80.
- 1.287 sesiones son ≈5,2 años; no hay garantía de que el efecto histórico se
  mantenga.
- `next_open` es una modelización, no un fill real de bróker.
- No se ejecutó nada; sin fase 0 no existe un lock ejecutable.
