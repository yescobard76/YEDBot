# Fase 0 — forward de 742 sesiones `FWD8765-2026-12-01-A`

> **Estado:** `phase0_prepared_not_executed`.
> **Fecha:** 2026-11-29.
> **Ventana:** `2026-12-01` → `2029-11-30`; **742 sesiones evaluables**.
> **Plan fuente:** `reports/autoloop/PLAN_FORWARD_8765_POST_20260630_20261128.md`.
> **T0:** **NO creado**; plantilla y checklist preparadas, pero **bloqueadas**.
> **Captura:** no iniciada. **Motor/replay:** no ejecutado. **Datos:** ninguno.
> **8765:** no consultado, no reiniciado, no reconfigurado, SQLite no abierta.
> **H1:** sellado; no leído ni usado.
> **Código:** no modificado en esta fase.

---

## 0. Respuesta corta

La fase 0 queda **preparada, no ejecutada**. El forward de 742 sesiones **no puede crear su T0 todavía**:

1. **Los doce bloqueos B1–B12 siguen abiertos o parcialmente cubiertos.** No hay un cargador forward seguro, `init_window` todavía impone 5 contratos/200 ticks/0,25 al treatment, la captura es solo un esqueleto, el runner no existe y el cierre no liga los trades al hash de la sesión de datos.
2. **La base A/B no está confirmada por el operador.** El plan usa A por defecto, pero el T0 no puede fijar una base sin decisión explícita.
3. **La ventana nueva no existe.** `data/forward/FWD8765-2026-12-01-A` no está creada. Las ventanas antiguas de `data/forward` no se reutilizan.
4. **No se ejecutó el arnés:** ni tests, ni `init_window`, ni captura, ni replay, ni motor, ni análisis. Este documento es un contrato de preparación, no una muestra.

**Secuencia correcta:** cerrar B1–B11 y actualizar B12 → suite en verde → congelar código/tests → confirmar base A o B → crear T0 → verificar esqueleto vacío → **detenerse**. La primera captura es posterior al T0 y a una autorización separada; no ocurre en fase 0.

---

## 1. Alcance y frontera de no ejecución

### 1.1 Qué es esta fase 0

- Auditoría **estática** del estado real de los bloqueos B1–B12 contra el código actual.
- Definición de la ventana, la muestra, las decisiones abiertas y las puertas de integridad.
- Checklist y plantilla del T0, con campos y criterios de aceptación.
- Lista de lo que debe cambiar en la fase 1 y de lo que debe verificarse antes de crear el T0.

### 1.2 Qué no es

- No crea `window.json`, perfiles, snapshots, DB, `capture/` ni `analysis.json`.
- No descarga Databento, no llama a su API y no captura barras.
- No arranca el motor, no hace replay, no ejecuta paper y no ejecuta tests.
- No consulta el puerto 8765, no abre su SQLite y no lee ni escribe su configuración.
- No abre H1, W1–W6, 2024 ni burn-in.
- No cambia código de `server/` ni `tests/`; no hace commit ni push.
- No declara rentabilidad, superioridad ni autorización LIVE.

### 1.3 Verificación de no intervención

En esta preparación se respetó:

| Restricción | Estado |
|---|---|
| Captura de datos | No ejecutada |
| Motor / replay / paper | No ejecutado |
| Tests / suite | No ejecutada |
| `data/forward/FWD8765-2026-12-01-A` | No existe / no creada |
| Perfiles o snapshots T0 | No creados |
| SQLite del 8765 | No abierta |
| HTTP / puerto 8765 | No consultado |
| `profiles/live_8765/config.json` | No leído ni escrito en esta fase |
| H1 | No leído ni usado |
| `data/bars.csv` | No leído |
| Commit / push | No realizados |

La foto del 8765 se tomará **en el T0**, no ahora, y solo como PID + hashes de configuración; nunca abriendo su SQLite.

---

## 2. Ventana y muestra

| Elemento | Valor |
|---|---:|
| Inicio | `2026-12-01` |
| Fin | `2029-11-30` |
| Sesiones de calendario | **754** |
| Sesiones de roll excluidas | **12** |
| Sesiones evaluables | **742** |
| Cierres anticipados | **6** |
| Objetivo válido | **742/742** |
| Mínimo aceptable | **720/742 (97,0 %)** |
| Suelo mensual | **80 %** de las sesiones evaluables del mes |
| Hueco máximo | **5 sesiones consecutivas** |
| Operaciones mínimas por brazo | **60** |
| Operaciones esperadas | ≈ **148** por brazo, a 0,199 ops/sesión histórica |

Distribución de sesiones evaluables: **2026: 21; 2027: 246; 2028: 247; 2029: 228**.

La muestra es **operativa y descriptiva**: 742 sesiones no confirman que el 8765 sea superior a la original ni autorizan promoción. La comparación manual-original tiene un N80 histórico muy superior a 742; esa pregunta no se responde con esta ventana. El plan fija 742 como tamaño de forward operativo, no como prueba confirmatoria.

**M2 `<30 ops` no se usa** en esta ventana: sigue pendiente de decisión y no es una puerta de la fase 0.

---

## 3. Estado real de B1–B12

Auditoría estática contra el código actual, sin ejecutar nada. **Ningún bloqueo se considera cerrado por este documento.**

| # | Bloqueo | Estado actual | Evidencia actual | Cierre mínimo | Gate | ¿Bloquea T0? |
|---|---|---|---|---|---|---|
| **B1** | El cargador rechaza toda sesión `>= 2026-07-01`; no hay flag forward | **Abierto** | `server/market/csv_data.py`: `CsvDataset.load(..., allow_holdout=False)` y `_refuse_holdout`; `server/market/feed.py`: `CSVFeed` no pasa ningún flag forward | `server/market/windows.py` con `FORWARD_START/END`, `HOLDOUT`, `BURN_IN` y `guard_forward_day`; `allow_forward` en `CsvDataset.load`; `CSVFeed` pasa `settings.feed.forward_window`; guard antes de construir barras | I2 | **Sí** |
| **B2** | `allow_holdout=True` también abriría H1 | **Abierto** | La misma función: `allow_holdout=True` omite `_refuse_holdout`; no existe guard forward en el loader | No usar `allow_holdout` para forward; evaluar el guard forward **antes** de construir barras; rechazar H1, W1–W6, 2024 y burn-in | I2 | **Sí** |
| **B3** | `init_window` fija 5 contratos, 200 ticks y 0,25 al treatment | **Abierto** | `server/forward/init_window.py`: `_common_overrides` fija `max_contracts: 5`, `max_sl_ticks: 200`; `min_stop_or_ratio = 0.25` si el brazo no es `control`; no acepta `--preserve-risk` ni `--arm-fill-model` | Añadir `--preserve-risk` y `--arm-fill-model`; no inyectar riesgo; conservar 8/300 y `min_stop_or_ratio=0.0`; fill `control=signal_price`, `treatment=next_open` | I1 | **Sí** |
| **B4** | `init_window` apunta al feed a la raíz de la ventana, no a `capture/` | **Abierto** | `init_window.py`: `csv_path = data/forward/<W>/bars_forward.csv`; `capture.py`: barras canónicas en `<W>/capture/bars_forward.csv` | Una sola ruta canónica: `data/forward/<W>/capture/bars_forward.csv`; actualizar `window.json` y perfiles | I1 | **Sí** |
| **B5** | La app forward no arranca el motor; no hay runner one-shot | **Abierto** | `server/forward/app.py` construye `TradingEngine` pero no llama a `engine.start()`; `arm.py` solo sirve HTTP; no existe `server/forward/runner.py` | Runner one-shot que construya el motor directamente, llame a `start(compare_dataset=False)`, espere el feed y cierre; sin HTTP | I5 | **Sí** |
| **B6** | `signals.jsonl` se crea vacío y nada lo escribe | **Abierto** | `init_window.py` hace `touch()`; `session.py` lee `signals.jsonl`; no hay exportador desde `trades` | Exportar señales ejecutadas desde `trades` antes del cierre; o declarar el stream opcional y excluirlo del contrato | I6 | **Sí** |
| **B7** | Databento solo define contratos hasta `Z26` y rechaza el forward | **Abierto** | `server/market/databento_fetch.py`: `QUARTERS` termina en `2026-12`; `EXPECTED_CODES` son 24 códigos; `if end >= HOLDOUT_START` rechaza; no hay `--forward` | Calendario `Z26…Z29` (39 contratos, 36 rolls); guard forward separado; sin `--activate`; no mezclar proveedores | I3 | **Sí** |
| **B8** | `capture.py` solo crea el esqueleto; no descarga, no hace append ni sella | **Parcial** | `server/forward/capture.py` se documenta como “esqueleto y verificación”; expone `init`/`verify`; no hay `capture_session` ni descarga | `capture_session` atómico: descarga, normaliza, valida, escribe sesión, calcula hashes y sella; manifiesto y cadena | I4 | **Sí** |
| **B9** | El manifiesto publica `target_feed` en la raíz de la ventana | **Abierto** | `capture.py`: `target_feed = paths.root.parent / "bars_forward.csv"`, que resuelve a la raíz de la ventana | Publicar `capture/bars_forward.csv`; verificar que ningún perfil apunta a la raíz | I1 | **Sí** |
| **B10** | El motor compara el dataset contra el ancla `experiment.paper`; con DB continua falla al segundo día | **Abierto** | `server/engine.py`: `async def start(self)` no acepta `compare_dataset`; `assert_parity(..., compare_dataset=feed.kind != "live")`; un CSV sigue comparando dataset | `start(compare_dataset: bool = True)`; el runner forward pasa `False`; config y código se siguen comparando; el 8765/backtest conservan `True` | I5 | **Sí** |
| **B11** | El cierre no liga los trades al hash de la sesión de datos | **Abierto** | `server/forward/session.py`: el registro incluye `config_file_sha256`, `code_sha256` y `prev_session_sha256`, pero no `data_session_sha256`, `dataset_id` ni `series_id` | Añadir y validar `data_session_sha256`, `dataset_id`, `series_id`; el sello debe coincidir con el manifiesto de datos | I7 | **Sí** |
| **B12** | `docs/FORWARD_OPERACION.md` está desactualizado | **Abierto** | El documento habla de PID 15108, 5/200 y la ventana P2/filtro del 2026-11-24; su propio aviso dice que no se use para la ventana actual | Marcar como histórico y crear/actualizar el runbook del plan 8765 **después** de cerrar B1–B11; no usar el runbook viejo para el T0 | — | **No** (bloquea operación, no la creación del T0) |

### 3.1 Lectura de estado

- **B1, B2, B3, B4, B5, B6, B7, B9, B10, B11:** abiertos.
- **B8:** parcial; existe el contenedor y la verificación, pero no la captura.
- **B12:** abierto; es documentación, no código; no impide crear el T0, pero impide operar con el runbook viejo.
- **Ningún bloqueo se cierra en fase 0.** Cerrarlos es fase 1, con cambios de código y tests; después se congela y se crea el T0.

### 3.2 Orden de cierre recomendado

1. **B1/B2:** guard forward en el cargador, antes de construir barras.
2. **B3/B4:** `init_window` con riesgo preservado y ruta `capture/`.
3. **B7:** calendario de 39 contratos y guard forward de Databento.
4. **B8/B9:** captura por sesión, manifiesto y `target_feed` correcto.
5. **B5/B10:** runner one-shot y `start(compare_dataset=False)`.
6. **B6/B11:** export de señales y sello con `data_session_sha256`.
7. **B12:** runbook actualizado; el documento viejo queda histórico.
8. **Suite completa, fixtures y revisión de hashes.** Sin esto no hay T0.

Cada cierre necesita una prueba que falle con el código actual y pase con el cambio. No se acepta “está implementado” sin evidencia ejecutable en fase 1.

---

## 4. Decisiones abiertas antes del T0

### D0 — Base A o B

El plan usa **A por defecto**:

- **A:** `profiles/live_8765/config.json`, 8 contratos / SL 300 / validez 210 / retest 24 / TP 2 R / `or_retracement` + `touch`.
- **B:** `data/config.json`, 10 contratos / SL 300 / TP 3 R / `or_mid` + `close`.

**No se mezclan A y B.** El T0 debe registrar la base elegida y recalcular sus hashes. Si el operador no confirma A o B, **el T0 no se crea**. Esta preparación **no leyó** ninguno de los dos configs; los hashes del plan no se revalidan aquí.

### D1 — Ventana nueva, sin reutilizar

- ID previsto: **`FWD8765-2026-12-01-A`**.
- Ruta prevista: `data/forward/FWD8765-2026-12-01-A/`.
- Esa ruta **no existe** en la preparación.
- No se reutilizan `2026-12-01_p1_filter025`, `2026-12-01_p1_dd2000` ni las ventanas `HARNESS-*`. La ventana `_p1_dd2000` también declara 742 sesiones, pero es un plan P1 distinto y su feed apunta a otra ruta; **no es este forward**.

### D2 — Fuente y coste

- Proveedor: **Databento `GLBX.MDP3`**, `ohlcv-1m`, serie `raw`, contratos individuales.
- La clave `DATABENTO_API_KEY` se leerá solo del entorno en la fase de captura; **no se solicita, no se imprime y no se guarda** en este dossier.
- Tope duro de coste: **100 USD**. Sin compra ni descarga en fase 0.

### D3 — Congelación

El T0 se crea **después** del último cambio en `server/` y `tests/`. Cualquier cambio posterior en esos árboles cambia `code_sha256` e invalida el T0. La documentación y los reports no forman parte del hash de código, pero no deben cambiar el contrato operativo.

---

## 5. Fase 0: paquetes de trabajo y estado

| ID | Paquete | Estado | Evidencia / salida |
|---|---|---|---|
| F0.1 | Auditoría estática de B1–B12 | **Hecha** | Este documento y el JSON |
| F0.2 | Decisión de base A/B | **Abierta** | Requiere confirmación del operador |
| F0.3 | Cierre de B1–B11 | **No hecha** | Fase 1; cambios de código y tests |
| F0.4 | Actualización de B12 | **No hecha** | Fase 1; runbook nuevo |
| F0.5 | Suite y fixtures | **No ejecutada** | Fase 1; sin verde no hay T0 |
| F0.6 | Congelación de código/tests | **No hecha** | Después de F0.3–F0.5 |
| F0.7 | Creación del T0 | **No hecha / bloqueada** | Fase 2; plantilla en §6 |
| F0.8 | Esqueleto de captura vacío | **No creado** | Fase 2; no captura |
| F0.9 | Autorización de captura | **No solicitada** | Acción separada del usuario |

**Regla:** la fase 0 de preparación termina cuando F0.1–F0.6 están cerrados y F0.7–F0.8 están listos para ejecutarse en fase 2. La captura no forma parte de la fase 0.

---

## 6. T0 — definición, checklist y plantilla

### 6.1 Estado

**T0 = NO_GO en este momento.** No se crea porque B1–B11 están abiertos y D0 no está confirmada; B12 tampoco está actualizado, aunque no es el bloqueo técnico. Crear un T0 ahora congelaría un arnés que todavía no puede cargar el forward, capturar ni ejecutar el runner.

El T0 **no es una captura**. Es la foto de identidad y la creación de la ventana/esqueleto vacío. En el T0:

- se crean `window.json`, perfiles, snapshots y el esqueleto de captura;
- **no** se descargan barras;
- **no** se arranca el motor;
- **no** se ejecuta replay;
- **no** se crea `analysis.json`.

### 6.2 Precondiciones de entrada

1. B1–B11 cerrados con pruebas; B12 actualizado o marcado histórico.
2. Suite completa en verde; fixtures de forward, H1, roll, cierre anticipado, fill plano y determinismo.
3. Base A o B confirmada por el operador.
4. Ventana `FWD8765-2026-12-01-A` **inexistente** y puertos forward `8775/8776/8778` libres.
5. Foto del 8765 tomada solo por PID + hashes de configuración; SQLite no abierta.
6. H1 sellado; el guard forward rechaza H1/W1–W6/2024/burn-in.
7. Sin captura previa, sin DB forward, sin `analysis.json`.

### 6.3 Secuencia T0

1. **Preflight read-only:** estado de código, suite, bloqueos y ventana. (No ejecutado en fase 0.)
2. **Confirmar base A/B** y registrar la decisión.
3. **Crear la ventana** con 742 sesiones, dos brazos, riesgo preservado y fill por brazo.
4. **Crear el esqueleto de captura** y verificar que está vacío.
5. **Verificar snapshots T0** de ambos brazos; `verify_snapshot` debe devolver `[]`.
6. **Registrar la foto del 8765** (PID + hashes), sin abrir SQLite.
7. **Congelar** `config_file_sha256`, `config_sha256` y `code_sha256`; no cambiar `server/` ni `tests/`.
8. **Detenerse.** No capturar, no ejecutar, no analizar.

### 6.4 Checklist de aceptación T0

| ID | Condición | Si falla |
|---|---|---|
| T0-A | La ruta `data/forward/FWD8765-2026-12-01-A` no existía antes de crearla | No crear; elegir ID o investigar |
| T0-B | Base A o B confirmada y escrita; no mezclada | `NO_GO` |
| T0-C | B1–B11 cerrados; B12 actualizado o marcado histórico; suite verde | `NO_GO` |
| T0-D | `config_file_sha256`, `config_sha256`, `code_sha256` registrados | `NO_GO` |
| T0-E | `window.json`: 742, `2026-12-01…2029-11-30`, `control,treatment`, fills `signal_price/next_open` | `NO_GO` |
| T0-F | Captura `skeleton_awaiting_capture`; barras con 0 filas; `target_feed = .../capture/bars_forward.csv` | `NO_GO` |
| T0-G | `verify_snapshot` vacío en ambos brazos | `NO_GO` |
| T0-H | 8765 con el mismo PID y hashes antes/después; SQLite no abierta | Detener; no reiniciar el 8765 |
| T0-I | H1/W1–W6/2024/burn-in rechazados; H1 no leído | `NO_GO` |
| T0-J | Sin captura, motor, replay, DB ni `analysis.json`; sin puertos forward escuchando | `NO_GO` |
| T0-K | `can_execute=true` solo si T0-A…T0-J pasan | `NO_GO` |
| T0-L | Después del T0 no cambia `server/` ni `tests/` | `ANULA` la ventana |

### 6.5 Plantilla de registro T0

Los valores se completan **solo al crear el T0**. No son hashes medidos en esta fase.

```json
{
  "schema": "forward-t0-v1",
  "window_id": "FWD8765-2026-12-01-A",
  "created_at": "<UTC>",
  "base": "A",
  "base_config": "profiles/live_8765/config.json",
  "config_file_sha256": "<sha256>",
  "config_sha256": "<sha256>",
  "code_sha256": "<sha256>",
  "sessions_target": 742,
  "start_date": "2026-12-01",
  "end_date": "2029-11-30",
  "arms": ["control", "treatment"],
  "fill_models": {
    "control": "signal_price",
    "treatment": "next_open"
  },
  "capture_status": "skeleton_awaiting_capture",
  "capture_bars_rows": 0,
  "target_feed": "data/forward/FWD8765-2026-12-01-A/capture/bars_forward.csv",
  "snapshot_problems": {
    "control": [],
    "treatment": []
  },
  "fingerprint_8765": {
    "pid": "<pid>",
    "config_file_sha256": "<sha256>",
    "read_only": true,
    "sqlite_opened": false
  },
  "holdout": {
    "id": "H1",
    "sealed": true,
    "accessed": false
  },
  "guards": {
    "data_captured": false,
    "engine_started": false,
    "replay_run": false,
    "analysis_created": false,
    "database_created": false
  },
  "can_execute": false,
  "decision": "NO_GO_UNTIL_BLOCKERS_CLOSED"
}
```

### 6.6 Comando objetivo del T0 (no ejecutado)

El comando del plan **no se ejecuta en fase 0** y hoy **fallaría** porque `init_window` no acepta `--preserve-risk` ni `--arm-fill-model` (B3) y apunta el feed a la raíz (B4).

```powershell
python -m server.forward.init_window `
  --window-id FWD8765-2026-12-01-A `
  --kind forward `
  --arms control,treatment `
  --base-config profiles/live_8765/config.json `
  --preserve-risk `
  --arm-fill-model control=signal_price,treatment=next_open `
  --start-date 2026-12-01 `
  --sessions-target 742 `
  --note "Forward 8765 8/300 TP2; raw; sin H1; T0 posterior al cierre de B1-B12."
```

Después, y solo si B3/B4/B9 están cerrados:

```powershell
python -m server.forward.capture init --window-id FWD8765-2026-12-01-A
python -m server.forward.audit --window-id FWD8765-2026-12-01-A --expect-empty
```

Si se confirma **B**, sustituir `--base-config` por `data/config.json` y recalcular los hashes; no mezclar A y B.

`server.forward.audit` **no existe todavía**; es fase 1. No ejecutar estos comandos en fase 0.

---

## 7. Matriz de NO_GO

El T0 se rechaza si ocurre cualquiera de estas condiciones:

| Condición | Resultado |
|---|---|
| B1–B11 abiertos o B12 sin actualizar | `NO_GO` |
| Suite no verde | `NO_GO` |
| Base A/B no confirmada | `NO_GO` |
| Ventana nueva ya existe o se reutiliza una vieja | `NO_GO` |
| Captura con datos antes del T0 | `NO_GO` |
| `analysis.json` existe antes del cierre | `NO_GO` |
| H1/W1–W6/2024/burn-in accedidos | `NO_GO` |
| 8765 cambia de PID o de hashes de configuración | `NO_GO`; no reiniciar el 8765 |
| SQLite del 8765 abierta | `NO_GO` |
| `target_feed` apunta a la raíz de la ventana | `NO_GO` |
| `verify_snapshot` devuelve problemas | `NO_GO` |
| Cambio de `server/` o `tests/` después del T0 | `ANULA` |

---

## 8. Qué puede y qué no puede concluir la fase 0

**Puede concluir:**

- Los doce bloqueos están identificados y mapeados a código, gate y prueba.
- El T0 no debe crearse con el arnés actual.
- La secuencia de cierre es conocida y no requiere tocar el 8765 ni H1.
- La ventana de 742 sesiones y sus puertas de integridad están definidas.

**No puede concluir:**

- Que el 8765 sea rentable o superior a la original.
- Que la base A sea la correcta; A es el default del plan, no una confirmación.
- Que la captura vaya a funcionar; B7/B8/B9 siguen abiertos.
- Que el runner vaya a producir trades; B5/B10/B11 siguen abiertos.
- Que 742 sesiones tengan potencia para confirmar superioridad.
- Que exista autorización para capturar, ejecutar paper o promover a LIVE.

---

## 9. Próxima acción

1. **Operador:** confirmar base **A** o **B**.
2. **Fase 1:** cerrar B1–B12 con cambios mínimos y tests; no capturar.
3. **Fase 1:** actualizar el runbook y congelar código/tests.
4. **Fase 2:** crear el T0, verificar esqueleto vacío y snapshots; detenerse.
5. **Fase 3:** solo con autorización expresa, iniciar la captura diaria desde `2026-12-01`.

Si el operador no confirma la base o no autoriza la fase 1, el estado correcto sigue siendo **`phase0_prepared_not_executed` / `T0 NO_GO`**.
