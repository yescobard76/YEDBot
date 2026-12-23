# Pre-registro — baja volatilidad MNQ y validación NQ/MES

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de medir la variante de baja volatilidad.  
**Estudio previo:** `reports/backtest/HORA_VS_VOLATILIDAD_20261213.md`; gradiente MNQ PF 1,2292 / 1,0616 / 0,7032 en terciles bajo / medio / alto de `vol_60m`.

## 0. Dos frases de honestidad

1. **La dirección `vol_60m < mediana` sale de esta misma muestra de MNQ; NO cuenta como validación.** Es una hipótesis construida después de ver el gradiente, no una confirmación independiente.
2. **Se admite como dirección de trabajo solo porque el gradiente es monótono en tres tramos iguales**, no porque haya ganado un punto concreto ni porque se haya elegido el mejor corte.

Esta es la **prueba 2 de la familia volatilidad**. La prueba 1 fue `vol_60m > mediana` y falló. No se prueba otra rejilla.

## 1. Universo y variante congelada

- MNQ: 297 operaciones del baseline 1R = 400, 2023-01-10 → 2026-06-30.
- Umbral congelado: **mediana de `vol_60m` de las 297 operaciones MNQ = 0,0365940473251325**. No se recalcula, no se redondea y no se busca otro punto.
- Variante de baja volatilidad: entra solo si `vol_60m < 0,0365940473251325` (estrictamente menor). Si hay empate exacto, no entra.
- Misma regla de entrada, mismos TPs, mismo stop y mismo 1R = 400. **No se combina con la hora**: la variante no exige 13:00–15:00 ni excluye horas.
- No se ajusta nada por instrumento. No se re-elige el filtro de hora. No se usan datos nuevos.
- NQ y MES usan **el mismo umbral 0,0366** y la misma definición de `vol_60m`; no se recalcula la mediana para ellos.

## 2. Medida de volatilidad

Para cada operación, con `entry_ts`:

- ventana de 60 minutos anteriores: barras con `entry_ts − 3600 <= ts <= entry_ts − 60`; solo barras con `ts < entry_ts`;
- retornos simples de cierre a cierre, `r_t = close_t / close_{t−1} − 1`;
- `vol_60m = desviación estándar poblacional (ddof=0) × 100`, en % por minuto;
- mínimo 30 barras (29 retornos); si no, la operación no entra en la variante ni en los terciles; se reporta `null`.

No se usa ATR, rango, volumen ni hora para definir la variante. No se anualiza.

## 3. MNQ: métricas y comparación

- Operaciones, ganadoras, PF neto en R, PF neto en USD, neto USD, neto R, DD máxima en R y R medio.
- Comparación directa:
  - baseline MNQ 297 (PF neto R 0,9693);
  - filtro de hora 13:00–15:00 (69 operaciones, PF neto R 1,3816).
- **La variante supera al baseline** si `PF neto R variante > 0,9693`; **supera al filtro de hora** si `PF neto R > 1,3816`. No se cambia a USD ni a R medio para aprobar.
- Por año 2023, 2024, 2025 y 2026 hasta junio: operaciones, ganadoras, PF neto R, PF neto USD, neto USD, neto R, DD R y R medio. El número de operaciones de cada año debe estar visible. Un año no es un filtro.

## 4. Validación cruzada NQ y MES

- NQ: 23 operaciones baseline; precio NQ; mismo 1R y misma regla. Datos `trades_NQ.csv`, sha256 `7d9773afa4364b2f07922e3e7a1ff9e7d983bbe0bb5a6897bb69001547bb4da6`.
- MES: 433 operaciones baseline; precio ES con multiplicador micro; mismo 1R y misma regla. Datos `trades_MES.csv`, sha256 `320bc3aa3a006a579ae58bf8fd8d6b7670cd1ca3e9aa0ddef6631386a998b0d1`.
- Misma ventana, misma definición de `vol_60m`, mismo umbral 0,0366, misma dirección `<`, sin ajustar por instrumento.
- Para cada uno: operaciones de la variante, PF neto R y USD, neto, DD R y R medio; baseline del instrumento; terciles de `vol_60m` del propio instrumento (tres tramos ordenados, lo más iguales posible; NQ 7/7/9, MES 144/144/145) con PF neto R de cada tramo.
- **Dirección:** `low_better` si PF bajo > PF alto; `high_better` si PF alto > PF bajo; `flat` si son iguales. El gradiente es monótono si `PF bajo > PF medio > PF alto` (o el orden inverso).
- **La dirección se repite** solo si **NQ y MES** tienen `low_better`. **La dirección muere** si **NQ y MES** tienen `high_better`. Si uno va en cada dirección, no hay confirmación.
- NQ y MES comparten periodo y correlación con MNQ; esto no es OOS temporal. Una repetición no es una validación ciega.

## 5. Veredicto congelado

Tres líneas:

1. **¿La variante de baja volatilidad supera al baseline y al filtro de hora en MNQ?** Sí solo si PF neto R > 0,9693 **y** > 1,3816.
2. **¿La dirección se repite en NQ y MES?** Sí solo si ambos son `low_better`; no si hay mixto o `high_better`.
3. **¿Merece seguir, vigilancia sin aprobar o cerrar?**
   - **Merece seguir** si MNQ supera a ambos **y** NQ/MES repiten `low_better`.
   - **Vigilancia sin aprobar** si MNQ supera a ambos pero NQ/MES es mixto o no concluyente.
   - **Cerrar** si MNQ no supera a alguno, o si NQ/MES van ambos en `high_better`.
   - Si no hay muestra suficiente en NQ/MES, se dice; no se convierte en aprobación.

## 6. Tabla final

De la variante MNQ:

- ganadoras primero (`net > 0`) y perdedoras después (`net <= 0`);
- dentro de cada bloque, por hora real de entrada y después por `entry_ts`;
- hora de entrada y salida, duración en minutos;
- contratos;
- PnL bruto en USD y en R (`gross / risk_amount`);
- slippage y costos en USD;
- neto en USD y en R;
- una fila por operación, no agregados.

## 7. Verificación e integridad

- Script `var/baja_volatilidad/baja_volatilidad.py`; salidas `features.csv`, `resultados.json`, `trades_variante.csv`, `bars_features.csv`, `sanity.json`.
- Verificador independiente `var/baja_volatilidad/verify_baja_volatilidad.py`: recalcula `vol_60m` para MNQ/NQ/MES, aplica el umbral congelado, terciles, métricas, años y tabla; no importa el medidor.
- Tests `tests/test_baja_volatilidad_20261213.py`; comando y resultado en el informe.
- SHA256 de pre-registro, datos, config, trades, scripts, tests, salidas e informe.
- Sin commits, sin LIVE, sin tocar config, motor, DB ni 8765. Sin abrir 2026-07 ni OOS. Solo se lee CSV; se escribe en `var/baja_volatilidad/` y `reports/backtest/BAJA_VOLATILIDAD_20261213.md`.

## 8. Límites

- La dirección sale de la misma muestra MNQ; la validación NQ/MES es de otros instrumentos, no de otro periodo.
- NQ y MES están correlacionados con MNQ; la repetición no es independencia de mercado.
- NQ tiene 23 operaciones; sus terciles son diminutos (7/7/9). Se reporta, no se sobreinterpreta.
- El umbral es de MNQ; no se ajusta a la distribución de NQ/MES.
- Backtest retrospectivo; no es forward ni LIVE.
