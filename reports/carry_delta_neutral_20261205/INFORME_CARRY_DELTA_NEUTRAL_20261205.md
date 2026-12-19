# Carry delta-neutral — datos, gate y OOS de la pata de funding

**ID:** `CARRY-DN-20261205-01`
**Fecha:** 2026-12-05
**Alcance:** serie de funding BTCUSDT 8 h, manifiesto, Data-Quality Gate,
pre-registro congelado y una única pasada OOS 2022-01 .. 2026-11.
**Aislamiento:** 8765 intacto (PID 16016), config viva `1b981d…`, M2 detenido
bajo A4, línea 0,22 cerrada. Sin commits.

## 1. Resumen

- Serie construida desde **59 ZIP mensuales oficiales de Binance Vision**
  (USDⓈ-M Futures, fundingRate de BTCUSDT).
- **5.385/5.385 slots** de 8 h, de `2022-01-01T00:00:00Z` a
  `2026-11-30T16:00:00Z`; sin huecos, sin duplicados y **sin imputación**.
- El hueco de 560 h de 2026-11 está cubierto: la sonda
  `2026-10-31T16:00Z .. 2026-11-24T00:00Z` tiene **71/71 slots**.
- `btc_data_quality_gate.py` devuelve **PASS (exit 0)**. Un manifiesto
  manipulado devuelve **FAIL (exit 1)**, así que el gate no es un sello ciego.
- Pre-registro congelado con SHA-256 `989ca8c0…` **antes** de calcular la curva
  neta, el drawdown o el desglose anual.
- OOS único: **GO** en C1–C8. Neto 1x **7.978,08 USD (31,91 % del notional)**;
  drawdown máximo **0,41 %**; 5/5 años con funding bruto positivo.
- **Limitación central:** es la pata de funding, no el P&L total de la
  estrategia. No incluye basis spot/perp, margen ni liquidación.

## 2. Fuente y método

| Campo | Valor |
|---|---|
| Fuente | Binance Vision — `data/futures/um/monthly/fundingRate/BTCUSDT` |
| Archivos | 59 ZIP mensuales (2022-01 .. 2026-11) |
| Símbolo / venue | BTCUSDT / Binance USDⓈ-M Futures |
| Intervalo | 8 h (verificado en las 5.385 filas) |
| Normalización | `calc_time` redondeado al slot de 8 h UTC (00/08/16) |
| Desfase máximo | 31 ms |
| Duplicados | 0 |
| Imputación | **Ninguna** (`imputation.applied = false`) |
| Filas | 5.385 |
| Rango | 2022-01-01T00:00:00Z .. 2026-11-30T16:00:00Z |
| Rates | mín. −0,00119172; máx. 0,00088148; 821 slots negativos; 0 ceros |

El script `scripts/build_carry_funding_20261205.py` descarga cada mes, exige la
cabecera `calc_time,funding_interval_hours,last_funding_rate`, valida el
intervalo de 8 h y el desfase, deduplica por slot y **aborta** si falta un slot
o si dos duplicados discrepan. La procedencia por mes (URL, SHA-256 del ZIP,
bytes, filas y extremos) está en `FUNDING_SOURCES_20261205.json`.

### Hueco de 2026-11

La sonda fija `2026-10-31T16:00:00Z .. 2026-11-24T00:00:00Z` exige 71 marcas.
El gate comprueba que las 71 están presentes; no se rellenó ninguna. La primera
y la última marca de la sonda son datos observados de los ZIP de 2026-10 y
2026-11.

## 3. Archivos y hashes

| Archivo | SHA-256 |
|---|---|
| `data/carry/funding_btcusdt_8h_2022_2026.csv` | `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3` |
| `reports/.../MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json` | `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408` |
| `reports/.../PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.json` | `989ca8c0a400fb67ccf04c6d18569c224efeaf8854c07efdbd1a1736bd9c72bc` |

El manifiesto declara los dos archivos de entrada (serie y procedencia), sus
bytes y hashes; el gate recalcula ambos. El pre-registro incluye además el hash
del manifiesto y el del funding, y su propio sello lateral `.sha256`.

## 4. Data-Quality Gate

Comando:

```
python tools/btc_data_quality_gate.py \
  --manifest reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json
```

Resultado real:

```
PASS C1 manifest_integrity — 2 archivos, SHA-256 OK, sin imputación
PASS C2 coverage — 5385/5385 slots; sonda 2026-10-31T16:00:00Z..2026-11-24T00:00:00Z completa
PASS C3 spacing — 5385 marcas, todas a 8 h exactas
PASS C4 rate_sanity — rate finito, |rate| máximo 0.0011917200 <= 0.02
RESULT: PASS (exit 0)
```

Prueba negativa: con el SHA-256 del funding sustituido por ceros, el gate
devuelve `FAIL C1` y `exit 1`. El gate solo lee; no descarga ni escribe.

## 5. Pre-registro y OOS

El pre-registro se congeló tras el PASS y antes de calcular las métricas
económicas. Estrategia fijada: long spot + short perp, notional 25.000 USD por
pata, una entrada y una salida, sin rebalanceo, coste round-trip 30 bps
(estrés 2x = 60 bps). C1–C4 son de datos; C5–C8 económicos:

| ID | Regla | Resultado |
|---|---|---|
| C1 | Manifiesto y SHA-256 | PASS |
| C2 | 5.385/5.385 slots y ventana exacta | PASS |
| C3 | 8 h exactas, sin duplicados | PASS |
| C4 | `|rate| <= 0,02`, intervalo 8 h | PASS (máx. 0,00119172) |
| C5 | Neto 1x > 0 | PASS: 7.978,08 USD |
| C6 | DD máximo <= 3,00 % del notional | PASS: 0,41 % |
| C7 | >= 3 de 5 años con funding bruto > 0 | PASS: 5/5 |
| C8 | Neto 2x > 0 | PASS: 7.903,08 USD |

### Métricas reales

| Métrica | Valor |
|---|---:|
| Suma de rates | 0,3221233500 |
| Funding bruto | 8.053,08 USD (32,21 %) |
| Coste 1x | 75,00 USD |
| Neto 1x | 7.978,08 USD (31,91 %) |
| Neto 2x | 7.903,08 USD (31,61 %) |
| Drawdown máximo | 103,12 USD (0,41 %) |
| Anualizado 1x | 6,49 % |
| Años con funding bruto > 0 | 5/5 |

### Desglose anual

| Año | Slots | Bruto USD | Neto USD |
|---|---:|---:|---:|
| 2022 | 1.095 | 1.041,23 | 966,23 |
| 2023 | 1.095 | 1.966,43 | 1.966,43 |
| 2024 | 1.098 | 2.989,22 | 2.989,22 |
| 2025 | 1.095 | 1.281,61 | 1.281,61 |
| 2026 | 1.002 | 774,60 | 774,60 |

**Decisión: GO** de la evaluación pre-registrada de la pata de funding.

## 6. Limitaciones y lectura correcta

- El resultado **no es el retorno total** de un carry delta-neutral: falta el
  P&L de basis (spot vs perp), que puede dominar el mark-to-market.
- No se modelan margen, colateral, liquidación, riesgo de contraparte ni
  capacidad de ejecución.
- Es una única entrada y salida; no hay rebalanceo, reinversión ni costes por
  periodo.
- El 31,91 % es sobre el **notional de una pata**, no sobre el capital total
  inmovilizado (spot + margen).
- “OOS” significa pasada única pre-registrada sobre la ventana completa; la
  estrategia no tiene parámetros ajustados, así que no hay in-sample.
- El builder imprimió la suma bruta de rates como estadístico descriptivo; los
  umbrales C5–C8 ya estaban fijados en el manifiesto y **no se ajustó ninguno**
  después de ver la curva neta, el DD o el desglose anual. El sello
  `989ca8c0…` fija el pre-registro antes del OOS.

## 7. Reproducción

```
python scripts/build_carry_funding_20261205.py
python scripts/build_carry_manifest_20261205.py
python tools/btc_data_quality_gate.py --manifest reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json
python scripts/freeze_carry_prereg_20261205.py
python scripts/run_carry_oos_20261205.py
```

La descarga requiere acceso a `data.binance.vision`. La API de futuros de
Binance devuelve 451 desde esta máquina y Bybit 403; por eso se usó el archivo
público mensual, que es la fuente oficial de Binance.

## 8. Aislamiento

- **8765:** PID 16016 intacto; no se llamó a la API, no se abrió la DB, no se
  reinició el proceso.
- **Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **M2:** detenido bajo A4; sin re-puntuación ni nuevas corridas.
- **Línea 0,22:** cerrada (15m y 1h); no se reconstruyó.
- **Holdout:** intacto.
- **Commits:** ninguno.

## 9. Qué falta para un P&L completo

Añadir series de precios spot y perp (klines 1h/8h), modelar el basis de entrada
y salida, el margen y la liquidación, y fijar una regla de entrada/salida. Eso
es otra fase y requiere su propio pre-registro; no se ejecutó aquí.
