# Tablas de la comparación viva vs original

Protocolo: raw, W1-W6, 362 sesiones, 2025-01-10..2026-06-30, fill principal `next_open`. Clasificador primario armado en `trigger_ts`; `exec` coincide con `next_open` si no hay no-fills. El haircut desde `entry_ts` se conserva solo como auditoría.

## Agregado

| Variante | Trades | Neto | PF | DD | Win % | Expectancy | Avg R | Fees | Max qty |
|---|---|---|---|---|---|---|---|---|---|
| original | 38 | 661.44 | 1.13 | 1967.82 | 31.6 | 17.41 | 0.13 | 178.56 | 5 |
| viva_8c | 72 | 1481.62 | 1.17 | 2054.46 | 47.2 | 20.58 | 0.15 | 262.88 | 8 |
| viva_10c | 72 | 1544.14 | 1.18 | 1991.94 | 47.2 | 21.45 | 0.15 | 265.36 | 10 |
| viva_5c | 72 | 1500.24 | 1.18 | 1993.78 | 47.2 | 20.84 | 0.15 | 246.76 | 5 |
| viva_stop200 | 48 | 13.26 | 1.00 | 2169.90 | 43.8 | 0.28 | 0.10 | 218.24 | 8 |
| viva_validity150 | 58 | -1033.74 | 0.87 | 2748.02 | 39.7 | -17.82 | 0.03 | 187.24 | 8 |
| viva_retest12 | 73 | 1322.74 | 1.15 | 1877.54 | 45.2 | 18.12 | 0.11 | 277.76 | 8 |
| viva_tp3 | 72 | 3518.16 | 1.38 | 1756.52 | 44.4 | 48.86 | 0.25 | 267.84 | 8 |
| retr30 | 68 | 4291.10 | 1.67 | 1683.42 | 50.0 | 63.10 | 0.25 | 198.40 | 5 |
| retr33 | 72 | 6429.92 | 1.96 | 1438.12 | 51.4 | 89.30 | 0.37 | 238.08 | 8 |
| retr34 | 73 | 6268.62 | 1.98 | 1516.40 | 53.4 | 85.87 | 0.33 | 231.88 | 8 |
| viva_entry_orig | 72 | 118.06 | 1.01 | 2546.54 | 38.9 | 1.64 | 0.05 | 317.44 | 8 |
| viva_excl_1200_1400 | 40 | 942.72 | 1.19 | 1863.04 | 45.0 | 23.57 | 0.21 | 120.28 | 6 |
| viva_signal_price | 72 | 4550.66 | 1.58 | 1330.82 | 47.2 | 63.20 | 0.31 | 267.84 | 8 |
| p1_210_24 | 46 | 1992.26 | 1.37 | 1947.82 | 32.6 | 43.31 | 0.25 | 218.24 | 5 |

El agregado conserva todas las variantes probadas; las propuestas descartadas no vuelven al ranking del informe corto. Precisión: importes/ratios a 2 decimales; `Win %` y `Δ win %` a 1 decimal (el JSON conserva 2).

## Por ventana (IS/OOS, next_open)

| Ventana | Sesiones | Orig trades | Orig neto | Viva trades | Viva neto | Retr33 trades | Retr33 neto | Retr34 trades | Retr34 neto | Retr30 trades | Retr30 neto |
|---|---|---|---|---|---|---|---|---|---|---|---|
| W1 | 54 | 8 | 364.82 | 19 | 359.88 | 20 | 2284.08 | 19 | 2439.32 | 20 | 1362.98 |
| W2 | 61 | 4 | 268.40 | 8 | 71.48 | 8 | 303.20 | 9 | 625.72 | 6 | 86.90 |
| W3 | 63 | 9 | -110.46 | 18 | -883.72 | 19 | -804.48 | 19 | -805.00 | 18 | -1354.60 |
| W4 | 63 | 4 | 2034.12 | 10 | 2601.98 | 12 | 4137.84 | 12 | 3465.28 | 12 | 3585.78 |
| W5 | 60 | 5 | -1036.52 | 5 | -376.06 | 4 | 506.60 | 4 | -61.66 | 5 | 387.12 |
| W6 | 61 | 8 | -858.92 | 12 | -291.94 | 9 | 2.68 | 10 | 604.96 | 7 | 222.92 |

IS = W1–W4; OOS = W5–W6. `Retr34` = 0,34 y `Retr30` = 0,30; los cinco brazos comparten los mismos cortes de sesiones.

## Atribución de palancas y stress

| Palanca | Cambio | Δ trades | Δ neto | Δ PF | Δ DD | Δ win % | Δ expectancy |
|---|---|---|---|---|---|---|---|
| Stop 300 -> 200 | viva_stop200 vs viva | -24 | -1468.36 | -0.17 | 115.44 | -3.5 | -20.30 |
| Validez 210 -> 150 | viva_validity150 vs viva | -14 | -2515.36 | -0.30 | 693.56 | -7.6 | -38.40 |
| Retest 24 -> 12 | viva_retest12 vs viva | 1 | -158.88 | -0.02 | -176.92 | -2.0 | -2.46 |
| TP 2.0 -> 3.0 | viva_tp3 vs viva | 0 | 2036.54 | 0.21 | -297.94 | -2.8 | 28.28 |
| Entrada or_retracement/touch -> or_mid/close | viva_entry_orig vs viva | 0 | -1363.56 | -0.16 | 492.08 | -8.3 | -18.94 |
| Contratos 8 -> 5 | viva_5c vs viva | 0 | 18.62 | 0.01 | -60.68 | 0.0 | 0.26 |
| Contratos 8 -> 10 | viva_10c vs viva | 0 | 62.52 | 0.01 | -62.52 | 0.0 | 0.87 |
| Excluir entradas 12:00-14:00 | viva_excl_1200_1400 vs viva | -32 | -538.90 | 0.02 | -191.42 | -2.2 | 2.99 |
| Retracement 0.382 -> 0.30 | retr30 vs viva | -4 | 2809.48 | 0.50 | -371.04 | 2.8 | 42.52 |
| Retracement 0.382 -> 0.33 | retr33 vs viva | 0 | 4948.30 | 0.79 | -616.34 | 4.2 | 68.72 |
| Retracement 0.382 -> 0.34 | retr34 vs viva | 1 | 4787.00 | 0.81 | -538.06 | 6.2 | 65.29 |
| Retracement 0.33 vs original | retr33 vs original | 34 | 5768.48 | 0.83 | -529.70 | 19.8 | 71.89 |
| Original + validez/retest 210/24 (P1) | p1 vs original | 8 | 1330.82 | 0.24 | -20.00 | 1.0 | 25.90 |
| P1 vs viva | p1 vs viva | -26 | 510.64 | 0.20 | -106.64 | -14.6 | 22.73 |

`Stop 300 -> 200`, `Validez 210 -> 150` y `Retest 24 -> 12` son stress de gestión; el resto son sensibilidades. Ninguna se promueve.

## Fill: signal_price vs next_open

| Métrica | signal_price | next_open | Δ |
|---|---|---|---|
| Trades | 72 | 72 | 0 |
| Neto | 4550.66 | 1481.62 | 3069.04 |

## Regímenes (original / viva / retr33)

El JSON solo calcula regímenes para estos tres brazos; no hay regímenes para 0,34/0,30 y no se inventan. `Win %` a 1 decimal.

### Ancho del Opening Range

| Bucket | Orig trades | Orig net | Orig win % | Viva trades | Viva net | Viva win % | Retr33 trades | Retr33 net | Retr33 win % |
|---|---|---|---|---|---|---|---|---|---|
| OR alto | 16 | -2667.60 | 6.2 | 20 | -1239.88 | 35.0 | 20 | -193.52 | 40.0 |
| OR bajo | 13 | 2264.62 | 53.9 | 24 | 2077.08 | 54.2 | 29 | 3699.74 | 55.2 |
| OR medio | 9 | 1064.42 | 44.4 | 28 | 644.42 | 50.0 | 23 | 2923.70 | 56.5 |

### Tendencia ex ante (ER 30m)

| Bucket | Orig trades | Orig net | Orig win % | Viva trades | Viva net | Viva win % | Retr33 trades | Retr33 net | Retr33 win % |
|---|---|---|---|---|---|---|---|---|---|
| rango | 23 | 1709.32 | 39.1 | 49 | 1826.12 | 53.1 | 57 | 6569.80 | 54.4 |
| tendencia | 15 | -1047.88 | 20.0 | 23 | -344.50 | 34.8 | 15 | -139.88 | 40.0 |

### Hora de entrada ET

| Bucket | Orig trades | Orig net | Orig win % | Viva trades | Viva net | Viva win % | Retr33 trades | Retr33 net | Retr33 win % |
|---|---|---|---|---|---|---|---|---|---|
| 09-11 | 4 | 1454.38 | 75.0 | 7 | 480.64 | 57.1 | 7 | 1027.16 | 57.1 |
| 11-13 | 28 | -385.42 | 28.6 | 46 | -1337.98 | 37.0 | 44 | 3020.60 | 50.0 |
| 13-15:30 | 6 | -407.52 | 16.7 | 19 | 2338.96 | 68.4 | 21 | 2382.16 | 52.4 |

### Dirección

| Bucket | Orig trades | Orig net | Orig win % | Viva trades | Viva net | Viva win % | Retr33 trades | Retr33 net | Retr33 win % |
|---|---|---|---|---|---|---|---|---|---|
| long | 21 | 335.36 | 33.3 | 42 | 832.22 | 50.0 | 37 | 1867.46 | 46.0 |
| short | 17 | 326.08 | 29.4 | 30 | 649.40 | 43.3 | 35 | 4562.46 | 57.1 |

### Motivo de salida

| Bucket | Orig trades | Orig net | Orig win % | Viva trades | Viva net | Viva win % | Retr33 trades | Retr33 net | Retr33 win % |
|---|---|---|---|---|---|---|---|---|---|
| session_close | 5 | 1105.62 | 80.0 | 10 | 1080.66 | 80.0 | 13 | 1650.02 | 69.2 |
| stop_loss | 24 | -4890.04 | 0.0 | 36 | -8553.16 | 0.0 | 30 | -6481.46 | 0.0 |
| take_profit | 9 | 4445.86 | 88.9 | 26 | 8954.12 | 100.0 | 29 | 11261.36 | 96.5 |

## Auditoría del haircut legado (solo diagnóstico)

El clasificador primario arma el toque en `trigger_ts`. Esta tabla conserva el haircut anterior, que exigía el toque desde `entry_ts` y convertía en no-fill los toques del trigger.

| Variante | No-fills entry_ts | P&L entry_ts | No-fills trigger | P&L trigger |
|---|---|---|---|---|
| original | 1 | -8.70 | 0 | 0.00 |
| viva_8c | 9 | 2287.86 | 0 | 0.00 |
| retr33 | 7 | 2023.74 | 0 | 0.00 |
| retr34 | 8 | 2520.26 | 0 | 0.00 |
| retr30 | 4 | 1090.14 | 0 | 0.00 |
| p1_210_24 | 3 | 298.86 | 0 | 0.00 |

Los cinco brazos del informe están cubiertos; `p1_210_24` se conserva como referencia. `No-fills trigger` = 0 en todos.

## Bootstrap de bloques (delta de sesiones)

Calendario: 362 sesiones. Semilla principal 20250102; el JSON conserva la semilla 20261121. Ambas mantienen `includes_zero` y la conclusión.

| Comparación | Delta | CI95 | p two-sided | Incluye 0 |
|---|---|---|---|---|
| viva_minus_original | 820.18 | [-3646.70, 5451.06] | 0.7266 | True |
| retr33_minus_original | 5768.48 | [972.55, 10678.09] | 0.0200 | False |
| retr33_minus_viva | 4948.30 | [1946.41, 8144.61] | 0.0002 | False |
| p1_minus_original | 1330.82 | [-575.46, 3694.42] | 0.2214 | True |
| viva_5c_minus_original | 838.80 | [-3603.76, 5422.22] | 0.7176 | True |
