# Pre-registro — MES derivado de ES con riesgo fijo 1R = 400 USD

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de medir.  
**Estudio previo:** `reports/backtest/SIZING_RIESGO_FIJO_20261213.md`; pre-registro `var/sizing_riesgo_fijo/PREREGISTRO_SIZING_RIESGO_FIJO_20261213.md`, sha256 `8bd21514e5ec18c31d92729900a4db6e6bba8d27ddfad0822aff82cdf963cdeb`.

## 0. Regla de pre-registro

Este documento fija la fuente de MES, el sanity check, el sizing, la puerta y las métricas antes de ejecutar. No se re-elige la horquilla (b) 13:00–15:00 ni se ajusta nada por instrumento. Cualquier cambio sustantivo exige un pre-registro nuevo.

## 1. Fuente de MES

**MES se construye del CSV de ES que ya tenemos.** Los micros siguen el mismo precio que su contrato grande. No se sintetizan precios nuevos, no se descargan datos nuevos y no se interpola nada.

- Serie de precios: las mismas barras `adjusted` de **ES** (`data/real/bars_mnq_nq_es_1m_2023_2026.csv`, sha256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`).
- Timestamps: idénticos a ES.
- Multiplicador: **1/10** del ES. `point_value = 5.00 USD` (ES 50,00).
- Tick: 0,25 puntos; `tick_value = 1,25 USD` (ES 12,50).
- Comisión: **0,37 USD por contrato y lado**, tarifa micro estándar de la casa. No está en el repo; si la casa usa otra, se sustituye antes de medir y se documenta. No se usa la comisión de ES.
- Slippage: 1 tick por lado, igual que el resto.
- Contrato/vencimiento: el mismo contrato ES activo de cada sesión; MES solo cambia el tamaño económico, no el subyacente.
- Mapeo: MES ejecuta sobre precios ES, primario ES y comparación NQ. No se crea un símbolo de datos MES.

**No es dato inventado:** es el mismo precio de ES con otro tamaño de contrato. La etiqueta MES solo cambia `point_value`, `tick_value` y comisión.

## 2. Sanity check obligatorio, antes de medir

Se corre el mismo motor y la misma estrategia con **qty = 1** en MES y en ES, sobre las mismas barras y sin sizing 1R (presupuesto de fill alto para que ninguna operación se cancele por tamaño). Se comparan, por `signal_id`:

- `entry_ts`, `exit_ts`, `duration_sec`;
- dirección, `entry_raw`, `entry_price`, `exit_raw`, `exit_price`;
- `stop`, `target`, `exit_reason`, `gap_stop`, `gap_target`;
- puntos por contrato: `(exit_raw − entry_raw) × signo`.

Deben coincidir exactamente (tolerancia 1e-6 en precios; 0,01 en puntos). El PnL bruto en USD debe cumplir `MES = ES / 10` (tolerancia 0,02 USD), porque el multiplicador es 1/10. La comisión y el neto **no** se comparan: cambian a propósito.

Si una sola operación no coincide en horas, precios o puntos, el estudio **se detiene**: sería un error de construcción, no una diferencia de mercado. El sanity check se guarda en `var/mes_micro/sanity.json` y se reporta antes de la tabla de resultados.

## 3. Sizing

**1R = 400 USD por operación**, igual para MNQ, NQ y MES. Es el mismo valor del estudio anterior; se justificó con el riesgo efectivo medio del perfil actual en MNQ (391,77 USD, redondeado a 400).

```
stop_ticks = |precio_entrada − stop| / tick
riesgo_por_contrato = stop_ticks × tick_value
qty = floor(1R / riesgo_por_contrato)
```

- Si `qty < 1`: no se toma; se cuenta como **descartada por tamaño**.
- Si `qty >= 1`: se abre `qty`; el riesgo efectivo es `qty × stop_ticks × tick_value` y puede ser menor que 400 por el contrato entero.
- El stop no cambia.
- El presupuesto al fill es **1R nominal = 400 USD**. No se usa el riesgo efectivo de la señal como presupuesto; si el fill amplía el stop y ya no cabe en 400, la operación se descarta al fill y se cuenta.
- No hay tope de contratos que recorte 1R: `max_contracts` queda como bypass y la qty fija se sobrescribe. El porcentaje de riesgo solo sirve de bypass de elegibilidad.

Con 1R = 400: MES necesita un stop ≤ 320 ticks (1,25 USD/tick) para 1 contrato; NQ ≤ 80; MNQ ≤ 800. ES queda fuera del conjunto porque no financia su stop (12,50 USD/tick); no se incluye como instrumento de la puerta.

## 4. Datos y regla congelada

- Datos: CSV 1m 2023-01-10 → 2026-06-30; 856 sesiones; `adjusted`; rolls excluidos.
- No se usa 2026-07 ni posterior.
- Filtro: **(b) 13:00–15:00 ET**, hora de la vela de señal (`entry_ts − 60`). Congelado; no se re-elige.
- Perfil base: `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`; TP2.0.
- Mapeo: MNQ ejecuta MNQ (primario NQ, comparación ES); NQ ejecuta NQ (primario NQ, comparación ES); MES ejecuta MES sobre precios ES (primario ES, comparación NQ).
- No se cambia ningún parámetro de estrategia, ORB, SMT, stops, objetivos, ventana o riesgo distinto del tamaño.

## 5. Costes

| Instrumento | Tick | Valor tick | Valor punto | Comisión/lado |
|---|---:|---:|---:|---:|
| MNQ | 0,25 | 0,50 USD | 2,00 USD | 0,94 USD |
| NQ | 0,25 | 5,00 USD | 20,00 USD | 2,57 USD |
| MES | 0,25 | 1,25 USD | 5,00 USD | 0,37 USD |

MNQ usa 0,94 (estudio previo); NQ 2,57 (Tradovate all-in, 2026-12-07; no está en el repo); MES 0,37 (tarifa micro estándar de la casa; no está en el repo). Slippage 1 tick por lado; entrada al open siguiente; sin fills parciales. `fees = comisión/lado × 2 × qty`; `neto = bruto_antes_de_slippage − slippage − fees`.

## 6. Métricas y conjunto

Por instrumento, año y total; baseline, filtro (b) y descartes:

- operaciones ejecutadas, ganadoras y descartadas por tamaño;
- PF neto en R y en USD (y PF bruto para contexto);
- neto USD y neto R;
- DD máxima en R;
- R medio (neto / riesgo efectivo);
- riesgo efectivo medio y qty media.

El conjunto efectivo colapsa MNQ/NQ con el mismo `signal_id`; **MES se conserva entero** porque es otro subyacente (S&P), no una copia de MNQ/NQ. ES no entra. El conjunto bruto suma las tres corridas y se reporta, pero no decide.

**Advertencia obligatoria:** MES y MNQ están correlacionados (S&P y Nasdaq). MES sube el conteo de operaciones, pero no sube igual la información nueva. Si el conjunto pasa el umbral sobre todo por MES, se dirá así; no se venderá como tres muestras independientes.

## 7. Puerta

Sea `N_eff` el número de operaciones filtradas del conjunto efectivo; `PF_R_f` y `R_f` su PF neto en R y R medio; `PF_R_b` y `R_b` los del baseline efectivo.

| Condición | Veredicto |
|---|---|
| `N_eff >= 138,75` y `PF_R_f > PF_R_b` y `R_f > R_b` | **Filtro aprobado con la muestra disponible** |
| `N_eff < 138,75` | **Falta de muestra; no aprobado** |
| `N_eff` suficiente y (`PF_R_f <= PF_R_b` o `R_f <= R_b`) | **Filtro no confirmado; ruido** |

No se decide por USD. No se aprueba por PF alto con muestra corta y no se cambia 1R ni la horquilla si falla.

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

- Sanity check MES/ES antes de medir; si falla, no hay medidas.
- Verificador independiente en `var/mes_micro/verify_mes_micro.py`: reconstruye fills, stops, objetivos, qty, descartes, slippage, fees, neto, R, filtros y métricas; contrasta el informe y el sanity.
- Tests en `tests/test_mes_micro_20261213.py`; comando y resultado en el informe.
- Hashes de pre-registro, datos y config; `sha256sum -c`.
- Sin commits, sin LIVE, sin tocar config, motor, DB ni 8765. El estudio no abre la DB ni el 8765; si otro proceso vivo los cambia, no es este estudio.
- Holdout 2026-07 intacto.

## 10. Límites

- La serie de precios de MES es la de ES; no se modela un spread propio de MES ni una liquidez distinta.
- 1R = 400 es un presupuesto; el contrato entero deja el riesgo efectivo por debajo en muchas operaciones.
- MES y MNQ están correlacionados; el conteo efectivo no es información independiente.
- El conjunto no es un portfolio: suma corridas con capital separado y no comparte límites entre instrumentos.
- El motor usa velas de 1 minuto; no modela cola, latencia variable ni impacto.
- Backtest retrospectivo; no es forward ni LIVE. No se abrió 2026-07.
