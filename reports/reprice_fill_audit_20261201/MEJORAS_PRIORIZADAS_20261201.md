# Mejoras priorizadas sobre el lock repreciado `next_open`

**Run:** `MEJORAS-NEXT-OPEN-8765-20261201`
**Fecha:** 2026-12-01
**Base:** lock repreciado `manual_next_open` — **1.481,62 USD**, DD **2.054,46**, PF **1,17**, 72 trades.
**Comparador:** original — **661,44 USD**, DD 1.967,82, PF 1,13.
**Alcance:** 11 variantes con el mismo motor de replay, dataset, ventanas y política de capital (25.000 por ventana, 1×). Cero peticiones al 8765, DB no abierta, config intacta, sin commit.

**Regla de orden:** rentabilidad esperada = delta de neto frente al lock repreciado. No se ordena por elegancia, ni por p-valor, ni por el headline `signal_price`.

**Resumen:** ninguna propuesta alcanza significancia al 5%. La primera es **`retr30`** (+2.809,48; p=0,1396; DD -371,04; sobrevive 110,22% del delta bajo el haircut all-in). Le siguen **`tp30`** (+2.036,54; p=0,0998) y **`excl_1130`** (+1.381,12; p=0,4268; el que más baja el DD: -1.242,98). Cuatro propuestas se rechazan con números por destruir neto: `retest12`, `risk080`, `msl200` y `validity90`. **No hay ninguna propuesta lista para producción:** la primera a validar en un A/B pre-registrado es `retr30`.

---

## 1. Método

| Control | Valor |
|---|---|
| Motor | `server.backtest._simulate` vía `reports/backtest/_manual_common.py` (el mismo del reprecio) |
| Dataset | `data/bars.csv` (SHA256 `1cc455e9…03f0af8a`), serie ajustada por roll |
| Ventanas | W1–W6, 362 sesiones, 2025-01-10 a 2026-06-30 |
| Capital | 25.000 por ventana, 1×, sin reset adicional |
| Fill | `next_open` en todas las variantes, incluido el lock |
| Bootstrap | pareado por sesión, bloques móviles circulares, 362 sesiones, bloque 20, 10.000 remuestras, semilla 20250102 |
| Haircut all-in | entrada al open de `entry_ts+60 s` con slip adverso de **2 ticks**, salida registrada, fees y **MOC 2 ticks** restados; por operación |
| Serie del haircut | `data/real/bars_mnq_nq_es_1m_roll_adjusted.csv`; coincide 72/72 con las entradas del motor (la cruda, 1/72) |
| Holdout | no usado |
| Runtime | 1.064 s de motor + 21 s de análisis (resultado bruto cacheado) |

El lock reproduce exactamente **1.481,62 / 2.054,46 / 1,17 / 72 trades**, y la original **661,44**. Las tres hipótesis previas reproducen sus puntos: `retr30` 4.291,10; `tp30` 3.518,16; `excl_1130` 2.862,74.

---

## 2. Ranking por rentabilidad esperada

### 2.1 Neto y bootstrap

| # | Propuesta | Cambio exacto | Neto | Δ vs lock | p | IC95% del Δ | Neto vs original | Δ vs original | p vs original | IC95% del Δ vs original |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|---|
| 1 | **`retr30`** | `or_retracement_pct` 0,382→0,30 | **4.291,10** | **2.809,48** | 0,1396 | [-962,15; 6.526,19] | 4.291,10 | 3.629,66 | 0,1786 | [-1.909,14; 8.713,35] |
| 2 | **`tp30`** | `tp_rr` 2,0→3,0 | **3.518,16** | **2.036,54** | 0,0998 | [-408,48; 4.568,04] | 3.518,16 | 2.856,72 | 0,3268 | [-2.748,36; 8.944,46] |
| 3 | **`excl_1130`** | excluir entradas 11:30–12:30 | **2.862,74** | **1.381,12** | 0,4268 | [-2.126,31; 4.762,04] | 2.862,74 | 2.201,30 | 0,3690 | [-2.542,23; 6.865,19] |
| 4 | `minstop025` | `min_stop_or_ratio` 0→0,25 | 1.853,58 | 371,96 | 0,8350 | [-3.014,96; 3.859,02] | 1.853,58 | 1.192,14 | 0,5176 | [-2.130,79; 4.875,80] |
| 5 | `trigger_close` | `entry_trigger` touch→close | 1.748,32 | 266,70 | 0,8142 | [-2.179,50; 2.604,97] | 1.748,32 | 1.086,88 | 0,6948 | [-4.439,97; 6.625,87] |
| 6 | `mc5` | `max_contracts` 8→5 | 1.500,24 | 18,62 | 0,8804 | [-386,44; 365,18] | 1.500,24 | 838,80 | 0,7176 | [-3.603,76; 5.422,22] |
| 7 | `retest12` | `retest_tolerance_ticks` 24→12 | 1.322,74 | -158,88 | 0,8918 | [-2.008,88; 1.546,97] | 1.322,74 | 661,30 | 0,7792 | [-3.600,97; 5.358,02] |
| 8 | `risk080` | `risk_per_trade_pct` 1,0→0,8 | 1.178,18 | -303,44 | 0,7244 | [-1.884,94; 1.252,14] | 1.178,18 | 516,74 | 0,8010 | [-3.708,85; 4.688,67] |
| 9 | `msl200` | `max_sl_ticks` 300→200 | 13,26 | -1.468,36 | 0,2900 | [-4.350,50; 1.035,53] | 13,26 | -648,18 | 0,8212 | [-5.885,59; 4.400,44] |
| 10 | `validity90` | `setup_validity_minutes` 210→90 | -807,64 | -2.289,26 | 0,0886 | [-5.055,32; 280,12] | -807,64 | -1.469,08 | 0,3892 | [-4.781,01; 2.008,59] |

**Ningún IC95% excluye cero.** El punto de `retr30` es el mayor, pero su IC es muy ancho: con 68 operaciones (frente a 72 del lock) y 362 sesiones, el test no puede separar +2.809 de cero.

### 2.2 Riesgo, concentración y haircut

| # | Propuesta | DD | ΔDD | All-in | Δ all-in | Supervivencia | Top-3 % | Mejor ventana % | Ventanas >0 | Trades |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `retr30` | 1.683,42 | -371,04 | **4.051,60** | **3.096,48** | 110,22% | 33,65% | 83,56% (W4) | 5/6 | 68 |
| 2 | `tp30` | 1.756,52 | -297,94 | 2.976,16 | 2.021,04 | 99,24% | 63,75% | 73,66% (W4) | 4/6 | 72 |
| 3 | `excl_1130` | **811,48** | **-1.242,98** | 2.229,74 | 1.274,62 | 92,29% | 47,68% | 63,29% (W4) | 5/6 | 44 |
| 4 | `minstop025` | 1.698,28 | -356,18 | 1.514,08 | 558,96 | 150,27% | 73,87% | 124,29% (W4) | 2/6 | 43 |
| 5 | `trigger_close` | 1.864,64 | -189,82 | 1.204,82 | 249,70 | 93,63% | 84,87% | 117,53% (W4) | 3/6 | 70 |
| 6 | `mc5` | 1.993,78 | -60,68 | 1.026,24 | 71,12 | 381,95% | 95,31% | 173,44% (W4) | 3/6 | 72 |
| 7 | `retest12` | 1.877,54 | -176,92 | 1.090,74 | 135,62 | -85,36% | 108,50% | 156,10% (W4) | 2/6 | 73 |
| 8 | `risk080` | 1.565,68 | -488,78 | 770,18 | -184,94 | 60,95% | 101,86% | 176,11% (W4) | 2/6 | 72 |
| 9 | `msl200` | 2.169,90 | +115,44 | -349,74 | -1.304,86 | 88,87% | n/a | n/a | 2/6 | 48 |
| 10 | `validity90` | 1.975,92 | -78,54 | -987,64 | -1.942,76 | 84,86% | n/a | n/a | 1/6 | 46 |

Lecturas de riesgo:

- **`retr30`** mejora el DD (-371,04) y su delta **sobrevive al haircut** (4.051,60 frente a 955,12 del lock all-in). Pero el 83,56% de su neto viene de W4 y el top-3 aporta 33,65%: dependencia alta de una sola ventana.
- **`tp30`** baja el DD (-297,94) pero concentra el 63,75% en el top-3 y el 73,66% en W4; solo 4/6 ventanas positivas.
- **`excl_1130`** es el mejor en DD (811,48; -1.242,98) y mantiene 5/6 ventanas, pero su delta no es significativo (p=0,4268) y pierde 28 operaciones.
- **`minstop025`** y **`trigger_close`** mejoran el neto punto pero concentran el 73,87% y el 84,87% en el top-3 y solo 2–3 ventanas positivas: no son una mejora robusta.
- **`mc5`** deja el neto prácticamente igual (+18,62): los contratos 6–8 del lock apenas aportan y el cap a 5 reduce el DD solo 60,68. No es una palanca de rentabilidad.
- Los cuatro rechazados empeoran el neto; `risk080` baja el DD 488,78 pero cuesta 303,44 de neto; `msl200` además **empeora** el DD (+115,44).

La "supervivencia" se define como `Δ all-in / Δ next_open`; valores >100% significan que el lock pierde más con el haircut que la variante, no que el haircut regale dinero.

---

## 3. Detalle de las tres primeras

### 3.1 `retr30` — retroceso 0,382 → 0,30

- **Neto 4.291,10** (68 trades), Δ **+2.809,48** vs lock; DD 1.683,42 (-371,04).
- Bootstrap vs lock: **p=0,1396**, IC [-962,15; 6.526,19]. Vs original: Δ 3.629,66, p=0,1786, IC [-1.909,14; 8.713,35].
- **All-in 4.051,60**: el delta sobrevive 110,22% (el lock cae a 955,12 bajo el mismo haircut).
- Riesgo: 83,56% del neto en W4; top-3 33,65%; 5/6 ventanas; p no significativo; 68 ops.
- **Veredicto: primera candidata a validación pre-registrada. No aplicar en vivo todavía.**

### 3.2 `tp30` — TP 2,0 → 3,0

- **Neto 3.518,16**, Δ **+2.036,54**; DD 1.756,52 (-297,94).
- Bootstrap vs lock: **p=0,0998**, IC [-408,48; 4.568,04]. Vs original: Δ 2.856,72, p=0,3268.
- **All-in 2.976,16**: sobrevive 99,24% del delta.
- Riesgo: top-3 63,75%, W4 73,66%, solo 4/6 ventanas positivas.
- **Veredicto: segunda; su ventaja es más frágil que la de `retr30` y su p no alcanza el 5%.**

### 3.3 `excl_1130` — excluir 11:30–12:30

- **Neto 2.862,74** (44 trades), Δ **+1.381,12**; DD **811,48** (-1.242,98).
- Bootstrap vs lock: **p=0,4268**, IC [-2.126,31; 4.762,04]. Vs original: Δ 2.201,30, p=0,3690.
- **All-in 2.229,74**: sobrevive 92,29%.
- Riesgo: 5/6 ventanas, W4 63,29%, top-3 47,68%; quita 28 operaciones.
- **Veredicto: el mejor perfil de DD, pero no significativo. Úsese como reductor de riesgo, no como fuente principal de neto.**

---

## 4. El problema de las 23 no llenables y las 9 nunca llenables

Bajo el lock repreciado, los grupos de fillabilidad (medidos con `next_open`, no con `signal_price`) son:

| Grupo | Trades | Neto `next_open` | % del neto |
|---|---:|---:|---:|
| Llenable en la barra de fill | 49 | 286,58 | 19,34% |
| No llenable en la barra de fill | 23 | **1.195,04** | 80,66% |
| **Nunca llenable antes de la salida** | **9** | **2.287,86** | 154,42% |
| Llenable en algún momento antes de la salida | 63 | **-806,24** | -54,42% |

**Consecuencia numérica:** filtrar las señales «no llenables» o «nunca llenables» **destruye** el resultado:

- excluir las 23 no llenables deja el neto en **286,58** (pierde 1.195,04);
- excluir las 9 nunca llenables deja el neto en **-806,24** (pierde 2.287,86).

Por tanto, el problema de las 9/23 **no es de selección de señales: es de precio de fill**. `next_open` ya lo corrige; un filtro de fillabilidad sería contraproducente. Queda rechazada explícitamente cualquier propuesta de «no operar señales sin fill pasivo».

---

## 5. Rechazos explícitos con números

### 5.1 Solo rentable bajo `signal_price` (headline)

- La config viva, con `signal_price`, da **4.550,66**; con `next_open`, **1.481,62**. El **efecto fill 3.069,04** (67,4% del neto headline) **no es capturable**; su bootstrap da p<0,0001, es decir, es un sesgo sistemático, no una casualidad.
- `retr30` bajo headline: 4.291,10 frente a 4.883,88 = **-592,78**. `tp30`: **-1.365,72**. `excl_1130`: **-2.021,14**. Una clasificación por headline **rechazaría las tres mejores propuestas**. Por eso el headline queda inhabilitado como criterio de selección, no solo como base de medición.
- **Regla aplicada:** toda propuesta se mide contra 1.481,62; cualquier ventaja que solo exista bajo `signal_price` se rechaza por no ejecutable.

### 5.2 Propuestas que no superan al lock (rechazadas)

| Propuesta | Δ neto | Motivo |
|---|---:|---|
| `retest12` | **-158,88** | Empeora el neto; su mejora de DD (-176,92) no compensa. Rechazada. |
| `risk080` | **-303,44** | Baja el DD 488,78 pero cuesta 303,44 de neto; peor R/R. Rechazada. |
| `msl200` | **-1.468,36** | Destruye el neto y **empeora** el DD (+115,44). Rechazada. |
| `validity90` | **-2.289,26** | El mejor p de la tabla (0,0886) pero con signo negativo: acortar la validez de 210 a 90 minutos destruye la estrategia. Rechazada. |

### 5.3 Aumentar tamaño

`mc5` (cap 5) da +18,62 frente al lock con cap 8: los contratos 6–8 aportan **18,62 USD** en 362 sesiones y añaden 60,68 de DD. Subir tamaño no es una mejora de rentabilidad; el sizing actual ya está en el punto de rendimientos decrecientes.

---

## 6. Recomendación priorizada

1. **Aplicar primero: nada en producción.** Ninguna propuesta pasa p<0,05 ni un OOS. Lo primero que debe aplicarse es la disciplina de medir contra 1.481,62 (ya vigente).
2. **Primera a validar (pre-registrada): `retr30`.** Mayor Δ (+2.809,48), DD -371,04, sobrevive 110,22% al all-in, 5/6 ventanas. Gate: A/B `next_open` 1×/2×, OOS W5–W6, DD<2.000, p<0,05 tras corrección, y W4 ≤70% del neto. Si falla, no se adopta.
3. **Segunda: `tp30`**, solo si `retr30` falla o como contraste. Su punto es +2.036,54 pero concentra 63,75% en top-3 y 4/6 ventanas.
4. **Reductor de DD, no de neto: `excl_1130`.** DD 811,48; útil si el objetivo es bajar riesgo, pero p=0,4268 y quita 28 operaciones.
5. **Requieren más evidencia y no se priorizan:** `minstop025`, `trigger_close`, `mc5`.
6. **No tocar:** `risk080`, `retest12`, `msl200`, `validity90`; el filtro de las 23/9; el `fill_model` (nunca volver a `signal_price`); la validez 210, el `max_sl_ticks` 300 y la tolerancia 24, que son precisamente lo que estas variantes empeoran.

---

## 7. Límites

- **Selección:** las 72 señales están condicionadas al ledger original; el reprecio no regenera señales.
- **In-sample:** W1–W6, sin OOS. Los p-valores no corrigen multiplicidad (10 variantes).
- **Concentración:** W4 domina todas las variantes; el resultado puede no repetirse en otro régimen.
- **Haircut:** se aplica por operación con salidas fijas; no re-simula stops/targets con la nueva entrada. La supervivencia es una cota, no un ledger con latencia/MOC.
- **Capital:** 25.000 por ventana, no equity continuo de la DB.
- **2×:** no ejecutado.

---

## 8. Artefactos y reproducción

| Rol | Ruta |
|---|---|
| Resultado de las 11 variantes | `reports/reprice_fill_audit_20261201/improvements_next_open_20261201.json` |
| Bruto congelado del motor | `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` |
| Runner | `reports/reprice_fill_audit_20261201/improvements_next_open_20261201.py` |
| Verificador | `reports/reprice_fill_audit_20261201/verify_improvements_20261201.py` |
| Lock e informe de reprecio | `reports/reprice_fill_audit_20261201/INFORME_REPRECIO_FILL_20261201.md` |
| Hashes | `reports/reprice_fill_audit_20261201/SHA256SUMS` |

```bash
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/improvements_next_open_20261201.py
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/verify_improvements_20261201.py
sha256sum -c reports/reprice_fill_audit_20261201/SHA256SUMS
```

El runner reutiliza `improvements_raw_20261201.json` si los parches coinciden; el motor solo se repite si se borra el bruto.

---

## 9. No mutación

| Control | Resultado |
|---|---|
| Config viva | `1b981d24…d945f81c` antes y después |
| DB viva | `4b56cb4e…dedab07a`, no abierta por el runner |
| Proceso 8765 | PID 16016, arranque 2026-11-25 17:16:56, sin reinicio |
| Peticiones al 8765 | **0** |
| Órdenes / estrategia | 0 / no ejecutada en el 8765 |
| Holdout | no usado |
| HEAD | `58beff9`, sin commit ni push |
| Lock repreciado | 1.481,62 / 2.054,46 / 1,17 sin cambio |
