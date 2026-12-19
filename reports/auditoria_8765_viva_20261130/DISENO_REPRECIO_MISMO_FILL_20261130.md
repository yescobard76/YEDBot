# Diseño — reprecio exacto con fill `next_open`

**Estado:** especificación. **No ejecutada**: no se corrió ningún replay, backtest ni reprecio; no se consultó el 8765; no se escribió config, DB ni perfil. Este documento define cómo se haría y qué dejaría de ser aproximado.

**Paquete:** `reports/auditoria_8765_viva_20261130/`.
**Objetivo:** comparar los ledgers manual (8765) y original bajo el **mismo modelo de fill** (`next_open`), separando fill, salidas, sizing, costes y selección de trades.

---

## 0. Resumen

El overlay actual mezcla cuatro cosas distintas: precio de entrada, salidas, sizing y coste. El reprecio exacto puede hacer deterministas las dos primeras; no puede hacer desaparecer las otras dos sin una política de capital común y una re-simulación completa.

La conclusión de diseño es incómoda pero necesaria: **no existe hoy un par de ledgers con el mismo fill, la misma serie y el mismo sizing**. El reprecio exacto debe construir ese par, no limitarse a restar el efecto de entrada.

---

## 1. Qué se quiere demostrar (y qué no)

**Sí:**

- Reproducir el ledger original con `next_open` y sus reglas (paridad exacta).
- Repreciar el ledger manual con `next_open`, primero con salidas fijas (contrafactual exacto) y después con salidas endógenas (ledger re-simulado).
- Medir el delta manual vs original con el mismo fill, y descomponerlo en fill, salidas, sizing y coste.
- Identificar qué parte del overlay actual es una identidad exacta y qué parte sigue siendo una cota.

**No:**

- No es un forward, no es OOS y no crea una cuenta original viva.
- No elimina el sesgo de selección de los 72/38 trades registrados; para eso hace falta regenerar señales (alcance C), que ya no es “repreciar el ledger”.
- No convierte `signal_price` en ejecutable: sigue siendo un benchmark, no un fill comparable.

---

## 2. Punto de partida: cifras que el reprecio debe reproducir

| Artefacto | Fill | Trades | Neto | Fees | DD | Qty / max_qty |
|---|---|---:|---:|---:|---:|---:|
| DB manual (`profiles/live_8765/yedbot.db`) | `signal_price` | 72 | **4.883,88** | 295,12 | 1.330,82 | 238 / 8 |
| Harness manual (`live_manual_vs_original_20261126.json`) | `signal_price` | 72 | **4.550,66** | 267,84 | 1.330,82 | 216 / 8 |
| Harness manual | `next_open` | 72 | **1.481,62** | 262,88 | 2.054,46 | 216 / 8 |
| Original (`_fresh_original_1x.json`) | `next_open` | 38 | **661,44** | 178,56 | 1.967,82 | 144 / 5 |
| Original 2× | `next_open` | 38 | **347,38** | 357,12 | 2.064,14 | 144 / 5 |
| Contrafactual de entrada, salidas fijas | `next_open` | 72 | **2.023,88** | 295,12 | — | 238 / 8 |

Cifras de `reports/auditoria_8765_viva_20261130/audit_facts.json`, `reports/autoloop/live_manual_vs_original_20261126.json` y `reports/autoloop/fill_audit_8765_20261126.json`.

**Puentes ya medidos:**

- `4.883,88 − 4.550,66 = 333,22` → sizing/equity (238 vs 216 contratos), no fill.
- `2.023,88 − 1.481,62 = 542,26` → efecto de re-simular salidas, no de cambiar la entrada.
- `4.550,66 − 1.481,62 = 3.069,04` → efecto fill con salidas fijas.
- `1.481,62 − 661,44 = 820,18` → bundle de 16 diferencias de config con el mismo fill.

Estos puentes son la línea base que el diseño debe reconciliar, no volver a estimar.

---

## 3. Definiciones exactas

### 3.1 Barra, contrato y sesión

- Fuente: `data/bars.csv`, SHA-256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`, 151.530 velas de 1 minuto.
- La barra canónica es `(ts, open, high, low, close, contract)` con `ts` en epoch UTC; la sesión se evalúa en `America/New_York`.
- Contrato: usar el `contract`/`expiry` de cada trade y el mapa `contracts_by_session` del feed. No mezclar contratos en una misma barra.
- Serie: **condición de exactitud**. El manual usa `series_mode=adjusted`; la original, `raw` (`audit_facts.json#config.settings.feed.series_mode` y `#baseline.settings.feed.series_mode`). Aunque el fichero tenga el mismo SHA, los opens no son el mismo objeto. El reprecio debe elegir **un** modo para ambos brazos; recomendado `adjusted` (es el del manual vivo), y ejecutar `raw` como sensibilidad. Sin esto, el reprecio no es exacto.

### 3.2 Registro canónico de señal

Cada trade de cada ledger se normaliza a:

```text
signal_id, source, direction, contract, expiry, session,
signal_bar_ts, order_ts, fill_bar_ts, signal_entry,
stop, target, planned_qty, recorded_qty, risk_amount,
entry_reason, exit_reason, meta
```

- `signal_id` es la clave de emparejamiento (en la DB es columna; en el JSON original vive en `meta.signal_id`).
- `order_ts` = cierre de la barra de confirmación. En la DB, la orden se arma en `entry_ts − 60` (`fill_audit_8765_20261126.py#fill_model.signal_entry_semantics`).
- `fill_bar_ts` = barra en la que el motor registró el fill (`entry_ts`). Para `next_open`, se usa el **open de esa barra**; para `signal_price`, `signal_entry`.
- `signal_bar_ts` = `trigger_ts` del `meta`; debe ser estrictamente anterior a `fill_bar_ts` (gate anti-lookahead).

### 3.3 Fill `next_open`

Para cada señal:

```text
bar = bar_at(fill_bar_ts)
slip = min(slippage_ticks, max_slippage_ticks) * tick_size   # 1 × 0,25 = 0,25
raw = bar.open + slip  si long
raw = bar.open − slip  si short
entry = round(raw / tick_size) * tick_size
```

- `tick_size=0,25`; `tick_value=0,50`; `point_value=2,00`; `slippage_ticks=1`; `max_slippage_ticks=4`.
- El slippage del motor es determinista (`ExecutionEngine._slip`), no aleatorio; no hace falta semilla.
- Si `bar` no existe, el contrato no coincide o el fill cae fuera de la sesión/ventana, la señal se marca `no_fill` y se reporta; no se imputa precio.
- Si el open cruza el stop o el target, no se corrige a mano: se deja que `_manage_position` aplique la regla de gap en la misma barra.

### 3.4 Salidas

No se reimplementa la gestión: se usa la semántica de `server/execution.py::ExecutionEngine._manage_position`:

- Se evalúa desde `bar.ts >= entry_ts`.
- Si en la misma barra se tocan stop y target, se asume **stop primero** (peor caso) y se registra la ambigüedad.
- Stop con gap: fill al open menos slippage (long) o más slippage (short).
- Target con gap favorable: fill al open; sin gap: target menos/plus slippage.
- Cierre por sesión: el hook de `_new_session`/`close_at_session_end` (15:55) y el fin de datos; no se inventa un precio de cierre.
- Sin fills parciales (`simulate_partial_fills=false`).

### 3.5 Costes, PnL y métricas

```text
gross = (exit − entry) × (+1 long / −1 short) × point_value × qty
fees  = commission_per_contract_side × 2 × qty          # 0,62 × 2 = 1,24 / contrato
pnl   = gross − fees
moc   = qty × moc_ticks × tick_value                    # overlay separado
```

- Métricas: neto, gross, fees, DD y DD% (curva por `exit_ts`, misma función que `server/stats.py`), PF, win rate, expectancy, avg_r, qty, trades, por ventana W1–W6 y por sesión.
- MOC no se incluye silenciosamente en el neto: se reporta `net` y `net+MOC` como dos columnas.
- El 2× se modela como **brazo propio** (comisión 1,24/lado, slippage 2 ticks, salidas y qty re-simuladas). Si solo se duplican costes sobre el ledger 1×, sigue siendo un overlay, no un ledger.

### 3.6 Sizing y capital

Hay dos políticas y no se pueden mezclar:

- **Qty registrada (ledger-faithful):** se conserva la qty de cada trade. Es la única forma de comparar los ledgers existentes sin introducir una re-selección.
- **Qty por riesgo (policy-exact):** `RiskManager.size(equity, stop_ticks)` con `risk_per_trade_pct=1,0` y `max_contracts` de cada brazo. Para comparar de verdad, ambos brazos deben usar la **misma** política: capital inicial 25.000 y equity continuo, no reset por ventana. El reset por ventana es válido para reproducir el harness original (216 contratos), pero no para comparar con la DB viva (238).

---

## 4. Tres alcances (no confundirlos)

| Alcance | Qué fija | Qué cambia | Responde | ¿Es “exacto”? |
|---|---|---|---|---|
| **A. Fill-only emparejado** | 32 `signal_id` comunes; stop/target sintéticos comunes; qty común; misma salida | Solo el precio de entrada (`next_open` vs `signal_price`) | Cuánto vale el fill, aislado | Sí, pero es un contrafactual, no un ledger |
| **B1. Ledger entry-only** | Los 72/38 trades, su qty y sus salidas registradas | Solo la entrada a `next_open` | Qué habrían ganado **esos** trades con el otro fill | Sí, como identidad del contrafactual (produce 2.023,88) |
| **B2. Ledger re-simulado** | Los 72/38 trades y su qty registrada | Entrada `next_open` + salidas endógenas con las reglas de cada brazo | Ledger comparable con el mismo fill | Sí para esos trades; queda selección condicionada |
| **C. Estrategia exacta** | Dataset, serie, fill, costes y política de capital comunes | Reglas completas de cada config (16 diferencias) + señales regeneradas | Qué config es mejor | Sí, pero ya no es “el mismo ledger” |

**Regla:** el veredicto de rentabilidad solo puede salir de **C**. B1/B2 sirven para atribuir y reconciliar; A sirve para medir el fill puro. Presentar B1 como “ledger” es el error que hay que evitar.

---

## 5. Algoritmo (pseudocódigo, no ejecutado)

```text
load bars (hash, series_mode, contracts)
load manual DB (mode=ro, query_only=ON) -> 72 trades
load original JSON -> 38 trades
assert hashes, sessions, windows

for arm in (manual, original):
    for trade in arm.trades:
        sig = canonical(trade)
        assert sig.fill_bar_ts > sig.signal_bar_ts
        bar = bars[sig.fill_bar_ts]
        entry = next_open(bar, sig.direction)
        if not valid(entry, sig): record no_fill; continue
        if scope == B1:
            exit_price, exit_ts = trade.exit_price, trade.exit_ts
        else:
            exit_price, exit_ts = simulate_exit(entry, sig.stop, sig.target, sig.qty, bar.ts)
        pnl = gross(entry, exit_price, sig.qty) - fees(sig.qty)
        record(sig, entry, exit_price, exit_ts, pnl)

reconcile B1 sum == 2023.88
reconcile original next_open == 661.44
reconcile manual signal_price arithmetic == 4883.88
compare C on common windows/capital policy
bootstrap by session (seed fixed), report CI/p
```

**Nunca** se recalcula el stop/target como distancia desde la nueva entrada: son niveles absolutos del `meta`. Si se recalcularan, se mezclaría fill con regla de stop.

---

## 6. Adaptadores

### 6.1 Manual DB

- Abrir `profiles/live_8765/yedbot.db` en `mode=ro&query_only=ON`; no escribir WAL/SHM.
- Campos: `id, signal_id, direction, qty, entry_ts, entry_price, exit_ts, exit_price, stop, target, fees, pnl, meta`.
- `meta` es JSON serializado: `trigger_ts, retest_ts, breakout_ts, signal_entry, planned_qty, planned_risk_amount, orb_*, stop_ticks, rr, entry_reference, retest_depth, or_retracement_pct, sl_mode, structural_depth, sl_buffer_ticks, require_recovery_close, direct_entry, gap_stop, contract, expiry`.
- `entry_ts` es la barra de fill bajo `signal_price`; `qty` es la qty compuesta de la cuenta viva; `planned_qty` puede diferir.
- Filtrar `mode='paper'`; conservar los 72.

### 6.2 Original JSON

- `_fresh_original_1x.json`: `trades, aggregate, windows, patch, cost_mult, config_sha256`; `meta.signal_id` es la clave.
- `entry_ts` es la barra de fill bajo `next_open`; `entry_price` ya debería ser `open + slip`.
- `windows` da las 362 sesiones W1–W6; usarlas como calendario, no reconstruirlo.
- `_fresh_original_2x.json` para la paridad 2×.

### 6.3 Emparejamiento

- Intersección actual: **32** `signal_id` comunes; **40** solo manual; **6** solo original.
- En los 32 comunes, stop y target difieren en **32/32**, la qty en **21/32**, `entry_ts` en **25/32** y `exit_ts` en **16/32**.
- Por tanto, “mismo `signal_id`” no es “mismo trade”: para A hay que imponer un stop/target/qty sintéticos comunes; para B2 cada uno conserva los suyos y el delta no es causal por parámetro.

---

## 7. Gates de paridad (si falla uno, no hay comparación)

| Gate | Esperado | Tolerancia |
|---|---|---|
| G0 hashes y dataset | `bars.csv` `1cc455e9…`; config manual `1b981d24…`; original `c6092b31…` | exacta |
| G1 original `next_open` | 38 trades, 661,44, DD 1.967,82, fees 178,56, max_qty 5 | 0,01 USD |
| G2 original 2× | 347,38, DD 2.064,14, fees 357,12 | 0,01 USD |
| G3 aritmética manual | 72 trades, 4.883,88, fees 295,12, qty 238 (con qty/salidas registradas) | 0,01 USD |
| G4 contrafactual entry-only | 2.023,88; impacto 2.860,00; 51 peor / 19 mejor / 2 igual | 0,01 USD |
| G5 harness `next_open` | 1.481,62, DD 2.054,46, fees 262,88, 216 contratos (reset 25k/ventana) | 0,01 USD |
| G6 overlay 2× | manual next 1.014,74 / DD 2.284,92; manual signal 3.954,80 / DD 1.371,14; original 347,38 / 2.064,14 | 0,01 USD |
| G7 identidades por trade | `pnl = gross − fees`; `fees = qty × 1,24`; entry al tick; exit dentro de `[low, high]` salvo gap | exacta |
| G8 serie y contrato | mismo `series_mode` en ambos brazos; contrato/expiry de cada trade | exacta |

**Nota sobre G5:** el harness reinicia 25.000 por ventana; la DB viva es equity continuo. G5 valida el motor, no la comparación con la DB. El puente `333,22` se reporta aparte y no se “arregla” con el reprecio.

---

## 8. Qué parte del overlay actual dejaría de ser aproximada

| Overlay actual | Qué es hoy | Con este diseño | Qué deja de ser aproximado | Qué sigue siendo residual |
|---|---|---|---|---|
| `counterfactual_next_open` = **2.023,88** | Cota superior: mismos 72 trades, misma qty, mismas salidas; solo cambia la entrada | **B1**: identidad exacta del contrafactual; **B2**: ledger con salidas endógenas | La aritmética de entrada y el agregado dejan de ser una cota; el 2.023,88 se reproduce al céntimo | La selección de los 72 trades sigue condicionada al fill `signal_price` |
| Harness `next_open` = **1.481,62** | Re-simula salidas, pero resetea 25k/ventana y usa 216 contratos | **C** con capital continuo común; **B2** con qty registrada | El efecto de salidas (542,26) deja de ser un residual y se descompone | Sin una original viva, sigue siendo un backtest |
| Overlay 2× (1.014,74 / 2.284,92) | Duplica fees/slippage sobre el ledger 1×; no es ledger independiente | Brazo 2× propio, con salidas y qty re-simuladas | Si se ejecuta el brazo, el 2× deja de ser overlay; si solo se duplican costes, sigue siéndolo | El 2× no crea una cuenta viva |
| MOC (9,00 / 6,00) | Coste añadido fuera del neto | Brazo con MOC en el motor | Si se modela en el fill/exit, deja de ser overlay | Si no se modela, sigue fuera del ledger |
| `333,22` live vs harness | Sizing/equity, no fill | Política de capital común en C | Nada por el mero reprecio; se elimina solo si se unifica el sizing | La DB viva seguirá teniendo su propia qty |
| Identidad de fees | `fees = qty × 1,24` | Ya exacta | Nada: no era una aproximación | — |
| `signal_price` vivo | Benchmark no ejecutable | Se conserva como brazo de comparación | Nada: sigue sin ser ejecutable | No se debe presentar como PnL comparable |

**Respuesta corta:** el reprecio exacto convierte el **2.023,88** de “cota superior” en una identidad exacta del contrafactual de entrada (B1) y, si se re-simulan salidas, en un ledger comparable (B2). El **542,26** deja de ser un efecto no explicado. El **2×** y el **MOC** solo dejan de ser overlay si se ejecutan como brazos propios. El **333,22** de sizing y la **selección de trades** no se arreglan con el fill: siguen siendo límites del diseño.

---

## 9. Fases y artefactos (no ejecutados)

| Fase | Salida | Gate |
|---|---|---|
| 0. Congelar | hashes de bars, DB, config, original 1×/2× | G0 |
| 1. Normalizar | `signals_manual.jsonl`, `signals_original.jsonl` | 72/38, `signal_id` único |
| 2. Paridad | `parity_original.json`, `parity_manual.json` | G1–G3 |
| 3. B1 entry-only | `reprice_entry_only.jsonl` | G4 |
| 4. B2 re-simulado | `reprice_manual_next_open.jsonl` | G5/G7 |
| 5. Brazos 2×/MOC | `reprice_2x.json`, `reprice_moc.json` | G6 |
| 6. C estrategia | `compare_c.json` + bootstrap | G8, CI/p |

Cada artefacto lleva SHA-256, ventana, hash de dataset y `series_mode`. Sin HTTP, sin escrituras en `profiles/live_8765`, sin forward.

---

## 10. Límites residuales

- **32/72 y 32/38** señales comunes; 40 solo manuales y 6 solo originales. El emparejamiento no cubre el universo.
- En los comunes, stop/target difieren 32/32 y la qty 21/32: no se puede atribuir el delta a fill sin fijar reglas sintéticas (A).
- **Serie:** manual `adjusted` vs original `raw`; mismo SHA no implica mismos opens. La comparación exacta exige reejecutar un brazo en el modo del otro.
- **Capital:** DB continua vs harness 25k/ventana; el `333,22` no es fill.
- **Selección:** B1/B2 condicionan a los trades registrados; solo C regenera señales, y entonces el “ledger” ya no es el mismo.
- **Original:** es un backtest local, no una cuenta viva; el reprecio no la convierte en forward.
- **Muestra:** W1–W6 in-sample; H1 sellado; sin OOS. Cualquier mejora sigue exigiendo validación fuera de muestra.

---

## 11. Decisión que habilitaría

El diseño no produce un veredicto. Produce la condición para uno:

1. Si **C** con el mismo fill, serie, costes y capital da un delta positivo con IC95% que excluya cero, DD < 2.000 y signo conservado a 2×, hay evidencia para un forward.
2. Si el delta desaparece o cambia de signo, la ventaja del manual era fill/sizing/serie, no estrategia.
3. B1/B2 no se promocionan: son puentes de atribución.

Hasta entonces, la conclusión de la auditoría sigue siendo: **por encima en contabilidad persistida, no concluyente en rentabilidad comparable**.

---

## 12. Referencias

- `reports/auditoria_8765_viva_20261130/audit_facts.json` — métricas y diff congelados.
- `reports/autoloop/fill_audit_8765_20261126.json` — contrafactual 2.023,88 y definición de fill.
- `reports/autoloop/live_manual_vs_original_20261126.json` — harness 1.481,62 / 4.550,66 / 661,44.
- `reports/valoracion_8765_actual_20261129/VALORACION_8765_ACTUAL_VS_ORIGINAL_20261129.md` — puentes 3.069,04 / 820,18 / 333,22 / 542,26 y caveats de overlay.
- `server/execution.py` — `_fill_entry`, `_manage_position`, `_slip`; `server/risk.py::size`; `server/stats.py`.
- `data/bars.csv` — SHA `1cc455e9…`; `docs/protocolo_backtest.lock.json` — SHA `55d898…`.
