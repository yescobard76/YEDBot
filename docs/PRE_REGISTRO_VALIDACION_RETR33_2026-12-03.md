# Pre-registro de validación forward de 0,33 — rejilla 0,28–0,34, ledger ejecutable y regla de parada

**Versión:** 1.0  
**Fecha:** 2026-12-03  
**Hipótesis:** `H-FWD-GRID33-01`  
**Lock:** `docs/pre_registro_validacion_retr33_20261203.lock.json`  
**Estado:** `pre_registered_not_executed` — **no ejecutado**, `can_execute=false`.

> Este documento congela **solo el diseño** de una validación forward de
> `or_retracement_pct=0,33`. **No** crea datos, perfiles, ventana, captura, CSV,
> DB, replay, backtest ni forward; **no** consulta el 8765; **no** toca su
> configuración, su DB, `data/`, H1, la ventana de 742, W1–W6, 2024 ni el
> burn-in. **No** modifica ningún lock o documento previo y **no** autoriza
> promoción ni LIVE. El único efecto de este acto son este documento y su lock.

---

## 0. Respuesta corta

Se pre-registra una validación prospectiva de **0,33** dentro de la rejilla
histórica **0,28–0,34** (paso 0,01), con **ledger ejecutable** y **regla de
parada**. La muestra es el forward **post-742** ya definido en
`pre_registro_retr30_20261130`: warm-up `2029-12-03 → 2029-12-14`, primera
sesión `2029-12-17`, **1.287 sesiones evaluables** y 6 bloques de
214/215/214/215/214/215 sesiones.

El diseño ejecuta **ocho brazos** sobre una sola captura y replays offline:
los siete umbrales de la rejilla más la referencia viva `0,382`, todos con
`next_open`, `paper` y `live=false`. El contraste primario es
**`Δnet(0,33 − 0,30)` a 1× ejecutable**; `0,34` es contraste de robustez y
`0,382` es la referencia de despliegue. Las otras cuatro celdas de la rejilla
son descriptivas y **no pueden promocionarse** aunque superen a 0,33.

La evidencia histórica que motiva el diseño es **in-sample**:

| Brazo | Señales | Ops ejecutables | Neto ejecutable 1× | PF | DD | OOS | W4 % del neto | At-fill / later |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `0,30` | 68 | 64 | **3.200,96** | 1,4978 | 1.913,68 | +610,04 | 112,02 % | 776,44 (41) / 2.424,52 (23) |
| `0,33` | 72 | 65 | **4.406,18** | 1,6575 | 1.724,38 | +509,28 | 85,86 % | 4.287,92 (54) / 118,26 (11) |
| `0,34` | 73 | 65 | **3.748,36** | 1,5840 | 1.809,62 | +543,30 | 82,99 % | 1.857,50 (49) / 1.890,86 (16) |

`Δnet(0,33 − 0,30)` histórico = **+1.205,22 USD**, IC95 %
**[−747,03; +3.619,55]**, p bilateral **0,2754**. `Δnet(0,33 − 0,34)` =
**+657,82 USD**, IC95 % **[−1.053,74; +2.483,46]**, p bilateral **0,475**.
Ninguno es significativo. La ventaja de 0,33 sobre 0,34 es casi toda W4:
+672,56 en W4 y **−14,74 ex-W4**.

**Conclusión de diseño:** 0,33 es la hipótesis primaria por máximo puntual,
pero el forward de 1.287 sesiones **no está potenciado al 80 %** para el
delta histórico. La proyección normal da **~53 % de potencia**, un MDE de
**~1.655 USD** y un N80 de **~2.427 sesiones**. Por eso este plan es un
**pilot prospectivo con parada por futilidad**, no una confirmación
definitiva. Un PASS habilita un nuevo pre-registro confirmatorio; no adopta
nada.

---

## 1. Pregunta, hipótesis y familia de contrastes

### 1.1 Pregunta

En una muestra forward nueva, disjunta de todos los datos usados, con el
mismo feed, el mismo `next_open`, los mismos costes y el ledger ejecutable:

> ¿`0,33` obtiene más neto que `0,30` —la única palanca que cambia es el
> retroceso—, conserva el riesgo y la calidad, y sigue batiendo a la
> referencia viva `0,382`?

### 1.2 Hipótesis

- **H1 (primaria):** `Δnet_1×(0,33 − 0,30) > 0`, con p unilateral de
  bootstrap **< 0,025** y límite inferior del IC95 % **> 0**.
- **H2 (despliegue):** `net_1×(0,33) > 0` y `Δnet_1×(0,33 − 0,382) > 0` en
  el punto estimado.
- **H3 (riesgo/calidad):** `DD(0,33) ≤ 2.000` en 1× y 2×; `net_2× > 0`;
  `PF ≥ 1,10`; expectancy > 0; `drop-best-3 > 0`; at-fill-only > 0; top
  trade ≤ 50 %.
- **H4 (robustez):** 0,33 positivo en **5/6 bloques**; **4/6 bloques con
  Δ > 0**; W4 **≤ 70 %** del neto; la rejilla no es frágil (al menos 4/7
  celdas positivas y 0,33 no es la única positiva).
- **H0:** `Δnet_1× ≤ 0`, p ≥ 0,025, IC que incluye cero, fallo de riesgo o
  calidad, o muestra incompleta. No se promociona “el que menos pierde”.

### 1.3 Familia y multiplicidad

| Contraste | Papel | Alfa |
|---|---|---:|
| `0,33 − 0,30` neto ejecutable 1× | **primario confirmatorio** | 0,025 unilateral |
| `0,33 − 0,382` neto ejecutable 1× | secundario de despliegue, **descriptivo** | sin alfa |
| `0,34 − 0,33` neto ejecutable 1× | contraste descriptivo | sin alfa |
| Cada celda de la rejilla vs 0,30 | descriptivo | sin alfa |
| `0,33` vs original histórica | contexto, no forward | sin alfa |

No hay Holm: **solo hay un contraste confirmatorio**. El secundario de
despliegue es descriptivo y no se usa para rescatar el primario. Las otras
celdas de la rejilla tampoco son contrastes confirmatorios y no se
promocionan.

**Justificación del control:** 0,30 es el lock pre-registrado más cercano y
difiere de 0,33 en una sola clave. La original canónica `C` (5/200/150/12,
TP 3R, `or_mid`/`close`) **no es un brazo forward**: cambia nueve hojas y su
comparación histórica ya está documentada. Mezclarla en el forward
convertiría el contraste de una palanca en un contraste de paquete.

---

## 2. Evidencia histórica y límites

### 2.1 Rejilla 0,28–0,34: all-record 1×/2×

Fuente: `reports/dictamen_8765_20261202/retr_neighborhood_20261202.json`
(hash `f5346857…`). Son 362 sesiones W1–W6, `next_open`, sin holdout.

| Umbral | Neto 1× | Neto 2× | OOS 1× | W4 % del neto 1× | Ejecutable 1× |
|---:|---:|---:|---:|---:|---:|
| 0,28 | 3.521,18 | 3.218,86 | +141,46 | 102,51 % | no medido |
| 0,29 | 4.185,24 | 3.869,98 | +779,72 | 87,26 % | no medido |
| 0,30 | 4.291,10 | 3.951,70 | +610,04 | 83,56 % | 3.200,96 |
| 0,31 | 5.910,48 | 5.541,46 | +484,30 | 68,54 % | no medido |
| 0,32 | 6.168,82 | 5.777,64 | +77,80 | 66,46 % | no medido |
| 0,33 | 6.429,92 | 6.146,82 | +509,28 | 64,35 % | 4.406,18 |
| 0,34 | 6.268,62 | 5.863,74 | +543,30 | 55,28 % | 3.748,36 |

**No mezclar lentes.** La columna “W4 %” de esta tabla es all-record; la
tabla ejecutable de §0 usa la lente ejecutable y da 112,02 % / 85,86 % /
82,99 % para 0,30 / 0,33 / 0,34. El ledger ejecutable de 0,28, 0,29, 0,31 y
0,32 **no está medido**; el forward lo medirá. No se imputa.

### 2.2 Lo que la evidencia permite y no permite

- **Permite** elegir 0,33 como hipótesis primaria y 0,34 como contraste de
  robustez; también fijar la rejilla antes de ver el forward.
- **No permite** declarar 0,33 confirmado: W1–W6 se usaron para seleccionar,
  W5–W6 no es holdout virgen, el p 0,2754 no sobrevive a la selección y la
  ventaja sobre 0,34 es W4-dependiente.
- **No permite** comparar 0,33 con la original en la misma muestra forward:
  la original es un backtest histórico, no una cuenta viva, y su ledger
  ejecutable (+670,14) no se reejecutó con el haircut all-in.
- **No permite** usar el 2× all-record como si fuera ejecutable. El 2×
  ejecutable se mide en el forward.

### 2.3 Contexto de misión

La viva nativa (`signal_price`) muestra 4.550,66, pero su ledger ejecutable
`next_open` es **−806,24** (63 ops, PF 0,9080, DD 2.676,36). La original
histórica es **+670,14** ejecutable (37 ops, PF 1,1348, DD 1.967,82). El
delta viva−original ejecutable es **−1.476,38** (p 0,4960). 0,33 ejecutable
histórico es **+4.406,18**, **+5.212,42** sobre la viva y **+3.736,04** sobre
la original. Son cifras in-sample y no se usan como confirmación.

---

## 3. Rejilla forward congelada

### 3.1 Celdas y brazos

La rejilla es exactamente:

```text
G = {0,28; 0,29; 0,30; 0,31; 0,32; 0,33; 0,34}
```

Se ejecutan las siete celdas más la referencia viva `0,382`:

| Brazo | `or_retracement_pct` | Papel | Confirmatorio |
|---|---:|---|---|
| `R28` | 0,28 | borde inferior | no, descriptivo |
| `R29` | 0,29 | vecino | no, descriptivo |
| `R30` | 0,30 | **control** | sí, como control |
| `R31` | 0,31 | vecino | no, descriptivo |
| `R32` | 0,32 | vecino | no, descriptivo |
| `R33` | 0,33 | **tratamiento primario** | sí |
| `R34` | 0,34 | **contraste de robustez** | no, descriptivo |
| `L382` | 0,382 | referencia viva | no, gate de despliegue |

Todos comparten la misma configuración y el mismo feed; la **única**
diferencia es `strategy.or_retracement_pct`. No se prueba `tp30`, filtros
horarios, sizing, contratos, stops ni ninguna combinación.

### 3.2 Reglas de la rejilla

1. La rejilla se fija **antes** de la primera captura; no se añaden ni se
   quitan celdas después.
2. 0,33 es la única celda confirmatoria. 0,30 es su control. 0,34 es un
   contraste pre-especificado, no un segundo intento.
3. Si 0,33 falla y 0,34 parece mejor, **0,34 no se promociona** desde este
   trial; exigiría un pre-registro nuevo y una muestra limpia.
4. Las celdas 0,28, 0,29, 0,31 y 0,32 son un mapa de robustez; no tienen alfa
   propio ni pueden rescatar el primario.
5. El orden de los brazos no cambia el análisis; no hay “mejor celda” ni
   selección por subgrupo, bloque o mes.

### 3.3 Diferencia exacta entre R33 y R30

Después del override común (`next_open`, `paper`, `live=false`, feed común),
R33 y R30 difieren en **una sola clave**:

```text
strategy.or_retracement_pct: 0,30 → 0,33
```

No hay otra diferencia de estrategia, riesgo, ejecución, feed, ventana,
cooldown, ORB, SMT o sizing.

---

## 4. Ledger ejecutable

### 4.1 Ledger primario 1×

El endpoint primario es el **neto ejecutable 1×** de cada brazo:

```text
ledger = next_open − never_fillable_before_exit
```

Reglas, idénticas a `reprice_retr33_34_20261202`:

- Nivel de entrada: `meta.signal_entry`.
- Largo llena si `low <= level`; corto si `high >= level`.
- Ventana de llenado: `entry_ts` y `entry_ts+60 … exit_ts+60`.
- Si nunca llena antes de la salida, la señal **se elimina**; no se imputa ni
  se convierte en trade.
- P&L por trade: `(exit − next_open) × dirección × qty × 2,0 − fees`.
- Comisión base: **0,62 USD/contrato/lado**; slippage base: **1 tick**.
- Capital de referencia: **25.000 USD por bloque**, sin arrastrar equity
  entre bloques; el neto total es la suma de los seis bloques; el DD es el
  máximo DD de bloque.
- No se re-simula el motor para el ledger: se aplica el clasificador a las
  señales y barras del forward de cada brazo.

### 4.2 Sensibilidades obligatorias

| Lente | Definición | Uso |
|---|---|---|
| **1× ejecutable** | 0,62/lado, 1 tick, no-fills fuera | **primario** |
| **2× ejecutable** | 1,24/lado, 2 ticks, mismos fills | gate de costes y DD |
| **All-in** | latencia 1 barra + slip 2 ticks + MOC 2 ticks + 1,24/lado | gate de estrés |
| **At-fill-only** | solo `fillable_at_fill_bar`; excluye `fillable_later` | gate de dependencia de fills |
| **Next-open all** | todos los trades, sin haircut | contexto, no primario |

El 2× no cambia las señales ni el tamaño; solo comisiones y slippage. El
all-in se aplica sobre los fills conservados. El at-fill-only responde a una
pregunta distinta: si la ventaja desaparece al excluir los fills posteriores,
el edge depende de una fillibilidad que el forward debe reproducir.

### 4.3 Contabilidad de no-fills

Cada señal del forward debe quedar clasificada como:

- `fillable_at_fill_bar`,
- `fillable_later`,
- `never_fillable_before_exit`.

La suma debe ser 100 % de las señales, con **0 imputadas** y **0 conversiones
artificiales**. Un no-fill no es un trade perdedor ni un trade ganador: se
excluye del ledger ejecutable y se reporta su P&L potencial solo como
contexto.

---

## 5. Holdout limpio

### 5.1 Ventana

Se usa el forward **post-742**, ya definido en
`reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json`:

| Elemento | Regla |
|---|---|
| Warm-up | `2029-12-03 → 2029-12-14`, excluido |
| Primera sesión objetivo | `2029-12-17` |
| Fin | cierre de la **1.287.ª** sesión elegible |
| Sesiones | **1.287** |
| Bloques | 214 / 215 / 214 / 215 / 214 / 215 |
| Rolls | excluidos y no contados |
| Festivos | excluidos |
| Sesión incompleta | no cuenta, no se imputa |
| Burn-in | `2026-11-23 → 2026-11-30`, excluido |

La regla de fin es por **conteo de sesiones elegibles**, no por fecha. El
conteo se cierra una vez; no se añaden sesiones después de 1.287.

### 5.2 Por qué es limpio

La ventana empieza **después** del cierre de la ventana de 742
(`2026-12-01 → 2029-11-30`) y no reutiliza:

- W1–W6 (`2025-01-10 → 2026-06-30`), usados para seleccionar;
- H1 (`2026-07-01 → 2026-10-30`), sellado y no leído;
- 2024, reservado por otra hipótesis;
- burn-in (`2026-11-23 → 2026-11-30`);
- la ventana de 742, reservada por el plan de tres brazos.

**No hay holdout limpio antes de `2029-12-17`.** Cualquier ventana anterior
reutiliza 742, H1, W1–W6 o 2024. Si se quiere una respuesta antes, solo puede
ser exploratoria y no confirmatoria; no se autoriza con este lock.

### 5.3 Relación con los locks existentes

| Lock | Relación |
|---|---|
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` | Usa 742, muestra **disjunta**. No se toca; ambos pueden ejecutarse por separado. |
| `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | Usa **la misma** ventana post-742 y N80 1.287. Este plan **lo sustituye para ejecución**; no edita su archivo. El brazo 0,30 se conserva y su contraste R30−L pasa a secundario/descriptivo. |
| `reports/autoloop/pre_registro_forward_retr30_20261128.lock.json` | v1.0, ya `superseded_by` el lock del 30; no se usa. |
| Cualquier otro lock sobre post-742 | **ANULA** si consume la misma muestra; solo una ejecución. |

La sustitución es de **ejecución**, no de contenido: el lock de `retr30` sigue
intacto y su hash se conserva. La hipótesis R30−L no desaparece; se reporta
como secundaria/descriptiva, sin alfa propio.

---

## 6. Muestra, potencia y proyección

### 6.1 Tamaño y operaciones esperadas

La muestra es fija: **1.287 sesiones**. Las operaciones esperadas, usando la
tasa histórica de señales por 362 sesiones y sin promesa de estacionariedad:

| Brazo | Señales históricas | Señales esperadas en 1.287 |
|---|---:|---:|
| R28 | 68 | ~241,8 |
| R29 | 67 | ~238,2 |
| R30 | 68 | ~241,8 |
| R31 | 71 | ~252,4 |
| R32 | 74 | ~263,1 |
| R33 | 72 | ~256,0 |
| R34 | 73 | ~259,6 |
| L382 | 72 | ~256,0 |

Para el ledger ejecutable se esperan ~228–231 ops en R30/R33/R34, muy por
encima del mínimo de 60. El mínimo es un gate de integridad, no una regla
para alargar o acortar la muestra.

### 6.2 Proyección de potencia

Con el efecto y el IC históricos de `0,33 − 0,30` ejecutable:

```text
efecto histórico       = +1.205,22 USD
IC95 %                 = [−747,03; +3.619,55]
SE implícita           = 1.113,94 USD
SE a 1.287 sesiones    = 590,78 USD
MDE (80 %, α=0,025)    = 1.655,13 USD
Potencia al efecto     = 53,19 %
N80                    = 2.427,23 sesiones (~9,8 años)
```

Es una **aproximación normal** a partir de la SE implícita del IC bootstrap,
no una medida ni una garantía. La conclusión es incómoda pero necesaria: con
1.287 sesiones este plan **no está potenciado al 80 %** para el delta
histórico. Un resultado positivo sería evidencia, no confirmación
definitiva; un resultado negativo no probaría que el edge no existe.

**No se cambia la muestra para buscar potencia.** Si se exigiera 80 %, harían
falta ~2.427 sesiones, fuera del alcance de este lock. El plan asume la
limitación y usa una regla de futilidad para no gastar 5,2 años en una
dirección ya poco prometedora.

### 6.3 Lo que no se calcula

No se calcula N80 para `0,34 − 0,33` ni para las celdas descriptivas: el
efecto 657,82 tiene IC [−1.053,74; +2.483,46] y sería aún menos potente. No se
presenta como confirmatorio. Tampoco se recalcula la potencia del plan de tres
brazos; su MDE (~10.154 USD para L−C a 742 sesiones) no se hereda.

---

## 7. Gates y decisión

### 7.1 Gates congelados

| Gate | Regla | Régimen |
|---|---|---|
| Primario | `Δnet(R33 − R30) > 0`, p unilateral < 0,025, IC95 % inferior > 0 | 1× ejecutable |
| Despliegue | `net(R33) > 0` y `Δnet(R33 − L382) > 0` en el punto | 1× ejecutable |
| Riesgo | `DD(R33) ≤ 2.000` | 1× y 2× |
| Costes | `net_2×(R33) > 0` | 2× |
| Calidad | `PF ≥ 1,10`, expectancy > 0, `drop-best-3 > 0`, top trade ≤ 50 % | 1× |
| Fills | `at-fill-only(R33) > 0` | 1× |
| Concentración | W4 ≤ 70 % del neto; 5/6 bloques con neto > 0; 4/6 bloques con Δ > 0 | 1× |
| Rejilla | ≥ 4/7 celdas con neto > 0; R33 no es la única positiva; R32 y R34 no ambas negativas | 1× |
| Integridad | 1.287 sesiones, 2× completo, no-fills 100 % conciliados, ≥ 60 ops/brazo | ambos |

El DD es **estrictamente menor o igual** a 2.000; 2.000 exacto no pasa. El
W4 se mide sobre el neto ejecutable de R33; si el forward reproduce el 85,86 %
histórico, **no pasa**. El gate de rejilla es un control de fragilidad, no una
prueba de significación.

### 7.2 Estados

| Estado | Condición | Acción |
|---|---|---|
| **PASA_A_CONFIRMATORIO** | Todos los gates de §7.1 | Habilita un **nuevo** pre-registro confirmatorio; no adopta ni toca el 8765 |
| **NO_CONFIRMADO** | Primario positivo pero p ≥ 0,025 o IC incluye cero; o falla el gate de despliegue, calidad o concentración | No se adopta; no se alarga la muestra |
| **DESCARTA** | `Δnet_1× ≤ 0` con IC superior < 0; o `DD ≥ 2.000`; o `net_2× ≤ 0`; o at-fill-only ≤ 0 | Se retira la variante; no se rescata |
| **INCONCLUSO** | Muestra incompleta, < 60 ops/brazo, 2× ausente, cobertura < 80 %, no-fills no conciliados, p no evaluable | No se adopta; no se amplía |
| **ANULA** | H1/W1–W6/742/2024/burn-in, backfill, cambio de config/feed/coste, análisis múltiple, muestra compartida | Se detiene y documenta; no se rescata |

**Precedencia:** `ANULA > INCONCLUSO > DESCARTA > NO_CONFIRMADO >
PASA_A_CONFIRMATORIO`. La falta de datos no se convierte en `DESCARTA`.

### 7.3 Lo que no se hace con el resultado

- No se promociona 0,33 automáticamente.
- No se promociona 0,34 si 0,33 falla.
- No se rescata un subgrupo, bloque, mes o cola.
- No se cambia el umbral, el sizing, el TP, el stop ni el feed después de ver
  los datos.
- No se compara el forward de 0,33 con la original histórica como si fuera la
  misma muestra; la original se reporta como benchmark separado.
- No se usa el resultado para tocar la config viva, la DB, el 8765 ni H1.

---

## 8. Regla de parada

### 8.1 Parada intermedia (644 sesiones)

Hay **una sola** mirada intermedia, al cierre de la sesión 644 (50 % de la
información). Es una mirada de **futilidad y seguridad**, no de eficacia. No
se declara éxito ni se cambia el tamaño muestral.

Se detiene la captura si ocurre cualquiera:

1. **Daño:** `DD(R33) ≥ 2.000` en 1× o 2× con datos completos →
   `DESCARTA` (motivo: riesgo).
2. **Futilidad por tendencia:** la potencia condicional al ritmo observado es
   **< 20 %**. Fórmula fijada:
   ```text
   z_obs = Δ_1 / SE_1
   CP    = Φ( z_obs × sqrt(1.287 / 644) − 1,959964 )
   ```
   Si `CP < 0,20` → `INCONCLUSO` (motivo: futilidad).
3. **Futilidad direccional:** `Δ_1 ≤ 0` y p unilateral > 0,50 →
   `INCONCLUSO` (motivo: futilidad; se conserva como regla de lectura, aunque
   la CP suele disparar antes).
4. **Integridad:** cobertura mensual < 80 %, > 5 sesiones consecutivas
   faltantes, cambio de hash de config/feed/código, feed distinto por brazo o
   no-fills no conciliados → `ANULA` o `INCONCLUSO`, según la causa.

No hay parada por éxito. Un resultado intermedio positivo **no** se reporta
como PASS; se espera al final.

### 8.2 Parada final

- Se analiza una sola vez al cierre de la **1.287.ª** sesión elegible.
- No se añaden sesiones, bloques ni brazos después.
- Si no se alcanzan 1.287 sesiones, faltan ops o falta el 2× →
  `INCONCLUSO`; no se amplía la ventana.
- Si el estado es `ANULA` o `INCONCLUSO`, no se reutiliza la muestra para un
  nuevo intento; se documenta y se diseña otra muestra limpia.

### 8.3 Secuencia de análisis

1. Cerrar la captura y congelar el CSV con hash.
2. Verificar que los ocho brazos usaron el mismo feed y el mismo periodo.
3. Producir señales/fills por brazo.
4. Aplicar el clasificador de no-fills y el ledger 1×/2×/all-in/at-fill.
5. Verificar la contabilidad y los gates de integridad.
6. Analizar el primario; reportar el secundario y la rejilla como
descriptivos.
7. Emitir un solo estado y un solo informe; no reabrir la muestra.

---

## 9. Fase 0: lo que habría que construir antes de ejecutar

Nada de esto se hace en este acto.

### 9.1 Perfiles

Ocho perfiles nuevos e inmutables, planificados:

```text
profiles/fwd_grid33_028/config.json
profiles/fwd_grid33_029/config.json
profiles/fwd_grid33_030/config.json
profiles/fwd_grid33_031/config.json
profiles/fwd_grid33_032/config.json
profiles/fwd_grid33_033/config.json
profiles/fwd_grid33_034/config.json
profiles/fwd_grid33_live382/config.json
```

Cada uno clona `profiles/live_8765/config.json` (hash `1b981d24…`) y aplica
solo:

```text
strategy.or_retracement_pct = <umbral>
execution.fill_model = next_open
mode = paper
live.live_enabled = false
live.broker = none
feed.provider = csv
feed.csv_path = data/forward/post742_1287/bars_forward.csv
feed.series_mode = raw
feed.exclude_roll_sessions = true
feed.loop_sessions = false
feed.replay_speed = 1.0
feed.start_date = ""
```

No se edita `profiles/live_8765/config.json`; se lee y se clona. El hash de
cada perfil se calcula en fase 0, no ahora.

### 9.2 Captura y replays

- Una sola captura forward de barras, `data/forward/post742_1287/bars_forward.csv`;
  el archivo **no existe** todavía.
- Ocho replays offline sobre la misma captura; ningún brazo envía órdenes,
  abre broker, escribe DB o llama al 8765.
- No se usan barras ajustadas, sintéticas, backfill ni series distintas por
  brazo.
- El motor no se ejecuta en este acto.

### 9.3 Verificador de fase 0

Antes de `can_execute=true`, un verificador debe comprobar:

1. Los ocho perfiles difieren de la fuente solo en las claves permitidas.
2. R33 − R30 es exactamente `or_retracement_pct: 0,30 → 0,33`.
3. Todos usan el mismo `csv_path`, `next_open`, `paper`, `live=false`.
4. El hash de `profiles/live_8765/config.json` no cambió.
5. La captura empieza en `2029-12-17` y no contiene H1/W1–W6/742/2024/burn-in.
6. El ledger clasifica el 100 % de las señales y cuadra el neto con el motor
   dentro de tolerancia cero para fills conservados.
7. Los ocho brazos tienen ≥ 60 ops esperadas y el 2× es reproducible.

Si algo falla, el plan sigue `can_execute=false`.

### 9.4 Ledger

El script de ledger es nuevo y se ejecuta **después** de la captura, no ahora.
Debe consumir las señales/fills y las barras, aplicar el clasificador de §4 y
emitir un JSON con:

- ops, fills, no-fills por grupo;
- neto, PF, DD, expectancy, win rate;
- 1×, 2×, all-in y at-fill-only;
- OOS y W4/ex-W4;
- hashes de entrada y de configuración.

No se re-simula el motor para el ledger; se usa el resultado del replay.

---

## 10. Prohibiciones y controles de este acto

1. **No** se ejecuta backtest, replay, forward, paper ni LIVE.
2. **No** se crea ventana, perfil, captura, CSV, DB ni orden.
3. **No** se consulta el 8765 por HTTP ni se toca su proceso.
4. **No** se modifica `profiles/live_8765/config.json`, su DB, `data/`, H1,
   la ventana de 742, W1–W6, 2024 ni el burn-in.
5. **No** se modifica ningún lock o documento previo; este plan solo declara
   una relación de sustitución de ejecución sobre post-742.
6. **No** se promociona 0,33 ni se autoriza LIVE.
7. **No** se hace commit ni push.
8. **No** se reejecuta `reprice_retr33_34_20261202.py` ni la vecindad; las
   cifras son las congeladas.

**Controles de cierre:** hash de config antes/después, listener 8765
127.0.0.1:8765 sin cambios, sin órdenes, sin DB, sin reinicio y sin H1. El
estado del lock es `pre_registered_not_executed`; `can_execute=false`.

---

## 11. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.json` | `810b15eb58392898f6dea504b4241dafb59b1698329350036034cc3bf18564ac` |
| `reports/reprice_retr33_34_20261202/reprice_retr33_34_20261202.py` | `6ae7d710997523b6df2989fb328069b866c9bef0ec5c6200126d6ec25d6f50be` |
| `reports/reprice_retr33_34_20261202/REPRECIO_RETR33_34_20261202.md` | `3f1b5cab330d7ecbb3c974719eb1afe5b8338b73b912a9015eb542d62ef7d610` |
| `reports/dictamen_8765_20261202/retr_neighborhood_20261202.json` | `f5346857575acf3d1a08747b67a7a9e7d62fe9749cfab53c96d7006a4df07cc6` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | `75607effe99e64bf4ff0142deb8fb2a316ef94204b15edf45a659c9fa6b06d97` |
| `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` | `f5723b4b913e285d063647f3286b549f07aaad09dde7bc872331a3b15367486c` |
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` | `ea3c4ceedb676fb36142b45818e9828d37cec14a094e6ac8fa9ba9a5a485d09d` |
| `reports/autoloop/pre_registro_forward_retr30_20261128.lock.json` | `1ebcf375c560a65bd3a6368f495b32e164e5aeb0340a363dc784fc4e451b2b24` |

El hash de este documento se fija en el lock (`protocol_sha256`). El hash del
lock se reporta al cierre; no se auto-referencia dentro del propio archivo.

---

## 12. Límites declarados

1. **In-sample:** 0,33 se eligió mirando W1–W6; el forward es la única
   validación limpia.
2. **W4:** el 85,86 % del neto ejecutable histórico viene de W4; el gate del
   70 % puede fallar aunque el neto sea positivo.
3. **Rejilla incompleta:** el ledger ejecutable de 0,28, 0,29, 0,31 y 0,32 no
   está medido; el forward lo mide, pero no hay una referencia ejecutable
   previa para esas celdas.
4. **Potencia:** ~53 %, no 80 %. El plan es un pilot con futilidad; no una
   confirmación definitiva.
5. **Tiempo:** el holdout limpio empieza en 2029-12-17; no hay respuesta
   confirmatoria antes.
6. **Original:** el benchmark original es un backtest histórico, no una cuenta
   viva; no se reejecuta en este forward.
7. **Muestra compartida:** post-742 está reservada por el lock de `retr30`;
   este plan lo sustituye para ejecución. Si otro lock la consume, `ANULA`.
8. **Sin datos:** no hay feed, CSV, perfiles ni harness; `can_execute=false`.
9. **Sin causalidad:** el contraste R33−R30 sí es de una sola palanca; el
   contraste con la original no lo es y no se mezcla.
10. **Sin promo:** un PASS solo habilita un nuevo pre-registro; no toca el
    8765.

---

## 13. Checklist de autorización

Antes de ejecutar, todo debe ser sí:

- [ ] El usuario autoriza explícitamente la captura forward y los ocho replays.
- [ ] Fase 0 completada: perfiles, feed, harness y ledger verificados.
- [ ] `data/forward/post742_1287/bars_forward.csv` existe y empieza en
      `2029-12-17`; no contiene H1/W1–W6/742/2024/burn-in.
- [ ] Los ocho perfiles comparten feed y solo difieren en el umbral.
- [ ] `profiles/live_8765/config.json` conserva el hash `1b981d24…`.
- [ ] Ningún otro lock consume post-742; el lock de `retr30` queda
      sustituido para ejecución, sin editarse.
- [ ] Ledger 1×/2×/all-in/at-fill verificado con 0 imputaciones.
- [ ] `can_execute=true` solo después de la fase 0; este documento no lo pone.
- [ ] La mirada intermedia es solo a 644 sesiones y solo por futilidad/daño.
- [ ] El análisis final es único, a 1.287 sesiones, sin alargar.
- [ ] Un PASS no se convierte en deployment sin un nuevo pre-registro.

---

**Veredicto de este acto:** diseño congelado, **no ejecutado**. 0,33 queda
como hipótesis primaria de un pilot forward con rejilla, ledger ejecutable y
parada por futilidad; no está confirmado, no se adopta y no se toca el 8765.
