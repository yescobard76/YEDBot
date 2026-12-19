# Plan de mejoras de la estrategia manual — priorizado por rentabilidad

**Fecha:** 2026-12-02. **Fuente:** ledger `reports/autoloop/improvement_proposals_20261126.json`, variantes `live_next_open` (72), `live_signal_price` (72, solo referencia) y `original_next_open` (38). **Base:** 362 sesiones, W1-W6, 2025-01-10..2026-06-30.

> **Solo lectura.** No se consultó el 8765 por HTTP, no se abrió ni escribió su DB, no se leyó ni escribió config, no se reinició el proceso, no se ejecutó el motor y no se hizo commit. No hay holdout: todo es in-sample y no se promociona nada.

## Veredicto

El manual gana **+820,18 USD** en el total (1.481,62 vs 661,44), pero **pierde 2.680,74 USD en las 32 señales comunes** (-661,56 vs 2.019,18). La ventaja agregada es cobertura: las 40 solo-manual aportan **+2.143,18** y las 6 solo-original restan **-1.357,74**, un efecto de **+3.500,92**.

La palanca con mayor efecto contable es el **sizing fijo 250 USD / cap 2**: lleva el común de **-661,56** a **303,86** (**+965,42**) y el total de **1.481,62** a **1.915,32** (**+433,70**). Es un escenario in-sample, no una estrategia validada. La salida solo tiene un techo de **+349,40** en el común: aun capturando el 100% del MFE observado de las ganadoras, el común quedaría **-312,16**. La cobertura de las 40 sostiene el agregado; filtrar tardías añade **+335,88** pero recorta 27/40 señales.

## 1. Base re-verificada

| Brazo / bloque | n | Neto USD | PF USD | Win rate | Expectancy USD |
|---|---|---|---|---|---|
| Manual total | 72 | 1.481,62 | 1,1691 | 47,22 % | +20,58 |
| Original total | 38 | 661,44 | 1,1328 | 31,58 % | +17,41 |
| Común manual | 32 | -661,56 | 0,8601 | 37,50 % | -20,67 |
| Común original | 32 | 2.019,18 | 1,5574 | 37,50 % | +63,10 |
| Solo manual | 40 | 2.143,18 | 1,5317 | 55,00 % | +53,58 |
| Solo original | 6 | -1.357,74 | 0,0000 | 0,00 % | -226,29 |

| Puente | USD |
|---|---|
| Manual total | 1.481,62 |
| Original total | 661,44 |
| Δ manual−original | +820,18 |
| Δ común | -2.680,74 |
| Δ solo-manual | +2.143,18 |
| Δ solo-original | +1.357,74 |
| Cobertura/frecuencia | +3.500,92 |
| Chequeo común + cobertura | +820,18 |

Los totales cuadran con el informe de descomposición: **1.481,62** manual, **661,44** original, **32** comunes **−661,56** vs **2.019,18**. El script falla si dejan de cuadrar.

Con `live_signal_price` el común manual sería **253,22** (PF **1,0590**), aún **-1.765,96** contra la original; se reporta solo como referencia y no se usa para las propuestas.

## 2. Palanca 1 — sizing: la asimetría es contable y se puede corregir

El común manual usa **94 contratos** en 32 trades (media **2,938**), con media **2,500** en ganadoras y **3,200** en perdedoras; la correlación qty-PnL es **-0,287**. Por eso el R positivo (**+0,0641R/trade**) se vuelve USD negativo (**-20,67/trade**).

El qty actual es inverso al ancho del stop (más contratos cuando el stop es más estrecho), no a una calidad predictiva. El fijo 250/cap2 corta esa asociación; la calidad ex-ante no está en el ledger.

| Escenario común | qty total | Neto USD | Δ vs actual | PF | DD |
|---|---|---|---|---|---|
| Actual dinámico | 94 | -661,56 | — | 0,8601 | — |
| 1 contrato por trade | 32 | 170,32 | +831,88 | — | — |
| Fijo 250 / cap 2 | 61 | 303,86 | +965,42 | 1,0967 | 1.006,88 |

El fijo 250/cap2 se calcula con `risk_per_contract = max(abs(signal_entry − stop)/0,25, 1) × 0,5` y `qty = max(1, min(2, floor(250 / risk)))`; usa **61 contratos** en el común (29 trades a 2 y 3 a 1).

**Impacto contable:** común **+965,42** (-661,56 → 303,86); total **+433,70** (1.481,62 → 1.915,32). El total no sube los +965,42 del común porque el bloque solo-manual cae **-531,72** (2.143,18 → 1.611,46); el fijo también recorta sus ganadoras. El total fijo **1.915,32** coincide exactamente con la matriz del Paso 7, PF **1,3150** (1,32 redondeado) y DD **1.415,76**.

**Lo que no es contable:** aplicar el fijo solo al común daría +965,42 en el total, pero “común” se conoce después de ver ambos brazos; no es una regla ejecutable. Un sizing por calidad ex-ante no está medido: el ledger no tiene un score de calidad y usar `entry_delay` o `stop_ratio` sería post hoc. Esa variante queda como hipótesis sin cifra.

**Condición de descarte:** forward < +300 USD totales vs actual, PF < 1,25, DD > 1.800, el bloque solo-manual cae >25% o el efecto se concentra en una ventana/top-3 >80%. No se promociona con este in-sample.

## 3. Palanca 2 — captura de MFE: el manual ya captura casi todo su propio recorrido

Δ = manual − original. MFE/MAE están en R; el headroom USD usa el riesgo real por trade.

| Métrica común | Manual | Original | Δ |
|---|---|---|---|
| MFE medio R | 1,2366 | 1,7256 | -0,4890 |
| MAE medio R | -0,8834 | -0,9106 | +0,0272 |
| Captura agregada ganadoras | 92,10 % | 86,12 % | +5,98 pp |
| Captura media ganadoras | 90,25 % | 84,54 % | +5,71 pp |
| Captura agregada todas | 5,18 % | 20,03 % | -14,85 pp |
| Headroom ganadoras R | 1,8700 | 4,7900 | -2,9200 |
| Headroom ganadoras USD | 349,40 | 912,38 | -562,98 |

La captura agregada de todas incluye las perdedoras en el numerador; no es comparable con la captura de ganadoras.

El manual captura **92,10 %** del MFE de sus ganadoras, más que el **86,12 %** de la original. La diferencia no es que la original capture mejor: es que la original tiene **0,4890R** más de MFE con un MAE casi igual (**0,0272R** a favor del manual). La mayor parte del gap común es disponibilidad de recorrido, no gestión de salida.

**Techo contable:** si las 12 ganadoras comunes realizaran todo su MFE observado, el común subiría **+349,40**; el 50% de ese headroom son **+174,70**. En el total manual (incluidas las 40 exclusivas), el techo es **+1.122,53** y el 50% **+561,26**. Aun con el 100% del headroom común, el común quedaría **-312,16**: la salida sola no lo arregla.

**Lo que no es contable:** el ledger tiene `mfe_r` y `mae_r`, pero no el orden intra-trade. No se sabe si un trailing, objetivo o parcial habría llenado antes del stop; no se re-simuló. Los +349,40 / +1.122,53 son una cota superior de captura, no el resultado esperado de una regla. El 50% es un escenario intermedio, no una medida.

**Condición de descarte:** forward común < +150 USD (o total < +250), PF < 1,25, DD > 1.800, captura adicional <25% del headroom, win rate cae >5 pp, o no hay una regla ex-ante verificable. No se promociona con la cota de MFE.

## 4. Palanca 3 — payoff/pérdida y cobertura de exclusivas

Δ = manual − original.

| Payoff común | Manual | Original | Δ |
|---|---|---|---|
| Ganancia bruta USD | 4.067,80 | 5.641,66 | -1.573,86 |
| Pérdida bruta USD | 4.729,36 | 3.622,48 | +1.106,88 |
| Ganadora media USD | 338,98 | 470,14 | -131,16 |
| Perdedora media USD | -236,47 | -181,12 | -55,35 |
| Payoff | 1,4335 | 2,5957 | -1,1622 |

La win rate es idéntica (**37,50%**, 12/32), pero el manual gana **131,16 USD** menos por ganadora y pierde **55,35 USD** más por perdedora. El payoff cae de **2,5957** a **1,4335**; el neto común **-2.680,74** se descompone en **-1.573,86** de menor ganancia bruta y **-1.106,88** de mayor pérdida bruta.

| Cobertura | n | Neto USD | PF | WR | Δ vs 40 |
|---|---|---|---|---|---|
| Solo manual (todas) | 40 | 2.143,18 | 1,5317 | 55,00 % | — |
| Tardías (>150 min) | 13 | 2.479,06 | 3,9299 | 76,92 % | +335,88 |
| Tempranas (≤150 min) | 27 | -335,88 | 0,8945 | 44,44 % | -2.479,06 |
| Tardías + tight (≤0,25) | 9 | 2.319,70 | 9,4525 | 88,89 % | +176,52 |
| Tardías + wide (>0,25) | 4 | 159,36 | 1,2788 | 50,00 % | -1.983,82 |
| Tempranas + tight | 8 | -356,44 | 0,7015 | 37,50 % | -2.499,62 |
| Tempranas + wide | 19 | 20,56 | 1,0103 | 47,37 % | -2.122,62 |
| Solo original | 6 | -1.357,74 | 0,0000 | 0,00 % | — |

Las 40 exclusivas manuales son el motor del agregado: **+2.143,18**, WR **55,00 %**, PF **1,5317**. Las 6 exclusivas originales son **0/6**, todas stop-loss, **-1.357,74**; añadirlas llevaría el total a **123,88**. No se añaden.

El corte tardío es la única mejora de cobertura con cifra: **+2.479,06** en 13 señales (**+335,88** vs las 40), total **1.817,50**. Pero deja **13/40 = 32,50 %** de la cobertura y descarta 27 señales; el tardío-tight deja **9/40 = 22,50 %** y **+176,52**. Son filtros post hoc, no una regla validada: la muestra es pequeña y el corte se eligió después de ver el PnL.

**Condición de descarte:** un filtro debe superar +200 USD vs las 40, retener ≥30/40, PF ≥1,25, DD ≤1.800 y ser positivo en forward; si no, se descarta. Por retención, tardías (13/40) y tardías-tight (9/40) no cumplen el umbral de cobertura y no se promocionan.

## 5. Ranking por impacto esperado vs riesgo de cobertura

| # | Propuesta | Δ común | Δ total | Tipo | Cobertura | Descarte |
|---|---|---|---|---|---|---|
| 1 | Sizing fijo 250/cap2 | +965,42 | +433,70 | Contable/medido in-sample | 72/40 señales; solo-manual −531,72 | Forward <+300, PF<1,25, DD>1.800, solo-manual −25% |
| 2 | Salida objetivo/trailing/parcial | +174,70 (50%) / +349,40 (100%) | +561,26 (50%) / +1.122,53 (100%) | Hipótesis/techo MFE; no simulación | Sin cambio de señales; riesgo de win rate | Forward <+150 común o <+250 total, captura <25%, WR −5 pp |
| 3 | Cobertura: conservar 40; filtro tardío como hipótesis | 0 (conservar) | 0 (conservar) / +335,88 tardío / +176,52 tight | Contable actual; filtro post hoc | 13/40 o 9/40; recorta 67,5%/77,5% | Retención <30/40, <+200, PF<1,25, DD>1.800 |

El orden es por **evidencia y riesgo de cobertura**, no por el techo más alto: el #1 es el único incremental medido y no cambia el número de señales; el #2 tiene un techo mayor pero es una hipótesis de captura; el #3 tiene un filtro con +335,88 pero sacrifica 27/40 señales. El #1 también tiene un coste real: el bloque solo-manual cae **-531,72**; no es una mejora gratuita.

## 6. Validación honesta antes de promover

| # | Holdout | Métrica de aceptación | Umbral mínimo | Descarte |
|---|---|---|---|---|
| 1 | Forward post-2026-06-30, 20-30 señales/6 meses; W5-W6 no | Neto USD, PF, DD y cobertura/fills | +300 USD total, PF≥1,25, DD≤1.800, 72/40 sin cambios | No cumple o depende de una ventana/top-3 |
| 2 | Forward con barras intradía; 20-30 señales | Neto común/total, PF/DD y captura MFE | +150 común o +250 total, PF≥1,25, DD≤1.800, captura ≥25% headroom | No hay regla ex-ante o WR cae >5 pp |
| 3 | Forward con ≥10 solo-manual; 20-30 señales | Neto de exclusivas vs 40 y retención | +200 vs 40, retención ≥30/40, PF≥1,25, DD≤1.800 | Retención <30/40 o forward negativo |

No hay holdout virgen en el dataset: W1-W6 ya se usaron y W5-W6 no cuenta como OOS. La validación tendría que ser forward, pre-registrada y con los mismos `next_open`, costes y reglas de fill. Si no se dispone de forward, se recoge shadow; no se promociona. **Nada de esto se implementa en el 8765 en esta pasada.**

## 7. Lo que NO se puede concluir

- No hay significación estadística: 72 manuales, 38 originales y 32 comunes; los intervalos son anchos.
- Todo el análisis es in-sample W1-W6; W5-W6 ya fue usado y no es holdout.
- La correlación qty-PnL -0,287 es asociación, no causalidad: el qty depende del stop y del equity.
- El sizing fijo 250/cap2 está medido in-sample, no validado forward; +433,70 no es una promesa.
- El techo de salida +349,40 común / +1.122,53 total es aritmética de MFE; no es una simulación de trailing/parcial.
- No se conoce la secuencia MFE/MAE; no se puede afirmar que un parcial habría llenado antes del stop.
- Los filtros tardío/tight son post hoc y recortan 27/40 o 31/40 señales; no son una regla validada.
- Las 6 solo-original son 6/6 stop-loss; añadirlas no es una mejora de cobertura en esta muestra.
- Ninguna propuesta se promociona a producción en esta pasada; no se toca el 8765.

## 8. No intervención y reproducción

- **8765:** no consultado por HTTP, no reiniciado, no tocado.
- **DB:** no abierta, no escrita.
- **Config:** no leída, no escrita.
- **Motor:** no ejecutado. **Proceso:** no reiniciado.
- **Holdout:** no usado. **Promoción:** ninguna. **Git:** sin commit.

- Generador: `reports/plan_mejoras_manual_comun_8765_20261202/build_plan_mejoras_manual_comun_8765_20261202.py`
- JSON: `reports/plan_mejoras_manual_comun_8765_20261202/plan_mejoras_manual_comun_8765_20261202.json`
- Fuente: `reports/autoloop/improvement_proposals_20261126.json` · SHA-256 `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73`

### Fórmulas

- `risk_per_contract = max(abs(meta.signal_entry − stop) / 0,25, 1) × 0,5`.
- `qty_fixed = max(1, min(2, floor(250 / risk_per_contract)))`.
- `pnl_fixed = (exit_price − entry_price) × signo × 2 × qty − 1,24 × qty`.
- `captura_ganadoras = sum(r_multiple) / sum(mfe_r)` sobre ganadoras.
- `headroom = sum(max(0, mfe_r − r_multiple) × risk_per_contract × qty)` sobre ganadoras.
- `stop_ratio = stop_ticks / ((orb_high − orb_low) / 0,25)`; solo diagnóstico de cobertura, no sizing.

