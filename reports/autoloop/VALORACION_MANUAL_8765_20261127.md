> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Valoración manual 8765 vs original y mejoras priorizadas

**Fecha:** 2026-11-27  
**Naturaleza:** consolidación read-only desde JSON persistidos. No ejecuta backtest, forward, replay ni captura; no lee H1; no escribe config, DB ni el 8765.  
**Generador:** `reports/autoloop/build_valoracion_manual_8765_20261127.py`  
**Salida machine-readable:** `reports/autoloop/valoracion_manual_8765_20261127.json`

## 0. Veredicto

La manual 8765 **no demuestra** que mejore a la original. Con el fill real `signal_price`, el punto es +4.550,66 USD, pero el p percentil es 0,0996 y el IC95 % incluye cero; además, 3.069,04 de los 3.889,22 del delta aparente frente a la original son efecto de fill. Con el fill ejecutable `next_open`, el delta es +820,18 USD, p one-sided 0,3644 (two-sided derivado 0,7288), IC95 % [−3.695,94; +5.247,44] y MDE80 6.445,24: **dentro del ruido**. No se puede afirmar que sea mejor; tampoco que sea peor.

El servicio del 8765 está levantado pero el bot está **`stopped`/paper**. No hay forward en vivo; la muestra es el backtest persistido W1–W6 (362 sesiones). Los JSON trade-level/§9.8 son brazos sobre la **manual 10/300**, no sobre la viva 8/300, así que no se usan como proxy de la viva.

**La evidencia disponible no permite afirmar que la configuración manual sea más rentable que la original.** Tampoco permite afirmar lo contrario: el resultado es **no demostrado**, no una prueba de inferioridad. La validación sintética de §4.1 muestra que los p centrados de `min_stop` y `excl_1130` L10 y cualquier IC estacionario L=5 de 43–48 operaciones son sensibilidades nominales, no evidencia robusta; **ninguna recomendación de §5 se apoya en ellos**.

## 1. Configuración y muestra

| Elemento | Manual viva | Original |
|---|---|---|
| Contratos / stop | 8 / 300 ticks | 5 / 200 ticks |
| Validez / retesteo | 210 min / 24 ticks | 150 min / 12 ticks (parche canónico en memoria) |
| TP | 2,0 R | 3,0 R |
| Entrada | `or_retracement` 0,382 / `touch` | `or_mid` / `close` |
| Fill | **`signal_price`** | **`next_open`** |

Muestra W1–W6: **362 sesiones**, 2025-01-10 a 2026-06-30, capital 25.000 USD, coste 1× 0,62/lado + 1 tick y estrés 2× 1,24/lado + 2 ticks. IS = W1–W4; OOS = W5–W6.

## 2. Manual 8765 vs original — 1×

| Configuración | Fill | Ops | Ses. activas | Neto | Exp./op | p percentil / IC95 | Centrado / básico | MDE80@362 | Veredicto |
|---|---|---|---|---|---|---|---|---|---|
| Original (referencia) | next_open | 38 | 38 | +661,44 USD | +17,41 USD | n/a | n/a | n/a | Referencia |
| Manual viva 8/300 (cargada) | signal_price | 72 | 72 | +4.550,66 USD | +63,20 USD | p=0,0996; IC [-687,32; 8.814,49] | p n/a; IC básico [-1.036,05; 8.465,76] | n/a | No distinguible; 78,91% del delta es fill. |
| Manual viva 8/300 (fair fill) | next_open | 72 | 72 | +1.481,62 USD | +20,58 USD | p 1-lado=0,3644; 2-lados=0,7288; IC [-3.695,94; 5.247,44] | p n/a; IC básico [-3.607,08; 5.336,30] | +6.445,24 USD | No distinguible; MDE > delta. |

**Lectura.** La manual cargada (`signal_price`) tiene más neto y expectativa, pero el p percentil 0,0996 no cruza α y el IC incluye cero. El IC básico derivado de los cuantiles publicados es [-1.036,05; 8.465,76]; el p centrado no está persistido y no se fabrica. Su DD es 1.330,82 a 1× y 1.371,14 a 2×. El bootstrap de sesiones activas da n=78, p=0,1296 e IC [−1.080,48; +8.811,42]. El `signal_price` no es una mejora de estrategia: 78,91 % del delta aparente es fill.

La fila `next_open` es la comparación contable justa: +820,18 USD, p one-sided 0,3644, CI [−3.695,94; +5.247,44], MDE80 6.445,24. El p two-sided derivado de las dos colas es 0,7288; el p/IC centrado no está persistido. **No distinguible del ruido.**

El contraste manual-original **no forma parte de las 32 variantes**: no hay corrección familiar que aplicar, pero su p ya es > 0,05. El MDE de `signal_price` no está persistido y no se deriva de los cuantiles; se declara n/a en vez de fabricarlo.

## 3. Manual 8765 vs original — 2× (estrés)

| Configuración | Ops | Neto | Exp./op | p/IC por sesión | Centrado | Veredicto |
|---|---|---|---|---|---|---|
| Original | 38 | +347,38 USD | +9,14 USD | n/a | n/a | Referencia |
| Manual signal_price | 72 | +3.954,80 USD | +54,93 USD | n/a (solo 6 ventanas p=0,0024) | n/a | No usar la sensibilidad de ventanas como p/IC por sesión. |
| Manual next_open | 72 | +1.014,74 USD | +14,09 USD | n/a | n/a | DD 2.284,92 > 2.000; no pasa el gate. |

No hay bootstrap por sesión 2× para este contraste. La sensibilidad de 6 ventanas de `live_vs_original_bootstrap` (p 0,0024) **no es un IC por sesión** y no se usa como prueba. El DD de la manual `next_open` es 2.054,46 a 1× y 2.284,92 a 2×: no pasa el gate de riesgo; el de `signal_price` es 1.330,82 a 1× y 1.371,14 a 2×, pero su p/IC no es significativo y el fill no es ejecutable.

## 4. Brazos trade-level de §9.8 — base manual 10/300, 2×

Estos brazos **no son la viva 8/300**. Se incluyen porque son la evidencia trade-level/estacionaria disponible y porque muestran el riesgo de transferir una exclusión de una base a otra.

| Brazo | Ops | Ses. activas | Neto | Exp./op | p percentil / IC95 | p centrado / IC centrado | MDE80@362 | Veredicto |
|---|---|---|---|---|---|---|---|---|
| `min_stop 0,25` | 43 | 43 | +3.630,20 USD | +84,42 USD | p=0,0640; IC [-200,41; 7.197,38] | p=0,0450; IC [63,02; 7.460,81] | +5.313,88 USD | no distinguible: p percentil > 0,05; el centrado nominal no sobrevive a la selección de 32 variantes |
| `excluir 12:00-14:00` | 46 | 46 | +3.186,38 USD | +69,27 USD | p=0,1706; IC [-1.409,38; 7.740,36] | p=0,1706; IC [-1.367,60; 7.782,14] | +6.577,75 USD | no distinguible: p percentil > 0,05 y 32 variantes sin corregir |
| `excluir 11:30-12:30` | 48 | 48 | +2.991,78 USD | +62,33 USD | p=0,1034; IC [-593,71; 6.562,89] | p=0,1034; IC [-579,33; 6.577,27] | +5.183,59 USD | no distinguible: p percentil > 0,05 y 32 variantes sin corregir |

**Base:** manual 10/300, 72 ops, neto 1.436,88 a 2×; no es la config del 8765. Los tres brazos tienen p percentil > 0,05. `min_stop` baja a 0,0450 con el p centrado y `excl_1130` L10 a 0,0468, pero son sensibilidades nominales: no sobreviven a las 32 variantes ni al bloque largo. En 1×, `min_stop` queda en p 0,0508 / centrado 0,0338; `excl_1200` 0,1366 / 0,1340; `excl_1130` 0,0718 / 0,0674. Ninguno se promueve. El IC básico de estos brazos no está persistido; el JSON guarda el centrado.

**Asimetría de sesión:** el bootstrap de la viva 8/300 muestra que `excl_1130` tiene W1 −282,60 y W4 −790,04 en 1× (W1 −204,20 y W4 −781,08 en 2×), con W6 +1.271,62/+1.300,74 y 4/6 ventanas positivas. Es dependencia de sesión, no un edge estable.

### 4.1 Validación sintética: qué p/IC no se pueden usar

Cobertura del IC95 % con μ=0,30, 400 remuestras y 200 réplicas (100 a n=362); el DGP iid solo es correcto bajo iid.

| DGP (n=120) | Bootstrap iid | Estacionario L=5 | Estacionario L=10 |
|---|---|---|---|
| iid N(μ, 1) | 96,0 % | 91,5 % | 91,5 % |
| AR(1) φ=0,60 | 65,0 % | 84,0 % | 83,0 % |
| bloques L=12 | 48,5 % | 75,0 % | 77,5 % |

Bajo iid, el bootstrap iid cubre **96,0 %**; bajo AR(1) cae a **65,0 %** y bajo bloques a **48,5 %**. El estacionario L=5/L=10 mejora pero no alcanza la cobertura nominal: **84,0/83,0 %** con AR(1) y **75,0/77,5 %** con bloques. A n=48, el L=5 bajo iid cubre **85,5 %**, por debajo de la nominal. Por eso los p centrados 0,0450/0,0468 y cualquier IC L=5 de 43–48 operaciones son **aproximaciones nominales**, no evidencia robusta. **`min_stop` y `excl_1130` no se promueven; `retr30` sigue siendo solo la primera validación.**

## 5. Mejoras priorizadas por ganancia esperada

| # / cambio | Cambio concreto | Muestra | Estado | Efecto esperado | Riesgo | Decisión |
|---|---|---|---|---|---|---|
| **1. retr30** | strategy.or_retracement_pct: 0,382 -> 0,30; sin otros cambios | 68 ops / 72 sesiones activas (1x) | primera validación, no adopción | 68 ops: +2.809,48 USD a 1x (+2.936,96 a 2x) frente a la viva; DD 1.683,42 (1x) y 1.750,84 (2x); OOS +610,04 (1x). | Selección entre 32; p 0,1396 e IC95% incluye cero; no pasa corrección familiar; OOS de 12 ops; W3 -1.354,60 y concentración en W4 3.585,78; no hay forward. | Primera validación; no adoptar ni tocar el 8765. |
| **2. excl_1130_live** | risk.entry_exclusion_start='11:30'; risk.entry_exclusion_end='12:30' sobre la viva 8/300 | 44 ops; sesiones activas no persistidas | no vale la pena ahora | 44 ops: +1.381,12 USD a 1x y +1.577,24 a 2x frente a la viva; DD baja a 811,48/870,46. | p 0,4268/0,3718 e IC incluyen cero; solo 4/6 ventanas positivas; W1/W4 negativas y W6 aporta +1.271,62 en 1x y +1.300,74 en 2x (asimetría por sesión); no pasa 32 variantes. | No vale la pena adoptarla con esta evidencia; conservar como hipótesis. |
| **3. min_stop_live** | risk.min_stop_or_ratio: 0,00 -> 0,25 sobre la viva 8/300 | 43 ops; sesiones activas no persistidas | no vale la pena ahora | 43 ops: +371,96 USD a 1x y +658,92 a 2x frente a la viva; DD baja a 1.698,28/1.747,06. | p 0,835/0,705; solo 3/6 ventanas positivas; no pasa 32 variantes; el efecto es menor que retr30 y excl_1130. | No vale la pena con esta evidencia. |

**Lectura del ranking.** `retr30` es la única variante de 32 con OOS positivo y DD<2.000; aun así p=0,1396, IC95 % [−962,15; +6.526,19], MDE80 5.296,42 > +2.809,48, y el OOS tiene 12 ops. **No se adopta.** `excl_1130` y `min_stop` sobre la viva son positivas en punto pero no pasan ruido; se marcan como no vale la pena ahora. `excl_1200` es negativa en la viva: el resultado positivo de §9.8 sobre la manual 10/300 no se transfiere.

**Regla de decisión.** Ningún p/IC trade-level o estacionario de 43–48 operaciones se usa para ordenar ni para promover. `retr30` ocupa el primer lugar por OOS positivo y DD<2.000, no por su p; sigue sin adopción. `excl_1130` y `min_stop` no pasan ruido ni transferencia; `excl_1200` se descarta por signo. La lista no cambia si se eliminan los p frágiles.

### Descartes explícitos

| Candidato | Cambio | Motivo |
|---|---|---|
| `excl_1200_live` | exclusión 12:00-14:00 sobre la viva 8/300 | En la viva 8/300 el signo es negativo (-538,90 a 1x y -284,30 a 2x), aunque en la manual 10/300 §9.8 sea positivo (+1.749,50 a 2x). No se transfiere entre bases; presentarlo como mejora de la viva sería un proxy inválido. |
| `retr35` | strategy.or_retracement_pct 0,382 -> 0,35 | Mayor neto bruto (+3.803,38 frente a la viva) y p 0,0114, pero OOS -258,40 (PF 0,85): el p bajo no compensa un OOS negativo; además no sobrevive a 32 comparaciones. |
| `p1_reset` | P1 5/200/210/24, TP3, or_mid/close, next_open | +510,64 frente a la viva, pero OOS -1.875,44 y DD 2x 2.044,14 > 2.000; no es una mejora de rentabilidad demostrada. |
| `validity_240` | strategy.setup_validity_minutes 210 -> 240 | Medido sobre la original 150->240, no sobre la viva 210->240; W4 concentra 119,9% del neto, W5/W6 negativas y falla concentración/OOS. |

## 6. Cambio recomendado primero

**`retr30`: `strategy.or_retracement_pct` 0,382 → 0,30**, sin otros cambios. Es la primera **validación**, no una adopción.

Por qué gana a las alternativas:

- **Vs `excl_1130`:** +2.809,48/+2.936,96 frente a +1.381,12/+1.577,24; además `excl_1130` tiene p 0,4268/0,3718 y W1/W4 negativas.
- **Vs `min_stop`:** +371,96/+658,92 y p 0,835/0,705; menor efecto y menos ventanas positivas.
- **Vs `excl_1200`:** en la viva es negativa (−538,90/−284,30); no se puede importar el signo de la manual 10/300.
- **Vs `retr35`:** más neto bruto, pero OOS −258,40; un p bajo in-sample no compensa un OOS negativo.

**No aplicar al 8765.** Pre-registrar 1.286,5 sesiones (N80) o el N80 que fije el forward, `next_open`, 1×/2×, DD<2.000 y p<0,05. Si no se cumple, se mantiene paper. La prioridad se basa en OOS/DD y en la transferencia a la viva, no en los p trade-level: no se apoya en 0,0450/0,0468 ni en IC L=5 de 43–48 operaciones.

## 7. Trazabilidad, verificación y límites

**Fuentes y SHA-256:**

| Fuente | SHA-256 |
|---|---|
| `live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `live_vs_original_bootstrap_20261126.json` | `b044c111129e2d9b148b3c28d7d9300b76b0d3bb29b807a8c0561b271a9bf7f9` |
| `live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |
| `live_base_bootstrap_20261126.json` | `f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792` |
| `trade_level_stationary_20261126.json` | `c4a6b85c4551de6d9e51871d6f4991b2efcd4e537b5eba4f38e383efc833f675` |
| `mde_block_sensitivity_20261126.json` | `b1e0f2a43534f892df4fef9135ddde6dea227e197a9241c52a67e64112d027ad` |
| `power_forward_3brazos_20261126.json` | `d93b8198bfb54d488a182c92a2e5134593ff1015fd16454b39f2c1d99fca3875` |
| `forward_power_exclusions_x2_20261126.json` | `1678fe49e4caac1025b64e5a4c84ab17548432d6f81f0b5b37e68d5dc410318f` |
| `propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` |
| `valoracion_manual_vs_original_20261127.json` | `744dfd2bffd83c30d9efeba00f2c5decc31fd20d38ed8a934583c0325c029c41` |
| `bootstrap_synthetic_coverage_power_20261127.json` | `358f1fc0e5dfdb3836a856d1c03307cf515a3c634d329190c31cc3401cd521cb` |

**Reproducir:**

```bash
cd reports/autoloop
python build_valoracion_manual_8765_20261127.py
python build_valoracion_manual_8765_20261127.py --check
sha256sum -c valoracion_manual_8765_20261127.json.sha256
sha256sum -c VALORACION_MANUAL_8765_20261127.md.sha256
```

**Límites:** muestra in-sample de 362 sesiones; 32 variantes; OOS corto; fill `signal_price` no ejecutable; no hay forward. La validación sintética no simula la estrategia: solo mide la cobertura/potencia del bootstrap bajo iid, AR(1) y bloques. El 8765 está `stopped`/paper y el perfil no se modificó. H1 no se leyó; no se ejecutó backtest/forward/replay/captura.
