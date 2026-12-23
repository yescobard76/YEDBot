# Seguridad de YEDBot

Guía corta de qué protege el servidor, qué no protege y cómo abrirlo desde el teléfono sin regalar el bot.

## Resumen

- Por defecto el servidor escucha solo en `127.0.0.1:8765` y **no pide login**. Así solo entra tu PC.
- Si lo abres a tu teléfono, activa el login y usa **Tailscale Serve** (HTTPS privado).
- Quien entra a la API puede operar el bot: iniciar, parar, emergencia, configuración, backtests y actualización.
- El dashboard (`/`) es público a propósito para mostrar la pantalla de login. No tiene datos ni secretos.

## Qué protege el código

### Login

- Dos formas: token (`YED_AUTH_TOKEN`, cabecera `Authorization: Bearer ...`) o usuario y clave (`YED_AUTH_USER` + `YED_AUTH_PASSWORD`, HTTP Basic).
- Si las dos están activas, las dos funcionan. Si no hay ninguna, el login está apagado.
- Las variables se leen del entorno en cada petición. No se guardan en el repo ni en `config.json`.
- La comparación de token, usuario y clave usa `secrets.compare_digest` (tiempo constante).
- Cuando el login está activo, lo exigen:
  - todas las rutas `/api` (incluye `/api/status`, `/api/health`, `/api/config`, `/api/update/*`);
  - el WebSocket `/api/ws`;
  - `/docs`, `/redoc`, `/openapi.json` y `/docs/oauth2-redirect`.
- El WebSocket acepta `?token=` o `?auth=` porque el navegador no deja mandar cabeceras en un WebSocket. También acepta `Authorization` si el cliente lo manda.
- Los logs de uvicorn reemplazan `?token=` y `?auth=` por `[redacted]`. Así el token no queda escrito en `logs/` ni en la consola.
- Para HTTP normal conviene mandar la cabecera `Authorization`. El token en la URL puede quedar en el historial del navegador o en logs de un proxy.

### Host y Origin

- El servidor rechaza peticiones con un `Host` desconocido (403). Esto frena DNS rebinding contra `127.0.0.1`.
- También rechaza peticiones con `Origin` de otro sitio (403) y cierra el WebSocket cruzado (código 1008). Esto frena CSRF y WebSocket hijacking cuando el login está apagado.
- Hosts permitidos por defecto: `localhost`, `127.0.0.1`, `[::1]`, cualquier IP literal, `*.ts.net` y lo que pongas en `YED_ALLOWED_HOSTS` (lista separada por comas).
- Orígenes permitidos: el mismo host de la petición, `http://localhost:5173`, `http://127.0.0.1:5173` (Vite) y lo que pongas en `YED_ALLOWED_ORIGINS`.
- Si usas Cloudflare Tunnel con un dominio propio (por ejemplo `yed.example.com`), agrega ese dominio a `YED_ALLOWED_HOSTS`. Si no, la API responde 403.

### Cabeceras

Todas las respuestas llevan:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY` y `Content-Security-Policy: frame-ancestors 'none'` (no se puede meter el dashboard en un iframe)
- `Referrer-Policy: no-referrer` (no filtra URLs con token al salir a otro sitio)
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`

### Validación de entrada

- Configuración y backtests se validan con Pydantic antes de aplicarse. Un valor inválido no llega al motor.
- Límites: `days` entre 3 y 250; `label` hasta 200 caracteres; `hypothesis_id` hasta 120; `idempotency_key` hasta 128; `reason` de emergencia hasta 500; presets hasta 25; métricas de comparación hasta 15; eventos entre 1 y 1000.
- Fechas inválidas en `/api/trades` y `/api/trades/export.csv` devuelven 400 (antes daban 500).
- Las consultas SQL usan parámetros (`?`). No se concatena texto de la petición en el SQL.
- El diario de trades limita notas (5000), captura (2000) y etiquetas (20 de 40). Bloquea `javascript:`, `data:` y `vbscript:` en la captura.
- `/api/data/validate` exige que la ruta exista, termine en `.csv` y sea un archivo. `server/market/csv_data.py` solo abre la ruta indicada; no arma rutas con el contenido del CSV.

### Archivos y secretos

- `.env`, `.env.local`, `*.pem`, `*.key`, `*.ppk`, `.ssh/` y `rclone.conf` están en `.gitignore`.
- `.env.example` solo tiene placeholders. No hay secretos en el repo.
- `data/config.json` y los perfiles versionados no guardan claves de broker.
- La API no escribe archivos con rutas de la petición. Solo guarda backups de SQLite en `backups/` al reiniciar estadísticas con `archive=true`.
- `feed.csv_path` y `news.calendar_path` son rutas locales que elige el dueño. La API las lee, no las escribe.

### Dependencias

Revisado el 2026-12-23:

- `pip-audit -r requirements.txt`: 0 vulnerabilidades conocidas.
- `npm audit --omit=dev` (frontend en runtime): 0 vulnerabilidades.
- `npm audit` completo: avisos en dependencias de desarrollo (`vitest`/`tinypool`, `vite`/`esbuild`, `jsdom`/`parse5`). Arreglarlos pide actualizar versiones fuera del rango fijado (`vitest` 5, `jsdom` 31, `vite` 5.4.21). No se aplicó `npm audit fix --force` para no romper los tests. Revisar en un PR aparte de dependencias.

## Qué NO protege

- **Sin login activo, cualquiera que llegue al puerto puede operar el bot.** Por defecto solo escucha en `127.0.0.1`, pero si pones `YED_HOST=0.0.0.0` queda abierto en tu red local. `run.py` avisa cuando pasa.
- **No hay HTTPS propio.** Tailscale Serve y Cloudflare Tunnel ponen HTTPS. Si expones HTTP directo, el token viaja en claro.
- **No hay límite de intentos de login.** Usa un token largo (`secrets.token_urlsafe(32)`) y Tailscale privado.
- **El navegador guarda el login en `localStorage`** (token o usuario/clave Basic en base64). Usa dispositivos de confianza y pulsa **Salir** en equipos compartidos.
- **Quien tiene el token es dueño total.** Puede cambiar la configuración, iniciar o parar el motor, borrar estadísticas, lanzar backtests y aplicar actualizaciones (`/api/update/apply` hace `git pull --ff-only`).
- **Rutas CSV y calendario.** Con acceso a la API se puede validar cualquier `.csv` legible por tu usuario de Windows y apuntar el feed a él. No lee otros formatos ni escribe archivos.
- **`scripts/public_gateway.py`** es un script viejo, sin documentar, con su propio Basic y credenciales en `.git/public-gateway.json`. No hace falta para Tailscale y no se recomienda.
- **Acceso físico o a tus cuentas.** Si alguien usa tu PC desbloqueada o entra a tu cuenta de Windows o Tailscale, no hay defensa posible.

## Cómo exponerlo seguro (Tailscale)

1. Genera un token largo:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. Actívalo antes de arrancar:

   ```powershell
   $env:YED_AUTH_TOKEN = "PEGA_TU_TOKEN_AQUI"
   python run.py
   ```

   Para que quede después de reiniciar: `setx YED_AUTH_TOKEN "PEGA_TU_TOKEN_AQUI"` y abre una terminal nueva.

   También puedes usar usuario y clave:

   ```powershell
   $env:YED_AUTH_USER = "yoanis"
   $env:YED_AUTH_PASSWORD = "UNA_CLAVE_LARGA"
   python run.py
   ```

3. Deja el servidor en `127.0.0.1:8765` (el valor por defecto). No pongas `YED_HOST=0.0.0.0`.
4. Instala Tailscale en la PC y en el teléfono. Entra con la misma cuenta.
5. En la PC:

   ```powershell
   tailscale serve --bg 8765
   tailscale serve status
   ```

   Te da una URL tipo `https://tu-pc.tu-tailnet.ts.net`. Ábrela en el teléfono, inicia sesión y agrégala a la pantalla de inicio.
6. No uses `tailscale funnel`: abre el dashboard a internet. No abras el puerto 8765 en el router.
7. Si usas un dominio propio de Tailscale o Cloudflare Tunnel con Access, agrega el dominio antes de arrancar:

   ```powershell
   $env:YED_ALLOWED_HOSTS = "yed.example.com"
   ```

   En Cloudflare, deja **Protect with Access** activo con una regla para tu email.
8. Para apagar el acceso remoto:

   ```powershell
   tailscale serve --https=443 off
   ```

   o `tailscale serve reset`.

9. Watchdog: si el login está activo, pasa el token en la URL de health. El log lo redacta:

   ```powershell
   .\scripts\watchdog_8765.ps1 -HealthUrl "http://127.0.0.1:8765/api/health?token=TU_TOKEN"
   ```

## Modelo de amenaza en palabras simples

**Qué quiero proteger:** el control del bot (iniciar, parar, emergencia), la configuración, el historial de operaciones y los archivos de la PC.

**De quién me protejo:**

- De una página web maliciosa abierta en mi navegador. No puede llamar a la API ni abrir el WebSocket del bot por su cuenta (Host/Origin lo bloquean).
- De alguien en mi red local o en internet que encuentre el puerto abierto. Sin login no entra; con login necesita el token.
- De alguien que pruebe claves débiles. Por eso el token es largo y Tailscale deja el servicio dentro de mi red privada.

**De quién no me protejo:** de alguien que use mi PC desbloqueada, que entre a mi cuenta de Windows o Tailscale, o que lea mi token.

**Por qué Tailscale Serve:** solo entran los dispositivos de mi red Tailscale, el tráfico va con HTTPS y no abro ningún puerto en el router.

## Variables de entorno

| Variable | Para qué sirve |
|---|---|
| `YED_AUTH_TOKEN` | Token Bearer. Si está, el login se activa. |
| `YED_AUTH_USER` + `YED_AUTH_PASSWORD` | Login HTTP Basic. Hacen falta las dos. |
| `YED_ALLOWED_HOSTS` | Dominios extra permitidos en `Host`, separados por coma (Cloudflare Tunnel, dominio propio). |
| `YED_ALLOWED_ORIGINS` | Orígenes extra permitidos en `Origin`, separados por coma (solo si sirves el frontend desde otro origen). |
| `YED_HOST` | Interfaz donde escucha el servidor. Por defecto `127.0.0.1`. No uses `0.0.0.0`. |
| `YED_PORT` | Puerto del servidor. Por defecto `8765`. |

## Cómo se revisó

- Revisión manual de `server/api.py`, `server/config.py`, `server/main.py`, `server/security.py`, `server/db.py`, `server/market/csv_data.py`, `server/update.py`, `server/notify.py`, `server/experiments.py`, `server/validation.py`, `server/reset.py`, `run.py` y `scripts/public_gateway.py`.
- Tests nuevos en `tests/test_security.py`: login en docs, redacción de logs, Host/Origin en HTTP y WebSocket, cabeceras, fechas inválidas, límites de entrada y aviso de `run.py`.
- Prueba real con uvicorn: `/docs` y `/api/status` dan 401 sin token, 200 con token; Host/Origin falsos dan 403; el log muestra `token=[redacted]`.
- `python -m pytest -q` y `cd frontend && npm ci && npm test && npm run build` en verde.
