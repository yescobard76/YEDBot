# Operations

How to run YEDBot every day: health check, watchdog, database backup and alerts.

## Health check

`GET /api/health` returns JSON and checks:

- engine status and last candle time/age;
- database readable and writable;
- free disk space on the database drive.

HTTP 200 when `status` is `ok`, HTTP 503 when `status` is `degraded`.

```json
{
  "status": "ok",
  "version": "1.0.0",
  "time": 1766450000000,
  "engine": {
    "status": "running",
    "running": true,
    "last_candle_ts": 1766449980,
    "last_candle_age_sec": 20,
    "last_tick_age_sec": 1
  },
  "db": {"ok": true, "writable": true, "path": "data/yedbot.db"},
  "disk": {"ok": true, "free_mb": 12345.6, "free_pct": 9.1, "min_free_mb": 500},
  "problems": []
}
```

- `engine.status` is `running`, `paused` or `stopped`. A stopped engine is not an error: the server is healthy and the engine is idle.
- `engine.last_candle_age_sec` is the age of the last candle timestamp. For replay/CSV feeds this can be large because the data is historical.
- `engine.last_tick_age_sec` is the wall-clock time since the engine processed the last candle. If the engine is `running` and this is older than `YED_HEALTH_STALE_SEC` (default 180), health is `degraded`.
- `db.writable` is checked with a real write test (`PRAGMA user_version` set to its current value).
- `disk.ok` is false when free space is below `YED_HEALTH_MIN_FREE_MB` (default 500 MB).

Environment variables:

- `YED_HEALTH_STALE_SEC` (default 180)
- `YED_HEALTH_MIN_FREE_MB` (default 500)

## Watchdog (Windows)

`scripts/watchdog_8765.ps1` checks `GET http://127.0.0.1:8765/api/health` every 15 seconds.
If 3 checks fail in a row, it stops the old server process (only if it is `python`) and starts `run.py` again, hidden, with `YED_OPEN=0`.
It logs to `logs/watchdog_8765.log` and shows no popups or windows.

Run once (check and restart if needed):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\watchdog_8765.ps1" -Once
```

Run in a loop:

```powershell
powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "scripts\watchdog_8765.ps1"
```

Options: `-HealthUrl`, `-Port`, `-RepoRoot`, `-PythonPath`, `-ServerScript`, `-IntervalSeconds`, `-FailureThreshold`, `-StartTimeoutSeconds`, `-MaxRestartsPerHour`, `-LogPath`, `-StopFile`, `-Once`, `-DryRun`.

Stop the watchdog: create `logs\watchdog_8765.stop`. Delete it to allow restarts again.
Stop the watchdog task: `Stop-ScheduledTask -TaskName "YEDBot-8765-Watchdog"`.

Install as a scheduled task (starts at logon, hidden, restarts on failure):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup_watchdog_8765.ps1"
```

Remove it:

```powershell
Unregister-ScheduledTask -TaskName "YEDBot-8765-Watchdog" -Confirm:$false
```

The task runs as the current user at logon. If you log out, Windows stops it. For 24/7 operation without a logged-in user, run it as a Windows service or use systemd/Docker on a server.

## Backup

`scripts/backup_db.py` makes a safe copy of the SQLite database with the SQLite backup API, checks the copy with `PRAGMA integrity_check`, deletes backups older than `--keep-days` (default 14), and can copy the backup to another folder.

```bash
python scripts/backup_db.py
python scripts/backup_db.py --keep-days 14 --copy-to "D:/Backups/yedbot"
python scripts/backup_db.py --db data/yedbot.db --out-dir backups/db
```

Defaults: database from `server.config.DB_PATH` (respects `YED_PROFILE_DIR`, `YED_CONFIG_PATH`, `YED_DB_PATH`), output `backups/db/yedbot_<UTC timestamp>.db`.

Daily scheduled task (Windows, 21:00):

```powershell
$python = (Get-Command python.exe).Source
$action = New-ScheduledTaskAction -Execute $python -Argument 'scripts\backup_db.py --keep-days 14 --copy-to "D:\Backups\yedbot"' -WorkingDirectory "C:\path\to\yedbot"
$trigger = New-ScheduledTaskTrigger -Daily -At 21:00
Register-ScheduledTask -TaskName "YEDBot-Backup" -Action $action -Trigger $trigger
```

Use a folder outside the PC (OneDrive, Google Drive, network share) for `--copy-to`.

Restore:

1. Stop the bot and the watchdog (create `logs\watchdog_8765.stop` first).
2. Copy the backup file over `data/yedbot.db`.
3. Delete `data/yedbot.db-wal` and `data/yedbot.db-shm` if they exist.
4. Start the bot again.

## Alerts

`server/notify.py` sends alerts on entry, exit, stop, daily loss limit and errors.
It is disabled when no environment variable is set.

Telegram:

```text
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
```

ntfy:

```text
NTFY_URL=https://ntfy.sh/my-secret-topic
NTFY_TOKEN=tk_...   # optional, for protected topics
```

If both are set, Telegram is used. Test:

```bash
python -m server.notify "test alert"
```

Events:

- entry: `Entrada ejecutada ...`
- exit: `Operación cerrada ...`
- stop: `Motor detenido` or `Fin de los datos disponibles`
- daily loss limit: `Límite de pérdida diaria alcanzado` (one alert per day)
- errors: `ERROR` events from engine, data, system or config
- emergency stop: `PARADA DE EMERGENCIA`

## systemd / Docker

systemd (`/etc/systemd/system/yedbot.service`):

```ini
[Unit]
Description=YEDBot
After=network.target

[Service]
WorkingDirectory=/opt/yedbot
Environment=YED_OPEN=0
ExecStart=/usr/bin/python3 run.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

For health-based restarts, add a timer that calls the health endpoint and restarts the service when it fails:

```ini
# /etc/systemd/system/yedbot-watchdog.service
[Unit]
Description=YEDBot health check

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'curl -fsS http://127.0.0.1:8765/api/health >/dev/null || systemctl restart yedbot'

# /etc/systemd/system/yedbot-watchdog.timer
[Unit]
Description=Run YEDBot health check every minute

[Timer]
OnBootSec=1min
OnUnitActiveSec=1min

[Install]
WantedBy=timers.target
```

Docker: use `restart: unless-stopped` and a healthcheck:

```yaml
services:
  yedbot:
    build: .
    restart: unless-stopped
    environment:
      YED_OPEN: "0"
    ports:
      - "127.0.0.1:8765:8765"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=5)"]
      interval: 30s
      timeout: 10s
      retries: 3
```

Docker restarts the container when the process exits. A failing healthcheck marks it unhealthy; use an orchestrator or a restart policy that acts on unhealthy containers if you need health-based restarts.
