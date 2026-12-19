# Verificación de cifras — retr30, validity_240 y p1_reset

**Run:** `VERIF-CIFRAS-INFORME-20261130` · **Schema:** `cifras-informe-verification-v1`  
**Informe verificado:** `reports/auditoria_8765_viva_20261129/AUDITORIA_8765_VIVA_20261129.md`, §5  
**SHA-256 del informe:** `572bc0c82ee4da3206983e4dd5c99e54fb766a118af0ed86eaf6c1e29d7a6ac3`  
**Resultado:** 22 cifras · **18 reproducidas** · **4 solo trazadas** · **0 no encontradas** · 40/40 checks  
**Ejecución:** ninguna. Sin backtest, replay, forward, paper ni acceso al 8765.

---

## 0. Respuesta corta

| Candidata | Cifra de titular citada | Veredicto |
|---|---:|---|
| `retr30` | **+2.809,48** | **REPRODUCIDA** — 8/8 cifras recalculadas desde 68 operaciones |
| `validity_240` | **+1.034,52** | **REPRODUCIDA** — 6/6 cifras recalculadas desde la curva de 362 sesiones |
| `p1_reset` | **+510,64** | **PARCIAL** — 4/8 recalculadas; **DD y 2× no se recalculan** |

Las tres cifras de titular se reproducen. Lo que **no** se reproduce en esta pasada es el **DD de `p1_reset` (1.947,82)**, su **delta de DD (−106,64)** y su **2× (1.607,02 / 2.044,14)**: solo existen como agregado primario, sin curva ni ledger de operaciones con el que recalcularlos. Quedan marcados `SOLO_TRAZADA`.

---

## 1. Método

No se ejecutó nada. Cada cifra se recalculó desde un artefacto local distinto del informe:

| Candidata | Fuente primaria | Recalculo |
|---|---|---|
| `retr30` 1× | `reports/autoloop/improvement_proposals_20261126.json` | Suma de `pnl` de 68 operaciones; DD por `exit_ts` |
| `retr30` 2× | `reports/autoloop/improvement_proposals_20261126_2x.json` | Ídem sobre 68 operaciones 2× |
| `validity_240` | `reports/backtest/equity_continuous_dev.json` | Curva diaria de equity de 362 puntos; DD pico-valle |
| `p1_reset` 1× | `reports/autoloop/live_manual_vs_original_20261126.json` | Suma de neto y ops por ventana W1–W6 |
| `p1_reset` 2× | `reports/autoloop/tabla_9_9_1_audit_20261126.json` | Solo lectura del agregado |

Los hashes de las seis fuentes están fijados en el verificador y comprobados en cada ejecución.

---

## 2. `retr30` — REPRODUCIDA (8/8)

Base: manual viva `next_open` (72 ops, 1.481,62 / DD 2.054,46), recalculada también desde sus operaciones.

| Cifra | Citada | Recalculada | Estado |
|---|---:|---:|---|
| Ops | 68 | **68** | REPRODUCIDA |
| Neto 1× | 4.291,10 | **4.291,10** | REPRODUCIDA |
| DD 1× | 1.683,42 | **1.683,42** | REPRODUCIDA |
| Delta 1× | **+2.809,48** | **+2.809,48** | REPRODUCIDA |
| Delta DD | −371,04 | **−371,04** | REPRODUCIDA |
| OOS W5–W6 | 610,04 | **610,04** (12 ops) | REPRODUCIDA |
| Neto 2× | 3.951,70 | **3.951,70** | REPRODUCIDA |
| DD 2× | 1.750,84 | **1.750,84** | REPRODUCIDA |

El recálculo coincide al céntimo. **Advertencia:** el **+2.809,48** usa el **set publicado** (incluye los 9 no-fills de L y 4 de R). Sobre el set ejecutable, R deja 3.200,96 frente a −806,24 de L: el delta ejecutable es **+4.007,20**. El OOS de 610,04 coincide en ambos sets porque W5–W6 no tiene no-fills de R (12 ops).

---

## 3. `validity_240` — REPRODUCIDA (6/6)

La curva diaria permite recalcular el neto y el DD sin leer el agregado.

| Cifra | Citada | Recalculada | Estado |
|---|---:|---:|---|
| Ops | 51 | **51** | REPRODUCIDA |
| Neto 1× | 1.695,96 | **1.695,96** | REPRODUCIDA |
| DD 1× | 1.583,44 | **1.583,44** | REPRODUCIDA |
| Delta vs original | **+1.034,52** | **+1.034,52** | REPRODUCIDA |
| Delta DD | −384,38 | **−384,38** | REPRODUCIDA |
| Peso de W4 | 119,9 % | **119,9 %** | REPRODUCIDA |

W5 (`−1.036,52`) y W6 (`−392,62`) son negativas, como dice el informe. **Advertencia:** lo reproducido es el tramo **150→240 sobre la original**; el tramo **210→240 sobre la viva** sigue sin medir.

---

## 4. `p1_reset` — PARCIAL (4/8)

| Cifra | Citada | Recalculada | Estado |
|---|---:|---:|---|
| Ops | 46 | **46** | REPRODUCIDA |
| Neto 1× | 1.992,26 | **1.992,26** | REPRODUCIDA (suma de 6 ventanas) |
| Delta 1× | **+510,64** | **+510,64** | REPRODUCIDA |
| OOS W5–W6 | −1.875,44 | **−1.875,44** (13 ops) | REPRODUCIDA |
| DD 1× | 1.947,82 | — | **SOLO_TRAZADA** |
| Delta DD | −106,64 | −106,64 aritmético | **SOLO_TRAZADA** |
| Neto 2× | 1.607,02 | — | **SOLO_TRAZADA** |
| DD 2× | 2.044,14 | — | **SOLO_TRAZADA** |

El neto se reconstruye sumando las seis ventanas (`1.700,06 + 445,44 − 238,40 + 1.960,60 − 1.240,22 − 635,22 = 1.992,26`) y el OOS sale de W5+W6. El **DD no es aditivo**: no hay curva ni ledger de las 46 operaciones, así que `1.947,82` y el 2× solo se pueden copiar del agregado. No se presentan como reproducidos.

---

## 5. No reproducidas en esta pasada

| Cifra | Valor | Motivo |
|---|---:|---|
| `p1_reset` DD 1× | 1.947,82 | Sin curva ni ledger de operaciones; solo agregado |
| `p1_reset` delta DD | −106,64 | Depende del DD anterior |
| `p1_reset` neto 2× | 1.607,02 | Solo agregado de `tabla_9_9_1_audit_20261126.json` |
| `p1_reset` DD 2× | 2.044,14 | Ídem; sin curva 2× de p1 |

No hay ninguna cifra **ausente** ni **desmentida**: las cuatro son consistentes con la fuente, pero no se recalculan con la evidencia local disponible. Para cerrarlas haría falta el ledger de las 46 operaciones (1×) y de las 46 en 2×, que no está en el repo.

---

## 6. Advertencias de lectura

- **`retr30` mide el set publicado**, no el ejecutable. El +2.809,48 es correcto para lo que dice la tabla, pero no es un PnL ejecutable; el ejecutable es +4.007,20 y el OOS ejecutable no es el citado.
- **`validity_240` mide 150→240 sobre la original**, no 210→240 sobre la viva. Reproducir la cifra no valida el cambio propuesto para la config actual.
- **`p1_reset` es un bundle de cinco cambios** (contratos, SL, TP, entry reference y trigger). El +510,64 no aísla ninguno.
- **OOS reutilizado:** el W5–W6 se usó en la selección de variantes; no es un holdout limpio. El informe ya lo declara.
- Reproducir una cifra **no** valida el backtest que la produjo ni autoriza promoción.

---

## 7. Guardas y verificación

| Guarda | Valor |
|---|---|
| Backtest / replay / forward / paper | **no** |
| Captura o ventana nueva | **no** |
| HTTP 8765 | **0** |
| SQLite 8765 | **no abierta** |
| Config 8765 | **sin cambios** (`1b981d24…f945f81c` antes y después) |
| Ventana `RETR30` | **ausente** |
| Commit / push | **no** |

**40/40 checks** en `verification_cifras_informe_20261130.json`: hashes de las seis fuentes, presencia de las cifras en el informe, cada recálculo y las guardas.

```bash
python reports/verificacion_cifras_informe_20261130/verify_cifras_informe_20261130.py
```
