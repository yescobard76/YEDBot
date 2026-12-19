> **OBSOLETO — 2026-11-28.** Sustituido por `reports/autoloop/INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md`, el único informe autoritativo de esta valoración. No usar sus cifras para decisiones; se conserva por trazabilidad.

# Rentabilidad de la configuración viva del 8765 y mejoras priorizadas

Fecha de cierre: 2026-11-27 03:54 UTC · Dataset: W1–W6, 362 sesiones (2025-01-10 … 2026-06-30) · Sin H1.

## 0. Veredicto

La configuración que sirve el 8765 **no demuestra una ventaja sobre la original**. Con el mismo modelo de
fill, gana 1.481,62 frente a 661,44 (+820,18, PF
1,17 vs 1,13) a 1×, pero el OOS es −668,00 (PF 0,71),
el DD (2.054,46) supera el de la original y el delta no es significativo (p = 0,501, IC95% −1.865,60 … 3.018,68).

Lo que el panel presenta como 4.883,88 es, en un 82,5 %,
contabilidad de fills: 9 trades que nunca fueron ejecutables aportan 4.028,88. El modelo
`signal_price` explica 3.069,04 de los 3.889,22 de ventaja aparente
(79 %).

De las 32 variantes medidas, el triage retiene una sola por OOS y DD:
**retroceso del 30 % del OR (`retr30`)**, con 4.291,10 y OOS
+610,04 (el siguiente OOS positivo, `tp30`, aporta +1,00).
El gate 2× de `retr30` **sigue pendiente**: no se lanzó la fase 2× ni el combine en esta pasada.
Los otros dos pasos retenidos son la corrección de contabilidad (coste cero) y el propio gate de coste/sizing.

## 1. Qué configuración sirve el 8765 ahora

Captura verificada el 2026-11-26T21:16:05.235869+00:00 contra `GET /api/config`:

- Fichero: `profiles\live_8765\config.json` · sha256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` · mtime 2026-11-26T00:37:37.678701+00:00.
- Original: `profiles/backtest_real/config.json` con el patch canónico
  150/12.
- La API devuelve exactamente el fichero: **sí** (0 claves discrepantes).
- Proceso: PID 16016 · estado `stopped` · modo `paper` · instrumento MNQ.
- Panel: 72 trades, neto 4.883,88, PF 1,55, DD 1.330,82, fees 295,12.
- El proceso **no está operando**: reproduce CSV (`CSV HISTÓRICO REAL`) en paper y está detenido.

### Parámetros efectivos frente a la original

| Parámetro | Viva 8765 | Original |
|---|---|---|
| Modo de entrada | or_retracement | or_mid |
| Retroceso del OR | 0,382 | 0,382 |
| Disparo de entrada | touch | close |
| Tolerancia de retesteo (ticks) | 24 | 12 |
| Validez del setup (min) | 210 | 150 |
| Take profit (R) | 2 | 3 |
| Modo de stop | structural | structural |
| Buffer del stop (ticks) | 4 | 4 |
| Profundidad estructural | 3 | 3 |
| Filtro SMT | sí | sí |
| SMT activo | sí | sí |
| Ancho máximo del ORB (%) | 1,2 | 1,2 |
| Contratos máximos | 8 | 5 |
| Stop máximo (ticks) | 300 | 200 |
| Riesgo por trade (%) | 1 | 1 |
| Trades máximos por día | 3 | 3 |
| Exclusión horaria (inicio) | (vacío) | (vacío) |
| Exclusión horaria (fin) | (vacío) | (vacío) |
| Modelo de fill | signal_price | next_open |
| Comisión por lado | 0,62 | 0,62 |
| Slippage (ticks) | 1 | 1 |
| Slippage máximo (ticks) | 4 | 4 |

### Las 9 claves que cambian

| Clave | Viva 8765 | Original |
|---|---|---|
| Modelo de fill | signal_price | next_open |
| Velocidad de replay | 8 | 4,5 |
| Contratos máximos | 8 | 5 |
| Stop máximo (ticks) | 300 | 200 |
| Modo de entrada | or_retracement | or_mid |
| Disparo de entrada | touch | close |
| Tolerancia de retesteo (ticks) | 24 | 12 |
| Validez del setup (min) | 210 | 150 |
| Take profit (R) | 2 | 3 |

Lectura: la viva cambió el **modelo de fill** a `signal_price` (la original ya usaba `next_open`);
bajó el TP de 3R a 2R;
subió contratos de 5 a 8 y el stop máximo de 200 a 300 ticks;
pasó la entrada de `or_mid` a `or_retracement` con disparo `touch` (la original exige `close`);
y aflojó el retesteo de 12 a 24 ticks y la validez de 150 a 210 min.
`replay_speed` solo afecta a la reproducción, no al backtest.

## 2. Rentabilidad comparada (medida, fill `next_open`, 1×)

| Config | Ops | Neto | PF | DD |
|---|---|---|---|---|
| Original 5/200/150/12 | 38 | 661,44 | 1,13 | 1.967,82 |
| Viva 8/300/210/24 | 72 | 1.481,62 | 1,17 | 2.054,46 |
| Δ viva − original | 34 | +820,18 | +0,04 | +86,64 |

### IS (W1–W4) y OOS (W5–W6)

| Config | IS ops | IS neto | IS PF | OOS ops | OOS neto | OOS PF | OOS DD |
|---|---|---|---|---|---|---|---|
| Original | 25 | 2.556,88 | 1,92 | 13 | −1.895,44 | 0,14 | 1.967,82 |
| Viva | 55 | 2.149,62 | 1,33 | 17 | −668,00 | 0,71 | 983,04 |
| retr30 | 56 | 3.681,06 | 1,73 | 12 | +610,04 | 1,44 | 423,70 |

La viva gana menos que la original en IS (2.149,62 vs 2.556,88) pero pierde
mucho menos en OOS (−668,00 vs −1.895,44). Aun así, **ambas pierden fuera de
muestra**; la viva lo hace con PF 0,71.

**Coste 2×:** no medido en esta pasada. El gate queda pendiente en el paso 3; no se lanzó la fase 2× ni el
combine.

### Panel vs harness

El panel suma 4.883,88 con fees aparte; el harness con el mismo `signal_price` da
4.550,66. La diferencia (333,22) es de sizing: la DB es una pasada paper continua con
equity compuesto y el harness reinicia 25.000 por ventana; no es una diferencia de fills (auditoría,
`reconciliation`).

## 3. Qué explica la diferencia

| Grupo de ejecutabilidad | Trades | PnL |
|---|---|---|
| Ejecutable en la vela de fill | 49 | 705,50 |
| Ejecutable después | 14 | 149,50 |
| Nunca ejecutable antes de la salida | 9 | 4.028,88 |

Los 9 trades nunca ejecutables son todos ganadores a TP y concentran el 82,5 %
del PnL del panel. Además, 62 de los 72 fills de la DB son exactamente señal + 1 tick: el modelo
`signal_price` y la DB son el mismo modelo, no dos fuentes independientes.

| Ventana | Dirección | Contratos | PnL | Entrada ET |
|---|---|---|---|---|
| W1 | short | 2 | 465,52 | 2025-01-24 11:59 |
| W1 | long | 8 | 482,08 | 2025-02-13 13:21 |
| W2 | long | 2 | 441,52 | 2025-06-24 11:06 |
| W3 | long | 5 | 456,30 | 2025-08-14 13:57 |
| W3 | long | 8 | 378,08 | 2025-08-26 13:56 |
| W4 | short | 2 | 373,52 | 2025-11-11 11:25 |
| W6 | long | 5 | 551,30 | 2026-04-16 14:32 |
| W6 | long | 2 | 391,52 | 2026-05-14 13:28 |
| W6 | long | 4 | 489,04 | 2026-05-26 12:31 |

Con `next_open` sobreviven 1.481,62: el fill explica
3.069,04 de la ventaja aparente frente a la original.

El resto de la ventaja (+820,18) tampoco es concluyente:
p = 0,501, IC95% −1.865,60 … 3.018,68, con el intervalo incluyendo cero. El delta honesto es además más frágil: DD
2.054,46 frente a 1.967,82.

### 3.1 Slippage, latencia y fills por sesión (auditoría read-only)

Fuente: `fill_audit_live_metrics_20261126.json`, sobre la DB en `mode=ro` + `query_only=ON`. La tabla agrega por ventana las 362 sesiones; cada fila resume las sesiones de esa ventana. No hay una fila por cada sesión porque **290 de 362 no tienen fill**; el detalle trade a trade (72 filas, una por sesión con fill) está en `per_trade` del JSON.

| Ventana | Sesiones | Fills | Fills/sesión | Slippage entrada (ticks) | Slippage salida (ticks) | Coste slippage (USD) | Latencia mediana (min) | Latencia máx (min) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 19 | 0,3519 | 0,9895 | 1,0282 | 65,80 | 2,0 | 39,0 |
| W2 | 61 | 8 | 0,1311 | 1,0000 | 1,0686 | 24,94 | 2,0 | 7,0 |
| W3 | 63 | 18 | 0,2857 | 0,9933 | 1,0027 | 54,48 | 2,0 | 153,0 |
| W4 | 63 | 10 | 0,1587 | 1,0040 | 0,9733 | 21,82 | 2,0 | 54,0 |
| W5 | 60 | 5 | 0,0833 | 1,0240 | 0,9680 | 22,86 | 2,0 | 58,0 |
| W6 | 61 | 12 | 0,1967 | 1,0633 | 0,9600 | 42,36 | 3,0 | 42,0 |
| **Total** | **362** | **72** | **0,1989** | **1,0083** | **1,0032** | **232,26** | **2,0** | **153,0** |

**Fills:** 72 fills en 72 sesiones distintas, **1 por sesión**; 290 de 362 sin fill (tasa de actividad 19,89 %; **`Fills/sesión` = `Fills ÷ Sesiones` = 0,1989**), máximo 1. La distribución es `{0: 290, 1: 72}`; no hay sesiones con 2+ fills.

**Slippage:** entrada `n=72`, media **1,0083 ticks**, mediana 1,0, p95 1,076, rango 0,68–1,48; **62/72 exactamente +1 tick**, 6 por encima y 4 por debajo. Salida `n=62`, media **1,0032 ticks**, mediana 1,0, p95 1,456, rango 0,52–1,48; **53/62 exactamente −1 tick**. Coste **120,02 + 112,24 = 232,26 USD**, ya incorporado en el bruto `signal_price`; no se suma otra vez. El coste por ventana se agrega desde `per_trade` (`qty × ticks × 0,5`) y cuadra con el total del JSON.

**Latencia:** `n=72`, media **660 s (11,0 min)**, mediana **120 s (2,0 min)**, p05 120 s, p95 **3.042 s (50,7 min)**, máximo **9.180 s (153 min)**. 44 fills a 2 min y 7 a 3 min; W6 es la única ventana con mediana 3 min. Es latencia de **replay paper**: `latency_ms=0`, la orden se arma en `entry_ts−60` y el fill se registra en `entry_ts`; no mide red ni bróker.

**Veredicto de la auditoría: `survives=false`.** DB `signal_price` 4.883,88; reprecio `next_open` con salidas fijas 2.023,88; harness `next_open` 1.481,62; original 661,44; delta **+820,18**; fill effect **3.069,04**; p=0,501 (R2-S; IC95 % [−1.865,60; 3.018,68], incluye cero). No sobrevive como mejora robusta ni ejecutable.

## 4. Los tres pasos retenidos

### Paso 1 — Contabilidad de fills (`next_open` + límite causal)

| Modelo | Ops | Neto | PF | DD | OOS neto | OOS PF |
|---|---|---|---|---|---|---|
| signal_price (lo que reporta hoy) | 72 | 4.550,66 | 1,58 | 1.330,82 | +251,26 | 1,12 |
| next_open (honesto) | 72 | 1.481,62 | 1,17 | 2.054,46 | −668,00 | 0,71 |

- **Decisión que cambia:** si la viva es rentable. Pasa de 4.550,66 a 1.481,62.
- **Efecto medido:** −3.069,04 (67,4 %);
  9 TP fantasma = 4.028,88.
- **Coste:** cero ejecuciones nuevas; es un cambio de métrica, no del bot.
- **Estado:** medido.

### Paso 2 — Entrada por retroceso del 30 % del OR (`retr30`)

| Variante | Ops | Neto | PF | DD | OOS ops | OOS neto | OOS PF | OOS DD |
|---|---|---|---|---|---|---|---|---|
| viva honesta | 72 | 1.481,62 | 1,17 | 2.054,46 | 17 | −668,00 | 0,71 | 983,04 |
| retr30 | 68 | 4.291,10 | 1,67 | 1.683,42 | 12 | +610,04 | 1,44 | 423,70 |

- **Decisión que cambia:** la entrada (0,382 → 0,30); el resto de la viva no se toca.
- **Efecto medido 1×:** 4.291,10, PF 1,67, DD 1.683,42, OOS
  +610,04 (PF 1,44, DD 423,70).
  Δ vs viva: +2.809,48 neto y +1.278,04 OOS.
- **Coste:** un parámetro; 4 operaciones menos (68 vs 72); DD −371,04.
- **Significancia:** **pendiente** (la fase combine no se ejecutó en esta pasada).

### Paso 3 — Gate de coste 2× y sizing sobre `retr30`

Evidencia 1× ya medida; el 2× no se lanzó:

| Variante 1× | Ops | Neto | PF | DD | OOS neto | OOS PF |
|---|---|---|---|---|---|---|
| retr30 | 68 | 4.291,10 | 1,67 | 1.683,42 | +610,04 | 1,44 |
| retr30 + riesgo 0,80 % | 68 | 2.914,46 | 1,59 | 1.090,00 | −91,04 | 0,92 |

**Estado: NO INICIADO.** No se lanzó la fase 2× ni el combine. El gate consiste en exigir
DD < 2.000 a 2×.

- **Decisión que cambia:** desplegar o no, y con qué riesgo.
- **Lectura 1×:** bajar el riesgo a 0,80 % deja el DD en 1.090,00 y el OOS en
  −91,04 (PF 0,92) frente a DD 1.683,42 y OOS
  +610,04 de retr30: no es una mejora gratuita. Si retr30 no pasa el gate, la conclusión
  es no desplegar, no bajar riesgo.
- **Gate pendiente:** si `retr30` no pasa 2× con DD < 2.000, no se despliega.

## 5. Descartes

Ninguna de estas variantes se ha vuelto a ejecutar en 2×; el descarte se apoya en lo ya medido a 1×.
La tabla agrupa las familias para no volver a listar las 32 variantes una por una.

| Grupo | N | Neto 1× | DD 1× | OOS neto | Motivo |
|---|---|---|---|---|---|
| Sensibilidad de entrada | 2 | 5.216,90 a 5.285,00 | 1.385,82 a 1.731,24 | −258,40 a −217,04 | Todo el neto es IS; el OOS pierde. Confirma 0,30 como pico, no un rango. |
| Entrada + salida | 1 | 3.926,62 | 2.374,48 | +613,54 | Dominada por retr30: el OOS apenas mejora y el DD se dispara. |
| Entrada + sizing | 1 | 2.914,46 | 1.090,00 | −91,04 | Baja el DD pero el OOS se vuelve negativo: el sizing se come el edge. |
| Salida (TP) | 2 | 2.491,90 a 3.518,16 | 1.756,52 a 1.787,56 | −215,50 a +1,00 | El TP ancho gana solo en IS; el OOS es ruido. No hay decisión que sostener. |
| Filtros | 4 | 258,66 a 1.853,58 | 1.698,28 a 3.092,26 | −851,66 a −413,56 | Ningún filtro sobrevive OOS; maxwidth rompe el DD y smt_off lo destroza. |
| Stop / retest / validez | 5 | −1.033,74 a 2.196,42 | 1.817,02 a 2.748,02 | −2.000,14 a −43,48 | Ninguno supera a la viva honesta en OOS; valid150 además pierde dinero. |
| Time-stop | 3 | 415,62 a 1.208,62 | 1.440,16 a 1.778,16 | −668,00 a +356,76 | Los tres quedan por debajo de la viva; el de 120 deja el OOS idéntico. |
| Límite causal | 3 | 350,08 a 1.143,50 | 1.398,50 a 1.908,40 | −880,34 a −374,18 | Ahorra coste de entrada pero pierde las operaciones que sí corrían; los no-fills no compensan. |
| Sizing y combinaciones | 10 | 95,38 a 1.462,34 | 629,94 a 2.049,48 | −745,10 a −191,20 | Todos por debajo de la viva honesta; son perillas de DD, no propuestas. |
| Referencia | 1 | 661,44 | 1.967,82 | −1.895,44 | No es una propuesta: es la referencia de comparación. |

`original_next_open` no es una propuesta: es la referencia.

## 6. Límites y lo que sigue sin medir

- **Potencia:** el MDE80 y el p-valor de `retr30` quedan pendientes; la fase combine no se ejecutó. El
  diseño no tiene potencia para convertir el +2.809,48 en una promoción.
- **Forward real, H1, cola y parciales del bróker:** fuera del alcance; no se usó H1.
- **Sizing intermedio** y **contratos 7/6**: no se probaron a 2×; solo 0,80/0,70/0,60.
- **Variantes descartadas a 2×:** no se ejecutaron, por diseño de esta pasada.
- **Tasa de fill en vivo:** la auditoría mide ejecutabilidad sobre barras, no la cola real del bróker.
- **`retr30` con TP 3R** solo está medido como `retr30_tp30` (dominada); no se probó otra combinación.

## 7. Método, artefactos y estado

- Re-simulación W1–W6 (362 sesiones), mismo dataset y ventanas, capital 25.000, comisión 0,62/lado y
  1 tick. Fill `next_open` (open de la vela de fill) y límite causal con TTL. **Solo 1×**: la fase 2× y el
  combine no se ejecutaron en esta pasada.
- IS = W1–W4; OOS = W5–W6. El bootstrap final (combine) no se ejecutó; el p-valor de `retr30` queda
  pendiente para el gate del paso 3.
- Artefactos: `improvement_proposals_20261126_1x.json` (sha256 `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247`),
  `8765_live_config_20261126.json` (sha256 `c08a100f1f9e2f7bd53b117cf2756897b82ad2974e6db7fa58005aaf935546c3`),
  `fill_audit_8765_20261126.json` (sha256 `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0`),
  `fill_audit_live_metrics_20261126.json` (sha256 `1312681438bdb6a883a84adef58a93baee348d1cccc80afd0e35e680b4dd0f52`; tabla de slippage/latencia/fills, `survives=false`).
- Runner: `run_improvement_proposals_20261126.py` (sha256 `7b6c4cb5b5b65aaeaf7de3e2c758de5c4a633374824b8c1879e159278464bd61`);
  captura: `capture_live_config_20261126.py`; render: `render_final_report_20261126.py`.
- Restricciones respetadas: sin escrituras en config/DB/H1, sin reiniciar el 8765, sin commits ni pushes.
  El 8765 sigue escuchando en 127.0.0.1:8765 (PID 16016) y su config conserva
  el sha256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- La config ya figuraba como `M` en git **antes** de esta pasada (mtime 2026-11-26T00:37:37.678701+00:00,
  cambio manual previo). La pasada la leyó con el mismo sha256 antes y después y no la escribió; la DB
  conserva su sha256 (4b56cb4e36572b59…) y sus 72 trades / 4.883,88.
