# Modelo de ejecución v2 — condensado con mapa de trazabilidad

**Versión:** 1.1 (condensada) · **Fecha:** 2026-12-05 (spec original 2026-11-28)  
**Identificador:** `EXEC-V2-20261128` · **Lock:** `reports/autoloop/modelo_ejecucion_v2_20261128.lock.json` — sin cambios; sigue congelando la **v1.0** (`c5f71647…`)  
**Estado:** `specified_not_executed` — no ejecutado, `can_execute=false`.

> Reemplaza la prosa de la v1.0 (513 líneas) por ~140. **No cambia** modelos, umbrales, reglas de fill, ledger, costes, semilla ni hashes; la v1.0 queda en git. No ejecuta backtest, replay, forward ni paper; no consulta el 8765; no toca config, DB, `data/` ni H1; no autoriza promoción ni LIVE.

## 0. Respuesta corta

| Modelo | Orden | Precio | Momento | No-fill principal |
|---|---|---|---|---|
| `next_open` | mercado | open siguiente + 1 tick | primera vela ≥ `entry_ts` | dato / `invalid_gap` |
| `limit_passive` | límite pasivo | `ref` o mejor | TTL 60 min | no tocado / cierre |
| `limit_marketable` | límite IOC | `ref ± 2 ticks` | primera vela | no marketable |
| `market_cap` | mercado con cap | open + 1 tick | primera vela | slippage > cap |

`next_open` es el benchmark y el único ledger de potencia. `signal_price` **no es un modelo**: solo contrafactual. Cap primario 2 ticks; sensibilidad 4 (`max_slippage_ticks`). Una fila por `(signal_id, arm, model, cost_regime)`, fills y no-fills en la misma tabla.

## 1. Alcance

**Añade** límite marketable IOC, mercado con cap, re-simulación de salidas desde el fill, descomposición precio/salida/selección y ledger único de no-fills con motivo, contrafactual y markouts.  
**No cambia** el contraste primario del forward ni su N; brazos, config, sizing, feed ni calendario; `signal_price` sigue prohibido como modelo; no elige modelo por el mejor neto de la misma muestra; no ejecuta nada.  
Evidencia v1 (no es resultado v2): L 8/300 `next_open` 1.481,62 (72/72) vs pasivo 974,26 (62/72); C 5/200/150/12 `next_open` 661,44 (38/38) vs pasivo 1.584,72 (33/38). El límite no es bueno o malo en abstracto: depende del brazo.

## 2. Definiciones

**Señal:** entrada con `signal_id`, `session`, `direction`, `entry_ts`, `ref`, `stop`, `target`, `qty`. **`ref`:** nivel que la estrategia quería; idéntico en los cuatro modelos. **`entry_ts`:** cierre de la vela de trigger + 60 s; ningún modelo llena antes. **Primera vela:** primera barra ≥ `entry_ts`; si no existe antes del cierre, no hay fill. **Tick:** 0,25 puntos; `tick_value` 0,50 USD; `point_value` 2,00 USD. **Slippage adverso:** `fill = open + dir·ticks·tick`; `dir = +1` long, `−1` short. **Cap `C`:** long `ref + C·tick`, short `ref − C·tick`; dentro si `dir·(fill − cap) ≤ 0`. **Coste:** 1× = 0,62 USD/lado y 1 tick; 2× = 1,24/lado y 2 ticks; fees en el neto, el cap no se escala. **Serie:** una sola canónica para todos los modelos, hash en T0; prohibido mezclar ajustada y raw.

## 3. Modelos

**3.1 `next_open`.** `first = first_bar_at_or_after(entry_ts); fill = first.open + dir·1·tick`. Sin cap; llena si hay primera vela. Si el fill queda en/bajo el stop (long) o en/sobre el target (long): `invalid_gap`, no trade. No-fills esperados: 0 por liquidez.

**3.2 `limit_passive`.** Orden a `ref`; TTL `min(entry_ts+60 min, session_close)`; primer toque: `fill = min(open, ref)` long / `max(open, ref)` short; si el open cruzó, llena al open; si no toca: `not_touched | session_end`. Sin rearme ni persecución. No se cancela por tocar el stop antes del fill. Cota superior: no modela cola.

**3.3 `limit_marketable`.** `limit = ref + dir·C·tick`; si `dir·(first.open − limit) ≤ 0`, `fill = first.open`; si no, `ioc_not_marketable`. Solo open de la primera vela; no espera dentro de la vela; no suma slippage (el límite es el peor precio).

**3.4 `market_cap`.** `candidate = first.open + dir·1·tick`; si `dir·(candidate − cap) ≤ 0`, fill = candidate; si no, `slippage_cap_exceeded`. Sin reintento ni conversión a límite. Con el mismo cap y barras, `limit_marketable` domina débilmente a `market_cap`; se incluye para medir el coste de la certeza.

**Uso:** potencia `next_open`; precio `limit_passive`; ejecución acotada `limit_marketable`; coste del mercado `market_cap`; nunca `signal_price`.

## 4. Intrabar y salidas

1. Primero el fill; después la salida con el mismo motor y niveles.
2. Stop y target en la misma vela: **stop primero** (conservador).
3. Fill pasivo dentro de vela: timestamp de la vela y stop-first; aproximación de barra, no de tick.
4. Gap: fill fuera del corredor stop-target → `invalid_gap`, no trade.
5. Cierre de sesión: toda posición se cierra en `session_close_time`; sin overnight.
6. Sin parciales: `qty` se llena completa a un precio.
7. Sin latencia: los cuatro modelos comparten `entry_ts`; la latencia es una extensión futura, no una ventaja.

## 5. No-fills

| `no_fill_reason` | Modelos | Significado |
|---|---|---|
| `missing_bar` | todos | falta primera vela o vela de salida |
| `session_end` | pasivo | TTL llega al cierre sin tocar `ref` |
| `not_touched` | pasivo | TTL expira sin tocar `ref` |
| `ioc_not_marketable` | marketable | open fuera del límite IOC |
| `slippage_cap_exceeded` | market_cap | open + 1 tick supera el cap |
| `invalid_gap` | todos | fill en/bajo stop o en/sobre target |
| `data_integrity` | todos | barra incompleta, duplicada o fuera de calendario |
| `order_not_armed` | todos | falta `entry_ts`, señal duplicada o protocolo |

**Ledger:** `schema_version`, `run_id`, `arm`, `model`, `cost_regime`, `signal_id`, `session`, `direction`, `ref_price`, `stop`, `target`, `cap_ticks`, `order_type`, `order_price`, `order_ts`, `expiry_ts`, `first_bar_ts/open/high/low`, `fill_ts`, `fill_price`, `fill_ticks_vs_ref`, `price_improvement_ticks`, `qty`, `fees`, `gross_pnl`, `net_pnl`, `exit_ts`, `exit_price`, `exit_reason`, `is_fill`, `no_fill_reason`, `no_fill_detail`, `cap_binding`, `delay_sec`, `markout_1m/5m/15m`, `counterfactual_next_open_net`, `counterfactual_signal_price_net`, `counterfactual_winner`, `data_quality`, `source_hash`.

**Contabilidad:** no-fill = `net_pnl 0`, `is_fill=false`; no se imputa; `foregone_next_open_net` se reporta aparte; una señal, una orden; sin rearme; `counterfactual_signal_price_net` no decide fill rate ni modelo.

## 6. Comparación y descomposición

Pareo por `signal_id`: mismas señales, `entry_ts`, `ref`, stop, target, qty y calendario. Primario por señal para fills; por sesión (con 0) para neto/DD. Cada modelo se compara contra `next_open`, no contra `signal_price`. Métricas: `signals`, `fills`, `no_fills`, `fill_rate`, `net_realized`, `pf_realized`, `dd_realized` (capital 25.000), `foregone_next_open_net`, `no_fill_winner_share`, `cap_binding_rate`, `cap_binding_foregone_net`, `entry_slippage_ticks` (media/mediana/p95), `fill_delay_sec`, `markout_5m`, `effective_ops`. Definiciones: `fill_rate = fills/señales`; `net_realized = Σ net_pnl` de fills; `pf = bruto/|pérdida|`; `dd = peak-to-trough` de equity cerrada; `foregone = Σ contrafactual` de no-fills.

```text
Δnet_total(m) = net_realized(m) − net_realized(next_open) = price_effect + exit_effect + selection_effect
price_effect     = Σ dir·qty·(fill_next_open − fill_m)·point_value   (fills comunes, salidas fijas)
exit_effect      = Σ [(net_m_full − net_m_fixed) − (net_next_full − net_next_fixed)]
selection_effect = Σ_{no-fill m} (−net_next_full)                    (next_open llena todo salvo dato inválido)
```

Si la identidad no cuadra al céntimo: `ANULA` por integridad. Incertidumbre: bootstrap moving block 20 sesiones, 10.000 remuestreos, semilla **20261201**, percentil 2,5/97,5, pareado por sesión; p bilateral descriptivo, no gate. Fill rate con IC Wilson 95 %. No se recalcula N80.

## 7. Reglas de lectura

1. `next_open` es el benchmark; más neto con fill rate bajo o `foregone` grande no es mejor.
2. **Fill rate < 80 %:** diagnóstico de precio, no candidato de despliegue. Umbral de lectura de ejecución, **no** gate de rentabilidad del forward (v1.1 usa conciliación, no 90 %).
3. `cap_binding_rate > 20 %`: cap demasiado estrecho para ese régimen; se reporta, no se ensancha tras ver el resultado.
4. `foregone_next_open_net > 0` y `no_fill_winner_share > 50 %`: `SELECTION_ADVERSE`; no se usa como mejora sin explicarlo.
5. La tabla de decisión usa neto, DD, fill rate, foregone y cap binding; el neto solo es incomparable.
6. `market_cap` no se declara superior a `limit_marketable` con el mismo cap y barras; si aparece mejor, revisar latencia/cola/datos.
7. No se elige modelo en la misma muestra; cualquier elección exige pre-registro y muestra nueva.
8. `signal_price` no es una opción.

## 8. Fase 0 (no iniciada)

1. Parametrizar `fill_model` con los cuatro modelos. 2. Añadir `cap_ticks`, `ttl_seconds`, `ioc` y regla de gap. 3. Emitir el ledger de §5. 4. Re-simular salidas desde el fill y conservar el reprecio fijo. 5. Implementar la descomposición y su assert. 6. Fixture sintético por cada `no_fill_reason`. 7. Verificar feed, calendario y hash únicos. `can_execute=false` hasta que exista fase 0 y autorización explícita.

## 9. Integridad y hashes

Hashes de referencia; no re-verificados en este acto (8765 no consultado).

| Elemento | Valor |
|---|---|
| Config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| DB 8765 | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| Raw | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Ajustada | `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |

No se escribió config, no se abrió la DB, no se llamó al 8765, no se tocó `data/` ni H1, no hubo commit.

## 10. Mapa de trazabilidad

| Documento / artefacto | Qué decide | Estado |
|---|---|---|
| Este documento (`EXEC-V2-20261128`) | modelos, ledger, no-fills, descomposición, lectura | spec; no ejecutado |
| `modelo_ejecucion_v2_20261128.lock.json` | congelación de la spec v1.0 (`c5f71647…`) | lock; sin cambios; esta v1.1 es reimpresión condensada, no re-emite lock |
| `EJECUTABILIDAD_8765_2026-11-27.md` | evidencia v1 de límite pasivo y fills | histórico |
| `FILL_AUDIT_8765_20261126.md` | fills fantasma y no-fills | histórico |
| `improvement_proposals_20261126_1x.json` | límites TTL y `foregone` | histórico |
| `PRE_REGISTRO_FORWARD_3BRAZOS_CAUSAL_20261128.md` | relación con C/L/R y gates | histórico |
| `pre_registro_forward_3brazos_causal_20261128.lock.json` | spec congelada del forward | lock |
| `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` | decisión de la familia 0,33/0,34/0,30 | pre-registro; no ejecutado |

Hashes de fuentes: EJECUTABILIDAD `0c247463…f4693`; FILL_AUDIT `dffd4872…08b1a9`; proposals `07dde1be…06e247`; pre-registro 3 brazos `62c7481f…5aada6`; lock `78e473b9…65ef59`.

## 11. Límites

- **Barras, no libro:** el fill pasivo por toque es cota superior; sin cola, profundidad ni parciales.
- **Sin latencia:** los cuatro modelos comparten `entry_ts`; un retraso real cambia fill y no-fill.
- **Cap pre-trade:** rechazo si el primer precio supera el cap; una orden real puede deslizarse tras el envío.
- **Intrabar:** stop-first es conservador pero no reconstruye la secuencia; el fill pasivo dentro de vela es aproximado.
- **Un fill por señal:** sin reintentos, rearmes ni parciales.
- **Serie única:** los resultados dependen del feed y su hash; no generalizan a otro bróker, tick o instrumento.
- **Modelo, no estrategia:** v2 mide ejecución; no cambia señal, sizing ni tesis de rentabilidad.

## 12. Veredicto

v2 queda definido y **no ejecutado**. Separa precio, salida y selección, y obliga a registrar los no-fills, evitando comparar un neto con 60 % de fills contra un benchmark con 100 %. `next_open` sigue siendo el benchmark; `limit_marketable` la alternativa acotada natural; `limit_passive` el diagnóstico de precio; `market_cap` el coste del mercado, débilmente dominado por el marketable en barras.

No se toca el 8765, su config, su DB, `data/` ni H1. No hay commit. La siguiente acción no es ejecutar: es implementar la fase 0 y autorizarla.
