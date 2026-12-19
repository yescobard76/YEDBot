# Sensibilidad del bootstrap del delta al tamaño de bloque

**Fecha:** 2026-11-26  
**Alcance:** `excl_1200_1400` frente a `manual_base`, W1–W6, 362 sesiones, regímenes de coste 1× y 2×.  
**Datos:** dumps ya existentes en `reports/autoloop/`; no se ejecutó ningún backtest, no se abrió el holdout y no se tocó el proceso 8765.  
**Artefacto:** `reports/autoloop/bootstrap_block_sensitivity_20261126.json`  
**Reproducción:** `python research/bootstrap_block_sensitivity.py`

Las cifras de este informe están en formato es-ES; los valores de máquina, con punto decimal, están en el JSON.

## Veredicto

**El veredicto no depende del tamaño de bloque, pero el valor exacto `p=0,1966` sí es sensible al bloque y al método de remuestreo.**

- El `p=0,1966` del artefacto de coste se reproduce **al céntimo** con el cálculo heredado y bloques de 20: x2, 10.000 remuestras, semilla `20250102`, IC95 `[-1.024,98; +4.594,65]`, `P(Δ*≤0)=0,0983`.
- Ese mismo cálculo con otros bloques da, en x2: `0,2456` con 10 sesiones, `0,1966` con 20 y `0,1530` con 40. En x1: `0,3212`, `0,2656` y `0,2324`.
- El bootstrap corregido —exactamente 362 sesiones por réplica, último bloque recortado— da en x2: `0,2494`, `0,2080` y `0,1802`. En x1: `0,3228`, `0,2794` y `0,2628`.
- **Ningún bloque probado produce `p < 0,05` y ningún IC95 excluye el cero.** El mínimo es `0,1530` con el cálculo heredado y `0,1802` con el corregido, ambos lejos de significación.
- Por tanto: no hay un efecto de “bloque 20” que convierta el resultado en significativo; si acaso, 10 sesiones es la opción menos favorable y 40 la más favorable, sin cruzar el umbral. La conclusión robusta es **no significativo**.

## Hallazgo de implementación

El `p=0,1966` no usa exactamente 362 sesiones por réplica. Con 20 sesiones y el cálculo del artefacto de coste se generan `ceil(362/20)=19` bloques completos, es decir **380 sesiones remuestreadas** por réplica. El bootstrap posterior de `research/validate_delta.py` recorta el último bloque a las 362 observadas; con ese cálculo, el mismo bloque 20 da **`p=0,2080`** e IC95 `[-993,33; +4.460,26]`.

No es un error que cambie el veredicto, pero sí importa para citar el número:

- `0,1966` es el valor del cálculo heredado con 380 sesiones por réplica.
- `0,2080` es el valor corregido con 362 sesiones y bloque 20.
- La comparación limpia de tamaños de bloque es la corregida (`exact_n`), porque el cálculo heredado cambia a la vez el bloque y el número de sesiones remuestreadas (370/380/400).

## Método

- Serie diaria de delta: `pnl` de la variante menos `pnl` de la base, agrupado por `session`; las 362 fechas del calendario `_delta_calendar.json` entran, y los días sin operaciones aportan 0.
- Hay 72 sesiones activas, pero solo **26 sesiones con delta distinto de cero**. El resto son ceros; eso limita la potencia y explica los IC amplios.
- Bootstrap móvil circular, pareado por sesión, 10.000 remuestras, semilla `20250102`, IC95 por percentiles.
- `p` percentil de dos colas: `2 × min(P(Δ*≤0), P(Δ*≥0))`, sin corrección `+1`, igual que los artefactos comparados.
- Dos cálculos:
  - `legacy_full_blocks`: `ceil(n/B)` bloques completos, sin recortar. Reproduce el artefacto del `0,1966`.
  - `exact_n`: bloques hasta agotar `n`, último bloque recortado. Es el bootstrap corregido de `validate_delta.py`.

## Resultados

### Cálculo heredado (el que produce `0,1966`)

| Régimen | Bloque | Sesiones remuestreadas | Δ neto | IC95 | p | P(Δ*≤0) | ¿Cero dentro? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| x1 | 10 | 370 | 1.478,00 | [-1.602,42; +4.323,85] | 0,3212 | 0,1606 | Sí |
| x1 | 20 | 380 | 1.478,00 | [-1.299,59; +4.281,16] | 0,2656 | 0,1328 | Sí |
| x1 | 40 | 400 | 1.478,00 | [-1.079,60; +4.174,24] | 0,2324 | 0,1162 | Sí |
| x2 | 10 | 370 | 1.749,50 | [-1.321,68; +4.649,48] | 0,2456 | 0,1228 | Sí |
| x2 | 20 | 380 | 1.749,50 | [-1.024,98; +4.594,65] | **0,1966** | 0,0983 | Sí |
| x2 | 40 | 400 | 1.749,50 | [-737,58; +4.460,38] | 0,1530 | 0,0765 | Sí |

### Cálculo corregido, exactamente 362 sesiones

| Régimen | Bloque | Sesiones remuestreadas | Δ neto | IC95 | p | P(Δ*≤0) | ¿Cero dentro? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| x1 | 10 | 362 | 1.478,00 | [-1.627,93; +4.263,98] | 0,3228 | 0,1614 | Sí |
| x1 | 20 | 362 | 1.478,00 | [-1.275,88; +4.157,26] | 0,2794 | 0,1397 | Sí |
| x1 | 40 | 362 | 1.478,00 | [-1.125,69; +3.864,13] | 0,2628 | 0,1314 | Sí |
| x2 | 10 | 362 | 1.749,50 | [-1.361,68; +4.580,32] | 0,2494 | 0,1247 | Sí |
| x2 | 20 | 362 | 1.749,50 | [-993,33; +4.460,26] | 0,2080 | 0,1040 | Sí |
| x2 | 40 | 362 | 1.749,50 | [-811,35; +4.144,34] | 0,1802 | 0,0901 | Sí |

## Controles de reproducción

Todos los controles del script pasan (`all_checks_ok=true`):

- x1, bloque 20 heredado: `p=0,2656` e IC `[-1.299,59; +4.281,16]`, idénticos a `coste_1x_2x_20261125.json`.
- x2, bloque 20 heredado: `p=0,1966` e IC `[-1.024,98; +4.594,65]`, idénticos a `coste_1x_2x_20261125.json`.
- x1, bloque 20 corregido: `p=0,2794` e IC `[-1.275,88; +4.157,26]`, idénticos a `bootstrap_delta_candidates_20261126.json`.
- x2, bloque 20 corregido: `p=0,2080` e IC `[-993,33; +4.460,26]`, idénticos a `bootstrap_delta_candidates_20261126.json`.
- Los dumps x2 antiguo y `_rerun` tienen la misma serie por sesión y el mismo agregado; usar uno u otro no cambia ninguna cifra.
- Deltas puntuales: x1 `1.478,00` (`2.022,94 → 3.500,94`); x2 `1.749,50` (`1.436,88 → 3.186,38`).

## Lectura

1. **El valor exacto cambia con el bloque.** En x2, pasar de 10 a 40 sesiones baja el `p` de `0,2456` a `0,1530` con el cálculo heredado, y de `0,2494` a `0,1802` con el corregido. El `0,1966` no es una constante de la estrategia: es un punto de una curva de sensibilidad.
2. **La no significación es robusta.** En los dos regímenes, los tres tamaños y los dos cálculos, el IC95 contiene el cero y el `p` supera ampliamente `0,05`. No hay un bloque que justifique promover.
3. **El bloque 20 no está fabricando el resultado.** Es el valor de la regla `ceil(sqrt(362))`, pero no es el más conservador: con 10 sesiones el `p` es mayor. Con 40 el `p` baja, pero sigue sin significación.
4. **El cálculo heredado y el corregido no son intercambiables.** El `0,1966` remuestrea 380 sesiones; el `0,2080` remuestrea 362. Para una comparación de bloques debe usarse el corregido; para auditar el artefacto publicado, el heredado.
5. **Solo 26 sesiones tienen delta distinto de cero.** La serie es muy dispersa; los IC amplios y la sensibilidad del `p` son coherentes con esa falta de potencia. El bootstrap sobre 362 sesiones con muchos ceros no crea evidencia que no existe.
6. **Multiplicidad.** Este ejercicio no recalcula la corrección por familia. El `0,1966` sigue siendo un `p` individual; la evidencia familiar ya documentada era mucho más débil. La sensibilidad al bloque no cambia esa conclusión.

## Decisión

- **No promover** `excl_1200_1400` por este resultado.
- Mantener el lock/protocolo forward como está: pre-registrado, no ejecutado, contingencia y no dedicado.
- No se modificó el holdout, no se re-ejecutó ningún backtest y no se tocó el 8765.
- No se hizo commit ni push.

## Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `_delta_calendar.json` | `51cafe6d4d8e2bc30ec1f60b8419db76c1d141eba52c1ebe4cf84bcfd09a7363` |
| `_delta_dump_manual_base.json` | `52a70dbc1b83a94c29e52c805b6ff7260f649e838138f07b8bdb3dd97438ab63` |
| `_delta_dump_excl_1200_1400.json` | `615a7ca296aac211e5fe45174582c0f26bb75fa7a8c0ae69f56546d407fd7389` |
| `_delta_x2_manual_base.json` | `aa37702ecce9aba35181c4f3f2cac38a559e3486f898d927e9b76a42fc433171` |
| `_delta_x2_excl_1200_1400.json` | `1ef255ce8e51262d951eb54c9ca0dbcd0b2325ff78294edcc5a3e6822439c9b5` |
| `coste_1x_2x_20261125.json` | `cef56abc2268a2bc8f1dc59c6c337d708f8fa8724432e41304a48cc8a8cab090` |
| `bootstrap_delta_candidates_20261126.json` | `c1e17b9d6205d6375fe68b776f71f91acd65b6a216c4c4ba5c7f6e323df506a0` |
| `research/validate_delta.py` | `c2a41606e706808913e9a19da781515d2dd0243b0886f19b2a3e0888fe47fe2c` |
| `research/bootstrap_block_sensitivity.py` | `f22c4c4801e7dc832d3fa79d73826b17d5355e7f5a213238ef6b48281f34135f` |
| `bootstrap_block_sensitivity_20261126.json` | `fb4423cfdbc26a36010cd3130d687b99918217c2aca97c3acb6758867245f4e8` |

## Límites

- Es un análisis in-sample de W1–W6 sobre un único dataset y una única semilla; no mide estabilidad frente a otras semillas.
- No se calculó la variante de sesiones activas en 10/20/40 porque el `p=0,1966` publicado corresponde a “todas las sesiones”. Sería un ejercicio distinto y no cambia la conclusión de no significación.
- No se re-simularon costes: se usan los dumps 1× y 2× ya generados.
- No se modificó el lock, el protocolo ni la configuración del bot.
