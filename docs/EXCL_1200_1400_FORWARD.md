# Pre-registro forward — exclusión de entradas 12:00–14:00 ET

**Versión:** 1.1  
**Fecha:** 2026-11-26  
**Estado:** pre-registrado como **contingencia** y **no ejecutado**. No se ha capturado ni leído ninguna barra forward, no se ha ejecutado ningún paper y el holdout `2026-07-01 → 2026-10-30` sigue sellado. Este pre-registro **no promueve** la candidata ni le asigna forward dedicado.  
**Lock:** [`excl_1200_1400_forward.lock.json`](excl_1200_1400_forward.lock.json).  
**Hipótesis:** `H-MANUAL-EXCL-1200-1400-FORWARD`.  
**Base de investigación:** `data/config.json`, manual `10/300/210/24`. **No es la configuración viva actual `8/300` del 8765.**

> Este documento no modifica `data/config.json`, `profiles/live_8765/config.json`, la DB, el proceso del 8765, el protocolo v1.2, sus locks ni el holdout. No autoriza LIVE ni paper en tiempo real. No reutiliza W1–W6 como validación: las usa solo como motivación in-sample.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En una muestra forward independiente, ¿excluir las entradas cuyo `entry_ts` cae en `[12:00, 14:00)` ET mejora la esperanza por operación en R de la configuración manual `10/300/210/24`, sin degradar drawdown, concentración ni participación, y sin que la mejora dependa de un solo bloque?

### 1.2 Hipótesis

**H1:** en la muestra forward, el brazo con exclusión `12:00–14:00` tiene mayor esperanza en R que el control sin exclusión, el cohorte horario excluido tiene R total ≤ 0, y la mejora se sostiene en al menos 5 de 6 bloques con costes exactos y con coste x2.

**H0:** la diferencia de esperanza en R es ≤ 0, o el cohorte excluido tiene R total positivo, o la mejora no supera las puertas de cartera, consistencia, concentración, costes o participación.

### 1.3 Aclaración de base: no es el 8765 actual

La configuración viva del 8765 es `8/300/210/24`, TP 2, `signal_price`, sin exclusiones. La candidata `excl_1200_1400` se midió sobre la **base manual de investigación** `10/300/210/24` (`data/config.json`, TP 3, `next_open`). Este lock congela **esa base de investigación** para comparar el efecto de la exclusión con el mismo perfil en ambos brazos. No es un cambio al 8765, no usa la configuración viva y no autoriza tocar el proceso.

- `data/config.json` SHA-256: `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.
- `profiles/live_8765/config.json` SHA-256 actual: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- Son perfiles distintos; el 8765 no forma parte de este estudio.

---

## 2. Motivación in-sample (no es validación)

W1–W6, mismo runner y dataset, único cambio `risk.entry_exclusion_start/end`. Cifras del artefacto publicado `reports/autoloop/bootstrap_delta_candidates_20261126.json` (SHA-256 `c1e17b9d6205d6375fe68b776f71f91acd65b6a216c4c4ba5c7f6e323df506a0`):

| Régimen | Brazo | Ops | Neto | PF | DD | R medio |
|---|---|---:|---:|---:|---:|---:|
| Exacto (0,62 / 1) | Manual `10/300/210/24` | 72 | 2.022,94 | 1,22 | 2.891,66 | 0,18 |
| Exacto (0,62 / 1) | Manual + exclusión 12:00–14:00 | 46 | **3.500,94** | **1,65** | **1.835,30** | **0,40** |
| Coste x2 (1,24 / 2) | Manual `10/300/210/24` | 72 | 1.436,88 | 1,15 | 3.023,82 | 0,16 |
| Coste x2 (1,24 / 2) | Manual + exclusión 12:00–14:00 | 46 | **3.186,38** | **1,58** | **1.880,10** | **0,38** |

- Δ neto: **+1.478,00** exacto y **+1.749,50** a coste x2.
- La exclusión elimina **26 de 72** operaciones baseline; conserva 46.
- **El delta no es significativo:** bootstrap por sesión, 10.000 remuestras, semilla `20250102`; Δ exacto **+1.478,00**, IC95 % **[−1.275,88; +4.157,26]**, p bilateral **0,2794**; Δ x2 **+1.749,50**, IC95 % **[−993,33; +4.460,26]**, p bilateral **0,2080**. Ambos IC incluyen cero.
- Reality Check de familia N=25: **p = 0,5470**; Bonferroni con 25 pruebas: **1,0**. La candidata es la mejor nominal, pero no supera ninguna puerta de selección.
- Consistencia: **4/6** ventanas positivas en ambos regímenes. El mejor bloque aporta el **63,22 %** del delta exacto y el **55,51 %** del x2; W1 pierde **−506,18** exacto y **−410,86** x2.
- **Lectura:** es una hipótesis exploratoria in-sample, no una mejora demostrada. No se promueve ni se ejecuta ahora.

### 2.1 Posición en la familia: mejor por p y LOO, sin significación

`excl_1200_1400` es la **mejor situada de la familia N=25 por p individual y por LOO**, pero eso **no la convierte en una mejora significativa ni adoptable**:

| Evidencia | Resultado | Lectura |
|---|---:|---|
| p individual, Reality Check recienteado | **0,2838** | Sin corregir; no alcanza 0,05 |
| p individual, bootstrap de bloques del artefacto de candidatos | **0,2794** | Método/semilla distintos; tampoco alcanza 0,05 |
| p de familia, Reality Check N=25 | **0,5470** | No se rechaza que ninguna variante supere a la manual |
| Bonferroni N=25 | **1,0** | Sin significación tras corregir |
| IC95 % Δneto exacto | **[−1.275,88; +4.157,26]** | Incluye cero |
| IC95 % Δneto x2 | **[−993,33; +4.460,26]** | Incluye cero |
| LOO, exacto | **6/6 retiradas conservan Δneto >0; peor margen +543,68** | In-sample; no es significación |
| LOO, x2 | **6/6 retiradas conservan Δneto >0; peor margen +778,36** | In-sample; no es significación |
| Ventanas con Δneto >0 | 4/6 (W3–W6); W6 aporta 63,22 % exacto y 55,51 % x2 | Concentración relevante |

La lectura correcta es: **mejor candidata nominal y mejor situada por LOO, pero sin significación estadística**. El LOO solo dice que el signo del delta no depende de una única ventana; no corrige el multiple testing ni sustituye una muestra forward. El p de familia y los IC siguen siendo la puerta.

**Pre-registro no es promoción.** El lock congela una prueba futura y mantiene `can_execute=false`; no asigna forward dedicado, no autoriza LIVE, no cambia el 8765 y no abre H1. Un futuro PASS sería condición necesaria para discutir la adopción, no una adopción automática.

---

## 3. Brazos y cambio único

| Elemento | Control C | Tratamiento T |
|---|---|---|
| Perfil base | `data/config.json` | `data/config.json` |
| `risk.entry_exclusion_start` | `""` | **`"12:00"`** |
| `risk.entry_exclusion_end` | `""` | **`"14:00"`** |
| `risk.min_stop_or_ratio` | 0,00 | 0,00 |
| `risk.max_contracts` | 10 | 10 |
| `risk.max_sl_ticks` | 300 | 300 |
| `strategy.setup_validity_minutes` | 210 | 210 |
| `strategy.retest_tolerance_ticks` | 24 | 24 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 |
| `risk.initial_capital` | 25.000,0 | 25.000,0 |
| `feed.series_mode` forward | `raw` | `raw` |
| `live.live_enabled` | `false` | `false` |

**Único cambio permitido:**

```text
risk.entry_exclusion_start:   "" -> "12:00"
risk.entry_exclusion_end:     "" -> "14:00"
```

`risk.min_stop_or_ratio` queda en **0,00 en ambos brazos**. No se cambia el umbral 0,25, no se combina con el filtro y no se añade ninguna otra exclusión horaria ni parámetro.

Para el forward se sustituye solo el feed por el CSV forward `raw`:

```text
feed.provider=csv
feed.csv_path=reports/backtest/excl_1200_1400_forward/bars_forward.csv
feed.series_mode=raw
feed.exclude_roll_sessions=true
feed.loop_sessions=false
live.live_enabled=false
```

Ese cambio de feed es idéntico en ambos brazos; no es una diferencia de tratamiento. Cualquier cambio de código que afecte estrategia, salidas, riesgo o ejecución invalida este diseño y exige un lock nuevo.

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

- La ventana se fija antes de capturar. **No se desplaza** si la captura empieza tarde: si no se puede empezar el 2026-12-01, se necesita un lock nuevo con otra ventana y otra muestra.
- **Burn-in:** `2026-11-23 → 2026-11-30`, excluido del análisis. Solo prueba captura, validación y sellado; no se usa para elegir nada.
- Rolls previstos: `2026-12-10`, `2027-03-11`, `2027-06-09`, `2027-09-09`, `2027-12-09`, `2028-03-09`, `2028-06-08`, `2028-09-07`, `2028-12-07`, `2029-03-08`, `2029-06-07`, `2029-09-13`.

### 4.2 Muestras prohibidas

| Muestra | Fechas | Por qué está prohibida |
|---|---|---|
| W1–W6 | 2025-01-10 → 2026-06-30 | Usada para descubrir y elegir la exclusión; es in-sample. |
| Holdout H1 | 2026-07-01 → 2026-10-30 | Sellado por el protocolo v1.2; no se abre para esta hipótesis. |
| 2024 externo | 2024-01-02 → 2024-12-30 | Reservado por `H-CONT-SELECTIVA-2024`; no es independiente. |
| Pilot de 10 sesiones | 2025-01-16 → 2025-01-30 | Solapa W1–W6; no es independiente. |
| Burn-in | 2026-11-23 → 2026-11-30 | Solo plomería; excluido del análisis. |

No se leen, descargan, ejecutan ni infieren datos de estas ventanas para decidir sobre esta exclusión. El holdout sigue sellado.

### 4.3 Frecuencia esperada y mínimos

Con las tasas in-sample de la manual:

- Baseline: **72 / 362 = 19,9 %** → ~148 operaciones en 742 sesiones.
- Tratamiento: **46 / 362 = 12,7 %** → ~94 operaciones.
- Cohorte excluido: **26 / 72 = 36,1 %** del baseline → ~54 operaciones.

| ID | Mínimo | Si no se cumple |
|---|---|---:|
| S1 | ≥720 de 742 sesiones; ningún mes <80 %; ningún hueco >5 sesiones | `inconcluso` |
| S2 | ≥100 operaciones baseline | `inconcluso` |
| S3 | ≥55 operaciones elegibles y ≥35 en el cohorte excluido | `inconcluso` |
| S4 | ≥55 operaciones en el brazo tratamiento | `inconcluso` |
| S5 | ≥5/6 bloques con baseline ≥10 y tratamiento ≥4 | `inconcluso` |
| S6 | ≥5 cortos en el brazo tratamiento | `inconcluso_short` |

En este diseño, **elegible = operación del brazo tratamiento** (fuera de 12:00–14:00) y **cohorte excluido = operaciones baseline dentro de 12:00–14:00**. Los umbrales numéricos son los mismos que los del lock del filtro 0,25 sobre la manual; solo cambia la definición del cohorte.

Si no se cumplen S1–S5, el resultado es **INCONCLUSO**, no aprobado. No se baja el mínimo, no se agregan bloques, no se extiende la ventana y no se sustituye la muestra.

### 4.4 Fuente, captura y compartición

- **Proveedor:** Databento `GLBX.MDP3`, esquema `ohlcv-1m`, simbología `raw_symbol` para MNQ, NQ y ES.
- **Contratos:** 39 en total, 13 por raíz: `Z26, H27, M27, U27, Z27, H28, M28, U28, Z28, H29, M29, U29, Z29`.
- **Rolls:** 12 por raíz (36 en total); el saliente sigue activo en la sesión de roll y el entrante empieza la siguiente; la sesión de roll se excluye.
- **Series:** `raw`, 1 minuto, `America/New_York`, RTH 09:00–15:59 (o cierre anticipado oficial 12:59/13:14).
- **Captura:** una sesión por archivo, después del cierre (16:05 ET o más tarde), con manifiesto `captured_at_et`, fuente, `sha256`, filas, símbolos, contratos, expiries y resultado de validación. Append-only; no se edita después del sellado.
- **Sin relleno:** no se interpolan precios, no se derivan símbolos, no se usan barras sintéticas y no se descargan sesiones pasadas para “completar”. Una sesión perdida se registra y cuenta para S1.
- **Compartición:** la ventana y el universo son idénticos a `docs/manual_filter_stop_or_025.lock.json`. Si ambos estudios se ejecutan, **la misma captura validada puede alimentar los dos**, pero cada lock se ata al `sha256` del dataset y analiza por separado. No se mezclan resultados ni se reutiliza un análisis.

---

## 5. Criterios y umbrales

Se heredan **literalmente** las puertas del lock `docs/manual_filter_stop_or_025.lock.json` (manual `10/300/210/24`), que es el lock del filtro `min_stop_or_ratio=0,25` sobre la misma base. La adaptación se limita al lever y al cohorte:

| Puerta | Umbral congelado | Adaptación para exclusión horaria |
|---|---|---|
| E1 | Δ_R ≥ +0,10 R | `media(R_T) − media(R_C)`; mismo umbral |
| E2 | IC95 % inferior del bootstrap por sesión > 0 | Mismo bootstrap y semilla |
| E3 | `media(R_T) ≥ +0,20 R` | Mismo umbral |
| S1 | ≥720/742; ningún mes <80 %; ningún hueco >5 | Sin cambios |
| S2 | ≥100 operaciones baseline | Sin cambios |
| S3 | ≥55 elegibles y ≥35 rechazadas | Elegibles = tratamiento; rechazadas = cohorte horario excluido |
| S4 | ≥55 operaciones tratamiento | Sin cambios |
| S5 | ≥5/6 bloques con baseline ≥10 y tratamiento ≥4 | Sin cambios |
| S6 | ≥5 cortos en tratamiento | Sin cambios |
| P1 | `suma(R_j) ≤ 0` del cohorte rechazado | `suma(R | entry_ts ∈ [12:00,14:00)) ≤ 0` |
| P2 | PF_R(T) ≥ 1,25 | Sin cambios |
| P3 | DD_USD(T) ≤ min(2.000, DD_USD(C)) y DD_R(T) ≤ min(8 R, DD_R(C)) | Sin cambios |
| P4 | Δ_R > 0 en ≥5/6 bloques | Sin cambios |
| P5 | drop-best-3 > 0; drop-best-month > 0; top-trade-share ≤ 50 % | Sin cambios |
| P6 | Coste x2: media R(T) > 0 y PF_R(T) ≥ 1,10 | Sin cambios |
| P7 | Tratamiento en ≥12/36 meses; ≤4 meses consecutivos a cero | Sin cambios |
| P8 | Con ≥5 cortos: media y total R de cortos ≥0; si <5, `inconcluso_short` | Sin cambios |
| P9 | total_R(T) ≥ total_R(C) y DD_USD(T) ≤ DD_USD(C) | Sin cambios |

**Integridad I1–I9:** se mantienen las nueve puertas del lock manual. Las sustituciones obligatorias son:

- **I5:** los brazos deben diferir **solo** en `risk.entry_exclusion_start` y `risk.entry_exclusion_end`; `min_stop_or_ratio=0,00` en ambos.
- **I6:** el 100 % de las operaciones baseline debe tener un `entry_ts` válido y una clasificación inequívoca en `[12:00,14:00)` o fuera; `A ∪ Rj = C`, `A ∩ Rj = ∅`.
- **I7:** se conserva literalmente la puerta del lock de referencia (`I7_no_lookahead_in_ratio`); en la práctica se aplica al timestamp de entrada y al feed, sin usar barras posteriores al `entry_ts`. No se introduce una puerta nueva.

**Bootstrap:** sesión, 10.000 remuestras, semilla `20261125`, IC percentil 95 %, unilateral `H0: Δ_R ≤ 0`, mínimo 9.500 réplicas válidas.

**Decisión:** PASS solo si pasan todas las puertas I, S, E y P. FAIL si I y S pasan y alguna E/P falla con evidencia clara. INCONCLUSO si I/S fallan, si E2 incluye cero sin evidencia negativa clara, o si hay menos de 5 cortos. **PASS no autoriza LIVE**; no se rescata un FAIL/INCONCLUSO cambiando ventana, semilla, umbral, costes o subgrupos.

---

## 6. One-shot y no ejecución

- `execution_gate.can_execute = false`.
- No existe captura prospective diaria; `CSVFeed` reproduce un CSV estático.
- `server/market/databento_fetch.py` fija el universo en H25–Z26 (24 contratos); este lock exige Z26–Z29 (39 contratos, 36 rolls).
- `DATABENTO_API_KEY` no está configurada.
- No existe preflight ni runner de análisis one-shot para este lock.
- No existe el CSV forward ni el directorio de salida.
- El esqueleto `data/forward/2026-12-01_p1_filter025` (0 sesiones) pertenece a otro plan y **no se reutiliza**.

La salida única futura será `reports/backtest/excl_1200_1400_forward/analysis.json`; **no debe existir** antes del análisis final. Se permite una sola análisis de eficacia; solo se repite por un fallo técnico antes de producir métricas. No hay análisis intermedio de eficacia.

---

## 7. Separación de locks y límites

| Lock | Base | Lever | Relación |
|---|---|---|---|
| `docs/manual_filter_stop_or_025.lock.json` | Manual `10/300/210/24` | `min_stop_or_ratio=0,25` | Misma base, otro lever; **no se modifica**. |
| `docs/filtro_stop_or_forward.lock.json` | Original `5/200/150/12` | `min_stop_or_ratio=0,25` | Otra base; no aplica. |
| `docs/p2_filtro_stop_or_forward.lock.json` | P2 `10/200/210/24` | `min_stop_or_ratio=0,25` | Otra base y otro stop; no aplica. |
| `docs/FORWARD_ORIGINAL_VS_P1.md` | Original vs P1 | Frecuencia | No reabre esa decisión. |
| **este lock** | **Manual `10/300/210/24`** | **Exclusión 12:00–14:00** | **Hipótesis nueva y separada.** |

Este documento:

- no autoriza LIVE ni cambia `live_enabled`;
- no arranca, para, reinicia ni reconfigura el 8765;
- no autoriza paper en tiempo real;
- no modifica `data/config.json`, `profiles/live_8765/config.json`, la DB, el protocolo v1.2 ni el holdout;
- no reabre W1–W6, 2024 ni el holdout;
- no reutiliza resultados de los locks existentes como validación;
- no autoriza búsqueda de umbrales, ventanas, subgrupos ni una segunda muestra.

---

## 8. Artefactos

- `docs/EXCL_1200_1400_FORWARD.md` — este protocolo.
- `docs/excl_1200_1400_forward.lock.json` — lock de pre-registro, con hashes, muestra, puertas y `can_execute=false`.
- `reports/autoloop/bootstrap_delta_candidates_20261126.json` — motivación in-sample y p/IC; **no modificado**.
- `reports/backtest/excl_1200_1400_forward/` — directorio futuro; **no creado**.
- `reports/backtest/excl_1200_1400_forward/analysis.json` — salida única futura; **no existe**.

**Estado:** pre-registrado, no ejecutado. No se ha capturado ni analizado ninguna barra forward. No se ha tocado el holdout, la config, la DB ni el 8765. El delta histórico **no es significativo** y este lock no lo convierte en una mejora adoptable.
