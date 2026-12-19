# Tendencia clásica — Donchian 55/20 sobre cierre, cartera de futuros

**Fecha:** 2026-12-14 · **Estudio independiente.** No se tocó el motor, la config, la DB ni el colector del 8765.

**Hipótesis medida:** seguir la tendencia con salida solo por señal contraria, manteniendo la posición semanas o meses, deja margen neto después de costes.

**Veredicto: NO-GO** — PF neto de cartera **1,111** (puerta 1,335), **1,070** con costes dobles (mínimo 1,10), DD de cartera **162,21R** (tope 25R) y una sola operación aporta el **53,5 %** del beneficio (tope 15 %).

## 1. Universo y datos

Seis mercados, todos gratis (Yahoo Finance, serie continua del contrato frontal). Diario. **No se descargó nada de 2025 ni 2026** (`period2` = 2025-01-01): quedan sellados.

| Código | Mercado | Barras | Ventana | Rolls | Hueco de roll medio, valor absoluto | Arrastre de roll acumulado (en % del precio) |
|---|---|---:|---|---:|---:|---:|
| GC | Oro COMEX | 6.107 | 2000-08-30 → 2024-12-31 | 294 | 1,17 % | +78,0 % |
| CL | WTI NYMEX | 6.113 | 2000-08-23 → 2024-12-31 | 294 | 1,89 % | −24,6 % |
| ES | S&P 500 CME | 6.134 | 2000-09-18 → 2024-12-31 | 99 | 0,92 % | −31,3 % |
| ZN | Bono 10a CBOT | 6.096 | 2000-09-21 → 2024-12-31 | 100 | 0,19 % | +0,3 % |
| HG | Cobre COMEX | 6.111 | 2000-08-30 → 2024-12-31 | 293 | 1,93 % | +34,7 % |
| 6E | Euro CME | 6.136 | 2000-09-12 → 2024-12-31 | 100 | 0,47 % | +5,9 % |

Calidad: 0 filas duplicadas en los seis. Se descartaron entre 41 y 81 filas por mercado sin OHLC completo y ninguna por precio ≤ 0. **Nada rellenado, nada interpolado.** Conteo exacto por mercado en `diagnostico_datos.json`.

SHA-256 de los CSV usados:

```
b7f8b7ef6f36eb31de3efd6268b9d4f4c8bdb3571fa257b944fcb7ec3588b296  GC_diario.csv
09cb7dda5db4ac8dca621e8f9fc4d7d62980a4ba1459f39fe0875145f8466fee  CL_diario.csv
d1c25da332a342dcb3a6057d1893df71a37e30a707d306342676a128bbfbaad6  ES_diario.csv
0739ac769c89d9cb5cf85bce2ae9d37d35209637db429babbffcb5e7a6b71ba0  ZN_diario.csv
5623ecd5aa1ce06fc49e07efd843af773ea73258a53ad62f089bf80588dbfff3  HG_diario.csv
6e2f89cd0e72a91052ca30ed6bfb97ee08d8aed665c677aa1b073f442336bf2a  6E_diario.csv
```

## 2. Continuo y roll (lo que se declara)

Yahoo no sirve contratos individuales vencidos (devuelve 404), así que no se puede empalmar por contrato. El método usado:

1. Se localiza la sesión de empalme con el calendario de vencimiento del frontal y, dentro de esa ventana, la mayor apertura sobre cierre previo.
2. Se construye un **índice de retorno que corta ese hueco** y se usa solo para señales y ATR.
3. El **PnL se mide sobre precios crudos** y se le restan los huecos de roll caídos entre la entrada y la salida: un tenedor no los cobra.

No hay niveles ajustados acumulados, así que un fallo de detección en una fecha es local (se resta un hueco nocturno normal) y no desplaza la serie. El signo de los huecos cuadra con el carry teórico: ES es negativo de 2009 a 2015 (tasas a cero, dividendo positivo) y positivo con tasas altas.

## 3. Regla ejecutada

Entrada al cierre cuando el cierre cruza el Donchian de 55 cierres previos (largo) o su mínimo (corto). Salida solo cuando el cierre cruza el Donchian contrario de 20. Ejecución **al cierre de la sesión siguiente**. Sin stop de precio, sin pirámide, una posición por mercado, sin reentrada en la sesión de salida. Posición abierta el 2024-12-31 no se cierra a la fuerza y no entra en el libro.

Tamaño: 0,25 % de 10.000.000 USD por mercado y operación = **1R = 25.000 USD**, fijo, sin componer. Contratos = 25.000 / (ATR% × multiplicador × precio de entrada), redondeado, mínimo 1; ATR = media de |Δ cierre| de 20 sesiones.

Costes: **2,50 USD por contrato y lado** (tarifa retail todo incluido, supuesto declarado), **1 tick de deslizamiento por lado** y **2 lados extra por cada roll cruzado dentro de la posición**. Repetición con costes dobles.

## 4. Puerta de espacio: PASA

Se contó sin calcular PnL: **675 operaciones** (mínimo 300), entre 4,42 y 5,08 por año y mercado, con al menos una operación en los 24 años de cada mercado. Duración mediana de la posición: **36 días** (p95 120, máximo 264). La premisa de la hipótesis se cumple: no son operaciones de un día.

## 5. Resultado por mercado

| Mercado | n | PF bruto | PF neto | Neto USD | DD R | Acierto | Duración mediana (d) | Coste medio (%R) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GC | 113 | 0,799 | 0,760 | −1.930.760 | 88,55 | 33,6 % | 38 | 12,16 % |
| CL | 107 | 1,359 | 1,327 | +2.322.836 | 44,48 | 39,3 % | 37 | 7,45 % |
| ES | 122 | 0,924 | 0,896 | −909.089 | 130,36 | 36,9 % | 37,5 | 8,19 % |
| ZN | 116 | 1,017 | 0,954 | −377.333 | 130,75 | 37,9 % | 31,5 | 17,63 % |
| HG | 111 | 1,400 | 1,329 | +2.439.717 | 43,56 | 35,1 % | 35 | 15,46 % |
| 6E | 106 | 1,502 | 1,481 | +3.701.921 | 38,14 | 41,5 % | 36 | 4,95 % |

Dos de los cuatro mercados núcleo (oro, índice) **pierden**; el bono queda plano bruto y negativo neto. Todo el resultado viene de petróleo, cobre y euro.

## 6. Cartera y robustez

| Bloque | n | PF bruto | PF neto | Neto USD | Neto R | DD R | Acierto | Coste medio (%R) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base** | 675 | 1,154 | **1,111** | +5.247.291 | +209,9 | **162,21** | 37,3 % | 11,05 % |
| Costes dobles | 675 | 1,154 | **1,070** | +3.382.884 | +135,3 | 175,05 | 37,0 % | 22,10 % |
| Sin cortar el roll | 674 | 1,169 | 1,146 | +6.612.698 | +264,5 | 122,44 | 38,6 % | 5,77 % |

Coste total 1.864.408 USD: comisiones 171.345, deslizamiento 814.710, roll 878.352 (26,2 % del bruto).

Las tres variantes dan **NO-GO**: ninguna llega a PF neto 1,20. No cortar el roll sube el PF (sería el sesgo optimista de la serie cruda), y aun así se queda en 1,146.

## 7. Por qué falla la concentración

- Mayor operación: corto de 6E del 2014-07-17 al 2015-04-07, **+2.806.347 USD = 53,5 %** del beneficio (el tope era 15 %). Entró con ATR 0,17 % y 82 contratos.
- Las **cinco** mejores operaciones suman **140,5 %** del beneficio neto: el resto de la cartera es negativo.
- PF de cartera **sin la mejor operación: 1,052**.
- DD de **162,21R (4.055.295 USD)** entre el 2010-01-25 y el 2015-02-02: la curva estuvo cinco años bajo el máximo.
- Largos 384 operaciones +3.801.633; cortos 291 +1.445.658. El sistema gana más por cortos en caídas fuertes (2008, 2014-15, 2020) que por tendencia sostenida.

Sin stop, el tamaño de volatilidad a la entrada deja colas enormes: una entrada en un mercado comprimido produce un contrato grande y una operación de decenas de R. Es el efecto que la puerta del 15 % detecta.

## 8. Sellado y verificación

- Pre-registro: `var/tendencia_clasica/PRE_REGISTRO_TENDENCIA_CLASICA_20261214.md`, SHA-256 **`973c82bab888b2c2a2e708f8afe903f11b41838edc1e8592ba3c5d0e9fb0630e`**. El medidor aborta si no cuadra (se comprobó: cuadra).
- Contó el espacio antes de medir (`ESPACIO_20261214.json`: 675 ≥ 300).
- Verificador independiente desde `LIBRO_OPERACIONES_20261214.csv`: **74 métricas recalculadas, discrepancia máxima 0,0**. Integridad: 675 filas, 0 duplicadas, 0 salidas antes de la entrada, 0 cantidades ≤ 0, 0 filas fuera de muestra.

## 9. Límites

- La comisión 2,50 USD/lado es un supuesto, no una tarifa de un bróker concreto; el escenario de costes dobles acota su efecto.
- El roll se detecta por calendario; no se pudo validar contra contratos individuales.
- Sin parada de protección: el riesgo se define solo por tamaño, como se fijó, y las colas son grandes.
- Muestra 2001-2024, sin fuera de muestra: 2025 y 2026 siguen sellados.

## 10. Conclusión

**Con Donchian 55/20 y salida solo por señal contraria, la cartera de seis futuros no deja margen neto suficiente: PF neto 1,111 y un solo corto de euro aporta el 53,5 % del beneficio, así que la hipótesis no se sostiene con esta evidencia.**
