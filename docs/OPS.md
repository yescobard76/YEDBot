# Operación

Cómo mantener YEDBot en el día a día: health check, watchdog, backup de la base y alertas.

## Health check

`GET /api/health` devuelve JSON y comprueba:

- estado del motor y hora/edad de la última vela;
- que la base se pueda leer y escribir;
- espacio libre en el disco de la base.

HTTP 200 cuando `status` es `ok`; HTTP 503 cuando es `degraded`.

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

- `engine.status` es `running`, `paused` o `stopped`. Un motor detenido no es un error: el
  servidor está sano y el motor está en reposo.
- `engine.last_candle_age_sec` es la edad de la última vela. Con replay/CSV puede ser
  grande porque los datos son históricos.
- `engine.last_tick_age_sec` es el tiempo real desde que el motor procesó la última vela.
  Si el motor está `running` y supera `YED_HEALTH_STALE_SEC` (180 por defecto), el health
  pasa a `degraded`.
- `db.writable` se comprueba con una escritura real (`PRAGMA user_version` con su valor
  actual).
- `disk.ok` es falso cuando el espacio libre baja de `YED_HEALTH_MIN_FREE_MB` (500 MB por
  defecto).

Variables de entorno:

- `YED_HEALTH_STALE_SEC` (180 por defecto)
- `YED_HEALTH_MIN_FREE_MB` (500 por defecto)

## Salud del sistema

`GET /api/system/status` devuelve, solo lectura, la versión y el commit local, el tiempo
activo del servidor, la versión de Python, el estado del motor, el tipo de datos, la última
vela, el tamaño de la base y de la carpeta de datos, el disco libre y si hay actualización
disponible. Usa la caché de `server/update.py`, así que no consulta GitHub en cada llamada.

El dashboard lo muestra en **Configuración → Avanzado → Salud del sistema**, con puntos
verdes o ámbar y un botón **Actualizar** para volver a consultar.

## Watchdog (Windows)

`scripts/watchdog_8765.ps1` consulta `GET http://127.0.0.1:8765/api/health` cada 15
segundos. Si fallan 3 comprobaciones seguidas, para el proceso viejo del servidor (solo si
es `python`) y arranca `run.py` otra vez, oculto y con `YED_OPEN=0`. Escribe en
`logs/watchdog_8765.log` y no muestra ventanas ni popups.

Ejecutar una vez (comprueba y reinicia si hace falta):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\watchdog_8765.ps1" -Once
```

Ejecutar en bucle:

```powershell
powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "scripts\watchdog_8765.ps1"
```

Opciones: `-HealthUrl`, `-Port`, `-RepoRoot`, `-PythonPath`, `-ServerScript`,
`-IntervalSeconds`, `-FailureThreshold`, `-StartTimeoutSeconds`, `-MaxRestartsPerHour`,
`-LogPath`, `-StopFile`, `-Once`, `-DryRun`.

Parar el watchdog: crea `logs\watchdog_8765.stop`. Bórralo para permitir reinicios otra vez.
Parar la tarea del watchdog: `Stop-ScheduledTask -TaskName "YEDBot-8765-Watchdog"`.

Instalar como tarea programada (arranca al iniciar sesión, oculto, reinicia si falla):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup_watchdog_8765.ps1"
```

Quitarla:

```powershell
Unregister-ScheduledTask -TaskName "YEDBot-8765-Watchdog" -Confirm:$false
```

La tarea corre como el usuario actual al iniciar sesión. Si cierras sesión, Windows la
para. Para operar 24/7 sin sesión abierta, usa un servicio de Windows o systemd/Docker en
un servidor.

## Backup

`scripts/backup_db.py` hace una copia segura de la base SQLite con la API de backup de
SQLite, comprueba la copia con `PRAGMA integrity_check`, borra backups con más de
`--keep-days` días (14 por defecto) y puede copiar el backup a otra carpeta.

```bash
python scripts/backup_db.py
python scripts/backup_db.py --keep-days 14 --copy-to "D:/Backups/yedbot"
python scripts/backup_db.py --db data/yedbot.db --out-dir backups/db
```

Por defecto: base de `server.config.DB_PATH` (respeta `YED_PROFILE_DIR`, `YED_CONFIG_PATH`
y `YED_DB_PATH`), salida en `backups/db/yedbot_<UTC timestamp>.db`.

Tarea programada diaria (Windows, 21:00):

```powershell
$python = (Get-Command python.exe).Source
$action = New-ScheduledTaskAction -Execute $python -Argument 'scripts\backup_db.py --keep-days 14 --copy-to "D:\Backups\yedbot"' -WorkingDirectory "C:\path\to\yedbot"
$trigger = New-ScheduledTaskTrigger -Daily -At 21:00
Register-ScheduledTask -TaskName "YEDBot-Backup" -Action $action -Trigger $trigger
```

Usa una carpeta fuera del PC (OneDrive, Google Drive, carpeta de red) para `--copy-to`.

### Copia de la configuración (dashboard)

En **Configuración → Avanzado → Copia de seguridad**:

- **Descargar copia** (`GET /api/backup/download`) devuelve un ZIP
  `yedbot-backup-YYYYMMDD-HHMM.zip` con `config.json`, `notify.json` (si existe) y
  `manifest.json` (versión, fecha UTC y lista de archivos). No incluye la base ni los logs.
- **Restaurar copia** (`POST /api/backup/restore`, multipart campo `file`) valida el ZIP
  antes de escribir: solo acepta `config.json`, `notify.json` y `manifest.json`, rechaza
  rutas y archivos desconocidos o demasiado grandes, y exige que `config.json` pase la
  validación de `Settings`. Guarda la configuración actual como
  `data/config.json.bak-<fecha>` y luego escribe los archivos nuevos. Reinicia la app
  después de restaurar.

Restaurar la base SQLite:

1. Para el bot y el watchdog (crea antes `logs\watchdog_8765.stop`).
2. Copia el archivo de backup sobre `data/yedbot.db`.
3. Borra `data/yedbot.db-wal` y `data/yedbot.db-shm` si existen.
4. Arranca el bot otra vez.

## Alertas

`server/notify.py` envía alertas al entrar, salir, parar, tocar el límite de pérdida diaria
y ante errores. Se puede configurar desde el dashboard en **Configuración → Avanzado →
Notificaciones** (ver [NOTIFICACIONES.md](NOTIFICACIONES.md)); si no hay configuración
guardada, se usan las variables de entorno. Está apagado si no hay nada configurado.

Telegram:

```text
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
```

ntfy:

```text
NTFY_URL=https://ntfy.sh/my-secret-topic
NTFY_TOKEN=tk_...   # opcional, para temas protegidos
```

Si están las dos, se usa Telegram. Prueba:

```bash
python -m server.notify "test alert"
```

Eventos:

- entrada: `Entrada ejecutada ...`
- salida: `Operación cerrada ...`
- parada: `Motor detenido` o `Fin de los datos disponibles`
- límite de pérdida diaria: `Límite de pérdida diaria alcanzado` (una alerta por día)
- errores: eventos `ERROR` del motor, datos, sistema o configuración
- parada de emergencia: `PARADA DE EMERGENCIA`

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

Para reinicios por health check, añade un timer que llame al endpoint de health y reinicie
el servicio si falla:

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

Docker: usa `restart: unless-stopped` y un healthcheck:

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

Docker reinicia el contenedor cuando el proceso termina. Un healthcheck fallido lo marca
como unhealthy; si necesitas reinicios por health, usa un orquestador o una política que
actúe sobre contenedores unhealthy.
