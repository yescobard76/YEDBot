# Pre-registro F01 — hurdle y carry-only (fijado antes de recalcular)

| Campo | Valor |
|---|---|
| **ID** | `CARRY-F01-HURDLE-20261206-01` |
| **Fecha** | 2026-12-06 |
| **Estado** | FIJADO antes de ejecutar el cálculo |
| **Hurdle primario** | **8,0 %/año** sobre capital comprometido (49.925 USD) |
| **Origen del listón** | T-bill 4,0 % + 300 pb operativos; ya escrito en `FU-CARRY-DN-2026-12-05-01` el 2026-12-05 |
| **Piso / stretch** | 6,0 % / 10,0 % (solo sensibilidad) |
| **Regla de dominancia** | si el neto no supera el 4,0 % libre de riesgo, destruye valor aunque no liquide |
| **Regla de decisión** | si el techo del carry-only < 8,0 % → **K1**: cerrar la rama 1× isolated por aritmética |

## Definiciones congeladas

- `carry_only = funding_bruto − costes`; excluye spot, perp y basis residual.
- `neto_económico = neto_reportado − déficit_no_cargado (325,988138)`.
- `años = (último_ms − primer_ms) / 86.400.000 / 365,25` = 2,95688.
- `techo %/año = carry_only / años / 49.925`.
- `capital requerido para h = carry_only / años / h`.
- `spread break-even = (carry_only/años − h × 49.925) / 25.000`.

## Gates de reproducción

Debe reproducir 6.224,826889 de funding bruto; 6.149,826889 de funding neto; 6.469,925958 de neto; 6.143,937820 de neto económico; 325,988138 de déficit; 2,95688 años; 8,32 pp de break-even. Si algo no reproduce, F01 se detiene.

## Prohibiciones

Sin datos nuevos, sin OOS, sin relectura confirmatoria, sin tocar el 8765, su config, DB, holdout, freezes o pre-registro firmado, sin commits.
