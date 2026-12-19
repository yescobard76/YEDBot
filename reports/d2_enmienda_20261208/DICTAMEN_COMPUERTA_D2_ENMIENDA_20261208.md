# D2 enmendado — compuerta previa de viabilidad económica

**Fecha:** 2026-12-08 · **Alcance:** BTCUSDT USDⓈ-M perpetual, estudio separado del bot MNQ del puerto 8765. **No toca** el 8765, su configuración, su DB ni su proceso. **No reutiliza** la baseline MNQ.

## 0. Resumen ejecutivo

**Veredicto de la compuerta: `NO_VIABLE`.**

El diseño enmendado no puede juntar 20 operaciones en 12 meses y, con la muestra que sí puede juntar, el edge detectable a 80 % de potencia es **2,36 R netos por operación**, mientras el edge OOS observado de referencia es **0,48 R**. No se escribe preregistro. La capa de régimen se formuló después de ver el OOS, así que **no es un prereg limpio**; D2 `atr15` + `slope20` queda **archivado como post-hoc/no elegible** para estas ventanas y este diseño.

Los dos números que deciden:

- **Muestra:** 13 operaciones OOS en 22,965 meses = **0,566 ops/mes**. En 12 meses: **6,8 ops**, no 20. Llegar a 20 requiere **35,3 meses**; con el filtro estimado post-hoc (−25 % de operaciones), **47,1 meses**. Y **20 tampoco alcanza para potencia**: a n=20 el mínimo detectable es **1,25 R**, y detectar el edge observado de 0,48 R exigiría **~124 operaciones / 18,3 años**.
- **Potencia:** con n=7 (el mejor caso, sin recorte del filtro), desviación de 1,90 R y 80 % de potencia, el mínimo detectable es **2,36 R netos/trade** (o **1.105,24 USD netos** en la prueba directa en USD); el OOS observado es **0,48 R / 131 USD**. La relación es **4,9× en R y 8,4× en USD**.

El coste no es el problema principal: **14 USD por round trip de 10k (0,14 %)**, un **4,01 % del ATR diario** y **2,66 % del stop**. El problema es que la señal es demasiado infrecuente y su varianza demasiado alta para la muestra que se puede reunir.

## 1. Restricciones respetadas

- No se reinició el 8765, no se le enviaron órdenes, no se cambió su config ni su DB.
- No se mezcló MNQ con BTC; no se usó la comparación original del 8765.
- No se ejecutó un backtest del filtro ni se barrió sobre 2022–2026: **no se aplicó** a las ventanas viejas. Los trades sellados solo se usan para frecuencia, ATR, coste y desviación (estadística descriptiva). La regla se inspiró en el OOS, por lo que **no es un prereg limpio**; se archiva como post-hoc.
- No se añadieron datos nuevos al árbol BTC (`var/btc_strategy_study` sigue con 66 archivos) ni se gastó en proveedores. La compuerta usa solo archivos locales ya existentes.
- No se modificó ningún informe sellado de `reports/estrategia_btc_20261208/`; se verifica con su manifiesto SHA.
- Sin commit ni push.

## 2. Enmienda propuesta (post-hoc, no ejecutada, no preregistrada)

La mecánica de D2 `atr15` **no se re-optimiza**:

- Tendencia: EMA50 > EMA200 en diario para largo; < para corto.
- Señal: cierre diario > máximo de 20 velas diarias previas (largo); < mínimo (corto).
- Entrada: open 4H de las 04:00 UTC del día siguiente al cierre diario.
- Stop: 1,5 × ATR14 diario.
- Target: 4R. Time stop: 20 días.
- Tamaño de investigación: 10.000 USDT, una posición, 1×.
- Costes: taker 5 pb/lado + slippage 2 pb/lado; funding real 8h.

La capa nueva es **filtro de régimen por pendiente de EMA200**:

```text
slope20(t) = EMA200(t) / EMA200(t-20) - 1
Largo permitido  si slope20(t) > 0
Corto permitido  si slope20(t) < 0
Si slope20(t) = 0, no se opera
```

**Qué régimen excluye:** el mercado lateral o con EMA200 girando/planchada, donde el cruce EMA50/EMA200 y el Donchian diario producen whipsaws. No excluye por volatilidad ni por funding; no hay umbrales alternativos ni barrido.

**Estado de procedencia — importante:** la regla `slope20` se formuló **después** de observar que el lado largo OOS perdía y el corto ganaba. Por tanto **no es una capa declarada a priori** y **no es elegible para un preregistro limpio**. Se documenta como hipótesis post-hoc y se archiva con la familia. Para un prereg futuro, una regla de tendencia tendría que justificarse por teoría estándar sin citar el OOS; este documento no lo hace.

**Por qué esperaría mejorar el OOS (hipótesis post-hoc, no evidencia):** en el OOS sellado, el lado largo perdió **−43,28** y el corto ganó **+1.746,24**. El filtro debería eliminar largos abiertos con la tendencia larga plana o en rollover, que es el patrón que peor paga en un mercado sin dirección. También debería evitar algunos cortos en rebotes con pendiente positiva.

**Efecto esperado (prior post-hoc, no evidencia):**

- **−25 % de operaciones** (rango subjetivo 20–30 %), porque elimina señales contra la pendiente y parte de los whipsaws.
- **−20 % de drawdown máximo** (rango subjetivo 15–25 %), por menos entradas en régimen lateral y por el sizing de riesgo del plan paper.
- **No se espera aumentar el edge por operación**; se espera mejorar la relación retorno/drawdown, no crear retorno de la nada.

Estos porcentajes son **priors post-hoc**, no resultados. No se calculó el filtro sobre 2022–2026; hacerlo sería optimizar sobre las ventanas que el usuario prohibió.

## 3. Datos libres y ventana que exigiría el prereg

Los datos sellados terminan en la última vela completa del **2026-11-30 23:45 UTC**. No hay datos posteriores descargados.

- **Datos libres desde:** **2026-12-01 00:00 UTC**. Todo lo anterior ya se usó en el estudio y no sirve para optimizar.
- **Ventana propuesta, solo si la compuerta hubiera sido `VIABLE`:**
  - **Warmup nuevo:** 2026-12-01 00:00 UTC → 2027-06-30 23:59 UTC (212 días; suficiente para EMA200/ATR14 diarios).
  - **Evaluación:** 2027-07-01 00:00 UTC → 2028-06-30 23:59 UTC (12 meses).
- **Por qué no empezar la evaluación el 2026-12-01:** para no usar ni siquiera el histórico viejo en los indicadores. Un prereg estricto con datos nuevos exige construir EMA200/ATR14 con datos nuevos; eso retrasa la evaluación hasta julio de 2027.
- **Freeze:** si hubiera prereg, se sellaría el documento y el código antes de descargar el primer dato de la ventana. Aquí no se creó porque la compuerta ya falló.

## 4. Compuerta económica

### 4.1 Coste real por round trip

Notional de referencia: 10.000 USDT.

| Componente | Cálculo | USD / 10k | % notional |
|---|---:|---:|---:|
| Fees taker | 5 pb × 2 lados | 10,00 | 0,10 % |
| Slippage | 2 pb × 2 lados | 4,00 | 0,04 % |
| **Fees + slippage** | 14 pb | **14,00** | **0,14 %** |
| Funding OOS (media) | 8h, media de los trades | 8,00 | 0,08 % |
| **Coste total OOS con funding** | | **22,00** | **0,22 %** |
| Funding full (media) | 8h, media de los trades | 25,52 | 0,255 % |
| **Coste total full con funding** | | **39,52** | **0,395 %** |

El funding es una media y puede ser a favor o en contra; el número duro y siempre exigible es **14 USD / 10k por round trip**. Los fees medios observados son 9,94 USD y el slippage implícito 4,06 USD.

### 4.2 ATR y cuánto se come el coste

| Métrica | OOS | Full |
|---|---:|---:|
| ATR14 diario medio | 3,49 % | 3,93 % |
| Stop 1,5 ATR medio | 5,26 % | 5,92 % |
| Coste 0,14 % como % del ATR | **4,01 %** | 3,56 % |
| Coste 0,14 % como % del stop | **2,66 %** | 2,37 % |

El coste es bajo en relación con el movimiento: no explica por sí solo el fallo. En R, el coste es **0,027 R** y el funding OOS **0,015 R**; el total es **0,042 R**. El problema es la muestra y la dispersión, no el peaje.

### 4.3 Frecuencia y muestra

Base descriptiva: 13 trades OOS en 22,965 meses.

| Escenario | Ops/mes | Ops en 12 meses | Meses para 20 |
|---|---:|---:|---:|
| D2 `atr15` sin filtro | 0,566 | **6,79** | **35,33** |
| Con filtro, −25 % ops (prior) | 0,425 | **5,09** | **47,11** |

**No se pueden juntar 20 operaciones en 12 meses.** Ni siquiera el caso sin filtro, que es el más favorable, llega a 7. El diseño enmendado empeora la frecuencia. Un paper de 12 meses no tendría muestra para decidir; 35 meses ya no es un paper razonable para este propósito, y 47 meses menos.

### 4.4 Edge mínimo para 80 % de potencia

Con n=7 (caso optimista: 12 meses sin recorte del filtro), desviación estándar de R = **1,9008**, media OOS = **0,4828 R**, alpha 5 % a dos colas, potencia 80 %:

```text
delta = (t(0,975,6) + z(0,80)) × sd / sqrt(n)
      = (2,4469 + 0,8416) × 1,9008 / sqrt(7)
      = 2,3626 R netos por operación
```

Añadiendo coste y funding: **2,4045 R brutos por operación**, equivalentes a **1.264,35 USD por trade** con el riesgo medio de 525,84 USD (equivalente R-normalizado, no la prueba principal en USD). El OOS observado es **0,48 R netos / 131,00 USD**: el mínimo exigible es **4,9×** el edge observado en R.

**Chequeo directo en USD:** con SD de P&L de 889,21 USD y n=7, el mínimo es **1.105,24 USD netos / 1.127,24 USD brutos por trade**; el OOS medio es **131,00 USD**, es decir **8,4×** por debajo. La media R no ponderada es 0,48 R; la media R ponderada por riesgo es **0,2491 R**, todavía más lejos del umbral. Las tres lecturas (R, USD y R ponderada) fallan.

**A n=20 tampoco se arregla:** con 20 operaciones el mínimo detectable es **1,2473 R netos/trade** (0,48 R observados). Para detectar 0,48 R a 80 % de potencia harían falta **~124 operaciones**, que a 0,566 ops/mes son **219 meses ≈ 18,3 años**. Por eso “esperar 35,3 meses para llegar a 20” no es una salida: 20 operaciones siguen siendo insuficientes.

Esto no dice que el edge sea falso; dice que **7 operaciones no pueden demostrarlo a 80 % de potencia** salvo que el edge sea enorme. La muestra de 12 meses está condenada por diseño.

### 4.5 Condiciones y veredicto

| Condición | Resultado | Número |
|---|---|---|
| 20 ops en 12 meses | **No** | 6,79 ops; 35,3 meses para 20 |
| Edge requerido ≤ edge observado | **No** | 2,36 R requeridos vs 0,48 R observados |
| n=20 suficiente para el edge observado | **No** | 1,25 R requeridos vs 0,48 R observados |
| Coste ≤ 10 % del ATR | Sí | 4,01 % |
| Edge neto observado > 0 | Sí | 0,48 R |
| **Compuerta** | **`NO_VIABLE`** | **muestra y potencia** |

## 5. Archivo de la familia

**No se escribe el preregistro.** La regla del turno es explícita: si la compuerta dice `NO_VIABLE`, se archiva la familia con la razón y el número.

- **Familia archivada:** D2 `atr15` + filtro `slope20` sobre BTCUSDT, ventanas 2022–2026 y diseño de 12 meses. **Post-hoc/no elegible para prereg.**
- **Razón:** 6,8 operaciones esperadas en 12 meses frente a **20 necesarias para la evaluación**; 2,36 R de edge detectable frente a 0,48 R observados. La promoción exigiría **124**; con 20 no se promociona.
- **Qué no se hará:** no se prueba el filtro en 2022–2026, no se barre `slope20`, no se cambia el stop/TP para “arreglar” la muestra, no se reutilizan las ventanas viejas.
- **Qué haría falta para reabrir:** un diseño con más frecuencia **sin volver a D1/D3** (por ejemplo, otra fuente de señal o múltiples mercados, fuera de este alcance), datos nuevos y un preregistro nuevo. Eso no está autorizado en este turno.

Ver `ARCHIVO_D2_ATR15_20261208.md` para el acta corta.

## 6. Plan de paper (condicional; no se activa)

Este plan queda escrito con números porque el usuario lo pidió, pero **no se lanza**: la compuerta es `NO_VIABLE`. No hay proceso de paper, ni API, ni conexión al 8765.

- **Capital:** 10.000 USD de paper.
- **Riesgo por operación:** 1 % de equity = **100 USD**.
- **Notional resultante:** con stop típico OOS de 5,26 %, **1.901 USD**; con el stop máximo observado de 11,92 %, **839 USD**. Tope 1× equity.
- **Stop diario:** −3 % de equity (**−300 USD**) o −2R (**−200 USD**), lo que ocurra primero; no abrir más ese día.
- **Kill switch:** −15 % desde el máximo de equity (**−1.500 USD**); parar y revisar.
- **Rachas:** 3 pérdidas consecutivas → notional a la mitad; 5 → parar.
- **Mínimo de evaluación:** 20 operaciones cerradas; **mínimo de promoción:** 124 (potencia 80 % para 0,48 R).
- **Dónde:** simulador propio de barras con klines públicas, o paper del broker; proceso separado, sin tocar el 8765 y sin claves de live. El simulador debe registrar signal_time, entry, stop, target, exit, fees, funding, equity y motivo de salida.
- **Plazo real:** a 0,566 ops/mes, 20 operaciones son **35,3 meses**; con el filtro, **47,1 meses**. No es un paper de 12 meses.

## 7. Criterio de promoción y archivo definitivo

Se fija antes de operar. No se cambia después de ver resultados.

### 7.1 Para pensar en capital real

**20 operaciones son solo el mínimo de evaluación, no de promoción.** Para pensar en capital real se exige **≥124 operaciones cerradas** (≈18,3 años a 0,566 ops/mes) y **todas** estas condiciones:

1. Neto **> 0** después de fees, slippage y funding.
2. **PF ≥ 1,10**.
3. **Max DD ≤ 15 %** del equity de paper.
4. **Media neta ≥ 0,50 R** por operación.
5. **IC bootstrap 95 % de la media neta R > 0**.
6. Al menos **5 largos y 5 cortos** cerrados; no se promueve una estrategia que solo funcionó en un lado.
7. Sin cambios de reglas, parámetros, tamaño ni ventana durante el paper.
8. Reconciliación independiente de todos los trades contra el simulador/paper del broker.

Si se cumple, solo se autorizaría un **piloto pequeño** (no “live” completo) con el mismo código y límites, y revisión separada. Nada de esto ocurre ahora.

### 7.2 Qué archiva la familia de forma definitiva

- La compuerta actual `NO_VIABLE` **ya archiva** este diseño. No hay prereg.
- En un paper futuro (si otra compuerta lo autorizara): **<20 operaciones a los 36 meses** (no se evalúa), **<124 operaciones a los 36 meses** (no alcanza potencia), **DD > 15 %**, **5 pérdidas consecutivas**, **neto ≤ 0**, **PF < 1,10**, **media < 0,50 R**, **IC95 % ≤ 0**, **<5 largos o <5 cortos**, o cualquier cambio de regla → **archivo definitivo**.
- Archivo definitivo significa: no se re-optimiza sobre esos datos, no se “rescata” cambiando el filtro, no se reutiliza la misma ventana. Una hipótesis nueva exige datos nuevos y un preregistro nuevo.

## 8. Verificación

- `gate_d2_enmienda.py` reproducible; salida `COMPUERTA_D2_ENMIENDA_20261208.json`.
- Prueba de comportamiento: **38 checks, 0 errores**; cada uno de los seis checks se pone falso por separado y el resultado es `NO_VIABLE` con el check fallido nombrado. Con datos reales: 6,79 ops/12 m, 2,3626 R / 1.105,24 USD vs 0,4828 R / 131 USD, ~124 ops / 18,3 años.
- `sha256sum -c` del manifiesto sellado del estudio anterior: **18/18 OK**; no se tocó ningún informe sellado.
- `sha256sum -c` de los datos BTC: **66/66 OK**; el árbol del estudio sigue con los mismos 66 archivos.
- 8765: config `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`, PID 16016, listener `127.0.0.1:8765`; no se reinició.
- No se añadieron datos nuevos al árbol BTC; no se creó ningún `PRE_REGISTRO_D2_ENMIENDA...`.
- Ver `VERIFICACION_D2_ENMIENDA_20261208.txt` para la transcripción y hashes.

## 9. Resumen de cuatro líneas

1. **Compuerta:** `NO_VIABLE`; 6,8 ops en 12 meses vs 20, 2,36 R (1.105,24 USD) exigidos vs 0,48 R (131 USD) observados, y 20 ops aún insuficientes (se necesitan ~124 / 18,3 años).
2. **Ventana exigida:** datos nuevos desde 2026-12-01; warmup 2026-12-01→2027-06-30 y evaluación 2027-07-01→2028-06-30, sin descargar.
3. **Paper:** 10k, 1 % ($100), notional ~1.901 USD típico / 839 USD máximo; stop diario −300/−200 USD; kill −1.500 USD; 3 pérdidas mitad, 5 parada; **20 ops solo para evaluar**.
4. **Promoción:** **≥124 ops**, neto >0, PF ≥1,10, DD ≤15 %, media ≥0,50 R e IC95 %>0; con 20 no se promociona; si no, archivo definitivo. **No se escribe prereg.**
