**El papel tal cual registra 14.621,78 USD; con `next_open` y las mismas salidas queda en -637,72 USD: la evidencia positiva es un espejismo.**

# Re-puntuación del paper 8765 con `next_open` — MNQ

**Captura:** 2026-12-14T01:20:59.830140+00:00 · `profiles/live_8765/yedbot.db` · snapshot SQLite `82cab7fa309fc2e78be1a6842d69d712bcdf4214444709ec09fa86998a7c57ba` · **244 operaciones paper** del contrato `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Config viva:** `fill_model=signal_price` (línea 70), API `running` / `paper`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87` · 1 minuto, serie ajustada.  
**Naturaleza:** solo lectura; no se paró el 8765, no se escribió la DB/config y no se aplicó el parche.  

## 0. Respuesta

**244 operaciones comprobadas.** El papel registrado deja **14.621,78 USD** con PF USD **1,2190** y PF R **1,2078**. Con `next_open`, las mismas salidas, las mismas comisiones y el mismo 1R dejan **-637,72 USD**, PF USD **0,9912** y PF R **0,9820**. La diferencia es **15.259,50 USD** (**62,54 USD/op**).  

| Lectura | Ops | Neto USD | PF USD | Neto R | PF R | DD R |
|---|---:|---:|---:|---:|---:|---:|
| Papel registrado (`signal_price`) | 244 | 14.621,78 | 1,2190 | 28,2712 | 1,2078 | 10,9868 |
| Corregido (`next_open`, mismas salidas) | 244 | -637,72 | 0,9912 | -2,6561 | 0,9820 | 20,3848 |
| **Diferencia (papel − corregido)** | | **15.259,50** | | | | |

**1R = `risk_amount` original de cada operación** (media 489,73 USD). El equivalente lineal en R a **1R = 400 USD** (solo escala; no recalcula cantidad, comisiones ni riesgo) es: papel **11.308,48 USD**, corregido **-1.062,44 USD**; el PF R y el DD R no cambian al escalar.  

**Lectura:** el test vivo **no está en positivo de verdad**. El signo positivo depende del precio de entrada que ya había pasado cuando la señal se armó. Con la entrada ejecutable, el mismo libro pierde.  

## 1. Cómo se re-puntuó

Se tomó cada operación cerrada del paper. Se conservaron `qty`, `exit_ts`, `exit_price`, comisiones y `risk_amount`. Solo se cambió el precio de entrada:

```text
next_fill = round(open(entry_ts) ± 1 tick)
pnl_next = pnl + side × (entry_price − next_fill) × 2 × qty
R_next = pnl_next / risk_amount
```

`side = +1` en largo y `−1` en corto. El open es el de la barra `entry_ts`, la primera barra en que el motor puede llenar después de la señal. No se usa ninguna barra posterior para la entrada. Las salidas no se tocan; por eso es un reprecia de la entrada, no una segunda simulación.  

La comprobación de costes usa el `pnl` neto de la DB, que ya incluye comisiones. El riesgo medio de 1R es **489,73 USD**.  

## 2. Muestra y comprobaciones

| Comprobación | Resultado |
|---|---:|
| Operaciones del contrato 7061 | 244 |
| Barras encontradas para `entry_ts` | 244 |
| `entry_ts > trigger_ts` | 244/244 |
| Operaciones que cruzaron de día | 0 |
| Cruces que llenaron en la primera barra del día | 0 |
| Huecos de barras en la entrada | 0 |
| Sesiones | 856 |
| Sesiones con cierre anticipado | 8 |

Muestra:

| Señal | Lado | Qty | `entry_ts` | Papel | `next_open` | P&L papel | P&L next |
|---|---|---:|---:|---:|---:|---:|---:|
| `2023-01-11-long-1673450100` | long | 3 | 1673451480 | 15.039,25 | 15.028,25 | 695,28 | 761,28 |
| `2023-01-17-long-1673967600` | long | 4 | 1673976720 | 15.288,75 | 15.301,50 | 179,04 | 77,04 |
| `2023-01-19-short-1674143100` | short | 2 | 1674144720 | 15.067,75 | 15.060,00 | -284,48 | -315,48 |
| `2023-01-26-short-1674747900` | short | 4 | 1674752640 | 15.677,00 | 15.676,25 | -416,96 | -422,96 |

La entrada de papel fue mejor en **167**, peor en **73** e igual en **4**. Ventaja media: **19,76 ticks** (mediana 10,00).  

## 3. Qué significa para la evidencia forward

El papel registrado **14.621,78 USD** no es un resultado ejecutable. Es el resultado de comprar en el cierre del toque, antes del cierre de recuperación que arma la orden. Al usar el open de la barra de fill, el mismo libro cae a **-637,72 USD**. El PF USD pasa de **1,2190** a **0,9912**; el PF R pasa de **1,2078** a **0,9820**.  

No se puede usar el neto del 8765 como evidencia de que la estrategia gana. Sirve como evidencia de que el modelo de fill está mal. La decisión correcta es re-puntuar con `next_open` y, si se cambia la config, separar el historial por el nuevo SHA de config.  

## 4. Borde de sesión: qué pasa si no hay barra siguiente

**No hay crash por una barra ausente.** `ExecutionEngine.on_bar` solo intenta llenar cuando recibe una barra; si no hay barra, no hay fill. `bar.open` siempre existe en una barra válida y el motor no accede a una barra futura.  

**Pero hay un riesgo real de arrastre de día.** `TradingEngine._new_session` no limpia `execution.pending_entry` (`server/engine.py:338-367`). Si una señal queda armada y no hay más barras en la sesión, la primera barra del día siguiente cumple `bar.ts >= pending.ts` y `_fill_entry` la ejecuta (`server/execution.py:175`). Con `next_open`, eso llena al open del día siguiente; no es un crash, pero es una orden vieja. En la muestra actual hay **0** operaciones con trigger y entrada en días distintos: el caso no se materializó en estas 244, pero el código lo permite.  

**Hueco de mercado.** `next_open` usa el open real de la barra; no hay tope de gap. `max_slippage_ticks` limita el slippage añadido, no el salto del open. En la muestra hay **0** entradas con hueco de minutos; el hueco máximo de open fue **2,50 puntos**. Un gap grande puede empeorar el fill y, si el stop queda demasiado lejos, el sizing puede reducir la cantidad o cancelar por qty 0.  

**Sesión corta.** El dataset valida y excluye sesiones incompletas; los cierres anticipados programados aparecen en **8** sesiones. El `_session_guard` cierra posiciones a las 15:55, no en el cierre anticipado real; una posición abierta puede llegar al día siguiente y cerrarse en la primera barra. Esto es independiente de `next_open` y ya existe con `signal_price`.  

**Conclusión del borde:** el parche de fill no revienta el arranque del día, pero **no es seguro aplicarlo solo** si una señal puede quedar pendiente al cierre. Antes de reiniciar, hay que decidir un guard de sesión (cancelar `pending_entry` al cambiar de día). No se incluye en el parche de configuración para no mezclar dos cambios.  

## 5. Parche preparado, no aplicado

El parche de una línea está en `var/arreglo_fill/next_open.patch`: cambia `profiles/live_8765/config.json:70` de `signal_price` a `next_open`. No se aplicó. El README con el reinicio y lo que se pierde está en `var/arreglo_fill/README.md`.  

## 6. Reproducción e integridad

```bash
python var/repuntuar_papel/repuntuar_papel.py --refresh
python var/repuntuar_papel/verify_repuntuar_papel.py
python -m pytest tests/test_repuntuar_papel_20261213.py -q
```

**Chequeo:** `Comando: python -m pytest tests/test_repuntuar_papel_20261213.py -q · Resultado: 5 passed (detalle en var/repuntuar_papel/pytest.log) · Verificador independiente: 244 operaciones; 244 cierres contables; 0 barras ausentes; 0 cruces de día; 0 huecos de entrada.`.  
**Snapshot:** `var/repuntuar_papel/trades_papel_20261213.csv` · `82591a24b1469bd8c6e13176739fa67d3d9e0c0aa0d2cf09aa757cdc84aa0587`.  
**SHA de integridad:** `var/repuntuar_papel/SHA256SUMS_REPUNTUAR_PAPEL.txt`.  

## 7. Límites

- Es un reprecia de la entrada, no una reejecución con stops y objetivos distintos. La conclusión es sobre el efecto del fill, no sobre una estrategia nueva.
- La DB sigue viva; la captura es un snapshot consistente. Las operaciones posteriores no están incluidas.
- Datos de 1 minuto, no tick: no se modela la cola intrabar ni la latencia.
- No se tocó el 8765, la config, la DB, el motor ni el OOS; el parche no se aplicó.
