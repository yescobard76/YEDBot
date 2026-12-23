# Datos, persistencia y reinicio

Qué guarda el bot, cómo se reinicia y cómo se consigue un dataset real.

## 1. Persistencia y reinicio

SQLite en `data/yedbot.db` guarda operaciones cerradas, eventos, curva de equity, el estado
del motor y la posición abierta. Al reiniciar:

- se restauran la posición y su bracket SL/TP (guardados en `kv`);
- se reconstruye la equidad a partir de las operaciones reales registradas;
- se conservan los contadores del día si la sesión coincide;
- los datos de replay se reinician, pero no se evalúan velas anteriores a la entrada de la
  posición restaurada.

## 2. Empezar de cero desde la consola

```bash
python -m server.reset --yes
```

El comando archiva la base, la configuración y el log en `backups/`, borra operaciones,
eventos, equity, backtests y estado del motor, y deja el perfil en `feed.provider=csv`
apuntando a `data/real/bars_mnq_nq_es_1m.csv`. Si ese CSV no existe, el motor no arranca:
no se sustituye por datos sintéticos. `--yes` es la confirmación explícita del borrado.

Para ver primero los conteos y el directorio de archivo previsto, sin tocar nada:

```bash
python -m server.reset --dry-run
```

Este reinicio de consola es un borrado operativo completo y siempre elimina los backtests.

## 3. Reiniciar estadísticas desde la interfaz

El botón **Reiniciar estadísticas** de la interfaz (y `POST /api/stats/reset`) reinicia
solo operaciones, equidad y eventos.

La interfaz muestra la previsualización de `GET /api/stats/reset/preview`, que recibe
`delete_backtests` y `archive` y devuelve `counts` (siempre con el total de backtests),
`delete_backtests`, `requires_confirmation` y `archive`.

Para guardar una copia previa se envía `archive=true`; el POST devuelve su ruta real en
`archive_path` (o `null`). Los backtests se conservan salvo que se envíe
`delete_backtests=true` junto con `confirm_delete_backtests=true`. No se acepta el alias
`confirm`.

## 4. Diagnóstico de filas legacy

Si una fila legacy inválida impide abrir `Store` o completar la migración, el diagnóstico
de solo lectura puede ejecutarse **antes** de cualquier migración:

```bash
python -m server.diagnostics --db data/yedbot.db
```

Abre SQLite en modo de solo lectura, no crea tablas ni backups y señala en
`migration_blockers` las filas que harían abortar el backfill, con el problema concreto
(`metrics_invalid`, `dataset_invalid`, `created_ts_invalid`, etc.). Si se detectan
bloqueos, el comando termina con código 1.

Para reparar filas legacy **válidas pero no indexadas**, la API expone una previsualización
sin escrituras y una ejecución explícita:

```bash
# Dry-run: solo reporta qué se reindexaría
curl http://127.0.0.1:8765/api/backtest/runs/legacy-repair

# Reindexación real; hay que desactivar el dry-run de forma explícita
curl -X POST 'http://127.0.0.1:8765/api/backtest/runs/legacy-repair?dry_run=false'
```

El reporte incluye las filas válidas (`would_reindex` o `reindexed`) y las inválidas con
sus problemas. La reparación solo inserta en `backtest_runs` y `backtest_results`; nunca
escribe en `backtests` y no modifica estrategia ni configuración.

## 5. Dataset real con Massive

El plan **Futures Basic gratuito** de Massive cubre dos años de barras de 1 minuto por
contrato, suficiente para la ventana de desarrollo del protocolo. El adaptador está en
`server/market/massive_fetch.py` y no descarga el holdout:

```bash
# PowerShell
$env:MASSIVE_API_KEY="tu_clave"
python fetch_data.py --activate
```

`python fetch_data.py --activate` es equivalente a
`python -m server.market.massive_fetch --activate`, pero funciona desde cualquier carpeta.

El comando descubre los contratos trimestrales MNQ/NQ/ES, descarga 2025-01-10 → 2026-06-30,
rellena únicamente minutos aislados, valida el CSV con el mismo cargador del bot y, si todo
pasa, activa `feed.provider=csv` en `data/config.json`. El motor sigue detenido hasta que
pulses **Empezar**.

La clave se lee de `MASSIVE_API_KEY`; nunca se escribe en el CSV ni en la configuración.
Para más de dos años o para el dataset confirmatorio completo, Databento sigue siendo la
alternativa documentada en [PROVEEDORES.md](PROVEEDORES.md).
