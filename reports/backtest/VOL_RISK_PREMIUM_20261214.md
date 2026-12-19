# Prima de riesgo de volatilidad en BTC y ETH

**Fecha:** 2026-12-14. **Pre-registro sellado:** `var/vol_risk_premium/PREREGISTRO_VOL_RISK_PREMIUM_20261214.md` · `7d8f0b740106d935f43f36ce8b22bc54d4338f0fa5f1812e01f7cf1ab9fbc17e`.  
**Datos:** Deribit público (DVOL diario y velas de 1h del perp). Entradas del 2023-01-02 al 2025-11-30; última salida en 2025. 2026 no se abre.  
**Libro de operaciones:** `var/vol_risk_premium/trades.csv`, `61d291e5ddd6ec92`…  

> **Qué es dato y qué es modelo.** DVOL, velas y horquilla viva son dato público. El precio del straddle es **modelo**: Black-76 sobre DVOL con volatilidad plana, sin sonrisa. No es una ejecución observada y este informe no presenta operaciones reales.

## 1. Serie medida: implícita menos realizada a 30 días

| Moneda | Días | DVOL media | RV30 media | Diferencia media | Mediana | Desv. típ. | Días IV > RV | Mín. | Máx. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BTC | 1095 | 51,14 | 45,82 | 5,32 | 5,55 | 8,41 | 78,2 % | -22,10 | 38,44 |
| ETH | 1095 | 62,30 | 60,05 | 2,25 | 3,10 | 10,47 | 66,3 % | -31,66 | 37,07 |

Diferencia media por año, en puntos de volatilidad:

| Moneda | 2023 | 2024 | 2025 |
|---|---:|---:|---:|
| BTC | 7,89 | 6,01 | 2,05 |
| ETH | 6,61 | 3,29 | -3,18 |

DVOL está disponible en Deribit desde 2021-03-24 para BTC y para ETH, así que la muestra 2023-2025 se cubre entera y no hubo que recortar la ventana ni rellenar días.

La prima es positiva en las dos monedas y **se comprime**: en ETH pasa a negativa en 2025 (-3,18 puntos).

## 2. Especificación principal (pre-registrada)

- Entrada: vender straddle ATM a 30 días cuando `DVOL − RV30 ≥ 6,0` puntos, a las 00:00 UTC del día siguiente, con el dato ya conocido.
- Salida: vencimiento a 30 días o corte si la pérdida de marca llega a 2,0R.
- Revalorización diaria a la DVOL del día anterior. Sin look-ahead.
- Costes: 14 pb de ida y vuelta sobre el nocional del subyacente, más 1,00 % de la prima por horquilla al entrar y al cortar.
- R = prima cobrada. PF y DD se miden en R. Las posiciones se solapan.

## 3. Resultados

| Brazo | Ops | Ops/año | Ganadoras | PF neto R | PF coste doble | Neto R | R medio | DD R | Mejor op. / beneficio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Principal** | 905 | 301,7 | 59,6 % | **0,926** | 0,872 | -24,24 | -0,0268 | 98,93 | 0,9 % |

| Moneda | Ops | Ganadoras | PF neto R | Neto R | R medio | DD R |
|---|---:|---:|---:|---:|---:|---:|
| BTC | 508 | 60,0 % | 0,873 | -24,83 | -0,0489 | 72,45 |
| ETH | 397 | 58,9 % | 1,004 | 0,59 | 0,0015 | 60,56 |

| Año | Ops | Ganadoras | PF neto R | Neto R | R medio | DD R |
|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 386 | 56,5 % | 0,989 | -1,40 | -0,0036 | 50,16 |
| 2024 | 333 | 59,2 % | 0,672 | -52,32 | -0,1571 | 98,93 |
| 2025 | 186 | 66,7 % | 1,668 | 29,48 | 0,1585 | 16,22 |

Salidas: 905 por vencimiento y 0 por corte. Comisión pagada 44816 USD; horquilla supuesta 38790 USD sobre 3878995 USD de prima.

## 3b. Diagnóstico: dónde se va el margen

| Métrica | Valor |
|---|---:|
| Prima media / nocional | 13,16 % |
| Coste medio / prima | 2,11 % |
| Valor de salida medio / prima | 100,57 % |
| P&L bruto medio antes de costes | -0,57 % de la prima |
| Operaciones con bruto positivo | 60,6 % |
| Mediana de r | 24,81 % |
| Percentil 5 de r | -208,1 % |
| Peor r | -406,4 % |
| Duración media | 30 días |

El valor de salida medio es prácticamente igual a la prima: en los días filtrados, la vol realizada que sigue se parece a la implícita cobrada, así que el margen bruto queda cerca de cero y los costes lo pasan a negativo. El corte a −2R no llegó a activarse: el valor marcado de un straddle a 30 días no triplica la prima con movimientos normales.

## 4. Puertas

| Puerta | Valor | Umbral | Cumple |
|---|---:|---:|---:|
| Suelo de potencia | 301,7 ops/año | ≥ 40 | sí |
| PF neto | 0,926 | ≥ 1,335 | no |
| PF con coste doble | 0,872 | > 1,10 | no |
| Drawdown | 98,93 R | ≤ 25 R | no |
| Mejor operación | 0,9 % | ≤ 15 % | sí |

**Veredicto: NO.** No pasa: PF neto 0,926 < 1,335; con coste doble el PF cae a 0,872 (≤ 1,10); DD 98,93R > 25R.

## 5. Variantes descriptivas (no cuentan para el veredicto)

La última fila no estaba en el pre-registro: es una referencia posterior y se reporta solo para ver si el filtro de entrada aporta o destruye margen.

| Variante | Ops | PF neto R | Neto R | R medio | DD R |
|---|---:|---:|---:|---:|---:|
| Strangle 25 delta | 905 | 3,534 | 443,30 | 0,4898 | 57,38 |
| Umbral 8,0 puntos | 689 | 0,817 | -50,43 | -0,0732 | 94,83 |
| Sin corte por movimiento | 905 | 0,926 | -24,24 | -0,0268 | 98,93 |
| Costes dobles | 905 | 0,872 | -43,33 | -0,0479 | 100,44 |
| Sin filtro (referencia posterior) | 2128 | 0,862 | -113,34 | -0,0533 | 268,78 |

El strangle mejora el PF, pero incumple el drawdown (57,4R > 25R) y no estaba en el pre-registro. La referencia sin filtro también pierde (PF 0,862): con este modelo de costes, vender volatilidad sin condición no deja margen tampoco.

## 6. Límites

- Precio de opción **de modelo**, no ejecución observada: Black-76, volatilidad plana, sin sonrisa ni liquidez real.
- La horquilla histórica no existe como dato público. El 1,00 % de la prima es un supuesto declarado antes de medir, dentro de la banda de la foto viva de hoy (BTC 0,58–1,24 %; ETH 0,68–1,18 % de la prima).
- Las posiciones se solapan; el DD en R no es el DD de una cuenta con capital asignado.
- El corte a −2R solo actúa al cierre diario; un hueco intradía puede superarlo.
- Muestra 2023-2025. 2026 queda sellado y no se usa.

## 7. Reproducir y verificar

```bash
python var/vol_risk_premium/fetch_data.py
python var/vol_risk_premium/vol_risk_premium.py --series
python var/vol_risk_premium/vol_risk_premium.py
python var/vol_risk_premium/verify_vol_risk_premium.py
```

Discrepancia máxima del verificador: 0.0 (tolerancia 1e-09). OK: 905 operaciones y 10 re-precios recalculados; veredicto NO.
