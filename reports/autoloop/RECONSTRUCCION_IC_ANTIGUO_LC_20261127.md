# Reconstrucción del IC antiguo de L − C y divergencia con el bootstrap por sesiones

**Fecha:** 2026-11-27 · **Alcance:** W1–W6, 362 sesiones (2025-01-10 … 2026-06-30) · **Modo:** solo lectura.
**No se tocó** el 8765, su configuración, la DB, H1, el pre-registro ni las cifras bloqueadas. Este documento es nuevo y no reescribe ningún artefacto existente.

## 0. Resumen

El IC antiguo de L − C que cita la auditoría de fills, `[−1.865,60; +3.018,68]` con `p_two_sided = 0,501`, **no es un bootstrap por sesiones**. Es un **bootstrap de seis totales de ventana de 6 meses** (W1–W6), con unidad = ventana, `n = 6`, 10.000 remuestreos y semilla `20251126`. El bootstrap del forward usa **362 sesiones pareadas**, `d(s) = net_L(s) − net_C(s)`, cero si no hay operación, semilla `20261201`; da `[−3.695,94; +5.247,44]`, SE total `2.292,57` y `p` unilateral `0,3644` (bilateral derivado `0,7288`).

Ambos métodos comparten el mismo punto: **+820,18 USD**. Difieren en la unidad de remuestreo, el número de unidades, la varianza que capturan y la escala del p-valor. El IC de 6 ventanas es una **sensibilidad histórica entre ventanas**, no el IC del endpoint por sesión del forward. El IC antiguo es más estrecho (`4.884,28` vs `8.943,38` de ancho) y su p bilateral es menor (`0,501` vs `0,7288`), pero eso no es evidencia más fuerte: es una varianza menor porque solo observa seis agregados y no la dispersión dentro de cada ventana.

## 1. Fuentes y trazabilidad

| Artefacto | SHA-256 | Papel |
|---|---|---|
| `logs/current_next_open_significance_20261126.json` | `fe0986222863c2f8bb28974f8965b3708bf00761672c8866079e695505986fd9` | Artefacto original R2-S: 6 ventanas, semilla 20251126, IC y p bilateral |
| `reports/autoloop/power_forward_3brazos_20261126.py` | `869fdc443c0dcb6127a775fb9210f6070f50187c5b510b421278576312857202` | `legacy_block_bootstrap()`: reproducción exacta del IC antiguo; `series_stats()`: bootstrap por sesión |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` | `legacy_ic_reconciliation` y `contrasts.L_minus_C` |
| `reports/autoloop/fill_audit_8765_20261126.py` | `fca568de69c0d68ee059d5cf729a0503d4240f57d5a8bdacf7f73b0fd95da307` | La auditoría **cita** el IC antiguo; no lo recalcula |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` | `significance_reference.recomputed_in_this_audit = false` |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` | Series 1× `original_next_open` y `live_next_open` |
| `reports/autoloop/_delta_dump_p1_5_200.json` | `a0697b8e4027424257464b5e86e61c5fa5058c3d3bdd5762bc215c6f5fd65a80` | Calendario de 362 sesiones W1–W6 |
| `reports/autoloop/PRE_REGISTRO_FORWARD_3BRAZOS_20261126.md` | `f5723b4b913e285d063647f3286b549f07aaad09dde7bc872331a3b15367486c` | §7.5 ya resume la reconciliación; **no se editó** |
| `reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json` | `ea3c4ceedb676fb36142b45818e9828d37cec14a094e6ac8fa9ba9a5a485d09d` | v1.2, `can_execute = false`; **no se editó** |

La auditoría de fills (`fill_audit_8765_20261126.py`, líneas 301–310) declara explícitamente:

```python
# Valores de R2-S citados en la fuente canónica; no se recalculan aquí.
significance_reference = {
    "source": "docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md §E5",
    "comparison": "manual_next_open vs original, bootstrap R2-S",
    "delta": 820.18,
    "ci95": [-1865.60, 3018.68],
    "p_two_sided": 0.501,
    "includes_zero": True,
    "recomputed_in_this_audit": False,
}
```

Por tanto, el IC antiguo **no es un cálculo de la auditoría de fills**: la auditoría lo importa de R2-S. La comparación relevante no es “auditoría vs power”, sino “R2-S por ventanas vs power por sesiones”.

## 2. Método antiguo (R2-S): seis ventanas, no 362 sesiones

### 2.1 Construcción de los seis totales

1. Se reconstruye el P&L diario de cada brazo desde los trades 1× (`improvement_proposals_20261126_1x.json`), agregando por fecha de sesión.
2. Se usa el calendario W1–W6 de 362 sesiones (`_delta_dump_p1_5_200.json`).
3. Para cada ventana de 6 meses se suma `d(s) = net_L(s) − net_C(s)` sobre sus sesiones. Los seis totales son:

| Ventana | Periodo | Δ L − C (USD) |
|---|---|---:|
| W1 | 2025-01-10 … 2025-03-31 | **−4,94** |
| W2 | 2025-04-01 … 2025-06-30 | **−196,92** |
| W3 | 2025-07-01 … 2025-09-30 | **−773,26** |
| W4 | 2025-10-01 … 2025-12-31 | **+567,86** |
| W5 | 2026-01-01 … 2026-03-31 | **+660,46** |
| W6 | 2026-04-01 … 2026-06-30 | **+566,98** |
| **Total** | **362 sesiones** | **+820,18** |

La media de los seis totales es `136,696667`; su desviación estándar muestral es `566,525508`.

### 2.2 Algoritmo exacto

El artefacto original se reproduce con:

- unidad: **ventana de 6 meses** (6 unidades, no sesiones);
- estadístico: **suma de los seis totales**;
- 10.000 remuestreos;
- semilla: `random.Random(20251126)`;
- cada réplica: se eligen **6 ventanas con reemplazo** de las seis observadas y se suman;
- IC95 % por percentiles 2,5/97,5 de las 10.000 sumas;
- `p_two_sided = min(1, 2 × min(P(suma ≤ 0), P(suma ≥ 0)))`.

La implementación exacta que reproduce los valores almacenados es `power_forward_3brazos_20261126.py::legacy_block_bootstrap()`:

```python
def legacy_block_bootstrap(values):
    rng = random.Random(20251126)
    n = len(values)
    draws = []
    for _ in range(10000):
        draws.append(sum(values[rng.randrange(n)] for _ in range(n)))
    draws.sort()
    lo = draws[250]              # int(0.025 * 10000)
    hi = draws[9749]             # int(0.975 * 10000) - 1
    mean = sum(draws) / 10000
    p_le0 = sum(1 for x in draws if x <= 0) / 10000
    p_ge0 = sum(1 for x in draws if x >= 0) / 10000
    return {
        "ci95": [lo, hi],
        "mean_bootstrap": mean,
        "p_two_sided": min(1.0, 2 * min(p_le0, p_ge0)),
    }
```

`run_live_vs_original_bootstrap.py::window_bootstrap()` es la misma familia: usa `rng.choice(values)` y percentiles interpolados. Con estos seis valores produce exactamente el mismo IC y p; la diferencia de interpolación no cambia el resultado a dos decimales.

### 2.3 Resultado reproducido

| Métrica | Valor |
|---|---:|
| Punto (suma de los 6 totales) | **+820,18 USD** |
| Media de las 10.000 réplicas | **799,53 USD** |
| IC95 % percentil | **[−1.865,60; +3.018,68]** |
| Ancho del IC | **4.884,28 USD** |
| SE bootstrap | **1.261,83 USD** |
| `P(suma ≤ 0)` | **0,2505** |
| `P(suma ≥ 0)` | **0,7495** |
| `p` bilateral | **0,501** |
| `n` | **6** |
| Semilla | **20251126** |

**La media bootstrap `799,53` no es el efecto.** El punto es `820,18`; la diferencia `−20,65` es el promedio de las réplicas de un bootstrap discreto de seis valores, no una segunda estimación del delta. El IC es asimétrico y no está centrado exactamente en el punto.

## 3. Método del forward: 362 sesiones pareadas

### 3.1 Construcción

1. Se parte del mismo calendario de 362 sesiones.
2. Para cada sesión `s`, se define `d(s) = net_L(s) − net_C(s)`; si un brazo no opera, su P&L es 0. Se parean por fecha.
3. Hay **284 sesiones sin operación en ninguno de los dos brazos** (`d(s)=0`) y **78 sesiones activas**: 32 comunes, 40 solo de la viva y 6 solo de la original.
4. La serie tiene 362 valores; su suma es `820,18`, su media es `2,265691` USD/sesión y su SD es `120,915272` USD/sesión.

### 3.2 Algoritmo exacto

- unidad: **sesión**;
- estadístico: **suma de las 362 sesiones**;
- 10.000 remuestreos;
- semilla: `random.Random(20261201)`;
- cada réplica: se eligen **362 sesiones con reemplazo** y se suman sus `d(s)`;
- IC95 % por percentiles 2,5/97,5;
- `p` unilateral en la dirección histórica: `P(suma ≤ 0)`;
- `p` bilateral derivado: `2 × p_unilateral`.

La implementación es `power_forward_3brazos_20261126.py::series_stats()`; el contraste L − C está en `contrasts.L_minus_C`.

### 3.3 Resultado

| Métrica | Valor |
|---|---:|
| Punto | **+820,18 USD** |
| Media por sesión | **+2,265691 USD** |
| SD por sesión | **120,915272 USD** |
| IC95 % | **[−3.695,94; +5.247,44]** |
| Ancho del IC | **8.943,38 USD** |
| SE bootstrap | **2.292,57 USD** |
| `P(suma ≤ 0)` | **0,3644** |
| `P(suma ≥ 0)` | **0,6356** |
| `p` bilateral derivado | **0,7288** |
| `n` | **362** |
| Semilla | **20261201** |
| N80 (α=0,025 bilateral) | **27.071,7 sesiones** (109,5 años) |
| MDE80 a 742 sesiones | **10.154,53 USD** |

## 4. Comparación directa

| Dimensión | IC antiguo R2-S | IC por sesiones | Efecto en la comparación |
|---|---|---|---|
| Unidad | ventana de 6 meses | sesión | Estiman cantidades distintas: variabilidad entre 6 bloques vs suma de 362 sesiones |
| `n` | **6** | **362** | El antiguo tiene 6 unidades efectivas; el nuevo, 362 |
| Sesiones sin operación | solo se ven a través del total de la ventana | **284** entran como `d(s)=0` | El antiguo no ve la distribución de ceros ni la dispersión dentro de la ventana |
| Estadístico | suma de 6 totales remuestreados | suma de 362 `d(s)` remuestreados | Mismo punto 820,18, distinta varianza |
| Varianza | SE **1.261,83**; ancho **4.884,28** | SE **2.292,57**; ancho **8.943,38** | El antiguo es ≈1,82× más estrecho; subestima la incertidumbre del endpoint por sesión |
| p | bilateral **0,501** (unilateral 0,2505) | unilateral **0,3644**; bilateral **0,7288** | 0,501 vs 0,3644 es una comparación inválida de escalas; comparar 0,501 vs 0,7288 o 0,2505 vs 0,3644 |
| Uso | sensibilidad histórica entre ventanas | IC del forward y base de N80/MDE | El antiguo no puede sostener el N80/MDE del forward |

### 4.1 Por qué el IC antiguo es más estrecho

No es porque el efecto sea más fuerte: el punto es el mismo `820,18`. Es porque el método antiguo **agrega primero** y **remuestrea después**:

- Solo observa seis totales. Cada total ya ha cancelado las diferencias positivas y negativas dentro de su ventana.
- Al remuestrear seis totales, la varianza que estima es la de los **seis agregados**, no la de las 362 sesiones que los componen.
- El bootstrap por sesiones conserva las 284 sesiones con `d(s)=0` y la dispersión de las 78 sesiones activas; por eso su SE es `2.292,57`, no `1.261,83`.
- Con `n=6`, el IC es además discreto y grueso: hay pocas combinaciones posibles de seis ventanas; el percentil 2,5/97,5 se calcula sobre una distribución de solo seis valores base.

Esto es un problema de **unidad de análisis (agregación)**, no de longitud de bloque. El antiguo no es un bootstrap de bloques móviles de la serie de sesiones: no tiene longitud de bloque, no remuestrea dentro de la ventana y no preserva el orden temporal. El nombre “bloque” se refiere a que cada ventana de 6 meses se trata como un bloque, pero el algoritmo es un remuestreo iid de seis totales.

### 4.2 Por qué el p antiguo parece más significativo

El p bilateral antiguo `0,501` es menor que el bilateral por sesiones `0,7288`; el unilateral antiguo `0,2505` también es menor que el unilateral `0,3644`. La diferencia no viene de una señal más fuerte, sino de una **varianza menor**. El método antiguo produce un IC más estrecho y, por tanto, un p más pequeño, pero esa precisión es artificial para el endpoint por sesión: no incorpora la variabilidad dentro de las ventanas. Ambos IC incluyen cero; ninguno demuestra superioridad. El p antiguo no debe presentarse como “más cercano a significativo” ni compararse con el p unilateral del forward sin convertir la escala.

### 4.3 Qué pregunta responde cada uno

- **R2-S (6 ventanas):** “¿cuánto varían los seis totales semestrales?” Es una descripción de la heterogeneidad entre bloques. Útil como sensibilidad histórica, no como IC del forward.
- **Sesiones (362):** “¿cuál es la incertidumbre de la suma de 362 deltas diarios pareados, con cero si no hay operación?” Es el endpoint definido en el pre-registro y la base de `σ_d`, N80 y MDE.

## 5. El papel de la auditoría de fills

La auditoría de fills responde otra pregunta: si los fills que la DB paper registra como reales son ejecutables o son el mismo supuesto `signal_price`. Su `significance_reference` es una **cita** de R2-S, no un cálculo propio:

- `delta = 820,18`; `ci95 = [−1.865,60; 3.018,68]`; `p_two_sided = 0,501`;
- `recomputed_in_this_audit = false`;
- fuente declarada: `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md §E5`.

Por eso el IC antiguo de la auditoría no coincide con el bootstrap por sesiones: **nunca fue un bootstrap por sesiones**. La auditoría no tenía un cálculo alternativo; el cálculo por sesiones vive en `power_forward_3brazos_20261126.py` y en el lock v1.2. La reconciliación no cambia la auditoría de fills ni sus cifras: solo identifica que el IC citado tenía unidad = ventana y que el IC del forward debe tener unidad = sesión.

## 6. Qué se conserva y qué no se usa

**Se conserva sin cambios:**

- El IC antiguo `[−1.865,60; +3.018,68]`, `p_two_sided = 0,501`, media bootstrap `799,53`, los seis deltas y la semilla `20251126`.
- El artefacto `logs/current_next_open_significance_20261126.json` y su SHA-256 `fe0986…`.
- El pre-registro (`f572…`), el lock v1.2 (`ea3c…`, `can_execute = false`) y las cifras bloqueadas.
- La auditoría de fills y su `significance_reference`; no se reescribe.

**No se usa para el forward:**

- El IC de 6 ventanas no se usa como IC del endpoint por sesión.
- Su p bilateral no se compara con el p unilateral `0,3644`.
- Su SE `1.261,83` no sustituye al `2.292,57` del bootstrap por sesiones.
- No se usa para calcular N80/MDE: el N80 `27.071,7` y el MDE `10.154,53` salen de `σ_d = 120,915272` sobre 362 sesiones.

## 7. Reproducción

La función exacta del IC antiguo está en `power_forward_3brazos_20261126.py::legacy_block_bootstrap()`; el bootstrap por sesiones, en `series_stats()`. Reproducción mínima del antiguo:

```python
import random

V = [-4.94, -196.92, -773.26, 567.86, 660.46, 566.98]
rng = random.Random(20251126)
n = len(V)
draws = []
for _ in range(10_000):
    draws.append(sum(V[rng.randrange(n)] for _ in range(n)))
draws.sort()
lo, hi = draws[250], draws[9749]
mean = sum(draws) / 10_000
p_le0 = sum(x <= 0 for x in draws) / 10_000
p_ge0 = sum(x >= 0 for x in draws) / 10_000
print(round(sum(V), 2), round(mean, 2), [round(lo, 2), round(hi, 2)],
      round(min(1, 2 * min(p_le0, p_ge0)), 4))
# 820.18 799.53 [-1865.6, 3018.68] 0.501
```

Para el bootstrap por sesiones, la serie `d(s)` se reconstruye desde `improvement_proposals_20261126_1x.json` (`variants.original_next_open` y `variants.live_next_open`) y el calendario `_delta_dump_p1_5_200.json`; se remuestrean 362 sesiones con semilla `20261201`. El resultado está persistido en `power_forward_3brazos_20261126.json#contrasts.L_minus_C` y verificado por `legacy_ic_reconciliation`.

## 8. Conclusión

1. El IC antiguo es un **bootstrap de 6 ventanas**, `n=6`, no un bootstrap de 362 sesiones.
2. El IC por sesiones es el correcto para el forward porque el endpoint, el N80 y el MDE se definen por sesión.
3. Ambos dan el mismo punto `+820,18`; el antiguo es más estrecho (`4.884,28` vs `8.943,38`) y su p bilateral es menor (`0,501` vs `0,7288`), pero eso refleja una varianza menor, no una señal más fuerte.
4. La auditoría de fills **cita** el IC antiguo; no lo recalcula. La reconciliación pertenece al power/lock, no a la auditoría.
5. No se modificó ningún artefacto bloqueado, ni el 8765, la DB o H1.
