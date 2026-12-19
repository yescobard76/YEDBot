# Cierre de misión — 8765 manual frente a la original, ranking de mejoras y plan de validación

**Run:** `CIERRE-FINAL-MISION-8765-20261201`  
**Fecha:** 2026-12-01  
**Alcance:** solo lectura de artefactos y del sistema. **0 peticiones HTTP al 8765**, **0 backtests nuevos**, 0 replay, 0 lectura de barras, 0 aperturas de la DB, 0 escrituras de config y 0 commits. La comprobación del proceso se hizo por sistema operativo (`Get-CimInstance` / `Get-NetTCPConnection`), no por su API.

**Veredicto en una frase:** el 8765 sigue corriendo en paper con una config de 76 hojas y 16 diferencias frente al protocolo original; su contabilidad headline es **4.883,88 USD**, pero con el mismo fill ejecutable (`next_open`) rinde **1.481,62 USD** frente a **661,44** de la original: **+820,18 USD (+124,00%)**, con DD peor, **p=0,7266**, IC95% que cruza cero y potencia insuficiente. La ventaja contable existe; la ventaja ejecutable **no está demostrada**. Ninguna mejora se aplica al 8765: la única acción mecánica es medir con `next_open`; la candidata principal por neto es `retr30`, que debe probarse antes de aplicar.

---

## 1. Qué configuración manual está corriendo ahora en el 8765

### 1.1 Proceso y fuente

| Control | Valor observado |
|---|---|
| Proceso | PID **16016**, `python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Listener | **127.0.0.1:8765**, propietario PID 16016 |
| Arranque | **2026-11-25 17:16:56 -06:00**; sin reinicio desde entonces |
| Modo | `paper`; `live.broker=none`, `live.live_enabled=false` |
| Motor | `stopped` según la captura read-only existente del `2026-12-01T00:28:17Z`; la comprobación actual confirma proceso y listener, no el estado interno |
| Config efectiva | `profiles/live_8765/config.json`, **2.391 bytes**, SHA256 `1b981d24…d945f81c` |
| Snapshot usado por el reprecio | `reports/reprice_fill_audit_20261201/live_config_snapshot_20261201.json`, **mismo SHA256** |
| Protocolo original | `docs/protocolo_backtest.lock.json`, SHA256 `55d89872…1e179f353c` |
| DB | `profiles/live_8765/yedbot.db`, SHA256 `4b56cb4e…dedab07a`; no abierta por este trabajo |

La configuración efectiva tiene **76 hojas**: **60 iguales**, **11 cambiadas** y **5 añadidas** frente a las 71 hojas del bloque `settings` del lock original; **0 ausentes**. El diff se calcula por hojas, no por bloques.

### 1.2 Las 16 diferencias concretas

| # | Parámetro | Original | Vivo 8765 | Tipo |
|---:|---|---|---|---|
| 1 | `strategy.setup_validity_minutes` | 150 | **210** | cambiado |
| 2 | `strategy.entry_reference` | `or_mid` | **`or_retracement`** | cambiado |
| 3 | `strategy.or_retracement_pct` | — | **0,382** | añadido |
| 4 | `strategy.retest_depth` | — | **1,0** | añadido |
| 5 | `strategy.retest_tolerance_ticks` | 12 | **24** | cambiado |
| 6 | `strategy.entry_trigger` | `close` | **`touch`** | cambiado |
| 7 | `strategy.tp_rr` | 3,0 | **2,0** | cambiado |
| 8 | `risk.max_contracts` | 5 | **8** | cambiado |
| 9 | `risk.max_sl_ticks` | 200 | **300** | cambiado |
| 10 | `risk.min_stop_or_ratio` | — | **0,0** | añadido |
| 11 | `risk.entry_exclusion_start` | — | **`""`** | añadido |
| 12 | `risk.entry_exclusion_end` | — | **`""`** | añadido |
| 13 | `execution.fill_model` | `next_open` | **`signal_price`** | cambiado |
| 14 | `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | **`data/bars.csv`** | cambiado |
| 15 | `feed.series_mode` | `raw` | **`adjusted`** | cambiado |
| 16 | `feed.replay_speed` | 2,5 | **8,0** | cambiado |

Las cinco hojas añadidas no son un bloque homogéneo: `or_retracement_pct` y `retest_depth` son reglas activas de entrada; `min_stop_or_ratio=0,0` es inerte; y `entry_exclusion_start/end=""` no excluyen ninguna franja. `replay_speed` solo cambia el reloj del replay, no la lógica. Las diferencias que más pesan en el resultado son **fill** (`signal_price`), **tamaño** (`max_contracts=8`), **stop** (`max_sl_ticks=300`) y **reglas de entrada/salida** (`touch`, `or_retracement`, `tp_rr=2,0`, `setup_validity=210`, `retest_tolerance=24`).

---

## 2. Rentabilidad neta frente a la original y descomposición

### 2.1 Tres cifras que no son la misma

| Ledger | Trades | Neto USD | Retorno s/25k | DD USD | DD % | PF | Fill |
|---|---:|---:|---:|---:|---:|---:|---|
| DB paper 8765 | 72 | **4.883,88** | 19,54% | 1.330,82 | 4,77% | 1,55 | `signal_price` |
| Harness misma config | 72 | **4.550,66** | 18,20% | 1.330,82 | 4,80% | 1,58 | `signal_price` |
| **Comparable ejecutable** | 72 | **1.481,62** | 5,93% | **2.054,46** | 7,78% | 1,17 | `next_open` |
| Original establecida | 38 | **661,44** | 2,65% | 1.967,82 | 7,14% | 1,13 | `next_open` |

- Headline DB vs original: **+4.222,44 USD (+638,37%)**. No es comparable: cambia fill, tamaño, reglas y composición de muestra.
- Misma config con `signal_price` vs original: **+3.889,22 USD**. Sigue sin ser comparable por fill.
- **Misma vara ejecutable (`next_open`) vs original: +820,18 USD (+124,00%)**. Es la cifra que decide. El DD empeora **+86,64 USD** (2.054,46 vs 1.967,82).
- **Efecto fill:** `4.550,66 - 1.481,62 = +3.069,04 USD` (42,63/trade); **53 de 72** operaciones empeoran al pasar de `signal_price` a `next_open`, **19 mejoran** y **0 quedan iguales**. Es un sesgo de medición sistemático, no alpha.
- **Efecto sizing:** `4.883,88 - 4.550,66 = +333,22 USD`.
- El bootstrap pareado por sesión (362 sesiones, bloque 20, 10.000 remuestras, semilla 20250102) da para el delta ejecutable **p=0,7266** e **IC95% [-3.646,70; +5.451,06]**. El viejo p=0,501 era un bootstrap de 6 ventanas, no de sesiones.
- Potencia de lock vs original: **N80 22.751,5 sesiones**; potencia **5,41%** a 362 y **4,33%** a 742. Con esta muestra no se puede concluir superioridad.

**Conclusión:** la ventaja contable de +4.222,44 es, en su mayor parte, el fill no ejecutable. La ventaja ejecutable +820,18 no es estadísticamente demostrable y llega con más drawdown.

### 2.2 De dónde sale el +820,18: cohortes por `signal_id`

| Cohorte | n | Neto USD | Lectura |
|---|---:|---:|---|
| Comunes — manual | 32 | **-661,56** | En las señales que ambos toman, el manual pierde |
| Comunes — original | 32 | **+2.019,18** | La original gana en las mismas 32 señales |
| **Delta común** | 32 | **-2.680,74** | Diferencia manual - original en comunes |
| Manual-only | 40 | **+2.143,18** | Señales que solo toma el manual |
| Original-only evitadas | 6 | **+1.357,74** | Señales que la original toma y pierde; el manual no las toma |
| **Total** | — | **+820,18** | `-2.680,74 + 2.143,18 + 1.357,74` |

La identidad cierra al céntimo. El manual **no gana en las señales compartidas**: gana por seleccionar 40 señales que la original no toma y por evitar 6 que la original pierde. Esa es **selección in-sample**, no una ventaja causal de gestión.

- Pareado de las 32 comunes: media **-83,77**, mediana **-75,64**; 11 positivas / 20 negativas / 1 cero; sign p **0,1496**.
- La diferencia común mezcla qty, stop, target y reglas; no se puede atribuir a una sola palanca.
- Las cohortes manual-only/original-only están definidas por reglas distintas y por la muestra; no son un experimento.

### 2.3 Fillabilidad: por qué `signal_price` no es una base de decisión

| Grupo | n | Neto `next_open` |
|---|---:|---:|
| Llenable en la barra de fill | 49 | **+286,58** |
| Llenable después | 14 | **-1.092,82** |
| Nunca llenable antes de la salida | 9 | **+2.287,86** |

Los 9 nunca llenables aportan **2.287,86** (154,42% del neto de 1.481,62); quitar las 9 deja el neto en **-806,24**. Por eso un filtro de “señales sin fill pasivo” **destruye** el resultado: el problema es el precio de fill, no la selección de señales. `next_open` ya corrige la medición; `signal_price` no.

---

## 3. Ranking de mejoras priorizado por rentabilidad esperada

**Regla de orden:** delta de neto frente al lock repreciado `manual_next_open` de **1.481,62**; no se ordena por p-valor, elegancia ni headline. La columna “Δ neto” es la ganancia esperada in-sample que debe validarse.

| # | Mejora (cambio exacto) | Δ neto | Neto | DD (ΔDD) | OOS | Vent. | Top-3 | p | Holm / BH | N80 | Gates | Estado |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| 1 | **`retr30`**: `or_retracement_pct` 0,382→0,30 | **+2.809,48** | 4.291,10 | 1.683,42 (-371,04) | +610,04 | 5/6 | 33,65% | 0,1396 | 1,0000 / 0,4653 | 1.313,6 | 8/8 | **Probar #1** |
| 2 | **`tp30`**: `tp_rr` 2,0→3,0 | **+2.036,54** | 3.518,16 | 1.756,52 (-297,94) | +1,00 | 4/6 | 63,75% | 0,0998 | 0,8982 / 0,4653 | 1.104,1 | 6/8 | Probar como contraste |
| 3 | **`excl_1130`**: excluir 11:30–12:30 | **+1.381,12** | 2.862,74 | **811,48 (-1.242,98)** | +1.003,02 | 5/6 | 47,68% | 0,4268 | 1,0000 / 0,8536 | 4.599,7 | 8/8 | Probar como DD overlay |
| 4 | `minstop025`: `min_stop_or_ratio` 0→0,25 | +371,96 | 1.853,58 | 1.698,28 (-356,18) | -681,66 | 2/6 | 73,87% | 0,8350 | 1,0000 / 0,8918 | 63.151,6 | 5/8 | No priorizar |
| 5 | `trigger_close`: `entry_trigger` touch→close | +266,70 | 1.748,32 | 1.864,64 (-189,82) | -506,32 | 3/6 | 84,87% | 0,8142 | 1,0000 / 0,8918 | 59.508,9 | 5/8 | No priorizar |
| 6 | `mc5`: `max_contracts` 8→5 | +18,62 | 1.500,24 | 1.993,78 (-60,68) | -627,26 | 3/6 | 95,31% | 0,8804 | 1,0000 / 0,8918 | 301.298,8 | 5/8 | **No tocar** |
| 7 | `retest12`: `retest_tolerance_ticks` 24→12 | -158,88 | 1.322,74 | 1.877,54 (-176,92) | -848,72 | 2/6 | 108,50% | 0,8918 | 1,0000 / 0,8918 | — | 3/8 | **No tocar** |
| 8 | `risk080`: `risk_per_trade_pct` 1,0→0,8 | -303,44 | 1.178,18 | 1.565,68 (-488,78) | -745,10 | 2/6 | 101,86% | 0,7244 | 1,0000 / 0,8918 | — | 3/8 | **No tocar** |
| 9 | `msl200`: `max_sl_ticks` 300→200 | **-1.468,36** | 13,26 | 2.169,90 (+115,44) | -503,04 | 2/6 | 10.670,29% | 0,2900 | 1,0000 / 0,7250 | — | 0/8 | **No tocar** |
| 10 | `validity90`: `setup_validity_minutes` 210→90 | **-2.289,26** | -807,64 | 1.975,92 (-78,54) | -1.200,04 | 1/6 | n/a | 0,0886 | 0,8860 / 0,4653 | — | 2/8 | **No tocar** |

**Estado de evidencia:** ninguna variante sobrevive multiplicidad. En la familia de 10, el Holm mínimo es **0,8860** y el BH mínimo **0,4653**; FWER **40,13%**; Bonferroni **0,0050**. Ninguna es significativa al 5%. Tampoco hay potencia: a 362 sesiones, `retr30` tiene 31,23%, `tp30` 36,10% y `excl_1130` 12,02%. El p más bajo (`validity90`, 0,0886) pertenece a una variante que **pierde** 2.289,26: ordenar por p habría sido un error.

**Respaldo por cohorte/gate:** `retr30` se apoya en **8/8 gates** (no en una cohorte; es un cambio de regla); `tp30` en **6/8**; `excl_1130` en **8/8** y en la franja horaria 11:30–12:30 que elimina 28 operaciones (44 vs 72); `minstop025` y `trigger_close` quedan en **5/8**; `mc5` en **5/8** y en el cohorte qty>5 (7 ops, -304,52), que no basta para activar el cap; `retest12` y `risk080` en **3/8**; `msl200` en **0/8** y en el cohorte stop>200 (24 ops, +1.468,36); `validity90` en **2/8**. La columna Gates de la tabla es la lectura directa del scorecard, no una selección posterior.

### 3.1 Qué aplicar, qué probar y qué no tocar

**Aplicar ya — solo evidencia mecánica, no una regla de trading:** usar `next_open` como vara primaria de medición y dejar de decidir con 4.883,88 o 4.550,66. El efecto fill es **+3.069,04**, con p<0,0001 en el bootstrap de sesiones, 53/72 trades peores y 9/72 nunca llenables. Esto **no** cambia la config del 8765: es disciplina de medición en el harness. En estrategia, **no hay ninguna acción para aplicar ya**.

**Probar antes de aplicar:**

1. **`retr30` (candidata principal por neto):** +2.809,48; 8/8 gates; DD 1.683,42 (-371,04); OOS +610,04; 5/6 ventanas; all-in 4.051,60; N80 1.313,6. Pero p=0,1396, Holm=1,0000 y **83,56% del neto viene de W4**: no es aplicable ahora. Es la primera a un A/B pre-registrado.
2. **`tp30` (segunda por neto, no por riesgo):** +2.036,54; 6/8 gates; OOS +1,00 (plano); 4/6 ventanas; top-3 63,75%; p=0,0998. Solo como contraste si `retr30` falla.
3. **`excl_1130` (reductor de DD):** +1.381,12; 8/8; DD 811,48 (-1.242,98); OOS +1.003,02; 5/6; top-3 47,68%; pero p=0,4268 y N80 4.599,7. No es fuente principal de neto; solo overlay de riesgo.

**No tocar:**

- **`msl200` no debe activarse.** Neto **13,26** (Δ -1.468,36), DD **2.169,90** (+115,44 peor), 0/8 gates. El cohorte **stop >200** son 24 trades y **+1.468,36**, el **99,11%** del neto del lock; el cap a 200 elimina precisamente el edge. Su daño es mecánico, no ruido.
- **No activar un filtro/cap de qty>5.** El cohorte qty>5 son solo 7 trades y **-304,52**; qty≤5 son 65 y **+1.786,14**. Pero el proxy probado `mc5` (cap 8→5) solo añade **+18,62**, con p=0,8804, N80 **301.298,8**, OOS **-627,26**, 3/6 ventanas y top-3 **95,31%**. Un filtro que excluya qty>5 no está probado; el +304,52 que se obtendría al quitarlas es selección in-sample, no una mejora validada. No se activa.
- **No tocar** `validity90` (-2.289,26), `risk080` (-303,44) ni `retest12` (-158,88): destruyen neto o no compensan su DD. `risk080` baja el DD 488,78 pero cuesta 303,44 de neto; no es una mejora de rentabilidad.
- **No tocar la config viva del 8765** (`max_sl_ticks=300`, `max_contracts=8`, `tp_rr=2,0`, `setup_validity=210`, `retest_tolerance=24`, feed) sin el A/B y sin decisión pre-registrada. El proceso sigue en paper y detenido; no se reinicia.

---

## 4. Plan de validación pre-registrado

### 4.1 Candidata principal por neto: `retr30`

| Elemento | Decisión fijada de antemano |
|---|---|
| Hipótesis | Bajar `strategy.or_retracement_pct` de **0,382 a 0,30**, sin cambiar nada más, aumenta el neto ejecutable frente al lock actual |
| Dirección | Unilateral en la hipótesis; test bilateral al 5% |
| Diseño | A/B sobre datos congelados y forward equivalente; misma política de 25.000 por ventana, `next_open`, fees y slippage del harness; 1× primario, 2× estrés; pareado por sesión |
| Métrica primaria | **Δ neto USD** de `retr30` menos lock, 1×, `next_open` |
| Métricas secundarias | DD, OOS W5–W6, ventanas positivas, top-3, all-in, PF, W4 share |
| Muestra | **N80 = 1.313,6 → 1.314 sesiones nuevas**; no reutilizar las 362 ya usadas. A 5 sesiones/semana: **263 semanas**; a 252 sesiones/año: **5,21 años** |
| Potencia actual | **31,23%** con 362 sesiones; **17,55%** con 742; MDE80@362 **5.351,94** > Δ observado 2.809,48 |
| Cálculo | Bootstrap de bloques por sesión, bloque 20, 10.000 remuestras, semilla **20261201**, IC95% percentil |
| Regla de adopción | Δ neto >0 **y** p<0,05 bilateral **y** IC95% inferior >0 **y** los 8 gates del scorecard **y** DD ≤2.000 **y** W4 ≤70% del neto **y** OOS W5–W6 >0 |
| Parada por futilidad | Un único análisis intermedio a **657 sesiones nuevas** (50%): parar si la potencia condicional es <20% o el Δ puntual es ≤0. Sin parada por eficacia anticipada |
| Parada por daño | En cualquier análisis programado: DD >2.000 o OOS W5–W6 <0 → parar y no adoptar |
| Falsación / descarte | Δ neto ≤0, p≥0,05, IC95% que incluya cero, DD >2.000, W4 >70%, top-3 ≥50%, <5/6 ventanas, all-in ≤ lock all-in o violación del protocolo. Cualquiera descarta; no se rescata con subgrupos |
| Qué obliga a descartarla | Un resultado final sin ventaja neta demostrable o con cualquiera de los fallos anteriores; en particular, que el IC95% del Δ incluya cero o que W4 siga dominando |

**Estado actual de `retr30`:** 8/8 gates, +2.809,48, DD 1.683,42, OOS +610,04, 5/6, all-in 4.051,60, N80 1.313,6. Pero **W4 = 3.585,78 = 83,56%** del neto, por encima del guardrail pre-registrado de 70%; por eso **no se aplica ahora**. El plan prospectivo debe demostrar que el efecto no depende de W4. Si el efecto verdadero es menor que el observado, el N80 será mayor; si es mayor, menor, pero no se reestima el tamaño sin enmienda pre-registrada.

### 4.2 Candidata por riesgo-retorno: `excl_1130` (tratamiento abreviado)

| Elemento | Decisión |
|---|---|
| Hipótesis | Excluir entradas **11:30–12:30** mejora el neto y reduce el DD |
| Métrica primaria | **DD**; secundaria, Δ neto, OOS y ventanas |
| Muestra | N80 **4.599,7 → 4.600 sesiones nuevas**; **920 semanas** a 5/semana (~17,7 años). No es un trial independiente viable |
| Potencia actual | **12,02%** a 362; **7,91%** a 742 |
| Evidencia actual | Neto 2.862,74; Δ +1.381,12; DD **811,48**; OOS **+1.003,02**; 5/6; top-3 47,68%; p=0,4268 |
| Decisión | No lanzar un A/B independiente. Solo como overlay de DD dentro del trial de `retr30`, con DD objetivo <1.000 y Δ neto >0 |
| Parada / falsación | Parar si DD ≥1.000, Δ neto ≤0 u OOS ≤0; descartar si no mantiene 5/6 ventanas o si el DD no mejora frente al lock |

La conclusión práctica es que `excl_1130` **no justifica 17,7 años de muestra** para un efecto no significativo; su valor es como reductor de DD, no como fuente de rentabilidad.

---

## 5. No mutación y hashes

| Control | Resultado |
|---|---|
| Config 8765 | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (idéntica al snapshot) |
| DB 8765 | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`; no abierta |
| PID | **16016** vivo; listener **127.0.0.1:8765**; mismo `uvicorn`; sin reinicio |
| HEAD | **58beff9** (`58beff959b057dc30fb0784bc75861f8f372bdb5`); sin commit ni push |
| Peticiones al bot | **0 HTTP**; la comprobación de proceso/listener fue por SO |
| Backtests nuevos / replay / barras | **0**; solo lectura de JSON existentes |
| Escrituras | 0 en config, DB, puerto o proceso |

La sonda `live_probe_20261201.json` es una captura read-only **previa** del `2026-12-01T00:28:17Z`; no se ejecutó en este cierre. Las 4 GET que registra son históricas; las **0 peticiones** se refieren a este trabajo.

| Artefacto | SHA256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `reports/reprice_fill_audit_20261201/live_config_snapshot_20261201.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `reports/reprice_fill_audit_20261201/improvements_next_open_20261201.json` | `7fd29e407293b370cbdbd659a90162a2c5bae293732383d92a07ac8e46299c40` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/steps36_20261201/cohorts_signal_id_20261201.json` | `00397e1b961b2db1281c3e2cb0a47cff1608ae436cacb48e08a23dfac1ef8af6` |
| `reports/steps36_20261201/scorecard_risk_return_20261201.json` | `559e15cfeccc9109e89fed1311dc5fc9778f084fcff0dba3ad4f5922db69c30a` |
| `reports/steps36_20261201/multiplicity_power_20261201.json` | `3ec42f05623a84330d1c5b6572d750eadb13acda9ebca154a02753cdb99a2cfd` |
| `reports/reprice_fill_audit_20261201/reprice_20261201.json` | `10874d47ab8e0c586042930d77507a3264e3f4633fb17fc96086dc2cf5a746e7` |
| `reports/reprice_fill_audit_20261201/paired_bootstrap_20261201.json` | `211799e9cd0507ae0702a886d086d024cff42cf285188d6b1f0061b14097e4ae` |
| `reports/reprice_fill_audit_20261201/fill_audit_haircuts_20261201.json` | `62c0ab86d2725d6159d8c4cca652c40aa2bdc7c6c82564674517f6392a69bb3a` |
| `reports/autoloop/improvement_proposals_20261126.json` | `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73` |
| `reports/auditoria_8765_viva_20261130/evidence/trades_all.json` | `ccb00dde25b969100deb54eca8f3199b02cbb3b1aeeb6bd183f6e74846fb1368` |
| `reports/auditoria_8765_viva_20261130/audit_facts.json` | `8285844d55bbf4726e1770068a6b4ecb7001f49943d1b516e91e6b2dfdc39015` |
| `reports/cierre_mision_8765_rentabilidad_20261130/evidence/live_probe_20261201.json` | `0c0972861abf8f5e8c937609994b0fb0e3d0ecd453e1c4cdf421841b547f4bfe` |

El informe y el verificador se cubren con `reports/cierre_final_mision_20261201/SHA256SUMS`.

---

## 6. Límites

- No existe un par con **el mismo fill y las mismas reglas**: el reprecio corrige fill pero mantiene 16 diferencias; el headline mezcla fill, tamaño, reglas y serie. El delta no es causal.
- La ventaja de cohortes es **selección in-sample**: las 40 manual-only y las 6 original-only no son un experimento aleatorizado.
- W1–W6 ya se usaron para seleccionar; no hay OOS independiente. Los p-valores no corrigen las 32 variantes históricas completas: solo 11 tienen p persistido.
- La potencia usa la SE implícita del IC del bootstrap; es una aproximación normal, no una garantía. N80 asume el efecto y la varianza observados.
- 2× no se midió para el manual; la matriz de costes es sensibilidad, no un ledger.
- No se ejecutó el motor, no se abrió la DB, no se leyeron barras y no se consultó el 8765. La decisión de capital sigue siendo del operador.

---

## 7. Reproducción

```bash
PYTHONDONTWRITEBYTECODE=1 python reports/cierre_final_mision_20261201/verify_final_mission_20261201.py
sha256sum -c reports/cierre_final_mision_20261201/SHA256SUMS
git rev-parse HEAD
```
