# Misión 8765 — configuración manual vs original, y OOS carry full-P&L

**Fecha:** 2026-12-05
**Objeto:** (1) valorar la configuración manual que corre en `127.0.0.1:8765` frente a la original establecida; (2) ejecutar el paso 2 de §7 del pre-registro `CARRY-DN-FULL-PNL-20261205-01` (rev. 4 + AMEND-01) y entregar el veredicto del carry.
**Naturaleza:** backtests in-sample (bot) y OOS pre-registrado (carry). Sin órdenes, sin DB, sin holdout, sin commits.
**Aislamiento:** 8765 en PID **16016**, config `1b981d24…f81c`; DB con mtime 2026-11-26/23; HEAD `58beff9`.
**Veredicto:** bot **`NO_CHANGE`** (no cambiar el 8765); carry **`NO-GO`** (fallan E3/E4/E5).

---

## 0. Respuesta corta

1. **Bot 8765:** la config viva gana **+1.481,62 USD** (72 ops) frente a **+661,44** de la original (38 ops) en las mismas 362 sesiones, mismo feed y mismo fill. Δ **+820,18 USD (+124,0 %)**, PF 1,17 vs 1,13, pero DD **+86,64 USD** (2.054,46 vs 1.967,82) y 8 contratos máximos frente a 5. **No es concluyente** (bootstrap previo p=0,7266/0,7354) y **ambos brazos pierden fuera de W4**. No hay base para cambiar el 8765.
2. **Carry OOS:** **NO-GO**. La posición liquida el **2024-12-16** con el perp en **2,2605×** la entrada (límite E4 2,1298; liquidación 2,2363). El neto de +6.469,93 USD es un residuo direccional del spot (+126 %), no el carry: el wallet perp, incluido el funding, se escribe a cero. **Fallan E3, E4 y E5**; pasan E1, E2, E6, E7 y E8 (5/8).
3. **Funding corregido:** 6.224,83 USD brutos (6.149,83 netos), **1.828,25 menos** que el GO de notional fijo (8.053,08). El GO antiguo sobreestimaba el funding un 22,7 %.
4. **Mejoras:** en el bot, las tres palancas de retorno medidas son in-sample y de riesgo alto/medio (retroceso 0,33: +4.948,30; TP3: +2.036,54; filtro 0,25: +1.730,42); la única de bajo riesgo es bajar contratos 8→5 (+18,62 y −60,68 de DD). En el carry, la mejora que convierte el blow-up en una estrategia viable es **salir en el umbral E4** (+5.487,53 bloqueados) o **dimensionar para sobrevivir** (wallet 37.556 → +10.535,50; o N 16.641,81 → +7.013,19). Ninguna se aplica: exigen un pre-registro nuevo.
5. **Invalidación:** el primer OOS usó una serie perp duplicada del spot por una colisión de caché; se detectó, se archivó y se rehízo. El OOS válido es el de las 18:08Z. Evidencia en `INVALIDACION_OOS_20261205.md`.

---

## 1. Qué se ejecutó y con qué reglas

### 1.1 Bot 8765

| Elemento | Valor |
|---|---|
| Config viva | `profiles/live_8765/config.json`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| API | `GET http://127.0.0.1:8765/api/config` → 200; las 8 claves económicas coinciden con el disco (`all_equal=true`) |
| Original efectiva | `profiles/backtest_real/config.json` + patch 150/12, TP3, `or_mid`/`close`, 5 contratos, SL 200, `next_open` |
| Ventana | W1–W6, 362 sesiones, 2025-01-10 09:00 → 2026-06-30 15:59 (hora ET) |
| Feed | `data/bars.csv` adjusted, SHA-256 `1cc455e9…0f8a` |
| Fill | `next_open` en ambos brazos (neutraliza el `signal_price` nativo de la viva) |
| Costes | slippage 1 tick/lado + comisión 0,62 USD/contrato/lado |
| Capital | 25.000 USD al inicio de cada ventana; el agregado concatena trades |
| Holdout | H1 desde 2026-07-01, **no leído** |

La ventana del bot **no** puede extenderse a 2022–2026: `data/bars.csv` empieza el 2025-01-10. Extenderla exigiría datos MNQ/NQ/ES que no están en el proyecto; no se usaron proxies ni datos sintéticos.

### 1.2 Carry full-P&L

| Elemento | Valor |
|---|---|
| Pre-registro | `CARRY-DN-FULL-PNL-20261205-01`, rev. 4 + AMEND-01, firmado (`8be4a9a0…` MD, `46d46db8…` JSON, `5d8a4c45…` FIRMA) |
| Ventana | 2022-01-01T00:00Z → 2026-11-30T16:00Z, 5.385 marcas 8 h |
| Series | Binance Vision spot/perp 8 h; spot 88 archivos (58 mensuales + 30 diarios de 2026-11), perp 59 mensuales |
| Manifiesto | `3e9e4969…`; procedencia `8b337482…`; spot `b03b9a68…`; perp `f68330a3…` |
| Gates | v1 funding **exit 0**; v2 full **exit 0** (D2–D7 PASS) |
| Freeze | `c0b29ddf…`, generado **antes** del OOS |
| OOS | una única pasada válida, 18:08:12Z, exit 0 |

La serie perp tiene **5.384/5.385 opens distintos** del spot (el único igual es una coincidencia puntual); el basis máximo es 28,71 pb y la media −2,47 pb. La primera versión, con el perp duplicado del spot, quedó invalidada y archivada.

---

## 2. Bot: rentabilidad de la viva frente a la original

### 2.1 Agregado (362 sesiones)

| Brazo | Ops | Neto USD | PF | DD USD | DD % | %Win | Expectancy | Fees | Peor racha | Máx qty |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 5/200/150/12 TP3 | 38 | 661,44 | 1,13 | 1.967,82 | 7,14 % | 31,58 % | 17,41 | 178,56 | 10 | 5 |
| Viva 8/300/210/24 TP2 | 72 | **1.481,62** | **1,17** | 2.054,46 | 7,78 % | **47,22 %** | **20,58** | 262,88 | **6** | 8 |
| **Δ viva − original** | **+34** | **+820,18** | **+0,04** | **+86,64** | +0,64 pp | **+15,64 pp** | **+3,17** | +84,32 | −4 | +3 |

La viva gana en el punto estimado, pero paga más DD absoluto y duplica la exposición máxima (7 ops con qty >5; la original, 0).

### 2.2 Por ventana

| Ventana | Ses. | Orig ops | Orig neto | Orig DD | Viva ops | Viva neto | Viva DD | Δ neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 8 | 364,82 | 619,42 | 19 | 359,88 | 1.391,80 | −4,94 |
| W2 | 61 | 4 | 268,40 | 378,88 | 8 | 71,48 | 673,56 | −196,92 |
| W3 | 63 | 9 | −110,46 | 1.084,80 | 18 | −883,72 | 1.816,06 | −773,26 |
| W4 | 63 | 4 | 2.034,12 | 0,00 | 10 | 2.601,98 | 120,96 | +567,86 |
| W5 | 60 | 5 | −1.036,52 | 1.036,52 | 5 | −376,06 | 515,62 | +660,46 |
| W6 | 61 | 8 | −858,92 | 931,30 | 12 | −291,94 | 787,36 | +566,98 |

La viva gana en 3 de 6 ventanas. **Ex-W4:** viva **−1.120,36**, original **−1.372,68**. Los dos brazos dependen de W4 (175,6 % y 307,5 % del neto, respectivamente).

### 2.3 Sesión por sesión (78 sesiones con operaciones)

`COMPARACION_SESIONES_20261205.csv` contiene las 78 sesiones. Resumen: **39** sesiones gana la viva, **38** la original, **1** empate. El +820,18 no viene de una ventaja amplia de acierto, sino de la magnitud de unos pocos días.

| Sesión | Original | Viva | Δ |
|---|---:|---:|---:|
| 2025-03-27 | +456,30 | −266,20 | **−722,50** |
| 2026-05-22 | +318,80 | −252,72 | **−571,52** |
| 2026-06-17 | −237,72 | +261,76 | **+499,48** |
| 2025-01-29 | 0,00 | +493,04 | **+493,04** |
| 2025-10-29 | 0,00 | +472,52 | **+472,52** |
| 2025-01-27 | −450,72 | 0,00 | **+450,72** |
| 2025-12-31 | 0,00 | +419,04 | **+419,04** |
| 2026-04-16 | 0,00 | +399,04 | **+399,04** |
| 2025-05-28 | 0,00 | +398,80 | **+398,80** |
| 2025-01-23 | 0,00 | +390,52 | **+390,52** |

### 2.4 Por qué no es concluyente

- **Bootstrap previo** sobre el mismo ledger: p=0,7266 y p=0,7354; IC95 % incluye cero.
- **Señales comunes (32):** la original gana +2.019,18; la viva pierde −661,56 (Δ −2.680,74). El agregado positivo sale de las **señales no comunes** (+3.500,92): es cobertura/frecuencia, no mejor ejecución.
- **Concentración:** sin W4, ambos brazos pierden.
- **Decisión:** no cambiar el 8765 con esta evidencia. Cualquier cambio va a forward pre-registrado.

---

## 3. Carry OOS: resultado único

### 3.1 Trayectoria y liquidación

| Concepto | Valor |
|---|---:|
| Marcas hasta la liquidación | **3.241 / 5.385** (60,2 % de la ventana) |
| Fecha de liquidación | **2024-12-16T00:00Z** |
| `r_T = P_T/P_0` | **2,260533** |
| `s_T = S_T/S_0` | 2,260297 |
| `b_T = s_T − r_T` | **−0,0002356** (−2,36 pb) |
| `f_T = F/N` | **0,248993** |
| Umbral E1 (`b > 0,003 − f`) | −0,245993 |
| Umbral E2 (`b > 0,006 − f`) | −0,242993 |
| Umbral E8 (`b > −0,319123`) | −0,319123 |
| Máximo `r` admitido por E4 | **2,129820** |
| `r` de liquidación | **2,236312** |
| Primera marca con E4 = 0 | **2024-11-22**, r=2,128665 vs r_máx 2,106012 |
| Distancia mínima | **0,5988 %** en 2024-12-05T08:00Z |
| Spot / perp en la liquidación | 104.463,99 / 104.460,50 |
| Basis en la liquidación | −0,00334 % |
| Wallet al liquidar | −325,99 USD (post-gap; ver §6.3) |
| Writeoff | −325,99 USD (convención: suelo en 0; ver §6.3) |
| Equity final | 56.469,93 USD |
| **Neto** | **+6.469,93 USD** (12,94 % sobre 50.000) |
| DD máximo | 55,41 USD (0,1108 %) en 2024-03-11 |

La liquidación ocurre **24 días después** de la primera marca que rompe E4. El neto positivo **no es el carry**: al liquidar, la equity final es solo la pata spot (`q_s·S_t − 37,5 = 56.469,93`), es decir, la apreciación del spot (+31.507,43) menos el wallet perp inicial (25.000) menos el coste spot (37,5). El funding (6.224,83) está dentro del wallet que se escribe a cero; no se recupera como P&L separado. El signo positivo lo produce la pata spot (+126 %), no la captura de funding. La convención del wallet negativo y su efecto en el neto se detallan en §6.3.

### 3.2 Funding, basis y atribución anual

| Concepto | USD |
|---|---:|
| Funding sobre notional perp (`F_corr`) | **6.224,83** |
| Funding neto de costes | 6.149,83 |
| Primer funding | 2,50 |
| GO de notional fijo (`N·Σrate`) | 8.053,08 |
| **Drift vs GO** | **−1.828,25 (−22,70 %)** |
| Residual de basis | −5,89 |
| Deriva de delta máxima | 115,60 |

| Año | Funding | Δ basis | Costes | Neto |
|---|---:|---:|---:|---:|
| 2022 | 694,99 | +0,93 | 37,50 | **+658,41** |
| 2023 | 1.334,80 | −21,63 | 0,00 | **+1.313,17** |
| 2024 (hasta 12-16) | 4.195,04 | +14,82 | 37,50 | **+4.498,34** |
| **Suma** | **6.224,83** | **−5,89** | **75,00** | **+6.469,93** |

El E7 (funding neto > 0) pasa con margen: 6.149,83. El problema no es el funding; es que la posición no sobrevive para cobrarlo.

### 3.3 Gates E1–E8

| Gate | Resultado | Valor |
|---|---|---|
| E1 neto 1x > 0 | **PASS** | +6.469,93 |
| E2 neto 2x > 0 | **PASS** | +6.394,93 |
| E3 DD ≤ 10 % y sin liquidación | **FAIL** | DD 0,11 %, pero liquidación |
| E4 `x_t > 5 %` en toda la ventana | **FAIL** | mínimo 0,5988 % |
| E5 shock +5 % sin liquidar | **FAIL** | 37 marcas con liquidación a +5 % |
| E6 ≥3 de 5 años positivos | **PASS** | 3/3 |
| E7 `F − 75 > 0` | **PASS** | +6.149,83 |
| E8 neto 1x > 0 con `F_GO` | **PASS** | +8.298,18 |

**5/8 PASS → decisión `NO-GO`.** E4 y E5 son el mismo test (el shock +5 % es exactamente `x_t > 5 %`), así que el fallo real es uno: la distancia de liquidación. E3 falla por la liquidación, no por el DD.

### 3.4 Contrafactual de sizing (post-hoc, no es OOS)

Sobre la ventana completa, sin liquidar:

| Concepto | Valor |
|---|---:|
| `F_total` (5.385 marcas) | 10.602,79 |
| `f_T` | 0,424112 |
| Basis final | +7,71 |
| **Neto si el margen sobrevive** | **+10.535,50** |
| `r` máximo de la ventana | **2,703845** (2025-10-06T16:00Z, f=0,352492) |
| Requisito E4 `W_0/N ≥ 1,05525·r − 0,9985 − f` | **1,502240** |
| → wallet con N=25.000 | **37.556,00** (capital 62.556) |
| → N con wallet 25.000 | **16.641,81** |
| Requisito de no-liquidación `W_0/N ≥ 1,005·r − 0,9985 − f` | **1,366372** |
| → wallet con N=25.000 | 34.159,30 |
| → N con wallet 25.000 | 18.296,63 |

Variantes: (a) wallet 37.556 y N=25.000 → neto +10.535,50 sobre 62.556 = **16,84 %**; (b) N=16.641,81 y wallet 25.000 → neto +7.013,19 sobre 50.000 = **14,03 %**; (c) salir en la primera marca E4 (2024-11-22) → **+5.487,53** bloqueados (10,98 % sobre 50.000), con `W=2.342,62` y sin liquidación. Son sensibilidades para un pre-registro futuro; no se ejecutaron como OOS ni se usan para cambiar el veredicto.

---

## 4. Mejoras priorizadas

### 4.1 Bot (ablaciones same-feed in-sample; evidencia sellada)

| # | Cambio | Parámetro | Efecto en neto | Evidencia | Riesgo |
|---:|---|---|---:|---|---|
| 1 | Retroceso 0,382 → **0,33** | `strategy.or_retracement_pct` | **+4.948,30** (6.429,92 vs 1.481,62); PF 1,96; DD 1.438,12 | 72 ops; 7/72 no-fills; W3 sigue −804,48 | Alto sobreajuste |
| 2 | TP 2R → **3R** | `strategy.tp_rr` | **+2.036,54** (3.518,16); PF 1,38; DD 1.756,52 | 72 ops; %win baja a 44,44 | Medio |
| 3 | Filtro `min_stop_or_ratio = 0,25` | `risk.min_stop_or_ratio` | **+1.730,42** vs P2 (4.202,20 vs 2.471,78); DD −1.358,08 | Sobre P2 10/200, no sobre la viva; corta 63 % de ops | Alto |
| 4 | Bajar contratos 8 → **5** | `risk.max_contracts` | **+18,62** (casi neutro); DD −60,68 | Ablación raw sobre la viva; 72 ops | **Bajo** (riesgo, no retorno) |
| 5 | Stop 300 → 200 | `risk.max_sl_ticks` | −1.468,36 | 24 ops menos | Alto; no adoptar |
| 6 | Frecuencia 210/24 → 150/12 | `setup_validity_minutes`, `retest_tolerance_ticks` | −2.515,36 | 58 ops | Alto; no adoptar |
| 7 | Entrada `or_mid`/`close` | `entry_reference`, `entry_trigger` | −1.363,56 | — | Alto; no adoptar |
| 8 | Sizing al fill (M2) | `risk.size_at_fill` | +745,30 | E4 falla 1,038 % / 4 ops >1 % | **Bloqueada A4** |

**Orden por retorno esperado:** 1, 2, 3, 8, 4. Las tres primeras son las únicas palancas de retorno con efecto medido y **ninguna es de bajo riesgo**; la #4 es la única de bajo riesgo y no mejora el retorno, solo reduce DD. Las #5–#7 están descartadas. Nada se aplica: el 8765 queda como está.

### 4.2 Carry (anclado en E1/E2/E4/E7/E8 y en el OOS)

| # | Mejora | Efecto esperado | Anclaje | Estado |
|---:|---|---|---|---|
| 1 | **Salir al romper E4** (`x_t ≤ 5 %`) | Bloquea **+5.487,53** el 2024-11-22 en vez de liquidar; todos los E pasarían | E4/E5; primera ruptura 24 días antes de la liquidación | Regla nueva → pre-registro |
| 2 | **Dimensionar para sobrevivir E4** | Wallet 37.556 → +10.535,50 (16,84 % sobre 62.556); o N 16.641,81 → +7.013,19 (14,03 % sobre 50.000) | `W_0/N ≥ 1,05525·r − 0,9985 − f`; máximo 1,502240 | Post-hoc → pre-registro |
| 3 | **Funding sobre notional perp** | El GO fijo sobreestima 1.828,25 (−22,70 %); usar `q_p·P_t` | `F_corr = (N/P_0)·Σrate_i·P_i`; E7 | **Implementado** en este OOS |
| 4 | **Vigilar E8/basis** | Con `f_T=0,4241`, E8 liga (−0,3191 > E1 −0,4211); el basis observado (+0,03 %) no es el riesgo | E1/E8 | Diagnóstico |
| 5 | **E4 como alerta temprana** | Primer aviso 24 días antes; el hueco de la vela puede saltar el stop | E4 | Operativo |

**Lectura:** el carry no falla por funding (E7 pasa con 6.149,83) ni por basis (E8 pasa con 8.298,18). Falla por **margen**: a 1× wallet no hay colchón para un perp que llega a 2,70× en la ventana. La mejora #1 es la más eficiente en capital; la #2 conserva más neto pero exige más capital o menos notional. Ninguna se aplica al OOS actual: el veredicto es NO-GO.

---

## 5. Medido, supuesto y no calculable

**Medido**
- Bot: neto, PF, DD, %win, expectancy, fees, ops, por ventana, por mes y por sesión; 78 sesiones; 32 señales comunes.
- Carry: 3.241 marcas hasta la liquidación; funding, basis, wallet, MM, distancia, shocks, atribución anual y gates E1–E8; series completas en CSV.
- Gates de datos v1/v2 con exit 0 y freeze previo.

**Supuesto**
- Bot: mismo `next_open` en ambos brazos; mismo feed adjusted; sin impacto, cola, fills parciales ni latencia; cada ventana reinicia capital.
- Carry: open de vela 8 h como precio y como proxy del mark; margen aislado; una entrada y una salida; sin rebalanceo; el wallet negativo en la marca de liquidación se escribe a 0 (convención del pre-registro); costes provisionados íntegros en t0.

**No calculable**
- P&L ejecutado real del bot (requiere audit tick/quote); el `signal_price` nativo (+4.550,66 del reporte previo) incluye 9 no-fills y no es comparable.
- Forward del bot: H1 sellado desde 2026-07-01, no usado.
- Precio exacto de liquidación intra-vela, ADL, fondo de seguro y cross-margin del carry.
- Capacidad, impacto de mercado e impuestos.

---

## 6. Secuencia de intentos, corrección del gate v2 y convención del wallet

### 6.1 Secuencia completa (2026-12-05, UTC)

| # | Paso | Resultado | Evidencia |
|---:|---|---|---|
| 1 | Build #1 de las series (2022-01..2026-11) | spot 5.385 marcas/88 archivos; perp 5.385/59; **perp = spot** (aún no detectado) | series del intento inválido |
| 2 | Gate v1 sobre build #1 | PASS, exit 0 | `GATE_V1.log` (inválido) |
| 3 | Gate v2, primera versión | **FAIL D7** (`no_imputation`): «spot 2026-11: 30 archivos de origen (se exige uno)» | log del intento |
| 4 | Corrección D7 | un **modo** de fuente por mes, no un archivo; 2026-11 spot usa 30 diarios | §6.2 |
| 5 | Gate v2 corregido sobre build #1 | PASS, exit 0 | `GATE_V2.log` (inválido) |
| 6 | Freeze #1 | `11bc9a85…`, 18:04:20Z | `invalidado_20261205/FREEZE_…json` |
| 7 | OOS intento 1 | **abortado**: `A4: equivalencias algebraicas rotas: {'applicable': False, 'E7': True, 'E1': None, 'E2': None, 'E8': None}`; el flag `applicable` entraba en el `all()` | `abort_1804Z.log` |
| 8 | Corrección del runner (A4) | solo evalúa E1/E2/E7/E8 cuando `applicable`; no cambia reglas | copia ejecutada |
| 9 | OOS intento 2 | **resultado inválido** 18:04:45Z: liquidación 2024-12-16, neto 6.469,93, basis 0 exacto | `invalidado_20261205/RESULTADOS_…json` |
| 10 | Descubrimiento | 5.295/5.385 opens spot=perp; ZIP 2022-01: 46.216,93 vs 46.210,57; solo 2026-11 difiere | `INVALIDACION_OOS_…md` |
| 11 | Invalidación y archivo | 14 artefactos a `invalidado_20261205/`; freeze #1 anulado | `SHA256SUMS` del archivo |
| 12 | Corrección del builder | caché por mercado+nombre (`spot_…`, `perp_…`); guardia que aborta si >50 % de opens coinciden | builder nuevo |
| 13 | Rebuild | spot 5.385, perp 5.385, **5.384 opens distintos**; perp `f68330a3…` | `MANIFEST` nuevo |
| 14 | Gates v1/v2 sobre build #2 | PASS, exit 0 ambos | `GATE_V1/V2.log` válidos |
| 15 | Freeze #2 | `c0b29ddf…`, 18:08:07Z | `FREEZE_…json` |
| 16 | OOS válido | **una única pasada**, 18:08:12Z, 3.241 marcas, NO-GO | `RESULTADOS_…json` |

Ninguna regla, coste, ventana o gate cambió después de ver el resultado válido. El intento 2 no se usó para decidir nada: se invalidó por integridad de datos, no por su resultado. Los dos abortos (D7 y A4) fueron fallos de implementación detectados antes de producir un resultado utilizable, salvo el intento 2, que produjo números y se descartó al encontrar la colisión.

### 6.2 Corrección del gate v2 (D7)

La primera versión de D7 interpretó «cada mes cubierto exactamente una vez por una sola fuente» como **un archivo por mes**. El contrato de datos (§7 del pre-registro) permite armar un mes mensual ausente con **todos** los diarios; «una sola fuente» significa un solo **modo** (mensual o diario), no un solo archivo.

- El mes 2026-11 de spot no tiene ZIP mensual (404) y se armó con sus 30 diarios; D7 falló con «30 archivos de origen (se exige uno)».
- Corrección: el modo se deriva del `source_file` de cada fila (`BTCUSDT-8h-YYYY-MM.zip` → mensual; `BTCUSDT-8h-YYYY-MM-DD.zip` → diario); cada mes debe tener **un solo modo**, sin mezcla; el modo declarado en la procedencia debe coincidir; cada fila debe ser trazable a un archivo; los 59 meses deben estar cubiertos.
- No se relajó la regla de imputación: siguen prohibidos los proxies, los sintéticos y los huecos rellenados. Los 30 diarios son reales, completos y con fecha de marca dentro de su día; el mes 2026-11 tiene 90 filas y la última marca es 2026-11-30T16:00Z.
- El gate corregido pasó D7 y es el que quedó congelado (`59dd11da…`). La versión anterior no se conserva; el cambio quedó antes del freeze #1, por lo que ambos freezes usan la misma regla D7.

### 6.3 Convención del wallet negativo en la liquidación

En la marca de liquidación el wallet vale `W_t* = −325,99 USD`: el open del perp saltó un 1,7 % respecto de la marca anterior y rebasó el punto de liquidación. El modelo aplica **suelo en 0** (margen aislado, sin saldo negativo): la equity final es solo la pata spot, `q_s·S_t − 37,5 = 56.469,93`.

La identidad usada en el informe es `Neto = F + basis − 75 − W_t*`. Con `W_t*` negativo, el término `−W_t* = +325,99` es la **condonación** del hueco que excede el wallet (el venue no puede cobrar más que el margen aislado), no un activo. Descomposición:

| Lectura | Fórmula | Neto |
|---|---|---:|
| Equity con suelo en 0 (informe) | `F + basis − 75 − W_t*` | **6.469,93** |
| Carry puro (hueco como pasivo) | `F + basis − 75` | **6.143,94** |
| Diferencia = hueco condonado | `−W_t*` | **325,99** |

El campo `liquidation_wallet_writeoff_usd` guarda el wallet negativo (`−325,99`), no una pérdida positiva: en esa marca el wallet ya estaba por debajo de 0 y el suelo lo lleva a 0; la pérdida completa del wallet inicial (25.000) ya está dentro de la equity. La convención **no cambia el veredicto**: con ambas lecturas el neto es positivo y E3/E4/E5 fallan por la liquidación, no por el signo del neto. La lectura conservadora es 6.143,94; el informe usa la identidad de equity del contrato y disclose la alternativa. El colchón E4 del 5 % existe precisamente para no depender de este suelo; el hueco observado muestra por qué.

### 6.4 Simplificación post-ejecución de scripts

Las versiones que produjeron los artefactos sellados están en `ejecutado_20261205/` y sus hashes coinciden con el freeze: builder `bf929d00…`, gate v2 `59dd11da…`, más runner y freeze. Las versiones vivas se simplificaron **solo en cosmética**, sin tocar lógica ni salida:

| Archivo | Cambio | Hash nuevo |
|---|---|---|
| `scripts/build_carry_full_pnl_20261205.py` | fuera `import re`, el `status` de `fetch` y los imports locales (`csv`, `time` al top); `fetch` devuelve `bytes \| None`; `entry["market"]` se conserva (revertido: la procedencia sellada lo incluye) | `6368c0bf…` |
| `tools/btc_full_pnl_quality_gate.py` | `self.files` inicializado en `__init__`; D7 usa `SOURCE_RE` + longitud del tag en vez de un segundo `re.fullmatch` | `ab389d44…` |
| `scripts/run_carry_full_pnl_20261205.py` | fuera `IM_RATE`, la asignación `freeze =` sin uso y el acumulador muerto `costs_by_year[...] += 0.0` | `143d2f20…` |

`py_compile` exit 0 en los tres. **No se re-ejecutó** el builder (reescribiría las series selladas), ni el OOS (pasada única). La equivalencia no se limitó a compilar: el gate sellado y el vivo, ejecutados sobre el mismo manifiesto, dan stdout/stderr/exit idénticos (6/6 PASS; SHA-256 de salida `cdc71230…`); D7 se cubrió con 20.981 nombres y las 10.770 filas archivadas; y los tramos del builder/runner se contrastaron con las funciones y el resultado sellados; sus funciones y el segmento de cache se compararon contra la copia sellada. Detalle en `POST_FREEZE_AJUSTES_20261205.md` §3.

---

## 7. Aislamiento

- **8765:** PID **16016** escuchando en `127.0.0.1:8765`; config `1b981d24…f81c` antes y después; `GET /api/config` 200 y igual al disco. Sin órdenes, sin reinicio, sin DB.
- **DB:** `profiles/live_8765/yedbot.db` mtime 2026-11-26 00:24; `data/yedbot.db` 2026-11-23 19:53; no se abrieron.
- **Holdout:** no usado. **Forward paper 8775/8776:** no tocado (sus latidos siguen escribiendo, es el proceso en marcha).
- **M2:** detenido bajo A4. **Línea 0,22:** cerrada.
- **Git:** HEAD `58beff9`; sin commits.

---

## 8. Archivos y reproducción

Carry: `PRE_REGISTRO_…md/.json`, `FIRMA_…json`, `SERIE_SPOT_…csv`, `SERIE_PERP_…csv`, `KLINES_SOURCES_…json`, `MANIFEST_…json`, `GATE_V1/V2.log`, `FREEZE_…json`, `RESULTADOS_…json`, `INFORME_CARRY_…md`, `SERIE_BASIS_…csv`, `SERIE_GATES_…csv`, `INVALIDACION_OOS_…md`.
Post-ejecución: `ejecutado_20261205/` (builder, gate v2, runner y freeze con los hashes ejecutados), `POST_FREEZE_AJUSTES_20261205.md`.
Pre-registro prospectivo: `reports/carry_e4_exit_prereg_20261205/` (`PRE_REGISTRO_CARRY_E4_EXIT_20261205.md/.json`, `SHA256SUMS`); estado `DRAFT_PROSPECTIVE`, sin firma, sin ejecución.
Misión: este informe, `RESULTADO_MISION_20261205.json`, `COMPARACION_SESIONES_20261205.csv`.

> Los comandos siguientes solo tienen sentido en una copia limpia. **No re-ejecutar** sobre este árbol sellado: el builder reescribe las series y el runner exige una ventana sin `RESULTADOS`.

```bash
python scripts/build_carry_full_pnl_20261205.py
python tools/btc_data_quality_gate.py --manifest reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json
python tools/btc_full_pnl_quality_gate.py --manifest reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json
python scripts/freeze_carry_full_pnl_20261205.py
python scripts/run_carry_full_pnl_20261205.py
sha256sum -c reports/carry_full_pnl_20261205/SHA256SUMS
sha256sum -c reports/mision_final_20261205/SHA256SUMS
```
