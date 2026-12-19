# Paso 2 — validez economica y red team causal (carry delta-neutral)

**Pre-registro de referencia:** `CARRY-DN-FULL-PNL-20261205-01` rev. 4 + AMEND-01 (sellado).  
**Naturaleza:** analisis derivado de las series selladas; **no** es una nueva pasada OOS.  
**Alcance oficial:** 59 meses, 5.385 eventos, `calc_time` normalizado al slot de 8 h (offset maximo 31 ms).  
**Veredicto del Paso 2:** **NO-GO** (fallan E3_drawdown, E4_liquidation_distance, E5_shock_5pct).  
**Pre-registro de ejecucion:** `carry-execution-prereg-v1` en `DRAFT_UNSIGNED`, `execution_authorized=false`.

## 0. Integridad y reproduccion

| Insumo | SHA-256 | Contra freeze |
|---|---|---|
| spot | `b03b9a687f13468b...` | OK |
| perp | `f68330a3aeda75fb...` | OK |
| funding | `11687bf67a2af8b9...` | OK |
| manifest | `3e9e49695fd98db4...` | OK |

La replay reproduce el resultado sellado: 3241 marcas, liquidacion 2024-12-16T00:00:00Z, funding 6,224.83 USD (sellado 6,224.83), neto 6,469.93 USD (sellado 6,469.93).

**Nota de integridad sobre `INVALIDACION_OOS_20261205.md`:** la nota afirma que el neto de 6.469,93 USD es artefacto de la duplicacion. El OOS valido alcanza el **mismo** neto terminal: la invalidacion cambia funding (+2,4932), basis (-5,8891) y writeoff (-3,3958), que suman cero. Lo invalidado es la serie y su descomposicion, no el neto terminal. La nota sellada no se edita.

## 1. Paso 2a — coste de capital

Definicion aplicada, sin doble conteo del buffer:

- Capital bruto 50.000 = 25.000 spot + 25.000 wallet perp (2.500 IM + 22.500 buffer).
- Coste de oportunidad sobre los 25.000 de la pata spot.
- Yield sobre los 25.000 del colateral perp (IM + buffer), contado **una sola vez**.
- `coste_neto = 25.000 x (r_op - r_y) x anios`.

| Escenario | Spread | Coste (ejecutado) | Neto ejecutado | Carry-only | Coste (ventana completa) | Neto si sobrevive |
|---|---:|---:|---:|---:|---:|---:|
| sin coste de capital | 0.0 pp | 0.00 | 6,469.93 | 6,149.83 | 0.00 | 10,535.50 |
| base: oportunidad 4 %, yield 3 % | 1.0 pp | 739.22 | 5,730.71 | 5,410.61 | 1,228.38 | 9,307.12 |
| oportunidad 5,5 %, yield 4 % | 1.5 pp | 1,108.83 | 5,361.10 | 5,041.00 | 1,842.57 | 8,692.93 |
| oportunidad 2 %, sin yield | 2.0 pp | 1,478.44 | 4,991.49 | 4,671.39 | 2,456.76 | 8,078.74 |
| oportunidad 4 %, sin yield | 4.0 pp | 2,956.88 | 3,513.05 | 3,192.95 | 4,913.53 | 5,621.97 |
| estres: oportunidad 5 %, sin yield | 5.0 pp | 3,696.10 | 2,773.83 | 2,453.73 | 6,141.91 | 4,393.59 |
| oportunidad 6 %, sin yield | 6.0 pp | 4,435.32 | 2,034.61 | 1,714.51 | 7,370.29 | 3,165.21 |
| oportunidad 8 %, sin yield | 8.0 pp | 5,913.76 | 556.17 | 236.07 | 9,827.06 | 708.44 |
| oportunidad 9 %, sin yield | 9.0 pp | 6,652.98 | -183.05 | -503.15 | 11,055.44 | -519.94 |

**Break-even del spread:** 8.32 % anual sobre la trayectoria ejecutada; 8.57 % sobre la ventana completa. Con el escenario base (1,0 pp) el coste es 739.22 USD (12.0 % del carry bruto); con el de estres (5,0 pp), 3,696.10 USD (60.1 %).
Sobre 49.925,00 USD de equity inicial (AMEND-01), el retorno base es 11.48 % en la trayectoria ejecutada y 18.64 % en la ventana completa.

### Impacto en C3-C8

| Criterio | Resultado | Detalle |
|---|---|---|
| C3 spacing | PASS | 5.385 marcas a 8 h exactas; no sensible al capital |
| C4 rate sanity | PASS | max |rate| 0.00119172 <= 0,02 |
| C5 net positive | PASS (base) / PASS (estres) | carry-only 5,410.61 / 2,453.73 USD sobre 50.000 |
| C6 drawdown | PASS (ambas curvas) | DD legacy de funding 103.12 (0.41 %) y DD de equity AMEND-01 55.63; limite 750; con liquidacion, E3 falla |
| C7 yearly | PASS (ventana completa) | 5/5 anos positivos; en la truncada solo hay 3 y no es evaluable |
| C8 cost stress | PASS (base) / PASS (estres) | neto 2x marca 5,655.71 / 2,698.83 USD; intrabar 2,484.38 USD |

C5 se recalcula sobre la base de AMEND-01 (50.000 brutos; 49.925,00 tras la provision de 75,00 en t0).
El coste de capital consume el 12.0 % del carry en el escenario base y el 60.1 % en el de estres,
pero **no** lo invierte en ningun escenario plausible: el break-even esta en ~8,3-8,6 % anual de spread.
El fallo vinculante sigue siendo el margen, no el coste de capital.

## 2. Paso 2b — margen path-dependent

Modelo: mark-to-market -> funding -> wallet -> MM (0,5 %) -> comprobacion en la marca -> shock intrabar
con el `high` de la vela de 8 h. Precio de liquidacion `P* = P0*(1,9985+f_t)/(1+mm+fee_liq)`.

| Variante | Fecha | Marcas | Precio liq. | High de la barra | Wallet en la marca | Neto |
|---|---|---:|---:|---:|---:|---:|
| Marca (sellado) | 2024-12-16T00:00:00Z | 3240 | 104460.50 | - | -325.99 | 6,469.93 |
| Intrabar, sin comision | 2024-12-05T00:00:00Z | 3207 | 102830.87 | 104630.40 | 2,529.30 | 3,291.07 |
| Intrabar, comision 0,5 % | 2024-12-05T00:00:00Z | 3207 | 102321.80 | 104630.40 | 2,529.30 | 3,291.07 |

Un wallet negativo en la marca es un deficit; la convencion del pre-registro lo escribe a 0 y no lo carga al operador. Un wallet positivo es el margen remanente que se consume al liquidar.
La comision de liquidacion no altera el neto: el wallet positivo se agota integro; solo adelanta `P*` (102.321,80 vs 102.830,87). Por eso ambas filas muestran el mismo neto.

- Distancia minima en la marca: **0.5988 %** en 2024-12-05T08:00:00Z.
- Distancia minima intrabar (comision 0,5 %): **-2.2064 %** en 2024-12-05T00:00:00Z; sin comision: -1.7199 %.
- La liquidacion intrabar ocurre **antes** que la de la marca; el neto baja de 6,469.93 a 3,291.07 USD.
- El neto positivo **no es el carry**: al liquidar, la equity final es la pata spot; el funding queda dentro del wallet escrito a cero. E1/E2/E8 pasan por la apreciacion del spot, no por captura de funding.
- Si la pata spot se ejecuta con 10 pb extra de slippage: 3,237.75 USD; con 25 pb: 3,157.75 USD.
- Si el spot se moviera 1:1 con el perp hasta `P*` (comision 0,5 %): 5,264.89 USD.
- **C8/E2 con la trayectoria intrabar (hasta 2024-12-05):** neto 2x 2,484.38 USD tras coste de capital -> PASS; el fallo vinculante sigue siendo E3/E4/E5, no el coste.
- **E6** solo es evaluable como contrafactual de ventana completa: en la trayectoria truncada hay 3 anos y la regla «3 de 5» no se puede aplicar.

### Escenarios historicos

| Escenario | Aplicable | Ventana | Barras | High/P0 | Low/P0 | Barra max | Barra min | Breach intrabar |
|---|---|---|---:|---:|---:|---:|---:|---|
| 2021-05 | NO | - | - | - | - | - | - | fuera de la ventana oficial; no se importa 2021 |
| LUNA | SI | 2022-05-09T00:00:00Z..2022-05-13T16:00:00Z | 15 | 0.7410 | 0.5763 | 8.63 % | -10.72 % | NO |
| FTX | SI | 2022-11-06T00:00:00Z..2022-11-14T16:00:00Z | 27 | 0.4621 | 0.3346 | 7.22 % | -13.75 % | NO |
| agosto_2024 | SI | 2024-08-04T00:00:00Z..2024-08-05T16:00:00Z | 6 | 1.3220 | 1.0579 | 4.38 % | -15.92 % | NO |
| blowoff_2024 | SI | 2024-11-20T00:00:00Z..2024-12-05T00:00:00Z | 46 | 2.2642 | 1.9664 | 6.04 % | -3.51 % | SI |

- **Lectura historica:** LUNA, FTX y agosto de 2024 no rompen el umbral de liquidacion con el wallet de esas fechas; el tramo 2024-11-20..2024-12-05 si lo rompe. El riesgo del carry no es un crash con el perp barato, sino la subida del perp con el wallet ya consumido.
- **Cross-margin:** cross estilo portfolio con el spot como colateral (no disponible en USD-M aislado) sobrevive la ventana completa, con seguridad minima 85.96 %; queda fuera del pre-registro y no rescata el veredicto del modelo aislado.
- **Pata spot bajo estres:** no tiene margin call; tras liquidar el perp queda una exposicion larga desnuda que el pre-registro no computa. El coste de salida ya provisionado es 37,50 USD.

### Gates E1-E8 con la trayectoria intrabar

| Gate | Resultado | Valor |
|---|---|---|
| E1_net_positive | PASS | {"value_usd": 2559.3839925450366, "without_capital_cost_usd": 3291.0746154060907} |
| E2_cost_stress | PASS | {"value_usd": 2484.3839925450366} |
| E3_drawdown | FAIL | {"reason": "liquidacion en la trayectoria (intrabar); DD <= 10 % no rescata", "dd_usd": 55.63461525785533, "limit_usd": 5000.0} |
| E4_liquidation_distance | FAIL | {"min_pct_marks": 0.5987802687509092, "min_pct_intrabar": -2.2064300935413055, "min_pct_intrabar_no_fee": -1.7198949198773275, "min_mark_utc": "2024-12-05T08:00:00Z", "min_mark_intrabar": "2024-12-05T00:00:00Z", "threshold_pct": 5.0, "label": "camino conservador con comision de liquidacion 0,5 %"} |
| E5_shock_5pct | FAIL | {"reason": "el shock de +5 % liquida en marcas vivas; el intrabar observado tambien rompe el umbral", "shock_marks_liquidations": 37, "shock_marks_label": "conteo del shock de +5 % sobre marcas; no es el conteo intrabar", "first_mark_utc": "2024-11-22T00:00:00Z"} |
| E6_yearly | PASS | {"status": "PASS_SOLO_CONTRAFACTUAL", "evaluable_as_executed": false, "as_executed": {"years": 3, "positive": 3, "evaluable": false}, "full_window": {"years": 5, "positive": 5}} |
| E7_funding_positive | PASS | {"value_usd": 5872.339134791788} |
| E8_funding_go_sensitivity | PASS | {"net_go_usd": 5396.8154806142975} |

**Veredicto: NO-GO.** Fallan E3_drawdown, E4_liquidation_distance, E5_shock_5pct. E3, E4 y E5 son el mismo fallo de margen; el coste de capital no lo cambia.

## 3. Paso 2c — regla causal de huecos

- Huecos en el dato base: **0**; la regla no tiene efecto porque estan las 5.385 marcas en las tres series.
- Estado de las pruebas: **PASS**.

| Prueba | Resultado | Evidencia |
|---|---|---|
| hueco_consistente_en_entrada | PASS | {"removed_mark_utc": "2023-06-15T08:00:00Z", "action_at_missing_bar": "ninguna", "fill_ms": "2023-06-15T16:00:00Z", "fill_spot_price": 24959.96, "fill_perp_price": 24948.4, "fill_price_equals_real_open": true, "marked_pr |
| hueco_en_salida_sin_barra_siguiente | PASS | {"removed_mark_utc": "2026-11-30T16:00:00Z", "action_at_missing_bar": "ninguna", "fill_ms": null, "rule": "sin barra valida siguiente no se ejecuta; la posicion queda abierta y se marca al ultimo precio valido", "interpo |
| hueco_inconsistente_spot_solo | PASS | {"expected": "ABORT A3 (desalineacion)", "aborted": true, "abort": {"code": "A3", "message": "conteos 5384/5385/5385 != 5385"}} |

Regla aplicada: sin entrada ni salida en la barra ausente; marca al ultimo precio valido; ejecucion en la
primera barra valida siguiente con su precio real y los costes; sin interpolacion.

## 4. Paso 2d — red team causal

- Estado: **PASS**.
- Casos de mutacion de futuro: **30**; discrepancias: **0**.

| Prueba | Resultado | Evidencia |
|---|---|---|
| T1_allow_exact_matches_false | PASS | {"detail": "en t se usa el ultimo funding estrictamente anterior; el evento exacto en t no entra en la decision de t", "bisect_equivalent_pandas": true} |
| T2_mutacion_de_futuro | PASS | {"detail": "mutar precios y funding posteriores a t no altera ninguna fila <= t", "cuts": 10, "variants_per_cut": 3, "comparisons": 30, "mismatches": 0, "note": "el motor es un bucle hacia delante; T2 es una prueba de regresion de prefijo.  |
| T3_shock_en_t | PASS | {"target_utc": "2022-01-12T00:00:00Z", "signal_at_t": "ENTER", "signal_at_t_after_shock": "ENTER", "unchanged_at_t": true, "changed_at_t_plus_1": true, "signal_at_t_plus_1": "ENTER", "signal_at_t_plus_1_after_shock": "HOLD"} |
| T4_entrada_1h | PASS | {"detail": "decision en t (funding realizado) -> entrada en la apertura de la vela 1h siguiente -> primer cobro en t+8h", "decision_utc": "2024-01-01T08:00:00Z", "fill_utc": "2024-01-01T09:00:00Z", "first_funding_utc": "2024-01-01T16:00:00Z |
| T5_entrada_8h_real | PASS | {"decision_utc": "2022-01-10T00:00:00Z", "fill_utc": "2022-01-10T08:00:00Z", "fill_price": 42035.0, "first_funding_rate": 4.522e-05, "rate_at_decision": 0.0001, "first_funding_usd": 1.0283484384633212, "would_be_if_decision_mark_credited_us |
| T6_fronteras_utc | PASS | {"counts": {"00:00": 1795, "08:00": 1795, "16:00": 1795}, "off_boundary": []} |
| T7_mark_duplicado_intervalo | PASS | {"detail": "la misma marca se repite en las tres series; A3 aborta por espaciado antes de cualquier uso (el guard de duplicados es posterior)", "aborted": true, "abort": {"code": "A3", "message": "intervalo != 8 h en 2022-02-03T08:00:00Z"}} |
| T8_intervalo_distinto_8h | PASS | {"aborted": true, "abort": {"code": "A3", "message": "intervalo != 8 h en 2022-02-03T09:00:00Z"}} |
| T9_mark_ausente | PASS | {"aborted": true, "abort": {"code": "A3", "message": "conteos 5384/5385/5385 != 5385"}} |

Protocolo verificado: `allow_exact_matches=False` (el funding realizado en t no decide en t);
entrada en la apertura de la vela siguiente al funding; primer cobro en t+8h; fronteras 00/08/16 UTC;
marks ausentes sin accion y ejecucion en la primera barra valida; duplicados e intervalos != 8 h abortan A3.

## 5. Decision y estado

- Veredicto del Paso 2: **NO-GO**.
- El pre-registro de ejecucion `carry-execution-prereg-v1` queda en **DRAFT_UNSIGNED** con `execution_authorized=false`.
- No se ejecuta un nuevo OOS. El pre-registro firmado rev. 4 y su freeze no se modifican.
- No se toca 8765, DB, holdout ni freezes; sin commits.
- **Cambio externo en el directorio sellado:** fuera de este analisis se anadieron `POST_FREEZE_AJUSTES_20261205.md` y `ejecutado_20261205/` (copias de los scripts ejecutados) y se re-sello `SHA256SUMS` en al menos dos ocasiones (18:34:47Z y la ultima marca 2026-12-05T18:42:11Z). Las copias ejecutadas coinciden con el freeze; las versiones vivas son simplificaciones cosmeticas documentadas. Ver `CLOSURE_POST_RESEAL_20261205.json`.

## 6. Limites

- El open de la vela 8 h es el precio de marca y el proxy del mark price; no hay order book ni fills.
- La liquidacion intrabar usa el high 8 h y un precio de liquidacion P*; no el tick exacto.
- La comision de liquidacion (0,5 %) es un supuesto; su efecto sobre el umbral se reporta aparte.
- El coste de capital usa supuestos documentados de r_op y r_y; el break-even se reporta para no depender de ellos.
- Cross-margin y el spot como colateral no estan disponibles en USD-M aislado; se reportan como sensibilidad, no como rescate.
- 2021-05 queda fuera del alcance oficial; no se importa el bloque 2021.
