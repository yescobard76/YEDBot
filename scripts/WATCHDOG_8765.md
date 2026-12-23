# Watchdog 8765

`scripts/watchdog_8765.ps1` checks `GET http://127.0.0.1:8765/api/health` every 15 seconds.
If 3 checks fail in a row, it stops the old server process (only if it is `python`) and starts `run.py` again, hidden, with `YED_OPEN=0`.
It logs to `logs/watchdog_8765.log` and shows no popups or windows.

Install the scheduled task (starts at logon, hidden):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup_watchdog_8765.ps1"
```

Run once:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\watchdog_8765.ps1" -Once
```

Stop the watchdog: create `logs\watchdog_8765.stop`.
Stop the task: `Stop-ScheduledTask -TaskName "YEDBot-8765-Watchdog"`.

Full options, logs, backup and alerts: [docs/OPS.md](../docs/OPS.md).
