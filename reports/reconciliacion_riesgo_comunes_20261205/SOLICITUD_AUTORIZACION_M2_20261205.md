# Solicitud de autorización explícita — implementación de M2 (sizing al fill)

**Fecha:** 2026-12-05  
**Referencia:** `M2-SIZING-20261205-01`  
**Estado:** **AUTORIZADA (condicionada)** por el registro de §8, firmado el 2026-12-04. La autorización cubre solo §2–§3 y queda sujeta a §4–§5.  
**Base:** `PROTOCOLO_AISLAMIENTO_M1_M2.md` §3.2, `CANDIDATO_PROXIMO.md` §6 y `VERIFICACION_ATRIBUCION_W3_20261205.md`.

---

## 1. Qué se solicita

Autorización explícita para, en un entorno aislado y sin tocar el proceso vivo:

1. **implementar** `risk.size_at_fill` como flag booleano con default `false` (el motor actual no cambia si está apagado);
2. **correr E0** (equivalencia) y la **matriz M2** sobre W1–W4 con coste 1× y 2×;
3. **producir** los artefactos con volcado trade a trade y hashes.

**No se solicita** promoción, forward, cambio de config viva, ni activación de LIVE.

---

## 2. Alcance técnico

| Dentro | Fuera |
|---|---|
| Campo `risk.size_at_fill: bool = False` en el esquema | Cambiar `risk_per_trade_pct`, stops, targets o `max_contracts` |
| Recálculo de qty tras el fill y antes de enviar | Tocar `profiles/live_8765/config.json` o reiniciar el 8765 |
| Cancelación `qty < 1` y trazas | Implementar M1 (límite de entrada) |
| Tests unitarios y de equivalencia | Abrir la DB viva, la API o enviar órdenes |
| Matriz C0 / M2 / C3 / C3+M2 en W1–W4 | Usar W5–W6 para elegir umbral o config |
| Volcado trade a trade y SHA-256 | Holdout posterior al 2026-06-30 |
| | Promoción o forward |

### 2.1 Regla de sizing

1. Con la equity **anterior** a la entrada: `risk_budget = equity × risk_per_trade_pct / 100`.
2. Al conocer el fill: `stop_ticks_fill = |fill_eff − stop| / tick_size`, con `fill_eff` incluyendo el slippage adverso ya modelado.
3. `qty = min(max_contracts, floor(risk_budget / (stop_ticks_fill × tick_value)))`.
4. `risk_amount = qty × stop_ticks_fill × tick_value`.
5. Stop, target y comisión por contrato **no** cambian; el target sigue anclado a la geometría de la señal.
6. Se conservan `planned_qty` y `planned_risk_amount` para el ratio realizado/planificado.

### 2.2 Trazas obligatorias por trade

`signal_id`, `entry_ts`, `day_slot_index`, `planned_qty`, `qty`, `fill_eff`, `stop_ticks_fill`, `planned_risk_amount`, `risk_amount`, `realized_vs_planned`, `fill_status ∈ {filled, size_at_fill_zero, no_fill_limit}`, `slot_substitution_of` (si aplica), `exit_reason`, `pnl`.

Sin este volcado el run **no se acepta**: es la única forma de evaluar E6 y de auditar sustituciones de slot.

---

## 3. Brazos y datos

**Desarrollo:** W1–W4. **W5–W6 en cuarentena:** se reportan como diagnóstico, nunca para elegir umbral. **Coste:** 1× y 2× en cada brazo.

| Brazo | Config | Papel |
|---|---|---|
| `C0` | viva + `next_open` | Control |
| `M2` | `C0` + `size_at_fill=true` | Aísla sizing |
| `C3` | candidato 3 claves (M5+M3+M4) | Base real ya corrida |
| `C3+M2` | `C3` + `size_at_fill=true` | Contraste primario |
| `+ M2` aritmético (0,988 % / 2.041,30) | — | Solo referencia; no es corrida |

Factorial de apoyo: `{next_open, signal_price} × {size at signal, size at fill}` para separar medición de sizing.

---

## 4. Gates

Se evalúan **una vez**, con los umbrales fijados antes de ver resultados.

| Gate | Criterio | Se aborta si |
|---|---|---|
| **E0** | `C0` reproduce **72 trades / 1.481,62 / DD 2.054,46 / OOS −668,00 / 362 sesiones**, trade a trade por `signal_id` y `pnl` | Cualquier desviación |
| **E4** | En `C3+M2` y `M2`: riesgo máximo **≤ 1,00 %**, **0** ops > 1 %, peor pérdida mejor que **−456,72**, DD **≤ 2.054,46**, neto no peor que `C0` en más de **1 SE pre-registrada** | Riesgo > 1,00 % o 0 ops > 1 % incumplido |
| **E5** | Con **2×**: neto > 0, Δneto frente al control 2× dentro de **1 SE**, DD 2× **≤ 2.000** | Neto ≤ 0 o DD 2× > 2.000 |
| **E6** | Misma selección de señales que `C3`, salvo cancelaciones `size_at_fill_zero`, que se reportan una a una | Cambio de selección no explicado por cancelación o slot |

**E4 es el gate de adopción:** si falla, M2 no se adopta aunque el neto suba. **E6 es el gate de trazabilidad:** si no se puede demostrar, el run se invalida.

---

## 5. Reglas de aborto

| Regla | Disparador | Acción |
|---|---|---|
| **A0** | No hay autorización registrada en §8 | No se implementa ni se corre |
| **A1** | E0 falla en trades, neto, DD, OOS o sesiones | Abortar; no se publican resultados del brazo |
| **A2** | El hash de la config viva no es `1b981d…` antes/después, o el ledger/dataset no coincide | Abortar; artefactos inválidos |
| **A3** | Se toca el 8765, la DB viva, la API, el holdout o una estrategia canónica | Abortar y registrar incidente |
| **A4** | E4 falla | Parar; documentar; no hay forward ni promoción |
| **A5** | E6 no se puede evaluar por falta de volcado o hay cambio de selección inexplicado | Invalidar el run |
| **A6** | Se cambia un umbral después de ver resultados | Abortar; el run deja de ser pre-registrado |
| **A7** | Crash, timeout o artefactos parciales | Descartar; reintentar solo con revisión y nuevo `request_id` |

Cualquier aborto se reporta con la regla que lo disparó y el estado de los artefactos; no se “arregla” relanzando en caliente.

---

## 6. Entregables

- `RUN_M2_SIZING_20261205.json` (schema v2, con `trades` completos y `constraints`).
- `RUN_M2_SIZING_20261205.md` (comparativa C0 / M2 / C3 / C3+M2, 1× y 2×).
- Actualización de `SHA256SUMS` y fila en `INFORME.md`.
- Veredicto único: `E4 pass/fail`, `E6 pass/fail`, `apto/no apto para forward`.
- Constancia explícita de que el 8765 no se tocó y de que no hubo promoción.

---

## 7. Fuera de alcance (no autorizado por esta solicitud)

- M1 (límite de entrada) y cualquier corrida de su motor.
- Forward, holdout, LIVE, órdenes o cambio de config viva.
- Promoción del candidato actual o de `C3+M2`.
- Reajustar stops, targets, `max_contracts` o `risk_per_trade_pct` para “hacer pasar” E4.
- Usar W5–W6 para elegir el flag o el umbral.

---

## 8. Registro de autorización

| Campo | Valor |
|---|---|
| Referencia | `M2-SIZING-20261205-01` |
| Estado | **AUTORIZADA (condicionada)** |
| Alcance autorizado | Implementación + E0 + matriz W1–W4 (1×/2×): brazos C0, M2, C3 y C3+M2 |
| Autorizado por | Yoanis Escobar Domínguez |
| Fecha / hora | 2026-12-04 |
| Hash de esta solicitud | `7af29dcb27ffde5e1ba88ecbad880d20415159bf06dabc5bc3cd0868c9e6bd0f` (texto sometido, antes de este registro) |
| Hash de la config viva verificado | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |

### 8.1 Condiciones obligatorias registradas

1. **Implementación:** solo el flag `risk.size_at_fill: bool = False` (default `False`), con `qty = floor(budget / (stop_ticks_fill × tick_value))`, cancelación con `qty < 1`, pruebas unitarias y trazabilidad completa por trade.
2. **Volcado obligatorio por trade:** `signal_id`, `entry_ts`, `day_slot_index`, `qty`, `fill_eff`, `stop`, `exit`, `pnl`, `risk_amount` y `slot_substitution_of`; además `planned_qty`, `planned_risk_amount`, `realized_vs_planned`, `stop_ticks_fill`, `fill_status` y `exit_reason`. Las cancelaciones `size_at_fill_zero` se persisten una a una. Sin este volcado el run no se acepta (E6).
3. **Brazos y datos:** solo C0, M2, C3 y C3+M2 en W1–W4, a 1× y 2×. **W5–W6 en cuarentena**, no se ejecutan.
4. **Prohibiciones:** no tocar la config viva `1b981d…`, ni la DB viva, ni la API, ni el 8765, ni el holdout/LIVE; no incluir M1.
5. **Gates y abortos:** E0, E4, E5, E6 y A0–A7 según §4–§5, con parada inmediata ante cualquier desviación.

### 8.2 Pre-registro del error estándar (E4/E5)

El protocolo exige "1 SE pre-registrada" pero no fija su fórmula. Se fija **antes de ver resultados**:

```
SE = stdev(pnl de los trades de C0 en el mismo régimen de coste, ddof=1) × sqrt(n_trades de C0)
```

Es el error estándar IID del neto total del **control**; se calcula solo con C0 y no con el brazo M2. Gate: `Δnet_brazo ≥ −SE`. No se cambia después de ver la corrida (A6).

**Registro completo:** la solicitud queda autorizada y el alcance es el de §2–§3, sujeto a §4–§5.
