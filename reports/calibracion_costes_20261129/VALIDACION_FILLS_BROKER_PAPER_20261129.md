# Validación de fills contra bróker/paper — diseño pre-registrado

**Run:** `VALIDACION-FILLS-COST-1X2X-20261129`  
**Modelo:** `COST-1X2X-20261129` v1.2.0, congelado en `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json`  
**Estado:** `designed_not_executed` · `can_execute=false`  
**Fecha:** 2026-11-29

**Naturaleza:** diseño y pre-registro. No se ha ejecutado la validación, no se ha enviado ninguna orden a bróker/paper, no se ha abierto la DB del 8765, no se ha consultado su HTTP y no se ha modificado su configuración. Este documento no autoriza live.

## 0. Pregunta y decisión

**Pregunta:** ¿la especificación de ejecución congelada `next_open` + qty fija + MOC 1/2 reproduce, contra un bróker/paper, la clasificación fill/no-fill y los precios de la muestra fija de 72 señales: **63 ejecutables** y **9 no-fills**?

**Decisión que habilita:** solo un `PASS` de este protocolo permite afirmar que el adaptador de ejecución reproduce el modelo en paper. No valida la estrategia, no valida rentabilidad y no autoriza live.

**No es:** un backtest nuevo, una búsqueda de parámetros, una validación de edge, una medición de P&L forward ni una autorización para cambiar el 8765.

## 1. Muestra fija

La muestra es la del audit de fills del 8765, no una muestra nueva:

| Elemento | Valor |
|---|---:|
| Señales publicadas | 72 |
| Ejecutables | **63** |
| No-fills | **9** |
| `fillable_at_fill_bar` | 49 |
| `fillable_later` | 14 |
| `never_fillable_before_exit` | 9 |
| Ejecutables con slip exacto +1 tick | 54/63 |
| Ejecutables con slip no-1 | 9/63 |
| No-fills con slip exacto +1 tick | 8/9 |
| No-fills con redondeo | 1/9 |
| Fill rate esperado | **87,5 %** (63/72) |
| No-fill rate esperado | **12,5 %** (9/72) |

**Fuente:** `reports/autoloop/fill_audit_8765_20261126.json`, SHA-256 `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0`.

### 1.1 Los 9 no-fills esperados

Estos IDs son la lista exacta; no se sustituyen, no se imputan y no se convierten en trades:

1. `2025-01-24-short-1737731700`
2. `2025-02-13-long-1739459700`
3. `2025-06-24-long-1750775400`
4. `2025-08-14-long-1755181800`
5. `2025-08-26-long-1756217700`
6. `2025-11-11-short-1762874100`
7. `2026-04-16-long-1776351600`
8. `2026-05-14-long-1778769000`
9. `2026-05-26-long-1779804000`

Cualquier otro ID en `no_fill` o cualquiera de estos con `is_fill=true` es una desviación de clasificación.

### 1.2 Muestra primaria y réplicas

- **Primaria:** brazo L/manual, 72 señales, 63 ejecutables, 9 no-fills. Es la única muestra del gate 63/9.
- **Réplicas de consistencia:** C (38 señales), R (68) y T (72) usando el mismo protocolo y el mismo modelo. No sustituyen la muestra primaria ni cambian el gate 63/9.
- **T:** la validación exige `qty_1x=qty_2x=2` en `2025-09-03-long-1756909800`. El ledger histórico tiene 2→1; esa es una no conformidad histórica, no la regla de la validación.

## 2. Modelo congelado que se valida

| Parámetro | 1× | 2× |
|---|---:|---:|
| `commission_side_usd` | 0,62 | 1,24 |
| `entry_slip_ticks` | 1 | 2 |
| `stop_slip_ticks` | 1 | 2 |
| `tp_slip_ticks` | 1 | 2 |
| `moc_slip_ticks` | 1 | 2 |
| `qty` | `qty_1x` | `qty_1x` |
| `cap_ticks` | 2 / 4 | 2 / 4 |
| `fill_model` | `next_open` | `next_open` |

**Regla de qty:** la cantidad se fija una vez desde el plan de riesgo de la señal/1× y se reutiliza exactamente en 2×. El 2× no re-dimensiona por el fill ni por la distancia al stop.

**Fees:** las actuales del ledger, sin exchange/clearing/regulatoria añadida. Si el bróker/paper cobra esos conceptos, se registran como línea separada y no se mezclan con la comisión del modelo.

**MOC:** 1 tick en 1× y 2 ticks en 2×. El legacy 0 solo se usa para reproducir el ledger histórico, no para esta validación.

**Fórmulas:**

```text
entry  = round_to_tick(open + dir * entry_slip_ticks * tick)
stop   = long: min(open, stop) - stop_slip; short: max(open, stop) + stop_slip
tp     = limit: long max(open, target); short min(open, target); si no gapea, target - dir*tp_slip
moc    = close - dir * moc_slip_ticks * tick
qty    = qty_1x; qty_2x = qty_1x
fees   = commission_side_usd * 2 * qty
net    = gross - fees
```

## 3. Modos de validación

### 3.1 Paper replay — primario

Replay determinista de las 72 señales históricas sobre las mismas barras y el mismo calendario, con un adaptador de paper broker separado del 8765.

- No usa la DB viva, ni el HTTP del 8765, ni `data/config.json`.
- No usa `signal_price` como fill; `signal_price` solo puede aparecer como contrafactual de atribución.
- Un `signal_id` produce una orden; no hay rearme, no hay fills parciales y no hay órdenes sintéticas.
- La salida es un ledger fill/no-fill con una fila por `signal_id` y `cost_regime`.

Este modo es el que puede reproducir el 63/9 histórico. Un paper broker que no pueda reproducir las barras/timestamps del audit no es válido para el gate 63/9.

### 3.2 Broker demo/paper prospectivo — secundario

Órdenes enviadas a un bróker demo/paper con reloj de mercado real.

- No puede reproducir el pasado: las 72 señales son históricas.
- Por tanto, **no forma parte del gate 63/9**; su muestra es prospective y debe pre-registrarse por separado.
- Su función es validar el adaptador, la latencia, los estados de orden, las comisiones reales del bróker y la reconciliación de statements.
- No se mezclan sus fills con el paper replay ni se presenta su resultado como validación del 63/9.

## 4. Manifiesto de entrada

Antes de ejecutar debe existir un `manifest.json` inmutable con 72 filas y estos campos por señal:

```text
signal_id, session, direction, ref_price, stop, target,
qty_1x, qty_2x, expected_is_fill, expected_group,
expected_fill_price_1x, expected_fill_price_2x,
expected_exit_reason, expected_exit_price_1x, expected_exit_price_2x,
expected_fees_1x, expected_fees_2x,
expected_net_1x, expected_net_2x,
expected_no_fill_reason
```

Reglas del manifiesto:

- `qty_2x = qty_1x` en las 72 filas.
- `expected_is_fill=true` en 63; `false` en 9.
- Los 9 IDs de no-fill son exactamente los de §1.1.
- `expected_no_fill_reason` solo puede ser `never_fillable_before_exit` para los 9.
- El manifiesto se hashea y se registra en el lock de ejecución; no se edita después de la primera orden.
- El manifiesto se construye desde el audit y el ledger congelados, no desde la config viva.

## 5. Salida y reconciliación

### 5.1 Ledger de validación

Una fila por `signal_id`, `mode`, `cost_regime`, con:

```text
run_id, mode, cost_regime, signal_id, session, direction,
order_id, order_type, submit_ts, ack_ts, fill_ts,
requested_qty, filled_qty, qty_1x, qty_2x,
model_fill_price, actual_fill_price, fill_error_ticks,
is_fill, no_fill_reason, model_exit_reason,
model_exit_price, actual_exit_price, exit_error_ticks,
commission_side, fees, gross_pnl, net_pnl,
raw_request_sha256, raw_response_sha256
```

`no_fill` lleva `net_pnl=0` y no se imputa. Un no-fill no se reemplaza por el siguiente open.

### 5.2 Reconciliación obligatoria

- Cada `signal_id` tiene exactamente una orden y un estado final.
- Cada fill del bróker/paper se empareja con una fila; 0 huérfanos, 0 duplicados.
- `filled_qty == requested_qty`; los parciales son una desviación, no un fill válido.
- `fees` del statement == `commission_side * 2 * filled_qty` ± 0,01 USD.
- La comisión del bróker se separa de exchange/regulatoria; si no se puede separar, el run es `INCONCLUSO`.
- Los 9 no-fills no aparecen como fills en el statement.

## 6. Gates

### V0 — Integridad

- 72 IDs exactos; 63 ejecutables; 9 no-fills; hashes del manifiesto, audit y lock coinciden.
- Modelo `COST-1X2X-20261129` v1.2.0; lock y sidecar SHA-256 verificados.
- `http_8765=false`, `db_8765_opened=false`, `config_writes=false`, `h1_used=false`, `window_742_used=false`.
- Ningún output de eficacia existe antes de empezar.

### V1 — Clasificación fill/no-fill

- **63/63** ejecutables con `is_fill=true`.
- **9/9** no-fills con `is_fill=false` y el `no_fill_reason` esperado.
- **0** fills inesperados y **0** no-fills inesperados.
- `fill_rate = 63/72 = 87,5 %`; `no_fill_rate = 12,5 %`.

Un solo fallo de clasificación invalida el run; no se compensa con precio ni P&L.

### V2 — Qty

- **72/72** con `qty_2x == qty_1x`.
- T `2025-09-03-long-1756909800`: **2/2**, no 2/1.
- Cualquier re-dimensionamiento por fill/stop 2× es `FAIL`.

### V3 — Fees

- **72/72** con `fees = commission_side * 2 * qty` ± 0,01 USD.
- 1× del brazo L: **262,88 USD**; 2×: **525,76 USD** (referencia histórica del mismo ledger).
- Si el bróker añade exchange/regulatoria, se reporta aparte; no se cambia la comisión congelada.

### V4 — Precio de fill y salida

Para cada fill, en ticks:

```text
entrada: adverse = dir * (actual_fill - model_fill) / tick
salida:  adverse = dir * (model_exit - actual_exit) / tick
```

`adverse > 0` significa peor que el modelo; `adverse < 0` significa mejor.

Gates, sobre todos los fills y por pierna con `n >= 10`:

- mediana de `abs(adverse)` **≤ 1,0 tick**;
- p95 de `abs(adverse)` **≤ 2,0 ticks**;
- máximo de `abs(adverse)` **≤ 4,0 ticks**;
- `abs(media(adverse))` **≤ 0,5 ticks** (sin sesgo sistemático);
- **0** fills con `abs(adverse) > 4,0`.

Se reportan por separado entrada, stop, TP y MOC. Un buen agregado no compensa una pierna mala.

### V5 — MOC

- Cada `session_close` usa `moc_slip_ticks=1` en 1× y `2` en 2×.
- Se valida el precio MOC contra el modelo; no se acepta el legacy 0.
- Para L 1×, referencia: 10 salidas / 16 contratos / 8,00 USD; 2×: 16,00 USD.
- Cualquier MOC faltante, duplicado o ejecutado a `close` sin slip es `FAIL`.

### V6 — 2×

- Misma muestra, mismas señales, mismo `qty_2x=qty_1x`.
- Fees 2× = 2 × fees 1×; slippage 2 ticks en entrada, stop, TP y MOC.
- `net_2x <= net_1x` en cada señal, salvo una mejora explicada por precio; el agregado no puede mejorar por qty.
- El T histórico 216/215 no se usa para justificar un 2× con qty distinta.

### V7 — Reconciliación

- 100 % de órdenes emparejadas; 0 huérfanas, 0 duplicadas, 0 fills parciales.
- 100 % de comisiones reconciliadas con el statement.
- 100 % de los 9 no-fills sin P&L imputado.
- `reconciliation.json` con totales por brazo, pierna y régimen.

### V8 — Reproducibilidad

- Repetir el paper replay de **8 de 72 señales** (10 %) dos veces.
- Mismos `is_fill`, precios, qty, fees y `no_fill_reason`.
- Hash de ambos ledgers idéntico; cualquier diferencia es `FAIL`.

### V9 — One-shot

- Una sola ejecución de la validación.
- Sin cambio de muestra, umbral, coste, qty, MOC o adaptador después de la primera orden.
- Sin análisis intermedio de P&L para decidir continuación.
- Un fallo técnico antes de producir ledger permite **un** retry documentado; después se para.

## 7. Decisión

| Resultado | Condición |
|---|---|
| `PASS` | V0–V9 verdes; 63/63 fills, 9/9 no-fills, qty 72/72, fees y reconciliación exactas, precios dentro de gates |
| `FAIL` | V0–V3 o V5–V7 fallan con evidencia clara; no se rescata cambiando el modelo |
| `INCONCLUSO` | falta dato, adaptador, statement o lock; no se amplía la muestra ni se imputa |
| `ANULA` | se toca el 8765, H1/742, config/DB, se cambia el lock o se reutiliza una muestra |

`PASS` no autoriza live. Solo acredita que el adaptador paper reproduce el modelo congelado en esta muestra.

## 8. Paradas

- El 8765 se consulta, reinicia, escribe o cambia de config.
- Se lee H1 o la ventana 742.
- El manifiesto no tiene 72 IDs, 63/9 o los 9 IDs exactos.
- Aparece un fill inesperado, un no-fill inesperado, un parcial o un duplicado.
- `qty_2x != qty_1x` en cualquier señal.
- El bróker/paper no puede separar comisión de exchange/regulatoria.
- El lock, el sidecar o el hash del manifiesto no coinciden.
- Se supera el máximo de 4 ticks en un fill o falla la reproducibilidad.

## 9. Artefactos previstos, no creados

Directorio de salida: `reports/calibracion_costes_20261129/validation_fills_20261129/`.

```text
manifest.json
orders.jsonl
fills.jsonl
reconciliation.json
validation_result.json
run.log
hashes.sha256
```

En este acto **no existe ninguno de esos outputs**; solo existe este diseño. La ejecución requiere un lock de ejecución nuevo y autorización separada.

## 10. Restricciones de este acto

- No se ejecutó la validación.
- No se enviaron órdenes a bróker/paper.
- No se consultó el 8765 por HTTP.
- No se abrió la DB del 8765.
- No se escribió config, DB, feed ni perfil.
- No se leyó H1 ni se usó la ventana 742.
- No se ejecutó forward/replay/backtest/paper.
- No hay commit.

## 11. Relación con el lock

El lock `COST-1X2X-20261129.lock.json` registra el SHA-256 de este diseño. El SHA-256 del propio lock se escribe en `COST-1X2X-20261129.lock.sha256`. Cualquier cambio posterior de este documento invalida el lock y exige una versión nueva; no se edita silenciosamente.
