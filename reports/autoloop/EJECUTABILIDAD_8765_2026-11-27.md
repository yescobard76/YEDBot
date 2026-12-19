# ¿La viva 8/300 del 8765 es ejecutable o solo contable?

**Veredicto:** La viva conserva un edge pequeño con next_open, pero el intervalo del delta incluye cero y el límite conservador no supera a la original: la mayor parte del neto de señal es contable, no un edge ejecutable demostrado.

La viva sigue corriendo en el 8765 y no fue modificada, reiniciada ni consultada con escrituras. Este trabajo es histórico, read-only, sobre W1–W6 y `data/bars.csv`; no usa holdout, no crea variantes y no busca parámetros.

## 1. Pregunta y alcance

La pregunta es si el neto que muestra la config viva con `signal_price` es una rentabilidad ejecutable o un artefacto contable. Para responderla se comparan tres convenciones sobre el mismo ledger de señales de cada brazo:

1. **`signal_price`**: el precio de señal más un tick. Es el supuesto que sirve el 8765; es el techo contable, no una rentabilidad real.
2. **`next_open`**: la apertura de la vela de fill más un tick, con el harness que re-simula SL/TP. Es el contraste ejecutable principal.
3. **Límite pasivo**: orden al nivel de señal desde `entry_ts`, con fill rate y selección adversa medidos. Se prueban `touch` y `through` de un tick.

**Muestra:** 362 sesiones, 2025-01-10 a 2026-06-30, capital inicial 25.000,00 USD, coste 1x: comisión 0,62/lado, slippage 1 tick. Dataset `data/bars.csv`.

## 2. Protocolo reproducible

- **Brazos.** Viva: `profiles/live_8765/config.json` (8/300/210/24, TP2, `or_retracement`/`touch`, `signal_price`). Original: `profiles/backtest_real/config.json` con validez 150 y retest 12 (5/200, TP3, `or_mid`/`close`, `next_open`).
- **Ledger.** Se corre una vez `signal_price` por brazo. Esa corrida fija las señales y las salidas base; las tres convenciones usan exactamente las mismas señales. El `next_open` del harness conserva el mismo conjunto de señales (verificado: sí, en ambos brazos).
- **Límite.** La orden no se considera activa antes del `entry_ts` del ledger, la misma semántica conservadora de la auditoría de fills del 8765. `touch` exige tocar el nivel; `through` exige perforarlo un tick. El fill se modela al nivel límite, no en el open de mejora; la salida es la base, para aislar el efecto entrada. Las señales no llenadas no operan.
- **Bootstrap.** Percentil por sesión, 10.000 remuestreos, semilla 20261127; deltas con sesiones pareadas.
- **Restricciones.** Sin escritura de config/DB, sin tocar el proceso, sin holdout, sin promoción y sin búsqueda de parámetros.

### 2.1 Estado del 8765 (solo lectura)

El puerto 8765 sigue escuchando en `127.0.0.1:8765` con PID **16016** (iniciado 2026-11-25 17:16:56). `/api/health` respondió `ok`. La configuración servida por `/api/config` coincide con `profiles/live_8765/config.json`: **True**. No se reinició, no se envió ninguna escritura y no se modificó el proceso.

## 3. Neto, DD e intervalo por brazo y fill

| Brazo | Fill | Señales | Fills | Fill rate | Neto USD | PF | DD USD | IC95 neto |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Viva 8/300 | signal_price (contable) | 72 | 72 | 100,00% | 4.550,66 | 1,58 | 1.330,82 | [-401,02; 9.730,84] |
| Viva 8/300 | next_open (harness) | 72 | 72 | 100,00% | 1.481,62 | 1,17 | 2.054,46 | [-3.238,62; 6.233,50] |
| Viva 8/300 | límite touch | 72 | 62 | 86,11% | 974,26 | 1,13 | 1.991,50 | [-3.329,94; 5.520,44] |
| Viva 8/300 | límite through 1 tick | 72 | 62 | 86,11% | 974,26 | 1,13 | 1.991,50 | [-3.258,90; 5.572,00] |
| Original 5/200/150/12 | signal_price (contable) | 38 | 38 | 100,00% | 1.415,94 | 1,29 | 2.081,82 | [-2.629,84; 5.860,34] |
| Original 5/200/150/12 | next_open (harness) | 38 | 38 | 100,00% | 661,44 | 1,13 | 1.967,82 | [-3.190,46; 4.870,02] |
| Original 5/200/150/12 | límite touch | 38 | 33 | 86,84% | 1.584,72 | 1,39 | 1.484,46 | [-2.033,26; 5.668,12] |
| Original 5/200/150/12 | límite through 1 tick | 38 | 33 | 86,84% | 1.584,72 | 1,39 | 1.484,46 | [-2.144,34; 5.618,62] |

El neto con `signal_price` de la viva es el que sirve el proceso vivo (4.550,66 USD). No es el neto ejecutable: el propio harness con `next_open` da 1.481,62 USD y el DD sube de 1.330,82 a 2.054,46 USD.

### 3.1 Efecto fill y fracción de edge que desaparece

El edge se define como `neto viva − neto original` con el mismo fill y el mismo calendario. No se mezcla el neto de señal de la viva con el `next_open` de la original.

| Fill | Neto viva | Neto original | Edge | IC95 delta | Edge perdido vs señal |
|---|---:|---:|---:|---:|---:|
| signal_price (contable) | 4.550,66 | 1.415,94 | 3.134,72 | [-1.613,12; 7.931,14] | n/a |
| next_open (harness) | 1.481,62 | 661,44 | 820,18 | [-3.640,56; 5.402,56] | 73,84% |
| límite touch | 974,26 | 1.584,72 | -610,46 | [-4.630,72; 3.480,76] | 119,47% |
| límite through 1 tick | 974,26 | 1.584,72 | -610,46 | [-4.578,60; 3.405,14] | 119,47% |

**Fill de la viva:** `signal_price` → `next_open` cuesta 3.069,04 USD. En la original el mismo paso cuesta 754,50 USD. La mayor parte del edge bruto de la viva, por tanto, es efecto de fill.

La cifra anterior de **+3.889,22** mezclaba el neto de señal de la viva con el `next_open` de la original. Bajo el mismo fill, el edge de señal es **3.134,72 USD**; el de `next_open` es **820,18 USD**. Esa mezcla sobreestimaba el edge en 754,50 USD, exactamente el efecto de fill de la original.

### 3.2 Límite: fill rate y selección adversa

El límite se mide desde el `entry_ts` del ledger. El markout es el movimiento a 5 minutos desde el fill, en ticks por contrato; negativo significa selección adversa.

| Brazo | Regla | Señales | Fills | Fill rate | Neto señal | Neto llenadas | Neto no llenadas | Neto límite | Markout 5m | Markout 5m negativo | Demora media |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva 8/300 | touch | 72 | 62 | 86,11% | 4.550,66 | 885,74 | 3.664,92 | 974,26 | 7,63 ticks | 45,16% | 3,50 min |
| Viva 8/300 | through | 72 | 62 | 86,11% | 4.550,66 | 885,74 | 3.664,92 | 974,26 | 7,63 ticks | 45,16% | 3,50 min |
| Original 5/200/150/12 | touch | 38 | 33 | 86,84% | 1.415,94 | 1.523,72 | -107,78 | 1.584,72 | -10,27 ticks | 42,42% | 1,06 min |
| Original 5/200/150/12 | through | 38 | 33 | 86,84% | 1.415,94 | 1.523,72 | -107,78 | 1.584,72 | -13,55 ticks | 45,45% | 4,58 min |

La selección adversa no se deduce solo del markout: se cuantifica el neto que habrían dejado las señales no llenadas si se hubieran tomado a `signal_price`. Si ese neto es positivo y grande, el límite está seleccionando en contra.

En la viva, el límite `through` deja **10 señales sin llenar** (13,89% del total); esas señales habrían dejado **3.664,92 USD** a `signal_price` y el **90,00%** eran ganadoras. Esa es la selección adversa relevante: el límite no llena precisamente las señales que más aportaban.

`touch` y `through` coinciden en la viva porque, en esta muestra, todos los niveles que se tocan también se perforan al menos un tick antes de la salida. No son dos estrategias distintas: son dos exigencias de cola que, con estos datos, seleccionan el mismo subconjunto.

El markout medio de las señales llenadas es positivo, pero no mide el coste de las que no se llenan; por eso el test principal es el neto contrafactual de las 10 señales ausentes, no el markout condicionado al fill.

### 3.3 Mismo conjunto de señales (pareado)

La viva tiene 72 señales y la original 38; comparten 32 (44,44% de la viva y 84,21% de la original). En el subconjunto común se elimina la diferencia de selección de señales.

| Fill | Neto viva común | Neto original común | Delta | IC95 delta |
|---|---:|---:|---:|---:|
| signal_price (contable) | 253,22 | 2.723,18 | -2.469,96 | [-5.094,10; -135,74] |
| next_open (harness) | -661,56 | 2.019,18 | -2.680,74 | [-5.467,84; -195,42] |
| límite touch | 62,28 | 2.675,26 | -2.612,98 | [-5.168,64; -389,42] |
| límite through 1 tick | 62,28 | 2.675,26 | -2.612,98 | [-5.211,84; -384,94] |

Este bloque es el control decisivo: si la viva pierde en las señales comunes, el edge del agregado no viene de una mejor ejecución de las mismas señales, sino de señales extra que la original no toma.

### 3.4 next_open real frente al reprecio con salida fija

El `next_open` primario es el del harness, que re-simula las salidas. El reprecio con salida fija sirve para aislar el efecto entrada y no debe presentarse como el neto ejecutable.

| Brazo | next_open harness | next_open salida fija | Diferencia |
|---|---:|---:|---:|
| Viva | 1.481,62 | 1.732,16 | -250,54 |

## 4. Lectura

- El neto contable de la viva es **4.550,66 USD** con DD **1.330,82 USD**.
- Con `next_open` el neto cae a **1.481,62 USD** y el DD sube a **2.054,46 USD**; el edge frente a la original cae a **820,18 USD** y su IC95 ([-3.640,56; 5.402,56]) incluye cero.
- El límite `through` llena **86,11%** de las señales de la viva y deja **3.664,92 USD** de señales no llenadas; su neto es **974,26 USD** y el edge **-610,46 USD**.
- El DD ejecutable de la viva con `next_open` es **2.054,46 USD**, por encima de 2.000 y del DD de la original (1.967,82 USD). El límite baja el DD a **1.991,50 USD**, pero el edge sigue siendo **-610,46 USD**: el problema no es solo el drawdown, es que el edge no sobrevive.
- En las 32 señales comunes, la viva rinde **-2.680,74 USD** frente a la original con `next_open`: el signo se invierte y el intervalo no sostiene una ventaja de la viva.

## 5. Limitaciones

- El límite usa salida base fija; no re-simula SL/TP desde el nuevo fill. Es un reprecio conservador del efecto entrada, no un simulador de cola completa.
- No hay datos de libro, cola ni latencia: `touch` y `through` son cotas de fill, no una garantía de ejecución. El fill se asume al nivel límite, sin mejora por gap.
- El `next_open` del harness sigue siendo un modelo: no incluye rechazos, deslizamiento variable ni impacto. La conclusión es sobre el edge histórico, no sobre una cuenta real.
- La muestra es W1–W6 (desarrollo). No se usó el holdout y no se prueba generalización fuera de esa ventana. El bootstrap por sesión no corrige autocorrelación intra-día.
- El coste es 1× (0,62/lado, 1 tick). No se presenta una corrida 2×; el sentido de la conclusión no depende de abaratar el coste, pero un coste mayor solo empeora el neto ejecutable.
- La auditoría de la DB contaba 63 fills pasivos en la viva; este modelo exige el fill estrictamente antes de `exit_ts` y obtiene 62. La diferencia es una barra de salida y no cambia la conclusión; se reporta el criterio más conservador.

## 6. Reproducibilidad

```bash
python reports/autoloop/ejecutabilidad_8765_20261127.py
python reports/autoloop/render_ejecutabilidad_8765_20261127.py
python reports/autoloop/verify_ejecutabilidad_8765_20261127.py
```

| Artefacto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/autoloop/ejecutabilidad_8765_20261127.py` | `8491f3e87ee3bb1e4c7163704b651fc39afc3a11d4f2c383918b665777b53541` |
| `reports/autoloop/ejecutabilidad_8765_20261127.json` | `045ade86aca8887e1d73126024cb2ef31745b4570367306b661716b6e9dc0106` (modelo interno) |

El JSON contiene las filas por señal, los agregados por ventana, los intervalos, los diagnósticos de límite y el veredicto. El verificador recalcula las identidades y los hashes.

## 7. Conclusión

La viva conserva un edge pequeño con next_open, pero el intervalo del delta incluye cero y el límite conservador no supera a la original: la mayor parte del neto de señal es contable, no un edge ejecutable demostrado.

No se promociona ninguna variante nueva. La recomendación operativa, si se decide usar esta evidencia, es no tratar el neto de `signal_price` como rentabilidad ejecutable y exigir `next_open` (o mejor) en cualquier comparación de la viva contra la original.
