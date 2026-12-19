# Pre-registro: ablación de los cuatro componentes de P1

**Fecha:** 2026-11-26. **Estado:** cerrado antes de ejecutar las celdas nuevas.  
**P1:** `retr30` = `or_retracement_pct=0,30`, `max_contracts=8`, `max_sl_ticks=300`, `tp_rr=2,0`.  
**Fill:** `next_open`. **Coste:** 2× (comisión 1,24/lado, slippage 2 ticks). **Datos:** W1–W6, 362 sesiones, `data/bars.csv`.  
**No se ejecuta forward ni se accede a H1.**

## 1. Pregunta

¿Qué parte del neto y del drawdown de P1 aporta cada uno de sus cuatro componentes —contratos, stop, TP y entrada— cuando se evalúa con `next_open`, coste 2× y el riesgo normalizado a 250 $ por señal?

La ablación es **one-at-a-time (OAT)**: se revierte un componente de P1 a su nivel de referencia y se mantienen los otros tres. No identifica interacciones; un factorial 2⁴ sería un pre-registro separado.

## 2. Celdas

| ID | Contratos | Stop (ticks) | TP (R) | Entrada | Origen |
|---|---:|---:|---:|---:|---|
| `P1` | 8 | 300 | 2,0 | 0,30 | Referencia P1, 2× ya persistido |
| `C5` | **5** | 300 | 2,0 | 0,30 | Ablación de contratos; 5 = original |
| `S200` | 8 | **200** | 2,0 | 0,30 | Ablación de stop; 200 = original |
| `TP3` | 8 | 300 | **3,0** | 0,30 | Ablación de TP; 3 = original |
| `E382` | 8 | 300 | 2,0 | **0,382** | Ablación de entrada; 0,382 = viva |

`E382` es exactamente la viva 8/300/2/0,382 con `next_open` 2×, ya medida. `P1` es `next_open_retr30` 2×, ya medido. Las celdas nuevas son `C5`, `S200` y `TP3`.

La entrada cambia solo `or_retracement_pct`; se mantienen `entry_trigger=touch`, `retest_tolerance_ticks=24`, `setup_validity_minutes=210`, SMT y el resto de la config. El stop cambia solo `max_sl_ticks`; los contratos, solo `max_contracts`; el TP, solo `tp_rr`.

## 3. Normalización de riesgo

Para cada trade:

- `risk_usd = qty × 2,0 $/punto × |entry_price − stop|` (riesgo de stop real, sin fees).
- `norm_pnl = pnl / risk_usd × 250`; 250 $ = 1 % de 25.000 $.
- `norm_net = Σ norm_pnl`.
- `norm_dd` = máximo drawdown de la curva acumulada de `norm_pnl` ordenada por `entry_ts`.
- `norm_pf` = suma de `norm_pnl` positivos / valor absoluto de la suma de negativos.
- `pnl` incluye fees y slippage de 2×; la normalización escala el PnL neto por unidad de riesgo de stop.

La normalización responde a “si cada señal arriesgara 250 $”, no a “mismo número de contratos”. Por eso `C5` debería tener un `norm_net` casi idéntico a `P1`: los contratos son sizing, no edge. Si no es así, el cambio de contratos alteró fills o gestión y se reportará como tal.

## 4. Métricas

Por celda: ops, neto real, PF real, DD real, fees, `norm_net`, `norm_pf`, `norm_dd`, neto OOS, `norm_net` OOS y `norm_dd` OOS. Por celda y ventana W1–W6.  
Contra P1: `Δnet`, `ΔPF`, `ΔDD`, `Δnorm_net`, `Δnorm_pf`, `Δnorm_dd`, con IC95 % bootstrap por sesión (10.000 réplicas, semilla 20250102).

## 5. Hipótesis y lectura esperada

- **C5 (contratos 8→5):** el neto y el DD reales bajan aproximadamente con el tamaño; `norm_net` y `norm_dd` deben quedar cerca de P1. Si el efecto normalizado es material, el cap de contratos no es solo sizing.
- **S200 (stop 300→200):** el DD real debería bajar; el neto puede bajar o subir. La pregunta es si el stop más corto mejora la relación neto/DD normalizada o solo recorta tamaño.
- **TP3 (TP 2→3):** puede subir el bruto ganador y bajar la win rate; se mide si el neto normalizado sube y a qué coste de DD. La variante P1+TP3 a 1× ya mostró DD 2.374,48, así que no se asume mejora.
- **E382 (entrada 0,30→0,382):** es la vuelta a la entrada de la viva; se espera que pierda neto frente a P1. Si el `norm_net` no cambia, el delta de P1 sería selección/sizing y no calidad de entrada.

## 6. Reglas de decisión

1. **Descartada:** `norm_net` OOS (W5–W6) ≤ 0 o `norm_net` total ≤ 0.
2. **Sizing-only:** `|Δnorm_net| < 250` y `|Δnorm_dd| < 250` frente a P1, aunque cambien neto/DD reales.
3. **Material:** `|Δnorm_net| ≥ 500` o reducción de `norm_dd` ≥ 400 con `Δnorm_net ≥ −250`.
4. **Sin significancia:** no se declara un componente significativo si el IC95 % bootstrap por sesión incluye cero o si p ≥ 0,0125 (Bonferroni 4 componentes). Se reporta como descriptivo.
5. **Adopción:** ninguna celda se adopta en este turno. Una celda solo pasaría a una segunda fase si `norm_net` OOS > 0, `norm_net` total > 0 y `norm_dd` no empeora más de 250 $ frente a P1.
6. **Interacciones:** OAT no las identifica. Si dos componentes interactúan, el factorial 2⁴ queda fuera de este pre-registro.

## 7. Muestra y sobreajuste

- 362 sesiones, 6 ventanas; P1 tiene 68 ops, 12 nuevas y 12 OOS.
- 4 componentes, 3 celdas nuevas; no se corrige por familia salvo el umbral 0,0125.
- W4 concentra el 69 % del delta de la viva; se reporta por ventana y no se selecciona la mejor ventana.
- No se re-ejecuta el forward, no se usa H1, no se toca el 8765, su config, la DB ni el proceso.
- Las celdas nuevas se ejecutan una sola vez; si fallan, se reporta el fallo y no se cambia el protocolo.

## 8. Ejecución

- Runner: `reports/autoloop/run_ablacion_p1_2x_20261126.py`.
- Salida: `reports/autoloop/ablacion_p1_2x_20261126.json`.
- Referencias `P1` y `E382`: `improvement_proposals_20261126_2x.json`.
- Celdas nuevas: `C5`, `S200`, `TP3`, con el harness y las ventanas ya auditadas.
- Este pre-registro no se modifica después de ver los resultados.
