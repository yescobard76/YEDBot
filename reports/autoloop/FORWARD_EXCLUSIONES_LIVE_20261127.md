# Pre-registro mínimo — forward de exclusiones sobre la viva 8/300

**Versión:** 1.1  
**Fecha:** 2026-11-27  
**Hipótesis:** `H-FWD-EXCLUSIONES-LIVE-20261127`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Base:** viva `8/300/210/24`, TP 2, `or_retracement`/`touch`, `next_open`, coste 1× primario y 2× sensibilidad.  
**Muestra:** W1–W6, 362 sesiones (2025-01-10 → 2026-06-30). H1 no se lee.  
**Exactitud:** T1 1× tiene SD muestral exacta; T2 1× y los dos regímenes 2× son **provisionales**.

> Este documento solo congela el dimensionamiento y el protocolo mínimo. No crea
> ventana, captura, perfiles, CSV, DB, replay, paper ni forward; no ejecuta
> backtests; no arranca, para, reinicia ni reconfigura el 8765; no modifica su
> configuración ni su DB; no lee H1.

---

## 1. Qué se contrasta

El informe de ejecutabilidad concluye que `signal_price` es el techo contable
del 8765 y que la comparación ejecutable debe usar `next_open`. Sobre esa base
viva, las dos exclusiones tienen un contraste histórico pareado:

| Brazo | Cambio único frente a C | Ops | Neto 1× | Δ 1× | p bootstrap |
|---|---|---:|---:|---:|---:|
| **C** | viva sin exclusión | 72 | 1.481,62 | — | — |
| **T1** | `entry_exclusion_start="12:00"`, `entry_exclusion_end="14:00"` | 40 | 942,72 | **−538,90** | 0,6870 |
| **T2** | `entry_exclusion_start="11:30"`, `entry_exclusion_end="12:30"` | 44 | 2.862,74 | **+1.381,12** | 0,4268 |

**T2 es la hipótesis primaria** porque es la única ventana con Δ positivo sobre
la viva. **T1 es control negativo**: su Δ histórico es negativo y no se
promociona aunque el forward salga positivo. La elección de T2 es post-hoc
sobre W1–W6; el forward solo puede confirmar esa hipótesis, no una familia de
ventanas.

No se suman T1 y T2: se solapan en 12:00–12:30 y no se ejecutan conjuntamente.
El 8765 no es un brazo: su `signal_price` no se usa para el dimensionamiento.

---

## 2. MDE, sesiones y operaciones

### 2.1 Método y trazabilidad

- **Unidad:** sesión completa; `Δ(s)=net_T(s)−net_C(s)`, con 0 si no hay
  operación. La serie es pareada por sesión.
- **α:** 0,05 bilateral. **Potencia:** 80 % y 90 %.
  `z0,975=1,959964`, `z0,80=0,841621`, `z0,90=1,281552`.
- **Fórmula:** `N = ((z0,975 + z_power) · σ_d / |Δ_medio|)^2`, con
  `Δ_medio=Δ_total/362`. Equivale a `N = 362 · (MDE_power/Δ_total)^2`.
- **MDE a 742:** `MDE_N = (z0,975 + z_power) · σ_d · sqrt(N)`.
- **Operaciones:** tasa observada del brazo (T1 40/362, T2 44/362, C 72/362)
  por N, redondeada hacia arriba. Es una estimación de trabajo.
- **Años:** N/247,3 sesiones por año.
- **No se reejecuta ningún backtest**: solo se leen artefactos persistidos.
- **σ_d exacta** solo para T1 1×. Para el resto, la σ se obtiene de la mayor
  SE implicada por el IC95 % y el p bilateral bootstrap; la fórmula reproduce
  el N, pero la procedencia queda marcada como provisional.

Los valores de `z0,975+z0,80=2,801585` y `z0,975+z0,90=3,241516` son los usados
en todas las filas.

### 2.2 Exactitud de las series

| Serie | Estado | Fuente / motivo |
|---|---|---|
| **T1 1×** | **EXACTA** | 40 trades de `next_open_excl_1200_1400` y 72 del control en `improvement_proposals_20261126.json`; SD muestral de 362 deltas pareados. |
| **T2 1×** | **PROVISIONAL** | No hay ledger de sus 44 trades. La reconstrucción “base menos entradas 11:30–12:30” da 44 ops y **2.844,98 USD**, no los **2.862,74** reportados (diferencia −17,76). No es la misma serie. |
| **T1 2×** | **PROVISIONAL** | No hay ledger live 2× persistido; solo agregado e IC bootstrap. |
| **T2 2×** | **PROVISIONAL** | No hay ledger live 2× persistido; solo agregado e IC bootstrap. |

**Intento de reconstrucción T2.** Del base live de 72 operaciones, 28 entradas
caen en `[11:30,12:30)` y suman −1.363,36; las 44 restantes suman 2.844,98.
El brazo T2 reportado suma 2.862,74. La diferencia de 17,76 demuestra que T2
no es simplemente “base menos ventana”: la exclusión cambia la secuencia y/o
algún fill. Por eso no se usa como SD exacta.

**Intento de reconstrucción T1.** Del base, 32 entradas caen en `[12:00,14:00)`
y suman 653,14; las 40 restantes suman 828,48, frente a los 942,72 de T1. La
diferencia es −114,24. Aquí sí existe el ledger exacto de T1, así que se usa
ese ledger y no la reconstrucción.

**Qué falta para hacer exactas las provisionales:**

- T2 1×: ledger de sus **44 operaciones** (`entry_ts`, `exit_ts`, `qty`,
  `pnl`, `fees`) del mismo run `next_open` y mismo calendario.
- T1/T2 2×: ledger de las **40/44 operaciones** a coste 2× (comisión 1,24/lado,
  slippage 2 ticks). No se deduce del 1×: el mayor slippage puede cambiar el
  fill y la secuencia.
- Una serie diaria T2−C publicada también bastaría; el agregado y el bootstrap
  actuales no bastan.

**Referencia manual, no mezclada.** Los dumps `_delta_x2_excl_*` son exactos
para la **manual 10/300 x2**, pero no se trasplantan a la viva. El lock
`reports/autoloop/FORWARD_EXCLUSIONES_X2_20261126.md` conserva sus N (T1 2.710, T2 4.329)
para esa base; no se modifican.

### 2.3 Régimen primario 1×

| Brazo | Estado | Papel | Δ 1× | σ/día | N80 | N90 | Años 80/90 | Ops T/C 80 | Ops T/C 90 | MDE80 a 742 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **T2** 11:30–12:30 | **provisional** | hipótesis primaria, **no operativa** | **+1.381,12** | 92,359768 | **4.600** | **6.158** | 18,6 / **24,9** | 560 / 915 | **749 / 1.225** | **7.048,37** |
| **T1** 12:00–14:00 | **exacta** | control negativo | −538,90 | 81,360994 | 23.445 | 31.386 | 94,8 / 126,9 | 2.591 / 4.663 | 3.469 / 6.243 | 6.209,01 |

**Cifra vinculante exacta:** T1 1×, N90 **31.386 sesiones**, **3.469 T1 /
6.243 C**, MDE80 a 742 **6.209,01 USD**. Es exacta pero **negativa**: no es un
objetivo de éxito ni una mejora de la viva.

**T2:** 6.158 sesiones y 749/1.225 operaciones son una **estimación
provisional**, no un objetivo operativo. No se autoriza ninguna captura con
esas cifras.

### 2.4 Sensibilidad 2×

| Brazo | Estado | Δ 2× | σ/día | N80 | N90 | Años 80/90 | Ops T/C 80 | Ops T/C 90 | MDE80 a 742 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **T2** 11:30–12:30 | provisional | +1.577,24 | 92,966753 | 3.574 | 4.784 | 14,5 / 19,3 | 435 / 711 | 582 / 952 | 7.094,69 |
| **T1** 12:00–14:00 | provisional | −284,30 | 68,987552 | 60.564 | 81.078 | 244,9 / 327,9 | 6.693 / 12.046 | 8.959 / 16.126 | 5.264,74 |

El régimen 2× ya tiene un DD de base de **2.284,92 USD**, por encima del límite
de 2.000; se reporta solo como sensibilidad. Sus N no son objetivos operativos.

### 2.5 La ventana corta de 742 no alcanza

Para T2 1×, el MDE80 a 742 es **7.048,37 USD**, muy superior al Δ observado de
**1.381,12**. Para T1 1× es **6.209,01**, también superior a su |Δ| de 538,90.
Por tanto, 742 sesiones no confirman ninguna de las dos exclusiones; solo
pueden estimar o certificar riesgo.

---

## 3. Protocolo mínimo

### 3.1 Diseño

- **C:** viva `8/300/210/24`, sin exclusión, con `next_open`.
- **T2:** C + exclusión de **entradas nuevas** entre 11:30 y 12:30 ET. No
  cierra posiciones abiertas ni cambia salidas.
- **T1:** mismo ejercicio con exclusión 12:00–14:00, solo como control
  negativo separado; nunca se promociona.
- **Único cambio** entre C y T2: los dos campos de exclusión. Feed, sizing,
  stops, TP, entrada, sesión y cierre idénticos.
- **Coste primario:** 1× (0,62/lado, 1 tick). **Sensibilidad:** 2× (1,24/lado,
  2 ticks).
- `next_open` en C y T2; no se usa `signal_price`.

### 3.2 Endpoint y decisión

- **E1 (primario):** `net(T2) − net(C)` por sesión, 1×.
- **PASS:** Δ > 0 y límite inferior del IC95 % > 0, con bootstrap pareado de
  10.000 remuestras, bloque 20, semilla `20261201`, y el N90 **exacto** que se
  recalcule cuando exista el ledger T2.
- **Co-criterios:** Δ expectancy en R > 0; 2× con el mismo signo; DD exacto y
  2× ≤ 2.000; PF ≥ 1,10; `drop-best-3 > 0`; top-trade-share ≤ 50 %; Δ > 0 en
  ≥ 4/6 bloques.
- **T1:** se reporta aparte; un T1 positivo no rescata T2 ni se adopta.
- Sin análisis intermedio, sin subgrupos, sin búsqueda de parámetros y sin
  cambiar la semilla o la ventana.

### 3.3 Muestra

- **Objetivo operativo:** **ninguno** mientras T2 siga provisional.
- **Estimación T2:** 6.158 sesiones evaluadas (90 %) y 749 T2 / 1.225 C; es
  solo dimensionamiento provisional. A 80 %: 4.600 sesiones, 560 T2 y 915 C.
- **Cifra exacta disponible:** T1 1× N90 31.386 sesiones, 3.469/6.243; negativa.
- Captura prospectiva append-only, una sesión por archivo, manifiesto con hash.
- **Prohibido:** W1–W6 como confirmación, H1 (`2026-07-01 → 2026-10-30`) y
  cualquier backfill o barra sintética.

---

## 4. Estado de ejecución y recomendación

- `status = pre_registered_not_executed`.
- `can_execute = false`.
- No existe captura, CSV forward, perfil forward, ventana datada ni runner.
- **T1 1× es exacto y negativo:** no mejora la viva; no se ejecuta como
  forward de rentabilidad.
- **T2 1× es positivo en el punto, pero su SD es provisional.** Los 6.158
  sesiones (~24,9 años) y 749/1.225 operaciones son una estimación, no un
  objetivo operativo.
- Aun si se aceptara la estimación provisional, 742 sesiones no alcanzan
  (MDE80 7.048 > Δ 1.381). Si se recupera el ledger T2 y el N exacto cambia,
  se actualizará el lock; no se conserva la cifra anterior por inercia.
- **Recomendación actual: NO LANZAR el forward.** T1 se descarta; T2 queda como
  hipótesis pre-registrada y no operativa hasta tener su ledger exacto.
- Un PASS solo habilita un memo de decisión: no autoriza LIVE, no cambia el
  8765 y no crea una orden.

---

## 5. No intervención

No se ha modificado `profiles/live_8765/config.json`, `data/config.json`,
`data/bars.csv`, la DB, el proceso del 8765, H1, los locks existentes ni los
artefactos de MDE. No se ha ejecutado ningún backtest, replay, paper ni
forward.

Comprobación read-only del 8765 en la fecha de este documento: listener
`127.0.0.1:8765`, PID 16016, `/api/health` con `status=ok`, y hash de
`profiles/live_8765/config.json` sin cambios:
`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

---

## 6. Artefactos y hashes

| Artefacto | Papel | SHA-256 |
|---|---|---|
| `reports/autoloop/forward_power_exclusions_live_20261127.py` | cálculo reproducible | `768bc3707424ff7a8ae3f35601060b7e80c900918034faea6445917465e6dc1f` |
| `reports/autoloop/forward_power_exclusions_live_20261127.json` | salida de potencia v2 | `8f9e507269c3691316e7da7ebc647a71c1d061c4f81dce4f2305363b707a27eb` |
| `reports/autoloop/forward_power_exclusions_live_20261127.json.sha256` | sidecar | se fija en el lock |
| `reports/autoloop/FORWARD_EXCLUSIONES_LIVE_20261127.md` | este protocolo | se fija en el lock |
| `reports/autoloop/forward_exclusiones_live_20261127.lock.json` | lock de pre-registro | no se autorreferencia |

Fuentes principales:

| Fuente | SHA-256 |
|---|---|
| `reports/autoloop/live_base_bootstrap_20261126.json` | `f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792` |
| `reports/autoloop/improvement_proposals_20261126.json` | `2e2d5424c3411067ad3db2f376fa59401944f45ac2bbc7d66e03780d62aea75f` |
| `reports/autoloop/_delta_calendar.json` | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| `reports/autoloop/EJECUTABILIDAD_8765_2026-11-27.md` | `0c2474636c3c872fa51caab0f658ae3b173cd045670bc3a85d62de82f34f4693` |
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |

Reproducción:

```bash
python reports/autoloop/forward_power_exclusions_live_20261127.py
cd reports/autoloop && sha256sum -c forward_power_exclusions_live_20261127.json.sha256
```

---

## 7. Relación con locks existentes

- **`reports/autoloop/FORWARD_EXCLUSIONES_X2_20261126.md`:** manual 10/300 x2, T1 2.710 y
  T2 4.329. **No se modifica**; no se usa como base de este lock.
- **`docs/EXCL_1200_1400_FORWARD.md`:** T1 manual y ventana de 742; **no se
  modifica** y no se reutiliza.
- **`docs/EXPERIMENTO_8765_EXCL_1130_1330_FORWARD.md`:** viva con exclusión
  11:30–13:30; **no es T2** y **no se modifica**.
- La ventana prospectiva es compartida: solo un plan puede ejecutarse. Este
  lock no asigna ventana ni captura.

---

## 8. Apéndice de valoración de rentabilidad (solo lectura, no ejecuta)

Este apéndice **no forma parte del protocolo de forward** y no cambia ninguna
cifra, brazo, hipótesis ni decisión del pre-registro. Solo enlaza la valoración
consolidada de la manual que sirve el 8765 frente a la original:

- Documento canónico: `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` §12.
- Datos reproducibles: `reports/autoloop/valoracion_manual_vs_original_20261127.json`.
- Generador: `reports/autoloop/build_valoracion_manual_vs_original_20261127.py`.

**Resultado que no se altera:** con `next_open`, la manual da **1.481,62** y la
original **661,44** (Δ **+820,18**), pero el DD es **2.054,46 vs 1.967,82** y el
delta queda dentro del ruido (MDE80@362 **6.445,24**; MDE80@742 **9.227,56**;
p one-sided **0,3644**; N80 **22.354,7** sesiones). Con `signal_price` el punto
es **4.550,66**, pero **3.069,04** de los **3.889,22** del delta aparente son
fill, no estrategia. **La manual no demuestra una mejora.**

**Mejor candidata, no adoptada:** `retr30` (`or_retracement_pct 0,382→0,30`),
**4.291,10**, DD **1.683,42**, OOS **+610,04**, 2× **3.951,70** con DD
**1.750,84**; p **0,1396** y MDE80@362 **5.296,42**, así que tampoco supera el
ruido. No se ejecuta ni se promueve aquí.

**Integridad:** `status=pre_registered_not_executed`, `can_execute=false`,
`binding_arm=T1_x1`, `operational_target=null`, `verdict=NO_FORWARD` y las
cifras T1/T2 no cambian. El lock solo actualiza `protocol_sha256` por este
enlace. No se toca el 8765, su config, su DB, H1 ni ningún proceso.
