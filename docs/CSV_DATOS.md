# Datos CSV: formato y validación

Guía corta del CSV que usa el bot para replay y backtest. El validador está en
`server/market/csv_data.py`.

## 1. Formato

CSV con cabecera, separador coma y una fila por **símbolo, contrato y minuto**:

```csv
timestamp,symbol,open,high,low,close,volume,contract,expiry
2025-06-03T09:30:00-04:00,MNQ,20838.25,20840.00,20836.50,20839.75,1200,MNQZ26,2026-12-18
2025-06-03T09:30:00-04:00,NQ,20841.00,20842.75,20839.25,20842.50,980,NQZ26,2026-12-18
2025-06-03T09:30:00-04:00,ES,5730.25,5731.00,5729.75,5730.75,2100,ESZ26,2026-12-18
```

| Columna | Obligatoria | Regla |
|---|---|---|
| `timestamp` | Sí | ISO-8601 con zona (`-04:00`, `-05:00`, `Z`) o epoch en segundos. Minuto exacto (`:00`). |
| `symbol` | Sí | `MNQ`, `NQ` o `ES`. Se pasa a mayúsculas. |
| `open`, `high`, `low`, `close` | Sí | Números finitos y mayores que 0. |
| `volume` | No | Número finito y mayor o igual que 0. Si falta, se usa 0. |
| `contract` | No | Contrato real (`MNQZ26`). Si la columna existe, no puede quedar vacía. |
| `expiry` | No | Fecha `YYYY-MM-DD`. Requiere `contract`. Si falta, se calcula el tercer viernes del mes (o el día hábil anterior si es feriado). |

## 2. Qué se valida

- **Cabecera:** columnas requeridas, sin nombres repetidos y `expiry` solo con `contract`.
- **Símbolos:** solo `MNQ`, `NQ` y `ES`; cualquier otro símbolo es error.
- **Timestamp:** con zona horaria, alineado al minuto y sin fracciones de segundo. Se aceptan epoch en segundos; se rechazan milisegundos.
- **Zona horaria:** las sesiones se miden en `America/New_York`. Un offset fijo que no cambia con el horario de verano desplaza la sesión y se rechaza.
- **Orden:** las filas de cada símbolo/contrato deben venir de menor a mayor timestamp. Un CSV agrupado por símbolo está bien si cada serie está ordenada.
- **Duplicados:** no puede repetirse el mismo símbolo, contrato y minuto. Dos contratos distintos sí pueden coincidir en el mismo minuto para calcular el roll.
- **Precios:** finitos y positivos. `nan`, `inf`, `0` y negativos se rechazan.
- **OHLC:** `high >= max(open, close)` y `low <= min(open, close)`.
- **Volumen:** negativo o no finito es error. Volumen 0 es aviso. Si falta la columna `volume`, también es aviso.
- **Series:** `MNQ`, `NQ` y `ES` deben tener exactamente los mismos timestamps.
- **Sesiones:** cada día hábil presente debe cubrir 09:00–16:00 ET con una vela por minuto (420 velas). Un minuto faltante es error.
- **Cierres anticipados:** 3 de julio a las 13:00 ET; día después de Thanksgiving y Nochebuena a las 13:15 ET. Cualquier otro corte antes de las 16:00 ET es error.
- **Cierre anticipado omitido:** si el CSV no trae velas de una sesión con cierre anticipado oficial (3 de julio, día después de Thanksgiving o Nochebuena), no cuenta como sesión ausente; es opcional. El validador la lista en `skipped_early_close_sessions`.
- **Sesión ausente:** entre la primera y la última sesión no puede faltar un día hábil completo (salvo un cierre anticipado oficial omitido, ver arriba).
- **Calendario:** fines de semana y feriados no pueden traer velas. El premarket es opcional y no completa la sesión.
- **Contratos:** el contrato debe corresponder al símbolo, no puede estar vencido y no puede tener dos vencimientos distintos.
- **Holdout y forward:** el cargador bloquea fechas del holdout sellado y aplica el guard del forward.

## 3. Informe de validación

`inspect_csv` y `POST /api/data/validate` devuelven un bloque `validation`:

```json
{
  "ok": false,
  "rows_read": 8,
  "rows_valid": 3,
  "error_counts": {"ohlc": 1, "duplicate": 1},
  "warning_counts": {"volume_zero": 2},
  "first_errors": [
    {"rule": "ohlc", "line": 5, "message": "Línea 5: OHLC incoherente ...", "row": ["..."]}
  ],
  "first_warnings": []
}
```

- `error_counts` y `warning_counts`: cuántos problemas hay por regla.
- `first_errors` y `first_warnings`: primeras filas con problema, con línea y valores crudos.
- `errors` y `warnings`: mensajes en español simple.
- El estado del feed (`GET /api/status`, campo `data.validation`) incluye el mismo resumen cuando el proveedor es CSV.
- El manifiesto del dataset (`manifest.validation`) guarda el mismo resumen.
- El manifiesto también incluye `session_validation` con `scheduled_early_close_sessions` (sesiones acortadas presentes) y `skipped_early_close_sessions` (sesiones acortadas oficiales que el CSV omite).

## 4. Cómo validar

```bash
python -m server.market.csv_data ruta/al/bars.csv
python -m server.market.csv_data ruta/al/bars.csv --series raw --include-roll-sessions
```

También desde la interfaz: **Configuración → Avanzado → Validar CSV**. El botón no
cambia la configuración ni arranca el motor.

Si el CSV no pasa, el motor no arranca y el backtest no corre. No se rellenan velas
faltantes ni se inventan datos. Con un CSV válido, la estrategia y los resultados del
backtest no cambian.
