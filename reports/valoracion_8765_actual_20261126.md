> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Valoración actual del 8765: configuración manual frente a la original

**Fecha:** 2026-11-26  
**Modo:** solo lectura. No se modificó ningún config, no se escribió en SQLite, no se arrancó/paró/reinició el 8765 ni el 8766.  
**Complementa:** `reports/informe_8765_rentabilidad.md` (informe largo). Este documento añade la auditoría de las operaciones observadas, duración, exposición y logs que el informe largo no desglosa en una sola tabla.

---

## 0. Resumen ejecutivo

1. **El 8765 sigue atendiendo, pero el motor está detenido.** El listener `127.0.0.1:8765` es el PID **16016**, `/api/health` responde `ok` y `/api/status` devuelve `status="stopped"`. El motor terminó el **2026-06-30** por `Fin de los datos disponibles; motor detenido`; no hay posición abierta ni forward posterior. “Servidor vivo” no significa “motor generando operaciones”.
2. **La config viva es `8/300/210/24`, TP 2, `or_retracement`/`touch`, `signal_price`**, perfil `profiles/live_8765/config.json` (`1b981d…`). No es `data/config.json` (`9bf4…`, base histórica `10/300`, TP 3, `or_mid`/`close`, `next_open`).
3. **La original establecida es `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open`.** Se reconstruye desde `profiles/backtest_real/config.json` (`8fd7…`) con el parche canónico `setup_validity_minutes=150`, `retest_tolerance_ticks=12`. El fichero físico contiene 210/24; sin el parche no se está comparando la original.
4. **En el punto observado, la manual es más rentable:** la DB real del 8765 registra **72 ops / +4.883,88 / PF 1,55 / DD 1.330,82 / win rate 47,22 %**, frente a **38 / +661,44 / 1,13 / 1.967,82 / 31,58 %** de la original simulada. El control pareado de la manual es **+4.550,66**; la diferencia con la DB real es capitalización continua, no una señal distinta.
5. **Pero la ventaja no está demostrada estadísticamente.** El delta pareado 1× de la manual con `signal_price` es **+3.889,22**, con IC95 % **[−687,32; +8.814,49]** y p **0,0996**; el MDE80 es **6.790,97**. Con el fill comparable `next_open`, el delta baja a **+820,18**, el PF sube solo **+0,04** y el DD empeora **+86,64** hasta **2.054,46**. A 2× la manual `next_open` da **1.014,74 / DD 2.284,92**, por encima del límite PM5 de 2.000.
6. **Decisión:** mantener la config viva y el modo `paper`; no revertir a la original y no promoverla a real. Las mejoras de estrategia medidas son hipótesis, no cambios adoptables; la primera por magnitud puntual es `risk.min_stop_or_ratio=0,25`, pero no está medida sobre la viva `8/300` y sigue sin significación.

---

## 1. Estado comprobado ahora

| Dato | Valor observado |
|---|---|
| Listener 8765 | `127.0.0.1:8765`, PID **16016**; sigue vivo |
| `/api/health` | HTTP 200, `{status: ok, version: 1.0.0}` |
| `/api/status` | HTTP 200; `status=stopped`, `mode=paper`, `instrument=MNQ`, sesión `2026-06-30` |
| Motor | `kv.engine_state.status=stopped`; evento 1456: `Fin de los datos disponibles; motor detenido` |
| Última operación | salida **2026-06-17 14:57 ET**; posición abierta `null` |
| Equity / PnL | 29.883,88 / **+4.883,88**; DD 1.330,82 (4,77 %) |
| Config viva | `profiles/live_8765/config.json`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Config API | `settings` coincide con el fichero en los parámetros económicos; el bloque `defaults` no es la config activa |
| Dataset | `data/bars.csv`, `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, 362 sesiones |
| 8766 | **Sin listener** ahora; tarea `YEDBot-8766` en estado `Ready`. No se arrancó ni paró |

El 8765 no se tocó: solo se hicieron peticiones `GET` y consultas SQLite `mode=ro` con `PRAGMA query_only=ON`.

---

## 2. Qué difiere exactamente

### 2.1 Config viva frente a `data/config.json` (base histórica)

`data/config.json` **no es la original**: es la base histórica `10/300/210/24`, TP 3, `or_mid`/`close`, `next_open`. Frente a la viva cambian cinco claves:

| Parámetro | Viva | `data/config.json` |
|---|---:|---:|
| `risk.max_contracts` | **8** | **10** |
| `strategy.tp_rr` | **2,0** | **3,0** |
| `strategy.entry_reference` | **or_retracement** | **or_mid** |
| `strategy.entry_trigger` | **touch** | **close** |
| `execution.fill_model` | **signal_price** | **next_open** |

`max_sl_ticks=300`, `setup_validity_minutes=210` y `retest_tolerance_ticks=24` son iguales en ambos.

### 2.2 Config viva frente a la original canónica

La original es `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open`. La comparación efectiva tiene nueve diferencias; la última no afecta al P&L:

| Parámetro | Original | Viva |
|---|---:|---:|
| `risk.max_contracts` | 5 | **8** |
| `risk.max_sl_ticks` | 200 | **300** |
| `strategy.setup_validity_minutes` | 150 | **210** |
| `strategy.retest_tolerance_ticks` | 12 | **24** |
| `strategy.tp_rr` | 3,0 | **2,0** |
| `strategy.entry_reference` | or_mid | **or_retracement** |
| `strategy.entry_trigger` | close | **touch** |
| `execution.fill_model` | next_open | **signal_price** |
| `feed.replay_speed` | 4,5 | 8,0 (solo replay; no P&L) |

No hay otras diferencias económicas. El perfil físico original es `profiles/backtest_real/config.json` (`8fd7cfa2…`); el parche de frecuencia 150/12 se aplica en memoria, según `reports/backtest/_manual_common.py` y los artefactos de comparación.

---

## 3. Fuentes reales y qué contiene cada una

| Fuente | Uso | Contenido / límite |
|---|---|---|
| `profiles/live_8765/yedbot.db` | Operaciones observadas del 8765 | Solo lectura: **72 trades**, 72 puntos de equity, 725 eventos, 2 claves `kv`; WAL activo |
| `reports/autoloop/repro_concentracion_20261125T004249Z/trades_original.json` | Original | **38 trades** de backtest con `duration_sec`, fees, R y precios |
| `reports/autoloop/live_manual_vs_original_20261126.json` | Comparación pareada 1× | 72 manual / 38 original; 362 sesiones; `signal_price` y `next_open` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | Estrés 2× | Misma ventana; net/PF/DD/win; **sin dump por sesión ni fees** |
| `reports/autoloop/live_vs_original_bootstrap_20261126.json` | Incertidumbre 1× | IC95 % por sesión y MDE80; 2× solo sensibilidad de 6 ventanas |
| `logs/server_8765_20261125.log` | Log del 8765 | 673 líneas: 1 arranque, 1 `PUT /api/config`, 1 `POST /api/stats/reset`, 1 `POST /api/bot/start`, 613 GET; **no hay PnL por operación** |
| `logs/server_8766.log` | Log del 8766 | 11.075 líneas: 2 arranques, 1 PUT, 4 POST, 11.034 GET; **no hay PnL por operación**; el 8766 no tiene listener ahora |
| `reports/backtest/preset_card_8766.db` | Artefacto del 8766 | **46 trades**, +1.993,80, PF 1,354, DD 1.947,82; **no es la original de 38**; no se usa como original |

Los logs prueban configuración/arranque y actividad HTTP, **no** sustituyen el ledger de operaciones. Las métricas de P&L salen de la DB y de los dumps de backtest, no de contar líneas de log.

---

## 4. Métricas observadas

### 4.1 Operación real del 8765 frente a la original simulada

La DB del 8765 es una **cuenta continua** (capital compuesto, 72 trades). La original es un backtest W1–W6 con reinicio de capital por ventana. Por eso esta tabla es descriptiva, no el delta pareado principal.

| Métrica | Original `5/200/150/12` | 8765 real `8/300/210/24` |
|---|---:|---:|
| Operaciones | 38 | **72** |
| Neto | 661,44 | **4.883,88** |
| Bruto ganador / perdedor | 5.641,66 / −4.980,22 | 13.764,86 / −8.880,98 |
| Fees | 178,56 | **295,12** |
| Profit factor | 1,13 | **1,55** |
| Win rate | 31,58 % (12/38) | **47,22 % (34/72)** |
| Expectativa USD/op | 17,41 | **67,83** |
| R medio | 0,13 | **0,31** |
| DD máximo | 1.967,82 (7,14 %) | **1.330,82 (4,77 %)** |
| Duración media / mediana | 1,171 h / 0,275 h | **1,399 h / 0,717 h** |
| Tiempo total en mercado | 44,50 h | **100,73 h** |
| Exposición sobre sesiones activas | 16,93 % | **20,23 %** |
| Contract-hours | 127,88 | **238,93** |
| Contratos medios / máximos | 3,79 / 5 | **3,31 / 8** |
| Peor racha perdedora | 10 | **6** |
| Neto 2025 | +2.556,88 (25 ops) | **+4.894,48 (55 ops)** |
| Neto 2026 | −1.895,44 (13 ops) | **−10,60 (17 ops)** |

**Lectura:** la manual gana más, con más operaciones, más tiempo en mercado y más exposición, pero también con **menor DD, mejor PF y mejor win rate**. La ventaja se concentra en 2025: en 2026 la manual queda prácticamente plana (−10,60) y la original pierde −1.895,44. Eso no es un edge uniforme en el tiempo.

### 4.2 Comparación pareada 1× / 2× (misma ventana W1–W6)

La fila comparable con la original es `manual_next_open`; la fila `signal_price` reproduce el supuesto del 8765 y no es una comparación limpia de fill.

| Configuración / fill | Ops | Neto 1× | PF 1× | DD 1× | Win 1× | Expectativa 1× | Neto 2× | PF 2× | DD 2× | Win 2× | Expectativa 2× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, `next_open` | 38 | **661,44** | 1,13 | 1.967,82 | 31,58 % | 17,41 | **347,38** | 1,07 | 2.064,14 | 31,58 % | 9,14 |
| Manual `8/300/210/24`, `signal_price` | 72 | **4.550,66** | 1,58 | 1.330,82 | 47,22 % | 63,20 | **3.954,80** | 1,49 | 1.371,14 | 47,22 % | 54,93 |
| Manual, fill comparable `next_open` | 72 | **1.481,62** | 1,17 | 2.054,46 | 47,22 % | 20,58 | **1.014,74** | 1,11 | 2.284,92 | 47,22 % | 14,09 |

Deltas frente a la original:

| Comparación | Δ ops | Δ neto 1× | Δ PF 1× | Δ DD 1× | Δ neto 2× | Δ DD 2× |
|---|---:|---:|---:|---:|---:|---:|
| Manual `signal_price` | +34 | **+3.889,22** | +0,45 | **−637,00** | +3.607,42 | −693,00 |
| Manual `next_open` | +34 | **+820,18** | +0,04 | **+86,64** | +667,36 | +220,78 |

El paso de `signal_price` a `next_open` aporta **+3.069,04** de neto y **−723,64** de DD a 1×. Por eso la fila `signal_price` no demuestra una ventaja ejecutable: depende del fill.

La DB real (+4.883,88) difiere del control pareado (+4.550,66) en **+333,22** por la capitalización continua y el sizing compuesto; no es una tercera señal ni un cambio de config. El detalle de reconciliación está en `reports/autoloop/INFORME_8765_LIVE_VS_ORIGINAL_20261126.md` §3.3.

### 4.3 Significación e incertidumbre

- **1×, `signal_price`:** delta **+3.889,22**; IC95 % por sesión **[−687,32; +8.814,49]**, p **0,0996**; MDE80 **6.790,97**. El IC incluye cero; el delta observado es ~57 % del MDE80. No es una mejora demostrada.
- **1×, `next_open`:** delta **+820,18**; p **0,501** con bootstrap por 6 ventanas (no por sesión), IC que incluye cero. No se dispone de un IC por sesión para esta fila.
- **2×:** el delta dinámico no tiene bootstrap por sesión en este informe; solo una sensibilidad de **6 ventanas** (p 0,0024), que no se usa como prueba principal. §7 añade un bootstrap **de selección qty=1**, que no es el mismo test. No se afirma significación del delta dinámico.
- **Muestra:** 38 operaciones originales y 72 manuales en 362 sesiones; una sola realización in-sample. Para detectar el efecto observado con 80 % de potencia harían falta ~**258 sesiones activas** o ~**1.104 sesiones de calendario**, según el informe largo.
- **No hay forward ni holdout:** H1 (`2026-07-01 → 2026-10-30`) no se abrió. El motor está detenido al final de `bars.csv`.

### 4.4 Qué falta y no se debe inventar

- **No existe una DB de operaciones de la original en vivo.** La original es una simulación; no hay P&L real, fills reales ni logs de sus operaciones.
- **No hay bootstrap del delta dinámico 2×**; los dumps 2× existen y §7 usa su PnL qty=1 para el bootstrap de selección. No se extrapolan métricas no calculadas.
- **No hay datos forward** después del 2026-06-30; el 8765 está `stopped` por fin de datos.
- **No hay ejecución real:** la viva es `paper`, `signal_price`, broker `none`, `live_enabled=false`; el fill es un supuesto.
- **El 8766 actual no es la original:** no tiene listener y su DB tiene 46 operaciones, no 38; sus logs no contienen P&L por operación.

---

## 5. Veredicto

**En el punto observado, la configuración manual del 8765 es más rentable que la original.** Gana en neto (+4.883,88 real; +4.550,66 pareado frente a +661,44), PF (1,55/1,58 frente a 1,13), win rate (47,22 % frente a 31,58 %), expectativa (67,83/63,20 frente a 17,41) y DD (1.330,82 frente a 1.967,82). Incluso con el fill comparable `next_open` gana **+820,18** a 1×, aunque con **+86,64** más de DD y solo **+0,04** de PF.

**Pero no está demostrado que sea un edge estable.** El delta 1× con `signal_price` tiene IC95 % que incluye cero (p 0,0996) y está por debajo del MDE80; la ventaja depende críticamente del fill, y a 2× la fila comparable incumple PM5 (DD 2.284,92 > 2.000). En 2026 la manual está prácticamente plana (−10,60), mientras que la original pierde −1.895,44; la ventaja se concentra en 2025.

**Decisión operativa:** mantener la config viva `8/300/210/24` y `paper`; **no revertir a la original** (tiene peor punto y peor DD) y **no promover a real ni aplicar candidatas** sin forward. La original no es una mejora de rentabilidad; la manual es mejor en el punto, pero no es una mejora probada.

---

## 6. Mejoras priorizadas por impacto esperado en rentabilidad

Todas las cifras de esta sección se midieron sobre la base histórica `10/300/210/24` (no sobre la viva `8/300`) salvo donde se indique. Ninguna es adoptable con la evidencia actual; se ordenan por magnitud puntual, no por significación.

| Prioridad | Parámetro exacto y valor propuesto | Impacto puntual | Razón | Riesgo / coste | ¿Más datos? | Decisión |
|---:|---|---:|---|---|---|---|
| 0 | **No cambiar** `risk.max_contracts=8`, `risk.max_sl_ticks=300`, `setup=210`, `retest=24`, `tp_rr=2`, `or_retracement`/`touch`; mantener `paper` | — | La viva gana en el punto, pero el delta no es significativo y depende del fill | Renunciar a una mejora no confirmada; no se toca el bot | No | **Mantener** |
| 1 | `risk.min_stop_or_ratio`: **0,00 → 0,25** | 2× **+2.193,32** vs base; 43 ops / 3.630,20 / PF 1,86 / DD 1.706,58; 1× +1.786,66. Re-test qty=1: selección **+592,96 / +656,92**; interacción sizing **+1.193,70 / +1.536,40** | Mayor neto y menor DD en la muestra; es la mayor magnitud puntual; la selección sola también mejora PF/DD, pero solo explica ~30–33 % del delta dinámico | p dinámico 0,2388 / 0,3324; bootstrap de selección 1× p 0,0694 / 2× p 0,0460 (nominal, in-sample); W5+W6 ~80–83 % de la selección; no medido sobre la viva 8/300 | **Sí:** corrida sobre la viva, `next_open`, 2× y forward | **No adoptar; solo validar** |
| 2 | `risk.entry_exclusion_start="12:00"`, `risk.entry_exclusion_end="14:00"` | 2× **+1.749,50**; 46 ops / 3.186,38 / PF 1,58 / DD 1.880,10; 1× +1.478,00 | Segunda magnitud; mejor p de las ventanas (0,2080) | El bloque 12:00–12:30 tiene 9/9 stops y −2.007,26; el placebo ±30 min cambia el signo; **retirada por sobreajuste** | No es una propuesta válida | **Descartar** |
| 3 | `risk.entry_exclusion_start="11:30"`, `risk.entry_exclusion_end="12:30"` | 2× **+1.554,90**; 48 ops / 2.991,78 / PF 1,58 / DD 1.330,86; 1× +1.317,96 | Tercera magnitud; mejor DD de las ventanas | p 0,3364; W5 concentra ~65 % del delta; placebo cambia el signo; **retirada** | No es una propuesta válida | **Descartar** |
| 4 | P1: `risk.max_contracts=5`, `risk.max_sl_ticks=200` (con `setup=210`, `retest=24`) | 1× **−30,68**; 2× +170,14; DD 1.947,82 / 2.044,14 | No es una mejora de rentabilidad; es presupuesto de riesgo | Pierde a 1×; a 2× incumple PM5 (2.044,14 > 2.000); 46 ops; no es la viva | Sí, pero no prioritaria | **Rechazar como mejora** |

**Primera hipótesis si se decide invertir en validación:** `risk.min_stop_or_ratio=0,25`, pero **solo** sobre una copia de la config viva, con `execution.fill_model=next_open`, coste 1×/2×, W1–W6 y un forward pre-registrado. El re-test controlado de §7 acota la hipótesis: la selección aporta **+592,96 / +656,92**, pero ~2/3 del delta dinámico es interacción con el sizing y W5+W6 concentran ~80 %; sigue siendo una candidata a validar, no una propuesta adoptable.

**Guardarraíles que no dependen de un delta significativo:**

1. Mantener `live_enabled=false` y `mode=paper`; no promover a real.
2. Evaluar cualquier cambio con `next_open`; el `signal_price` actual es la mayor fuente de incertidumbre (+3.069,04 de neto y −723,64 de DD frente al fill comparable).
3. No abrir H1 y no usar las ventanas horarias retiradas como reglas.
4. El bootstrap por sesión a 2× ya está hecho en §7; repetirlo solo con datos forward, no con la misma muestra.

---

## 7. Re-test del filtro 0,25 con sizing controlado (qty=1)

**Diseño.** Para separar el efecto de **selección** del de **tamaño**, se repitieron W1–W6 con dos brazos nuevos sobre la misma base histórica `data/config.json` (`10/300/210/24`), no sobre la viva `8/300`. Ambos fuerzan `risk.max_contracts=1`, de modo que todas las operaciones tienen `qty=1`:

- `base_qty1`: base manual con `max_contracts=1`.
- `filter_qty1`: base manual + `risk.min_stop_or_ratio=0,25` con `max_contracts=1`.

Se usaron las mismas 6 ventanas (362 sesiones, 2025-01-10 a 2026-06-30), el mismo `execution.fill_model=next_open` y los mismos costes: 1× `0,62/lado + 1 tick`; 2× `1,24/lado + 2 ticks`. No se tocó la config viva, la DB ni el 8765; el holdout H1 no se abrió. El filtro aceptó **43 de 72** señales, todas con qty=1, `qty_zero=0`, y los IDs aceptados son subconjunto exacto de la base. JSON: `reports/backtest/_filter025_sizing_control_x1.json` y `_x2.json`; logs: `reports/backtest/logs/filter025_sizing_x1.log` y `_x2.log`.

### 7.1 Resultado con tamaño fijo

| Coste | Brazo | Ops | Neto | PF | DD | DD % | Avg R | Win rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1× | base qty=1 | 72 | 1.361,72 | 1,42 | 855,84 | 3,14 | 0,18 | 36,1 % |
| 1× | filtro 0,25 qty=1 | 43 | **1.954,68** | **1,86** | **685,40** | 2,55 | **0,48** | **48,8 %** |
| 2× | base qty=1 | 72 | 1.208,44 | 1,36 | 891,18 | 3,29 | 0,16 | 36,1 % |
| 2× | filtro 0,25 qty=1 | 43 | **1.865,36** | **1,81** | **707,30** | 2,64 | **0,46** | **48,8 %** |

La selección sola es positiva en los dos regímenes: +592,96 USD a 1× y +656,92 a 2×, con PF y win rate mejores y DD ~20 % menor. Las 29 señales rechazadas suman **−592,96** a 1× y **−656,92** a 2×, con avg R **−0,250 / −0,280** y PF **0,39 / 0,36**: el filtro no elimina ruido, elimina operaciones de expectativa negativa.

### 7.2 Selección frente a sizing

| Coste | Base dinámica | Filtro dinámico | Delta dinámico | Selección qty=1 | Interacción sizing | Selección % |
|---|---:|---:|---:|---:|---:|---:|
| 1× | 2.022,94 | 3.809,60 | +1.786,66 | **+592,96** | **+1.193,70** | 33,2 % |
| 2× | 1.436,88 | 3.630,20 | +2.193,32 | **+656,92** | **+1.536,40** | 30,0 % |

El filtro dinámico conserva a qty=1 solo el **51,3 % / 51,4 %** de su neto (1.954,68 de 3.809,60; 1.865,36 de 3.630,20). La interacción con sizing aporta **+1.854,92 / +1.764,84** al brazo filtrado, frente a **+661,22 / +228,44** al base. No es que el filtro compre más contratos: el qty medio baja de **3,74** en la base a **1,98** en el filtro; lo que hace el sizing es asignar tamaño a una muestra con mejor R y dejar fuera los trades de expectativa negativa.

El bootstrap por sesión del delta de selección (10.000 réplicas, bloques de 9 sesiones, 72 sesiones con operaciones) da:

- 1×: **+592,96**, IC95 % **[−46,81; +1.327,19]**, p **0,0694** (incluye cero).
- 2×: **+656,92**, IC95 % **[+7,93; +1.409,34]**, p **0,0460** (no incluye cero, nominal).

Es un bootstrap **post-hoc y in-sample**, sobre el PnL qty=1 derivado de los mismos trades; no corrige multiplicidad ni sustituye un forward pre-registrado. El p dinámico original a 2× sigue siendo **0,2388**; el de selección es menor porque el tamaño fijo reduce varianza, no porque la muestra sea independiente.

### 7.3 Concentración por ventana (qty=1)

| Ventana | Base 1× | Filtro 1× | Δ 1× | Base 2× | Filtro 2× | Δ 2× | Ops filtro |
|---|---:|---:|---:|---:|---:|---:|---:|
| W1 | 1.322,94 | 1.331,84 | +8,90 | 1.282,88 | 1.314,18 | +31,30 | 9 |
| W2 | 25,58 | 57,80 | +32,22 | 8,66 | 47,60 | +38,94 | 5 |
| W3 | −299,08 | −237,36 | +61,72 | −335,66 | −267,72 | +67,94 | 14 |
| W4 | 1.168,12 | 1.168,12 | 0,00 | 1.143,74 | 1.143,74 | 0,00 | 12 |
| W5 | −279,94 | 0,00 | +279,94 | −293,38 | 0,00 | +293,38 | 0 |
| W6 | −575,90 | −365,72 | +210,18 | −597,80 | −372,44 | +225,36 | 3 |

W5+W6 concentran el **82,7 % / 79,0 %** del delta de selección; W5 pasa a 0 operaciones (evita seis pérdidas; su base dinámica es −1.497,14 porque usa qty hasta 10, mientras que a qty=1 es −279,94) y W4 no cambia porque el filtro acepta las 12 operaciones. W3 y W6 siguen perdiendo incluso con el filtro. La selección es positiva, pero sigue siendo una muestra pequeña, concentrada y elegida in-sample.

**Lectura.** El re-test confirma que hay un efecto de selección positivo en la muestra, no solo un artefacto de tamaño: el filtro gana a qty=1, mejora PF/DD/win y rechaza 29 trades con expectativa negativa. Pero **~2/3 del delta dinámico es interacción con sizing**, no selección pura, y la parte de selección está concentrada en W5/W6 y no se ha probado sobre la viva `8/300` ni con `next_open`. **No cambia la decisión:** mantener `paper` y no adoptar el filtro; sigue siendo la prioridad 1 de validación, ahora con la expectativa acotada.

---

## 8. Integridad y trazabilidad

| Comprobación | Resultado |
|---|---|
| Config viva | SHA-256 `1b981d…`; sin cambios |
| `data/config.json` | SHA-256 `9bf4…`; sin cambios |
| Original física | `profiles/backtest_real/config.json` `8fd7…`; parche 150/12, sin escritura |
| DB 8765 | Consultas `mode=ro`, `PRAGMA query_only=ON`; 72 trades leídos; no se escribió |
| 8765 | PID **16016** sigue escuchando; no se reinició ni paró |
| 8766 | Sin listener; tarea `YEDBot-8766` sigue `Ready`; no se arrancó ni paró |
| Logs | Solo se leyeron; las peticiones GET pueden añadir líneas de acceso, pero no se cambió config ni DB |
| Holdout | H1 no leído; no se ejecutó forward |
| Re-test filtro 0,25 | qty=1; 72 base / 43 filtro; hashes de entrada sin cambios; sin DB ni holdout |
| Commit | Ninguno |

**Fuentes principales:** `reports/autoloop/live_manual_vs_original_20261126.json`, `live_vs_original_x2_20261126.json`, `live_vs_original_bootstrap_20261126.json`, `logs/current_vs_original_20261126.json`, `profiles/live_8765/yedbot.db`, `reports/autoloop/repro_concentracion_20261125T004249Z/trades_original.json`, `logs/server_8765_20261125.log`, `logs/server_8766.log`, `reports/backtest/_filter025_sizing_control_x1.json`, `_x2.json`, `_filter025_sizing_control_bootstrap.json`, `reports/backtest/_filter025_sizing_control_w1_w6.py`.

---

## 9. Cierre

La comparación cuantificada existe y está basada en datos reales del proyecto: **72 operaciones del 8765** y **38 operaciones originales** en la misma ventana, con PnL, PF, win rate, expectativa, DD, fees, duración y exposición. El veredicto es **manual más rentable en el punto observado, pero no demostrado como edge estable**, y la decisión es **no cambiar la config ni promover a real**. Las únicas mejoras con magnitud positiva son hipótesis que requieren más datos; las ventanas horarias quedan descartadas por sobreajuste. El re-test controlado del filtro 0,25 (§7) separa la selección (+593/+657) de la interacción con sizing (+1.194/+1.536) y confirma que hay selección positiva, pero no convierte la candidata en adoptable.
