# Filtro de hora con split temporal — 2026-12-13

**Pre-registro:** `var/filtro_hora/PREREGISTRO_FILTRO_HORA_20261213.md` (`6e34ae9523bfe6b84578e9674538463eccfce4c7bda871f3af4407f76ace0dd4`)  
**Cohorte:** 298 operaciones TP3; 296 evaluadas (213 de ajuste + 83 de prueba; 2 del hueco 2025-01-01..09 excluidas).  
**Datos:** `var/tp2_vs_tp3/trades_por_brazo.csv` (hash en el pre-registro), mismo libro auditado del estudio TP3.  
**Zona horaria:** America/New_York (ET), la misma de las velas. La hora de entrada es `entry_ts − 60`, la vela de señal, no el fill.  
**Método:** el filtro solo selecciona entradas del cohorte ya auditado. No se regeneraron señales ni se ejecutó el motor. Es un test a nivel de operación; no modela bloqueo de posición ni reentrada.  
**Límite de ceguera:** la prueba 2025-2026 ya estaba en el corte post-hoc anterior. Es un holdout temporal, no una prueba ciega en sentido estricto. La selección de este estudio usa solo el ajuste.  

## 1. Selección en el ajuste

| Brazo | Ops | Ganadoras | PF bruto | PF neto 1× | PF neto 2× | Neto 1× | Neto 2× | DD máx R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline (sin filtro) | 213 | 81 | 1,1007 | 1,0278 | 1,0039 | 1.475,20 | 209,20 | 26,7896 | -0,0061 |
| (a) 13:00–14:00 | 42 | 20 | 1,3565 | 1,2393 | 1,2019 | 2.351,34 | 2.025,34 | 8,8169 | 0,1604 |
| **(b) 13:00–15:00** | 49 | 23 | 1,3686 | 1,2461 | 1,2071 | 2.711,82 | 2.331,82 | 8,6460 | 0,1453 |

**Horquilla elegida en el ajuste:** (b) 13:00–15:00. Regla: mayor PF neto 1× en el ajuste; desempate por neto 1×; si la mejor variante no supera al baseline, se elige sin filtro.  
La diferencia con (a) 13:00–14:00 es 0,0068 de PF; es pequeña.  
La tabla del total es descriptiva: la horquilla se eligió solo con el ajuste y no se rehace con el total.  

## 2. Prueba ciega

| Brazo | Ops | Ganadoras | PF bruto | PF neto 1× | PF neto 2× | Neto 1× | Neto 2× | DD máx R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline (sin filtro) | 83 | 34 | 1,3434 | 1,2730 | 1,2496 | 5.977,86 | 5.531,86 | 11,6246 | 0,1349 |
| (a) 13:00–14:00 | 21 | 12 | 3,2414 | 3,0497 | 2,9866 | 7.093,00 | 6.968,00 | 3,1587 | 0,6235 |
| **(b) 13:00–15:00** | 21 | 12 | 3,2414 | 3,0497 | 2,9866 | 7.093,00 | 6.968,00 | 3,1587 | 0,6235 |

(a) y (b) coinciden en la prueba ciega: no hubo entradas a las 15:00 en ese periodo.  

**Muestra de la prueba ciega (filtro elegido):** 21 operaciones; 14,31 por año. Umbral: 40 por año; en 536 días equivale a 58,70 operaciones.  
**¿Gana el filtro?** PF neto 1× del brazo elegido 3,0497 vs baseline 1,2730. Muestra suficiente: no. PF mayor: sí.  
**Veredicto:** falta de muestra; no aprobado.  

## 3. Total evaluado (ajuste + prueba)

| Brazo | Ops | Ganadoras | PF bruto | PF neto 1× | PF neto 2× | Neto 1× | Neto 2× | DD máx R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (sin filtro)** | 296 | 115 | 1,1720 | 1,0994 | 1,0755 | 7.453,06 | 5.741,06 | 26,7896 | 0,0335 |
| (a) 13:00–14:00 | 63 | 32 | 1,8558 | 1,7109 | 1,6643 | 9.444,34 | 8.993,34 | 8,8169 | 0,3148 |
| (b) 13:00–15:00 | 70 | 35 | 1,8248 | 1,6772 | 1,6299 | 9.804,82 | 9.299,82 | 8,6460 | 0,2888 |

**Brazo que sobrevive:** Baseline (sin filtro).  
**Reconciliación:** baseline completo de 298 operaciones: neto 6.566,52 USD, PF 1,0865. Las 2 operaciones del hueco restan 886,54 USD; por eso el total evaluado de 296 no coincide con el completo de 298.  

## 4. Tabla final del brazo que sobrevive

Brazo: **Baseline (sin filtro)**; 12 filas de hora. Hora de salida = timestamp registrado (fin de vela); duración desde el fill. `PnL bruto`, `slippage`, `costos` y `neto` son medias por operación; `neto total` es la suma.  

| bloque | hora entrada | hora salida | duración (min) | operaciones | PnL bruto | slippage | costos | neto | neto total | PF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ganadoras | 10:00 | 15:15 | 277,6 | 24 | 719,93 | 4,12 | 7,75 | 708,05 | 16.993,30 | ∞ |
| Ganadoras | 11:00 | 14:40 | 187,4 | 34 | 745,85 | 5,71 | 10,73 | 729,42 | 24.800,20 | ∞ |
| Ganadoras | 12:00 | 14:47 | 141,0 | 22 | 764,01 | 6,64 | 12,48 | 744,90 | 16.387,70 | ∞ |
| Ganadoras | 13:00 | 14:52 | 81,7 | 23 | 748,21 | 6,91 | 13,00 | 728,30 | 16.750,94 | ∞ |
| Ganadoras | 14:00 | 15:34 | 67,6 | 9 | 676,41 | 4,22 | 7,94 | 664,25 | 5.978,26 | n/d |
| Ganadoras | 15:00 | 15:56 | 29,7 | 3 | 538,00 | 7,00 | 13,16 | 517,84 | 1.553,52 | n/d |
| Ganadoras — total | — | 14:57 | 162,7 | 115 | 733,53 | 5,71 | 10,74 | 717,08 | 82.463,92 | ∞ |
| Perdedoras | 10:00 | 12:17 | 96,0 | 42 | -430,44 | 3,83 | 7,21 | -441,48 | -18.542,18 | 0,0000 |
| Perdedoras | 11:00 | 13:09 | 98,3 | 65 | -383,72 | 5,35 | 10,07 | -399,13 | -25.943,76 | 0,0000 |
| Perdedoras | 12:00 | 13:30 | 61,0 | 39 | -392,34 | 6,64 | 12,49 | -411,46 | -16.047,02 | 0,0000 |
| Perdedoras | 13:00 | 14:15 | 40,5 | 24 | -401,91 | 8,12 | 15,28 | -425,31 | -10.207,44 | 0,0000 |
| Perdedoras | 14:00 | 15:00 | 34,3 | 7 | -415,36 | 8,43 | 15,85 | -439,63 | -3.077,42 | n/d |
| Perdedoras | 15:00 | 15:48 | 37,2 | 4 | -274,50 | 8,25 | 15,51 | -298,26 | -1.193,04 | n/d |
| Perdedoras — total | — | 13:18 | 78,2 | 181 | -397,64 | 5,83 | 10,96 | -414,42 | -75.010,86 | 0,0000 |

`PF` se escribe solo si la fila tiene al menos 10 operaciones; si tiene menos, `n/d`.  
El PF por bloque es degenerado: ∞ en ganadoras y 0,0000 en perdedoras, porque el bloque fija el resultado.  

## 4b. PF global por hora del brazo que sobrevive

| hora entrada | operaciones | neto total | PF |
|---|---:|---:|---:|
| 10:00 | 66 | -1.548,88 | 0,9165 |
| 11:00 | 99 | -1.143,56 | 0,9559 |
| 12:00 | 61 | 340,68 | 1,0212 |
| 13:00 | 47 | 6.543,50 | 1,6411 |
| 14:00 | 16 | 2.900,84 | 1,9426 |
| 15:00 | 7 | 360,48 | n/d |

Esta tabla mezcla ganadoras y perdedoras; su PF sí sirve para comparar horas.  
Las 296 operaciones evaluadas tienen slippage y comisión registrados; no se imputó ningún valor.  

## 5. Límites

- El filtro se aplica al cohorte de entradas ya auditado. No se regeneran señales ni se modela el bloqueo de posición que produciría quitar entradas.
- La prueba 2025-2026 ya había sido vista en el corte post-hoc anterior; es un holdout temporal, no una prueba ciega en sentido estricto.
- El hueco 2025-01-01..09 se excluye de ambas mitades. El total evaluado es 296, no 298.
- Backtest retrospectivo; no es forward, holdout nuevo ni LIVE. No se abrió H1 ni 2026-07.
- No se tocó la config viva, el motor, la DB, el 8765 ni la prueba limpia. No hay commits.

## 6. Reproducir

```bash
python var/filtro_hora/measure_filtro_hora.py
python var/filtro_hora/verify_filtro_hora.py
python -m pytest tests/test_filtro_hora_20261213.py -q
sha256sum -c var/filtro_hora/SHA256SUMS_FILTRO_HORA.txt
```

Resultado observado: `RESULTADO: OK`; `5 passed`; `SHA_EXIT=0` (todos los archivos del SHA en OK).  
