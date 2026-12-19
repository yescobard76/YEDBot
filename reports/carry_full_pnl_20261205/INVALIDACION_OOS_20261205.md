# Invalidación del primer OOS — colisión de caché spot/perp

**Fecha:** 2026-12-05T18:10Z
**Estado:** el primer OOS (18:04Z) queda **INVALIDADO**. No se usa como resultado.

## Qué pasó

El constructor cacheaba las descargas por **nombre de archivo**. Los ZIPs mensuales
de spot y de perp comparten nombre (`BTCUSDT-8h-YYYY-MM.zip`). Al construir la pata
perp, `fetch` encontró el archivo spot ya cacheado y lo reutilizó: la serie perp de
2022-01..2026-10 era, en realidad, la serie spot.

## Evidencia

- **5.295 de 5.385** marcas con `open` idéntico entre `SERIE_SPOT` y `SERIE_PERP`
  (98,3 %); las 90 restantes son 2026-11, el único mes en que spot se armó con
  diarios (nombres distintos, sin colisión).
- ZIP crudo 2022-01: spot abre en **46.216,93**; perp abre en **46.210,57**.
- Consecuencia en el OOS: `basis_t = 0` exacto, `delta_drift = 0` y
  `spot_pnl = -perp_pnl` en todas las marcas. La liquidación del 2024-12-16 y el
  neto de 6.469,93 USD son artefactos de esa duplicación, no resultados.

## Acción

1. `fetch` pasa a cachear por **mercado + nombre** (`spot_…`, `perp_…`).
2. Guardia nueva: el build aborta si más del 50 % de los `open` spot/perp coinciden.
3. Se reconstruyen series, procedencia y manifiesto; se re-ejecutan v1 y v2.
4. Se archiva el freeze inválido y se genera uno nuevo.
5. Se ejecuta la **primera pasada OOS válida** sobre datos reales de ambas patas.

Los artefactos del intento inválido quedan en `invalidado_20261205/` como rastro de
auditoría. El pre-registro, sus reglas, costes, ventana y gates no cambian.

## Secuencia (18:04–18:08Z)

| Paso | Resultado |
|---|---|
| Build #1 + gate v1 | PASS; la colisión aún no se ve |
| Gate v2, primera versión | FAIL D7: «spot 2026-11: 30 archivos de origen (se exige uno)» |
| Corrección D7 | un **modo** por mes (mensual o diario), no un archivo; 2026-11 spot usa 30 diarios reales |
| Gate v2 corregido | PASS sobre build #1; freeze #1 `11bc9a85…` a las 18:04:20Z |
| OOS intento 1 | abortado por A4 (`applicable` dentro de `all()`); sin resultado |
| OOS intento 2 | 18:04:45Z: liquidación 2024-12-16, neto 6.469,93, basis 0 exacto → **inválido** |
| Detección | 5.295/5.385 opens idénticos; ZIP 2022-01 46.216,93 vs 46.210,57; solo 2026-11 difiere |
| Rebuild | 5.384/5.385 opens distintos; gates v1/v2 PASS; freeze #2 `c0b29ddf…` 18:08:07Z |
| OOS válido | 18:08:12Z, una sola pasada, 3.241 marcas, NO-GO |

El fallo D7 fue de interpretación del gate (un archivo vs un modo de fuente), no de
datos: los 30 diarios de 2026-11 son reales y completos. El fallo A4 fue del runner
(el flag `applicable` entraba en el `all()`); corregido, no cambió ninguna regla.
Ninguno de los dos cambios se hizo después de ver el resultado válido.
