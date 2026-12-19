# Reparación de los tres controles truncados de ventanas harness

**Fecha:** 2026-12-03
**Alcance:** `data/forward/HARNESS-20261123-183642-17980`, `HARNESS-20261123-184005-14756` y `HARNESS-20261123-185202-15100`, brazo `control`.
**Evidencia máquina:** `reports/reparacion_harness_controls_20261203/reparacion_harness_controls_20261203.json`.

## Resumen

Los tres `config.json` de control estaban truncados a **1 byte** (`{`), con SHA-256 `021fb596…`, y no parseaban como JSON. Se reconstruyeron **byte a byte** hasta coincidir con el `config_file_sha256` del snapshot T0 de cada ventana y se verificó también el `config_sha256` canónico. El resto de artefactos (snapshots, `window.json`, treatment, `HARNESS_EVIDENCE.json`, config del 8765 y los cuatro artefactos protegidos de la valoración) quedó intacto.

Resultado: los tres ficheros vuelven a ser JSON válido de 2.332 bytes, con el hash T0 exacto, y `scripts/forward_frozen_config_check.py` pasa **39/39 comprobaciones** (9 ventanas, 6 harness, 18 configs, 0 fallos, exit 0).

## Causa raíz

No fue corrupción accidental: el truncado formaba parte de la **prueba hostil** registrada en `HARNESS-20261123-183642-17980/HARNESS_EVIDENCE.json`. Esa evidencia documenta dos pasos deliberados sobre el control:

1. edición manual del config, detectada como hash distinto (`d59d4abd…` frente al T0 `f19e77c6…`);
2. corrupción a JSON inválido (`021fb596…`) para comprobar que el loader estricto rechaza el arranque (`rc=3`, `FORWARD_INTEGRITY_FAIL`) en vez de usar defaults.

El T0 legítimo nunca se perdió: sigue registrado en `snapshot.json` y en `window.json`. La evidencia de la prueba se conserva sin cambios; el informe deja constancia de que el fichero reparado ya no representa el estado corrupto que esa evidencia fotografió.

## Estado antes de la reparación

| Ventana | Bytes | SHA-256 actual | T0 esperado (`snapshot.json`) |
|---|---:|---|---|
| HARNESS-20261123-183642-17980 | 1 | `021fb596db81e6d02bf3d2586ee3981fe519f275c0ac9ca76bbcf2ebb4097d96` | `f19e77c6d8eccbe85cde0ccb766f6316c46f06947a0cf2b2d362d4cee3f269ef` |
| HARNESS-20261123-184005-14756 | 1 | `021fb596db81…` (mismo byte `{`) | `2603865fcd652e544dfd52e188a6e3be163af24c23e73ab294763f2772120055` |
| HARNESS-20261123-185202-15100 | 1 | `021fb596db81…` (mismo byte `{`) | `ac776446967ec85d7e05bc3fee3ea2f6b560c8e2594a4dca908cff80448abc63` |

Los tres controles comparten `config_sha256` canónico `5527b32cd54353c52968a47fb84471b7012846cefa06413349bcba7085e7e087`, el mismo que los controles intactos de `HARNESS-20261123-183629-15984` y `HARNESS-20261123-183825-6380`.

## Método de reconstrucción

Fuente: `HARNESS-20261123-183629-15984/arms/control/profile/config.json`, un control intacto cuyo hash de fichero **sí** coincide con su snapshot (`0e331a92…`) y cuyo `config_sha256` es el mismo `5527b32c…`.

Para cada ventana:

1. se copia el payload de la fuente;
2. se sustituye **solo** `feed.csv_path` por `data/forward/<window_id>/bars_forward.csv`;
3. se serializa igual que `server/forward/identity.py:init_arm`: `json.dumps(indent=2, ensure_ascii=False) + "\n"`;
4. se calcula el SHA-256 y **solo se escribe si coincide** con `snapshot.config_file_sha256`.

Por qué es una restauración y no una aproximación:

- los tres controles y la fuente comparten la misma identidad semántica (`config_sha256`);
- la única diferencia entre ventanas es la ruta del CSV, que es específica de cada ventana;
- el hash obtenido coincide exactamente con el T0 registrado, no solo "queda parecido";
- el `config_sha256` recalculado desde el fichero restaurado vuelve a coincidir con el del snapshot;
- reparsear y volver a serializar produce bytes idénticos (`roundtrip_identical`).

Nota: el `window.json` de estas ventanas apunta a `data/forward/<id>/capture/bars_forward.csv`, pero el T0 congelado usa `data/forward/<id>/bars_forward.csv` (código de creación anterior). Se restauró el valor que exige el hash T0, no el que sugiere el `window.json` actual.

## Resultado

| Ventana | Antes | Después | ¿Coincide con T0? |
|---|---:|---:|---|
| HARNESS-20261123-183642-17980 | 1 B `021fb596…` | 2.332 B `f19e77c6…` | Sí |
| HARNESS-20261123-184005-14756 | 1 B `021fb596…` | 2.332 B `2603865f…` | Sí |
| HARNESS-20261123-185202-15100 | 1 B `021fb596…` | 2.332 B `ac776446…` | Sí |

Los tres ficheros tienen `feed.forward_window` **ausente** (equivale a `false`), como corresponde a una ventana harness.

## Verificación

- **Checker read-only:** `python scripts/forward_frozen_config_check.py` → exit 0; 9 ventanas, 6 harness, 18 configs, 39 comprobaciones, 0 fallos.
- **Identidad T0:** `config_file_sha256` y `config_sha256` coinciden con `snapshot.json` en los tres casos.
- **Integridad restante:** `verify_snapshot(check_code=True)` sigue reportando únicamente drift de código (`code_sha256` esperado `6b17a2…`/`8fce85…`/`6e23d4…` frente al actual `8e9e2f…`; `code_files` 77/77/78 frente a 94). Es esperado: el código evolucionó desde el 23-11 y no se reescribe ningún T0. La reparación restaura la config, **no** revalida la ventana para ejecución.
- **Sin cambios colaterales:** hashes de treatment, `window.json`, snapshots y `HARNESS_EVIDENCE.json` idénticos antes y después.
- **8765 intacto:** `profiles/live_8765/config.json` sigue en `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; no se hizo ninguna petición HTTP ni se tocó su configuración.
- **Artefactos protegidos de la valoración:** sin cambios (`fc50512f…`, `ffe71f…`, `601584…`).

## Qué no se hizo

- No se modificaron `snapshot.json`, `window.json`, `HARNESS_EVIDENCE.json` ni los brazos treatment.
- No se actualizó el código ni se forzó la revalidación de las ventanas harness.
- No se hizo commit ni push; los tres ficheros aparecen como `M` en git, que es el cambio esperado.
- No se contactó con el 8765.
