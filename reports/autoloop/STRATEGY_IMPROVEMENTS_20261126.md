> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Mejoras de estrategia priorizadas — viva 8/300 (8765)

Cierre: 2026-11-26 · Dataset W1–W6, 362 sesiones (2025-01-10 … 2026-06-30) · Sin H1.
**No se ha aplicado ningún cambio**: todo es simulación read-only sobre `profiles/live_8765/config.json`
cargado en memoria. La config viva, la DB y el 8765 no se han escrito ni reiniciado.

## 0. Resumen

- **Una sola palanca económica retenida:** profundidad de entrada 0,382 → 0,30 (`retr30`). A 1× da
  **+2.809,48** de neto, **+1.278,04** de OOS y **−371,04** de DD con 4 trades menos; a 2× conserva
  **3.951,70** con DD **1.750,84** (< 2.000) y OOS **+546,58**. No es estadísticamente concluyente
  (p = 0,1396) y el 83,6 % de su neto está en W4; al excluir W4, `retr30` cae a 705,32, pero la viva cae a
  −1.120,36 en la misma ventana excluida, así que conserva +1.825,68 de ventaja relativa. La concentración
  es un riesgo de nivel absoluto, no una falsación de esa ventaja.
- **Ninguna palanca de densidad funciona.** Las 290 sesiones inactivas y el tope de 3 trades/día no se
  recuperan con reentry, buffer, rango mínimo ni SMT: tres variantes son exactamente idénticas y las otras
  dos no mejoran el OOS. El tope de trades es cosmética pura.
- **`trigger_close`** mejora el punto estimado (+266,70 neto, +161,68 OOS) pero sigue con OOS negativo y, al
  combinarse con `retr30`, **destruye** el edge (−1.165,92 de neto, OOS +21,24). No se recomienda.
- **La cola de latencia no es una palanca** (Spearman 0,10; el cuartil más lento es el mejor) y **saltarse las
  9 entradas no ejecutables sería un error**: con `next_open` son el mejor grupo (+2.287,86, 9/9 ganadoras).

## 1. Base de evidencia (auditoría de fills)

| Hecho | Medida |
|---|---|
| Fills / sesiones | 72 fills en 72 sesiones distintas; 1 por sesión; 290 de 362 sin operar (19,9 % activas) |
| Tope de trades | `max_trades_per_day=3` nunca se usa (máximo real 1) |
| Slippage entrada | 1,008 ticks de media; 62/72 exactamente +1; coste 120,02 |
| Slippage salida | 1,003 ticks; 53/62 exactamente −1; coste 112,24 |
| Comisiones | 262,88 (fill `next_open`) |
| Latencia señal→fill | mediana 120 s; p95 3.042 s; máximo 9.180 s (replay, no red/bróker) |
| Ejecutabilidad | 49/72 en la vela de fill; 14 después; 9 nunca antes de la salida |
| Las 9 no ejecutables | 4.028,88 con `signal_price`; **+2.287,86 con `next_open`** (9/9 ganadoras) |
| Ventaja vs original | +820,18 con `next_open`; p = 0,501; IC95% −1.865,60 … 3.018,68; DD peor |

Coste explícito del fill comparable: 262,88 de fees + 232,26 de slippage = **495,14** sobre un bruto
pre-coste de 1.976,76 (**25,0 %**). El slippage ya está dentro de los precios; no es un edge oculto.

## 2. Inventario de palancas

| Palanca | Hallazgo que la motiva | Tipo | Estado medido |
|---|---|---|---|
| Profundidad de entrada 0,382 → 0,30 | OOS −668,00 con solo 1 fill/sesión: la palanca es el precio/calidad de la entrada, no añadir frecuencia | **Económica** | +2.809,48; OOS +610,04; 2× DD 1.750,84 |
| Trigger `touch` → `close` | Menos entradas, mejor precio de confirmación | **Económica débil** | +266,70; OOS +161,68 (sigue −506,32) |
| SMT window 60 → 90 | Más setups SMT en 290 sesiones inactivas | Ruido / IS | +250,30; OOS 0,00; +1 trade |
| Buffer de ruptura 2 → 0 | Más rupturas válidas | Ruido | +1,50; OOS −6,00; 0 trades nuevos |
| Reentry tras falso breakout | 1 solo fill por sesión con tope 3 | Inerte | 0 trades; cifras idénticas |
| Rango mínimo 10 → 6 | ORB estrechos descartados | Inerte | 0 trades; cifras idénticas |
| `max_trades_per_day` 3 → 1 | Tope nunca usado | **Cosmética** | Cifras idénticas |
| Cap de latencia | Cola de 153 min | Ruido / no causal | Spearman 0,10; Q4 (más lento) es el mejor (+1.540,18) |
| Saltar las 9 no ejecutables | 4.028,88 de PnL “fantasma” | **Trampa** | Con `next_open` son +2.287,86 y 9/9 ganadoras |
| Órdenes límite (TTL 15/30/60) | Evitar pagar el open | Empeora | 350,08 / 898,02 / 1.143,50; 25/19/9 no-fills |
| TP 2,5R / 3R; buffers; time stops | Mejorar salida | Empeora | OOS −215,50 / +1,00 / negativos |
| Filtros horarios, ancho, stop mínimo, SMT off | Recortar cola mala | Empeora | OOS −413,56 / −551,78 / −681,66 / −851,66 |
| Riesgo 0,80 / 0,70 / 0,60 % | DD > 2.000 en la viva | **Riesgo, no rentabilidad** | Neto baja a 1.178,18 / 838,42 / 809,46 |
| Comisiones vs slippage | 25 % del bruto pre-coste | Ya dentro del neto | No hay palanca sin recortar turnover, y recortarlo empeora |

## 3. Validación en simulación (fill `next_open`)

Controles: `live_next_open` reproduce **1.481,62** y `original_next_open` **661,44** (checks del runner).

| Variante | Ops | Neto | PF | DD | IS | OOS | OOS PF | Δ neto vs viva |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 38 | 661,44 | 1,13 | 1.967,82 | 2.556,88 | −1.895,44 | 0,14 | −820,18 |
| **Viva** | 72 | **1.481,62** | **1,17** | **2.054,46** | 2.149,62 | **−668,00** | **0,71** | — |
| `reentry_true` | 72 | 1.481,62 | 1,17 | 2.054,46 | 2.149,62 | −668,00 | 0,71 | 0,00 |
| `buffer0` | 72 | 1.483,12 | 1,17 | 1.900,72 | 2.157,12 | −674,00 | 0,71 | +1,50 |
| `smt_window90` | 73 | 1.731,92 | 1,20 | 1.800,66 | 2.399,92 | −668,00 | 0,71 | +250,30 |
| `minrange6` | 72 | 1.481,62 | 1,17 | 2.054,46 | 2.149,62 | −668,00 | 0,71 | 0,00 |
| `maxtrades1` | 72 | 1.481,62 | 1,17 | 2.054,46 | 2.149,62 | −668,00 | 0,71 | 0,00 |
| `trigger_close` | 70 | 1.748,32 | 1,22 | 1.864,64 | 2.254,64 | −506,32 | 0,75 | +266,70 |
| `retr30` | 68 | **4.291,10** | **1,67** | **1.683,42** | 3.681,06 | **+610,04** | **1,44** | **+2.809,48** |
| `retr30 + close` | 68 | 3.125,18 | 1,51 | 1.641,68 | 3.103,94 | +21,24 | 1,02 | +1.643,56 |
| `retr30`, 2× | 68 | 3.951,70 | 1,60 | 1.750,84 | 3.405,12 | +546,58 | 1,38 | +2.936,96 vs viva 2× |
| `retr30 + close`, 2× | 68 | 2.821,36 | 1,45 | 1.711,68 | 2.851,88 | −30,52 | 0,97 | +1.806,62 vs viva 2× |

Bootstrap de la combinación: `retr30 + close` vs `retr30` = **−1.165,92** (p = 0,3144, IC95% −3.494,27 …
995,34). No es una mejora; la interacción es negativa y el OOS cae de +610,04 a +21,24.

### Concentración por ventana de `retr30`

| Ventana | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---:|---:|---:|---:|---:|---:|
| Neto | 1.362,98 | 86,90 | −1.354,60 | **3.585,78** | 387,12 | 222,92 |

Sin W4: **705,32, PF 1,11, DD 1.906,30**. El 83,6 % del neto está en una sola ventana. La comparación
correcta no es contra los 1.481,62 de la viva completa, sino contra la viva en la misma ventana excluida:
**705,32 vs −1.120,36**, una ventaja relativa de **+1.825,68**. `retr30` conserva la delantera frente a
la viva incluso sin W4, pero el nivel absoluto y el PF 1,11 muestran que la mayor parte del resultado
depende de W4. La concentración es un riesgo de robustez, no una falsación de la ventaja relativa.

## 4. Ranking final por rentabilidad esperada

### 1. `retr30` — profundidad de entrada 0,30

- **Hallazgo que la motiva:** la viva solo opera 72 de 362 sesiones y pierde −668,00 en OOS; probar una
  entrada menos profunda cambia el precio de las 68 ops sin añadir señales.
- **Cambio concreto:** `strategy.or_retracement_pct: 0.382 → 0.30`. Nada más.
- **Magnitud 1×:** +2.809,48 de neto; PF +0,50; DD −371,04; OOS +1.278,04; 68 ops (−4).
- **Magnitud 2×:** 3.951,70; PF 1,60; DD 1.750,84; OOS +546,58.
- **Riesgo/coste:** p = 0,1396 (1×) y 0,1166 (2×); IC95% cruza cero; 12 ops OOS; MDE80 5.296,42 > efecto;
  83,6 % del neto en W4; 0,25 y 0,35 pierden en OOS (óptimo estrecho, riesgo de sobreajuste).
- **Falsación:** se refuta si (a) un walk-forward en sesiones nuevas da OOS ≤ 0; (b) el DD a 2× supera 2.000
  en una repetición con coste real; (c) al quitar W4 el resultado deja de batir a la viva **en la misma
  ventana excluida** (hoy no ocurre: 705,32 vs −1.120,36; +1.825,68); (d) un bootstrap con MDE adecuado
  mantiene p ≥ 0,05.
- **Validación previa a activar:** LOO W1–W6 (hecho), sensibilidad 0,28/0,32 y semillas del bootstrap
  (pendiente), paper forward 4–6 semanas en un perfil clonado (nunca el 8765), y solo entonces activación
  versionada con rollback.

### 2. `trigger_close` — confirmar el retesteo por cierre

- **Hallazgo que la motiva:** el disparo `touch` llena 72/72 señales al nivel; esperar el cierre quita 2
  entradas y mejora el precio de confirmación.
- **Cambio concreto:** `strategy.entry_trigger: "touch" → "close"`.
- **Magnitud 1×:** +266,70 de neto; PF +0,05; DD −189,82; OOS +161,68; 70 ops (−2).
- **Riesgo/coste:** OOS sigue negativo (−506,32); **2× medido: 1.350,14 / PF 1,17 / DD 2.039,20 / OOS −601,14 /
  70 ops**, −398,18 frente a su 1× y muy por debajo de `retr30` 2× (3.951,70; Δ −2.601,56). Al combinarlo con
  `retr30` el neto cae −1.165,92 y el OOS se hunde a +21,24. No es una mejora autónoma; es, como mucho, un
  experimento aislado.
- **Falsación:** se refuta si el 2× deja OOS ≤ −668,00 o si no supera a `retr30` 2×. El OOS queda en −601,14
  (no cruza ese umbral), pero el neto 1.350,14 no supera a `retr30` 2× (3.951,70); **descartado como mejora
  autónoma**.

### 3. Riesgo 0,80 % — control de DD, no rentabilidad

- **Hallazgo que la motiva:** DD 2.054,46, por encima del límite de 2.000 que la viva ya roza.
- **Cambio concreto:** `risk.risk_per_trade_pct: 1.0 → 0.8`.
- **Magnitud:** neto 1.178,18 (−303,44); DD 1.565,68 (−488,78); OOS −745,10 (−77,10); 72 ops.
- **Lectura:** compra DD y lo paga con neto y OOS. Solo tiene sentido como overlay si un límite externo de
  DD obliga; no entra en el ranking de mejoras de rentabilidad.

**No hay una segunda mejora económica.** Las palancas de densidad no mueven el resultado y la única
alternativa con punto estimado positivo (`trigger_close`) es antagonista con la primera.

## 5. Descartes (con cifras)

- **`reentry_true`:** 0 trades nuevos; cifras idénticas. La regla de reentry no se dispara en esta muestra.
- **`minrange6`:** 0 trades nuevos; el filtro de rango mínimo no estaba excluyendo nada.
- **`maxtrades1`:** cifras idénticas; el tope de 3 nunca se usa. Cambiarlo es cosmética.
- **`buffer0`:** +1,50 de neto y OOS −6,00; un solo trade cambia de precio. Ruido.
- **`smt_window90`:** +250,30 pero **OOS 0,00**; todo el efecto es IS (W4). No sirve.
- **`retr30 + close`:** −1.165,92 frente a `retr30`, OOS +21,24 vs +610,04; interacción negativa.
- **`trigger_close` 2×:** 1.350,14 / PF 1,17 / DD 2.039,20 / OOS −601,14 / 70 ops; no supera a `retr30` 2×
  (3.951,70; Δ −2.601,56). Descartado.
- **Cap de latencia:** Spearman 0,10; el cuartil más lento es el mejor (+1.540,18). Un cap a 30 min mejora
  +187,34 solo en post-hoc; es selección de umbral, no una regla.
- **Saltar las 9 no ejecutables:** con `next_open` son +2.287,86 y 9/9 ganadoras. Filtrarlas destruiría el edge.
- **Límite causal 15/30/60:** 350,08 / 898,02 / 1.143,50 con 25/19/9 no-fills; peor que `next_open`.
- **TP 2,5R/3R, buffers de stop, time stops 30/60/120:** OOS −215,50 / +1,00 y negativos; ninguno supera a
  la viva con fill comparable.
- **Filtros horarios, ancho máximo, stop mínimo y SMT off:** OOS −413,56 / −551,78 / −681,66 / −851,66.
- **Riesgo 0,70/0,60 %, contratos 7/6 y combinaciones:** neto 809,46–1.462,34; no son mejoras de rentabilidad.

## 6. Orden recomendado de experimentación

1. **Sensibilidad de `retr30`:** 0,28 y 0,32, más dos semillas de bootstrap. Si el óptimo no es estable,
   se cae la propuesta.
2. **Repetición 2× con coste conservador** (comisión 1,24 + 2 ticks ya hecha; añadir 3 ticks como estrés) y
   LOO por ventana con el nuevo coste.
3. **Paper forward 4–6 semanas** en un perfil clonado con solo `or_retracement_pct` cambiado; el 8765 no se
   toca. Gate: OOS > 0 y DD < 2.000.
4. **Solo si pasa:** activación versionada con rollback y monitorización de DD diario.

**Qué no merece la pena tocar:** `max_trades_per_day`, reentry, rango mínimo, buffer de ruptura, ventana SMT,
caps de latencia, filtros de exclusión/ancho/stop mínimo, TP/SL/time stops, órdenes límite y sizing como
supuesta mejora de rentabilidad. Tampoco “arreglar” las 9 entradas no ejecutables: el problema era la
contabilidad, no la estrategia.

## 7. Integridad tras el trabajo

| Comprobación | Valor |
|---|---|
| `GET /api/health` | **200**, `status=ok` |
| `GET /api/status` | **200**, `stopped`, `paper`, MNQ |
| Listener | `127.0.0.1:8765`, **PID 16016** |
| sha256 config viva | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (idéntico a la auditoría) |
| sha256 DB | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` (idéntica; 72 trades, 4.883,88) |
| HEAD | `146d99b75feffacbb12b2ba1235eccc831e1fe9d` (sin commits nuevos) |
| Fuera de `reports/` | 51 rutas ya sucias antes de la pasada; la más reciente es de las 10:25, anterior al trabajo. Ningún archivo fuera de `reports/` se modificó en esta pasada |

La config ya figuraba como `M` en git antes de la pasada (cambio manual previo, mtime 2026-11-26T00:37:37Z);
no se escribió. Los únicos artefactos nuevos están en `reports/autoloop/`.

## 8. Artefactos y límites

- `density_levers_20261126.json` (sha256 `6c75c0eb6b33c6d3e5c68c6e419abc1ae6ff9240a693856ae64eb408790e356b`)
  y `run_density_levers_20261126.py`.
- `combo_levers_20261126.json` (sha256 `907ea84d9646c1b44cae3ad9ee1259de8b40b4663a11dca0d056b25479d0b8a3`)
  y `run_combo_levers_20261126.py`.
- `fill_audit_live_metrics_20261126.json` (sha256 `1312681438bdb6a883a84adef58a93baee348d1cccc80afd0e35e680b4dd0f52`).
- `trigger_close_2x_20261127.json` (sha256 `bb783dc54616c25b2f47942c8f98f954ca9e3aba15577565c673eda65a52e205`)
  y `run_trigger_close_2x_20261127.py`.
- Referencias: `improvement_proposals_20261126_1x.json` (`07dde1be…`), `_2x.json` (`b3763689…`),
  `improvement_proposals_20261126.json` (`2e2d5424…`).

**Sin medir:** forward real; tasa de fill de bróker; H1.
El p-valor de `retr30` no permite afirmar la mejora: solo impide descartarla.
