# Bloqueo 10:30-11:00 y 12:30-13:00 ET — histórico de la prueba limpia viva

**Generado:** 2026-12-14T01:12:51+00:00  
**Fuente:** `profiles/live_8765/yedbot.db` (fichero `5d17d52d0252edcc…`, sin WAL), modo `paper`, config `7061d5fd…`.  
**Regla:** `var/bloqueo_ventanas/PREREGISTRO_BLOQUEO_1030_1230_20261213.md` (`c37874a2e76e51a0a8a447e165caefda06cf65faf504d21321153f9b2216e43e`); ventanas semiabiertas sobre la hora real del fill.  
**Barras:** `var/tp2_vs_tp3/bars_usadas.csv` (`4f38f52778999642…`).  
**Cohorte:** 240 operaciones auditadas de 240 registradas con la config viva; 0 sin vela, 2 cierres de sesión reconstruidos. Última entrada: 2025-06-11.  
**Método:** descomposición del libro por hora de entrada (`entry_ts`). No se re-ejecuta el motor ni se recalcula ninguna señal. Una operación abierta antes del bloqueo no se toca: solo se excluyen las entradas cuyo fill cae dentro de la ventana.  
**Libro principal:** el registrado por el motor (`pnl` y `r_multiple` de la DB), que es el histórico real de la prueba.  
**Libro de control:** auditoría con la convención de los informes anteriores: entrada en el open de la vela siguiente + 1 tick, comisión 0,94 USD por contrato y lado, 1 tick de deslizamiento por lado. Sirve para comparar con el backtest.  
**Alcance:** solo lectura. No se tocó la config viva, el motor, la DB ni el proceso 8765. No hay commits.  

## 1. Resultado principal (libro registrado)

| libro | ops | ganadoras | perdedoras | acierto % | neto USD | neto R | PF USD | PF R | R medio | DD máx R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Completo (sin bloqueo) | 240 | 102 | 138 | 42,5 | 13.454,48 | 30,7500 | 1,2051 | 1,2339 | 0,1281 | 10,2000 |
| Permitido (con bloqueo) | 174 | 81 | 93 | 46,5 | 19.660,58 | 41,2900 | 1,4359 | 1,4598 | 0,2373 | 8,3100 |
| Bloqueado (lo que se quita) | 66 | 21 | 45 | 31,8 | -6.206,10 | -10,5400 | 0,6970 | 0,7469 | -0,1597 | 14,5100 |

**Diferencia del bloqueo:** neto 6.206,10 USD; neto 10,5400 R; PF USD 0,2308; PF R 0,2259; R medio 0,1092; DD máxima baja 1,8900 R; acierto 4,0 puntos.  
Se bloquean **66 de 240** operaciones (27,50 %), con 21 ganadoras y 45 perdedoras.

## 2. El mismo corte con la auditoría de costes

| libro | ops | ganadoras | perdedoras | neto USD | neto R | PF USD | PF R | R medio | DD máx R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Completo (sin bloqueo) | 240 | 96 | 144 | 40,0 | -3.480,74 | -8,0871 | 0,9521 | 0,9451 | -0,0337 | 22,1114 |
| Permitido (con bloqueo) | 174 | 75 | 99 | 43,1 | 6.234,74 | 10,8971 | 1,1250 | 1,1087 | 0,0626 | 16,8646 |
| Bloqueado (lo que se quita) | 66 | 21 | 45 | 31,8 | -9.715,48 | -18,9842 | 0,5748 | 0,5966 | -0,2876 | 21,3113 |

La auditoría da una diferencia de 9.715,48 USD y 0,1636 de PF R. El signo y el orden de los tres libros coinciden con el libro registrado. La diferencia de nivel viene del precio de entrada (next open en vez del fill registrado) y del coste (0,94 por lado y 1 tick por lado en vez de la comisión de la config).  
El neto registrado del motor es más alto: la prueba limpia llenó en el precio de la señal, y la auditoría exige el open de la vela siguiente. Ninguno de los dos libros cambia la clasificación de las operaciones.

## 3. Por ventana (libro registrado)

| ventana | ops | ganadoras | perdedoras | neto USD | neto R | PF USD | PF R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 10:30-11:00 | 41 | 15 | 26 | -979,10 | -1,9000 | 0,9203 | 0,9264 | -0,0463 |
| 12:30-13:00 | 25 | 6 | 19 | -5.227,00 | -8,6400 | 0,3625 | 0,4545 | -0,3456 |

## 4. Por año (libro registrado)

| año | completo ops | completo neto | completo PF R | permitido ops | permitido neto | permitido PF R | bloqueado ops | bloqueado neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 112 | 9.849,80 | 1,4032 | 78 | 12.832,96 | 1,8244 | 34 | -2.983,16 |
| 2024 | 101 | 1.227,20 | 1,0476 | 74 | 1.577,30 | 1,0530 | 27 | -350,10 |
| 2025 | 27 | 2.377,48 | 1,3136 | 22 | 5.250,32 | 1,8654 | 5 | -2.872,84 |
| 2026 | 0 | 0,00 | n/d | 0 | 0,00 | n/d | 0 | 0,00 |

## 5. PF por hora de entrada (libro registrado)

| hora | ops | ganadoras | neto USD | PF USD |
|---|---:|---:|---:|---:|
| 10:00 | 56 | 23 | 2.387,82 | 1,1515 |
| 11:00 | 73 | 29 | 2.852,64 | 1,1382 |
| 12:00 | 55 | 22 | -437,98 | 0,9721 |
| 13:00 | 37 | 17 | 5.466,90 | 1,5558 |
| 14:00 | 12 | 8 | 3.272,72 | 2,4564 |
| 15:00 | 7 | 3 | -87,62 | n/d |

## 6. Control aleatorio

2000 sorteos de dos ventanas de 30 minutos dentro de 10:00-15:45 ET, con reemplazo y semilla 20261214. Cada sorteo bloquea el mismo número de operaciones (66); 568 pares cumplen el conteo exacto (tolerancia ±0). El PF permitido real (1,4598 en R) queda en el percentil **95,75** de la distribución aleatoria (p5 1,1385; mediana 1,2550; p95 1,4520). Un percentil alto significa que la regla supera a la mayoría de bloqueos aleatorios del mismo tamaño.  
Con la auditoría de costes el percentil es 96,20 (PF permitido 1,1087 en R).

## 7. Las operaciones bloqueadas

| métrica | valor |
|---|---:|
| operaciones | 66 |
| ganadoras | 21 |
| perdedoras | 45 |
| neto registrado | -6.206,10 USD |
| neto auditado | -9.715,48 USD |
| mayor ganadora (registrado) | 1.174,08 USD |
| mayor perdedora (registrado) | -663,66 USD |

## 8. Lectura

- El bloqueo **mejora el neto**: 13.454,48 → 19.660,58 USD (6.206,10 USD).
- El PF en R **sube**: 1,2339 → 1,4598; el PF en USD 1,2051 → 1,4359.
- La DD máxima en R **baja** 1,8900 R: 10,2000 → 8,3100.
- El acierto pasa de 42,5 % a 46,5 %; el R medio de 0,1281 a 0,2373.
- En este histórico el bloqueo **mejora** el conjunto de indicadores.
- El percentil del control aleatorio es 95,75; supera el 95 %, pero por poco.

## 9. Relación con el estudio del backtest

- 239 de las 240 señales de este libro ya estaban en el libro auditado de 297 operaciones del informe del 2026-12-13. El libro vivo añade 1 señal y le faltan 58 operaciones del libro de 297: la prueba va por 2025-06-11.
- En aquel libro la misma regla dio PF permitido 1,1186 frente a 0,6110 bloqueado, y un percentil 92,70 en el control aleatorio. Aquí la dirección es la misma, pero el percentil sube porque la muestra es más corta.
- No es evidencia independiente: es casi el mismo conjunto de operaciones, medido antes de que la prueba llegue al final del histórico.

## 10. Límites

- La muestra es pequeña (240 operaciones, 66 bloqueadas). El resultado es descriptivo y no una prueba de edge.
- La descomposición mantiene las operaciones permitidas tal como ocurrieron. No modela el hueco de posición: si una entrada bloqueada hubiera dejado un hueco, el motor podría haber abierto otra operación después. Ese efecto no se mide aquí.
- La prueba limpia sigue corriendo. Estas cifras son una foto y cambian cuando entren más operaciones.
- No hay pre-registro nuevo. La regla ya estaba congelada en el pre-registro del 2026-12-13; este corte solo la aplica al libro vivo, en lectura.
- No es forward, holdout ni LIVE.

## 11. Reproducir

```bash
python var/bloqueo_live_20261214/measure_bloqueo_live.py
```
