# Pre-registro forward familia 0,33 / 0,34 / 0,30 — v1.1

**Versión:** 1.1  
**Fecha:** 2026-12-05  
**Hipótesis:** `H-FWD-FAM-033-034-2026-12-05`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.  
**Sustituye para ejecución a:** `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_2026-12-04.md` (v1.0), que queda histórico.  
**Naturaleza:** diseño y lock lógico. No crea perfiles, captura, CSV, DB ni ventana; no consulta el 8765; no abre H1; no ejecuta backtest, replay, forward ni paper; no autoriza promoción ni LIVE.

---

## 0. Respuesta corta

| Brazo | `or_retracement_pct` | Papel v1.1 | Puede promover |
|---|---:|---|---|
| **R33** | **0,33** | **primaria** | solo si pasa G0–G12 |
| **R34** | **0,34** | **sensibilidad** | no |
| **R30** | **0,30** | **control** | no |

- **Ledger de decisión:** `next_open` 1×, con `fill_model = next_open`, `series_mode = raw` y 0 no-fills primarios. `signal_price` no se usa para decidir.
- **Contraste primario:** `Δnet_1×(R33 − R30) > 0`, IC95 % inferior > 0 y p unilateral < **0,05/32 = 0,0015625**. Es el único test inferencial.
- **G11 es conciliación, no un umbral de fill rate:** 100 % de señales clasificadas, 0 duplicadas, 0 inventadas, 0 diferencias; el fill rate se reporta por brazo y régimen, sin mínimo.
- **Cambios frente a v1.0:** R34 deja de ser gate de robustez (desaparece G13) y pasa a sensibilidad; R30 deja de ser fallback (desaparece G14) y queda como control; se elimina cualquier umbral universal de 90 % de fills; se recalibra la futilidad del pilot.
- **No se promociona nada ahora.** `can_execute=false`; el 8765 y `profiles/live_8765/config.json` no se tocan.

---

## 1. Pregunta e hipótesis

En una muestra forward nueva, disjunta de W1–W6, H1, 2024, burn-in y la ventana P1:

> ¿R33 conserva un neto positivo y ejecutable, supera DD, concentración y bloques, y bate a R30 con fills conciliados en `next_open`?

- **H1 (primaria):** `Δnet_1×(R33 − R30) > 0`, IC95 % inferior > 0, p unilateral < 0,0015625.
- **H2 (despliegue):** `net_1×(R33) > 0`, `PF_1× ≥ 1,10`, `DD_1× ≤ 2.000`, `DD_2× ≤ 2.000`, `OOS_1× > 0`, `OOS_2× > 0`.
- **H3 (concentración):** B4 ≤ 70 % del neto, bloque máximo ≤ 70 %, ex-B4 > 0.
- **H4 (calidad):** ≥ 5/6 bloques positivos; ≥ 60 fills; conciliación 100 %.
- **H0:** R33 no supera G12 o falla un gate operativo. No se promociona “el que menos pierde”.

**Familia y multiplicidad:** solo R33−R30 es inferencial, con α = 0,05/32. R34 no añade alfa (es descriptivo) y R30 tampoco (es el control del contraste primario). No se añaden brazos, celdas, subgrupos, bloques ni ventanas después de ver los datos.

---

## 2. Ventana

| Elemento | Regla |
|---|---|
| H1 | `2026-07-01 → 2026-10-30`, 85 sesiones, sellado |
| Inicio | primera sesión elegible **≥ 2026-12-07** |
| Pilot | **742** sesiones elegibles desde el inicio |
| Confirmatorio | **5.002** sesiones elegibles desde el mismo inicio |
| Bloques | B1–B4 de 834; B5–B6 de 833 |
| OOS | B5 + B6 = 1.666 sesiones, definido antes de la primera captura |
| B4 | cuarto bloque; se reporta y se somete a G6 |
| Fin | cierre de la 5.002.ª sesión elegible; regla por conteo |
| Rolls / festivos / sesión incompleta | excluidos; no cuentan; no se imputan |
| H1 / W1–W6 / 2024 / burn-in / P1 | no se reutilizan |

742 es el 14,8 % de 5.002. Con la frecuencia histórica de R33 (72/362 ≈ 0,199), se esperan ~148 fills en 742 y ~995 en 5.002; R34 ~150/~1.008; R30 ~139/~939. El mínimo de 60 fills es integridad, no una razón para alargar.

---

## 3. Brazos, costes y configuración

Los tres brazos clonan la config viva y aplican **solo**:

```text
strategy.or_retracement_pct = 0,33 | 0,34 | 0,30
execution.fill_model = next_open
execution.commission_per_contract_side = 0,62
execution.slippage_ticks = 1
mode = paper
live.live_enabled = false
live.broker = none
feed.series_mode = raw
feed.exclude_roll_sessions = true
feed.loop_sessions = false
```

No se cambia stop, TP, validez, retest, sizing, SMT, ORB, cooldown, horario ni contratos. La comparación es de **una sola palanca**.

| Parámetro | 1× | 2× |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 USD | 1,24 USD |
| Slippage por lado | 1 tick | 2 ticks |
| Tick / tick value / point value | 0,25 / 0,50 / 2,00 | igual |
| `max_slippage_ticks` | 4 | 4 |

El 2× no cambia señales, tamaño ni geometría; solo comisiones y slippage. Si no se puede medir el 2×, el estado es `INCONCLUSO`.

| Fuente | Ruta / SHA-256 |
|---|---|
| Config viva | `profiles/live_8765/config.json` — `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (hash de referencia del 2026-12-04; **no releído en este acto**) |
| Raw de referencia | `data/real/bars_mnq_nq_es_1m.csv` — `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Ajustada (solo sensibilidad de fills) | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv` — `1c80da8b312f06a329caf30dc3a1505949f31e0bacd72bc14349282dffed3e5f` |
| Holdout | H1 `2026-07-01 → 2026-10-30`, 85 sesiones, sellado |

Cualquier cambio de config, código, feed o coste después de la primera captura **ANULA** el forward.

---

## 4. Ledger `next_open` y conciliación (G11)

- **Señal elegible:** señal de R33, R34 o R30 en una sesión elegible.
- **Fill:** ejecución de al menos 1 contrato en la primera vela ≥ `entry_ts`, a `open + direccion·1 tick`.
- **No-fill:** señal sin ejecución; se excluye del P&L; no se imputa, no se convierte en TP ni en stop.
- **P&L:** `(exit − entry_observed) × dirección × qty × 2,00 − fees`, con slippage adverso del régimen.
- **Ledger ejecutable:** solo fills; los no-fills se reportan aparte como puente contable.
- **Sin look-ahead:** la decisión de fill usa solo datos ≤ `entry_ts + 60 s`.
- **Una sola pasada:** no se cambia la ventana, el slippage, el tamaño ni el modelo después de ver fills.

Cada señal debe quedar en **exactamente una** categoría:

```text
fillable_at_fill_bar
fillable_later
never_fillable_before_exit
```

**G11 (conciliación):** 100 % clasificadas, 0 duplicadas, 0 inventadas, 0 diferencias entre captura, ledger y ejecutor. Cualquier discrepancia no explicada → `INCONCLUSO` o `ANULA`, nunca PASS. El `fill_rate` se reporta por brazo y régimen; **no se usa para rescatar** un neto bajo ni tiene mínimo de 90 %. El umbral de >10 % `unclassifiable` es una regla de parada de integridad, no una tolerancia a G11: si se cruza, el forward es `INCONCLUSO`. Si la cobertura mensual es < 80 % o faltan > 5 sesiones consecutivas, también `INCONCLUSO`.

**Regla de lectura del ledger ajustado:** el haircut de fills sobre la serie ajustada con ventana `entry_ts..exit_ts+60` está **retirado** (clasificaba como no-fill niveles ya tocados entre trigger y entry). Si se reporta como sensibilidad, debe usar `trigger_ts..exit_ts+60`; con esa ventana R33/R34 dan 0 no-fills y el mismo neto que raw. No es el ledger de decisión.

---

## 5. Gates

Se evalúan **una sola vez** al cierre de la 5.002.ª sesión, sobre `next_open` 1× salvo G3/G5 (2×). G0–G11 aplican a R33; R30 solo necesita G10–G11 válidos; R34 no tiene gates.

| # | Gate | Regla | Si falla |
|---:|---|---|---|
| G0 | Neto | `net_1× > 0` | `NO_PASA` |
| G1 | PF | `PF_1× ≥ 1,10` | `NO_PASA` |
| G2 | OOS 1× | `net_1×(B5+B6) > 0` | `NO_PASA` |
| G3 | OOS 2× | `net_2×(B5+B6) > 0` | `NO_PASA` |
| G4 | DD 1× | `DD_1× ≤ 2.000` | `NO_PASA` |
| G5 | DD 2× | `DD_2× ≤ 2.000` | `NO_PASA` |
| G6 | B4 | `net(B4) / net(total) ≤ 70 %` | `NO_PASA` |
| G7 | Bloque máximo | `max(net(Bi)) / net(total) ≤ 70 %` | `NO_PASA` |
| G8 | Ex-B4 | `net(total) − net(B4) > 0` | `NO_PASA` |
| G9 | Bloques | `≥ 5/6` con neto positivo | `NO_PASA` |
| G10 | Fills | `≥ 60` | `INCONCLUSO` |
| G11 | Conciliación | 100 % exacta; fill rate reportado | `INCONCLUSO` / `ANULA` |
| G12 | Primario | IC95 % inferior de `Δnet_1×(R33−R30) > 0` y p < 0,0015625 | `NO_PASA` |

**Notas:** DD sobre curva de fills, capital 25.000, peak-to-trough, sin redondear. PF = ganancia bruta / |pérdida bruta|; sin pérdidas → `INCONCLUSO`. Ops = fills, no señales. B4 es el cuarto bloque forward, no el W4 histórico. G6/G7/G8 usan el neto total del brazo.

---

## 6. Nota de potencia (read-only)

Serie histórica: 362 sesiones, P&L por sesión con 0 en sesiones sin trade. Δ(R33−R30) = 2.138,82; 5,908 $/sesión; SD 59,43; SE 3,12; IC95 [−0,21; 12,03]; p 0,029 iid / **0,053 Newey-West**. El punto in-sample no es significativo con autocorrelación y está seleccionado de la vecindad 0,28–0,34.

| Escenario | δ/sesión | Δ total 5.002 | Potencia | MDE80 | Futilidad 2.500 | Duración esperada |
|---|---:|---:|---:|---:|---:|---:|
| Observado | 5,908 | 29.553 | 100,0 % | 3,191 | 12,2 % | 17,8 años |
| Mitad | 2,954 | 14.777 | 71,2 % | 3,191 | 57,5 % | 10,1 años |
| Cero | 0 | 0 | 0,16 % (= α) | 3,191 | 93,9 % | 4,0 años |

- Con σ Newey-West (69,54): potencia 99,9 % al observado y **52,0 % a la mitad**; MDE80 3,740 $/sesión.
- Potencia esperada con priors: 85,5 % (posterior plano), 56,0 % (centrado en la mitad), **34,1 %** (escéptico sd 6), 27,2 % (sd 4).
- 5.002 sesiones = **19,85 años** a 252/año; el pilot = 2,94 años. Para 80 % al observado bastan 1.459 sesiones; para 80 % a la mitad, 5.835.
- **Lectura:** el diseño está potenciado solo si se cree el punto in-sample; a la mitad queda en 71 %, y con escepticismo la potencia esperada es 27–56 %. La decisión de ejecutarlo es una preferencia sobre 20 años, no un problema de tamaño.

Detalle y reproducción: `docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md` y `reports/potencia_forward_5002_20261205/`.

---

## 7. Criterio de parada

### 7.1 Mirada intermedia: 742 sesiones

Una sola mirada, de **seguridad, futilidad e integridad**, no de eficacia. No declara PASS ni cambia N.

| Regla | Umbral | Consecuencia |
|---|---|---|
| Daño R33 | `DD_1× > 2.000` o `DD_2× > 2.000` | `DESCARTA`; no continúa |
| Futilidad primaria | `Δnet_1×(R33−R30) < 2.500` | `INCONCLUSO`; no gasta las 4.260 restantes |
| Futilidad direccional | `Δ ≤ 0` y p unilateral > 0,50 | `INCONCLUSO` |
| Integridad | cobertura < 80 %, > 5 sesiones seguidas, hash distinto, fills no conciliados, `unclassifiable` > 10 % | `ANULA` / `INCONCLUSO` |

**Calibración del umbral 2.500:** con el efecto observado (5,908) y SE a 742 de 2,182, la falsa parada es **12,2 %**; a la mitad, 57,5 %; con efecto cero, 93,9 %. El umbral v1.0 de 3.690 tenía **33,4 %** de falsa parada al efecto observado: mataba un programa verdadero una de cada tres veces. Se elige 2.500 para dejarla en 12,2 % sin perder capacidad de parar un nulo (93,9 %). El coste es más tiempo esperado bajo efectos débiles (10,1 años a la mitad, 4,0 con cero).

**R34 y R30 en el pilot:** R34 es sensibilidad; su daño no detiene el trial. R30 es control; si su DD lo invalida o su ledger no concilia, el estado es `INCONCLUSO` (no se sustituye el control). No hay parada por éxito; un resultado intermedio positivo no se reporta como PASS.

### 7.2 Cierre final

Se analiza **una sola vez** al cierre de la 5.002.ª sesión. No se añaden sesiones, bloques, brazos, umbrales ni subgrupos. Si no se alcanzan 5.002, faltan fills, falta el 2× o falla la conciliación → `INCONCLUSO`; **no se amplía**. Si falla cualquier gate → consecuencia de la tabla; **no se rescata** con R34, R30, TP3, límites, filtros B4-only, “quitar no-fills” ni “contar no-fills”.

Secuencia: cerrar captura y congelar CSV con hash → verificar mismo feed/periodo/costes → señales y fills por brazo → clasificar y conciliar por `signal_id` → G10–G11 → G0–G9, G12 → emitir **un solo estado** y un solo informe.

---

## 8. Estados de decisión

| Estado | Condición | Acción |
|---|---|---|
| **PASA_R33** | R33 pasa G0–G12; R30 con G10–G11 válidos | Habilita un **nuevo** pre-registro de despliegue; no toca el 8765 ni autoriza LIVE |
| **NO_PASA** | R33 falla G0–G9 o G12; o R30 no es control válido | Se mantiene el 8765; **no** se baja a R30 ni se promociona R34 |
| **INCONCLUSO** | <60 fills, muestra incompleta, 2× ausente, cobertura <80 %, fills no conciliados, p no evaluable | No se adopta; no se amplía |
| **ANULA** | H1/W1–W6/2024/burn-in/P1 reutilizados, backfill, cambio de config/feed/coste/código, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > PASA_R33 > NO_PASA`. Desaparecen `FRAGIL_R33`, `ROBUSTEZ_R34` y `FALLBACK_R30`: no hay estados de promoción para R34/R30.

---

## 9. Fase 0 (no iniciada)

1. Tres perfiles inmutables que clonan la config viva y solo cambian `or_retracement_pct`, `fill_model`, `paper`, `live=false`, `feed.series_mode=raw`, `exclude_roll_sessions=true`, `loop_sessions=false`.
2. Verificador: los tres difieren de la fuente solo en las claves permitidas; entre sí solo en `or_retracement_pct`; mismo `csv_path`, `next_open`, costes y ventana; hash de config sin cambios; captura empieza ≥ 2026-12-07 y no contiene H1/W1–W6/2024/burn-in/P1.
3. Una captura forward única; tres replays offline; ningún brazo envía órdenes, abre broker, escribe DB ni llama al 8765.
4. Ledger y clasificador de fills con assert de identidad; 100 % de señales clasificadas; 2× reproducible; ≥60 fills esperados.

Si algo falla, `can_execute=false`.

---

## 10. Prohibiciones y controles

1. No se ejecuta backtest, replay, forward, paper ni LIVE.
2. No se crea ventana, perfil, captura, CSV, DB ni orden.
3. No se consulta el 8765 por HTTP ni se toca su proceso.
4. No se modifica `profiles/live_8765/config.json`, su DB, `data/`, H1, W1–W6, 2024, burn-in ni P1.
5. No se modifica ningún lock o documento previo; la v1.0 queda histórica.
6. No se promociona R33, R34 ni R30; no se autoriza LIVE.
7. No se hace commit ni push.

**Controles de cierre:** hash de config antes/después, listener 8765 `127.0.0.1:8765` sin cambios, sin órdenes, sin DB, sin reinicio, sin H1.

---

## 11. Resumen machine-readable

```json
{
  "schema": "forward-family-r33-r34-preregistration-v1.1",
  "status": "pre_registered_not_executed",
  "can_execute": false,
  "date": "2026-12-05",
  "hypothesis": "H-FWD-FAM-033-034-2026-12-05",
  "supersedes_for_execution": "docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_2026-12-04.md",
  "arms": {
    "R33": {"or_retracement_pct": 0.33, "role": "primary", "promotable": true},
    "R34": {"or_retracement_pct": 0.34, "role": "sensitivity", "promotable": false},
    "R30": {"or_retracement_pct": 0.30, "role": "control", "promotable": false}
  },
  "window": {
    "holdout_h1": {"start": "2026-07-01", "end": "2026-10-30", "sessions": 85, "sealed": true},
    "start_rule": "first eligible session >= 2026-12-07",
    "pilot_sessions": 742,
    "confirmatory_sessions": 5002,
    "blocks": [834, 834, 834, 834, 833, 833],
    "oos_blocks": ["B5", "B6"],
    "no_extension": true
  },
  "ledger": {"decision": "next_open", "cost_regime": "1x", "series_mode": "raw", "no_fill_imputation": true},
  "gates": {
    "net_1x_min_exclusive": 0,
    "pf_1x_min": 1.10,
    "oos_1x_min_exclusive": 0,
    "oos_2x_min_exclusive": 0,
    "dd_1x_max": 2000.0,
    "dd_2x_max": 2000.0,
    "b4_share_max": 0.70,
    "max_block_share_max": 0.70,
    "ex_b4_min_exclusive": 0,
    "positive_blocks_min": 5,
    "ops_min": 60,
    "fill_reconciliation": "100_percent_exact",
    "primary_p_one_sided_max": 0.0015625
  },
  "stopping": {
    "pilot_742": {
      "dd_stop_primary": 2000.0,
      "futility_delta_1x_below": 2500.0,
      "directional_p_above": 0.50,
      "no_success_at_interim": true
    },
    "final_5002": "one_shot_no_extension"
  },
  "states": ["PASA_R33", "NO_PASA", "INCONCLUSO", "ANULA"],
  "integrity": {"same_feed_all_arms": true, "same_costs_all_arms": true, "no_signal_price": true, "no_h1": true, "no_live_8765": true}
}
```

---

## 12. Fuentes

| Fuente | Uso |
|---|---|
| `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_2026-12-04.md` | v1.0; queda histórica |
| `docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md` | potencia, MDE y futilidad |
| `docs/BRIEF_DECISION_FAMILIA_033_034_2026-12-05.md` | decisión y ranking |
| `reports/estres_2x_bloques_r34_r30_20261205/` | 2× y bloques de R34/R30 |
| `reports/raw_vs_adjusted_20261205/` | raw vs adjusted |
| `reports/comparacion_viva_vs_original_raw_20261204/` | ledger raw `next_open` |
| `reports/reprice_retr33_34_20261202/` | ledger ajustado retirado |
| `docs/AUDITORIA_EJECUCION_TCA_2026-12-05.md` | medición de fills/slippage/latencia |

**Veredicto de este acto:** diseño congelado, **no ejecutado**. R33 primaria y única promotable; R34 sensibilidad; R30 control. Nada se promociona, no se toca el 8765 y `can_execute=false`.
