> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Informe final — configuración viva del 8765 frente a la original

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

> **Nota de consolidación (2026-11-26):** documento histórico de apoyo. La fuente canónica vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md`; este archivo se conserva por trazabilidad y no debe actualizarse como referencia.

**Fecha:** 2026-11-26  
**Alcance:** configuración manual que atiende el puerto 8765 en `127.0.0.1`, comparada con la original establecida `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open`.  
**Veredicto:** en punto, la configuración viva gana en neto, PF y RDD a la original en 1× y 2×; el delta 1× es **+3.889,22**, pero su IC95 % por sesión **[−687,32; +8.814,49]** incluye cero, así que el bootstrap no sostiene que el delta sea distinto de cero. A 2× no hay IC por sesión, solo una sensibilidad de 6 ventanas. No hay evidencia suficiente para promoverla a real. En las candidatas, `manual+0,25` es la primera por rentabilidad esperada, pero ningún IC95 % excluye cero; la ventana 12:00–14:00 es la que tiene mejor p/IC, no un cambio autorizado. P1 y `5/300`, medidas con el mismo bootstrap corregido, quedan descartadas: sus deltas 1× son −30,68 y −479,52, y sus deltas 2× +170,14 y −305,56.

## 1. Proceso vivo y evidencia de solo lectura

| Dato | Valor observado |
|---|---|
| PID | **16016** |
| Proceso | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Padre | PID 8524 |
| Inicio | 2026-11-25 17:16:56 (hora local de la máquina) |
| Puerto | `127.0.0.1:8765` |
| `/api/health` | `ok`, versión 1.0.0 |
| `/api/status` | `running`, `mode=paper`, `instrument=MNQ`, referencia NQ, comparación ES |
| Config efectiva | `profiles/live_8765/config.json`, hash `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| API vs fichero | `/api/config` coincide campo a campo con `profiles/live_8765/config.json` |
| Dataset | `data/bars.csv`, hash `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, 362 sesiones |
| Estado paper capturado | 48 operaciones, neto 2.319,26, PF 1,40, DD 1.330,82; el replay sigue avanzando, por lo que es una foto, no el agregado W1–W6 |

El bot sigue reproduciendo: la foto de la API y el conteo read-only de la DB pueden ser de momentos distintos y no se usan como agregado de la comparación. En la comprobación final del veredicto, la API ya mostraba **58 ops / 4.101,38 / DD 1.330,82** y sesión `2026-02-05`; el replay sigue avanzando. La comparación W1–W6 usa el dump completo de **72 ops / 4.550,66**, no la foto actual.

**Base de datos.** La API no publica `db_path` y la línea de comandos del proceso no muestra `YED_DB_PATH`; por tanto **la ruta exacta no es observable sin inspeccionar el entorno/handles del proceso**. La ruta candidata consistente con el perfil es `profiles/live_8765/yedbot.db`: existe, tiene un WAL activo y una consulta SQLite en modo `ro` encontró 50 operaciones en `trades` y 0 en `backtests`. Esa consulta fue de solo lectura; no se escribió ni se bloqueó la DB.

No se reinició, no se envió ningún `POST`/`PUT` y no se modificó el proceso. La comprobación de salud y configuración fue únicamente `GET`.

## 2. Parámetros efectivos de la configuración viva

| Grupo | Parámetro | Valor vivo |
|---|---|---|
| Instrumento | `instrument` / referencia / comparación | MNQ / NQ / ES |
| Ejecución | modo / broker / live | `paper` / `none` / `live_enabled=false` |
| ORB | ventana / zona / ancho máximo | 09:00–10:00 ET / `America/New_York` / 1,2 % |
| SMT | enabled / pivote / ventana / tolerancia | true / 5 / 60 min / 8 ticks |
| Estrategia | confirmación / ruptura | 15m / cierre confirmado, buffer 2 ticks |
| Estrategia | validez / retest / tolerancia | **210 min** / profundidad 1,0 / **24 ticks** |
| Estrategia | entrada / trigger | **or_retracement 0,382** / **touch** |
| Estrategia | stop / TP | estructural, buffer 4 ticks / **TP 2R** |
| Riesgo | capital / riesgo por operación | 25.000 / 1,0 % |
| Riesgo | contratos máximos / SL máximo | **8** / **300 ticks** |
| Riesgo | pérdida diaria / operaciones/día | 3,0 % / 3 |
| Riesgo | ventana / exclusiones | 09:00–15:30 / **ninguna** |
| Riesgo | cierre / cooldown | 15:55 / 5 min |
| Ejecución | tick / valor / punto | 0,25 / 0,50 USD / 2,00 USD |
| Ejecución | comisión / slippage | **0,62/lado** / 1 tick |
| Ejecución | fill / parciales | **`signal_price`** / desactivados |
| Feed | proveedor / serie / rolls | CSV / ajustada / excluye 6 roll sessions |
| Feed | replay | 8,0× |

## 3. Diff exacto frente a la configuración original

La original establecida se toma de `profiles/backtest_real/config.json` (hash `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f`) con el parche canónico de frecuencia de `reports/backtest/_manual_common.py`: `setup_validity_minutes=150` y `retest_tolerance_ticks=12`. El fichero físico de ese perfil contiene 210/24; el parche es el que fija la original 150/12.

| Parámetro | Original | Viva | Dónde se ve |
|---|---:|---:|---|
| `strategy.tp_rr` | **3,0** | **2,0** | `profiles/backtest_real/config.json` vs `profiles/live_8765/config.json`; `/api/config` |
| `strategy.entry_reference` | **or_mid** | **or_retracement** | ídem |
| `strategy.entry_trigger` | **close** | **touch** | ídem |
| `strategy.setup_validity_minutes` | **150** | **210** | original: parche `_manual_common.py`; viva: fichero/API |
| `strategy.retest_tolerance_ticks` | **12** | **24** | ídem |
| `risk.max_contracts` | **5** | **8** | ficheros/API |
| `risk.max_sl_ticks` | **200** | **300** | ficheros/API |
| `execution.fill_model` | **next_open** | **signal_price** | ficheros/API |
| `feed.replay_speed` | **4,5** | **8,0** | ficheros/API; **no es un parámetro de P&L**, solo velocidad de replay |

No hay otras diferencias efectivas entre ambas configuraciones. En particular, instrumento, SMT, ORB, riesgo por operación, ventana, exclusiones, comisiones y tick son iguales.

## 4. Método de cuantificación y límites

- **Harness aislado:** W1–W6, 362 sesiones, del 2025-01-10 al 2026-06-30; `data/config.json` como base de dataset y `data/bars.csv` como fuente.
- **1×:** comisión 0,62/lado + 1 tick.
- **2×:** comisión 1,24/lado + 2 ticks, reprecio completo (no una resta posterior); mismo motor y mismo dataset.
- **Variantes:** original canónica; viva real (`signal_price`); sensibilidad viva con `next_open`.
- **H1/holdout:** no se leyó ni se usó. El rango termina el 2026-06-30 y los artefactos declaran `holdout_used=false`.
- La corrida 1× es el artefacto ya validado de la comparación viva; la corrida 2× se reejecutó en un proceso nuevo con los tres brazos.
- **Incertidumbre:** el delta viva−original 1× tiene bootstrap por sesión en 6.1; el 2× solo tiene sensibilidad por ventana. Las candidatas tienen su propio bootstrap contra la base manual, separado de la comparación viva−original.

## 5. Resultados a coste 1×

| Configuración | Ops | Neto | PF | DD | RDD |
|---|---:|---:|---:|---:|---:|
| Original `5/200/150/12`, TP3, `next_open` | 38 | 661,44 | 1,13 | 1.967,82 | 0,3361 |
| **Viva** `8/300/210/24`, TP2, `signal_price` | **72** | **4.550,66** | **1,58** | **1.330,82** | **3,4194** |
| Δ viva − original | **+34** | **+3.889,22** | **+0,45** | **−637,00** | **+3,0833** |
| Viva con `next_open` (sensibilidad) | 72 | 1.481,62 | 1,17 | 2.054,46 | 0,7212 |
| Δ `next_open` − original | +34 | +820,18 | +0,04 | +86,64 | +0,3851 |

## 6. Resultados a coste 2×

| Configuración | Ops | Neto | PF | DD | RDD |
|---|---:|---:|---:|---:|---:|
| Original | 38 | 347,38 | 1,07 | 2.064,14 | 0,1683 |
| **Viva** `signal_price` | **72** | **3.954,80** | **1,49** | **1.371,14** | **2,8843** |
| Δ viva − original | **+34** | **+3.607,42** | **+0,42** | **−693,00** | **+2,7160** |
| Viva con `next_open` | 72 | 1.014,74 | 1,11 | 2.284,92 | 0,4441 |
| Δ `next_open` − original | +34 | +667,36 | +0,04 | +220,78 | +0,2758 |

**Impacto del coste 1× → 2×:** original −314,06 de neto, −0,06 PF, +96,32 DD y −0,1678 RDD; viva `signal_price` −595,86, −0,09, +40,32 y −0,5351; viva `next_open` −466,88, −0,06, +230,46 y −0,2771.

**Lectura.** La viva gana a la original en ambos regímenes, incluso con `next_open`, pero la diferencia entre `signal_price` y `next_open` es de **3.069,04** a 1× y **2.940,06** a 2×. Además, la viva `next_open` incumple PM5 a 2× (DD 2.284,92 > 2.000); la original también lo incumple (2.064,14). El resultado de la viva con `signal_price` no debe presentarse como rentabilidad ejecutable sin una validación de fills.

### 6.1 Incertidumbre del delta viva−original

El bootstrap de las candidatas no se reutiliza aquí: aquellas se comparan contra la base manual `10/300/210/24`, no contra la original. Para la comparación viva−original:

- **1×:** P&L por sesión reconstruido del `equity_curve` del artefacto 1× (72 trades viva, 38 original; suma verificada = 4.550,66 y 661,44), emparejado por sesión de salida ET.
- **2×:** no existe dump por sesión; solo netos por ventana. Por eso no se presenta un IC por sesión para 2×.
- **Bootstrap 1×:** 362 sesiones, bloque 20, 10.000 réplicas, seed `20250102`, IC percentil 95 %; misma construcción corregida del script (`último bloque recortado`).
- **Sensibilidad por ventana:** 6 ventanas, 10.000 réplicas, seed `20251126`; no es comparable con el bootstrap por sesión.
- **Artefacto:** `reports/autoloop/live_vs_original_bootstrap_20261126.json`, hash `b044c111129e2d9b148b3c28d7d9300b76b0d3bb29b807a8c0561b271a9bf7f9`; fuente 1× `logs/current_vs_original_20261126.json`.

| Comparación | Δ neto | IC95 % | p | Lectura |
|---|---:|---:|---:|---|
| **Viva 1× vs original, 362 sesiones** | **+3.889,22** | **[−687,32; +8.814,49]** | 0,0996 | **Incluye cero: no distingue** |
| Viva 1× vs original, 78 activas | +3.889,22 | [−1.080,48; +8.811,42] | 0,1296 | Incluye cero |
| Viva 1×, 6 ventanas | +3.889,22 | [1.235,46; +6.549,88] | 0,0022 | Sensibilidad, no comparable |
| Viva 2× vs original | +3.607,42 | n/d por sesión | n/d | Solo punto |
| Viva 2×, 6 ventanas | +3.607,42 | [1.064,22; +6.134,92] | 0,0024 | Sensibilidad, no comparable |

**Lo que sostiene y lo que no.** El bootstrap por sesión a 1× **no sostiene** que la viva bata a la original: el intervalo cruza cero y el p de 0,0996 no es significativo al 95 %. El bootstrap por ventana a 1× sí excluye cero, pero solo tiene 6 bloques y oculta la variación dentro de cada ventana; se reporta como sensibilidad, no como prueba principal. A 2× no hay IC por sesión: el punto +3.607,42 es positivo, pero no se le atribuye significación. La sensibilidad `next_open` (+820,18 a 1× y +667,36 a 2×) tampoco tiene IC por sesión en estos artefactos. Por tanto, la ventaja viva es una **magnitud puntual**, no un efecto establecido.

## 7. Mejoras priorizadas por rentabilidad

### Guardarraíles de alta confianza

1. **No promover la viva a real ni cambiar su configuración todavía.**  
   **Cambio:** mantener `profiles/live_8765/config.json` intacto y el 8765 en `paper`; no desplegar.  
   **Evidencia:** a 2× la viva `signal_price` da 3.954,80/DD 1.371,14, pero con `next_open` baja a 1.014,74/DD 2.284,92; la diferencia de fill es 2.940,06.  
   **Riesgo/coste:** nulo de implementación; se renuncia a una mejora no confirmada. **Confianza: alta.**

2. **Usar `next_open` como vara de decisión para cualquier cambio futuro.**  
   **Cambio:** evaluar toda propuesta con `execution.fill_model=next_open` antes de tocar el perfil vivo.  
   **Evidencia:** la propia viva 1× pasa de 4.550,66 a 1.481,62; a 2× de 3.954,80 a 1.014,74.  
   **Riesgo/coste:** reduce el neto reportado y puede convertir una propuesta en no adoptable; no cambia el bot. **Confianza: alta.**

3. **No adoptar P1 `5/200/210/24` como “mejora de rentabilidad”.**  
   **Cambio:** no llevar `max_contracts=5`, `max_sl_ticks=200`, TP3/or_mid/next_open a la viva.  
   **Evidencia:** 1× −30,68/DD 1.947,82; 2× +170,14/DD 2.044,14; incumple PM5 a 2× y no supera la puerta.  
   **Riesgo/coste:** reduce tamaño y cambia tres dimensiones a la vez; no hay evidencia de mejora. **Confianza: alta en el rechazo.**

### Candidatas que requieren validación adicional

La evidencia de las tres candidatas y de las dos descartadas procede de la base manual `10/300/210/24`, **no de la viva `8/300`**, y todos sus p-valores son no significativos. Las tres primeras son hipótesis para probar sobre la viva y forward; P1 y `5/300` se miden aquí solo para justificar su descarte.

| Prioridad | Cambio concreto | Evidencia numérica (1× / 2×) | Riesgo y coste | Confianza |
|---:|---|---|---|---|
| 1 | `risk.min_stop_or_ratio=0,25` | 3.809,60 / DD 1.660,04 / RDD 2,2949; 3.630,20 / DD 1.706,58 / RDD 2.1272; p 0,3324 / 0,2388 | Es el mayor neto histórico, pero no significativo; filtra entradas y no está probado sobre la viva | **Baja-media; validar** |
| 2 | `risk.entry_exclusion_start=12:00`, `entry_exclusion_end=14:00` | 3.500,94 / DD 1.835,30 / RDD 1,9076; 3.186,38 / DD 1.880,10 / RDD 1,6948; p 0,2794 / 0,2080 | Mejor p de las ventanas, pero 46 ops y sobreajuste posible; requiere corrida sobre la viva y forward | **Media; validar** |
| 3 | `risk.entry_exclusion_start=11:30`, `entry_exclusion_end=12:30` | 3.340,90 / DD 1.259,18 / RDD 2,6532; 2.991,78 / DD 1.330,86 / RDD 2,2480; p 0,4142 / 0,3364 | Mejor DD/RDD, pero concentración en W5 y baja significación; descartar si no supera el gate | **Baja; validar** |
| 4 | No cambiar a P1 ni a `5/300` | P1: 1× −30,68/DD 1.947,82; 2× +170,14/DD 2.044,14. `5/300`: 1× −479,52/DD 2.535,02; 2× −305,56/DD 2.642,54; IC y p en 7.1 | PM5 y peor perfil riesgo/retorno; no es una mejora de rentabilidad | **Alta en el rechazo** |

### 7.1 Bootstrap de bloques del delta

Ejecutado ahora sobre los dumps W1–W6, con la base manual `10/300/210/24` y **cinco variantes**: las tres candidatas y las dos configuraciones descartadas P1 `5/200/210/24` y `5/300`. El cálculo no re-simula ni toca el 8765: solo remuestrea el delta pareado ya observado con la misma ruta corregida.

- **Calendario:** 362 sesiones W1–W6.
- **Método:** bootstrap de bloques móviles circular, unidad sesión, pareado variante−base; bloque `ceil(sqrt(362)) = 20`; **10.000 réplicas**; seed `20250102`; IC percentil 95 %; p de dos colas por percentil.
- **Pareo y construcción:** delta por sesión de salida ET; los doce dumps (seis configuraciones × 1×/2×, incluida la base) no tienen desajustes entrada/salida. Cada réplica remuestrea exactamente **362** sesiones; el último bloque se recorta para no sumar 380. La sensibilidad activa usa sesiones con operaciones, no solo P&L distinto de cero.
- **Estadístico:** delta de neto total en USD; las sesiones sin operaciones aportan delta 0.
- **p:** percentil de dos colas; no es un p exacto y no está corregido por multiplicidad de las cinco variantes.
- **Artefacto:** `reports/autoloop/bootstrap_delta_candidates_20261126.json`, hash `c1e17b9d6205d6375fe68b776f71f91acd65b6a216c4c4ba5c7f6e323df506a0`.
- **Nota de alcance:** el artefacto previo `validacion_delta_cost_regimes_20261126.json` usaba 72 sesiones activas; este usa el calendario completo de 362 y repite el bootstrap a 1× y 2×.

| Variante | Δ neto 1× | IC95 % 1× (362 sesiones) | p 1× | Δ neto 2× | IC95 % 2× (362 sesiones) | p 2× | ¿El IC excluye 0? |
|---|---:|---:|---:|---:|---:|---:|---|
| `excl_1130_1230` | +1.317,96 | [−2.032,79; +4.463,96] | 0,4142 | +1.554,90 | [−1.810,29; +4.755,86] | 0,3364 | **No** |
| `excl_1200_1400` | +1.478,00 | [−1.275,88; +4.157,26] | 0,2794 | +1.749,50 | [−993,33; +4.460,26] | 0,2080 | **No** |
| `manual+0,25` (`stop_or_025`) | +1.786,66 | [−1.972,43; +5.265,76] | 0,3324 | +2.193,32 | [−1.561,53; +5.690,59] | 0,2388 | **No** |

Sensibilidad con solo las 72 sesiones activas (mismo bloque de 20):

| Variante | IC95 % 1× activas | p 1× | IC95 % 2× activas | p 2× | ¿Excluye 0? |
|---|---:|---:|---:|---:|---|
| `excl_1130_1230` | [−1.838,47; +4.468,21] | 0,4272 | [−1.605,04; +4.715,48] | 0,3462 | **No** |
| `excl_1200_1400` | [−1.454,60; +4.315,91] | 0,3364 | [−1.149,97; +4.559,50] | 0,2456 | **No** |
| `manual+0,25` | [−2.562,26; +5.945,56] | 0,4348 | [−2.115,28; +6.386,00] | 0,3390 | **No** |
| P1 `5/200/210/24` | [−1.771,81; +1.705,17] | 0,9694 | [−1.553,17; +1.896,79] | 0,8534 | **No** |
| `5/300` | [−2.095,32; +909,28] | 0,5728 | [−1.808,52; +1.003,52] | 0,7154 | **No** |

Las dos configuraciones descartadas se midieron con el mismo bootstrap corregido; se muestran aparte para no confundirlas con las candidatas:

| Variante | Δ neto 1× | IC95 % 1× (362) | p 1× | Δ neto 2× | IC95 % 2× (362) | p 2× | Neto/DD/RDD 1× → 2× |
|---|---:|---:|---:|---:|---:|---:|---|
| P1 `5/200/210/24` | −30,68 | [−2.708,45; +2.540,14] | 0,9978 | +170,14 | [−2.515,19; +2.751,93] | 0,8830 | 1.992,26/1.947,82/1.0228 → 1.607,02/2.044,14/0.7862 |
| `5/300` | −479,52 | [−1.910,07; +819,39] | 0,5118 | −305,56 | [−1.644,91; +953,46] | 0,6734 | 1.543,42/2.535,02/0.6088 → 1.131,32/2.642,54/0.4281 |

**Lectura del bootstrap:** ningún delta se distingue de cero al 95 % en 1× ni en 2×. Entre las tres candidatas, el intervalo más estrecho es `excl_1200_1400` a 1× (**[−1.275,88; +4.157,26]**); a 2× va de **−993,33 a +4.460,26**, y su p de 0,2080 tampoco es significativo. El mayor delta puntual, `manual+0,25` a 2×, tiene un intervalo amplio ([−1.561,53; +5.690,59]). La incertidumbre es del mismo orden que el efecto, así que **el bootstrap no autoriza ninguna de las tres mejoras**; las tres siguen siendo candidatas a validación, no cambios adoptables.

### 7.2 Orden por rentabilidad esperada y decisión

El orden siguiente usa el **delta neto puntual a 2×** como criterio de rentabilidad esperada; los IC son la puerta de incertidumbre, no el criterio de orden.

| Puesto | Mejora | Δ neto 2× | Neto 2× | IC95 % 2× | p 2× | Decisión |
|---:|---|---:|---:|---:|---:|---|
| **1** | `manual+0,25` (`risk.min_stop_or_ratio=0,25`) | **+2.193,32** | **3.630,20** | [−1.561,53; +5.690,59] | 0,2388 | **Primera candidata a validar; no adoptar** |
| **2** | `excl_1200_1400` | +1.749,50 | 3.186,38 | [−993,33; +4.460,26] | 0,2080 | Segunda; mejor p/IC y mejor respaldo |
| **3** | `excl_1130_1230` | +1.554,90 | 2.991,78 | [−1.810,29; +4.755,86] | 0,3364 | Tercera; no prioritaria |
| — | P1 `5/200/210/24` | +170,14 | 1.607,02 | [−2.515,19; +2.751,93] | 0,8830 | **Descartada** |
| — | `5/300` | −305,56 | 1.131,32 | [−1.644,91; +953,46] | 0,6734 | **Descartada** |

P1 y `5/300` están medidas en el **mismo artefacto y bootstrap corregido** que las candidatas. Se descartan porque P1 pierde −30,68 a 1×, solo suma +170,14 a 2× y su DD 2.044,14 incumple PM5; `5/300` pierde −479,52 y −305,56, con DD 2.535,02 y 2.642,54. No son una mejora de rentabilidad.

**Primera recomendación.** La recomendación operativa es **no cambiar la configuración viva** ni promoverla a real: el delta viva−original 1× no se distingue de cero y ninguna candidata pasa el bootstrap. La **primera mejora por rentabilidad esperada** es `manual+0,25`, porque tiene el mayor neto y delta puntual en 1× y 2×; se propone solo como primera hipótesis de validación, no como cambio autorizado. Si se exige el mejor respaldo de incertidumbre, `excl_1200_1400` es la segunda por neto y la primera por p/IC.

**Descartadas o no respaldadas.** P1 `5/200/210/24` y `5/300` quedan descartadas con las cifras vigentes: P1 pierde −30,68 a 1× y su 2× +170,14 queda por debajo de las tres candidatas, con DD 2.044,14 > 2.000; `5/300` pierde −479,52 y −305,56, con DD 2.535,02 y 2.642,54. `excl_1130_1230` no se descarta por completo, pero queda tercera y su IC es el más ancho; no se prioriza. Ninguna de las tres candidatas está respaldada por el bootstrap: todos los IC95 % incluyen cero.

### 7.3 Reprecio a coste x2 frente a la manual

Reprecio calculado sobre los dumps x2 completos de W1–W6, con el coste ya aplicado: **1,24/lado de comisión y 2 ticks de slippage**. La referencia es la base manual `10/300/210/24` en el mismo régimen x2.

| Configuración | Neto x2 | Δ neto vs manual | PF x2 | Δ PF | DD x2 | Δ DD | Lectura |
|---|---:|---:|---:|---:|---:|---:|---|
| Base manual | 1.436,88 | — | 1,15 | — | 3.023,82 | — | Referencia |
| `excl_1130_1230` | 2.991,78 | **+1.554,90** | 1,58 | **+0,43** | 1.330,86 | **−1.692,96** | Mejora neto, PF y DD |
| `excl_1200_1400` | 3.186,38 | **+1.749,50** | 1,58 | **+0,43** | 1.880,10 | **−1.143,72** | Mejora neto, PF y DD |

Un Δ DD negativo significa menos drawdown. Ambas exclusiones mejoran las tres métricas frente a la manual en x2; `excl_1200_1400` gana 194,60 más de neto, mientras que `excl_1130_1230` reduce el DD en 549,24 adicionales. No cambia la conclusión: sus IC95 % siguen incluyendo cero, así que son mejoras de punto, no adopciones respaldadas.

Fuente: dumps x2 `_delta_x2_manual_base.json`, `_delta_x2_excl_1130_1230.json` y `_delta_x2_excl_1200_1400.json`; agregados en `bootstrap_delta_candidates_20261126.json` (hash `c1e17b9d…`).

## 8. Auditoría de no intervención

- **8765:** PID 16016 y hora de inicio sin cambios; solo `GET` a `/api/health`, `/api/status` y `/api/config`; no se reinició ni se modificó.
- **Config:** hash vivo `1b981d…` antes y después de la corrida; no se escribió.
- **DB:** solo lectura; WAL activo; consulta `mode=ro` con 50 trades; no se escribió.
- **Bootstrap viva−original:** el runner nuevo solo leyó `logs/current_vs_original_20261126.json`, `live_vs_original_x2_20261126.json` y el calendario; no tocó el proceso, la config ni la DB.
- **Reprecio x2:** calculado desde los dumps x2 completos; no re-simuló, no tocó el 8765 ni accedió a H1.
- **Holdout H1:** no leído ni usado; W1–W6 termina el 2026-06-30.
- **Git:** sin commit ni push; `HEAD` sigue en `146d99b`.

## 9. Artefactos y hashes

| Artefacto | Uso | SHA-256 |
|---|---|---|
| `profiles/live_8765/config.json` | Config viva efectiva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `data/config.json` | Base del harness; no es la viva | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `profiles/backtest_real/config.json` | Original física + parche 150/12 | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `data/bars.csv` | Dataset W1–W6 | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/autoloop/8765_live_evidence_20261126.json` | Proceso, API, config y DB de solo lectura | `3827a9115bab72b1f426b7d701d6238def1eabdb39adff8566e2e7a6a5bcc07a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | Comparación 1× | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | Reprecio 2× | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` |
| `reports/autoloop/live_vs_original_final_20261126.json` | Consolidado y deltas | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |
| `logs/current_vs_original_20261126.json` | Fuente 1×: curvas de equity viva/original | `0b5c96beef78ac09b894adba0dea4cc12ed1d118dc6cd18b02ad4543c5c4b852` |
| `reports/autoloop/live_vs_original_bootstrap_20261126.json` | Bootstrap del delta viva−original | `b044c111129e2d9b148b3c28d7d9300b76b0d3bb29b807a8c0561b271a9bf7f9` |
| `reports/autoloop/run_live_vs_original_bootstrap.py` | Runner del bootstrap viva−original | `4953ccef63e88051720f03cfbc111eee7b4e2fa4d55eac0e10db784f3673eb9b` |
| `reports/autoloop/_delta_calendar.json` | Calendario W1–W6 de 362 sesiones | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| `reports/autoloop/bootstrap_delta_candidates_20261126.json` | Bootstrap de bloques, cinco variantes, 362 sesiones | `c1e17b9d6205d6375fe68b776f71f91acd65b6a216c4c4ba5c7f6e323df506a0` |
| `reports/autoloop/_delta_x2_manual_base.json` | Base manual x2, W1–W6 | `aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171` |
| `reports/autoloop/_delta_x2_excl_1130_1230.json` | `excl_1130_1230` x2, W1–W6 | `987d294060a1e932c644bf1b06fbd3c54c44fcf0954da234ab2124e7040d7b78` |
| `reports/autoloop/_delta_x2_excl_1200_1400.json` | `excl_1200_1400` x2, W1–W6 | `1ef255ce8e51262d951eb54c9ca0dbcd0b2325ff78294edcc5a3e6822439c9b5` |
| `research/validate_delta.py` | Script de dumps y bootstrap corregido | `c2a41606e706808913e9a19da781515d2dd0243b0886f19b2a3e0888fe47fe2c` |
| `reports/autoloop/run_live_vs_original_x2.py` | Runner x2 aislado | `d3e486d7497e26294cb5a553e8425c1ab47de341995a02882d7ccd08d581fee8` |
| `reports/autoloop/live_vs_original_x2_20261126.log` | Log de la corrida x2 | `0cfd539fedf57f9e6f1ff8d07943d1057390f6f7ee0972f4511f17dd7cab3bee` |

**Cierre.** En punto, la configuración viva es rentable frente a la original en la simulación, pero el delta 1× no se distingue de cero con el bootstrap por sesión ([−687,32; +8.814,49]) y el 2× no tiene IC por sesión, solo una sensibilidad de 6 ventanas. La ventaja depende además del supuesto de fill; `next_open` reduce el delta a +820,18/+667,36. En las candidatas, `manual+0,25` es la primera por rentabilidad esperada, pero ningún IC95 % excluye cero; `excl_1200_1400` es la mejor respaldada por incertidumbre. P1 y `5/300`, medidas con el mismo bootstrap, quedan descartadas: P1 pierde −30,68 a 1× y solo suma +170,14 a 2×; `5/300` pierde −479,52 y −305,56. No hay base para cambiar el 8765 hoy, las mejoras necesitan forward y H1 sigue sellado.

## 10. Veredicto final — MDE, normalización y decisión única

### 10.1 Identidad efectiva y discrepancias que importan

El 8765 es el proceso **PID 16016**, `uvicorn server.main:app --host 127.0.0.1 --port 8765`, en `paper`; `/api/health` responde `ok`, `/api/status` responde `running` y `/api/config` devuelve exactamente `profiles/live_8765/config.json` (`settings == file`, comprobado en esta pasada). El hash del fichero sigue siendo `1b981d…`; no se reinició ni se escribió.

| Dimensión | Valor efectivo |
|---|---|
| Variante | `8/300/210/24`: `max_contracts=8`, `max_sl_ticks=300`, `setup_validity_minutes=210`, `retest_tolerance_ticks=24` |
| Stop / TP | estructural, buffer 4 ticks / **TP 2R** |
| Entrada | `or_retracement` 0,382, trigger `touch` |
| Horarios excluidos | **ninguno**: `entry_exclusion_start=""`, `entry_exclusion_end=""` |
| Sizing / régimen | 1,0 % por operación, 1 posición, 3 ops/día, pérdida diaria 3 %, sin bloqueo por racha |
| Timeframe / símbolos | confirmación 15m, detección 1m; MNQ / NQ / ES |
| Ventana | ORB 09:00–10:00 ET, entradas 09:00–15:30, cierre 15:55 ET |
| Ejecución | `signal_price`, comisión 0,62/lado, slippage 1 tick; `live_enabled=false`, broker `none` |
| Feed | `data/bars.csv`, 362 sesiones, 151.530 velas 1m, replay 8,0× |

**Discrepancias comprobadas, no supuestas:**

1. **No hay exclusiones horarias activas.** `excl_1130_1230` y `excl_1200_1400` son candidatas hipotéticas del harness, no parámetros del 8765. Cualquier lectura de sus resultados como si estuvieran corriendo es incorrecta.
2. **La base de las candidatas no es la viva.** El bootstrap de candidatas compara contra la base manual `10/300/210/24`; la viva es `8/300`. Sus IC y MDE no son trasladables sin más a la viva.
3. **La original canónica no es el fichero físico tal cual.** `profiles/backtest_real/config.json` contiene 210/24; la original establecida es `5/200/150/12` con el parche en memoria de `_manual_common.py`. Si se lee el fichero sin el parche, se compara contra otra configuración.
4. **`/api/config.defaults` no es la configuración activa.** Muestra valores de la original (150/12, 5/200, `next_open`); la sección efectiva es `settings`, que coincide con la viva.
5. **La foto de la API se mueve.** La captura anterior era 48 ops / 2.319,26; la comprobación final, 58 ops / 4.101,38. La comparación usa el dump completo W1–W6 de 72 ops / 4.550,66, no esa foto parcial.
6. **La comparación no comparte el modelo de fill.** La viva usa `signal_price`; la original, `next_open`. La diferencia de fill aporta 3.069,04 (1×) y 2.940,06 (2×); no es una diferencia pura de estrategia.

### 10.2 Comparación normalizada, incluida la peor racha

Misma ventana W1–W6 (362 sesiones, 2025-01-10 a 2026-06-30), mismo dataset y mismo régimen de coste. La peor racha se calcula sobre la secuencia de P&L por operación del `equity_curve`; su importe coincide con el DD cuando la racha es el tramo que fija el máximo drawdown.

| Configuración | Ops | Neto | Expectancy/op | PF | DD USD | DD % | Peor racha | avg R | Neto/capital |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 1× | 38 | 661,44 | 17,41 | 1,13 | 1.967,82 | 7,141 % | **10 ops / −1.967,82** | 0,13 | 2,65 % |
| **Viva 1×** | **72** | **4.550,66** | **63,20** | **1,58** | **1.330,82** | **4,799 %** | **6 ops / −1.330,82** | **0,31** | **18,20 %** |
| Original 2× | 38 | 347,38 | 9,14 | 1,07 | 2.064,14 | 7,543 % | n/d | 0,11 | 1,39 % |
| **Viva 2×** | **72** | **3.954,80** | **54,93** | **1,49** | **1.371,14** | **4,993 %** | n/d | **0,29** | **15,82 %** |

Delta 1×: **+34 ops, +3.889,22 neto, +45,79 por operación, +0,45 PF, −637,00 DD, −4 ops de peor racha, +0,18 R y +15,56 pp de neto/capital**. Delta 2×: **+3.607,42 neto, +45,79 por operación, +0,42 PF, −693,00 DD y +0,18 R**.

A 2× no existe dump por operación: por eso la peor racha 2× se marca **n/d** y no se infiere del DD. El DD 2× sí está medido y es menor en la viva; la peor racha solo está verificada a 1×.

### 10.3 MDE: el delta observado no supera el ruido

El MDE se deriva del bootstrap por sesión 1× ya calculado (362 sesiones, bloque 20, 10.000 réplicas, seed `20250102`), usando el ancho del IC95 % para obtener el error estándar y **MDE80 = (1,959964 + 0,841621) × SE**. Es un MDE al 80 % de potencia, α = 0,05 bilateral, aproximación normal; no es un p exacto.

| Base | n | IC95 % del delta | SE | **MDE80** | Δ observado | Potencia al efecto observado | Sesiones necesarias para MDE80 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Todas las sesiones | 362 | [−687,32; +8.814,49] | 2.423,98 | **6.790,97** | **3.889,22** | 36,1 % | **1.104** (742 adicionales) |
| Solo activas | 78 | [−1.080,48; +8.811,42] | 2.523,49 | **7.069,77** | **3.889,22** | 33,8 % | **258** (180 adicionales) |

**Lectura obligatoria:** el delta 1× es solo el **57,3 %** del MDE80 con todas las sesiones (55,0 % con activas). El IC95 % incluye cero (p = 0,0996; activas p = 0,1296). Por tanto, **no se puede presentar como mejora probada**: está dentro del ruido. Los MDE80 ya calculados para las candidatas (43–48 ops, base manual) van de **4.080,57 a 6.075,89**; el delta vivo de 3.889,22 también queda por debajo del menor de ellos. Las candidatas, además, tienen IC95 % que incluyen cero (p 0,2080–0,4142).

**2×:** el punto +3.607,42 no tiene IC por sesión ni MDE propio. La sensibilidad de 6 ventanas ([+1.064,22; +6.134,92], p 0,0024) **no es un IC por sesión** y no se usa como prueba: trata seis bloques como independientes y oculta la variación interna. Para afirmar algo a 2× hace falta el dump por sesión y repetir el bootstrap; hoy no existe.

**Evidencia adicional necesaria:** para detectar un efecto del tamaño observado con 80 % de potencia harían falta ~**258 sesiones activas** (hoy 78) o ~**1.104 sesiones de calendario** (hoy 362), suponiendo que el efecto y la volatilidad se mantengan. Eso debe ser **forward/out-of-sample**, no otra pasada sobre W1–W6; H1 sigue sin usarse. Para 2×, primero hay que producir el P&L por sesión y después dimensionar; no se puede sustituir por la sensibilidad de 6 ventanas.

**Prueba de ejecución:** con `next_open`, la viva baja a 1.481,62 (1×) y 1.014,74 (2×); el delta frente a la original queda en +820,18 y +667,36, y el DD empeora (2.054,46 y 2.284,92 frente a 1.967,82 y 2.064,14). Es decir, la ventaja principal depende de que se ejecute al precio de señal. Sin esa validación, el resultado no es directamente ejecutable.

### 10.4 Mejoras ordenadas por rentabilidad esperada (todas hipótesis)

El efecto es el **delta puntual frente a la base manual `10/300/210/24`**, no frente a la viva; no es aditivo con el delta viva−original. Se ordena por delta neto 2×, que es el criterio de rentabilidad esperada, y se usa el IC/MDE como puerta de incertidumbre.

| Orden | Parámetro exacto | Δ neto 2× | Δ neto 1× | DD 2× / 1× | IC95 % 2× / p | MDE80 2× | Estatus |
|---:|---|---:|---:|---:|---:|---:|---|
| **1** | `risk.min_stop_or_ratio=0,25` | **+2.193,32** | +1.786,66 | 1.706,58 / 1.660,04 | [−1.561,53; +5.690,59] / 0,2388 | 6.075,89 | **Hipótesis**; mayor neto, pero 43 ops, W5 concentra 71,94 % del resultado y el filtro elimina 29 ops |
| **2** | `risk.entry_exclusion_start="12:00"`, `risk.entry_exclusion_end="14:00"` | +1.749,50 | +1.478,00 | 1.880,10 / 1.835,30 | [−993,33; +4.460,26] / 0,2080 | 4.080,57 | **Hipótesis**; mejor p/IC, 46 ops, 4/6 ventanas positivas; sigue bajo MDE |
| **3** | `risk.entry_exclusion_start="11:30"`, `risk.entry_exclusion_end="12:30"` | +1.554,90 | +1.317,96 | 1.330,86 / 1.259,18 | [−1.810,29; +4.755,86] / 0,3364 | 4.517,29 | **Hipótesis**; mejor DD, 48 ops, W5 concentra 64,58 %; sigue bajo MDE |
| — | `risk.max_contracts=5` (`5/300`) | −305,56 | −479,52 | 2.642,54 / 2.535,02 | [−1.644,91; +953,46] / 0,6734 | — | **Descartada**: pierde neto y empeora DD |
| — | P1 `max_contracts=5`, `max_sl_ticks=200` | +170,14 | −30,68 | 2.044,14 / 1.947,82 | [−2.515,19; +2.751,93] / 0,8830 | — | **Descartada**: pierde 1× y su 2× es marginal |

**Soportado por los datos:** solo la **medición in-sample** de la viva frente a la original (neto, expectancy, PF, DD y racha 1×). No está soportado que esa diferencia sea un efecto estable: el MDE es mayor que el delta y el IC incluye cero.

**Hipótesis, no mejoras probadas:** las tres primeras filas. Ninguna supera su MDE, todas tienen IC que incluyen cero, y fueron elegidas después de mirar W1–W6; el riesgo de sobreajuste es explícito. `stop_or_025` tiene el mayor punto, pero también la mayor dependencia de una sola ventana; `excl_1200` tiene el mejor p/IC; `excl_1130` el mejor DD.

### 10.5 Recomendación operativa única

**Mantener la configuración viva exactamente como está: `8/300/210/24`, TP 2R, `or_retracement` 0,382, `touch`, `signal_price`, sin exclusiones; en `paper`, sin promover a real y sin aplicar ninguna de las tres candidatas.**

Por qué:

1. **No revertir a la original:** en la misma ventana la original tiene menos neto (661,44 vs 4.550,66), peor PF (1,13 vs 1,58), más DD (1.967,82 vs 1.330,82) y peor racha (10 vs 6). No hay evidencia de que revertir mejore la rentabilidad; sería cambiar a un perfil observado peor.
2. **No aplicar las candidatas:** las tres ganan en punto, pero están por debajo de su MDE, sus IC95 % incluyen cero y están elegidas post hoc. Aplicarlas ahora sería convertir ruido en un cambio de producción.
3. **No promover a real:** la ventaja depende de `signal_price`; con `next_open` el delta cae a +820,18/+667,36 y el DD empeora. El 8765 debe seguir en paper.
4. **Sí recolectar evidencia:** congelar parámetros y acumular forward hasta ~258 sesiones activas (o ~1.104 de calendario) para que el efecto observado alcance el MDE80; producir el dump 2× por sesión; repetir con `next_open` como stress test. La primera hipótesis a validar, si se quiere una sola, es `risk.min_stop_or_ratio=0,25`, pero **no se adopta en esta pasada**.

**Cierre de no intervención:** esta pasada solo hizo `GET` a la API y lecturas de ficheros; no reinició el 8765, no escribió config, DB ni bot, no accedió a H1 y no hizo commit ni push. El proceso sigue `running`; la config sigue con hash `1b981d…`. Los resultados numéricos no cambiaron. Solo se actualizaron los metadatos de hash de `research/validate_delta.py` en este informe y en el verificador; no se tocaron cifras, config, DB ni el proceso 8765.
