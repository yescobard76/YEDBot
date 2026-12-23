# Backtesting

Cómo simular la estrategia, comparar variantes y leer el historial de corridas.

## 1. Desde la interfaz

Ve a **Estadísticas → Backtesting** (modo Avanzado). Puedes:

- ejecutar la estrategia completa (`ORB + SMT + retesteo`);
- comparar 4 variantes sobre el **mismo dataset**: ORB solo, ORB+SMT, ORB+retesteo y
  completa;
- comparar presets aislados de frecuencia y Stop Loss (retroceso 30/38.2%, nivel ORH/ORL,
  SMT 90/120 min, tolerancia 12/16 ticks, validez 180/240 min, swing 5/6, buffer 8/12,
  recuperación on/off, 2.0R/2.5R y tope de SL 600 con entrada directa/stop profundo) con
  baseline y deltas;
- elegir número de sesiones y fecha de inicio de la muestra (así separas
  entrenamiento/validación/prueba a mano);
- ver resultados con comisiones, slippage acotado, profit factor, expectativa, drawdown,
  Sharpe, Sortino, R medio, MFE/MAE, drawdown abierto y curva de equity.

## 2. Datos

El generador sintético es determinista por fecha, así que un replay y su backtest son
comparables. **Los resultados sintéticos validan lógica, no rentabilidad.**

Para un backtest o replay con historia real, exporta un CSV de velas 1m de MNQ, NQ y ES y
valídalo con `python -m server.market.csv_data ruta.csv` o desde **Configuración →
Avanzado → Validar CSV**.

El feed CSV exige timestamps idénticos entre las tres series, una sesión RTH completa de
09:00–16:00 ET y días hábiles. Se rechazan y bloquean replay/backtest:

- un hueco intra-sesión;
- un OR incompleto;
- una sesión completa ausente;
- un cierre anticipado no oficial;
- barras en fin de semana.

Los cierres anticipados oficiales de CME para índices (3 de julio a las 13:00 ET; día
después de Thanksgiving y Nochebuena a las 13:15 ET) se validan contra su ventana corta.
El premarket opcional se permite, pero no cuenta como sesión RTH; un CSV con solo premarket
no es válido.

La calidad se muestra como **HISTÓRICO REAL · CSV**. El generador se muestra siempre como
**SIMULADO · NO ES MERCADO REAL**.

Cada backtest guarda:

- la identidad del dataset (`dataset_id` y hash del archivo);
- la identidad de la serie efectiva (`series_id`);
- el rango real de sesiones usadas;
- los contratos declarados, sus vencimientos, el contrato activo por sesión y el plan de
  rolls;
- la configuración completa de feed y ejecución.

Si se indica `start_date` con CSV, se aplica como fecha mínima o se rechaza si queda fuera
del rango. Con `contract`/`expiry`, el feed selecciona el vencimiento más próximo, permite
elegir serie `raw` o `adjusted` y excluye por defecto la sesión de roll (la última del
contrato saliente).

Formato y reglas del CSV: [PROVEEDORES.md](PROVEEDORES.md#3-csv-histórico-real).

## 3. Presets por CLI

Los presets de investigación se ejecutan sin arrancar el servidor y sin tocar la
configuración activa:

```bash
python -m server.backtest --days 20 --preset entry_retrace_382 --preset sl_buffer_12
python -m server.backtest --days 20 --preset sl_cap_600 --preset direct_sl_cap_600 --preset deep_stop_sl_cap_600
python -m server.backtest --days 20 --all --out reports/backtest/presets.json
```

La comparación distingue `stop_cap_sessions` de `qty_zero_sessions`: el stop superó el
tope o, aun cabiendo, el presupuesto de riesgo no alcanza para un contrato.

Detalle de parámetros, fórmulas, presets y lectura de resultados en
[AJUSTES_FRECUENCIA_SL.md](AJUSTES_FRECUENCIA_SL.md).

## 4. Historial de corridas (API)

`GET /api/backtest/runs` conserva `limit/offset` y añade paginación estable por cursor: la
respuesta incluye `has_more` y `next_cursor`; para la siguiente página se envía
`cursor=<next_cursor>`.

Admite filtros `date_from`, `date_to`, `dataset` (o `dataset_id`) y `label` (búsqueda sin
distinguir mayúsculas). El cursor se ancla a `(created_ts, id)`, por lo que insertar
corridas nuevas no desplaza ni duplica las páginas ya abiertas.

El historial, el detalle de la corrida, `/api/backtest/latest` y el detalle de cada
resultado exponen siempre el mismo bloque plano de cinco claves:

- `ledger_status`
- `hypothesis_id`
- `ledger_event_id`
- `ledger_event_sha256`
- `ledger_error`

`null` significa que la corrida no tiene outbox. `ledger_status` distingue `pending` de
`sent`. `ledger_event_id` y `ledger_event_sha256` aparecen juntos solo cuando el vínculo
está confirmado. Un `sent` con ambos en `null` es una corrida anterior a v5 pendiente de
conciliación. El hash identifica la entrada JSONL canónica que acredita el registro. El
estado operativo del outbox (`status`, `attempts`, `last_error`) se consulta en
`GET /api/backtest/ledger/{run_id}`.

Las corridas que quedaron en `sent` antes de la migración v5 no tienen vínculo guardado.
`POST /api/backtest/ledger/reconcile` lo reconstruye emparejando cada outbox con una única
entrada `experiment.completed` por `run_id` o `result_id` (incluido el formato histórico
que usaba el id del resultado como `run_id`), sin cambiar el estado ni los intentos ni
añadir entradas al ledger.

La respuesta informa `scanned`, `linked`, `updated` y `unresolved`. Cada registro que no se
puede reconstruir aparece con su motivo (`ledger_entry_missing`,
`ledger_entry_ambiguous`, `ledger_entry_without_event_id`, `ledger_event_already_linked` o
`ledger_unreadable`) y, cuando corresponde, los `candidate_event_ids`. Repetir la
conciliación no duplica ni reescribe vínculos ya resueltos.

## 5. Protocolo pre-registrado

Antes de ejecutar un backtest con historia real, el procedimiento está **pre-registrado**:
ventana 2025-01-10 → 2026-10-30, seis bloques trimestrales de desarrollo, holdout sellado
de 86 sesiones, configuración congelada, métricas y puertas de aceptación.

El documento y su hash están en [PROTOCOLO_BACKTEST.md](PROTOCOLO_BACKTEST.md) y
`docs/protocolo_backtest.lock.json`. Las fuentes concretas para obtener 1m con contratos y
rolls, con costes y limitaciones, están en
[PROVEEDORES.md](PROVEEDORES.md#41-opciones-concretas-para-1m-con-contratos-y-rolls).

## 6. Monte Carlo

En **Estadísticas** (modo Avanzado), la tarjeta **Monte Carlo** usa las operaciones
cerradas del periodo seleccionado. Mezcla tus operaciones al azar en bloques de 20
sesiones y simula muchos caminos posibles con el riesgo, la pérdida máxima y el objetivo
que elijas.

- Entradas: riesgo por operación ($), pérdida máxima ($), objetivo de ganancia ($),
  sesiones del horizonte y número de simulaciones (máximo 20 000).
- Resultados: probabilidad de tocar la pérdida máxima, de llegar al objetivo y de quedarse
  en medio; drawdown máximo esperado y su P95; PnL final esperado y operaciones medias.
- Hacen falta al menos 5 sesiones con operaciones cerradas. Si hay menos, la API responde
  con un error 400 claro.
- Es una estimación, no una promesa: usa tus resultados reales, no predice el mercado.

API: `POST /api/stats/montecarlo` con `risk_per_trade`, `max_loss`, `profit_target`,
`horizon_sessions`, `simulations` y, opcionalmente, `block_sessions`, `trailing` y
`period`. La respuesta incluye el resultado de `simulate(...)` más `sessions` y `trades`
usados. El módulo es `server/montecarlo.py`.
