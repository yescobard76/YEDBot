> **DOCUMENTO HISTÓRICO — NO ES LA FUENTE CANÓNICA.**  
> La referencia vigente es `docs/CIERRE_MISION_8765_RENTABILIDAD_2026-11-26.md` (§11, mapa documental).  
> Se conserva por trazabilidad; sus cifras y conclusiones pueden estar superadas. No actualizar aquí.

# Ablación de las cuatro claves manual vs original — W1–W6

**Alcance:** W1–W6, 2025-01-10 → 2026-06-30, 362 sesiones, `data/bars.csv`, capital inicial 25.000 USD. **In-sample.** No se abrió H1, no se tocó el 8765, su DB ni ninguna configuración.

Diseño **one-at-a-time**: se parte de la original `5/200/150/12` y cada brazo cambia **una sola** clave a su valor manual. La manual `10/300/210/24` se incluye como referencia ya medida en los dumps frescos del mismo harness. Costes: 1× `0,62/lado + 1 tick`; 2× `1,24/lado + 2 ticks`.

## Tabla 1 — coste 1×

| Variante | Clave | Ops | Neto | Δ neto vs orig. | DD | Δ DD vs orig. | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| **Original 5/200/150/12** | `—` | 38 | 661,44 | — | 1.967,82 | — | 1,13 |
| Solo contratos 5→10 | `risk.max_contracts` | 38 | 562,62 | -98,82 | 2.325,20 | +357,38 | 1,10 |
| Solo SL 200→300 | `risk.max_sl_ticks` | 60 | -537,48 | -1.198,92 | 2.541,52 | +573,70 | 0,93 |
| Solo validez 150→210 | `strategy.setup_validity_minutes` | 46 | 1.816,52 | +1.155,08 | 1.501,52 | -466,30 | 1,33 |
| Solo tolerancia 12→24 | `strategy.retest_tolerance_ticks` | 38 | 1.469,68 | +808,24 | 1.781,62 | -186,20 | 1,31 |
| **Manual 10/300/210/24** | `las cuatro` | 72 | 2.022,94 | +1.361,50 | 2.891,66 | +923,84 | 1,22 |

## Tabla 2 — coste 2×

| Variante | Clave | Ops | Neto | Δ neto vs orig. | DD | Δ DD vs orig. | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| **Original 5/200/150/12** | `—` | 38 | 347,38 | — | 2.064,14 | — | 1,07 |
| Solo contratos 5→10 | `risk.max_contracts` | 38 | 153,24 | -194,14 | 2.448,40 | +384,26 | 1,02 |
| Solo SL 200→300 | `risk.max_sl_ticks` | 60 | -921,46 | -1.268,84 | 2.649,04 | +584,90 | 0,89 |
| Solo validez 150→210 | `strategy.setup_validity_minutes` | 46 | 1.430,54 | +1.083,16 | 1.609,04 | -455,10 | 1,25 |
| Solo tolerancia 12→24 | `strategy.retest_tolerance_ticks` | 38 | 1.156,36 | +808,98 | 1.866,74 | -197,40 | 1,23 |
| **Manual 10/300/210/24** | `las cuatro` | 72 | 1.436,88 | +1.089,50 | 3.023,82 | +959,68 | 1,15 |

## Tabla 3 — suma de efectos individuales vs manual

| Régimen | Δ manual real | Suma de los 4 efectos | Interacción/residual |
|---|---:|---:|---:|
| 1× neto | +1.361,50 | +665,58 | +695,92 |
| 1× DD | +923,84 | +278,58 | +645,26 |
| 2× neto | +1.089,50 | +429,16 | +660,34 |
| 2× DD | +959,68 | +316,66 | +643,02 |

## Lectura

- **1×:** el mayor efecto individual de neto es `strategy.setup_validity_minutes` (+1.155,08 USD); el mayor empeoramiento de DD es `sl_300`.
- **2×:** el mayor efecto individual de neto es `strategy.setup_validity_minutes` (+1.083,16 USD); el mayor empeoramiento de DD es `sl_300`.
- **No es una descomposición aditiva:** la suma de los cuatro efectos individuales no coincide con el total manual; la diferencia es interacción/no linealidad, no un cuarto brazo.
- **No es evidencia forward ni una autorización de cambio:** todo es W1–W6 in-sample, sin H1 y sin bootstrap nuevo.

## Reproducir

```bash
python reports/backtest/run_four_key_ablation.py --check
python reports/backtest/run_four_key_ablation.py --run --mult 1 --workers 4
python reports/backtest/run_four_key_ablation.py --run --mult 2 --workers 4
python reports/backtest/run_four_key_ablation.py --analyze
```
