# Oro — tendencia diaria sobre 24 años (2000-2024)

**Fecha:** 2026-12-14 · **Instrumento:** oro spot (GLD×10) y futuro COMEX al principio · **Muestra medida:** 2000-08-30 → 2024-12-31 · **2025 y 2026 sellados**
**Pre-registro:** `var/oro_tendencia_larga_20261214/PRE_REGISTRO_ORO_TENDENCIA_LARGA_20261214.md`, `sha256 6da748cc…82e10a` · **Naturaleza:** estudio aislado; no toca motor, config, DB ni colector.

## 0. Conclusión en una línea

**`NO_VIABLE`: 355 operaciones en 24,3 años dan PF 1,009 con costes normales (+333 USD, +0,67R) y PF 0,917 con costes dobles (−3.173 USD); los costes se comen el 91 % del bruto, y el 2025 sellado no se abrió porque la muestra larga no pasó las puertas.**

---

## 1. Datos: fuente, campo, zona horaria y roll

| Elemento | Valor |
|---|---|
| Serie | `var/oro_tendencia_larga_20261214/oro_diario.csv` — **6.365 sesiones** |
| SHA-256 | `0025e92cda2b972cdcba5b1d65882a1afc2d6e6eafa3014c5c5ab032f9d16935` |
| Campo | cierre diario (y OHLC para el rango y los stops) |
| Zona horaria | `America/New_York` en las dos fuentes |
| 2000-08-30 → 2004-11-17 | **GC=F** de Yahoo (futuro COMEX), 1.052 filas |
| 2004-11-18 → 2025-12-31 | **GLD × 10** de Yahoo (ETF de oro físico = spot), 5.313 filas |
| Empalme | a nivel, factor 0,997752, el 2004-11-18 |
| Calidad | 0 duplicados, 0 precios ≤ 0, 0 OHLC inválidos, hueco máximo **5 días naturales** (Thanksgiving/Navidad), 0 filas en fin de semana |
| Reparado | **137 filas** (2001-2004): open o close caía fuera del rango; se **ensancha** la barra. Ningún precio se mueve, no se rellena ningún día |

**Cómo se resolvió el roll, y por qué no roll a roll.** Ajustar el continuo de `GC=F` salto a salto **no es posible con datos gratis**: el ruido de comparar dos cierres separados 2,5 h (±0,2 %) es mayor que el spread típico entre dos contratos de oro consecutivos (~0,08 %). Se intentó dos veces y el retorno acumulado se desvió **−4,5 %** y **−23,7 %** frente a la referencia: meter el ajuste era peor que no hacerlo. En su lugar se mide la contaminación:

- `GC=F` crudo acumula **+8,96 %** más que GLD en 21 años (comprobado por el verificador desde los JSON crudos).
- GLD cobra ~0,40 %/año: **−8,05 pp**.
- **Sesgo neto de roll ≈ +0,91 pp en 21 años (0,04 %/año).** Despreciable y acotado.

Por eso, desde 2004-11-18 la serie es **spot puro sin rolls** (GLD×10), y el tramo 2000-2004 usa `GC=F` con ese sesgo medido y declarado. Fuentes descartadas: Stooq (exige JavaScript), FRED/LBMA, Bundesbank, WSJ, MarketWatch, investing.com y Nasdaq (bloquean o no dan histórico); `XAUUSD=X` no existe; los contratos individuales de Yahoo solo conservan ~2 años.

---

## 2. Potencia: el suelo pasó a 300 operaciones totales

La regla es de baja frecuencia por diseño. Exigir 40 operaciones al año a una señal diaria de oro es imposible: en la muestra anterior dio 12,33/año. Lo que manda es el total, porque el error estándar depende de `n`.

| Año | Ops | Año | Ops | Año | Ops |
|---|---:|---|---:|---|---:|
| 2001 | 11 | 2009 | 19 | 2017 | 11 |
| 2002 | 9 | 2010 | 18 | 2018 | 19 |
| 2003 | 23 | 2011 | 15 | 2019 | 14 |
| 2004 | 20 | 2012 | 10 | 2020 | 12 |
| 2005 | 14 | 2013 | 11 | 2021 | 8 |
| 2006 | 16 | 2014 | 16 | 2022 | 16 |
| 2007 | 19 | 2015 | 12 | 2023 | 21 |
| 2008 | 15 | 2016 | 13 | 2024 | 13 |

**Total 355 operaciones** (241 largos, 114 cortos), **14,59/año**, sobre 24,34 años. Suelo: **300 → PASA**. Efecto mínimo detectable con `n = 355`: **0,22R**.

---

## 3. Resultados (2000-08-30 → 2024-12-31)

| Métrica | Coste 1× | Coste 2× |
|---|---:|---:|
| Operaciones | 355 | 355 |
| **PF neto** | **1,009** | **0,917** |
| Neto | **+332,98 USD (+0,67R)** | **−3.172,70 USD (−6,35R)** |
| Acierto | 47,0 % | 45,9 % |
| Bruto / pérdida bruta | 36.589 / 36.256 USD | 36.589 / 36.256 USD |
| Drawdown máximo | **12,15R** | 14,21R |
| Mejor operación | 1.966 USD netos (3,94R brutos) | 1.960 USD netos |
| Mejor operación / neto | **590 %** | — |
| Costes totales | 3.505,68 USD | 7.011,36 USD |
| Coste medio por operación | 0,0198R | 0,0395R |
| Riesgo medio real | 0,98R por operación | 0,98R |

Costes: comisión **0,62 USD/lado** (supuesto declarado: no hay tarifa de MGC en el repo) y **1 tick = 1,00 USD/lado** en MGC (10 oz, tick 0,10 USD). Doble: 1,24 USD/lado y 2 ticks.

| Puerta | Umbral | Valor | Estado |
|---|---|---|---|
| G0 Potencia | ≥ 300 ops | 355 | **PASA** |
| G1 PF 1× | ≥ 1,335 | 1,009 | **FALLA** |
| G2 PF 2× | > 1,10 | 0,917 | **FALLA** |
| G3 DD | ≤ 25R | 12,15R | **PASA** |
| G4 Mejor op / neto | ≤ 15 % | 590 % | **FALLA** |
| G5 Confirmación 2025 | PF ≥ 1,10 y neto > 0 | no abierta | — |

**Veredicto: `NO_VIABLE`.** No es un caso de "casi": el PF con coste doble está por debajo de 1 y el neto es negativo.

---

## 4. Dónde se va el dinero

- **Bruto +3.838,66 USD frente a costes de 3.505,68:** los costes se comen el **91 %** del bruto. Por operación: bruto **0,0216R**, coste **0,0198R**, neto **0,0019R**.
- **Largos contra cortos:** largos 241 operaciones, **+6.113 USD, PF 1,266**; cortos 114, **−5.780 USD, PF 0,566**. El sesgo largo es el que sostiene la señal; los cortos en oro destruyen más de lo que los largos ganan. Se reporta como descripción de la misma muestra, **no** como una variante a rescatar.
- **Concentración:** las 5 mejores operaciones son el 18 % del beneficio bruto; la mejor, 3,94R.
- **Estabilidad:** 11 de 24 años en positivo. La posición dura **1 día de mediana**; 335 salidas por señal y solo 20 por stop.
- El mejor tramo es 2020 (+1.677) y 2024 (+1.770); el peor, 2004 (−1.772) y 2014 (−1.366).

---

## 5. Confirmación ciega de 2025: no abierta

El pre-registro dice: 2025 se abre **solo si** la muestra larga pasa G1-G4. No pasó. **2025 sigue sellado**, igual que 2026. Abrirlo ahora sería elegir con la respuesta a la vista.

---

## 6. Protocolo y verificación

| Control | Resultado |
|---|---|
| Pre-registro sellado antes de contar | `6da748cc3adb39dfcfe72338f74bc92f74fb4d41798f76bb0ca7c0b21982e10a` |
| `sha256sum -c` | **OK** |
| Aborta si el sello no cuadra | Sí: el medidor compara contra el valor fijado en código y en `SEAL.json` |
| Determinismo | Dos ejecuciones **idénticas** byte a byte |
| Verificador independiente | **4.869 comprobaciones, 0 errores** |
| Discrepancia máxima en precio | **2,3 × 10⁻¹³** (tolerancia 1 × 10⁻⁶) |
| 2025 fuera de la medición | Comprobado: ninguna operación entra o sale después del 2024-12-31 |
| Roll | Recalculado por el verificador: 8,96 % de diferencia GC/GLD y 0,91 pp de sesgo neto |
| Stops | Ningún stop violado entre la entrada y la salida, en 355 operaciones |

---

## 7. Qué falta

- **El 1R pequeño en MGC funciona** (riesgo medio real 0,98R), pero el coste por operación en R es 10 veces lo que estimé antes de medir: 0,0198R, no 0,007R, porque el tamaño se redondea a contratos enteros. Con esta frecuencia (1 día de mediana por operación), **el peaje pesa**.
- **Sin confirmación de 2025** la hipótesis no tiene segunda muestra. Si se quiere una, hace falta un pre-registro nuevo que no dependa de estos resultados.
- La regla medida es **continuación del día de ruptura** (posición de 1 día), no "mantener la tendencia". Una regla que aguante la tendencia tendría menos operaciones y necesitaría más años, no menos.
- Datos: el tramo 2000-2004 es futuro sin ajustar por roll (sesgo medido 0,04 %/año) con 137 barras reparadas; el resto es spot de ETF, con la comisión del fondo (~0,40 %/año) dentro del precio.
- No hay ticks ni libro de órdenes: el fill es el cierre siguiente con 1 tick de deslizamiento declarado por lado.

---

## 8. Archivos

- `var/oro_tendencia_larga_20261214/PRE_REGISTRO_ORO_TENDENCIA_LARGA_20261214.md`, `PREREGISTRATION.sha256`, `SEAL.json`
- `build_series.py`, `oro_diario.csv`, `manifest_datos.json`, `gc_f_full_raw.json`, `gld_full_raw.json`
- `measure_oro_larga.py`, `out/trades.csv` (355 operaciones), `out/summary.json`, `space_count.json`
- `verify_oro_larga.py`, `out/verification.json`
- `explore_rolls.py`, `diag_roll_dates.py`, `diag_drift.py`, `find_splice.py`, `probe_recent.py` — diagnóstico de roll
