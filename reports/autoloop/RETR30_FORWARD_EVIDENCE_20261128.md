# `retr30` — evidencia, N80 y veredicto sobre un forward pequeño

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

Fecha de cierre: **2026-11-28** (UTC).
Naturaleza: verificación **read-only**. No se consultó el puerto 8765 por HTTP, no se escribió su config/DB y no se leyó `data/bars.csv` (solo metadatos).

## Respuesta corta

**El p-valor y el OOS no descartan `retr30`: lo dejan sin confirmar.** No adoptar ahora es correcto. Un forward pequeño **no es prueba estadística**; es un **piloto operativo** de ejecución, fills, DD y fallos. Para 80 % de potencia harían falta **~1.286,5 sesiones / ~242 ops**, no 6–12 meses.

## Cifras y trazabilidad

| Dato | Valor | Artefacto / localizador |
|---|---:|---|
| Ops / neto | **68 / +4.291,10 USD** | `reports/autoloop/propuestas_rentabilidad_20261126.json`, `ranking[2]` |
| Baseline manual `next_open` | **+1.481,62 USD** | mismo JSON, `references.live_next_open_1x.net` |
| Delta vs baseline | **+2.809,48 USD** | `ranking[2].delta_live_net`; 4.291,10 − 1.481,62 |
| DD 1× / 2× | **1.683,42 / 1.750,84 USD** | `ranking[2].dd`, `ranking[2].dd_2x` |
| p bilateral | **0,1396** | `ranking[2].bootstrap.vs_live_next_open.p_two_sided` |
| IC95 % | **[−962,15; +6.526,19] USD** | mismo bloque `bootstrap.ci95` |
| SE bootstrap / MDE80@362 | **1.890,51 / 5.296,42 USD** | mismo bloque `bootstrap.se`, `bootstrap.mde80` |
| Sesiones | **362** | mismo bloque `bootstrap.sessions` |
| OOS W5–W6 | **+610,04 USD; 12 ops; 5 G / 7 P; 0 breakeven; 41,67 %** | `reports/autoloop/improvement_proposals_20261126.json`, `phase_1x.variants.next_open_retr30.is_oos` y `windows` |
| OOS W5 / W6 | **5 ops, +387,12 / 7 ops, +222,92** | `phase_1x.variants.next_open_retr30.windows[4]` y `[5]` |
| Variantes | **33 rankeadas = 32 preespecificadas + 1 post-hoc** | `propuestas.ranking` (33); `improvement.phase_1x.variants` (35 = 32 + 3 baselines); `width06_1x_20261126.json` |

### Corrección de conteo

El informe decía “32 variantes” en varios sitios. El conteo correcto es:

- **32 variantes preespecificadas** en `phase_1x` (35 corridas incluyendo `original_next_open`, `live_next_open` y `live_signal_price` como baselines).
- **1 candidata post-hoc**: `next_open_maxwidth_06`, presente en el ranking y en `width06_1x_20261126.json`.
- **33 candidatas evaluadas** en total.

El cambio no altera la conclusión: con 33 comparaciones, ningún p sobrevive a la corrección. `retr30` sigue siendo la mejor preespecificada en el filtro OOS+/DD<2.000, pero no es significativa.

## N80 y potencia

Con `delta_total = 2.809,48`, `SE_total = 1.890,51`, `362` sesiones y `z = 1,959964 + 0,841621 = 2,801585`:

- `delta_sesión = 2.809,48 / 362 = 7,760994`
- `sd_sesión = 1.890,51 / √362 = 99,363`
- `N80 = ((2,801585 × 99,363) / 7,760994)² = 1.286,5 sesiones`
- Comprobación: `362 × (5.296,42 / 2.809,48)² = 1.286,5`
- Operaciones: `68/362 × 1.286,5 = 241,7 ≈ 242`

La constante está en `reports/autoloop/run_propuestas_rentabilidad_20261126.py`, línea 183. Los escenarios siguientes son **derivados**, no observados:

| Forward | Sesiones | Ops aprox. | Potencia* | MDE80 total |
|---|---:|---:|---:|---:|
| 6 meses | 120 | 22,5 | **13,47 %** | 3.049,43 |
| 12 meses | 240 | 45,1 | **22,66 %** | 4.312,55 |
| 3 años | 742 | 139,4 | **56,66 %** | 7.582,81 |
| N80 | 1.286,5 | 241,7 | **80,00 %** | 9.984,81 |

\* Aproximación normal, α bilateral 5 %, con el efecto y el SE observados. No es una garantía fuera de muestra.

## OOS: lo que dice y lo que no

- 12 operaciones, +610,04, 5 ganadoras / 7 perdedoras, 0 breakeven, win rate 41,67 %.
- W5: 5 ops, +387,12. W6: 7 ops, +222,92.
- Es positivo, pero **no es independiente**: W5–W6 se usó en la selección de las 33 candidatas. No es un holdout limpio.
- Con 12 ops no se puede afirmar un edge. El IC95 % de `retr30` incluye cero y también un beneficio muy grande; el p=0,1396 no descarta ni confirma.
- No se usa un “p OOS” inventado: el artefacto no lo tiene y no se necesita para el veredicto.

## OOS 2×: costes duplicados

La prueba 2× duplica comisión (**0,62 → 1,24** por contrato/lado) y slippage (**1 → 2 ticks**). Es el mismo W5–W6, no un holdout nuevo.

| Variante | OOS 1× | OOS 2× | Impacto del coste | Ops / G-P | W5 2× | W6 2× | PF 2× | DD 2× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `retr30` | **+610,04** | **+546,58** | **−63,46** | 12 / 5-7 | **+360,24** | **+186,34** | 1,38 | 440,78 |
| `retr30_risk080` | **−91,04** | **−137,08** | **−46,04** | 12 / 5-7 | +107,66 | **−244,74** | 0,89 | 451,82 |

**Lectura:** `retr30` conserva el signo positivo con el doble de costes; el coste le quita 63,46 de los 610,04, pero el OOS sigue en +546,58. `retr30_risk080` ya era negativo a 1× y empeora a 2×: el sizing por riesgo reduce el DD, no crea edge. Los dos tienen 12 ops y 5/7; ninguno confirma nada.

**Baselines 2× (W5–W6):** `live_next_open` **−780,00** (17 ops), `live_signal_price` **+17,00** (17 ops), `original_next_open` **−2.018,38** (13 ops). `retr30` supera a `live_next_open` 2× por **+1.326,58**, pero la comparación **no es pareada** (12 ops vs 17): no es un contraste limpio.

En la muestra completa 2×: `retr30` **3.951,70** con DD **1.750,84**; `risk080` **2.657,42** con DD **1.140,50**; `live_next_open` **1.014,74** con DD **2.284,92**. `retr30` conserva ventaja de neto y DD frente a la viva 2×, pero sigue por debajo del N80 y sin un OOS independiente.

## Integridad del 8765 y H1

| Comprobación | Resultado |
|---|---|
| `profiles/live_8765/config.json` SHA-256 | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** (igual al auditado) |
| `profiles/live_8765/yedbot.db` SHA-256 | **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`** (sin escritura) |
| `data/config.json` SHA-256 | **`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`** |
| Proceso | PID **16016** vivo, `uvicorn server.main:app --host 127.0.0.1 --port 8765`, inicio 2026-11-25 |
| Peticiones HTTP al 8765 en este cierre | **0**; la comprobación fue por metadatos del proceso |
| Último estado auditado | `stopped` / `paper` / sesión `2026-06-30` (`audit_8765_20261128/status.json`); no se reconsultó el puerto |
| `data/bars.csv` | Solo `stat`: 38.312.629 bytes; `LastAccessTime` **2026-11-23 00:33:33 UTC**, anterior a este turno; `read_by_this_audit=false` |
| H1 2026-07-01 → 2026-10-30 | **No abierto**: `holdout_used=false` en `propuestas` y `width06`; R3 declara `holdout_accessed=false` |

No se cambió la configuración, la DB ni ningún fichero del perfil. Los artefactos de esta auditoría son este Markdown, el JSON de evidencia, el verificador read-only y la actualización del informe autoritativo; ninguno vive en `profiles/live_8765/`.

## Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` |
| `reports/autoloop/improvement_proposals_20261126.json` | `2e2d5424c3411067ad3db2f376fa59401944f45ac2bbc7d66e03780d62aea75f` |
| `reports/autoloop/improvement_proposals_20261126_2x.json` | `b3763689b3062b1cb1f25dc0c6770344bb93acb08c3db8184422cdb2992334c5` |
| `reports/autoloop/live_vs_original_x2_20261126.json` | `3a9fa5ddc2097a0a6825df759556936f0f73d497241307949f982df6b4e60d7b` |
| `reports/autoloop/width06_1x_20261126.json` | `ae3038d9d0181afcbb82c53e7fb97ec74d38d66a292cc7bc25c86f8e3c4b8864` |
| `reports/autoloop/run_propuestas_rentabilidad_20261126.py` | `69713ba20261760f0b6302b10ee8adb0c02ed16c9f4bb16b06b74cce13339fe0` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/audit_8765_20261128/status.json` | `f23e20738a3a29baecc040c78007bd683198b4be3382646be82fc20c5d21e142` |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` |
| `reports/autoloop/audit_8765_20261128/verify_retr30_forward_20261128.py` | `0cb24921e7994faa5f186460779788abc7a38d6d23d4814e9ed1d3dcc8728eb4` |

## Veredicto

**No hay evidencia suficiente para descartar `retr30` ni para adoptarlo.** El p=0,1396 y el IC95 % amplio lo dejan sin confirmar; el OOS +610,04 con 12 ops y 5/7 es positivo pero débil y no independiente. Con costes 2×, `retr30` conserva el signo (**+546,58**), pero pierde 63,46 y sigue con 12 ops. `retr30_risk080` no sobrevive: **−91,04 a 1× y −137,08 a 2×**. La decisión correcta en el 8765 es **no adoptar ahora, no promover y no cambiar la config manual**.

Un forward pequeño, si se decide hacerlo, debe presentarse como **piloto operativo**, no como prueba de rentabilidad: no alcanza el N80, no corrige la selección y no convierte 12 ops en evidencia confirmatoria. Para confirmar el edge se necesita una réplica independiente o ~1.286,5 sesiones/~242 ops a 80 % de potencia.
