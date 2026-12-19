# Objetivo central 8765: config manual viva vs original

> **Actualización 2026-12-03 — fill límite real.** La propuesta `limit_passive` es histórica y **NO está validada**: 0,33/0,34 llenan **14/15** (no 15/15), suben el total a **7.219,34 / 6.172,02** pero bajan OOS a **97,28 / −145,70** y fillable **−381,08 / −732,58**; todo el gain nuevo es W1–W4 in-sample. La alternativa que conserva OOS es el baseline `next_open` + haircut (**4.406,18 / 3.748,36**; OOS **509,28 / 543,30**). No aplicar; sólo forward. Ver `docs/VALORACION_8765_VS_ORIGINAL_2026-12-03.md` §3.6.1.

**Run:** `OBJETIVO-CENTRAL-8765-20261129` · **Generado:** 2026-11-29T03:16:59.888250+00:00 · **Estado:** solo lectura.

## Resumen ejecutivo

**Veredicto: revertir la config manual a la original C.** La manual no pasa ninguno de los 5 gates de rentabilidad; la original pasa 4/5.

| Vista (1x ejecutable) | C original | L manual | Delta L−C |
|---|---|---|---|
| Neto USD | 670,14 | -806,24 | -1.476,38 |
| R total | 3,973 | 2,211 | -1,763 |
| R / sesion con senal | 0,105 | 0,031 | -0,074 |
| Win rate | 32,43 % | 39,68 % | +7,25 pp |
| Peor racha perdedora | 10 | 6 | -4 |
| Max DD USD | 1.967,82 | 2.676,36 | 708,54 |
| PF USD | 1,1348 | 0,9080 | -0,2268 |
| Fills | 37/38 | 63/72 | +26 |
| Fill rate | 97,37 % | 87,50 % | -9,87 pp |

R/sesion con fill: C 0,107; L 0,035. R/368: C 0,011; L 0,006.

La manual gana en **publicado** en el punto (+820,18 USD vs C, p 0.7262; no significativo), pero pierde en **ejecutable** (-1.476,38 USD). La ventaja publicada desaparece al excluir los no-fills: 9 de L aportan 2.287,86 USD y 77,65 % del R publicado. El `fill_model=signal_price` de la config viva es la fuente de ese espejismo.

## 1. Config viva y original: tabla de diferencias

La API del 8765 estaba alcanzable (`health=ok`, `mode=paper`, motor `stopped`). `GET /api/config.settings` coincide exactamente con `profiles/live_8765/config.json` (1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c). La referencia original son los defaults del endpoint, no `data/config.json`.

`data/config.json` (SHA `9bf4f9c7e1dce51b…`; 10 contratos, stop 300) es historico y no se usa como original; se cita solo para evitar confundirlo con la referencia.

| Parametro | Vivo | Original | Clase | Signo esperado | Efecto | Medicion |
|---|---|---|---|---|---|---|
| `execution.fill_model` | signal_price | next_open | operativa | − ejecutable / + papel | signal_price llena a la senal; next_open espera la apertura. El papel se ve mejor, pero 9 no-fills de L aportan 2.287,86 USD y 77,65 % del R publicado; no es ejecutable. | no medido en C/L (ambos next_open); el dashboard paper marca 4.883,88 USD y 22,17 R. |
| `feed.provider` | csv | simulated | cosmética | 0 en P&L de fase 0 | csv vs simulated cambia la fuente viva, no la logica; C y L usan la misma serie en el ledger. Es un cambio de entorno, no de estrategia; para el P&L de fase 0 es cosmética. | 0 por construccion; no hay senales distintas en la comparacion. |
| `feed.replay_speed` | 8.0 | 2.5 | cosmética | 0 | 8.0 vs 2.5 solo cambia la velocidad de replay; no toca senales, sizing, riesgo ni ejecucion. | 0 por construccion. |
| `risk.max_contracts` | 8 | 5 | operativa | − en esta muestra | 8 vs 5 eleva el techo de contratos (max 8 vs 5), pero la qty media de L es 2,79 porque el riesgo por trade limita; con edge ejecutable negativo, el efecto de sizing es −86,00 y el DD del bundle sube +708,54. El DD no es atribuible solo a max_contracts. | sizing effect −86,00; DD del bundle +708,54 vs C (no aislado). |
| `risk.max_sl_ticks` | 300 | 200 | operativa | ± (menos stops, perdidas mayores) | 300 vs 200 ticks ensancha el stop; puede reducir stops pero cada stop cuesta mas; el DD de L es 2.676,36 vs 1.967,82. | no aislable; el ledger solo tiene el bundle C/L. |
| `strategy.entry_reference` | or_retracement | or_mid | operativa | ± (precio −, seleccion +) | or_retracement busca mejor precio que or_mid; en el ledger el precio comun empeora −3.422,00 y la seleccion aporta +1.266,34 ejecutable. | bundle precio −3.422,00; no aislable por clave. |
| `strategy.entry_trigger` | touch | close | operativa | ± (mas fills, menor calidad) | touch entra antes que close: 72 vs 38 senales, win rate 39,7 % vs 32,4 %, pero el neto ejecutable cae −806,24 vs +670,14. | bundle seleccion/precio; no aislable. |
| `strategy.retest_tolerance_ticks` | 24 | 12 | operativa | ± (mas fills, peor precio) | 24 vs 12 ticks relaja el retest; mas entradas y peor precio; el precio comun del bundle es −3.422,00. | bundle precio −3.422,00; no aislable. |
| `strategy.setup_validity_minutes` | 210 | 150 | operativa | ± (mas senales, menor seleccion) | 210 vs 150 min amplía la ventana y duplica senales (72 vs 38); la seleccion del bundle aporta +1.266,34, pero el neto ejecutable es negativo. | bundle seleccion +1.266,34; no aislable. |
| `strategy.tp_rr` | 2.0 | 3.0 | operativa | ± (win rate +, R/ganador −) | TP2 sube el win rate (47,2 % vs 31,6 %) y mejora la salida +738,00 ejecutable, pero no compensa el precio; el TP3 aislado sobre L (T) tiene OOS −5,816 R. | exit effect +738,00 en el bundle; T mide TP3 sobre L, no sobre C. |

**10 diferencias** (8 operativas + 2 cosmeticas) sobre 76 claves; las otras 66 son identicas. `feed.provider` es un cambio de entorno, no de estrategia, y su efecto en el P&L de fase 0 es 0 porque C y L usan la misma serie; `feed.replay_speed` es cosmetica.

### Que no se puede aislar

- **risk.max_sl_ticks 300 vs 200**: El ledger solo tiene el bundle C/L; no hay variante de una sola clave. *Dato que faltaria:* Ledger nuevo con 300 vs 200 y el resto fijo, o re-simulacion con la serie intrabar (no usada aqui).
- **strategy.setup_validity_minutes 210 vs 150**: No hay variante aislada; solo el bundle C/L. *Dato que faltaria:* Ledger nuevo con 210 vs 150 y el resto fijo.
- **strategy.retest_tolerance_ticks 24 vs 12**: No hay variante aislada; solo el bundle C/L. *Dato que faltaria:* Ledger nuevo con 24 vs 12 y el resto fijo.
- **execution.fill_model signal_price vs next_open**: C y L del ledger usan next_open; el paper vivo usa signal_price y no se puede comparar sin su DB/ledger. *Dato que faltaria:* Ledger paper con el mismo set de senales y ambos fill models; la DB viva no se abrio.
- **entry_reference + entry_trigger + tp_rr**: La descomposicion mide precio/salida/seleccion del bundle, no cada clave por separado. *Dato que faltaria:* Variantes de una sola clave; no existen en fase 0.

## 2. Metodologia

- **C (original):** 5 contratos, stop 200 ticks, validez 150 min, retest 12 ticks, TP 3R, `or_mid`/`close`, `next_open`.
- **L (manual viva):** 8 contratos, stop 300, validez 210, retest 24, TP 2R, `or_retracement`/`touch`, `signal_price` en vivo.
- **Publicado:** `next_open` de fase 0, sin excluir no-fills (no-fill=0 por construccion).
- **Ejecutable:** excluye los IDs auditados `never_fillable_before_exit` (1 en C, 9 en L).
- **R:** `(net_pnl / qty) / (|fill_price − stop| × 2)`; incluye fees. **DD:** curva por `exit_ts`. **Racha:** trades con `net_pnl < 0`.
- **R/sesion:** R total / sesiones con senal (38 C, 72 L); tambien se reporta /368 y por sesion con fill.
- **Primario:** ejecutable 1x. **Sensibilidad:** publicado 1x, ejecutable 2x, publicado 2x.
- **Intervalo:** bootstrap circular por sesion del cierre auditado (bloque 20, 10.000, seed 20261201, 368 sesiones); no se recalcula para no leer barras.

## 3. Rentabilidad: publicado vs ejecutable

### 1x

| Base | Brazo | Fills | Senales | Neto USD | R total | R/sesion | Win rate | Racha | DD USD | PF | Fees |
|---|---|---|---|---|---|---|---|---|---|---|---|
| published | C original | 38 | 38 | 661,44 | 3,963 | 0,104 | 31,58 % | 10 | 1.967,82 | 1,1328 | 178,56 |
| published | L manual | 72 | 72 | 1.481,62 | 9,891 | 0,137 | 47,22 % | 6 | 2.054,46 | 1,1691 | 262,88 |
| executable | C original | 37 | 38 | 670,14 | 3,973 | 0,105 | 32,43 % | 10 | 1.967,82 | 1,1348 | 172,36 |
| executable | L manual | 63 | 72 | -806,24 | 2,211 | 0,031 | 39,68 % | 6 | 2.676,36 | 0,9080 | 218,24 |

**Delta L−C 1x ejecutable:** -1.476,38 USD; R -1,763; R/sesion -0,074; DD 708,54; racha -4; PF -0,2268.

IC95 % bootstrap del delta ejecutable: [-5.693,71; 2.798,35], p 0.4974. Publicado: punto 820,18, IC95 % [-3.660,63; 5.409,84], p 0.7262.

El IC95 % incluye 0: el delta ejecutable no es estadisticamente concluyente por si solo. La decision no descansa en la significancia, sino en el neto negativo, los 9 no-fills y el DD; el bootstrap se cita del cierre auditado y no se recalcula.

### 2x

| Base | Brazo | Fills | Senales | Neto USD | R total | R/sesion | Win rate | Racha | DD USD | PF | Fees |
|---|---|---|---|---|---|---|---|---|---|---|---|
| published | C original | 38 | 38 | 347,38 | 2,161 | 0,057 | 31,58 % | 10 | 2.064,14 | 1,0667 | 357,12 |
| published | L manual | 72 | 72 | 1.014,74 | 7,893 | 0,110 | 47,22 % | 6 | 2.284,92 | 1,1126 | 525,76 |
| executable | C original | 37 | 38 | 364,78 | 2,181 | 0,057 | 32,43 % | 10 | 2.064,14 | 1,0703 | 344,72 |
| executable | L manual | 63 | 72 | -1.192,48 | 0,469 | 0,007 | 39,68 % | 6 | 2.873,22 | 0,8677 | 436,48 |

**Delta L−C 2x ejecutable:** -1.557,26 USD; R -1,712; R/sesion -0,051; DD 809,08; racha -4; PF -0,2026.

IC95 % bootstrap del delta ejecutable: [-5.775,97; 2.709,61], p 0.4752. Publicado: punto 667,36, IC95 % [-3.796,70; 5.224,12], p 0.7766.

### Contribucion de los no-fills

| Brazo | No-fills | USD quitados al ejecutar | R quitados | % del R publicado | USD 1c quitados |
|---|---|---|---|---|---|
| C | 1 | -8,70 | -0,010 | -0,25 % | -1,74 |
| L | 9 | 2.287,86 | 7,680 | 77,65 % | 857,84 |

L: 9 no-fills, 2.287,86 USD y 7,680 R; 77,65 % del R publicado. C: 1 no-fill, −8,70 USD; el no-fill era una perdida pequena, por eso el ejecutable de C sube 8,70. La ventaja publicada de L no sobrevive a la auditoria de fills.

### Dashboard paper vs ledger

| Vista | Ops | Neto USD | R total | PF | DD USD | Win rate |
|---|---|---|---|---|---|---|
| Paper vivo (`signal_price`) | 72 | 4.883,88 | 22,17 | 1,55 | 1.330,82 | 47,22 % |
| L `next_open` publicado | 72 | 1.481,62 | 9,891 | 1,1691 | 2.054,46 | 47,22 % |
| L `next_open` ejecutable | 63 | -806,24 | 2,211 | 0,9080 | 2.676,36 | 39,68 % |

El dashboard no es una prueba ejecutable: usa `signal_price`, no se contrasto senal a senal y no se abrio su DB. Se muestra solo para explicar por que el numero vivo (4.883,88) no se puede usar como rentabilidad esperada. El ledger `next_open` lo baja a 1.481,62 publicado y a −806,24 ejecutable.

## 4. Robustez

### Leave-one-window-out (ejecutable 1x, USD)

| Ventana fuera | C USD | L USD | Delta USD | Delta R | L peor? |
|---|---|---|---|---|---|
| W1 | 305,32 | -642,52 | -947,84 | -1,015 | si |
| W2 | 401,74 | -542,20 | -943,94 | -0,358 | si |
| W3 | 780,60 | 363,86 | -416,74 | 1,365 | si |
| W4 | -1.363,98 | -3.053,70 | -1.689,72 | -3,960 | si |
| W5 | 1.706,66 | -430,18 | -2.136,84 | -3,555 | si |
| W6 | 1.520,36 | 273,54 | -1.246,82 | -1,289 | si |

L es peor en **6/6** ventanas en USD y en **5/6** en R. La unica ventana con delta R positivo (W3) sigue siendo negativa en USD por el sizing.

### Drop-best-3 (ejecutable 1x, USD)

| Variante | C USD | L USD | Delta USD | Delta R |
|---|---|---|---|---|
| L_top3_asim | 670,14 | -2.236,08 | -2.906,22 | -8,206 |
| L_top3_sim | -34,90 | -2.236,08 | -2.201,18 | -5,268 |
| C_top3_asim | -1.450,98 | -806,24 | 644,74 | 7,000 |
| C_top3_sim | -1.450,98 | -2.108,32 | -657,34 | 1,126 |
| union_top3_sim | -1.450,98 | -3.073,88 | -1.622,90 | -3,587 |

La variante simetrica que quita los 3 mejores de C deja C en −1.450,98 y L en −2.108,32: L sigue peor. La unica variante donde L no es peor es quitar solo los 3 mejores de C (+644,74), pero ambos siguen negativos; no convierte a L en rentable. La ventaja de C depende de sus 3 mejores trades, pero la de L depende aun mas de los suyos: al quitarlos, L cae a −2.236,08.

## 5. Veredicto y criterio

**REVERTIR la config manual a la original C** (recomendacion; no ejecutada en esta mision).

Recomendacion del informe; esta mision no escribe la config, no reinicia el bot y no cambia el 8765.

L no pasa ninguno de los 5 gates: neto 1x -806,24 USD, DD 2.676,36, fill 87,50 %, neto 2x -1.192,48, DD 2x 2.873,22. C pasa 4/5: neto 1x +670,14, DD 1x 1.967,82, fill 97,37 %, neto 2x +364,78, pero falla DD 2x (2.064,14). La ventaja publicada de L (+820,18) desaparece al excluir los no-fills: 9 aportan 2.287,86 USD y 77,65 % del R publicado.

| Gate | C | C pasa | L | L pasa |
|---|---|---|---|---|
| Neto ejecutable 1x > 0 | 670,14 | si | -806,24 | no |
| Max DD ejecutable 1x < 2.000 USD | 1.967,82 | si | 2.676,36 | no |
| Fill rate ejecutable 1x >= 90 % | 97,37 % | si | 87,50 % | no |
| Neto ejecutable 2x > 0 | 364,78 | si | -1.192,48 | no |
| Max DD ejecutable 2x < 2.000 USD | 2.064,14 | no | 2.873,22 | no |

**C 4/5 · L 0/5.** C falla solo el DD 2x (2.064,14 vs 2.000); L falla los cinco. El OOS es gate de forward: C -1.886,74 y L -1.455,84; ninguna pasa. C es la menos mala, no una estrategia validada.

Razones:
- L es negativa en ejecutable 1x y 2x; C es positiva en ambos.
- L tiene 9 no-fills (12,5 %) y su ventaja publicada desaparece al excluirlos; C tiene 1 no-fill (2,63 %).
- L tiene mayor DD en USD (2.676,36 vs 1.967,82 en 1x; 2.873,22 vs 2.064,14 en 2x) y peor PF ejecutable (0,9080 vs 1,1348).
- El win rate mas alto de L (39,7 % vs 32,4 %) no se traduce en USD; el edge por unidad de riesgo tambien es menor (2,211 R vs 3,973 R).
- La config viva usa fill_model=signal_price; el dashboard paper 4.883,88 USD no se reproduce con next_open (1.481,62 publicado; −806,24 ejecutable).

**Si se mantuviera la manual:** Si se ignora el veredicto y se mantiene L, el minimo es sizing 1 %/2 (+1.316,86 USD, DD 1.492,80), pero L risk2 510,62 sigue por debajo de C risk2 911,48 y conserva 8 no-fills; no se justifica.

## 6. Mejoras priorizadas por rentabilidad

Ordenadas por impacto medido, separando lo que se puede aplicar ya de lo que solo es hipotesis. Ninguna es deployment-ready; la prioridad es no perder dinero con un fill model optimista.

### 1. R retr30 + ejecucion limit_passive + sizing 1 %/2

**Estado:** validar; no deployment-friendly.

- **Parametro:** `strategy.or_retracement_pct=0.30; execution.fill_model=limit_passive; risk.max_contracts=2`
- **Cambio:** Mantener la senal R retr30 y cambiar next_open por una orden limite pasiva en la referencia, TTL 60 min; sizing 1 % de 25.000, maximo 2 contratos.
- **Mecanismo:** La orden pasiva compra en el retroceso en vez de pagar la apertura; mejora el precio de entrada y conserva 63/68 fills. El sizing fijo evita la qty historica.
- **Riesgo:** Modelo de fill pasivo: 5 no-fills, p 0,117, N80 1.132 sesiones; el fill por toque es una cota superior. No es una senal nueva, es ejecucion.
- **Validacion:** Forward pre-registrado de 3 brazos (L, R next_open, R limit_passive) 1x/2x; exigir OOS>0, fill>=80 %, p<0,05; matar si OOS<=0 o fill<80 %.
- **Evidencia:** 22.303 R; USD 1c 2.427,38; USD250 4.568,70; DD250 1.694,76; OOS 2.232 R; +5.374,94 vs L dinamico.

### 2. R retr30 + sizing 1 %/2

**Estado:** validar; hipotesis con la mayor senal.

- **Parametro:** `strategy.or_retracement_pct=0.30; risk.max_contracts=2`
- **Cambio:** Entrada retr30 (retroceso del 30 % del OR) en vez de touch; mismo 8/300/210/24 y TP2; sizing 1 %/2.
- **Mecanismo:** Esperar el retroceso evita el primer toque y mejora el precio; el sizing fijo elimina la qty que concentraba tamano en los peores trades.
- **Riesgo:** Seleccion dentro de 32 variantes; OOS practicamente cero (−0,066 R); no es forward. La mejora de R es fuerte in-sample, pero puede ser sobreajuste de la familia retr30.
- **Validacion:** Forward 742 sesiones, next_open, 1x/2x; N80 667 ejecutable; exigir OOS>0, DD<2.000, p<0,05 con correccion familiar; matar si OOS<=0 o DD>=2.000.
- **Evidencia:** 12.497 R; USD 1c 1.735,14; USD250 1.919,58; DD250 1.835,24; OOS -0.066 R; +2.725,82 vs L dinamico.

### 3. C original + limit_passive

**Estado:** validar; mejora de ejecucion sobre C.

- **Parametro:** `execution.fill_model=limit_passive (C 5/200/150/12, TP3, or_mid/close)`
- **Cambio:** Mantener la senal original C y cambiar next_open por limite pasiva en la referencia, TTL 60 min; sin cambiar senal, stop, TP ni sizing.
- **Mecanismo:** Comprar en el retroceso en vez de la apertura; en fase 0 mejora el precio y baja el DD, con 37/38 fills.
- **Riesgo:** Fill pasivo optimista; 1 no-fill; OOS sigue negativo (−1.806,24). El bootstrap p 0,0 es in-sample y no reemplaza un forward.
- **Validacion:** Forward C next_open vs C limit_passive, 1x/2x, mismo set de senales; exigir OOS>0, fill>=90 %, p<0,05; matar si OOS<=0 o fill<90 %.
- **Evidencia:** 1x 1.153,14 USD, PF 1.2554, DD 1.892,82, 37/38 fills; +483,00 vs C ejecutable; bootstrap +491,70, IC95 % [125,50; 865,40], p 0.0; OOS -1.806,24.

### 4. C original + sizing 1 %/2

**Estado:** recomendar para paper; no toca el 8765 en esta mision.

- **Parametro:** `risk.max_contracts=2; qty=max(1,min(2,floor(250/(|fill−stop|×2))))`
- **Cambio:** Mantener la config original C y reemplazar la qty historica por presupuesto de riesgo fijo al 1 % de 25.000, maximo 2 contratos.
- **Mecanismo:** No cambia R ni DD-R; corrige la asignacion de tamano. La qty historica media de C era 3,76 (max 5) y era mayor en perdedores (3,92) que en ganadores (3,42); el presupuesto fijo 1 %/2 la lleva a 1,97 media, reduce el sesgo y baja el DD.
- **Riesgo:** No arregla el edge; el OOS de C sigue negativo y el 2x DD de C next_open ya falla. La regla puede dejar USD sobre la mesa si el edge es positivo.
- **Validacion:** Reejecutar phase0 con la politica de qty sobre C, 1x/2x, next_open; exigir DD 2x<2.000 y net>0; comparar contra C dinamico y C 1 contrato; no requiere barras nuevas.
- **Evidencia:** 1x USD250 911,48, DD 984,76, +241,34 vs C dinamico; 2x USD250 752,96, DD 1.038,52; R 3.973.

### Fallback si se ignora el veredicto (no recomendado)

- **L + sizing 1 %/2:** 510,62 USD, DD 1.492,80, +1.316,86 vs L dinamico; OOS -7,343 R; conserva 9 no-fills. Sigue por debajo de C risk2 (911,48 USD).
- **L + exclusion 11:30–12:30 + sizing:** 842,62 USD, DD 785,88, +1.648,86 vs L dinamico; pero el edge es solo +121,98 y p 0,4268. No es una mejora de senal.
- **TP3 (tp30) sobre L:** 8,147 R, 1.091,40 USD250, OOS -5,816 R: **rechazado**.

## 7. Integridad y solo lectura

| Activo | Antes | Despues | Igual? |
|---|---|---|---|
| `profiles/live_8765/config.json` | 1b981d247b6ca6e8… / mtime 2026-11-25T18:37:37.678701-06:00 | 1b981d247b6ca6e8… / mtime 2026-11-25T18:37:37.678701-06:00 | si |
| DB `yedbot.db` | 4b56cb4e36572b59… | 4b56cb4e36572b59… | si |
| DB WAL | 310d859f40aee716… | 310d859f40aee716… | si |
| Ledger fase 0 | 624066755a85edcf… | 624066755a85edcf… | si |
| `data/bars.csv` (solo stat, nunca abierto) | 38312629 bytes / mtime 2026-11-19T21:21:09.945923-06:00 | 38312629 bytes / mtime 2026-11-19T21:21:09.945923-06:00 | si |

- **API:** solo `GET /api/health`, `/api/status`, `/api/config`; el motor estaba `stopped` y no se reinicio. PID escuchando: `16016` → `16016`.
- **DB:** no se abrio SQLite ni se ejecuto SQL; solo se hasheo el archivo. `db_opened=False`, `db_written=False`, `db_unchanged=True`.
- **Ledger:** SHA-256 624066755a85edcf… antes y despues; `ledger_unchanged=True`; solo lectura.
- **H1:** no se leyo ni se uso. **`data/bars.csv`:** solo `stat` de tamano/mtime; no se abrio, no se uso como input. El hash conocido previo (`1cc455e9…`) se cita, no se relee.
- **Git:** HEAD `58beff959b057dc30fb0784bc75861f8f372bdb5` → `58beff959b057dc30fb0784bc75861f8f372bdb5`; sin commit ni push. `profiles/live_8765/config.json` ya estaba modificado antes de esta mision; no se toco.

## 8. Reproducibilidad

```bash
python reports/objetivo_central_8765_20261129/objetivo_central_8765_20261129.py
cd reports/objetivo_central_8765_20261129
sha256sum -c objetivo_central_8765_20261129.py.sha256
sha256sum -c objetivo_central_8765_20261129.json.sha256
sha256sum -c objetivo_central_8765_20261129.md.sha256
```

El script solo escribe en `reports/objetivo_central_8765_20261129/`; no toca config, DB, `data/bars.csv` ni H1. Si el endpoint no responde, usa la config persistida y los defaults de la evidencia previa, y lo declara en `api.reachable=false`.

## 9. Limitaciones

- El intervalo/p-valor se cita del cierre auditado (bootstrap circular por sesion, bloque 20, 10k, seed 20261201, 368 sesiones); no se recalcula aqui para no leer barras.
- El ledger es in-sample de 368 sesiones; el OOS tiene 12-17 ops y no es forward. Ninguna config pasa OOS>0.
- El motor del 8765 estaba detenido (status=stopped) durante la captura; la API y la config estaban disponibles. No se reinicio.
- El dashboard paper 4.883,88 USD no es una prueba ejecutable: usa fill_model=signal_price y no se contrasto senal a senal contra el ledger.
- Los OOS se citan del cierre previo (12-17 ops) y no se recalcularon; no se abrio H1 ni se uso para seleccionar la config. Son un aviso de forward, no un resultado de esta mision.
- No se aislaron stop 300/200, validez 210/150 ni retest 24/12; se necesitaria un ledger de variantes o re-simulacion, que esta mision no hace.

---

**Conclusion corta:** la config manual del 8765 no es rentable en ejecutable; su ventaja publicada es un artefacto de `signal_price` y 9 no-fills. Revertir a la original C, mantener paper, aplicar sizing 1 %/2 como overlay de bajo overfit y validar R/limit_passive en forward antes de promover nada.
