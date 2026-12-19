# Diseño técnico — gemelo de ejecución (EXEC-TWIN-01)

**Run:** `EXEC-TWIN-01` · **Schema:** `exec-twin-design-v1`  
**Fecha:** 2026-11-29 · **Estado:** `design_only_not_implemented` — **no implementado**, `can_execute=false`.  
**Esquema autoritativo:** `reports/gemelo_ejecucion_20261129/schema_twin.sql`  
**Alcance:** calibración W1–W6 y forward post-742. Sin H1, sin la ventana de 742.

> Este documento define **solo el diseño**. No implementa hooks, no crea `twin.db`,
> no ejecuta replay, no consulta el 8765 por HTTP, no abre su DB, no escribe su
> config, no lee H1 ni la ventana de 742. No autoriza promoción ni LIVE.

---

## 0. Respuesta corta

El gemelo de ejecución es un **instrumento de medición**, no una estrategia. Mantiene
dos ledgers sincronizados:

| Lado | Qué registra | Origen |
|---|---|---|
| **live** | la señal que el bot emitió, la decisión de riesgo, la orden, el fill, la salida o el no-fill | el motor, en el momento en que ocurre |
| **replay** | la **misma señal congelada**, re-ejecutada con un modelo de fill declarado | un replay offline sobre las barras selladas |

Ambos se parean por `signal_id` y se reconcilian con tolerancias explícitas. El
resultado es un veredicto (`VALID`, `INCOMPLETO`, `MISMATCH`, `ANULA`) y un ledger
de ejecución que permite separar **precio, salida y selección** sin confundirlos con
la señal.

El diseño usa **10 tablas** en una base separada (`data/twin/twin.db`) y un **journal
JSONL encadenado** por SHA-256. No toca la DB del 8765, no cambia `server/risk.py`,
no cambia la config viva y no envía órdenes a ningún bróker.

**Prueba de oro propuesta:** importar las 72 señales históricas de L en W1–W6,
clasificar 63 como `accepted` y 9 como `never_fillable`, re-ejecutar `next_open`
sobre las 63 y reproducir **−806,24 USD** en 1× y **−1.192,48 USD** en 2×; aplicar
la qty de S y reproducir **+510,62 / +266,74 USD** con los mismos 9 IDs. Si el
gemelo no reproduce esas cifras al céntimo, no se usa para el forward.

**Relación con S−L:** el gemelo no cambia el pre-registro 2×2 ni su gate. La
potencia específica de S−L calculada en paralelo es **N80 1.612 sesiones (1×)** y
**1.324 (2×)**; a las 1.287 pre-registradas la potencia es **70,68 % / 78,90 %**.
Eso se documenta en `POTENCIA_S_L_20261129.md` y **no** se corrige editando el
protocolo locked.

---

## 1. Problema que resuelve

La evidencia viva y la ejecutable no coinciden:

| Dato | Valor | Lectura |
|---|---:|---|
| Headline vivo (`signal_price`) | **+4.883,88 USD** | contabilidad de señal, no de fill |
| P1 ejecutable (`next_open`, 63 ops) | **−806,24 USD** | lo que se podía ejecutar |
| Dependencia de no-fills | **4.028,88 USD = 82,49 %** del headline | 9 fills nunca ejecutables |
| No-fills históricos L/S | **9 de 72 señales** | `never_fillable_before_exit` |

Hoy el bot persiste el **trade cerrado** (`trades`), el **evento** (`events`) y la
**equity** (`equity`), pero no persiste de forma estructurada:

- la señal con su `qty` y riesgo planificados, antes de operar;
- la **orden** (tipo, precio, cap, TTL, estado), que vive solo en memoria;
- el **fill** como fila propia (precio, qty, slippage, comisión de entrada);
- el **no-fill** de ejecución con motivo y contrafactual;
- el **manifiesto de sesión** (barras, hash, calidad, calendario);
- la **identidad T0** (config/código/feed/calendario) por corrida.

Sin eso, cualquier diferencia entre live y backtest es atribuible a “algo” y no se
puede separar si fue la señal, el fill, la salida o el sizing. El gemelo cierra ese
hueco. Es el paso #1 del ranking porque **sin ledger de ejecución, validar sizing o
`retr30` en forward mide una mezcla**.

---

## 2. Alcance y no objetivos

### 2.1 Sí entra

- Registrar señal, decisión, orden, fill, salida y no-fill con IDs estables.
- Re-ejecutar **las mismas señales** con `next_open`, `limit_passive`,
  `limit_marketable`, `market_cap` y `touch` (este último para calibrar los 9
  históricos).
- Reconciliar live vs replay por señal, con tolerancias y descomposición exacta.
- Producir un veredicto y un ledger consumible por el pre-registro 2×2.
- Correr en calibración W1–W6 y, más adelante, en la ventana forward post-742.

### 2.2 No entra

- Generar señales nuevas o re-ejecutar la estrategia para “encontrar” señales.
- Optimizar parámetros, elegir modelo por neto o buscar un ganador.
- Promover, cambiar el 8765, su config, su DB, `data/config.json`, `data/bars.csv`.
- Leer H1, la ventana de 742, W1–W6 para el forward, 2024 o burn-in.
- Enviar órdenes a un bróker, conectar credenciales o habilitar LIVE.
- Cambiar `RiskManager.size` de producción o el sizing de la config viva.
- Cambiar los gates, el N80 o la ventana del pre-registro 2×2.

---

## 3. Arquitectura

```text
┌──────────────────────────────┐
│ Bot 8765 (paper, ya corre)   │
│  TradingEngine / Execution   │
│  Signal → Decision → Order   │
│  → Fill → Exit / No-fill     │
└──────────────┬───────────────┘
               │ tap opcional, fail-open
               ▼
┌──────────────────────────────┐      ┌──────────────────────────────┐
│ TwinJournal (JSONL)          │─────▶│ TwinStore (SQLite twin.db)   │
│ seq + prev_sha256 + sha256   │      │ 10 tablas, WAL, FK           │
└──────────────────────────────┘      └──────────────┬───────────────┘
                                                      │
┌──────────────────────────────┐                      │
│ Barras de sesión selladas    │──────────────────────┤
│ CSV/Parquet + SHA-256        │                      │
└──────────────────────────────┘                      ▼
                                         ┌──────────────────────────────┐
                                         │ TwinReplay                   │
                                         │ mismas señales, fill model   │
                                         │ next_open / passive / IOC /  │
                                         │ market_cap / touch           │
                                         └──────────────┬───────────────┘
                                                        ▼
                                         ┌──────────────────────────────┐
                                         │ TwinReconciler               │
                                         │ signal / decision / order /  │
                                         │ fill / exit / no_fill /trade │
                                         └──────────────┬───────────────┘
                                                        ▼
                                         ┌──────────────────────────────┐
                                         │ TwinGate → VALID /           │
                                         │ INCOMPLETO / MISMATCH /ANULA │
                                         └──────────────────────────────┘
```

### 3.1 Componentes

| Componente | Responsabilidad | Reutiliza |
|---|---|---|
| `TwinTap` | traduce eventos del motor a registros tipados; nunca bloquea el trading | hooks en `TradingEngine`/`ExecutionEngine` |
| `TwinJournal` | append-only con `seq`, `prev_sha256`, `sha256`, lock de archivo y `fsync` | patrón de `server/forward/ledger.py` |
| `TwinStore` | SQLite separada, WAL, FK, claves deterministas | `schema_twin.sql` |
| `TwinReplay` | re-ejecuta las señales congeladas contra barras selladas | reglas de `MODELO_EJECUCION_V2_20261128.md` |
| `TwinReconciler` | pareo live/replay, tolerancias, descomposición | `server/forward/session.py` para sellado |
| `TwinGate` | evalúa G0–G10 y escribe el veredicto | nueva lógica, sin tocar el forward |

### 3.2 Modos de captura

| Modo | Fidelidad | Latencia | Cambio de código | No-fills | Orden intent | Uso |
|---|---|---|---|---|---|---|
| **Tap in-process** | alta | cola acotada, fail-open | hook detrás de flag, default off | sí | sí | **recomendado** |
| Poll externo | media | muestreo | ninguno | parcial | no | piloto sin código |

**Recomendación:** tap in-process detrás de `twin.enabled=false`. El hook no debe
poder tumbar el motor: si el journal falla o la cola se llena, se registra
`journal_dropped` y el gemelo pasa a `INCOMPLETO`; el bot sigue operando. El poll
externo solo sirve para un piloto de conciliación gruesa, porque no ve la orden
antes del fill ni el no-fill de una orden armada.

### 3.3 Aislamiento

- `data/twin/twin.db` es una base **separada** de `profiles/live_8765/yedbot.db`.
- El gemelo **lee** el feed/barras y, si se usa el poll, la DB del bot en modo
  `mode=ro`; nunca escribe en ella.
- No hay adaptador de bróker ni envío de órdenes. `live.live_enabled=false`.
- El journal y la DB del gemelo tienen sus propios hashes y sidecars.
- Un fallo del gemelo no cambia el estado del bot ni la config viva.

---

## 4. Puntos de captura

| Evento | Función real | Qué hay hoy | Qué registra el gemelo | Hueco que cierra |
|---|---|---|---|---|
| Señal emitida | `TradingEngine._evaluate` tras `assess.signal` | evento `signal` con `signal_id` | `twin_signal` (`origin='live_engine'`) | no hay fila de señal con qty/riesgo antes de operar |
| Señal rechazada | `TradingEngine._evaluate`, `if not decision.ok` | evento `risk` con `signal_id` | `twin_decision='rejected'` + motivo | el rechazo no es consultable por señal |
| Señal no fillable | calibración histórica | audit externo | `twin_decision='never_fillable'` | los 9 IDs no viven en la DB del bot |
| Orden armada | `ExecutionEngine.arm` | `Order` en memoria + evento `order` | `twin_order` | la orden se pierde al cerrar el proceso |
| Fill | `ExecutionEngine._fill_entry` | posición + evento `execution` | `twin_fill` | no hay fila de fill con slippage/comisión de entrada |
| Salida | `ExecutionEngine.close` | `TradeRecord` + evento | `twin_exit` + `trade_id` | la salida no se liga explícitamente al fill |
| Trade persistido | `TradingEngine._persist_new_trades` | `trades` row | `twin_exit.trade_id` | no hay puente trade ↔ fill ↔ señal |
| Cancelación / no-fill | `_cancel_pending_entry`, `cancel_all` | evento `order` con texto libre | `twin_no_fill` con enum | no hay motivo estructurado ni contrafactual |
| Sesión | `_new_session`, `_session_guard` | `session_date` + eventos | `twin_session` con barras/hash/calidad | no hay manifiesto de sesión |
| Feed | `MarketFeed` | barras en memoria | `twin_session.bars_sha256` + archivo sellado | no hay serie exacta reproducible |

### 4.1 Orden de los hooks

1. `_evaluate` calcula `assess.signal` y `decision`.
2. Si `decision.ok`: se registra `twin_signal` con `qty=decision.qty` y
   `risk=decision.risk_amount`; luego `twin_decision='accepted'`; luego `arm`.
3. Si no: se registra `twin_signal` (qty 0) y `twin_decision='rejected'` con el
   motivo; no hay orden.
4. `arm` registra `twin_order` con `order_key` determinista.
5. `_fill_entry` registra `twin_fill`; `close` registra `twin_exit` y `trade_id`.
6. `_persist_new_trades` enlaza el `trade_id` y verifica que no haya duplicados.
7. `_cancel_pending_entry`/`cancel_all` registran `twin_no_fill` solo si la orden
   estaba armada y no se llenó; una cancelación manual es `manual_cancel`.
8. `_new_session`/`_session_guard` sellan la sesión con el hash de barras.

**Fail-open:** cada hook va en `try/except`; un error del gemelo se registra como
`journal_dropped` y no se propaga al motor. El gemelo nunca decide ni bloquea una
orden.

---

## 5. Esquema de datos

### 5.1 Base y grano

Base: `data/twin/twin.db`. `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;`.
El DDL completo y autoritativo está en `schema_twin.sql`; aquí va el grano:

| Tabla | Grano | Clave | Propósito |
|---|---|---|---|
| `twin_run` | corrida | `run_id` | identidad T0, scope, estado |
| `twin_session` | corrida × sesión | `(run_id, session_date)` | barras, hash, calidad, contratos |
| `twin_signal` | corrida × source × señal | `(run_id, source, signal_id)` | señal congelada, qty/riesgo, origen |
| `twin_decision` | corrida × source × señal (live) | `(run_id, source, signal_id)` | aceptada / never_fillable / rechazada |
| `twin_order` | corrida × source × order_key | `(run_id, source, order_key)` | orden tipada y determinista |
| `twin_fill` | corrida × source × fill_key | `(run_id, source, fill_key)` | fill con precio, qty, slippage |
| `twin_exit` | corrida × source × exit_key | `(run_id, source, exit_key)` | salida con P&L, fees, R, MFE/MAE |
| `twin_no_fill` | corrida × source × order_key | `(run_id, source, order_key)` | no-fill de **ejecución** |
| `twin_recon` | corrida × kind × pair_key | `(run_id, kind, pair_key)` | pareo live/replay y delta |
| `twin_gate` | corrida × gate × scope | `(run_id, gate_id, scope)` | evidencia y veredicto |

### 5.2 Claves deterministas

| Clave | Fórmula | Uso |
|---|---|---|
| `order_key` | `signal_id:role:attempt` | parear la misma orden live/replay sin depender del UUID |
| `fill_key` | `order_key:fill:n` | permitir fills parciales declarados |
| `exit_key` | `fill_key:exit:1` | una salida por fill en fase 0 |
| `pair_key` | `signal_id` / `order_key` / `exit_key` / `trade_id` | reconciliación por tipo |

Los `order_id`/`fill_id` nativos se conservan, pero **no** se usan para parear:
el UUID del `Order.new` es aleatorio y el replay no puede reproducirlo.

### 5.3 Journal encadenado

Archivo: `data/twin/journal.jsonl`. Una línea por evento, `fsync`, lock de archivo.
El hash cubre todos los campos menos `sha256`; `prev_sha256` enlaza con la línea
anterior; la primera usa `GENESIS = "0"*64`.

```json
{
  "schema": "twin-journal-v1",
  "seq": 1,
  "ts": "2026-11-29T14:32:05Z",
  "run_id": "EXEC-TWIN-CAL-20261129",
  "kind": "signal",
  "source": "live",
  "payload": {
    "signal_id": "2025-01-15-long-1736953200",
    "session_date": "2025-01-15",
    "direction": "long",
    "ref_price": 23007.25,
    "stop": 22990.13,
    "target": 23058.63,
    "qty_planned": 5,
    "risk_planned_usd": 158.7
  },
  "prev_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "sha256": "..."
}
```

Reglas:

- `seq` contiguo desde 1; un hueco o un `prev_sha256` roto → `ANULA`.
- Cola sin `\n` = append interrumpido; se rechaza el append y se repara aparte,
  nunca se concatena.
- No se reescribe, borra ni reordena una línea.
- El journal es la fuente de verdad de la captura; la DB es el índice consultable.
  Si discrepan, gana el journal y la corrida es `INCOMPLETO`.

### 5.4 Invariantes

1. `count(twin_signal live) = count(twin_decision)`.
2. `count(decision accepted) = count(twin_signal replay)`.
3. `count(decision accepted) = count(twin_order replay role=entry)`.
4. `count(entry orders replay) = count(fills replay) + count(no_fills replay)`.
5. `count(fills replay) = count(exits replay)`.
6. `sum(exit.net_pnl) = sum(trade.pnl)` de los trades pareados.
7. `sum(no_fill.net_pnl) = 0`; un no-fill no tiene P&L ni se imputa.
8. `sum(fill.qty) = sum(exit.qty)` por señal (sin parciales en fase 0).
9. `Δnet = price_effect + exit_effect + selection_effect`, error ≤ 0,01 USD.
10. Una fila por `(signal_id, source)`; sin duplicados ni huérfanos.

### 5.5 Los 9 históricos: no-fill de señal vs de ejecución

Esta es la distinción que más se presta a confusión y la que el gemelo debe
preservar:

| Concepto | Tabla | Los 9 históricos | Gate del pre-registro |
|---|---|---|---|
| **No-fill de señal**: la entrada táctil nunca se alcanzó antes de que el trade cerrara | `twin_decision.decision='never_fillable'` | **9**, `reason='not_touched_before_exit'` | cuenta como no-fill de L/S |
| **No-fill de ejecución**: la orden se armó y no se llenó por liquidez, cap, IOC, barra o gap | `twin_no_fill` | **0** bajo `next_open`; 9 `not_touched` bajo `touch` | no es el gate de L/S; se reporta por modelo |

El `next_open` de L no tiene no-fills de liquidez: llena las 63 señales aceptadas.
Los 9 son señales que el backtest emitió pero que la entrada táctil nunca alcanzó;
por eso se excluyen del set ejecutable y se cuentan aparte. El gemelo los registra
como `never_fillable`, no como un fill perdido. Bajo el modelo `touch`, esos mismos
9 aparecen como `twin_no_fill='not_touched'`; es la misma realidad vista desde el
modelo de entrada, y el reporte debe decir cuál se está mirando.

Un `missing_bar` o un `invalid_gap` bajo `next_open` tampoco es un fill perdido:
es un **no-fill de ejecución válido**. Se registra en `twin_no_fill` con
`net_pnl=0`, se reconcilia como `no_fill/match` y G6 lo acepta. Solo la ausencia
de outcome, un motivo no permitido o un P&L distinto de cero rompen G6/G8.

### 5.6 Ejemplo de una operación completa

```text
twin_signal   signal_id=S, source=live, origin=live_engine, qty=5, stop=22990.13
twin_decision signal_id=S, decision=accepted, qty=5, risk=158.70
twin_order    order_key="S:entry:1", model=next_open, type=market, status=filled
twin_fill     fill_key="S:entry:1:fill:1", price=23006.00, qty=5, slippage=1 tick
twin_exit     exit_key="S:entry:1:fill:1:exit:1", reason=stop_loss, net=-166.20
twin_recon    kind=exit, pair_key="S:entry:1:fill:1:exit:1", status=match
```

---

## 6. Replay

### 6.1 Entradas

- `twin_signal` con `source='live'` y `origin` (`live_engine` o
  `historical_ledger`), **congeladas**.
- `twin_session` con barras selladas y `bars_sha256`.
- `twin_run` con `config_sha256`, `code_sha256`, `feed_sha256`, `calendar_sha256`.
- Modelo de fill y coste (1×/2×) declarados en la corrida.

El replay **no** vuelve a ejecutar la estrategia, no recalcula el ORB, no reaplica
riesgo y no genera señales nuevas. Solo toma la señal y simula su ejecución. Si una
señal no está en el set congelado, no existe para el replay.

### 6.2 Modelos

| Modelo | Orden | Fill | No-fill de ejecución |
|---|---|---|---|
| `next_open` | mercado | open de la primera vela ≥ `entry_ts` + 1 tick | `missing_bar`, `invalid_gap` |
| `limit_passive` | límite en `ref` | `ref` o mejor, TTL 60 min | `not_touched`, `session_end` |
| `limit_marketable` | límite IOC en `ref ± 2 ticks` | open si es marketable | `ioc_not_marketable` |
| `market_cap` | mercado con cap 2 ticks | open + 1 tick si está dentro | `slippage_cap_exceeded` |
| `touch` | límite en el nivel de entrada | primer toque del nivel | `not_touched`, `session_end` |

`missing_bar` e `invalid_gap` son no-fills válidos de `next_open`: no son fills
perdidos ni `MISMATCH`; se registran con `net_pnl=0` y se reconcilian.

`signal_price` **no es un modelo**: solo contrafactual de atribución. El cap se
expresa en ticks y no se escala con el coste. El 2× duplica comisión y slippage,
no el precio ni el tamaño.

### 6.3 Salidas

- Misma lógica para todos los modelos: stop/target de la señal, stop-first si ambos
  se tocan en la misma vela, gap al open, cierre de sesión a las 15:55 ET o última
  vela en cierre anticipado.
- Sin parciales en fase 0; si se habilitan, `fill_key` con `n` y
  `parent_signal_id`.
- Fees: entrada = `commission_per_contract_side × qty`; salida = la misma; total
  en `twin_exit.fees_total_usd`. `net = gross − fees_total`.
- MFE/MAE y `open_drawdown` se calculan con el mismo criterio del motor.

### 6.4 Determinismo

- IDs deterministas (`order_key`, `fill_key`, `exit_key`), orden estable por
  `(session_date, entry_ts, signal_id)`.
- Dos replays de la misma corrida deben producir el mismo SHA-256 del ledger
  replay. Si no, `ANULA`.
- Sin reloj de pared, sin aleatoriedad, sin `uuid4` en el replay.

---

## 7. Reconciliación

### 7.1 Pareo

| Kind | `pair_key` | Comparación |
|---|---|---|
| `signal` | `signal_id` | campos exactos (dirección, ref, stop, target, qty, entry_ts) |
| `decision` | `signal_id` | aceptada/rechazada/never_fillable y motivo |
| `order` | `order_key` | tipo, modelo, qty, cap, TTL, estado |
| `fill` | `fill_key` | precio, qty, slippage, timestamp |
| `exit` | `exit_key` | precio, motivo, net, R |
| `no_fill` | `order_key` | motivo, `net_pnl=0` y clasificación |
| `trade` | `trade_id` | `trades.pnl` vs `twin_exit.net_pnl` |

### 7.2 Tolerancias

| Campo | Tolerancia | Justificación |
|---|---|---|
| Precio de fill | **1 tick (0,25)** | redondeo de tick y slippage |
| Precio de salida | **1 tick (0,25)** | idem |
| Timestamp de fill/salida | **0 s** en `next_open`; **≤60 s** en pasivo/touch | barra vs instante de toque |
| Qty | **exacta** | no se permiten fills parciales silenciosos |
| Net por trade | **≤0,01 USD** | redondeo de fees a 2 decimales |
| Motivo de salida | **exacto** | stop/tp/session_close/manual/emergency |
| Clasificación fill/no-fill | **exacta** | un fill no puede ser no-fill en el otro lado |
| P&L de no-fill | **exacto 0** | un no-fill de ejecución no tiene P&L; se registra con `net_pnl=0` |
| Motivo de no-fill | **exacto** para el mismo modelo | `not_touched` ≠ `ioc_not_marketable` |

Una diferencia de precio >1 tick no se “explica” por tolerancia: es `MISMATCH` y se
investiga. No se ajusta la tolerancia después de ver el resultado.

### 7.3 Descomposición

Para cada modelo `m`, con `next_open` como base:

```text
Δnet_total(m) = price_effect + exit_effect + selection_effect
```

- **`price_effect`**: solo fills comunes, salidas fijas;
  `Σ dir · qty · (fill_next_open − fill_m) · point_value`.
- **`exit_effect`**: solo fills comunes; diferencia entre el net completo y el
  reprecio con salidas fijas.
- **`selection_effect`**: P&L de las señales que un lado llenó y el otro no.
- La identidad se verifica al céntimo. Si no cuadra, `ANULA`; no se presenta un
  delta agregado sin descomponer.

### 7.4 Identidades contables

Se evalúan en SQL y se escriben en `twin_gate`:

1. `signals_live = decisions`.
2. `accepted = signals_replay`.
3. `accepted = entry_orders_replay`.
4. `entry_orders_replay = fills_replay + no_fills_replay`.
5. `fills_replay = exits_replay`.
6. `Σ exit.net = Σ trade.pnl` (pareados).
7. `Σ no_fill.net_pnl = 0`.
8. `Σ fill.qty = Σ exit.qty` por señal.
9. `Δnet = price + exit + selection` (±0,01).
10. Sin duplicados `(signal_id, source)` ni huérfanos.

---

## 8. Gates

| Gate | Qué protege | Umbral | Si falla |
|---|---|---|---|
| **G0 identidad** | config/código/feed/calendario no cambiaron desde T0 | SHA-256 iguales, 100 % | `ANULA` |
| **G1 ventana** | no se usa H1, 742, 2024 ni burn-in; scope correcto | 100 % de sesiones dentro del scope | `ANULA` |
| **G2 cobertura** | no se concilia una muestra incompleta | ≥99 % sesiones selladas y replayadas; 100 % señales | `INCOMPLETO` |
| **G3 señal** | el replay usa exactamente las señales live | 100 % campos exactos; sin señales extra | `ANULA` |
| **G4 decisión** | aceptadas/rechazadas/never_fillable no se re-clasifican | 100 %; aceptadas = set replay | `ANULA` |
| **G5 orden** | una orden de entrada por aceptada, mismo tipo/modelo/qty | 100 % | `ANULA` |
| **G6 fill** | el fill no se inventa ni se pierde; un no-fill válido no es un fill perdido | `next_open`: cada orden tiene fill (precio ≤1 tick) o no-fill válido (`missing_bar`, `invalid_gap`) con `net_pnl=0` y `twin_recon` `no_fill/match`; pasivo: clasificación 100 %, precio ≤1 tick | `MISMATCH` (P&L≠0 → CHECK/G8 `ANULA`) |
| **G7 salida** | la salida y el P&L son reproducibles | motivo 100 %, precio ≤1 tick, net ≤0,01/trade | `MISMATCH` |
| **G8 contabilidad** | no hay P&L en no-fills, duplicados ni huérfanos | 10/10 identidades | `ANULA` |
| **G9 determinismo** | dos replays no pueden diferir | SHA-256 replay igual | `ANULA` |
| **G10 procedencia** | el journal no fue editado | cadena válida, `seq` contiguo, sin huecos | `ANULA` |

### 8.1 Estados y precedencia

| Estado | Condición | Acción |
|---|---|---|
| **VALID** | G0–G10 pasan | el ledger se usa para el análisis de ejecución |
| **INCOMPLETO** | falta cobertura, sesión o journal | no se usa; se puede reanudar |
| **MISMATCH** | fill/salida no reproducen | no se usa; se investiga el delta |
| **ANULA** | identidad, ventana, señal, contabilidad, determinismo o cadena rota | se descarta la corrida; no se rescata |

**Precedencia:** `ANULA > INCOMPLETO > MISMATCH > VALID`. La falta de datos no se
convierte en `MISMATCH`; un desacuerdo no se convierte en `VALID` por mayoría.

Un `missing_bar` o `invalid_gap` de `next_open` **no** activa `MISMATCH`: es un
no-fill de ejecución válido, con `net_pnl=0`, que reconcilia como `no_fill/match`.
Lo que rompe G6 es un outcome ausente, un motivo no permitido o una clasificación
fill/no-fill imposible; un P&L distinto de cero se rechaza por el CHECK de
`net_pnl` o por G8/`ANULA`.

### 8.2 Evidencia

Cada gate escribe `observed`, `threshold`, `status` y `evidence_json` en
`twin_gate`. El informe final incluye el conteo por gate y los IDs que fallaron.
No se acepta un “pasa” sin el conteo y sin los IDs.

---

## 9. Ciclo de vida de una corrida

1. **T0:** crear `twin_run` con `scope`, hashes de config/código/feed/calendario,
   `t0_ts`; aplicar `schema_twin.sql` a una base nueva; snapshot inmutable.
2. **Captura:** por sesión, el tap escribe señal/decisión/orden/fill/exit/no-fill
   en el journal; al cierre, se sella `twin_session` con `bars_sha256`, conteo y
   calidad. El sellado es idempotente por `(run_id, session_date)`.
3. **Replay:** tras sellar, se ejecuta el modelo sobre las señales congeladas;
   escribe `source='replay'`; dos pasadas deben dar el mismo hash.
4. **Reconciliación:** pareo por `pair_key`; escribe `twin_recon`; calcula la
   descomposición y las identidades.
5. **Gate:** evalúa G0–G10; escribe `twin_gate`; actualiza `twin_run.status` con la
   precedencia.
6. **Archivo:** journal + DB + sidecars SHA-256; no se edita. Un rerun crea otro
   `run_id`; no se reutiliza el anterior.

**Recuperación:** si el proceso cae, al arrancar se verifica la cadena; si la
última línea está incompleta, se rechaza el append y se conserva el prefijo
válido. La sesión se re-sella solo si no existe; si existe, se compara el hash y
no se sobrescribe. Los IDs deterministas evitan duplicados al reintentar.

---

## 10. Fase 0 — implementación y aceptación

Nada de esto se hace en este acto. La fase 0 es la condición para que el gemelo
pueda ejecutarse; no es una autorización para el forward ni para tocar el 8765.

| # | Tarea | Aceptación |
|---|---|---|
| 1 | DDL y runner de `data/twin/twin.db` separado | 10 tablas, FK, WAL; no toca `profiles/live_8765/yedbot.db` |
| 2 | `TwinJournal` con cadena, lock y `fsync` | append concurrente sin corromper; cola incompleta rechazada |
| 3 | `TwinTap` detrás de `twin.enabled=false` | el bot opera igual con el tap on/off; un fallo del tap no bloquea |
| 4 | `TwinReplay` con 5 modelos | mismos IDs y mismo hash en dos pasadas |
| 5 | `TwinReconciler` + G0–G10 | reporte JSON con conteos e IDs |
| 6 | Fixtures sintéticos | cubre los 9 `no_fill_reason` (incl. `missing_bar` e `invalid_gap`), no-fill con `net_pnl≠0` (rechazo por CHECK), parcial, gap, barra ambigua, duplicado, fuera de calendario, tamper |
| 7 | **Prueba de oro W1–W6** | 72 señales → 63 `accepted` + 9 `never_fillable`; 63 fills `next_open`; G6 acepta `missing_bar`/`invalid_gap` como no-fill válido, no `MISMATCH`; −806,24 / −1.192,48; S +510,62 / +266,74; IDs exactos |
| 8 | Guard de ventana | rechaza H1, 742, 2024, burn-in; W1–W6 solo en `calibration_w1_w6` |
| 9 | Determinismo y tamper | dos replays mismo SHA-256; una línea alterada rompe G10 |

### 10.1 Prueba de oro

La prueba de oro no es un backtest nuevo: usa el ledger ejecutable ya persistido y
las 72 señales del audit. Debe reproducir:

| Comprobación | 1× | 2× |
|---|---:|---:|
| Señales importadas | 72 | 72 |
| `accepted` | 63 | 63 |
| `never_fillable` | 9 | 9 |
| Fills `next_open` | 63 | 63 |
| No-fills de ejecución `next_open` | 0 | 0 |
| Neto L | **−806,24** | **−1.192,48** |
| Neto S (250/cap 2) | **+510,62** | **+266,74** |
| S−L | **+1.316,86** | **+1.459,22** |
| IDs de los 9 | exactos | exactos |

**Caso de no-fill válido (fixture sintético, aparte de W1–W6).** El golden de
W1–W6 no tiene barras ausentes ni gaps inválidos; para G6 se añade este caso:

| Comprobación | Esperado |
|---|---|
| `next_open` con `missing_bar` | 1 `twin_no_fill`, `net_pnl=0`, `no_fill/match`, G6 `pass` |
| `next_open` con `invalid_gap` | 1 `twin_no_fill`, `net_pnl=0`, `no_fill/match`, G6 `pass` |
| No-fill con P&L ≠ 0 | CHECK rechaza la fila; la corrida no puede quedar `VALID` |

Si el gemelo marca `MISMATCH` por estos dos motivos, no crea la fila
`twin_no_fill` o les imputa P&L, la prueba de oro falla.

Si el gemelo reproduce esas cifras, queda calibrado contra el mismo ledger que
alimenta el pre-registro. Si no, el problema es el gemelo, no la estrategia.

### 10.2 Qué no prueba la fase 0

- No prueba que el forward vaya a repetir el efecto.
- No prueba fills reales de bróker ni cola.
- No sustituye el forward de 1.287 sesiones ni el gate de S−L.
- No autoriza promover sizing, `retr30` ni ninguna variante.

---

## 11. Relación con el pre-registro 2×2 y con S−L

El gemelo es **ortogonal** al factorial L/S/R/RS:

- No cambia las señales, el sizing, los brazos, la ventana de 1.287 sesiones, los
  costes 1×/2× ni los gates del pre-registro.
- Su ledger de ejecución es el que permite reportar `signals`, `fills`, `no_fills`,
  `fill_rate` y `net` por brazo sin mezclar modelos.
- El gate de no-fills del pre-registro se mapea a
  `twin_decision='never_fillable'` para L/S; `twin_no_fill` es específico del
  modelo y se reporta aparte.
- El gemelo no elige modelo por neto. `next_open` sigue siendo el benchmark de
  potencia; las otras lentes son diagnóstico de ejecución.

La potencia específica de S−L (documento aparte) usa el mismo ledger y da:

| Dato | 1× | 2× |
|---|---:|---:|
| S−L histórico | +1.316,86 | +1.459,22 |
| N80 | **1.612** sesiones | **1.324** sesiones |
| Potencia a 1.287 | **70,68 %** | **78,90 %** |
| MDE total a 1.287 | 5.152,88 | 5.174,53 |

Consecuencia: el gate de sizing del pre-registro es un **gate de riesgo sin p**;
un `S−L > 0` a 1.287 sesiones no es una confirmación estadística. El gemelo no
cambia ese gate. Si se quiere potencia de 80 %, hace falta un addendum pre-registrado
(1.612 sesiones en 1×) o aceptar la lectura como gate de riesgo; no se edita el
protocolo locked después de ver el cálculo.

---

## 12. Riesgos y límites

- **Barras, no libro:** el fill pasivo por toque es una cota superior; no hay cola,
  profundidad ni fills parciales reales.
- **Sin latencia:** todos los modelos comparten `entry_ts`; una latencia real puede
  cambiar el fill y el no-fill.
- **Tap in-process:** un hook mal diseñado puede añadir latencia. Debe ser
  fail-open, con cola acotada y métrica de drops; si se cae, el gemelo es
  `INCOMPLETO`, no el bot.
- **Poll externo:** no ve la orden antes del fill ni el no-fill de una orden armada;
  sirve para conciliación gruesa, no para la prueba de oro.
- **Relojes y DST:** epochs UTC y sesión ET; el cierre de sesión y los cierres
  anticipados deben usar el mismo `timeutil` del motor.
- **Rolls y serie ajustada:** se usa la misma serie que el bot, con hash exacto;
  prohibido mezclar ajustada y sin ajustar o cambiar de feed a mitad de corrida.
- **Sin bróker:** el gemelo es paper-first; no prueba fills reales ni credenciales.
- **Los 9 históricos no son liquidez:** son `never_fillable` de la entrada táctil;
  no se convierten en no-fills de ejecución ni en trades.
- **Retención:** 1.287 sesiones × ~390 barras × 3 símbolos ≈ 75 MB de barras
  comprimidas; journal/DB < 50 MB. Es manejable, pero se define política de
  archivo y no se borra una corrida sellada.

---

## 13. Integridad de este acto

- No se consultó el 8765 por HTTP.
- No se abrió ni escribió la DB del 8765.
- No se reinició, paró ni reconfiguró el 8765.
- No se tocó `profiles/live_8765/config.json`, `data/config.json`,
  `data/yedbot.db`, `data/bars.csv` ni H1.
- No se usó la ventana de 742 ni su warm-up.
- No se creó `twin.db` ni se aplicó el DDL a una base persistente; solo se validó
  en SQLite en memoria. No se ejecutó replay, forward, backtest ni paper.
- No se modificó `server/risk.py`, `server/execution.py`, `server/engine.py` ni
  ningún archivo de producción.
- No se modificó el pre-registro locked ni su lock.
- Los únicos archivos nuevos están en
  `reports/gemelo_ejecucion_20261129/`.
- La config viva conserva su SHA-256
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.

---

## 14. Trazabilidad

| Elemento | Fuente |
|---|---|
| Ledger ejecutable C/L/R/T | `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` |
| Los 9 `never_fillable_before_exit` | `reports/autoloop/audit_fills_retr30_tp30_20261128.json` |
| Modelo de ejecución v2 | `reports/autoloop/MODELO_EJECUCION_V2_20261128.md` |
| Fase 0 EXEC-V2 | `reports/autoloop/exec_v2_phase0_20261129/FASE0_EXEC_V2_20261129.md` |
| Pre-registro 2×2 | `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.md` |
| S−L y N80 | `reports/gemelo_ejecucion_20261129/POTENCIA_S_L_20261129.md` |
| Esquema | `reports/gemelo_ejecucion_20261129/schema_twin.sql` |
| Identidad T0 reutilizable | `server/forward/identity.py` |
| Journal encadenado reutilizable | `server/forward/ledger.py` |
| Sellado de sesión reutilizable | `server/forward/session.py` |
| Captura de barras reutilizable | `server/forward/capture.py` |
| Motor de ejecución | `server/execution.py` |
| Orquestación | `server/engine.py` |
| Modelos de datos | `server/models.py` |
| Esquema del bot | `server/migrations.py` |

---

## 15. Veredicto

El diseño del gemelo queda **cerrado y no implementado**. Su valor no es un fill
más: es un ledger que separa señal, decisión, orden, fill, salida y no-fill, y que
obliga a que live y replay coincidan antes de usar cualquier número.

La prueba de oro contra W1–W6 es exigente y barata: si reproduce −806,24 / −1.192,48
y +510,62 / +266,74 con los mismos IDs, el gemelo es confiable para el forward. Si
no, se corrige el gemelo antes de tocar la estrategia.

**Estado:** `design_only_not_implemented`, `can_execute=false`. La siguiente acción
no es ejecutar: es autorizar la fase 0 y implementarla en un entorno aislado, sin
tocar el 8765, H1 ni la ventana de 742.
