# Bloqueos de señales 8765 — max trades, pérdida diaria, cooldown y cierre

**Run:** `ANALISIS-BLOQUEOS-8765-20261202` · **Fecha:** 2026-12-02 · **Schema:** `blocked-signals-8765-20261202-v1`

**Naturaleza:** solo lectura. Se usó `profiles/live_8765/config.json` como config efectiva, la DB paper en `mode=ro` y `data/bars.csv`. No se escribió config/DB, no se ejecutó el motor vivo, no se enviaron órdenes y no se tocó el PID 16016. El replay analítico corre en memoria y no sustituye al motor.

## Veredicto

| Guarda | Señales bloqueadas | P&L contrafactual `signal_price` | P&L contrafactual `next_open` |
|---|---:|---:|---:|
| `max_trades_per_day=3` | **0** | **0,00** | **0,00** |
| Pérdida diaria 3 % (`-750 USD`) | **0** | **0,00** | **0,00** |
| Cooldown 5 min | **0** | **0,00** | **0,00** |
| Ventana de entrada 15:30–15:54 | **2** | **−84,44** | **−82,44** |
| Posterior a `session_close_time=15:55` | **1** | **+33,80** | **+46,30** |
| **Total** | **3** | **−50,64** | **−36,14** |

Las 3 bloqueadas son entradas tardías: **2 entre 15:30 y 15:54** y **1 a las 15:57**. Si se cuenta solo la señal con hora >= 15:55, es **1** (15:57); la de 15:54 es anterior al cierre pero ya está fuera de la ventana de entrada de 15:30.

El P&L contrafactual negativo significa que **permitirlas habría perdido dinero** en esta muestra; bloquearlas evitó **+50,64 USD** en el modelo vivo `signal_price` y **+36,14 USD** en `next_open`. Con n=3 no es evidencia de edge; es una descripción del histórico.

## Por qué max trades, pérdida diaria y cooldown son cero

La DB paper tiene **72 trades cerrados en 72 sesiones**, con **máximo 1 trade por día**. No hay ningún día con 2 o más trades.

- `max_trades_per_day=3`: nunca se alcanza; el máximo real es 1.
- Pérdida diaria `3 %` = **750 USD** sobre 25.000: el peor día realizado es **−304,44 USD** y la peor operación individual **−304,44 USD**. Ningún día llega a −750.
- Cooldown 5 min: requiere una segunda señal después de una salida; no hay días con dos trades ni una segunda señal dentro de esos 5 min.
- La única guarda que actúa es la ventana/cierre: el replay normal ni siquiera evalúa señales después de 15:30; el barrido las fuerza con `trade_window_open=True` para poder contarlas.

## Detalle de las 3 señales bloqueadas

| Fecha | Señal | Hora ET | Dirección | Qty | Entrada | Stop | Target | `signal_price` | `next_open` | Salida |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2025-06-04 | `2025-06-04-long-1749060900` | 15:51 | long | 2 | 23.043,75 | 22.982,00 | 23.167,25 | **−23,48** | **+4,52** | `session_close` |
| 2025-07-28 | `2025-07-28-short-1753724700` | 15:54 | short | 4 | 24.815,25 | 24.844,25 | 24.757,25 | **−60,96** | **−86,96** | `session_close` |
| 2025-10-06 | `2025-10-06-long-1759772700` | 15:57 | long | 5 | 26.264,00 | 26.239,75 | 26.312,50 | **+33,80** | **+46,30** | `session_close` |
| **Total** | | | | | | | | **−50,64** | **−36,14** | |

Cada fila se simuló como **trade aislado** con la config actual: sizing por equity en la señal, stop/target de la señal, slippage de 1 tick, comisión 0,62 USD por contrato y lado, y cierre a las 15:55. Las tres fechas tenían **0 trades baseline**, así que no desplazan ninguna operación existente; aun así la suma es marginal, no una cartera encadenada.

Si se suman directamente al baseline:

| Modelo | Baseline 72 trades | Bloqueadas | Total hipotético |
|---|---:|---:|---:|
| `signal_price` (DB paper) | 4.883,88 | −50,64 | **4.833,24** |
| `next_open` (ledger ejecutable) | 1.481,62 | −36,14 | **1.445,48** |

## Cierre de sesión: no confundir bloqueos con salidas

`session_close_time=15:55` no es una guarda de entrada: cierra posiciones ya abiertas. En el baseline hay **10 trades cerrados por `session_close`**, con **+1.452,18 USD** realizados (8 ganadores, 2 perdedores; peor −80,74; mejor +355,52). Esos 10 **no** son señales bloqueadas y no entran en el P&L contrafactual anterior.

La guarda de entrada es `trade_window_end=15:30`; después de esa hora el motor no arma entradas nuevas. Las 3 señales del barrido caen después de ese corte.

## No mutación

| Control | Valor |
|---|---|
| Config | `profiles/live_8765/config.json`, SHA-256 `1b981d24…d945f81c` |
| DB | `profiles/live_8765/yedbot.db`, SHA-256 `4b56cb4e…dedab07a` |
| Datos | `data/bars.csv`, SHA-256 `1cc455e9…af8a` |
| Proceso | PID **16016**, listener `127.0.0.1:8765`, `python`, arranque `2026-11-25T17:16:56.8276027-06:00` |
| Órdenes / motor | **0**; no se ejecutó el motor vivo ni se escribió la DB |

## Reproducción

```bash
cd C:/Users/<user>/Freebuff/projects/YEDBot
PYTHONDONTWRITEBYTECODE=1 python reports/analisis_bloqueos_8765_20261202/scan_blocked_signals_20261202.py
PYTHONDONTWRITEBYTECODE=1 python reports/analisis_bloqueos_8765_20261202/verify_blocked_signals_20261202.py
sha256sum -c reports/analisis_bloqueos_8765_20261202/SHA256SUMS
```

El barrido tarda unos minutos porque evalúa la estrategia sobre las 362 sesiones. El JSON completo, con las 3 filas y los flags, está en `blocked_signals_20261202.json`.
