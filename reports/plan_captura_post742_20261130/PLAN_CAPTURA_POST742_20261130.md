# Plan de captura forward post-742 — `retr30` L/R

**ID:** `PLAN-CAPTURE-POST742-20261130`  
**Fecha:** 2026-11-30  
**Hipótesis:** `H-FWD-RETR30-02`  
**Muestra:** `POST_742`  
**Estado:** `plan_prepared_not_executed`  
**`can_execute`:** `false`  
**`execution_authorized`:** `false`  
**`window_created`:** `false`  
**`capture_started`:** `false`  
**`forward_executed`:** `false`  
**Preflight 2×:** `not_run` — ver `PREFLIGHT_2X_POST742_20261130.md`

> Este documento es una **especificación operativa**, no un T0 ni una
> autorización. No crea ventana, feed, perfiles lanzables, CSV, DB ni
> `analysis.json`. No ejecuta forward, replay, backtest ni paper. No consulta
> el 8765 por HTTP, no abre su DB y no modifica su configuración. No hace
> commit ni push.
>
> **Hoy el resultado es NO-GO.** La captura no puede empezar: P6 sigue
> abierto, la muestra sigue `UNCLAIMED`, el código de captura rechaza
> `2029-12-17` y el calendario de contratos solo llega a `Z26`.

---

## 0. Respuesta corta

La captura prevista es una ventana forward **posterior y disjunta** de la
ventana de 742:

| Elemento | Valor |
|---|---|
| `window_id` | `RETR30-2029-12-03-A` |
| Warm-up | `2029-12-03` → `2029-12-14`, **excluido** |
| Inicio evaluable | `2029-12-17` |
| Sesiones evaluables | **1.287** |
| Fin | al completar la **1.287.ª sesión elegible**; sin fecha fija |
| Bloques | F1–F6 = **214 / 215 / 214 / 215 / 214 / 215** |
| Feed canónico | `data/forward/RETR30-2029-12-03-A/capture/bars_forward.csv` |
| Brazos | L (`0,382`) y R (`0,30`), mismo feed y `next_open` |
| Coste primario | 1× `0,62` USD/lado + 1 tick; 2× `1,24` USD/lado + 2 ticks; MOC 0; misma qty |
| Estado de la ruta | **`WINDOW_ABSENT`** — no existe |

La fecha de fin **no se fija por calendario**. La aritmética de sesiones de
trading de este repositorio sitúa la 1.287.ª sesión alrededor de
`2035-02-02`, pero es solo una estimación: los rolls excluidos y los festivos
pueden desplazarla. El contrato de captura debe cubrir el fin real, no truncar
la muestra para encajar en una fecha.

**La ventana no se crea en este acto.** Este plan solo fija qué se hará
después de resolver P6, el código y el preflight 2×.

---

## 1. Autoridades y estado de partida

| Elemento | Valor / ruta | Estado |
|---|---|---|
| Lock de hipótesis | `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | `pre_registered_not_executed`, `can_execute=false` |
| Registro de muestra | `reports/decision_medicion_ledger_20261130/sample_allocation_registry_20261130.json` | `POST_742` = `RESERVED_NOT_EXECUTED`, `UNCLAIMED` |
| Reclamación | `reports/reclamacion_post742_20261130/claim_post742_retr30_20261130.json` | `proposed_not_effective`, `proposal_only=true` |
| Fase 0 | `reports/fase0_retr30_20261130/FASE0_RETR30.json` | `phase0_prepared_not_executed`; suite 15/15; verificador 56/56 |
| Coste 2× | `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `frozen`; `validation=designed_not_executed`; `live_authorization=false` |
| Lock competidor 2×2 | `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json` | misma muestra; **no ejecutado** |
| Config viva 8765 | `profiles/live_8765/config.json` | SHA-256 `1b981d24…f81c`; no tocada por este acto |
| Ventana post-742 | `data/forward/RETR30-2029-12-03-A` | **no existe** |

### 1.1 Lo que ya está congelado

- La muestra `POST_742` empieza en `2029-12-17`; el warm-up
  `2029-12-03..2029-12-14` no cuenta.
- 1.287 sesiones es el `ceil` de 1.286,536896; no se redondea a 1.286.
- Los bloques F1–F6 suman 1.287.
- L y R solo difieren en `strategy.or_retracement_pct`: `0,382` vs `0,30`.
- Ambos son `paper`, `live_enabled=false` y `execution.fill_model=next_open`.
- El contraste primario es `Δnet(R − L)` a 1×; el 2× es robustez obligatoria,
  no una segunda muestra ni una prueba de significación independiente.

### 1.2 Lo que no está resuelto

- **P6** sigue abierto y bloquea cualquier forward post-742.
- La reclamación es una **propuesta**, no un evento efectivo:
  `claims=[]`, `allocation_events=[]`, `assigned_lock=null`.
- El código actual de captura no admite fechas posteriores a `2029-11-30`.
- El código actual no admite fin por conteo (`end=null`).
- El feed de los perfiles y el feed que escribe el esqueleto no coinciden.
- El calendario de contratos de Databento no llega a 2029–2035.
- El preflight 2× no se ha ejecutado.

---

## 2. Contrato de la muestra

### 2.1 Warm-up

| Sesión | Uso |
|---|---|
| `2029-12-03` … `2029-12-14` | 10 sesiones de trading para indicadores; **no evaluables** |

El warm-up se captura para que el primer objetivo no arranque con
indicadores vacíos, pero **no suma** a las 1.287, no recibe gates y no se
reporta como rendimiento. Si una sesión de warm-up falta, se documenta; no se
sustituye por una sesión artificial ni se mueve el inicio.

### 2.2 Inicio y fin

- **Inicio objetivo:** primera sesión elegible desde `2029-12-17`.
- `2029-12-17` es sesión de trading en el calendario actual; aun así, el
  calendario autoritativo del exchange en T0 manda. Si deja de ser elegible,
  se usa la primera sesión elegible posterior y se registra el motivo.
- **Fin:** exactamente al cerrar la 1.287.ª sesión elegible. No hay fecha de
  fin fija, no se alarga para buscar significación y no se acorta si el
  resultado intermedio no gusta.
- **Bloques:** F1 214, F2 215, F3 214, F4 215, F5 214, F6 215. Los bloques
  son de reporte; no son gates de eficacia ni permiten parar antes.

### 2.3 Sesión elegible

Una sesión cuenta si y solo si:

1. es día de trading del calendario del exchange;
2. no es sesión de roll;
3. tiene la sesión RTH completa (apertura y cierre esperados, incluido cierre
   anticipado cuando corresponda);
4. contiene MNQ, NQ y ES con barras válidas y sin huecos no permitidos;
5. el feed capturado y el sello de sesión verifican;
6. la sesión se capturó y selló antes de usarla en cualquier brazo.

Una sesión incompleta **no cuenta, no se imputa y no se sustituye**. Se
documenta como incidencia; si impide alcanzar 1.287 sesiones completas, el
resultado es `INCONCLUSO`, no `DESCARTA`.

### 2.4 Rolls, festivos y cierres anticipados

- Los rolls se excluyen del conteo y de las señales; pueden capturarse para
  continuidad de indicadores, pero se marcan `eligible=false`.
- Los festivos no cuentan.
- Los cierres anticipados cuentan solo si la sesión está completa con el
  mínimo de barras que fije el calendario; el mínimo no se rebaja a mano.
- No se usa precio continuo, contrato sintético ni serie retropolada.

---

## 3. Fuente, feed y reglas de datos

### 3.1 Fuente

- Proveedor: Databento `GLBX.MDP3`, esquema `ohlcv-1m`.
- Series crudas por contrato individual (MNQ, NQ, ES), no continuo.
- Zona horaria de decisión: `America/New_York`.
- Sesión RTH: `09:00–15:59 ET`; cierre anticipado según calendario.
- Captura diaria después del cierre, con el feed ya cerrado; no se captura
  intradía para decidir.
- La clave `DATABENTO_API_KEY` se lee del entorno del operador; nunca se
  escribe en el plan, en el feed, en logs ni en el repositorio.

### 3.2 Contratos

El calendario de contratos debe cubrir **todo el fin real** de la muestra,
no solo su inicio:

- extender las definiciones trimestrales más allá de `Z26`;
- cubrir como mínimo hasta `M35` (`2035-06`) para el fin estimado, y ampliar
  si el conteo real lo requiere;
- calcular el roll con la regla ya pre-registrada `expiry − 8 días`;
- no hardcodear `Z29` ni asumir que el fin cae en una fecha conocida;
- si el calendario no cubre una sesión, la captura se detiene; no se usa un
  contrato vencido ni un continuo como sustituto.

### 3.3 Política de barras

Se hereda la política conservadora del plan de 742, congelada en T0:

- una barra plana solo se permite para un **minuto aislado** sin operaciones:
  `open=high=low=close=cierre anterior`, `volume=0`;
- cada relleno se registra en `capture/bars_forward_fills.csv`;
- **dos minutos consecutivos ausentes** hacen la sesión incompleta; no se
  inventan;
- no se rellena el inicio, el final ni un hueco de varios minutos;
- no se ajustan precios, no se mezclan contratos y no se backfillea una
  sesión después de sellarla.

### 3.4 Feed único

- Feed canónico: `data/forward/RETR30-2029-12-03-A/capture/bars_forward.csv`.
- L y R leen **el mismo archivo y el mismo hash**; no hay feed por brazo.
- El 2× no usa un feed distinto: es el mismo feed, las mismas señales y la
  misma qty, con comisión y slippage duplicados.
- No se escribe un `bars_forward.csv` en la raíz de la ventana. Ese archivo
  activaría un feed de perfil sin pasar por el sello de captura.

---

## 4. Artefactos previstos

Nada de este árbol se crea en este acto. Es el contrato de lo que se creará
en T0 y durante la captura:

```text
data/forward/RETR30-2029-12-03-A/              # futuro; hoy no existe
├── window.json                               # metadatos de ventana y muestra
├── capture/
│   ├── bars_forward.csv                      # feed canónico append-only
│   ├── bars_forward_fills.csv                # rellenos planos auditados
│   ├── manifest.json                         # hashes, filas, estado
│   ├── t0.json                               # snapshot T0 de captura
│   └── sessions/
│       └── YYYY-MM-DD/
│           ├── bars.csv                      # barras crudas de la sesión
│           ├── session.json                  # elegibilidad, conteos, hashes
│           └── bars.sha256                   # sello del CSV de sesión
├── arms/
│   ├── control/                              # slot L
│   │   ├── profile/
│   │   ├── signals.jsonl
│   │   ├── trades.jsonl
│   │   └── equity.csv
│   └── treatment/                            # slot R
│       ├── profile/
│       ├── signals.jsonl
│       ├── trades.jsonl
│       └── equity.csv
├── logs/
└── analysis/                                 # solo al cierre de 1.287
```

### 4.1 `window.json`

Debe declarar, como mínimo:

- `schema`, `window_id`, `kind="forward"`, `sample_id="POST_742"`;
- `lock_id="H-FWD-RETR30-02"`;
- `warmup.start/end`, `start_date`, `sessions_target=1287`;
- `end_rule="count_eligible_sessions"`, `end_date=null`;
- `blocks` F1–F6;
- `feed` canónico y su hash;
- mapping `control=L`, `treatment=R`;
- hashes de perfiles, código y config;
- `execution_authorized=false` hasta la autorización separada;
- `claim_state="UNCLAIMED"` al crear T0 (T0 no reclama la muestra).

### 4.2 `session.json`

Cada sesión sellada debe incluir:

- fecha ET, `eligible`, motivo si no lo es;
- `roll_session`, `early_close`;
- contratos y expiraciones usados por símbolo;
- filas esperadas y observadas por símbolo;
- hashes del CSV de sesión y del fragmento añadido al feed;
- rellenos planos aplicados;
- `sealed_at`, `sealed_by`, versión de código;
- hash de la sesión anterior para la cadena append-only.

### 4.3 `manifest.json`

El manifiesto de captura debe declarar:

- `status` (`skeleton_awaiting_capture` o `captured`);
- `target_feed` resuelto al feed canónico de `capture/`;
- `streams` con SHA-256 y filas de barras, señales, trades y equity;
- `sessions.count`, `sessions.expected`, `sessions.incomplete`;
- `holdout` sellado y no accedido;
- `policy`: raw, sin backfill, sin sintéticos, append-only, sello por sesión.

---

## 5. Perfiles y brazos

### 5.1 Payloads de fase 0

Los perfiles de fase 0 son **payloads inmutables**, no perfiles lanzables:

| Brazo | Ruta | `config_file_sha256` | `or_retracement_pct` |
|---|---|---|---|
| L | `reports/fase0_retr30_20261130/profiles/L/config.json` | `64d6466f…7a5e7a` | 0,382 |
| R | `reports/fase0_retr30_20261130/profiles/R/config.json` | `cc7d6e8e…836bc5` | 0,30 |

En T0 se materializan perfiles lanzables desde esos payloads, sin cambiar la
diferencia de una sola clave. Overrides comunes obligatorios:

```json
{
  "mode": "paper",
  "live": {"live_enabled": false},
  "execution": {"fill_model": "next_open"},
  "feed": {
    "provider": "csv",
    "csv_path": "data/forward/RETR30-2029-12-03-A/capture/bars_forward.csv",
    "series_mode": "raw",
    "exclude_roll_sessions": true,
    "loop_sessions": false
  }
}
```

Riesgo y estrategia se conservan de fase 0: `max_contracts=8`,
`max_sl_ticks=300`, `risk_per_trade_pct=1,0`, `max_trades_per_day=3`,
`max_concurrent_positions=1`, `min_stop_or_ratio=0,0` para ambos brazos,
`setup_validity_minutes=210`, `retest_tolerance_ticks=24`, `tp_rr=2,0`.
No se cambia nada de eso para “mejorar” el forward.

### 5.2 Mapping de slots

El arnés actual solo conoce `control` y `treatment`; los perfiles de fase 0
son L y R. El mapping es fijo:

| Slot del arnés | Brazo | Papel |
|---|---|---|
| `control` | L | control manual, `0,382` |
| `treatment` | R | candidato, `0,30` |

No se crean brazos nuevos. `C` (original canónica) es solo benchmark
descriptivo y **no** entra en esta captura. El lock 2×2 de sizing no se
ejecuta aquí: si consume la muestra primero, este lock queda `ANULA`.

---

## 6. Secuencia de ejecución futura

Nada de esta secuencia se ejecuta en este acto.

### 6.1 Antes de T0 — precondiciones

1. **P6 aceptado explícitamente.** La decisión debe registrar el evento de
   asignación de `POST_742` a `H-FWD-RETR30-02`.
2. **Reclamación efectiva.** `assigned_lock` debe pasar de `null` al lock,
   `claim_state` debe dejar de ser `UNCLAIMED` y `claims[]` debe contener el
   evento. Una propuesta o una prioridad no reclaman.
3. **Código de captura generalizado** (ver §8): límites post-742, fin por
   conteo, feed canónico, mapping L/R, captura por sesión y calendario de
   contratos.
4. **Tests y verificador** del código nuevo, incluida la guarda de que no se
   puede abrir 742, H1, W1–W6, 2024 ni burn-in.
5. **Preflight 2× estático** aprobado según
   `PREFLIGHT_2X_POST742_20261130.md`; no basta con que el modelo esté
   “frozen”.
6. **Lock one-shot** con hashes de plan, código, perfiles, feed y costes.
7. **Autorización explícita separada** para crear T0 y capturar. El lock
   one-shot no es la autorización.

Si falta cualquiera de 1–7: **no se crea T0**.

### 6.2 T0 — creación controlada

T0 debe ocurrir antes de la primera captura del warm-up
(`2029-12-03`, después del cierre). En T0:

1. crear el directorio de ventana y los perfiles lanzables;
2. crear el esqueleto de captura y el feed vacío con cabecera;
3. escribir `window.json`, `t0.json` y el manifiesto;
4. hashear todo y registrar el snapshot de código/config;
5. verificar que el feed canónico es el que leen ambos perfiles;
6. confirmar que no se ha leído ni escrito 742, H1, W1–W6, 2024 ni burn-in;
7. dejar `claim_state=UNCLAIMED` y `execution_authorized=false`.

T0 **no reclama** la muestra. La reclamación se registra cuando se captura o
procesa la primera sesión, según el registro. Si T0 se crea y luego se
abandona antes de capturar, no se ha reclamado nada, pero tampoco se reutiliza
la ventana para otro lock sin decisión explícita.

### 6.3 Ciclo diario

Después del cierre de cada sesión:

1. descargar/recibir las barras crudas de MNQ, NQ y ES;
2. validar contratos, expiraciones, timestamps, OHLC, volumen y huecos;
3. aplicar solo los rellenos planos permitidos y registrarlos;
4. escribir `sessions/YYYY-MM-DD/bars.csv` en temporal y renombrar;
5. validar la sesión completa; marcarla `eligible` o `incomplete`;
6. añadir al feed canónico de forma append-only y sellar el fragmento;
7. actualizar `manifest.json` y el hash de la sesión anterior;
8. solo si está sellada, ejecutar L y R sobre esa sesión con `next_open`;
9. persistir señales, trades y equity por brazo;
10. verificar que ambos brazos usan el mismo hash de feed y que el 2× no
    cambia qty, señal ni feed;
11. registrar incidencias; no imputar P&L, no borrar filas y no reescribir
    sesiones selladas.

El warm-up se captura y sella igual, pero se marca `evaluable=false`. No se
calcula eficacia del warm-up.

### 6.4 Cierre

Al completar la 1.287.ª sesión elegible:

1. detener la captura; no añadir sesiones “de propina”;
2. congelar el feed, los trades, el equity y el manifiesto;
3. verificar 1.287 sesiones completas, 0 imputadas y 2× completo;
4. ejecutar **una sola** análisis final, con el bootstrap y los gates del
   lock;
5. producir estados `PASA_A_CONFIRMATORIO`, `NO_CONFIRMADO`, `DESCARTA` o
   `INCONCLUSO` según el lock;
6. no promover, no tocar el 8765 y no abrir otro análisis sobre la misma
   muestra.

La parada de seguridad por DD de R ≥ 2.000 USD en 1× o 2× es la única mirada
intermedia permitida. No se mira eficacia antes del final.

---

## 7. Preflight 2× — resumen

El detalle está en `PREFLIGHT_2X_POST742_20261130.md`. El contrato primario
es:

| Concepto | 1× | 2× |
|---|---:|---:|
| Comisión por contrato/lado | 0,62 USD | 1,24 USD |
| Slippage de entrada | 1 tick | 2 ticks |
| Slippage de stop | 1 tick | 2 ticks |
| Slippage de TP | 1 tick | 2 ticks |
| MOC en gate primario | 0 | 0 |
| Qty por señal | `qty_1x` | `qty_2x = qty_1x` |
| Señales / feed | mismas | mismas |

**Divergencia controlada:** `COST-1X2X-20261129` congela MOC 1/2 como parte
de su decisión, mientras que el lock `retr30` fija MOC 0 como base primaria y
trata MOC 1/2 como sensibilidad separada. Precedencia para este plan:

1. comisión y slippage de entrada/stop/TP: `COST-1X2X` y lock `retr30`
   coinciden (0,62/1,24; 1/2 ticks);
2. qty: `qty_2x = qty_1x`, sin resizing;
3. MOC: **0 en el gate primario**, por el lock `retr30`;
4. MOC 1/2 se calcula solo como sensibilidad descriptiva y **no** se usa como
   gate, no rescata el resultado y no se mezcla con el primario.

El preflight debe verificar esa precedencia, no elegir la lectura que más
convenga después de ver los resultados.

Gates 2×:

| Gate | Umbral | Régimen |
|---|---|---|
| Muestra completa | 1.287 sesiones | ambos |
| 2× completo | 100 % de sesiones y señales | 2× |
| `Δnet(R − L)` | `> 0` | 2× |
| DD de R | estrictamente `< 2.000 USD` | 1× y 2× |
| Contabilidad de no-fills | 100 %, 0 imputados | 1× y 2× |
| p del 2× | descriptivo, **no gate** | 2× |

`COST-1X2X` está `frozen` pero su validación es
`designed_not_executed`. Eso no es un preflight aprobado.

---

## 8. Bloqueos técnicos actuales

Estos bloqueos son reales y deben resolverse **antes** de crear T0. No se
parchean a mano en la ventana ni se saltan con flags.

### B1 — Límites hardcodeados de 742

`server/forward/capture.py` fija:

```python
FORWARD_START = date(2026, 12, 1)
FORWARD_END = date(2029, 11, 30)
```

`guard_session_date("2029-12-17")` y `guard_window(...)` rechazan la muestra
post-742. Se comprobó que `2029-12-17` es rechazada con el mensaje de ventana
permitida `2026-12-01 → 2029-11-30`. El código debe aceptar la ventana
post-742 sin abrir 742, H1, W1–W6, 2024 ni burn-in.

### B2 — Fin por conteo no soportado

`guard_window` exige un `end` finito y `init_capture` usa `FORWARD_END` por
defecto. El registro `POST_742` tiene `end=null` y
`end_rule="cerrar al completar la 1.287.ª sesión elegible"`. Hay que añadir
soporte de fin por conteo, sin convertir la fecha estimada en fecha
contractual.

### B3 — Feed mal resuelto

`server/forward/init_window.py` apunta los perfiles a
`data/forward/{window_id}/bars_forward.csv` (raíz de la ventana), mientras que
el esqueleto de captura escribe en `capture/bars_forward.csv`. Además,
`capture.py` construye `target_feed` como `paths.root.parent /
"bars_forward.csv"`, que también apunta a la raíz. Si se usara tal cual, L y R
leerían un feed distinto del feed sellado, o uno inexistente. Debe haber un
único resolver y un único path canónico.

### B4 — `init_window` no respeta fase 0

Sus defaults son `risk.max_contracts=5`, `risk.max_sl_ticks=200`,
`min_stop_or_ratio=0.25` para treatment, base `profiles/p2_freq/config.json`,
inicio `2026-12-01` y `sessions_target=378`. Nada de eso es el contrato L/R de
fase 0 (8/300, `min_stop_or_ratio=0,0` en ambos, base fase 0, inicio
`2029-12-17`, 1.287). No se usará `init_window` sin un wrapper post-742
dedicado y tests que prueben el diff exacto.

### B5 — Brazos y perfiles no lanzables

`paths.validate_arm` solo acepta `control` y `treatment`; los payloads de
fase 0 son L y R y no son perfiles de runtime. Falta materializar los perfiles
lanzables y declarar el mapping `control=L`, `treatment=R` sin alterar la
diferencia de una clave.

### B6 — Calendario de contratos insuficiente

`server/market/databento_fetch.py` define contratos hasta `Z26` y un
`DEFAULT_END=2026-06-30`. La muestra llega aproximadamente a 2035. Sin
extender el calendario (al menos hasta `M35` y ampliable según el conteo real),
no se pueden capturar las sesiones finales. No se usará un continuo ni un
contrato vencido como sustituto. El guard de holdout de ese módulo también
está pensado para el dataset histórico; debe adaptarse al forward post-742 sin
abrir las muestras prohibidas.

### B7 — El esqueleto no captura sesiones

`init_capture` solo crea cabeceras y manifiesto; no descarga, no valida una
sesión real, no sella fragmentos y no actualiza la cadena append-only.
`verify_capture` verifica un esqueleto, no una captura viva. Falta el
capturador por sesión y su test de idempotencia.

### B8 — P6 y reclamación

`POST_742` sigue `UNCLAIMED`; `claims=[]`, `allocation_events=[]`,
`assigned_lock=null`; el claim es `proposed_not_effective`. La prioridad de
`retr30` no es una reclamación. Sin P6 y sin evento de asignación, no hay T0.

### B9 — Preflight 2× no ejecutado

El modelo está congelado, pero la validación de fills y la verificación de
identidades 1×/2× están diseñadas, no ejecutadas. El preflight está en
`not_run`; no se puede declarar “2× verificado”.

---

## 9. Go/No-Go

| Condición | Estado hoy | Efecto |
|---|---|---|
| Fase 0 L/R verificada | **GO** (15/15; 56/56) | habilita seguir preparando |
| Ventana post-742 ausente | **GO** (`WINDOW_ABSENT`) | no hay artefactos prematuros |
| 8765 intacto | **GO** (hash `1b981d24…f81c`) | no se tocó |
| P6 aceptado y registrado | **NO** (`UNCLAIMED`) | **NO-GO** |
| Claim efectivo | **NO** (`proposed_not_effective`) | **NO-GO** |
| Código de captura post-742 | **NO** (B1–B3) | **NO-GO** |
| Perfiles lanzables y mapping | **NO** (B4–B5) | **NO-GO** |
| Calendario de contratos 2035 | **NO** (B6) | **NO-GO** |
| Capturador por sesión | **NO** (B7) | **NO-GO** |
| Preflight 2× | **NO** (`not_run`) | **NO-GO** |
| Lock one-shot | **NO** (no existe) | **NO-GO** |
| Autorización explícita | **NO** | **NO-GO** |

**Resultado: `NO_GO`.** El plan está preparado; la captura no. No se debe
crear la ventana ni ejecutar el forward con el estado actual.

---

## 10. Integridad de este acto

- No se creó `data/forward/RETR30-2029-12-03-A`; la ruta sigue ausente.
- No se creó feed, CSV, DB, perfil lanzable, ventana ni `analysis.json`.
- No se ejecutó forward, replay, backtest ni paper.
- No se consultó el 8765 por HTTP ni se abrió su DB.
- No se reinició, paró ni reconfiguró el 8765.
- No se escribió `profiles/live_8765/config.json`; su SHA-256 sigue
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- No se tocó `data/config.json`, `data/yedbot.db`, `data/bars.csv`, H1, 742,
  W1–W6, 2024 ni burn-in.
- No se modificó ningún lock, pre-registro o claim previo.
- No hay commit ni push; `HEAD` sigue en `58beff9`.
- Los únicos archivos nuevos de este acto están en
  `reports/plan_captura_post742_20261130/`.

---

## 11. Trazabilidad

| Elemento | Fuente | SHA-256 |
|---|---|---|
| Lock `H-FWD-RETR30-02` | `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | `75607effe99e64bf4ff0142deb8fb2a316ef94204b15edf45a659c9fa6b06d97` |
| Registro de muestra | `reports/decision_medicion_ledger_20261130/sample_allocation_registry_20261130.json` | `9989d1a34bb21a569efeaf126a1531f0ee4737f47050b202b64b3378a678f819` |
| Claim post-742 | `reports/reclamacion_post742_20261130/claim_post742_retr30_20261130.json` | `79424592cf149c01b8047fde1898010f0ec8cbc81a7f11df612729533e7b8483` |
| Fase 0 | `reports/fase0_retr30_20261130/FASE0_RETR30.json` | `19977cf584a8cff473b81479365c890290a5cc7e9bf6db5e55902c310f0a5619` |
| Snapshot fase 0 | `reports/fase0_retr30_20261130/FASE0_RETR30_SNAPSHOT.json` | `198e61c95b728db4a15f259dce6ba6c1d7b2eb89e523d18d7fc589e8e338ae69` |
| Coste `COST-1X2X` | `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f` |
| Lock 2×2 | `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json` | `7d7230f1c7653b8beb800fea3b4fbcd8b7ba3e19288ab303d475a729fc9398ef` |
| Perfil L | `reports/fase0_retr30_20261130/profiles/L/config.json` | `64d6466f7793f35114552a0493abcf72c96fa39311065b6d9df44377fd7a5e7a` |
| Perfil R | `reports/fase0_retr30_20261130/profiles/R/config.json` | `cc7d6e8e178f95008af17bf6a68ee222351c0b1ded9ab2993c48989fd4836bc5` |
| Código de captura actual | `server/forward/capture.py` | `521157e3f15248b65140a75ba608219def157b8d81d2e4053bcc02edc65fb1c6` |
| Init de ventana actual | `server/forward/init_window.py` | `755c4c7d50e5267397bc727a3794904ff2c48fcb71a743f5706fefdeab2a3cc9` |
| Fetch Databento actual | `server/market/databento_fetch.py` | `d8fbd1e4ad822d27eb4e94c6e28d9845b25c6241594975b234bad3dd7d215028` |
| Config viva 8765 | `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |

Los hashes de código son **referencia de preparación**, no un lock de
ejecución. Cualquier cambio de código exige rehash, tests y una revisión del
preflight antes de T0.

---

## 12. Límites

- El plan no demuestra que `retr30` sea rentable; solo define cómo medirlo sin
  reutilizar la muestra.
- El fin estimado de 2035 es aritmética de calendario, no una fecha
  contractual.
- `next_open` es una modelización; no garantiza fills reales de bróker.
- La captura no corrige la limitación de multiplicidad del lock: 1.287
  sesiones dan un p nominal, no un p corregido por las 32/33 variantes.
- La muestra es única: si el 2×2 la consume primero, este lock queda `ANULA`;
  no se recicla, acorta ni reutiliza.
- La aprobación de este plan no autoriza promoción, paper, live ni cambios en
  el 8765.

**Estado final:** `plan_prepared_not_executed`; `can_execute=false`;
`execution_authorized=false`; `window_created=false`.
