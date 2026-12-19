# Decisión — manual 8765 vs original: paper o rollback

> **Nota de hash histórico.** El SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` identifica el snapshot histórico de `data/config.json` (10/300/210/24, TP 3, `or_mid`/`close`, `next_open`); en los análisis anteriores al cambio de perfil también fue el hash de la copia entonces viva. No es el hash del perfil vivo actual: `profiles/live_8765/config.json` es `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (8/300/210/24, TP 2, `or_retracement`/`touch`, `signal_price`). Se conservan las cifras y los hashes citados; este documento no se reescribe ni se re-sella.

**Fecha:** 2026-11-28  
**Objeto:** configuración manual 8765 (`8/300/210/24`, TP 2, `or_retracement` 0,382) frente a la original establecida (`5/200/150/12`, TP 3, `or_mid/close`).  
**Entrada cualitativa:** valoración **4/10** aportada por el usuario. No se re-puntúa ni se usa como gate numérico.  
**Naturaleza:** decisión documental, read-only. **No** se modificó el 8765, su config, su DB, `data/config.json` ni H1; **no** se ejecutó forward, replay, backtest ni paper.

---

## 0. Decisión

**NO continuar la configuración manual 8765. Volver a la original establecida, en `paper`, no en LIVE.**

No es una promoción de la original ni una declaración de que sea rentable. Es un **rollback al baseline de menor riesgo** después de que la manual fallara los dos gates:

1. **Gate de ruido:** la ventaja de +820,18 USD no se distingue de cero (`p=0,7288`; IC95 % `[−3.695,94; +5.247,44]`; N80 27.071,7 sesiones).
2. **Gate de DD:** la manual tiene **2.054,46 USD** de DD a 1× y **2.284,92 USD** a 2×, ambos por encima de 2.000.

La original **tampoco pasa todos los gates**: pasa DD 1× (`1.967,82`) pero falla DD 2× (`2.064,14`, +64,14 sobre el límite). Por eso el rollback es **paper y sin promoción**; no se presenta como configuración validada.

**No se ejecuta el cambio en este acto.** La decisión queda documentada; aplicarla requiere autorización explícita y un cambio de configuración fuera de este encargo.

---

## 1. Gates aplicados

| Gate | Regla | Fuente |
|---|---|---|
| Ruido | `p bilateral < 0,05` y/o alcanzar el N80; un IC95 % que incluye cero no confirma | `INFORME_FINAL...` §5.1, §7; `power_forward_3brazos_20261126.json` |
| Drawdown | `DD < 2.000 USD` en 1× **y** 2× | `INFORME_FINAL...` §4.2, §7; gate de riesgo del cierre |
| Comparabilidad | Mismo dataset, mismas ventanas, mismo fill `next_open`; `signal_price` no es una comparación limpia | `INFORME_FINAL...` §4.3 |

El gate de ruido no se sustituye por el tamaño del neto. Un +820,18 USD con p=0,7288 y N80 de 27.071,7 sesiones es **ruido muestral**, no una mejora demostrada.

---

## 2. Evidencia y evaluación

### 2.1 Manual frente a original con el mismo fill

| Métrica | Original | Manual `next_open` | Lectura |
|---|---:|---:|---|
| Ops | 38 | 72 | Más frecuencia, no más edge demostrado |
| Neto 1× | +661,44 | **+1.481,62** | +820,18 nominal |
| PF 1× | 1,13 | 1,17 | +0,04, sin señal |
| DD 1× | **1.967,82** | **2.054,46** | Manual falla `< 2.000` |
| DD 2× | **2.064,14** | **2.284,92** | Ambos fallan; manual peor |
| p bilateral | — | **0,7288** | No se distingue de cero |
| IC95 % del delta | — | `[−3.695,94; +5.247,44]` | Incluye cero |
| N80 | — | **27.071,7 sesiones** | 362 sesiones no alcanzan ni de lejos |

### 2.2 Evaluación de gates

| Configuración | Ruido | DD 1× | DD 2× | Resultado |
|---|---|---|---|---|
| Manual `next_open` | **FALLA** | **FALLA** | **FALLA** | No debe continuar como baseline |
| Original | n/a (es el baseline) | **PASA** | **FALLA** | Rollback admisible, no validación |
| Manual `signal_price` | **FALLA** | PASA (1.330,82) | PASA (1.371,14) | No comparable: fill no ejecutable; no rescata la decisión |

La manual `signal_price` no se usa como evidencia de mejora: el fill aporta **3.069,04 USD (78,91 %)** del delta aparente y no es ejecutable. El dashboard paper (+4.883,88) tampoco es una comparación controlada.

### 2.3 Por qué la decisión no es “mantener paper”

“Seguir en paper” con la manual no crea evidencia: la muestra ya está agotada en W1–W6, el p no confirma y el DD incumple. Mantenerla sólo conserva una configuración que **no pasa los gates** y que tiene más DD que la original. En paper no hay riesgo de capital real, pero sí se sigue presentando una configuración no validada como si fuera la línea base.

La original tampoco está validada, pero es el **baseline establecido** y tiene menor DD en 1×. El rollback reduce la desviación no validada; no convierte la original en una estrategia confirmada.

---

## 3. Decisión operativa propuesta

| Acción | Valor |
|---|---|
| Configuración a conservar | **Original 5/200/150/12**, TP 3, `or_mid`/`close`, `next_open` |
| Modo | **`paper`**; `live_enabled=false` |
| Manual 8/300/210/24 | **No continuar** como baseline |
| LIVE | **No autorizado** |
| Forward / promoción | **No**; cualquier forward requiere pre-registro y autorización separados |
| Cambio efectivo | **No ejecutado en este acto** |

La restauración, si se autoriza, debe hacerse con el procedimiento normal del proyecto, verificando el hash de la config y sin tocar H1. No se incluye aquí un comando de escritura porque el encargo prohíbe modificar el 8765.

---

## 4. Condición pendiente: DD 2× de la original

La original **no pasa** el gate de DD a 2×: `2.064,14 > 2.000` por **64,14 USD**. Por tanto:

- el rollback no debe presentarse como “configuración que cumple los gates”;
- no se autoriza LIVE ni una campaña forward de la original con ese DD;
- antes de promover cualquier baseline, hace falta un pre-registro de riesgo que reduzca el DD 2× sin cambiar el edge por intuición (por ejemplo, sizing/stop, con su propio N80 y gates). Ese trabajo no se hace aquí.

El pre-registro de `retr30` ya existe por separado; no se usa para justificar el rollback ni para promover la manual.

---

## 5. Integridad

- No se consultó el 8765 por HTTP en este acto.
- No se escribió `profiles/live_8765/config.json`, `data/config.json` ni la DB.
- No se reinició, paró ni arrancó el motor.
- No se abrió H1 (`2026-07-01 → 2026-10-30`).
- No se ejecutó backtest, replay, forward ni paper.
- No se modificó ningún lock ni informe previo.
- El único archivo nuevo de esta decisión es este Markdown y su sidecar.

Hashes de referencia:

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` | `aa96479da34e02cc580225124c0bec3eeaf7831dfc15de17a3e22ab59f28aa6b` |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |

---

## 6. Trazabilidad

| Afirmación | Fuente |
|---|---|
| Manual +820,18, p 0,7288, IC `[−3.695,94; +5.247,44]`, N80 27.071,7 | `INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md` §4.2, §5.1, §7 |
| DD manual 2.054,46 / 2.284,92 | mismo informe, §4.2 y tabla de 2× |
| DD original 1.967,82 / 2.064,14 | mismo informe, §4.2 y tabla de 2× |
| `signal_price` aporta 78,91 % del delta y no es ejecutable | mismo informe, §5.2 y §6.1 |
| N80 manual-original 27.071,7 | `power_forward_3brazos_20261126.json` |
| Valoración 4/10 | entrada del usuario; no es una cifra del informe |

El documento `VALORACION_MANUAL_8765_20261127.md` está marcado **OBSOLETO** y no se usa como autoridad.

---

## 7. Conclusión en una frase

**La manual no debe seguir como baseline: falla ruido y DD; se vuelve a la original en paper, sin LIVE y sin presentar el rollback como validación, porque la original también falla el DD 2×.**
