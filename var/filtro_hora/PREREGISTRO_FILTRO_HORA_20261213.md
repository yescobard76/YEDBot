# Pre-registro — filtro de hora con split temporal

**Fecha:** 2026-12-13 (UTC)  
**Estado:** sellado antes de la primera medición del split. No se reajusta después.  
**Estudio previo:** `reports/backtest/TP2_VS_TP3_20261213.md`, brazo TP3.  
**Cohorte:** 298 entradas TP3 ya auditadas en `var/tp2_vs_tp3/trades_por_brazo.csv`.  
**Hash del cohorte:** `5edd272ad7f33bcb9f2cdbaf59714d626a5a43c2f9562362c343263c56b388d6`  
**Barras:** `var/tp2_vs_tp3/bars_usadas.csv`  
**Hash de las barras:** `4f38f52778999642f7ff1766be716da6674a2155f7f97fb1b5632406fc2db192`  
**Scan TP3:** `var/tp2_vs_tp3/scan_tp3_trades.csv` (`9a6fad3ff20a4517df5fe126881fe4274c630bb30fa5cfc29ff2b1c750dda6ce`)  
**Datos originales:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` (`871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`)  
**Config viva:** `profiles/live_8765/config.json` (`7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`)  
**Fuera de alcance:** 2026-07-01 en adelante, H1, holdout distinto, LIVE, forward, DB viva y motor en vivo. No se toca la config, el motor, la DB, el 8765 ni la prueba limpia. No hay commits.

## 1. Pregunta

¿El filtro de hora de entrada que ganó en el corte post-hoc del estudio TP3 gana también en una prueba temporal separada, con muestra suficiente, o era ruido del ajuste?

## 2. Regla candidata y variantes

El filtro solo selecciona entradas por la **hora de la vela de señal** en America/New_York (ET), la misma zona de las velas. La hora de señal es `entry_ts − 60`; no es la hora del fill. El resto de la entrada, el stop, el objetivo, la cantidad y los costes quedan exactamente como en el cohorte auditado.

| Brazo | Regla de hora de señal (ET) |
|---|---|
| `baseline` | Todas las entradas TP3, sin filtro de hora |
| `a` | 13:00 y 14:00 |
| `b` | 13:00, 14:00 y 15:00 |

Solo existen estas dos variantes. No se prueban otras horas, ventanas ni combinaciones. No se añade una tercera variante después de ver los resultados.

## 3. Partición temporal

- **Ajuste:** sesiones desde 2023-01-10 hasta 2024-12-31, ambas incluidas.
- **Prueba ciega:** sesiones desde 2025-01-10 hasta 2026-06-30, ambas incluidas.
- **Hueco excluido:** 2025-01-01 a 2025-01-09. Hay 2 operaciones TP3 en ese hueco (2025-01-06 y 2025-01-08). Se excluyen de ambas mitades y del total evaluado.
- **Total evaluado:** ajuste + prueba ciega = 296 operaciones. No incluye el hueco. El total de 298 del estudio previo se usa solo como referencia de reconciliación, nunca para elegir ni para aprobar.
- La selección de la horquilla se hace **solo** con el ajuste. La prueba ciega se calcula después de fijar la horquilla y no se usa para retocarla.
- No se mira 2026-07 en adelante. H1 queda intacto.

**Límite de ceguera:** la prueba 2025-2026 ya estaba incluida en el corte post-hoc anterior. Por eso este split es un holdout temporal, no una prueba ciega en sentido estricto. La selección de este estudio usa solo el ajuste, pero la exposición previa se declara y no se oculta.

## 4. Entrada, salida y costes

- Entrada: open de la vela de 1 minuto siguiente a la señal, con 1 tick de deslizamiento adverso.
- Salida: stop, objetivo o cierre de sesión, con el mismo libro auditado del estudio TP3.
- `gross`: P&L de precio desde el open de entrada hasta el nivel de salida, sin comisión ni deslizamiento.
- Neto 1×: `gross − comisión − 1 tick por lado`. Comisión 0,94 USD por contrato y lado; tick 0,25 puntos; 0,50 USD por tick y contrato.
- Neto 2×: `gross − comisión − 2 ticks por lado`.
- Los campos auditados son `gross`, `fees`, `slip_1x`, `slip_2x`, `pnl_1x`, `pnl_2x`, `r_1x` y `risk_amount`. El verificador independiente reconstruye estos valores desde las barras y las operaciones; no confía en el medidor.

## 5. Métricas

Para el baseline, (a) y (b), en ajuste, prueba ciega y total evaluado:

- operaciones y ganadoras;
- PF bruto (con `gross`);
- PF neto 1× (con `pnl_1x`);
- PF neto 2× (con `pnl_2x`);
- neto USD 1× y neto USD 2×;
- DD máxima en R sobre la curva de `r_1x` ordenada por `exit_ts`;
- R medio 1× (`mean(r_1x)`).

El PF es suma de resultados positivos dividida por el valor absoluto de la suma de resultados negativos. Si no hay pérdidas, se escribe `∞`; si no hay operaciones, `n/d`.

## 6. Selección en el ajuste

1. Se calcula el PF neto 1× del baseline y de (a) y (b) en el ajuste.
2. Se elige entre (a) y (b) la de mayor PF neto 1× en el ajuste.
3. Desempate: mayor neto USD 1× en el ajuste. Si sigue el empate, se elige (a), la horquilla más estrecha.
4. Si la variante elegida no supera estrictamente el PF neto 1× del baseline en el ajuste, se selecciona **sin filtro** (baseline) como regla. No se fuerza un filtro que no mejora el ajuste.
5. La regla elegida se congela antes de calcular la prueba ciega. La prueba ciega no se usa para cambiar la regla, el desempate ni la horquilla.

No se exige un mínimo de operaciones para participar en la selección del ajuste; el tamaño se reporta. La falta de muestra se juzga en la prueba ciega con la regla de la sección 7.

## 7. Puerta de la prueba ciega

El filtro seleccionado **gana** solo si se cumplen las dos condiciones:

1. Su PF neto 1× en la prueba ciega es estrictamente mayor que el PF neto 1× del baseline en la prueba ciega.
2. Su número de operaciones por año en la prueba ciega es **≥ 40**.

La prueba ciega va del 2025-01-10 al 2026-06-30: 536 días, 1,4675 años. El umbral de 40 por año equivale a **58,7 operaciones**; con menos de 59 operaciones se declara **falta de muestra** y no se aprueba, aunque el PF sea mayor. La división es `operaciones / 1,4675`.

Si el filtro no cumple las dos condiciones, el veredicto es "no confirmado" y se conserva el baseline. Si elige "sin filtro" en el ajuste, no hay filtro que probar; el baseline es el brazo que sobrevive.

La prueba ciega reporta también (a) y (b) para transparencia, pero solo la regla seleccionada es confirmatoria. La otra variante no es una segunda oportunidad.

## 8. Brazo que sobrevive y tabla final

- Si el filtro seleccionado cumple las dos condiciones de la sección 7, el brazo que sobrevive es ese filtro.
- En cualquier otro caso, el brazo que sobrevive es el baseline sin filtro.
- La tabla final de operaciones se calcula sobre el brazo que sobrevive y sobre el total evaluado (296 operaciones, sin el hueco).
- La tabla final tiene las mismas columnas del corte anterior: `bloque`, `hora entrada`, `hora salida`, `duración (min)`, `operaciones`, `PnL bruto`, `slippage`, `costos`, `neto`, `neto total`, `PF`. Primero ganadoras y después perdedoras, ordenadas por hora de entrada. El PF por bloque es degenerado (∞/0) y se explica; el PF comparable es el global por hora.

## 9. Archivos y reproducibilidad

- Medidor: `var/filtro_hora/measure_filtro_hora.py`.
- Verificador independiente: `var/filtro_hora/verify_filtro_hora.py`.
- Tests: `tests/test_filtro_hora_20261213.py`.
- Informe: `reports/backtest/FILTRO_HORA_SPLIT_20261213.md`.
- Salidas: `var/filtro_hora/resultados.json`, `var/filtro_hora/trades_filtro.csv`, `var/filtro_hora/SHA256SUMS_FILTRO_HORA.txt`.
- Una sola pasada de cálculo. Sin reajuste posterior de reglas, fechas, costes ni cohorte.
- No se toca la config viva, el motor, la DB, el 8765 ni la prueba limpia. No hay commits.
