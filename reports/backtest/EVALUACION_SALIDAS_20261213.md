# Evaluación de salidas: break-even, trailing y parciales

**Fecha:** 2026-12-13  
**Alcance:** investigación read-only. No se modifica la config viva, el motor, la DB ni la prueba limpia. No se implementa ninguna salida.  
**Objetivo:** medir el giveback y comparar reglas de salida antes de decidir si se implementan.

---

## 1. Resumen ejecutivo

1. **La prueba limpia actual ya no son 5 operaciones.** Al corte de este informe hay **9 operaciones y −275,88 USD**. Las 5 primeras sumaban **+816,40**; las 4 siguientes suman **−1.092,28**. El resultado positivo inicial no se sostuvo. La muestra sigue siendo demasiado pequeña para decidir.
2. **En la muestra f520 de 230 operaciones, la mejor salida es la más simple: TP3 sin BE, sin trailing y sin parcial.** PF **0,970**, neto **−1.868,20**, DD **14,76R**. Ninguna variante de protección supera ese baseline en PF, neto y DD a la vez.
3. **Bajar el TP a 2R no elimina el giveback: empeora el sistema.** TP2 deja PF **0,809**, neto **−11.759,42** y DD **33,31R**. El giveback baja algo (39→34 operaciones que acaban en pérdida), pero el coste en PF y neto es enorme.
4. **BE, trailing y parcial reducen el giveback, pero cortan ganadores.** La mejor protección (BE a 1,5R con TP3) queda en PF **0,890**, neto **−6.368,46**, DD **22,28R**: sigue muy por debajo del baseline. El trailing de 0,5R es especialmente dañino: 92 salidas por trailing y solo 11 TP.
5. **El proyecto ya probó BE y parcial en otro perfil (filter025, 14 operaciones).** Allí BE mejoró neto y DD, y el parcial+BE recortó el DD un 78 %, pero con 14 operaciones in-sample, por debajo de la puerta de 80, y en un perfil distinto al 7061d5fd. No se puede trasladar el resultado.
6. **La prioridad no es añadir salidas: es validar la entrada y el TP.** El baseline f520 tiene PF 0,97; la prueba actual tiene 9 operaciones. Ninguna regla de salida crea una ventaja que la entrada no tiene. El primer test debería ser **TP3 vs TP2 en el perfil actual**; BE solo después, y como prueba separada.

---

## 2. Qué se midió

### 2.1 Prueba limpia actual (perfil 7061d5fd)

- Config: `paper`, `live_enabled=false`, hash **7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514**.
- Entrada: ORB + SMT con recuperación, retracement 0,382, cierre 15:55, TP 2R, máximo 15 contratos, comisión 0,62/lado.
- Fuente: `profiles/live_8765/yedbot.db`, lectura read-only.
- La prueba sigue corriendo; el número es un corte, no un resultado final.

| Corte | Ops | Neto USD | Ganadoras | Perdedoras | PF | Comentario |
|---|---:|---:|---:|---:|---:|---|
| 5 primeras | 5 | +816,40 | 3 | 2 | 2,16 | Muestra que motivó la preocupación |
| 4 siguientes | 4 | −1.092,28 | 0 | 4 | 0,00 | 1 cierre de sesión y 3 SL |
| **Total actual** | **9** | **−275,88** | **3** | **6** | **0,846** | 2 TP, 2 cierres de sesión, 5 SL |

Las 5 primeras: +695,28 (TP 1,98R), +179,04 (cierre 0,46R), −284,48 (SL −1R), −416,96 (SL −1R), +643,52 (TP 1,99R).  
Las 4 siguientes: −426,20 (SL), −175,24 (SL), −444,36 (SL), −46,48 (cierre de sesión −0,13R).

**Lectura:** el +816,40 de 5 operaciones no era estable. Con 9 operaciones el neto es negativo. La muestra no permite concluir que el problema sea la salida; tampoco permite descartar BE. Simplemente no hay potencia.

### 2.2 Contrafactual f520: 230 operaciones

Se simulan reglas de salida sobre operaciones **ya cerradas** de f520, sin re-simular señales:

- `var/extension_2023_2024/trades_2023_2024_repo.csv`: 176 operaciones de 2023-2024 (más 2 de enero de 2025).
- `var/extension_2025/trades_2025_f520.csv`: 52 operaciones de 2025.
- Total: **230 operaciones** (176 de 2023-2024 y 54 de 2025; las 2 de enero de 2025 venían en el CSV de 2023-2024).
- Barras: MNQ 1 minuto raw para 2023-2024 y roll-adjusted para 2025, cada una con la convención de precios de su fuente.
- Costes: **0,94 USD por contrato y lado**, **1 tick de slippage por lado**, los mismos del baseline auditado.
- Intrabar conservador: si una vela toca stop y objetivo, se asume **stop primero**. El BE y el trailing se actualizan al cierre y se aplican desde la vela siguiente. El parcial del 50 % se llena a +1R si la vela lo toca y no tocó antes el stop; el resto queda con stop en BE.
- R = P&L neto / riesgo original. DD = máximo drawdown de la curva de R.
- MFE se mide hasta la salida original, no después: no hay look-ahead.
- **Validación del baseline:** 229 de 230 operaciones reproducen el `pnl_1x` y el `exit_reason` del CSV con una diferencia ≤ 0,02 USD. Una operación difiere 5,00 USD por un detalle de fill en vela de 1 minuto. El baseline f520 total −1.868,20 frente a −1.873,20 esperado; la diferencia es ese único trade.

**Limitación principal:** f520 usa entrada al 50 % sin recuperación SMT y TP3. **No es la config 7061d5fd** (38,2 %, SMT con recuperación, TP2). Sirve para medir cómo se comportan las salidas en una muestra grande, no para predecir el resultado exacto del perfil actual.

### 2.3 Tests previos del perfil filter025 (14 operaciones)

El proyecto ya tiene evidencia de BE y parcial en el perfil `filter025` (W1-W6, 362 sesiones, `min_stop_or_ratio=0.25`, qty dinámica, 2025-2026):

| Brazo | Ops | Neto USD | PF | DD caja USD | Ganadoras / perdedoras |
|---|---:|---:|---:|---:|---:|
| Baseline | 14 | +3.026,88 | 3,57 | 839,90 | 8 / 6 |
| BE completo | 14 | +3.163,38 | 15,61 | 209,58 | 6 / 8 |
| Parcial 50 % + BE (full-engine) | 14 | +2.738,12 | 15,92 | 185,22 | 13 / 1 |
| Parcial 50 % + BE (qty fija) | 14 | +2.892,88 | 16,77 | 185,22 | 13 / 1 |

- **BE** mejora el neto en **+136,50** y recorta el DD un **75 %**; corta 2 ganadoras.
- **Parcial + BE** recorta el DD un **78 %**, deja 13 ganadoras y 1 perdedora, pero cuesta **−288,76** de neto. No corta ganadoras, pero reduce el P&L de 8 ganadoras en 1.525,00.
- Son **14 operaciones in-sample**, por debajo del mínimo de 80 para promoción. Los propios informes concluyen que no autorizan promoción.
- El perfil es **distinto** al 7061d5fd: `min_stop_or_ratio=0.25`, W1-W6 2025-2026, qty dinámica con máximo 5, TP3. La config actual tiene `min_stop_or_ratio=0.0`, 2023-2026, TP2, máximo 15, comisión 0,62 y SMT con recuperación.

**Lectura:** la evidencia existente no es un “sí” ni un “no” universal. En un perfil selectivo de 14 operaciones, BE ayudó; en la muestra f520 de 230, BE empeoró. El perfil actual no tiene prueba propia.

---

## 3. Resultado f520: baseline y variantes

### 3.1 Tabla principal

| Variante | Ops | PF | Neto USD | R medio | DD R | SL | BE | Trail | TP | Cierre sesión |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **TP3 baseline** | 230 | **0,970** | **−1.868,20** | **+0,017** | **14,76** | 145 | 0 | 0 | 38 | 47 |
| TP1,8 | 230 | 0,804 | −11.855,89 | −0,119 | 33,97 | 139 | 0 | 0 | 59 | 32 |
| TP2 | 230 | 0,809 | −11.759,42 | −0,114 | 33,31 | 142 | 0 | 0 | 52 | 36 |
| TP2 + BE 1R | 230 | 0,784 | −10.738,22 | −0,128 | 37,51 | 114 | 51 | 0 | 39 | 26 |
| TP2 + BE 1R + trail 0,5R | 230 | 0,806 | −9.457,15 | −0,113 | 33,18 | 114 | 0 | 92 | 11 | 13 |
| TP3 + BE 1R | 230 | 0,871 | −6.399,58 | −0,072 | 28,84 | 114 | 56 | 0 | 29 | 31 |
| **TP3 + BE 1,5R** | 230 | **0,890** | **−6.368,46** | **−0,048** | **22,28** | 132 | 26 | 0 | 31 | 41 |
| TP2 + parcial 50 % + BE | 230 | 0,820 | −8.775,54 | −0,106 | 32,35 | 114 | 51 | 0 | 39 | 26 |
| TP2 + parcial 50 % + trail 0,5R | 230 | 0,822 | −8.668,24 | −0,101 | 31,48 | 114 | 32 | 44 | 19 | 21 |
| TP3 + parcial 50 % + BE | 230 | 0,869 | −6.366,96 | −0,075 | 27,31 | 114 | 56 | 0 | 29 | 31 |
| TP3 + parcial 50 % + trail 1R | 230 | 0,824 | −8.571,98 | −0,100 | 31,30 | 114 | 32 | 42 | 16 | 26 |

### 3.2 Sensibilidad del BE

| BE con TP3 | PF | Neto USD | DD R | BE movidos | Giveback a pérdida |
|---|---:|---:|---:|---:|---:|
| Sin BE (baseline) | **0,970** | **−1.868,20** | **14,76** | 0 | 39 ops / −38,09R |
| BE 0,5R | 0,721 | −10.043,18 | 30,39 | 118 | 80 ops / −6,73R |
| BE 0,75R | 0,747 | −11.261,28 | 34,71 | 86 | 70 ops / −6,42R |
| BE 1,0R | 0,871 | −6.399,58 | 28,84 | 56 | 58 ops / −5,97R |
| BE 1,5R | 0,890 | −6.368,46 | 22,28 | 26 | 48 ops / −24,07R |

**No hay umbral que gane al baseline.** Cuanto más temprano el BE, más protección y más daño: BE 0,5R mueve 118 stops y hunde el PF a 0,721. BE 1,5R es el menos malo, pero sigue 4.500 USD por debajo del baseline y con 7,5R más de DD.

### 3.3 Subperiodos

| Variante | 2023-2024 (176 ops) | 2025 (54 ops) |
|---|---:|---:|
| TP3 baseline | PF 0,954 / −2.169,18 | PF 1,019 / +300,98 |
| TP2 | PF 0,801 / −9.302,88 | PF 0,835 / −2.456,54 |
| TP3 + BE 1R | PF 0,885 / −4.405,06 | PF 0,827 / −1.994,52 |
| TP3 + BE 1,5R | PF 0,899 / −4.441,94 | PF 0,861 / −1.926,52 |
| TP3 + parcial 50 % + BE | PF 0,857 / −5.355,98 | PF 0,911 / −1.010,98 |

El baseline es el mejor en ambos subperiodos. En 2025 el baseline es ligeramente positivo (PF 1,019); BE lo vuelve negativo. La conclusión no depende de un solo régimen.

---

## 4. El giveback: cuánto es y cuánto cuesta protegerlo

De las 230 operaciones f520:

- **108 (47 %)** alcanzan al menos +1R.
- **39 de esas 108 (36 %)** terminan en pérdida: suman **−38,09R**.
- **50 de esas 108 (46 %)** terminan por debajo de +1R: suman **−31,07R**.
- Esos 50 trades tenían **86,01R de MFE** y acabaron en **−31,07R**: se devolvieron **117,08R** de recorrido favorable.
- Los 39 que acaban en pérdida tenían **70,12R de MFE** y acabaron en **−38,09R**.

El giveback es real. Pero la comparación no es “giveback sí o no”, sino “cuánto cuesta evitarlo”:

| Regla | Giveback a pérdida | Neto | PF | DD R |
|---|---:|---:|---:|---:|
| Baseline TP3 | 39 ops / −38,09R | −1.868,20 | 0,970 | 14,76 |
| BE 1,0R | 58 ops / −5,97R | −6.399,58 | 0,871 | 28,84 |
| BE 1,5R | 48 ops / −24,07R | −6.368,46 | 0,890 | 22,28 |
| Parcial 50 % + BE | 2 ops / −2,67R | −6.366,96 | 0,869 | 27,31 |
| Parcial 50 % + trail 0,5R | 2 ops / −2,67R | −8.668,24 | 0,822 | 31,48 |

El parcial elimina casi todo el giveback **neto** porque asegura la mitad a +1R; aun así, el sistema gana menos que el baseline. El BE reduce el giveback, pero corta 56-58 operaciones que habrían seguido; el coste es mayor que el ahorro. El trailing de 0,5R es el caso extremo: 92 salidas por trailing y solo 11 TP; convierte ganadores en pequeños beneficios.

**Conclusión:** el giveback no se corrige con una regla de salida que proteja a todos los trades que llegan a +1R. La mayor parte del giveback viene de trades que, después de +1R, no tienen seguimiento suficiente para llegar a 3R. La entrada es la que no da seguimiento; la salida solo reparte el resultado.

---

## 5. Qué dicen los tests previos de filter025

Los informes existentes son relevantes, pero hay que leerlos con su alcance:

- `reports/backtest/BE_INTRABAR_SENSITIVITY.md`: 14 operaciones, W1-W6, `min_stop_or_ratio=0.25`. BE a 1R: baseline +3.026,88, PF 3,57, DD 839,90 → BE +3.163,38, PF 15,61, DD 209,58. El BE mejora neto y DD, pero corta 2 ganadoras.
- `reports/backtest/PARTIAL_EXIT_1R_PROTOCOL.md` y `PARTIAL_EXIT_1R_FULL.md`: parcial 50 % a +1R + BE: full-engine +2.738,12, PF 15,92, DD 185,22, 13 ganadoras / 1 perdedora. Recorta el DD un 78 %, pero cuesta −288,76 de neto frente al baseline. No corta ganadoras, pero reduce el P&L de 8 ganadoras en 1.525,00.
- `reports/backtest/PARTIAL_EXIT_1R_ATTRIBUTION.md`: el parcial solo recorta el DD 420,46 y cuesta 474,76; el BE solo recorta 630,32 y suma +136,50; el combinado recorta 654,68 y resta 288,76. Añadir el parcial al BE solo recorta 24,36 más y cuesta 425,26 de neto.
- Los tres informes concluyen: **14 operaciones in-sample, mínimo 80 para promoción, no se promociona**.

**Diferencia clave:** filter025 no es 7061d5fd. filter025 usa `min_stop_or_ratio=0.25`, W1-W6 2025-2026, qty dinámica máximo 5 y TP3. La config actual usa `min_stop_or_ratio=0.0`, 2023-2026, TP2, máximo 15 y SMT con recuperación. Un resultado de 14 operaciones en un perfil selectivo no se puede trasladar a la config actual.

---

## 6. Interpretación

1. **La salida no es el primer problema.** El baseline f520 tiene PF 0,970 y la prueba actual 9 operaciones con PF 0,846. Añadir BE/trailing/parcial a un sistema con PF < 1 no lo hace rentable; solo cambia la forma de perder o de ganar menos.
2. **TP2 es peor que TP3 en la muestra grande.** En f520, TP2 pierde 9.891 USD más que TP3 y duplica el DD. La config actual usa TP2; el primer test debería ser TP3 vs TP2, no BE.
3. **BE no es gratis.** En f520, BE 1R y 1,5R reducen el giveback, pero cuestan 4.500 USD y suben el DD. En filter025, BE ayudó, pero con 14 operaciones y otro perfil. La evidencia está mezclada por perfil; la config actual no tiene prueba.
4. **El parcial es una herramienta de DD, no de neto.** En filter025 recorta el DD un 78 % y cuesta neto; en f520 cuesta neto y no supera al baseline. Si el objetivo es suavizar la curva, es candidato; si el objetivo es ganar más, no.
5. **El trailing de 0,5R no tiene apoyo.** En f520 corta 92 operaciones y deja 11 TP; el neto es peor que BE y que el baseline. Si se prueba alguna vez, usar 1R de distancia y +1,5R de inicio, no 0,5R.
6. **La muestra actual no decide.** 9 operaciones en el perfil actual; 14 en filter025; 230 en f520 pero otro perfil. La regla de promoción del proyecto es 80 operaciones. Ninguna combinación justifica implementar ahora.

---

## 7. Propuestas

### P0 — Ahora: no cambiar nada (recomendado)

- Mantener la prueba limpia 7061d5fd sin tocar config, motor, DB ni cierre.
- No implementar BE, trailing ni parcial.
- Dejar que la prueba acumule al menos **30-50 operaciones** para una lectura intermedia; la puerta formal de promoción sigue en **80**.
- Motivo: 9 operaciones no tienen potencia; el +816 de 5 ya se revirtió; el contrafactual de 230 dice que las salidas no arreglan un PF 0,97.

### P1 — Siguiente test: TP3 vs TP2 en el perfil actual

- Perfil separado (no el 8765 vivo), mismas entradas, mismos costes, misma gestión; solo cambia `tp_rr` 3,0 vs 2,0.
- Mínimo 30-50 operaciones; ideal 80.
- Éxito: mejora de **PF y neto**; el DD no debe empeorar de forma material. Si TP3 gana, se adopta TP3 como base para el siguiente test.
- Motivo: en f520, TP3 es mejor en los dos subperiodos (PF 0,954/1,019 vs 0,801/0,835; neto −2.169/+301 vs −9.303/−2.457). La config actual usa TP2 y no se ha comparado en su propio perfil.

### P2 — Solo después de P1: BE a +1R (o +1,5R) con el TP ganador

- Un solo cambio: BE cuando MFE ≥ 1R, stop a entrada desde la vela siguiente; sin trailing ni parcial.
- Mínimo 30-50 operaciones; pre-registrar la regla y el criterio de muerte.
- Éxito: mejora de **PF y neto** frente al control sin BE, no solo menos giveback. Si solo baja el giveback pero baja el PF, no se implementa.
- Prioridad: la evidencia f520 es negativa (PF 0,871-0,890 vs 0,970; neto −6.368/−6.400 vs −1.868); la evidencia filter025 es positiva pero n=14 y otro perfil. La config actual debe decidir.
- Si se prueba, empezar por 1R (la regla de filter025); si 1R falla, 1,5R es la variante menos dañina en f520, pero no se probaría sin un pre-registro nuevo.

### P3 — Opcional: parcial 50 % a +1R + BE, solo si el objetivo es DD

- Un solo cambio: 50 % a +1R, resto con stop a entrada y target del TP ganador.
- Éxito: reducción de DD con un coste de neto aceptable; **no** es una mejora de neto.
- Evidencia: filter025 recorta DD 839,90 → 185,22 (−78 %) y cuesta −288,76 de neto; f520 TP3+parcial+BE queda en −6.366,96 y DD 27,31R, peor que el baseline en neto y DD. Es una decisión de riesgo, no de rentabilidad.

### P4 — Trailing: no implementar

- f520: trail 0,5R → 92 salidas por trailing, 11 TP, neto −9.457; trail 1R → 77 trailing, 15 TP, neto −10.082. Ambos peores que BE y que el baseline.
- Si alguna vez se prueba, usar 1R de distancia desde +1,5R, con pre-registro y muestra de 30-50; no 0,5R desde +1R.

### Regla de decisión

- **Un cambio por prueba.** No combinar TP + BE + parcial en el mismo brazo.
- **Mínimo 30-50 operaciones** para una lectura; **80** para promoción.
- **Éxito = PF y neto**, no solo menos giveback. El giveback es un síntoma; si la regla baja el PF, no se implementa.
- **Holdout no usado.** Estas pruebas son desarrollo.
- **No tocar la prueba limpia 7061d5fd** para probar estas variantes; usar un perfil separado.

---

## 8. Decisión propuesta

| Opción | Qué implica | Valoración |
|---|---|---|
| **A. Esperar y luego P1 (TP3 vs TP2)** | No cambiar nada ahora; cuando la prueba limpia cierre, comparar TP3 vs TP2 en el perfil actual | **Recomendada.** Es el orden con más información y menos riesgo |
| B. Probar P1 ya en perfil separado | No esperar a que cierre la prueba limpia; correr TP3 vs TP2 en paralelo | Válida si se quiere acelerar; no toca el 8765 |
| C. Implementar BE a +1R ya | Añadir BE al motor y a la config actual | **No recomendada.** 9 operaciones, evidencia f520 negativa, filter025 n=14 y otro perfil |
| D. Implementar parcial 50 % + BE para DD | Añadir parcial y BE; objetivo DD, no neto | **No recomendada ahora.** Cuesta neto, n=14, otro perfil; solo tendría sentido con un objetivo explícito de DD |

**Recomendación:** **A**. Mantener la prueba limpia, no implementar nada, y cuando cierre comparar **TP3 vs TP2** en el perfil actual. Solo si TP3 gana, probar **BE a +1R** como segundo brazo. El parcial queda para una decisión de DD; el trailing, descartado.

---

## 9. Archivos y reproducción

- Simulador: `var/evaluacion_salidas/simulate_exits.py`
- Resultados: `var/evaluacion_salidas/resultados.json`
- Operaciones por variante: `var/evaluacion_salidas/trades_variantes.csv`
- Este informe: `reports/backtest/EVALUACION_SALIDAS_20261213.md`
- Tests previos citados:
  - `reports/backtest/BE_INTRABAR_SENSITIVITY.md`
  - `reports/backtest/PARTIAL_EXIT_1R_ATTRIBUTION.md`
  - `reports/backtest/PARTIAL_EXIT_1R_FULL.md`
  - `reports/backtest/PARTIAL_EXIT_1R_PROTOCOL.md`

Reproducir:

```bash
python var/evaluacion_salidas/simulate_exits.py
python comprobar_8765.py
```

El simulador es read-only sobre las fuentes; escribe solo en `var/evaluacion_salidas/`. El baseline f520 reconcilia 229/230 operaciones; la única diferencia es 5,00 USD en un fill de 1 minuto.

**No se ha tocado:** `profiles/live_8765/config.json`, `profiles/live_8765/yedbot.db`, `server/execution.py`, `server/config.py`, `server/models.py`, el proceso 8765 ni el holdout. La prueba limpia sigue corriendo.
