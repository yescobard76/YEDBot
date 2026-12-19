# Raw vs adjusted — R33 / R34 / R30 — 2026-12-05

**Alcance:** solo lectura. 362 sesiones W1–W6. No se ejecutó backtest, replay ni forward; no se consultó ni tocó el 8765; H1 sellado.  
**Salida:** `raw_vs_adjusted.json` (script `raw_vs_adjusted.py`).

## 1. Pregunta

El forward usará `feed.series_mode = raw`. La evidencia histórica tiene dos lecturas: el ledger raw `next_open` y el ledger ejecutable que aplicó un haircut de fills sobre la serie continua ajustada por roll. ¿Se mantiene el edge de R33/R34/R30 con el feed raw, o el ajuste cambia la conclusión?

## 2. Hallazgo principal

El ajuste por roll es un **offset constante por contrato** y todos los trades son intradía. Verificado: 71 trades de R33, **0 con cambio de offset entre entry y exit**, cambio máximo 0,0 puntos. Por tanto el P&L es **invariante** al feed: el mismo trade desplazado entry y exit por la misma constante da el mismo neto.

| Periodo | Offset raw − ajustada |
|---|---:|
| 2025-01 a 2025-03 | −1.725,25 |
| 2025-04 a 2025-06 | −1.277,00 |
| 2025-07 a 2025-09 | −1.334,00 |
| 2025-10 a 2025-12 | −1.071,50 |
| 2026-01 a 2026-03 | −900,50 |
| 2026-04 a 2026-05 | −560,20 |
| 2026-06 | 0,00 |

El offset es grande en puntos (mediana 1.071,5; 4.286 ticks), pero irrelevante para el P&L porque se aplica a barras y niveles por igual. Lo que **sí** cambia la lectura es la ventana de clasificación de fills.

## 3. La ventana, no el feed

Sobre la serie ajustada, con los niveles también ajustados:

| Brazo | Ventana `entry_ts..exit_ts+60` (retirada) | Ventana `trigger_ts..exit_ts+60` (corregida) |
|---|---|---|
| R33 | 65 fills / **7 no-fills** / 4.406,18 | **72 fills / 0 no-fills / 6.429,92** |
| R34 | 65 fills / **8 no-fills** / 3.748,36 | **73 fills / 0 no-fills / 6.268,62** |

Los 7/8 no-fills son trades cuyo nivel se tocó **entre `trigger_ts` y `entry_ts`**. La ventana retirada empezaba en `entry_ts` y los declaraba nunca llenables; la corregida los recupera. Con la ventana corregida, el neto ajustado coincide **al céntimo** con el raw. El haircut de 4.406/3.748 no es un efecto del feed: es el clasificador antiguo que el veredicto del 2026-12-04 ya había retirado.

R30 no tiene trades en coordenadas ajustadas en el archivo de verificación; su haircut retirado es 3.200,96 (4 no-fills, todos take-profit) y su all-in 3.047,96. El veredicto raw del 2026-12-04 ya estableció 0 no-fills en las 15 variantes con `trigger_ts`; para R30 se toma como inferencia del mismo patrón, no como re-ejecución.

## 4. Tabla comparativa

| Brazo | Raw `next_open` | Ajustado ejecutable (retirado) | Ajustado all-in | Ajustado corregido | OOS (raw = ajustado) |
|---|---:|---:|---:|---:|---:|
| **R33** | **6.429,92** | 4.406,18 | 3.908,68 | **6.429,92** | 509,28 |
| **R34** | **6.268,62** | 3.748,36 | 3.201,36 | **6.268,62** | 543,30 |
| **R30** | **4.291,10** | 3.200,96 | 3.047,96 | 4.291,10* | 610,04 |

\* Inferido por invariancia y patrón de no-fills; no re-ejecutado.

**Ranking:** R33 > R34 > R30 en raw, en ajustado ejecutable y en all-in. Se mantiene en las tres lecturas.

**Deltas R33−R30:** 2.138,82 raw; 1.205,22 ajustado retirado; **860,72 all-in**; **−100,76 en OOS**. El signo se mantiene en la muestra completa, pero el incremental no es robusto en OOS y el all-in lo deja por debajo de 1.000.

## 5. Respuesta

**Sí, el edge se mantiene con el feed raw.** El ajuste por roll no cambia el P&L (offset constante, trades intradía) y, con la ventana de fills correcta, el ledger ajustado reproduce el raw al céntimo. La diferencia 6.430 → 4.406 es de método (ventana `entry_ts`), no de serie.

La lectura conservadora real es el **all-in** (latencia 1 barra + 2 ticks + MOC 2 ticks): 3.908,68 / 3.201,36 / 3.047,96. Sigue positiva y con el mismo orden, pero R34 queda solo +153,40 sobre R30 y R33 +860,72. El edge agregado sobrevive; la **ventaja incremental R33−R30** sigue sin estar establecida (1.205,22 retirado, p 0,2754; OOS −100,76).

## 6. Límites

- No se re-ejecutó el motor sobre la serie ajustada: la invariancia se prueba por el offset, no por una corrida nueva.
- El all-in no es monótono ni una cota inferior; es un escenario de estrés de precio.
- R30 no se re-clasificó en adjusted; se infiere del patrón y del veredicto raw.
- Sigue siendo in-sample, con W4 concentrando el resultado; no sustituye al forward.
- No se tocó el 8765, su config, su DB ni H1; no se enviaron órdenes.
