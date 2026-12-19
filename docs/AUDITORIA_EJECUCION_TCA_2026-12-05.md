# Auditoría de ejecución / TCA — diseño read-only

**Fecha:** 2026-12-05  
**Estado:** `designed_not_executed`. No se envía ninguna orden, no se cambia ninguna config, no se consulta ni toca el 8765, no se abre H1, no se ejecuta forward ni replay.  
**Objetivo:** medir fills, slippage y latencia de R33/R34/R30 frente al supuesto `next_open`, sin depender de Órdenes reales y sin modificar la config viva.

---

## 1. Preguntas

1. **Fill:** ¿qué fracción de señales se ejecuta, por brazo, modelo y régimen? ¿Los no-fills son de liquidez, de precio o de datos?
2. **Slippage:** ¿cuánto se paga respecto a `ref`, al mid de llegada y al `next_open` del motor? ¿Es estable o se concentra en apertura/cierre?
3. **Latencia:** ¿cuánto tarda señal→orden, orden→ack, ack→fill y señal→fill? ¿La latencia explica el slippage?
4. **Selección adversa:** ¿los no-fills habrían ganado? ¿El modelo deja fuera ganadores?
5. **Implementación:** ¿el neto ejecutable difiere del `next_open` por precio, por salida o por selección?

No es una pregunta de alpha ni de promoción: es un diagnóstico de ejecución.

---

## 2. Restricciones

- **No órdenes:** ni live, ni paper con broker real, ni sandbox conectado a producción.
- **No 8765:** no HTTP, no DB, no proceso, no config, no reinicio.
- **No H1:** la ventana de auditoría es el forward posterior a 2026-12-07 o una muestra histórica ya usada, nunca H1.
- **No cambio de config:** la auditoría corre en perfiles separados e inmutables; el 8765 no se edita.
- **No look-ahead:** cada fila usa solo datos ≤ su timestamp de decisión.
- **No elección de modelo con la misma muestra:** si el TCA sugiere cambiar de modelo, exige pre-registro y muestra nueva.

---

## 3. Dos niveles

### Nivel A — TCA de replay (sin órdenes)

Sobre la captura forward de barras/tick y el ledger de señales ya existentes:

- reconstruye el precio ejecutable en `entry_ts` (open, mid, high/low, VWAP si hay volumen);
- calcula slippage teórico vs `ref`, `arrival_mid` y `next_open`;
- clasifica fills/no-fills con la ventana `trigger_ts..exit_ts+60`;
- mide markouts a 1/5/15 min;
- **no mide latencia real** (solo la modelada).

Ventaja: cero riesgo, cero órdenes, reproducible con el CSV y su hash. Límite: no hay cola, parciales ni ack del bróker.

### Nivel B — TCA de paper broker (requiere autorización)

Perfil separado, `mode=paper`, broker sandbox, **sin tocar el 8765**:

- registra `ts_signal`, `ts_order`, `ts_ack`, `ts_fill` del adaptador;
- mide latencia real de Extremo a extremo y rechazos/parciales;
- compara el fill paper con el `next_open` del mismo `signal_id`;
- no se usa para promoción ni para elegir modelo en la misma muestra.

Sin autorización explícita, el nivel B **no se ejecuta**; este documento solo lo diseña.

---

## 4. Ledger TCA

Una fila por `(run_id, arm, model, signal_id, cost_regime)`:

| Campo | Tipo | Uso |
|---|---|---|
| `schema_version` | string | `tca-v1` |
| `run_id`, `arm`, `model`, `cost_regime` | string | identidad |
| `signal_id`, `session`, `direction`, `qty` | string/date/int | pareo |
| `ref_price`, `stop`, `target` | float | niveles |
| `ts_signal`, `ts_order`, `ts_ack`, `ts_fill` | int (ms) | latencia |
| `decision_price`, `arrival_mid`, `next_open_price` | float | referencias |
| `fill_price`, `fill_ticks_vs_ref`, `fill_ticks_vs_arrival`, `fill_ticks_vs_next_open` | float | slippage |
| `latency_signal_order_ms`, `latency_order_ack_ms`, `latency_ack_fill_ms`, `latency_total_ms` | int | latencia |
| `is_fill`, `no_fill_reason`, `partial_qty`, `reject_reason` | bool/enum/int/string | fill |
| `fees`, `gross_pnl`, `net_pnl`, `exit_ts`, `exit_price`, `exit_reason` | float/int | economía |
| `markout_1m`, `markout_5m`, `markout_15m` | float | selección |
| `counterfactual_next_open_net`, `foregone_next_open_net` | float | contraste |
| `data_quality`, `source_hash` | enum/string | integridad |

**Reglas:** no-fill = `net_pnl 0`; no se imputa; una señal, una orden; sin rearme; el contrafactual se reporta aparte; `source_hash` obligatorio.

---

## 5. Métricas

| Métrica | Fórmula / definición |
|---|---|
| `fill_rate` | fills / señales, con IC Wilson 95 % |
| `slippage_ref` | `dir·(fill − ref) / tick`, media/mediana/p95 |
| `slippage_arrival` | `dir·(fill − arrival_mid) / tick` |
| `slippage_next_open` | `dir·(fill − next_open) / tick` |
| `latency_total` | `ts_fill − ts_signal`, p50/p95/p99 |
| `reject_rate` | rechazos / órdenes |
| `partial_rate` | fills parciales / fills |
| `foregone_next_open_net` | suma del contrafactual de no-fills |
| `no_fill_winner_share` | % de no-fills con contrafactual > 0 |
| `implementation_shortfall` | `dir·(fill − decision_price)·qty·point_value + fees` |
| `markout_5m` | `dir·(mid_5m − fill) / tick` |

**Estratos pre-registrados:** dirección; tercio de ancho de OR; hora (apertura / medio / cierre); volatilidad del día (tercio de rango); proximidad a roll; modelo (`next_open`, pasivo, marketable, cap); régimen de coste (1×/2×). No se añaden estratos después de ver los datos.

**Potencia descriptiva:** con 742 sesiones y ~148 fills por brazo, un fill rate de 90 % tiene IC95 de ~±5 pp; con SD de slippage ~1,5 ticks, el IC95 de la media es ~±0,24 ticks y se detecta una diferencia de ~0,35 ticks. Con 5.002 sesiones (~995 fills) el IC baja a ~±0,09 ticks. Es suficiente para describir, no para promocionar.

---

## 6. Comparación y lectura

- Cada modelo se compara contra `next_open` con el mismo `signal_id`, no contra `signal_price`.
- Descomposición: `Δnet = price_effect + exit_effect + selection_effect` (ver `MODELO_EJECUCION_V2_20261128.md` §6). Si la identidad no cuadra al céntimo, `ANULA`.
- **Fill rate < 80 %** es diagnóstico de precio, no gate de rentabilidad.
- `foregone_next_open_net > 0` y `no_fill_winner_share > 50 %` → `SELECTION_ADVERSE`; no se usa como mejora sin explicarlo.
- `cap_binding_rate > 20 %` → cap demasiado estrecho para ese régimen; se reporta, no se ensancha tras ver el resultado.
- No se elige modelo por neto; cualquier cambio exige pre-registro y muestra nueva.

---

## 7. Fase 0

1. Implementar el tap de timestamps (`ts_signal/order/ack/fill`) en un adaptador paper aislado.
2. Emitir el ledger TCA con `source_hash` y `signal_id`.
3. Fixture sintético con fill, no-fill, parcial, rechazo y gap.
4. Verificar que el perfil de auditoría no comparte config, DB ni proceso con el 8765.
5. Congelar el CSV/tick de la ventana y su hash antes de la primera fila.
6. Assert de identidad y de reconciliación 100 %.
7. Informe único con IC y estratos; sin análisis múltiple.

Sin fase 0 y autorización, `can_execute=false`.

---

## 8. Integridad

- **8765:** no consultado, no reiniciado, no modificado.
- **Órdenes:** ninguna, ni live ni paper.
- **Config:** sin cambios; hash de referencia `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **Datos:** solo lectura; raw `1cc455e9…af8a`; ajustada `1c80da8b…3e5f`.
- **H1:** no abierto.
- **Lock:** este documento es diseño; no crea lock ni perfil.

**Veredicto:** auditoría **diseñada y no ejecutada**. El nivel A puede correr sin órdenes cuando exista captura forward; el nivel B requiere autorización explícita y un adaptador paper aislado. Ninguno toca el 8765.
