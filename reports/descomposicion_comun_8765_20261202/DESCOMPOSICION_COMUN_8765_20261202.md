# Descomposición manual vs original — señales comunes (32)

**Fecha:** 2026-12-02. **Fuente:** ledger `reports/autoloop/improvement_proposals_20261126.json`, variantes `live_next_open` (72), `live_signal_price` (72) y `original_next_open` (38).

> **Solo lectura.** No se consultó el 8765, no se abrió la DB, no se escribió config, no se ejecutó el motor y no se tocó el proceso. Sin commit.

## Veredicto

**El +820,18 del manual frente a la original no es edge en las señales que ambos toman: es frecuencia/cobertura.** En las **32 señales comunes**, el manual pierde **−2.680,74 USD** frente a la original. La ventaja agregada se reconstruye exactamente así:

- **Edge común:** **-2.680,74 USD** (manual -661,56 vs original 2.019,18).
- **Frecuencia/cobertura:** **+3.500,92 USD** (solo-manual +2.143,18; solo-original -1.357,74).
- **Total:** **+820,18 USD** = -2.680,74 + 3.500,92.

En el bloque común la **win rate es idéntica (37,50 %, 12/32)**, pero la original tiene **PF 1,5574 vs 0,8601**, **expectancy +63,10 vs −20,67 USD/trade** y **MFE medio 1,7256R vs 1,2366R**. El manual conserva una expectancy R positiva y pequeña (**+0,0641R**), pero su asignación de contratos la convierte en USD negativa: el problema del común no es solo la señal, es también el sizing.

## 1. Perímetro y definición

- **Muestra:** 362 sesiones, 2025-01-10..2026-06-30, W1-W6; `holdout_used=false`.
- **Emparejamiento:** intersección exacta por `signal_id`. Los dos brazos usan `next_open` para aislar la estrategia; `signal_price` del manual se reporta solo como referencia.
- **MAE/MFE:** `mfe_r` y `mae_r` persistidos por trade, en R. No se convierten a USD porque la cantidad de contratos no es común entre brazos.
- **PF USD:** ganancia bruta / pérdida bruta en USD. **PF R:** el mismo cálculo sobre `r_multiple`, para quitar el efecto de qty.

### Conteo y frecuencia

| Bloque | n | Señales/100 sesiones | Cobertura |
|---|---|---|---|
| Manual | 72 | 19,89 | 84,21 % de la original |
| Original | 38 | 10,50 | 44,44 % del manual |
| Comunes | 32 | 8,84 | — |
| Solo manual | 40 | 11,05 | 55,56 % del manual |
| Solo original | 6 | 1,66 | 15,79 % de la original |

La unión es **78** señales: **32 comunes**, **40 solo-manual** y **6 solo-original**. La manual cubre el **84,21 %** de las señales de la original; la original cubre el **44,44 %** de las del manual.

## 2. Puente frecuencia vs edge

| Componente | Manual | Original | Δ manual−original |
|---|---|---|---|
| Total del brazo | 1.481,62 | 661,44 | +820,18 |
| 32 comunes | -661,56 | 2.019,18 | -2.680,74 |
| 40 solo-manual | 2.143,18 | — | +2.143,18 |
| 6 solo-original | — | -1.357,74 | +1.357,74 |
| **Frecuencia/cobertura** | — | — | **+3.500,92** |
| **Chequeo** | — | — | **+820,18** |

La cuenta cierra: **−2.680,74 + 3.500,92 = +820,18**. El signo agregado lo produce la cobertura; el bloque común resta. La original gana más en el común de lo que muestra su total: sus 6 exclusivas le restan 1.357,74. La manual pierde en el común pero lo compensa con 40 solo-manual. El **+3.500,92** no es una regla de frecuencia: son 40 señales solo-manual que suman +2.143,18 y 6 solo-original que restan −1.357,74. La manual no “filtra” las 6: simplemente no genera señal en esas sesiones.

## 3. Bloque común: edge por trade

**32 señales, `next_open` en ambos brazos.** Δ = manual − original.

| Métrica | Manual | Original | Δ |
|---|---|---|---|
| Neto USD | -661,56 | 2.019,18 | -2.680,74 |
| Expectancy USD/trade | -20,67 | +63,10 | -83,77 |
| Expectancy R/trade | +0,0641 | +0,3456 | -0,2815 |
| Win rate | 37,50 % (12/32) | 37,50 % (12/32) | 0,00 pp |
| PF USD | 0,8601 | 1,5574 | -0,6973 |
| PF R | 1,1039 | 1,5924 | -0,4885 |
| MFE medio R | 1,2366 | 1,7256 | -0,4890 |
| MAE medio R | -0,8834 | -0,9106 | +0,0272 |
| MFE mediano R | 1,0050 | 1,6700 | -0,6650 |
| MAE mediano R | -1,0500 | -1,0550 | +0,0050 |
| Ganancia media USD | 338,98 | 470,14 | -131,16 |
| Pérdida media USD | -236,47 | -181,12 | -55,35 |
| Payoff (avg win/avg loss) | 1,4335 | 2,5957 | -1,1622 |

La **win rate es la misma**: 12 ganadoras y 20 perdedoras en ambos. La diferencia está en el tamaño y la captura: la original gana **+131,16 USD** más por ganadora y pierde **55,35 USD** menos por perdedora; su **MFE medio es +0,4890R** mayor con un MAE casi igual (+0,0272R a favor del manual). No es que la original sufrague menos riesgo: captura más recorrido favorable.

El detalle por trade también es amplio: el PnL de la original supera al del manual en **20/32**, el manual supera al original en **11/32** y hay **1 empate**; el delta mediano es **-75,64 USD** y el medio **-83,77 USD**. No es una sola operación.

Con el fill vivo `signal_price`, el común manual sería **253,22** (**+7,91 USD/trade**; PF **1,0590**), aún **-1.765,96** contra la original. No es la comparación primaria.

## 4. Por qué el común manual pierde si su R es positivo

- **Expectancy R:** manual **+0,0641R** vs original **+0,3456R**. La manual no tiene una señal R negativa; tiene una señal R mucho más pequeña.
- **El signo USD lo cambia el sizing:** el manual usa **94 contratos** en 32 trades (media 2,938), con media **2,500** en ganadoras y **3,200** en perdedoras; correlación qty-PnL **-0,287**. En 1 contrato por trade el común manual suma **170,32**; con el qty real, **-661,56**.
- **La original también es mejor por contrato:** **118 contratos** (media 3,688), **718,82** por contrato vs **170,32** del manual: **4,22x** con el qty ya normalizado.
- **MFE/MAE:** el manual tiene **1,2366R** de MFE medio y **-0,8834R** de MAE; la original, **1,7256R** y **-0,9106R**. La original amplía el recorrido favorable sin empeorar materialmente el adverso.
- **Misma win rate, distinto payoff:** no hay una mejora de acierto que explicar; la diferencia es de tamaño de ganadoras, pérdidas y qty.

## 5. Frecuencia/cobertura fuera del común

| Bloque | n | Neto | Expectancy USD | Win rate | PF USD | MFE medio R | MAE medio R |
|---|---|---|---|---|---|---|---|
| Solo manual | 40 | 2.143,18 | +53,58 | 55,00 % | 1,5317 | 1,0272 | -0,6847 |
| Solo original | 6 | -1.357,74 | -226,29 | 0,00 % | 0,0000 | 0,1617 | -1,1267 |

Las **40 solo-manual** aportan **+2.143,18**, con **55,00 %** de acierto y PF **1,5317**. Las **6 solo-original** son **6/6 stop-loss**, **-1.357,74**, 0 % de acierto; la manual no las toma. Esa asimetría es el **+3.500,92** de cobertura, no un edge por señal común.

La win rate agregada del manual (**47,22 %**) es mayor que la del común (**37,50 %**): la sube el bloque solo-manual (**55,00 %**). La original agregada (**31,58 %**) es menor que su común (**37,50 %**) porque sus 6 exclusivas son 0/6.

El agregado manual queda positivo porque la cobertura compensa el déficit común. Si se mira solo el terreno compartido, la manual es peor. Si se mira solo el agregado, la manual es mejor por composición. Las dos frases son ciertas y no deben mezclarse.

## 6. Lectura y límites

- **No es una ablación causal:** los 32 IDs son comunes, pero entry, stop, target, qty y salida difieren. MAE/MFE son el camino de cada brazo, no un contrafactual puro.
- **In-sample:** W1-W6 ya se usaron en selecciones previas; no hay holdout. El corte es descriptivo, no confirmatorio.
- **La intersección no es aleatoria:** son las señales que ambos generan; la comparación condiciona en esa intersección.
- **El `next_open` es el fill primario**, no el `signal_price` vivo. El `signal_price` del manual se reporta solo como referencia.
- **No se re-simuló** ni se abrió forward; los datos son los trades ya persistidos.
- **No se promociona nada.** El resultado no justifica cambiar el 8765 ni agregar señales.

## 7. No intervención

- **8765:** no consultado por HTTP, no reiniciado, no tocado.
- **DB:** no abierta, no escrita.
- **Config:** no escrita.
- **Motor:** no reejecutado. **Holdout:** no usado. **Git:** sin commit.

## 8. Reproducción

- Generador: `reports/descomposicion_comun_8765_20261202/build_descomposicion_comun_8765_20261202.py`
- JSON: `reports/descomposicion_comun_8765_20261202/descomposicion_comun_8765_20261202.json`
- Fuente: `reports/autoloop/improvement_proposals_20261126.json` · SHA-256 `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73`

