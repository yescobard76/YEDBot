# Pre-registro — entrada a mercado contra límite en la ruptura (MNQ)

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de medir. Un solo test, sin rejilla.  
**Instrumento:** MNQ. **Periodo:** 2023-01-10 → 2026-06-30.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv`, sha256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`, serie `adjusted`, rolls excluidos.  
**Perfil base:** `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Referencia de 297 operaciones:** `var/mes_micro/trades_MNQ.csv`, sha256 `996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440`.

## 0. Aviso de definición, antes de cualquier número

La entrada viva del perfil 7061 **no es una entrada a mercado en la ruptura**: usa `entry_reference=or_retracement`, `or_retracement_pct=0.382`, `entry_trigger=touch`, recuperación y `fill_model=signal_price`. La referencia de 297 operaciones es esa entrada de retesteo, no una entrada en ORH/ORL.

Este test reconstruye, como pide el encargo, una pareja **A/B en el nivel de ruptura**:

- **A:** orden a mercado en la ruptura.
- **B:** orden límite en el nivel de ruptura, sin deslizamiento de entrada.

Por tanto, **A no es el P&L vivo y B no es una mejora del perfil vivo**. Es un test aislado de la forma de entrar en la ruptura. No se cambia el perfil, el motor, la configuración, la base, el 8765 ni el OOS. Si A/B no supera la puerta, se cierra la palanca; no se reutiliza para justificar live.

## 1. Señales

Se usa la misma estrategia ORB+SMT, el mismo Opening Range 09:00–10:00 ET, el mismo cierre de confirmación de 15m, el mismo buffer, la misma validez de setup, la misma ventana 09:00–15:45 y el mismo SMT. Solo se cambia, en memoria, `strategy.entry_reference` a `none` para obtener la señal directa de ruptura. No se guarda ni se modifica la config.

- Se evalúa cada sesión del periodo con las velas de 1m ya cerradas.
- Se toma **la primera señal directa válida de cada sesión**; las señales posteriores de la misma sesión no se usan. La referencia de 297 también tiene como máximo una operación por sesión.
- La señal directa se genera en `signal.ts` (primer minuto operable después del cierre de confirmación o de la confirmación SMT). El nivel de ruptura es `signal.breakout_level` (ORH para largo, ORL para corto).
- Se excluyen señales con `signal.ts` fuera de 09:00–15:45 ET, sin stop, con stop > 350 ticks o sin tamaño mínimo.
- No se usan señales de 2026-07 ni posteriores.

## 2. Brazo A — mercado en la ruptura

- Entrada en el **open de la primera vela de 1m con `ts >= signal.ts`**.
- Precio efectivo: `open + 0.25` para largo, `open − 0.25` para corto (1 tick de deslizamiento de entrada).
- No se llena en la vela de la señal (la vela de señal es la vela de confirmación, anterior a `signal.ts`).
- Stop y target absolutos: los de la señal directa. No se mueven.
- Cantidad: la que financia 1R = 400 USD con el stop efectivo del fill, sin tope de `max_contracts` (igual que la referencia de 297): `qty = floor(400 / (stop_ticks_fill × 0.50))`. Si `qty < 1`, la operación no existe y se cuenta como descarte por tamaño.
- Salida: stop, target o cierre de sesión 15:55 ET, con 1 tick de deslizamiento de salida. Si stop y target se tocan en la misma vela, stop primero. Gap de apertura más allá del stop o target: salida al open.

## 3. Brazo B — límite en el nivel de ruptura

- Orden límite en `L = breakout_level`: compra en ORH para largo, venta en ORL para corto.
- Primera vela elegible: la primera con `ts >= signal.ts`. **Nunca** la vela de confirmación ni ninguna anterior a `signal.ts`.
- Validez: hasta `breakout.confirm_ts + 210 minutos`, capado a las 15:55 ET. Si no hay toque, la orden se cancela y la operación **no existe**; se cuenta como no llenada.
- Llenado:
  - Largo: si `low <= L`, llena a `L`.
  - Corto: si `high >= L`, llena a `L`.
  - Si la vela abre atravesando el nivel, llena igualmente a `L` (sin mejora por gap). Es el supuesto conservador.
  - Sin deslizamiento de entrada.
- Regla de “no rebota antes”:
  - Si el target se toca **antes** que el límite, no hay llenado. Se deja de buscar.
  - Si en una misma vela se tocan límite y target, no se asume orden favorable: **no hay llenado**.
  - Si se llena y en la misma vela se toca el stop, la operación sale en el stop (pérdida). Si se llena y no se toca el stop, se gestiona desde la vela siguiente.
  - Si el precio toca el stop antes del límite, para un largo el stop está por debajo del límite: tendría que atravesar el límite, así que se considera llenado y stop en la misma vela. No se usa esta ambigüedad para inventar un no-llenado.
- Stop y target absolutos: los mismos de A. No se recalculan.
- Cantidad: la que financia 1R = 400 USD con el stop efectivo de B, con la misma fórmula. Si `qty < 1`, el límite se tocó pero no hay operación ejecutable; se cuenta aparte como “tocado sin tamaño”.
- Salida: misma regla que A, 1 tick de deslizamiento de salida.

## 4. Costes y R

- Tick 0,25 puntos; 0,50 USD por tick; 2,00 USD por punto.
- Comisión 0,94 USD por contrato y lado (all-in de la referencia de 297).
- A: 1 tick de entrada + 1 tick de salida. B: 0 ticks de entrada + 1 tick de salida.
- `gross = (raw_exit − raw_entry) × 2,00 × qty × signo`.
- `net = gross − slip_entrada − slip_salida − 1,88 × qty`.
- `risk = |entry_eff − stop| / 0,25 × 0,50 × qty`.
- `R = net / risk`.
- No se usan comisiones distintas entre brazos.

## 5. Muestra y métricas

- **Señales:** primera señal directa por sesión.
- **A:** todas las señales con tamaño; A siempre llena.
- **B:** señales con límite tocado y tamaño; las no tocadas no tienen P&L.
- **Tasa de llenado B:** ejecutadas / señales. Se reporta también la tasa de toque.
- **Señales perdidas:** señales sin llenado o sin tamaño en B. Se mide su P&L en A (oportunidad perdida), su PF y su neto; no se mezclan con el PF de B.
- **PF neto** en R y USD de A y B, sobre sus operaciones ejecutadas.
- **Neto** USD y R, **DD máxima en R**, **R medio**, **por año** 2023, 2024, 2025, 2026.
- **Comparación directa:** B contra A sobre la misma muestra completa. El neto total de B cuenta las no llenadas como cero; el de A cuenta todas.
- **Puerta:** B supera a A si su neto total es mayor; además debe superar PF neto R 1,335 para merecer seguir. No se aprueba por PF alto con muestra corta.

## 6. Cuenta del tick sobre las 297 referencias

Se calcula aparte, sin mezclarla con el PF:

- `ahorro_tick = 0,50 USD × suma(qty)` si las 297 llenaran.
- `ahorro_tick_con_tasa = ahorro_tick × tasa_llenado_B` (si se mantiene la qty media; se reporta también el cálculo exacto sobre la muestra A/B).
- `coste_no_llenadas = P&L de A en las señales que B no llena`.
- `delta_total = neto_B − neto_A`.
- Se reporta el tick con y sin no llenadas. No se usa el ahorro de tick para tapar el coste de las señales perdidas.

## 7. Verificación e integridad

- Verificador independiente en `var/entrada_limite/verify_entrada_limite.py`; no importa el medidor.
- Reconstruye señales, límites, fills, stops, targets, qty, costes, R, PF, neto, DD, tasas y tablas desde las barras y la config.
- Tests en `tests/test_entrada_limite_20261213.py`.
- SHA-256 del preregistro, datos, config, referencia, script, resultados y verificador en `var/entrada_limite/SHA256SUMS_ENTRADA_LIMITE.txt`.
- Sin commits, sin LIVE, sin tocar motor, config, base, 8765 ni OOS.
- Si el test falla, se cierra la palanca; no se prueban variantes de expiración, tolerancia, tick o dirección.

## 8. Límite de lectura

- Datos OHLC de 1m, no ticks: no se modela cola, prioridad, parciales ni el camino intrabar.
- La muestra directa no es la muestra viva de retesteo; los 297 sirven de referencia de coste y sizing, no como P&L de A.
- El test no reejecuta la cartera completa con límites diarios ni cooldown; es un estudio de entrada por señal, una por sesión, con la misma gestión de stop/target/sesión.
- Cualquier resultado por debajo de 1,335 se cierra. No se reabre la familia de filtros.
