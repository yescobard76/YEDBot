# Operaciones TP3 por hora de señal — 2026-12-13

**Fuente:** `var/tp2_vs_tp3/trades_por_brazo.csv` (brazo `tp3`, 298 operaciones), el mismo libro auditado que `reports/backtest/TP2_VS_TP3_20261213.md`.  
**Zona horaria:** America/New_York (ET), la misma que usan las velas. La hora de entrada es la hora de la vela de señal, un minuto antes del fill.  
**Hora de salida:** timestamp registrado de la salida (fin de la vela de salida); un cierre de sesión a las 15:55 se registra a las 15:56.  
**Formato:** punto de miles y coma decimal.  
**Método:** corte descriptivo de las operaciones ya auditadas. No se ejecutó el motor para las 298 operaciones, no se recalcularon sus precios y no se cambió ningún parámetro. La línea viva se toma de la misma auditoría del medidor.  
**Reproducir:** `python var/tp2_vs_tp3/hourly_breakdown.py`.  
**Alcance:** no se tocó la config viva, el motor, la DB, el 8765 ni la prueba limpia. No hay commits.  

## Tabla por bloque y hora de entrada

| bloque | hora entrada | hora salida | duración (min) | operaciones | PnL bruto | slippage | costos | neto | neto total | PF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ganadoras | 10:00 | 15:15 | 277,6 | 24 | 719,93 | 4,12 | 7,75 | 708,05 | 16.993,30 | ∞ |
| Ganadoras | 11:00 | 14:40 | 187,4 | 34 | 745,85 | 5,71 | 10,73 | 729,42 | 24.800,20 | ∞ |
| Ganadoras | 12:00 | 14:47 | 141,0 | 22 | 764,01 | 6,64 | 12,48 | 744,90 | 16.387,70 | ∞ |
| Ganadoras | 13:00 | 14:52 | 81,7 | 23 | 748,21 | 6,91 | 13,00 | 728,30 | 16.750,94 | ∞ |
| Ganadoras | 14:00 | 15:34 | 67,6 | 9 | 676,41 | 4,22 | 7,94 | 664,25 | 5.978,26 | n/d |
| Ganadoras | 15:00 | 15:56 | 29,7 | 3 | 538,00 | 7,00 | 13,16 | 517,84 | 1.553,52 | n/d |
| Ganadoras — total | — | 14:57 | 162,7 | 115 | 733,53 | 5,71 | 10,74 | 717,08 | 82.463,92 | ∞ |
| Perdedoras | 10:00 | 12:16 | 95,3 | 43 | -429,81 | 3,81 | 7,17 | -440,80 | -18.954,32 | 0,0000 |
| Perdedoras | 11:00 | 13:09 | 98,3 | 65 | -383,72 | 5,35 | 10,07 | -399,13 | -25.943,76 | 0,0000 |
| Perdedoras | 12:00 | 13:29 | 59,9 | 40 | -394,03 | 6,60 | 12,41 | -413,04 | -16.521,42 | 0,0000 |
| Perdedoras | 13:00 | 14:15 | 40,5 | 24 | -401,91 | 8,12 | 15,28 | -425,31 | -10.207,44 | 0,0000 |
| Perdedoras | 14:00 | 15:00 | 34,3 | 7 | -415,36 | 8,43 | 15,85 | -439,63 | -3.077,42 | n/d |
| Perdedoras | 15:00 | 15:48 | 37,2 | 4 | -274,50 | 8,25 | 15,51 | -298,26 | -1.193,04 | n/d |
| Perdedoras — total | — | 13:17 | 77,9 | 183 | -398,01 | 5,81 | 10,92 | -414,74 | -75.897,40 | 0,0000 |

`PnL bruto`, `slippage`, `costos` y `neto` son medias por operación. `neto total` es la suma de la hora o del bloque. `duración (min)` va desde el fill hasta la salida.  
`slippage` = `slip_1x` (1 tick por lado, 0,50 USD por tick y contrato). `costos` = `fees` (0,94 USD por contrato y lado). `neto` = `pnl_1x` = bruto − slippage − comisión.  
`PF` = suma de netos positivos / valor absoluto de la suma de netos negativos. Si la hora tiene menos de 10 operaciones, `n/d`.  
El PF de la tabla anterior es degenerado por construcción: las filas de ganadoras no tienen pérdidas (∞) y las de perdedoras no tienen ganancias (0,0000). No sirve para comparar horas. La lectura usa el PF global por hora, que mezcla ganadoras y perdedoras.  
Las 298 operaciones tienen slippage y comisión registrados; no se imputó ningún valor.  

**Reconciliación:** 298 operaciones, neto 6.566,52 USD, PF 1,0865. La suma de los dos totales de bloque da 6.566,52 USD.  

## PF global por hora (todas las operaciones)

| hora entrada | operaciones | neto total | PF |
|---|---:|---:|---:|
| 10:00 | 67 | -1.961,02 | 0,8965 |
| 11:00 | 99 | -1.143,56 | 0,9559 |
| 12:00 | 62 | -133,72 | 0,9919 |
| 13:00 | 47 | 6.543,50 | 1,6411 |
| 14:00 | 16 | 2.900,84 | 1,9426 |
| 15:00 | 7 | 360,48 | n/d |

## Lectura

- Pierden 10:00, 11:00 y 12:00: 10:00 -1.961,02 USD y PF 0,8965 (67 ops); 11:00 -1.143,56 USD y PF 0,9559 (99 ops); 12:00 -133,72 USD y PF 0,9919 (62 ops). Son 228 de las 298 operaciones.
- Ganan 13:00 y 14:00: 13:00 6.543,50 USD, PF 1,6411 (47 ops, 23/47 ganadoras); 14:00 2.900,84 USD, PF 1,9426 (16 ops, 9/16 ganadoras). Son las horas con al menos 10 operaciones y PF global por encima de 1,335. La hora con menor acierto es 13:00 (23/47, 48,9 %): la ventaja viene del tamaño de las ganadoras, no de la tasa de acierto. 15:00 gana 360,48 USD con 7 operaciones (PF n/d); no alcanza para decidir.
- 1,335 es la puerta del estudio completo, no una puerta pre-registrada para horas. Este corte es post-hoc: la concentración de 13:00 y 14:00 es una pista, no una prueba; no se cambia la ventana de entrada ni el TP.

## Prueba limpia viva al cerrar el turno

Prueba limpia viva 8765 (paper, config 7061d5fd): **92 operaciones auditadas**, **neto auditado -692,40 USD** (0,94/lado + 1 tick/lado), **PF auditado 0,9695**. Foto al generar el informe. (1 cierre de sesión reconstruido por la última vela)
