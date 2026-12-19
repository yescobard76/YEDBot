# Pre-registro de validación sombra — `retr30` y `tp30`

**Versión:** 1.3  
**Fecha:** 2026-11-28  
**Hipótesis:** `H-SHADOW-RETR30-TP30-01`  
**Lock:** `reports/autoloop/pre_registro_shadow_retr30_tp30_20261128.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela el diseño de una validación sombra. **No** crea
> ventana, perfiles, captura, CSV, DB, replay ni análisis; **no** ejecuta
> backtest, forward ni paper; **no** toca el 8765, su configuración, su DB ni
> H1. No autoriza LIVE ni promoción. No modifica locks ni documentos previos.

---

## 0. Resumen ejecutivo

Se validarán en sombra dos variantes de una sola palanca sobre la configuración
viva manual (`L`), con `next_open` y paper:

| Brazo | ID | Cambio exacto respecto a `L` | Papel |
|---|---|---|---|
| Viva manual con fill justo | **L** | ninguno; control | control de atribución |
| Retroceso 30 % del OR | **R** | `strategy.or_retracement_pct: 0,382 → 0,30` | candidata 1 |
| Take profit 3R | **T** | `strategy.tp_rr: 2,0 → 3,0` | candidata 2 |
| Original canónica | **C** | 5/200/150/12, TP 3R, `or_mid`/`close` | benchmark de misión |

**Pregunta primaria:** ¿`R` o `T` superan a `L` en neto, sin romper el
presupuesto de drawdown ni la calidad, en una muestra sombra prospectiva?

**Pregunta de misión:** ¿`R` o `T` superan también a la original `C`?

**Decisión que habilita este protocolo:** sólo un `PASA_A_CONFIRMATORIO`, que
no es adopción ni promoción. No se cambia el 8765 por este documento.

**Ventana:** `2026-12-01 → 2029-11-30`, 742 sesiones evaluadas. Es la misma
ventana operativa máxima del pre-registro forward de tres brazos; **no es
independiente** y no puede ejecutarse a la vez que otro plan sobre la misma
muestra.

**Muestra:** 742 sesiones para la sombra; **N80 = 1.286,5 sesiones** para
`R−L` y **1.101,7** para `T−L` (80 % de potencia, referencia publicada). La
sombra de 742 sesiones **no está potenciada**: 56,7 % para `R−L` y ≈63,3 %
para `T−L`. No se presenta como confirmación.

---

## 1. Antecedentes y por qué esta sombra

### 1.1 Evidencia histórica, sólo motivación

| Variante | Ops | Neto 1× | PF | DD 1× | OOS W5–W6 | p vs L | N80 vs L |
|---|---:|---:|---:|---:|---:|---:|---:|
| `retr30` (`next_open_retr30`) | 68 | 4.291,10 | 1,67 | 1.683,42 | +610,04 | 0,1396 | 1.286,5 sesiones |
| `tp30` (`next_open_tp30`) | 72 | 3.518,16 | 1,38 | 1.756,52 | +1,00 | 0,0998 | 1.101,7 sesiones |

- `retr30` conserva signo OOS 1× (+610,04) y 2× (+546,58), pero el OOS tiene
  12 operaciones (5G/7P) y fue reutilizado en la selección: **no es holdout
  limpio**.
- `tp30` tiene OOS +1,00 y PF 1,00: el positivo está en IS, no en OOS. No
  tiene corrida 2×.
- Las dos salen de 32 variantes preespecificadas. Cualquier p de esta sombra
  es **descriptivo**; no corrige la selección original ni convierte la
  variante en confirmada.
- El detalle y los hashes están en el informe autoritativo §6 y §12.

### 1.2 Qué no se prueba aquí

No se prueba que `retr30` o `tp30` tengan edge. Se prueba si merecen una
validación confirmatoria independiente, y se recogen fills, slippage, DD y
fallos operativos. Un resultado positivo en sombra no autoriza producción.

---

## 2. Hipótesis y estimandos

### 2.1 Hipótesis

- **H-R:** `Δnet(R − L) > 0` y `Δnet(R − C) > 0`, con DD ≤ 2.000 USD en 1× y
  2×, PF ≥ 1,10 y expectativa R > 0.
- **H-T:** `Δnet(T − L) > 0` y `Δnet(T − C) > 0`, con las mismas condiciones.
- **H0:** alguno de los deltas es ≤ 0, o falla DD/calidad/robustez, o la
  muestra es insuficiente. No se promociona “el que menos pierde”.

### 2.2 Estimandos

| Estimando | Papel | Unidad |
|---|---|---|
| `Δnet(R − L)` | **decisión de atribución** (palanca aislada) | sesión pareada |
| `Δnet(T − L)` | **decisión de atribución** | sesión pareada |
| `Δnet(R − C)` | **misión vs original**, descriptivo | sesión pareada |
| `Δnet(T − C)` | **misión vs original**, descriptivo | sesión pareada |

`Δnet(X − Y) = Σ_s [net_X(s) − net_Y(s)]`, con `net=0` si no hay operación.
El contraste de decisión es contra `L`; contra `C` se reporta para responder a
la misión, pero no rescata un fallo contra `L`.

### 2.3 Multiplicidad y p-valores

- Familia de decisión: `R−L` y `T−L`; Holm si se reportan p.
- Familia de misión: `R−C` y `T−C`; **descriptiva**, sin alfa confirmatorio.
- **Ningún p-valor es gate de promoción.** La selección previa de 32 variantes
  impide tratar estos p como confirmatorios. El IC95 % se reporta para
  dimensionar la incertidumbre, no para “pasar” por significación.
- Sin miradas intermedias de eficacia; sólo futilidad y seguridad.

---

## 3. Brazos y configuración congelada

### 3.1 Tabla de configuración

| Campo | C | L | R | T |
|---|---:|---:|---:|---:|
| `risk.max_contracts` | 5 | 8 | 8 | 8 |
| `risk.max_sl_ticks` | 200 | 300 | 300 | 300 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 | 1,0 | 1,0 |
| `risk.max_trades_per_day` | 3 | 3 | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 | 1 | 1 |
| `risk.min_stop_or_ratio` | 0,0 | 0,0 | 0,0 | 0,0 |
| `strategy.setup_validity_minutes` | 150 | 210 | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 12 | 24 | 24 | 24 |
| `strategy.tp_rr` | 3,0 | 2,0 | 2,0 | **3,0** |
| `strategy.entry_reference` | `or_mid` | `or_retracement` | `or_retracement` | `or_retracement` |
| `strategy.entry_trigger` | `close` | `touch` | `touch` | `touch` |
| `strategy.or_retracement_pct` | no usado | 0,382 | **0,30** | 0,382 |
| `execution.fill_model` | `next_open` | `next_open` | `next_open` | `next_open` |
| `mode` | `paper` | `paper` | `paper` | `paper` |
| `live.live_enabled` | `false` | `false` | `false` | `false` |

### 3.2 Diff exacto

- **C vs L:** 7 claves (contratos, SL, setup, retest, TP, entrada y trigger).
- **R vs L:** **1 clave**: `strategy.or_retracement_pct 0,382 → 0,30`.
- **T vs L:** **1 clave**: `strategy.tp_rr 2,0 → 3,0`.
- **R vs T:** dos claves; no se comparan como si fueran la misma palanca.
- **No se prueba** `retr30 + tp30`, `retr25`, `retr35`, `tp25`, `risk080`,
  filtros horarios, cambio de contratos, cambio de riesgo ni ninguna otra
  combinación. Buscar parámetros después de ver la sombra es `ANULA`.

### 3.3 Lo que no es un brazo

- La config viva real con `fill_model=signal_price` **no es L**. L es el clon
  con `next_open`.
- `profiles/backtest_real/config.json` tal cual no es C: C requiere el parche
  150/12.
- No se usan datos de H1, W1–W6, 2024 ni burn-in para esta sombra.

---

## 4. Perfiles, feed y captura

### 4.1 Perfiles previstos (no materializados)

| Brazo | Perfil previsto | Fuente | Cambio |
|---|---|---|---|
| C | `profiles/shadow_c_original_5_200_150_12/config.json` | `profiles/backtest_real/config.json` | 150/12; feed común; paper |
| L | `profiles/shadow_l_live_8_300_210_24_next_open/config.json` | `profiles/live_8765/config.json` | sólo `fill_model=next_open`; feed común; paper |
| R | `profiles/shadow_r_retr30_8_300_210_24_next_open/config.json` | L | `or_retracement_pct=0.30` |
| T | `profiles/shadow_t_tp30_8_300_210_24_next_open/config.json` | L | `tp_rr=3.0` |

No se crea ninguno en este acto. La fase 0 debe materializarlos y verificar el
diff exacto; si falla, `can_execute=false`.

### 4.2 Feed común

```text
mode=paper
live.live_enabled=false
live.broker=none
execution.fill_model=next_open
execution.tick_size=0.25
execution.tick_value=0.50
execution.point_value=2.0
execution.slippage_ticks=1
execution.commission_per_contract_side=0.62
execution.max_slippage_ticks=4
feed.provider=csv
feed.csv_path=data/forward/<WINDOW_ID>/bars_forward.csv
feed.series_mode=raw
feed.exclude_roll_sessions=true
feed.loop_sessions=false
feed.replay_speed=1.0
feed.start_date=""
feed.latency_ms=0
```

Los cuatro brazos comparten feed, timestamps, contratos, rolls, comisiones y
slippage. No se permite un CSV distinto por brazo.

### 4.3 Ventana y muestras prohibidas

| Elemento | Valor |
|---|---|
| Ventana | `2026-12-01 → 2029-11-30` |
| Sesiones de calendario | 754 |
| Rolls excluidos | 12 |
| Sesiones evaluadas | 742 |
| Bloques | F1–F6, 122/125/123/125/122/125 sesiones |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |

Prohibidas: **W1–W6** (`2025-01-10 → 2026-06-30`, in-sample), **H1**
(`2026-07-01 → 2026-10-30`, sellado), **2024** y cualquier barra sintética,
ajustada o backfilled.

---

## 5. Tamaño muestral y potencia

### 5.1 N80 de referencia

Calculado con las series diarias ya persistidas (362 sesiones W1–W6, cero si
no hay operación), no con una simulación nueva:

| Contraste | Δ histórico | N80 | Años aprox. | Ops esperadas al N80 |
|---|---:|---:|---:|---:|
| `R − L` | +2.809,48 | **1.286,5 sesiones** | 5,2 | 241,7 ≈ 242 |
| `T − L` | +2.036,54 | **1.101,7 sesiones** | 4,5 | 219,1 ≈ 219 |

El N80 se calcula con **α bilateral 5 %** y 80 % de potencia (aproximación
normal), la misma convención publicada para `retr30`. Es una referencia de
tamaño, **no un alfa confirmatorio**: los p de la sombra son descriptivos y
ningún p es gate de promoción.

**Tamaño de la sombra:** **742 sesiones**, el máximo operativo de la ventana.
No alcanza el N80 de ninguna de las dos. Potencia aproximada a 742:

| Contraste | Potencia a 742 | Lectura |
|---|---:|---|
| `R − L` | **56,7 %** | insuficiente para confirmar |
| `T − L` | **≈63,3 %** | insuficiente para confirmar |

Al ritmo histórico, 742 sesiones equivalen a **≈139,4 operaciones de `R`** y **≈147,6 de `T`**; el mínimo de 60 es un suelo de validez, no de potencia.

La sombra **no se amplía para cazar potencia**. Si un candidato pasa los gates,
el siguiente paso es un **nuevo pre-registro confirmatorio** con muestra
independiente y N80; no se alarga esta ventana ni se reutiliza.

### 5.2 Mínimos evaluables

- ≥ 720 de 742 sesiones evaluadas.
- ≥ 60 operaciones cerradas por brazo.
- ≥ 5/6 bloques con ≥ 6 operaciones por brazo.
- ≥ 5 cortos por brazo; si no, `INCONCLUSO_SHORT`.
- ≥ 12/36 meses con operaciones; máximo 4 meses consecutivos sin operaciones.
- Sin huecos > 5 sesiones ni cobertura mensual < 80 %.

Si no se cumplen, el resultado es `INCONCLUSO`; no se rellena con backfill ni
se mezclan muestras.

### 5.3 Aritmética de mínimos y calendario

Calendario sombra `2026-12-01 → 2029-11-30`, calculado por lectura de fechas y
festivos de mercado, sin captura ni ejecución:

| Elemento | Cálculo | Resultado |
|---|---|---:|
| Días hábiles del rango | 784 | 784 |
| Festivos de mercado | 30 (incluye Good Friday) | 30 |
| Sesiones de calendario | 784 − 30 | **754** |
| Rolls excluidos | protocolo | 12 |
| Sesiones evaluadas | 754 − 12 | **742** |
| Cobertura mínima | 720 / 742 | **97,04 %** |
| Ops mínimas | 60 / 742 | **8,09 %** |
| Bloques mínimos | 4 / 6 | **66,67 %** |
| Cortos mínimos | 5 | **0,67 % de 742** |
| Meses mínimos | 12 / 36 | **33,33 %** |

Histórico persistido W1–W6 (362 sesiones), usado sólo para comprobar que los
umbrales son alcanzables:

| Brazo | Ops | Tasa ops/sesión | Ops esperadas a 742 | Meses con ops | Cortos | Ops por bloque | Bloques ≥6 |
|---|---:|---:|---:|---:|---:|---|---:|
| `R` | 68 | 18,78 % | **139,4** | 16/18 | 32 | 20/6/18/12/5/7 | 5/6 |
| `T` | 72 | 19,89 % | **147,6** | 17/18 | 30 | 19/8/18/10/5/12 | 5/6 |

- Las 60 ops son el **43,1 %** de las 139,4 esperadas de `R` y el **40,7 %** de
  las 147,6 de `T`: el umbral es alcanzable y no se confunde con potencia.
- 5 cortos frente a 32/30 históricos; 12 meses frente a 16/17 de 18 históricos.
- 4/6 bloques frente a 5/6 históricos; el umbral no exige que todos los
  bloques sean positivos, pero sí que 4 tengan ≥6 ops.
- **Alcanzable no significa garantizado.** Si la sombra no alcanza 720
  sesiones, 60 ops o los mínimos de bloques/cortos/meses, el resultado es
  `INCONCLUSO`; no se rellena ni se amplía la ventana.

---

## 6. Cortes, miradas y reglas de parada

### 6.1 Calendario de miradas

| Mirada | Sesiones | Qué se permite |
|---|---:|---|
| M1 | 120 | integridad, operación y daño; **sin eficacia** |
| M2 | 362 | futilidad pre-registrada; **sin eficacia** |
| Final | 742 | análisis único de eficacia y decisión |

No hay miradas de eficacia intermedias. Un análisis de eficacia antes del
final es `ANULA`.

### 6.2 Parada global inmediata

Se detiene toda la sombra si ocurre cualquiera:

- se lee o ejecuta H1, W1–W6, 2024 o burn-in;
- hay backfill, barras sintéticas/ajustadas o feed distinto por brazo;
- cambia un perfil, hash de código, feed, coste o lock después de T0;
- hay más de un análisis final o se busca un parámetro;
- el 8765, su DB o su config se tocan desde la sombra;
- un brazo no tiene `mode=paper`, `live=false` o `fill_model=next_open`.

Resultado: `ANULA`; no se rescata.

### 6.3 Corte M1 — 120 sesiones

Sólo daño operativo, no eficacia:

- **DD acumulado > 2.000 USD** en 1× o 2× **con datos completos**: `STOP_DD` y candidato `DESCARTA`.
- **Neto acumulado ≤ −1.500 USD** con ≥5 operaciones y datos completos: `STOP_FUTILIDAD` y candidato `DESCARTA`.
- **< 5 operaciones o 2× no medido:** `INCONCLUSO`; no se descarta por un gate no evaluable.
- **Cobertura o integridad de datos incompleta:** `INCONCLUSO`; un breach de protocolo (H1, backfill, cambio de config o feed) es `ANULA`.

No se declara ganador en M1.

### 6.4 Corte M2 — 362 sesiones

Por candidato, contra `L`:

- `Δnet ≤ −1.000 USD` **con datos completos**: `STOP_FUTILIDAD` y `DESCARTA`.
- `DD > 2.000 USD` en 1× o 2× **con datos completos**: `STOP_DD` y `DESCARTA`.
- `PF < 1,00` o `expectativa R ≤ 0` **con datos completos**: `STOP_CALIDAD` y `DESCARTA`.
- **< 30 operaciones o 2× no medido:** **propuesta pendiente de decisión del usuario (introducida en v1.2)**; no se aplica como gate congelado. La falta de 2× o de muestra final sigue siendo `INCONCLUSO`; no se usa para `DESCARTA` ni para PASS.
- `Δnet > 0` pero IC95 % ancho: **no se para**; se llega a 742. No hay parada
  por éxito.
- `Δnet > 0` y gates de DD/calidad vivos: continúa a 742.

La parada por futilidad no se compensa con un subgrupo, un bloque ni un
cambio de parámetro.

---

## 7. Endpoints y gates finales

### 7.1 Endpoints

- Neto USD, PF, expectativa R, win rate, fees, ops, DD USD, RDD, peor racha.
- `drop-best-3`, concentración del mejor trade, participación de cortos.
- Resultados por bloque F1–F6 y por mes.
- 1× primario; 2× obligatorio para DD y calidad de **ambos** candidatos.
  `tp30` no tiene 2× histórico: debe medirse en la sombra, no inventarse.

### 7.2 Gates obligatorios (por candidato)

| Gate | Umbral |
|---|---|
| Neto vs `L` | `Δnet > 0` |
| Neto vs `C` | `Δnet > 0` |
| DD 1× | `≤ 2.000 USD` |
| DD 2× | `≤ 2.000 USD` |
| PF 1× | `≥ 1,10` |
| Expectativa R | `> 0` |
| PF 2× / neto 2× | `≥ 1,10` / `> 0` |
| `drop-best-3` | `> 0` |
| Mejor trade sobre bruto | `≤ 50 %` |
| Operaciones | `≥ 60` |
| Bloques positivos | `≥ 4/6` (informativo, no rescata DD) |
| Cortos | `≥ 5`; si no, `INCONCLUSO_SHORT` |

El gate de DD no se rebaja después de ver los resultados. Si un candidato
incumple DD **con datos completos**, es `DESCARTA` aunque tenga el mejor neto;
si falta 2×, muestra o cobertura, es `INCONCLUSO`.

### 7.3 Decisión final

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | integridad + muestra + todos los gates + 2× medido | habilita **nuevo pre-registro confirmatorio**; no toca el 8765 |
| **DESCARTA** | `Δnet vs L ≤ 0`, o `Δnet vs C ≤ 0`, o DD/calidad/robustez fallan | se elimina la variante; no se promociona |
| **INCONCLUSO** | faltan mínimos, falta 2×, integridad/cobertura incompleta, o el resultado no es evaluable | no se promociona; **no se amplía** la ventana |
| **ANULA** | breach de protocolo: H1/backfill/cambio de config/análisis múltiple | se detiene y documenta; no se rescata |

**Precedencia de estados:** `ANULA` > `INCONCLUSO` > `DESCARTA` >
`PASA_A_CONFIRMATORIO`. Si falta 2×, muestra o cobertura/integridad, el estado
es `INCONCLUSO` y no se emite `DESCARTA` por un gate no evaluable. `DESCARTA`
sólo se emite con datos completos y un fallo; `PASA` sólo con datos completos.

- **Falta de 2×, muestra o integridad/cobertura: `INCONCLUSO`**, nunca
  `DESCARTA`.
- **PASS no es adopción.** No cambia `profiles/live_8765`, no arranca el 8765,
  no autoriza broker ni LIVE.
- Si `R` y `T` pasan, no hay ganador automático: se reportan ambos y decide un
  memo posterior. Orden descriptivo: más neto, luego menos DD, luego más RDD.
- Si uno pasa y el otro falla, sólo el que pasa es elegible para confirmación.
- Si ambos fallan, se mantiene la config actual; no se cambia nada por esta
  sombra.

---

## 8. Análisis estadístico

1. **Unidad:** sesión; `net(s)` suma de operaciones cerradas; 0 si no hay
   operación; series alineadas por fecha.
2. **Emparejamiento:** borrado pareado si falta una sesión en un brazo; se
   reporta. No se imputa.
3. **Bootstrap:** 10.000 remuestreos de sesiones completas, semilla
   `20261201`, IC95 % percentil 2,5/97,5; mínimo 9.500 réplicas válidas.
4. **p:** unilateral en la dirección histórica, sólo descriptivo; sin alfa
   confirmatorio por la selección previa de 32 variantes.
5. **Multiplicidad:** Holm en `R−L`/`T−L` si se reporta p; `R−C`/`T−C`
   descriptivo. No se usa un p para rescatar un gate fallido.
6. **Sin subgrupos de rescate, sin cambiar la ventana, sin imputar, sin
   analizar H1.**
7. **Determinismo:** replay del 10 % dos veces; mismos `signal_id` y
   operaciones; si no, `ANULA`.

---

## 9. Limitaciones

- La sombra de 742 sesiones no alcanza el N80 de 1.286,5 (`R−L`) ni 1.101,7
  (`T−L`). Un IC que incluye cero es lo esperado y **no prueba ausencia de
  edge**.
- `retr30` y `tp30` fueron seleccionadas de 32 variantes; los p de la sombra
  no son confirmatorios.
- No hay fills reales de bróker: `next_open` modelado no reproduce latencia ni
  slippage real.
- Una sola ventana y un solo régimen; no cubre otras crisis ni garantiza
  estacionariedad.
- La ventana se solapa con otros locks; sólo uno puede ejecutarse sobre esta
  muestra. Este plan no es una confirmación independiente.
- El arnés actual es de dos brazos; ejecutar cuatro requiere fase 0. Sin ella,
  `can_execute=false`.
- H1 no se usa. No se ha ejecutado nada en este acto.

---

## 10. Fase 0: condiciones para que exista un lock ejecutable

Nada de esto se hace aquí:

1. Verificar que no hay forward vivo en 8775/8776/8778 ni colisión de puertos.
2. Extender el arnés a **cuatro brazos** (paths, capture, autorun,
   init_window, panel) y tests sintéticos.
3. Materializar C, L, R y T con el override común; verificar diffs 7/1/1 y
   hashes canónicos.
4. Construir la captura prospectiva y el CSV; verificar 742 sesiones, 12
   rolls, tres símbolos alineados y ORB completo.
5. Verificar que H1, W1–W6, 2024 y burn-in están fuera.
6. Preflight de 2× y de los cuatro perfiles; snapshot de código/config.
7. Lock one-shot y runner que rechace muestras prohibidas.
8. Sólo entonces se podría iniciar captura/replay. Sin captura no hay sombra.

Si falta cualquiera de 1–7, el estado sigue `can_execute=false`.

---

## 11. Integridad de este acto

- No se abrió la DB del 8765 ni se escribió en ella.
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

## 12. Fuentes

- `reports/autoloop/improvement_proposals_20261126_1x.json` — series y
  agregados de `retr30` y `tp30` (SHA-256
  `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247`).
- `reports/autoloop/propuestas_rentabilidad_20261126.json` — ranking,
  bootstrap, MDE y N80 (SHA-256
  `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7`).
- `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` §6 y
  §12 — lectura de `retr30`, `tp30`, N80 y límites.
- `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` — ventana,
  gates de DD, calidad y reglas de decisión; se cita, no se edita.
- `profiles/live_8765/config.json` — fuente de L, R y T; sólo lectura.
- `profiles/backtest_real/config.json` — fuente de C con parche 150/12; sólo
  lectura.

---

## 13. Trazabilidad de v1.2 y decisión pendiente

La v1.2 no introdujo nuevas cifras de N80, potencia, ops o ventana; esas
cifras ya estaban en el informe autoritativo y en el pre-registro base. La
v1.3 sólo añade esta trazabilidad y la marca de decisión pendiente; no cambia
ningún gate numérico existente.

| Cambio v1.2 | Trazabilidad |
|---|---|
| Precedencia `ANULA > INCONCLUSO > DESCARTA > PASA_A_CONFIRMATORIO` | Instrucción del usuario de este turno; aclara la precedencia de los gates ya existentes. No es una cifra nueva. |
| Falta de 2×, muestra o integridad → `INCONCLUSO` | Instrucción del usuario de este turno; ya estaba en v1.1 como regla de no descartar gates no evaluables. |
| `PASS` sólo habilita confirmatorio y no toca el 8765 | `PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` §11 y decisión ya congelada en v1.1; no es una cifra nueva. |
| Calendario 754 / 742 y mínimos 720, 60, 4/6, 5, 12/36 | `PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` §5.4 y §6.1; aritmética recalculada en este turno desde el calendario real. |
| `< 30 operaciones` en M2 | **DECISIÓN PENDIENTE DEL USUARIO.** Introducida en v1.2, no consta en el informe autoritativo ni en el pre-registro base; no es aritmética. No se aplica como gate congelado ni se usa para PASS/DESCARTA. |
| `< 5 operaciones` en M1 | Umbral preexistente de v1.1, no introducido en v1.2; no consta en el informe autoritativo. Se conserva como decisión de protocolo anterior, no como cifra nueva de v1.2. |

**Decisión pendiente:** confirmar o retirar el umbral `<30 ops` de M2. Hasta
que el usuario decida, no forma parte del PASS/DESCARTA congelado; la falta
de muestra final sigue resolviéndose como `INCONCLUSO` por el mínimo de 60
operaciones. No se ejecuta ninguna sombra para resolver esta decisión.
