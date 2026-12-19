# Propuesta de reclamación de la muestra post-742 — retr30

**Reclamación:** `CLAIM-POST742-RETR30-20261130` · **Schema:** `post742-sample-claim-proposal-v1`  
**Fecha:** 2026-11-30 · **Estado:** `proposed_not_effective` · **Can execute:** `false`  
**JSON:** `claim_post742_retr30_20261130.json`  
**Depende de:** registro `SAMPLE-ALLOC-8765-20261130` (P6 abierto), lock `H-FWD-RETR30-02` v1.1, fase 0 `phase0_prepared_not_executed`.

> Esta propuesta **no reclama** la muestra por sí sola, **no** cambia el estado `UNCLAIMED`, **no** crea T0 ni captura, **no** ejecuta forward/replay/backtest/paper y **no** consulta el 8765. Solo pide al operador que resuelva P6 asignando POST_742 en exclusiva a retr30 y declarando ANULA a los competidores.

---

## 0. Respuesta corta

La muestra post-742 tiene **1.287 sesiones** y tres candidatos registrados que suman **5.203 sesiones** de demanda. No caben juntos, y uno —CORR32— no cabe ni solo. Retr30 es el único candidato con fase 0 ya preparada y verificada, con un contraste de **una sola clave** y un N80 nominal que coincide exactamente con la oferta. Por eso se propone:

1. **Asignar POST_742 en exclusiva a `H-FWD-RETR30-02`.**
2. **Declarar ANULA a `SIZING_RETR30_2X2`, `H-FWD-RETR30-CORR32` y `H-FWD-RETR30-01`** sobre esta muestra.
3. **Mantener `can_execute=false`**: la asignación no autoriza ejecución.

La reclamación efectiva sigue siendo la **primera sesión capturada o procesada**, tal como exige el registro. Esta propuesta solo elimina la ambigüedad de quién puede capturarla.

---

## 1. Qué se reclama y qué no

| Se reclama | No se reclama |
|---|---|
| La ventana evaluable de **1.287 sesiones** desde `2029-12-17`. | La ventana de **742** (`2026-12-01` → `2029-11-30`). |
| El warm-up `2029-12-03` → `2029-12-14` **solo para indicadores**; no cuenta. | **H1** (`2026-07-01` → `2026-10-30`), sellada. |
| Derecho exclusivo de captura para `H-FWD-RETR30-02`. | **W1–W6**, **2024** y el **burn-in** `2026-11-23` → `2026-11-30`. |
| La resolución de **P6** en el registro. | Ejecución, T0, perfiles de ejecución, DB o promoción. |

El warm-up es una zona de fechas posterior a 742, pero **no es una muestra reclamable aparte**: se captura para calcular indicadores y sus sesiones no cuentan para las 1.287.

---

## 2. La muestra exacta

| Campo | Valor |
|---|---|
| `sample_id` | `POST_742` |
| Estado en el registro | `RESERVED_NOT_EXECUTED` |
| `claim_state` actual | **`UNCLAIMED`** |
| `assigned_lock` actual | **`null`** |
| Warm-up | `2029-12-03` → `2029-12-14`, **excluido** (0 sesiones contadas) |
| Primera sesión objetivo | `2029-12-17` |
| Sesiones objetivo | **1.287** |
| N80 exacto | `1286,536896` → `ceil` = 1.287 |
| Bloques F1–F6 | 214 / 215 / 214 / 215 / 214 / 215 = **1.287** |
| Fin | al cerrar la **1.287.ª sesión elegible**; sin fecha fija |
| Rolls y festivos | excluidos |
| Sesión incompleta | no cuenta y **no se imputa** |
| Relación con 742 | disjunta; **no se reutiliza** ninguna sesión |

La muestra es OOS por construcción: es posterior a 742 y no se solapa con H1, W1–W6, 2024 ni el burn-in.

---

## 3. Demanda agregada frente a oferta

| Lock | Muestra declarada | Sesiones | ¿Cabe en POST_742? |
|---|---|---:|---|
| `H-FWD-RETR30-02` (retr30 nominal) | `2029-12-17`, 1.287 | **1.287** | **sí, exacto** |
| `SIZING_RETR30_2X2` (L/S/R/RS) | `2029-12-17`, 1.287 | **1.287** | sí, pero excluyente |
| `H-FWD-RETR30-CORR32` | `2026-12-01`, 2.629 | **2.629** | **no: excede en 1.342** |
| **Demanda agregada** | | **5.203** | |
| **Oferta disponible** | | **1.287** | |

**Consecuencia:** la muestra permite **un solo lock nominal**. Retr30 y sizing 2×2 caben individualmente pero no juntos; CORR32 no cabe ni solo. La asignación exclusiva no es una preferencia: es la única compatible con el presupuesto de sesiones.

CORR32 no es solo un competidor: es **estructuralmente incompatible**. Su ventana arranca el `2026-12-01` y corre 2.629 sesiones (~10,6 años), de modo que solapa 742 y POST_742. Re-basarlo a 1.287 sesiones cambiaría su N80 y su gate Bonferroni, lo que también es ANULA.

---

## 4. Regla de reclamación y estados

La política del registro es explícita: **la pre-inscripción no reclama**, **la prioridad no reclama** y **la primera captura o procesamiento sí reclama**. Esta propuesta respeta esa regla y añade un estado intermedio de asignación.

| Desde | Evento | Hasta | Efecto |
|---|---|---|---|
| `UNCLAIMED` | el operador acepta esta propuesta | `ASSIGNED_NOT_CLAIMED` | `assigned_lock=H-FWD-RETR30-02`; reserva exclusiva; muestra **no consumida** |
| `ASSIGNED_NOT_CLAIMED` | primera sesión capturada o procesada por el lock | `CLAIMED` | muestra consumida; ningún otro lock puede usarla |
| `ASSIGNED_NOT_CLAIMED` | otro lock captura o procesa POST_742 | `ANULA` | la propuesta queda sin efecto; el otro lock consume la muestra |

**La captura gana a la propuesta.** Si otro lock captura antes de la aceptación, retr30 pasa a `ANULA-SHARED-SAMPLE`. Ni la prioridad ni este documento blindan la muestra.

---

## 5. ANULA para los otros locks

| Lock | Solapamiento | Motivo | Estado si se acepta | ¿Puede emitir resultado? |
|---|---|---|---|---|
| `SIZING_RETR30_2X2` | total, 1.287 | `ANULA-SHARED-SAMPLE` | `ANULA_BY_CLAIM` | **no** |
| `H-FWD-RETR30-CORR32` | total si ejecuta su ventana | `ANULA-FORBIDDEN-SAMPLE` + `ANULA-SAMPLE-SHORTENING` + `ANULA-SHARED-SAMPLE` | `ANULA_BY_CLAIM` | **no** |
| `H-FWD-RETR30-01` (v1.0) | parcial si ejecuta su ventana | `ANULA-PREDECESSOR` + `ANULA-FORBIDDEN-SAMPLE` | `SUPERSEDED` | **no** |

Reglas aplicables:

- **`ANULA-SHARED-SAMPLE`** — si otro lock captura o procesa **cualquier** sesión de POST_742, solapamiento total o parcial, queda ANULA y no hay resultado.
- **`ANULA-FORBIDDEN-SAMPLE`** — un lock post-742 que toque 742, H1, W1–W6, 2024 o burn-in queda ANULA.
- **`ANULA-SAMPLE-SHORTENING`** — acortar, alargar, re-basar o rellenar la muestra para hacerla caber en otro lock queda ANULA.
- **`ANULA-PREDECESSOR`** — ejecutar un lock ya sustituido para la misma pregunta queda ANULA.
- **`ANULA-MULTIPLE-ANALYSIS`** y **`ANULA-POST-RESULT-CHANGE`** — un solo análisis final; nada cambia después de ver resultados.

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA_A_CONFIRMATORIO`.

**Qué no significa ANULA.** No invalida la hipótesis ni el pre-registro como documento: solo impide que ese lock **produzca un resultado sobre esta muestra**. Los ficheros de los tres locks **no se modifican**; el ANULA se registra en este instrumento y, si se acepta, en el registro de asignación.

---

## 6. Por qué retr30

| Criterio | retr30 nominal | sizing 2×2 | CORR32 |
|---|---|---|---|
| Prioridad en el registro | **1** | 2 | 3 |
| Fase 0 | **preparada y verificada** (10 tests, 48/48 checks) | no | no |
| Contraste | **una sola clave** `or_retracement_pct` 0,382 → 0,30 | sizing + retr30 (4 brazos) | mismo retr30, gate corregido |
| Sesiones necesarias | **1.287** | 1.287 | 2.629 |
| Cabe en POST_742 | **sí, exacto** | sí | **no** |
| Perfiles L/R materializados | **sí** | no | no |
| `can_execute` | `false` | `false` | `false` |

La prioridad 1 del registro **no** es una reclamación; es solo el orden propuesto. Lo que hace defendible la asignación es la combinación de fase 0 completa, contraste de una clave y encaje exacto en el presupuesto.

---

## 7. Estado de ejecución

| Guarda | Valor |
|---|---|
| Forward iniciado | **no** |
| T0 creado | **no** |
| Captura iniciada | **no** |
| Ventana / feed / DB creados | **no** |
| Motor, replay, backtest, paper | **no** |
| `analysis.json` | **no** |
| HTTP 8765 | **0** |
| SQLite 8765 abierta | **no** |
| Config 8765 escrita | **no** |
| Proceso 8765 tocado | **no** |
| Registro de asignación modificado | **no** |
| Locks previos modificados | **no** |
| Commit / push | **no** |

La ruta reservada `data/forward/RETR30-2029-12-03-A/` **no existe**. No hay ventana `RETR30` ni `bars_forward.csv`.

---

## 8. Efecto sobre el registro (no aplicado)

Este documento **no** escribe en el registro. Si el operador acepta, el acto separado debe añadir:

```json
{
  "event_id": "ALLOC-20261130-POST742-RETR30-01",
  "type": "CLAIM_ASSIGNMENT_ACCEPTED",
  "sample_id": "POST_742",
  "lock_id": "H-FWD-RETR30-02",
  "previous_claim_state": "UNCLAIMED",
  "new_claim_state": "ASSIGNED_NOT_CLAIMED",
  "anula_locks": ["SIZING_RETR30_2X2", "H-FWD-RETR30-CORR32", "H-FWD-RETR30-01"],
  "resolution": "P6",
  "requires_operator_acceptance": true,
  "does_not_authorize_execution": true
}
```

Mientras ese evento no exista, el registro sigue con `claims: []`, `allocation_events: []`, `assigned_lock: null` y **P6 abierto**. La verificación comprueba precisamente eso.

---

## 9. Límites

- Esto es una **propuesta**: no reclama la muestra ni cambia el estado `UNCLAIMED`.
- La reclamación efectiva sigue siendo la primera sesión capturada o procesada; la aceptación solo **asigna y reserva**.
- La reclamación es del **lock nominal de 1.287 sesiones**. No convierte el resultado en confirmatorio corregido por familia: con 33 variantes el N80 corregido es **2.629** y no cabe en esta muestra.
- Un `PASA_A_CONFIRMATORIO` solo habilitaría **otro** pre-registro confirmatorio; no adopta retr30 ni toca el 8765.
- El p histórico de retr30 es **0,1396** y su IC95% incluye cero: el forward es necesario, no una confirmación.
- `next_open` es una modelización, no un fill real de bróker.
- ANULA a los competidores **no** invalida sus hipótesis ni sus documentos: solo les impide emitir resultado sobre POST_742.

---

## 10. Verificación

```bash
python reports/reclamacion_post742_20261130/verify_claim_post742_retr30_20261130.py
```

Comprueba, entre otras cosas: hashes del reclamante, del registro y de los tres competidores; que el registro sigue `UNCLAIMED` y sin eventos; que ningún lock previo cambió; que solo dos locks referencian la ventana 2029-12; que no existe la ventana RETR30; y que todas las guardas de no ejecución están en falso.

- `verification_claim_post742_20261130.json` — resultado de los checks.
- `SHA256SUMS` — integridad de los artefactos de la propuesta.
