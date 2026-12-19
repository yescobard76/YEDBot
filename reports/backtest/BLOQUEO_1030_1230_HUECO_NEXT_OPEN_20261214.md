# Bloqueo 10:30-11:00 y 12:30-13:00 ET — hueco con entrada next_open y a 1R fijo

**Generado:** 2026-12-14T02:33:42+00:00  
**Libro vivo:** copia congelada `var/bloqueo_live_gap_20261214/live_snapshot.db` (`e39e27e8b9ee95d3…`), 245 operaciones hasta el 2025-07-07.  
**Config:** `profiles/live_8765/config.json`; solo cambia `execution.fill_model` a `next_open` para las dos pasadas. La config viva no se tocó.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` (`871ca198d60f60f2…`).  
**Motor:** la misma config viva (riesgo 2 %, máximo 5 al día, 1 posición, cooldown 5 min, comisión 0,62 USD por lado), 2023-01-10..2025-07-07, una pasada sin bloqueo y otra con las dos ventanas cerradas. La entrada se llena en el open de la vela siguiente, no en el precio de la señal.  
**1R fijo:** cada operación se lleva a 400 USD de riesgo. Así se quita el compounding y se compara el hueco con el mismo tamaño en todas las operaciones.  
**Alcance:** solo lectura. No se tocó la config viva, el motor, la DB ni el 8765. No hay commits.  
**Robustez (sección 7):** la mejora se sostiene en las dos mitades y en los tres años, pero **no depende solo de 2023**: 45 % del +5.699,12 viene de 2024 y 2025. Fuera de 2023 el nivel sigue débil (2024 pierde y su PF no sube).  

## 1. Cuánto inflaba el fill signal_price

| libro | ops | signal_price USD | next_open USD | diferencia |
|---|---:|---:|---:|---:|
| Libro vivo completo | 245 | 15.874,34 | 1.480,90 | -14.393,44 |
| Permitido | 177 | 21.453,58 | 7.411,98 | -14.041,60 |
| Bloqueadas | 68 | -5.579,24 | -5.931,08 | -351,84 |
| Motor con bloqueo | 177 | 22.648,08 | 9.492,38 | -13.155,70 |

| libro | ops | vivo 1R USD | next_open 1R USD | diferencia 1R |
|---|---:|---:|---:|---:|
| Libro vivo completo | 245 | 12.096,00 | 330,36 | -11.765,64 |
| Permitido | 177 | 16.346,00 | 6.029,48 | -10.316,52 |
| Bloqueadas | 68 | -4.250,00 | -5.699,12 | -1.449,12 |

La diferencia total es **14.393,44 USD**. A 1R fijo, el precio de entrada explica **11.765,64 USD**; el resto (2.627,80 USD) es compounding del libro vivo: al arrancar con más P&L, el tamaño crece. La diferencia no es de señales: es el precio de entrada y su efecto en el tamaño.  

## 2. Los libros con next_open

| libro | ops | ganadoras | perdedoras | neto USD | neto R | PF USD | PF R | R medio | DD máx R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sin bloqueo | 245 | 100 | 145 | 40,8 | 1.480,90 | 0,8259 | 1,0269 | 1,0060 | 0,0034 | 18,5016 |
| Permitido (descomposición) | 177 | 78 | 99 | 44,1 | 7.411,98 | 15,0737 | 1,1987 | 1,1611 | 0,0852 | 15,7698 |
| Motor con bloqueo | 177 | 78 | 99 | 44,1 | 9.492,38 | 15,0737 | 1,2218 | 1,1611 | 0,0852 | 15,7698 |
| Bloqueadas (quitadas) | 68 | 22 | 46 | 32,4 | -5.931,08 | -14,2478 | 0,6666 | 0,6717 | -0,2095 | 18,9687 |

## 3. A 1R fijo

| libro | ops | neto 1R USD | PF 1R | R medio | DD máx R |
|---|---:|---:|---:|---:|---:|
| Sin bloqueo | 245 | 330,36 | 1,0060 | 0,0034 | 18,5016 |
| Permitido (descomposición) | 177 | 6.029,48 | 1,1611 | 0,0852 | 15,7698 |
| Motor con bloqueo | 177 | 6.029,48 | 1,1611 | 0,0852 | 15,7698 |

## 4. Efecto del hueco, separado del tamaño

| concepto | valor |
|---|---:|
| señales en común | 177 de 177 |
| señales nuevas por el turno libre | 0 |
| señales permitidas que ya no ocurren | 0 |
| operaciones con qty distinta | 114 de 177 |
| hueco en USD (next_open) | 2.080,40 |
| hueco a 1R fijo | 0,00 |
| hueco en R | 0,0000 |

El hueco sigue sin aportar operaciones: 0 nuevas y 0 perdidas. A 1R fijo la diferencia es **0,00 USD** y 0,0000 R. Es decir: cuando todas las operaciones pesan lo mismo, el turno libre no cambia el resultado. El hueco en USD (2.080,40) es solo el tamaño distinto: el motor compone sobre una equity más alta.  

## 5. ¿Sigue mejorando?

- Sin bloqueo → con bloqueo (next_open): neto 1.480,90 → 9.492,38 USD; PF R 1,0060 → 1,1611; DD R 18,5016 → 15,7698.
- A 1R fijo: neto 330,36 → 6.029,48 USD; PF 1,0060 → 1,1611; DD R 18,5016 → 15,7698.
- Descomposición → motor con bloqueo, a 1R fijo: 6.029,48 → 6.029,48 USD. La diferencia es 0,00 USD.
- **El bloqueo sí mejora** con next_open: quita las 68 entradas perdedoras y el PF R sube. El hueco no añade edge: a 1R fijo la diferencia es 0,00 USD.

## 6. Por año a 1R fijo

| año | sin bloqueo ops | sin bloqueo 1R | con bloqueo ops | con bloqueo 1R |
|---|---:|---:|---:|---:|
| 2023 | 112 | 2.542,40 | 78 | 5.670,56 |
| 2024 | 101 | -4.497,04 | 74 | -3.457,56 |
| 2025 | 32 | 2.285,00 | 25 | 3.816,48 |

## 7. Robustez: mitades y por año

Corte en la operación mediana del baseline: **2024-01-30**. Mitad A = 2023-01-10..2024-01-30 (123 operaciones); mitad B = 2024-01-31..2025-07-07 (122 operaciones). Un mismo corte de fecha se aplica a los dos libros, así que las dos mitades cubren el mismo calendario. Todo a 1R fijo (400 USD).

| tramo | ops sin | 1R sin | PF sin | DD sin R | ops con | 1R con | PF con | DD con R | Δ 1R | Δ PF | quitadas | 1R quitadas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 245 | 330,36 | 1,0060 | 18,5016 | 177 | 6.029,48 | 1,1611 | 15,7698 | +5.699,12 | +0,1551 | 68 | -5.699,12 |
| Mitad A | 123 | 3.600,20 | 1,1438 | 8,9037 | 86 | 7.137,64 | 1,4608 | 6,1051 | +3.537,44 | +0,3170 | 37 | -3.537,44 |
| Mitad B | 122 | -3.269,84 | 0,8901 | 16,9420 | 91 | -1.108,16 | 0,9495 | 15,7698 | +2.161,68 | +0,0594 | 31 | -2.161,68 |
| 2023 | 112 | 2.542,40 | 1,1087 | 8,9037 | 78 | 5.670,56 | 1,3867 | 6,1051 | +3.128,16 | +0,2780 | 34 | -3.128,16 |
| 2024 | 101 | -4.497,04 | 0,8142 | 18,2775 | 74 | -3.457,56 | 0,8064 | 15,7698 | +1.039,48 | -0,0078 | 27 | -1.039,48 |
| 2025 | 32 | 2.285,00 | 1,3176 | 6,3385 | 25 | 3.816,48 | 1,7793 | 3,0532 | +1.531,48 | +0,4617 | 7 | -1.531,48 |

**¿Se sostiene? Sí, en el signo. No depende solo de 2023.**

- En las dos mitades y en los tres años, quitar las ventanas sube el neto a 1R. No hay un tramo donde el bloqueo empeore el neto.
- El R medio sube en la mitad A (0,0732 → 0,2075), en la mitad B (−0,0670 → −0,0304), en 2023 (0,0567 → 0,1817) y en 2025 (0,1785 → 0,3816). En 2024 baja un poco: −0,1113 → −0,1168.
- El tamaño no es parejo: 2023 aporta 3.128,16 de 5.699,12 (**55 %**); la mitad A aporta 3.537,44 (**62 %**). El 45 % restante viene de 2024 y 2025.
- **2024 es el tramo flojo.** La pérdida baja 1.039,48, pero el PF no sube (0,8142 → 0,8064, −0,0078) y el R medio tampoco. De las 27 quitadas, 10 eran ganadoras; quitar esos premios compensa casi toda la pérdida que se evita.
- **Fuera de 2023 el nivel sigue débil.** 2024 pierde 3.457,56 y 2025 gana 3.816,48; juntos dan +358,92 a 1R. El bloqueo mejora el resultado, pero no convierte 2024 en un año ganador.
- **2025 pesa poco:** 32 operaciones y 7 bloqueadas. Su +1.531,48 no es concluyente.
- Sin operaciones nuevas: las 68 quitadas explican el 100 % del +5.699,12. Por año suman -3.128,16 - 1.039,48 - 1.531,48 = **-5.699,12**, igual al total.
- El DD máximo a 1R baja en todos los tramos. Con bloqueo el peor tramo de la curva queda en la mitad B y en 2024 (15,7698 R).

## 8. Límites

- Una pasada por brazo; sin intervalo de confianza.
- La muestra es de 245 operaciones. Es descriptiva, no una prueba de edge.
- El 1R fijo usa 400 USD por operación. Quita el compounding, pero no cambia las señales ni los precios.
- No es forward, holdout ni LIVE. La prueba limpia sigue corriendo.
- Las mitades y los años son cortes de la misma muestra. No son pruebas independientes: la mejora es descriptiva y no trae intervalo de confianza.

## 9. Reproducir

```bash
python var/bloqueo_live_gap_20261214/run_gap_effect.py --run baseline --fill next_open
python var/bloqueo_live_gap_20261214/run_gap_effect.py --run blocked --fill next_open
python var/bloqueo_live_gap_20261214/run_gap_effect.py --combine-next
python var/bloqueo_live_gap_20261214/analyze_halves.py
```
