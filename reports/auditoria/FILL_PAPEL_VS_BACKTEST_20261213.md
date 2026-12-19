**El 8765 en papel llena con `signal_price`, no con `next_open`.**

# Fill del bot en papel 8765 vs backtest — MNQ

**Captura:** 2026-12-14T00:10:39.297895+00:00 · DB `profiles/live_8765/yedbot.db` · snapshot SQLite consistente `361f19b48cc9b656b5f8ab989bf3787fdcbfee65676a5e67d8337b275d4d5db8` · 235 operaciones paper del contrato `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Config:** `profiles/live_8765/config.json` · `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514` · `fill_model=signal_price` en línea 70.  
**Nota de config:** `data/config.json` dice `next_open`, pero no es la config servida: la API y los `meta.config_sha256` de la DB confirman el perfil `live_8765` (`7061`).  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87` · 1 minuto, serie ajustada.  
**Naturaleza:** solo lectura. No se paró el 8765, no se escribió en la DB, no se cambió la config.  

## 0. Respuesta única

**235/235 operaciones coinciden con `signal_price`** (el cierre del toque más 1 tick). **4/235 coinciden con `next_open`**; las **4** que coinciden con ambas son el mismo precio por casualidad, no una prueba de `next_open`. Solo `next_open`: **0**. Ninguna opción: **0**. Barras ausentes: **0**.  

La diferencia económica es **14.730,50 USD** en 235 operaciones: **62,68 USD/op** de ventaja de la entrada de papel. El papel deja **14.445,62 USD** y PF USD **1,2277**; con la entrada `next_open` y los mismos exits, deja **-284,88 USD** y PF USD **0,9959**.  

**Qué significa:** el test de papel está midiendo una operación que en real no se podría tomar. Entra al cierre del toque, un precio que ya pasó cuando la recuperación autoriza la orden. La ventaja media es **19,88 ticks** por operación; mejor en **159**, peor en **72** e igual en **4**.  

## 1. Ruta exacta de la señal al fill

| Paso | Código | Qué hace |
|---|---|---|
| Config | `profiles/live_8765/config.json:70` | `fill_model=signal_price` |
| Señal | `server/strategy/strategy.py:392-395` | `entry_trigger=touch`: precio = cierre del toque; señal después de la recuperación |
| Motor de papel | `server/engine.py:44-50` | `ExecutionEngine(settings, mode="paper")`; usa la config viva |
| Elección del fill | `server/execution.py:184` | `base = bar.open` solo si `next_open`; si no, `base = sig.entry_price` |
| Precio final | `server/execution.py:185-186` | `base ± 1 tick`, redondeado al tick |
| Persistencia | `server/execution.py:250-267` | `entry_price`, `entry_ts = bar.ts` (253) y `signal_entry` (266) |

La señal no se genera en el fill: se genera en la estrategia. `signal_entry` es el cierre del toque. El motor sí espera a la barra de fill, pero cuando `signal_price` está activo no usa su open: usa ese precio viejo de la señal. La API del 8765 lo confirma: `running`, `paper`, `fill_model=signal_price`.  

## 2. Verificación empírica contra barras

No se acepta la lectura del código como prueba. Se copió la DB con `sqlite3.backup` en modo solo lectura y se emparejó cada operación con su barra de 1 minuto ajustada, la misma que consume el 8765.  

| Comprobación | Conteo |
|---|---:|
| Operaciones paper del contrato 7061 | 235 |
| Barras encontradas para `entry_ts` | 235 |
| Coinciden con `signal_price` (cierre del toque + 1 tick) | **235** |
| Coinciden con `next_open` (open de `entry_ts` + 1 tick) | **4** |
| Coinciden con ambas (mismo precio) | 4 |
| Solo `next_open` | **0** |
| Ninguna de las dos | 0 |
| `entry_ts > trigger_ts` (el fill es posterior al toque) | 235/235 |

Muestra de la comprobación:

| Señal | Lado | Qty | `entry_ts` | Precio real | `signal_price` | `next_open` |
|---|---|---:|---:|---:|---:|---:|
| `2023-01-11-long-1673450100` | long | 3 | 1673451480 | 15.039,25 | 15.039,25 | 15.028,25 |
| `2023-01-17-long-1673967600` | long | 4 | 1673976720 | 15.288,75 | 15.288,75 | 15.301,50 |
| `2023-01-19-short-1674143100` | short | 2 | 1674144720 | 15.067,75 | 15.067,75 | 15.060,00 |
| `2023-01-26-short-1674747900` | short | 4 | 1674752640 | 15.677,00 | 15.677,00 | 15.676,25 |

**Las 4 coincidencias dobles no cambian la conclusión:** si el cierre del toque y el open siguiente caen en el mismo tick, las dos reglas dan el mismo precio. Lo que decide es que **0 operaciones** se explican solo por `next_open` y **235** por `signal_price`.  

## 3. Cuánto infla la evidencia de papel

| Lectura | Ops | Neto USD | PF USD | PF R |
|---|---:|---:|---:|---:|
| Papel real registrado (`signal_price`) | 235 | 14.445,62 | 1,2277 | 1,2159 |
| Mismos exits, entrada `next_open` | 235 | -284,88 | 0,9959 | 0,9866 |
| **Diferencia** | | **14.730,50** | | |

- Ventaja de la entrada de papel: **62,68 USD/op** y **14.730,50 USD** en total. Es un reprecia de la entrada con los mismos exits, no una segunda simulación.
- El PF R usa el `risk_amount` original de cada operación; aísla el efecto de la entrada y no recalcula el tamaño.
- En ticks, la entrada de papel es **19,88 ticks mejor** de media (mediana 10,00); mejor en 159, peor en 72, igual en 4.
- La lectura `next_open` deja el PF USD en **0,9959**, por debajo de 1. La lectura de papel, **1,2277**, no es evidencia forward válida.

**Corroboración con el motor completo de 1R del estudio anterior:**

| Estudio anterior (1R) | Ops | PF R | Neto USD |
|---|---:|---:|---:|
| Config literal `signal_price` | 298 | 1,1941 | 12.599,16 |
| Ejecutable `next_open` | 297 | 0,9693 | -881,44 |
| **Diferencia** | | | **13.480,60** |

La diferencia del motor completo es **13.480,60 USD** (**45,24 USD/op**). La muestra de papel da **14.730,50 USD** (**62,68 USD/op**). Las dos van en la misma dirección y el mismo orden de magnitud.  

## 4. Backtest y papel: misma ruta, distinto modelo

| Camino | Clase | `fill_model` | ¿Misma ruta? |
|---|---|---|---|
| Papel 8765 | `server/engine.py:44-50` → `ExecutionEngine` | el de la config: `signal_price` | **Sí** |
| Backtest de la API | `server/backtest.py:560` → `ExecutionEngine` | el de la config | **Sí** |
| Estudio 297 (baseline ejecutable) | `var/mes_micro/measure_mes_micro.py:167` | forzado a `next_open` | **No; harness de investigación** |
| Estudio 298 (sensibilidad) | `var/entrada_viva/measure_entrada_viva.py:262-274` | parchea `signal_price` | **No; harness de investigación** |

El backtest del motor y el papel usan **la misma clase y el mismo `_fill_entry`** (`server/execution.py:180-186`). No hay dos implementaciones. La discrepancia no nace de un camino distinto: la config viva declara `signal_price`; el baseline 297 fuerza `next_open` en su `build_settings` y la sensibilidad 298 parchea `signal_price` para medir la fidelidad a la config. El 298 coincide con la config en el modelo de fill, pero es un harness de 1R, no el 8765.  

## 5. Veredicto

**No se puede usar la evidencia forward del 8765 mientras el fill sea `signal_price`.** El papel está comprando en un precio anterior a la señal de recuperación. La ventaja de **62,68 USD/op** y **14.730,50 USD** no es una ventaja de estrategia: es un precio que el mercado ya no ofrece.  

La corrección mínima es cambiar el modelo de fill de la config a `next_open` y repetir la medición; no se hizo en esta auditoría. También se puede rechazar `signal_price` en el motor, pero eso es una decisión de diseño posterior.  

## 6. Límites

- Datos de 1 minuto, no tick: no se puede afirmar nada sobre la cola intrabar ni la latencia.
- La DB sigue viva; la captura es un snapshot consistente. Las operaciones posteriores no están incluidas.
- La comparación `next_open` mantiene los exits registrados; mide el efecto de la entrada, no una reejecución completa con stops distintos. El estudio 298 sí es una corrida completa y confirma el signo.
- No se abrió el 8765 para escritura, no se paró el proceso y no se tocó el OOS.

## 7. Reproducción e integridad

```bash
python var/auditoria_fill/measure_fill_papel.py --refresh
python var/auditoria_fill/verify_fill_papel.py
python -m pytest tests/test_fill_papel_20261213.py -q
```

**Chequeo:** `Comando: python -m pytest tests/test_fill_papel_20261213.py -q · Resultado: 5 passed (detalle en var/auditoria_fill/pytest.log) · Verificador independiente: 235/235 signal_price; 4/235 next_open; 0 solo next_open; 0 sin coincidencia.`.  
**Snapshot:** `var/auditoria_fill/trades_papel_20261213.csv` · `4b01b3c9d27cbb3df5abaee3f4275f76139bea004ea9dfed6af2154aea8603e7`.  
**SHA de integridad:** `var/auditoria_fill/SHA256SUMS_FILL_PAPEL.txt`.  
