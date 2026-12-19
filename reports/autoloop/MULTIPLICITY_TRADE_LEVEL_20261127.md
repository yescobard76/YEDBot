# Corrección por multiplicidad de los brazos trade-level

**Fecha:** 2026-11-27  
**Naturaleza:** consolidación read-only desde `trade_level_stationary_20261126.json`. No reejecuta bootstrap, backtest, forward, replay ni captura; no lee H1; no toca el 8765, su configuración ni su DB.  
**Generador:** `reports/autoloop/multiplicity_trade_level_20261127.py`  
**Salida machine-readable:** `reports/autoloop/multiplicity_trade_level_20261127.json`

## 0. Veredicto

**Ninguno de los 18 p-valores sobrevive a la corrección por multiplicidad.** El p bruto más pequeño es **0,0326**, correspondiente a `excl_1130_1230` en **x1** y **L10**. Su p ajustado por Holm es **0,5868** y su q de Benjamini-Hochberg es **0,1397**. El umbral Bonferroni/Holm para la prueba más extrema es **0,05/18 = 0,00278**.

La conclusión no cambia si se añaden los 18 p centrados como diagnóstico: en la familia ampliada de 36 pruebas, el mínimo Holm ajustado es **0,5256** y el mínimo BH es **0,1397**. Tampoco sobrevive nada.

## 1. Familia y método

- **Brazos:** `min_stop 0,25`, `excluir 12:00-14:00`, `excluir 11:30-12:30`.
- **Regímenes:** 1× y 2×.
- **Bloques:** L=3, L=5 y L=10 del bootstrap estacionario.
- **Total:** 3 × 2 × 3 = **18 pruebas**.
- **p primario:** p bilateral percentil del bootstrap estacionario del neto total del brazo (el mismo publicado en §9.8.1–§9.8.3).
- **Corrección principal:** Holm-Bonferroni, que controla el FWER al 5 %. Los p ajustados se calculan con la fórmula step-down y se truncan a 1.
- **Sensibilidad:** Benjamini-Hochberg, que controla el FDR al 5 %.
- **No se usa el p centrado como primario:** es un diagnóstico de centrado. Se añade solo en la sensibilidad de 36 pruebas.

## 2. Los 18 p-valores y su corrección

| # | Brazo | Régimen | Bloque | p bruto | Holm | BH (q) | IC95 % puntual |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | `excl_1130_1230` | 1x | L10 | 0,0326 | 0,5868 | 0,1397 | [313,80; 6.305,33] |
| 2 | `min_stop_or_025` | 1x | L10 | 0,0354 | 0,6018 | 0,1397 | [252,35; 6.999,62] |
| 3 | `min_stop_or_025` | 2x | L10 | 0,0450 | 0,7200 | 0,1397 | [74,11; 6.820,80] |
| 4 | `min_stop_or_025` | 1x | L5 | 0,0508 | 0,7620 | 0,1397 | [-25,74; 7.383,90] |
| 5 | `excl_1130_1230` | 2x | L10 | 0,0512 | 0,7620 | 0,1397 | [-18,68; 5.948,86] |
| 6 | `min_stop_or_025` | 2x | L5 | 0,0640 | 0,8320 | 0,1397 | [-200,41; 7.197,38] |
| 7 | `min_stop_or_025` | 1x | L3 | 0,0662 | 0,8320 | 0,1397 | [-228,25; 7.639,72] |
| 8 | `excl_1130_1230` | 1x | L5 | 0,0718 | 0,8320 | 0,1397 | [-244,62; 6.902,37] |
| 9 | `min_stop_or_025` | 2x | L3 | 0,0774 | 0,8320 | 0,1397 | [-406,02; 7.462,13] |
| 10 | `excl_1200_1400` | 1x | L10 | 0,0776 | 0,8320 | 0,1397 | [-423,95; 7.323,08] |
| 11 | `excl_1130_1230` | 1x | L3 | 0,1022 | 0,8320 | 0,1509 | [-669,16; 7.285,56] |
| 12 | `excl_1130_1230` | 2x | L5 | 0,1034 | 0,8320 | 0,1509 | [-593,71; 6.562,89] |
| 13 | `excl_1200_1400` | 2x | L10 | 0,1090 | 0,8320 | 0,1509 | [-740,59; 6.990,47] |
| 14 | `excl_1200_1400` | 1x | L5 | 0,1366 | 0,8320 | 0,1716 | [-1.100,75; 8.063,64] |
| 15 | `excl_1130_1230` | 2x | L3 | 0,1430 | 0,8320 | 0,1716 | [-1.015,46; 6.946,53] |
| 16 | `excl_1200_1400` | 1x | L3 | 0,1602 | 0,8320 | 0,1802 | [-1.407,58; 8.301,56] |
| 17 | `excl_1200_1400` | 2x | L5 | 0,1706 | 0,8320 | 0,1806 | [-1.409,38; 7.740,36] |
| 18 | `excl_1200_1400` | 2x | L3 | 0,2028 | 0,8320 | 0,2028 | [-1.725,39; 8.002,01] |

**Lectura.** Los tres p brutos menores son **0,0326**, **0,0354** y **0,0450**. Los tres quedan por debajo de 0,05 sin corregir; tras Holm quedan en **0,5868**, **0,6018** y **0,7200**. Ninguno se acerca al umbral corregido. Los IC95 % de la tabla son **puntuales**, no simultáneos: que un IC puntual excluya cero no compensa la multiplicidad.

### 2.1 Los p centrados que motivaron la cautela

El p centrado **0,0450** de `min_stop` en L=5 y el **0,0468** de `excl_1130` en L=10 son diagnósticos, no la familia primaria. Aun así, al incluirlos junto con los 18 percentiles, la familia de 36 pruebas deja un mínimo Holm de **0,5256** y un mínimo BH de **0,1397**: **ninguno sobrevive**. Esto refuerza la conclusión de que no se puede promover ninguno de estos brazos con la evidencia actual.

## 3. Qué implica

- **No hay evidencia robusta** de que `min_stop`, `excl_1200` ni `excl_1130` tengan un neto positivo en estas muestras tras corregir por las 18 pruebas.
- Los resultados que parecían cercanos al umbral (**0,0326**, **0,0354**, **0,0450** brutos) son **nominales** y no sobreviven a Holm ni a BH.
- No se adopta ningún cambio ni se toca el 8765. `retr30` sigue siendo la primera **validación** de la viva, no una adopción, y no se apoya en estos p-valores.
- La conclusión de la valoración principal se mantiene: **la config manual no demuestra ser más rentable que la original**.

## 4. Reproducibilidad y límites

```bash
cd reports/autoloop
python multiplicity_trade_level_20261127.py
python multiplicity_trade_level_20261127.py --check
sha256sum -c multiplicity_trade_level_20261127.json.sha256
sha256sum -c MULTIPLICITY_TRADE_LEVEL_20261127.md.sha256
```

**Fuente:** `reports\autoloop\trade_level_stationary_20261126.json`, SHA-256 `c4a6b85c4551de6d9e51871d6f4991b2efcd4e537b5eba4f38e383efc833f675`.  
**Límites:** la corrección no crea potencia ni corrige el sesgo de selección de las 32 variantes; solo controla la multiplicidad de esta familia de 18 pruebas. El bootstrap no tiene cobertura nominal bajo dependencia fuerte, como muestra `BOOTSTRAP_SYNTHETIC_COVERAGE_POWER_20261127.md`. No hay forward ni H1.
