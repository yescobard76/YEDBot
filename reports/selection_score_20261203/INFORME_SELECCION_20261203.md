# Score de selección 8765 — W1–W4 / W5–W6

**Fecha:** 2026-12-03  
**Modelo:** `reports\selection_score_20261203\selection_model_20261203.json`  
**SHA-256 del modelo:** `6a9a9b146e2606b396fcd25b7cb1b303adc11985c47ecd1740f76c71dd4098b8`  
**SHA-256 de la validación:** `1f30e50f24416e447f32b3084baac0ac63c99aac1d032d9947be0809786162b5`  
**Umbral congelado:** `score > 0.0`  
**Alpha:** `30.0`

## 1. Respuesta corta

**Veredicto:** `mejora_parcial_oos_pero_sigue_negativo`. El filtro mejora el neto OOS en el punto y reduce el drawdown, pero el subconjunto filtrado sigue perdiendo y el R² LOO es <= 0; no se congela para forward.

| Split | Ops | Neto | PF | Win | Expectancy | Fees | DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| W1–W4, todas | 49 | 649.60 | 1.1008 | 44.9% | 13.26 | 167.40 | 2,676.36 |
| W1–W4, filtradas | 34 | 3,334.56 | 2.0996 | 58.82% | 98.08 | 100.44 | 1,076.14 |
| W5–W6, todas | 14 | -1,455.84 | 0.3712 | 21.43% | -103.99 | 50.84 | 1,717.60 |
| W5–W6, filtradas | 7 | -363.08 | 0.5982 | 28.57% | -51.87 | 21.08 | 659.20 |
| W5–W6, excluidas | 7 | -1,092.76 | 0.2258 | 14.29% | -156.11 | 29.76 | 1,092.76 |

Delta OOS (filtradas − todas): **1,092.76 USD**. Bootstrap por sesión: IC95 % [-1.14, 2,251.11], p 0.051.

El delta positivo reduce la pérdida; no convierte el ledger en rentable.

**Lectura:** el filtro mejora el neto y reduce el DD en W5–W6, pero el subconjunto que queda sigue perdiendo. El resultado es una mejora parcial, no un ledger rentable.

### W5–W6 por ventana

| Ventana | Todas ops | Todas neto | Filtradas ops | Filtradas neto | Delta |
|---|---:|---:|---:|---:|---:|
| W5 | 5 | -376.06 | 3 | -104.88 | 271.18 |
| W6 | 9 | -1,079.78 | 4 | -258.20 | 821.58 |

### W1–W6 completo (referencia, no OOS puro)

| Split | Ops | Neto | PF | Win | Expectancy | DD |
|---|---:|---:|---:|---:|---:|---:|
| W1–W6, todas | 63 | -806.24 | 0.908 | 39.68% | -12.80 | 2,676.36 |
| W1–W6, filtradas | 41 | 2,971.48 | 1.7549 | 53.66% | 72.48 | 1,076.14 |

La fila completa incluye W1–W4, que se usaron para ajustar el modelo; sirve para auditar el ajuste, **no** como validación.

### Configuración viva y procedencia

- **Proceso:** PID **16016**, `C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info`; endpoint `http://127.0.0.1:8765`, `status=stopped`, `mode=paper`.
- **Arranque:** `2026-11-25T23:16:56+00:00`; **mtime del fichero:** `2026-11-26T00:37:37+00:00`; mtime posterior al arranque: **True**.
- **Log del proceso:** línea 20: `INFO:     127.0.0.1:60941 - "PUT /api/config HTTP/1.1" 200 OK`.
- **Contraste endpoint/disco:** `/api/config.settings` == fichero: **True** (76/76 hojas); `/api/status.settings` == fichero: **True**.
- **SHA-256 de la config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; raw, snapshot y fuente del modelo con el mismo hash: **True**.
- **Config efectiva:** 8 contratos, SL 300 ticks, validez 210 min, retest 24 ticks, retroceso 0.382, entrada `or_retracement`/`touch`, TP 2.0R, fill `signal_price`, riesgo 1.0 %, 3 trades/día, 1 posición; `live_enabled=False`.

El proceso arrancó antes del mtime del fichero, pero **no está usando una config vieja**: `/api/config` devuelve `engine.settings`, no una relectura del fichero, y esa copia coincide 76/76 con el JSON. El log registra un `PUT /api/config 200`; ese endpoint es el camino que actualiza `engine.settings` y guarda el fichero (`server/engine.py:511-515`). El log no fecha el PUT, así que no se afirma que el mtime venga de ahí; lo que sí está medido es que el runtime actual y el disco son el mismo objeto 1b98.

La procedencia es consistente: el raw `[J]` declara la config 1b98, el modelo congelado declara la misma como fuente y el fichero actual tiene ese SHA. `data/config.json` (`9bf4f9c7…e29479f`) es un snapshot histórico y **no** es la config que genera estas cifras.

- **Diferencia con la original:** 9 hojas. Las económicas son `fill_model`, `max_contracts`, `max_sl_ticks`, `entry_reference`, `entry_trigger`, `retest_tolerance_ticks`, `setup_validity_minutes` y `tp_rr`; `feed.replay_speed` (8,0 vs 4,5) no cambia P&L.

### Comparativa con la original (ledger ejecutable)

| Brazo | Ops | Neto | PF | DD | OOS |
|---|---:|---:|---:|---:|---:|
| 8765 (live, 0,382) | 63 | -806.24 | 0.9080 | 2,676.36 | -1,455.84 |
| Original (0,50/medio) | 37 | 670.14 | 1.1348 | 1,967.82 | -1,886.74 |
| **Δ live − original** | **+26** | **-1,476.38** | **-0.2268** | **+708.54** | **+430.90** |

La live pierde **806,24 USD** con 63 ops, PF **0,9080** y DD **2.676,36**; la original gana **670,14 USD** con 37 ops, PF **1,1348** y DD **1.967,82**. El delta total es **−1.476,38 USD**. En OOS la live pierde **1.455,84** y la original **1.886,74**: la live mejora el tramo OOS en **+430,90**, pero **ambas siguen negativas**. El bootstrap del delta total da p **0,496** e incluye cero; no hay evidencia de que la live sea mejor en total.

Con all-in (latencia + slippage extra + MOC), la live queda en **−936,24** y la original en **+1.198,14**; el delta empeora a **−2.134,38**. La lectura decisiva no cambia: la config viva pierde frente a la original y no se promueve.

## 2. Cómo se construyó

- **Población:** 72 señales del brazo `lock` (0,382); 63 fills ejecutables.
- **Train:** W1–W4, 49 fills. **Validación:** W5–W6, 14 fills.
- **Target:** `r_multiple`. **Modelo:** ridge; alpha elegido por leave-one-window-out dentro de W1–W4.
- **Umbral:** `score > 0` (R esperado positivo), fijado antes de abrir W5–W6.
- **Holdout:** W5–W6 no se usó para ajustar el score ni el umbral; ya se había usado en la valoración canónica para elegir la vecindad 0,28–0,34. Esta validación es limpia para el score, no para todo el proceso previo.
- **Sin lookahead:** ATR y gap usan solo sesiones previas; SMT usa el `entry_reason` y la apertura de la sesión; OR/retest/stop salen del `meta`.
- **Sin tocar:** config, DB, proceso 8765, H1, forward o A/B. El P&L es el `next_open` persistido; no se re-simula.

### Features

| Feature | Definición | Coef. ridge |
|---|---|---:|
| `smt_pct` | dirección * ((NQ_signal/NQ_open - 1) - (ES_signal/ES_open - 1)) * 100; NQ/ES del entry_reason y apertura 09:00 ET | -0.0102 |
| `or_atr` | ancho del OR en ticks / (ATR14 de sesiones previas en ticks) | -0.1502 |
| `retest_or` | retest_distance_ticks / ancho del OR en ticks | -0.1289 |
| `stop_or` | stop_ticks / ancho del OR en ticks | +0.1414 |
| `hour` | hora decimal de entrada ET | +0.0036 |
| `gap_atr` | dirección * (apertura - cierre previo) / ATR14 previo | -0.2600 |

### Entrenamiento

- Alpha seleccionado: **30.0**.
- RMSE LOO: **1.426233**; RMSE nulo: **1.384505**; R² LOO: **-0.061186**.
- R² in-sample: **0.151487**; no es evidencia OOS.
- Scores positivos en train: **34** de 49.

La comparación clave es el RMSE LOO contra el RMSE nulo. Si el LOO no mejora al nulo, el score no demuestra skill predictivo aunque el in-sample R² sea positivo.

## 3. W5–W6: resultado congelado

- Filtradas: **7 ops**, **-363.08 USD**, PF **0.5982**, DD **659.20**.
- Todas: **14 ops**, **-1,455.84 USD**, PF **0.3712**, DD **1,717.60**.
- Excluidas: **7 ops**, **-1,092.76 USD**.
- Delta: **1,092.76 USD**.

## 4. Decisión

| Gate | Resultado |
|---|---|
| Mejora de neto OOS | True |
| Neto OOS positivo tras filtrar | False |
| Muestra mínima (>=5 ops filtradas) | True |
| Skill CV (R² LOO > 0) | False |
| **Congelar para forward** | **False** |

El modelo queda congelado como artefacto de auditoría (`reports\selection_score_20261203\selection_model_20261203.json`), pero **no se promueve**: no se aplica al 8765 ni se usa como filtro operativo. La razón principal es que el R² LOO es negativo y el OOS filtrado sigue perdiendo.

## 4.1 Mejoras priorizadas por impacto esperado

Criterio: primero corregir la causa que infla el P&L; después el neto medido, la evidencia OOS/validación y el riesgo de concentración. No se propone tocar el 8765 en este cierre; son hipótesis para un lock y un forward.

| # | Palanca | Tipo | Neto medido | OOS | Decisión |
|---:|---|---|---:|---:|---|
| 1 | Corregir ledger/benchmark | **Causa de la pérdida** | live -806.24 vs original +670.14; no suma P&L | live -1,455.84 vs original -1,886.74 | Adoptar como medición; no cambia órdenes |
| 2 | `0.33 next_open` + haircut (`retr33`) | Mejora medida, no validada | 4,406.18 (Δ +5,212.42 vs live) | +509.28 | Candidata; no promover |
| 3 | Forward A/B con lock | Gate, no P&L | — | — | Obligatorio antes de promover |
| 4 | Orden límite | Rechazada; no ataca la causa | total +7.219,34/+2.813,16; OOS 97,28/−412,00; fills ejecutables −381,08 | peor que live | No usar |
| 5 | Score de selección | **Solo reduce daño** | OOS -363.08 vs -1,455.84 (Δ +1,092.76) | -363.08 | No promover |

**1. Corregir el ledger/benchmark.** Esta es la **causa** de que la live parezca mejor de lo que es: 9 señales `never_fillable_before_exit` aportan **+2.287,86** al `next_open` y no son ejecutables. Al excluirlas, la live pasa de **+1.481,62** a **−806,24**; la original pasa de **+661,44** a **+670,14**. La comparación correcta es la ejecutable: **−1.476,38** para la live. El mecanismo no crea P&L: evita decidir sobre fills que no existen y explica por qué el resultado bruto no es una rentabilidad real. Es la palanca de mayor confianza y no requiere tocar la config.

**2. `0.33 next_open` + haircut.** Es la mayor mejora de neto medida: **4,406.18** frente a **-806.24** de la live, delta **+5,212.42**; OOS **+509.28**, PF **1.6575**, DD **1,724.38**. El mecanismo es doble: entra en el 33 % del OR y usa `next_open` con haircut, lo que cambia el precio de entrada y el conjunto de fills. No es promoción: la ventaja contra `retr30` es **+1,205.22** con p **0,2754**, y W4 aporta **3,783.32** de **4,406.18** (85.86 %). Sin forward no se justifica cambiar la config viva.

**3. Forward A/B.** No es una mejora de P&L; es el **gate** que falta. `retr33` mejora el total y el OOS en la muestra, pero no supera a `retr30` con significación (p 0,2754) y depende de W4. Antes de promover cualquier variante hace falta un lock prospectivo con las mismas reglas y comparación contra la original; sin él, el dinero esperado sigue sin demostrarse.

**4. Orden límite.** Aumenta el neto total en la muestra (hasta +2.813,16 vs live) pero **deteriora el OOS** (97,28 y −412,00 en las dos variantes) y deja los fills ejecutables en −381,08. No ataca la causa; empeora justo el tramo que decide. Se rechaza para producción.

**5. Score de selección.** Solo **reduce daño**: sube el OOS de −1.455,84 a −363,08 (Δ +1.092,76), pero el subconjunto filtrado sigue perdiendo, el R² LOO es **−0,0612** y el bootstrap p **0,051**. No hay skill predictivo; no se aplica al 8765 y no se cuenta como mejora de rentabilidad.

**Separación explícita:** la causa de la pérdida es el ledger no ejecutable (9 fills inexistentes, +2.287,86) y la concentración en W4; `retr33`/`retr34` son las únicas mejoras medidas del neto, pero no validadas fuera de muestra; el score solo reduce daño; la orden límite se rechaza. Ninguna propuesta autoriza a tocar el 8765 en este cierre.

## 5. Límites

- 49 operaciones de train y 14 de validación: potencia muy baja. El delta puntual de +1.092,76 USD tiene IC95 % que incluye cero (p=0,051); no es confirmatorio.
- W4 concentra **2.247,46 USD de los 649,60** del train (9 ops, 88,9 % de acierto); el modelo puede estar capturando ese régimen, y W5–W6 no lo repite.
- W5–W6 ya se habían usado para elegir 0,33/0,34 en la valoración canónica; el score no los usó para ajustar, pero no son un holdout nuevo del proceso completo.
- El score se entrena sobre la config 0,382. No se aplica aquí a `retr30`/`retr33`/`retr34`; sus ledgers por trade no están todos persistidos y mezclarlos sería otra hipótesis.
- El SMT es una confirmación binaria constante en esta muestra; la feature mide su **fuerza relativa**, no su presencia.
- El ATR es de sesiones previas, no un ATR intradía; el gap se mide sobre la serie ajustada para evitar saltos de roll.
- No hay forward ni H1. Cualquier promoción exige un lock y una muestra prospectiva; este resultado no autoriza a tocar el 8765.

## 6. Reproducción

```bash
python reports/selection_score_20261203/build_selection_score.py --train
python reports/selection_score_20261203/build_selection_score.py --validate
```

El primer comando escribe el modelo congelado y el dataset; el segundo solo lee ese modelo y evalúa W5–W6. No se ejecutó el A/B.

## 7. Artefactos

- `reports/selection_score_20261203/selection_model_20261203.json` — modelo congelado; no contiene métricas OOS. SHA-256 `6a9a9b146e2606b396fcd25b7cb1b303adc11985c47ecd1740f76c71dd4098b8`.
- `reports/selection_score_20261203/selection_dataset_20261203.json` — 72 señales con features y P&L; auditoría. SHA-256 `815de5a87ab2412887a6801a92c350fadee6ffb724fba59b9c1665ff452f4a55`.
- `reports/selection_score_20261203/selection_validation_20261203.json` — validación de holdout W5–W6, gates y bootstrap. SHA-256 `1f30e50f24416e447f32b3084baac0ac63c99aac1d032d9947be0809786162b5`.
- `reports/selection_score_20261203/build_selection_score.py` — reproducción; no toca config, DB, proceso 8765 ni A/B.
- `reports/selection_score_20261203/live_config_check_20261203.json` — captura read-only del proceso y del contraste endpoint/disco; SHA-256 `2f63ba5eb5b47203daf5244aba420ee47b55a37a88f3166022b48f2ffee92d3e`.
- `reports/selection_score_20261203/verify_live_config.py` — repite esa captura sin escribir config, DB ni tocar el proceso.
- `reports/selection_score_20261203/verify_selection_report.py` — relee el informe y falla si un hash, una cifra o una ruta no casan con los JSON.
- `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` — ledger ejecutable de la original (+670,14; OOS −1.886,74).
