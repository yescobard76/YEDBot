# Decisión sobre los forwards — 2026-12-06

**Pregunta:** ¿En este punto los forwards tienen sentido práctico y valen la pena, o se cancelan y se archivan?

**Respuesta corta:** **Como cartera, no valen la pena: hay 22 pre-registros de forward, 0 ejecutables, y la mayoría no mide la config viva.** Hay **un** diseño con potencia y base viva, el **3-brazos C/L/R33 de 742 sesiones** (2,94 años, N80≈270), pero tampoco es ejecutable y su efecto histórico está concentrado en W4 (85,9 %). Recomiendo **cancelar y archivar los 22 como planes de ejecución**, conservar el 8765 congelado y v3 (que no es un forward), y guardar el 3-brazos R33 como **el único candidato reabrible, no como forward activo**. Si no hay compromiso de hacer su fase 0 y esperar 3 años, se archiva también.

**No he cancelado, desregistrado ni movido nada.** La tarea `YEDBot-Forward-Autorun` sigue `Ready` y volverá a intentar arrancar la ventana rota el 2026-12-07 a las 08:00.

**Alcance:** lectura y análisis. Las únicas escrituras son este memo, el `README.md` del reporte, el generador `scripts/audit_forwards_20261206.py`, el inventario `reports/forward_decision_20261206/INVENTORY.json` y sus hashes; nada operativo.

---

## 0. Lo que hay ahora mismo, verificado

| Elemento | Estado |
|---|---|
| Pre-registros forward | **22** locks: **11 en `docs/` + 11 en `reports/`**; **0/22** con `can_execute=true`; 3 superseded; 12 con base viva o variante live; **1** candidato serio |
| Ventana activa | `2026-12-01_p1_filter025`: 378 sesiones objetivo, **0 señales, 0 sesiones**, CSV de 60 bytes, **152 MiB** de artefactos, ledger 31.423/31.404 eventos |
| Fallo de la ventana activa | **10.458** eventos `PROCESS_EXIT` con `detail.returncode=4`; esperado `6e23d4c6…`/78 archivos, último intento `4f21d028…`/95 → `FORWARD_INTEGRITY_FAIL` |
| Autorun | PID 19000 **ya no existe**; `autorun_state` obsoleto en `running`; sin listeners 8775/8776 |
| Tarea programada | `YEDBot-Forward-Autorun` en **`Ready`**; último resultado **`3221225786` (`0xC000013A`)**; próxima **2026-12-07 08:00** |
| Validación forward | `reports/backtest/forward_validation.json`: `insufficient_data`, `keep_current`, `adopted_candidate=null`; evalúa **`data/config.json` 10/300/210/24 TP3** (`9bf4f9c7…`), **no** la viva 8/300 TP2 |
| 8765 | PID **16016**, `127.0.0.1:8765`, `paper`, bot en `stopped`; config `profiles/live_8765/config.json` **`1b981d24…`** (8/300/210/24 TP2, `signal_price`) |
| v3 | `var/bot8765_dd_study/v3_20261206`: 162 sesiones (7,7 meses), **sello de 30 archivos 30/30**, `PREFLIGHT_FINAL=NOT_READY` por `INPUT_SEAL_V3.json`; **no es un forward** |
| 8765 vs original | Estudio same-series: 72 vs 38 ops, neto **+822,18 (+124,8 %)**, DD 2.054,46 vs 1.967,82, PF 1,17 vs 1,13; IC95 % del delta de esperanza **−109,41 a +115,17** (cruza 0) |

La configuración viva es **8/300/210/24 TP2**. Solo 12 de los 22 pre-registros usan la viva o una variante live; el resto compara **manual 10/300**, **original 5/200/150/12** o **P2 10/200/210/24 TP3**. Aunque se ejecutaran, no contestarían “¿esto mejora la config que corre en el 8765?”.

---

## 1. El universo real: 22 pre-registros, no 9

El inventario anterior de 9 locks de `docs/` era incompleto. El generador ahora descubre todos los locks `pre_registered_not_executed` con contenido de forward en `docs/` y `reports/`; el detalle está en `INVENTORY.json`.

| Familia | Locks | Sesiones | Años | Base viva | Estado |
|---|---:|---:|---:|---|---|
| 742 docs: exclusiones, filtros, P1, P2, manual, SL200 | 10 | 742 | 2,94 | 1 | 0 ejecutables |
| 3-brazos P1 742 | 1 | 742 | 2,94 | sí | superseded por R33 |
| **3-brazos R33 742** | **1** | **742** | **2,94** | **sí** | **único candidato** |
| Shadow retr30/tp30 742 | 1 | 742 | 2,94 | sí | no ejecutable |
| Post-742 1.287: grid33, sizing, causal, retr30 | 5 | 1.287 | 5,11 | 5 | 0 ejecutables |
| retr30 corr32 | 1 | 2.629 | 10,43 | sí | no |
| Exclusiones x2 (manual) | 1 | 2.710 | 10,75 | no | no |
| Exclusiones live | 1 | 6.158 | 24,44 | sí | no |
| A/B sizing 250/cap2 | 1 | 30 señales | ~6 meses | sí | piloto, no confirmatorio |
| **Total** | **22** | | | **12** | **0 ejecutables** |

Tres están **superseded**: `p2_filtro_stop_or_forward` (por su v2), el 3-brazos P1 742 (por el 3-brazos R33) y el `retr30` de 1.287 (por el `retr30_02`). No se archivan como si fueran independientes; se archivan como historia.

---

## 2. El único diseño serio: 3-brazos C/L/R33 de 742 sesiones

**Lock:** `reports/pre_registro_forward_original_live_r33_20261203/pre_registro_forward_original_live_r33_20261203.lock.json` (`2133d090…`). **Protocolo:** `PRE_REGISTRO_FORWARD_ORIGINAL_LIVE_R33_20261203.md` (`f8d0b394…`).

- **742 sesiones** (2,94 años), 3 brazos: **C** original 5/200/150/12, **L** viva 8/300/210/24 TP2, **R33** viva con `or_retracement_pct 0,382 → 0,33`.
- **77,9 / 147,6 / 147,6 ops esperadas**; mínimo 60 por brazo; **N80 R33−L ≈ 269,9**; alfa unilateral 0,025; bootstrap por bloques de 20 sesiones, 10.000 réplicas, 9.500 válidas.
- Histórico in-sample: **R33−L = +5.212,42 USD** (p=0,0; IC95 % 2.456,59 a 8.178,83). **Pero** W4 aporta **3.783,32 USD = 85,86 %** del neto de R33; ex-W4 quedan **622,86 USD**. El gate `w4_share_net_max=0,7` probablemente **falla**.
- OOS: R33 **+509,28**; L **−1.455,84**. En fills, L es **−806,24**; los **+2.287,86** de no-fill son la diferencia con el +1.481 que se cita de la viva. El forward concilia no-fills, pero no los imputa: hay que decidir si esa oportunidad es ejecutable.
- **`can_execute=false`, `execution_authorized=false`.** No hay feed, perfiles C/L/R33 ni arnés de 3 brazos; la fase 0 tiene 9 requisitos (materializar perfiles, extender el arnés, verificar C−L=7 claves y L−R33=1, hashes, captura desde 2026-12-14, ledger 1x/2x, determinismo, autorización). Sin eso, el lock es un plano, no un experimento.

**Por qué no lo abriría ahora:** 2,94 años, un efecto histórico concentrado en W4, un gate del 70 % que probablemente falle, y ninguna fase 0 hecha. Es el único que **podría** valer la pena, pero no es un forward ejecutable; es un candidato para reabrir si se acepta el coste y el riesgo. Si no, se archiva con los demás.

### 2.1 El R33 de 5.002 no es este diseño

`docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` (`c5d79f9c…`) es **R33 frente a R30**, 5.002 sesiones (**19,85 años**), ~995 fills esperados, p=0,053, poder 100 % al efecto observado y 71,2 % a la mitad; el pilot de 742 tiene 40,2 %/5,5 % y 33,4 % de falsa parada. El memo de potencia concluye: **“no vale la pena ejecutar el 5.002 tal como está”**. La alternativa de 602/2.405 sesiones del memo es un recalibrado de ese contraste, **no** el 3-brazos de 742; no existe como lock y no cambia la decisión.

---

## 3. Los 21 restantes: por qué no

- **0/22 ejecutables.** Faltan captura prospective, runner one-shot, clave de Databento y/o el universo Z26–Z29; varios comparten la ventana 2026-12-01…2029-11-30 y solo uno podría ejecutarse.
- **13 de 22 son de 742 sesiones** (2,94 años). De ellos, 10 son de `docs/`: 9 comparan baselines que no son la viva y el décimo es la exclusión 11:30 (p=0,6248). El 3-brazos P1 está superseded; el shadow retr30/tp30 no es confirmatorio; solo el R33 3-brazos es un candidato serio.
- **5 son post-742 de 1.287 sesiones** (5,11 años), **1 de 2.629** (10,43), **1 de 2.710** (10,75) y **1 de 6.158** (24,44). Los de 1.287 comparten muestra: solo uno podría ejecutarse, y ninguno tiene fase 0.
- **El A/B sizing de 30 señales** es un piloto pareado, no un forward confirmatorio; su ventana se solapa con la de 742.
- **La ventana activa es un zombie:** prueba P1 5/200/210/24 TP3 + filtro 0,25, que `docs/FORWARD_ORIGINAL_VS_P1.md` ya había descartado; 0 señales, 0 sesiones, 10.458 exits con `returncode=4`, 152 MiB y código no congelado. Su tarea sigue `Ready`.
- **La validación forward no es de la viva:** `forward_validation.json` evalúa `data/config.json` 10/300 TP3 (`9bf4f9c7…`), no `profiles/live_8765/config.json` 8/300 TP2 (`1b981d24…`). Su `keep_current` no valida la config que corre.
- **No hay camino de despliegue:** el 8765 está `stopped`; ningún lock autoriza paper/LIVE; un PASS del 3-brazos solo habilita un memo nuevo, no cambia la config.

---

## 4. Aritmética de tiempo y potencia

| Diseño | Sesiones | Años (252/año) | Ops / potencia | Veredicto |
|---|---:|---:|---|---|
| Ventana activa P1+filtro | 378 | **1,50** | ~18 aceptadas; bajo el gate de filtro 24/30 y el P1 de ≥60/brazo | No ejecutable; 0 señales |
| 3-brazos R33 | **742** | **2,94** | **77,9/147,6/147,6; N80≈270** | Único candidato; no ejecutable; W4 85,9 % |
| 3-brazos P1 | 742 | 2,94 | 77,9/94,3/147,6; sin potencia propia | Superseded |
| Shadow retr30/tp30 | 742 | 2,94 | sombra, no confirmatoria | No |
| Post-742 (grid33/sizing/causal/retr30) | 1.287 | **5,11** | 5 diseños sobre la misma muestra | Solo uno; no ahora |
| retr30 corr32 | 2.629 | **10,43** | Bonferroni 32 variantes | No |
| Exclusiones x2 | 2.710 | **10,75** | manual 10/300 | No |
| Exclusiones live | 6.158 | **24,44** | T2 provisional | No |
| R33 familia 5.002 | 5.002 | **19,85** | 100 %/71,2 %; memo: no | No |
| v3 (no forward) | 162 | **0,64** (7,7 meses) | sello 30/30; preflight pendiente | Se conserva |

El coste no es el disco (155 MB): es **2,94–24,44 años** de espera. El único que compra potencia en un horizonte humano es el 3-brazos R33 de 2,94 años, y aun así su efecto histórico es frágil (W4). Los demás no compran certeza; compran tiempo.

---

## 5. Inventario y qué se archiva

### 5.1 Los 22 locks

- **11 en `docs/`:** los 10 de 742 (exclusiones, filtros, P1, P2, manual, SL200) + `pre_registro_validacion_retr33` de 1.287.
- **11 en `reports/`:** 3-brazos P1 742, **3-brazos R33 742**, shadow 742, **cuatro** post-742 de 1.287 (el quinto, grid33, está en `docs/`), retr30 corr32 2.629, exclusiones x2 2.710, exclusiones live 6.158 y A/B sizing 30 señales.
- **3 superseded:** `p2_filtro_stop_or_forward`, `pre_registro_forward_3brazos_20261126`, `pre_registro_forward_retr30_20261128`.
- **12 con base viva o variante live; 0 ejecutables; 1 candidato serio.**
- **5.002:** no es un lock; es el pre-registro/documento de la familia R33 vs R30. **Se archiva como evidencia histórica, no como plan ejecutable.**
- **Disposición del R33 742:** el lock se archiva como **inactivo**; se conserva el protocolo y el memo como **candidato reabrible**, no como forward vivo. No se ejecuta ni se desregistra nada por esta decisión.

### 5.2 Ventanas y artefactos

- **Reales:** `data/forward/2026-12-01_p1_filter025` (152 MiB; 0 señales) y `data/forward/2026-12-01_p1_dd2000` (0,02 MiB; preparada, sin estado).
- **Test/harness:** `FORWARD-TASK-TEST-20261124-A` y 6 `HARNESS-*` (≈7 MiB); no son forwards, se archivan para no dejar falsos positivos.
- **Total `data/forward`: 155 MB, 9 directorios**.
- **Documentación:** los 22 locks y sus protocolos; 14 markdown de forwards/pre-registros; `FORWARD_OPERACION.md` es runbook histórico.
- **Evidencia de decisión:** `reports/backtest/forward_validation.json` (10/300, no viva) y el estudio `reports/8765_vs_original_kit_20261206/`. Se conservan.

### 5.3 Lo que NO se archiva

- **8765:** `profiles/live_8765/config.json` (`1b981d24…`), PID 16016, sin tocar.
- **v3:** `var/bot8765_dd_study/v3_20261206/`; 162 sesiones, 7,7 meses, sello 30/30, pendiente de `INPUT_SEAL_V3.json`. No es un forward y tiene una pregunta y un coste acotados.
- **Holdout y estudio same-series:** `research-kit/estudios/8765_vs_original_20261206/`, `reports/8765_vs_original_kit_20261206/`.
- **Perfiles:** `profiles/p1_forward_control`, `p1_forward_filter025`, `p2_freq`; historial reproducible, no se borran.

---

## 6. Plan de cancelación y archivo (no ejecutado)

### 6.1 Cancelar la ejecución

1. **Crear primero** `archive/forwards_20261206/{task,windows,locks,docs}`.
2. Exportar la tarea: `Export-ScheduledTask -TaskName 'YEDBot-Forward-Autorun' > archive/forwards_20261206/task/YEDBot-Forward-Autorun.xml`.
3. Desregistrar **solo** esa tarea: `Unregister-ScheduledTask -TaskName 'YEDBot-Forward-Autorun' -Confirm:$false`.
4. Verificar que no hay listeners 8775/8776 y que el PID 19000 sigue muerto. No tocar `YEDBot-8765`, `YEDBot-8766` ni el PID 16016.
5. No hace falta matar ningún proceso: el autorun ya no existe; lo que queda es la tarea que lo relanza.

### 6.2 Archivar sin borrar

1. Copiar (no mover) los 9 directorios de `data/forward`, los **22 locks** y sus protocolos, y los 14 docs; conservar rutas relativas.
2. Generar `SHA256SUMS` y verificar con `sha256sum -c`.
3. Escribir `CANCELLED.md` con fecha, motivo, hashes y lo conservado (8765, v3, holdout).
4. Dejar los originales; no borrar nada. Un `README.md` en `data/forward/` que diga “no ejecutar; ver archivo” evita confusiones.

### 6.3 Reabrir solo con un gate nuevo

Un forward nuevo no se abre por inercia. Debe cumplir **todo**:

1. **Solo el 3-brazos R33 742** es candidato; cualquier otro exige un pre-registro nuevo y una justificación aparte.
2. **Fase 0 completa:** perfiles C/L/R33, arnés de 3 brazos, C−L=7 claves, L−R33=1, feed, ledger 1x/2x, determinismo, captura desde 2026-12-14.
3. **Presupuesto:** 742 sesiones, ≥60 ops/brazo, N80≈270; sin extensiones ni muestras compartidas; W4 gate ≤70 %.
4. **Un lock, una ventana, una clave;** hash de código congelado; runner one-shot; no-fills conciliados; autorización explícita del usuario.
5. **Criterio de kill:** parada interina en 371 por DD≥2.000; análisis único al 742; un PASS solo habilita un memo, no LIVE.
6. Si la fase 0 no está hecha o no hay compromiso de 3 años, **no se abre**.

---

## 7. Evidencia y hashes

Inventario completo: `reports/forward_decision_20261206/INVENTORY.json`. Hashes: `reports/forward_decision_20261206/SHA256SUMS` (**incluye todos los locks del proyecto —29—, no solo los 22 forward**).

| Objeto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| Lock 3-brazos R33 742 | `2133d090651041f44e34f12cd111fb416215f863e86a05d6fc6466b8157331cc` |
| Protocolo 3-brazos R33 742 | `f8d0b394635d257a178132b71d638fc886430159df03d3c5592a9f4de0bbff49` |
| `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` | `c5d79f9cee32b6d50f699fb2857b593807a8c5c698640cc9e9f979c2a31c2df5` |
| `docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md` | `5ce3cc20f841c705d20ceb1aed5433a8734cf947470a5adac726c2d3645679ff` |
| `reports/backtest/forward_validation.json` | `5008e629ec38c9da618b0dbac517de472e1b338ee66dbcb220806d8bc5928e6d` |
| `reports/forward_decision_20261206/INVENTORY.json` | `e27913bd04ebe397f36629d67aceb580b9cdd0b55b3de4556c473debfd9b2567` |

**No se ha modificado ningún lock, ventana, configuración, proceso ni tarea.** La ventana activa sigue con 0 señales y la tarea sigue `Ready`; si se acepta la recomendación, el primer paso es desregistrarla antes de las 08:00 del 2026-12-07.
