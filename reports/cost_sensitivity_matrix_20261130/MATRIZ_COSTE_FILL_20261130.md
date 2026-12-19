# Matriz de sensibilidad de coste/fill sobre ledgers congelados

**Fecha:** 2026-11-30  
**Estado:** diseño cerrado y cálculo determinista ejecutado.  
**Alcance:** reprecio de costes sobre dos ledgers ya existentes; **no** ejecuta estrategia, **no** consulta la API/DB del 8765 y **no** modifica su configuración.

## 1. Resumen ejecutivo

La matriz cubre **90 celdas** (2 ledgers × 5 fees × 3 MOC × 3 slips). Las 90 mantienen neto positivo. El ledger manual conserva además el umbral de drawdown en las 45 celdas; el original solo lo conserva en 12 de 45.

| Ledger | Neto base | DD base | Peor neto | Peor DD | Celdas neto>0 | Celdas DD≤2.000 | Celdas ambas |
|---|---:|---:|---:|---:|---:|---:|---:|
| Manual | 4.883,88 | 1.330,82 | 4.179,40 | 1.384,10 | 45/45 | 45/45 | 45/45 |
| Original | 661,44 | 1.967,82 | 240,20 | 2.095,10 | 45/45 | 12/45 | 12/45 |

Lectura directa:

- **Manual:** el peor escenario (fee 1,10/lado, MOC 2, slip 3) deja 4.179,40 de neto y 1.384,10 de DD. No cruza ninguno de los dos umbrales.
- **Original:** el peor escenario deja 240,20 de neto, pero el DD llega a 2.095,10. Su problema bajo estrés es el drawdown, no la pérdida neta.
- La diferencia de neto base es **4.222,44** a favor del manual. **No** es una medida causal de ventaja estratégica: los ledgers tienen distinto fill (`signal_price` frente a `next_open`), distinto número de trades (72 frente a 38) y distinta secuencia de riesgo.

## 2. Qué se ha hecho y qué no

**Hecho**

- Reprecio determinista de los dos ledgers congelados.
- Cálculo de neto, drawdown máximo, profit factor, win rate y expectancy por celda.
- Identidad de la base comprobada: `0,62 / 1 / 0,00` reproduce exactamente el neto y el DD de cada ledger.
- Exportación a JSON y CSV, más verificador independiente.

**No hecho**

- No se ha ejecutado forward, backtest, paper, replay, T0 ni captura.
- No se ha consultado la API ni la base de datos del 8765.
- No se ha reiniciado, parado ni reconfigurado el 8765.
- No se ha enviado ninguna orden.
- No se ha hecho commit ni push.

## 3. Diseño de la matriz

### 3.1 Ejes

| Eje | Valores | Unidad | Base |
|---|---|---|---|
| Fee | 0,62 / 0,74 / 0,86 / 0,98 / 1,10 | USD por contrato y **por lado**; paso 0,12 | 0,62 |
| MOC | 0 / 1 / 2 | ticks de coste adicional en cierre de sesión | 0 |
| Slip | 1 / 2 / 3 | ticks **por lado**; el valor 1 es el base ya embebido en el ledger | 1 |

`tick_value = 0,50 USD` y `tick_size = 0,25`. Cada tick de precio vale 0,50 USD por contrato.

### 3.2 Fórmula por trade

```text
fee_cost  = 2 × fee_por_lado × qty
slip_cost = (slip_ticks − 1) × 0,50 × qty × (1 + exit_slip_flag)
moc_cost  = moc_ticks × 0,50 × qty          # solo si exit_reason = session_close
net       = gross_pnl − fee_cost − slip_cost − moc_cost
```

`exit_slip_flag` vale 1 en `stop_loss` y `take_profit`, y 0 en `session_close`. En un `take_profit` con gap favorable el motor no aplica slippage de salida, así que también vale 0. El `gross_pnl` del ledger ya incluye el slippage base de 1 tick en la entrada y, cuando corresponde, en la salida; por eso el overlay solo suma el **incremento** desde 1.

El fee se aplica a los dos lados. No hay fills parciales en estos ledgers; si los hubiera, la comisión tendría que contarse por fill y el diseño cambiaría.

### 3.3 Exactitud: qué es y qué no es esta matriz

| Eje | Aplicación | Exactitud sobre el ledger fijo |
|---|---|---|
| Fee | `2 × fee × qty` | **Exacta** si no cambian trades ni cantidades. |
| MOC | `moc × 0,50 × qty` en cierres de sesión | **Exacta como capa contable**, pero es un escenario hipotético: el motor actual no aplica slippage en `close()`. |
| Slip | Incremento por lado sobre entrada y salidas con slip | **Aproximada**: no re-simula fills. Un slip real distinto podría cambiar entrada, stop, target, R, qty y la secuencia de trades. |

Por tanto, esto es una **matriz de sensibilidad de costes con camino fijo**, no un reprecio exacto de fill ni una reejecución de la estrategia. El límite está documentado en `reports/backtest/COST_REPRICING_FILTER_P2.md`: restar un coste fijo no reproduce el motor cuando el slippage es path-dependent.

## 4. Ledgers utilizados

| Ledger | Fill | Trades | Qty | Gross | Fees base | Neto base | DD base | PF base |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Manual (snapshot 8765) | `signal_price` | 72 | 238 | 5.179,00 | 295,12 | 4.883,88 | 1.330,82 | 1,55 |
| Original | `next_open` | 38 | 144 | 840,00 | 178,56 | 661,44 | 1.967,82 | 1,13 |

Composición relevante:

| Ledger | Cierres de sesión | Qty en cierre | Trades con slip de salida | Qty con slip de salida | TP con gap favorable |
|---|---:|---:|---:|---:|---:|
| Manual | 10 | 18 | 62 | 220 | 0 |
| Original | 5 | 12 | 32 | 127 | 1 |

Fuentes:

| Fuente | SHA-256 |
|---|---|
| `reports/auditoria_8765_viva_20261130/evidence/trades_all.json` | `ccb00dde25b969100deb54eca8f3199b02cbb3b1aeeb6bd183f6e74846fb1368` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `server/execution.py` | `05cbf7ae6c630a69128c2f0f34ed720f97e012c78c7a69bc1031d1a21ad5f50b` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/auditoria_8765_viva_20261130/audit_facts.json` | `8285844d55bbf4726e1770068a6b4ecb7001f49943d1b516e91e6b2dfdc39015` |

## 5. Matrices

Cada celda es el **neto en USD**; el DD se muestra aparte. La base está en fee 0,62, MOC 0 y slip 1.

### 5.1 Manual — MOC 0

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 4.883,88 | 4.654,88 | 4.425,88 |
| 0,74 | 4.826,76 | 4.597,76 | 4.368,76 |
| 0,86 | 4.769,64 | 4.540,64 | 4.311,64 |
| 0,98 | 4.712,52 | 4.483,52 | 4.254,52 |
| 1,10 | 4.655,40 | 4.426,40 | 4.197,40 |

### 5.2 Manual — MOC 1

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 4.874,88 | 4.645,88 | 4.416,88 |
| 0,74 | 4.817,76 | 4.588,76 | 4.359,76 |
| 0,86 | 4.760,64 | 4.531,64 | 4.302,64 |
| 0,98 | 4.703,52 | 4.474,52 | 4.245,52 |
| 1,10 | 4.646,40 | 4.417,40 | 4.188,40 |

### 5.3 Manual — MOC 2

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 4.865,88 | 4.636,88 | 4.407,88 |
| 0,74 | 4.808,76 | 4.579,76 | 4.350,76 |
| 0,86 | 4.751,64 | 4.522,64 | 4.293,64 |
| 0,98 | 4.694,52 | 4.465,52 | 4.236,52 |
| 1,10 | 4.637,40 | 4.408,40 | 4.179,40 |

### 5.4 Original — MOC 0

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 661,44 | 525,94 | 390,44 |
| 0,74 | 626,88 | 491,38 | 355,88 |
| 0,86 | 592,32 | 456,82 | 321,32 |
| 0,98 | 557,76 | 422,26 | 286,76 |
| 1,10 | 523,20 | 387,70 | 252,20 |

### 5.5 Original — MOC 1

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 655,44 | 519,94 | 384,44 |
| 0,74 | 620,88 | 485,38 | 349,88 |
| 0,86 | 586,32 | 450,82 | 315,32 |
| 0,98 | 551,76 | 416,26 | 280,76 |
| 1,10 | 517,20 | 381,70 | 246,20 |

### 5.6 Original — MOC 2

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 649,44 | 513,94 | 378,44 |
| 0,74 | 614,88 | 479,38 | 343,88 |
| 0,86 | 580,32 | 444,82 | 309,32 |
| 0,98 | 545,76 | 410,26 | 274,76 |
| 1,10 | 511,20 | 375,70 | 240,20 |

### 5.7 Drawdown máximo por fee y slip

En estos ledgers el DD no cambia con MOC: el coste MOC se aplica al cierre de sesión y no altera la secuencia de picos que determina el máximo. Se muestra la matriz de DD una vez por ledger.

**Manual**

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 1.330,82 | 1.348,82 | 1.366,82 |
| 0,74 | 1.335,14 | 1.353,14 | 1.371,14 |
| 0,86 | 1.339,46 | 1.357,46 | 1.375,46 |
| 0,98 | 1.343,78 | 1.361,78 | 1.379,78 |
| 1,10 | 1.348,10 | 1.366,10 | 1.384,10 |

**Original**

| Fee/lado | Slip 1 | Slip 2 | Slip 3 |
|---:|---:|---:|---:|
| 0,62 | 1.967,82 | 2.010,82 | 2.053,82 |
| 0,74 | 1.978,14 | 2.021,14 | 2.064,14 |
| 0,86 | 1.988,46 | 2.031,46 | 2.074,46 |
| 0,98 | 1.998,78 | 2.041,78 | 2.084,78 |
| 1,10 | 2.009,10 | 2.052,10 | 2.095,10 |

## 6. Sensibilidad marginal

Los incrementos son constantes dentro del rango porque el camino está fijo:

| Shock | Manual | Original |
|---|---:|---:|
| +0,12 USD/lado de fee | −57,12 | −34,56 |
| +1 tick de slip por lado | −229,00 | −135,50 |
| +1 tick de MOC | −9,00 | −6,00 |

Shock máximo respecto a la base:

| Componente | Manual | Original |
|---|---:|---:|
| Fee (0,62 → 1,10) | −228,48 | −138,24 |
| Slip (1 → 3 ticks/lado) | −458,00 | −271,00 |
| MOC (0 → 2 ticks) | −18,00 | −12,00 |
| **Total** | **−704,48** | **−421,24** |

El **slip** es el componente dominante en ambos ledgers: 458,00 en manual y 271,00 en original, por encima del shock de fee. El MOC es el menor: 18,00 y 12,00 respectivamente. Eso no convierte al slip en una variable decidible: es el eje con mayor incertidumbre de ejecución y el único que aquí se modela como overlay aproximado.

## 7. Regla de decisión y celdas que pasan

Se marca una celda como aceptable solo si cumple **las dos** condiciones:

```text
net > 0  AND  max_drawdown <= 2.000 USD
```

- **Manual:** 45/45 celdas pasan ambas; el DD máximo es 1.384,10, con 669,18 de margen sobre 2.000.
- **Original:** 12/45 pasan ambas; las 12 son `slip = 1` y fee ≤ 0,98, con cualquier MOC. El DD base ya está a solo 32,18 del límite; `slip = 2` lo supera en todas las combinaciones.
- El original conserva neto positivo en 45/45, pero incumple DD en 33/45. Un neto positivo no basta para declarar aceptable el escenario.

Celdas del original que pasan ambas condiciones:

| Fee | MOC | Slip | Neto | DD |
|---:|---:|---:|---:|---:|
| 0,62 | 0 | 1 | 661,44 | 1.967,82 |
| 0,62 | 1 | 1 | 655,44 | 1.967,82 |
| 0,62 | 2 | 1 | 649,44 | 1.967,82 |
| 0,74 | 0 | 1 | 626,88 | 1.978,14 |
| 0,74 | 1 | 1 | 620,88 | 1.978,14 |
| 0,74 | 2 | 1 | 614,88 | 1.978,14 |
| 0,86 | 0 | 1 | 592,32 | 1.988,46 |
| 0,86 | 1 | 1 | 586,32 | 1.988,46 |
| 0,86 | 2 | 1 | 580,32 | 1.988,46 |
| 0,98 | 0 | 1 | 557,76 | 1.998,78 |
| 0,98 | 1 | 1 | 551,76 | 1.998,78 |
| 0,98 | 2 | 1 | 545,76 | 1.998,78 |

El caso `fee = 1,10`, `slip = 1` queda fuera por DD: 2.009,10 > 2.000. No es una recomendación de subir fees ni de operar con más slip; es la frontera del umbral elegido.

## 8. Lectura económica

1. **El manual tolera el rango completo sin perder dinero ni cruzar el DD.** Su peor celda todavía queda 4.179,40 por encima de cero. En este ledger, el riesgo de coste no amenaza la supervivencia.
2. **El original es rentable pero frágil en DD.** Su neto positivo no basta como criterio único: con slip 2 el DD supera 2.000 aunque el neto siga positivo. La base ya está a 32,18 del límite.
3. **El coste dominante es el slip.** El shock de slip es 458,00 en manual y 271,00 en original; el de fee es 228,48 y 138,24. Si se quiere preservar rentabilidad, la prioridad de medición es el slippage real de entrada y salida, no el fee.
4. **La comparación 4.883,88 vs 661,44 no es limpia.** El manual usa `signal_price`, el original `next_open`; además, 72 trades frente a 38. La matriz dice que el manual es más robusto **condicionado a su ledger**, no que su edge sea causalmente mayor.

## 9. Verificación

Comprobaciones ejecutadas:

- Identidad base manual: neto 4.883,88 y DD 1.330,82, ambos exactos.
- Identidad base original: neto 661,44 y DD 1.967,82, ambos exactos.
- 45 celdas por ledger, sin duplicados ni huecos en la rejilla.
- Recálculo independiente de fee, slip, MOC, neto, DD, PF, win rate y expectancy.
- CSV con 90 filas de datos; contraste JSON/CSV.
- `checks` del JSON: manual_base_net=True, manual_base_dd=True, original_base_net=True, original_base_dd=True, manual_cells=True, original_cells=True.
- Parseo JSON, compilación de los scripts y hashes en `SHA256SUMS`.

Comandos:

```bash
python reports/cost_sensitivity_matrix_20261130/build_cost_sensitivity_matrix_20261130.py
python reports/cost_sensitivity_matrix_20261130/verify_cost_sensitivity_matrix_20261130.py
python reports/cost_sensitivity_matrix_20261130/render_cost_sensitivity_report_20261130.py
```

El verificador no ejecuta estrategia ni accede al 8765; solo lee los ledgers y los artefactos.

## 10. Limitaciones

- **No es un reprecio exacto de slippage.** El motor es path-dependent; un cambio de slip puede cambiar entrada, stop, target, R y qty. La matriz mantiene el camino y suma el coste incremental.
- **MOC es hipotético.** El motor actual no aplica slippage en el cierre de sesión; el eje MOC es una capa de escenario, no una función existente.
- **No hay fills parciales** en estos ledgers; si se activan, la comisión debe contarse por fill y la matriz debe rehacerse.
- **Fill distinto entre ledgers.** `signal_price` y `next_open` no son comparables sin reejecutar el mismo motor y la misma muestra.
- **Muestra limitada.** 72 y 38 trades no permiten inferencia estadística ni garantía fuera de muestra.
- **El fee es un supuesto por lado.** Si el bróker cobra por round trip, por escala o con mínimos, hay que rehacer la rejilla.
- **No se ha verificado la config viva en esta tarea.** Los parámetros base proceden del snapshot de auditoría `audit_facts.json`, no de una consulta nueva al 8765.

## 11. Artefactos

- `reports/cost_sensitivity_matrix_20261130/cost_sensitivity_matrix_20261130.json` — matriz canónica y metadatos.
- `reports/cost_sensitivity_matrix_20261130/cost_sensitivity_matrix_20261130.csv` — 90 filas para análisis.
- `reports/cost_sensitivity_matrix_20261130/MATRIZ_COSTE_FILL_20261130.md` — este informe.
- `reports/cost_sensitivity_matrix_20261130/build_cost_sensitivity_matrix_20261130.py` — constructor determinista.
- `reports/cost_sensitivity_matrix_20261130/render_cost_sensitivity_report_20261130.py` — render del informe.
- `reports/cost_sensitivity_matrix_20261130/verify_cost_sensitivity_matrix_20261130.py` — verificador independiente.
- `reports/cost_sensitivity_matrix_20261130/SHA256SUMS` — hashes de los artefactos.

**Conclusión:** con el ledger manual actual, el rango completo fee 0,62–1,10 / MOC 0–2 / slip 1–3 sigue siendo rentable y queda dentro del DD de 2.000. Con el ledger original, el neto también resiste, pero el DD solo resiste con slip 1 y fee ≤ 0,98. La matriz es una herramienta de robustez condicionada al ledger, no una prueba de que la estrategia manual sea superior.
