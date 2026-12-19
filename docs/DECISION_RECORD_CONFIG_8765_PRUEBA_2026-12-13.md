# Registro de decisión — prueba limpia de configuración del 8765 (2026-12-13)

| Campo | Valor |
|---|---|
| **ID** | `DR-8765-2026-12-13-03` |
| **Fecha** | 2026-12-13 |
| **Estado** | **APLICADO — prueba limpia en curso**. `paper`, `live_enabled=false`, motor `running`. No es un resultado ni una promoción |
| **Sustituye a** | El estado de config de `DR-8765-2026-12-13-01` (`f520`). El registro histórico del `f520` no se reescribe |
| **Pre-registro** | `var/prueba_config_2023_2026/PREREGISTRO_CONFIG_20261213.md`, SHA-256 `3b8017680a04e99272eddeab7524bd3fd94020cb979ce19bd23e532c686de713` |
| **Config anterior** | `f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421` |
| **Respaldo de config** | `backups/config_prueba_2023_20261213/config_f520.json`, mismo SHA |
| **Respaldo de DB previa** | `backups/config_prueba_2023_20261213/yedbot_pre_reset.db`, SHA-256 `ea1920751c053886e3d663254fa02a7ea869fbef6a20a96c694c3464b325706a` |
| **Config nueva** | `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514` |
| **Archivo del primer reinicio** | `backups/reset_20261213_083057/yedbot.db`, SHA-256 `34f2084dbe5d209308808f1e80fd2c2c500c31d18000d974ceb790d14f99b57a` (83 operaciones) |
| **Archivo del reinicio final** | `backups/reset_20261213_084505/yedbot.db`, SHA-256 `1a25e83dfc58c80814b1899e54aebc656c094f64edda3e5bcc0b395b8222378e` (5 operaciones preliminares) |
| **Proceso** | PID anterior `19352`; PID nuevo `6900` en `127.0.0.1:8765` |

## 1. Cambios de estrategia aplicados (solo en el perfil vivo)

| # | Parámetro | Antes | Después | Efecto |
|---:|---|---:|---:|---|
| 1 | `strategy.entry_reference` | `or_mid` (50 %) | `or_retracement` (38,2 %) | La entrada espera un retroceso más superficial; el 38,2 % deja de ser inerte |
| 2 | `strategy.or_retracement_pct` | 0,382 (inerte) | 0,382 (activo) | Queda activo con la nueva referencia |
| 3 | `smt.require_recovery` | `false` | `true` | La divergencia SMT exige recuperar el nivel barrido |
| 4 | `strategy.tp_rr` | 3,0 | 2,0 | Take Profit a 2R |

**Sin cambio deliberado:** `strategy.require_recovery_close` ya era `true` y sigue en `true`; `entry_trigger` sigue en `touch`. El motor ya esperaba una vela de recuperación tras el retesteo antes de generar la señal. Se mantiene el gatillo de precio para no añadir una quinta variable de estrategia. También se mantienen `retest_tolerance_ticks=24`, `setup_validity_minutes=210`, `sl_buffer_ticks=4`, el riesgo 2 %/6 %/5 operaciones, 15 contratos, stop máximo 350 ticks, ventana 15:45, `fill_model=signal_price`, comisión 0,62/lado y slippage 1 tick.

### 1.1 Corrección operativa post-sello: cierre de sesión 16:05 → 15:55

La primera pasada con `session_close_time=16:05` dejó una posición abierta hasta el día siguiente: la operación `0bcf1d6f8c56` entró el 2023-01-17 a las 12:32 y salió el 2023-01-18 a las 09:00 por `session_close`. El CSV RTH termina a las 15:59, así que no existe ninguna vela a las 16:05 y el motor no podía cerrar en la misma sesión. Es un defecto operativo del `f520`, no una pieza de la estrategia.

Se corrigió `risk.session_close_time` a **15:55** (el valor por defecto y el que usó la medición sellada 2023-2024). Las 5 operaciones preliminares se archivaron en `backups/reset_20261213_084505/yedbot.db` y **no forman parte de la muestra limpia**. La prueba se reinició desde 2023-01-10 con 0 operaciones. Los 4 cambios de estrategia no se tocaron.

### 1.2 Addendum post-sello de alcance

El pre-registro declaró alcance solo `profiles/live_8765/` y sus artefactos. Para cargar el CSV combinado desde 2023 se añadió un cierre extraordinario en `server/market/sessions.py` y su prueba en `tests/test_sessions.py`:

- **2025-01-09**: luto nacional; los futuros de índices de EE. UU. no tuvieron sesión RTH (CME `SER-9499R`). El CSV no contiene esa sesión y el calendario anterior la marcaba como día hábil ausente.
- No cambia la estrategia, el riesgo ni los datos; solo evita que el validador invente una sesión que el mercado no tuvo.

Este addendum y la corrección 1.1 se registran después del sello y antes de la muestra limpia. El pre-registro no se reescribe.

## 2. Feed y datos

- `feed.csv_path`: `data/real/bars_mnq_nq_es_1m_2023_2026.csv`.
- `feed.series_mode`: `adjusted`; `feed.exclude_roll_sessions=true`; `feed.start_date=2023-01-10`; `feed.loop_sessions=false`.
- Combinado: SHA-256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`, 1.092.105 filas, 856 sesiones utilizables, 358.155 velas alineadas, 14 rolls excluidos. Rango 2023-01-10 09:00 ET → 2026-06-30 15:59 ET.
- Validación: `var/prueba_config_2023_2026/validation_2023_2026.json`, `ok=true`.
- Fuentes: 2023-2024 `8a3c1395…52aa0`; 2025-2026 `1cc455e9…af8a`. No se inventaron velas.

## 3. Reinicios y arranque

1. Primer reinicio (`reset_20261213_083057`): 83 operaciones, 967 eventos, 83 puntos de equidad y 2 claves de estado eliminadas; equidad inicial 25.000 USD. Backtests conservados.
2. Corrección 1.1 y segundo reinicio (`reset_20261213_084505`): 5 operaciones preliminares y 45 eventos eliminados; equidad inicial 25.000 USD.
3. Motor arrancado desde `2023-01-10` con `session_close_time=15:55`; `config_sha256` nuevo en cada operación.

`data/config.json` no se tocó: sigue en `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.

## 4. Verificación observada

- `python comprobar_8765.py`: **RESULTADO: OK** con el hash `7061d5fd…ac514`, `paper`, `live_enabled=false`, motor `running`, semántica `38.2/2R/SMT recovery/cierre 15:55/feed 2023` OK. La línea de señal se etiqueta como **hora del evento** y se muestra la sesión en curso.
- `python -m pytest tests/test_sessions.py tests/test_reset.py -q`: **20 passed**.
- Primera operación de la muestra limpia (2023-01-11 10:38 → 15:54 ET): LARGA 3 contratos, entrada 15.039,25, stop 14.980,50, TP 15.156,00, salida 15.155,75 por `take_profit`, **+695,28 USD, +1,98 R**. `meta.rr=2.0`, `entry_reference=or_retracement`, `or_retracement_pct=0.382`, `require_recovery_close=true` y `config_sha256` nuevo. MFE 1,99 R; MAE −0,60 R.
- **Cierre 15:55 verificado**: la operación `4542f659beb2` entró el 2023-01-17 a las 12:32 ET y salió el **2023-01-17 a las 15:56 ET** (primer bar posterior al cierre configurado de las 15:55) por `session_close`, **+179,04 USD (+0,46 R)**. No hubo overnight hold; el cierre ocurrió en la misma sesión que la entrada.
- Lector de cortes `python var/prueba_config_2023_2026/read_cuts.py`: reprecisa con `next_open` + 0,94 y escribe `cuts_partial.json`. Ensayo sobre las 5 operaciones preliminares (no es la muestra limpia): libro vivo **+862,40 USD, PF 2,23**; libro auditado **+359,80 USD, PF 1,48**, acierto 60 %, R medio 0,23, stop-loss 40 %. La diferencia muestra por qué el PF del dashboard no sirve como puerta.
- Corte parcial de la muestra limpia (3 operaciones al momento de escribir, no es un resultado): libro vivo **+589,84 USD, PF 3,07**; libro auditado **+517,08 USD, PF 2,63**, acierto 66,67 %, R medio 0,59, stop-loss 33,33 %. La muestra sigue en curso; la regla del pre-registro exige ≥ 60 operaciones por corte.

## 5. Límites

- Es un replay histórico en `paper`, no forward ni holdout. El holdout H1 (`2026-07-01 → 2026-10-30`) no está en el CSV.
- `fill_model=signal_price`: el P&L del dashboard no incluye el hueco de entrada. La puerta del pre-registro se calcula con `read_cuts.py` (`next_open` + 0,94), no con el PF del dashboard.
- El motor **no tiene break-even, trailing stop ni parciales**. Bajar el TP a 2R no elimina el giveback: en las 5 preliminares, una operación con MFE 1,04 R cerró en +0,58 R y otra con MFE 0,98 R cerró en −1,00 R. Si el usuario quiere proteger el flotante, hace falta una instrucción nueva y un cambio de motor; esta prueba no lo incluye.
- Una operación limpia no es evidencia de rentabilidad. La regla del pre-registro se lee al llegar a 2025-01-10 y a 2026-06-30, con ≥ 60 operaciones por corte.

## 6. Reversión

1. Copiar `backups/config_prueba_2023_20261213/config_f520.json` sobre `profiles/live_8765/config.json`.
2. Reiniciar el proceso con `YED_PROFILE_DIR=profiles/live_8765` y arrancar el motor.
3. Si se quiere recuperar el historial previo, restaurar `backups/reset_20261213_083057/yedbot.db` (83 operaciones) con el servidor detenido; no se hizo.
4. El CSV combinado y el cierre extraordinario del 2025-01-09 pueden quedarse: no alteran la config `f520` ni `data/config.json`.

No hay commit ni push.
