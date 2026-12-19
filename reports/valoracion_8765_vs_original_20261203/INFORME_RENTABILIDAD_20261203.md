# Valoración de rentabilidad — 8765 manual vs original establecida

**Fecha de la comprobación:** 2026-12-03T04:03:10Z (`server_time` 1796270590295)  
**Naturaleza:** solo lectura. Sin reinicio, sin reconfiguración, sin escrituras en config/DB y sin órdenes.  
**Alcance de la comparación:** W1–W6, 362 sesiones, `2025-01-10` → `2026-06-30`, `data/bars.csv` ajustado, capital inicial 25.000 USD.  
**Informe detallado de referencia:** `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` (64 KB; §0–§9). Este documento es la entrega ejecutiva y no sustituye a ese anexo.

---

## 0. Dictamen breve

**La config manual del 8765 no mejora la rentabilidad de la original en la lectura ejecutable.** En `next_open` sin haircut gana **+820,18 USD** (1.481,62 vs 661,44), pero esa ventaja desaparece al exigir que el precio de entrada se haya tocado: **−806,24 vs +670,14**, es decir, **−1.476,38 USD** para la viva. El profit factor ejecutable cae a **0,9080** (original 1,1348), la expectancy es **−12,80 USD/op** (original +18,11) y el drawdown es **2.676,36** (original 1.967,82).

La causa está identificada y es aritmética: los **9 no-fills** de la viva son take-profits que suman **+2.287,86**; al eliminarlos, `1.481,62 − 2.287,86 = −806,24`. La original solo tiene **1 no-fill**, además perdedor (**−8,70**), por lo que su ledger apenas cambia: `661,44 + 8,70 = 670,14`.

La dirección es robusta (ejecutable, all-in y drawdown), pero la magnitud **no es estadísticamente concluyente**: bootstrap del delta ejecutable **p = 0,4960**, IC 95 % **[−5.611,57; +2.780,08]**, 63 vs 37 operaciones. Además, **ambas pierden en OOS** (viva −1.455,84; original −1.886,74) y **no existe forward del 8765**. La conclusión defendible es: **la ventaja nominal de la viva es un artefacto de fills no ejecutables, no una ventaja de estrategia; la original es la mejor base ejecutable de las dos en esta muestra, pero ninguna está validada hacia adelante**.

**No se cambia el 8765.** Las tres mejoras de estrategia de §5 son candidatas medidas, no promociones; ninguna es de alta confianza para producción.

---

## 1. Configuración efectiva del 8765 (a)

### 1.1 Verificación en vivo

| Comprobación | Resultado | Origen |
|---|---|---|
| `GET /api/status` | HTTP 200; **`status="stopped"`**; `mode="paper"`; `instrument="MNQ"` | API local, 2026-12-03T04:03:10Z |
| `GET /api/config` | HTTP 200; `settings` == archivo | API local |
| `GET /api/stats` | HTTP 200; 72 trades; **+4.883,88 USD**; PF 1,55; win rate 47,22 %; DD 1.330,82 | API local |
| SHA-256 del archivo de config | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | `sha256sum profiles/live_8765/config.json` |
| SHA-256 canónico del JSON servido | `d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae` | JSON ordenado de `settings`; coincide con el archivo |
| ¿API == archivo? | **Sí** (`config_json_equal=true`) | Comparación directa |

**Matiz importante:** el listener del 8765 responde, pero el motor está **`stopped`**. Por tanto, la config sigue siendo la efectiva del proceso, pero **no hay motor operando ni órdenes nuevas** en el momento de la captura. No se reinició ni se tocó el proceso para comprobarlo.

### 1.2 Parámetros que determinan la rentabilidad

| Bloque | Valor efectivo |
|---|---|
| Instrumento / referencias | **MNQ**; referencia **NQ**; comparación **ES** |
| ORB | **09:00–10:00 ET**, ancho máximo **1,2 %**; `confirm_tf=15m`; cierre de ruptura obligatorio; buffer **2 ticks**; rango mínimo **10 ticks** |
| SMT | activo; pivote 5; ventana **60 min**; tolerancia **8 ticks**; ruptura mínima **2 ticks**; validez **120 min**; detección **1m**; recuperación obligatoria |
| Entrada | `entry_reference=or_retracement`; **`or_retracement_pct=0,382`**; `retest_depth=1,0`; tolerancia **24 ticks**; `entry_trigger=touch`; recuperación de cierre obligatoria; validez del setup **210 min**; sin reentrada tras falso breakout |
| Stop | `sl_mode=structural`; buffer **4 ticks**; ATR **14 × 1,2**; **`max_sl_ticks=300`** |
| Take profit | **`tp_rr=2,0`** |
| Riesgo | capital **25.000**; **1,0 %** por trade; pérdida diaria máx. **3,0 %**; beneficio diario máx. **0 %**; **3 trades/día**; **1 posición concurrente**; **8 contratos** máx.; `min_stop_or_ratio=0,0`; ventana **09:00–15:30**; cierre **15:55**; cooldown **5 min**; `no_trade_after_consecutive_losses=0`; sin exclusiones horarias |
| Ejecución | **`fill_model=signal_price`**; slippage **1 tick**; comisión **0,62/lado**; sin fills parciales; slippage máximo 4 ticks |
| Feed | CSV **`data/bars.csv`**, serie **ajustada**, excluye roll; replay **8×**; loop; sin `forward_window` |
| Modo / broker | **paper**; `live_enabled=false`; broker `none`; entorno `demo` |

**Lectura:** es una config de replay/paper in-sample, con **8 contratos**, stop máximo **300 ticks**, validez **210 min**, retest **24 ticks**, entrada por **toque** y TP **2R**. No tiene ventana forward ni broker conectado. El `fill_model=signal_price` es el sesgo de medición que hay que corregir antes de comparar.

---

## 2. Configuración original establecida (b)

### 2.1 Referencia canónica

La original **no** se toma de `profiles/backtest_real/config.json`, porque esa copia física está contaminada con **210/24** (y no es la original exacta). La referencia canónica es:

| Objeto | Valor |
|---|---|
| Fuente | **`docs/protocolo_backtest.lock.json#settings`** |
| SHA-256 del lock | **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`** |
| Hash canónico efectivo citado por los documentos previos | **`87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708`** |
| Copia física NO usable | `profiles/backtest_real/config.json`, SHA **`8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`**; tiene 210/24, no 150/12 |
| Snapshot histórico NO usable | `data/config.json`, SHA `9bf4f9c7…479f`; es histórico y tiene 10 contratos |

### 2.2 Parámetros originales

| Bloque | Original |
|---|---|
| Contratos / stop | **5 contratos**; **`max_sl_ticks=200`** |
| Validez / retest | **`setup_validity_minutes=150`**; **`retest_tolerance_ticks=12`** |
| Entrada | **`entry_reference=or_mid`**; **`entry_trigger=close`** |
| TP / fill | **`tp_rr=3,0`**; **`fill_model=next_open`** |
| Riesgo | 1 %; 3 trades/día; 1 posición; pérdida diaria 3 %; ventana 09:00–15:30; cierre 15:55; comisión 0,62/lado; slippage 1 tick |
| Feed | **raw** (`data/real/bars_mnq_nq_es_1m.csv`), no ajustado |
| `min_stop_or_ratio` | no está en el lock; default efectivo **0,0** |

**Diff económico principal (viva − original):** 8 contratos vs 5; SL 300 vs 200; validez 210 vs 150; retest 24 vs 12; `or_retracement`/`touch` vs `or_mid`/`close`; TP 2 vs 3; `signal_price` vs `next_open`; feed ajustado vs raw. No se puede atribuir la diferencia a una suma causal de todos ellos: **solo el fill está aislado**; los demás forman un bundle.

---

## 3. Comparación de rentabilidad (c)

### 3.1 Tabla principal

| Escenario | Ops | PnL neto | USD/op | Win rate | PF | Expectancy | Max DD | Periodo | Naturaleza | Fuente |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| **8765 API paper nativo** | **72** | **+4.883,88** | **+67,83** | **47,22 %** | **1,55** | **67,83** | **1.330,82** | 2025-01-15 → 2026-06-17 (72 días activos) | **Realizado en paper**, `signal_price`; **no ejecutable** | `GET /api/stats` |
| **8765 homogéneo `next_open`** | **72** | **+1.481,62** | **+20,58** | **47,22 %** | **1,1691** | **20,58** | **2.054,46** | W1–W6, 362 sesiones | **Simulado** (reprecio homogéneo) | `[J] baselines.manual.next_open`; `[C]` |
| **8765 ejecutable** | **63** | **−806,24** | **−12,80** | **39,68 %** | **0,9080** | **−12,80** | **2.676,36** | W1–W6, 362 sesiones | **Simulado ejecutable** (quita 9 no-fills) | `[J]`; `[C]` |
| **Original `next_open`** | **38** | **+661,44** | **+17,41** | **31,58 %** | **1,1328** | **17,41** | **1.967,82** | W1–W6, 362 sesiones | **Simulado** | `[B] aggregate.original`; `[C]` |
| **Original ejecutable** | **37** | **+670,14** | **+18,11** | **32,43 %** | **1,1348** | **18,11** | **1.967,82** | W1–W6, 362 sesiones | **Simulado ejecutable** (quita 1 no-fill) | `[C] arms.original.executable` |

**No mezclar filas:** el titular **+4.883,88** es el P&L nativo del paper con `signal_price`; el comparable con la original es **+1.481,62**; el ejecutable es **−806,24**. El **+4.883,88** no es una ganancia demostrada de estrategia.

### 3.2 Out-of-sample y estrés

| Lectura | Viva 8765 | Original | Δ (viva − original) |
|---|---:|---:|---:|
| OOS W5+W6 ejecutable, ops | **−1.455,84** (14) | **−1.886,74** (12) | **+430,90** |
| OOS PF | 0,3712 | 0,1445 | — |
| OOS win rate | 21,43 % | 8,33 % | — |
| OOS expectancy | −103,99 | −157,23 | — |
| All-in (latencia 1 barra + slip 2 ticks + MOC 2 ticks) | **−936,24** (63) | **+1.198,14** (37) | **−2.134,38** |
| 9 no-fills / 1 no-fill | **9 / +2.287,86** | **1 / −8,70** | — |

**Lectura:** la viva es “menos mala” en OOS (+430,90), pero **ambos OOS son negativos**. El all-in confirma la dirección: la original queda positiva y la viva negativa. Ninguna de las dos tiene evidencia forward.

### 3.3 Significancia y potencia

| Contraste | Delta | p (dos colas) | IC 95 % | ops |
|---|---:|---:|---|---:|
| Viva − original, `next_open` | **+820,18** | **0,7266** | [−3.646,70; +5.451,06] | 72 / 38 |
| Viva − original, ejecutable | **−1.476,38** | **0,4960** | [−5.611,57; +2.780,08] | 63 / 37 |
| Viva − original, all-in | **−2.134,38** | no calculado en esta captura | — | 63 / 37 |

El N80 propio de la comparación ejecutable es **5.948 sesiones** (delta medio −4,0784/sesión; SD 112,2648; 362 sesiones; 68 activas). Es un cálculo descriptivo a posteriori, no un lock: el efecto es negativo, así que no es una muestra para promover la viva. **No hay forward del 8765**: sus 72 trades son replay/paper in-sample.

---

## 4. Veredicto explícito (d)

**¿La config manual del 8765 mejora o empeora la rentabilidad de la original?**

- **En la lectura nativa del paper, parece mejorar:** +4.883,88 vs +661,44 (**+4.222,44 nominal**). **No es una comparación válida**: la viva usa `signal_price` y la original `next_open`; el propio motor asigna a la viva fills que no se tocan.
- **En la lectura homogénea `next_open`, mejora de forma no significativa:** +1.481,62 vs +661,44 (**+820,18**; p 0,7266; IC cruza cero).
- **En la lectura ejecutable, empeora:** **−806,24 vs +670,14** (**−1.476,38**), con peor PF (**0,9080 vs 1,1348**), peor expectancy (**−12,80 vs +18,11**) y peor DD (**2.676,36 vs 1.967,82**).

**Veredicto:** **la config manual del 8765 empeora la rentabilidad ejecutable frente a la original en esta muestra; no hay mejora demostrada.** La ventaja aparente es un artefacto de **9 fills no ejecutables (+2.287,86)**, no una ventaja de señal. La magnitud no es concluyente (p 0,4960; IC cruza cero) y **ninguna de las dos está validada forward**; la original es la mejor base ejecutable de las dos, no una ganadora confirmada.

**Parámetros que explican la diferencia:**

1. **`execution.fill_model` `signal_price` vs `next_open`:** es la causa directa y aislada. La viva cobra 9 TPs que nunca tocan su nivel; la original solo pierde 1 no-fill perdedor.
2. **`max_contracts` 8 vs 5 y `max_sl_ticks` 300 vs 200:** añaden tamaño y aceptan stops más profundos; forman parte del bundle, no tienen efecto aislado medido.
3. **`or_retracement_pct=0,382` + `touch` + retest 24 + validez 210 vs `or_mid`/`close` + retest 12 + validez 150:** cambian la frecuencia y la calidad de las entradas; el efecto conjunto no está descompuesto.
4. **`tp_rr` 2 vs 3:** cambia la distribución de salidas; tampoco está aislado.
5. **Feed ajustado vs raw:** es una diferencia de entorno/datos, no una ventaja de estrategia.

**No se debe concluir** “la viva es mejor porque gana más en paper” ni “la original es mejor hacia adelante porque gana el ejecutable”. La primera es contabilidad inflada; la segunda es in-sample y no significativa.

---

## 5. Mejoras de estrategia priorizadas por rentabilidad (e)

**Criterio de orden:** impacto medido en el ledger ejecutable, no en el titular `signal_price`. **Ninguna es de alta confianza para producción.** La única medida de alta confianza es el **P0** (corregir la medición de fills), que no es alpha.

### P0 — Medir con ledger ejecutable (alta confianza; no es una mejora de estrategia)

**Cambio exacto:** usar `fill_model=next_open` y el clasificador ejecutable (**eliminar los trades cuyo nivel nunca se tocó**) para valorar; no usar `signal_price` como P&L.  
**Evidencia:** la viva pasa de **+1.481,62** a **−806,24**; los 9 no-fills valen **+2.287,86** y son todos TP. La original pasa de **+661,44** a **+670,14** (1 no-fill, −8,70).  
**Riesgo:** el ledger es un híbrido (exige toque, valora a `next_open`); no modela cola, parciales ni prioridad.  
**Validación:** aplicar el mismo clasificador a todas las variantes y usar la original como control; adoptar antes de comparar retracements. **No cambia el 8765.**

### 5.1 Prioridad 1 — `or_retracement_pct`: **0,382 → 0,33**

**Cambio exacto:** `strategy.or_retracement_pct = 0.33`; sin otros cambios (8 contratos, 1 %, SL 300, validez 210, retest 24, `touch`, TP 2R). Valorar con el **ledger ejecutable `next_open` + haircut**, no con `signal_price`.

**Evidencia medida (0,33 ejecutable):**

| Métrica | Valor |
|---|---:|
| Ops | **65** |
| Neto | **+4.406,18** |
| PF | **1,6575** |
| Max DD | **1.724,38** |
| OOS W5+W6 | **+509,28** |
| Ex-W4 | **+622,86** |
| W4 / neto | **85,86 %** |
| No-fills | **7 / +2.023,74** |
| Δ vs viva ejecutable | **+5.212,42** |
| Δ vs `retr30` | **+1.205,22** (p **0,2754**) |

**No usar como P&L esperado:** el `next_open` **sin haircut** de 0,33 es **+6.429,92** (72 ops, PF 1,9585, DD 1.438,12, W4 64,35 %), pero **no es ejecutable**: incluye los 7 fills que nunca se tocan. El 4.406,18 es el número conservador.

**Riesgo / contrapartida:** el **85,86 %** del neto está en W4; la vecindad 0,28–0,34 se eligió usando W1–W6, así que W5/W6 **no es un holdout limpio**; 0,33 no supera a `retr30` con significación; el W4 alto incumple el gate del 70 % que sí pasaba la variante de mercado (64,35 %), pero esa variante no es ejecutable. Un cambio de config es reversible, pero promoverlo sin forward sería sobreajuste.

**Validación antes de aplicar:** forward pre-registrado y separado del 8765, con **0,33 vs 0,30 vs 0,382**, mismos costes y ventanas; mínimo **742 sesiones nuevas** (el 1.287 del lock es N80 de `retr30`, no de 0,33; recalcular potencia). **Criterio de aceptación:** OOS 1× **> 0**, OOS 2× **> 0**, ex-W4 **> 0**, DD **≤ 2.000**, y Δnet vs 0,30 positivo con IC que excluya 0. Reportar W4; no usar el 85,86 % como pase. **Confianza: media/baja; requiere validación.**

### 5.2 Prioridad 2 — `or_retracement_pct`: **0,382 → 0,30**

**Cambio exacto:** `strategy.or_retracement_pct = 0.30`; sin otros cambios. Es **alternativa**, no suma de la #1: 0,33 y 0,30 son mutuamente excluyentes.

**Evidencia medida (0,30 ejecutable):**

| Métrica | Valor |
|---|---:|
| Ops | **64** |
| Neto | **+3.200,96** |
| PF | **1,4978** |
| Max DD | **1.913,68** |
| OOS W5+W6 | **+610,04** |
| Ex-W4 | **−384,82** |
| W4 / neto | **112,02 %** |
| Δ vs viva ejecutable | **+4.007,20** |
| Δ vs 0,33 | **−1.205,22** |
| OOS vs 0,33 | **+100,76** (p **0,7546**) |

**No usar como P&L esperado:** el `next_open` sin haircut es **+4.291,10** / OOS 610,04; no es ejecutable.

**Riesgo / contrapartida:** total **1.205,22** inferior a 0,33; **ex-W4 negativo** (−384,82) y W4 **112,02 %** del neto; la ventaja OOS sobre 0,33 es ruido (p 0,7546); el OOS de 12–14 ops es pequeño. Es la alternativa si se prioriza OOS, no la primaria.

**Validación:** mismo forward que #1. **Aceptar solo si** 0,33 falla y 0,30 cumple OOS 1× **> 0**, OOS 2× **> 0**, **ex-W4 > 0**, DD **≤ 2.000**, y bate a 0,33 en OOS con IC que excluya 0. Si ex-W4 sigue negativo, **rechazar**. **Confianza: baja; requiere validación.**

### 5.3 Prioridad 3 — `tp_rr`: **2,0 → 3,0**

**Cambio exacto:** `strategy.tp_rr = 3.0`; sin otros cambios. No sumar a #1/#2 sin una medición conjunta.

**Evidencia medida (H2, `next_open`, no ejecutable):**

| Métrica | Valor |
|---|---:|
| Ops | **72** |
| Neto `next_open` | **+3.518,16** |
| Δ vs viva `next_open` | **+2.036,54** |
| p (dos colas) | **0,0998** |
| IC 95 % | **[−408,48; +4.568,04]** |
| OOS 1× | **+1,00** (17 ops) |
| OOS 2× | **−108,50** (17 ops) |
| Ventanas Δ>0 | **3/6** |
| 2× total | **3.171,80** |

**Riesgo / contrapartida:** el OOS 1× es esencialmente plano; el OOS 2× es **negativo**; el IC incluye cero; el p no es concluyente; 3/6 ventanas; 17 ops OOS; selección entre 32 variantes; **no hay ledger ejecutable** de TP3. Subir el TP puede mejorar el agregado in-sample y empeorar la cola/OOS.

**Validación:** forward separado con **1× y 2×**, mínimo 742 sesiones nuevas; **aceptar solo si** OOS 1× **> 0**, OOS 2× **> 0**, PF **> 1,1691** (base viva `next_open`) y DD **≤ 2.054,46**. Hoy no cumple el 2×. **Confianza: baja/provisional; requiere validación.**

### 5.4 Descartadas explícitamente (para no repetir errores)

| Cambio | Por qué no se recomienda |
|---|---|
| `risk.min_stop_or_ratio` 0,0 → 0,25 | En la base P2 tiene selección fuerte in-sample, pero en la viva el efecto es pequeño/insignificante y el OOS es negativo en las comprobaciones posteriores; no es estable. |
| `risk.max_sl_ticks` 300 → 200 | La evidencia está contaminada por el bundle y hay resultados contradictorios entre reportes; no se puede aislar una mejora. |
| `entry_exclusion` 11:30–13:30 | Ventanas vecinas y placebo cambian el signo; sobreajuste documentado. No promover. |
| Orden límite en `signal_entry` | Llena **14/15**, no 15/15; sube el total pero baja OOS a **97,28** y el bloque fillable a **−381,08**. No es una mejora validada. |
| Score de selección/régimen | En W5–W6 deja **7 ops / −363,08**, todavía negativo; R² LOO −0,0612. Solo reduce daño. |
| `max_contracts` 8 → 5 o 10 | Es apalancamiento/asignación de riesgo, no edge por trade; no aumenta la expectancy. |
| `fill_model=signal_price` | No es una mejora: es el sesgo que infla el titular. Corregir a `next_open`/ejecutable. |

---

## 6. Confirmación de no modificación del 8765 (f)

| Restricción | Estado |
|---|---|
| Reinicio / parada / reconfiguración del proceso | **No realizado** |
| Escritura en `profiles/live_8765/config.json` | **No realizada**; SHA-256 antes y después **`1b981d24…f81c`** |
| Escritura en la DB del 8765 | **No realizada**; no se abrió SQLite en escritura |
| Órdenes de trading | **No realizadas**; `status=stopped`, `mode=paper`, `live_enabled=false`, broker `none` |
| Endpoints de control | **No llamados**; solo `GET` a `/api/status`, `/api/config`, `/api/stats` |
| Commit / push | **No realizados** |
| Fallos preexistentes de la suite | **No tocados**; no se ejecutó la suite completa en esta pasada |
| Worktree | Ya estaba sucio antes (52 archivos `M` y muchos untracked). Esta tarea **solo añade este informe**; no modifica código, config ni DB. |

**Hash del worktree:** `HEAD` = `58beff9 Corrige la nota de versionado del pre-registro forward`; no hay cambios staged. El `profiles/live_8765/config.json` figura como `M` desde antes, pero su SHA-256 **no cambió** (`1b981d…f81c`).

---

## 7. Fuentes y trazabilidad

| Ref. | Fuente | SHA-256 / endpoint | Uso |
|---|---|---|---|
| `[A]` | API local `http://127.0.0.1:8765` | `GET /api/status`, `/api/config`, `/api/stats`; 2026-12-03T04:03:10Z | Estado, config efectiva y stats nativas |
| `[F]` | `profiles/live_8765/config.json` | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Config efectiva |
| `[L]` | `docs/protocolo_backtest.lock.json` | **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`** | Original canónica (`#settings`) |
| `[L*]` | Original canónica efectiva | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` | Hash citado por los documentos previos |
| `[B]` | `reports/backtest/live_vs_original_mission.json` | **`d615e7a8b59ccf89419aa4d9604375c730a5a923e5981fdd769cfd0a62ff686c`** | `aggregate.original` 38/+661,44; su `live` es histórico 10c, no el 8765 actual |
| `[C]` | `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | **`912a1b03f9a94b4c75c067522254bf2f86a8db1fe86b8db4df242ef6f613aeb7`** | Ledger ejecutable, all-in, no-fills y comparaciones |
| `[V]` | `reports/valoracion_8765_vs_original_20261203/live_capture_20261203.json` | **`7dff7ee81363984b52553c9219509be4ca698ad48012bb59149fd83a4130b29e`** | Captura API/DB/config de la misma sesión |
| `[J]` | `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb58392898f6dea504b4241dafb59b1698329350036034cc3bf18564ac` | Viva homogénea, 0,33/0,34, no-fills y bootstrap |
| `[J2]` | `reports/reprice_neighborhood_20261203/reprice_neighborhood_20261203.json` | — | 0,30 ejecutable: 3.200,96 / OOS 610,04 |
| `[H]` | `reports/auditoria_8765_viva_20261130/AUDITORIA_8765_EFECTIVA_20261130.md` | — | H2 `tp30`: +2.036,54; p 0,0998; OOS 2× −108,50 |
| `[N]` | `reports/valoracion_8765_vs_original_20261203/n80_live_vs_original_20261203.json` | — | N80 5.948 sesiones |
| `[R]` | `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` | — | Informe canónico detallado, §0–§9 |

**Comandos read-only usados:** `GET` a la API local; `sha256sum` sobre config/lock/artefactos; `git status --short`, `git diff --stat`, `git log -1`. No se ejecutaron comandos de control del proceso ni escrituras.

---

## 8. Recomendación operativa

1. **No cambiar el 8765** con esta evidencia.
2. **No usar el titular +4.883,88** para decidir: es paper con `signal_price`.
3. **Mantener la original como control** en cualquier A/B; es la mejor base ejecutable de la muestra.
4. **Abrir un forward separado** con 0,382 (viva), 0,30 y 0,33, pre-registrado, sin tocar el 8765 ni el holdout H1.
5. **Solo promover 0,33** si el forward cumple los gates de §5.1; hoy es una **candidata**, no una mejora validada.

**Limitaciones:** no hay forward del 8765; ambos OOS son negativos; el ledger ejecutable es un repreio conservador, no un simulador de cola/parciales; el W4 concentra el resultado; la diferencia viva−original no es significativa (p 0,4960). No se afirma que la original sea rentable hacia adelante.
