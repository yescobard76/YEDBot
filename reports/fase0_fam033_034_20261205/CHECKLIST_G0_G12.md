# Checklist G0–G12 — fase 0 read-only

**Estado:** `BLOCKED_WINDOW` · **can_execute:** `false`  
**Fuente:** `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md`  
**Perfiles:** `reports/fase0_fam033_034_20261205/profiles/`

## 0. Checks de fase 0

- [x] Base congelada `1b981d…` verificada.
- [x] Tres perfiles R33/R34/R30 materializados.
- [x] Diff contra la base: solo las cinco claves permitidas.
- [x] Diff entre brazos: solo `strategy.or_retracement_pct`.
- [x] `paper`, `live_enabled=false`, `fill_model=next_open`, `series_mode=raw`, `loop_sessions=false`.
- [x] Ventana/feed/DB ausentes; no se creó ningún artefacto de ejecución.
- [x] `can_execute=false` y `execution_authorized=false`.
- [ ] Ventana legal y disjunta de P1. **Bloqueado:** el piloto empieza dentro de P1.
- [ ] Piloto 742 dentro de `FORWARD_END`. **Bloqueado:** quedan ~738 sesiones desde 2026-12-07.
- [ ] Confirmatorio 5.002 dentro del harness. **Bloqueado:** el harness permite ~742.

## 1. Gates G0–G12

| # | Regla | Evidencia prevista | Estado |
|---|---|---|---|
| **G0** | `net_1x > 0` | `analysis.json#net_1x` | **BLOCKED_WINDOW** |
| **G1** | `PF_1x >= 1.10` | `analysis.json#pf_1x` | **BLOCKED_WINDOW** |
| **G2** | `net_1x(B5+B6) > 0` | `analysis.json#oos_1x` | **BLOCKED_WINDOW** |
| **G3** | `net_2x(B5+B6) > 0` | `analysis.json#oos_2x` | **BLOCKED_WINDOW** |
| **G4** | `DD_1x <= 2.000` | `analysis.json#dd_1x` | **BLOCKED_WINDOW** |
| **G5** | `DD_2x <= 2.000` | `analysis.json#dd_2x` | **BLOCKED_WINDOW** |
| **G6** | `net(B4) / net(total) <= 70 %` | `analysis.json#b4_share` | **BLOCKED_WINDOW** |
| **G7** | `max(net(Bi)) / net(total) <= 70 %` | `analysis.json#max_block_share` | **BLOCKED_WINDOW** |
| **G8** | `net(total) - net(B4) > 0` | `analysis.json#ex_b4` | **BLOCKED_WINDOW** |
| **G9** | `>= 5/6` bloques con neto positivo | `analysis.json#positive_blocks` | **BLOCKED_WINDOW** |
| **G10** | `>= 60` fills | `ledger.jsonl#fills` | **BLOCKED_WINDOW** |
| **G11** | 100 % de señales conciliadas; 0 imputadas | `capture/manifest.json` + `ledger.jsonl` | **BLOCKED_WINDOW** |
| **G12** | `Δnet_1x(R33-R30) > 0`, IC95 inferior > 0, p < 0,0015625 | `analysis.json#primary` | **BLOCKED_WINDOW** |

## 2. Pilot 742

| Regla | Umbral | Estado |
|---|---|---|
| Daño R33 | `DD_1x > 2.000` o `DD_2x > 2.000` → `DESCARTA` | **BLOCKED_WINDOW** |
| Futilidad primaria | `Δnet_1x(R33-R30) < 2.500` → `INCONCLUSO` | **BLOCKED_WINDOW** |
| Futilidad direccional | `Δ <= 0` y p unilateral > 0,50 → `INCONCLUSO` | **BLOCKED_WINDOW** |
| Integridad | cobertura < 80 %, > 5 sesiones seguidas, hash distinto, fills no conciliados, `unclassifiable` > 10 % | **BLOCKED_WINDOW** |

El pilot es una mirada de seguridad/futilidad/integridad: no declara PASS ni cambia N.

## 3. Confirmatorio 5.002

| Regla | Umbral | Estado |
|---|---|---|
| Ventana | 5.002 sesiones elegibles desde el mismo inicio | **BLOCKED_WINDOW** |
| Bloques | B1–B4 de 834; B5–B6 de 833 | **BLOCKED_WINDOW** |
| OOS | B5+B6 = 1.666 sesiones | **BLOCKED_WINDOW** |
| Cierre | una sola mirada; sin extensión | **BLOCKED_WINDOW** |

## 4. Estados de decisión

| Estado | Condición | Acción |
|---|---|---|
| **PASA_R33** | R33 pasa G0–G12; R30 con G10–G11 válidos | Habilita un nuevo pre-registro de despliegue; no toca el 8765 |
| **NO_PASA** | R33 falla G0–G9 o G12; o R30 no es control válido | Se mantiene el 8765; no se baja a R30 ni se promociona R34 |
| **INCONCLUSO** | < 60 fills, muestra incompleta, 2× ausente, cobertura < 80 %, fills no conciliados, p no evaluable | No se adopta; no se amplía |
| **ANULA** | H1/W1–W6/2024/burn-in/P1 reutilizados, backfill, cambio de config/feed/coste/código, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |

## 5. Bloqueos actuales

- **`P1_WINDOW_OVERLAP`**: El piloto empieza el 2026-12-07, dentro de P1 (2026-12-01..2029-11-30, 742 sesiones evaluadas), que el v1.1 §2 declara no reutilizable. El lock P1 reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json reserva esa ventana y dice que solo un plan puede usarla.
- **`PILOT_DOES_NOT_FIT_FORWARD_WINDOW`**: El harness solo permite 2026-12-01..2029-11-30. P1 tiene 742 sesiones evaluadas desde el 2026-12-01; al empezar el 2026-12-07 quedan ~738, menos que las 742 del piloto. El piloto terminaría después de FORWARD_END y guard_window lo rechazaría.
- **`CONFIRMATORY_DOES_NOT_FIT_FORWARD_WINDOW`**: 5.002 sesiones desde el 2026-12-07 son ~19,85 años (~2046), muy por fuera de FORWARD_END=2029-11-30. El harness solo permite ~742 sesiones; init_capture/guard_window rechazan cualquier fecha posterior.

## 6. Límites

- No hay datos forward; los gates no se han evaluado.
- El checklist es de preparación, no de resultados.
- La fase 0 no autoriza promoción ni LIVE.
