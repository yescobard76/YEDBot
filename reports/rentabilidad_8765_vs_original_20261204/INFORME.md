# Rentabilidad de la viva 8765 frente a la original canónica — W1–W6

**Fecha:** 2026-12-04T13:18:45.618859+00:00  
**Feed:** `data/bars.csv`, `series_mode=adjusted`, `exclude_roll_sessions=true`; el mismo que produjo el ledger archivado de 38 ops.  
**Fill:** `execution.fill_model=next_open` en ambos brazos.  
**Alcance:** W1–W6, 362 sesiones, 2025-01-10 → 2026-06-30; H1 sellado.  
**Naturaleza:** backtest in-sample; no es forward.

## 1. Veredicto

**Veredicto:** la viva es **mejor en el punto estimado de rentabilidad bruta** (+820.18 USD; +124.0 % sobre el neto original; PF 1.17 vs 1.13; %win 47.22 vs 31.58), pero **peor en DD absoluto** (+86.64 USD; 2,054.46 vs 1,967.82) y **no distinguible de cero** (bootstrap p=0.73/0.74; IC95 % incluye 0). La ventaja **no** viene de las 32 señales comunes, donde la viva pierde -2,680.74 USD, sino de las señales solo-viva / no-original (+3,500.92 USD). Es cobertura, no mejor ejecución.

## 2. Métricas agregadas

| Brazo | Ops | Neto USD | PF | DD máx USD | DD % | %Win | Expectancy USD | Fees | Peor racha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original canónica 5/200/150/12 TP3 or_mid/close | 38 | 661.44 | 1.13 | 1,967.82 | 7.14% | 31.58% | 17.41 | 178.56 | 10 |
| Viva 8765 8/300/210/24 TP2 or_retracement/touch | 72 | 1,481.62 | 1.17 | 2,054.46 | 7.78% | 47.22% | 20.58 | 262.88 | 6 |

**Δ viva − original:** ops +34; neto +820.18 USD; PF +0.0400; DD +86.64 USD; %win +15.64 pp.

## 3. Δ por ventana

| Ventana | Ses. | Orig ops | Orig neto | Orig PF | Orig DD | Orig %win | Viva ops | Viva neto | Viva PF | Viva DD | Viva %win | Δ neto | Δ ops | Δ PF | Δ DD | Δ %win |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 8 | 364.82 | 1.35 | 619.42 | 50.00% | 19 | 359.88 | 1.13 | 1,391.80 | 47.37% | -4.94 | +11 | -0.2200 | +772.38 | -2.63 |
| W2 | 61 | 4 | 268.40 | 1.71 | 378.88 | 25.00% | 8 | 71.48 | 1.07 | 673.56 | 37.50% | -196.92 | +4 | -0.6400 | +294.68 | +12.50 |
| W3 | 63 | 9 | -110.46 | 0.92 | 1,084.80 | 22.22% | 18 | -883.72 | 0.65 | 1,816.06 | 38.89% | -773.26 | +9 | -0.2700 | +731.26 | +16.67 |
| W4 | 63 | 4 | 2,034.12 | — | 0.00 | 100.00% | 10 | 2,601.98 | 22.51 | 120.96 | 90.00% | +567.86 | +6 | — | +120.96 | -10.00 |
| W5 | 60 | 5 | -1,036.52 | 0.00 | 1,036.52 | 0.00% | 5 | -376.06 | 0.43 | 515.62 | 20.00% | +660.46 | +0 | +0.4300 | -520.90 | +20.00 |
| W6 | 61 | 8 | -858.92 | 0.27 | 931.30 | 12.50% | 12 | -291.94 | 0.82 | 787.36 | 41.67% | +566.98 | +4 | +0.5500 | -143.94 | +29.17 |

`Δ DD` positivo significa **más drawdown** (peor riesgo). Cada ventana se agrega con capital 25.000; el DD agregado es el de la curva de trades concatenados, no una curva continua con sizing arrastrado. `PF —` significa que la ventana no tuvo pérdidas y el PF no está definido; no es un cero.

## 4. Reconciliación firma a firma de `C_base`

**Reproduce exacto:** 38/38 firmas, mismos `signal_id`, entrada, salida, dirección, qty, precios, P&L y `exit_reason` (flotantes a `abs_tol=1e-9`; máximo |Δ| pnl=0, exit_price=0, entry_price=0).

Detalle fila a fila: `reports/rentabilidad_8765_vs_original_20261204/reconciliation.csv` (38 filas, todas `match=True`).

Esto responde la duda de roll: el ledger se reproduce con el mismo `data/bars.csv` cargado como adjusted, sin depender de otro ajuste. `C_raw`/`C_adj` no se corrieron, así que la sensibilidad de feed no se cuantifica aquí.

El ledger de 38 incluye la firma `2026-05-26-long-1779804000` con P&L -8,70, clasificada como no-fill en la secundaria del pre-registro; por eso 38 − 1 = 37 fills y 661,44 + 8,70 = 670,14. La reconciliación exacta incluye esa fila.

## 5. Señales comunes y bootstrap

- Señales comunes: **32** (cobertura original 84.2%, viva 44.4%).
- En esas señales comunes: original 2,019.18 USD (PF 1.56, DD 1,222.00); viva -661.56 USD (PF 0.86, DD 1,499.04).
- Contribución al Δ: comunes -2,680.74 USD; no comunes +3,500.92 USD (solo-viva +2,143.18 menos solo-original -1,357.74).
- Bootstrap del Δ de neto por sesión: punto +820.18 USD; semilla 20250102: IC95% [-3,646.70, +5,451.06], p=0.7266; semilla 20261121: IC95% [-3,704.77, +5,383.55], p=0.7354. ¿Incluye cero en ambas semillas? **sí**.

## 6. Lectura de rentabilidad y riesgo

En W1–W6, la viva 8/300/210/24 hace **72 ops** y **+1,481.62 USD** frente a **38 ops** y **+661.44 USD** de la original canónica: Δ neto **+820.18 USD** (+124.0 %). El PF pasa de **1.13** a **1.17** y el %win de **31.58 %** a **47.22 %**; el DD absoluto pasa de **1,967.82** a **2,054.46 USD** (+86.64; 7.14 % → 7.78 % sobre el pico de equity). El Δ neto **no se distingue de cero** en el bootstrap por sesión: semilla 20250102 IC95 % [-3,646.70, +5,451.06], p=0.7266; semilla 20261121 IC95 % [-3,704.77, +5,383.55], p=0.7354.

Por ventana, el Δ neto viva − original es: W1 -4.94; W2 -196.92; W3 -773.26; W4 +567.86; W5 +660.46; W6 +566.98. La viva gana en 3 de 6 ventanas y concentra el Δ en W4–W6; W3 es la peor. No es un edge distribuido.

En las **32 señales comunes**, la original hace **+2,019.18 USD** (PF 1.56, DD 1,222.00) y la viva **-661.56 USD** (PF 0.86, DD 1,499.04): Δ común **-2,680.74**. El agregado positivo sale de las señales no comunes: **+3,500.92** (solo-viva +2,143.18 menos solo-original -1,357.74). Por eso la ventaja es de **cobertura/frecuencia**, no de mejor ejecución en los trades compartidos.

**Lectura:** en rentabilidad, mejor en el punto estimado pero estadísticamente indistinguible de cero; en riesgo, peor en DD absoluto, aunque mejor en %win y en peor racha (6 vs 10) y con mejor neto/DD. No hay evidencia suficiente para declarar superior a la viva ni para cambiar el 8765. El fill audit tick/quote de las 72 señales sigue pendiente y ninguna conclusión de ejecución se sostiene sin él. El headline de la viva incluye 9 no-fills (+2.287,86) del audit 7+control; al excluirlos, ese audit da -806,24 en el feed roll-adjusted real (no es este `data/bars.csv`), así que la rentabilidad ejecutable no está demostrada.

## 7. Mejoras priorizadas

Ordenadas por impacto esperado en rentabilidad. Cada fila es **una palanca**, no un paquete. El efecto es el observado en los datos archivados o en la ablación indicada; no es una promesa forward.

| # | Palanca | Efecto estimado | Riesgo/coste | Test más barato | ¿Depende del audit 7+control? |
|---:|---|---:|---|---|---|
| 1 | Retroceso de entrada 0.382 → 0.33 del OR | Ablación same-feed: +4,948.30 USD (6,429.92 vs 1,481.62), PF 1.96 vs 1.17, DD 1,438.12 (-616.34), %win 51.39 vs 47.22; 72 ops. Tras excluir 7 no-fills del audit 7+control: 4.406,18 (+2.924,56 sobre L_base). | 7/72 no-fills (9,7 %); el techo 6.429,92 no es ejecutable. La mejora se concentra en W1/W4 y W3 sigue perdiendo (−804,48). | Ablación `L_retr33` same-feed ya corrida (coste 0); auditar tick/quote de las 72 señales y comparar 65/72. | Sí (7 no-fills; el neto ejecutable depende del audit). |
| 2 | Take profit 2R → 3R (TP3) | Ablación same-feed: +2,036.54 USD (3,518.16 vs 1,481.62), PF 1.38 vs 1.17, DD 1,756.52 (-297.94), %win 44.44 vs 47.22; 72 ops. | Baja el %win (44,4 vs 47,2) y W3 empeora (−1.071,22 vs −883,72); el P&L absoluto sigue sujeto a que las entradas se llenen. | Ablación `L_tp3` same-feed ya corrida; no requiere datos nuevos. | No para el signo de la salida; sí para el nivel absoluto. |
| 3 | Filtro de calidad `min_stop_or_ratio = 0.25` (sobre P2 10/200) | P2: 4.202,20 vs 2.471,78 = +1.730,42 USD; PF 4,25 vs 1,39; DD 946,38 vs 2.304,46 = −1.358,08; ops 46 → 17 (−29). | Elimina 63 % de las ops y deja W5/W6 sin trades; concentra en W1/W4. No está probado sobre la viva 8/300; puede ser sobreajuste de filtro. | Una corrida `L_base + min_stop_or_ratio=0,25` en `data/bars.csv` adjusted (~100 s); después, audit de fills de las 17 ops. | Sí (filtro de entrada; quedan 17 fills). |
| 4 | Tamaño máximo 8 → 5 contratos (solo riesgo) | Raw: +18,62 USD; DD −60,68; PF +0,01; 72 ops. Neto casi neutro. | Reduce el retorno absoluto y el tamaño; no mejora la rentabilidad, solo el DD. | Ablación `max_contracts=5` same-feed (~100 s). | No. |
| 5 | Stop máximo 300 → 200 ticks | Ablación same-feed: -1,468.36 USD (13.26 vs 1,481.62), PF 1.00 vs 1.17, DD 2,169.90 (+115.44), %win 43.75 vs 47.22; 48 ops. No adoptar. | Corta 24 ops y no compensa: el neto cae y el DD sube. | Ablación `L_sl200` same-feed ya corrida; no repetir. | No (ya descartada). |
| 6 | Frecuencia 210/24 → 150/12 (validez/retest original) | Raw: −2.515,36 USD (−1.033,74 vs 1.481,62); DD +693,56; 58 ops. No adoptar. | Menos ops y peor cola; no es una palanca de rentabilidad. | Archivado `viva_validity150`; no repetir. | No (ya descartada). |
| 7 | Entrada `or_mid`/`close` (la de la original) | Raw: −1.363,56 USD (118,06 vs 1.481,62); DD +492,08; 72 ops. No adoptar. | Destruye la ventaja de entrada de la viva; no es la palanca. | Archivado `viva_entry_orig`; no repetir. | Sí, pero ya está descartada. |

**Familia 0,30–0,34:** 0,33 es la primaria de la familia pre-registrada; 0,34 (+4.787,00 USD; DD −538,06) y 0,30 (+2.809,48; DD −371,04) son robustness/fallback. No se elige 0,33 por el máximo aislado ni se promociona ninguno sin la Puerta 2. Las filas 1–3 son las únicas mejoras de rentabilidad con efecto medido; las filas 4–7 son riesgo o palancas ya descartadas.

## 8. Límites

- Es un backtest **in-sample** de W1–W6; no es forward y no autoriza a declarar que la viva sea superior hacia adelante.
- El fill es `next_open` en ambos brazos. No se usó `signal_price`, no se compraron ticks ni se auditó tick/quote el fill de las 72 señales. El audit 7+control usa barras de 1 minuto y **no** sustituye la Puerta 2; esa pregunta sigue abierta.
- `C_raw` y `C_adj` no se corrieron en esta campaña; quedan como sensibilidades opcionales. No se afirma nada sobre su signo ni sobre una dependencia de roll.
- El neto de la viva es `next_open` e incluye las 72 señales; el audit 7+control marca 9 no-fills (+2.287,86) en la viva y, al excluirlos, deja -806,24 en el feed roll-adjusted real (no es este `data/bars.csv`). No se usa para el veredicto, pero impide afirmar que el headline sea rentabilidad ejecutable sin la Puerta 2.
- No se abrió H1, no se tocó el 8765, su config o su DB, y no se ejecutó replay en vivo.
- Las conclusiones de riesgo se limitan a DD y %win de la muestra; no hay test de significación fuerte con seis ventanas.

## 9. Reproducir

```bash
python reports/backtest/run_cbase_vs_manual_20261204.py --workers 6
python reports/backtest/run_one_lever_ablation_20261204.py --workers 6
```

