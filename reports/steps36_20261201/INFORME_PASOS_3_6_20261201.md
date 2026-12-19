# Pasos 3–6 — cohortes por `signal_id`, scorecard, multiplicidad y potencia

**Run:** `STEPS36-8765-20261201` · **Fecha:** 2026-12-01 · **Base:** lock `manual_next_open` 1.481,62 / DD 2.054,46 / PF 1,17; original 661,44.

**Naturaleza:** solo lectura sobre los JSON del reprecio y el ledger original. **No** se ejecutó motor, replay, backtest ni paper; **no** se consultó el 8765, no se abrió su DB y no se leyeron barras. Sin commit ni push.

## 0. Resumen

- **Cohortes por `signal_id`:** 32 señales comunes, 40 solo del manual y 6 solo de la original. En las comunes el manual rinde **-661,56** y la original **2.019,18**: la diferencia es **-2.680,74** en las señales que ambos toman. Su ventaja agregada de **820,18** procede de las 40 manual-only (**2.143,18**) y de evitar las 6 original-only, que pierden **-1.357,74**.
- **El edge agregado es de selección, no de ejecución en señales comunes.** La identidad `-2.680,74 + 2.143,18 + 1.357,74 = 820,18` cierra al céntimo. La diferencia común mezcla reglas y qty; no es causal.
- **Stop >200 ticks:** 24 operaciones, **1.468,36**; stop ≤200: 48 operaciones, **13,26**. El cap `max_sl_ticks=200` (`msl200`) da exactamente **13,26**: elimina el cohorte que sostiene el resultado.
- **qty >5:** 7 operaciones, **-304,52**; qty ≤5: 65 operaciones, **1.786,14**. El tamaño grande no añade edge; el cap a 5 (`mc5`) solo mejora **18,62**.
- **Scorecard:** `retr30` y `excl_1130` pasan **8/8** gates. `retr30` gana por neto (**4.291,10**; net/DD 2,549; OOS 610,04); `excl_1130` gana por riesgo-retorno (net/DD **3,528**; DD 811,48; OOS 1.003,02).
- **Multiplicidad:** en la familia de 10, el Holm mínimo es **0,8860** y el BH mínimo **0,4653**; ninguna sobrevive. En la familia histórica de 32, el mejor p persistido es **0,0114** (`next_open_retr35`), que ni pasa el gate de DD; 21 variantes no tienen p persistido.
- **Potencia:** N80 por bloques **1.313,6** sesiones para `retr30` (iid 1.191,0), **1.104,1** para `tp30`, **4.599,7** para `excl_1130` y **22.751,5** para lock vs original. A 742 sesiones la potencia es **17,55%**, **20,06%** y **7,91%**: 742 no basta.
- **Recomendación:** no promover nada. `retr30` es la primera por neto esperado; `excl_1130` la primera por riesgo-retorno/OOS. `msl200` no debe tocarse: su daño es mecánico, no ruido.

## 1. Método y fuentes

| Elemento | Valor |
|---|---|
| Motor | ninguno; solo agregación y estadística sobre JSON existentes |
| Ventana | 362 sesiones W1–W6, calendario del ledger original |
| Base manual | `manual_next_open`, 72 trades, 1.481,62 |
| Base original | 38 trades, 661,44 |
| Cohortes | por `signal_id`: comunes, manual-only, original-only; y por fill, stop, qty y dirección |
| Multiplicidad | Holm y Benjamini–Hochberg sobre p bilaterales |
| Potencia | N80/MDE80 normal y con SE implícita del bootstrap de bloques (20, 10.000, semilla 20250102) |
| 8765 | 0 peticiones; DB no abierta; config intacta |

### 1.1 Identidad de cohortes

| Componente | USD |
|---|---:|
| Común (manual - original) | **-2.680,74** |
| Manual-only | **2.143,18** |
| Original-only evitado | **1.357,74** |
| **Total** | **820,18** |

## 2. Paso 3 — Cohortes por `signal_id`

### 2.1 Partición principal

| Cohorte | n | Neto | WR | PF | Media/op | Top-3 | Top-3 % | Ex-top-3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Común — manual | 32 | -661,56 | 37,50% | 0,860 | -20,67 | 1.354,36 | n/a | -2.015,92 |
| Común — original | 32 | 2.019,18 | 37,50% | 1,557 | 63,10 | 2.121,12 | 105,05% | -101,94 |
| Manual-only | 40 | 2.143,18 | 55,00% | 1,532 | 53,58 | 1.384,60 | 64,60% | 758,58 |
| Original-only | 6 | -1.357,74 | 0,00% | 0,000 | -226,29 | -427,12 | n/a | -930,62 |

**Top-3 % >100%** significa que el top-3 supera el neto porque el resto de operaciones resta; no es un error. En cohortes con neto ≤0 se muestra `n/a`.

**Lectura:** la original gana en las 32 señales comunes; el manual gana en las 40 que solo el toma y evita 6 que la original pierde. La diferencia común no es causal: mezcla reglas de salida y qty.

### 2.2 Diferencia pareada en las 32 señales comunes

- Media **-83,77** por señal; mediana **-75,64**; suma **-2.680,74**.
- Signos: **11 positivos / 20 negativos / 1 cero**; p exacto bilateral **0,1496**.
- Peores deltas: `2025-03-27-long-1743084900` -722,50; `2026-05-22-long-1779470100` -571,52; `2025-12-24-long-1766588400` -340,52.
- Mejores deltas: `2026-06-17-short-1781719200` +499,48; `2025-02-11-long-1739286900` +294,78; `2026-01-21-long-1769008500` +117,48.

### 2.3 Cruce con fillabilidad

| Grupo | n | Neto | Comunes | Manual-only |
|---|---:|---:|---:|---:|
| Llenable en la barra | 49 | 286,58 | 26 | 23 |
| Llenable después | 14 | -1.092,82 | 5 | 9 |
| Nunca llenable | 9 | 2.287,86 | 1 | 8 |

### 2.4 Cohortes de riesgo

| Cohorte | n | Neto | Comunes | Manual-only |
|---|---:|---:|---:|---:|
| Stop >200 ticks | 24 | 1.468,36 | 9 | 15 |
| Stop ≤200 ticks | 48 | 13,26 | 23 | 25 |
| qty >5 | 7 | -304,52 | 3 | 4 |
| qty ≤5 | 65 | 1.786,14 | 29 | 36 |
| Long | 42 | 832,22 | 17 | 25 |
| Short | 30 | 649,40 | 15 | 15 |
| Stop >200 + long | 14 | -389,82 | 3 | 11 |
| Stop >200 + short | 10 | 1.858,18 | 6 | 4 |

**Lectura:** el resultado se concentra en 10 shorts con stop >200 (**+1.858,18**); los 14 longs con stop >200 pierden **-389,82**. El cap de stop 200 elimina el cohorte rentable y deja el neto en 13,26.

## 3. Paso 4 — Scorecard riesgo-retorno

Gates: (1) neto > lock; (2) DD < lock; (3) PF > 1,10; (4) neto/DD > lock; (5) OOS W5+W6 > 0; (6) top-3 <50% del neto; (7) all-in > lock all-in; (8) ≥5/6 ventanas positivas.

| # | Variante | Neto | DD | PF | WR | Exp/op | Neto/DD | Top-3 % | Ex-top-3 | OOS | Vent. | All-in | Gates |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `retr30` | 4.291,10 | 1.683,42 | 1,67 | 50,00% | 63,10 | 2,549 | 33,65% | 2.847,02 | 610,04 | 5/6 | 4.051,60 | 8/8 |
| 2 | `tp30` | 3.518,16 | 1.756,52 | 1,38 | 44,44% | 48,86 | 2,003 | 63,75% | 1.275,32 | 1,00 | 4/6 | 2.976,16 | 6/8 |
| 3 | `excl_1130` | 2.862,74 | 811,48 | 1,74 | 54,55% | 65,06 | 3,528 | 47,68% | 1.497,66 | 1.003,02 | 5/6 | 2.229,74 | 8/8 |
| 4 | `minstop025` | 1.853,58 | 1.698,28 | 1,42 | 48,84% | 43,11 | 1,091 | 73,87% | 484,26 | -681,66 | 2/6 | 1.514,08 | 5/8 |
| 5 | `trigger_close` | 1.748,32 | 1.864,64 | 1,22 | 44,29% | 24,98 | 0,938 | 84,87% | 264,44 | -506,32 | 3/6 | 1.204,82 | 5/8 |
| 6 | `mc5` | 1.500,24 | 1.993,78 | 1,18 | 47,22% | 20,84 | 0,752 | 95,31% | 70,40 | -627,26 | 3/6 | 1.026,24 | 5/8 |
| 7 | `retest12` | 1.322,74 | 1.877,54 | 1,15 | 45,21% | 18,12 | 0,705 | 108,50% | -112,38 | -848,72 | 2/6 | 1.090,74 | 3/8 |
| 8 | `risk080` | 1.178,18 | 1.565,68 | 1,17 | 47,22% | 16,36 | 0,752 | 101,86% | -21,92 | -745,10 | 2/6 | 770,18 | 3/8 |
| 9 | `msl200` | 13,26 | 2.169,90 | 1,00 | 43,75% | 0,28 | 0,006 | 10.670,29% | -1.401,62 | -503,04 | 2/6 | -349,74 | 0/8 |
| 10 | `validity90` | -807,64 | 1.975,92 | 0,87 | 39,13% | -17,56 | -0,409 | -164,07% | -2.132,72 | -1.200,04 | 1/6 | -987,64 | 2/8 |
| — | **lock** | 1.481,62 | 2.054,46 | 1,17 | 47,22% | 20,58 | 0,721 | 96,51% | 51,78 | -668,00 | 3/6 | 955,12 | base |
| — | **original** | 661,44 | 1.967,82 | 1,13 | 31,58% | 17,41 | 0,336 | 320,68% | -1.459,68 | -1.895,44 | 3/6 | n/a | ref |

**Top-3 % >100%** significa que el top-3 supera el neto porque el resto de operaciones resta; no es un error. En cohortes con neto ≤0 se muestra `n/a`.

**Ranking por neto:** `retr30` > `tp30` > `excl_1130` > `minstop025` > `trigger_close` > `mc5` > `retest12` > `risk080` > `msl200` > `validity90`.

**Ranking por neto/DD:** `excl_1130` > `retr30` > `tp30` > `minstop025` > `trigger_close` > `mc5` > `risk080` > `retest12` > `msl200` > `validity90`.

## 4. Paso 5 — Multiplicidad

### 4.1 Familia de 10 variantes (p vs lock)

| Variante | p | Holm | BH | ¿p<0,05? |
|---|---:|---:|---:|---|
| `validity90` | 0,0886 | 0,8860 | 0,4653 | no |
| `tp30` | 0,0998 | 0,8982 | 0,4653 | no |
| `retr30` | 0,1396 | 1,0000 | 0,4653 | no |
| `msl200` | 0,2900 | 1,0000 | 0,7250 | no |
| `excl_1130` | 0,4268 | 1,0000 | 0,8536 | no |
| `risk080` | 0,7244 | 1,0000 | 0,8918 | no |
| `trigger_close` | 0,8142 | 1,0000 | 0,8918 | no |
| `minstop025` | 0,8350 | 1,0000 | 0,8918 | no |
| `mc5` | 0,8804 | 1,0000 | 0,8918 | no |
| `retest12` | 0,8918 | 1,0000 | 0,8918 | no |

- FWER con 10 pruebas: **40,13%**; umbral Bonferroni **0,0050**.
- Holm mínimo **0,8860**; BH mínimo **0,4653**. Ninguna propuesta sobrevive.
- El p nominal más bajo es `validity90` (0,0886), que además **destruye** neto: el mínimo p no señala una mejora.

### 4.2 Familia histórica de 32 variantes

- 32 variantes en `improvement_proposals_20261126.json`; **11** tienen p persistido y **21** no. La corrección completa de 32 no se puede reconstruir con este artefacto.
- Mejor p persistido: **0,0114** (`next_open_retr35`, neto 5.285,00, DD 1.385,82, `dd_ok_both=False`). Holm sobre las 11 disponibles: **0,1254**; BH: **0,1254**.
- FWER con 32 pruebas: **80,63%**; umbral Bonferroni **0,0016**. Aun sin corregir por las 21 ausentes, el mejor p persistido queda lejos.

## 5. Paso 6 — Potencia

`N80` = sesiones del mismo régimen para 80% de potencia bilateral al 5%, con la SE implícita del IC del bootstrap de bloques. `N80 iid` usa la SD muestral de la serie de sesiones; se reporta como sensibilidad.

| Variante | Δ | IC95% | SE bloque | N80 bloque | N80 iid | MDE80@362 | Potencia@362 | Potencia@742 | N80 Bonf10 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `retr30` | 2.809,48 | [-962,15; 6.526,19] | 1.910,33 | 1.313,6 | 1.191,0 | 5.351,94 | 31,23% | 17,55% | 2.228,1 |
| `tp30` | 2.036,54 | [-408,48; 4.568,04] | 1.269,54 | 1.104,1 | 967,0 | 3.556,73 | 36,10% | 20,06% | 1.872,8 |
| `excl_1130` | 1.381,12 | [-2.126,31; 4.762,04] | 1.757,26 | 4.599,7 | 4.169,4 | 4.923,13 | 12,02% | 7,91% | 7.801,6 |
| `minstop025` | 371,96 | [-3.014,96; 3.859,02] | 1.753,60 | 63.151,6 | 55.634,0 | 4.912,86 | 4,02% | 3,50% | 107.113,0 |
| `trigger_close` | 266,70 | [-2.179,50; 2.604,97] | 1.220,55 | 59.508,9 | 57.164,0 | 3.419,48 | 4,08% | 3,54% | 100.934,5 |
| `mc5` | 18,62 | [-386,44; 365,18] | 191,74 | 301.298,8 | 327.612,2 | 537,19 | 3,12% | 2,92% | 511.040,5 |
| `retest12` | -158,88 | [-2.008,88; 1.546,97] | 907,12 | no potenciable | — | 2.541,38 | 1,64% | 1,87% | — |
| `risk080` | -303,44 | [-1.884,94; 1.252,14] | 800,29 | no potenciable | — | 2.242,08 | 0,97% | 1,30% | — |
| `msl200` | -1.468,36 | [-4.350,50; 1.035,53] | 1.374,01 | no potenciable | — | 3.849,41 | 0,12% | 0,34% | — |
| `validity90` | -2.289,26 | [-5.055,32; 280,12] | 1.361,11 | no potenciable | — | 3.813,26 | 0,01% | 0,09% | — |
| **lock vs original** | 820,18 | [-3.646,70; 5.451,06] | 2.320,90 | 22.751,5 | 22.354,7 | 6.502,20 | 5,41% | 4,33% | 38.589,5 |
| **retr30 vs original** | 3.629,66 | [-1.909,14; 8.713,35] | 2.709,87 | 1.583,7 | 1.259,4 | 7.591,93 | 26,75% | 15,28% | 2.686,2 |

**Lectura:** la ventana actual de 362 sesiones tiene potencia **31,23%** para `retr30` y **12,02%** para `excl_1130`. A 742 sesiones sube a **17,55%** y **7,91%**. El N80 de `retr30` (1.313,6) es coherente con la referencia previa de 1.286,5; la diferencia es el estimador de SE. `lock vs original` necesita **22.751,5** sesiones: 362 no permiten concluir.

## 6. Recomendación

1. **No promover nada.** Ninguna propuesta sobrevive multiplicidad ni alcanza potencia; el 8765 sigue en paper y no se toca.
2. **Primera por neto esperado: `retr30`.** 8/8 gates, +2.809,48, DD 1.683,42, OOS +610,04; N80 1.313,6. Es la primera a un A/B pre-registrado con 1.314 sesiones o un forward equivalente.
3. **Primera por riesgo-retorno: `excl_1130`.** 8/8 gates, net/DD 3,528, DD 811,48, OOS +1.003,02; pero N80 4.599,7 y p 0,4268. Úsese como reductor de DD, no como fuente principal de neto.
4. **`tp30` es segunda por neto, no por riesgo:** 6/8 gates; top-3 63,75% y 4/6 ventanas. No desplaza a `retr30`.
5. **No tocar `msl200`:** su neto 13,26 es exactamente el cohorte stop ≤200; el **99,11%** del edge está en stop >200. Tampoco `validity90`, `risk080` ni `retest12`.
6. **No filtrar las 23/9** ni bajar qty>5 sin una prueba propia: el cohorte qty>5 pierde -304,52, pero el cap a 5 solo añade +18,62; el efecto es pequeño y no significativo.

## 7. Límites

- La cohorte común está pareada por `signal_id`, **no** por qty, stop, target ni reglas: el delta común mezcla gestión y tamaño; no es causal.
- Las cohortes manual-only y original-only son selección in-sample: el manual y la original toman señales distintas por reglas distintas.
- El stop >200 se mide con `meta.stop_ticks` del lock; no se re-simula el path ni se cambia el stop.
- La potencia usa la SE implícita del IC percentil del bootstrap; es una aproximación normal, no una garantía.
- La familia de 32 tiene 21 p ausentes; la corrección de 32 es una cota de FWER/Bonferroni, no un Holm completo.
- No hay OOS independiente: W5–W6 ya se usó para seleccionar; el OOS es descriptivo.
- No se tocó el 8765, la DB, las barras, H1, 742, el forward ni el holdout.

## 8. Artefactos

| Rol | Ruta |
|---|---|
| Cohortes | `reports/steps36_20261201/cohorts_signal_id_20261201.json` |
| Scorecard | `reports/steps36_20261201/scorecard_risk_return_20261201.json` |
| Multiplicidad y potencia | `reports/steps36_20261201/multiplicity_power_20261201.json` |
| Runner | `reports/steps36_20261201/steps36_20261201.py` |
| Verificador | `reports/steps36_20261201/verify_steps36_20261201.py` |

```bash
PYTHONDONTWRITEBYTECODE=1 python reports/steps36_20261201/steps36_20261201.py
PYTHONDONTWRITEBYTECODE=1 python reports/steps36_20261201/verify_steps36_20261201.py
```

