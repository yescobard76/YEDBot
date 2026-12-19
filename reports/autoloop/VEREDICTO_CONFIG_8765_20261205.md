# Veredicto de configuración viva — 8765 vs original

**Fecha:** 2026-12-05  
**Alcance:** solo lectura. No se ejecutó backtest, replay, forward ni órdenes; no se reinició ni escribió el 8765; no se tocó el lock ni el sidecar; H1 sellado.  
**Lectura en una línea:** el 8765 corre la config manual `1b981d…`; frente a la original gana **+820,18 USD** en el ledger común `next_open` (p 0,7266, no significativo) y **+667,36 USD** a 2×, pero no es una mejora demostrada; la única candidata con evidencia para un nuevo pre-registro es **0,33**, no un cambio de producción.

---

## (a) Foto viva y comparación con la original

### A.1 Proceso, puerto y config leídos ahora

| Evidencia | Valor leído en este turno |
|---|---|
| Proceso | PID **16016**, padre 8524, creado 2026-11-25 17:16:56 |
| Línea de comandos | `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Puerto | `127.0.0.1:8765` **LISTENING** (PID 16016); conexión establecida 16016 ↔ 4652 |
| Config | `profiles/live_8765/config.json`, 2.391 bytes, mtime 2026-11-25 18:37 |
| SHA-256 de la config viva | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** |

No se llamó a la API, no se abrió la DB, no se enviaron órdenes y no se escribió ni reinició nada. La config se leyó tal como está en disco.

### A.2 Hashes: qué coincide y qué no

- **La config viva es `1b981d…`**: coincide con el hash de config que se venía citando en los documentos previos.
- **`c5f71647…` no es el hash de la config**: es el identificador del documento/lock de la spec v2, no de `profiles/live_8765/config.json`. La config no puede “coincidir” con él; la comparación correcta es contra `1b981d…`, y **sí coincide**.
- **`55d898…` es el lock del protocolo** (`docs/protocolo_backtest.lock.json`, tracked), la referencia versionada de la original; no es la config viva.
- **`fc6453…` es la materialización read-only de la original** para el ledger común (`reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json`, untracked). Añade `or_retracement_pct=0,382` (inerte bajo `or_mid`), `min_stop_or_ratio=0,0` y `forward_window=false`; los valores efectivos de estrategia/riesgo son los del lock.
- **Byte a byte:** la viva `1b981d…` no es idéntica ni al lock `55d898…` ni a la materialización `fc6453…`.
- **Campo a campo (viva vs materialización):** 76 claves vivas, 77 originales, **65 iguales, 12 diferencias** (11 efectivas + 1 de esquema).

### A.3 Tabla campo a campo

| # | Campo | Viva | Original | Clase | Efecto P&L ya calculado |
|---:|---|---|---|---|---|
| 1 | `risk.max_contracts` | **8** | 5 | manual (sizing) | +18,62 en variante `mc5` same-feed (1.500,24 vs 1.481,62); no es replay exacto del sizing compuesto |
| 2 | `risk.max_sl_ticks` | **300** | 200 | manual (riesgo) | **−1.468,36** en `sl200` same-feed (13,26; 48 ops); no adoptar |
| 3 | `strategy.setup_validity_minutes` | **210** | 150 | manual (selección) | no aislado; la corrida 150/12 da **−2.515,36** (mezcla validez y retest) |
| 4 | `strategy.retest_tolerance_ticks` | **24** | 12 | manual (selección) | no aislado; misma corrida 150/12 |
| 5 | `strategy.entry_reference` | **`or_retracement`** | `or_mid` | manual (entrada) | no aislado; `or_mid`/`close` juntos dan **−1.363,56** |
| 6 | `strategy.entry_trigger` | **`touch`** | `close` | manual (entrada) | no aislado; misma corrida `or_mid`/`close` |
| 7 | `strategy.tp_rr` | **2,0** | 3,0 | manual (salida) | **+2.036,54** same-feed (3.518,16); ejecutable 645,62; OOS −1.130,34; no adoptar |
| 8 | `execution.fill_model` | **`signal_price`** | `next_open` | ejecución | brecha de **3.069,04** (4.550,66 − 1.481,62); supuesto de fill, **no alpha** |
| 9 | `feed.csv_path` | **`data/bars.csv`** | `data/real/bars_mnq_nq_es_1m.csv` | entorno | neutralizado en el ledger común; sin efecto atribuible |
| 10 | `feed.series_mode` | **`adjusted`** | `raw` | entorno | sin A/B puro; el offset de roll es invariante (71/71 trades R33) |
| 11 | `feed.replay_speed` | **8,0** | 2,5 | operativo | **0** por diseño; solo cambia el tiempo de pared |
| 12 | `feed.forward_window` | **ausente** | `false` | esquema | **0**; no hay efecto de estrategia |

**Campos manuales que producen la diferencia efectiva:** las filas **1–7** (sizing, stop máximo, validez, retest, referencia de entrada, trigger y TP). Las filas **8–12** son ejecución, entorno, operación o esquema; no son overrides de estrategia.

**Importante para leer (b):** la comparación de rentabilidad se corre en el **ledger común** `data/bars.csv` adjusted + `next_open` para ambos. Por eso las filas 8–10 **no forman parte** del +820,18: son el entorno nativo de cada config y se neutralizan en el ledger común. El +820,18 mide la diferencia de estrategia/riesgo/entrada/salida, no el feed ni el fill nativo.

---

## (b) Rentabilidad viva vs original

Ledger común: `data/bars.csv` adjusted, `next_open`, **362 sesiones** (2025-01-10..2026-06-30), H1 no usado. Todas las cifras están ya calculadas; no se re-ejecutó nada.

| Métrica | Viva 8765 | Original | Δ | Etiqueta |
|---|---:|---:|---:|---|
| Neto 1× | **+1.481,62** | **+661,44** | **+820,18** | medido; p **0,7266**, IC95 [−3.646,70; +5.451,06] |
| Neto 2× | **+1.014,74** | **+347,38** | **+667,36** | medido (corrida 2× del 2026-11-26, mismo hash de config `1b981d…`, 362 sesiones) |
| PF 1× / 2× | 1,17 / 1,11 | 1,13 / 1,07 | +0,04 / +0,04 | medido |
| DD 1× / 2× | 2.054,46 / 2.284,92 | **1.967,82** / **2.064,14** | +86,64 / +220,78 | medido; la viva es peor en DD |
| Win rate | **47,22 %** | 31,58 % | +15,64 pp | medido |
| OOS W5+W6 | **−668,00** | −1.895,44 | +1.227,44 | medido; la viva es menos mala, pero sigue negativa |
| Fuera de W4 | **−1.120,36** | −1.372,68 | +252,32 | medido; ambas negativas |
| 32 señales comunes | **−661,56** | **+2.019,18** | **−2.680,74** | medido; la viva pierde en los trades compartidos |
| Señales no comunes | — | — | **+3.500,92** | medido; la ventaja es de **cobertura**, no de ejecución |
| Nativo `signal_price` | 4.550,66 | — | — | medido, **no comparable**; 3.069,04 de brecha de fill |
| Familia 0,33 | 6.429,92 (1×) / 6.146,82 (2× real) | — | — | medido en la familia, **no en la viva**; all-in 3.908,68 |

**Lectura:** la viva gana en el punto estimado, pero **no de forma significativa**. Su ventaja viene de 34 operaciones extra (cobertura), no de mejor ejecución en las 32 señales comunes, donde pierde **−2.680,74**. El DD es peor y el OOS sigue negativo (−668,00), aunque menos que la original (−1.895,44). No hay base para declarar superioridad ni para cambiar el 8765.

**Medido vs inferido:** todo lo de la tabla es medido en el ledger común; el 2× es medido con el mismo hash de config; el all-in de 0,33 es un estrés medido, no el resultado base; **el 4.406,18 es el haircut retirado `entry_ts` y no se usa** (con la ventana corregida `trigger_ts` hay 0 no-fills y el neto coincide con el raw); la invariancia ajustada/raw por offset de roll está medida en 71/71 trades de R33, pero el feed nativo no es un A/B puro.

---

## (c) Mejoras ordenadas por rentabilidad esperada

No se puede rankear lo que no se midió. Estas son las únicas con efecto medido; el resto queda como “requiere replay”.

| # | Mejora | Evidencia (ledger común) | Qué la invalidaría | Estado |
|---:|---|---|---|---|
| 1 | **`or_retracement_pct` 0,382 → 0,33** | **6.429,92**, Δ **+4.948,30**; PF 1,96; DD 1.438,12; OOS **+509,28**; ex-W4 **+2.292,08**; all-in 3.908,68; 2× real 6.146,82 | 2× falla G9 por W6 (−37,14); W4 64,35 %; in-sample; sin forward; 0,34 solo +161,30 detrás | **Candidata**; no producción; nuevo pre-registro/forward |
| 2 | **0,34** | **6.268,62**, Δ +4.787,00; OOS +543,30; W4 55,28 %; ex-W4 +2.803,34; all-in 3.201,36; 2× cota 5.849,74 | Falla G9 a 1× y 2×; no es primaria; no tiene gate propio | Robustez; no se promociona |
| 3 | **TP 2,0 → 3,0** | **3.518,16**, Δ **+2.036,54** same-feed; PF 1,38; DD 1.756,52 | Ejecutable **645,62**; OOS **−1.130,34**; DD 2.487,12; W4 73,66 % | **No adoptar**; el signo no sobrevive al ledger ejecutable |
| 4 | **`min_stop_or_ratio=0,25`** | P2 10/200: **+1.730,42** (4.202,20 vs 2.471,78); PF 4,25; DD 946,38; 17 ops | No probado en la viva 8/300; corta 63 % de ops; W5/W6 sin trades; riesgo de sobreajuste | **No demostrado**; requiere corrida en la viva |
| 5 | **5 contratos** | **1.500,24**, Δ **+18,62**; DD −60,68 | OOS −627,26; ex-W4 −1.101,74; no mejora el neto | **Overlay de riesgo, no alpha** |
| — | **Descartadas** | `max_sl_ticks` 200: **−1.468,36**; frecuencia 150/12: **−2.515,36** en la base viva (P1 +1.992,26 en la base original, OOS −1.875,44; no aislado); entrada `or_mid`/`close`: **−1.363,56** (OOS −2.075,00) | Ya medidas y negativas o no robustas | **No adoptar** |
| — | **Prerrequisito de medición** | `next_open`: 1.481,62 vs `signal_price` 4.550,66; brecha **3.069,04** | Si se usa `signal_price` como prueba de rentabilidad, el número no es ejecutable | **No es mejora de alpha**; es validez de ledger |

**Por qué 0,33 y no 0,34/0,30:** 0,33 es la única que pasa los gates aplicables a 1× (5/6); 0,34 falla G9 a 1× y 2×; 0,30 concentra 83,56 % en W4. La familia ya está pre-registrada: **0,33 primaria, 0,34 sensibilidad, 0,30 control**; ninguna se promociona con la evidencia histórica.

**Por qué TP3 no:** el titular +2.036,54 es same-feed; en el ledger ejecutable queda **645,62**, el OOS es **−1.130,34** y el DD sube a **2.487,12**. No es una mejora robusta.

**Por qué `min_stop` no:** solo está medido en P2 10/200, no en la viva 8/300; elimina 63 % de las ops y deja W5/W6 sin trades. Es un filtro de selección, no una mejora de precio.

**Por qué 5 contratos no:** +18,62 es ruido; el OOS y el ex-W4 empeoran. Reduce tamaño y DD, no aumenta rentabilidad.

---

## (d) Qué falta para afirmar la mejora con rigor

Falta un forward `next_open` de R33 contra la viva/R30 con G0–G12 y TCA: piloto de **742 sesiones** y, si pasa, **5.002**; sin eso, 0,33 es una candidata in-sample, no una mejora demostrada.

---

## Límites

- No se ejecutó backtest, replay, forward ni órdenes; no se escribió, reinició ni consultó la API/DB del 8765; no se tocó el lock ni el sidecar; H1 sigue sellado.
- La comparación de (b) es el ledger común `next_open` adjusted; no es una prueba de fills reales ni de tick/cola/parciales.
- El 2× de R33/R34/R30 de la familia es una **cota de coste** en los informes de estrés, no un motor; el 2× de la viva sí es una corrida 2× medida (`1b981d…`, 362 sesiones).
- R30 adjusted es inferido, no re-clasificado; R34/R30 a 2× son cotas.
- `git status` marca `M` en `profiles/live_8765/config.json` respecto a HEAD; es el estado previo, no una escritura de este acto. El hash leído ahora es `1b981d…`.
- Los hashes de artefactos que se citan como evidencia son los leídos en este turno: config viva `1b981d…`, lock `55d898…`, materialización `fc6453…`; `c5f71647…` se menciona solo para aclarar que no es la config.
