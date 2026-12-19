# Fase 0 — retr30 L/R

**Estado:** `phase0_prepared_not_executed` · **can_execute:** `false`  
**Lock:** `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json`  
**Base congelada:** `logs/live_manual_profile_1b981d247b6c.json`  
**Snapshot:** `reports/fase0_retr30_20261130/FASE0_RETR30_SNAPSHOT.json`

## 0. Respuesta corta

L y R están materializados como perfiles inmutables de fase 0. La única diferencia es `strategy.or_retracement_pct`: L `0,382`, R `0,30`. Ambos son `paper`, `live_enabled=false` y `execution.fill_model=next_open`. Hay tests de fill al open de la vela siguiente, contabilidad de no-fills y snapshot de código/config. **No se creó ventana, captura, feed, DB ni se ejecutó forward, replay, backtest o paper; el 8765 no se consultó ni se modificó.**

## 1. Perfiles

| Brazo | Papel | `or_retracement_pct` | Cap | Fill | Perfil |
|---|---|---:|---:|---|---|
| **L** | control_manual | 0.382 | 8 | `next_open` | `profiles/L/config.json` |
| **R** | candidate_retr30 | 0.300 | 8 | `next_open` | `profiles/R/config.json` |

## 2. Diferencia exacta

```json
[
  {
    "path": "strategy.or_retracement_pct",
    "left": 0.382,
    "right": 0.3
  }
]
```

No hay ninguna otra diferencia de feed, coste, riesgo, señal o sizing. Los perfiles son payloads de fase 0; no son lanzables por `run.py`.

## 3. Tests

Archivo: `tests/test_forward_retr30_fase0.py`

| Área | Qué fija |
|---|---|
| Perfiles | L/R, diff de una clave, paper/live=false, feed reservado. |
| `next_open` | El fill usa `bar.open` de la vela siguiente, no el precio de señal. |
| No-fills | IDs, fill rate, 0 imputados, 0 conversiones y reconciliación completa. |
| Snapshot | Hash de código, perfiles, configs y guardas de no ejecución. |

```bash
PYTHONIOENCODING=utf-8 python -m pytest tests/test_forward_retr30_fase0.py -q
```

## 4. Snapshot

El snapshot es **estático** (`static_code_config_snapshot`), no un T0 de captura. Liga el árbol `server/` + `tests/`, el preparador, los perfiles y sus hashes canónicos. La muestra planificada empieza el `2029-12-17`; el warm-up `2029-12-03..2029-12-14` no se incluye.

| Brazo | `config_file_sha256` | `config_sha256` |
|---|---|---|
| L | `64d6466f7793f351…` | `7d98aab329937ddb…` |
| R | `cc7d6e8e178f9500…` | `5bcddfb352ca674d…` |

## 5. Límites y pendientes

- El snapshot es estático de código/config, no un T0 de captura.
- next_open es una modelización, no un fill real de bróker.
- Los tests son sintéticos y no miden rentabilidad.
- La fase 0 no autoriza promoción: can_execute sigue en false.

- Crear la captura forward post-742 que empiece en 2029-12-17.
- Verificar el preflight 2x y congelar el lock one-shot de ejecución.
- Ejecutar el forward solo tras una autorización explícita separada.

## 6. Verificación

- `verification_retr30_fase0.json`: perfiles, hashes, diff y guardas.
- `tests_retr30_fase0.log`: salida literal de la suite L/R.
- `SHA256SUMS`: integridad de los artefactos de fase 0.
