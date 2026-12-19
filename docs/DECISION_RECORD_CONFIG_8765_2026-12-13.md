# Registro de decisión — cambio de configuración del 8765 (2026-12-13)

> **Estado actual (2026-12-13): SUSTITUIDO.** La config viva ya no es este `f520`; la prueba limpia posterior está en `DR-8765-2026-12-13-03` (`38,2 %`, SMT con recuperación y TP 2R). Este documento se conserva como registro histórico de los 10 cambios y de la restauración del `f520`. La reversión intermedia al 9bf4 queda en `DR-8765-2026-12-13-02`.

| Campo | Valor |
|---|---|
| **ID** | `DR-8765-2026-12-13-01` |
| **Fecha** | 2026-12-13 |
| **Estado** | **ACEPTADO — restaurado el 2026-12-13; config viva en `paper`, sin live** |
| **Autorización** | Instrucción del usuario del 2026-12-13 y fichero `configuraci_n_recomendada_yedbot.md` |
| **Sustituye a** | El **estado de config** de `CIERRE_LINEA_8765_20261209.md`, `MEMO_ORB_LINE_20261209.md` y `DR-8765-2026-12-05-01`. No sustituye el veredicto histórico de retirada de la config anterior |
| **Config anterior** | `profiles/live_8765/config.json`, SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| **Respaldo anterior** | `logs/live_manual_profile_1b981d247b6c.json`, mismo SHA-256 `1b981d24…f81c` |
| **Config nueva** | `profiles/live_8765/config.json`, SHA-256 `f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421` |
| **Config antes de restaurar** | `profiles/live_8765/config.json`, SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`; copia en `logs/live_8765_9bf4_pre_f520_20261213.json` (+ `.sha256`) |
| **Modo** | `paper`; `live_enabled=false`; broker `none`; motor **running**; PID **6860** en `127.0.0.1:8765` |
| **Alcance** | Cambio físico original desde la dashboard. La restauración posterior, el reinicio del proceso y el panel bruto/neto están en §6. Sin órdenes, sin forward, sin backtest nuevo, sin commit ni push |

## 1. Cambios aplicados (10)

| # | Parámetro | Antes | Después | Nota |
|---:|---|---:|---:|---|
| 1 | `strategy.entry_reference` | `or_retracement` 38,2 % | `or_mid` (50 % del OR) | La dashboard representa el 50 % con la opción «50 % del Opening Range». `or_retracement_pct` queda en 0,382 pero es inerte; la entrada efectiva es 50 %. |
| 2 | `strategy.tp_rr` | 2,0 | **3,0** | Take Profit a 3R. |
| 3 | `smt.require_recovery` | `true` | **`false`** | Etiqueta «Exigir recuperación del nivel barrido». `strategy.require_recovery_close` sigue en `true`; no se tocó. |
| 4 | `risk.risk_per_trade_pct` | 1,0 % | **2,0 %** | El doble de riesgo por operación. |
| 5 | `risk.max_daily_loss_pct` | 3,0 % | **6,0 %** | El doble de pérdida diaria máxima. |
| 6 | `risk.max_trades_per_day` | 3 | **5** | Más operaciones permitidas. |
| 7 | `risk.max_contracts` | 8 | **15** | Más exposición máxima. |
| 8 | `risk.max_sl_ticks` | 300 | **350** | Stops más amplios. |
| 9 | `risk.trade_window_end` | 15:30 | **15:45** | 15 minutos más de ventana. |
| 10 | `risk.session_close_time` | 15:55 | **16:05** | Cierre forzado 10 minutos más tarde. |

**Sin cambios:** `entry_trigger=touch`, `retest_tolerance_ticks=24`, `setup_validity_minutes=210`, `strategy.require_recovery_close=true`, `fill_model=signal_price`, `max_daily_profit_pct=0`, `cooldown_minutes=5`, `no_trade_after_consecutive_losses=0`, feed y modo.

## 2. Verificación

- El guardado se hizo desde la dashboard; apareció «Configuración guardada» y la página quedó en «SIN CAMBIOS».
- `GET /api/config` coincide con el archivo: `entry_reference=or_mid`, `or_retracement_pct=0.382`, `tp_rr=3.0`, `smt.require_recovery=false`, `strategy.require_recovery_close=true`, `risk=2.0/6.0/5/15/350`, `trade_window_end=15:45`, `session_close_time=16:05`, `mode=paper`, `live_enabled=false`, `broker=none`, `fill_model=signal_price`.
- El proceso no se reinició: PID **16016**, `127.0.0.1:8765` LISTENING; motor detenido.
- No se ejecutó backtest, forward, paper nuevo ni orden alguna. No hay commit ni push.
- **Histórico:** `verify_orb_line_20261209.py` (105/105) y `VERIFICACION_ORB_LINE_20261209.txt` siguen anclados al hash `1b981…` y a la config anterior; no describen la config nueva. `CIERRE_LINEA_8765_20261209.md` y `MEMO_ORB_LINE_20261209.md` también son históricos en su estado de config. La tarjeta de validación y `/api/stats` siguen mostrando la foto antigua (`signal_price`, 72 ops, +4.883,88): **no son el resultado de la config nueva**.

## 3. Riesgo

- La config nueva es **materialmente más agresiva**: 2 % por operación, 6 % de pérdida diaria, 5 operaciones/día, 15 contratos y stop máximo de 350 ticks. El tope del 6 % puede alcanzarse con tres pérdidas completas del 2 %; un gap puede superarlo antes de que el motor reaccione.
- `smt.require_recovery=false` elimina un filtro de la divergencia SMT; puede añadir señales.
- `fill_model=signal_price` no se tocó: el P&L del dashboard sigue sin ser ejecutable. El libro auditado **−806,24** y la retirada del 2026-12-09 corresponden a la **config anterior**, no a esta.
- No hay medición de la config nueva. No se debe presentar el +4.883,88 del dashboard como su resultado.
- Sigue en `paper`, sin live y con el motor detenido. No se envía dinero real.

## 4. Reversión

- El botón «Restaurar» de la dashboard **no** devuelve la config anterior: restaura `data/config.json` (SHA-256 `9bf4f9c7…479f`; 10/200/TP3/`or_mid`/`close`/`next_open`).
- La config anterior exacta está respaldada en `logs/live_manual_profile_1b981d247b6c.json` (SHA-256 `1b981d24…f81c`). Restaurarla exigiría copiar ese archivo o volver a introducir sus valores; no se hizo.
- Valores anteriores clave: 8 contratos, 300 ticks de stop, validez 210, retesteo 24, TP 2, `or_retracement` 38,2 %, `touch`, SMT con recuperación, `signal_price`.

## 5. Firma

Cambio solicitado por el usuario y ejecutado por la dashboard. La config anterior y su veredicto quedan como evidencia histórica; esta config es una prueba nueva, no validada. Sin commit ni push.

## 6. Restauración f520, panel bruto/neto y reconciliación (2026-12-13)

### 6.1 Config viva

- **Antes:** 9bf4 (`9bf4f9c7…479f`), respaldado en `logs/live_8765_9bf4_pre_f520_20261213.json` con su `.sha256`.
- **Después:** f520 (`f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421`), 2.385 bytes. Lo sirven el archivo, `GET /api/config` y `snapshot.config_sha256`.
- Valores: `or_mid`/`touch`, TP 3,0, SMT sin recuperación, riesgo 2 %/6 %/5 ops, 15 contratos, stop 350 ticks, ventana 15:45, cierre 16:05, `signal_price`, comisión 0,62.
- `paper`; `live_enabled=false`; broker `none`; motor **running** (PID 6860). Sin live, sin H1, sin commit.

### 6.2 Histórico y panel

El reinicio de estadísticas de las 21:56 archivó las 44 operaciones en `backups/reset_20261212_215642/yedbot.db` y dejó la base viva a cero. Para que el panel muestre la serie que pidió el usuario, se restauró ese archivo; la base posterior al reinicio quedó copiada en `logs/live_8765_db_before_f520_restore_20261213.db`. No se tocó ningún parámetro.

Serie completa (44 ops: 39 f520 + 5 9bf4), calculada en `snapshot.historical_series`:

| Serie | Ops | Neto USD | PF | Aciertos |
|---|---:|---:|---:|---:|
| Bruto (precio de señal) | 44 | +9.787,02 | 1,77 | 40,9 % |
| Neto (next open + costes) | 44 | +8.754,20 | 1,66 | 40,9 % |
| Neto 2× (next open + costes) | 44 | +8.369,20 | 1,62 | 40,9 % |

Desglose sobre las 44: bruto +9.787,02; comisión −723,80; deslizamiento 1 tick/lado −385,00; diferencia de precio de entrada +75,98; neto +8.754,20. Con deslizamiento doble: −770,00 → +8.369,20. La diferencia de entrada es −5,52 en las 39 f520 (el open siguiente quedó 5,52 USD peor que el precio armado en conjunto) y +81,50 en las 5 del 9bf4 (el open siguiente fue mejor); el total de las 44 es +75,98.

Solo las 39 f520: bruto +10.557,52; comisión −671,16; deslizamiento −357,00; entrada −5,52; neto +9.523,84; 2× +9.166,84. El panel registrado a 0,62 y 1 tick daba +9.752,32.

### 6.3 Reconciliación con PF 0,95

- El panel es la muestra **2025**: 39 operaciones f520 del 13-01 al 09-09, a precio de señal, con 0,62 y 1 tick. La medición sellada es **2023-2024**: 176 operaciones en 484 sesiones, `next_open`, 0,94 y 1 tick, PF 0,95 y neto −2.169,18 USD; con deslizamiento doble, PF 0,93 y −3.441,18 USD.
- No es la misma muestra: 2025 no entra en 2023-2024 y el panel no es un subconjunto de la medición. Por eso el PF no tiene por qué coincidir.
- Costes aplicados a la serie del panel: comisión −671,16; deslizamiento −357,00 (1×) o −714,00 (2×); diferencia de entrada −5,52: el precio armado es el cierre de la vela del toque (`meta.signal_entry`) y el open siguiente quedó 5,52 USD peor en el conjunto; el fill registrado es ese precio más un tick. Resultado: +9.523,84 (1×) y +9.166,84 (2×). Sigue en beneficio.
- No se usa `orb_mid` como precio de señal: con `entry_trigger=touch` y tolerancia de 24 ticks, el toque puede separarse del mid. Sustituir el precio armado por el mid habría añadido +5.799,50 artificiales a las 39 f520; la referencia del OR no es el fill de la señal.
- Conclusión: el PF 0,95 describe el mismo sistema con el coste sellado en 2023-2024, un régimen y un tamaño de muestra distintos; no contradice el profit del panel de 2025. No se cambió ningún parámetro para que cuadrara.

### 6.4 Panel y comprobador

- `Dashboard.tsx` muestra la tabla «Bruto y neto (histórico)» junto a «Rendimiento histórico», con las etiquetas «Bruto (precio de señal)», «Neto (next open + costes)» y «Neto 2× (next open + costes)», operaciones, neto, PF y aciertos, más el desglose de comisión, deslizamiento y delta de entrada.
- `comprobar_8765.py` fija el hash f520. Sale 0: proceso vivo, `paper`, `live_enabled=false`, motor running, hash f520, 44 operaciones históricas y 0 con SHA f520 (las 39 f520 son anteriores al sellado del hash en el `meta`).
- El fichero f520 no contiene `risk.size_at_fill` ni `feed.forward_window`; el modelo actual los añade al guardar desde la dashboard. Un guardado desde la UI cambiaría el hash. No se guardó desde la UI: se copió el fichero exacto y se reinició el proceso para que lo cargara.
