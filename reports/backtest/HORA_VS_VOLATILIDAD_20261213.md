# ¿Hora o volatilidad? MNQ baseline 297

**Fecha:** 2026-12-13. **Pre-registro:** `var/hora_vs_volatilidad/PREREGISTRO_HORA_VS_VOLATILIDAD_20261213.md` · `4298cdba0674ac4417bb039d6c627371d1361de9a41d7b531ed6b16df6d873ad`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.  
**Trades:** `var/mes_micro/trades_MNQ.csv` · `996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440`.  
**Periodo:** 2023-01-10 → 2026-06-30. **Regla:** hora de señal; 13:00–15:00 congelado.  
**Hora de entrada vs señal:** 7 de 297 operaciones cambian de hora entre la señal y la entrada. La descripción y la tabla final usan **hora real de entrada**; el filtro y el control usan **hora de señal**, que es la regla congelada.  

## 0. Respuesta corta

**Separación ganadoras/perdedoras:** mediana de volatilidad previa 0,0351 en ganadoras vs 0,0393 en perdedoras; rango previo 80,75 vs 86,88; OR/ATR 0,3359 vs 0,3406; volumen relativo 0,92 vs 0,94.  
**¿Hora o volatilidad?** No supera la regla congelada: en el tramo bajo, 13–15 tiene PF neto R 1.172 y R medio 0.0823, frente a 1.2616 y 0.1319 de 10–12. En medio y alto el filtro gana, pero el tramo alto solo tiene 8 operaciones. La dirección no es estable: la volatilidad ordena el resultado.  
**Variante continua (> mediana 0,0366):** 148 ops, PF neto R **0,7879**, neto R **-19,9711**. No merece seguir; el filtro de hora queda como único hallazgo y sin aprobar.  

## 1. Features (solo pre-entrada)

| Medida | Definición | n disponible |
|---|---|---:|
| `or_atr` | ancho 09:00–10:00 / ATR14 de las 14 sesiones previas | 292 |
| `prev_range` | máximo−mínimo de las 60 barras anteriores a la entrada | 297 |
| `vol_60m` | desviación poblacional de retornos 1m de esas 60 barras ×100 | 297 |
| `vol_rel` | volumen de la hora de reloj anterior / media de 20 sesiones previas | 286 |

Ventanas estrictamente anteriores a `entry_ts`; ATR diario solo con sesiones previas; sin datos nuevos.  

## 2. Descripción por hora de entrada

| Grupo | Ops | Ganadoras | OR/ATR | Rango previo | Vol 60m | Volumen rel. |
|---|---:|---:|---:|---:|---:|---:|
| 10-12 | 227 | 85 | 0,3328 | 86,75 | 0,0396 | 0,95 |
| 13-15 | 70 | 36 | 0,3655 | 74,38 | 0,0316 | 0,86 |

| Hora | Ops | Ganadoras | OR/ATR | Rango previo | Vol 60m | Volumen rel. | n OR/ATR | n Vol 60m | n Vol rel. |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10:00 | 67 | 26 | 0,2903 | 99,25 | 0,0502 | 0,94 | 66 | 67 | 65 |
| 11:00 | 95 | 34 | 0,3386 | 78,25 | 0,0381 | 0,98 | 94 | 95 | 93 |
| 12:00 | 65 | 25 | 0,3592 | 82,25 | 0,0341 | 0,94 | 63 | 65 | 63 |
| 13:00 | 45 | 22 | 0,3510 | 76,25 | 0,0325 | 0,84 | 44 | 45 | 43 |
| 14:00 | 18 | 11 | 0,3809 | 86,50 | 0,0319 | 0,86 | 18 | 18 | 15 |
| 15:00 | 7 | 3 | 0,4309 | 61,00 | 0,0252 | 0,92 | 7 | 7 | 7 |

**Ganadoras vs perdedoras (medianas):**

| Grupo | Ops | OR/ATR | Rango previo | Vol 60m | Volumen rel. |
|---|---:|---:|---:|---:|---:|
| Ganadoras | 121 | 0,3359 | 80,75 | 0,0351 | 0,92 |
| Perdedoras | 176 | 0,3406 | 86,88 | 0,0393 | 0,94 |

## 3. Control por volatilidad: tres tramos iguales

| Tramo | Ops | Ganadoras | Mediana vol 60m | PF neto R | PF neto USD | Neto USD | Neto R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bajo | 99 | 48 | 0,0250 | 1,2292 | 1,2116 | 3561,34 | 11,2225 | 0,1134 |
| medio | 99 | 41 | 0,0366 | 1,0616 | 1,0870 | 1543,18 | 3,3234 | 0,0336 |
| alto | 99 | 32 | 0,0545 | 0,7032 | 0,7219 | -5985,96 | -19,7567 | -0,1996 |

Dentro de cada tramo, 13:00–15:00 contra 10:00–12:59:

| Tramo | Lado | Ops | PF neto R | PF neto USD | Neto R | R medio |
|---|---|---:|---:|---:|---:|---:|
| bajo | 13-15 señal | 37 | 1,1720 | 1,1170 | 3,0434 | 0,0823 |
| bajo | 10-12 señal | 62 | 1,2616 | 1,2670 | 8,1791 | 0,1319 |
| medio | 13-15 señal | 24 | 1,5863 | 1,6825 | 5,6432 | 0,2351 |
| medio | 10-12 señal | 75 | 0,9477 | 0,9499 | -2,3198 | -0,0309 |
| alto | 13-15 señal | 8 | 1,8951 | 1,9695 | 3,0351 | 0,3794 |
| alto | 10-12 señal | 91 | 0,6393 | 0,6476 | -22,7918 | -0,2505 |

**Regla congelada:** la hora sobrevive solo si en los tres tramos PF 13–15 > PF 10–12 y R medio 13–15 > R medio 10–12. Resultado: **no**.  
**Lectura:** No supera la regla congelada: en el tramo bajo, 13–15 tiene PF neto R 1.172 y R medio 0.0823, frente a 1.2616 y 0.1319 de 10–12. En medio y alto el filtro gana, pero el tramo alto solo tiene 8 operaciones. La dirección no es estable: la volatilidad ordena el resultado.  

## 4. Variante continua: solo `vol_60m > mediana`

Mediana congelada: **0,036594**. Operaciones: **148**.  

| Brazo | Ops | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline 297 | 297 | 0,9693 | 0,9843 | -881,44 | -5,2108 | 21,0190 | -0,0175 |
| Hora 13-15 | 69 | 1,3816 | 1,3878 | 4164,08 | 11,7218 | 8,2117 | 0,1699 |
| Variante > mediana | 148 | 0,7879 | 0,8049 | -6019,06 | -19,9711 | 26,2464 | -0,1349 |

**Condiciones de continuación:** PF R > 0,9693 (baseline), > 1,3816 (hora) y neto R > 0. Resultado: **no**.  
Esta es la **prueba 1** de la familia de volatilidad; no hay otra rejilla.  

## 5. Veredicto en dos líneas

1. **¿Hora o volatilidad?** La hora no sobrevive de forma estable: en el tramo bajo se invierte y en el alto el filtro solo tiene 8 operaciones. La volatilidad ordena el resultado; no se atribuye a la hora un efecto propio.  
2. **¿Variante continua?** La variante > mediana no supera a la vez baseline, filtro de hora y neto R > 0; no merece seguir. El filtro de hora queda como único hallazgo y sin aprobar.  

## 6. Tabla de operaciones de la variante

**148** operaciones; ganadoras primero, perdedoras después; cada bloque por hora real de entrada.  

| bloque | instrumento | entrada | salida | duración (min) | contratos | PnL bruto USD | PnL bruto R | slippage USD | costos USD | neto USD | neto R |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ganadoras | MNQ | 10:38 | 15:54 | 316,0 | 3 | 768,00 | 2,6806 | 3,00 | 5,64 | 759,36 | 2,6505 |
| Ganadoras | MNQ | 10:47 | 14:01 | 194,0 | 3 | 520,50 | 1,5491 | 3,00 | 5,64 | 511,86 | 1,5234 |
| Ganadoras | MNQ | 10:47 | 15:25 | 278,0 | 3 | 673,50 | 1,7888 | 3,00 | 5,64 | 664,86 | 1,7659 |
| Ganadoras | MNQ | 10:29 | 10:57 | 28,0 | 4 | 586,00 | 1,5103 | 4,00 | 7,52 | 574,48 | 1,4806 |
| Ganadoras | MNQ | 10:20 | 11:44 | 84,0 | 2 | 554,00 | 1,5965 | 2,00 | 3,76 | 548,24 | 1,5799 |
| Ganadoras | MNQ | 10:46 | 11:40 | 54,0 | 2 | 345,00 | 1,2591 | 2,00 | 3,76 | 339,24 | 1,2381 |
| Ganadoras | MNQ | 10:52 | 15:56 | 304,0 | 1 | 51,00 | 0,2488 | 1,00 | 1,88 | 48,12 | 0,2347 |
| Ganadoras | MNQ | 10:29 | 11:57 | 88,0 | 2 | 681,00 | 1,8556 | 2,00 | 3,76 | 675,24 | 1,8399 |
| Ganadoras | MNQ | 10:39 | 15:22 | 283,0 | 3 | 727,50 | 2,2877 | 3,00 | 5,64 | 718,86 | 2,2606 |
| Ganadoras | MNQ | 10:31 | 15:56 | 325,0 | 2 | 158,00 | 0,5197 | 2,00 | 3,76 | 152,24 | 0,5008 |
| Ganadoras | MNQ | 10:44 | 12:47 | 123,0 | 4 | 564,00 | 1,6988 | 4,00 | 7,52 | 552,48 | 1,6641 |
| Ganadoras | MNQ | 10:50 | 12:24 | 94,0 | 3 | 648,00 | 2,3102 | 3,00 | 5,64 | 639,36 | 2,2794 |
| Ganadoras | MNQ | 10:28 | 11:59 | 91,0 | 2 | 489,00 | 1,5475 | 2,00 | 3,76 | 483,24 | 1,5292 |
| Ganadoras | MNQ | 10:38 | 15:56 | 318,0 | 2 | 189,00 | 0,5592 | 2,00 | 3,76 | 183,24 | 0,5421 |
| Ganadoras | MNQ | 10:32 | 11:27 | 55,0 | 3 | 594,00 | 1,9604 | 3,00 | 5,64 | 585,36 | 1,9319 |
| Ganadoras | MNQ | 10:22 | 15:56 | 334,0 | 3 | 544,50 | 1,7286 | 3,00 | 5,64 | 535,86 | 1,7011 |
| Ganadoras | MNQ | 10:23 | 12:39 | 136,0 | 2 | 526,00 | 1,9481 | 2,00 | 3,76 | 520,24 | 1,9268 |
| Ganadoras | MNQ | 10:28 | 15:56 | 328,0 | 2 | 113,00 | 0,4036 | 2,00 | 3,76 | 107,24 | 0,3830 |
| Ganadoras | MNQ | 10:37 | 12:08 | 91,0 | 1 | 296,22 | 1,3973 | 1,22 | 1,88 | 293,12 | 1,3826 |
| Ganadoras | MNQ | 11:35 | 12:31 | 56,0 | 10 | 645,00 | 1,6329 | 10,00 | 18,80 | 616,20 | 1,5600 |
| Ganadoras | MNQ | 11:17 | 15:56 | 279,0 | 2 | 424,00 | 1,1277 | 2,00 | 3,76 | 418,24 | 1,1123 |
| Ganadoras | MNQ | 11:31 | 13:47 | 136,0 | 7 | 822,50 | 2,2381 | 7,00 | 13,16 | 802,34 | 2,1832 |
| Ganadoras | MNQ | 11:20 | 15:56 | 276,0 | 4 | 748,00 | 1,9179 | 4,00 | 7,52 | 736,48 | 1,8884 |
| Ganadoras | MNQ | 11:23 | 11:30 | 7,0 | 8 | 636,00 | 1,7473 | 8,00 | 15,04 | 612,96 | 1,6840 |
| Ganadoras | MNQ | 11:27 | 11:59 | 32,0 | 6 | 720,00 | 1,9835 | 6,00 | 11,28 | 702,72 | 1,9359 |
| Ganadoras | MNQ | 11:20 | 15:56 | 276,0 | 2 | 468,00 | 1,3036 | 2,00 | 3,76 | 462,24 | 1,2876 |
| Ganadoras | MNQ | 11:56 | 12:00 | 4,0 | 8 | 544,00 | 1,4860 | 8,00 | 15,04 | 520,96 | 1,4231 |
| Ganadoras | MNQ | 11:23 | 12:03 | 40,0 | 7 | 371,00 | 1,0392 | 7,00 | 13,16 | 350,84 | 0,9827 |
| Ganadoras | MNQ | 11:08 | 15:56 | 288,0 | 3 | 297,00 | 0,8390 | 3,00 | 5,64 | 288,36 | 0,8146 |
| Ganadoras | MNQ | 11:25 | 12:54 | 89,0 | 2 | 427,00 | 1,5471 | 2,00 | 3,76 | 421,24 | 1,5262 |
| Ganadoras | MNQ | 11:48 | 13:30 | 102,0 | 2 | 411,00 | 1,3520 | 2,00 | 3,76 | 405,24 | 1,3330 |
| Ganadoras | MNQ | 11:27 | 12:16 | 49,0 | 4 | 690,00 | 2,0414 | 4,00 | 7,52 | 678,48 | 2,0073 |
| Ganadoras | MNQ | 11:22 | 12:00 | 38,0 | 2 | 635,00 | 2,1897 | 2,00 | 3,76 | 629,24 | 2,1698 |
| Ganadoras | MNQ | 11:47 | 12:12 | 25,0 | 4 | 742,00 | 2,5944 | 4,00 | 7,52 | 730,48 | 2,5541 |
| Ganadoras | MNQ | 12:32 | 15:56 | 204,0 | 3 | 63,00 | 0,1680 | 3,00 | 5,64 | 54,36 | 0,1450 |
| Ganadoras | MNQ | 12:00 | 14:52 | 172,0 | 2 | 294,00 | 1,0280 | 2,00 | 3,76 | 288,24 | 1,0078 |
| Ganadoras | MNQ | 12:40 | 15:56 | 196,0 | 2 | 55,00 | 0,1562 | 2,00 | 3,76 | 49,24 | 0,1399 |
| Ganadoras | MNQ | 12:29 | 13:30 | 61,0 | 8 | 688,00 | 1,8802 | 8,00 | 15,04 | 664,96 | 1,8172 |
| Ganadoras | MNQ | 12:17 | 13:02 | 45,0 | 4 | 398,00 | 1,1535 | 4,00 | 7,52 | 386,48 | 1,1201 |
| Ganadoras | MNQ | 12:09 | 15:56 | 227,0 | 3 | 196,50 | 0,4962 | 3,00 | 5,64 | 187,86 | 0,4744 |
| Ganadoras | MNQ | 12:26 | 12:59 | 33,0 | 7 | 878,50 | 3,0241 | 7,00 | 13,16 | 858,34 | 2,9547 |
| Ganadoras | MNQ | 12:22 | 14:18 | 116,0 | 4 | 420,00 | 1,1602 | 4,00 | 7,52 | 408,48 | 1,1284 |
| Ganadoras | MNQ | 13:27 | 13:32 | 5,0 | 6 | 357,00 | 0,9191 | 6,00 | 11,28 | 339,72 | 0,8746 |
| Ganadoras | MNQ | 13:50 | 13:59 | 9,0 | 6 | 567,00 | 1,5426 | 6,00 | 11,28 | 549,72 | 1,4956 |
| Ganadoras | MNQ | 13:09 | 15:06 | 117,0 | 4 | 740,00 | 1,9271 | 4,00 | 7,52 | 728,48 | 1,8971 |
| Ganadoras | MNQ | 13:26 | 13:47 | 21,0 | 4 | 434,00 | 1,1213 | 4,00 | 7,52 | 422,48 | 1,0916 |
| Ganadoras | MNQ | 13:28 | 13:46 | 18,0 | 3 | 510,00 | 1,3333 | 3,00 | 5,64 | 501,36 | 1,3107 |
| Ganadoras | MNQ | 14:47 | 15:56 | 69,0 | 3 | 93,00 | 0,2583 | 3,00 | 5,64 | 84,36 | 0,2343 |
| Ganadoras | MNQ | 14:37 | 14:42 | 5,0 | 3 | 540,24 | 1,5659 | 3,24 | 5,64 | 531,36 | 1,5402 |
| Ganadoras | MNQ | 14:54 | 14:57 | 3,0 | 3 | 792,00 | 2,1377 | 3,00 | 5,64 | 783,36 | 2,1143 |
| Ganadoras | MNQ | 15:03 | 15:32 | 29,0 | 9 | 756,00 | 2,0125 | 9,00 | 16,92 | 730,08 | 1,9435 |
| Perdedoras | MNQ | 10:48 | 11:27 | 39,0 | 2 | -319,00 | -0,9969 | 2,00 | 3,76 | -324,76 | -1,0149 |
| Perdedoras | MNQ | 10:36 | 10:37 | 1,0 | 4 | -280,00 | -0,9929 | 4,00 | 7,52 | -291,52 | -1,0338 |
| Perdedoras | MNQ | 10:52 | 13:37 | 165,0 | 3 | -306,00 | -0,9951 | 3,00 | 5,64 | -314,64 | -1,0232 |
| Perdedoras | MNQ | 10:48 | 11:09 | 21,0 | 4 | -330,00 | -0,9940 | 4,00 | 7,52 | -341,52 | -1,0287 |
| Perdedoras | MNQ | 10:37 | 11:21 | 44,0 | 4 | -314,00 | -0,9937 | 4,00 | 7,52 | -325,52 | -1,0301 |
| Perdedoras | MNQ | 10:29 | 11:59 | 90,0 | 3 | -385,50 | -0,9961 | 3,00 | 5,64 | -394,14 | -1,0184 |
| Perdedoras | MNQ | 10:55 | 11:33 | 38,0 | 4 | -362,00 | -0,9945 | 4,00 | 7,52 | -373,52 | -1,0262 |
| Perdedoras | MNQ | 10:52 | 11:50 | 58,0 | 3 | -361,50 | -0,9959 | 3,00 | 5,64 | -370,14 | -1,0197 |
| Perdedoras | MNQ | 10:22 | 10:26 | 4,0 | 3 | -360,00 | -0,9959 | 3,00 | 5,64 | -368,64 | -1,0198 |
| Perdedoras | MNQ | 10:43 | 15:00 | 257,0 | 2 | -266,00 | -0,9963 | 2,00 | 3,76 | -271,76 | -1,0178 |
| Perdedoras | MNQ | 10:49 | 11:18 | 29,0 | 3 | -346,50 | -0,9957 | 3,00 | 5,64 | -355,14 | -1,0205 |
| Perdedoras | MNQ | 10:41 | 15:56 | 315,0 | 3 | -240,00 | -0,7306 | 3,00 | 5,64 | -248,64 | -0,7569 |
| Perdedoras | MNQ | 10:46 | 13:08 | 142,0 | 4 | -394,00 | -0,9949 | 4,00 | 7,52 | -405,52 | -1,0240 |
| Perdedoras | MNQ | 10:44 | 12:02 | 78,0 | 2 | -324,00 | -0,9969 | 2,00 | 3,76 | -329,76 | -1,0146 |
| Perdedoras | MNQ | 10:52 | 11:12 | 20,0 | 3 | -361,50 | -0,9959 | 3,00 | 5,64 | -370,14 | -1,0197 |
| Perdedoras | MNQ | 10:33 | 10:51 | 18,0 | 5 | -390,00 | -0,9936 | 5,00 | 9,40 | -404,40 | -1,0303 |
| Perdedoras | MNQ | 10:22 | 15:56 | 334,0 | 4 | 6,00 | 0,0160 | 4,00 | 7,52 | -5,52 | -0,0148 |
| Perdedoras | MNQ | 10:53 | 11:50 | 57,0 | 3 | -321,00 | -0,9953 | 3,00 | 5,64 | -329,64 | -1,0221 |
| Perdedoras | MNQ | 10:41 | 12:32 | 111,0 | 4 | -358,00 | -0,9944 | 4,00 | 7,52 | -369,52 | -1,0264 |
| Perdedoras | MNQ | 10:45 | 11:00 | 15,0 | 3 | -297,00 | -0,9950 | 3,00 | 5,64 | -305,64 | -1,0239 |
| Perdedoras | MNQ | 10:53 | 11:55 | 62,0 | 3 | -364,50 | -0,9959 | 3,00 | 5,64 | -373,14 | -1,0195 |
| Perdedoras | MNQ | 10:47 | 11:08 | 21,0 | 2 | -318,00 | -0,9969 | 2,00 | 3,76 | -323,76 | -1,0149 |
| Perdedoras | MNQ | 10:33 | 11:41 | 68,0 | 2 | -282,00 | -0,9965 | 2,00 | 3,76 | -287,76 | -1,0168 |
| Perdedoras | MNQ | 10:29 | 14:04 | 215,0 | 3 | -369,00 | -0,9960 | 3,00 | 5,64 | -377,64 | -1,0193 |
| Perdedoras | MNQ | 10:19 | 10:41 | 22,0 | 3 | -300,00 | -0,9950 | 3,00 | 5,64 | -308,64 | -1,0237 |
| Perdedoras | MNQ | 10:36 | 10:43 | 7,0 | 2 | -283,00 | -0,9965 | 2,00 | 3,76 | -288,76 | -1,0168 |
| Perdedoras | MNQ | 10:43 | 11:28 | 45,0 | 2 | -321,00 | -0,9969 | 2,00 | 3,76 | -326,76 | -1,0148 |
| Perdedoras | MNQ | 10:52 | 10:52 | 0,0 | 3 | -286,50 | -0,9948 | 3,00 | 5,64 | -295,14 | -1,0248 |
| Perdedoras | MNQ | 10:27 | 15:39 | 312,0 | 2 | -305,00 | -0,9967 | 2,00 | 3,76 | -310,76 | -1,0156 |
| Perdedoras | MNQ | 10:48 | 14:30 | 222,0 | 3 | -310,50 | -0,9952 | 3,00 | 5,64 | -319,14 | -1,0229 |
| Perdedoras | MNQ | 10:52 | 11:34 | 42,0 | 2 | -291,00 | -0,9966 | 2,00 | 3,76 | -296,76 | -1,0163 |
| Perdedoras | MNQ | 10:27 | 11:37 | 70,0 | 2 | -269,00 | -0,9963 | 2,00 | 3,76 | -274,76 | -1,0176 |
| Perdedoras | MNQ | 10:43 | 12:27 | 104,0 | 2 | -386,00 | -0,9974 | 2,00 | 3,76 | -391,76 | -1,0123 |
| Perdedoras | MNQ | 10:44 | 13:28 | 164,0 | 2 | -316,00 | -0,9968 | 2,00 | 3,76 | -321,76 | -1,0150 |
| Perdedoras | MNQ | 10:24 | 10:39 | 15,0 | 2 | -360,00 | -0,9972 | 2,00 | 3,76 | -365,76 | -1,0132 |
| Perdedoras | MNQ | 11:12 | 14:36 | 204,0 | 2 | -311,00 | -0,9968 | 2,00 | 3,76 | -316,76 | -1,0153 |
| Perdedoras | MNQ | 11:18 | 13:59 | 161,0 | 4 | -322,00 | -0,9938 | 4,00 | 7,52 | -333,52 | -1,0294 |
| Perdedoras | MNQ | 11:29 | 11:50 | 21,0 | 8 | -353,92 | -0,9888 | 6,08 | 15,04 | -375,04 | -1,0478 |
| Perdedoras | MNQ | 11:19 | 14:56 | 217,0 | 2 | -282,00 | -0,9965 | 2,00 | 3,76 | -287,76 | -1,0168 |
| Perdedoras | MNQ | 11:09 | 15:16 | 247,0 | 3 | -351,00 | -0,9957 | 3,00 | 5,64 | -359,64 | -1,0203 |
| Perdedoras | MNQ | 11:05 | 13:11 | 126,0 | 2 | -27,00 | -0,9643 | 2,00 | 3,76 | -32,76 | -1,1700 |
| Perdedoras | MNQ | 11:08 | 11:31 | 23,0 | 2 | -348,00 | -0,9971 | 2,00 | 3,76 | -353,76 | -1,0136 |
| Perdedoras | MNQ | 11:42 | 15:56 | 254,0 | 2 | -121,00 | -0,4515 | 2,00 | 3,76 | -126,76 | -0,4730 |
| Perdedoras | MNQ | 11:07 | 12:36 | 89,0 | 3 | -376,50 | -0,9960 | 3,00 | 5,64 | -385,14 | -1,0189 |
| Perdedoras | MNQ | 11:01 | 11:39 | 38,0 | 3 | -325,50 | -0,9954 | 3,00 | 5,64 | -334,14 | -1,0218 |
| Perdedoras | MNQ | 11:06 | 14:37 | 211,0 | 1 | -207,00 | -0,9976 | 1,00 | 1,88 | -209,88 | -1,0115 |
| Perdedoras | MNQ | 11:25 | 12:25 | 60,0 | 3 | -313,50 | -0,9952 | 3,00 | 5,64 | -322,14 | -1,0227 |
| Perdedoras | MNQ | 11:57 | 13:49 | 112,0 | 5 | -395,00 | -0,9937 | 5,00 | 9,40 | -409,40 | -1,0299 |
| Perdedoras | MNQ | 11:42 | 12:23 | 41,0 | 5 | -376,30 | -0,9934 | 6,20 | 9,40 | -391,90 | -1,0346 |
| Perdedoras | MNQ | 11:55 | 12:09 | 14,0 | 7 | -385,00 | -0,9910 | 7,00 | 13,16 | -405,16 | -1,0429 |
| Perdedoras | MNQ | 11:24 | 12:24 | 60,0 | 3 | -319,50 | -0,9953 | 3,00 | 5,64 | -328,14 | -1,0222 |
| Perdedoras | MNQ | 11:52 | 15:47 | 235,0 | 3 | -384,00 | -0,9961 | 3,00 | 5,64 | -392,64 | -1,0185 |
| Perdedoras | MNQ | 11:43 | 15:51 | 248,0 | 3 | -349,50 | -0,9957 | 3,00 | 5,64 | -358,14 | -1,0203 |
| Perdedoras | MNQ | 11:25 | 15:56 | 271,0 | 3 | 6,00 | 0,0153 | 3,00 | 5,64 | -2,64 | -0,0067 |
| Perdedoras | MNQ | 11:05 | 13:00 | 115,0 | 3 | -259,50 | -0,9943 | 3,00 | 5,64 | -268,14 | -1,0274 |
| Perdedoras | MNQ | 11:08 | 13:32 | 144,0 | 2 | -269,00 | -0,9963 | 2,00 | 3,76 | -274,76 | -1,0176 |
| Perdedoras | MNQ | 11:35 | 12:16 | 41,0 | 2 | -329,00 | -0,9970 | 2,00 | 3,76 | -334,76 | -1,0144 |
| Perdedoras | MNQ | 11:59 | 15:56 | 237,0 | 1 | -101,00 | -0,3727 | 1,00 | 1,88 | -103,88 | -0,3833 |
| Perdedoras | MNQ | 11:41 | 12:00 | 19,0 | 1 | -220,00 | -0,9977 | 1,00 | 1,88 | -222,88 | -1,0108 |
| Perdedoras | MNQ | 11:13 | 11:45 | 32,0 | 3 | -282,00 | -0,9947 | 3,00 | 5,64 | -290,64 | -1,0252 |
| Perdedoras | MNQ | 11:40 | 11:58 | 18,0 | 7 | -381,50 | -0,9909 | 7,00 | 13,16 | -401,66 | -1,0433 |
| Perdedoras | MNQ | 11:10 | 13:11 | 121,0 | 3 | -390,00 | -0,9962 | 3,00 | 5,64 | -398,64 | -1,0182 |
| Perdedoras | MNQ | 11:34 | 11:52 | 18,0 | 6 | -385,44 | -0,9923 | 4,56 | 11,28 | -401,28 | -1,0331 |
| Perdedoras | MNQ | 11:03 | 14:33 | 210,0 | 3 | -270,00 | -0,9945 | 3,00 | 5,64 | -278,64 | -1,0263 |
| Perdedoras | MNQ | 11:52 | 11:57 | 5,0 | 3 | -372,00 | -0,9960 | 3,00 | 5,64 | -380,64 | -1,0191 |
| Perdedoras | MNQ | 11:35 | 13:16 | 101,0 | 5 | -357,50 | -0,9931 | 5,00 | 9,40 | -371,90 | -1,0331 |
| Perdedoras | MNQ | 11:57 | 12:59 | 62,0 | 4 | -368,00 | -0,9946 | 4,00 | 7,52 | -379,52 | -1,0257 |
| Perdedoras | MNQ | 11:13 | 11:22 | 9,0 | 3 | -258,00 | -0,9942 | 3,00 | 5,64 | -266,64 | -1,0275 |
| Perdedoras | MNQ | 11:39 | 11:50 | 11,0 | 2 | -381,00 | -0,9974 | 2,00 | 3,76 | -386,76 | -1,0125 |
| Perdedoras | MNQ | 11:07 | 11:30 | 23,0 | 2 | -358,00 | -0,9972 | 2,00 | 3,76 | -363,76 | -1,0133 |
| Perdedoras | MNQ | 11:45 | 11:49 | 4,0 | 10 | -385,80 | -0,9872 | 9,20 | 18,80 | -413,80 | -1,0589 |
| Perdedoras | MNQ | 11:27 | 13:09 | 102,0 | 2 | -274,00 | -0,9964 | 2,00 | 3,76 | -279,76 | -1,0173 |
| Perdedoras | MNQ | 11:02 | 11:32 | 30,0 | 2 | -303,00 | -0,9967 | 2,00 | 3,76 | -308,76 | -1,0157 |
| Perdedoras | MNQ | 12:04 | 13:45 | 101,0 | 3 | -310,50 | -0,9952 | 3,00 | 5,64 | -319,14 | -1,0229 |
| Perdedoras | MNQ | 12:13 | 15:56 | 223,0 | 2 | -223,00 | -0,7964 | 2,00 | 3,76 | -228,76 | -0,8170 |
| Perdedoras | MNQ | 12:00 | 12:31 | 31,0 | 5 | -327,50 | -0,9924 | 5,00 | 9,40 | -341,90 | -1,0361 |
| Perdedoras | MNQ | 12:46 | 12:54 | 8,0 | 9 | -292,50 | -0,9848 | 9,00 | 16,92 | -318,42 | -1,0721 |
| Perdedoras | MNQ | 12:42 | 13:30 | 48,0 | 4 | -384,00 | -0,9948 | 4,00 | 7,52 | -395,52 | -1,0247 |
| Perdedoras | MNQ | 12:45 | 13:05 | 20,0 | 3 | -360,00 | -0,9959 | 3,00 | 5,64 | -368,64 | -1,0198 |
| Perdedoras | MNQ | 12:36 | 12:47 | 11,0 | 5 | -392,50 | -0,9937 | 5,00 | 9,40 | -406,90 | -1,0301 |
| Perdedoras | MNQ | 12:13 | 13:33 | 80,0 | 3 | -343,50 | -0,9957 | 3,00 | 5,64 | -352,14 | -1,0207 |
| Perdedoras | MNQ | 12:12 | 12:14 | 2,0 | 5 | -312,50 | -0,9921 | 5,00 | 9,40 | -326,90 | -1,0378 |
| Perdedoras | MNQ | 12:21 | 13:27 | 66,0 | 2 | -300,00 | -0,9967 | 2,00 | 3,76 | -305,76 | -1,0158 |
| Perdedoras | MNQ | 12:30 | 13:27 | 57,0 | 5 | -330,00 | -0,9925 | 5,00 | 9,40 | -344,40 | -1,0358 |
| Perdedoras | MNQ | 12:52 | 12:57 | 5,0 | 7 | -355,32 | -0,9902 | 8,68 | 13,16 | -377,16 | -1,0511 |
| Perdedoras | MNQ | 12:53 | 13:01 | 8,0 | 5 | -182,50 | -0,9865 | 5,00 | 9,40 | -196,90 | -1,0643 |
| Perdedoras | MNQ | 12:05 | 12:23 | 18,0 | 5 | -372,50 | -0,9933 | 5,00 | 9,40 | -386,90 | -1,0317 |
| Perdedoras | MNQ | 12:27 | 12:31 | 4,0 | 5 | -353,80 | -0,9930 | 6,20 | 9,40 | -369,40 | -1,0368 |
| Perdedoras | MNQ | 13:32 | 13:32 | 0,0 | 12 | -375,60 | -0,9843 | 14,40 | 22,56 | -412,56 | -1,0811 |
| Perdedoras | MNQ | 13:18 | 15:56 | 158,0 | 2 | -61,00 | -0,1773 | 2,00 | 3,76 | -66,76 | -0,1941 |
| Perdedoras | MNQ | 13:44 | 14:02 | 18,0 | 7 | -353,50 | -0,9902 | 7,00 | 13,16 | -373,66 | -1,0467 |
| Perdedoras | MNQ | 13:33 | 13:42 | 9,0 | 7 | -358,82 | -0,9903 | 8,68 | 13,16 | -380,66 | -1,0506 |
| Perdedoras | MNQ | 13:35 | 13:35 | 0,0 | 2 | 0,00 | 0,0000 | 1,00 | 3,76 | -4,76 | -0,0121 |
| Perdedoras | MNQ | 13:03 | 13:59 | 56,0 | 2 | -311,00 | -0,9968 | 2,00 | 3,76 | -316,76 | -1,0153 |
| Perdedoras | MNQ | 13:38 | 15:04 | 86,0 | 2 | -318,00 | -0,9969 | 2,00 | 3,76 | -323,76 | -1,0149 |
| Perdedoras | MNQ | 14:43 | 15:00 | 17,0 | 9 | -324,00 | -0,9863 | 9,00 | 16,92 | -349,92 | -1,0652 |
| Perdedoras | MNQ | 14:52 | 14:55 | 3,0 | 5 | -360,00 | -0,9931 | 5,00 | 9,40 | -374,40 | -1,0328 |

## 7. Reproducir y verificar

```bash
python var/hora_vs_volatilidad/hora_vs_volatilidad.py
python var/hora_vs_volatilidad/verify_hora_vs_volatilidad.py
python -m pytest tests/test_hora_vs_volatilidad_20261213.py -q
sha256sum -c var/hora_vs_volatilidad/SHA256SUMS_HORA_VS_VOLATILIDAD.txt
```

Resultado observado: RESULTADO: OK
VERIFY_EXIT=0
8 passed
PYTEST_EXIT=0
SHA_EXIT=0  

## 8. Límites

- Las features usan velas de 1 minuto; no hay libro ni volumen de futuros distinto del CSV. 
- `ATR14_d` usa 14 sesiones previas, no el ATR intradía del día; es la definición pre-registrada. 
- La muestra es MNQ y el filtro de hora se aplicó al mismo periodo en que se eligió; no es OOS. 
- La variante se probó una vez, con la mediana congelada; no se busca el mejor corte. 
- No se abrió 2026-07 ni se tocó config, motor, DB o 8765. Sin commits. 
