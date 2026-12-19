# Pre-registro de dimensionamiento — forward de exclusiones x2

**Versión:** 1.0  
**Fecha:** 2026-11-27  
**Hipótesis:** `H-FWD-EXCLUSIONES-X2-20261127`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Base:** manual `10/300/210/24`, TP 3, `or_mid`/`close`, `next_open`, coste 2×.  
**No es:** la config viva `8/300` del 8765, un backtest, paper en tiempo real ni una autorización de LIVE.

> Este documento congela el **dimensionamiento** de un forward para las dos
> exclusiones de §9 y su protocolo de análisis. No crea captura, perfiles,
> ventana, CSV, DB, replay ni análisis; no ejecuta backtests; no lee H1; no
> arranca, para, reinicia ni reconfigura el 8765; no modifica `data/config.json`,
> `profiles/live_8765/config.json`, sus locks ni sus artefactos existentes.

---

## 0. Resumen ejecutivo

El forward corto de 742 sesiones **no alcanza** la potencia para los efectos
históricos de §9. El dimensionamiento a coste 2× y denominador `all` da:

| Brazo | Δ 2× observado | N80 | N90 | Ops T 80/90 | Ops C 80/90 |
|---|---:|---:|---:|---:|---:|
| **T1** exclusión 12:00–14:00 | +1.749,50 | **2.025** sesiones (8,19 años) | **2.710** sesiones (10,96 años) | 258 / 345 | 403 / 539 |
| **T2** exclusión 11:30–12:30 | +1.554,90 | **3.234** sesiones (13,08 años) | **4.329** sesiones (17,50 años) | 429 / 575 | 644 / 862 |

- **Primario:** T1 a **90 %**: **2.710 sesiones evaluadas**, **345 operaciones T1** y **539 del control C**.
- **80 %:** 2.025 sesiones, 258 T1 y 403 C.
- **T2** solo es exploratorio en el objetivo de 2.710; para confirmarlo haría falta el objetivo de **4.329 sesiones** (575 T2 / 862 C) y multiplicidad Holm.
- **742 sesiones:** MDE80/MDE90 de 5.922,90/6.852,96 USD para T1 y 6.653,39/7.698,16 USD para T2, por encima de sus Δ. Es una muestra de **estimación**, no una prueba confirmatoria.

El tamaño se calculó con el MDE paramétrico de §9.2 (`all`, 2×) y la SD
pareada por sesión de la misma tabla. No se usan los MDE de bloque 20 como base
primaria; se muestran aparte como sensibilidad diagnóstica.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward independiente, con el mismo feed, costes y
`fill_model=next_open`, ¿la base manual `10/300/210/24` con exclusión de
entradas `12:00–14:00 ET` obtiene un Δnet positivo frente a la misma base sin
exclusión, con IC95 % que excluya cero por abajo y sin incumplir el
presupuesto de drawdown?

### 1.2 Hipótesis y familia

| ID | Contraste | Papel | Regla |
|---|---|---|---|
| **E1** | `net(T1) − net(C)` | **primario confirmatorio** | Δ > 0 y límite inferior IC95 % > 0 |
| **E2** | `net(T2) − net(C)` | exploratorio | Se reporta; no rescata E1 ni se promociona con el N primario |
| **E3** | `net(T1) − net(T2)` | descriptivo | Sin alfa; no se usa para elegir |
| **E4** | `expectancy_R(T1) − expectancy_R(C)` | co-criterio | Debe ser > 0; si el USD desaparece al normalizar, es sizing |

Si T2 se eleva a confirmatorio, la familia E1/E2 se corrige con Holm y el
objetivo muestral es el máximo N90 de ambos brazos (**4.329 sesiones**). Esta
versión **no** lo hace: T1 es el único primario y T2 queda exploratorio.

**H0:** E1 ≤ 0, IC95 % que incluye cero sin fallo claro, DD > 2.000 USD en
exacto o 2×, o muestra insuficiente. No se promociona “el que menos pierde”.

### 1.3 Por qué T1 es el primario

T1 es la exclusión con mayor Δ neto a 2× en §1.1 del informe de mejoras y la
que el ranking de §2 coloca primera. T2 tiene mejor DD y PF a 1×, pero su Δ
neto es menor y su N90 es 4.329 sesiones: usarla como primaria multiplicaría
la duración sin mejorar la hipótesis de rentabilidad. Las dos ventanas se
solapan en 12:00–12:30; no se suman ni se ejecutan como si fueran aditivas.

---

## 2. Dimensionamiento con el MDE de §9

### 2.1 Método

- **Unidad:** sesión completa; `Δ(s)=net_T(s)−net_C(s)`, con 0 si no hay
  operación. La serie es pareada por sesión.
- **α:** 0,05 bilateral; **potencia:** 80 % y 90 %; `z0,975=1,959964`,
  `z0,80=0,841621`, `z0,90=1,281552`.
- **Fórmula:** `N = ((z0,975 + z_power) · σ_d / |Δ_medio|)^2`, donde
  `Δ_medio=Δ_total/362`; equivale a `N = 362 · (MDE_power/Δ_total)^2` con el
  MDE de §9.2.
- **Fuente:** `reports/autoloop/mde_block_sensitivity_20261126.json`,
  brazos `x2`, denominador `all`, `mde_param_total.power_80/90`; SD de la
  misma fila.
- **Objetivo:** el Δ total observado a 2×. No se promete potencia para un
  efecto menor; si el efecto verdadero es la mitad, el N se multiplica por 4.
- **Operaciones:** tasa W1–W6 del brazo (T1 46/362, T2 48/362, C 72/362) por
  N, redondeada hacia arriba. Es una estimación de trabajo, no una garantía.
- **Años:** N/247,3 sesiones por año.
- **No backtest:** todo sale de artefactos persistidos; no se reejecuta W1–W6.

### 2.2 Tabla reproducible

<!-- POWER_TABLE_START -->
| Brazo (2×, `all`) | Δ histórico USD | σ/día USD | N80 sesiones | Años 80 | N90 sesiones | Años 90 | Ops T 80 % | Ops C 80 % | Ops T 90 % | Ops C 90 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| T1 12:00–14:00 | +1.749,50 | 77,61 | 2.024,2 | 8,19 | 2.709,8 | 10,96 | 258 | 403 | 345 | 539 |
| T2 11:30–12:30 | +1.554,90 | 87,18 | 3.233,7 | 13,08 | 4.328,9 | 17,50 | 429 | 644 | 575 | 862 |

N = ((z0,975 + z_power) · σ_d / |Δ|)^2; operaciones = tasa W1–W6 (T: 46/48, C: 72 por 362 sesiones) × N, redondeadas hacia arriba.
<!-- POWER_TABLE_END -->

La tabla se genera con:

```bash
PYTHONIOENCODING=utf-8 python reports/autoloop/forward_power_exclusions_x2_20261126.py
PYTHONIOENCODING=utf-8 python reports/autoloop/forward_power_exclusions_x2_20261126.py --check
```

### 2.3 MDE a la ventana corta y sensibilidad

| Brazo | MDE80 a 742 | MDE90 a 742 | ¿742 alcanza? |
|---|---:|---:|---|
| T1 12:00–14:00 | 5.922,90 | 6.852,96 | **No**: el Δ es 1.749,50 |
| T2 11:30–12:30 | 6.653,39 | 7.698,16 | **No**: el Δ es 1.554,90 |

La sensibilidad con el bootstrap de bloque 20 da N80/N90 de 1.768,3/2.367,3
para T1 y 3.287,1/4.400,5 para T2. Es un diagnóstico: el bloque 20 ocupa casi
toda la muestra y no sustituye al denominador primario `all`.

---

## 3. Muestra y operaciones

### 3.1 Objetivo primario

| Elemento | Valor |
|---|---:|
| Sesiones evaluadas objetivo (T1, 90 %) | **2.710** |
| Sesiones si se acepta 80 % | 2.025 |
| Operaciones T1 esperadas a 2.710 | **345** |
| Operaciones C esperadas a 2.710 | **539** |
| Sesiones objetivo si T2 se hace confirmatorio | 4.329 |
| Operaciones T2/C a 4.329 | 575 / 862 |

- Los objetivos son **sesiones evaluadas**, no sesiones de calendario. La
  captura debe excluir rolls y sesiones no válidas antes de contar.
- No se rellena ninguna sesión perdida; se registra y cuenta para la cobertura.
- La ventana se fija antes de capturar. Si no se puede empezar en una fecha
  concreta, no se desplaza dentro de este lock: se necesita un lock nuevo.
- **El forward de 742 sesiones ya pre-registrado en otros documentos no se
  reutiliza como confirmatorio.** Aquí solo se usa como referencia de la
  ventana corta; no se ejecuta ni se amplía.

### 3.2 Bloques y mínimos

- Seis bloques contiguos de aproximadamente **452 sesiones evaluadas** cada uno
  (2.710/6); el último se completa hasta el objetivo. No hay análisis de
  eficacia por bloque.
- Mínimos de integridad: ≥95 % de las sesiones objetivo; ningún mes <80 % de
  cobertura; ningún hueco >5 sesiones; cero sesiones de roll.
- Mínimos de operaciones: **≥300 T1 y ≥450 C** en el objetivo de 2.710. A 80 %
  (2.025) los esperados son 258/403; no se bajan los mínimos para rescatar una
  muestra corta.
- T2 exploratorio: ≥300 operaciones a 2.710; no se usa para el PASS primario.
- Si no se cumplen integridad u operaciones, el resultado es **INCONCLUSO**.

### 3.3 Datos

- Feed prospectivo `raw`, RTH 09:00–15:59 ET, MNQ/NQ/ES, 39 contratos y 36
  rolls para la ventana de referencia; el feed debe ser idéntico en C/T1/T2.
- Captura append-only, una sesión por archivo, manifiesto con hash y validación;
  sin backfill, sin barras sintéticas, sin ajuste de series.
- H1 (`2026-07-01 → 2026-10-30`), W1–W6 y 2024 quedan prohibidos; H1 no se lee.
- El 8765 no es un brazo y no se toca.

---

## 4. Brazos y cambio único

### 4.1 Control C

Manual `10/300/210/24`:

```text
risk.max_contracts = 10
risk.max_sl_ticks = 300
risk.risk_per_trade_pct = 1.0
risk.max_trades_per_day = 3
risk.max_concurrent_positions = 1
risk.min_stop_or_ratio = 0.0
strategy.setup_validity_minutes = 210
strategy.retest_tolerance_ticks = 24
strategy.tp_rr = 3.0
strategy.entry_reference = or_mid
strategy.entry_trigger = close
execution.fill_model = next_open
risk.entry_exclusion_start = ""
risk.entry_exclusion_end = ""
mode = paper
live.live_enabled = false
```

### 4.2 T1 y T2

- **T1:** C + `entry_exclusion_start="12:00"`, `entry_exclusion_end="14:00"`.
- **T2:** C + `entry_exclusion_start="11:30"`, `entry_exclusion_end="12:30"`.
- La exclusión aplica solo a **entradas nuevas** con `entry_ts` en
  `America/New_York`; no cierra posiciones abiertas ni altera salidas.
- **Coste primario 2×:** comisión 1,24/lado y slippage 2 ticks; exacto 1×
  (0,62/1) es secundario y no se usa para el dimensionamiento.
- **Único cambio de estrategia** entre C y T1/T2: los dos campos de exclusión.
  El feed, sizing, stops, TP, entrada, sesión y cierre son idénticos.
- No se combinan T1 y T2; se solapan en 12:00–12:30 y no hay corrida conjunta.

---

## 5. Análisis, gates y decisión

### 5.1 Bootstrap y prueba primaria

- **Bootstrap por sesión** de `Δ(s)=net_T(s)−net_C(s)`: 10.000 remuestras,
  semilla `20261201`, percentil 95 %, unilateral `H0: Δ ≤ 0`; mínimo 9.500
  réplicas válidas.
- **E1 PASS:** Δnet > 0 y límite inferior IC95 % > 0, con el N objetivo y
  coste 2×.
- **Co-criterio:** Δ expectancy en R > 0; si desaparece, la ventaja USD es
  sizing y no se promociona.
- **T2:** se reporta como exploratorio; no se aplica Holm al PASS primario. Si
  se eleva a confirmatorio, Holm E1/E2 y N 4.329.

### 5.2 Gates de cartera

| Gate | Umbral |
|---|---|
| DD exacto y 2× | ≤ 2.000 USD en ambos regímenes para T1 |
| PF | ≥ 1,10 en exacto y 2× |
| Neto 2× | > 0 |
| Robustez | drop-best-3 > 0; top-trade-share ≤ 50 % |
| Consistencia | Δ > 0 en ≥4/6 bloques |
| Actividad | ≥12/36 meses con operaciones; ≤4 meses consecutivos a cero |
| Integridad | feed, perfiles, hashes y ventana congelados; sin lookahead |

Un fallo de DD, PF, integridad o muestra es **FAIL/INCONCLUSO**, no una
invitación a cambiar el umbral. No hay análisis intermedio de eficacia, no se
buscan subgrupos, no se cambia la semilla ni la ventana.

### 5.3 Decisión

- **PASS T1:** habilita un memo de decisión; **no** autoriza LIVE, no cambia el
  8765 y no crea una orden.
- **FAIL:** se mantiene la config actual y no se rescata con T2.
- **INCONCLUSO:** faltan sesiones/operaciones, el IC incluye cero sin fallo
  claro o faltan cortos; no se promociona.
- **ANULA:** se lee H1, hay backfill/sintéticos, cambia un perfil/feed/lock o
  se hace más de un análisis.

---

## 6. Estado de ejecución

- `status = pre_registered_not_executed`.
- `can_execute = false`.
- No existe captura, CSV forward, perfil forward ni runner de tres brazos.
- El arnés actual es de dos brazos (`control`/`treatment`) y no puede
  materializar C/T1/T2 sin cambios; no se modifica aquí.
- No se toca el 8765, su DB, su configuración ni su proceso.
- No se lee ni se ejecuta H1.
- No se ejecuta ningún backtest, replay, paper ni forward.

**Razón de no ejecución:** el objetivo primario es 2.710 sesiones (~11 años) y
el objetivo confirmatorio de T2 es 4.329 (~17,5 años); la ventana corta de 742
no tiene potencia. Un forward de 742 solo puede estimar o certificar riesgo,
no confirmar estos Δ. Antes de ejecutar hace falta un lock ejecutable con
ventana datada, captura, perfiles y preflight; este documento no lo crea.

---

## 7. Artefactos y hashes

| Artefacto | Papel |
|---|---|
| `reports/autoloop/forward_power_exclusions_x2_20261126.py` | cálculo reproducible |
| `reports/autoloop/forward_power_exclusions_x2_20261126.json` | salida de potencia |
| `reports/autoloop/forward_power_exclusions_x2_20261126.json.sha256` | sidecar |
| `reports/autoloop/FORWARD_EXCLUSIONES_X2_20261126.md` | este protocolo |
| `reports/autoloop/forward_exclusiones_x2_20261126.lock.json` | lock de pre-registro |

Hashes de fuentes y salida: se fijan en el lock. El hash del protocolo se
calcula después de la última edición; el lock no se autorreferencia.

---

## 8. Relación con locks existentes

- **`docs/EXCL_1200_1400_FORWARD.md`**: mismo T1 sobre manual `10/300`, pero
  ventana de 742 sesiones y gates propios. **No se modifica**. Este documento
  demuestra que aquel tamaño no alcanza el 80/90 % para el Δ histórico; no se
  reutiliza como confirmatorio.
- **`docs/EXPERIMENTO_8765_EXCL_1130_1330_FORWARD.md`**: exclusión
  `11:30–13:30` sobre la viva `8/300`, no T2 de §9. **No se modifica ni se
  mezcla**.
- **`docs/FORWARD_ORIGINAL_VS_P1.md`** y **`reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md`**:
  contrastes C/L/P1, no estas dos exclusiones. **No se modifican**.
- **`docs/p1_5_200_210_24_forward.lock.json`**: otro brazo y otra pregunta;
  **no se modifica**.
- La ventana prospectiva es compartida por varios planes: **solo uno puede
  ejecutarse**. Este lock no asigna forward dedicado y no crea una segunda
  muestra; si otro plan se ejecuta primero, este queda VOID.

---

## 9. Declaración de no intervención

No se ha modificado `data/config.json`, `data/bars.csv`,
`profiles/live_8765/config.json`, la DB, el proceso del 8765, H1, los locks
existentes ni los JSON del MDE/trade-level. No se ha ejecutado ningún backtest
ni forward. Cualquier cambio futuro de perfil, feed o código invalida este
pre-registro y exige un lock nuevo.
