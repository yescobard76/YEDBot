# Pre-registro A/B forward — sizing fijo 250/cap 2 vs dinámico 1 %/cap 8

**Versión:** 1.0  
**Fecha:** 2026-12-02  
**Hipótesis:** `H-FWD-AB-SIZING-250C2-01`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`, `ab_executed=false`.  
**Lock:** `reports/pre_registro_ab_sizing_fijo_250_cap2_20261202/pre_registro_ab_sizing_fijo_250_cap2_20261202.lock.json`

> Este documento congela **solo el diseño** de un A/B forward pareado de sizing.
> **No** crea perfiles, captura, CSV, DB, replay, backtest, paper ni órdenes;
> **no** consulta el 8765 por HTTP; **no** lee ni escribe su configuración;
> **no** abre ni escribe su DB; **no** reinicia el proceso; **no** ejecuta el
> motor y **no** hace commit. No modifica locks ni documentos previos.
> No autoriza promoción ni LIVE. **No se ejecuta el A/B en este acto.**

---

## 0. Respuesta corta

Se pre-registra un **A/B forward pareado** sobre la estrategia manual viva:

| Brazo | Política de tamaño | Rol |
|---|---|---|
| **D** | dinámico `floor(equity × 1 % / riesgo_contrato)`, cap 8 | control actual |
| **F** | `max(1, min(2, floor(250 / riesgo_contrato)))` | tratamiento fijo 250/cap 2 |

Ambos brazos reciben **la misma señal, el mismo `next_open`, el mismo stop,
el mismo TP y la misma salida**. La **única diferencia** es la política de qty.
El A/B es **pareado y en sombra**: cada señal se evalúa en D y F; no se
randomiza entre señales y no se envían órdenes.

La muestra es un **piloto operativo** de **6 meses o 30 señales pareadas**, lo
que ocurra primero, con mínimo **20** señales. Empieza en la primera sesión
elegible desde **2026-12-03** y termina, como máximo, el **2027-06-02**; si a
esa fecha hay menos de 20 señales, se amplía una sola vez hasta **2027-09-02**.
El piloto está dentro de la ventana 742 y **no es un OOS independiente**: no
puede confirmar superioridad ni promover el sizing fijo.

El **gate del piloto** es práctico, no confirmatorio: `Δnet_1x = F − D ≥ +300
USD`, `PF(F) ≥ 1,25`, `DD(F) ≤ 1.800 USD`, `net(F) > 0`, `Δnet_2x > 0` y
contabilidad completa. **No se usa un p-valor para promover**: con el efecto
histórico, el N80 pareado es ~1.897 señales (~9.536 sesiones), muy por encima
de este piloto. Pasar el piloto solo habilita un **pre-registro confirmatorio
nuevo**; no cambia el 8765.

---

## 1. Pregunta e hipótesis

### 1.1 Pregunta

En señales forward nuevas de la estrategia manual, con el mismo feed,
`next_open` y costes:

> ¿El sizing fijo de **250 USD con cap 2** obtiene un neto pareado superior al
> sizing dinámico actual de **1 % del equity con cap 8**, sin empeorar el DD
> ni la integridad de ejecución, y con el mismo conjunto de fills?

### 1.2 Hipótesis

- **H1 (primaria, piloto):** `Δnet_1x = Σ net(F) − Σ net(D) ≥ +300 USD` al
  final del piloto, con datos completos.
- **H2 (riesgo):** `DD(F) ≤ 1.800 USD` a 1× y `net(F) > 0`; el DD de D se
  reporta, pero no es un gate de superioridad.
- **H3 (robustez de coste):** `Δnet_2x > 0` y `net(F)_2x > 0`.
- **H4 (integridad):** mismas señales, mismos fills, mismos no-fills, qty de F
  siempre en `[1, 2]`, qty de D siempre en `[1, 8]`, y contabilidad 100 %
  conciliada.
- **H0:** falla H1, H2, H3 o H4 con la muestra completa.

No hay hipótesis secundaria que pueda rescatar el resultado. No se declara
ganador por mes, bloque, subgrupo, dirección ni concentración de trades.

### 1.3 Qué NO es este A/B

- **No es confirmatorio:** 30 señales no tienen potencia para el efecto
  histórico; el N80 pareado es ~1.897 señales.
- **No es OOS independiente:** el piloto cae dentro de 742
  (`2026-12-01 → 2029-11-30`); se etiqueta `oos=false`.
- **Puede solaparse con otros forwards de 742:** no reclama exclusividad ni se
  usa como confirmación; para confirmar haría falta una muestra disjunta.
- **No es una prueba de la señal:** no cambia entrada, stop, TP, salida ni
  filtros; solo cambia qty.
- **No es una promoción:** pasar el piloto no autoriza config, motor ni LIVE.
- **No incluye la original:** el brazo original no entra en este A/B; la
  comparación con la original es histórica y queda fuera.

---

## 2. Diseño A/B

### 2.1 Brazos congelados

| Campo | D — control dinámico | F — tratamiento fijo |
|---|---|---:|
| `strategy` | manual viva 8/300/210/24, TP2, `or_retracement`/`touch` | idéntica |
| `execution.fill_model` | `next_open` | `next_open` |
| `risk.max_sl_ticks` | 300 | 300 |
| `risk.max_trades_per_day` | 3 | 3 |
| `risk.max_concurrent_positions` | 1 | 1 |
| `risk.risk_per_trade_pct` | 1,0 | 1,0 (no se usa para qty fija) |
| `risk.max_contracts` | **8** | **2** |
| `mode` | `paper`/sombra | `paper`/sombra |
| `live.live_enabled` | `false` | `false` |
| Capital inicial simulado | **25.000 USD** | **25.000 USD** |

**Diferencia exacta D → F:** solo la política de qty y el cap. No cambia
ninguna otra clave. No se prueba `retr30`, TP3, stop 200, filtros horarios,
stop-or-ratio, límite pasivo ni ninguna combinación.

### 2.2 Fórmulas

```text
riesgo_contrato = max(abs(meta.signal_entry − stop) / 0.25, 1.0) * 0.50
qty_D = max(1, min(8, floor(equity_D * 0.01 / riesgo_contrato)))
qty_F = max(1, min(2, floor(250.0 / riesgo_contrato)))
```

`riesgo_contrato` usa `meta.signal_entry` y `stop` sin redondear.
`meta.stop_ticks` es solo diagnóstico y **no** se usa para sizing.

La equidad de D empieza en **25.000 USD** y se actualiza con el PnL neto
realizado de D después de cada operación cerrada; no se reinicia por ventana.
F no depende de la equidad: usa 250 USD fijos y cap 2. Los dos brazos no
comparten capital: cada uno tiene su propia curva sombra.

### 2.3 Asignación y emparejamiento

- **Pareado, no aleatorizado:** cada señal manual válida se evalúa en D y F.
- **Misma entrada/salida:** el fill `next_open`, el stop y el TP son los
  mismos; la qty no altera el fill en este modelo.
- **Misma sesión:** si una señal no llena, es no-fill en ambos brazos; no se
  imputa y no se convierte en trade.
- **Una señal = una fila pareada**; si hay varias señales en una sesión, se
  procesan en orden de entrada y la equidad de D se actualiza tras cada cierre.
- **Sin órdenes reales:** es un A/B de sombra, no una asignación de capital.

### 2.4 Costes

| Régimen | Comisión/lado | Slippage/lado | Ida y vuelta por contrato | Uso |
|---|---:|---:|---:|---|
| **1×** | 0,62 USD | 1 tick | **2,24 USD** | primario |
| **2×** | 1,24 USD | 2 ticks | **4,48 USD** | robustez obligatoria |

`net = (exit_price − entry_price) × signo × 2,00 × qty − coste_ida_vuelta × qty`.
El 2× duplica comisión y slippage, no el precio ni el tamaño. Los dos brazos
usan el mismo régimen y las mismas señales en cada corrida.

> El plan histórico usa 1,24 USD/contrato; el A/B usa la convención del
> proyecto de **2,24 USD** a 1×. Por eso las cifras históricas de referencia se
> reportan por separado y no se mezclan con el gate.

---

## 3. Muestra y duración

| Elemento | Regla |
|---|---|
| Inicio | primera sesión elegible desde **2026-12-03** |
| Fin ordinario | **2027-06-02** o la **30.ª señal pareada**, lo que ocurra primero |
| Mínimo | **20 señales pareadas**; no se analiza eficacia antes |
| Extensión única | si al 2027-06-02 hay <20, hasta **2027-09-02** o 20 señales |
| Cierre por muestra | al llegar a 30 señales pareadas, aunque sea antes de 2027-06-02 |
| Unidad | señal manual pareada con fill en ambos brazos |
| No-fills | se cuentan y concilian; no se imputan |
| Sesión incompleta | no cuenta; no se imputa |
| Ventana | dentro de 742; `oos=false`; **no confirmatorio** |
| Datos prohibidos | W1–W6, H1, 2024, burn-in y trades históricos reutilizados |

Si al 2027-09-02 hay menos de 20 señales pareadas, el estado es
`INCONCLUSO`; no se amplía otra vez y no se promociona.

---

## 4. Métricas

### 4.1 Primaria

- **`Δnet_1x = Σ net(F) − Σ net(D)`** en USD, al final del piloto.
- Es la única métrica primaria. No se cambia por subgrupo ni por ventana.

### 4.2 Secundarias obligatorias

| Bloque | Métricas |
|---|---|
| Neto | `net(D)`, `net(F)`, `Δnet` a 1× y 2× |
| Riesgo | PF, DD, expectancy, win rate, avg win/loss de cada brazo |
| Tamaño | qty total/media/máxima, contratos por trade, violaciones de cap |
| Riesgo planificado | media/máximo de `riesgo_contrato × qty`; riesgo total |
| Ejecución | señales, fills, no-fills, fill rate, IDs pareados |
| Costes | comisiones totales, neto 2×, sensibilidad a coste |
| Distribución | delta medio/mediano por señal, top-3 share, mejor/peor trade |
| Incertidumbre | bootstrap pareado 95 % **descriptivo**, sin p de promoción |

El bootstrap es por sesión, bloque 5, 10.000 réplicas, semilla `20261202`,
mínimo 9.500 réplicas válidas. Con 30 señales es **descriptivo**, no un test
confirmatorio.

### 4.3 Lo que no se usa como gate

- p-valor, potencia, intervalos de confianza como criterio de promoción.
- Win rate, expectativa, número de trades, bloques positivos o top-3 como
  gates independientes.
- Cualquier subgrupo, mes o dirección.

---

## 5. Gates del piloto

| Gate | Umbral | Régimen |
|---|---|---:|
| `Δnet_1x = F − D` | **≥ +300 USD** | 1× |
| `net(F)` | **> 0** | 1× y 2× |
| `PF(F)` | **≥ 1,25** | 1× |
| `DD(F)` | **≤ 1.800 USD** | 1× |
| `Δnet_2x` | **> 0** | 2× |
| Contabilidad | 100 % de señales/fills/no-fills conciliados | 1× y 2× |
| Caps | F siempre 1–2; D siempre 1–8 | 1× y 2× |
| Emparejamiento | mismos IDs, mismos fills, mismos no-fills | 1× y 2× |

Los gates son **del piloto**, no una prueba de superioridad. El umbral +300
USD es una exigencia práctica; el efecto histórico a coste 2,24 es +513,70 en
72 señales, pero el piloto de 30 señales solo espera ~+214 USD si se mantiene
la media. No se baja el umbral después de ver el resultado.

### 5.1 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | todos los gates, muestra completa, 2× completo | habilita un pre-registro confirmatorio nuevo; **no** promociona |
| **NO_CONFIRMADO** | muestra completa, sin violación de integridad, pero falla al menos un gate | no se adopta; no se alarga para rescatar |
| **DESCARTA** | `Δnet_1x ≤ 0`, o `net(F) ≤ 0`, o `DD(F) ≥ 2.000` | se retira el sizing fijo; no se rescata |
| **INCONCLUSO** | <20 señales, falta 2×, datos/contabilidad incompletos | no se adopta; no se amplía |
| **ANULA** | cambio de config/feed/coste, muestra compartida **para confirmación** (el solapamiento operativo con 742 ya está declarado), análisis múltiple, violación de caps o de emparejamiento | se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO > PASA_A_CONFIRMATORIO`.

---

## 6. Criterios de parada

| Tipo | Regla | Efecto |
|---|---|---|
| **Seguridad** | DD de D o F **≥ 2.000 USD** en 1× o 2× | parar captura; no promocionar; documentar |
| **Futilidad** | a las 20 señales, `Δnet_1x ≤ −500` y `PF(F) < 1,0` | parar; no promocionar; no rescatar |
| **Integridad** | deriva de config/código/feed/coste, falta de sesión, fill no pareado, no-fill huérfano/duplicado, qty fuera de cap | parar; `ANULA` o `INCONCLUSO` |
| **Tiempo/muestra** | 30 señales o 2027-06-02, lo primero; mínimo 20; extensión única a 2027-09-02 | análisis final una vez |
| **Éxito temprano** | **no permitido** | no se para por un resultado positivo antes del final |

Solo hay **una mirada intermedia** a las 20 señales, y es para seguridad o
futilidad, no para eficacia. No se cambia el umbral, la muestra, el coste, el
feed ni los brazos después de iniciar.

Si hay parada de seguridad o futilidad, no se reinicia el A/B con la misma
muestra; cualquier intento posterior requiere un pre-registro nuevo.

---

## 7. Regla de no promoción

**Ningún resultado de este A/B promociona el sizing fijo a producción.**

- `PASA_A_CONFIRMATORIO` solo habilita un **nuevo pre-registro confirmatorio**
  con muestra independiente y N80 adecuado.
- No se cambia `profiles/live_8765`, `RiskManager`, la config, la DB, el motor
  ni el proceso.
- No se envían órdenes, no se activa LIVE y no se reasigna capital.
- No se implementa `fixed_risk_usd=250` en producción en este acto.
- No se reutiliza la muestra del piloto como confirmación.
- No se promociona por un p-valor, un bloque, un mes o un subgrupo.
- Cualquier promoción futura requiere: pre-registro confirmatorio, muestra
  disjunta, gates cumplidos y aprobación explícita del usuario.

---

## 8. Potencia y límites

### 8.1 Referencia histórica (in-sample, no gate)

| Dato | Valor |
|---|---:|
| Señales manuales históricas | 72 |
| `Δnet` pareado a coste 1,24 (plan) | **+433,70 USD** |
| `Δnet` pareado a coste 2,24 (A/B) | **+513,70 USD** |
| Delta medio por señal a 2,24 | **+7,1347 USD** |
| Desviación típica pareada | **110,9124 USD** |
| t pareada aproximada | **0,546** |
| N80 pareado | **1.896,77 ≈ 1.897 señales** |
| Sesiones equivalentes | **≈ 9.536** |
| Duración aproximada | **≈ 37,8 años** a 252 sesiones/año |

El N80 es una aproximación normal con α bilateral 5 % y potencia 80 %, usando
el efecto y la dispersión históricos. No es una garantía. El piloto de 30
señales es ~1,6 % del N80: **no puede confirmar** el efecto; solo criba.

### 8.2 Lo que no se puede concluir

- No se puede afirmar que el sizing fijo sea superior con 30 señales.
- No se puede interpretar un fallo del piloto como prueba de que el efecto sea
  cero; el intervalo es demasiado ancho.
- No se puede usar el piloto como OOS: está dentro de 742.
- No se puede comparar con la original en este A/B; no es un brazo.
- No se puede cambiar el sizing ni la config con el resultado del piloto.
- No se puede afirmar significación estadística: no hay p de promoción.
- No se puede afirmar que el efecto histórico se repita: es in-sample.

---

## 9. Fase 0 necesaria (no ejecutada)

Nada de esto se hace en este acto:

1. Implementar en el arnés una política de qty `fixed_risk_usd=250`, cap 2,
   **sin** cambiar `RiskManager` de producción ni la config viva.
2. Materializar D y F en perfiles de sombra nuevos e inmutables, con
   `paper`, `live=false`, `next_open`, mismo feed y mismos costes.
3. Verificar que D→F solo cambia qty/cap; que la equidad de D se actualiza
   solo con PnL realizado y que F no depende de la equidad.
4. Tests sintéticos de fórmula, caps, costes 1×/2×, no-fills, emparejamiento y
   bootstrap determinista.
5. Snapshot de código/config/hashes y preflight de captura.
6. Solo entonces se podría iniciar el A/B. Sin fase 0, `can_execute=false`.

---

## 10. Integridad de este acto

- No se consultó el 8765 por HTTP.
- No se abrió ni escribió la DB del 8765.
- No se leyó ni escribió su configuración.
- No se reinició, paró ni reconfiguró el proceso.
- No se ejecutó el motor.
- No se creó captura, perfil, CSV, DB, replay, paper ni orden.
- No se ejecutó el A/B, ni siquiera en sombra.
- No se modificó ningún lock ni documento previo.
- Los únicos archivos nuevos están en
  `reports/pre_registro_ab_sizing_fijo_250_cap2_20261202/`.
- No hay commit.

**Estado final:** `pre_registered_not_executed`, `can_execute=false`,
`ab_executed=false`. No hay autorización para ejecutar, promover ni cambiar
el 8765.

---

## 11. Trazabilidad

| Elemento | Fuente |
|---|---|
| Sizing dinámico 1 %/cap 8 y fijo 250/cap 2 | `reports/paso7_20261201/PRE_REGISTRO_PASO7_20261201.md`; `reports/plan_mejoras_manual_comun_8765_20261202/PLAN_MEJORAS_MANUAL_COMUN_8765_20261202.md` |
| Delta histórico +433,70 y bloque común | `reports/descomposicion_comun_8765_20261202/DESCOMPOSICION_COMUN_8765_20261202.md`; JSON de descomposición |
| Fórmula exacta `signal_entry − stop` | `reports/paso7_20261201/run_paso7_20261201.py`; `PRE_REGISTRO_PASO7_20261201.md` |
| Precedente de sizing 1 %/2 (P1-F) | `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.md` |
| Ledger de 72 señales | `reports/autoloop/improvement_proposals_20261126.json` |
| Original establecida | fuera de este A/B; no es un brazo |

### Hashes de referencia

| Artefacto | SHA-256 |
|---|---|
| `reports/autoloop/improvement_proposals_20261126.json` | `0ed9a1bee144872813f33dce56ad8cdf6240e45e5bbf4395271dee94944cdf73` |
| `reports/plan_mejoras_manual_comun_8765_20261202/PLAN_MEJORAS_MANUAL_COMUN_8765_20261202.md` | `88800af27ae3f692b13b9dd17532a475c1a919222878f4177ad0a89936dc08cb` |
| `reports/plan_mejoras_manual_comun_8765_20261202/plan_mejoras_manual_comun_8765_20261202.json` | `7a6ba93b43c822047c2fd64c8b428f3802f741baff2330b03d7df05f16017304` |
| `reports/descomposicion_comun_8765_20261202/DESCOMPOSICION_COMUN_8765_20261202.md` | `9ef29b263f7730fb8b89b534a733e280686e2b48f13589a67135666dc90eefc4` |
| `reports/descomposicion_comun_8765_20261202/descomposicion_comun_8765_20261202.json` | `029a99d470e2239c6198476ad0910d90397ce6f22800a8f740325526ee8b5a69` |
| `reports/paso7_20261201/PRE_REGISTRO_PASO7_20261201.md` | `c7f64b2b6d3c613ec66265e60143891e476fca00a82ebb5fe71bffca9f183556` |
| `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.md` | `b815ec71bee042d54c2fc9389e58c20bc4cf3069845453fce70c5564e6a60f9b` |
