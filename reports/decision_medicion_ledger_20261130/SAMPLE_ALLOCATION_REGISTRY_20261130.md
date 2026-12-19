# Registro de asignación de muestras — 8765

**Registro:** `SAMPLE-ALLOC-8765-20261130` · **Schema:** `sample-allocation-registry-v1`  
**Fecha:** 2026-11-30 · **Estado:** `active_registry_not_executed` · **Forward:** no iniciado · **Can execute:** `false`  
**JSON:** `sample_allocation_registry_20261130.json`  
**Depende de:** `DECISION_RECORD_MEDICION_20261130.md` (D10, D15, P6), `docs/protocolo_backtest.lock.json` v1.2.

> Este registro asigna **estados y reglas de reclamación**, no ejecución. No crea T0, no captura datos, no ejecuta forward/replay/backtest/paper, no consulta el 8765 y no abre su SQLite.

---

## 1. Estados

| Muestra | Periodo | Sesiones | Estado | Lock asignado | Prioridad / reclamación |
|---|---|---:|---|---|---|
| **W1–W6** | `2025-01-10` → `2026-06-30` | **362** | **BURNED** | ninguno | No elegible; quemada para confirmación |
| **H1** | `2026-07-01` → `2026-10-30` | **85** | **SEALED_RESERVED** | ninguno | No elegible; sellada |
| **2024** | `2024-01-02` → `2024-12-30` | **251** | **RESERVED** | ninguno | No elegible; reservada por otra hipótesis |
| **Burn-in** | `2026-11-23` → `2026-11-30` | — | **EXCLUDED** | ninguno | No elegible; no cuenta |
| **742** | `2026-12-01` → `2029-11-30` | **742** | **PREPARED_NOT_EXECUTED** | ninguno | Ventana `FWD8765-2026-12-01-A`; sin T0, sin captura |
| **Post-742** | inicio `2029-12-17`; fin por conteo | **1.287** | **RESERVED_NOT_EXECUTED** | ninguno | `retr30` primera prioridad; **UNCLAIMED** |

### 1.1 W1–W6 — quemada

- 362 sesiones, `2025-01-10` → `2026-06-30`.
- Usada para selección y medición; W5–W6 también se reutilizó como OOS en la selección de `retr30`.
- **No es holdout limpio.** No puede sostener una confirmación ni una promoción.
- Cualquier lock nuevo que la use para confirmar queda fuera de este registro.

| Ventana | Inicio | Fin | Sesiones |
|---|---|---|---:|
| W1 | 2025-01-10 | 2025-03-31 | 54 |
| W2 | 2025-04-01 | 2025-06-30 | 61 |
| W3 | 2025-07-01 | 2025-09-30 | 63 |
| W4 | 2025-10-01 | 2025-12-31 | 63 |
| W5 | 2026-01-01 | 2026-03-31 | 60 |
| W6 | 2026-04-01 | 2026-06-30 | 61 |
| **Total** | | | **362** |

W5 empieza a nivel de trimestre el `2026-01-01`, pero la primera sesión real es `2026-01-02`.

### 1.2 H1 y 2024 — reservadas

- **H1:** `2026-07-01` → `2026-10-30`, **85 sesiones**, sellado por el protocolo v1.2. No se lee ni se usa sin una decisión explícita.
- **2024:** `2024-01-02` → `2024-12-30`, **251 sesiones**, reservado por `H-CONT-SELECTIVA-2024`; no es independiente para esta comparación.
- Ninguna de las dos está asignada a un lock de este registro.

### 1.3 742 — preparada, no ejecutada

- Ventana: `2026-12-01` → `2029-11-30`.
- 754 sesiones de calendario, 12 rolls excluidos, **742 evaluables**, 6 cierres anticipados.
- ID de ventana: `FWD8765-2026-12-01-A`.
- Ruta prevista: `data/forward/FWD8765-2026-12-01-A`; **no existe**.
- No hay T0, captura, perfiles, DB ni `analysis.json`.
- **No tiene lock asignado.** El plan `FWD8765-2026-12-01-A` no es un lock de estrategia.
- No se reutilizan ventanas anteriores (`2026-12-01_p1_filter025`, `2026-12-01_p1_dd2000`, `HARNESS-*`).

### 1.4 Post-742 — reservada, no reclamada

- Warm-up: `2029-12-03` → `2029-12-14`, **excluido**.
- Inicio objetivo: primera sesión elegible desde `2029-12-17`.
- Fin: al cerrar la **1.287.ª sesión elegible**; no hay fecha de fin fija.
- N80 exacto: 1.286,536896 → objetivo 1.287 (`ceil`).
- Bloques F1–F6: 214 / 215 / 214 / 215 / 214 / 215 = **1.287**.
- Rolls y festivos excluidos; sesión incompleta no cuenta y no se imputa.
- La muestra es posterior y disjunta de 742; no se reutiliza ninguna sesión de 742.
- Candidatos registrados: `H-FWD-RETR30-02` (prioridad 1), `SIZING_RETR30_2X2` (2), `H-FWD-RETR30-CORR32` (3).
- **`assigned_lock` = null; `claim_state` = UNCLAIMED.** La prioridad de `retr30` no es una reclamación.

---

## 2. Locks y prioridad

| Lock | Muestra | Prioridad | Estado | ¿Puede ejecutar? | Si otro reclama |
|---|---|---:|---|---|---|
| `H-FWD-RETR30-02` (`retr30` nominal) | post-742 | 1 | `pre_registered_not_executed` | **no** | `ANULA` |
| `SIZING_RETR30_2X2` | post-742 | 2 | `pre_registered_not_executed` | **no** | `ANULA` |
| `H-FWD-RETR30-CORR32` | post-742 | 3 | `pre_registered_not_executed` | **no** | `ANULA` |
| `FWD8765-2026-12-01-A` | 742 | — | `phase0_prepared_not_executed` | **no** | `ANULA` |

`p1_reset` y `validity_240` no están asignados a post-742; `p1_reset` tiene OOS negativo y `validity_240` es un piloto de cobertura en otra muestra.

---

## 3. Regla de reclamación

1. **Pre-inscripción no reclama.** Un lock pre-registrado sigue sin muestra.
2. **T0 solo no reclama.** Crear una ventana/T0 no consume la muestra.
3. **La primera captura o procesamiento de una sesión reclama la muestra.** Desde ese momento la muestra queda consumida para ese lock.
4. **Solo un lock por muestra.** La reclamación se registra en `claims` con `sample_id`, `lock_id`, fecha y evidencia.
5. **La prioridad no reserva.** `retr30` es primera prioridad, pero si otro lock captura primero, `retr30` queda `ANULA`; el operador debe decidir antes de capturar.
6. **No hay reclamación retroactiva** ni reutilización de una muestra ya consumida.
7. **No se acorta la muestra** para “llegar” a un resultado ni se añaden sesiones después del cierre por conteo.

**P6 sigue abierto:** el registro no elige el lock ganador. Solo deja la regla y el estado `UNCLAIMED`.

---

## 4. ANULA por muestra compartida

**ID:** `ANULA-SHARED-SAMPLE`.

**Regla:** si dos o más locks capturan o procesan **cualquier** sesión de la misma muestra —solapamiento total o parcial—, el segundo y los posteriores quedan **ANULA por muestra compartida**. No hay resultado y no se rescata.

| Condición | Resultado |
|---|---|
| El lock no es el primero en reclamar la muestra | **ANULA** |
| Un lock post-742 captura 742, H1, W1–W6, 2024 o burn-in | **ANULA** |
| Cambia ventana, coste, feed, código, config o semilla después de ver resultados | **ANULA** |
| Hay más de un análisis final sobre la misma muestra | **ANULA** |
| Hay backfill, barras sintéticas, interpolación o sesión imputada | **ANULA** |

**Consecuencias:** no se emite decisión, no se promueve el candidato, no se reutiliza ni acorta la muestra, no se corrige editando el registro o el lock; se documenta el motivo y se para.

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA_A_CONFIRMATORIO`.

---

## 5. Estado de ejecución

| Guard | Valor |
|---|---|
| Forward iniciado | **no** |
| T0 creado | **no** |
| Captura iniciada | **no** |
| Motor/replay/backtest/paper | **no** |
| `analysis.json` | **no** |
| HTTP 8765 | **0** |
| SQLite 8765 abierta | **no** |
| Config 8765 escrita | **no** |
| 742 o post-742 tocadas | **no** |
| Commit / push | **no** |

---

## 6. Fuentes y hashes

| Fuente | SHA-256 | Uso |
|---|---|---|
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | W1–W6 y H1 |
| `reports/backtest/_windows.py` | `e2996372685e7efa1942a4a182f9f5698ab845f57c382a51b44f80a95b2752ed` | ventanas W1–W6 |
| `reports/forward_fase0_20261129/FASE0_FORWARD_742.md` | `bc233512dde5349ababe3779ca1698e3cfab186b0fbb05868a518c8a858fa44c` | ventana 742 |
| `reports/forward_fase0_20261129/fase0_forward_742.json` | `cb8cd5fe4d19b0868e4bb11753209f74ce589c58293bb21b488511ae57a24845` | ventana 742 |
| `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | `75607effe99e64bf4ff0142deb8fb2a316ef94204b15edf45a659c9fa6b06d97` | post-742 y `retr30` |
| `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json` | `7d7230f1c7653b8beb800fea3b4fbcd8b7ba3e19288ab303d475a729fc9398ef` | post-742 y sizing 2×2 |
| `reports/autoloop/pre_registro_forward_retr30_corr32_20261128.lock.json` | `eb470d446765ea4df08c4bc3807980d0044433ce932202321fc69c9ad98369da` | post-742 y CORR32 |
| `reports/cierre_nucleo_8765_20261130/CIERRE_NUCLEO_8765_20261130.md` | `5341bcebbc1e14383acc8d2924a6c2ca9329c8dcf38bae7708616a3e1fa6445d` | política de no reutilización |
| `docs/HIPOTESIS_CONTINUACION_SELECTIVA.md` | `eb2123600ade4f39769dae722fa0b9f15c755b7ea2e000ff3af31e4b88e670cf` | 2024 externo, 251 sesiones |

---

## 7. Límites

- El registro no elige un lock ni crea un T0.
- No se ejecutó ningún forward, replay, backtest ni paper.
- No se consultó el 8765 ni se abrió su SQLite.
- La prioridad de `retr30` no es una reclamación; P6 sigue abierto.
- La ventana post-742 no tiene fecha de fin fija; termina por conteo de 1.287 sesiones elegibles.
- Las 2024 sesiones son externas y no independientes para esta comparación.
- La pre-inscripción no reserva la muestra; solo la primera captura/procesamiento la reclama.
