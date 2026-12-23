# Pre-registro — sizing de riesgo fijo en USD (1R = 400 USD)

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de medir.  
**Estudio previo:** `reports/backtest/ORB_NQ_ES_20261213.md`; pre-registro `var/orb_nq_es/PREREGISTRO_ORB_NQ_ES_20261213.md`, sha256 `f1dd9c62ec0b6d3b01d2aac332598a8025c135595ccb4271d9ba653ac5f382ea`.

## 0. Regla de pre-registro

Este documento fija la pregunta, el valor de 1R, la fórmula de contratos, la regla de descarte, las métricas y la puerta antes de ejecutar. No se re-elege la horquilla (b) 13:00–15:00 ni se ajusta nada por instrumento. Cualquier cambio sustantivo exige un pre-registro nuevo.

## 1. Pregunta

Al cambiar el sizing de «2 % del capital» a «riesgo fijo de 1R = 400 USD por operación», ¿NQ y ES ejecutan suficientes operaciones para que el conjunto filtrado llegue a **138,75 operaciones** (40/año × 3,4689 años) y el filtro (b) sigue por encima del baseline en PF neto y R medio?

Si el conjunto sigue por debajo de 138,75, el veredicto es **falta de muestra; no aprobado**, aunque el PF sea mayor.

## 2. Valor de 1R y justificación

**1R = 400 USD por operación, para los tres contratos.**

Justificación: el riesgo efectivo medio del perfil actual en MNQ es **391,77 USD** (298 operaciones, `var/orb_nq_es/trades_orb.csv`); redondeado a la centena, 400 USD. No se elige un valor mayor para forzar más operaciones de NQ/ES.

El stop de la estrategia **no cambia**. Lo que cambia es la cantidad:

```
stop_ticks = |precio_entrada − stop| / tick
riesgo_por_contrato = stop_ticks × tick_value
qty = floor(1R / riesgo_por_contrato)
```

- Si `qty < 1`, la operación **no se toma** y se cuenta como **descartada por tamaño**.
- Si `qty >= 1`, se abre `qty` contratos. El riesgo efectivo es `qty × stop_ticks × tick_value`, que puede ser **menor que 400 USD** porque el contrato es indivisible. No se abre una fracción.
- No se permite un tope de contratos que recorte 1R: `max_contracts` queda desactivado (valor alto) y el porcentaje de riesgo se usa solo como bypass de elegibilidad; la cantidad se sobrescribe con la fórmula anterior. El riesgo efectivo es la referencia de R.

Consecuencia explícita: NQ necesita un stop ≤ 80 ticks para abrir 1 contrato con 400 USD (5 USD/tick); ES necesita ≤ 32 ticks (12,50 USD/tick). Si la mayoría de los stops es más ancha, NQ/ES seguirán descartando operaciones. Eso es un resultado posible y se reporta; no se sube 1R después de verlo.

## 3. Datos y regla congelada

- Datos: `data/real/bars_mnq_nq_es_1m_2023_2026.csv`, sha256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.
- Ventana: 2023-01-10 → 2026-06-30; 856 sesiones; `adjusted`, rolls excluidos.
- No se usa 2026-07 ni posterior.
- Filtro: **(b) 13:00–15:00 ET**, hora de la vela de señal (`entry_ts − 60`). Congelado; no se re-elege.
- Perfil base: `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`; TP2.0.
- Mapeo: MNQ ejecuta MNQ con primario NQ y comparación ES; NQ ejecuta NQ con primario NQ y comparación ES; ES ejecuta ES con primario ES y comparación NQ.
- No se cambia ningún parámetro de estrategia, ORB, SMT, stops, objetivos, ventana o reglas de riesgo distintas del tamaño.

## 4. Costes y ejecución

| Instrumento | Tick | Valor tick | Valor punto | Comisión/lado |
|---|---:|---:|---:|---:|
| MNQ | 0,25 | 0,50 USD | 2,00 USD | 0,94 USD |
| NQ | 0,25 | 5,00 USD | 20,00 USD | 2,57 USD |
| ES | 0,25 | 12,50 USD | 50,00 USD | 2,57 USD |

Comisión all-in por contrato y lado; slippage 1 tick por lado; entrada al open de la vela siguiente; sin fills parciales. MNQ usa 0,94 (estudio previo); NQ/ES usan 2,57 (Tradovate all-in, 2026-12-07; no está en el repo). `fees = comisión/lado × 2 × qty`; `neto = bruto_antes_de_slippage − slippage − fees`.

## 5. Descartes por tamaño

Se cuentan dos clases, sin esconder ninguna:

1. **Pre-armado:** `qty < 1` con la fórmula de 1R.
2. **Al fill:** el motor reduce la qty a 0 porque el stop efectivo al fill consume más de 1R (slippage de entrada).

Se reportan por instrumento, por año y por brazo (baseline y filtro), y se guardan en un CSV de descartes. No se convierten en operaciones ni se imputan.

## 6. Métricas

Por instrumento, año y total; baseline y filtro; y conjunto bruto/efectivo:

- operaciones ejecutadas;
- ganadoras (neto > 0);
- descartadas por tamaño;
- PF bruto en USD y en R;
- PF neto en USD y en R;
- neto USD y neto R;
- DD máxima en R (curva de R neto por salida);
- R medio (neto / riesgo efectivo);
- riesgo efectivo medio en USD.

`R` usa el riesgo efectivo de cada operación (`qty × stop_ticks × tick_value`), no el nominal 400, para no inflar R cuando el contrato entero deja el riesgo por debajo del presupuesto. El nominal 1R = 400 se reporta aparte.

El conjunto efectivo colapsa MNQ/NQ con el mismo `signal_id`; ES se conserva. El bruto suma las tres corridas, pero no decide. La correlación sigue: MNQ/NQ son el mismo índice; ES está correlacionado. No son tres muestras independientes.

## 7. Puerta

Sea `N_eff` el número de operaciones filtradas del conjunto efectivo; `PF_R_f` y `R_f` su PF neto en R y R medio; `PF_R_b` y `R_b` los del baseline efectivo.

| Condición | Veredicto |
|---|---|
| `N_eff >= 138,75` y `PF_R_f > PF_R_b` y `R_f > R_b` | **Filtro aprobado con la muestra disponible** |
| `N_eff < 138,75` | **Falta de muestra; no aprobado** |
| `N_eff` suficiente y (`PF_R_f <= PF_R_b` o `R_f <= R_b`) | **Filtro no confirmado; ruido** |

No se decide por USD. El USD se reporta porque el sizing lo mueve. No se aprueba por PF alto con muestra corta y no se cambia 1R ni la horquilla si falla.

## 8. Tabla final

Sobre el brazo que sobreviva (filtro si aprueba; baseline si no), conjunto efectivo:

- ganadoras primero y perdedoras después;
- por hora de entrada, con hora de salida y duración;
- contratos medios;
- PnL bruto en USD y en R;
- slippage y costos en USD;
- neto en USD y en R;
- neto total y PF neto en R.

## 9. Verificación e integridad

- Verificador independiente en `var/sizing_riesgo_fijo/verify_sizing_riesgo_fijo.py`: reconstruye fills, stops, objetivos, qty, descartes, slippage, fees, neto, R, filtros y métricas desde las barras efectivas; contrasta el informe.
- Tests en `tests/test_sizing_riesgo_fijo_20261213.py`; comando y resultado en el informe.
- Hashes de pre-registro, datos y config; `sha256sum -c`.
- Sin commits, sin LIVE, sin tocar config, motor, DB ni 8765. El estudio no abre la DB ni el 8765; si otro proceso vivo los cambia, no es este estudio.
- Holdout 2026-07 intacto.

## 10. Límites

- 1R = 400 USD es un presupuesto; el contrato entero puede dejar el riesgo efectivo por debajo. No es un 1R exacto por operación.
- NQ/ES pueden seguir descartando por tamaño; es un resultado del contrato, no un bug.
- El conjunto no es un portfolio: suma corridas con capital separado y no comparte límites entre instrumentos.
- MNQ/NQ duplican señal; ES está correlacionado. El conteo efectivo es una cota optimista de información independiente.
- El motor usa velas de 1 minuto; no modela cola, latencia variable ni impacto.
- Backtest retrospectivo; no es forward ni LIVE.
