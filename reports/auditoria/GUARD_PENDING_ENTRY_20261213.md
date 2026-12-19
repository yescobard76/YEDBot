**Guard: rojo antes (sale 1), verde después (sale 0); 0 de 244 tocadas por el borde de sesión, 51 con fill posterior a más de 5 minutos.**

# Guard de `pending_entry` y sanidad de las 244 — MNQ

**Snapshot:** `var/repuntuar_papel/trades_papel_20261213.csv` · **244 operaciones** ·
SHA `82591a24b1469bd8c6e13176739fa67d3d9e0c0aa0d2cf09aa757cdc84aa0587`.  
**Estado:** solo lectura. No se aplicó ningún parche. La config sigue
`fill_model=signal_price` (SHA `7061d5fd...`), el motor no tiene el guard y el
8765 sigue en `paper`. No se tocó DB, config, motor, 8765 ni OOS.

## 0. Respuesta

| Comprobación | Resultado |
|---|---|
| Prueba del guard **antes** | **rojo**: `day_calls=0`, `day_no_position=False`, `close_calls=0`, `close_no_position=False`; abre al día siguiente y después del cierre; sale **1** |
| Prueba del guard **después** | **verde**: `cancel_calls=1`, `pending_cleared=True`, `no_position_opened=True`; sale **0** |
| Dos parches juntos, en orden | `git apply --check next_open.patch pending_guard.patch` → **0** |
| SHA `next_open.patch` | `6b27c45781ed4a24363bcad04d0ec2c871e9cf68a761b334c83eb35deffd4ee6` |
| SHA `pending_guard.patch` | `f22a30c2dd1cbb3482c6f8569aa7ac7c594d2bbbbb4a3f57275d3a00f078f573` |
| SHA del conjunto (en orden) | `00f8e87d9fc80883c5796afb7827a778ef66f9075c6a3be98ba602cc1a29bca3` |
| Tocadas por el borde de sesión | **0/244 (0,00%)** |
| Fill >5 min desde la señal | **51/244 (20,90%)** |
| Entrada fuera de horario | **0/244 (0,00%)** |

## 1. El guard

`pending_guard.patch` cambia `server/engine.py` en dos puntos:

```python
# Antes de on_bar, en _process:
self._cancel_pending_at_session_close(mnq_bar)

# Al inicio de _new_session:
self.execution.cancel_all("Cambio de sesión")
```

El helper `_cancel_pending_at_session_close` cancela si la barra está a/después
de `session_close_time` y `close_at_session_end` está activo. La primera barra
del día siguiente pasa por `_new_session` antes de `ExecutionEngine.on_bar`.
La orden pendiente no se llena al día siguiente ni después del cierre; no crea
una operación inventada.

### Prueba roja y verde

El probador está en `var/arreglo_fill/guard_probe.py`. Usa un
`ExecutionEngine` real con `fill_model=next_open`:

1. Arma una señal long con `entry_price=100`, `stop=99`, `qty=1`.
2. No hay más barras en la sesión; queda `pending_entry`.
3. Llama a `_new_session` del día siguiente y entrega la primera barra
   (`open=101`).
4. En el caso de cierre, arma a las 15:29 y entrega una barra a las 15:56.

Comandos y resultados:

```text
python var/arreglo_fill/guard_probe.py --before
BEFORE day_calls=0 day_pending_cleared=True day_no_position=False close_calls=0 close_pending_cleared=True close_no_position=False
RED: la orden vieja abre al día siguiente y después del cierre
salida 1

python var/arreglo_fill/guard_probe.py --after
AFTER day_calls=1 day_pending_cleared=True day_no_position=True close_calls=1 close_pending_cleared=True close_no_position=True
GREEN: no abre al día siguiente ni después del cierre
salida 0
```

`--before` usa el `TradingEngine` actual. `--after` copia `server/engine.py` a
un directorio temporal, aplica **`pending_guard.patch` real** y lo importa;
**no escribe** `server/engine.py`. En rojo, `pending_cleared=True` porque el
fill consume la orden; lo que importa es que abre posición
(`no_position_opened=False`). La prueba de cierre arma a las 15:29 y entrega
una barra a las 15:56.

## 2. Dos parches y rollback

- `var/arreglo_fill/next_open.patch`: solo `profiles/live_8765/config.json:70`,
  `signal_price` → `next_open`.
- `var/arreglo_fill/pending_guard.patch`: helper de cierre, llamada antes de
  `on_bar` y cancelación en `server/engine.py:_new_session`.
- Aplican juntos y en este orden. `git apply --check` con los dos devuelve
  **0**.
- Ninguno está aplicado.

Rollback exacto, con el 8765 detenido, en orden inverso:

```bash
git apply -R var/arreglo_fill/pending_guard.patch
git apply -R var/arreglo_fill/next_open.patch
```

## 3. Sanidad de las 244

| Métrica | Operaciones | Porcentaje |
|---|---:|---:|
| Total | 244 | 100,00% |
| `pending_entry` abierto al cierre, observable en el libro | **0** | 0,00% |
| Entrada en otro día que la señal | **0** | 0,00% |
| Entrada a/después de las 15:55 ET | **0** | 0,00% |
| Entrada fuera de la ventana 09:00–15:45 ET | **0** | 0,00% |
| Entrada fuera de RTH 09:30–16:00 ET | **0** | 0,00% |
| Fill posterior a más de 5 min de la señal | **51** | **20,90%** |
| Fill posterior a más de 15 min de la señal | **34** | 13,93% |
| **Tocadas por el borde de sesión** | **0** | **0,00%** |

- La DB **no persiste** `pending_entry`. El 0 es lo observable en las 244
  operaciones cerradas: ninguna entró en otro día ni a/después del cierre. Las
  señales armadas que nunca se llenaron no están en el libro y no se pueden
  contar con esta DB.
- Retraso señal→entrada: mínimo **120 s**, mediana **120 s**, máximo
  **11.520 s** (192 min). Entradas entre **10:19** y **15:42** ET.
- Los **51** fills de más de 5 min son entradas limitadas que esperaron su
  precio; **no** son cruces de día. El borde que crea una operación inventada
  tiene **0** casos en este libro. El guard evita que aparezca en el libro
  nuevo.

## 4. Protocolo de reinicio forward

Está en `var/arreglo_fill/PROTOCOLO_REINICIO_FORWARD.md` y en
`var/arreglo_fill/forward_cutoff.json`.

- **Corte nuevo:** `2026-12-14T02:10:00Z`; si el reinicio real es posterior, se
  registra la hora real y no se mueve el corte hacia atrás.
- **Las 244 (y las 254 con config 7061) son pre-arreglo:** no cuentan como edge;
  solo sirven para estudiar salidas, tiempos y mecánica.
- **Libro nuevo:** `rowid > legacy_rowid_max` **y**
  `meta.config_sha256 == bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.
  No se filtra por `entry_ts`: el replay reutiliza fechas históricas.
- **Se mide:** ops, sesiones, neto USD, PF USD, win rate, neto R, PF R, DD R,
  R medio, retraso señal→entrada, fills >5 min, entradas fuera de ventana y
  cruces de día. Sin PF combinado. Ventana: 100 operaciones nuevas o
  `2027-01-31T23:59:59Z`, lo primero.

## 5. Pruebas e integridad

Comandos:

```bash
python var/arreglo_fill/guard_probe.py --before   # 1, rojo esperado
python var/arreglo_fill/guard_probe.py --after    # 0, verde
git apply --check var/arreglo_fill/next_open.patch var/arreglo_fill/pending_guard.patch
python var/arreglo_fill/sanity_guard_244.py
python var/arreglo_fill/verify_guard_pending.py
python -m pytest tests/test_repuntuar_papel_20261213.py tests/test_guard_pending_20261213.py -q
```

Resultados:

- `guard_probe --before`: **1** (rojo esperado).
- `guard_probe --after`: **0** (verde).
- `git apply --check` de los dos: **0**.
- `sanity_guard_244.py`: **0**; 244 filas, 0 cruces, 51 fills >5 min.
- `pytest` de la batería: **9 passed in 125.94s**.
- Informe anterior: `reports/auditoria/REPUNTUAR_PAPEL_NEXT_OPEN_20261213.md`.
- SHA del conjunto de parches: `var/arreglo_fill/SHA256SUMS_ARREGLO_FILL.txt`.
- SHA de este trabajo: `var/arreglo_fill/SHA256SUMS_GUARD_PENDING_ENTRY.txt`.
