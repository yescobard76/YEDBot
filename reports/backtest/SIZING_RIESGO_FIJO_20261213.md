# Sizing de riesgo fijo (1R = 400 USD) en MNQ, NQ y ES

**Fecha:** 2026-12-13. **Pre-registro:** `var/sizing_riesgo_fijo/PREREGISTRO_SIZING_RIESGO_FIJO_20261213.md` · `8bd21514e5ec18c31d92729900a4db6e6bba8d27ddfad0822aff82cdf963cdeb`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.  
**Config base:** `profiles/live_8765/config.json` · `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Periodo:** 2023-01-10 → 2026-06-30 · 856 sesiones · 3.4689 años.  
**Regla congelada:** (b) 13:00–15:00 ET, hora de la vela de señal; no se re-elige.  

## 0. Respuesta corta

Con **1R = 400 USD** y la misma regla, el conjunto filtrado efectivo queda en **69 operaciones** (**19.89/año**); el umbral es **138.75**. **Veredicto:** falta de muestra; no aprobado. **Sobrevive:** el baseline sin filtro.  
**Descartes por tamaño:** 708 brutos (707 efectivos); `qty<1` 692, `fill_zero` 16.  
**Conteo bruto filtrado:** 79 = 22.77/año; tampoco llega a 40/año.  
**Aviso de lectura:** el filtro se eligió en el cohorte TP3 2023-2026 y aquí se aplica al TP2.0 sobre las mismas fechas. No es una validación ciega nueva; el PF alto no confirma la regla por sí solo.  

La muestra efectiva no cuenta NQ como información nueva: MNQ y NQ comparten la señal. El bruto se reporta, pero no decide.  
**Por instrumento (baseline → filtro):** MNQ 297→69 ops, PF R 0,9693→1,3816; NQ 23→10, 1,0370→1,0566; ES 2→0, 0,0000→n/d.  

## 1. Sizing, costes y mapeo

**1R = 400 USD por operación**, igual para los tres contratos. Se justifica con el riesgo efectivo medio del perfil actual en MNQ: 391,77 USD (298 operaciones), redondeado a 400.  

```
stop_ticks = |entrada − stop| / tick
riesgo_por_contrato = stop_ticks × tick_value
qty = floor(400 / riesgo_por_contrato)
si qty < 1: no se toma; se cuenta como descartada por tamaño
```

El stop no cambia. La cantidad se redondea hacia abajo; el riesgo efectivo es `qty × stop_ticks × tick_value` y puede ser **menor que 400 USD** porque el contrato es indivisible. No hay tope de contratos que recorte 1R: `max_contracts` queda desactivado y el porcentaje solo sirve de bypass; la cantidad se sobrescribe con la fórmula.  

Con 1R = 400, NQ necesita un stop de **≤ 80 ticks** para 1 contrato (5 USD/tick); ES, **≤ 32 ticks** (12,50 USD/tick). Es un límite del contrato, no una regla nueva.  

| Instrumento | Primario | Comparación | Tick | Valor tick | Valor punto | Comisión/lado |
|---|---|---|---:|---:|---:|---:|
| MNQ | NQ | ES | 0.25 | 0,50 | 2,00 | 0,94 |
| NQ | NQ | ES | 0.25 | 5,00 | 20,00 | 2,57 |
| ES | ES | NQ | 0.25 | 12,50 | 50,00 | 2,57 |

Comisión all-in por contrato y lado; slippage 1 tick por lado; entrada al open siguiente. 
MNQ usa 0,94 USD/lado, el all-in del estudio previo. NQ y ES usan 2,57 USD/lado, tarifa all-in estándar de la casa (Tradovate, 2026-12-07); el repo no contiene esa tarifa. 

## 2. Por instrumento (total del periodo)

| Instrumento | Brazo | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio | Riesgo medio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MNQ | Baseline | 297 | 121 | 1 | 1,0405 | 1,0555 | 0,9693 | 0,9843 | -881,44 | -5,2108 | 21,0190 | -0,0175 | 334,35 |
| MNQ | Filtro (b) | 69 | 36 | 1 | 1,5216 | 1,5296 | 1,3816 | 1,3878 | 4.164,08 | 11,7218 | 8,2117 | 0,1699 | 353,02 |
| NQ | Baseline | 23 | 8 | 275 | 1,1204 | 1,0828 | 1,0370 | 1,0034 | 16,64 | 0,5754 | 11,0550 | 0,0250 | 317,66 |
| NQ | Filtro (b) | 10 | 3 | 60 | 1,1412 | 0,9712 | 1,0566 | 0,8998 | -231,54 | 0,4116 | 6,2272 | 0,0412 | 306,52 |
| ES | Baseline | 2 | 0 | 432 | n/d | n/d | n/d | n/d | -635,28 | -2,1090 | 2,1090 | -1,0545 | 303,00 |
| ES | Filtro (b) | 0 | 0 | 100 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d | 0,00 |

**Aporte al conjunto filtrado:** MNQ 69 ops; NQ 10 (0 efectivas: comparte señal con MNQ); ES 0 (0 efectivas). Bruto 79; efectivo 69.  
**Nota de PF:** en NQ el PF neto USD puede ser menor que 1 y el PF neto R mayor que 1 porque el riesgo efectivo cambia por operación; la puerta decide con R, no con USD.  

**Descartes por instrumento:** MNQ {c['MNQ']['discards_raw']} brutos (1 efectivos); NQ 275 (274); ES 432 (432).  
**Comparación con el 2 %:** NQ pasó de 15 a 23 operaciones y ES de 13 a 2. NQ sigue duplicando la señal de MNQ (0 efectivas) y ES no aporta ninguna operación filtrada. El cambio de sizing no crea muestra nueva.  
El filtro de hora no cambia los descartes: se cuentan por la hora de la señal.  

## 3. Por año

### 3.1 Baseline

| Instrumento | Año | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MNQ | 2023 | 111 | 48 | 1 | 1,1752 | 1,2216 | 1,0905 | 1,1357 | 2.669,48 | 5,3429 | 8,9873 | 0,0481 |
| MNQ | 2024 | 101 | 37 | 0 | 0,8650 | 0,8825 | 0,8005 | 0,8178 | -3.626,80 | -12,2117 | 18,9890 | -0,1209 |
| MNQ | 2025 | 65 | 29 | 0 | 1,2599 | 1,2039 | 1,1917 | 1,1382 | 1.671,64 | 6,8810 | 11,8422 | 0,1059 |
| MNQ | 2026 | 20 | 7 | 0 | 0,6485 | 0,6765 | 0,6105 | 0,6375 | -1.595,76 | -5,2231 | 7,4398 | -0,2612 |
| NQ | 2023 | 9 | 6 | 103 | n/d | n/d | n/d | n/d | 2.673,74 | 9,2728 | 2,0605 | 1,0303 |
| NQ | 2024 | 11 | 1 | 90 | 0,1861 | 0,1897 | 0,1713 | 0,1748 | -2.666,68 | -8,6112 | 10,3909 | -0,7828 |
| NQ | 2025 | 2 | 1 | 63 | n/d | n/d | n/d | n/d | 414,72 | 0,9374 | 1,0366 | 0,4687 |
| NQ | 2026 | 1 | 0 | 19 | n/d | n/d | n/d | n/d | -405,14 | -1,0236 | 1,0236 | -1,0236 |
| ES | 2023 | 1 | 0 | 132 | n/d | n/d | n/d | n/d | -392,64 | -1,0306 | 1,0306 | -1,0306 |
| ES | 2024 | 1 | 0 | 132 | n/d | n/d | n/d | n/d | -242,64 | -1,0784 | 1,0784 | -1,0784 |
| ES | 2025 | 0 | 0 | 117 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| ES | 2026 | 0 | 0 | 51 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| CONJUNTO_EFECTIVO | 2023 | 112 | 48 | 235 | 1,1555 | 1,1983 | 1,0718 | 1,1135 | 2.276,84 | 4,3123 | 8,9873 | 0,0385 |
| CONJUNTO_EFECTIVO | 2024 | 102 | 37 | 222 | 0,8512 | 0,8727 | 0,7866 | 0,8080 | -3.869,44 | -13,2901 | 20,0674 | -0,1303 |
| CONJUNTO_EFECTIVO | 2025 | 65 | 29 | 180 | 1,2599 | 1,2039 | 1,1917 | 1,1382 | 1.671,64 | 6,8810 | 11,8422 | 0,1059 |
| CONJUNTO_EFECTIVO | 2026 | 20 | 7 | 70 | 0,6485 | 0,6765 | 0,6105 | 0,6375 | -1.595,76 | -5,2231 | 7,4398 | -0,2612 |

### 3.2 Filtro (b)

| Instrumento | Año | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MNQ | 2023 | 25 | 16 | 1 | 2,4334 | 2,3973 | 2,1930 | 2,1596 | 3.482,10 | 10,3016 | 3,2076 | 0,4121 |
| MNQ | 2024 | 23 | 7 | 0 | 0,6661 | 0,7035 | 0,5981 | 0,6317 | -1.889,82 | -5,8448 | 6,9798 | -0,2541 |
| MNQ | 2025 | 15 | 8 | 0 | 1,3392 | 1,2863 | 1,2446 | 1,1912 | 432,92 | 1,5918 | 3,1080 | 0,1061 |
| MNQ | 2026 | 6 | 5 | 0 | n/d | n/d | n/d | n/d | 2.138,88 | 5,6731 | 1,0288 | 0,9455 |
| NQ | 2023 | 5 | 2 | 21 | n/d | n/d | n/d | n/d | 564,30 | 2,7986 | 2,0605 | 0,5597 |
| NQ | 2024 | 5 | 1 | 18 | n/d | n/d | n/d | n/d | -795,84 | -2,3870 | 4,1667 | -0,4774 |
| NQ | 2025 | 0 | 0 | 15 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| NQ | 2026 | 0 | 0 | 6 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| ES | 2023 | 0 | 0 | 28 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| ES | 2024 | 0 | 0 | 32 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| ES | 2025 | 0 | 0 | 27 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| ES | 2026 | 0 | 0 | 13 | n/d | n/d | n/d | n/d | 0,00 | 0,0000 | 0,0000 | n/d |
| CONJUNTO_EFECTIVO | 2023 | 25 | 16 | 49 | 2,4334 | 2,3973 | 2,1930 | 2,1596 | 3.482,10 | 10,3016 | 3,2076 | 0,4121 |
| CONJUNTO_EFECTIVO | 2024 | 23 | 7 | 50 | 0,6661 | 0,7035 | 0,5981 | 0,6317 | -1.889,82 | -5,8448 | 6,9798 | -0,2541 |
| CONJUNTO_EFECTIVO | 2025 | 15 | 8 | 42 | 1,3392 | 1,2863 | 1,2446 | 1,1912 | 432,92 | 1,5918 | 3,1080 | 0,1061 |
| CONJUNTO_EFECTIVO | 2026 | 6 | 5 | 19 | n/d | n/d | n/d | n/d | 2.138,88 | 5,6731 | 1,0288 | 0,9455 |

## 4. Conjunto bruto vs efectivo

| Conjunto | Brazo | Ops | Ops/año | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bruto MNQ+NQ+ES | Baseline | 322 | 92.82 | 708 | 1,0360 | 1,0473 | 0,9640 | 0,9757 | -1.500,08 | -6,7444 | 29,7712 | -0,0209 |
| Bruto MNQ+NQ+ES | Filtro (b) | 79 | 22.77 | 161 | 1,4485 | 1,4301 | 1,3195 | 1,3014 | 3.932,54 | 12,1333 | 12,6862 | 0,1536 |
| Efectivo (NQ no duplica MNQ) | Baseline | 299 | 86.19 | 707 | 1,0284 | 1,0442 | 0,9574 | 0,9733 | -1.516,72 | -7,3198 | 22,0974 | -0,0245 |
| Efectivo (NQ no duplica MNQ) | Filtro (b) | 69 | 19.89 | 160 | 1,5216 | 1,5296 | 1,3816 | 1,3878 | 4.164,08 | 11,7218 | 8,2117 | 0,1699 |

El conjunto bruto suma las tres corridas y **no** es una muestra independiente. La puerta usa el efectivo: MNQ y NQ comparten señal; se conserva una. ES es otro índice, pero sigue correlacionado. El DD conjunto no es la DD de una cuenta única. 

## 5. Puerta

- 1R nominal: **400 USD**; riesgo efectivo medio: ver tablas. 
- Ops brutas con filtro: **79**; por año: **22.77**. 
- Ops efectivas con filtro: **69**; por año: **19.89**; mínimo: **138.75**. 
- PF neto R filtro: **1,3816** vs baseline **0,9574**; PF >: **sí**. 
- R medio filtro: **0,1699** vs baseline **-0,0245**; R >: **sí**. 
- Muestra suficiente: **no**. Veredicto: **falta de muestra; no aprobado**. 
- Ni las brutas ni las efectivas llegan a 40/año. No se aprueba por PF con muestra corta. 

## 6. Tabla final del brazo que sobrevive

Conjunto: **efectivo** · brazo: **baseline** · ops: **299**. Filas agrupadas por hora de señal; PnL bruto antes de slippage; neto después de slippage y fees. 

| bloque | hora entrada | hora salida | duración (min) | ops | contratos | PnL bruto USD | PnL bruto R | slippage USD | costos USD | neto USD | neto R | neto total USD | neto total R | PF neto R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ganadoras | 10:00 | 14:04 | 207,3 | 26 | 2,88 | 496,57 | 1,5622 | 2,89 | 5,42 | 488,25 | 1,5361 | 12.694,50 | 39,9374 | ∞ |
| Ganadoras | 11:00 | 13:53 | 140,4 | 37 | 4,30 | 492,26 | 1,4572 | 4,29 | 8,08 | 479,89 | 1,4216 | 17.756,08 | 52,5979 | ∞ |
| Ganadoras | 12:00 | 14:11 | 105,3 | 22 | 5,32 | 462,98 | 1,3777 | 5,32 | 10,00 | 447,66 | 1,3335 | 9.848,54 | 29,3379 | ∞ |
| Ganadoras | 13:00 | 14:31 | 58,8 | 23 | 5,70 | 446,02 | 1,2723 | 5,61 | 10,71 | 429,71 | 1,2258 | 9.883,22 | 28,1933 | ∞ |
| Ganadoras | 14:00 | 15:21 | 54,3 | 10 | 3,70 | 420,07 | 1,2015 | 3,72 | 6,96 | 409,39 | 1,1716 | 4.093,94 | 11,7163 | ∞ |
| Ganadoras | 15:00 | 15:48 | 21,7 | 3 | 5,67 | 324,50 | 0,8879 | 5,67 | 10,65 | 308,18 | 0,8420 | 924,54 | 2,5259 | n/d |
| Ganadoras — total | — | 14:16 | 122,8 | 121 | 4,43 | 468,95 | 1,3949 | 4,41 | 8,33 | 456,21 | 1,3579 | 55.200,82 | 164,3087 | ∞ |
| Perdedoras | 10:00 | 12:08 | 87,4 | 41 | 2,85 | -319,33 | -0,9646 | 2,85 | 5,36 | -327,55 | -0,9893 | -13.429,46 | -40,5619 | 0,0000 |
| Perdedoras | 11:00 | 13:04 | 94,1 | 63 | 4,06 | -298,72 | -0,9288 | 4,42 | 7,69 | -310,83 | -0,9725 | -19.582,54 | -61,2689 | 0,0000 |
| Perdedoras | 12:00 | 13:29 | 59,6 | 41 | 5,05 | -300,96 | -0,9069 | 5,76 | 9,57 | -316,29 | -0,9533 | -12.967,92 | -39,0840 | 0,0000 |
| Perdedoras | 13:00 | 14:09 | 36,0 | 23 | 7,00 | -318,86 | -0,9111 | 7,14 | 13,16 | -339,16 | -0,9683 | -7.800,68 | -22,2705 | 0,0000 |
| Perdedoras | 14:00 | 14:53 | 28,0 | 6 | 6,17 | -302,67 | -0,8771 | 6,17 | 11,59 | -320,43 | -0,9282 | -1.922,56 | -5,5692 | n/d |
| Perdedoras | 15:00 | 15:48 | 37,2 | 4 | 6,50 | -234,88 | -0,6650 | 6,50 | 12,22 | -253,59 | -0,7185 | -1.014,38 | -2,8740 | n/d |
| Perdedoras — total | — | 13:13 | 73,6 | 178 | 4,52 | -305,28 | -0,9220 | 4,83 | 8,53 | -318,64 | -0,9642 | -56.717,54 | -171,6285 | 0,0000 |

`PF` se escribe solo con 10 operaciones o más; si no, `n/d`. El PF por bloque es degenerado (∞ en ganadoras y 0 en perdedoras); sirve para leer la tabla, no para comparar horas. 

## 7. Reproducir y verificar

```bash
python var/sizing_riesgo_fijo/measure_sizing_riesgo_fijo.py --instrument MNQ
python var/sizing_riesgo_fijo/measure_sizing_riesgo_fijo.py --instrument NQ
python var/sizing_riesgo_fijo/measure_sizing_riesgo_fijo.py --instrument ES
python var/sizing_riesgo_fijo/measure_sizing_riesgo_fijo.py --combine
python var/sizing_riesgo_fijo/verify_sizing_riesgo_fijo.py
python -m pytest tests/test_sizing_riesgo_fijo_20261213.py -q
sha256sum -c var/sizing_riesgo_fijo/SHA256SUMS_SIZING_RIESGO_FIJO.txt
```

Resultado observado: RESULTADO: OK
VERIFY_EXIT=0
8 passed
PYTEST_EXIT=0
SHA_EXIT=0  

## 8. Límites

- El filtro se seleccionó en un cohorte TP3 anterior; aquí se aplica al perfil actual TP2.0 sin re-elegirlo. Es una prueba de la regla congelada, no una segunda selección. 
- 1R = 400 USD es un presupuesto, no un riesgo exacto: el contrato entero deja el riesgo efectivo por debajo en muchas operaciones. 
- NQ/ES pueden seguir descartando por tamaño; es un resultado del contrato, no un bug. 
- El conjunto no es un portfolio: suma corridas con capital separado. La DD conjunta es optimista. 
- MNQ/NQ duplican señal; ES está correlacionado. El conteo efectivo sigue siendo una cota optimista de información independiente. 
- El motor usa velas de 1 minuto; no modela cola, latencia variable ni impacto. 
- Backtest retrospectivo; no es forward, holdout nuevo ni LIVE. No se abrió 2026-07. 
- No se modificó ningún archivo de `server/` ni `profiles/live_8765/`; el hash de config sigue siendo `7061d5fd…`. El estudio no abrió ni escribió la DB ni el 8765; la DB pudo cambiar por el proceso vivo ajeno a este estudio. No hay commits. 
