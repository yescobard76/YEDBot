> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Mejoras de estrategia priorizadas por rentabilidad — 8765 (viva 8/300) y anexo exclusiones x2

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha:** 2026-11-27 (evidencia de mercado: 2026-11-26)  
**Estado:** entregable final de propuestas; **no** es una autorización de despliegue.  
**Base del ranking:** configuración viva `8/300/210/24`, TP 2, `or_retracement`/`touch`, fill `signal_price`; comparación fair con `next_open`, capital 25.000 USD, riesgo 1 %/operación, muestra W1–W6.  
**Anexo histórico:** §1, §4 y §9 conservan las exclusiones medidas sobre la manual `10/300`, TP 3, `or_mid`/`close`. **No son la config viva y no se usan como proxy ni como ranking de la viva.**  
**Estrés principal:** coste 2× (`1,24/lado`, `2 ticks`); el 1× (`0,62/lado`, `1 tick`) se usa solo como referencia.  
**Fuera de alcance:** no se reejecuta nada; H1 no se abre y no se toca el 8765, su DB ni su configuración.

> **Hilo existente.** Este informe deriva de `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` §10.7 y de los artefactos ya auditados. El ranking vigente y las cifras de la viva están en `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` §12.8; `reports/autoloop/VALORACION_MANUAL_8765_20261127.md` es un resumen histórico α=0,05 y no manda. Aquí no se repiten sus números. `reports/informe_8765_rentabilidad.md` está marcado como histórico/no canónico y no se actualiza.

---

## 0. Veredicto

**La configuración manual viva no demuestra ser más rentable que la original.** Con `next_open`, el delta es positivo en el punto pero está dentro del ruido: el p one-sided supera alfa, el IC95 % incluye cero y el MDE es muy superior al delta. Con `signal_price`, la mayor parte del delta aparente es efecto de fill, no de estrategia. **La evidencia disponible no permite afirmar que la manual sea más rentable; tampoco permite afirmar que sea peor.** La conclusión es **no demostrada**. Las cifras, la magnitud y la incertidumbre están en `VALORACION_MANUAL_8765_20261127.md` §2–§4 y en su JSON.

Orden vigente para la viva, por rentabilidad esperada y riesgo:

1. **`retr30`** — primera **validación**, no adopción. Es la única variante con OOS positivo y DD<2.000 (umbral), pero su IC incluye cero y no pasa la selección de 32; no se apoya en los p trade-level.
2. **`excl_1130_live`** — no vale la pena ahora: el punto es positivo, pero el p es alto, el IC incluye cero y W1/W4 son negativas.
3. **`min_stop_live`** — no vale la pena ahora: efecto menor, p alto y solo la mitad de las ventanas positivas.
4. **`excl_1200_live`** — descartada: en la viva el signo es negativo, aunque en la manual histórica 10/300 sea positivo. No se transfiere entre bases.

**Ninguna recomendación de este documento se apoya en los p centrados de `min_stop` y `excl_1130` L10 ni en IC estacionarios L=5 de 43–48 operaciones.** La validación sintética de §9.8.6 muestra que el iid solo cubre bajo iid y que el estacionario L=5/L=10 no alcanza la cobertura nominal bajo dependencia; a ese tamaño, el L=5 ya subcubre incluso bajo iid. Esos p/IC quedan como sensibilidades, no como evidencia. **No se modifica el 8765 ni se abre H1.**

---

## 1. Filas verificadas

### 1.1 Coste 2× — base del anexo 10/300 (no ranking de la viva)

Todas las filas usan la muestra completa W1–W6; los Δ son restas directas contra la base.

| Brazo 2× | Ops | Neto | PF | DD | Δ neto vs manual | Δ PF | Δ DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Manual `10/300` | 72 | 1.436,88 | 1,15 | 3.023,82 | — | — | — |
| Excluir 12:00–14:00 | 46 | **3.186,38** | **1,58** | **1.880,10** | **+1.749,50** | **+0,43** | **−1.143,72** |
| Excluir 11:30–12:30 | 48 | **2.991,78** | = fila 2 | **1.330,86** | **+1.554,90** | = fila 2 | **−1.692,96** |

Las filas salen de `aggregate` de los dumps x2; las restas se comprobaron contra la base y no se repiten aquí.

### 1.2 Coste 1× — referencia, no resultado ejecutable a 2×

Mismos ops que §1.1; los Δ se calculan contra la base 1×.

| Brazo 1× | Neto | PF | DD | Δ neto vs manual | Δ PF | Δ DD |
|---|---:|---:|---:|---:|---:|---:|
| Manual `10/300` | 2.022,94 | 1,22 | 2.891,66 | — | — | — |
| Excluir 12:00–14:00 | 3.500,94 | 1,65 | 1.835,30 | +1.478,00 | = §1.1 | −1.056,36 |
| Excluir 11:30–12:30 | 3.340,90 | 1,67 | 1.259,18 | +1.317,96 | +0,45 | −1.632,48 |

### 1.3 Lo que cuesta pasar a 2×

| Brazo | Δ neto por coste | Δ DD por coste | Δ PF por coste |
|---|---:|---:|---:|
| Manual | **−586,06** | +132,16 | −0,07 |
| Excluir 12:00–14:00 | **−314,56** | +44,80 | = manual |
| Excluir 11:30–12:30 | **−349,12** | +71,68 | −0,09 |

La conclusión de rentabilidad debe leerse a **2×**. El 1× solo sirve para separar el efecto de la exclusión del efecto del coste.

### 1.4 Lectura inmediata

- **El ganador por neto es 12:00–14:00** en los dos regímenes; véase §1.1–§1.2.
- **El ganador por DD es 11:30–12:30** en los dos regímenes; véase §1.1–§1.2.
- **El PF queda empatado a 2×** y favorece ligeramente a 11:30–12:30 a 1×; véanse las filas de §1.1–§1.2.
- La base 2× incumple el umbral de DD; las dos exclusiones lo cumplen en la muestra. Eso no las valida fuera de muestra ni las convierte en propuestas para la viva: quedan como candidatas de archivo de la base 10/300; el detalle está en §1.1.

### 1.5 Comparación viva 8765 vs original (contexto, no base del ranking)

La config viva del 8765 es `8/300/210/24`, TP 2, `or_retracement`/`touch`, `signal_price`; la original establecida es `5/200/150/12`, TP 3, `or_mid`/`close`, `next_open`. La tabla canónica de esta comparación está en el cierre `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` §3.6; aquí se resume para no perder el hilo y **no se usa como base de §1.1–§1.4**.

| Config | Fill | Neto | PF | DD |
|---|---|---:|---:|---:|
| Original `5/200/150/12`, TP 3 | `next_open` | 661,44 | 1,13 | 1.967,82 |
| Viva `8/300/210/24`, TP 2 | `signal_price` | **4.550,66** | = fila 2 | **1.330,82** |
| Viva, mismo fill que la original | `next_open` | 1.481,62 | 1,17 | 2.054,46 |

**Fuente:** `reports/autoloop/live_manual_vs_original_20261126.json`; hash en §7. La fila `signal_price` es el estado real del 8765; `next_open` es la comparación de fill. En punto, el neto y el PF de la viva superan a la original, pero el delta no supera el ruido (ver `VALORACION_MANUAL_8765_20261127.md` §2). **Esta tabla es contexto, no prueba de superioridad.** No se reutiliza en §1.1–§1.4: la base de las exclusiones sigue siendo la manual `10/300`.

---

## 2. Ranking de mejoras

### 2.0 Ranking vigente de la viva 8/300

**Criterio:** efecto esperado sobre la config servida, con OOS positivo, DD<2.000 (umbral) y transferencia verificada a la viva; el p se usa como guardarraíl, no como prueba. **Ninguna se adopta hoy.**

| # | Cambio | Estado | Por qué este orden |
|---:|---|---|---|
| **1** | config `strategy.or_retracement_pct` 0,382 → 0,30 (`retr30`) | **Primera validación, no adopción** | Única de 32 con OOS positivo y DD<2.000 (umbral); su IC incluye cero y el OOS es corto. |
| **2** | `excl_1130_live` (11:30–12:30 sobre la viva) | **No vale la pena ahora** | Punto positivo, pero p alto, IC con cero y W1/W4 negativas. |
| **3** | `min_stop_live` (0,25 sobre la viva) | **No vale la pena ahora** | Efecto menor, p alto y solo la mitad de ventanas positivas. |
| **4** | `excl_1200_live` (12:00–14:00 sobre la viva) | **Descartada** | Signo negativo en la viva; el positivo de la manual 10/300 no se transfiere. |

**Las exclusiones de §2.1–§2.2 no forman parte de este ranking.** Son el anexo de magnitud sobre la manual histórica 10/300. Se conservan para trazabilidad y para explicar por qué no se trasladan a la viva, no como propuestas ordenadas.

### 2.1 Anexo de la base 10/300 — excluir 12:00–14:00 (no prioridad de la viva)

**Cambio exacto:** `risk.entry_exclusion_start="12:00"` y `risk.entry_exclusion_end="14:00"`, manteniendo el resto de la manual `10/300` sin cambios.

**Supuestos:**

- La exclusión se aplica a la **hora de entrada**; no cambia stops, TP, sizing, salidas ni fill.
- La comparación es contra la misma base `10/300` y la misma muestra W1–W6.
- El coste relevante es 2×; el 1× se conserva como referencia.
- No se extrapola a la config viva `8/300` ni se asume que el efecto sea estable fuera de W1–W6.

**Evidencia:** la fila 2× está en §1.1 y la 1× en §1.2. El bootstrap 2× está en §9.3 y la referencia 1× en §9.4; ambos IC contienen cero.

**Fuente:** `_delta_x2_excl_1200_1400_rerun.json`, `_delta_dump_excl_1200_1400.json`, `_delta_x2_manual_base.json` y `bootstrap_delta_candidates_20261126.json`; hashes en §7. El detalle de integridad está en `x2_dumps_integrity_20261126.json`, también en §7.

**Estado:** **anexo de la base 10/300; no es mejora de la viva; no adoptar.** La magnitud es la mayor de las dos exclusiones en esa base, pero el intervalo incluye cero, el resultado es in-sample y el signo cambia en la viva. No se prioriza.

### 2.2 Anexo de la base 10/300 — excluir 11:30–12:30 (no prioridad de la viva)

**Cambio exacto:** `risk.entry_exclusion_start="11:30"` y `risk.entry_exclusion_end="12:30"`, manteniendo el resto de la manual `10/300` sin cambios.

**Supuestos:** los mismos que en el puesto 1, aplicados a esta ventana.

**Evidencia:** la fila 2× está en §1.1 y la 1× en §1.2. El bootstrap 2× está en §9.3 y la referencia 1× en §9.4; ambos IC contienen cero.

**Fuente:** `_delta_x2_excl_1130_1230_rerun.json`, `_delta_dump_excl_1130_1230.json`, `_delta_x2_manual_base.json` y `bootstrap_delta_candidates_20261126.json`; hashes en §7.

**Estado:** **anexo de la base 10/300; no es mejora de la viva; no adoptar.** Es la mejor por DD y por PF a 1× en esa base, pero su Δ neto es inferior al de 12:00–14:00 y no se transfiere a la viva. No se prioriza.

### 2.3 Decisión de priorización

- **Para la viva:** no se prioriza ninguna exclusión horaria. `excl_1200_live` tiene signo negativo y `excl_1130_live` no pasa ruido; la primera validación sigue siendo `retr30`, sin adopción.
- **Archivo 10/300:** si se quisiera investigar esa base, las dos ventanas se solapan en 12:00–12:30, no hay corrida conjunta y no se pueden sumar sus deltas. Queda como evidencia histórica, no como propuesta para el 8765.
- **No se aplica ninguna:** la evidencia es in-sample y no supera la puerta de significación; además, el bootstrap trade-level no tiene cobertura nominal en estas muestras.

---

## 3. Qué demuestra la evidencia y qué no

### 3.1 Demostrado dentro de W1–W6

- En la misma simulación, misma base `10/300`, mismo dataset y misma muestra W1–W6, las dos exclusiones producen exactamente las filas de §1.
- A 2×, ambas aumentan el neto y el PF y reducen el DD frente a la manual.
- El coste 2× reduce el neto de las tres filas y empeora su DD; las cifras de 1× no son el resultado ejecutable a 2×.
- Ambas ventanas tienen operaciones en todas las ventanas de la muestra; sus W5 y W6 siguen siendo negativas en 2× (véase §5).

### 3.2 No demostrado

- Que el efecto persista fuera de W1–W6 o en una cuenta real.
- Que la exclusión sea la causa de la mejora y no una selección posterior de un bloque malo.
- Que el resultado se traslade a la config viva `8/300`, que no es la base de estas filas.
- Que el PF o el DD se mantengan con otro fill, otro sizing o otro régimen de costes.
- Que exista significación estadística: los p y los IC95 % están en §9.3; contienen cero.
- Que la muestra tenga potencia para detectar el efecto observado: los MDE80/90 y los Δ están en §9.2–§9.3. El detalle reproducible está en §9.

### 3.3 Hipótesis de la base 10/300 (archivadas; no prioridad de la viva)

Las dos hipótesis son alternativas solapadas, no aditivas, y pertenecen a la base histórica 10/300. **No se validan ahora ni se trasladan a la viva.**

- `VAL-EXCL-1200`: la exclusión 12:00–14:00 mantiene Δ neto positivo a 2× en datos posteriores a W1–W6, **en la base 10/300**.
- `VAL-EXCL-1130`: la exclusión 11:30–12:30 mantiene Δ neto positivo a 2× en datos posteriores a W1–W6, **en la base 10/300**.

**Diseño mínimo, pre-registrado y no ejecutado:**

- **Datos:** forward nuevo desde 2026-12-01, sin reutilizar W1–W6 y **sin abrir H1** (`2026-07-01 → 2026-10-30`).
- **Brazos:** base manual `10/300` y una exclusión por corrida; no las dos a la vez.
- **Coste principal:** 2× (detalle en §1.3); 1× solo como referencia.
- **Fill:** `next_open`; capital del protocolo; riesgo 1 %.
- **Métrica primaria:** Δ neto a 2× contra la base.
- **Puertas:** Δ neto > 0; PF > el de la manual; DD ≤ 2.000 (umbral); p < α (α en §9.1) tras corregir por dos pruebas. Si falla una, no se promueve.
- **Prohibiciones:** no H1, no cambios en el 8765, no DB, no configuración viva.
- **Estado:** `NO EJECUTADO`; no hay resultados forward en este informe. **No es la validación recomendada para el 8765:** el ranking vigente está en §2.0.

### 3.4 Única validación prioritaria: `retr30`

La primera validación de la viva es config `strategy.or_retracement_pct` 0,382 → 0,30, sin otros cambios. **No se adopta ni se toca el 8765.** El diseño, la magnitud, el OOS, el DD y el N80 están en `VALORACION_MANUAL_8765_20261127.md` §5–§6; no se repiten aquí para no crear una segunda fuente de cifras.

**Regla:** esta prioridad se apoya en OOS positivo y DD<2.000 (umbral), no en los p trade-level. Los p centrados de `min_stop` y `excl_1130` L10 y los IC L=5 de 43–48 operaciones no se usan para promoverla ni para ordenar las alternativas.

---

## 4. Descartes razonados

### 4.1 No sumar las dos exclusiones

Las ventanas **12:00–14:00** y **11:30–12:30** se solapan en **12:00–12:30**. No existe una corrida conjunta y sus Δ no son aditivos: sumar las dos filas de §1.1 supondría contar dos veces el mismo tramo. Se descarta esa suma como mejora.

### 4.2 No usar el 1× como si fuera el resultado a 2×

El coste 2× reduce el neto y empeora el DD de los dos brazos; las diferencias están en §1.3. Presentar las filas 1× de §1.2 como rentabilidad esperada a 2× es incorrecto; este anexo usa las filas 2×. El ranking vigente de la viva se rige por §2.0.

### 4.3 No convertir 12:00–12:30 en una regla

El tramo de 30 minutos tiene **todas sus operaciones perdedoras**, **−2.007,26 USD** y 0 % de acierto. Es el bloque que ambas exclusiones recortan, no una regla independiente. Se descarta como propuesta; solo sirve para explicar de dónde viene la mejora y por qué el resultado es frágil.

**Fuente:** `franjas_intradia_20261125.json`; hash en §7.

### 4.4 No adoptar `min_stop_or_ratio=0,25` pese a su mayor neto bruto

Es la palanca con mayor Δ neto de la familia: **3.630,20** a 2×, Δ **+2.193,32**, PF 1,86 y DD 1.706,58; a 1×, 3.809,60 y Δ +1.786,66. Pero:

- deja **W5 sin operaciones**;
- el p 2× está en §9.8 y el 1× es **0,3324**;
- cambia selección y sizing a la vez;
- no está medida sobre la config viva `8/300`.

No entra en el ranking vigente de la viva porque no es una ventana horaria y no está medida sobre ella; se descarta como adopción y queda solo como hipótesis de otra familia. **Fuente:** `bootstrap_delta_candidates_20261126.json` y `_delta_x2_stop_or_025.json`; hashes en §7.

### 4.5 No ampliar a 11:30–13:30

La ventana de dos horas y media tiene **36 ops**, **2.975,14** de neto a 2× (Δ +1.538,26) y **3.203,82** a 1×, pero **W5 queda sin operaciones** y su LOO es **−316,26** a 1× (**−39,52** a 2×). Es más ancha, tiene menos operaciones y no mejora el neto de 12:00–14:00. Se descarta.

**Fuente:** `tabla_9_9_1_audit_20261126.json`; hash en §7.

---

## 5. Riesgos y comprobaciones antes de aplicar nada

| Riesgo | Evidencia | Consecuencia |
|---|---|---|
| Selección in-sample | Las ventanas se eligen después de ver W1–W6; p e IC en §9.3 | No hay prueba de edge; este anexo es de magnitud, no de significación |
| Muestra pequeña | Ops en §1.1; una sola realización | Unas pocas operaciones pueden cambiar el signo |
| W5/W6 negativas | 12:00–14:00: W5 −1.004,10, W6 −128,50; 11:30–12:30: W5 −573,68, W6 −410,78 (2×) | La mejora no es uniforme; el resultado sigue concentrado en otras ventanas |
| Bloque de stops | §4.3 | La exclusión recorta un tramo elegido después de observarlo; riesgo de sobreajuste |
| Coste | §1.3 | El 1× no es el caso ejecutable |
| DD | Base 2× supera el umbral; brazos de §1.1 | Los brazos cumplen en la muestra, pero no hay garantía forward |
| Base distinta de la viva | La base es 10/300; la comparación viva vs original está en §1.5 | No se extrapola el efecto a la config viva |
| Sin forward/OOS | H1 no se abre; no hay resultados posteriores a 2026-06-30 | No puede presentarse como mejora confirmada |
| Bootstrap sin cobertura nominal | §9.8.6 | Los p/IC trade-level de 43–48 operaciones, incluido L=5, no son evidencia robusta; no se usan para promover |

**Antes de aplicar cualquier cambio en la viva:**

1. **No aplicar ninguna exclusión horaria.** Para la viva, `excl_1200_live` es negativa y `excl_1130_live` no pasa ruido; ambas quedan como archivo de la base 10/300.
2. **Si se valida una sola cosa, validar `retr30`** con el diseño de `VALORACION_MANUAL_8765_20261127.md` §6: forward pre-registrado, `next_open`, 1×/2×, DD<2.000 (umbral) y p<α. No es una adopción.
3. **No usar** los p centrados de `min_stop` y `excl_1130` L10 ni los IC L=5 de 43–48 operaciones como puerta: la validación sintética muestra que no tienen cobertura nominal en estas muestras.
4. **Mantener paper** y no tocar el 8765, su DB ni su configuración; H1 no se abre. Cualquier despliegue es decisión manual del usuario.

---

## 6. No intervención

- **8765:** no se reinicia, no se reconfigura, no se escribe en su DB y no se modifica `profiles/live_8765/config.json` (hash en §9.7).
- **H1:** no se lee, no se ejecuta y no se usa para elegir nada.
- **Backtests:** este informe no ejecuta ninguno; solo lee artefactos existentes.
- **Commit:** no se crea ninguno.
- **Despliegue:** no se propone automático; cualquier aplicación requiere decisión manual del usuario.

---

## 7. Registro de fuentes y hashes

Los **19 hashes únicos de §7.1–§7.2** del cierre canónico siguen validando; no se reenumera aquí. Las fuentes adicionales usadas en este informe se recalcularon y son:

| Uso | Fichero | SHA-256 |
|---|---|---|
| Base 1× | `reports/autoloop/_delta_dump_manual_base.json` | `52a70dbc1b83a94c29e52c805b6ff7260f649e838138f07b8bdb3dd97438ab63` |
| Exclusión 12–14 1× | `reports/autoloop/_delta_dump_excl_1200_1400.json` | `615a7ca296aac211e5fe45174582c0f26bb75fa7a8c0ae69f56546d407fd7389` |
| Exclusión 11:30–12:30 1× | `reports/autoloop/_delta_dump_excl_1130_1230.json` | `b2c22a57f61a17bfb24ad0987695bc4d9568bab7b092d45c1896a34ffb4e5ff9` |
| Base 2× | `reports/autoloop/_delta_x2_manual_base.json` | `aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171` |
| Exclusión 12–14 2× | `reports/autoloop/_delta_x2_excl_1200_1400_rerun.json` | `98275f5753f6a7b364d98814413638092fbcc1f4c505dbef478379223249750b` |
| Exclusión 11:30–12:30 2× | `reports/autoloop/_delta_x2_excl_1130_1230_rerun.json` | `5c48d53a5f682a8df4217f77e072a223d5c3aceecb506fea63b6f4646d695581` |
| Integridad x2 | `reports/autoloop/x2_dumps_integrity_20261126.json` | `433969b7b3765822397b0cdfc02fb98db733aef60006a5b5b837303fbe1872e7` |
| Sidecar | `reports/autoloop/x2_dumps_integrity_20261126.json.sha256` | `230e382d494ed81d7f94e9c82fff79bcb7f8e044d077f5d3b836da6733ddc07b` |
| Calendario | `reports/autoloop/_delta_calendar.json` | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| Dataset | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Config manual | `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| Bootstrap x1/x2 | `reports/autoloop/bootstrap_delta_candidates_20261126.json` | `c1e17b9d6205d6375fe68b776f71f91acd65b6a216c4c4ba5c7f6e323df506a0` |
| Auditoría 9.9.1 | `reports/autoloop/tabla_9_9_1_audit_20261126.json` | `662ac0964c870a26f4ff3d804c025ccc41806d182e1bb029ac8f415ab2c2d48f` |
| Franjas 30 min | `reports/autoloop/franjas_intradia_20261125.json` | `072de4f7f447c071c465165a63c955d98eb0ecbfe8aa60e58af7f99ac2dd79ec` |
| Dump `min_stop 0,25` 1× | `reports/autoloop/_delta_dump_stop_or_025.json` | `3ea7be9ade7f8d097cded99ead6d0391666783203ff6a21769916551209de21a` |
| Dump `min_stop 0,25` 2× | `reports/autoloop/_delta_x2_stop_or_025.json` | `f4b272ec7d8d0660e1bb2bd9dad3673c73224a256cebeec611d4294c11c24e91` |
| Comparación viva vs original | `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |

**Regla de trazabilidad:** toda cifra de P&L, PF, DD, p o IC de este informe es una fila de esos artefactos, una resta directa de dos filas o un p/IC del bootstrap indicado. Los umbrales de validación (PF, DD y α de §3.3) son puertas de protocolo, no resultados. No hay cifras de resultados sin fuente.

---

## 8. Cuadre aritmético del informe

Los totales y deltas de §1.1–§1.3 se recalcularon contra los `aggregate` de los seis dumps; las restas ya están en esas tablas y no se repiten aquí. No se suman los deltas de las dos exclusiones: se solapan y no existe corrida conjunta.

---

## 9. MDE, sensibilidad de bloque y denominadores

**Objetivo.** Cuantificar si W1–W6 tiene potencia para separar los Δ observados de cero y cómo cambian la inferencia con el bloque y el denominador. Es un anexo estadístico, no una validación nueva: no reejecuta backtests, no abre H1 y no toca el 8765.

### 9.1 Método reproducible

- **Serie:** Δ neto por sesión = P&L variante − P&L base, sobre las **362 sesiones** de W1–W6 (2025-01-10 a 2026-06-30). Los ceros se conservan. La suma de la serie debe cuadrar con `aggregate.net` de la variante menos la base.
- **MDE total:** `MDE = (z_{1−α/2} + z_{power}) × SE_total`; α = 0,05 bilateral; potencia 80 % y 90 %. Se expresa en **USD de Δ neto total para una muestra del mismo tamaño**, no por operación. No es un intervalo de predicción.
- **SE total paramétrico:** `sd_sesión × sqrt(n_sesiones)`.
- **Bootstrap:** bloques móviles circulares `exact_n`, 10.000 réplicas, semilla `20250102`, bloques **5/9/20**. El bloque 20 es `ceil(sqrt(n))`; 5 y 9 son sensibilidad. El bloque 20 sobre `nonzero_delta` es diagnóstico, no una base de decisión: ocupa casi toda la muestra.
- **Denominadores:** `all` = muestra completa, incluidas las sesiones con Δ = 0; `active` = sesiones con al menos una operación en base o variante; `nonzero_delta` = sesiones con Δ ≠ 0.
- **Script:** `reports/autoloop/mde_block_sensitivity_20261126.py`.
- **Comando:** `PYTHONIOENCODING=utf-8 python reports/autoloop/mde_block_sensitivity_20261126.py`.
- **Salida:** `reports/autoloop/mde_block_sensitivity_20261126.json` y su sidecar `.sha256`.
- **Comprobaciones:** el script falla si el calendario no cubre la muestra completa, si alguna sesión cae fuera de W1–W6, si el Δ no cuadra con `aggregate` o si los p del bloque 20 no replican los publicados en §9.3–§9.4. Dos ejecuciones consecutivas producen el mismo SHA-256; `generated_at` es fijo (`2026-11-26`) para que la salida sea determinista.

### 9.2 MDE paramétrico por denominador (2×)

Δ observado por brazo: el de §1.1; es constante entre denominadores y no se repite en cada fila.

| Brazo 2× | Denominador | SD sesión | MDE80 total | MDE90 total |
|---|---|---:|---:|---:|
| 12:00–14:00 | all | 77,61 | 4.137,01 | 4.786,64 |
| 12:00–14:00 | active | 173,63 | 4.127,57 | 4.775,72 |
| 12:00–14:00 | nonzero_delta | 287,42 | 4.105,89 | 4.750,63 |
| 11:30–12:30 | all | 87,18 | 4.647,24 | 5.376,99 |
| 11:30–12:30 | active | 195,62 | 4.650,42 | 5.380,67 |
| 11:30–12:30 | nonzero_delta | 332,54 | 4.658,16 | 5.389,63 |

**Lectura.** El cambio de denominador no rescata la potencia: el MDE paramétrico supera el Δ observado en todos los casos (tabla §9.2). La razón es que la SD por sesión y el número de eventos se compensan: quitar los ceros reduce n pero aumenta la SD. El denominador `all` es el pre-especificado; `active` y `nonzero_delta` son robustez, no una elección posterior.

### 9.3 Sensibilidad de bloque (2×, muestra completa)

| Brazo 2× | Bloque | p bilateral | IC95 % | MDE80 total | MDE90 total |
|---|---:|---:|---|---:|---:|
| 12:00–14:00 | 5 | 0,2534 | [−1.401,18; +4.613,98] | 4.293,86 | 4.968,12 |
| 12:00–14:00 | 9 | 0,2596 | [−1.397,35; +4.610,26] | 4.295,73 | 4.970,28 |
| 12:00–14:00 | 20 | **0,2080** | **[−993,33; +4.460,26]** | **3.866,68** | **4.473,86** |
| 11:30–12:30 | 5 | 0,3262 | [−1.638,19; +4.674,19] | 4.532,87 | 5.244,66 |
| 11:30–12:30 | 9 | 0,3444 | [−1.808,29; +4.716,44] | 4.648,17 | 5.378,07 |
| 11:30–12:30 | 20 | **0,3364** | **[−1.810,29; +4.755,86]** | **4.685,50** | **5.421,26** |

**Lectura.** El bloque 20 reduce el MDE de 12:00–14:00 respecto a 5/9, pero no el de 11:30–12:30; no hay una dirección estable que favorezca un bloque concreto. Ningún bloque produce p < α ni un IC que excluya cero, y todos los MDE80 superan el Δ observado. La conclusión no depende de elegir 5, 9 o 20.

### 9.4 Comparación de denominadores (2×, bloque 20)

La fila `all` de cada brazo es la de bloque 20 en §9.3; no se repite. Aquí solo se comparan los denominadores alternativos.

| Brazo 2× | Denominador | p bilateral | IC95 % | MDE80 total | MDE90 total |
|---|---|---:|---|---:|---:|
| 12:00–14:00 | active | 0,2456 | [−1.149,97; +4.559,50] | 4.120,36 | 4.767,38 |
| 12:00–14:00 | nonzero_delta | 0,0750 | [−269,44; +3.768,44] | 2.873,97 | 3.325,27 |
| 11:30–12:30 | active | 0,3462 | [−1.605,04; +4.715,48] | 4.570,48 | 5.288,18 |
| 11:30–12:30 | nonzero_delta | 0,1330 | [−413,48; +3.523,28] | 2.873,69 | 3.324,94 |

**Lectura.** `active` empeora el p respecto a `all`; `nonzero_delta` lo mejora, pero **ninguno cruza α** y los IC siguen conteniendo cero. El MDE bootstrap de `nonzero_delta` parece menor, pero con pocas sesiones el bloque 20 ocupa casi toda la muestra y no es una base válida para decidir; el MDE paramétrico de ese denominador sigue por encima del Δ y figura en §9.2. Elegir `nonzero_delta` después de ver que su p es menor sería selección de denominador; el denominador primario sigue siendo `all`.

**1× de referencia.** El JSON contiene el cálculo completo. Con `all` y bloque 20: 12:00–14:00 p 0,2794, IC [−1.275,88; +4.157,26], MDE80/MDE90 paramétricos 4.103,76/4.748,17; 11:30–12:30 p 0,4142, IC [−2.032,79; +4.463,96], MDE80/MDE90 4.609,98/5.333,88. El patrón es el mismo: ningún brazo 1× alcanza significación y los MDE superan sus Δ.

### 9.5 Lectura y decisión

- **Los Δ observados no alcanzan el MDE80/90 de §9.2–§9.4 con ningún denominador ni bloque.** La muestra no tiene potencia para confirmar un efecto del tamaño observado con la volatilidad observada.
- **No es evidencia de “no efecto”.** Los IC incluyen cero y también valores positivos grandes; lo que falta es precisión, no una prueba de que la mejora sea nula.
- **Ningún denominador ni bloque convierte el resultado en significativo.** El mejor p es el de `nonzero_delta`, pero es un denominador post hoc, con un bloque 20 no interpretable; no se adopta.
- **Decisión:** no promover ninguna exclusión, no tocar el 8765 y no abrir H1. El siguiente paso estadístico es dimensionar el forward con este MDE, no seguir buscando ventanas en W1–W6.

### 9.6 Salida canónica y reproducibilidad

La salida canónica es `reports/autoloop/mde_block_sensitivity_20261126.json`; su SHA-256 es `b1e0f2a43534f892df4fef9135ddde6dea227e197a9241c52a67e64112d027ad` y su sidecar `reports/autoloop/mde_block_sensitivity_20261126.json.sha256` lo fija. El hash del script y de las entradas no se duplica aquí: están en `script.sha256` e `inputs` del JSON; §7 ya fija las entradas.

Verificación ejecutada: dos corridas consecutivas, partiendo de borrar JSON y sidecar, dieron el mismo SHA-256 que la salida canónica y `cmp` byte a byte; el script solo lee W1–W6, declara `holdout_used=false`, `live_8765_touched=false` y `backtests_executed=false`.

**Hash del propio informe (sidecar externo).** Un fichero no puede contener su SHA-256 final sin cambiar ese mismo hash. Por eso el hash del informe se publica únicamente en `reports/autoloop/MEJORAS_EXCLUSIONES_X2_2026-11-26.md.sha256`, generado después de la última edición, y se valida con `cd reports/autoloop && sha256sum -c MEJORAS_EXCLUSIONES_X2_2026-11-26.md.sha256`. El cuerpo no repite ese valor.

### 9.7 Evidencia git de invariantes

Ejecutado desde la raíz del repo, con el HEAD `58beff959b057dc30fb0784bc75861f8f372bdb5`:

```text
$ git status --porcelain --ignored -- data/config.json data/bars.csv profiles/live_8765/config.json
 M profiles/live_8765/config.json
!! data/config.json
```

`data/bars.csv` no aparece: está limpio. `data/config.json` está ignorado por `.gitignore:13`; no existe en HEAD (`git show HEAD:data/config.json` falla), así que su referencia es el hash registrado antes de este trabajo, no un blob de HEAD.

| Ruta | Estado git | Hash o fuente | Veredicto |
|---|---|---|---|
| `data/config.json` | Ignorado, no está en HEAD | §7 | Intacto; coincide con el baseline |
| `data/bars.csv` | Limpio (`git status` vacío) | §7 | Intacto; el blob HEAD difiere solo por CRLF (normalizado: `a495884f31d858c7a14e4187101c00d7dfe5ccb7cba1524dca5645ab67456a96`) |
| `profiles/live_8765/config.json` | `M` preexistente | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Intacto por este trabajo; baseline conservado |

Evidencia adicional:

```text
$ git diff --stat -- data/config.json data/bars.csv profiles/live_8765/config.json
 profiles/live_8765/config.json | 182 ++++++++++++++++++++---------------------
 1 file changed, 91 insertions(+), 91 deletions(-)

$ git diff --ignore-space-at-eol --stat -- data/config.json data/bars.csv profiles/live_8765/config.json
 profiles/live_8765/config.json | 10 +++++-----
 1 file changed, 5 insertions(+), 5 deletions(-)

$ git diff --quiet -- data/bars.csv; echo $?
0
```

El `M` del perfil no es una escritura de este trabajo: su mtime es **2026-11-25 18:37:37 −0600**, anterior a la edición de este anexo (2026-11-26), y su hash coincide con el de la tabla (baseline conservado). El diff semántico contra HEAD son cinco ajustes de la config viva —`entry_reference=or_retracement`, `entry_trigger=touch`, `tp_rr=2.0`, `max_contracts=8`, `fill_model=signal_price`—; son el estado de referencia de la config viva, no una modificación introducida aquí. **No se revierte el perfil:** hacerlo cambiaría el 8765 y violaría la condición de no tocarlo. `data/bars.csv` tiene `git diff --quiet` con salida 0 y su contenido normalizado es idéntico al blob HEAD; `data/config.json` conserva su baseline.

El script no escribe ninguna de esas tres rutas: solo abre el calendario y los seis dumps listados en `inputs` del JSON de §9.6. Además, el AST solo importa `__future__`, `hashlib`, `json`, `math`, `random`, `statistics` y `pathlib`; no hay llamadas a `run_windows`, `engine`, `place_order` ni a ningún motor de backtest. El JSON declara `holdout_used=false`, `live_8765_touched=false` y `backtests_executed=false`; el calendario cubre la muestra completa, de 2025-01-10 a 2026-06-30, y todas las operaciones de los dumps caen dentro de W1–W6. No hay fechas ni datos de H1.

### 9.8 Bootstrap trade-level y estacionario

**Qué se compara.** El estimando de esta sección es el **neto total del brazo**, cuyo denominador es el número de operaciones del brazo (netos y ops de las exclusiones en §1.1; el de `min_stop` en §4.4). No es el delta pareado de §9: el delta brazo-base solo tiene sesiones con Δ ≠ 0, así que usar el número de operaciones del brazo para el delta sería un denominador incorrecto. El delta por sesión se conserva aparte como referencia, no como comparación directa de p.

**Denominadores (leídos de los dumps, no inferidos del neto):**

| Brazo | `n_operations` | `n_active_sessions` | Ops de base fuera del brazo | Sesiones Δ≠0 2× | Sesiones Δ≠0 1× | Sesiones comunes con PnL distinto |
|---|---:|---:|---:|---:|---:|---:|
| `min_stop 0,25` | 43 | 43 | 29 | 29 | 29 | 0 |
| `excl_1200_1400` | 46 | 46 | 26 | 26 | 26 | 0 |
| `excl_1130_1230` | 48 | 48 | 24 | 25 | 26 | 1 (2×) / 2 (1×) |

`n_active_sessions` son los días con al menos una operación, no los días con neto distinto de cero. En esta muestra hay una operación por sesión, así que coincide con `n_operations`; el script ya no usa esa coincidencia como supuesto. Los **26/25/29** de la tabla son sesiones con Δ ≠ 0 en el orden `excl_1200`/`excl_1130`/`min_stop` a 2×; a 1× son **26/26/29**. No son operaciones del brazo. En `excl_1130_1230` hay **24 operaciones excluidas** y, además, 1/2 sesiones comunes cuyo PnL cambia: por eso hay 25/26 sesiones con Δ ≠ 0. Etiquetar 25 como “operaciones eliminadas” sería incorrecto.

**Métodos:**

- `trade_iid`: remuestreo iid de las operaciones del brazo (`n_operations`); estadístico = neto total.
- `stationary`: bootstrap estacionario de Politis-Romano circular sobre la secuencia temporal de operaciones, con longitud media de bloque 3/5/10; **5 es el primario**.
- `session_net_all`: bootstrap de bloques circular `exact_n` sobre la muestra completa del neto del brazo (días sin operación = 0), bloque 20.
- `session_net_active`: el mismo bootstrap sobre los días con al menos una operación (`n_active_sessions`), **bloque 9**; la muestra completa se mantiene en **bloque 20**.
- Mismo bootstrap, semilla y α que §9.1; `MDE80/90 = (z_α + z_power) × SE_total`, en USD de neto total.
- **p/IC primarios:** percentiles dos colas, igual que `validate_delta`; no son exactos. El JSON añade `p_two_sided_centered` y `ci95_centered` como diagnóstico de centrado (bootstrap básico centrado en el punto observado), sin sustituir las columnas publicadas.

**9.8.1 p e IC95 % a 2× (activas con bloque 9; muestra completa con bloque 20)**

| Brazo 2× | IID p | IC95 IID | Estac. L5 p | IC95 L5 | Ses. completa p | IC95 completa | Ses. activas b9 p | IC95 activas b9 |
|---|---:|---|---:|---|---:|---|---:|---|
| `min_stop 0,25` | 0,0784 | [−339,47; +7.830,28] | 0,0640 | [−200,41; +7.197,38] | 0,1036 | [−696,02; +8.102,49] | = IID p | [−451,68; +7.037,28] |
| `excl_1200_1400` | 0,1850 | [−1.458,45; +8.020,62] | 0,1706 | [−1.409,38; +7.740,36] | 0,1870 | [−1.429,88; +7.848,49] | 0,2048 | [−1.829,10; +7.996,65] |
| `excl_1130_1230` | 0,1884 | [−1.367,90; +7.535,22] | 0,1034 | [−593,71; +6.562,89] | 0,1654 | [−1.163,82; +7.223,01] | 0,1186 | [−790,75; +6.508,56] |

**9.8.2 MDE80/MDE90 del neto total (USD) a 2×**

| Brazo 2× | IID MDE80/90 | Estac. L5 MDE80/90 | Ses. completa MDE80/90 | Ses. activas b9 MDE80/90 |
|---|---:|---:|---:|---:|
| `min_stop 0,25` | 5.845,85 / 6.763,82 | 5.313,88 / 6.148,32 | 6.345,37 / 7.341,78 | 5.386,87 / 6.232,77 |
| `excl_1200_1400` | 6.787,39 / 7.853,21 | 6.577,75 / 7.610,65 | 6.686,11 / 7.736,03 | 7.005,60 / 8.105,68 |
| `excl_1130_1230` | 6.386,57 / 7.389,44 | 5.183,59 / 5.997,57 | 6.010,50 / 6.954,32 | 5.244,08 / 6.067,55 |

**9.8.3 Sensibilidad del estacionario a 2× (L5 no se repite: es la fila primaria de §9.8.1)**

| Brazo 2× | L3 p / IC95 | L10 p / IC95 |
|---|---|---|
| `min_stop 0,25` | 0,0774 / [−406,02; +7.462,13] | **0,0450 / [+74,11; +6.820,80]** |
| `excl_1200_1400` | 0,2028 / [−1.725,39; +8.002,01] | 0,1090 / [−740,59; +6.990,47] |
| `excl_1130_1230` | 0,1430 / [−1.015,46; +6.946,53] | 0,0512 / [−18,68; +5.948,86] |

**Lectura.** El denominador trade-level **no reduce materialmente la incertidumbre** frente al bootstrap por sesiones del mismo neto: con el p percentil primario, iid, L5, sesiones completas y sesiones activas con bloque 9 quedan por encima de α en los tres brazos (activas: las de §9.8.1). El estacionario L=10 cruza cero en `min_stop` y casi en `excl_1130` (valores en §9.8.3), pero **L=10 es un bloque muy largo para el número de operaciones de estos brazos** (una fracción muy alta de la muestra), L=3 y L=5 no lo hacen con ese p, y hay tres brazos, dos regímenes y tres longitudes: es una sensibilidad, no una prueba que autorice adopción. El MDE80 de L=10 (4.808,69 / 4.281,90) sigue por encima del neto del brazo (§1.1/§4.4); el p nominal bajo refleja que la potencia al efecto observado es inferior al 80 %, no una confirmación.

**Comprobación de centrado.** La media de las réplicas bootstrap difiere del neto observado menos del 1 % en todos los métodos; no hay un desplazamiento material. Aun así, el p/IC percentil no es un p/IC básico: al centrar en el punto observado, `min_stop` L5 y las activas b9 bajan por debajo de α a 2×, mientras que las dos exclusiones siguen por encima en L5 y activas. En L10, `excl_1130` pasa de “casi cruzar” a cruzar con el IC centrado, pero L10 sigue siendo un bloque muy largo y una sensibilidad. No se promueve ninguno de esos resultados: el p percentil es el primario publicado en §9.8.1, `min_stop` no es una de las dos hipótesis de exclusión y no hay corrección por las 32 variantes; el diagnóstico centrado queda en el JSON, no en las tablas de decisión.

**Delta de referencia (no comparable directamente).** El bootstrap por sesión del delta brazo-base, bloque 20, solo aporta una fila nueva: `min_stop`, p 0,2388 e IC [−1.561,53; +5.690,59]. Para las dos exclusiones, los p/IC del delta son los de §9.3, bloque 20; no se repiten. El denominador de delta son las sesiones con Δ ≠ 0, no las operaciones del brazo. No se mezclan esos p con los del neto: el delta tiene otro estimando y otro denominador.

**1×.** Con el p percentil primario el patrón es el mismo: IID/L5/sesiones quedan por encima de α; en activas con bloque 9 los p son 0,0644 / 0,1648 / 0,0848 y tampoco cruzan. L10 cruza en `min_stop` (0,0354) y `excl_1130` (0,0326), pero no en `excl_1200` (0,0776). El diagnóstico centrado/básico también baja `min_stop` L5 y activas b9 por debajo de α, pero 1× es referencia, no el régimen primario; `excl_1130` activas queda cerca pero por encima. Los valores completos, incluidos MDE80/90 y los campos centrados, están en el JSON.

**9.8.4 Reproducibilidad y hashes**

- Script: `reports/autoloop/trade_level_stationary_20261126.py`.
- Comando: `PYTHONIOENCODING=utf-8 python reports/autoloop/trade_level_stationary_20261126.py`.
- Salida: `reports/autoloop/trade_level_stationary_20261126.json` y sidecar `.sha256`.
- Dos ejecuciones consecutivas, partiendo de borrar JSON y sidecar, dieron el mismo SHA-256 que la fila de salida y `cmp` byte a byte; el sidecar valida.

| Uso | Fichero | SHA-256 |
|---|---|---|
| Script trade/estacionario | `reports/autoloop/trade_level_stationary_20261126.py` | `b3c29f04f044d14dade809c0b02dee38612d6f75151c0f68d2efcafb80528b9e` |
| Salida JSON | `reports/autoloop/trade_level_stationary_20261126.json` | `c4a6b85c4551de6d9e51871d6f4991b2efcd4e537b5eba4f38e383efc833f675` |

Los dumps de `min_stop` y el calendario son los ya fijados en §7; no se repiten. El script solo importa la librería estándar, no llama a ningún motor y declara `holdout_used=false`, `live_8765_touched=false`, `backtests_executed=false`; el calendario termina en 2026-06-30 y no entra en H1.

**9.8.5 Valoración consolidada manual 8765 vs original (con hashes de fuentes en el JSON):** la tabla por configuración, el p/IC percentil y centrado, el MDE, el veredicto por contraste y el ranking de mejoras están en `reports/autoloop/VALORACION_MANUAL_8765_20261127.md`; su salida machine-readable y sus hashes están en `reports/autoloop/valoracion_manual_8765_20261127.json`. No sustituye la manual 10/300 de §9.8 por la viva 8/300; la brecha está declarada en el documento.

**9.8.6 Validación sintética del bootstrap (con hashes de fuentes en el JSON):** la cobertura y la potencia del bootstrap iid y del estacionario se validaron con series iid, AR(1) y bloques en `reports/autoloop/BOOTSTRAP_SYNTHETIC_COVERAGE_POWER_20261127.md`. Resultado: el iid es correcto bajo iid, pero no bajo dependencia; el estacionario mejora la cobertura y **no alcanza la cobertura nominal bajo dependencia fuerte**, y a 43–48 operaciones el L=5 ya subcubre bajo iid. Los p/IC de §9.8 se leen como aproximados, no como cobertura nominal garantizada; la conclusión de no promover no cambia.

---
