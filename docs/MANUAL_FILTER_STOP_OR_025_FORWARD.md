# Plan forward pre-registrado — filtro stop/ORB 0,25 sobre la configuración manual viva

**Versión:** 1.0  
**Fecha:** 2026-11-25  
**Estado:** pre-registrado y **no ejecutado**. No se ha capturado ni leído ninguna barra forward, no se ha ejecutado ningún paper y el holdout `2026-07-01 → 2026-10-30` sigue sellado.  
**Lock:** [`manual_filter_stop_or_025.lock.json`](manual_filter_stop_or_025.lock.json).  
**Hipótesis:** `H-LIVE-FILTER-STOP-OR-025`.  
**Perfil base:** [`data/config.json`](../data/config.json), idéntico byte a byte a [`profiles/live_8765/config.json`](../profiles/live_8765/config.json).

> Este documento no modifica `data/config.json`, `profiles/live_8765/config.json`, la DB, el proceso del 8765, el protocolo v1.2, sus locks ni el holdout. No autoriza LIVE ni paper en tiempo real. No reutiliza W1–W6 como validación: las usa solo como motivación in-sample.

---

## 1. Pregunta, hipótesis y motivación

### 1.1 Pregunta

¿Añadir `risk.min_stop_or_ratio = 0,25` a la configuración manual viva (`max_contracts=10`, `max_sl_ticks=300`, `setup_validity_minutes=210`, `retest_tolerance_ticks=24`) mejora la esperanza por operación en una muestra forward independiente, sin degradar el drawdown, la concentración ni la participación, y sin que la mejora dependa de un solo bloque?

### 1.2 Hipótesis

**H1 (alternativa):** en la muestra forward, el brazo con filtro 0,25 tiene mayor esperanza en R que la manual, el cohorte que el filtro rechaza tiene R total ≤ 0, y la mejora se sostiene en al menos 5 de 6 bloques con costes exactos y con coste x2.

**H0 (nula):** la diferencia de esperanza en R es ≤ 0, o el cohorte rechazado tiene R total positivo, o la mejora no supera las puertas de cartera, consistencia, concentración, costes o participación.

### 1.3 Motivación in-sample (no es validación)

W1–W6, mismo runner, mismo dataset, único cambio `risk.min_stop_or_ratio`. Cifras ya publicadas en `reports/backtest/MANUAL_8765_RENTABILIDAD_ACTUAL.md` (8.3) y sus artefactos:

| Régimen | Brazo | Ops | Neto | PF | DD | DD % | R medio | R total |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Exacto (0,62 / 1) | Manual `10/300/210/24` | 72 | 2.022,94 | 1,22 | 2.891,66 | 9,79 % | 0,18 | 13,19 |
| Exacto (0,62 / 1) | Manual + filtro 0,25 | 43 | **3.809,60** | **1,92** | **1.660,04** | 5,81 % | **0,48** | **20,48** |
| Coste x2 (1,24 / 2) | Manual `10/300/210/24` | 72 | 1.436,88 | 1,15 | 3.023,82 | 10,39 % | 0,16 | 11,75 |
| Coste x2 (1,24 / 2) | Manual + filtro 0,25 | 43 | **3.630,20** | **1,86** | **1.706,58** | 5,98 % | **0,46** | **19,95** |

- Δ neto: **+1.786,66** exacto y **+2.193,32** a coste x2. Δ R medio: **+0,30** en ambos regímenes.
- El filtro rechaza 29 de 72 operaciones baseline (40,3 %); todas las aceptadas tienen qty ≤ 5 y **cero** operaciones con qty > 5.
- La mejora **no es distribuida**: W5 aporta el 83,8 % del Δ neto exacto y el 71,9 % del Δ a coste x2; en W1 y W2 el filtro empeora. Las puertas del análisis (`filter025_gates`) quedaron **INCONCLUSO**, no aprobadas.
- Por qué esto no basta: 43 operaciones, un solo régimen de mercado y una concentración extrema. El forward debe exigir consistencia por bloques, participación y coste x2, no solo un agregado favorable.

**El confundido de sizing está controlado por diseño:** la unidad primaria es R (riesgo normalizado), no USD. El filtro rechaza todas las operaciones con qty > 5; comparar neto en USD mezclaría selección con tamaño. R elimina ese efecto y el lock reporta qty como diagnóstico, no como endpoint.

### 1.4 Relación con la decisión forward vigente

`docs/FORWARD_ORIGINAL_VS_P1.md` (2026-11-24) decidió **no validar el filtro 0,25** y reorientar el forward a original vs P1 sin filtro. Ese documento sigue vigente para su alcance: no se edita, no se reabre y su forward no incorpora este brazo.

Este lock es una **hipótesis nueva y separada**, creada por decisión explícita del 2026-11-25: el filtro sobre la **configuración manual viva** (`10/300/210/24`), no sobre la original ni sobre P1. No reutiliza la ventana `2026-12-01_p1_filter025`: su captura es un esqueleto con 0 sesiones y su código T0 (`6e23d4c6…`) no coincide con el actual (`998fd6ce…`). Si ambos forward coexisten, son estudios independientes y no se mezclan resultados.

---

## 2. Brazos y configuración congelada

| Elemento | Control C | Tratamiento T |
|---|---|---|
| Perfil base | `data/config.json` | `data/config.json` |
| `risk.min_stop_or_ratio` | 0,00 | **0,25** |
| `risk.max_contracts` | 10 | 10 |
| `risk.max_sl_ticks` | 300 | 300 |
| `strategy.setup_validity_minutes` | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 24 | 24 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 |
| `risk.initial_capital` | 25.000,0 | 25.000,0 |
| `feed.series_mode` forward | `raw` | `raw` |
| `feed.exclude_roll_sessions` | `true` | `true` |
| `live.live_enabled` | `false` | `false` |

**Único cambio permitido:** `risk.min_stop_or_ratio`. Todo lo demás se hereda del perfil manual y debe coincidir exactamente. Para el forward se sustituye **solo el feed** por el CSV forward `raw`:

- `feed.provider=csv`
- `feed.csv_path=reports/backtest/live_filter_stop_or_025_forward/bars_forward.csv`
- `feed.series_mode=raw`
- `feed.exclude_roll_sessions=true`
- `feed.loop_sessions=false`
- `live.live_enabled=false`

Ese cambio de feed es idéntico en ambos brazos; no es una diferencia de tratamiento. Cualquier cambio de código que afecte estrategia, filtro, salidas, riesgo o ejecución invalida este diseño y exige un lock nuevo.

---

## 3. Endpoints

### 3.1 Primario: diferencia de esperanza en R

Para cada brazo, `R_i` es el múltiplo de riesgo neto de comisiones y slippage que calcula el motor; no se recalcula a mano.

```text
Δ_R = media(R_i para i ∈ T) − media(R_i para i ∈ C)
```

- Unidad de observación: operación.
- Unidad de remuestreo: sesión (hasta 3 operaciones por día).
- Dirección: unilateral, `H0: Δ_R <= 0`.
- El primario es **R**, no USD, por el confundido de sizing de la sección 1.3.

### 3.2 Secundarios

- `Δ_total_R = suma(R_T) − suma(R_C)`.
- Neto, PF y DD en USD de ambos brazos.
- Cohorte rechazado: `Rj = { i ∈ C : ratio_i < 0,25 }`; se exige `suma(R_j) <= 0`.
- Consistencia por bloques F1–F6.
- Concentración: drop-best-3, drop-best-month y peso del mejor trade sobre el R bruto.
- Coste x2: se repite el análisis con 1,24/lado y 2 ticks por lado; es puerta, no otro intento.

### 3.3 Ratio

```text
ratio_i = stop_ticks_i / orb_width_ticks_i
```

Se calcula con el ORB y el stop conocidos en la señal, sin barras posteriores al `entry_ts`. El umbral **0,25 está fijado**; no se prueban 0,20, 0,30 ni ninguna otra rejilla. `stop_ticks > 0`, `orb_width_ticks > 0`, finito; `A ∪ Rj = C`, `A ∩ Rj = ∅`.

---

## 4. Muestra

### 4.1 Ventana y bloques

| Bloque | Desde | Hasta | Sesiones de calendario | Rolls excluidos | Sesiones evaluadas |
|---|---|---:|---:|---:|---:|
| F1 | 2026-12-01 | 2027-05-31 | 124 | 2 | 122 |
| F2 | 2027-06-01 | 2027-11-30 | 127 | 2 | 125 |
| F3 | 2027-12-01 | 2028-05-31 | 125 | 2 | 123 |
| F4 | 2028-06-01 | 2028-11-30 | 127 | 2 | 125 |
| F5 | 2028-12-01 | 2029-05-31 | 124 | 2 | 122 |
| F6 | 2029-06-01 | 2029-11-30 | 127 | 2 | 125 |
| **Total** | **2026-12-01** | **2029-11-30** | **754** | **12** | **742** |

- La ventana se fija antes de capturar. **No se desplaza** si la captura empieza tarde: si no se puede empezar el 2026-12-01, se redacta un lock nuevo con otra ventana y otra muestra.
- **Burn-in:** `2026-11-23 → 2026-11-30`, excluido del análisis. Solo prueba captura, validación y sellado; no se usa para elegir nada.
- Rolls previstos: `2026-12-10`, `2027-03-11`, `2027-06-09`, `2027-09-09`, `2027-12-09`, `2028-03-09`, `2028-06-08`, `2028-09-07`, `2028-12-07`, `2029-03-08`, `2029-06-07`, `2029-09-13`.

### 4.2 Muestras prohibidas

| Muestra | Fechas | Por qué está prohibida |
|---|---|---|
| W1–W6 | 2025-01-10 → 2026-06-30 | Usada para descubrir y elegir el filtro; es in-sample. |
| Holdout H1 | 2026-07-01 → 2026-10-30 | Sellado por el protocolo v1.2; no se abre para este filtro. |
| 2024 externo | 2024-01-02 → 2024-12-30 | Reservado por `H-CONT-SELECTIVA-2024`; no es independiente. |
| Pilot de 10 sesiones | 2025-01-16 → 2025-01-30 | Solapa W1–W6; no es independiente. |
| Burn-in | 2026-11-23 → 2026-11-30 | Solo plomería; excluido del análisis. |

No se leen, descargan, ejecutan ni infieren datos de estas ventanas para decidir sobre este filtro. El holdout sigue sellado.

### 4.3 Frecuencia esperada y mínimos

Con las tasas in-sample de la manual:

- Baseline: **72 / 362 = 19,9 %** → ~148 operaciones en 742 sesiones.
- Tratamiento: **43 / 362 = 11,9 %** → ~88 operaciones.
- Elegibles dentro del cohorte baseline (`ratio >= 0,25`): 43/72 = 59,7 % → ~88; rechazadas ~60.

| ID | Mínimo | Si no se cumple |
|---|---|---:|
| S1 | ≥720 de 742 sesiones; ningún mes <80 %; ningún hueco >5 sesiones | `inconcluso` |
| S2 | ≥100 operaciones baseline | `inconcluso` |
| S3 | ≥55 elegibles y ≥35 rechazadas en el cohorte baseline | `inconcluso` |
| S4 | ≥55 operaciones en el brazo tratamiento | `inconcluso` |
| S5 | ≥5/6 bloques con baseline ≥10 y tratamiento ≥4 | `inconcluso` |
| S6 | ≥5 cortos en el brazo tratamiento | `inconcluso_short` |

Si no se cumplen S1–S5, el resultado es **INCONCLUSO**, no aprobado. No se baja el mínimo, no se agregan bloques, no se extiende la ventana y no se sustituye la muestra.

> **Riesgo explícito:** el filtro in-sample dejó **0 operaciones en W5**. Si ese régimen se repite en un bloque forward, S5 puede quedar inconcluso. Los 36 meses cubren 2027–2029, pero no garantizan que el filtro opere en todos los regímenes. No se añade un filtro de calendario ni se cambia el umbral para “arreglarlo”.

### 4.4 Fuente, captura y compartición

- **Proveedor:** Databento `GLBX.MDP3`, esquema `ohlcv-1m`, simbología `raw_symbol` para MNQ, NQ y ES.
- **Contratos:** 39 en total, 13 por raíz: `Z26, H27, M27, U27, Z27, H28, M28, U28, Z28, H29, M29, U29, Z29`.
- **Rolls:** 12 por raíz (36 en total); el saliente sigue activo en la sesión de roll y el entrante empieza la siguiente; la sesión de roll se excluye.
- **Series:** `raw`, 1 minuto, `America/New_York`, RTH 09:00–15:59 (o cierre anticipado oficial 12:59/13:14).
- **Captura:** una sesión por archivo, después del cierre (16:05 ET o más tarde), con manifiesto `captured_at_et`, fuente, `sha256`, filas, símbolos, contratos, expiries y resultado de validación. Append-only; no se edita después del sellado.
- **Sin relleno:** no se interpolan precios, no se derivan símbolos, no se usan barras sintéticas y no se descargan sesiones pasadas para “completar”. Una sesión perdida se registra y cuenta para S1.
- **Compartición:** la ventana y el universo son idénticos a `docs/p2_filtro_stop_or_forward.lock.json`. Si ambos estudios se ejecutan, **la misma captura validada puede alimentar los dos**, pero cada lock se ata al `sha256` del dataset y analiza por separado. No se mezclan resultados ni se reutiliza un análisis.

---

## 5. Métricas y puertas

Todas las puertas se evalúan **una sola vez**, al final, con la muestra sellada. Ninguna se relaja después de ver resultados.

### 5.1 Integridad (I)

| ID | Condición | Si falla |
|---|---|---|
| I1 | Hash del protocolo y del lock coinciden; procedencia del código y del perfil manual verificadas | abortar |
| I2 | Todas las sesiones dentro de 2026-12-01 → 2029-11-30; cero sesiones de W1–W6, holdout, 2024 o burn-in | abortar |
| I3 | Dataset válido: 39 contratos, 36 rolls, 12 sesiones de roll excluidas, 3 símbolos alineados, ORB completo, cero huecos injustificados | abortar |
| I4 | Captura prospective: manifiesto por sesión, `captured_at_et` del mismo día, sin backfill, sin datos sintéticos, SHA-256 por archivo | abortar |
| I5 | Simetría de brazos: mismo dataset, mismos timestamps, misma configuración salvo `risk.min_stop_or_ratio` | abortar |
| I6 | Ratio válido en el 100 % del cohorte baseline: `stop_ticks>0`, `orb_width_ticks>0`, finito; `A ∪ Rj = C`, `A ∩ Rj = ∅` | abortar |
| I7 | Sin lookahead: el ratio usa ORB y stop conocidos en la señal; ninguna barra posterior al `entry_ts` interviene | abortar |
| I8 | Determinismo: replay del 10 % de las sesiones dos veces produce los mismos `signal_id`, ratios y operaciones | abortar |
| I9 | One-shot: el archivo de análisis final no existe antes de ejecutar; una sola análisis de eficacia | abortar |

### 5.2 Muestra (S)

Las puertas S1–S6 de la sección 4.3.

### 5.3 Eficacia (E)

| ID | Condición | Si falla |
|---|---|---|
| E1 | `Δ_R >= +0,10 R` | `fail` |
| E2 | IC95 % inferior del bootstrap por sesión > 0 | `inconcluso` si incluye 0; `fail` si el IC95 % superior < 0 |
| E3 | `media(R_T) >= +0,20 R` | `fail` |

In-sample: Δ_R = +0,30 y media R del tratamiento = 0,48 (0,46 con coste x2). Los umbrales quedan por debajo, no se ajustan al alza después de ver el forward.

### 5.4 Cartera, consistencia y robustez (P)

| ID | Condición | Si falla |
|---|---|---|
| P1 | `suma(R_j) <= 0` (el cohorte rechazado no gana) | `fail` |
| P2 | `profit_factor_R(T) >= 1,25` | `fail` |
| P3 | `DD_USD(T) <= min(2.000, DD_USD(C))` y `DD_R(T) <= min(8 R, DD_R(C))` | `fail` |
| P4 | `Δ_R > 0` en ≥5/6 bloques (consistencia; ataca la concentración en W5) | `fail` |
| P5 | `drop_best_3_total_R > 0`, `drop_best_month_total_R > 0` y `top_trade_share_gross_R <= 50 %` | `fail` |
| P6 | Coste x2: `media(R_T) > 0` y `profit_factor_R(T) >= 1,10` | `fail` |
| P7 | Tratamiento opera en ≥12 de 36 meses y `max_consecutive_zero_months <= 4` | `fail` |
| P8 | Si hay ≥5 cortos: media R de cortos ≥0 y R total de cortos ≥0; si <5, `inconcluso_short` | `fail` o `inconcluso_short` |
| P9 | `total_R(T) >= total_R(C)` y `DD_USD(T) <= DD_USD(C)` | `fail` |

P3 es la puerta que la manual sola **sí** cumple y M-SL200 **no** cumplía: el filtro in-sample dejó el DD en 1.660,04 (5,81 %) y 1.706,58 (5,98 %), por debajo de 2.000 en ambos regímenes. El forward debe confirmarlo, no asumirlo.

### 5.5 Regla de decisión

| Estado | Condición |
|---|---|
| **PASS** | Todas las puertas I, S, E y P pasan. |
| **FAIL** | I y S pasan, y alguna puerta E o P falla con evidencia clara en contra. |
| **INCONCLUSO** | I o S fallan; o E2 incluye 0 sin evidencia clara en contra y el resto no falla; o hay <5 cortos (`inconcluso_short`). |

- `PASS` **no autoriza LIVE**. Solo indica que el filtro superó este diseño y puede pasar a un protocolo nuevo de preparación operativa.
- `FAIL` e `INCONCLUSO` no se rescatan cambiando bloques, semilla, ventana, umbral, costes o subgrupos. Exigirían una hipótesis nueva y una muestra nueva.
- No hay análisis intermedio de eficacia. La captura diaria solo produce conteos de integridad (sesiones, filas, huecos, contratos), no P&L ni decisiones.

### 5.6 Bootstrap

- Unidad: sesión.
- Remuestras: 10.000.
- Semilla: `20261125`.
- IC: percentil 95 %.
- Contraste: unilateral, `H0: Δ_R <= 0`.
- Mínimo de réplicas válidas: 9.500.
- Se reporta también el bootstrap por operación como diagnóstico, pero **E2 usa el bootstrap por sesión**.

No se usa placebo de timing: el filtro no elige el momento; elimina operaciones después de que la señal existe.

---

## 6. Ejecución, congelación y one-shot

### 6.1 Prerrequisitos (fase 0, no es validación)

El lock nace con `execution_gate.can_execute=false`. Antes de capturar hay que resolver, como mínimo:

1. **Captura prospective:** un job que descargue una sesión después del cierre, la valide, la selle y la agregue al CSV forward. El `CSVFeed` actual reproduce un CSV estático; no basta por sí solo.
2. **Universo contractual:** `server/market/databento_fetch.py` fija `QUARTERS` y `EXPECTED_CODES` en H25–Z26 (24 contratos). Este forward necesita `Z26–Z29`: 39 contratos y 36 rolls. No basta con añadir `H27–Z29` a la lista global, porque `EXPECTED_CODES` pasaría a exigir 60; hay que parametrizar el universo contractual sin tocar la lógica de la estrategia.
3. **Credencial:** `DATABENTO_API_KEY` configurada fuera del repositorio. Sin clave no hay captura y no se ejecuta nada.
4. **Preflight y análisis:** un verificador que compruebe hashes, ventana permitida, solapamientos prohibidos, sello del holdout, ausencia del directorio de salida y una única ejecución; y un runner que solo acepte el lock y el CSV forward sellado.
5. **Tests de plomería:** captura, append, sellado, rechazo de fechas prohibidas y reproducibilidad con fixtures sintéticos. No se usan W1–W6 ni el holdout para probar la plomería.

Mientras estos prerrequisitos no estén completos y verificados, **no se captura ni se ejecuta** la validación.

### 6.2 Secuencia de congelación

1. Este documento se hashea y su SHA-256 se registra en `docs/manual_filter_stop_or_025.lock.json`.
2. El lock fija la configuración, la muestra, las puertas, la semilla y el carácter one-shot.
3. Antes de la primera captura se crea un **lock de ejecución** que verifica la procedencia del código final. Cualquier cambio de código que afecte estrategia, filtro, salidas, riesgo o ejecución invalida el diseño.
4. Se ejecuta el burn-in `2026-11-23 → 2026-11-30` para probar captura y sellado. Sus datos no entran en el análisis.
5. La captura válida empieza el `2026-12-01`. No se desplaza la ventana.
6. Al cerrar `2029-11-30`, se ejecuta una sola vez el replay del análisis sobre el CSV forward sellado.
7. Se escriben `analysis.json`, `ANALISIS.md` y los hashes de salida. No se vuelve a ejecutar.

### 6.3 Reglas de una sola ejecución

- El archivo `reports/backtest/live_filter_stop_or_025_forward/analysis.json` debe **no existir** antes del análisis final. Si existe, el runner aborta.
- Se permite **una** análisis de eficacia. Si falla por un defecto técnico antes de producir métricas, se puede repetir una vez con el mismo lock y el mismo dataset, documentando el fallo. Si ya se produjeron métricas, no se repite: se reporta el resultado tal cual.
- Cualquier cambio sustantivo después de empezar la captura —umbral, ventana, gates, configuración, código de estrategia— invalida el estudio. No se “arregla” el resultado con una segunda muestra.

### 6.4 Auditoría

Se conserva, por sesión y por ejecución:

- archivo crudo capturado y su SHA-256;
- manifiesto de captura (`captured_at_et`, fuente, filas, símbolos, contratos, expiries, validación);
- configuración efectiva de ambos brazos y diff exacto;
- hashes de código, del protocolo, del lock y del perfil manual;
- salida del preflight;
- JSON/MD del análisis y hash de salida;
- registro de incidencias, sesiones perdidas y correcciones.

---

## 7. Separación de los locks existentes

| Lock | Base | Lever | Relación |
|---|---|---|---|
| `docs/filtro_stop_or_forward.lock.json` | Config original (`5/200/150/12`) | `min_stop_or_ratio=0,25` | Hipótesis distinta: otra base. |
| `docs/p2_filtro_stop_or_forward.lock.json` | P2 (`10/200/210/24`) | `min_stop_or_ratio=0,25` | Hipótesis distinta: `max_sl_ticks=200`. |
| `docs/p2_be_1r_forward.lock.json` | P2 + manual | Break-even 1R | Otro lever; no se mezcla. |
| `docs/p2_vs_manual_8765_forward.lock.json` | P2 vs manual | Sin filtro | Compara bases, no el filtro. |
| **este lock** | **Manual viva (`10/300/210/24`)** | **`min_stop_or_ratio=0,25`** | **Hipótesis nueva.** |

Los estudios pueden compartir la captura forward, pero **no** comparten análisis, puertas ni resultados. Un PASS de este lock no implica nada para P2 ni para la config original, y viceversa.

`docs/FORWARD_ORIGINAL_VS_P1.md` (2026-11-24) descartó el filtro para el forward original vs P1; este lock es una hipótesis separada sobre la manual y no reabre esa decisión (1.4).

---

## 8. Qué no autoriza este documento

- No autoriza LIVE ni cambia `live_enabled`.
- No arranca, para, reinicia ni reconfigura el 8765.
- No autoriza paper en tiempo real; el diseño es captura prospective + replay ciego.
- No modifica `data/config.json`, `profiles/live_8765/config.json`, `profiles/backtest_real/config.json`, la DB, `docs/protocolo_backtest.lock.json` ni el holdout.
- No reabre W1–W6, 2024 ni el holdout.
- No sustituye ninguno de los locks existentes; si coexisten, son brazos separados y no se mezclan resultados.
- No autoriza una búsqueda de umbrales, una rejilla de ratios ni una selección de subgrupos.
- No autoriza promoción a live si el resultado es PASS; solo abre un protocolo nuevo de preparación operativa.

---

## 9. Estado actual

- Perfil manual congelado: `data/config.json` = `profiles/live_8765/config.json`, SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; canónico `d3cff10d…dcd10`.
- In-sample W1–W6: manual **72 ops, +2.022,94, PF 1,22, DD 2.891,66**; manual + 0,25 **43 ops, +3.809,60, PF 1,92, DD 1.660,04**; a coste x2 **+1.436,88 / 1,15 / 3.023,82** y **+3.630,20 / 1,86 / 1.706,58**.
- No existe captura forward para este lock: el esqueleto de `2026-12-01_p1_filter025` tiene 0 sesiones, pertenece a otro plan y no se reutiliza. No hay `DATABENTO_API_KEY`, no se ha creado el directorio de salida y el holdout sigue sellado.
- `execution_gate.can_execute = false`.
- El 8765 no se ha tocado: sigue sin listener y con la misma configuración.

---

## 10. Artefactos

- `docs/MANUAL_FILTER_STOP_OR_025_FORWARD.md` — este plan.
- `docs/manual_filter_stop_or_025.lock.json` — lock de pre-registro con hashes, muestra, puertas y estado `can_execute=false`.
- `data/config.json` — perfil manual congelado para ambos brazos.
- `reports/backtest/_live_filter025_w1_w6.json` — motivación in-sample exacta.
- `reports/backtest/_manual_stopor025_costx2_w1_w6.json` — motivación in-sample a coste x2.
- `reports/backtest/live_filter_stop_or_025_forward/` — directorio futuro para captura, manifiestos y análisis; **no creado**.
- `reports/backtest/live_filter_stop_or_025_forward/analysis.json` — salida única futura; no existe.
- `reports/backtest/live_filter_stop_or_025_forward/ANALISIS.md` — informe futuro; no existe.

**Estado:** pre-registrado, no ejecutado. No se ha capturado ni analizado ninguna barra forward. No se ha tocado el holdout ni el 8765.
