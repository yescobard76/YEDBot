# Cierre de rentabilidad 8765 vs original establecida

**Fecha:** 2026-12-03  
**Ámbito:** configuración manual viva `profiles/live_8765/config.json` frente a la original canónica `docs/protocolo_backtest.lock.json#settings`.  
**Naturaleza:** análisis en solo lectura. No se hizo HTTP al 8765, no se abrió la DB, no se reinició ni se tocó el proceso, no se escribió la config, no se enviaron órdenes, no se accedió al holdout H1 y no se hizo commit.  
**Evidencia:** [`cierre_rentabilidad_8765_20261203.json`](cierre_rentabilidad_8765_20261203.json) · [`verificar_cierre_8765_20261203.py`](verificar_cierre_8765_20261203.py)  
**Hash de la config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`

---

## 0. Veredicto

**La configuración manual del 8765 no demuestra ser más rentable que la original en el ledger ejecutable.** Su ventaja en `next_open` es un artefacto de fills no ejecutables: 9 señales que nunca se podían llenar antes de la salida aportan **+2.287,86 USD**, todas con take-profit. Al excluirlas, la viva pasa de **+1.481,62** a **−806,24 USD**; la original pasa de **+661,44** a **+670,14 USD**.

| Lectura | Viva 8/300 | Original 5/200/150/12 | Delta |
|---|---:|---:|---:|
| Neto `next_open` (techo) | **+1.481,62** | **+661,44** | **+820,18** |
| Neto ejecutable (sin no-fills) | **−806,24** | **+670,14** | **−1.476,38** |
| PF ejecutable | 0,9080 | 1,1348 | −0,2268 |
| DD ejecutable | 2.676,36 | 1.967,82 | +708,54 |
| OOS ejecutable (W5–W6) | −1.455,84 | −1.886,74 | +430,90 |
| All-in (latencia + slip 2 + MOC 2) | −936,24 | +1.198,14 | −2.134,38 |
| Trades ejecutables | 63 / 72 | 37 / 38 | — |

El contraste ejecutable **no es estadísticamente concluyente** (p = 0,4960; IC95 % [−5.611,57; +2.780,08]); la muestra no permite afirmar superioridad en ninguna dirección. Lo que sí es concluyente es que **el titular de +4.883,88 USD no es comparable**: incluye +3.069,04 de fill irreal y +333,22 de sizing compuesto. La decisión de control debe tomarse sobre el ledger ejecutable, no sobre el titular.

**Recomendación final:** **revertir a la original como base de paper/control**, sin cambiar el 8765 en esta pasada. La original domina en neto ejecutable, PF, DD y all-in, aunque también pierde OOS: es la base menos mala, no una ganadora confirmada. La mejor candidata no validada es **0,33 con orden a mercado en `next_open`**, pero no se promociona sin un forward pre-registrado.

---

## 1. Identidad exacta de las dos configuraciones

### 1.1 Qué está levantado y qué configuración tiene

El listener `127.0.0.1:8765` está activo con **PID 16016**; se comprobó con `netstat`/`tasklist`, sin hacer ninguna petición HTTP. La última captura read-only del proceso (2026-12-02) lo vio en **`paper`**, **`stopped`**, `live_enabled=false`, broker `none`; es decir, el proceso está arriba pero el motor no está operando. La config de la API coincidía con el archivo.

| Elemento | Viva |
|---|---|
| Ruta | `profiles/live_8765/config.json` |
| SHA-256 del archivo | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| SHA-256 canónico | `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8` |
| Modo / estado | `paper` / `stopped` |
| `live_enabled` / broker | `false` / `none` |
| Contratos máximos | 8 |
| Riesgo por trade | 1,0 % |
| Stop máximo | 300 ticks |
| Validez del setup | 210 min |
| Tolerancia de retest | 24 ticks |
| Referencia / trigger | `or_retracement` / `touch` |
| TP | 2,0 R |
| Fill | `signal_price` |
| Feed | `data/bars.csv`, `adjusted`, replay 8,0 |
| Captura | `reports/valoracion_8765_vs_original_20261203/live_capture_20261203.json` (`7dff7e…`) |

Parámetros que **no** difieren y que, por tanto, no explican nada: 1 % de riesgo, 3 trades/día, 1 posición concurrente, pérdida diaria 3 %, comisión 0,62/lado, slippage 1 tick, ventana 09:00–15:30, cierre 15:55, cooldown 5 min, sin exclusiones y `min_stop_or_ratio=0`.

### 1.2 Por qué la original canónica es el lock y no una copia física

La original establecida es `docs/protocolo_backtest.lock.json#settings`: **5 contratos, 1 % de riesgo, SL 200 ticks, validez 150 min, retest 12 ticks, `or_mid`/`close`, TP 3R, `next_open` y dataset raw**. Se demostró que las otras dos fuentes, parcheadas a esos valores, producen exactamente el mismo canónico:

| Fuente | SHA-256 del archivo | Parche aplicado | Canónico resultante |
|---|---|---|---|
| `docs/protocolo_backtest.lock.json#settings` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` | ninguno | `87b8b9f18dbce9e4739112cf734850fe75de7e82e7548425d246027d2234e708` |
| `profiles/backtest_real/config.json` | `8fd7cfa28fa0e0eb98a6ac283e7426ccc74fa6dc76845723fca4d335e7b4df4f` | 210/24 → 150/12 | `87b8b9f1…2234e708` |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | 10/300 → 5/200/150/12 | `87b8b9f1…2234e708` |

Por eso **no se usa `profiles/backtest_real/config.json` tal cual**: contiene 210/24 y es una copia contaminada. Tampoco se usa `data/config.json` como config: es el histórico 10/300 y solo se emplea como fuente de trades, parcheado a 5/200/150/12. La igualdad de los tres canónicos es la prueba de que la línea base es la correcta.

### 1.3 Las 11 diferencias efectivas (y las 16 filas del diff crudo)

El diff canónico da **11 diferencias efectivas**. El diff crudo de los dos JSON da **16 filas**: 11 cambiadas y 5 añadidas. Las 5 añadidas son `entry_exclusion_start` y `entry_exclusion_end` (vacías), `min_stop_or_ratio=0` (inerte), `retest_depth=1,0` (no medido) y `or_retracement_pct=0,382` (la única añadida con efecto medido). No se suman como 16 causas.

| # | Clave | Original | Viva | Tipo / efecto |
|---:|---|---|---|---|
| 1 | `execution.fill_model` | `next_open` | `signal_price` | **Medido:** +3.069,04 de inflación; 53/72 trades empeoran al repreciar; no es alpha |
| 2 | `risk.max_contracts` | 5 | 8 | Magnitud: escala P&L y DD; no cambia el signo por sí solo |
| 3 | `risk.max_sl_ticks` | 200 | 300 | Evidencia contradictoria; sin neto aislado concluyente |
| 4 | `strategy.entry_reference` | `or_mid` | `or_retracement` | Entrelazado con el trigger; no se aísla |
| 5 | `strategy.entry_trigger` | `close` | `touch` | 72 vs 38 señales; 9 no-fills manuales; calidad no descompuesta |
| 6 | `strategy.retest_tolerance_ticks` | 12 | 24 | Entrelazado con referencia/trigger; sin neto aislado |
| 7 | `strategy.setup_validity_minutes` | 150 | 210 | 13 entradas con retraso >150 min (máx. 205); sin neto aislado |
| 8 | `strategy.tp_rr` | 3,0 | 2,0 | Distribución de salidas; TP3 ejecutable 645,62 y OOS −1.130,34 |
| 9 | `feed.csv_path` | `data/real/bars_mnq_nq_es_1m.csv` | `data/bars.csv` | Entorno de datos; no es una palanca de estrategia |
| 10 | `feed.series_mode` | `raw` | `adjusted` | Entorno de datos; el ledger común usa adjusted para ambos |
| 11 | `feed.replay_speed` | 2,5 | 8,0 | Inerte: solo cambia el reloj de replay |

**Lectura de cobertura:** solo 5 de las 16 filas tienen algún efecto medido o entrelazado (fill, contratos estático, TP proxy, referencia entrelazada y retracement); 5 no tienen efecto aislado (SL, trigger, retest depth, tolerancia y validez); 4 son inertes o de entorno. **No se puede atribuir la diferencia de rentabilidad a una suma causal de 16 hojas.** La única palanca con efecto directo y estadísticamente distinguible es el fill; la única palanca de estrategia medida en vecindad es el retracement.

---

## 2. Comparación cuantitativa de rentabilidad

### 2.1 Los dos ledgers

- **`next_open`:** todas las señales se valoran a la apertura siguiente, sin filtrar por fill. Es el techo de la señal, no una promesa de ejecución.
- **Ejecutable:** se eliminan las señales que nunca se podían llenar antes de la salida. Es el ledger conservador y el que decide.
- **All-in:** añade latencia de 1 barra, slippage 2 ticks y MOC 2; es una cota de coste, no se suma al ledger porque las salidas son fijas y la original no se reejecutó con el mismo haircut.

| Métrica | Viva `next_open` | Viva ejecutable | Original `next_open` | Original ejecutable |
|---|---:|---:|---:|---:|
| Operaciones | 72 | 63 | 38 | 37 |
| Neto USD | **+1.481,62** | **−806,24** | **+661,44** | **+670,14** |
| PF | 1,1691 | 0,9080 | 1,1328 | 1,1348 |
| DD USD | 2.054,46 | 2.676,36 | 1.967,82 | 1.967,82 |
| Fees USD | 262,88 | 218,24 | 178,56 | 172,36 |
| Win rate | 47,22 % | 39,68 % | 31,58 % | 32,43 % |
| Expectancy USD | 20,58 | −12,80 | 17,41 | 18,11 |

**Identidades que explican el cambio de signo:**

- Viva: `1.481,62 − 2.287,86 = −806,24`. Los 9 no-fills son todos take-profit y aportan **+2.287,86** (154,42 % del neto all-record).
- Original: `661,44 + 8,70 = 670,14`. Su único no-fill es **−8,70** (take-profit con fees), y al excluirlo el neto sube ligeramente.

### 2.2 OOS, W4 y all-in

| Bloque | Viva ejecutable | Original ejecutable |
|---|---:|---:|
| OOS W5–W6: ops | 14 | 12 |
| OOS W5–W6: neto | −1.455,84 | −1.886,74 |
| OOS W5–W6: PF | 0,3712 | 0,1445 |
| OOS W5–W6: DD | 1.717,60 | 1.967,82 |
| W4: neto | +2.247,46 | +2.034,12 |
| Fuera de W4: neto | −3.053,70 | −1.363,98 |
| All-in: neto | −936,24 | +1.198,14 |
| All-in: DD | 2.770,36 | 1.358,30 |
| All-in: OOS | −1.245,34 | −1.031,24 |

La viva gana **+2.247,46** en W4, pero pierde **−3.053,70** fuera de W4. La original gana **+2.034,12** en W4 y pierde **−1.363,98** fuera. Ninguna de las dos es un sistema robusto fuera de W4; la diferencia es que la viva depende más de esa ventana y tiene peor DD ejecutable.

El all-in confirma la dirección: **−936,24 vs +1.198,14**, delta **−2.134,38**. Es una cota, no un resultado del motor.

### 2.3 El titular que no se puede usar

| Concepto | Valor |
|---|---:|
| Neto con `signal_price` (harness) | **4.550,66** |
| Neto con `next_open` | **1.481,62** |
| Efecto fill | **+3.069,04** |
| Por trade | +42,63 |
| Trades que empeoran al repreciar | **53 / 72** |
| Trades que mejoran | 19 / 72 |
| Iguales | 0 / 72 |
| DB paper observada (dashboard) | **4.883,88** |
| Sizing/equity sobre el harness | +333,22 |

El efecto fill **no es una casualidad muestral**: es una desviación sistemática de medición. No se puede cobrar. El número del dashboard (4.883,88) no es comparable con el ledger ejecutable y no debe usarse para decidir.

### 2.4 Potencia y significación

El contraste ejecutable viva − original es **−1.476,38 USD**, con **p = 0,4960** e **IC95 % [−5.611,57; +2.780,08]**. La potencia es insuficiente para declarar superioridad en ninguna dirección. El N80 calculado es **5.947,2 sesiones (5.948 redondeadas)**, descriptivo: con 362 sesiones no se puede exigir esa muestra para decidir; solo indica que el efecto es pequeño frente al ruido. El p-valor no corrige la selección entre variantes.

---

## 3. Qué explica la diferencia

### 3.1 Lo respaldado por datos

| Factor | Estado | Evidencia | Atribución |
|---|---|---|---|
| `execution.fill_model` | **Aislado** | 9 no-fills de la viva, todos TP, +2.287,86; `1.481,62 − 2.287,86 = −806,24`. Original: 1 no-fill −8,70; `661,44 + 8,70 = 670,14` | **Causa directa del cambio de signo** |
| Cobertura / selección | **Medido en el agregado** | En las 32 señales comunes la viva pierde **−2.680,74**; las 40 señales extra aportan **+2.143,18**; evita 6 malas por **+1.357,74**. Suma: `−2.680,74 + 2.143,18 + 1.357,74 = +820,18` | **Cobertura y selección in-sample**, no mejor gestión en las señales comunes |
| `risk.max_contracts` 8 vs 5 | **Bundle, no aislado** | Escala el P&L y el DD; el efecto estático de 8→5 se estima en +185,18, pero no cambia el signo por sí solo | **Magnitud**, no edge por trade |
| `strategy.tp_rr` 2 vs 3 | **Medido, no aislado** | TP3 `next_open` +3.518,16 (+2.036,54; p 0,0998); ejecutable 645,62; OOS −1.130,34 | **Distribución de salidas**; la ventaja es fill |

La descomposición de las 32/40/6 es la más importante: **la viva no gana en las señales que ambos toman; pierde 2.680,74 allí**. Gana por frecuencia y por evitar seis operaciones malas. Eso es selección in-sample, no una regla causal de gestión.

### 3.2 Lo que es hipótesis o no está medido

| Factor | Estado | Por qué no se puede atribuir |
|---|---|---|
| `risk.max_sl_ticks` 300 vs 200 | **Contradictorio** | 25 stops >200 dan −883,60 ejecutable; 14 >250 dan −450,32; la DB da +1.710,92 para >200. Sin neto aislado concluyente |
| `entry_reference` / `entry_trigger` / `retest` / `validity` | **Entrelazado** | 72 vs 38 señales y 63 vs 37 ejecutables; el split entre “más señales” y “peores señales” no está descompuesto. Las 13 entradas con retraso >150 min no tienen neto aislado |
| `retest_depth=1,0` | **No medido** | No hay corrida que separe su efecto |
| TP3 como mejora | **Hipótesis degradada** | Next_open positivo, pero ejecutable 645,62 y OOS −1.130,34; 7 no-fills +2.872,54 |
| `feed` (csv, serie, replay) | **Entorno** | El ledger común clasifica ambos brazos con `data/bars.csv` ajustado; la original nativa usa raw. No es una palanca de edge |
| Horarios / ventanas | **Cero** | Ambas usan 09:00–15:30, cierre 15:55, 3 trades/día, cooldown 5, pérdida diaria 3 % y sin exclusiones |

### 3.3 Lo que no explica la diferencia

- **No es el horario:** no hay diferencia efectiva de ventana, cierre, cooldown ni exclusiones.
- **No es el riesgo por trade:** ambas usan 1 %.
- **No es la comisión ni el slippage:** ambas usan 0,62/lado y 1 tick.
- **No es el número de posiciones:** ambas usan 1 concurrente y 3 trades/día.
- **No es el titular:** el +4.883,88 incluye fill irreal y sizing; no es una medida comparable.

---

## 4. Mejoras priorizadas por rentabilidad

**Regla de orden:** primero el **neto ejecutable**; después el **DD, OOS y concentración en W4** como filtros. No se ordena por el headline `signal_price` ni por p-valor. “N/M” significa **no medido**, no cero.

| # | Cambio exacto | Evidencia medida | Riesgo / coste | Estado |
|---:|---|---|---|---|
| **0** | Medir con ledger ejecutable (`next_open` + exigir toque) y usar la original como control | Elimina +2.287,86 de P&L no ejecutable; viva −806,24 vs original +670,14 | No crea edge; cambia la medición | **Prerrequisito, no mejora** |
| **1** | `or_retracement_pct: 0,382 → 0,33` **y** orden a mercado en `next_open` (todos los fills) | Mercado 6.429,92; OOS 509,28; 2× 5.999,84 / 446,56; ex-W4 2.292,08; W4 64,35 %; DD 1.438,12; PF 1,9585. Híbrido 4.406,18; W4 85,86 % | Asume fill en todas las señales; 7 no-fills valen 2.023,74; sin forward; W5/W6 ya usados | **Candidata no validada** |
| **2** | `or_retracement_pct: 0,382 → 0,30` **y** orden a mercado | Mercado 4.291,10; OOS 610,04; 2× 3.932,70 / 545,08; ex-W4 705,32; W4 83,56 %; DD 1.683,42. Híbrido 3.200,96; ex-W4 −384,82; W4 112,02 % | W4 >70 %; ex-W4 negativo en híbrido; 2.138,82 menos que 0,33; OOS +100,76 es ruido (p 0,7546) | **Alternativa, no primaria** |
| **3** | Sizing fijo 250 USD / cap 2 contratos, como overlay | +433,70 all-record; +1.006,88 ejecutable; DD −638,70; riesgo medio 241,61 → 150,18 | p 0,4846; no es edge; recorta cola; lock existente sin ejecutar | **Overlay de riesgo/DD** |
| **4** | `tp_rr: 2,0 → 3,0` | Next_open 3.518,16; delta +2.036,54; p 0,0998; ejecutable **645,62**; PF 1,0704; DD 2.487,12; OOS **−1.130,34** | OOS negativo; 3/6 ventanas; la ventaja es fill; sin 2× ejecutable | **Degradada; no priorizar** |
| **5** | Orden límite real en `signal_entry` sobre 0,33 | 7.219,34 total; OOS 97,28; 2× 6.908,68 / OOS 49,06; W1–W4 98,6 % del total | Total in-sample; no repite en OOS; no pasa retención del 50 % del mejor OOS (305,02) | **Rechazada** |

### 4.1 #1 — 0,33 con orden a mercado: la mejor candidata, no una promoción

**Cambio exacto:**

```text
strategy.or_retracement_pct = 0.33
execution.fill_model = next_open
tipo de orden = mercado a next_open (todas las señales)
```

No se cambia nada más: se mantienen 8 contratos, 1 %, SL 300, validez 210, retest 24, `touch`, TP 2R, feed `data/bars.csv` adjusted y el resto de la config viva. La orden a mercado no es un campo nuevo de config: es la política de ejecución que el ledger “mercado” modela; `fill_model=next_open` es el precio de referencia.

| Ledger | Señales / fills | Neto | PF | DD | OOS 1× | 2× / OOS 2× | Ex-W4 | W4 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Mercado** | 72 / 72 | **6.429,92** | 1,9585 | 1.438,12 | **509,28** | 5.999,84 / 446,56 | **2.292,08** | **64,35 %** |
| Híbrido conservador | 72 / 65 | 4.406,18 | 1,6575 | 1.724,38 | 509,28 | 4.029,86 / 446,56 | 622,86 | 85,86 % |

Frente a la viva: **+4.948,30** sobre `next_open` (6.429,92 − 1.481,62) y **+7.236,16** sobre el ejecutable (6.429,92 − (−806,24)). Frente a 0,30: **+2.138,82** de total, pero el OOS es **−100,76** (p 0,7546, ruido). Frente a 0,34: **+161,30** de total y **−34,02** de OOS (p 0,8954 / 0,9104, ambos ruido); 0,34 tiene mejor ex-W4 (2.803,34) y menor W4 (55,28 %), pero más DD (1.516,40). La elección 0,33 vs 0,34 es un casi empate; 0,33 gana por total y DD, 0,34 por diversificación de W4.

**Riesgo crítico:** el ledger mercado asume que **todas** las señales se llenan a `next_open`. Los 7 no-fills que separan mercado de híbrido valen **+2.023,74**; si la orden a mercado no llena en apertura, subastas o halts, el resultado se acerca al híbrido (4.406,18), no al mercado. En el híbrido, W4 sube a **85,86 %** y incumple el gate de 70 %. Por eso la candidata no se promociona sin un forward que mida fills reales.

**Validación exigida antes de tocar producción:**

1. **Pre-registro nuevo específico de mercado.** El lock R33 existente (`docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md`) prueba el híbrido/ejecutable, no el mercado con todos los fills. No se edita: se crea uno nuevo con brazo 0,33 mercado, control 0,30 mercado y control original.
2. **Muestra:** 1.287 sesiones post-742 o forward; la potencia de referencia (~53 %) y el N80 ~2.427 sesiones del lock híbrido deben recalcularse para el brazo mercado.
3. **Gates duros:** OOS 1× > 0; OOS 2× > 0; ex-W4 > 0; W4 ≤ 70 %; DD 1×/2× ≤ 2.000; PF ≥ 1,10; expectancy > 0; top trade ≤ 50 %; 5/6 bloques positivos; 4/6 con delta > 0; ≥ 60 ops; fill rate conciliado; sin cambio de hash de config/feed/código.
4. **Paper:** 20 sesiones con la orden a mercado antes de considerar live; `live_enabled` sigue `false`.
5. **Kill-switch:** DD ≥ 2.000, net 2× ≤ 0, OOS ≤ 0, ex-W4 ≤ 0, W4 > 70 %, fill rate anómalo o cambio de hash → se detiene; no se rescata con 0,34, híbrido o límite.

### 4.2 #2 — 0,30 mercado: alternativa si 0,33 falla

| Ledger | Fills | Neto | PF | DD | OOS | 2× / OOS 2× | Ex-W4 | W4 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mercado | 68 | 4.291,10 | 1,6668 | 1.683,42 | 610,04 | 3.932,70 / 545,08 | 705,32 | 83,56 % |
| Híbrido | 64 | 3.200,96 | 1,4978 | 1.913,68 | 610,04 | 2.873,92 / 545,08 | −384,82 | 112,02 % |

Su OOS es el mejor de la familia (**610,04**), pero su W4 es **83,56 %** en mercado y **112,02 %** en híbrido; el ex-W4 híbrido es **−384,82**. No pasa el gate de W4. La ventaja OOS sobre 0,33 es **+100,76**, no significativa (p 0,7546). Solo se justifica si 0,33 falla y se acepta explícitamente la dependencia de W4; no es la primaria.

### 4.3 #3 — Sizing fijo 250/cap 2: overlay de riesgo, no edge

- **Cambio:** `qty = max(1, min(2, floor(250 / risk_per_contract)))`; no cambia entrada, salida ni fill.
- **Evidencia:** +433,70 all-record; +1.006,88 ejecutable; DD −638,70; riesgo medio 241,61 → 150,18.
- **Riesgo:** p 0,4846; recorta la cola y el bloque solo-manual; no se suma ciegamente a 0,33.
- **Validación:** lock `pre_registro_ab_sizing_fijo_250_cap2_20261202` (sigue `ab_executed=false`, `can_execute=false`): forward 20–30 señales/6 meses; +300 USD vs `next_open`, PF ≥ 1,25, DD ≤ 1.800, IC90 pareado > 0; matar si se concentra en W4/top-3 > 80 %.

### 4.4 #4 — TP3: degradada por el ledger ejecutable

| Ledger | Ops | Neto | PF | DD | OOS |
|---|---:|---:|---:|---:|---:|
| `next_open` | 72 | **3.518,16** | 1,38 | 1.756,52 | +1,00 |
| Ejecutable | 65 | **645,62** | 1,0704 | 2.487,12 | **−1.130,34** |

El `next_open` parece una mejora de **+2.036,54** (p 0,0998; IC [−408,48; +4.568,04]), pero 7/72 señales no son ejecutables y aportan **+2.872,54**. Al excluirlas, la ventaja se queda en **645,62** y el OOS es **−1.130,34**. No sostiene un trial propio mientras 0,33/0,30 sigan vivos. Si se contrasta, exigir ejecutable > 0, OOS > 0, DD < 2.000 y p < 0,05.

### 4.5 #5 — Orden límite 0,33: el mayor total, la peor retención OOS

| Métrica | 0,33 límite real |
|---|---:|
| Total 1× | **7.219,34** |
| OOS 1× | **97,28** |
| Total 2× | 6.908,68 |
| OOS 2× | **49,06** |
| W1–W4 | 7.122,06 (98,6 % del total) |
| W4 % | 58,29 % |
| DD | 999,42 |
| PF | 2,1038 |

El total es el mayor de la familia, pero **no se repite en OOS**: solo 97,28 de 7.219,34 (1,3 %) está fuera de W1–W4, y el 2× OOS cae a 49,06. No pasa la regla de retención del 50 % del mejor OOS (305,02). **No se adopta.**

### 4.6 Descartes numéricos

| Propuesta | Cambio | Resultado | Motivo |
|---|---|---|---|
| `excl_1130` | Exclusión 11:30–12:30 | +1.381,12 all-record; DD 811,48; p 0,4268; ejecutable **N/M** | El dump de +3.340,90 usa `data/config.json` 10/300 (`9bf4f9…`), no la viva 8/300; el forward 11:30–13:30 da p 0,6248/0,5106. Solo overlay de DD, no trial propio |
| `mc5` | `max_contracts` 8→5 | +18,62; DD −60,68; p 0,8804 | No aporta neto; no es palanca de rentabilidad |
| `msl200` | `max_sl_ticks` 300→200 | −1.468,36; DD **+115,44** (peor) | Destruye neto y empeora DD |
| `validity90` | Validez 210→90 | −2.289,26; DD −78,54 | Destruye neto; su p 0,0886 es de una variante perdedora |
| `risk080` | Riesgo 1,0→0,8 % | −303,44; DD −488,78 | Baja DD, pero cuesta más neto del que protege |
| `retest12` | Tolerancia 24→12 | −158,88; DD −176,92 | Empeora neto; no compensa |
| `min_stop_or_ratio` 0→0,25 | Filtro de stops | Efecto pequeño/inestable; OOS negativo | No validada |
| `score` de selección | Filtro de régimen | W5–W6: 7 ops / −363,08; R2 LOO −0,0612 | Solo reduce daño; no crea edge |
| P1 reset | 5/200/210/24, TP3, `or_mid`/`close` | +510,64; OOS **−1.875,44**; 2× DD 2.044,14 | Bundle de cinco cambios; OOS negativo |

---

## 5. Recomendación final

### 5.1 Decisión: revertir a la original como base de paper/control

**Criterio:** la original domina en **neto ejecutable** (+670,14 vs −806,24), **PF** (1,1348 vs 0,9080), **DD** (1.967,82 vs 2.676,36) y **all-in** (+1.198,14 vs −936,24). La ventaja de la viva en `next_open` (+820,18) es un artefacto de 9 fills no ejecutables; no es una ventaja cobrable. El contraste no es significativo (p 0,4960), pero la carga de la prueba está en la viva, y no la supera.

**Alcance:** paper/control. **No se cambia el 8765 en esta pasada.** La config viva queda intacta; el cambio se propone para una nueva base de paper, no para producción.

**Matiz importante:** la original tampoco está validada forward: pierde **−1.886,74** en OOS y su all-in OOS es **−1.031,24**. Es la **base menos mala**, no una ganadora confirmada. Revertir no es “volver a lo que funcionaba”; es dejar de usar una config cuya aparente ventaja no es ejecutable y adoptar el benchmark que sí tiene neto ejecutable positivo en la muestra.

### 5.2 Por qué no mantener

Mantener la config viva implica seguir midiendo con `signal_price` y tomar decisiones sobre un titular de **4.883,88** que incluye **+3.069,04** de fill irreal y **+333,22** de sizing. En el ledger ejecutable, la viva pierde **−806,24** y tiene **708,54** más de DD que la original. No hay evidencia de que sea superior; el p 0,4960 no permite afirmarlo. Mantenerla como base de control perpetúa una comparación contaminada.

### 5.3 Por qué no ajustar a 0,33 ahora

0,33 mercado es la **mejor candidata robusta** (6.429,92; OOS 509,28; W4 64,35 %; DD 1.438,12), pero:

- Asume fill en **todas** las señales; los 7 no-fills valen **+2.023,74**.
- En el ledger conservador (híbrido) cae a **4.406,18** y su W4 sube a **85,86 %**, incumpliendo el gate de 70 %.
- W5/W6 ya se usaron para elegir la vecindad; no es un holdout limpio.
- 0,33 vs 0,30/0,34 no es significativo; el límite 0,33 tiene OOS 97,28 y no se repite.
- No hay forward. Promoverla ahora sería saltarse la validación que el propio análisis exige.

Por eso la recomendación es **revertir a la original ahora** y **pre-registrar 0,33 mercado como candidata**. Si el forward pasa los gates, se ajusta a 0,33; si falla, se descarta. No se adopta ningún valor por el titular.

### 5.4 Qué haría cambiar la recomendación

- Si el forward de **0,33 mercado** pasa OOS 1×/2× > 0, ex-W4 > 0, W4 ≤ 70 %, DD ≤ 2.000, PF ≥ 1,10 y 5/6 bloques: **ajustar a 0,33 mercado**.
- Si el forward de 0,33 falla pero **0,30** cumple y bate a 0,33 en OOS con IC que excluya 0: **0,30** pasa a primaria.
- Si el operador exige máximo ex-W4 y acepta menos total: **0,34 mercado** es la alternativa (ex-W4 2.803,34; W4 55,28 %; total 6.268,62; OOS 543,30), pero no supera a 0,33 en total/DD.
- Si la original también falla en forward: **ninguna** de las dos está validada; no se debe presentar la reversión como una ganadora, solo como el control menos malo.
- Si la viva consigue fills reales y bate a la original en el ledger ejecutable: revisar el veredicto con esa evidencia, no con `signal_price`.

**Próximo gate:** pre-registrar un forward nuevo de **0,33 mercado vs original vs 0,30** (el lock R33 existente prueba el híbrido, no el mercado), con N80 descriptivo ~5.948 sesiones y los gates de §4.1. Mientras no pase, la base de paper/control es la original.

---

## 6. Verificación y no mutación

El verificador read-only se ejecutó al cierre de este informe:

```text
python reports/cierre_rentabilidad_8765_20261203/verificar_cierre_8765_20261203.py
→ 192 checks, 192 passed, 0 failed, artifacts_unchanged=true, exit 0
```

Incluye recálculo de agregados desde trades crudos para viva y original; identidades de no-fills; contraste next_open/ejecutable; all-in; bootstrap; N80; identidad canónica de las tres fuentes de la original; diff efectivo; TP3 ejecutable; ledger por tipo de orden (mercado/híbrido/límite) para 0,33/0,34/0,30; y hashes antes/después de **17 artefactos de entrada**.

### 6.1 Hashes protegidos (antes = después)

| Artefacto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/valoracion_8765_vs_original_20261203/original_ledger_20261203.json` | `912a1b03f9a94b4c75c067522254bf2f86a8db1fe86b8db4df242ef6f613aeb7` |
| `reports/valoracion_8765_vs_original_20261203/live_capture_20261203.json` | `7dff7ee81363984b52553c9219509be4ca698ad48012bb59149fd83a4130b29e` |
| `reports/valoracion_8765_vs_original_20261203/n80_live_vs_original_20261203.json` | `fc50512f5aa7a452864e8c794d1ef6f1311bd2baa0928b24fb4456c584ad3fb0` |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb58392898f6dea504b4241dafb59b1698329350036034cc3bf18564ac` |
| `reports/reprice_neighborhood_20261203/reprice_neighborhood_20261203.json` | `04b56026774c8d6a1a3162d9d6c238b7b515df386a9ebdb34f8a32779dad10db` |
| `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` | `a2950000de9e3eed408065e47499d262226568f9a38bee99921db5eb785f5112` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/order_type_ledger_20261203/order_type_ledger_20261203.json` | `7039ebf8f89ffc843fbfe9faac2c2b7b45ac8fdf94d711b6f237e4c352027034` |
| `reports/autoloop/audit_fills_retr30_tp30_20261128.json` | `80273a2339703c131cfee2afb7211c82bea484f5d20ab7c524a614c644318b99` |
| `reports/cierre_mision_8765_20261202/comparison_8765_20261202.json` | `12228967b92c39c5ca98c5e76fd1e6523f063137d25b382d659656c7492ce716` |

### 6.2 Controles de no mutación

| Control | Resultado |
|---|---|
| Peticiones HTTP al 8765 | **0**; solo `netstat`/`tasklist` |
| Listener | `127.0.0.1:8765`, PID 16016, activo |
| Reinicio / parada | **No** |
| Escritura de config | **No** |
| Apertura de DB | **No** |
| Órdenes | **0** |
| Holdout H1 | **No usado** |
| Commit | **No**; el árbol ya estaba sucio por cambios previos |
| Artefactos de valoración | **17/17 sin cambios** (`artifacts.unchanged=true`) |

---

## 7. Inconsistencias detectadas (no se inventan cifras)

1. **Hash canónico del informe previo.** El informe canónico cita `d23230b1…` como canónico; no se reproduce con `config_sha256` ni con las serializaciones habituales. El canónico del experimento es **`479d9e35…`** (`live_capture` y DB `experiment_paper`).
2. **9 vs 11 vs 16 hojas del diff.** El informe enumera 9; el diff canónico da **11 cambios efectivos**. El diff crudo da **16 filas** (11 cambiadas + 5 añadidas); las 5 añadidas incluyen 3 inertes (exclusiones vacías, `min_stop=0`), 1 no medida (`retest_depth`) y 1 con efecto (`or_retracement_pct`). No se suman como 16 causas.
3. **TP3 sin ledger ejecutable en el informe canónico.** El informe presenta TP3 como +3.518,16 `next_open` y p 0,0998, sin ledger ejecutable. El audit de fills da **645,62**, PF 1,0704, DD 2.487,12 y **OOS −1.130,34**; 7 no-fills aportan +2.872,54. Se degrada a contraste, no a mejora primaria.
4. **Exclusión horaria sobre otra base.** El dump 11:30–12:30 (+3.340,90, 48 ops) usa `data/config.json` 10/300 (`9bf4f9…`), no la viva 8/300. No es transferible a esta comparación. El forward 11:30–13:30 da p 0,6248 (1×) y 0,5106 (2×).
5. **N80.** El artefacto usa SD muestral y redondea 5.947,2 a 5.948 sesiones; es descriptivo. Un bootstrap de bloques no persistido no cambia la conclusión.
6. **Variantes 0,33/0,34 sin lista de trades.** PF/DD se comprueban por identidad aritmética y coincidencia entre `reprice_retr33_34` y `reprice_neighborhood`, no por recálculo trade a trade. El ledger por tipo de orden sí permite verificar mercado/híbrido/límite, pero no sustituye una lista de trades.
7. **Feed de la original.** El ledger común clasifica con `data/bars.csv` ajustado; la original nativa usa `data/real/...` raw. Es un ledger homogéneo, no una corrida nativa de la original. Revertir en el 8765 no garantiza reproducir +670,14 sin reejecutar en el feed de la viva.
8. **Orden límite 0,33.** Su total 7.219,34 es el mayor, pero OOS 97,28 y 2× OOS 49,06; 98,6 % del total está en W1–W4. Es optimización in-sample de la ejecución, no una mejora forward.
9. **Copia física de la original.** `profiles/backtest_real/config.json` contiene 210/24 y `data/config.json` contiene 10/300; ninguna es la original tal cual. Solo se usan parcheadas y verificadas contra el canónico del lock.

---

## 8. Límites

- **In-sample:** W1–W6 se usaron para seleccionar; W5–W6 no es un holdout virgen. No hay forward ni live.
- **Barras de 1 minuto:** no hay ticks, libro ni microestructura; DD y PF dependen del OHLC.
- **Mercado es un modelo:** asume fill a `next_open` en todas las señales, sin subastas, halts, parciales ni cola. El híbrido es el suelo conservador; el límite es otra orden.
- **Cobertura de las 16 filas:** solo 5 tienen efecto medido; 11 no tienen efecto aislado, son inertes o son datos. No se puede descomponer causalmente la diferencia viva−original.
- **Potencia:** 362 sesiones es corto para un edge de este tamaño; los p-valores de 0,33 vs 0,30/0,34 no son significativos y no corrigen la selección.
- **TP3:** no hay 2× ejecutable; la conclusión se apoya en el 1× ejecutable y el OOS.
- **Original:** el +670,14 es un ledger homogéneo con feed ajustado; no es una corrida nativa con feed raw. La reversión propuesta es de parámetros/control, no una promesa de replicar ese número.

---

## 9. Reproducción

```bash
python reports/cierre_rentabilidad_8765_20261203/verificar_cierre_8765_20261203.py
```

El script es read-only sobre `profiles/live_8765/`, no abre la DB, no llama a la API y no escribe en los artefactos de valoración. Genera/actualiza:

- `reports/cierre_rentabilidad_8765_20261203/cierre_rentabilidad_8765_20261203.json`
- `reports/cierre_rentabilidad_8765_20261203/INFORME_CIERRE_RENTABILIDAD_8765_20261203.md`

**Resultado de la última ejecución:** 192/192 checks OK, 0 fallos, 17/17 artefactos sin cambios, exit 0.

---

## 10. Resumen de una frase

**La config manual del 8765 no es más rentable que la original en el ledger ejecutable: su +1.481,62 en `next_open` se convierte en −806,24 al excluir 9 fills no ejecutables, mientras la original queda en +670,14; por eso la recomendación es revertir a la original como base de paper/control y validar 0,33 mercado en un forward pre-registrado, sin tocar el 8765 ahora.**
