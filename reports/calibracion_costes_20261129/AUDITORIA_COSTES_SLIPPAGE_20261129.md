# Auditoría de costes y slippage del ledger — modelo 1×/2×, qty y Δ no-fee

**Run:** `AUDITORIA-COSTES-SLIPPAGE-20261129` · **Schema:** `costes-slippage-20261129-v3`  
**Fecha:** 2026-11-29 · **Estado:** `audit_and_frozen_model` · `can_execute=false`  
**Naturaleza:** read-only. No se consultó el 8765, no se abrió su DB, no se escribió config, no se leyó H1 ni 742 y no se ejecutó forward/replay/backtest/paper.

## 0. Veredicto

- **El 62/72 no es una calibración: es la proporción de señales on-grid; la identidad de redondeo se cumple en 72/72.** `entry_price == round((signal_entry + 1 tick)/tick)*tick` en **72/72** casos. Los 62 exactos son las 62 señales que ya estaban en la rejilla del tick; los 10 no-1 son las 10 que no lo estaban.
- **Sobre el set ejecutable, el conteo es 54/63, no 62/72.** Los 9 `never_fillable` incluyen 8 exactos +1 y 1 redondeo; el 62/72 mezcla ejecutables y no-fills.
- **La distribución es casi degenerada:** media 1.0083, SD 0.0957, min 0.68, max 1.48; 4 por debajo de 1 tick y 6 por encima, todos adversos (mínimo 0.68); ninguno favorable.
- **`fill_ticks_vs_ref` del ledger `next_open` no es slippage.** Es gap + slip: el gap open-ref tiene media 19.58 ticks, SD 49.94, rango [-101, 209]. El slip del modelo, relativo al open, es exactamente 1 tick en 1× y 2 en 2× (72/72).
- **Las fees son exactas al contrato:** DB 295,12 / 238 contratos = 1,24; 1× 262,88 / 212 = 1,24; 2× 525,76 / 212 = 2,48. No hay línea de exchange/regulatoria en el ledger.
- **El 2× es un re-run mecánico, no una calibración independiente:** duplica comisión y slippage, pero no el cap, no el modelo de fill y no el set de no-fills. En L el delta es 466,88 = 262,88 fees + 204,00 slippage; en T hay una excepción de qty (216 → 215) identificada en 6.1.
- **Qty y Δ no-fee:** C 72,00 + 48,00 + 15,50 + 0,00 = **135,50**; R 80,00 + 33,50 + 27,50 + 0,00 = **141,00**; T 108,00 + 56,50 + 30,50 + 0,00 = 195,00, menos **−114,00** de qty = **81,00** observado. La política es `qty_2x = qty_1x`; no se normaliza en los totales.
- **El MOC está a cero en el ledger actual.** 10 salidas de sesión en L (16 contratos) no pagan slippage de salida: faltan 8,00 en 1× y 16,00 en 2×. El modelo congelado los incluye con 1/2 ticks.
- **Modelo congelado:** `COST-1X2X-20261129` v1.2.0, fees actuales 0,62/1,24, MOC 1/2, `qty_2x=qty_1x`, `next_open`. Lock `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` y SHA-256 en `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.sha256`. La validación de fills está diseñada, no ejecutada, y no autoriza live.

## 1. Fuentes y alcance

| Fuente | Uso | SHA-256 |
|---|---|---|
| `reports/autoloop/fill_audit_8765_20261126.json` | fill_audit | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl` | ledger | `624066755a85edcf7d45ebaac448bcefad8a2f31659b858ad4826ac762fb085a` |
| `profiles/live_8765/config.json` | live_config | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `reports/autoloop/exec_v2_phase0_20261129/phase0_exec_v2.py` | phase0_script | `9c285d0bb42f836959ee06e6a69edf34f35563662e3b9f1280fabb7ee84396dc` |
| `reports/autoloop/exec_v2_phase0_20261129/phase0_exec_v2_20261129.json` | phase0_json | `8d21083eb6599ef38fed5f274c1026d95fd54c2537a2ecd2ca4c60bfa127d499` |
| `reports/autoloop/exec_v2_phase0_20261129/FASE0_EXEC_V2_20261129.md` | phase0_report | `3a169fa349d46eb4b99bc96317263e35e940ac680d537484caac53a53021e6aa` |

No se usa la DB viva: el audit de fills es el JSON `fill_audit_8765_20261126.json`; el ledger es `ledger_exec_v2_phase0.jsonl`; la config solo se lee para tick/commission.

## 2. El 62/72, desmontado

| Métrica | Valor |
|---|---:|
| Trades en la DB | 72 |
| Slips exactamente +1 tick | **62** |
| Slips < 1 tick (pero > 0) | 4 |
| Slips > 1 tick | 6 |
| Media / SD | 1.0083 / 0.0957 |
| Mín / p50 / p95 / máx | 0.68 / 1.00 / 1.076 / 1.48 |
| Set ejecutable (63) exact +1 | **54/63** |
| No-fills (9) exact +1 | 8/9 |
| Identidad determinista | **72/72** |
| Señales ya en la rejilla del tick | 62/72 |
| Sin redondeo, +1 tick exacto | 62/72 |

**Qué significa:** el motor suma 1 tick al precio de señal y redondea al tick. Si la señal ya está en la rejilla, el slip es exactamente 1; si no, el redondeo produce 0,68–1,48. No hay una distribución de mercado detrás: el 62/72 es la proporción de señales on-grid, no una frecuencia de slippage.

### 2.1 Los 10 que no son +1

| Señal | Dir | Signal | Entry | Slip (ticks) | Grupo | Qty | P&L |
|---|---|---:|---:|---:|---|---:|---:|
| `2025-01-15-long-1736953200` | long | 23010.30 | 23010.50 | 0.80 | fillable_at_fill_bar | 6 | -256.44 |
| `2025-07-11-long-1752242400` | long | 24262.08 | 24262.25 | 0.68 | fillable_at_fill_bar | 2 | 180.52 |
| `2025-07-30-long-1753890300` | long | 24831.91 | 24832.25 | 1.36 | fillable_at_fill_bar | 5 | -246.20 |
| `2025-08-26-long-1756217700` | long | 24818.05 | 24818.25 | 0.80 | never_fillable_before_exit | 8 | 378.08 |
| `2025-09-04-short-1756994400` | short | 24825.51 | 24825.25 | 1.04 | fillable_at_fill_bar | 2 | -235.48 |
| `2025-11-28-long-1764345600` | long | 26459.24 | 26459.50 | 1.04 | fillable_at_fill_bar | 3 | 545.28 |
| `2026-01-13-short-1768316400` | short | 26873.53 | 26873.25 | 1.12 | fillable_at_fill_bar | 7 | -281.68 |
| `2026-04-09-short-1775744100` | short | 25605.74 | 25605.50 | 0.96 | fillable_later | 2 | -272.48 |
| `2026-04-23-long-1776956400` | long | 27610.88 | 27611.25 | 1.48 | fillable_at_fill_bar | 3 | -288.72 |
| `2026-05-19-short-1779199200` | short | 29463.83 | 29463.50 | 1.32 | fillable_at_fill_bar | 4 | -270.96 |

**Composición:** 8 fillable_at_fill_bar, 1 fillable_later, 1 never_fillable_before_exit; 6 long, 4 short. El único no-fill con redondeo es `2025-08-26-long-1756217700` (0,80); los otros 8 no-fills son exactos +1.

## 3. `fill_ticks_vs_ref` no es slippage

| Campo | Qué mide | Media | SD | Mín | Máx |
|---|---|---:|---:|---:|---:|
| `entry_slip_ticks` (DB) | entry vs signal | 1.0083 | 0.0957 | 0.68 | 1.48 |
| `next_open_delta_ticks` (DB) | next_open vs entry DB | 18.5694 | 49.9366 | -102 | 208 |
| `gap_open_ref` (ledger L 1×) | open vs ref | 19.5778 | 49.9384 | -101 | 209 |
| `fill_vs_ref` (ledger L 1×) | fill vs ref = gap + slip | 20.5778 | 49.9384 | -100 | 210 |
| `fill_vs_ref` (ledger L 2×) | ídem, +1 tick | 21.5778 | 49.9384 | -99 | 211 |

El slip del modelo relativo al open es **exactamente 1 tick** en 1× (72/72) y **2 ticks** en 2× (72/72), con SD 0. La dispersión de `fill_ticks_vs_ref` es el gap del open contra el nivel de señal, no una calibración de slippage.

## 4. Fees

| Base | Fees | Contratos | Fee/contrato | Mismatch |
|---|---:|---:|---:|---:|
| DB audit (1×) | 295.12 | 238 | 1.2400 | 0 |
| Ledger C 1x | 178.56 | 144 | 1.2400 | 0 |
| Ledger C 2x | 357.12 | 144 | 2.4800 | 0 |
| Ledger L 1x | 262.88 | 212 | 1.2400 | 0 |
| Ledger L 2x | 525.76 | 212 | 2.4800 | 0 |
| Ledger R 1x | 198.40 | 160 | 1.2400 | 0 |
| Ledger R 2x | 396.80 | 160 | 2.4800 | 0 |
| Ledger T 1x | 267.84 | 216 | 1.2400 | 0 |
| Ledger T 2x | 533.20 | 215 | 2.4800 | 0 |

La identidad `fees = commission_side × 2 × qty` se cumple en todas las filas. **No hay exchange, clearing ni regulatoria** en el ledger: si el bróker los cobra, el 1× está subestimado. El 2× duplica la comisión, no añade una fee nueva.

## 5. Salidas: stop, TP y MOC

| Brazo/coste | Stop (n/qty/net) | TP (n/qty/net) | MOC (n/qty/net) | MOC faltante | Net | Net con MOC |
|---|---:|---:|---:|---:|---:|---:|
| C 1x | 24/96/-4890.04 | 9/36/4445.86 | 5/12/1105.62 | 6.00 | 661.44 | 655.44 |
| C 2x | 24/96/-5105.08 | 9/36/4367.72 | 5/12/1084.74 | 12.00 | 347.38 | 335.38 |
| L 1x | 36/109/-8553.16 | 26/87/8954.12 | 10/16/1080.66 | 8.00 | 1481.62 | 1473.62 |
| L 2x | 36/109/-8797.32 | 26/87/8759.24 | 10/16/1052.82 | 16.00 | 1014.74 | 998.74 |
| R 1x | 29/67/-6237.58 | 23/58/8744.58 | 16/35/1784.10 | 17.50 | 4291.10 | 4273.60 |
| R 2x | 29/67/-6387.66 | 23/58/8616.16 | 16/35/1723.20 | 35.00 | 3951.70 | 3916.70 |
| T 1x | 37/113/-8929.12 | 15/61/8706.36 | 20/42/3740.92 | 21.00 | 3518.16 | 3497.16 |
| T 2x | 37/112/-9065.76 | 15/61/8569.72 | 20/42/3667.84 | 42.00 | 3171.80 | 3129.80 |

En L 1×, stop vs nivel: media -1.0489, rango [-1.48, -0.52]; TP: media -0.9769, rango [-1.00, -0.56]. El signo es adverso; el redondeo explica los valores que no son exactamente −1.

**MOC:** el ledger actual cierra a `close` con 0 ticks de slippage. El modelo congelado aplica 1 tick en 1× y 2 en 2×. En L son 10 trades/16 contratos: 8,00 y 16,00 USD; en C 6,00/12,00 USD; en R 17,50/35,00 USD; en T 21,00/42,00 USD.

## 6. 1×/2×: qué es y qué no es

| Brazo | Net 1× | Net 2× | Δ 2× | Δ fees | Δ no-fee | Qty 1×/2× | Net 1× con MOC | Net 2× con MOC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C | 661.44 | 347.38 | 314.06 | 178.56 | 135.50 | 144/144 | 655.44 | 335.38 |
| L | 1481.62 | 1014.74 | 466.88 | 262.88 | 204.00 | 212/212 | 1473.62 | 998.74 |
| R | 4291.10 | 3951.70 | 339.40 | 198.40 | 141.00 | 160/160 | 4273.60 | 3916.70 |
| T | 3518.16 | 3171.80 | 346.36 | 265.36 | 81.00 | 216/215 | 3497.16 | 3129.80 |

En L, el Δ de 466,88 se descompone exactamente en 262,88 de fees + 204,00 de slippage (entrada 106,00 + stop/TP 98,00; MOC 0 en el legacy). En C/R/T el Δ no-fee se descompone abajo por entrada, stop, TP y MOC; T además tiene un efecto qty. El 2× es un **re-run** con coste doble, no un overlay contable puro. No hay cambio de signo en C/L/R/T, pero eso no lo convierte en una validación de fills.

### 6.1 Política de qty y Δ no-fee C/R/T

**Política:** `qty_2x = qty_1x` por señal. La qty se fija una vez desde el plan de riesgo 1×/señal y no se re-dimensiona con el fill o el stop 2×. La excepción observada se reporta; no se aplica a los totales.

| Brazo | Entrada | Stop | TP | MOC | Subtotal mismo qty | Efecto qty | Δ no-fee observado |
|---|---:|---:|---:|---:|---:|---:|---:|
| C | 72.00 | 48.00 | 15.50 | 0.00 | 135.50 | 0.00 | 135.50 |
| R | 80.00 | 33.50 | 27.50 | 0.00 | 141.00 | 0.00 | 141.00 |
| T | 108.00 | 56.50 | 30.50 | 0.00 | 195.00 | -114.00 | 81.00 |

**Signo:** positivo = 1× tiene mayor gross que 2×. Entrada = 1 tick extra sobre `fill`; stop/TP = 1 tick extra sobre la salida; MOC = 0 porque el legacy cierra a `close` sin slip. El subtotal usa la qty 1× (política same-qty); el efecto qty reconcilia el re-run observado.

**Excepción T:** `2025-09-03-long-1756909800` (long, stop_loss): qty **2 → 1**; entry 1×/2× 24759.25/24759.50, exit 24702.75/24702.50; gross -226.00/-114.00; net -228.48/-116.48. Efecto qty **-114.00**.

Es la única excepción de qty de C/R/T y explica el agregado T 216 → 215. El 2× usa 1 contrato en vez de 2; su P&L es menos negativo, por eso el efecto qty es -114.00. No es una mejora de coste: es menor tamaño. Aplicar la política cambiaría el net 2× de T; por eso el puente same-qty es una memo y los totales observados no se tocan.

**Lectura del puente:** en C y R no hay efecto qty: 135.50 y 141.00. En T, el subtotal same-qty es **195.00** y el observado **81.00**; la diferencia es **-114.00**. El MOC observado es 0,00 en los tres brazos; el MOC propuesto 1/2 ticks no está incluido en estos totales.

**Lo que el 2× no testea:** cola, latencia, fills parciales, impacto, spread, tamaño, volatilidad, hora, ni una distribución de slippage. Solo testea que el resultado sobreviva a duplicar un supuesto constante.

## 7. Modelo 1×/2× congelado

**Nombre:** `COST-1X2X-20261129` · **Versión:** 1.2.0 · **Estado:** `frozen` · `freeze_ready=true`.

**Decisión de freeze:** fees actuales 0,62/1,24 sin add-on; MOC 1 tick en 1× y 2 en 2×; `qty_2x=qty_1x`; `next_open` primario. La validación de fills queda diseñada y no ejecutada; el lock no autoriza live.

**Excepción histórica de qty:** T `2025-09-03-long-1756909800` usa 1 contrato en 2× frente a 2 en 1×. El modelo congelado exige reproducir 2; el ledger observado conserva 1 y no se normaliza en los totales.

| Parámetro | 1× | 2× | Regla |
|---|---:|---:|---|
| `commission_side_usd` | 0,62 | 1,24 | USD/contrato/lado; fees actuales congeladas, sin add-on |
| `entry_slip_ticks` | 1 | 2 | market `next_open`; redondear al tick |
| `stop_slip_ticks` | 1 | 2 | stop-market; gap al open menos slip |
| `tp_slip_ticks` | 1 | 2 | TP limit; gap al open si mejora; si no, target menos slip |
| `moc_slip_ticks` | 1 | 2 | **nuevo** vs legacy 0; market-on-close |
| `qty` | `qty_1x` | `qty_1x` | misma qty por señal; 2× no re-dimensiona |
| `cap_ticks` | 2 / 4 | 2 / 4 | primario/sensibilidad; no se escala con el coste |
| Fees round-trip | 1,24 | 2,48 | `commission_side × 2 × qty` |

**Fill primario:** `next_open`. **Prohibido:** `signal_price` (solo contrafactual). **Diagnósticos:** `limit_passive`, `limit_marketable`, `market_cap`, con su fill rate y `foregone`.

**Muestra:** 72 publicadas, 63 ejecutables, 9 no-fills. El denominador de validación es 63, no 72.

**Fórmulas:**

```text
entry  = round_to_tick(open + dir * entry_slip_ticks * tick)
stop   = long: min(open, stop) - stop_slip; short: max(open, stop) + stop_slip
tp     = limit: long max(open, target); short min(open, target); si no gapea, target - dir*tp_slip
moc    = close - dir * moc_slip_ticks * tick
qty    = qty_1x; qty_2x = qty_1x
fees   = commission_side_usd * 2 * qty
net    = gross - fees
nofee_bridge = entry + stop + tp + moc + qty_effect
```

**Redondeo:** `round_half_even` (Python `round`) para reproducir el ledger; fixture obligatorio en `.125`.

### 7.1 Lock y diseño de validación

- **Lock:** `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json`; SHA-256 en `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.sha256`.
- **Registro de freeze:** `reports/calibracion_costes_20261129/FREEZE_COST_1X2X_20261129.md`.
- **Diseño de validación:** `reports/calibracion_costes_20261129/VALIDACION_FILLS_BROKER_PAPER_20261129.md`; estado `designed_not_executed`; `can_execute=false`.
- **Alcance:** especificación de coste. No es una validación de fills, no es una autorización live y no toca el 8765.

## 8. Checklist de congelación y gates

### 8.1 Checklist de congelación (criterios)

1. Fijar la muestra: 72 publicadas, 63 ejecutables, 9 no-fills; no regenerar señales.
2. Fijar el modelo de fill primario: next_open; signal_price prohibido; diagnósticos separados.
3. Fijar 1x/2x: comisión, entry, stop, TP, MOC, cap y qty; sin cambios post-resultado.
4. Confirmar la fee schedule (commission + exchange/regulatoria) y su fuente.
5. Fijar el redondeo al tick y el fixture .125.
6. Fijar las reglas de gap: stop, TP limit, MOC.
7. Fijar la política de no-fills: P&L 0, contados, no imputados.
8. Escribir el JSON, SHA-256 y lock; status=frozen.
9. Pasar los acceptance tests y reproducir el legacy con moc=0.
10. No cambiar el modelo después de ver fills; cualquier cambio es nueva versión.

### 8.2 Gates

- G0 entry identity: dir*(fill-open)/tick == entry_slip_ticks en next_open.
- G1 fee identity: fees == commission_side*2*qty.
- G2 net identity: net == gross - fees.
- G3 exit identity: stop/TP/MOC según las fórmulas; fixture obligatorio.
- G4 2x monotonic: mismo fill/qty, 2x net <= 1x net; excepciones de qty/exit se reportan.
- G5 no-fill: P&L 0, contado, no imputado.
- G6 sample: 63 ejecutables, 9 no-fills.
- G7 signal_price fuera de validación.
- G8 sin 8765, H1, 742 ni ejecución.
- G9 qty identity: qty_2x == qty_1x por señal; la excepción T se reporta y no se normaliza en los totales.
- G10 freeze lock: SHA-256 del modelo, auditoría y diseño de validación coincide con el lock y su sidecar.

### 8.3 Acceptance tests

- Reproducir DB: 62/72, 54/63, identidad determinista 72/72, fees 295.12/238.
- Reproducir L next_open: 1x 1.481,62 y 2x 1.014,74 con moc=0; fees 262,88/525,76; entry exacto 72/72.
- Puente MOC: L 1x 1.473,62 y 2x 998,74; C 655,44/335,38; R 4.273,60/3.916,70; T 3.497,16/3.129,80.
- Qty policy: T exception 2025-09-03-long-1756909800 (2 -> 1); no-fee C 135,50, R 141,00, T 81,00 = 195,00 - 114,00 qty effect.
- Freeze: verificar COST-1X2X-20261129.lock.json y su sidecar SHA-256; el lock no autoriza ejecución.
- Fixture de gap stop/TP y MOC; identidad de redondeo .125.

## 9. Qué puede y qué no puede validar

**Puede:** fijar un envelope de coste reproducible, comparar 1×/2× con las mismas señales, separar fees/slippage/MOC y ver si un resultado sobrevive a duplicar el coste.

**No puede:** validar fills. El 62/72 es una identidad de redondeo; el 1×/2× es un supuesto; la cola, la latencia, los parciales y el impacto no están modelados. Los 9 no-fills son un problema del modelo de fill, no del coste.

## 10. Restricciones y verificación

- La política de qty y el puente no-fee se reconstruyen del ledger; no se re-ejecutó nada y los totales observados no cambiaron.
- No se consultó el 8765 por HTTP.
- No se abrió `profiles/live_8765/yedbot.db` ni `data/yedbot.db`.
- No se escribió ninguna config; `profiles/live_8765/config.json` conserva `1b981d24…f945f81c`.
- No se leyó H1 ni se usó la ventana 742.
- No se ejecutó forward, replay, backtest ni paper.
- No se ejecutó la validación de fills ni se enviaron órdenes a bróker/paper.
- No hay commit.

## 11. Siguiente paso

1. Verificar el lock y su sidecar SHA-256; el verificador debe quedar en verde.
2. Materializar el manifiesto de 72 señales (63 ejecutables, 9 no-fills) y el adaptador paper en un entorno separado del 8765.
3. Ejecutar la validación solo bajo un lock de ejecución nuevo, una pasada y sin re-run; hoy no está ejecutada.
4. El broker shadow prospective es un estudio separado; no reutiliza el 63/9 histórico como si fuera live.
5. El freeze no autoriza live ni cambia la config del 8765.

