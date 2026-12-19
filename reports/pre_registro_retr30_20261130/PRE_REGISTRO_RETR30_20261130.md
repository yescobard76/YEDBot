# Pre-registro forward `retr30` — N80 nominal, `next_open` 1×/2×, OOS post-742 y no-fills

**Versión:** 1.1  
**Fecha:** 2026-11-30  
**Hipótesis:** `H-FWD-RETR30-02`  
**Lock:** `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela **solo el diseño** de un forward de `retr30`.
> **No** crea ventana, perfiles, captura, CSV, DB, replay ni análisis; **no**
> ejecuta backtest, forward ni paper; **no** consulta el 8765 por HTTP; **no**
> toca su configuración, su DB, `data/`, H1 ni la ventana de 742.
> **No** modifica ningún lock ni documento previo. No autoriza promoción ni
> LIVE. No hay commit ni push.

---

## 0. Respuesta corta

Se pre-registra una réplica forward de **una sola palanca** en la configuración
manual viva: `strategy.or_retracement_pct` de **0,382 a 0,30**, manteniendo
todo lo demás igual y usando **`next_open`**.

La muestra objetivo es **1.287 sesiones evaluables**, el `ceil` de
**1.286,5**, el N80 **nominal** solicitado. El contraste primario es
`Δnet(R − L)` a **1×**, con **p bilateral < 0,05**; el **DD de R debe ser
estrictamente < 2.000 USD** en **1× y 2×**, y el **2× debe conservar
`Δnet > 0`**. La muestra es **posterior y disjunta** de la ventana de 742:
warm-up `2029-12-03 → 2029-12-14`, inicio `2029-12-17`.

La contabilidad de **no-fills** es un gate de integridad: cada señal debe
estar identificada como fill o no-fill, con **0 imputaciones** y **0
conversiones artificiales en trades**. No se exige reproducir los 9/4 no-fills
históricos; se exige contabilidad completa.

**Corrección de ventana:** el pre-registro v1.0 (`2026-11-28`) empezaba en
`2026-12-01`, dentro de la ventana de 742 (`2026-12-01 → 2029-11-30`). Esa
muestra **no era OOS**. Esta versión usa la ventana posterior ya adoptada por
el pre-registro 2×2 y deja v1.0 como `superseded_by` **solo para ejecución**,
sin reescribirlo.

---

## 1. Pregunta, OOS e hipótesis

### 1.1 Pregunta

En una muestra forward nueva, con el mismo feed y el mismo `next_open`:

> ¿`retr30` (`or_retracement_pct=0,30`) obtiene un neto superior a la
> configuración manual viva (`L`, `or_retracement_pct=0,382`), con
> **p bilateral < 0,05**, mantiene **DD(R) < 2.000 USD** en 1× y 2×, y
> conserva `Δnet > 0` a 2×?

El contraste es **solo R − L**. La original canónica `C` se conserva como
benchmark histórico/descriptivo; **no** es un tercer brazo ni un gate.

### 1.2 Hipótesis

- **H1 (primaria, OOS):** `Δnet_1× = net(R) − net(L) > 0` y p bilateral de
  bootstrap **< 0,05**, en la muestra forward post-742.
- **H2 (riesgo):** `DD(R) < 2.000 USD` a 1× y 2×, con datos completos.
- **H3 (robustez de costes):** `Δnet_2× > 0`; el 2× no cambia la dirección.
- **H4 (integridad):** 1.287 sesiones evaluables, 2× completo y contabilidad
  de no-fills **100 % conciliada**, con 0 imputados.
- **H0:** `Δnet_1× ≤ 0`, o p ≥ 0,05, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 en
  cualquiera de los regímenes, o contabilidad de no-fills incompleta, con
  datos completos.

No se declara “ganador” por un bloque, mes, subgrupo ni cambio de parámetro.
No hay hipótesis secundaria que pueda rescatar H1.

### 1.3 Qué significa OOS aquí

La muestra forward es OOS **por construcción**: empieza después del cierre de
742 y no reutiliza H1, W1–W6, 2024, burn-in ni ninguna sesión de 742. El OOS
histórico W5–W6 (`+610,04` a 1×, `+546,58` a 2×) se reporta solo como
**referencia**: fue reutilizado en la selección, tiene 12 operaciones y **no
es un holdout limpio**. No se usa como gate de entrada ni para rescatar el
resultado forward.

El gate OOS es, por tanto, el **resultado del forward**, no una mirada
previa al histórico:

| Gate OOS | Regla |
|---|---|
| Integridad | 1.287 sesiones evaluables, posteriores a 742, sin solapamiento |
| Dirección 1× | `Δnet(R − L) > 0` |
| Significación 1× | p bilateral bootstrap `< 0,05` |
| Dirección 2× | `Δnet(R − L) > 0` |
| Riesgo | `DD(R) < 2.000` en 1× y 2× |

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
autoritativo. **No es un tercer brazo** y no se usa para el gate primario. Un
contraste forward `R − C` requeriría otro pre-registro y otro brazo; no se
improvisa aquí.

### 2.3 Lo que no es un brazo

- La config viva real con `fill_model=signal_price` **no es L**.
- `profiles/backtest_real/config.json` tal cual **no es C**; C requiere el
  parche 150/12 ya documentado.
- No se prueba `retr30 + tp30`, `retr25`, `retr35`, `tp25`, `risk080`, filtros
  horarios, cambio de contratos ni ninguna combinación.
- No se usan W1–W6, H1, 2024, burn-in ni la ventana de 742.

---

## 3. Evidencia histórica y potencia

### 3.1 Referencia in-sample

La evidencia de `retr30` sobre el ledger `next_open` es **in-sample**, no una
confirmación:

| Dato | Valor |
|---|---:|
| Señales/ops publicadas | **68** |
| Fills ejecutables | **64** |
| No-fills | **4** |
| Fill rate | **94,1 %** |
| Neto 1× | **+4.291,10 USD** |
| DD 1× | **1.683,42 USD** |
| Neto 2× | **+3.951,70 USD** |
| DD 2× | **1.750,84 USD** |
| `Δnet(R − L)` 1× | **+2.809,48 USD** |
| `Δnet(R − L)` 2× | **+2.936,96 USD** |
| OOS histórico 1× / 2× (W5–W6, 12 ops) | **+610,04 / +546,58** |
| p bilateral histórico | **0,1396** |
| IC95 % histórico | **[-962,15; +6.526,19]** |

El p histórico **no descarta** `retr30`, pero **no lo confirma**: el IC95 %
incluye cero y el OOS de 12 operaciones fue reutilizado. Por eso hace falta un
forward nuevo, no una promo anticipada.

### 3.2 N80 y tamaño objetivo

La referencia de potencia, calculada con las series diarias de 362 sesiones y
α bilateral 5 % / potencia 80 %, es:

| Dato | Valor |
|---|---:|
| Efecto histórico `R − L` 1× | **+2.809,48 USD** |
| SE bootstrap histórico | **1.890,51 USD** |
| `z_α` (5 % bilateral) | 1,959964 |
| `z_β` (80 %) | 0,841621 |
| N80 exacto | **1.286,536896** sesiones |
| N80 publicado | **1.286,5** |
| Ops esperadas al N80 | **241,7 ≈ 242** |
| Potencia al objetivo | **≈ 80,0 %** |
| MDE80 a 742 sesiones | **7.582,81 USD** > 2.809,48 |
| Potencia a 742 | **≈ 56,7 %** |

**Muestra objetivo: 1.287 sesiones evaluables**, porque una sesión es la
unidad entera y 1.287 es `ceil(1.286,5)`. El N80 de 1.286,5 se conserva como
referencia exacta; no se redondea a 1.286.

### 3.3 Advertencia de potencia y multiplicidad

- La potencia del 80 % es una **aproximación normal basada en el efecto y el
  SE históricos**; no garantiza el forward. Si el efecto real es menor, la
  potencia será menor aunque se alcancen 1.287 sesiones.
- `retr30` salió de **32 variantes preespecificadas** (33 con la post-hoc). El
  p<0,05 de este lock es **nominal**. El registro canónico de N80 da un
  presupuesto **corregido** de **2.628,44 → 2.629 sesiones** y un
  **fill-adjusted** de **1.742,07 → 1.743**.
- **Este lock usa 1.286,5 por instrucción explícita y no es el lock
  corregido.** Si se exigiera corrección familiar, 1.287 sesiones no bastan y
  haría falta el pre-registro CORR32 (2.629) u otro equivalente. El p
  corregido se reportará como diagnóstico; **no se usa para rescatar** un
  resultado nominal.

---

## 4. Ventana, OOS e independencia

| Elemento | Regla |
|---|---|
| Warm-up | **2029-12-03 → 2029-12-14**, excluido |
| Inicio objetivo | primera sesión elegible desde **2029-12-17** |
| Fin | al cerrar la **1.287.ª sesión elegible** |
| Fecha de fin | no se fija por calendario; se determina por conteo |
| Duración esperada | ≈ 5,2 años |
| Bloques | F1–F6: **214/215/214/215/214/215** (suma 1.287) |
| Rolls | excluidos y no contados |
| Festivos | excluidos según calendario |
| Integridad | sesión incompleta no cuenta y no se imputa |

La ventana empieza **después** del cierre de 742
(`2026-12-01 → 2029-11-30`). **No se usa 742**, ni su warm-up, ni sus sesiones
finales. Tampoco se usan H1 (`2026-07-01 → 2026-10-30`), W1–W6
(`2025-01-10 → 2026-06-30`), 2024 ni burn-in.

La regla de fin por **conteo de sesiones elegibles**, no por fecha, evita que
un calendario con festivos o rolls distintos cambie el tamaño muestral. El
conteo se cierra una sola vez; no se añaden sesiones después de 1.287.

### 4.1 Solapamiento y locks previos

- **v1.0 de `retr30`** (`2026-11-28`) empezaba en `2026-12-01`, solapada con
  742. Queda `superseded_by` este lock **solo para ejecución**; no se
  reescribe ni se borra.
- **2×2 de sizing + `retr30`** usa la misma muestra post-742. **Solo uno de
  los dos puede ejecutarse**: si el 2×2 consume la muestra primero, este lock
  queda `ANULA` por muestra compartida; si este lock se ejecuta primero, el
  2×2 no puede reutilizarla.
- **CORR32** usa 2.629 sesiones y un presupuesto distinto; no es
  intercambiable con este lock. Si se ejecuta CORR32 sobre la misma muestra,
  este lock queda `ANULA`; no se recicla ni se acorta para “llegar” a un
  resultado.

---

## 5. Costes 1× y 2×

| Régimen | Comisión por contrato/lado | Slippage | Uso |
|---|---:|---:|---|
| **1×** | 0,62 USD | 1 tick | primario |
| **2×** | 1,24 USD | 2 ticks | robustez obligatoria |

El 2× duplica comisión y slippage, **no el precio ni el tamaño**. Se aplica a
las mismas señales y sesiones; no es un feed ni una muestra distinta. La
política de qty es la misma por señal en 1× y 2×; no hay resizing.

No se añade MOC como palanca nueva en este lock: el modelo base es el del
pre-registro v1.0, con MOC 0, para conservar la comparabilidad con el N80
histórico. La sensibilidad MOC 1/2 de `COST-1X2X` se reporta aparte si se
solicita; no se usa como gate ni para rescatar el resultado primario.

---

## 6. Contabilidad de no-fills

### 6.1 Definición

Un **no-fill** es una señal válida que no produce entrada en `next_open` antes
de su salida/expiración. **No es una operación perdedora**, no es un cero
artificial y **no se imputa**. La señal no-fill aporta **0 P&L**; la sesión se
calcula con los fills que existan. Si no hay ningún fill, `net(s)=0` y
`no_trade=true`, pero el ID se conserva.

### 6.2 Referencia histórica

| Brazo | Señales | Fills | No-fills | Fill rate |
|---|---:|---:|---:|---:|
| **L** (manual 0,382) | 72 | 63 | 9 | **87,5 %** |
| **R** (`retr30` 0,30) | 68 | 64 | 4 | **94,1 %** |

Los no-fills históricos son **9 en L y 4 en R**. El forward no tiene que
reproducir esos conteos; la tasa puede cambiar con la muestra.

### 6.3 Reglas congeladas

- Reportar por brazo y por régimen 1×/2×: `signals`, `fills`, `no_fills`,
  `no_fill_ids`, `fill_rate` y el neto de las sesiones con fill.
- `fill_rate = fills / (fills + no_fills)`. Los no-fills **no** se convierten
  en trades, no reciben P&L y no se excluyen de la tasa.
- Cada ID de señal debe estar conciliado exactamente una vez como fill o
  no-fill. **0 huérfanos, 0 duplicados, 0 imputados.**
- `L` y `R` pueden tener conjuntos distintos de no-fills porque la señal
  cambia; no se fuerza la igualdad entre brazos.
- 1× y 2× comparten señal y qty; la contabilidad se reporta **por régimen**.
  No se exige que los IDs de no-fill coincidan entre regímenes; sí que todos
  los IDs de señal estén conciliados en cada uno.
- Un **registro incompleto** de no-fills lleva a `INCONCLUSO`; no se rellena
  ni se elimina la sesión.
- No hay un gate numérico de fill rate en este protocolo. El gate es de
  **contabilidad completa**; un fill rate bajo se reporta como riesgo de
  ejecutabilidad, no se usa para rescatar eficacia.

### 6.4 Gate de no-fills

| Gate | Umbral | Régimen |
|---|---|---:|
| Señales conciliadas como fill/no-fill | **100 %** | 1× y 2× |
| No-fills imputados o convertidos en trades | **0** | 1× y 2× |
| IDs de señal duplicados o huérfanos | **0** | 1× y 2× |
| Conteo y `fill_rate` reportados por brazo | **sí** | 1× y 2× |

---

## 7. Gates y decisión

### 7.1 Gates congelados

| Gate | Umbral | Régimen |
|---|---|---:|
| Muestra OOS post-742, disjunta | **sí** | ambos |
| Sesiones evaluables | **= 1.287** | ambos |
| Datos y 2× completos | **sí** | ambos |
| `Δnet(R − L)` | **> 0** | 1× |
| p bilateral bootstrap | **< 0,05** | 1× |
| `Δnet(R − L)` | **> 0** | 2× |
| DD de R | **< 2.000 USD** | 1× y 2× |
| Contabilidad de no-fills | **100 % / 0 imputados** | 1× y 2× |

El DD es **estrictamente menor** que 2.000: exactamente 2.000 no pasa. El p es
**bilateral**; no se cambia a unilateral después de ver el resultado. El 2× no
tiene un gate de p propio: su p se reporta como sensibilidad, no como un
segundo intento de significación.

No hay gates de PF, expectativa, win rate, bloques positivos ni número mínimo
de operaciones. Se reportan como descriptivos. El único mínimo muestral es el
conteo completo de 1.287 sesiones; si no se alcanza o falta el 2×, el estado
es `INCONCLUSO`.

### 7.2 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | 1.287 sesiones, OOS disjunto, 2× completo, no-fills conciliados y todos los gates de §7.1 | habilita un nuevo pre-registro confirmatorio; **no** adopta ni toca el 8765 |
| **NO_CONFIRMADO** | `Δnet_1× > 0`, DD < 2.000 en 1×/2×, pero p ≥ 0,05 | no se adopta; queda como hipótesis no confirmada, sin alargar la muestra |
| **DESCARTA** | datos completos y `Δnet_1× ≤ 0`, o `Δnet_2× ≤ 0`, o DD ≥ 2.000 | se retira la variante; no se rescata |
| **INCONCLUSO** | faltan sesiones, falta 2×, cobertura/integridad incompleta, contabilidad de no-fills incompleta o p no evaluable | no se adopta; no se amplía la ventana |
| **ANULA** | H1/W1–W6/2024/burn-in/742, backfill, cambio de config/feed/coste, análisis múltiple o muestra compartida | se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA_A_CONFIRMATORIO`.
La falta de datos no se convierte en `DESCARTA`.

### 7.3 Parada de seguridad

Se detiene la captura si el DD de R alcanza **2.000 USD o más** en 1× o 2× con
datos completos. Es una parada de seguridad, no una mirada de eficacia: no se
declara éxito ni se cambia el tamaño muestral. No hay otras miradas
intermedias de eficacia.

---

## 8. Estadística

1. **Unidad:** sesión. `net(s)` es la suma de operaciones cerradas de esa
   sesión; **0** si no hay operación.
2. **Emparejamiento:** R y L se alinean por fecha. Si falta una sesión en un
   brazo, se reporta y no se imputa; la muestra no está completa.
3. **Bootstrap:** bloque de **20 sesiones**, **10.000 remuestreos**, semilla
   **20250102**, IC95 % por percentiles 2,5/97,5; mínimo **9.500** réplicas
   válidas. Es el mismo método de la evidencia histórica.
4. **p bilateral:** `p = min(1, 2 × min(P(Δ* ≤ 0), P(Δ* ≥ 0)))`, con la
   distribución bootstrap; se exige **p < 0,05**.
5. **No-fills:** se reportan por brazo, sesión y régimen; no se imputan. La
   ausencia de un ID o de una sesión se documenta y no se rellena. El gate de
   no-fills es de contabilidad, no de eficacia.
6. **Un solo contraste de significación:** `R − L`. No hay p para el 2× ni
   para subgrupos. La sensibilidad Holm/Bonferroni sobre 32/33 variantes se
   reporta como diagnóstico; **no se fija aquí un umbral corregido** ni se
   usa para rescatar el resultado nominal. Si se exigiera corrección, este
   lock no basta y habría que usar 2.629 sesiones.
7. **Un solo análisis final**, al cerrar la sesión 1.287. No se analiza
   eficacia antes. No se cambia la ventana, el feed, los costes ni la semilla.

---

## 9. Fase 0 — condiciones para ejecutar

Nada de esto se hace en este acto:

1. Materializar L y R en perfiles nuevos e inmutables, con el override común
   de feed, `paper`, `live=false` y `next_open`.
2. Verificar que R − L es **exactamente una clave** y que los hashes canónicos
   coinciden.
3. Extender el arnés a dos brazos, con test sintético de alineación, costes
   1×/2×, contabilidad de no-fills (IDs, fill rate, no imputación) y bootstrap
   determinista.
4. Verificar que la captura empieza en la primera sesión elegible posterior al
   warm-up `2029-12-14`, y que no incluye 742, H1, W1–W6, 2024 ni burn-in.
5. Preflight del 2×, snapshot de código/config y lock one-shot.
6. Sólo entonces se podría iniciar captura/replay. Sin fase 0,
   `can_execute=false`.

---

## 10. Integridad de este acto

- No se consultó el 8765 por HTTP.
- No se abrió ni escribió la DB del 8765.
- No se reinició, paró ni reconfiguró el 8765.
- No se tocó `profiles/live_8765`, `data/config.json`, `data/yedbot.db`,
  `data/bars.csv` ni H1.
- No se tocó la ventana de 742 ni su warm-up.
- No se creó ventana, perfil, captura, CSV, DB ni análisis nuevo.
- No se ejecutó forward, replay, backtest nuevo ni paper.
- No se modificó ningún lock ni documento previo.
- Los únicos archivos nuevos están en
  `reports/pre_registro_retr30_20261130/`.
- La config viva conserva SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

**Estado final:** `pre_registered_not_executed`, `can_execute=false`. No hay
autorización para ejecutar, promover ni cambiar el 8765.

---

## 11. Trazabilidad

| Elemento | Fuente |
|---|---|
| Cambio 0,382 → 0,30 y una sola clave | `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` §2; `reports/retr30_descomposicion_20261129/retr30_descomposicion_20261129.md` |
| `next_open`, 1×/2× | Instrucción del usuario; pre-registro v1.0 §4; `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` |
| N80 1.286,5 y 241,7 ops | `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json`, bloque `power`; `reports/n80_canonico_20261129/n80_canonico_20261129.json` |
| 1.287 sesiones | `ceil(1.286,5)`; aritmética de muestras enteras |
| N80 corregido 2.629 / fill-adjusted 1.743 | `reports/n80_canonico_20261129/n80_canonico_20261129.md` |
| 742 termina 2029-11-30 | `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` |
| Ventana post-742 y warm-up | `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.md` §3.3 |
| DD estricto < 2.000 en 1×/2× | Instrucción del usuario; evidencia histórica 1.683,42 / 1.750,84 |
| p bilateral < 0,05 | Instrucción del usuario; método bootstrap del pre-registro v1.0 §6 |
| No-fills 9/72 y 4/68 | `reports/autoloop/fill_audit_8765_20261126.json`; pre-registro 2×2 §4.1 |
| Original `C` | `reports/valoracion_8765_actual_20261129/VALORACION_8765_ACTUAL_VS_ORIGINAL_20261129.md`; `profiles/backtest_real/config.json` + parche 150/12 |

No se ha inventado ningún umbral nuevo: N80, 1.287, DD 2.000 y p 0,05 son los
solicitados o su `ceil` aritmético. La limitación de multiplicidad está
declarada, no convertida en un gate oculto.

---

## 12. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_RETR30_20261128.md` | `91a668b72b2aaae2528e4cc785f5d2a6f9b08ef9187981a90ece1f8c5123ef61` |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` |
| `reports/n80_canonico_20261129/n80_canonico_20261129.json` | `00277bbf57bbf30e37137cb8428272be0633c5f2152e7e68c3404e0eb1fead05` |
| `reports/retr30_descomposicion_20261129/retr30_descomposicion_20261129.json` | `65390ede8a0f5b77a8af50a1e6b9888b2544b40f5c86f0b346e5462bd581f858` |
| `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f` |
| `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` | `bc233512dde5349ababe3779ca1698e3cfab186b0fbb05868a518c8a858fa44c` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/valoracion_8765_actual_20261129/valoracion_8765_actual_vs_original_20261129.json` | `1ac9a53e24ae82bd03a7e3645ac64b0ba54346c31b02f2c99ba6cd0928b1c186` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |

---

## 13. Límites

- El p histórico de `retr30` es **0,1396** y el IC95 % incluye cero; el forward
  es necesario, no una confirmación anticipada.
- La variante salió de 32 preespecificadas; el p<0,05 de este lock es
  **nominal**. La sensibilidad corregida se reporta, pero no se usa para mover
  el gate ni el N80. Con corrección familiar, 1.287 sesiones no bastan.
- 1.287 sesiones son ≈5,2 años; no hay garantía de que el efecto histórico se
  mantenga. El MDE80 a 742 era 7.582,81, superior al efecto observado.
- `next_open` es una modelización, no un fill real de bróker.
- La contabilidad de no-fills mide integridad; no garantiza que el fill rate
  forward sea 87,5 %/94,1 % ni que el edge sea ejecutable.
- El 2× es una robustez de costes, no una segunda muestra ni una segunda
  prueba independiente.
- No se ejecutó nada; sin fase 0 no existe un lock ejecutable.
