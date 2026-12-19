# Bloqueo 10:30-11:00 y 12:30-13:00 ET — efecto del hueco de posición

**Generado:** 2026-12-14T01:59:50+00:00  
**Fuente del libro vivo:** copia congelada `var/bloqueo_live_gap_20261214/live_snapshot.db` (`e39e27e8b9ee95d3…`), 245 operaciones de la prueba limpia (config `7061d5fd…`) hasta el 2025-07-07.  
**Config:** `profiles/live_8765/config.json` (`7061d5fd957fa189…`), sin cambios.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` (`871ca198d60f60f2…`).  
**Regla:** `var/bloqueo_ventanas/PREREGISTRO_BLOQUEO_1030_1230_20261213.md` (`c37874a2e76e51a0…`), ventanas semiabiertas sobre la hora del fill.  
**Motor:** dos pasadas de `_simulate` con la config viva tal cual (riesgo 2 %, máximo 5 operaciones al día, 1 posición, cooldown 5 min, fill al precio de la señal, comisión 0,62 USD por lado), del 2023-01-10 al 2025-07-07. Una pasada sin bloqueo y otra con las dos ventanas cerradas en memoria.  
**Alcance:** solo lectura. No se tocó la config viva, el motor, la DB ni el proceso 8765. No hay commits.  

## 1. Reproducción del libro vivo

La pasada sin bloqueo da **245 operaciones** y **15.855,32 USD**. El libro vivo congelado tiene **245 operaciones** y **15.874,34 USD**. Señales en común: 245; solo en el motor: 0; solo en el libro: 0.  
El neto difiere **19,02 USD** (0,12 %). Las entradas son las mismas; 4 operaciones cambian de qty y 2 cambian la vela de salida. Es una diferencia de tamaño y redondeo, no de señales.  
Equity final del motor: 40.855,32 USD; la prueba limpia cerró el 2025-07-07 con 40.874,34 USD (-19,02 USD de diferencia).

## 2. Los cuatro libros

| libro | ops | ganadoras | perdedoras | acierto % | neto USD | neto R | PF USD | PF R | R medio | DD máx R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Vivo completo (sin bloqueo) | 245 | 105 | 140 | 42,9 | 15.874,34 | 30,2400 | 1,2378 | 1,2223 | 0,1234 | 10,9866 |
| Vivo permitido (descomposición) | 177 | 83 | 94 | 46,9 | 21.453,58 | 40,8650 | 1,4697 | 1,4409 | 0,2309 | 9,4765 |
| Motor con bloqueo (hueco libre) | 177 | 83 | 94 | 46,9 | 22.648,08 | 40,6984 | 1,4396 | 1,4389 | 0,2299 | 9,5270 |
| Motor sin bloqueo (control) | 245 | 105 | 140 | 42,9 | 15.855,32 | 29,9979 | 1,2377 | 1,2204 | 0,1224 | 11,0070 |

`Vivo permitido` quita del libro las 68 entradas bloqueadas y no mueve nada más. `Motor con bloqueo` vuelve a correr el día completo: la entrada bloqueada no ocupa el turno, y el motor puede tomar otra señal más tarde.  

## 3. Efecto del hueco de posición

El bloqueo puro (descomposición) mejora el neto en **5.579,24 USD** (15.874,34 → 21.453,58).  
El motor con bloqueo acaba en **22.648,08 USD**: **1.194,50 USD** más que la descomposición.  

| concepto | valor |
|---|---:|
| señales en común con la descomposición | 177 de 177 |
| señales nuevas por el turno libre | 0 |
| señales permitidas que ya no ocurren | 0 |
| operaciones con qty distinta | 104 de 177 |
| diferencia de neto frente a la descomposición | 1.194,50 USD |
| diferencia de R total | -0,1666 R |

**El hueco no añade ni quita operaciones.** Las 177 señales son las mismas. El 1.194,50 USD de diferencia es tamaño: al no pagar las pérdidas bloqueadas, la equity llega más alta y el mismo motor compra más contratos en las mismas entradas. En R, que quita el tamaño, la diferencia es -0,1666 R: plano.  
El motivo es que el libro hace como máximo **1 operación por día** (245 días con operación de 613 sesiones). Los 68 días bloqueados se quedan sin operación: no aparece una señal posterior que tome el turno. El límite de 5 al día no llega a actuar.  
Suma desde el libro vivo: 5.579,24 + 1.194,50 = **6.773,74 USD** de mejora (15.874,34 → 22.648,08).  
El motor sin bloqueo, como control, da **15.855,32 USD** (-19,02 USD de diferencia con el libro vivo por el mismo motivo de tamaño y redondeo).

## 4. Por año

| año | vivo permitido ops | vivo permitido neto | motor con bloqueo ops | motor con bloqueo neto | motor sin bloqueo neto |
|---|---:|---:|---:|---:|---:|
| 2023 | 78 | 12.832,96 | 78 | 13.639,62 | 9.792,54 |
| 2024 | 74 | 1.577,30 | 74 | 1.436,16 | 1.345,68 |
| 2025 | 25 | 7.043,32 | 25 | 7.572,30 | 4.717,10 |

## 5. ¿Sigue mejorando?

- Frente al motor sin bloqueo: neto **mejora** (15.855,32 → 22.648,08 USD); PF R **sube** (1,2204 → 1,4389); DD R **baja** (11,0070 → 9,5270).
- Frente a la descomposición: neto **1.194,50 USD** (21.453,58 → 22.648,08), pero **-0,1666 R** (40,8650 → 40,6984). La diferencia en USD es tamaño; en R el hueco no aporta.
- El hueco no añade operaciones (0 nuevas, 0 perdidas): los 68 días bloqueados no tienen entrada posterior.
- **El bloqueo sigue mejorando** con el turno libre: neto, PF R y DD R mejoran frente al motor sin bloqueo. El turno libre no aporta señales nuevas; la mejora extra es tamaño.

## 6. Límites

- Una sola pasada por brazo. El motor es determinista, pero no hay intervalo de confianza.
- La muestra es de 245 operaciones. Es descriptiva, no una prueba de edge.
- La prueba limpia sigue corriendo; la foto es del 2025-07-07.
- El motor recalcula el tamaño con la equity de cada pasada. Esa es la fuente de la diferencia en USD entre el motor con bloqueo y la descomposición.
- No es forward, holdout ni LIVE. No hay pre-registro nuevo: la regla ya estaba congelada.

## 7. Reproducir

```bash
python var/bloqueo_live_gap_20261214/run_gap_effect.py --run baseline
python var/bloqueo_live_gap_20261214/run_gap_effect.py --run blocked
python var/bloqueo_live_gap_20261214/run_gap_effect.py --combine
```
