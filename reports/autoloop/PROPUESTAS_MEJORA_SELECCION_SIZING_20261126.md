# Propuestas de mejora de la viva, priorizadas por rentabilidad

**Corte:** 2026-11-26. **Base:** `DELTA_SELECCION_SIZING_20261126` y las re-simulaciones `next_open` ya persistidas. **No se re-simuló nada en este turno.**

## 0. Resumen ejecutivo

El delta de la viva es **+820,18**: selección **+3.500,92** (extra **+2.143,18** + evitadas **+1.357,74**) y comunes **-2.680,74**. Al normalizar a 250 $ de riesgo, las comunes siguen en **-2.188,44** y el sizing resta **-661,72**. El bloque común tiene 12 ganadores y 20 perdedores, gana **1.573,86** menos y pierde **1.106,88** más. W4 aporta **+567,86** (69,24 %). El total no es significativo: p≈0,501 (R2-S) / 0,7266 (sesión).

**Conclusión:** la fuente del P&L es la selección, no el sizing; el lastre es la ejecución de las comunes. La mejor variante medida con OOS > 0 es `retr30`; la segunda, `tp30`. Ninguna repara el bloque común, y ninguna es significativa. La recomendación es **no tocar el 8765** y validarlas en sombra, empezando por `retr30`.

## 1. Base verificada

| Bloque | Δ real | Δ normalizado | Sizing |
|---|---:|---:|---:|
| Comunes (32) | -2.680,74 | -2.188,44 | -492,30 |
| Extra (40) | +2.143,18 | +2.099,94 | +43,24 |
| Evitadas (6) | +1.357,74 | +1.570,39 | -212,65 |
| Selección | +3.500,92 | +3.670,33 | -169,41 |
| **Total** | **+820,18** | **+1.481,90** | **-661,72** |

La tabla completa está en `DELTA_SELECCION_SIZING_20261126.md`. Los números se validan contra su JSON: `matches_report=True`.

## 2. Qué bloque toca cada variante

La atribución se calcula emparejando los trades de cada variante con la viva y la original por `signal_id`.

| Variante | Ops | Δ total | Comunes | Extra | Nuevas | Descartadas |
|---|---:|---:|---:|---:|---:|---:|
| `tp30` | 72 | +2.036,54 | +488,52 | +1.548,02 | 0,00 | 0,00 |
| `retr30` | 68 | +2.809,48 | +755,74 | -18,00 | +2.123,80 | -52,06 |
| `retr30_tp30` | 68 | +2.445,00 | +252,00 | -607,50 | +2.852,56 | -52,06 |

`tp30` no arregla las comunes: las mejora **+488,52**, pero siguen en **−173,04**; el grueso de su delta viene de las extra (**+1.548,02**). `retr30` mejora las comunes solapadas **+755,74**, pero añade **12 señales nuevas** por **+2.123,80** y descarta 16 por −52,06; es una expansión de selección, no una reparación del bloque común. `retr30_tp30` suma más en las nuevas, pero su DD 2.374,48 lo descalifica.

## 3. Propuestas ordenadas por impacto esperado

La banda es una **estimación de planificación**, no un intervalo de confianza: 15–35 % del delta medido para las dos primeras, y techos contables para las siguientes. El centro es el punto medio de la banda.

| # | Propuesta | Palanca | Bloque objetivo | Rango neto | Centro | Evidencia medida |
|---:|---|---|---|---:|---:|---|
| 1 | `retr30` | entrada/selección | nuevas + comunes | +400,00 a +980,00 | +690,00 | +2.809,48; OOS +610,04; p=0,1396; DD 1.683,42 |
| 2 | `tp30` | salida/TP | extra + comunes | +300,00 a +710,00 | +505,00 | +2.036,54; OOS +1,00; p=0,0998; DD 1.756,52 |
| 3 | clasificador común | selección | comunes | 0,00 a +300,00 | +100,00 | techo contable +661,56; sin clasificador |
| 4 | `risk080` | sizing | DD/sizing | -303,44 a 0,00 | -150,00 | −303,44; DD 1.565,68; defensivo |
| 5 | filtro W4 | régimen | W4 | -567,86 a 0,00 | -567,86 | W4 +567,86; filtros OOS negativos |

## 4. Detalle de las propuestas

### 1. `retr30`: retroceso de entrada al 30 % del OR

- **Palanca:** entrada/retest y selección. **Bloque:** selección +3.500,92; comunes -2.680,74; extra +2.143,18.
- **Medido:** neto 4.291,10; PF 1,67; DD 1.683,42; OOS +610,04; p=0,1396; 2× 3.951,70 / PF 1,60 / DD 1.750,84 / OOS +546,58.
- **Atribución:** nuevas **+2.123,80**; comunes solapadas **+755,74**; extra solapadas **-18,00**; descartadas **-52,06**.
- **Rango conservador:** **+400,00 a +980,00** de neto; centro +690,00. Regla: 15–35 % de +2.809,48.
- **Contable vs hipótesis:** contable es el delta y la atribución por bloques; hipótesis es que las 12 nuevas y la mejora común persistan fuera de muestra.
- **Validación:** Pre-registrar 30 % en un perfil shadow; confirmar en W5–W6 y luego 20–30 señales forward que el delta sea ≥ +400, OOS > 0, DD < 2.000 a 1× y 2×, y que las nuevas no dependan solo de W4. Si falla, descartar.
- **Sobreajuste:** Alto: 68 ops, 12 nuevas, 12 OOS, p=0,1396, IC95 % [−962,15; +6.526,19]; 33 variantes probadas sin corrección por familia.
- **Config:** or_retracement_pct 0,382 → 0,30. Requiere config; NO aplicar en este turno.

### 2. `tp30`: TP 3R global

- **Palanca:** salida/TP. **Bloque:** ganadores comunes +1.573,86; extra +2.143,18.
- **Medido:** neto 3.518,16; PF 1,38; DD 1.756,52; OOS +1,00; p=0,0998. **2× no medido; no extrapolar el DD.**
- **Atribución:** extra **+1.548,02**; comunes **+488,52**, que aun así quedan en **−173,04**. No es un fix del bloque común.
- **Rango conservador:** **+300,00 a +710,00**; centro +505,00. Regla: 15–35 % de +2.036,54, con OOS +1,00.
- **Contable vs hipótesis:** contable es el +2.036,54 y la atribución; hipótesis es que el TP3 mantenga la mejora extra y no empeore las comunes en forward.
- **Validación:** Shadow con TP 3R; comparar bloque común (debe dejar de ser negativo o mejorar ≥ +300) y extra (no debe caer). Confirmar OOS > 0 y ≥ 20 señales forward; si el común sigue negativo, no adoptar como “fix común”.
- **Sobreajuste:** Medio-alto: 72 ops, 28 sesiones activas, p=0,0998, IC95 % [−408,48; +4.568,04]; OOS +1,00 es esencialmente plano.
- **Config:** tp_rr 2,0 → 3,0. Requiere config; NO aplicar en este turno.

### 3. Clasificador pre-entrada para el bloque común

- **Palanca:** selección. **Bloque:** comunes -2.680,74; normalizado -2.188,44.
- **Techo contable:** evitar exactamente las 32 comunes habría añadido **+661,56** (la viva pierde eso en las comunes), no el delta bruto de −2.680,74; “común” no es una etiqueta ex ante.
- **Rango:** **0,00 a +300,00**; centro +100,00. No hay medición; es una hipótesis.
- **Validación:** Entrenar solo W1–W4 y testear W5–W6; exigir precisión suficiente para evitar ≥ 50 % de las pérdidas comunes sin reducir el bloque extra, y OOS > +200. Si no hay separación OOS, no crear el filtro.
- **Sobreajuste:** Muy alto: 32 comunes, 12 OOS, etiqueta definida después de ver los trades; cualquier umbral elegido en muestra es exploratorio.
- **Config:** No es un cambio de config: requiere código/clasificador pre-entrada. NO implementar en este turno.

### 4. `risk080`: sizing defensivo

- **Palanca:** sizing. **Bloque:** sizing -661,72; comunes −492,30; extra +43,24.
- **Medido:** neto 1.178,18; DD 1.565,68; OOS -745,10; 2× DD 1.746,86. **El neto cae −303,44.**
- **Rango:** **-303,44 a 0,00**; centro -150,00. Solo defensivo.
- **Validación:** Shadow de risk 0,80 % y de un tope común; confirmar DD < 2.000 y neto ≥ viva −303,44. Solo se acepta como control de riesgo, nunca como mejora de rentabilidad.
- **Sobreajuste:** Bajo en la medición (misma muestra, regla simple), pero cualquier regla “común” incurre en el sesgo retrospectivo.
- **Config:** risk_per_trade_pct 1,0 → 0,80. Requiere config; NO aplicar por rentabilidad.

### 5. Filtro W4 / régimen: no-go

- **Palanca:** filtro de régimen. **Bloque:** W4 +567,86 (69,24 %).
- **Medido:** `maxwidth06` +940,12 en muestra pero OOS −1.403,02; `excl_1200_1400` −538,90; `retest16` +287,36 y OOS −848,72.
- **Rango:** **-567,86 a 0,00**; no hay mejora positiva que estimar.
- **Validación:** No validar un filtro por etiqueta W4. Si se prueba un régimen, definirlo ex ante y testearlo en W5–W6/forward; maxwidth06 ya es un contraejemplo.
- **Config:** Un filtro W4 no es configurable sin código/regla; no se propone. NO tocar.

## 5. Descartes explícitos

| Variante | Motivo |
|---|---|
| `retr35` | Neto 5.285,00, pero OOS −258,40 y p=0,0114; el OOS manda. |
| `retr25` | Neto 5.216,90, pero OOS −217,04. |
| `retr30_tp30` | Neto 3.926,62, OOS +613,54, pero DD 2.374,48 > 2.000; no pasa el techo. |
| `retr30_risk080` | Neto 2.914,46, pero OOS −91,04; compra DD, no edge. |
| `maxwidth06` | +940,12 en muestra, OOS −1.403,02 y p=0,4288; sobreajuste. |
| `excl_1200_1400` | −538,90 de neto y OOS −413,56; no separa. |
| `retest16` | +287,36 y OOS −848,72; no es una mejora. |
| `smt_off` | Neto 258,66 y DD 3.092,26; destruye la viva. |
| `risk070/risk060` | Bajan el DD pero también el neto (−643,20 / −672,16); no son mejoras de rentabilidad. |

## 6. Recomendación final

**No aplicar ningún cambio al 8765 en este turno.** La prioridad es validar `retr30` en un perfil sombra pre-registrado; después `tp30`; no combinarlos (`retr30_tp30` DD 2.374,48). Si `retr30` no supera el corte de +400 con OOS > 0 y DD < 2.000, se descarta. `tp30` solo se acepta si mejora el bloque común o al menos no lo deja peor y mantiene la extra.

**No tocar:** la generación de las 40 extra (+2.143,18; 22/18); los filtros de sesión/ancho/SMT/retest; el sizing por rentabilidad (−303,44); W4 o cualquier filtro por ventana (69 % del delta); `retr35`/`retr25` (OOS negativo).

**Cambios de config que exigirían las propuestas:** `or_retracement_pct` 0,382→0,30 (`retr30`), `tp_rr` 2,0→3,0 (`tp30`), `risk_per_trade_pct` 1,0→0,80 (`risk080`). Ninguno se aplica; el clasificador común y el filtro W4 exigirían código, no solo config.

## 7. Por qué esta prioridad y no otra

El delta **+820,18** no justifica un cambio: es selección **+3.500,92** menos comunes **-2.680,74**, con sizing **-661,72** y p≈0,501. `retr30` es la mayor mejora medida con OOS > 0, pero su delta está dominado por 12 señales nuevas y su p es 0,1396. `tp30` es más limpio en señal, pero mejora sobre todo las extra y deja las comunes en −173,04. El bloque común no tiene una variante medida que lo repare; por eso el clasificador es solo investigación y no se propone como config.

## 8. Constancia

Solo lectura: se cargaron el JSON de descomposición, el ranking de propuestas y el JSON de fase 1x; no se abrió SQLite, no se ejecutó el motor, no se accedió a H1, no se reinició ni reconfiguró el 8765. No hay commit ni push. El estado del 8765 y los hashes de config/DB se verifican por separado al cerrar.

**Fuentes:** `delta_seleccion_sizing_20261126.json` (`d1f4e721b65b…`), `propuestas_rentabilidad_20261126.json` (`6d8456623cd6…`), `improvement_proposals_20261126_1x.json` (`07dde1bef197…`), `fill_audit_8765_20261126.json` (`b6aac4adc9cc…`).
