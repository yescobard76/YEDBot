# Pre-registro — ¿hora o volatilidad? MNQ, baseline 297

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de calcular las cuatro medidas y antes de mirar cualquier corte por volatilidad.  
**Estudio previo:** MNQ baseline con 1R = 400 USD, 297 operaciones; `var/mes_micro/trades_MNQ.csv`, sha256 `996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv`, sha256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.  
**Config base:** `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`; TP2.0.

## 0. Regla de pre-registro

El filtro de hora (b) 13:00–15:00 no se re-elige. El umbral de la variante continua se congela en la **mediana de la volatilidad de la hora anterior de las 297 operaciones**, antes de calcular el resultado de la variante. No hay otras rejillas, no hay búsqueda del mejor punto y no se abre 2026-07 ni ningún dato nuevo. Esta es **la única prueba nueva** de esta familia; cuenta como intento 1 de la familia “volatilidad previa”.

## 1. Universo y outcomes

- Universo: las **297 operaciones del baseline MNQ** del estudio de 1R = 400, 2023-01-10 → 2026-06-30.
- Outcome: `net` en USD del CSV; `R = net / risk_amount`; neto USD y neto R.
- Filtro de hora congelado: `signal_hour ∈ {13, 14, 15}`; no se redefine.
- No se usan operaciones descartadas.
- No se recalcula el motor ni se cambia el sizing. Las operaciones ya existen; este estudio solo mide features pre-entrada y agrupa.

## 2. Las cuatro medidas, solo con datos anteriores a la entrada

Todo se calcula con barras MNQ de 1 minuto del CSV. Para una operación con `entry_ts`, se usan **solo barras con `ts < entry_ts`**. Ninguna barra de la entrada o posterior entra en una medida. El CSV trae columna `volume`; se usa tal cual, sin sintetizar.

### 2.1. Ancho del opening range / ATR diario

- `OR_width`: máximo `high` menos mínimo `low` de las barras de la sesión con hora ET en `[09:00, 10:00)`. Es el opening range del perfil.
- `ATR14_d`: media del true range de las **14 sesiones completas anteriores** a la sesión de entrada. `TR = max(high − low, |high − close_previo|, |low − close_previo|)` usando el high/low/close diario de MNQ (barras de la sesión) y el close de la sesión anterior. No incluye la sesión de entrada.
- `or_atr = OR_width / ATR14_d`.
- Si faltan las 14 sesiones previas o el ATR es 0, `or_atr = null`; no se imputa. No se usa ATR intradía del día de entrada para evitar look-ahead y para que la medida sea “ancho relativo al rango diario reciente”.

### 2.2. Rango realizado de la hora anterior

- Ventana: barras con `entry_ts − 3600 <= ts <= entry_ts − 60`; en la práctica, las 60 barras de 1 minuto que terminan en la vela anterior a la entrada.
- `prev_range = max(high) − min(low)` en puntos.
- Si hay menos de 30 barras en la ventana, `prev_range = null`. Para entradas a las 10:xx el CSV suele empezar a las 09:30, así que la ventana puede tener 30–59 barras; se usa lo disponible, nunca la barra de entrada.

### 2.3. Volatilidad de los últimos 60 minutos

- Sobre las mismas barras de la ventana anterior: retornos simples de cierre a cierre, `r_t = close_t / close_{t−1} − 1`, en el orden temporal.
- `vol_60m = desviación estándar poblacional (ddof=0) de esos retornos × 100`, en % por minuto.
- Se necesitan al menos 30 barras (29 retornos); si no, `vol_60m = null`.
- No se anualiza. La unidad es % por minuto y se reporta con 4 decimales.

### 2.4. Volumen relativo de la hora anterior contra su media de 20 días

- Hora de reloj anterior a la entrada: si la entrada es a las `HH:mm`, la ventana es `[HH−1:00, HH:00)` de la misma sesión. Ejemplo: entrada 13:23 → 12:00–13:00.
- `vol_hora_actual = suma de volume` de las barras de esa ventana en la sesión actual, anteriores a la entrada.
- `vol_media_20d = media de la suma de volume de la misma ventana de reloj` en las **20 sesiones completas anteriores**. Se exigen exactamente 20 sesiones previas con ventana; si faltan, `vol_rel = null`. No se incluye la sesión actual en la media.
- `vol_rel = vol_hora_actual / vol_media_20d`.
- Si la media es 0 o falta, `vol_rel = null`; no se imputa.
- No se usa volumen posterior a la entrada.

## 3. Descripción, sin decidir

- Por hora de entrada (10, 11, 12, 13, 14, 15) y por grupo **10:00–12:59 vs 13:00–15:59**: número de operaciones, ganadoras, perdedoras, y **mediana** de `or_atr`, `prev_range`, `vol_60m` y `vol_rel`.
- Por ganadoras (`net > 0`) y perdedoras (`net <= 0`): número y **mediana** de las cuatro medidas. Sin test formal; solo conteos y medianas.
- Se reporta `n` disponible de cada medida; los `null` no se imputan.

## 4. Contraste central: hora controlando por volatilidad

- Se ordenan las 297 operaciones por `vol_60m` ascendente; desempate por `signal_id` ascendente. Se parten en **tres tramos de igual número** (99/99/99): bajo, medio, alto. Si alguna operación tiene `vol_60m = null`, se excluye del contraste y se reporta el `n` usado; no se imputa.
- Para cada tramo: operaciones, ganadoras, PF neto R, PF neto USD, neto USD, neto R, R medio, mediana de `vol_60m`.
- Dentro de cada tramo: se compara **13:00–15:00** contra **10:00–12:59** (el resto del baseline). Se reportan operaciones, PF neto R, PF neto USD, neto R y R medio de cada lado.
- Regla de lectura, congelada: **la hora sobrevive al control solo si en los tres tramos** el PF neto R de 13–15 es mayor que el de 10–12 **y** el R medio de 13–15 es mayor que el de 10–12. Si falla en uno o más tramos, se concluye que **la hora se apaga al controlar por volatilidad** y no se le atribuye un efecto propio. No se cambia la regla después de ver los tramos.
- No se usan p-valores ni se elige el tramo que conviene. Si un lado tiene 0 pérdidas o 0 ganancias, el PF se muestra como `n/d` y no cuenta como “mayor”.

## 5. Única prueba nueva: variante continua por volatilidad

- **Umbral congelado:** mediana de `vol_60m` de las 297 operaciones, calculada una vez. La variante toma **solo operaciones con `vol_60m > mediana`** (estrictamente mayor). No se prueban otros cortes, ni cuartiles, ni “alta volatilidad” alternativa.
- Si hay empate exacto en la mediana, las operaciones iguales a la mediana **no** entran; se reporta el conteo final. No se ajusta el umbral para llegar a 138,75.
- Métricas de la variante: operaciones, ganadoras, PF neto en R, PF neto en USD, neto USD, neto R, DD máxima en R y R medio. Se compara con:
  - baseline MNQ 297;
  - filtro de hora (b) 13:00–15:00 (69 operaciones en el estudio previo).
- La variante **merece seguir** solo si cumple las tres condiciones: `PF neto R > 0,9693` (baseline), `PF neto R > 1,3816` (filtro de hora) y `neto R > 0`. Si no, el filtro de hora se queda como único hallazgo y **sin aprobar**; no se prueba otra variante en esta familia.
- Esta prueba cuenta como **intento 1 de la familia nueva**. No hay una segunda prueba en este documento.

## 6. Tabla final

De la variante continua, todas las operaciones:

- ganadoras primero (`net > 0`) y perdedoras después (`net <= 0`);
- dentro de cada bloque, por hora de entrada y luego por `entry_ts`;
- hora de entrada y hora de salida, duración en minutos;
- contratos (`qty`);
- PnL bruto en USD y en R (`gross / risk_amount`);
- slippage y costos en USD;
- neto en USD y en R;
- la tabla incluye una fila por operación, no agregados por hora.

## 7. Verificación e integridad

- Script `var/hora_vs_volatilidad/hora_vs_volatilidad.py`; salidas `features.csv`, `resultados.json`, `trades_variante.csv`, `bars_features.csv`, `sanity.json`.
- Verificador independiente `var/hora_vs_volatilidad/verify_hora_vs_volatilidad.py`: recalcula ventanas, OR, ATR, retornos, volumen, medianas, terciles, variante, PF, DD y tabla; no importa el medidor.
- Tests en `tests/test_hora_vs_volatilidad_20261213.py`; comando y resultado en el informe.
- SHA256 de pre-registro, datos, config, trades, scripts, tests, salidas e informe.
- Sin commits, sin LIVE, sin tocar config, motor, DB ni 8765. No se abre 2026-07 ni OOS. El estudio solo lee CSV y el CSV de trades; no escribe fuera de `var/hora_vs_volatilidad/` y `reports/backtest/HORA_VS_VOLATILIDAD_20261213.md`.

## 8. Límites

- Las medidas son de 1 minuto y no modelan el libro ni el volumen real de futuros; el volumen del CSV es el disponible.
- `ATR14_d` usa sesiones previas, no el ATR intradía del día; es una decisión pre-registrada para no usar datos del día.
- La muestra es MNQ solamente; no se generaliza a NQ, MES ni a otros perfiles.
- La variante se prueba una vez; no se busca el mejor corte.
- El filtro de hora se aplica al mismo periodo en que se eligió; no es OOS.
- Backtest retrospectivo; no es forward ni LIVE.
