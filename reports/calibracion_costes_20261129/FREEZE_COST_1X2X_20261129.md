# Congelamiento COST-1X2X-20261129

**Estado:** `frozen` · **Fecha:** 2026-11-29 · **Lock:** `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json`  
**SHA-256 del lock:** `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f`  
**Sidecar:** `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.sha256`

## Modelo

- `COST-1X2X-20261129` v1.2.0 · `freeze_ready=true`.
- Fees actuales: **0,62/lado en 1×** y **1,24/lado en 2×**.
- MOC: **1 tick en 1×** y **2 ticks en 2×**; legacy 0 solo para reproducir el ledger.
- Qty: **`qty_2x = qty_1x` por señal**.
- Fill primario: **`next_open`**; `signal_price` prohibido como fill.
- Validación de fills: **diseñada, no ejecutada**.

## Muestra congelada

- 72 señales publicadas.
- **63 ejecutables** (`fillable_at_fill_bar` 49 + `fillable_later` 14).
- **9 no-fills** (`never_fillable_before_exit`).
- 9 IDs exactos en `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json#sample.no_fill_ids`.
- Excepción histórica T: `2025-09-03-long-1756909800`, qty 2→1, efecto qty −114,00; no se normaliza en los totales.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| `reports/calibracion_costes_20261129/auditoria_costes_slippage_20261129.json` | `f355ad018f5683836645ec857200b739f2f6661bb06555b8c7e8fd85f9c5a12f` |
| `reports/calibracion_costes_20261129/VALIDACION_FILLS_BROKER_PAPER_20261129.md` | `18f6e7bf0f0f518d18bcfe7e4d2d50bf98e2d24a6774e9c6e1e9a62b9fc3ee87` |
| `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f` |

## Integridad

- No se consultó el 8765 por HTTP.
- No se abrió su DB ni se escribió config.
- No se ejecutó la validación de fills.
- No se enviaron órdenes a bróker/paper.
- No se ejecutó forward/replay/backtest/paper.
- No se leyó H1 ni la ventana 742.
- No hay commit.

## Verificación

Ejecutar `python reports/calibracion_costes_20261129/verify_costes_slippage_20261129.py`. Debe comprobar el lock, el sidecar, el hash canónico del modelo, el hash del audit y el hash del diseño de validación.
