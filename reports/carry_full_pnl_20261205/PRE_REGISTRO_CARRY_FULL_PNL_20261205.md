# Pre-registro prospectivo — P&L neto consolidado de carry delta-neutral

**ID:** `CARRY-DN-FULL-PNL-20261205-01`
**Enmienda:** `AMEND-01` — wallet perp de 1× notional y denominador único.
**Estado:** `SIGNED` — firmado el 2026-12-05; pendiente de la fase de datos,
gates y freeze.
**Ejecución autorizada:** **SÍ, con alcance limitado.** La firma autoriza la
fase de datos, la implementación del gate v2, los gates, el freeze y una única
pasada OOS. La pasada OOS sigue condicionada a que v1 y v2 den exit 0 sobre el
manifiesto completo y a que exista el freeze (A7).
**Fecha:** 2026-12-05
**Revisión:** 4 — correcciones de la revisión fresca y umbrales analíticos de
§5.3. **Sin ejecución**: no se descargaron series, no se calculó P&L, basis, DD
ni distancia a liquidación con datos.
**Extiende:** `CARRY-DN-OOS-20261205-01` (pata de funding, GO), sin reemplazar su
veredicto. Este pre-registro añade basis spot/perp, margen, capital total y
liquidación.

---

## 0. Objetivo y alcance

Medir, en una **única pasada OOS pre-registrada**, el P&L neto consolidado de
una posición carry delta-neutral en BTCUSDT:

- **Spot:** long BTCUSDT.
- **Perpetuo:** short BTCUSDT USDⓈ-M.
- **Notional de referencia:** 25.000 USD por pata en la entrada.
- **Wallet perp:** 25.000 USD en margen aislado (1× el notional corto), sin
  transferencias desde spot.
- **Ventana:** `2022-01-01T00:00:00Z` .. `2026-11-30T16:00:00Z`, 5.385 marcas
  de 8 h (00/08/16 UTC). Exclusión estricta de 2026-12 y de cualquier holdout.
- **Una entrada y una salida**, cantidades fijas, **sin rebalanceo**.
- **P&L:** funding sobre el **notional perp de cada marca** + residual de basis
  + costes, con margen inicial, mantenimiento, distancia a liquidación y
  shocks adversos.
- **Capital:** 50.000 USD brutos; todos los porcentajes de retorno y del DD
  máximo se calculan sobre esa base única. Se reportan además el P&L absoluto
  y el rendimiento sobre el notional de pata.

**Lo que este documento NO hace:** no descarga las series definitivas, no
calcula P&L, basis, drawdown ni liquidación con datos, no ejecuta el OOS, no
toca el 8765 ni la DB, no reabre M2 y no modifica la línea 0,22. Los umbrales de
§5.3 son algebraicos y no constituyen resultados.

**Nota de comparabilidad (resumen):** el GO de funding (7.978,08 USD netos,
31,91 % del notional de pata) se calculó con `N × Σrate`, es decir, funding
sobre 25.000 USD **fijos**. Este pre-registro lo corrige a `q_perp × P_t` por
marca, que es la definición contractual del funding. Los dos números **no son
directamente comparables**; la diferencia se reconcilia de forma exacta en
§3.5 y se reporta como línea propia. La corrección no se usa para rescatar el
veredicto: el gate E8 exige que el neto también sea positivo con la definición
antigua. El veredicto de funding ya emitido no se reescribe ni se revoca.

---

## 1. Estrategia fijada

| Elemento | Regla |
|---|---|
| Instrumento | BTCUSDT |
| Spot | Binance Spot, long |
| Perpetuo | Binance USDⓈ-M Futures, short |
| Notional por pata | 25.000 USD al entry |
| Cantidades | `q_spot = N / S_0`; `q_perp = N / P_0`; fijas |
| Rebalanceo | **Ninguno** durante la ventana |
| Entrada | Open de la vela 8 h en `2022-01-01T00:00:00Z` |
| Salida | Open de la vela 8 h en `2026-11-30T16:00:00Z` |
| Funding | Sobre `q_perp × P_t` en cada marca; el corto recibe rate > 0 y paga el negativo |
| Convención de funding | Se incluyen las 5.385 marcas; posición considerada presente en cada timestamp |
| Wallet perp | **25.000 USD**: IM nominal 2.500 (10 %) + 22.500 de colchón efectivo |
| Apalancamiento efectivo perp | **1,00×** (notional 25.000 / wallet 25.000) |
| Margen | **Aislado** en la pata perp; el spot **no** se aporta como colateral |
| Capital total bruto | **50.000 USD** (25.000 spot + 25.000 wallet perp) |
| Coste base | 30 bps round-trip (75 USD) |
| Estrés de coste | 2× = 60 bps (150 USD) |

El IM del 10 % es la etiqueta de margen inicial del venue, **no** el capital
efectivo de la pata: el wallet completo (25.000) respalda el corto, así que el
apalancamiento efectivo es 1,00×. La posición no se rebalancea: la delta neta
en USD se deriva y se reporta. El pre-registro no asume delta neutral perfecta
ni convergencia de basis.

---

## 2. Datos, fuentes y alineación

### 2.1 Funding (sellado)

| Campo | Valor |
|---|---|
| Archivo | `data/carry/funding_btcusdt_8h_2022_2026.csv` |
| SHA-256 | `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3` |
| Bytes | 571.527 |
| Filas | 5.385 |
| Rango | 2022-01-01T00:00:00Z .. 2026-11-30T16:00:00Z |
| Intervalo | 8 h exactas |
| Suma de rates | `0,32212335000000003` |
| Slots negativos | 821 |
| Imputación | Ninguna |
| Manifiesto funding | `MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json` |
| SHA-256 manifiesto | `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408` |
| Pre-registro funding | `PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.json` |
| SHA-256 pre-registro | `989ca8c0a400fb67ccf04c6d18569c224efeaf8854c07efdbd1a1736bd9c72bc` |

El funding ya pasó su gate (C1–C4, exit 0). No se recalcula ni se modifica. La
suma de rates se cita aquí solo para la reconciliación de §3.5.

### 2.2 Klines spot y perp 8 h

Fuente oficial: **Binance Vision**.

Primario mensual:

```
https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/8h/BTCUSDT-8h-YYYY-MM.zip
https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/8h/BTCUSDT-8h-YYYY-MM.zip
```

Meses: `2022-01` .. `2026-11` (59 meses por mercado).

Fallback fijado **antes** de ejecutar: si un mes mensual no existe, se ensambla
ese mes con los archivos diarios 8 h de **todos** sus días:

```
https://data.binance.vision/data/spot/daily/klines/BTCUSDT/8h/BTCUSDT-8h-YYYY-MM-DD.zip
https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/8h/BTCUSDT-8h-YYYY-MM-DD.zip
```

No se usa ninguna otra fuente, API o proxy. El fallback ya es necesario para
**spot 2026-11**: el mensual 8 h devuelve 404 y los diarios 8 h de 2026-11-01 y
2026-11-30 existen y se verificaron. El perp 2026-11 mensual sí existe.

**Regla de fuente por mes:** un mes se toma de **una sola** fuente (mensual o
diario), nunca mezclando ambas. Si falta un diario del mes, se aborta; no se
completa con otra fuente.

Hoy esto implica, como referencia (no como cuota fija del gate): spot = 58
mensuales + 30 diarios = 88 archivos; perp = 59 mensuales = 59 archivos.

### 2.3 Esquema y normalización

Los archivos de Binance Vision tienen particularidades reales ya verificadas:

- **Timestamps en microsegundos** en los archivos spot recientes
  (p. ej. `1790812800000000`), y en **milisegundos** en los antiguos
  (`1640995200000`). Regla: si `open_time >= 10^14` o `close_time >= 10^14`,
  dividir por 1.000. Tras normalizar, todos son enteros de 13 dígitos en ms.
- **Cabecera opcional:** los spot no la llevan; algunos perp sí
  (`open_time,open,...`). El parser detecta y omite la cabecera si el primer
  campo es `open_time`; exige 12 columnas en las filas de datos.
- **Precio usado:** `open` de la vela 8 h cuyo `open_time` es exactamente la
  marca de funding. Es un precio conocido en la marca; no hay look-ahead.
- **Validación OHLC:** `open,high,low,close > 0`; `high >= max(open,close)`;
  `low <= min(open,close)`; `volume >= 0`.
- **Cierre de vela:** `open_time_ms < close_time_ms < open_time_ms + 28.800.000`.
  No se exige un offset exacto: se reporta su distribución.
- **Sin imputación:** cualquier marca faltante, duplicada o desalineada aborta.

Serie canónica por mercado (CSV con cabecera, 5.385 filas):

```
open_time_utc,open_time_ms,open,high,low,close,volume,close_time_ms,source_role,source_file
```

`source_role` es `spot_8h` o `perp_8h`; `source_file` identifica el ZIP
mensual o diario de origen. La procedencia por archivo (URL, SHA-256, bytes,
filas, extremos) se guarda en `KLINES_SOURCES_20261205.json`.

### 2.4 Alineación

- Conjunto de marcas esperado: exactamente las 5.385 del funding.
- Igualdad de conjuntos: ni faltantes ni extras; sin duplicados.
- Espaciado exacto: 28.800.000 ms; alineación UTC 00/08/16.
- Cada marca tiene exactamente una vela spot y una perp con el mismo
  `open_time_ms`.
- Cualquier desalineación no resuelta aborta (A3); no se interpola ni se
  desplaza una serie para “cuadrarla”.

### 2.5 Hashes y estados pendientes

Este borrador **no inventa hashes**. Distingue tres categorías:

| Insumo | Campo | Estado |
|---|---|---|
| `SERIE_SPOT_8H_2022_2026.csv` | `sha256`, `bytes`, `rows` | `null` (PENDING al sellar) |
| `SERIE_PERP_8H_2022_2026.csv` | `sha256`, `bytes`, `rows` | `null` (PENDING al sellar) |
| `KLINES_SOURCES_20261205.json` | `sha256`, `bytes` | `null` (PENDING al sellar) |
| `MANIFEST_CARRY_FULL_PNL_20261205.json` | `sha256` | `null` (PENDING al sellar) |
| `tools/btc_full_pnl_quality_gate.py` (v2) | `sha256` | `null` (PENDING al sellar) |
| Pre-registro firmado | `signed_prereg_sha256` | en `FIRMA_CARRY_FULL_PNL_20261205.json` |

Los `null` son deliberados: un valor inventado o un placeholder textual
(`"PENDING"`) rompería el tipo del campo y el gate. **Ningún `null` puede
permanecer en el manifiesto completo**: v1 hashea todos los `files` y falla si
alguno no coincide o no existe (A2/A7).

Un archivo no puede contener su propio hash. El SHA-256 del pre-registro
firmado se registra en `FIRMA_CARRY_FULL_PNL_20261205.json` y en
`SHA256SUMS`; los **outputs** (freeze, resultados, informe y `SERIE_BASIS`) no
se listan como insumos. El `SHA256SUMS` actual sella el pre-registro firmado y
su firma; se reemplaza en el freeze y no es un freeze de ejecución.

### 2.6 Contrato del manifiesto completo y de los gates v1/v2

El manifiesto completo es un **superconjunto compatible** del manifiesto de
funding, para que v1 corra byte-idéntico. Claves obligatorias:

| Bloque | Claves | Consumidor |
|---|---|---|
| raíz | `schema_version`, `manifest_id`, `created_at`, `instrument`, `window`, `files`, `costs`, `strategy`, `criteria`, `gap_probe`, `alignment`, `margin`, `funding_model` | v1 (las 8 primeras) / v2 |
| `window` | `start`, `end`, `expected_slots = 5385`, `expected_marks = 5385` | v1 C2 / v2 D2–D4 |
| `files[]` | `role`, `path`, `sha256`, `bytes`; `rows` en las series | v1 C1 / v2 D6 |
| roles | `funding_series`, `funding_provenance`, `spot_klines_8h`, `perp_klines_8h`, `klines_provenance` | v1 / v2 |
| `gap_probe` | `start`, `end`, `expected_slots = 71` (2026-10-31T16:00..2026-11-24T00:00) | v1 C2 |
| `costs` | `notional_usd`, `round_trip_bps = 30`, `stress_multiplier = 2`, `components_bps`, `round_trip_usd = 75`, `stress_2x_usd = 150` | v1 (presencia) |
| `criteria` | D1–D7 y E1–E8 con su regla | v1 (presencia) |
| `margin` | `im_rate = 0.10`, `mm_rate = 0.005`, `wallet_usd = 25000`, `shock_pcts`, `liquidation_rule` | v2 |

**Requisitos que v1 impone por código** (verificados sobre
`tools/btc_data_quality_gate.py`, hash `cbd128…`):

1. Existen las 8 claves raíz listadas; si falta una, C1 falla.
2. Existen los roles `funding_series` y `funding_provenance`.
3. **Todos** los `files` existen dentro del workspace, y su SHA-256 y `bytes`
   coinciden. Por tanto, el manifiesto completo no puede llevar series
   pendientes cuando se ejecuta v1.
4. La procedencia de funding declara `imputation.applied == false` y su
   `output.sha256` coincide con el SHA-256 de `funding_series`.
5. El CSV de funding tiene exactamente la cabecera
   `funding_time_utc,funding_time_ms,funding_interval_hours,funding_rate,source,source_file`.
6. `window.expected_slots`, `window.start/end` y `gap_probe.start/end` se usan
   para cobertura y espaciado.

**Contrato de v2** (`tools/btc_full_pnl_quality_gate.py`, a implementar tras la
firma):

- CLI `--manifest <ruta> [--json]`; solo lectura; sin red; exit 0 si y solo si
  pasan D2–D7; salida JSON con `checks` y `result`, igual que v1.
- No modifica archivos ni acepta rutas fuera del workspace.
- Roles únicos en `files` (v1 los colapsa en un dict; v2 exige unicidad).

| ID | Comprobación de v2 |
|---|---|
| D2 | Spot: cabecera canónica exacta; 5.385 filas; `open_time_ms` entero, estrictamente creciente, espaciado 28.800.000; `open_time_utc == ISO(ms)`; `open_time_ms < close_time_ms < open_time_ms + 28.800.000`; OHLC y volumen válidos; `source_role == "spot_8h"`; `source_file` no vacío; sin duplicados |
| D3 | Perp: idéntico con `source_role == "perp_8h"` |
| D4 | `set(spot) == set(perp) == set(funding)`, 5.385 cada uno; sin extras ni duplicados; primera y última marca iguales a `window` |
| D5 | `S_t > 0`, `P_t > 0`, finitos; `|P_t/S_t − 1| <= 0,20` en todas las marcas; se reportan mínimo, máximo y media |
| D6 | SHA-256, bytes y `rows` de todos los `files`; la procedencia declara `imputation.applied == false`, su `output.sha256` coincide con la serie correspondiente y `Σ rows` de sus archivos coincide con las filas canónicas por mercado |
| D7 | Sin imputación: cada fila mapea a un archivo de la procedencia; cada mes está cubierto **exactamente una vez** por una sola fuente; `source_file` casa con `^BTCUSDT-8h-(YYYY-MM\|YYYY-MM-DD)\.zip$` y su mes/fecha coincide con la marca |

**Estado:** el manifiesto completo **no existe todavía**; este documento fija su
esquema y el contrato de v2. La verificación del artefacto (hashes reales,
cobertura, alineación) ocurre en los pasos 3–5 de §7; no se declara PASS aquí.

---

## 3. Modelo de P&L

### 3.1 Cantidades y precios

```
N        = 25.000 USD
q_spot   = N / S_0
q_perp   = N / P_0
S_t, P_t = open spot / open perp en la marca t
notional_perp_t = q_perp * P_t
```

### 3.2 Componentes e identidad de neto

```
Funding_t   = sum_{i=1..t} rate_i * q_perp * P_i        # el corto recibe rate > 0
            = (N / P_0) * sum(rate_i * P_i)
Spot_PnL_t  = q_spot * (S_t - S_0)  = N * (S_t/S_0 - 1)
Perp_PnL_t  = q_perp * (P_0 - P_t)  = N * (1 - P_t/P_0)
Basis_res_t = Spot_PnL_t + Perp_PnL_t
            = N * (S_t/S_0 - P_t/P_0)
```

El funding se devenga **marca a marca** sobre el notional perp de esa marca:
`funding_increment_t = rate_t * q_perp * P_t`. No se usa `N` fijo. El acumulado
se acredita en el wallet perp y no se retira.

La identidad contable del resultado es el cambio de equity total:

```
Neto = E_total,T - 50.000,00
```

y se materializa de dos formas según la rama:

```
sin liquidación:  Neto_T = Funding_T + Basis_res_T - 75,00
con liquidación:  Neto_T = Funding_T + Basis_res_T - 75,00 - W_t*
```

donde `W_t*` es el wallet remanente en la liquidación (`liquidation_wallet_writeoff_usd`).
El término `−W_t*` **no se omite**: al pasar `W_perp → 0` (§4.7) ese valor se
pierde y debe restarse del P&L. `Neto_t` no se define para marcas intermedias:
la serie usa `E_total,t`, que ya lleva los costes provisionados.

### 3.3 Basis en apertura, mantenimiento y cierre

```
basis_t = P_t / S_t - 1
```

- **Apertura:** los precios observados `S_0`, `P_0` fijan el basis inicial y el
  residual de entrada; no se normaliza a cero.
- **Mantenimiento:** en cada marca se valora la posición a `S_t`, `P_t`, se
  acumula el funding sobre `q_perp × P_t` y se recalcula el equity y el margen
  perp. El basis forma parte del mark-to-market; no se difiere al cierre.
- **Cierre:** el residual se realiza con `S_N`, `P_N` observados. No hay
  “convergencia asumida” ni precio teórico.

Se reportan `basis_0`, `basis_N`, mínimo, máximo, media, p5, p95 y la serie
completa en `SERIE_BASIS_20261205.csv`.

### 3.4 Delta drift

Sin rebalanceo, la delta neta en USD es:

```
delta_neto_t = q_spot*S_t - q_perp*P_t = N * (S_t/S_0 - P_t/P_0)
```

Se reporta su máximo absoluto y su signo. No se usa como señal ni se rebalancea.

### 3.5 Comparabilidad con el GO de funding

El GO usó funding sobre notional fijo:

```
F_GO_bruto = N * sum(rate_i) = 25.000 * 0,32212335 = 8.053,08 USD
Neto_GO    = 8.053,08 - 75,00 = 7.978,08 USD   (31,91 % del notional de pata)
```

La definición corregida de este pre-registro es:

```
F_corr = (N / P_0) * sum(rate_i * P_i)
```

La diferencia es exacta y no requiere supuestos:

```
F_corr - F_GO_bruto = (N / P_0) * sum(rate_i * (P_i - P_0))
```

Es decir, el término de covarianza entre el rate y la deriva de precio del
perp. **No se asume su signo ni su magnitud**; se reporta como
`funding_drift_vs_go_usd`. Los costes son idénticos en ambos casos (30 bps /
75 USD), así que la única diferencia es la base del funding.

Reglas de comparabilidad:

- `F_corr` es la cifra contractual y la que entra en E1–E3, E6 y E7.
- `F_GO_bruto` y `Neto_GO` se reportan como referencia y reconciliación; **no**
  se presentan como P&L total ni como base del veredicto consolidado.
- **E8** exige que el neto consolidado también sea positivo sustituyendo
  `F_corr` por `F_GO_bruto`. Si el veredicto depende de la corrección, es
  NO-GO.
- El GO de funding no se reescribe ni se revoca: sigue siendo válido para su
  propia definición (pata de funding con notional fijo).

### 3.6 Atribución anual

```
Neto(año y) = Σ_{t∈y} funding_increment_t
            + [Basis_res(última marca de y) - Basis_res(última marca de y-1)]
            - costes(y)
costes(2022) = 37,50 (entrada spot+perp)
costes(año de salida) += 37,50 (salida spot+perp)
```

En truncación por liquidación, el año de salida es el de la liquidación,
incluye además `−W_t*` (writeoff) y los años posteriores no tienen marcas
(neto 0, no positivo). La suma de los años cuadra con `Neto = E_total final −
50.000`.

---

## 4. Capital, margen y liquidación

### 4.1 Capital total (AMEND-01)

| Componente | USD |
|---|---:|
| Spot long (pagado) | 25.000,00 |
| Wallet perp — margen inicial nominal (10 %) | 2.500,00 |
| Wallet perp — colchón de margen efectivo | 22.500,00 |
| **Wallet perp total** | **25.000,00** |
| **Capital total bruto** | **50.000,00** |
| Provisión de costes en t0 | −75,00 |
| **E_total(0⁻)** | **49.925,00** |

El wallet perp es **1× el notional corto**: cubre ~100 % de una subida del perp
antes del mantenimiento, sin depender de transferencias desde spot. El
apalancamiento efectivo de la pata perp es 1,00×; el IM del 10 % es solo la
etiqueta de margen inicial del venue.

**Denominador único:** todos los porcentajes de retorno neto (1× y 2×) y del
drawdown máximo se calculan sobre `D = 50.000,00 USD` (capital bruto
comprometido). Se reportan además, como auxiliares y sin función de gate: el
P&L absoluto en USD, el retorno sobre el notional de pata (25.000) y el retorno
sobre el equity inicial (49.925).

### 4.2 Wallet y equity (una sola definición)

```
W_0        = 25.000,00 USD
W_t        = W_0 - 37,50 (coste perp round-trip, provisionado en t0)
             + q_perp*(P_0 - P_t) + Funding_t
MM_t       = 0,005 * q_perp * P_t
Liquidación si MM_t >= W_t          # la igualdad liquida
```

En `t0` y antes del primer funding: `W_0 - 37,50 = 24.962,50` y
`MM_0 = 125,00`.
`W_t` es el equity de la pata perp aislada: incluye el colchón, el P&L del
short y el funding acumulado. No hay retiradas, aportes externos ni
cross-margin con el spot. Los 37,50 USD del round-trip perp se provisionan
íntegros en `t0`.

### 4.2.1 Orden de operaciones por marca

Cada marca `t`, de `2022-01-01T00:00Z` a `2026-11-30T16:00Z`, se procesa en
este orden, sin ambigüedad:

1. **Marcar a mercado** con `S_t`, `P_t` (open de la vela 8 h).
2. **Devengar funding**: `funding_t = rate_t * q_perp * P_t`, acreditado en el
   wallet perp.
3. **Actualizar** `W_t = 24.962,50 + q_perp*(P_0 - P_t) + F_t`.
4. **Calcular** `MM_t = 0,005 * q_perp * P_t`.
5. **Comprobar liquidación**: si `MM_t >= W_t`, registrar la fila con
   `liquidation_flag = 1` (wallet antes del writeoff), aplicar §4.7 y terminar
   la serie. **No se evalúan shocks en esa marca.**
6. **Si sigue viva**, calcular `x_t` y los shocks +5/10/20/30 % con `W_t`
   congelado y el spot constante.
7. **Registrar** la fila con `liquidation_flag = 0`.
8. **En `T`**: si no hubo liquidación, cerrar ambas patas al open. El coste de
   salida ya está provisionado. Si la comprobación de liquidación dispara en
   `T`, prevalece la rama §4.7 (no hay cierre normal).

Consecuencias del orden:

- El funding se acredita **antes** de comprobar margen, porque se liquida en el
  timestamp; el shock se aplica **después**, con el funding congelado.
- En `t = 0` la entrada y el primer funding coinciden: `E_total(0⁻) = 49.925,00`
  (post-coste, pre-funding) y `E_total(0⁺) = 49.925,00 + funding_0`. El valor
  `x_0 = 98,86 %` de §4.3 es la referencia en `0⁻`; `liq_distance_at_entry_pct`
  se reporta en `0⁺`, con el funding ya acreditado.
- Una marca con `MM_t >= W_t` no genera fila posterior: la serie se trunca ahí.

### 4.3 Distancia a liquidación

Para un short, la distancia `x_t` es la subida relativa del perp (spot
constante, funding congelado) que iguala wallet y mantenimiento:

```
W_t - q_perp*P_t*x = MM_rate * q_perp*P_t*(1 + x)

x_t = ( W_t/(q_perp*P_t) - MM_rate ) / (1 + MM_rate)
```

Si `x_t <= 0`, la posición ya está en o por debajo del mantenimiento. Se
reporta `min_t x_t`, `x_t` en la entrada y la marca del mínimo.

Referencia en `0⁻`, sin funding y con el coste perp provisionado:

```
W_0 - 37,50 = 24.962,50 USD = 99,85 % del notional
x_0 = (0,9985 - 0,005) / 1,005 = 98,86 %
```

Sin funding, el perp tendría que subir **+98,86 %** sobre la entrada para
liquidar. Con funding acumulado el umbral sube; ver §4.8 y §5.3.

### 4.4 Shocks adversos predefinidos

En **cada** marca se aplica una subida instantánea del **perp sobre su propio
precio de la marca**, con el spot constante y el funding congelado:

```
P_t(x) = P_t * (1 + x),  x ∈ {5 %, 10 %, 20 %, 30 %}
```

No son subidas “relativas al spot”: son shocks de basis que ensanchan `P/S`.
Se reporta en cuál se produce liquidación. E5 exige que **+5 % no liquide** en
ninguna marca viva (antes de una liquidación); +10/20/30 % son diagnóstico y no
se usan para ajustar parámetros.

En `0⁻` (sin funding) sobreviven los cuatro: con +30 %,
`W = 17.462,50` frente a `MM = 162,50`. El límite sin funding es +98,86 %.

### 4.5 Costes y su asignación

| Componente | bps | USD |
|---|---:|---:|
| Spot taker entrada | 5 | 12,50 |
| Perp taker entrada | 5 | 12,50 |
| Spot taker salida | 5 | 12,50 |
| Perp taker salida | 5 | 12,50 |
| Slippage 2 bps × 4 patas | 8 | 20,00 |
| Redondeo conservador | 2 | 5,00 |
| **Total** | **30** | **75,00** |

Asignación: 37,50 USD a la pata spot y 37,50 USD a la perp; en la perp, 18,75
USD al entry y 18,75 al exit. El estrés 2× es 60 bps / 150 USD. Ningún
componente se cambia después de ver resultados.

### 4.6 Drawdown

```
E_spot,t   = q_spot*S_t - 37,50
E_total,t  = E_spot,t + W_t
DD_$       = max_{s<=t}(E_total,s) - E_total,t
DD_%       = DD_$ / 50.000,00
```

En `0⁻` (post-coste, pre-funding):
`E_total = 25.000 − 37,50 + 25.000 − 37,50 = 49.925,00`. La primera fila
registrada es `0⁺` e incluye `funding_0`; el peak del DD se inicializa en esa
primera fila. El DD se calcula sobre la curva mark-to-market de cada marca, no
solo sobre el resultado final. El umbral de E3 es 5.000 USD (10 % de 50.000).

### 4.7 Liquidación y truncación (regla pre-registrada)

Si en la marca `t*` se cumple `MM_t* >= W_t*`:

- El perp se cierra en `P_t*`. Se asume **pérdida del wallet remanente**
  (incluido el colchón hasta MM): `W_t* → 0`. Es la convención conservadora;
  no se modela el fondo de seguro ni un precio de bancarrota mejor.
- El spot se vende en `S_t*` (el coste de salida ya está provisionado). La
  cobertura está rota: mantener el spot sería una posición distinta.
- `E_final = q_spot*S_t* - 37,50`; no se computa P&L después de `t*`.
- **El neto se toma de la identidad de equity**: `Neto = E_final − 50.000`, que
  equivale a `Funding + Basis_res − 75 − W_t*`. El término
  `−W_t*` (`liquidation_wallet_writeoff_usd`) se reporta y **no se omite**.
- Se reporta `liquidation_event = true`, `liquidation_mark_utc`,
  `marks_survived`, `wallet_at_liquidation`, `liquidation_wallet_writeoff_usd`,
  `liquidation_pnl_pct_over_entry` y `liquidation_basis_pct`.
- **E3, E4 y E5 fallan** (E3 exige además ausencia de truncación) y el
  veredicto es **NO-GO**, sin reoptimizar.
- **No es un aborto**: A1–A7 no aplican. La liquidación no se oculta ni se
  re-ejecuta con otro capital.

Una liquidación no implica necesariamente un neto negativo: el spot puede
haber subido más de lo que se pierde en el wallet. Se reporta el neto tal cual;
lo que falla es la sostenibilidad del margen, no la aritmética.

### 4.8 Viabilidad del margen (AMEND-01)

Con `W_0 − 37,50 = 24.962,50` (99,85 % del notional), la condición de
liquidación sin funding es:

```
(25.000 - 37,50) + 25.000*(1 - r) + F = 0,005*25.000*r
r* = (49.962,50 + F) / 25.125
```

que normalizada por `N` es `r* = (1,9985 + f)/1,005` (§5.3).
Con `F = 0`: `r* = 1,9886` → el perp puede subir **+98,86 %** antes de
liquidar. Con funding acumulado `F`, el umbral sube de forma monótona; su
cuantía depende de la trayectoria y se reporta.

Esto hace de E4 un test real: la distancia `x_t` se comprime a medida que el
perp sube, y el gate exige `x_t > 5 %` en **todas** las marcas. AMEND-01 no
garantiza el GO; solo elimina la truncación trivial que producía el colchón de
la revisión 2. Si el perp sube lo suficiente, la liquidación sigue siendo
posible y el veredicto será NO-GO.

No se añaden aportes externos, rebalanceo ni cross-margin con el spot. Si el
resultado es NO-GO por margen, no se re-ejecuta con otro capital.

---

## 5. Gates

### 5.1 Datos (D1–D7)

| ID | Regla | Herramienta |
|---|---|---|
| D1 | Gate v1 sobre el **manifiesto completo**: 8 claves raíz, roles `funding_series` y `funding_provenance`, SHA-256 y bytes reales (sin `null`) para todos los archivos, `imputation.applied == false`, `output.sha256` coincidente, cabecera exacta de 6 columnas y `expected_slots`/`gap_probe` en PASS (exit 0) | `tools/btc_data_quality_gate.py` (v1, hash `cbd128…`) |
| D2 | Spot 8 h: cabecera canónica, 5.385 filas, espaciado 28.800.000 ms, `close_time` dentro de la vela, OHLC y volumen, sin duplicados | `tools/btc_full_pnl_quality_gate.py` (v2) |
| D3 | Perp 8 h: idéntico a D2 con `source_role = perp_8h` | v2 |
| D4 | Igualdad de conjuntos spot/perp/funding: 5.385/5.385/5.385, sin extras ni duplicados | v2 |
| D5 | `S_t>0`, `P_t>0`, finitos; `|basis_t| <= 0,20` en todas las marcas | v2 |
| D6 | Hashes, bytes y rows reales; procedencia con `imputation.applied == false` y `output.sha256` de cada serie | v1 + v2 |
| D7 | Sin imputación: cada fila trazable a un archivo; cada mes cubierto exactamente una vez por una sola fuente | v2 |

**Ambos gates deben devolver exit 0.** v1 se mantiene byte-idéntico
(`cbd128…`) y recorre y hashea todos los `files`, así que exige que las series
spot/perp ya estén selladas. Si cualquiera falla: **ABORT**, sin OOS.

### 5.2 Económicos (E1–E8)

| ID | Regla | Base |
|---|---|---|
| E1 | Retorno neto 1× > 0 sobre capital total | 30 bps; D = 50.000 |
| E2 | Retorno neto 2× > 0 sobre capital total | 60 bps / 150 USD |
| E3 | DD máximo total <= 10,00 % sobre capital total **y sin truncación por liquidación** | D = 50.000 (5.000 USD) |
| E4 | Distancia mínima a liquidación > 5,00 % en toda la ventana | margen aislado, `x_t` |
| E5 | Sin liquidación con shock de basis +5 % en ninguna marca viva; se reportan +10/20/30 % | perp +5 %, spot plano |
| E6 | >= 3 de 5 años calendario con neto > 0 | 2022–2026, §3.6 |
| E7 | Funding acumulado neto > 0: `F_corr − 75,00 > 0` | pata de funding |
| E8 | Retorno neto 1× > 0 con `F_GO_bruto` (definición antigua) | D = 50.000 |

El umbral de E4 es **estricto** (`x_t > 0,05`): con `MM_t = W_t` la posición ya
liquida, así que un `>=` en E4 contradiría a E5 justo en el borde del 5 %. La
equivalencia exacta entre E4 y E5 se demuestra en §5.3.

E7 se evalúa neto de la provisión de costes (75 USD), igual que el `Neto_GO` de
7.978,08 USD, para que la comparación con el GO sea directa. Se reporta también
el funding bruto.

E8 existe para que la corrección de la base de funding no sostenga el
veredicto por sí sola: si el neto solo es positivo con la definición corregida
y no con la del GO, el resultado es **NO-GO**.

**Decisión:** si D1–D7 y E1–E8 pasan → `GO_ECONOMIC` (solo OOS; **no**
autoriza live). Si falla cualquier E → `NO-GO`, sin reoptimizar. Si falla
cualquier D o se dispara un aborto → `ABORT`, sin veredicto económico.

### 5.3 Umbrales analíticos de los gates (sin datos)

Definiciones normalizadas por `N = 25.000`:

```
r_t = P_t / P_0            múltiplo del perp
s_t = S_t / S_0            múltiplo del spot
f_t = F_t / N              funding acumulado normalizado
b_t = s_t - r_t            residual de basis normalizado
w_t = W_t / N = 1,9985 - r_t + f_t
```

La constante `1,9985` es `1 − 0,0015 (coste perp / N) + 1 (notional)`.

| Gate | Tipo | Umbral analítico | Lectura |
|---|---|---|---|
| E1 | terminal | `s_T − r_T > 0,003 − f_T` | el residual de basis debe superar 0,3 % del notional menos el funding normalizado |
| E2 | terminal | `s_T − r_T > 0,006 − f_T` | ídem con 150 USD de coste |
| E7 | terminal | `f_T > 0,003` | funding acumulado > 75 USD |
| E8 | terminal | `s_T − r_T > −0,31912335` | el basis no puede comerse el 31,91 % de funding del GO |
| E4 | pathwise | `r_t < (1,9985 + f_t)/1,05525` | equivale a `x_t > 5 %` |
| E5 | pathwise | idéntico a E4 | el shock +5 % es exactamente `x_t > 5 %` |

**E1 ∧ E8 (condición terminal combinada):**

```
b_T > max(0,003 - f_T, -0,31912335)
```

E8 es el umbral dominante si y solo si `f_T > 0,32212335 = f_GO`, es decir,
cuando la corrección de la base de funding eleva el funding por encima del
total del GO. Si `f_T < f_GO`, manda E1.

**E4 y E5 son la misma condición.** Derivación: un shock de +5 % en la marca
`t` resta `0,05·N·r_t` al wallet y eleva el mantenimiento a
`0,00525·N·r_t`; sobrevive si `w_t > 0,05525·r_t`, es decir
`r_t < (1,9985 + f_t)/1,05525`, exactamente el umbral de `x_t > 5 %`. Por eso
E4 es estricto: en el borde, el shock liquida.

**E4 frente a liquidación:**

```
r_E4,t  = (1,9985 + f_t) / 1,05525
r_liq,t = (1,9985 + f_t) / 1,005
r_E4,t  < r_liq,t
```

E4 falla **antes** de que la posición liquide; el margen entre ambos umbrales
es del orden del 5 %.

Referencias numéricas (sin datos):

| `f_t` | `r_E4` | `r_liq` |
|---|---:|---:|
| 0 | 1,8939 | 1,9886 |
| `f_GO = 0,32212335` | 2,1991 | 2,3091 |

`f_t` puede ser negativo (821 slots de funding negativo en la serie sellada);
en ese caso ambos umbrales bajan. Los umbrales son algebraicos: no se descargó
ninguna serie ni se ejecutó el OOS para obtenerlos.

**Alcance:** E1/E2/E7/E8 son terminales (solo la última marca); E4/E5 son
pathwise (todas las marcas vivas); E6 es anual. Los umbrales de esta sección
suponen la rama sin liquidación. Si hay liquidación, el neto se toma de la
identidad de equity (§3.2) y el veredicto ya es NO-GO por E3/E4/E5.

---

## 6. Abortos automáticos

| ID | Condición | Efecto |
|---|---|---|
| A1 | D1–D7 falla | ABORT; no se ejecuta el OOS |
| A2 | Corrupción de archivo: hash, bytes o filas no coinciden; o queda un `null`/placeholder en el manifiesto | ABORT |
| A3 | Desalineación de timestamps no resuelta | ABORT |
| A4 | Error aritmético de margen o contabilidad: `q_perp<=0`, `S_t<=0`, `P_t<=0`, `MM_rate<=0`, `MM_rate>=IM_rate`, `MM_t` no finito, `W_t`/equity no finita | ABORT |
| A5 | Cambio post-hoc de reglas, umbrales, costes, ventana o fuente | ABORT y anulación del pre-registro |
| A6 | Se toca 8765, config viva, DB viva u holdout (violación de solo lectura) | ABORT y reporte de incidente |
| A7 | Ejecución sin firma, sin freeze o sin ambos gates PASS | ABORT |

**A4 no incluye** `MM_t >= W_t`: eso es una liquidación, es decir, un resultado
económico válido (§4.7), no un modelo inválido. Un error de datos o de
contabilidad sí es aborto: no se fabrica un resultado.

---

## 7. Secuencia de ejecución

1. **Firma** de este pre-registro con `AMEND-01` y cálculo de su SHA-256.
   **Completada el 2026-12-05**: hashes en
   `FIRMA_CARRY_FULL_PNL_20261205.json`.
2. Descarga de los 59 meses spot/perp 8 h; fallback diario para los meses
   mensuales ausentes (hoy: spot 2026-11).
3. Construcción de las series canónicas, `KLINES_SOURCES_20261205.json` y
   `MANIFEST_CARRY_FULL_PNL_20261205.json` con **hashes, bytes y filas reales**
   y **sin ningún `null`**.
4. Implementación de `tools/btc_full_pnl_quality_gate.py` (v2) según §2.6 y
   sellado de su hash.
5. Ejecución de **v1** y **v2** sobre el manifiesto completo; ambos deben dar
   exit 0.
6. `FREEZE_CARRY_FULL_PNL_20261205.json`: hashes del pre-registro firmado,
   manifiesto, series, procedencia y gates. Sin este freeze no se ejecuta.
7. Una única pasada de `scripts/run_carry_full_pnl_20261205.py`.
8. Resultados, serie de basis y sellado final.

**Reglas de ejecución:** una pasada, `stop_on_first_failure=true`,
`no_tuning=true`, `no_rerun_after_failure=true`. No se cambia ningún parámetro
tras ver P&L, DD, basis, margen o el desglose anual.

---

## 8. Salidas

- `RESULTADOS_CARRY_FULL_PNL_20261205.json`: neto, funding sobre notional perp,
  reconciliación con el GO (`funding_drift_vs_go_usd`), residual de basis,
  costes, retorno sobre capital total (50.000) con auxiliares sobre notional de
  pata y equity inicial, DD, margen, distancia a liquidación, shocks,
  truncación, writeoff, desglose anual, gates y decisión.
- `INFORME_CARRY_FULL_PNL_20261205.md`: informe legible con la misma evidencia.
- `SERIE_BASIS_20261205.csv`, 5.385 marcas (o hasta `t*` si hay liquidación):

  ```
  open_time_utc,open_time_ms,S_t,P_t,basis_t,perp_notional_usd,funding_rate,
  funding_increment_usd,funding_cum_usd,spot_pnl_usd,perp_pnl_usd,
  basis_residual_usd,wallet_usd,mm_usd,equity_total_usd,liq_distance_pct,
  liquidation_flag
  ```

  Permite auditar marca a marca que el funding se aplicó sobre `q_perp × P_t` y
  no sobre 25.000 fijos, y dónde se truncó la serie.
- `FREEZE_CARRY_FULL_PNL_20261205.json` y `SHA256SUMS` (reemplaza el sello
  actual).

Campos obligatorios del resultado: `funding_on_perp_notional_usd`,
`funding_gross_usd`, `funding_net_usd`, `funding_fixed_notional_go_usd`,
`funding_drift_vs_go_usd`, `funding_first_mark_usd`, `spot_pnl_usd`,
`perp_pnl_usd`, `basis_residual_usd`, `costs_1x_usd`, `costs_2x_usd`,
`net_1x_usd`, `net_2x_usd`, `return_on_capital_pct` (D = 50.000),
`return_on_leg_notional_pct` (25.000, auxiliar),
`return_on_initial_equity_pct` (49.925, auxiliar), `dd_usd`,
`dd_pct_capital`, `wallet_perp_usd`, `effective_leverage_perp`,
`wallet_min_usd`, `mm_max_usd`, `liq_distance_min_pct`,
`liq_distance_at_entry_pct`, `shocks`, `liquidation`,
`liquidation_wallet_writeoff_usd`, `yearly`, `gates`, `decision`.

---

## 9. Limitaciones

- Precios de **open de velas 8 h**, no order book ni fills reales; slippage
  fijo de 2 bps por pata, sin impacto ni cola.
- Sin fills parciales, latencia, ADL, fondo de seguro ni riesgo de contraparte.
- El funding se aplica sobre `q_perp × P_t` usando el **open de la vela 8 h**
  como proxy del mark price en el timestamp de funding. Binance usa el mark
  price de ese instante; el open es el precio observado más cercano y no hay
  look-ahead, pero no es el mark exacto.
- La primera marca (`2022-01-01T00:00Z`) coincide con la entrada y se incluye
  por convención; su efecto se reporta aislado en `funding_first_mark_usd`.
- Margen **aislado** en la pata perp; el spot no se aporta como colateral. Un
  modelo cross-margin daría otra distancia, pero no se usa para el veredicto.
- El wallet perp de 25.000 da un apalancamiento efectivo de 1,00×; cubre ~100 %
  del notional corto, pero **no** una subida del perp superior a ~+98,9 % sin
  funding. Con funding el umbral sube, pero sigue siendo finito.
- Cantidades fijas y **sin rebalanceo**: la delta neta deriva con el basis.
- La truncación por liquidación es un resultado pre-registrado (§4.7): si
  ocurre, la ventana medida es más corta que 2022–2026, E3/E4/E5 fallan y el
  wallet remanente se pierde (writeoff).
- Los umbrales de §5.3 son algebraicos y no constituyen resultados; no se usó
  ninguna serie para derivarlos.
- Sin impuestos, comisiones de retirada, funding de spot ni coste de
  oportunidad del colateral.
- El mes spot 2026-11 se ensambla desde diarios; si algún diario falta en la
  ejecución, A1/A3 aborta. No se imputa.
- El resultado es un **OOS backtest pre-registrado**, no una autorización de
  despliegue.

---

## 10. Aislamiento

- **8765:** PID 16016 intacto; sin llamadas, sin órdenes, sin reinicio.
- **Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **DB viva y holdout:** no se abren ni se escriben.
- **Forward paper `2026-12-01_p1_filter025`:** proceso independiente ya activo
  (panel 8775/8776); no se tocó ni se escribió. Sus archivos aparecen
  modificados en `git status`; el `autorun_state` indica que su supervisor
  está activo. Esta tarea no los escribió.
- **M2:** detenido bajo A4; no se reabre ni se re-puntúa E4.
- **Línea 0,22:** cerrada (15m y 1h); no se reconstruye.
- **HEAD:** `58beff9`, sin commit nuevo.
- **Commits:** ninguno automático.

---

## 11. Firma

Firmado el 2026-12-05. La firma cubre el método completo de este documento,
incluida `AMEND-01` y los umbrales de §5.3. El SHA-256 del pre-registro firmado
se registra en `FIRMA_CARRY_FULL_PNL_20261205.json` y en `SHA256SUMS`: un
archivo no puede contener su propio hash sin invalidarlo.

Al firmar se aceptan, además del método, tres consecuencias explícitas:

1. El funding se calcula sobre el notional perp de cada marca, no sobre 25.000
   USD fijos (§3.2, §3.5).
2. El wallet perp es de 25.000 USD (IM nominal 2.500 + 22.500 de colchón), con
   apalancamiento efectivo 1,00× y capital total de 50.000 USD; todos los
   porcentajes se miden sobre esa base única (§4.1).
3. La liquidación ocurre si `MM_t >= W_t`; sin funding, el perp tendría que
   subir ~+98,86 % sobre la entrada. Si ocurre, la serie se trunca, el wallet
   remanente se pierde y el veredicto es NO-GO, sin aportar capital adicional
   ni rebalancear (§4.7, §4.8).

```
Firma: yescobard76  (operador; estampada con autorización expresa del 2026-12-05)
Nombre: yescobard76
Fecha:  2026-12-05
SHA-256 del pre-registro firmado: ver FIRMA_CARRY_FULL_PNL_20261205.json
SHA-256 del manifiesto completo:  pendiente de la fase de datos (se fija en el freeze)
SHA-256 gate v1 / v2:             cbd1286cdb25ba056cf999718d3166d4a4886a234624901e38e33b2b4644c99a / pendiente (se fija en el freeze)
```

---

## Anexo A — Verificación de disponibilidad previa (sin P&L)

| Comprobación | Resultado |
|---|---|
| Funding gate v1 sobre manifiesto congelado | **PASS (exit 0)**: 5.385/5.385, 8 h, sin imputación |
| Spot 8 h mensual 2022-01 | OK (93 filas; timestamps ms) |
| Spot 8 h mensual 2026-10 | OK (93 filas; timestamps µs) |
| Spot 8 h mensual 2026-11 | **404** (mensual ausente) |
| Spot 8 h diario 2026-11-01 | OK (3 filas; µs) |
| Spot 8 h diario 2026-11-30 | OK (3 filas; µs) |
| Perp 8 h mensual 2026-11 | OK (90 filas + cabecera) |
| Perp 8 h diario 2026-11-30 | OK (3 filas + cabecera) |

Estas comprobaciones solo miraron disponibilidad y esquema. **No se calculó
ningún P&L, basis, retorno, drawdown ni distancia a liquidación.**

## Anexo B — Hashes conocidos

| Artefacto | SHA-256 |
|---|---|
| Funding CSV | `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3` |
| Funding provenance | `3261297dc5247a34ea00b1b0257efa8a169c8868aa0a9772099a8b9a617a19ff` |
| Funding manifest | `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408` |
| Funding prereg | `989ca8c0a400fb67ccf04c6d18569c224efeaf8854c07efdbd1a1736bd9c72bc` |
| Gate v1 | `cbd1286cdb25ba056cf999718d3166d4a4886a234624901e38e33b2b4644c99a` |
| Pre-registro (revisión 4, firmado) | en `FIRMA_CARRY_FULL_PNL_20261205.json` y `SHA256SUMS` |
| Gate v2 / manifiesto / series | pendientes de la fase de datos |

## Anexo C — Correcciones de la revisión 2 (ojos frescos)

| # | Incoherencia detectada | Corrección |
|---|---|---|
| 1 | `Funding_t = N × Σrate` aplicaba funding a 25.000 USD fijos, no al notional perp (`q_perp × P_t`) | Fórmula corregida por marca y acumulada; reconciliación exacta con el GO en §3.5; campo `funding_increment_usd` en la serie |
| 2 | La reserva de la revisión 2 no tenía función: no entraba en el equity perp, solo en el denominador | La reserva pasa al wallet perp como colchón de margen (superado por AMEND-01) |
| 3 | El equity total no descontaba el coste de salida perp (18,75 USD): el DD arrancaba 18,75 por encima | Los 75 USD se provisionan íntegros en `t0` |
| 4 | “Una liquidación no es un aborto”, pero no se definía qué pasaba después | §4.7: cierre de ambas patas, wallet → 0, truncación, E3/E4/E5 fallan, NO-GO |
| 5 | Shocks descritos como “relativos al spot” pero formulados como `P_t(1+x)` | Referencia fijada: perp sobre su propio precio, spot constante, funding congelado |
| 6 | El GO de funding y el P&L consolidado se podían comparar de forma engañosa (el GO ya venía neto de 75 USD) | §3.5 con bruto/neto del GO y `funding_drift_vs_go_usd`; E8 como gate de robustez |
| 7 | A4 trataba `MM>=equity` como error de modelo | A4 corregido: `MM_t >= W_t` es liquidación (resultado), no aborto |
| 8 | No se especificaba el esquema que exigen v1/v2; v1 hashea **todos** los `files` | §2.6 con claves, roles y comprobaciones D2–D7, más los requisitos de código de v1 |
| 9 | `rows`/`bytes` como `"PENDING"` rompían el tipo; el freeze figuraba como insumo | `null` tipado, freeze como output, sin auto-hash, y regla “ningún `null` en el manifiesto” |
| 10 | La primera marca coincide con la entrada y no se declaraba | Convención explícita y campo `funding_first_mark_usd` |

## Anexo D — AMEND-01 (revisión 3)

| # | Cambio | Efecto |
|---|---|---|
| 1 | Wallet perp 5.250 → **25.000** (IM nominal 2.500 + colchón 22.500); capital total 30.250 → **50.000** | `E_total(0⁻) = 49.925,00`; el colchón cubre ~100 % del notional corto |
| 2 | Apalancamiento efectivo 10× → **1,00×** | El IM del 10 % queda como etiqueta del venue; el capital efectivo es el wallet completo |
| 3 | Distancia de entrada 20,25 % → **98,86 %** | Sin funding, el perp debe subir +98,86 % para liquidar; E4 (>5 % en toda la marca) pasa a ser el test real |
| 4 | Denominador único **50.000** para retorno 1×/2× y DD | Se reportan además USD absolutos, retorno sobre notional de pata (25.000) y sobre equity inicial (49.925), sin función de gate |
| 5 | E3 incorpora “sin truncación”; E4 se define estricto (`>5 %`); E7 pasa a `F_corr − 75 > 0` | E4 deja de contradecir a E5 en el borde del 5 %; E7 queda comparable con el `Neto_GO` de 7.978,08 |
| 6 | Shocks +5/10/20/30 % sobre el nuevo wallet | Los cuatro sobreviven en `0⁻` sin funding (+30 %: `W = 17.462,50` vs `MM = 162,50`); el límite sin funding es +98,86 % |

## Anexo E — Revisión 4 (revisión fresca y umbrales)

| # | Hallazgo | Corrección |
|---|---|---|
| 1 | La ecuación de `r*` en §4.8 usaba 25.000 en vez de 24.962,50 (omitía el coste perp), aunque el resultado citado sí lo incluía | Ecuación corregida a `(25.000 − 37,50) + 25.000(1−r) + F = 0,005·25.000·r`; `r* = (49.962,50 + F)/25.125`, y su forma normalizada en §5.3 |
| 2 | La rama de liquidación decía “`W_perp → 0`” pero el P&L no restaba el wallet remanente, y la atribución anual tampoco | Identidad `Neto = E_total,T − 50.000`; término `−W_t*` explícito en §3.2, §3.6 y §4.7; campo `liquidation_wallet_writeoff_usd` |
| 3 | No había orden de operaciones por marca: no se sabía si el funding se acredita antes o después de comprobar margen, ni cuándo se evalúan los shocks | §4.2.1: marcar → funding → wallet → MM → liquidación → shocks → registrar → cierre en `T`; si liquida en `T`, prevalece §4.7 |
| 4 | `E_total(0) = 49.925` chocaba con acreditar funding en la primera marca | `E_total(0⁻) = 49.925,00` (post-coste, pre-funding) y `E_total(0⁺) = 49.925,00 + funding_0`; `x_0` de referencia es `0⁻` y `liq_distance_at_entry_pct` se reporta en `0⁺` |
| 5 | E4/E5 se presentaban como dos gates distintos; el borde del 5 % era una afirmación sin demostración | Derivación en §5.3: E5 ⇔ `x_t > 5 %` ⇔ E4 estricto, con los mismos umbrales |
| 6 | `Neto_t` restaba los 75 USD en cualquier marca, como si se cerrara en cada una | `Neto_T` definido en cierre o liquidación; la serie usa `E_total,t`, que ya lleva los costes provisionados |
| 7 | A4 incluía `MM_t > q_perp·P_t`, imposible con `MM_rate < 1`, y no rechazaba `MM_rate <= 0` | A4: se añade `MM_rate <= 0` y se elimina la condición inalcanzable |
| 8 | El Anexo D citaba el shock +30 % “en la entrada” sin aclarar que era sin funding | Añadido “`0⁻`, sin funding” |
| 9 | La serie no permitía distinguir la fila de liquidación | Columna `liquidation_flag` (17 columnas) |
