"""Simple alerts by Telegram or ntfy.

Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID, or NTFY_URL (and optional
NTFY_TOKEN). When nothing is configured, alerts are disabled and do nothing.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.request

from .timeutil import et_date_str

TIMEOUT_SECONDS = 5
_last_daily_loss_day: str | None = None


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def telegram_config() -> tuple[str, str] | None:
    token = _env("TELEGRAM_BOT_TOKEN")
    chat_id = _env("TELEGRAM_CHAT_ID")
    if token and chat_id:
        return token, chat_id
    return None


def ntfy_config() -> tuple[str, str] | None:
    url = _env("NTFY_URL")
    if url:
        return url, _env("NTFY_TOKEN")
    return None


def is_enabled() -> bool:
    return telegram_config() is not None or ntfy_config() is not None


def _post(url: str, data: bytes, headers: dict[str, str]) -> bool:
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return 200 <= response.status < 300
    except Exception:  # noqa: BLE001
        return False


def send(text: str, *, title: str = "YEDBot", priority: str = "default") -> bool:
    """Send one message now. Returns False when disabled or on error."""
    text = str(text).strip()
    if not text:
        return False
    telegram = telegram_config()
    if telegram is not None:
        token, chat_id = telegram
        payload = json.dumps(
            {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        ).encode("utf-8")
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        return _post(url, payload, {"Content-Type": "application/json"})
    ntfy = ntfy_config()
    if ntfy is not None:
        url, token = ntfy
        headers = {
            "Title": title,
            "Priority": priority,
            "Content-Type": "text/plain; charset=utf-8",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return _post(url, text.encode("utf-8"), headers)
    return False


def alert(text: str, *, title: str = "YEDBot", priority: str = "default") -> None:
    """Send in a background thread so the engine loop never waits on the network."""
    if not is_enabled():
        return
    threading.Thread(
        target=send,
        args=(text,),
        kwargs={"title": title, "priority": priority},
        daemon=True,
    ).start()


def format_event(
    level: str, category: str, message: str
) -> tuple[str, str, str] | None:
    """Return (kind, text, priority) for events that should alert, else None."""
    text = str(message or "").strip()
    if not text:
        return None
    if category == "execution" and text.startswith("Entrada ejecutada"):
        return "entry", f"ENTRY: {text}", "default"
    if category == "trade" and text.startswith("Operación cerrada"):
        priority = "default" if level == "SUCCESS" else "high"
        return "exit", f"EXIT: {text}", priority
    if category == "system" and text == "Motor detenido":
        return "stop", f"STOP: {text}", "high"
    if category == "data" and text.startswith("Fin de los datos disponibles"):
        return "stop", f"STOP: {text}", "high"
    if category == "risk" and text.startswith("PARADA DE EMERGENCIA"):
        return "emergency", f"EMERGENCY: {text}", "urgent"
    if category == "risk" and "Límite de pérdida diaria alcanzado" in text:
        return "daily_loss", f"DAILY LOSS LIMIT: {text}", "high"
    if level == "ERROR" and category in ("engine", "data", "system", "config"):
        return "error", f"ERROR: {text}", "high"
    return None


def event(level: str, category: str, message: str) -> None:
    """Send an alert for engine events that matter. Never raises."""
    global _last_daily_loss_day
    try:
        formatted = format_event(level, category, message)
        if formatted is None:
            return
        kind, text, priority = formatted
        if kind == "daily_loss":
            today = et_date_str(int(time.time()))
            if _last_daily_loss_day == today:
                return
            _last_daily_loss_day = today
        alert(text, priority=priority)
    except Exception:  # noqa: BLE001
        pass


def reset() -> None:
    """Forget in-memory state. Used by tests."""
    global _last_daily_loss_day
    _last_daily_loss_day = None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    message = " ".join(args).strip() or "YEDBot test alert"
    if not is_enabled():
        print("alerts disabled: set TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID or NTFY_URL")
        return 1
    ok = send(message, title="YEDBot test")
    print("sent" if ok else "failed")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
