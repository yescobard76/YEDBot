# Programa de tendencia multimercado — Donchian 55/20 sobre 29 futuros

**Fecha:** 2026-12-14 · **Estudio independiente.** No se tocó motor, config, DB ni colector del 8765.

**Hipótesis:** la misma regla de tendencia, sobre una cartera ancha y descorrelacionada, deja margen neto suficiente y deja de depender de una sola operación.

**Veredicto: NO-GO** — PF neto de cartera **1,156** (puerta 1,335), DD de cartera **637,2R** (tope 25R) y una sola operación aporta el **18,7 %** del beneficio (tope 15 %). Sí pasan las otras dos: costes dobles en **1,103** (> 1,10) y mejor mercado en **23,3 %** (tope 25 %).

## 1. Universo, datos y roll

29 futuros diarios de Yahoo (`=F`), 2000-2001 → 2024-12-31, en índices (ES, NQ), bonos (ZN, ZB, ZF, ZT), divisas (6E, 6J, 6B, 6A, 6C, 6S), energía (CL, NG, HO, RB), metales (GC, SI, HG), granos (ZC, ZS, ZW, ZL, ZM), softs (KC, SB, CC, CT) y ganado (HE).

Calidad, con las reglas fijadas antes de medir (primera barra ≤ 2000-12-31, ≥ 95 % de días hábiles con OHLC limpio, 0 duplicadas): **pasan los 29**, con cobertura entre 95,21 % y 96,80 %. Se descartaron 10 candidatos: YM, LE y OJ por empezar después de 2001, BZ por empezar en 2007, 6M y 6N por cobertura (93,5 % y 94,0 %), PL y PA por filas sin OHLC (87 % y 91 %), y GE y DX porque Yahoo no los sirve (404).

**Roll:** mismo método declarado (calendario de vencimiento por grupo, hueco de empalme elegido dentro de ventana, índice de retorno que corta ese hueco, PnL sobre precio crudo con los huecos caídos dentro de la posición restados). **4.510 empalmes detectados.** El hueco mediano en el empalme es **4,06 a 18,45 veces** el hueco mediano de una sesión normal: el detector encuentra discontinuidades, no ruido. **El 61,0 % de las operaciones cruza al menos un roll** y el 60,2 % de los empalmes (2.717 de 4.510) caen dentro de una posición; su coste está cargado. Hashes SHA-256 por CSV en `DATOS_SHA256.txt`.

## 2. Regla, tamaño y costes

Idénticas al estudio anterior, sin reoptimizar: ruptura de Donchian de 55 cierres para entrar, salida solo por Donchian contrario de 20, ejecución al cierre de la sesión siguiente, sin stop, una posición por mercado.

Capital de referencia 10.000.000 USD; **0,25 % por mercado y operación = 1R = 25.000 USD**, fijo, sin componer. Contratos = 25.000 / (ATR% de 20 sesiones × multiplicador × precio), mínimo 1.

Costes: **2,50 USD por contrato y lado** en todos los mercados, **1 tick de deslizamiento por lado** y **2 lados extra por cada roll cruzado**. Repetición con costes dobles.

Espacio contado antes de medir: **3.264 operaciones** (suelo 900), entre 4,25 y 5,21 por año y mercado, todas las anualidades con 115-148 operaciones.

## 3. Cartera

| Bloque | n | PF bruto | PF neto | Neto USD | Neto R | DD R | Acierto | Duración mediana (d) | Coste medio (%R) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base** | 3.264 | 1,212 | **1,156** | +35.838.963 | +1.433,6 | **637,2** | 36,8 % | 36 | 14,14 % |
| Costes dobles | 3.264 | 1,212 | **1,103** | +24.298.121 | +971,9 | 733,0 | 36,2 % | 36 | 28,29 % |
| Sin cortar el roll | 3.295 | 1,071 | 1,042 | +9.914.521 | +396,6 | 798,7 | 36,2 % | 36 | 7,90 % |

- **DD de 637,2R = 15.930.547 USD, el 159 % del capital de referencia**, entre el 2015-04-17 y el 2020-04-13. Con 29 posiciones abiertas y sin stop, el DD en R no se puede comparar con el tope de 25R: es otra escala.
- Coste total 11.540.842 USD (24,4 % del bruto): comisiones 1.260.250, deslizamiento 5.497.515, roll 4.783.077. Coste mediano 8,88 % de R, medio 14,14 %.
- Largos 1.731 operaciones, +32.597.013; cortos 1.533, +3.241.950.
- Mejor año 2021 (+363,6R); peor 2023 (−188,3R). Mejor operación: corto de 6J del 2001-11-19 al 2002-03-07, **+6.686.525** (18,7 % del beneficio). Peor: 6S, −644.915.
- **Correlación media entre mercados: 0,132** (mediana 0,118). La cartera es ancha de verdad.

## 4. Aportación por mercado

| Mercado | n | PF neto | Neto USD | DD R | Coste medio (%R) | Correlación media | Aportación |
|---|---:|---:|---:|---:|---:|---:|---:|
| 6J | 102 | 2,202 | +8.333.478 | 80,1 | 6,19 % | 0,05 | 23,3 % |
| ZS | 107 | 1,735 | +5.120.360 | 47,8 | 11,71 % | 0,18 | 14,3 % |
| ZT | 110 | 1,539 | +4.886.023 | 133,7 | 68,00 % | 0,08 | 13,6 % |
| HE | 105 | 1,576 | +4.235.693 | 69,1 | 16,42 % | 0,02 | 11,8 % |
| HG | 113 | 1,521 | +4.017.064 | 47,7 | 16,12 % | 0,17 | 11,2 % |
| RB | 115 | 1,523 | +3.634.118 | 31,1 | 2,98 % | 0,16 | 10,1 % |
| ZL | 103 | 1,611 | +3.605.138 | 46,9 | 14,68 % | 0,18 | 10,1 % |
| 6E | 106 | 1,460 | +3.507.443 | 39,1 | 4,92 % | 0,21 | 9,8 % |
| HO | 110 | 1,345 | +2.851.249 | 70,4 | 3,66 % | 0,17 | 8,0 % |
| 6C | 112 | 1,335 | +2.225.536 | 44,9 | 8,43 % | 0,21 | 6,2 % |
| NQ | 112 | 1,307 | +2.112.516 | 52,5 | 4,98 % | 0,07 | 5,9 % |
| ZN | 112 | 1,267 | +1.697.292 | 44,4 | 19,06 % | 0,06 | 4,7 % |
| CT | 113 | 1,165 | +1.423.190 | 66,2 | 7,00 % | 0,11 | 4,0 % |
| ZF | 116 | 1,172 | +1.224.557 | 63,5 | 18,55 % | 0,07 | 3,4 % |
| 6B | 112 | 1,131 | +942.294 | 48,8 | 7,66 % | 0,20 | 2,6 % |
| ZB | 110 | 1,128 | +902.820 | 43,5 | 18,72 % | 0,04 | 2,5 % |
| SI | 112 | 1,092 | +828.151 | 89,1 | 26,78 % | 0,19 | 2,3 % |
| SB | 110 | 1,106 | +814.850 | 77,6 | 24,25 % | 0,10 | 2,3 % |
| CL | 112 | 1,099 | +783.735 | 81,0 | 7,34 % | 0,18 | 2,2 % |
| ZM | 112 | 1,055 | +477.335 | 78,8 | 14,18 % | 0,13 | 1,3 % |
| ZC | 113 | 1,023 | +203.025 | 84,8 | 26,97 % | 0,16 | 0,6 % |
| NG | 114 | 0,959 | −314.546 | 68,4 | 8,04 % | 0,06 | −0,9 % |
| ES | 121 | 0,898 | −885.994 | 127,7 | 8,27 % | 0,10 | −2,5 % |
| GC | 109 | 0,879 | −907.525 | 65,2 | 12,98 % | 0,18 | −2,5 % |
| 6S | 111 | 0,771 | −1.814.772 | 154,7 | 5,71 % | 0,18 | −5,1 % |
| 6A | 122 | 0,816 | −1.843.260 | 134,2 | 6,35 % | 0,23 | −5,1 % |
| ZW | 121 | 0,615 | −3.326.730 | 137,1 | 15,88 % | 0,13 | −9,3 % |
| CC | 124 | 0,603 | −4.360.730 | 275,0 | 14,69 % | 0,07 | −12,2 % |
| KC | 125 | 0,551 | −4.533.348 | 181,3 | 10,93 % | 0,10 | −12,6 % |

**8 de 29 mercados pierden dinero.** Los tres peores (KC, CC, ZW) restan 12,6 %, 12,2 % y 9,3 %. El máximo aportante (6J, 23,3 %) queda justo por debajo del tope del 25 %.

## 5. Puertas

| Condición | Valor | Umbral | Resultado |
|---|---:|---:|---|
| PF neto de cartera | 1,156 | ≥ 1,335 | **No** |
| PF neto con costes dobles | 1,103 | > 1,10 | Sí |
| DD de cartera | 637,2R | ≤ 25R | **No** |
| Aportación del mejor mercado | 23,3 % | ≤ 25 % | Sí |
| Aportación de la mejor operación | 18,7 % | ≤ 15 % | **No** |

## 6. Lectura

La anchura arregla lo que estaba roto en el estudio de seis mercados: **el mejor mercado baja del 64,6 % al 23,3 %** y la correlación media es 0,132. Pero no arregla el resto:

1. **El PF sube solo de 1,111 a 1,156**, lejos de 1,335. Con 29 mercados el resultado sigue siendo de tendencia clásica: gana en pocos años (2002, 2008, 2009, 2020, 2021, 2022) y pierde en la mayoría.
2. **La concentración por operación sigue viva**: una sola operación de 6J aporta el 18,7 %. Un mercado aporta el 23,3 %.
3. **El DD en R explota**: 637R con 29 posiciones abiertas a la vez. Los 25R del pre-registro se fijaron pensando en una cartera de seis; con 29 el tope es inalcanzable sin control de riesgo de cartera.
4. **El coste no es una fracción de R en los mercados de ATR pequeño**: ZT paga 68,00 % de R por operación (ATR muy bajo → cientos de contratos), SI 26,78 %, ZC 26,97 %. La hipótesis del coste se cumple en energía y divisas (3-8 %) y falla en tipos cortos y granos.
5. Sin cortar el roll el PF cae a 1,042: aquí el corte del roll **ayuda**, no infla.

## 7. Sellado, verificación y límites

- Pre-registro sellado antes de contar y medir: `var/tendencia_multimercado/PRE_REGISTRO_TENDENCIA_MULTIMERCADO_20261214.md`, SHA-256 **`9242ed9715d8d6aa57576c44ae2050830a3b8d3c3c0ce9c323e1305cd950df67`**. El medidor aborta si no cuadra (comprobado: cuadra).
- Verificador independiente desde el libro: **412 métricas recalculadas, discrepancia máxima 1,7e-09** (redondeo de coma flotante). Integridad: 3.264 filas, 0 duplicadas, 0 salidas antes de la entrada, 0 cantidades ≤ 0, 0 filas fuera de muestra, 0 posiciones solapadas por mercado.
- Control de coherencia: las 230 comprobaciones automáticas confirman que cada cifra de este informe existe en los JSON de resultados.
- Límites: la comisión 2,50 USD/lado es un supuesto declarado; el roll se detecta por calendario y no contra contratos individuales; no hay fuera de muestra (2025 y 2026 sellados); sin stop, las colas son enormes y el DD en R depende de cuántos mercados estén abiertos a la vez.

## 8. Conclusión

**Con 29 mercados la concentración por mercado se arregla (23,3 %) pero el PF neto solo sube a 1,156, el DD llega a 637R y una sola operación aporta el 18,7 %: la anchura no basta y la hipótesis sigue sin sostenerse.**
