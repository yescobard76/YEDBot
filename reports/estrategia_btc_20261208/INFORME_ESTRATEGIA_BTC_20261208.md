# Estrategia BTCUSDT perp — diseño, backtest y veredicto

**Fecha:** 2026-12-08 · **Instrumento:** BTCUSDT USDⓈ-M perpetual (Binance) · **Naturaleza:** estudio independiente; **no toca** el bot MNQ del puerto 8765.

## 0. Veredicto

**No hay una estrategia BTCUSDT promocionable a dinero real con esta evidencia.**

- **D1 (señal 1H / entrada 15m):** rechazada. 909 operaciones y **9.091,63 USD de fees** en la ventana 2022–2026; el neto es **−3.620,86 USD** y el OOS **−1.839,93**. El coste se come la señal.
- **D2 (tendencia 1D / señal 1D / entrada 4H):** es la única **baseline/familia** con OOS positivo, pero tiene **13 operaciones en validación y 13 en OOS**. No alcanza el mínimo pre-registrado de 20; el IC95% del neto OOS incluye cero. **No se promociona.**
- **D3 (tendencia 1D / señal 4H / entrada 15m):** sí tiene muestra (41 en validación, 85 en OOS), pero **falla OOS**: −6.201,67 USD, PF 0,59 y DD 7.391,46. Las variantes que pasan la validación también caen en OOS. **No se promociona.**

El mejor resultado medido es **D2 con stop 1,5 ATR** (`atr15`): OOS **+1.702,95**, PF **1,47**, DD **1.233,45**, pero con **13 operaciones** y un IC95% del neto OOS de **[-2.949,30; +7.069,80]** (bloques mensuales). Es un **candidato de investigación/paper**, no una estrategia validada. Si tu cuenta es de 10.000 USD, el riesgo medio por operación es **5,93%** del notional y el máximo **11,92%**; eso es demasiado para operar sin reducir tamaño.

## 1. Qué se diseñó y por qué

Las respuestas del usuario fijaron: **BTCUSDT perp en Binance**, **notional fijo**, **una sola pata direccional**. Los timeframes y la entrada/salida quedaron delegados; se eligieron así:

- **D1:** 4H tendencia, 1H señal Donchian, 15m ejecución. Es la combinación con más operaciones y menor latencia.
- **D2:** 1D tendencia, 1D señal Donchian, 4H ejecución. Es la combinación de swing lento, con menos ruido y menos costes.
- **D3:** 1D tendencia, 4H señal Donchian, 15m ejecución. Busca más muestra que D2 sin la frecuencia de D1.

Las tres usan **stop ATR**, **target R múltiplo**, **time stop**, una posición y funding real. Las reglas exactas y las variantes están pre-registradas antes de correr cada familia:

- `PRE_REGISTRO_ESTRATEGIA_BTC_20261208.md` (D1)
- `PRE_REGISTRO_D2_20261208.md`
- `PRE_REGISTRO_D3_20261208.md`

## 2. Datos, costes y método

| Elemento | Valor |
|---|---|
| Klines | Binance USDⓈ-M `BTCUSDT`, 15m, 2021-10-01 → 2026-11-30 UTC |
| Barras 15m | **181.152**; 0 gaps, 0 duplicados |
| Archivos mensuales | 62 ZIP; 8,6 MB |
| Funding | 5.385 observaciones 8h, 2022-01-01 → 2026-11-30; 0 gaps |
| Desarrollo | 2022-01-01 → 2023-12-31 (24 meses) |
| Validación | 2024-01-01 → 2024-12-31 (12 meses) |
| OOS | 2025-01-01 → 2026-11-30 (23 meses) |
| Tamaño | notional fijo **10.000 USDT**, una posición, 1×, sin compounding |
| Costes | taker **5 pb/lado**, slippage **2 pb/lado**, funding real |
| Fill | open de la barra de ejecución; stop-first si stop y target coinciden; gaps al open |
| Señal/entrada | D1: 15m de retardo; D2: 4h; D3: 15m. Verificado: **0 entradas anteriores a la señal** |

**No hay look-ahead en D2:** la vela diaria etiquetada 00:00 cierra al final de ese día; la señal se ejecuta al **día siguiente a las 04:00 UTC**, no a las 04:00 del mismo día. Esta corrección se aplicó antes de los resultados finales; el primer intento con sesgo se descartó.

La fuente es pública (`data.binance.vision`) y el funding es el histórico de Binance, no una constante. El detalle de integridad y hashes está en `EVIDENCIA_ESTRATEGIA_BTC_20261208.json`.

## 3. D1 — 1H señal / 15m ejecución: rechazada por costes

Baseline: 4H EMA50/200, Donchian 20 en 1H, entrada al siguiente open 15m, stop 1,5 ATR(1H), TP 3R, time stop 72h.

| Métrica | Desarrollo | Validación | OOS | Full 2022–2026 |
|---|---:|---:|---:|---:|
| Operaciones | 343 | 184 | 382 | 909 |
| Neto USD | −1.198,40 | −582,49 | −1.839,93 | **−3.620,86** |
| PF | 0,96 | 0,97 | 0,94 | 0,95 |
| DD USD | 4.998,20 | 3.035,30 | 4.685,84 | 6.221,84 |
| Fees USD | — | 1.841,68 | 3.818,52 | **9.091,63** |

El problema no es la dirección: es la **frecuencia**. 909 operaciones a 10k de notional generan **9.091,63 USD de fees** en la ventana evaluada 2022–2026; si se incluyen las **49 operaciones de warmup 2021** (+489,54 de fees), el total del artefacto es **9.581,18**. El bruto no alcanza a pagarlas. El pre-registro D2 cita 9.581,18 porque se redactó con el total del artefacto; la tabla de este informe usa la ventana evaluada, 9.091,63. El gate de desarrollo D1 (n≥30, neto>baseline, PF≥1,10, DD≤1,25×) se aplica además del gate de validación; ninguna variante D1 lo pasa. La mejor variante, `donchian55`, hace 518 operaciones y llega a **+900,32** en validación, pero su PF es **1,087** (por debajo del 1,10) y el OOS **+355,58 con PF 1,019**. No pasa la puerta. `long_only` mejora validación (+768,79) y pierde OOS (−2.368,43). **Ninguna variante D1 pasa la regla de selección.**

## 4. D2 — 1D tendencia / 1D señal / 4H ejecución: positiva, pero sin muestra

Baseline: EMA50/200 diaria, Donchian 20 diario, entrada al open 4H del día siguiente (04:00 UTC), stop 2,0 ATR(1D), TP 4R, time stop 20 días. `atr15` solo cambia el stop a **1,5 ATR**.

| Métrica | D2 baseline dev | D2 baseline val | D2 baseline OOS | D2 atr15 dev | D2 atr15 val | D2 atr15 OOS |
|---|---:|---:|---:|---:|---:|---:|
| Operaciones | 12 | 13 | 13 | 13 | 13 | 13 |
| Neto USD | +9.455,80 | +1.739,82 | +1.359,53 | +8.650,80 | **+3.751,30** | **+1.702,95** |
| PF | 7,97 | 1,27 | 1,28 | 3,99 | **2,15** | **1,47** |
| DD USD | 703,69 | 2.251,03 | 2.497,88 | 1.175,30 | 1.365,66 | **1.233,45** |
| Win rate | 83,3% | 38,5% | 38,5% | 69,2% | 46,2% | 46,2% |

**Full 2022–2026 (D2 atr15):** 39 operaciones, **+14.105,05 USD** (+141,1% sobre 10k), PF **2,44**, DD **1.365,66 (8,77%)**, fees 390,61, funding −995,39. El baseline full: +12.555,15, PF 2,00, DD 2.632,18.

### 4.1 La muestra no alcanza

La regla D2 exige **≥20 operaciones en validación**. El baseline y `atr15` tienen **13**; ninguna variante llega a 20 (la que más, `trend_off`, tiene 18 y es negativa). Por tanto **no hay candidata formal**: `atr15` es la mejor medición, no una promoción.

### 4.2 IC bootstrap

| Serie | Ventana | Neto | IC95% neto (bloques mensuales) | p mensual (neto ≤ 0) |
|---|---|---:|---|---:|
| D2 baseline | Validación | +1.739,82 | [−7.613,37; +11.514,66] | 0,369 |
| D2 baseline | OOS | +1.359,53 | [−3.993,70; +7.495,36] | 0,329 |
| D2 atr15 | Validación | +3.751,30 | [−4.034,26; +12.949,56] | 0,204 |
| D2 atr15 | OOS | +1.702,95 | **[−2.949,30; +7.069,80]** | **0,263** |
| D2 atr15 | Full | +14.105,05 | [+2.179,70; +26.757,39] | 0,009 |

El full es significativo, pero **el OOS no**. La diferencia `atr15 − baseline` en OOS es **+343,43**, IC95% **[−2.958,40; +3.305,02]**, p **0,403**: no se distingue de cero. En validación la diferencia es +2.011,48, IC **[-2.846,67; +7.278,38]**, p **0,214**.

### 4.3 Concentración y benchmark

- En OOS, `atr15` gana **+1.746,24 en cortos** y pierde **−43,28 en largos**. El resultado OOS es prácticamente todo del lado corto.
- En validación 2024, en cambio, **13/13 operaciones fueron largas** (+3.751,30). El edge cambia de lado según el régimen.
- Buy & hold 10k: dev **−8,7%**, validación **+119,9%**, OOS **−36,4%**, full **+28,6%**. La estrategia bate al hold en dev y OOS, pero **pierde claramente en validación**; no es un sustituto del beta.
- Riesgo por operación: medio **593,34 USD (5,93% del notional)**, máximo **1.191,90 (11,92%)**. El DD OOS es 9,53% del notional. Con 10k de cuenta, esto es riesgo de 6–12% por trade; no es un sizing de 1%.

## 5. D3 — 1D tendencia / 4H señal / 15m ejecución: muestra suficiente, OOS negativo

Baseline: EMA50/200 diaria, Donchian 20 en 4H, entrada al siguiente open 15m, stop 2,0 ATR(4H), TP 4R, time stop 5 días.

| Métrica | Desarrollo | Validación | OOS | Full 2022–2026 |
|---|---:|---:|---:|---:|
| Operaciones | 77 | 41 | 85 | 203 |
| Neto USD | +8.172,74 | +4.314,99 | **−6.201,67** | +6.286,06 |
| PF | 1,63 | 1,76 | **0,59** | 1,19 |
| DD USD | 1.525,69 | 1.180,48 | **7.391,46** | 7.391,46 |
| Fees USD | — | 412,62 | 850,61 | — |

Las siete variantes que pasan la validación (`atr25`, `tp3`, `tp5`, `trail2r`, `time3d`, `funding_filter`, `be1r`) **pierden todas en OOS**:

| Variante | Validación neto/PF | OOS neto/PF | OOS DD |
|---|---:|---:|---:|
| `be1r` (seleccionada por validación) | +5.889,43 / 2,69 | **−3.735,46 / 0,70** | 4.925,26 |
| `tp3` | +5.262,85 / 1,92 | −4.257,33 / 0,74 | 5.447,13 |
| `atr25` | +5.135,24 / 2,01 | −3.489,89 / 0,75 | 4.679,69 |
| `funding_filter` | +5.004,06 / 2,03 | −6.201,67 / 0,59 | 7.391,46 |
| `tp5` | +4.943,94 / 2,00 | −5.777,06 / 0,62 | 6.966,86 |
| `time3d` | +4.556,92 / 1,97 | −6.176,49 / 0,60 | 6.714,60 |
| `trail2r` | +4.487,80 / 1,96 | −3.726,65 / 0,73 | 4.743,52 |

La única variante con OOS positivo es `combo_long_slope`: **+116,99**, PF **1,03**, DD 1.649,97; no pasa PF ni neto de validación. **D3 se rechaza.**

## 6. Ranking de mejoras medidas (prioridad: rentabilidad)

Criterio: neto de **validación** de D2, que es la ventana de selección pre-registrada. No se ordena por OOS para no elegir con la respuesta. `Gate` = neto > baseline, PF ≥ 1,10, muestra ≥ 20 y DD ≤ 1,25× baseline.

| # | Mejora | Val neto | Val PF | Val DD | OOS neto | OOS PF | OOS DD | Gate |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | **D2 `atr15`** (stop 2,0→1,5 ATR) | +3.751,30 | 2,15 | 1.365,66 | +1.702,95 | 1,47 | 1.233,45 | **No: n=13** |
| 2 | D2 `tp5` (TP 4→5R) | +3.298,04 | 1,61 | 2.251,03 | +2.390,97 | 1,60 | 1.633,96 | No: n=12 |
| 3 | D2 `funding_filter` | +2.919,56 | 1,56 | 1.844,83 | +1.359,53 | 1,28 | 2.497,88 | No: n=12 |
| 4 | D2 `trail2r` | +2.172,11 | 1,51 | 1.800,46 | +1.662,71 | 1,49 | 1.633,96 | No: n=11 |
| 5 | D2 `baseline` | +1.739,82 | 1,27 | 2.251,03 | +1.359,53 | 1,28 | 2.497,88 | No: n=13 |
| 6 | D2 `be1r` | +1.472,91 | 1,23 | 2.320,26 | +1.678,59 | 1,38 | 2.497,88 | No: n=13 |
| — | D2 `time30` | +3.313,87 | 1,60 | **3.050,13** | +1.639,59 | 1,29 | 2.497,88 | No: DD |
| — | D2 `atr25` | +1.981,11 | 1,29 | **2.969,68** | +2.104,98 | 1,49 | 1.511,51 | No: DD |
| — | D2 `long_only` | +1.739,82 | 1,27 | 2.251,03 | **−604,64** | 0,74 | 1.510,96 | No: OOS |
| — | D2 `trend_off` | **−1.730,86** | 0,83 | 4.707,92 | +4.297,96 | 1,45 | 2.320,60 | No: val |
| — | D1 `donchian55` | +900,32 | **1,087** | 2.112,67 | +355,58 | 1,019 | 2.873,03 | No: PF |
| — | D3 `be1r` | +5.889,43 | 2,69 | 646,71 | **−3.735,46** | 0,70 | 4.925,26 | No: OOS |

**Lectura:** `atr15` es la mejora que más sube el neto de validación, pero no es demostrable: cambia el stop y el IC pareado incluye cero. `tp5` es la alternativa con mejor OOS, pero también tiene 12 operaciones y no pasa muestra. **No hay un #1 promocionable.**

## 7. Especificación para paper (no para live)

La única configuración que merece seguimiento es **D2 atr15**:

- **Tendencia:** EMA50 > EMA200 en diario (UTC) para largo; < para corto.
- **Señal:** cierre diario > máximo de las 20 velas diarias previas (largo); < mínimo de las 20 previas (corto).
- **Entrada:** market en el open 4H de las **04:00 UTC del día siguiente** al cierre diario. No entrar al cierre de la vela diaria.
- **Stop:** `1,5 × ATR14(diario)` desde el fill.
- **Target:** `4R`.
- **Time stop:** 20 días.
- **Tamaño:** notional fijo 10.000 USDT, una posición, 1×. Para una cuenta de 10k esto implica 6–12% de riesgo por trade; **no usar 10k de notional con 10k de capital**.
- **Costes:** taker 5 pb/lado + 2 pb slippage; funding real cada 8h.
- **Control:** una posición; sin pyramiding; sin reentrada en la misma barra; stop-first en velas ambiguas; cerrar al final de la muestra si queda abierta.
- **Riesgo de cuenta (paper):** el 10k es la unidad de investigación. Para operar en paper con capital de 10k, dimensionar a **1% de equity por trade**: `notional = 0,01 × equity / (stop_pct)`, con tope 10k. Con un stop típico de 6%, eso es ~1.700 USDT (con el máximo de 12%, ~840), no 10.000. Para usar 10k de notional hace falta una cuenta de ~100k.
- **Daily stop:** −3% de equity o −2R en el día; no abrir nuevas entradas hasta el siguiente 00:00 UTC.
- **Kill switch:** −15% desde el máximo de equity → parar el paper, revisar y no reanudar sin un pre-registro nuevo.
- **Rachas:** 3 pérdidas consecutivas → reducir el notional a la mitad; 5 → parar.
- **Registro:** signal_time, entry, stop, target, exit, fees, funding, equity y motivo de salida; mínimo 20 operaciones para evaluar.

**Estado:** paper/forward, no live. Para promoverla harían falta **≥20 operaciones fuera de muestra** con neto >0, PF ≥1,10 y DD ≤20% del notional. A ~0,57 operaciones/mes en OOS, 20 operaciones requieren ~35 meses; un forward de 6 meses no alcanza. Esa es la razón principal para no poner dinero.

## 8. Qué queda abierto

- **D2 atr15** es un candidato, no una estrategia validada. La muestra es demasiado pequeña y el OOS depende de los cortos.
- **D3** demuestra que aumentar la frecuencia a 4H no arregla el problema: la validación es positiva y el OOS es negativo.
- **D1** demuestra que bajar a 1H destruye el neto por fees.
- El siguiente paso racional no es optimizar más parámetros sobre estas mismas ventanas; es un **nuevo pre-registro** con una hipótesis distinta (por ejemplo, 4H con filtro de régimen y gestión de riesgo por volatilidad) o un **forward largo** de D2. No se recomienda live.

## 9. Verificación de no intervención

- `profiles/live_8765/config.json`: SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**, idéntico antes y después.
- Proceso 8765: PID **16016**, inicio **2026-11-25 17:16:56**, listener `127.0.0.1:8765`; modo `paper`, estado `stopped`, sin posición ni órdenes.
- No se reinició el 8765, no se lanzó forward/live y no se tocó la tarea programada.
- Los artefactos nuevos están en `reports/estrategia_btc_20261208/`; los datos/cachés en `var/btc_strategy_study/`. `var/` ya estaba sin trackear antes del estudio: **447 archivos preexistentes + 66 de este estudio = 513** y **no** está cubierto por `.gitignore`: se declara como dato local no trackeado, no como ignorado. `DATOS_SHA256_ESTRATEGIA_BTC_20261208.txt` fija los 66 archivos.
- No se modificó el contenido de `profiles/live_8765/config.json` (hash idéntico), no se reinició el proceso, no se abrió la DB para escritura y no se enviaron órdenes. `git status` sigue con **569 líneas**: 568 preexistentes (incluida `?? var/`) y una nueva (`?? reports/estrategia_btc_20261208/`). `.gitignore` ya tenía un cambio preexistente (`/archive/`); no se modificó en este estudio. Un snapshot completo de cada archivo preexistente no está disponible, pero la config y el proceso del bot son verificables por hash/PID.
- La verificación persistida, hashes y `sha256sum -c` están en `VERIFICACION_ESTRATEGIA_BTC_20261208.txt` y `SHA256SUMS_ESTRATEGIA_BTC_20261208.txt`. `VERIFICACION` se excluye del manifiesto para evitar autorreferencia; su hash se publica en la respuesta final.
- La comprobación independiente (`verify_btc_study.py`, 1.327 checks) reconstruye el close de la vela que genera cada señal desde los klines y lo compara con el valor usado por el backtest; no se limita a restar el retardo. Resultado: **0 errores**.

## 10. Límites

- No hay ticks, libro de órdenes, latencia variable ni impacto de mercado. El fill es open 4H/15m con slippage fijo.
- No se incluye un ejecutor de órdenes ni se conecta al 8765: el entregable es un estudio y una especificación paper; cualquier ejecución futura debe ser un proceso separado y autorizado.
- El funding es histórico, pero la liquidez y el spread de BTCUSDT pueden cambiar.
- D2 tiene 13 operaciones por ventana; el IC del OOS incluye cero. D3 tiene más muestra, pero falla OOS.
- El benchmark buy & hold no paga funding ni costes y no es una estrategia operativa; es solo contexto.
- Los resultados pasados no garantizan rentabilidad futura. **No se recomienda operar esta estrategia con dinero real.**

## 11. Archivos

- `INFORME_ESTRATEGIA_BTC_20261208.md` — este informe.
- `EVIDENCIA_ESTRATEGIA_BTC_20261208.json` — métricas, IC, hashes, integridad.
- `RESUMEN_VARIANTES.csv` — todas las variantes y sus métricas.
- `RESULTADOS_CRUDOS.json` (D1), `RESULTADOS_D2.json`, `RESULTADOS_D3.json`.
- `TRADES_D1_baseline.csv`, `TRADES_D2_baseline.csv`, `TRADES_D2_atr15.csv`, `TRADES_D3_baseline.csv`.
- `btc_strategy_study.py` y `build_btc_evidence.py` — reproducibilidad.
- `verify_btc_study.py` y `CONSISTENCIA_ESTRATEGIA_BTC_20261208.txt` — 1.327 checks de alineación, métricas e informe.
- `DATOS_SHA256_ESTRATEGIA_BTC_20261208.txt` — hashes de los 66 archivos de datos/caché del estudio.
- `PRE_REGISTRO_ESTRATEGIA_BTC_20261208.md`, `PRE_REGISTRO_D2_20261208.md`, `PRE_REGISTRO_D3_20261208.md`.
