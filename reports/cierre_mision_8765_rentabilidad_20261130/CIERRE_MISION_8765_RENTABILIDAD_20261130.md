# Cierre de misión 8765 — configuración manual, rentabilidad y mejoras

**Run:** `CIERRE-MISION-8765-20261130`  
**Fecha del informe:** 2026-11-30 (UTC)  
**Alcance:** solo lectura sobre el 8765: 7 peticiones GET, sin órdenes, sin reinicio, sin cambios de configuración y sin escribir en su DB. Los cálculos usan ledgers y artefactos ya congelados; no se reejecutó la estrategia.

## 0. Respuesta ejecutiva

1. **¿Es más rentable la configuración manual que la original?** En la contabilidad paper actual (`signal_price`), sí: 4.883,88 frente a 661,44 de neto. Pero esa cifra **no es una ventaja ejecutable demostrada**. Con el mejor comparable disponible (`next_open`) el manual queda en 1.481,62 frente a 661,44: delta +820,18 (124,0%), DD 2.054,46 frente a 1.967,82, p=0,501 e IC95% [-1.865,60; +3.018,68]. **Veredicto: superioridad contable, no superioridad ejecutable demostrada.**
2. **¿Qué mejoras priorizan rentabilidad?** Primero corregir la medición de fills (P0). Después, la única hipótesis de estrategia que merece una prueba pre-registrada es `retr30` (H1): +2.809,48 de neto frente a `next_open`. `tp30` (H2) tiene +2.036,54 en muestra pero OOS plano/negativo; `excl_1130` (H3) baja el DD a 811,48 pero su p=0,4268. Ninguna se adopta en el 8765.
3. **Decisión única:** mantener la config viva intacta; cambiar primero la vara de medición a `next_open`; no tocar `tp30`, `excl_1130`, el sizing ni el 8765 hasta que H1 pase un replay A/B pre-registrado y un forward separado.

## 1. Configuración real del 8765

### 1.1 Lectura viva y huellas

Lectura válida a las **2026-11-30T02:34:30Z** (21:34:30 ET del 2026-11-29), con **PID 16016**, proceso iniciado el 2026-11-25 17:16:56 -06:00, estado **stopped**, modo **paper**, instrumento **MNQ**, posición `null` y sesión de datos 2026-06-30. El motor estaba detenido: no se ejecutó estrategia ni se enviaron órdenes.

| Dato | Valor |
|---|---|
| Config body SHA256 | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| Settings canónicos SHA256 | `d23230b17d15ecaf4e118a8dfcfdc908da104bda117a81b9e772537e3f496eae` |
| Archivo de config SHA256 | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Tamaño del archivo | 2.391 bytes |
| DB / WAL / SHM antes | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` / `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626` / `3aeb90d237198f9a4e8ecd418060382c2284753f9000fb4c8ab83ca637320402` |
| DB / WAL / SHM después | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` / `310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626` / `3aeb90d237198f9a4e8ecd418060382c2284753f9000fb4c8ab83ca637320402` |
| Health | `ok` |
| Dataset | 362 sesiones; 2025-01-10 09:00 a 2026-06-30 15:59; hash `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |

Las **7** peticiones fueron GET y devolvieron HTTP **200**: health, config, status, stats, y una segunda lectura de config/status/stats. No hubo POST, PUT, PATCH ni DELETE.

### 1.2 Original establecida

La referencia documental es `docs/protocolo_backtest.lock.json`, SHA256 `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`, congelada el 2026-11-20. No es una configuración inferida: es el lock del protocolo con fill `next_open`, **5** contratos, SL **200** ticks, TP **3R**, referencia `or_mid`, trigger `close`, retest **12** ticks y validez **150** minutos.

### 1.3 Deltas parámetro a parámetro

Los 16 deltas efectivos (11 cambiados y 5 añadidos) se clasifican así. La columna «clase» permite separar lo que afecta a coste/fill, riesgo/tamaño, señal/entrada, salida o datos/replay; no se atribuye causalidad a los cambios de señal sin prueba.

| Parámetro | Original | Vivo 8765 | Estado | Clase |
|---|---:|---:|---|---|
| `execution.fill_model` | next_open | signal_price | CAMBIADO | coste_fill |
| `feed.csv_path` | data/real/bars_mnq_nq_es_1m.csv | data/bars.csv | CAMBIADO | datos_replay |
| `feed.replay_speed` | 2,5 | 8,0 | CAMBIADO | datos_replay |
| `feed.series_mode` | raw | adjusted | CAMBIADO | datos_replay |
| `risk.entry_exclusion_end` | — |  | AÑADIDO | riesgo_tamano |
| `risk.entry_exclusion_start` | — |  | AÑADIDO | riesgo_tamano |
| `risk.max_contracts` | 5 | 8 | CAMBIADO | riesgo_tamano |
| `risk.max_sl_ticks` | 200 | 300 | CAMBIADO | riesgo_tamano |
| `risk.min_stop_or_ratio` | — | 0,0 | AÑADIDO | riesgo_tamano |
| `strategy.entry_reference` | or_mid | or_retracement | CAMBIADO | senal_entrada |
| `strategy.entry_trigger` | close | touch | CAMBIADO | senal_entrada |
| `strategy.or_retracement_pct` | — | 0,382 | AÑADIDO | senal_entrada |
| `strategy.retest_depth` | — | 1,0 | AÑADIDO | senal_entrada |
| `strategy.retest_tolerance_ticks` | 12 | 24 | CAMBIADO | senal_entrada |
| `strategy.setup_validity_minutes` | 150 | 210 | CAMBIADO | senal_entrada |
| `strategy.tp_rr` | 3,0 | 2,0 | CAMBIADO | gestion_salida |

**Conteo del diff:** 16 deltas; 11 cambiados, 5 añadidos, 0 ausentes y 60 hojas iguales. Hay 76 hojas vivas frente a 71 originales.

| Clase | Deltas |
|---|---:|
| coste_fill | 1 |
| riesgo_tamano | 5 |
| senal_entrada | 6 |
| gestion_salida | 1 |
| datos_replay | 3 |

**Claves que no cambiaron:** fee **0,62** USD por contrato y lado, slippage **1** tick, tick value **0,50** USD, tick size **0,25**, sin fills parciales, capital inicial **25.000**, riesgo **1,0%** por trade, máximo **3** trades/día y **1** posición concurrente. El original y el manual comparten esa base de coste, pero **no** comparten fill ni reglas completas.

## 2. Veredicto de rentabilidad

### 2.1 Qué es comparable y qué no

- **Base de coste:** sí es comparable. Ambos ledgers usan fee 0,62/lado, tick value 0,50, tick size 0,25 y sin parciales. Es una identidad de coste, no una prueba de que la estrategia sea mejor.
- **Fill:** **no** es comparable en el headline. El manual vivo usa `signal_price`; la original usa `next_open`. El `signal_price` llena en un precio señalado que no necesariamente existió. El efecto medido es **3.069,04** USD.
- **Reglas:** **no** son iguales. Hay 16 deltas de configuración, incluidos fill, contratos, SL, TP, entrada y datos. No existe un par con el mismo fill y las mismas reglas; por eso el delta no se interpreta como causalidad.
- **Número de trades:** 72 manual frente a 38 original. También cambia la base de comparación: no es una muestra pareada.

### 2.2 Bloque NO comparable: contabilidad paper headline

| Ledger | Trades | Neto USD | DD USD | DD % | PF | Expectancy USD | Win % | Fees USD | Contratos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Manual 8765 (`signal_price`) | 72 | 4.883,88 | 1.330,82 | 4,77% | 1,55 | 67,83 | 47,22% | 295,12 | 238 |
| Original (`next_open`) | 38 | 661,44 | 1.967,82 | 7,14% | 1,13 | 17,41 | 31,58% | 178,56 | 144 |
| **Delta manual − original** | **+34** | **+4.222,44** | **-637,00** | **-2,37 pp** | **+0,42** | **+50,42** | **+15,64 pp** | **+116,56** | **+94** |

El delta contable es **+4.222,44** USD (**+638,37%**) y la expectancy sube **+50,42** USD (**+289,60%**). Es un resultado real del ledger paper, pero **no** aísla el efecto de las reglas ni del fill. La concentración también difiere: los 3 mejores trades del manual aportan **1.643,62** USD (**33,65%** del neto; sin ellos quedan **3.240,26**), mientras que en la original los 3 mejores aportan **2.121,12** y sin ellos el neto es **-1.459,68**.

### 2.3 Bloque comparable en fill, distinto en reglas: harness `next_open`

| Ledger | Trades | Neto USD | DD USD | DD % | PF | Expectancy USD | Win % | Fees USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Manual, mismo config, `next_open` | 72 | 1.481,62 | 2.054,46 | 7,78% | 1,17 | 20,58 | 47,22% | 262,88 |
| Original, `next_open` | 38 | 661,44 | 1.967,82 | 7,14% | 1,13 | 17,41 | 31,58% | 178,56 |
| **Delta** | **+34** | **+820,18** | **+86,64** | **+0,64 pp** | **+0,04** | **+3,17** | **+15,64 pp** | **+84,32** |

El neto comparable es **+820,18** USD (**+124,00%**), pero el DD **empeora 86,64** USD, la muestra no está pareada y el bootstrap da **p=0,501** con IC95% **[-1.865,60; +3.018,68]**. La diferencia es compatible con cero. **No se puede afirmar que el manual sea ejecutablemente superior.**

El **efecto fill** se calcula sobre el mismo config: `signal_price` **4.550,66** − `next_open` **1.481,62** = **3.069,04** USD; **42,63** USD/trade. Equivale al **78,91%** del delta signal_price−original y al **72,68%** del delta DB−original. De los 72 trades, **51** empeoran con `next_open`, **19** mejoran y **2** quedan iguales. El headline DB **4.883,88** no es el harness signal_price **4.550,66**: hay **333,22** de diferencia de sizing, no de fill.

### 2.4 Robustez de coste/fill con la matriz cerrada

La matriz `reports/cost_sensitivity_matrix_20261130/` tiene **45** celdas por ledger: fee **0,62/0,74/0,86/0,98/1,10**, MOC **0/1/2** ticks y slip **1/2/3** ticks. Es una matriz de sensibilidad del ledger **`signal_price` manual** y del original; **no** convierte el manual en ejecutable.

| Ledger | Neto base | Peor neto | Peor DD | Celdas neto>0 | Celdas DD≤2.000 | Pasan neto y DD | Suelo vs base | Peor coste |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Manual | 4.883,88 | 4.179,40 | 1.384,10 | 45/45 | 45/45 | 45/45 | 85,58% | 704,48 |
| Original | 661,44 | 240,20 | 2.095,10 | 45/45 | 12/45 | 12/45 | 36,31% | 421,24 |

**Lectura:** el manual conserva **85,58%** de su neto base en el peor vértice (fee 1,10, MOC 2, slip 3) y pasa **45/45** celdas; el original conserva **36,31%** y solo pasa **12/45**, porque **33** celdas incumplen el gate de DD 2.000. Ambos mantienen neto positivo en todas las celdas (**90**/​**90**), pero la diferencia relevante no es solo el neto: el original falla el DD en **26,67%** de los escenarios. El manual, en cambio, no falla ninguna celda de la matriz **bajo `signal_price`**. Esa última frase es la limitación: la matriz no corrige el fill y no demuestra el resultado `next_open`.

### 2.5 Frase de veredicto

**El manual es más rentable en la contabilidad paper actual (4.883,88 vs 661,44), pero no hay evidencia de que sea más rentable de forma ejecutable:** al pasar el mismo config a `next_open` el neto cae a 1.481,62, el delta frente al original es +820,18 con p=0,501 e IC que cruza cero, y el DD empeora. La diferencia headline está dominada por la construcción del ledger —fill y reglas—, no por una ventaja causal demostrada.

## 3. Propuestas priorizadas

Hay **4** propuestas: **3** de estrategia y **1** medición habilitante. Se ordenan por impacto en neto, pero solo H1 tiene evidencia suficientemente consistente para una primera validación. Ninguna se aplica al 8765 en este cierre.

| ID | Tipo | Cambio | Neto 1× | Δ neto vs `next_open` | Δ DD | Clase de evidencia |
|---|---|---|---:|---:|---:|---|
| P0 | Medición | `signal_price` → `next_open` como fill primario | — | — | — | determinista de medición |
| H1 | Estrategia | `or_retracement_pct` 0,382 → 0,30 | 4.291,10 | +2.809,48 | -371,04 | aproximada (hipótesis) |
| H2 | Estrategia | `tp_rr` 2,0 → 3,0 | 3.518,16 | +2.036,54 | -297,94 | aproximada (hipótesis) |
| H3 | Estrategia | excluir entradas 11:30–12:30 | 2.862,74 | +1.381,12 | -1.242,98 | aproximada (hipótesis) |

### P0 — Medir fills con `next_open` antes de rankear

**Mecanismo:** sustituir el fill primario `signal_price` por `next_open`. El precio señalado puede no haber existido; el open siguiente sí es una referencia ejecutable y elimina el sesgo de entrada del headline.

**Magnitud y cálculo:** `4.550,66` − `1.481,62` = **3.069,04** USD de efecto fill; **42,63** USD/trade. El headline DB `4.883,88` no es el harness signal_price `4.550,66`: los `333,22` restantes son sizing. El efecto fill representa **72,68%** del delta DB−original. **No es alpha:** es corrección de medición.

**Riesgo / escenario donde empeora:** el neto reportado baja de forma material; si se ignora, se toman decisiones de tamaño y riesgo sobre fills no ejecutables. El riesgo de la propuesta es de proceso, no de mercado.

**Prueba mínima y barata:** replay determinista sobre `data/bars.csv` con la misma config, `next_open`, 1× y 2×, comparando el ledger completo; no requiere el 8765 ni una orden. **Evidencia: determinista.**

### H1 — `retr30`: retroceso 0,382 → 0,30

**Mecanismo:** entrar antes en el retroceso del OR mejora el precio de entrada y el neto por unidad de riesgo, sin cambiar SL, TP ni sizing. La entrada sigue siendo `touch` y la referencia `or_retracement`; solo cambia la profundidad.

**Magnitud y cálculo:** neto **4.291,10** vs `next_open` **1.481,62** = **+2.809,48** USD; DD **1.683,42** vs **2.054,46** = **-371,04**. En 2×: **3.951,70** vs **1.014,74** = **+2.936,96**, DD **1.750,84**. OOS **+610,04** en **12** trades. Frente al headline signal_price, en cambio, es **-592,78**: no es una mejora sobre la contabilidad actual.

**Riesgo / escenario donde empeora:** se eligió entre variantes; p=**0,1396** e IC95% **[-962,15; +6.526,19]** incluye cero. Solo **12** trades OOS; la ventana W4 aporta **3.585,78** y W3 queda en **-1.354,60**. En 2× el DD queda cerca del gate. Puede empeorar en un régimen de continuación sin retroceso.

**Prueba mínima y barata:** pre-registrar un replay A/B `next_open` sobre datos congelados, 1×/2×, con N80≥**1.286,50** sesiones, OOS positivo, DD<2.000 y p<0,05; después forward separado. Sin tocar el 8765. **Evidencia: aproximada (hipótesis); el replay ya existe, pero no está validado ni auditado en fills.**

### H2 — `tp30`: TP 2R → 3R

**Mecanismo:** dejar correr los ganadores hasta 3R aumenta el tamaño medio de la cola derecha; el neto sube si el incremento de R compensa la menor tasa de acierto.

**Magnitud y cálculo:** neto **3.518,16** vs `next_open` **1.481,62** = **+2.036,54** USD; DD **1.756,52** vs **2.054,46** = **-297,94**. En 2×: **3.171,80**, DD **1.850,06**. OOS 1× **+1,00**; OOS 2× **-108,50**. Frente al headline signal_price es **-1.365,72**.

**Riesgo / escenario donde empeora:** p=**0,0998**; el OOS es plano en 1× y negativo en 2×; hay confound de qty entre regímenes y no hay 2× limpio. Si la cola de R no se materializa, baja la tasa de acierto y el neto. No debe promoverse por el resultado in-sample.

**Prueba mínima y barata:** replay A/B `next_open` con la misma qty, coste 1×/2×, OOS separado, comparación de distribución de R y DD, y auditoría de fills. Sin tocar el 8765. **Evidencia: aproximada (hipótesis).**

### H3 — `excl_1130`: excluir entradas 11:30–12:30

**Mecanismo:** evitar una franja con expectativa negativa reduce operaciones y, en la muestra, baja el DD. Es un filtro de frecuencia, no una mejora de entrada.

**Magnitud y cálculo:** neto **2.862,74** vs `next_open` **1.481,62** = **+1.381,12** USD; DD **811,48** vs **2.054,46** = **-1.242,98**. Quita **28** operaciones (quedan **44**), PF **1,74**. En 2×: **2.591,98** vs **1.014,74** = **+1.577,24**, DD **870,46**. Frente al headline signal_price es **-2.021,14**.

**Riesgo / escenario donde empeora:** filtro horario post-hoc; p=**0,4268** y en 2× p=**0,3718**; solo **4/6** ventanas positivas, con W1 **-282,60** y W4 **-790,04**. El N80 es **4.599,68** sesiones: demasiado caro para un efecto no significativo. Puede empeorar si la franja excluida concentra tendencias.

**Prueba mínima y barata:** A/B pre-registrado `next_open` sobre el mismo ledger, 1×/2×, **4/6** ventanas, p<0,05 y N80; auditar fills antes de cualquier forward. Sin tocar el 8765. **Evidencia: aproximada (hipótesis).**

## 4. Recomendación final única

**Mantener** la configuración viva del 8765 tal como está y **no reiniciarla** en este cierre. El resultado paper no justifica tocar producción. **Cambiar primero la medición**, no la estrategia: todo ranking debe hacerse con `next_open` y con el efecto fill separado del sizing. **Primera y única hipótesis a validar:** `retr30`, con replay A/B pre-registrado, 1×/2×, OOS, DD<2.000 y p<0,05; solo si pasa, un forward separado.

**No tocar todavía:** `tp30` (OOS plano/negativo), `excl_1130` (p=0,4268; N80 enorme), `max_contracts`, `max_sl_ticks`, `tp_rr`, `entry_exclusion`, `validity`, el feed y el 8765. No promover ninguna variante por el neto in-sample. Si no hay presupuesto para la validación, la decisión rentable es **no cambiar**.

## 5. Evidencia de solo lectura y no ejecución

| Control | Resultado |
|---|---|
| Peticiones | 7 GET; 0 mutaciones; HTTP 200 en todas |
| PID / arranque antes y después | 16016 / sin cambio |
| Config body y settings antes/después | `ca7629296abf3ee4…` / `d23230b17d15ecaf…` sin cambio |
| Archivo de config antes/después | `1b981d247b6ca6e8…` sin cambio |
| DB / WAL / SHM antes/después | `4b56cb4e36572b59…` / `310d859f40aee716…` / `3aeb90d237198f9a…` sin cambio |
| Estado / posición | `stopped` / `null` antes y después; sin órdenes |
| Invariantes de no mutación | 9/9 en `true` |
| Estrategia ejecutada | no | 
| DB abierta o escrita por el análisis | no | 

El análisis no abrió SQLite ni envió nada al 8765. La captura fue GET-only y el motor estaba detenido; por tanto no hubo trades nuevos, órdenes, cancelaciones ni cambios de estado. Los hashes de config, DB, WAL y SHM son idénticos antes y después.

## 6. Límites

- **No existe** un par con el mismo fill y las mismas reglas. El harness `next_open` corrige fill, pero conserva 16 deltas; el headline DB mezcla fill y sizing. Por eso el delta no es causal.
- No hay forward, ni papel con `next_open` en vivo, ni una muestra pareada. La matriz es de sensibilidad y el manual es `signal_price`; no prueba fills ejecutables.
- H1/H2/H3 son hipótesis in-sample. H1 tiene el mejor perfil, pero p=0,1396; H2 tiene OOS plano/negativo; H3 tiene p=0,4268 y N80 enorme. Ninguna debe promoverse sin la prueba pre-registrada.
- El resultado no es asesoramiento financiero. La decisión de riesgo y capital sigue siendo del operador.

## 7. Artefactos y reproducción

| Rol | Ruta | SHA256 |
|---|---|---|
| live_capture | `reports/cierre_mision_8765_rentabilidad_20261130/live_capture_8765_20261130.json` | `ce9bad21886890d0a5337b9cdaf80c46028352d87955ea46abbb9e0abfc56dff` |
| manual_ledger | `reports/auditoria_8765_viva_20261130/evidence/trades_all.json` | `ccb00dde25b969100deb54eca8f3199b02cbb3b1aeeb6bd183f6e74846fb1368` |
| original_ledger | `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| original_lock | `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| cost_matrix | `reports/cost_sensitivity_matrix_20261130/cost_sensitivity_matrix_20261130.json` | `f04e0955f3e5ccfc3aa311552fcc5c9ba15a365e547400d9ae434dd7eb6b4dca` |
| improvement_evidence | `reports/autoloop/improvement_proposals_20261126.json` | `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73` |
| fill_audit | `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| live_bootstrap | `reports/autoloop/live_base_bootstrap_20261126.json` | `ce1a74b3cfb9da52199601cce384d179d6e746d15bf63c71b767143935679c96` |
| stats_code | `server/stats.py` | `83528d0386c7644db3185fffca5bdfe9e3fde908f6767f92013d04b234749a62` |

Comandos de reproducción (sin tocar el 8765):

```bash
python reports/cierre_mision_8765_rentabilidad_20261130/build_cierre_mision_8765_20261130.py
python reports/cierre_mision_8765_rentabilidad_20261130/build_report_cierre_8765_20261130.py
python reports/cierre_mision_8765_rentabilidad_20261130/verify_cierre_mision_8765_20261130.py
python -m py_compile reports/cierre_mision_8765_rentabilidad_20261130/capture_live_8765_20261130.py reports/cierre_mision_8765_rentabilidad_20261130/build_cierre_mision_8765_20261130.py reports/cierre_mision_8765_rentabilidad_20261130/build_report_cierre_8765_20261130.py reports/cierre_mision_8765_rentabilidad_20261130/verify_cierre_mision_8765_20261130.py
sha256sum -c reports/cierre_mision_8765_rentabilidad_20261130/SHA256SUMS
```

El JSON maestro incorpora los hechos, propuestas y fuentes; los CSV `parameter_deltas_20261130.csv` y `proposals_20261130.csv` permiten revisar los deltas y el ranking. El verificador independiente vuelve a leer los ledgers, el lock, la captura, la matriz y las fuentes de propuestas, y falla si una cifra citada no coincide.

## 8. Resultado de la verificación

El verificador independiente cerró con **281/281** checks OK y **0** fallos; el detalle queda en `verification_cierre_8765_20261130.json`. No se declara OK ninguna comprobación que no haya pasado, y el `SHA256SUMS` permite reproducir la integridad de todos los artefactos.
