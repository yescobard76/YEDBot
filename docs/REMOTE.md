# Remote access from the phone

How to open the dashboard from your phone without opening router ports.

The server stays on `127.0.0.1` (the default). Never set `YED_HOST=0.0.0.0` and never forward port 8765 on the router.

## 1. Turn on login first

Login is off by default (local use only). Set one of these before `python run.py`:

- Token (recommended):

  ```powershell
  $env:YED_AUTH_TOKEN = "a-long-random-secret"
  python run.py
  ```

- User and password (HTTP Basic):

  ```powershell
  $env:YED_AUTH_USER = "yoanis"
  $env:YED_AUTH_PASSWORD = "a-long-random-secret"
  python run.py
  ```

If both are set, both work. If neither is set, auth is off.

Generate a strong token:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

To keep the variables after a reboot, use `setx YED_AUTH_TOKEN "..."` (open a new terminal after).

When auth is on, every `/api` endpoint needs it (status, config, start/stop, emergency, health, WebSocket). `/docs`, `/redoc` and `/openapi.json` also need it. The dashboard shows a login screen and stores the login in the browser. Use **Salir** to log out.

The server rejects unknown `Host` and cross-site `Origin` headers (403). It allows `localhost`, IP addresses, `*.ts.net` and anything in `YED_ALLOWED_HOSTS`. Query tokens (`?token=`, `?auth=`) are replaced with `[redacted]` in the server logs. Prefer the `Authorization` header for normal HTTP calls.

Health check with auth:

```bash
curl -H "Authorization: Bearer $YED_AUTH_TOKEN" http://127.0.0.1:8765/api/health
```

The watchdog (`scripts/watchdog_8765.ps1`) calls `/api/health` without headers. If auth is on, pass credentials in the URL:

- Token: `-HealthUrl "http://127.0.0.1:8765/api/health?token=YOUR_TOKEN"`
- Basic: `-HealthUrl "http://127.0.0.1:8765/api/health?auth=BASE64_OF_USER_COLON_PASSWORD"`

## 2. Option A: Tailscale Serve (private HTTPS)

Best option. Only devices in your Tailscale network can reach it. No public URL.

1. Install Tailscale on the PC and on the phone. Sign in with the same account.
2. On the PC, run:

   ```powershell
   tailscale serve --bg 8765
   ```

   This proxies `http://127.0.0.1:8765` over HTTPS inside your tailnet. The first time, Tailscale may ask you to enable HTTPS for the tailnet.
3. Check the URL and status:

   ```powershell
   tailscale serve status
   ```

   The URL looks like `https://your-pc.your-tailnet.ts.net`.
4. On the phone, open that URL in the browser. Log in. Then install it on the home screen (see below).

Turn it off:

```powershell
tailscale serve --https=443 off
```

or reset all Serve config:

```powershell
tailscale serve reset
```

Do not use `tailscale funnel`: Funnel opens the dashboard to the public internet.

If your tailnet uses a custom domain (not `*.ts.net`), add it before starting the server:

```powershell
$env:YED_ALLOWED_HOSTS = "your-pc.your-domain.com"
```

## 3. Option B: Cloudflare Tunnel with Access

Use this if you do not use Tailscale. You need a domain on Cloudflare.

1. Install `cloudflared` on the PC.
2. Before starting the server, allow your public hostname:

   ```powershell
   $env:YED_ALLOWED_HOSTS = "yed.example.com"
   ```

3. Log in and create a tunnel:

   ```powershell
   cloudflared tunnel login
   cloudflared tunnel create yedbot
   ```

4. Create `%USERPROFILE%\.cloudflared\config.yml`:

   ```yaml
   tunnel: yedbot
   credentials-file: C:\Users\<you>\.cloudflared\<tunnel-id>.json
   ingress:
     - hostname: yed.example.com
       service: http://127.0.0.1:8765
     - service: http_status:404
   ```

5. Point a DNS name to the tunnel and run it:

   ```powershell
   cloudflared tunnel route dns yedbot yed.example.com
   cloudflared tunnel run yedbot
   ```

6. In the Cloudflare dashboard, go to **Zero Trust > Access > Applications** and add a self-hosted application for `yed.example.com`. Add an Allow policy for your email only (one-time PIN or your login provider).
7. In the tunnel settings, turn on **Protect with Access** so `cloudflared` checks the Access token before forwarding to `127.0.0.1:8765`.
8. On the phone, open `https://yed.example.com`. Log in with Access, then with the dashboard login.

Keep the tunnel service URL on `http://127.0.0.1:8765`. Never point it at `0.0.0.0`.

## 4. Install on the phone home screen (PWA)

The dashboard has a web manifest and icons, so it installs like an app. It needs HTTPS (Tailscale Serve and Cloudflare Tunnel give HTTPS) or `localhost`.

- Android (Chrome): open the dashboard, menu, **Install app** or **Add to Home screen**.
- iPhone (Safari): open the dashboard, **Share**, **Add to Home Screen**.

The app opens full screen (`display: standalone`) with the YEDBot icon.

## Checklist

- Login is on (`YED_AUTH_TOKEN` or `YED_AUTH_USER` + `YED_AUTH_PASSWORD`).
- Server listens on `127.0.0.1` only (`YED_HOST` not set to `0.0.0.0`).
- No port forwarding on the router.
- Tailscale Serve (private) or Cloudflare Tunnel with Access (public hostname protected by Access).
- Custom domain added to `YED_ALLOWED_HOSTS` (Cloudflare Tunnel or custom tailnet domain).
- Watchdog health URL includes the token or basic query if auth is on.
- Log out on phones you do not use.
- Full checklist in [SEGURIDAD.md](SEGURIDAD.md).
