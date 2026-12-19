# Rentabilidad del 8765 manual frente a la original bajo costes congelados

**Run:** `RENTABILIDAD-8765-MANUAL-VS-ORIGINAL-20261129` · **Schema:** `rentabilidad-8765-manual-vs-original-20261129-v1`  
**Corte:** 2026-11-30T00:37:14Z · **Estado:** `complete_readonly` · `can_execute=false`  
**Modelo:** `COST-1X2X-20261129` v1.2.0 `frozen` · **Validación de fills:** `designed_not_executed` · **Calibración:** `not_calibrated`

**Naturaleza:** solo lectura sobre el 8765 y sobre artefactos ya existentes. No se reinició, paró ni reconfiguró el proceso; no se consultó su HTTP; no se abrió su DB; no se enviaron órdenes a bróker/paper; no se ejecutó la validación de fills; no se usó H1; no hay commit ni push. El 8765 no se tocó y su fingerprint before/after es idéntico.

## 0. Veredicto

- **El servidor está vivo, pero el bot no está operando:** PID **16016**, `127.0.0.1:8765` LISTENING, motor `stopped` al final del replay histórico (última sesión `2026-06-30`), sin forward. La lectura de `status=stopped` procede de la captura read-only previa del mismo PID y config; este turno no repitió HTTP.
- **La config activa es la manual:** `profiles/live_8765/config.json`, SHA-256 **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**. Es **8 contratos / SL 300 / validez 210 / retest 24, TP 2, `or_retracement`/`touch`, `signal_price`**, paper y `live_enabled=false`. La original establecida es **5/200/150/12, TP 3, `or_mid`/`close`, `next_open`**.
- **Bajo la vara congelada `next_open` (72 señales manuales / 38 originales), la manual gana en el punto:** **1.481,62 USD a 1×** frente a **661,44** de la original (**Δ +820,18**), y **1.014,74** frente a **347,38** a 2× (**Δ +667,36**). Con MOC 1/2 ticks: **1.473,62 vs 655,44** (Δ **+818,18**) y **998,74 vs 335,38** (Δ **+663,36**).
- **Pero el punto no es una mejora demostrada:** el IC95 % del Δ 1× incluye cero (p **0,7262**, bootstrap circular por sesión; §3.1), el DD empeora **+86,64 USD** a 1× y **+220,78** a 2×. La manual ya incumple el gate DD<2.000 a 1× (**2.054,46**); la original lo cumple a 1× (**1.967,82**) pero no a 2× (**2.064,14**). La ventaja no viene de las señales compartidas: en las **32 comunes** la manual deja **-661,56** y la original **2.019,18** (**Δ -2.680,74**); la compensan **40 señales solo-manual (+2.143,18)** y **6 señales solo-original evitadas (+1.357,74)**.
- **El +4.883,88 del dashboard no es rentabilidad ejecutable ni comparable:** **−333,22** es sizing/equity del runtime continuo y **−3.069,04** es el fill `signal_price` frente a `next_open`; queda **1.481,62**. Los **9 no-fills** aportan **4.028,88 (82,49 %)** del neto reportado y **2.287,86** del `next_open`; al excluirlos, la manual deja **-806,24** (63 ops) frente a **+670,14** de la original ejecutable (37 ops): **Δ -1.476,38**.
- **Veredicto explícito:** en la comparación primaria la manual es **estadísticamente indistinguible** de la original (punto mejor, evidencia insuficiente y riesgo peor); cuando se exige ejecutabilidad de los 9 no-fills, **empeora** en el punto. No se declara superioridad ni se promociona. La original tampoco es promocionable: su 2× tiene DD 2.064,14 > 2.000.

## 1. Fingerprint before/after del 8765

| Campo | Antes | Después |
|---|---:|---:|
| Captura UTC | `2026-11-30T00:12:00.874999+00:00` | `2026-11-30T00:33:10.105640+00:00` |
| PID | **16016** | **16016** |
| Puerto / listener | `127.0.0.1:8765` | `127.0.0.1:8765` |
| `config.json` SHA-256 | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `config.json` mtime_ns | `1795653457678701000` | `1795653457678701000` |
| `config.json` bytes | 2391 | 2391 |
| Proceso | `{'Id': 16016, 'ProcessName': 'python', 'StartTime': '/Date(1795648616827)/'}` | `{'Id': 16016, 'ProcessName': 'python', 'StartTime': '/Date(1795648616827)/'}` |
| ¿Idéntico? | — | **SÍ** (PID, puerto, SHA-256, mtime y tamaño) |

El fingerprint se capturó con `capture_fingerprint_8765_20261129.py`, que solo lee `netstat`, el proceso del PID y `profiles/live_8765/config.json`. **No se consultó la API, no se abrió SQLite y no se escribió config.** La igualdad before/after demuestra que este análisis no alteró el proceso ni el archivo.

## 2. Configuración manual activa y diferencias con la original

### 2.1 Config efectiva

| Bloque | Manual activa | Original establecida |
|---|---|---|
| Modo / broker | `paper`; `broker=none`; `live_enabled=false` | `paper`; sin broker; `live_enabled=false` |
| Instrumento / ORB / SMT | MNQ/NQ/ES; ORB 09:00–10:00 NY, ancho 1,2 %; SMT pivote 5, ventana 60, tol 8, ruptura 2, validez 120 | Idéntico |
| Entrada | `or_retracement` 38,2 %; `touch`; retest 24 ticks; recuperación requerida | `or_mid`; `close`; retest 12 ticks; recuperación requerida |
| Validez / reentrada | 210 min; sin reentrada tras falso breakout | 150 min; sin reentrada |
| Stop / TP | Structural + 4 ticks; ATR 14×1,2; `max_sl_ticks=300`; **TP 2,0R** | Structural + 4 ticks; ATR 14×1,2; `max_sl_ticks=200`; **TP 3,0R** |
| Sizing / riesgo | 25.000 USD; 1 % del equity corriente; `max_contracts=8`; 3 trades/día; 1 posición | 25.000 USD; 1 %; `max_contracts=5`; 3/día; 1 posición |
| Sesión | Entradas 09:00–15:30; cierre 15:55; cooldown 5; sin exclusiones; `min_stop_or_ratio=0` | Idéntico |
| Costes | 0,62/lado; 1 tick; `max_slippage_ticks=4`; tick 0,25 / tick value 0,50 / point value 2,0 | Idéntico |
| Fill | **`signal_price`** | **`next_open`** |
| MOC | `close_at_session_end=true`, 15:55; el ledger actual costea MOC a **0** | Mismo cierre; el modelo congelado aplica **1 tick en 1× y 2 en 2×** |
| Feed | `data/bars.csv`, `adjusted`, replay 8,0 | Protocolo: `data/real/...`, `raw`, replay 2,5; perfil físico: replay 4,5 |

### 2.2 Diferencias punto por punto

Hay **8 diferencias de configuración con efecto económico** (7 de estrategia/riesgo + el fill) y **3 no económicas** (dataset/serie/replay). Las económicas son:

| # | Parámetro | Manual | Original | Clase / efecto |
|---:|---|---:|---:|---|
| 1 | `risk.max_contracts` | **8** | **5** | Más tamaño máximo; el sizing real queda limitado por el 1 % y el stop |
| 2 | `risk.max_sl_ticks` | **300** | **200** | Stops más profundos; más riesgo y más contratos posibles |
| 3 | `strategy.entry_reference` | **`or_retracement`** | **`or_mid`** | Entrada más anticipada; el 38,2 % solo está activo en la manual |
| 4 | `strategy.entry_trigger` | **`touch`** | **`close`** | Entra antes de confirmación de cierre; más señales y más no-fills |
| 5 | `strategy.retest_tolerance_ticks` | **24** | **12** | Retest más tolerante; más cobertura |
| 6 | `strategy.setup_validity_minutes` | **210** | **150** | Más tiempo para validar; más cobertura |
| 7 | `strategy.tp_rr` | **2,0** | **3,0** | Menos payoff por acierto, más win rate |
| 8 | `execution.fill_model` | **`signal_price`** | **`next_open`** | **No es una regla de estrategia:** es el supuesto de fill que infla el resultado; la comparación lo neutraliza a `next_open` |

No económicas: `feed.csv_path` (bars.csv vs data/real), `feed.series_mode` (adjusted vs raw) y `feed.replay_speed` (8,0 vs 2,5/4,5). La comparación C/L usa **el mismo** `data/bars.csv` adjusted y el mismo eje de **368 sesiones** (362 operables; las 6 de roll no operan y entran como 0), así que el dataset no confunde el P&L. La manual fija `or_retracement_pct=0,382`; la original no define esa clave y la deja inerte porque `entry_reference=or_mid`.

**Caveat de la original:** `profiles/backtest_real/config.json` tiene 210/24 en disco; la original canónica se reconstruye con `docs/protocolo_backtest.lock.json` y el parche determinista 150/12 de `reports/backtest/_manual_common.py`. El lock usa dataset raw y no se ejecutó; la medición económica C/L usa `data/bars.csv` adjusted en ambos brazos. No se modificó ningún archivo de la original.

## 3. Vara de costes y método

Se usa el modelo ya congelado **`COST-1X2X-20261129` v1.2.0** (`status=frozen`, `can_execute=false`; lock `COST-1X2X-20261129.lock.json`, SHA-256 `5eec28a3…a15a7f`). No se re-calibró ni se re-ejecutó nada.

| Parámetro | 1× | 2× |
|---|---:|---:|
| Comisión por contrato y lado | 0,62 | 1,24 |
| Fees round-trip por contrato | 1,24 | 2,48 |
| Entry / stop / TP / MOC | 1 tick | 2 ticks |
| Qty | `qty_1x` | `qty_2x = qty_1x` |
| Fill primario | `next_open` | `next_open` |

**Brazos del ledger:** `C` = original; `L` = manual viva; `R` = `retr30`; `T` = `tp30`. `R` y `T` son proxies de mejora, **no** son la config viva. `T` no es la manual y su 2× contiene una excepción de qty (ver §5.4).

**Muestras:** primaria `next_open` con 72 señales manuales y 38 originales (todas las publicadas); secundaria ejecutable con 63/37 al excluir los 9 no-fills manuales y el no-fill original. La validación de fills de 63/9 está **diseñada y no ejecutada**; no se usó para producir estos nets. El 2× es un overlay/re-run de coste, no un ledger independiente.

**Fórmulas:** `net = gross - fees`; `fees = commission_side × 2 × qty`; `MOC = qty × ticks × 0,50`; `net+MOC = net - MOC`. El MOC no está incluido en el net del ledger (legacy 0); se presenta como overlay. Los DD/PF son los publicados por los artefactos de la misma muestra; no se recalcularon desde una curva nueva.

**p-valor del contraste primario.** Contraste **L−C con `next_open`** (72 ops manuales / 38 originales). **Estadístico:** Δnet total = suma de `net_L(s) − net_C(s)` por sesión = **+820,18 USD**; **H0:** Δ = 0. **Test:** bootstrap **circular de bloques móviles por sesión** (`circular_moving_block_by_session`), bloque **20**, **10.000** remuestras, semilla **20261201**, **n = 368 sesiones** en el eje (las 6 de roll no operan y entran como 0); **dos colas**; **p = 0,7262**; IC95 % **[−3.660,63; +5.409,84]**; `p = 2 × min(P(B* ≤ 0), P(B* ≥ 0))`. No es una permutación. La fuente canónica es `reports/cierre_mision_8765_20261129/cierre_mision_8765_20261129.json#comparison.1x.published.delta`; **este es el único p del veredicto**.

**Variante legacy, no primaria.** `0,7288 = 2 × 0,3644` sale de un bootstrap de **percentil por conglomerados de sesión**, `n = 362`, semilla 20261201, sobre el mismo Δ; difiere por **método** (percentil simple vs bloque circular) y por el **eje** (362 vs 368 sesiones), no por el estadístico. Se conserva solo como traza y **no se usa para el veredicto**.

## 4. Rentabilidad comparada bajo la misma vara

### 4.1 Totales primarios (`next_open`, 72/38)

| Config | Ops | Net 1× | Net 2× | Fees 1× | Fees 2× | Contratos 1×/2× | Fee/contrato 1×/2× | DD 1× | DD 2× | PF 1× | Muestra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Manual viva** | 72 | **1.481,62** | **1.014,74** | 262,88 | 525,76 | 212/212 | 1,24/2,48 | 2.054,46 | 2.284,92 | 1,1691 | 72 vs 38 |
| **Original** | 38 | **661,44** | **347,38** | 178,56 | 357,12 | 144/144 | 1,24/2,48 | 1.967,82 | 2.064,14 | 1,1328 | 38 vs 72 |
| **Δ manual − original** | +34 | **+820,18** | **+667,36** | +84,32 | +168,64 | +68 | 0,00 | +86,64 | +220,78 | +0,0363 | +34 ops |

**Lectura:** la manual paga **más fees totales** porque hace 34 operaciones más, pero paga **menos fees por operación** (3,65 vs 4,70 USD) porque su qty media es menor (2,94 vs 3,79 contratos/op). El coste por contrato es idéntico: **1,24 round-trip** (2,48 a 2×).

### 4.2 Qty y MOC

| Config | Qty 1×/2× | Efecto qty 1×/2× | MOC qty | MOC faltante 1× | MOC faltante 2× | Net+MOC 1× | Net+MOC 2× |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Manual viva** | 212/212 | **0,00 / 0,00** | 16 | 8,00 | 16,00 | **1.473,62** | **998,74** |
| **Original** | 144/144 | **0,00 / 0,00** | 12 | 6,00 | 12,00 | **655,44** | **335,38** |
| **Δ** | +68/+68 | 0,00 / 0,00 | +4 | +2,00 | +4,00 | **+818,18** | **+663,36** |

**Efecto qty = 0,00 en C y L:** no hay ninguna señal con `qty_2x ≠ qty_1x` en estos dos brazos. Los 212 contratos de la manual frente a 144 de la original no son un efecto de qty por señal: son 72 vs 38 señales y distinto sizing por señal. En las 32 señales comunes, la manual usa **94 contratos** y la original **118**; la manual pierde más en esas señales **con menos contratos**, así que su desventaja común no es un problema de tamaño.

**MOC:** la manual tiene 16 contratos MOC y la original 12; el coste congelado es **8,00/16,00** vs **6,00/12,00**. El MOC reduce el net de la manual **2,00 USD más** que el de la original a 1× (**4,00** a 2×), pero no cambia el signo ni el veredicto.

### 4.3 Trazabilidad de los cuatro totales congelados

Los cuatro pares son **observados**, no objetivos ni normalizados. El **net, fees, qty y MOC** se leen de `reports/calibracion_costes_20261129/auditoria_costes_slippage_20261129.json#ledger_audit`, artefacto congelado por `COST-1X2X-20261129.lock.json`; el **gross** se reconstruye del ledger congelado `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` (el audit no publica gross) y el generador exige `gross − fees = net`. Si `n`, `net`, `fees.total`, `fees.contracts`, `moc_missing` o `frozen_net` no coinciden, aborta. El eje es el mismo de **368 sesiones** (362 operables; 6 de roll a cero); lo que cambia es el número de operaciones de cada brazo.

| Brazo | Escenario / configuración | Artefacto congelado (clave) | Ops | Net 1× / 2× | Gross 1× / 2× (ledger) | Fees 1× / 2× | Qty 1× / 2× |
|---|---|---|---:|---:|---:|---:|---:|
| **C** | Original 5/200/150/12 · TP3 · `or_mid`/`close` · `next_open` | `ledger_audit.1x.C` / `.2x.C` | 38 | **661,44 / 347,38** | 840,00 / 704,50 | 178,56 / 357,12 | 144 / 144 |
| **L** | Manual viva 8/300/210/24 · TP2 · `or_retracement`/`touch` · `next_open` | `ledger_audit.1x.L` / `.2x.L` | 72 | **1.481,62 / 1.014,74** | 1.744,50 / 1.540,50 | 262,88 / 525,76 | 212 / 212 |
| **R** | `retr30` (proxy) · `or_retracement_pct=0,30` · resto manual · `next_open` | `ledger_audit.1x.R` / `.2x.R` | 68 | **4.291,10 / 3.951,70** | 4.489,50 / 4.348,50 | 198,40 / 396,80 | 160 / 160 |
| **T** | `tp30` (proxy) · `tp_rr=3,0` · resto manual · `next_open`; qty no same-qty | `ledger_audit.1x.T` / `.2x.T` | 72 | **3.518,16 / 3.171,80** | 3.786,00 / 3.705,00 | 267,84 / 533,20 | 216 / 215 |

**n por brazo:** C 38, L 72, R 68, T 72 operaciones; el bootstrap del contraste primario usa 368 sesiones (72/38 ops), con las 6 sesiones de roll entrando como cero.

| Brazo | Puente 1× (`gross − fees = net`) | Puente 2× | Fees (`qty × 1,24` / `qty × 2,48`) | MOC (`qty_MOC × ticks × 0,50`) | Net+MOC 1× / 2× |
|---|---|---|---|---|---:|
| **C** | 840,00 − 178,56 = **661,44** | 704,50 − 357,12 = **347,38** | 144×1,24 = 178,56; 144×2,48 = 357,12 | 12×1×0,50 = 6,00; 12×2×0,50 = 12,00 | **655,44 / 335,38** |
| **L** | 1.744,50 − 262,88 = **1.481,62** | 1.540,50 − 525,76 = **1.014,74** | 212×1,24 = 262,88; 212×2,48 = 525,76 | 16×1×0,50 = 8,00; 16×2×0,50 = 16,00 | **1.473,62 / 998,74** |
| **R** | 4.489,50 − 198,40 = **4.291,10** | 4.348,50 − 396,80 = **3.951,70** | 160×1,24 = 198,40; 160×2,48 = 396,80 | 35×1×0,50 = 17,50; 35×2×0,50 = 35,00 | **4.273,60 / 3.916,70** |
| **T** | 3.786,00 − 267,84 = **3.518,16** | 3.705,00 − 533,20 = **3.171,80** | 216×1,24 = 267,84; 215×2,48 = 533,20 | 42×1×0,50 = 21,00; 42×2×0,50 = 42,00 | **3.497,16 / 3.129,80** |

**Los cuatro cuadran al céntimo.** `gross − fees = net` cierra en todos los brazos y regímenes; `fees = qty × 1,24/2,48`; el MOC es un overlay que no está en el net legacy. La caída de 1× a 2× se explica por fees más slippage/no-fee:

| Brazo | Caída net 1×→2× | Fees | Slippage / no-fee | Identidad |
|---|---:|---:|---:|---|
| **C** | 314,06 | 178,56 | 135,50 | 178,56 + 135,50 = 314,06 |
| **L** | 466,88 | 262,88 | 204,00 | 262,88 + 204,00 = 466,88 |
| **R** | 339,40 | 198,40 | 141,00 | 198,40 + 141,00 = 339,40 |
| **T** | 346,36 | 265,36 | 81,00 | 265,36 + 81,00 = 346,36; 81,00 = 195,00 − 114,00 |

**No se reescribe ni se normaliza ningún total.** El generador solo suma las filas del ledger y verifica la identidad contra el audit; no sustituye un total por su versión same-qty. La excepción **T `2025-09-03-long-1756909800`** (qty **2 → 1**, efecto **−114,00**) queda dentro del puente no-fee de T, pero el net T 2× observado **3.171,80** se conserva tal cual. Por eso T 2× **no es same-qty** y no se usa como un delta puro de TP; C/L/R no tienen excepción de qty.

### 4.4 Subconjunto ejecutable (63/37), misma vara

| Config | Ops | Net 1× | Fees 1× | Fee/op | DD 1× | PF 1× | Muestra | MOC 1×/2× |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| **Manual ejecutable** | 63 | **-806,24** | 218,24 | 3,46 | 2.676,36 | 0,9080 | 49 fill bar + 14 later; 9 no-fills | 8,00/16,00 |
| **Original ejecutable** | 37 | **+670,14** | 172,36 | 4,66 | 1.967,82 | 1,1348 | 34 fill bar + 3 later; 1 no-fill | 6,00/12,00 |
| **Δ** | +26 | **-1.476,38** | +45,88 | −1,19 | +708,54 | -0,2268 | 63 vs 37 | +2,00/+4,00 |

**Cómo se obtiene:** se conservan los 63 fills ejecutables (49 en la vela + 14 más tarde) y se eliminan los 9 `never_fillable_before_exit`; la original conserva 37 de 38. **No se inventa un 2× ejecutable:** el 2× de esta tabla no se calculó. Los MOC no cambian porque los 9 no-fills son todos take-profit; el único no-fill original también es TP.

**Lectura:** el subconjunto ejecutable **invierte el signo**: la manual pasa de +1.481,62 a **−806,24**, y la original de +661,44 a **+670,14**. El Δ ejecutable es **−1.476,38** y el DD de la manual sube a **2.676,36**. Esto no es una validación de fills: es una **prueba de robustez** con los no-fills ya auditados.

## 5. De dónde sale la diferencia (no solo el agregado)

### 5.1 Coste, fees y sensibilidad a 2×

| Identidad | 1× | 2× |
|---|---:|---:|
| Δ bruto manual − original (antes de fees) | **+904,50** | **+836,00** |
| Δ fees manual − original | **−84,32** | **−168,64** |
| **Δ neto** | **+820,18** | **+667,36** |
| Δ MOC (coste congelado) | −2,00 | −4,00 |
| **Δ neto con MOC** | **+818,18** | **+663,36** |

**Coste de duplicar:** la manual cae **466,88** al pasar de 1× a 2×; la original cae **314,06**. La diferencia de sensibilidad es **152,82 = 84,32 de fees + 68,50 de slippage** (204,00 vs 135,50). Esa es la causa de que el Δ baje de **+820,18** a **+667,36**. El 2× no cambia el signo, pero sí reduce la ventaja y empeora el DD.

**Qty:** 0,00 en ambos brazos; no hay excepción C/L. **Timing/fill:** 0,00 por construcción al usar `next_open` en ambos; el efecto `signal_price` se separa en §5.3 y **no** se suma a esta comparación. **MOC:** −2,00/−4,00; pequeño y ya cuantificado.

### 5.2 Selección y frecuencia: la ventaja no está en las señales compartidas

| Subconjunto | n | Original 1× | Manual 1× | Δ 1× | Original 2× | Manual 2× | Δ 2× |
|---|---:|---:|---:|---:|---:|---:|---:|
| Señales comunes | 32 | 2.019,18 | -661,56 | **-2.680,74** | 1.763,36 | -869,62 | **-2.632,98** |
| Solo manual | 40 | 0,00 | 2.143,18 | **+2.143,18** | 0,00 | 1.884,36 | **+1.884,36** |
| Solo original (evitadas) | 6 | -1.357,74 | 0,00 | **+1.357,74** | -1.415,98 | 0,00 | **+1.415,98** |
| **Total** | **72 vs 38** | **661,44** | **1.481,62** | **+820,18** | **347,38** | **1.014,74** | **+667,36** |

**Lectura:** en las **32 señales que ambos toman**, la manual deja **−661,56** y la original **+2.019,18**: la manual ejecuta peor lo compartido (**−2.680,74**). Su ventaja agregada viene de **40 señales que solo ella toma (+2.143,18)** y de **6 señales que la original toma y ella evita (+1.357,74 de pérdidas evitadas)**. Es una estrategia de **más cobertura**, no de mejor ejecución de las mismas señales. A 2× el patrón es idéntico: comunes **−2.632,98**, solo-manual **+1.884,36**, solo-original evitadas **+1.415,98**.

La descomposición es aritmética y exacta (suma 820,18), pero **no es causal por parámetro**: las 40 señales extra son consecuencia del bundle 210/24, `touch`/`or_retracement` y stop 300; el sizing cambia el tamaño, no el set de señales. No se puede atribuir el +2.143,18 a una sola clave sin una ablación nueva.

### 5.3 El puente del fill: +4.883,88 no es la estrategia

| Paso | USD | Explicación |
|---|---:|---|
| Dashboard paper vivo | **4.883,88** | 72 ops, `signal_price`, runtime continuo |
| − sizing/equity vs harness | −333,22 | 238 vs 216 contratos; fees +27,28; capital compuesto |
| = harness `signal_price` | **4.550,66** | mismos 72 signals, capital reiniciado |
| − fill `signal_price` vs `next_open` | −3.069,04 | 90,21 % del puente dashboard→`next_open`; el fill no es una regla |
| = **frozen `next_open`** | **1.481,62** | la cifra comparable de este informe |

Los **9 no-fills** son todos take-profit y explican **4.028,88** del dashboard (**82,49 %** del neto). A `next_open` aportan **2.287,86**; al excluirlos, el neto ejecutable es **−806,24**. Por eso el `next_open` de 72 ops sigue siendo un **benchmark de mercado**, no una validación de que las 72 entradas sean ejecutables. La validación de fills de 63/9 está diseñada, no ejecutada.

### 5.4 La excepción T no se normaliza

El brazo **T = tp30** no es la manual. T 1× tiene **216 contratos** frente a **212** de L: son **cuatro señales con +1 contrato** (fees +4,96) que también siguen en 2×. Sobre esa base, el 2× de T tiene **215**: la señal **`2025-09-03-long-1756909800`** (long, stop_loss, qty **2 → 1**, efecto qty **−114,00**) resta uno. El total T 2× observado es **3.171,80** y se conserva; **no se reescribe** ni se presenta como un 2× same-qty. Así, el delta de +2.036,54 **no es un efecto TP puro**: incluye cuatro contratos de confound y la excepción de qty. Se usa solo como proxy y con ese caveat.

## 6. Veredicto de rentabilidad

**Primario (`next_open`, 72/38):** la manual es **indistinguible** de la original. El punto es **+820,18 USD a 1×** y **+667,36 a 2×**, pero el IC95 % del Δ incluye cero (p **0,7262**; test en §3.1) y el DD empeora **+86,64 / +220,78**. Además, la manual incumple el gate DD<2.000 ya a 1× (**2.054,46**); la original lo cumple a 1× (**1.967,82**) y lo incumple a 2× (**2.064,14**). No hay evidencia para declarar superioridad; tampoco para declarar que sea peor en el punto primario.

**Ejecutable (63/37):** la manual **empeora** en el punto: **−806,24** frente a **+670,14** (**−1.476,38**), con DD **2.676,36** y PF **0,908**. Este resultado no es una validación de fills, pero sí una prueba de que la ventaja primaria depende de 9 entradas que el propio audit de fills marcó como no ejecutables.

**Conclusión:** no se puede afirmar que la configuración manual sea más rentable que la original. La evidencia primaria es **no concluyente** y la evidencia ejecutable es **negativa**. La manual no domina: gana cobertura y punto nominal, pero pierde en las señales compartidas, paga más coste total, tiene más DD y su resultado depende del fill. **No promover; no cambiar el 8765 con esta evidencia.** La original tampoco pasa el gate de DD a 2× (2.064,14 > 2.000), así que el veredicto no es “volver a la original”, sino “no hay ganador demostrado”.

## 7. Mejoras priorizadas por rentabilidad esperada

**Criterio de orden:** impacto neto medido en la muestra, con penalización por confound/confianza y por DD. Ninguna es una mejora demostrada ni una autorización para cambiar el 8765; todas son **in-sample** y requieren forward/fills. El orden no es probabilidad de éxito ni neto bruto: `tp30` tiene +2.036,54, pero baja a #3 por el confound de qty y la falta de 2× limpio; P1-F sube a #2 por ejecutabilidad y DD.

### 7.1 Ranking

| # | Cambio concreto | Δ neto medido 1× / 2× | Muestra | DD 1× / 2× | Supuesto | Riesgo / coste |
|---:|---|---:|---|---:|---|---|
| **1** | `strategy.or_retracement_pct` **0,382 → 0,30** (`retr30`); resto igual | **+2.809,48 / +2.936,96** vs manual | 68 ops | 1.683,42 / 1.750,84 | `next_open`; 362 sesiones; sin forward. **No es same-qty:** R 68 ops/160 contratos vs L 72/212; el delta incluye selección y sizing, no solo 0,382→0,30 | Alto: 1 de 32 variantes; p=0,1396, familia 0,6428; OOS +610,04 con 12 ops; W3 −1.354,60; W4 concentra 3.585,78; N80 nominal 1.286,5; corregido 2.629; confound de qty/selección |
| **2** | Sizing **250 USD fijos, cap 2** (P1-F), en vez de 1 % del equity con cap 8 | **+1.316,86 / +1.459,22** vs manual dinámica, sobre 63 ejecutables | 63 ops | 1.492,80 / 1.537,10 | 63 fills ejecutables; 250 = 1 % de 25.000 inicial, **no** 1 % del equity; mismos stops/fills | Medio: no crea edge; +510,62 a 1× sigue por debajo de la original ejecutable +670,14 y exige validación de fills reales |
| **3** | `strategy.tp_rr` **2,0 → 3,0** (`tp30`) | **+2.036,54** a 1×; 2× **no limpio** | 72 ops | 1.756,52 / 1.850,06 | `qty_2x=qty_1x` dentro de cada brazo; **T no tiene la qty de L: 4 señales +1 (216/215 vs 212) y una excepción −1 en 2×**; no normalizar | Alto: OOS +1,00 (plano); p=0,0998, familia 0,5648; 2× contaminado por qty; no es un efecto TP puro |
| **4** | `risk.entry_exclusion_start=11:30`, `end=13:30` | **+845,64 / +1.148,28** vs manual (`next_open`) | 31 ops | 710,50 / 766,50 | `next_open`; corte post-hoc; 31 ops; sin forward | Alto: reduce 57 % las ops; p=0,6248/0,5106; N80 enorme; 5/6 deltas por ventana (W4 negativo); no adoptar sin pre-registro |

**P0 — no es una mejora de edge, es la condición de medición:** cambiar `execution.fill_model` de `signal_price` a `next_open` y registrar no-fills. Efecto: el dashboard **4.883,88 → 1.481,62** en la comparación congelada; el ejecutable **−806,24**. No suma P&L; evita atribuir al edge **3.069,04** de fill y **4.028,88** de no-fills. Coste: bajo (config + reload); riesgo: el headline baja y hay que aceptar que el resultado actual no es ejecutable.

### 7.2 Detalle de las tres primeras

**1. `retr30` — la mayor esperanza medida, la mayor duda de selección.**

- Cambio: `or_retracement_pct 0,382 → 0,30`; conserva 8/300/210/24, TP2, `touch`, `next_open`.
- Medido: R 1× **4.291,10** / 2× **3.951,70**, frente a L **1.481,62 / 1.014,74**: Δ **+2.809,48 / +2.936,96**; DD 1.683,42 / 1.750,84; 68 ops y **160 contratos** frente a 72 ops y 212 de L. El delta **no es un efecto aislado del 38,2→30**: cambia el set de señales y el sizing.
- Depende de: `next_open`, que el retroceso del 30 % no cambie el set de no-fills de forma no modelada, y que el OOS de 12 ops no sea ruido. Ya tiene OOS +610,04 y p=0,1396; la familia de 32 variantes tiene p=0,6428. **No es una mejora confirmada.**
- Implantación: cambio de una clave + reload/restart del motor; antes de promover, repetir con qty fija o ablación explícita, y validación forward de 2.629 sesiones (N80 corregido), con 1×/2×, DD<2.000 y p<0,05. No hacerlo en caliente.

**2. P1-F — la mejora más defendible del ledger ejecutable, pero no es edge.**

- Cambio: `qty = max(1, min(2, floor(250 / (|fill−stop|×2))))`; 250 USD fijos, no 1 % del equity corriente; mismos stops, TP y señales.
- Medido sobre 63 ejecutables: de **-806,24** a **510,62** a 1× (**+1.316,86**), y de **−1.192,48** a **266,74** a 2× (**+1.459,22**); DD 2.676,36 → **1.492,80**, y 2.873,22 → **1.537,10**.
- Depende de: que los 63 fills sean ejecutables; no cambia el edge por operación. A 1× **510,62** sigue por debajo de la original ejecutable **+670,14**; es control de riesgo, no una estrategia ganadora. Riesgo: menos upside y un supuesto de sizing distinto del vivo; no se debe etiquetar como “1 % del equity”.
- Implantación: cambio de política de sizing + pre-registro; no es una clave de config aislada y requiere código/pruebas. Coste medio.

**3. `tp30` — punto alto, pero no es un test limpio.**

- Cambio: `tp_rr 2,0 → 3,0`; conserva lo demás. Medido: T 1× **3.518,16** vs L **1.481,62**: **+2.036,54**; DD 1.756,52; 72 ops; OOS +1,00; p=0,0998; familia 0,5648.
- **Confound:** T 1× tiene **216 contratos vs 212** de L (+4; fees +4,96) por cuatro señales con +1 contrato; esas cuatro siguen en 2× (216), donde la excepción **−114,00** deja **215**. El total T 2× **3.171,80** se conserva, pero **no se normaliza** y no se usa como delta same-qty. El +2.036,54 no es un efecto TP puro.
- Implantación: una clave + reload; validación 1×/2× con qty 2/2 y forward de 2.251 sesiones (N80 corregido). Riesgo alto por confound y OOS plano.

**4. Exclusión 11:30–13:30 — la mejor DD, la muestra más pequeña.**

- Cambio: `entry_exclusion_start=11:30`, `entry_exclusion_end=13:30`; conserva el resto. Medido en el informe previo con `next_open`: +845,64 / +1.148,28 vs manual; 31 ops; DD 710,50/766,50; 5/6 deltas por ventana positivos (W4 negativo); p=0,6248/0,5106.
- Depende de: que el corte no sea una selección post-hoc de la franja de mediodía; es una exclusión medida sobre la base viva 8/300. La variante 11:30–12:30 es otra: 44 ops, +1.381,12/+1.577,24, DD 811,48/870,46, p 0,4268/0,3718, 4/6, sin N80 fijado para la base viva. Se prefiere 13:30 por DD y consistencia, no por neto. Reduce 57 % las operaciones; no tiene potencia con 742 y no se adoptó. Requiere pre-registro y forward; no se re-ejecutó aquí.

### 7.3 Descartadas o no promocionables

| Cambio | Resultado medido | Motivo |
|---|---:|---|
| `p1_reset`: 5/200/210/24, TP3, or_mid/close | +510,64 vs manual; DD −106,64; OOS **−1.875,44**; 2× DD 2.044,14 | OOS negativo y DD 2× > 2.000; no es mejora |
| `validity_240`: 210→240 | +1.034,52 vs original; 51 ops; DD 1.583,44 | Medido 150→240 sobre la original, **no** 210→240 sobre la manual; concentración W4 y W5/W6 negativas |
| `min_stop_or_ratio=0,25` | +371,96; OOS W5–W6 −13,66 (el −681,66 es otra base/ventana) | No significativo; OOS negativo; otra base histórica |
| `max_contracts 8→10` | +62,52; p=0,7246; 1/6 ventanas | No crea edge; más exposición |
| `SL200` aislado | +652,62; OOS −482,60 | OOS negativo; el stop >200 actual no es un lastre simple |
| `excl_1130_1230` (11:30–12:30) | +1.381,12/+1.577,24; 44 ops; DD 811,48/870,46; p 0,4268/0,3718; 4/6 | Más neto que 13:30, pero peor consistencia, sin N80 de la base viva y sin auditoría de fills; no se adopta |
| `signal_price` como “mejora” | +3.069,04 vs next_open | Es fill, no estrategia; 9 no-fills y 82,49 % del neto vivo |

**No se adopta nada.** El 8765 sigue con la config actual; cualquier cambio exige escribir config y reiniciar el motor, y este informe no lo hace.

## 8. Medido, estimado y lo que exige fills reales

| Categoría | Qué es | Estado |
|---|---|---|
| **Medido** | Net/fees/qty/MOC de C/L/R/T; DD/PF de la misma muestra; 32 comunes/40 solo-manual/6 solo-original; 63/37 ejecutables; puente 4.883,88→1.481,62 | Net/fees/qty/MOC recalculados del ledger; DD/PF de los artefactos de la misma muestra; asserts contra los totales congelados |
| **Medido, no ejecutado** | 9 no-fills y su exclusión; 1 no-fill original; 63/37 | Auditoría de fills existente; no es una validación nueva |
| **Estimado / in-sample** | +820,18, +667,36, +2.809,48, +2.036,54, +1.316,86, +845,64 y sus DD | Punto de la muestra W1–W6; no forward; no probabilidad |
| **No medido** | 2× ejecutable; MOC ejecutable; forward; fills reales, cola, latencia, parciales, impacto; exchange/regulatoria; capacidad | No se inventa; requiere datos nuevos |
| **Exige validación de fills** | Cualquier promoción; `next_open` como fill real; los 9 no-fills; `signal_price`; `retr30`/`tp30`/exclusión/P1-F | Diseño `VALIDACION_FILLS_BROKER_PAPER_20261129.md`, `designed_not_executed`, `can_execute=false` |

**Calibración:** `not_calibrated`. El 62/72 del fill audit es una identidad de redondeo, no una calibración; la validación de fills sigue `designed_not_executed`. El modelo congelado sigue `frozen`, `can_execute=false`. No se ejecutó la validación, no se enviaron órdenes y no se tocó el 8765.

## 9. Verificación e integridad

| Comprobación | Resultado |
|---|---|
| Fingerprint 8765 before/after | **idéntico**: PID 16016, `127.0.0.1:8765`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, mtime `1795653457678701000` |
| HTTP / DB / config / órdenes | **no** se consultó HTTP, no se abrió DB, no se escribió config, no se enviaron órdenes |
| Modelo / lock | `frozen`, `can_execute=false`; lock SHA-256 `5eec28a3…a15a7f`; sidecar verificado |
| Validación de fills | `designed_not_executed`; no se ejecutó |
| Totales C/L/R/T | C 661,44/347,38; L 1.481,62/1.014,74; R 4.291,10/3.951,70; T 3.518,16/3.171,80; qty 144/144, 212/212, 160/160, 216/215 |
| T excepción | `2025-09-03-long-1756909800`, 2→1, efecto −114,00; **no normalizada** |
| Commit / push | **ninguno** |

**Verificadores existentes:** `python reports/calibracion_costes_20261129/verify_costes_slippage_20261129.py` debe seguir en **443 checks, 0 errores, exit 0**; se ejecutó después de este informe y se reporta en la entrega. El lock y el audit no se modificaron.

## 10. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/calibracion_costes_20261129/auditoria_costes_slippage_20261129.json` | `f355ad018f5683836645ec857200b739f2f6661bb06555b8c7e8fd85f9c5a12f` |
| `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f` |
| `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` | `624066755a85edcf7d45ebaac448bcefad8a2f31659b858ad4826ac762fb085a` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/audit_fills_retr30_tp30_20261128.json` | `80273a2339703c131cfee2afb7211c82bea484f5d20ab7c524a614c644318b99` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/autoloop/_fresh_original_2x.json` | `a6886e452fd0cb116fee5de8d4aba4a1f48a8abd1c2463af3591c91bc8f15c9a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |
| `reports/cierre_mision_8765_20261129/cierre_mision_8765_20261129.json` | `12b8b3587b5abf0f71dd717b34c890b040f9523a57ae013092cc6b867c85426d` |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` |

**Reproducibilidad:** `python reports/calibracion_costes_20261129/capture_fingerprint_8765_20261129.py --out ...before...`, después `... --out ...after...`, y `python reports/calibracion_costes_20261129/build_rentabilidad_8765_20261129.py`. El generador no consulta la API, no abre SQLite y falla si los totales no cuadran o si el fingerprint cambia.

