# Captura forward — `FAM033034-2026-12-07-A` (draft, NO EJECUTAR)

**Estado:** draft · **can_execute:** `false`  
**Ventana del harness:** `2026-12-01..2029-11-30`  
**Ventana planificada:** `2026-12-07..2029-11-30` · piloto 742 · confirmatorio 5.002

## 0. Aviso

Este documento es un plan, no una autorización. No se creó ventana, captura, feed, DB, motor, replay, backtest ni paper. Los comandos de abajo **no se han ejecutado** y no deben ejecutarse hasta resolver los bloqueos de P1 y de `FORWARD_END`.

## 1. Ventana y feed

| Campo | Valor |
|---|---|
| `window_id` | `FAM033034-2026-12-07-A` |
| `feed_path` | `data/forward/FAM033034-2026-12-07-A/capture/bars_forward.csv` |
| `start` | `2026-12-07` |
| `end` | `2029-11-30` |
| `pilot_sessions` | 742 |
| `confirmatory_sessions` | 5002 |
| `blocks_confirmatory` | [834, 834, 834, 834, 833, 833] |

## 2. Comandos previstos (no ejecutados)

```bash
# 1) Crear la ventana T0 con tres brazos.
python -m server.forward.init_window \
  --window-id FAM033034-2026-12-07-A \
  --kind forward \
  --arms retr33,retr34,retr30 \
  --base-config profiles/live_8765/config.json \
  --start-date 2026-12-07 \
  --sessions-target 742 \
  --preserve-risk \
  --arm-fill-model retr33=next_open,retr34=next_open,retr30=next_open \
  --arm-overrides '{"retr33":{"strategy":{"or_retracement_pct":0.33}},"retr34":{"strategy":{"or_retracement_pct":0.34}},"retr30":{"strategy":{"or_retracement_pct":0.30}}}'

# 2) Crear el esqueleto de captura (solo cabeceras).
python -m server.forward.capture init \
  --window-id FAM033034-2026-12-07-A \
  --start 2026-12-07 \
  --end 2029-11-30

# 3) Capturar una sesión (requiere DATABENTO_API_KEY; no ejecutado).
python -m server.forward.capture capture \
  --window-id FAM033034-2026-12-07-A \
  --date YYYY-MM-DD

# 4) Verificar la captura completa.
python -m server.forward.capture verify \
  --window-id FAM033034-2026-12-07-A
```

## 3. Bloqueos

- **`P1_WINDOW_OVERLAP`**: El piloto empieza el 2026-12-07, dentro de P1 (2026-12-01..2029-11-30, 742 sesiones evaluadas), que el v1.1 §2 declara no reutilizable. El lock P1 reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json reserva esa ventana y dice que solo un plan puede usarla.
- **`PILOT_DOES_NOT_FIT_FORWARD_WINDOW`**: El harness solo permite 2026-12-01..2029-11-30. P1 tiene 742 sesiones evaluadas desde el 2026-12-01; al empezar el 2026-12-07 quedan ~738, menos que las 742 del piloto. El piloto terminaría después de FORWARD_END y guard_window lo rechazaría.
- **`CONFIRMATORY_DOES_NOT_FIT_FORWARD_WINDOW`**: 5.002 sesiones desde el 2026-12-07 son ~19,85 años (~2046), muy por fuera de FORWARD_END=2029-11-30. El harness solo permite ~742 sesiones; init_capture/guard_window rechazan cualquier fecha posterior.

## 4. Integridad que exigirá la captura

- Cada sesión debe ser prospective: `captured_at` del mismo día ET y después del cierre.
- `bars_forward.csv` se reconstruye desde sesiones selladas; no se acepta backfill ni sintético.
- El manifiesto debe verificar `manifest_sha256`, hashes de streams, cabeceras y sesiones.
- El guard de holdout H1 y las ventanas W1–W6/2024/burn-in debe rechazar cualquier fecha prohibida.
- La captura no arranca el motor ni ejecuta backtests; el replay es una fase separada.
