# Reconciliación DB ↔ harness ↔ `next_open`, riesgo real y 32 señales comunes

**Fecha:** 2026-12-05  
**Naturaleza:** solo lectura. No se ejecutó backtest, replay, forward ni orden; no se escribió la config ni la DB; no se reinició el proceso; no se abrió H1; no se hizo commit.  
**Proceso:** PID **16016**, `127.0.0.1:8765`, `paper`, `stopped`, `live_enabled=false`.  
**Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (canónico `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`).  
**Datos:** `raw_resultados_comparacion.json` (ledger ya calculado) y `profiles/live_8765/yedbot.db` en `mode=ro`.  
**Generador:** `scripts/audit_reconciliacion_riesgo_comunes_20261205.py` (`--check` revalida).

---

## 0. Resumen en cuatro frases

1. **La brecha de 3.069,04 USD no es alpha ni un fill distinto: es el precio de entrada.** 2.818,50 (91,8 %) salen de que `next_open` llena peor que `signal_price`; los 250,54 restantes (8,2 %) son sizing, porque en 4 trades el peor precio redujo el qty de 4→3, 3→2, 6→5 y 4→3.
2. **Los 333,22 de la DB son sizing, no ejecución.** La DB compounded 238 contratos frente a 216 del harness; el efecto de sizing es **+333,72** y el de precio/ejecución **−0,50**. La DB y el harness coinciden al tick en **69/72** trades.
3. **El 1 % de riesgo se cumple en la DB nativa pero no en el ledger de decisión.** En la DB el máximo es **1,001 %**; con `next_open`, **26/72** trades superan el 1 %, **3** superan el 2 % y el máximo es **2,625 %** (2,8× el riesgo planificado), porque el qty se fija con el stop del precio de señal y el fill ensancha la distancia.
4. **Las 32 comunes pierden por la entrada, no por la salida.** La entrada aporta **−3.422,00** (127,7 % de la pérdida), el sizing compensa **+629,76** y las salidas en conjunto **+111,50**. La viva entra una mediana de **50 ticks** peor por trade en las señales compartidas: es la geometría 38,2 %/touch frente a 50 %/close, no un fallo de ejecución.

---

## 1. Reconciliación trade a trade

### 1.1 Emparejamiento

| Vista | Trades | Contratos | Neto | Fees | Fuente |
|---|---:|---:|---:|---:|---|
| DB paper nativa (`signal_price`) | 72 | 238 | **4.883,88** | 295,12 | `yedbot.db`, `mode=ro` |
| Harness `viva_signal_price` | 72 | 216 | **4.550,66** | 267,84 | ledger común, raw |
| Harness `viva_8c` (`next_open`) | 72 | 212 | **1.481,62** | 262,88 | ledger común, raw |
| Original (`next_open`) | 38 | — | 661,44 | 178,56 | ledger común, raw |

Las 72 señales emparejan **1:1 por `signal_id`** entre DB y harness, sin duplicados ni huérfanas. 32 de ellas también están en la original. Las fechas y el `entry_ts`/`exit_ts` coinciden; la DB usa `data/bars.csv` adjusted y el harness `data/real/...` raw, pero el offset de roll se cancela en la diferencia entrada–salida.

### 1.2 DB frente a `signal_price`: los 333,22

| Concepto | Valor |
|---|---:|
| Neto DB | 4.883,88 |
| Neto harness `signal_price` | 4.550,66 |
| **Delta** | **+333,22** |
| Efecto sizing (qty 216→238) | **+333,72** |
| Efecto ejecución/precio | **−0,50** |
| Residuo | **0,00** |
| Contratos | 238 vs 216 |
| Fees | 295,12 vs 267,84 |
| Puntos idénticos | **69/72** |

La diferencia de fees es **27,28 = 1,24 × 22 contratos**: exactamente el coste de los 22 contratos extra. No hay un fill distinto detrás del 333,22: hay **más contratos** porque la DB dimensiona sobre equity compuesta (de 25.000 a 29.883,88) y el harness sobre 25.000 fijos.

Solo 3 trades difieren en precio, todos **±1 tick** y todos en `stop_loss`:

| Señal | Puntos DB − harness | Qty DB / harness |
|---|---:|---:|
| `2025-01-15-long-1736953200` | −0,25 | 6 / 6 |
| `2025-01-31-long-1738335600` | +0,25 | 2 / 2 |
| `2026-05-19-short-1779199200` | +0,25 | 4 / 3 |

El neto de esos tres es **−0,50 USD**: ruido de un tick en el fill del stop, no un problema de datos.

### 1.3 `signal_price` frente a `next_open`: los 3.069,04

| Componente | USD | % de la brecha |
|---|---:|---:|
| Precio de entrada (mismo qty) | **+2.818,50** | **91,8 %** |
| Sizing inducido por el fill (4 trades) | **+250,54** | **8,2 %** |
| Residuo | **0,00** | — |
| **Total** | **3.069,04** | 100 % |

**Mecanismo del precio.** `signal_price` llena en el nivel de la señal; `next_open` llena en la apertura de la barra siguiente. En 53/72 trades el fill es adverso:

| Estadístico | Ticks |
|---|---:|
| Media adversa | 19,57 |
| Mediana | 11,50 |
| P90 | 64,00 |
| Máximo adverso | 209,00 |
| Mejor favorable | −101,00 |

Los mayores contribuyentes al precio:

| Señal | Ventana | Dir. | Qty | Efecto precio |
|---|---|---|---:|---:|
| `2025-08-14-long-1755181800` | W3 | long | 5 | +420,00 |
| `2026-05-26-long-1779804000` | W6 | long | 4→3 | +418,00 |
| `2025-02-13-long-1739459700` | W1 | long | 8 | +288,00 |
| `2025-03-17-short-1742224500` | W1 | short | 3 | +205,50 |
| `2026-02-27-long-1772204400` | W5 | long | 5 | +160,00 |

**Mecanismo del sizing.** El qty se calcula con la distancia stop–entrada del precio de señal. Si el fill se aleja del stop, el riesgo por contrato sube y el sizing recorta contratos para no pasarse del 1 %:

| Señal | Qty `signal_price` → `next_open` | Efecto precio | Efecto sizing |
|---|---|---:|---:|
| `2025-02-24-short-1740410100` | 4 → 3 | +100,00 | +102,76 |
| `2025-03-21-long-1742568300` | 3 → 2 | −43,50 | +183,26 |
| `2025-03-27-long-1743084900` | 6 → 5 | +42,00 | −53,24 |
| `2026-05-26-long-1779804000` | 4 → 3 | +418,00 | +17,76 |

El sizing **protege el riesgo pero cuesta exposición**: en 3 de esos 4 trades el recorte reduce la ganancia que el brazo `signal_price` sí captura. Es la razón de que el 8,2 % de la brecha sea también "fill", no una mejora de estrategia.

**Lectura:** los 3.069,04 no se pueden cobrar. Son el precio de asumir que se entra al toque cuando el motor realista entra en la apertura siguiente. Ninguna conclusión de rentabilidad debe usar `signal_price` ni la DB nativa como prueba de fills.

---

## 2. Riesgo real por trade con 8 contratos y SL 300

### 2.1 Distribución de qty

| Qty | DB nativa | `next_open` | Original |
|---:|---:|---:|---:|
| 1 | 6 | 12 | 0 |
| 2 | 26 | 25 | 7 |
| 3 | 14 | 16 | 11 |
| 4 | 10 | 6 | 3 |
| 5 | 5 | 6 | 17 |
| 6 | 7 | 4 | 0 |
| 7 | 1 | 0 | 0 |
| 8 | 3 | 3 | 0 |
| **Contratos** | **238** | **212** | — |

La viva usa todo el rango 1–8; la original se concentra en 5 (17/38) y nunca pasa de 5 por el `max_contracts=5`. El qty 8 aparece solo 3 veces y **no** con stops de 300 ticks: los stops de esas 3 operaciones son 63,5, 50,0 y 56,5 ticks en la DB, y 135,5, 82,0 y 68,5 en `next_open`.

### 2.2 Riesgo realizado frente al 1 %

| Métrica | DB nativa (`signal_price`) | `next_open` (decisión) |
|---|---:|---:|
| Riesgo medio | **0,849 %** | **0,966 %** |
| Mediana | 0,881 % | 0,916 % |
| P90 | 0,980 % | 1,494 % |
| P95 | 0,993 % | 1,806 % |
| Máximo | **1,001 %** | **2,625 %** |
| Trades > 1 % | **1/72** | **26/72** |
| Trades > 1,5 % | 0/72 | **6/72** |
| Trades > 2 % | 0/72 | **3/72** |
| Riesgo máximo USD | 294,00 | **656,20** |

**Por qué se rompe el 1 %:** el sizing fija el qty con la distancia del precio de señal, pero el fill de `next_open` ensancha esa distancia. El riesgo realizado frente al planificado:

| Métrica | Valor |
|---|---:|
| Medio | **1,176×** |
| Mediana | 1,087× |
| P90 | 1,583× |
| Máximo | **2,808×** |
| Trades > 1,1× | 33/72 |
| Trades > 1,25× | 18/72 |
| Trades > 1,5× | **10/72** |

No es un fallo del motor: es la consecuencia aritmética de dimensionar antes de conocer el fill. En la DB nativa (que llena a `signal_price`) el control se cumple casi perfecto (máximo 1,001 %); en el ledger que decide, no.

### 2.3 La cola: 300 ticks × 8 contratos

| Concepto | USD | % del capital |
|---|---:|---:|
| Pérdida máxima teórica (300 t × 0,50 × 8) | **1.200,00** | **4,80 %** |
| Límite de pérdida diaria (3 %) | 750,00 | 3,00 % |
| Exceso de un solo trade sobre el límite diario | **+450,00** | +1,80 pp |

La configuración **permite** que un solo trade al máximo agote y supere el límite diario. En la muestra no ocurre porque el sizing nunca combina qty 8 con 300 ticks; el máximo realizado es 656,20 (2,625 %) y la peor pérdida es **−456,72**; el peor MAE es **−507,50** y el peor drawdown abierto intra-trade **850,00**. No hay `gap_stop` ni `gap_target` en los 72 trades de la DB, así que la cola de gap no está muestreada: el límite diario se apoya en el sizing, no en el `max_sl_ticks`.

### 2.4 Drawdown frente al umbral 2.000 y al 2×

| Curva | DD USD | % del capital | ¿≤ 2.000? |
|---|---:|---:|---|
| DB nativa (`signal_price`) | **1.330,82** | 5,32 % | Sí |
| Harness `next_open` 1× | **2.054,46** | 8,22 % | **No** (+54,46) |
| Harness `next_open` 2× | **2.284,92** | 9,14 % | **No** (+284,92) |

El 1× ya incumple el umbral de 2.000 antes de estresar costes; el 2× lo empeora en 230,46. La DB nativa (1.330,82) es la lectura más benigna y **no** es la que decide. El DD del 2× está citado de `reports/autoloop/live_vs_original_final_20261126.json` (`2823cda4…`), no recalculado aquí.

### 2.5 Infra-riesgo: el 1 % no siempre se alcanza

En la DB, **15/72** trades quedan por debajo del 0,75 % de riesgo y el mínimo es **0,504 %**. Los qty 1 tienen un riesgo medio de 0,561 %: con stops anchos, un solo contrato no llega al 1 % y no se puede fraccionar. Es conservador para el riesgo, pero **cuesta rentabilidad**: parte del capital nunca se expone al objetivo. El 1 % es un techo práctico, no un objetivo exacto.

**Veredicto de riesgo:** el control nativo es sólido (máximo 1,001 %), pero el supuesto de fill lo degrada a un máximo de 2,625 % y a un DD de 2.054,46 ya en 1×. Con 8 contratos y SL 300, el límite diario del 3 % es alcanzable por un solo trade en el papel; la protección real es el sizing, no el stop máximo.

---

## 3. Las 32 señales comunes: −2.680,74

### 3.1 Totales

| Brazo | Trades comunes | Neto |
|---|---:|---:|
| Viva 8c (`next_open`) | 32 | **−661,56** |
| Original (`next_open`) | 32 | **+2.019,18** |
| **Delta** | — | **−2.680,74** |

La descomposición es secuencial y exacta: entrada al qty original, sizing al precio de entrada vivo y salida original, salida al qty vivo. Residuo **0,00**.

| Componente | USD | % de \|delta\| | Trades |
|---|---:|---:|---:|
| **Entrada** | **−3.422,00** | **127,7 %** | 32 |
| **Sizing** | **+629,76** | −23,5 % | 32 |
| Salidas, total | **+111,50** | −4,2 % | 32 |
| · stop (ambos stop) | +54,50 | −2,0 % | 10 |
| · objetivo (ambos TP) | +175,00 | −6,5 % | 7 |
| · stop vs objetivo | −341,00 | +12,7 % | 3 |
| · cierre por tiempo | +223,00 | −8,3 % | 2 |
| · sin diferencia de salida | 0,00 | 0,0 % | 10 |

**La entrada explica toda la pérdida y más.** El sizing la compensa parcialmente porque la viva suele llevar menos contratos que la original (5 fijos); las salidas, en conjunto, **no** son el problema: suman +111,50.

### 3.2 Por qué la entrada es peor

La viva entra con `or_retracement 0,382` y `touch`; la original con `or_mid` (50 %) y `close`. Un retroceso del 38,2 % está más cerca del extremo del OR que el 50 %, así que entra antes y a peor precio; el `touch` además no espera el cierre de confirmación.

| Métrica de entrada (32 comunes) | Valor |
|---|---:|
| Trades con peor precio en la viva | **24/32** |
| Mediana | **−50,0 ticks** |
| Media | −52,53 ticks |
| Mejor caso | favorable |

No es un fallo de ejecución ni de datos: es la geometría de la entrada. La viva compra cobertura (72 señales frente a 38) pagando precio en las señales que ambas toman.

### 3.3 Por ventana

| Ventana | Comunes | Viva | Original | Delta |
|---|---:|---:|---:|---:|
| W1 | 7 | −179,98 | +815,54 | **−995,52** |
| W2 | 3 | +28,82 | +429,60 | −400,78 |
| W3 | 9 | −662,24 | −110,46 | −551,78 |
| W4 | 4 | +1.335,84 | +2.034,12 | −698,28 |
| W5 | 3 | −410,42 | −601,62 | **+191,20** |
| W6 | 6 | −773,58 | −548,00 | −225,58 |

Solo W5 favorece a la viva. La pérdida no está concentrada en una ventana: W1, W3, W4 y W6 aportan entre −225 y −995 cada una.

### 3.4 Los tres trades que más pesan

| Señal | Delta | Entrada | Sizing | Salida | Pareja de salida | Qty viva/orig |
|---|---:|---:|---:|---:|---|---:|
| `2025-03-27-long-1743084900` | **−722,50** | −230,00 | 0,00 | −492,50 | stop vs objetivo | 5 / 5 |
| `2026-05-22-long-1779470100` | **−571,52** | −347,50 | +11,48 | −235,50 | stop vs objetivo | 3 / 5 |
| `2025-12-24-long-1766588400` | −340,52 | −57,50 | −284,52 | +1,50 | objetivo vs objetivo | 3 / 5 |

En los dos primeros la viva se queda en stop mientras la original llega al objetivo: son los 3 trades `stop_vs_objetivo` (el tercero es el inverso, `2026-06-17`, +499,48). El coste neto de esa pareja es **−341,00**.

### 3.5 Lectura

- **La pérdida es de entrada, no de salida.** Quien mire solo el win rate (47,22 % vs 31,58 %) o el payoff (1,31 vs 2,45) se pierde el canal principal: la viva acierta más veces, pero entra peor en los trades que comparte.
- **El sizing ayuda, no daña.** La viva arriesga menos contratos en las comunes y eso recupera +629,76; sin ese efecto, la pérdida sería aún mayor.
- **Las salidas están casi empatadas.** +111,50 neto a favor de la viva: TP2/touch no es el agujero. El único bolsillo negativo es "stop vs objetivo" (−341), donde la entrada adelantada deja el stop más expuesto.
- **La descomposición es path-dependent.** El orden entrada → sizing → salida es una convención; cambiar el orden mueve importes entre cubos, no el total. La conclusión robusta es que la entrada aporta la mayor parte negativa en cualquier orden razonable.

---

## 4. Procedencia de `1b981d` frente a `55d898`

### 4.1 Qué es cada hash

| Objeto | Ruta | SHA-256 archivo | SHA-256 canónico | Papel |
|---|---|---|---|---|
| Config viva | `profiles/live_8765/config.json` | **`1b981d24…f81c`** | **`479d9e35…27c8`** | Lo que corre el 8765 |
| Lock del protocolo | `docs/protocolo_backtest.lock.json` | **`55d89872…353c`** | **`87b8b9f1…e708`** | Original de investigación congelada |
| Materialización | `reports/.../original_canonica_raw.json` | **`fc64538d…4b49`** | **`87b8b9f1…e708`** | Lock materializado para el ledger |
| Config en HEAD | `git show HEAD:profiles/live_8765/config.json` | **`a7bcd2c7…06eb`** | `d3cff10d…cd10` | Versión commiteada del perfil vivo |

El canónico del lock y el de su materialización son **idénticos** (`87b8b9f1…`): `fc6453` no cambia ningún parámetro efectivo, solo materializa defaults de esquema (`forward_window=false`, cadenas vacías, `min_stop_or_ratio=0,0`, `or_retracement_pct=0,382` inerte bajo `or_mid`, `retest_depth=1,0`).

### 4.2 La cadena real

1. **`55d898` nace el 2026-11-20** (`frozen_at`), protocolo v1.2, estado `frozen-not-executed`. Contiene la original: 5 contratos, SL 200, validez 150, retest 12, `or_mid`/`close`, TP 3,0, `next_open`, feed raw, replay 2,5.
2. **El perfil vivo se importa en `fb36a26`** (2026-11-23 21:03 −06) con otra config: 10 contratos, SL 300, 210/24, `or_mid`/`close`, TP 3,0, `next_open`, adjusted, `data/bars.csv`, replay 8,0. Ese es `a7bcd2c7`.
3. **El 2026-11-25 18:37 −06 se edita a mano** el perfil y queda `1b981d`: 5 cambios sobre HEAD — `max_contracts` 10→8, `entry_reference` `or_mid`→`or_retracement`, `entry_trigger` `close`→`touch`, `tp_rr` 3,0→2,0 y `fill_model` `next_open`→`signal_price`. **Ese estado no está en ningún commit.**
4. **La DB paper registra `479d9e`** en `kv['experiment.paper'].config_sha256`: el experimento se creó con el objeto de trading vivo, no con el lock. También registra `sessions=362`, `dataset_id f2e9a2c5…` y `series_id 4d8e1c6a…`, coherentes con el replay adjusted.
5. **`1b981d` no desciende de `55d898`.** Es una edición manual del perfil operativo importado. El lock es la referencia de investigación; la viva es la configuración de producción. No son ramas del mismo árbol y no deben compararse como si una fuera la versión anterior de la otra.

### 4.3 Qué prueba cada cosa

- `1b981d` prueba los **bytes** que están en disco ahora.
- `479d9e` prueba el **objeto de trading** (sin `feed`, `live` ni `mode`) que el runtime registró; no prueba el feed ni el modo.
- `55d898`/`87b8b9f1` prueban la **original congelada**, no la viva.
- La igualdad API↔archivo de la auditoría prueba que el proceso sirve la config del archivo; la mtime posterior al arranque impide usar la fecha como prueba.

---

## 5. Comprobación read-only de drift

`scripts/check_config_drift_8765.py` compara las tres vistas y falla si hay deriva:

| Comprobación | Qué detecta |
|---|---|
| `file_hash_pinned` | bytes del archivo vivo ≠ `1b981d24…` |
| `canonical_pinned` | objeto de trading ≠ `479d9e35…` |
| `api_reachable` | el 8765 no responde a `GET /api/config` |
| `api_equals_file` | la API sirve una config distinta de la del archivo |
| `api_canonical_pinned` | el proceso corre un objeto distinto del fijado |
| `live_vs_data` | diferencias con `data/config.json` (informativas) |

**Códigos de salida:** `0` OK, `1` DRIFT, `2` NO_VERIFICABLE. Solo hace `GET`; no envía POST, no escribe, no abre la DB y no reinicia nada. `--offline` omite la API y comprueba solo archivos.

**Salida actual (2026-12-05):**

```
estado: OK (exit 0)
archivo vivo: 1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c  canonico 479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8
API: ok
data/config.json: 5 diferencias vs vivo (baseline esperado 5)
  execution.fill_model: vivo='signal_price' data='next_open'
  risk.max_contracts: vivo=8 data=10
  strategy.entry_reference: vivo='or_retracement' data='or_mid'
  strategy.entry_trigger: vivo='touch' data='close'
  strategy.tp_rr: vivo=2.0 data=3.0
```

Las 5 diferencias con `data/config.json` son el **baseline conocido**: ese archivo es un snapshot histórico (mtime 2026-11-22, hash `9bf4f9c7…`), no la config efectiva. El chequeo las informa pero no las trata como drift; el drift real sería API≠archivo o hash≠fijado.

**Uso sugerido como gate:** ejecutarlo antes y después de cualquier auditoría; si devuelve 1, la evidencia deja de ser comparable; si devuelve 2, no se puede afirmar nada sobre el proceso.

---

## 6. Verificación

| Check | Resultado |
|---|---|
| 72/72 señales emparejadas DB↔harness | OK |
| Identidad brecha `3.069,04 = 2.818,50 + 250,54` | OK, residuo 0,00 |
| Identidad DB `333,22 = 333,72 − 0,50` | OK, residuo 0,00 |
| Identidad comunes `−2.680,74` | OK, residuo 0,00 |
| DD 1× recalculado | 2.054,46 (coincide con el ledger) |
| DD DB recalculado | 1.330,82 (coincide con la DB) |
| Hash vivo antes/después | `1b981d…` / `1b981d…` |
| Config escrita / DB escrita / API POST | Ninguna |
| Corrida aislada del candidato (3 claves) | Control reproducido; 1.853,58 / DD 1.698,28; no promoción |
| Ranking Δneto vs prioridad | M1 #1 por Δneto (+1.036,90); prioridad de adopción #5; orden M5 → M2 → M4 → M3 → M1 |
| Alcance del candidato | Brazo de paper etiquetado: objetivo de riesgo 1 % **no cumplido** (1,488 %, 9/43 >1 %) |
| Prueba de motor de M2 | Implementada y ejecutada (`M2-SIZING-20261205-01`): E0/E5/E6 **PASA**; E4 **FALLA** por base de medida (1,038 % sobre capital inicial; 0,982 % sobre equity corriente, 0 ops >1 %). No promoción |
| Atribución +114,24 de W3 | 5/6 ventanas idénticas al céntimo; W3 −880,18 → −765,94; brazo M3 reconstruido trade a trade; brazo real sin volcado de trades |
| Solicitud de autorización M2 | `M2-SIZING-20261205-01` **AUTORIZADA (condicionada)** por Yoanis Escobar Domínguez, 2026-12-04; registro en §8 de la solicitud |
| Autorización M1/M2 | M2 autorizada y ejecutada; **M1 sigue pendiente y explícita** |
| Backtest / replay / forward / orden | Solo la corrida aislada del candidato; ninguna orden |
| H1 | No usado |
| Commit | Ninguno |

**Estado de decisión (2026-12-05).** M1 sigue siendo #1 solo por **Δneto in-sample**; su prioridad de adopción es **#5** por sobreajuste, 31 trades, W4 75,28 %, ausencia de motor y efecto de slots. El candidato config-only es un **brazo de paper etiquetado**: supera a la viva en neto/DD/PF/peor trade, pero **no cumple** el 1 % (1,488 %, 9/43). M4 no lo corrige y la fila "+ M2" es aritmética. Las condiciones para cambiar ambos veredictos están en `MEJORAS_PRIORIZADAS.md` y `CANDIDATO_PROXIMO.md` §7; la prueba de motor de M2 ya está **implementada y corrida** (ver §6.1). Nada de esto autoriza a tocar el 8765 ni a correr motores.

La atribución del +114,24 de W3 se verifica con `scripts/verify_atribucion_w3_20261205.py` y se documenta en `VERIFICACION_ATRIBUCION_W3_20261205.md`; la solicitud de autorización de M2, con alcance, gates E0/E4/E5/E6 y abortos, en `SOLICITUD_AUTORIZACION_M2_20261205.md`.

`python scripts/audit_reconciliacion_riesgo_comunes_20261205.py --check` revalida las identidades contra el JSON sellado. `python scripts/validate_plan_mejoras_20261205.py` valida la config candidata contra el esquema y las métricas citadas por el plan; `--self-test` exige que una métrica falsa inyectada haga fallar la validación. `sha256sum -c reports/reconciliacion_riesgo_comunes_20261205/SHA256SUMS` revalida los artefactos sellados. La corrida aislada del candidato y el diseño de M1/M2 se documentan en `RUN_CANDIDATO_3CLAVES_20261205.md` y `PROTOCOLO_AISLAMIENTO_M1_M2.md`.

### 6.1 Corrida de la matriz M2 (sizing al fill)

**Autorización:** `M2-SIZING-20261205-01`, firmada por Yoanis Escobar Domínguez el 2026-12-04; config viva verificada `1b981d…`. Brazos C0, M2, C3 y C3+M2 en W1–W4 (241 sesiones), 1× y 2×; **W5–W6 no se ejecutaron**. Detalle completo en `RUN_M2_SIZING_20261205.md` y `RUN_M2_SIZING_20261205.json`.

| Brazo | Trades | Neto | Δ vs C0 | DD | Peor | Riesgo máx. (capital inicial) | Ops >1 % | Riesgo máx. (equity previa) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `C0_1x` | 55 | 2.149,62 | — | 2.054,46 | −456,72 | 2,625 % | 19 | 2,6052 % |
| `M2_1x` | 55 | 2.894,92 | +745,30 | 1.787,62 | −266,20 | 1,038 % | 4 | 0,9820 % |
| `C3_1x` | 37 | 2.535,24 | +385,62 | 1.698,28 | −371,20 | 1,488 % | 8 | 1,4651 % |
| `C3+M2_1x` | 37 | 2.567,98 | +418,36 | 1.689,02 | −243,48 | 1,038 % | 2 | 0,9545 % |
| `C0_2x` | 55 | 1.794,74 | — | 2.284,92 | −463,44 | 2,635 % | 19 | 2,6396 % |
| `M2_2x` | 55 | 2.718,28 | +923,54 | 1.738,80 | −277,40 | 1,044 % | 5 | 0,9944 % |
| `C3_2x` | 37 | 2.375,48 | +580,74 | 1.747,06 | −382,40 | 1,492 % | 8 | 1,4693 % |
| `C3+M2_2x` | 37 | 2.411,46 | +616,72 | 1.740,04 | −247,96 | 1,044 % | 2 | 0,9671 % |

- **E0 PASA:** C0 reproduce W1–W4 trade a trade (55 trades, 2.149,62) y el ledger completo 72 / 1.481,62 / DD 2.054,46 / OOS −668,00 / 362 sesiones se hereda del run sellado con el mismo C0.
- **E4 FALLA** en la base pre-registrada (capital inicial): 1,038 % y 4 ops >1 % en `M2_1x`; 1,038 % y 2 ops en `C3+M2_1x`. Sobre la equity anterior al trade, ambos brazos quedan en **0,982 % / 0,9545 % con 0 ops >1 %**. No se cambia el umbral tras ver el resultado (A6): la discrepancia es de base de medida y exige un pre-registro nuevo.
- **E5 PASA** (2×): neto >0, DD ≤2.000 y Δ dentro de 1 SE en ambos brazos.
- **E6 PASA:** misma selección (55/55 y 37/37 señales); **0 cancelaciones** `size_at_fill_zero` y 0 sustituciones de slot.
- **Atribución:** el +745,30 de M2 sale de 7 trades con qty subida (+562,86) y 18 con qty bajada (+182,44); identidad exacta con el delta de neto. En C3+M2 el delta es +32,74 (subidas +306,58, bajadas −273,84).
- **Veredicto:** **no apto para forward** por E4; **no se promueve**. El 8765 sigue en `1b981d…`, `paper` y sin tocar. W4 share 90,8 % (`M2`) y 88,4 % (`C3+M2`), por encima del 70 % de E2 (diagnóstico, no gate de esta corrida).

---

## 7. Límites

- La comparación es **in-sample** W1–W6 (362 sesiones), no forward. No hay holdout.
- La DB es **paper/replay**, no P&L real; el motor está detenido.
- El ranking por Δneto es **aritmético**: no descuenta sobreajuste, efecto de slots ni falta de motor; por eso la prioridad de adopción es un orden distinto.
- El 2× es una **re-simulación de coste** ya calculada, no un forward; se cita, no se recalcula aquí.
- La descomposición de las comunes es **path-dependent**: el orden elegido (entrada → sizing → salida) es una convención exacta, pero otros órdenes reparten distinto.
- Las salidas incluyen la geometría del target (TP = entrada + RR × riesgo), que depende de la entrada; "salida" no es solo política de salida.
- `gap_stop`/`gap_target` no aparecen en la muestra; la cola de gap **no está muestreada**.
- La DB y el harness usan feeds distintos (adjusted vs raw); la igualdad al tick en 69/72 valida la comparación, pero no es un A/B nativo del feed.
- Nada de esto autoriza a cambiar el 8765: el registro de no-cambio sigue vigente (`docs/DECISION_RECORD_NO_CAMBIO_8765_2026-12-05.md`).
