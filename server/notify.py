"""Avisos externos por Telegram o ntfy.

La configuración se guarda en ``data/notify.json`` (ignorado por git) y se
puede editar desde el dashboard. Si no hay configuración guardada, se usan las
variables de entorno ``TELEGRAM_BOT_TOKEN`` + ``TELEGRAM_CHAT_ID`` o
``NTFY_URL`` (+ ``NTFY_TOKEN``). Sin nada configurado, los avisos quedan
apagados y no hacen nada.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field

from .config import BASE_DIR, CONFIG_PATH
from .timeutil import et_date_str

TIMEOUT_SECONDS = 5
MASK = "••••"
TEST_MESSAGE = "Mensaje de prueba de YEDBot. Si lo ves, las notificaciones funcionan."

Provider = Literal["off", "telegram", "ntfy"]
EventKind = Literal["entry", "exit", "stop", "emergency", "daily_loss", "error"]
EVENT_KINDS: tuple[EventKind, ...] = (
    "entry",
    "exit",
    "stop",
    "emergency",
    "daily_loss",
    "error",
)

_last_daily_loss_day: str | None = None


def _notify_path() -> Path:
    raw = os.environ.get("YED_NOTIFY_PATH", "").strip()
    if raw:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = BASE_DIR / path
        return path.resolve()
    return CONFIG_PATH.parent / "notify.json"


NOTIFY_PATH = _notify_path()


class NotifyConfig(BaseModel):
    """Configuración local de notificaciones. Los secretos nunca salen en claro."""

    provider: Provider = "off"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    ntfy_url: str = ""
    ntfy_token: str = ""
    events: list[EventKind] = Field(default_factory=lambda: list(EVENT_KINDS))


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _env_telegram() -> tuple[str, str] | None:
    token = _env("TELEGRAM_BOT_TOKEN")
    chat_id = _env("TELEGRAM_CHAT_ID")
    if token and chat_id:
        return token, chat_id
    return None


def _env_ntfy() -> tuple[str, str] | None:
    url = _env("NTFY_URL")
    if url:
        return url, _env("NTFY_TOKEN")
    return None


def mask_secret(value: str) -> str:
    """Muestra solo los últimos 4 caracteres de un secreto."""
    text = (value or "").strip()
    if not text:
        return ""
    if len(text) <= 4:
        return MASK
    return f"{MASK}{text[-4:]}"


def load_config() -> NotifyConfig | None:
    """Lee la configuración guardada; None si no existe o está corrupta."""
    try:
        raw = json.loads(NOTIFY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        return NotifyConfig.model_validate(raw)
    except Exception:
        return None


def save_config(config: NotifyConfig) -> None:
    """Guarda la configuración de forma atómica en ``NOTIFY_PATH``."""
    NOTIFY_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(
        dir=str(NOTIFY_PATH.parent), prefix=".notify-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(config.model_dump_json(indent=2))
        if os.name != "nt":
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
        os.replace(tmp, NOTIFY_PATH)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def telegram_config() -> tuple[str, str] | None:
    saved = load_config()
    if saved is not None:
        if saved.provider != "telegram":
            return None
        token = saved.telegram_bot_token or _env("TELEGRAM_BOT_TOKEN")
        chat_id = saved.telegram_chat_id or _env("TELEGRAM_CHAT_ID")
        if token and chat_id:
            return token, chat_id
        return None
    return _env_telegram()


def ntfy_config() -> tuple[str, str] | None:
    saved = load_config()
    if saved is not None:
        if saved.provider != "ntfy":
            return None
        url = saved.ntfy_url or _env("NTFY_URL")
        if url:
            return url, saved.ntfy_token or _env("NTFY_TOKEN")
        return None
    return _env_ntfy()


def selected_provider() -> Provider:
    """Proveedor elegido: el guardado o, si no hay archivo, el de entorno."""
    saved = load_config()
    if saved is not None:
        return saved.provider
    if _env_telegram() is not None:
        return "telegram"
    if _env_ntfy() is not None:
        return "ntfy"
    return "off"


def is_enabled() -> bool:
    return telegram_config() is not None or ntfy_config() is not None


def config_source() -> str:
    saved = load_config()
    if saved is not None:
        if saved.provider == "off":
            return "none"
        return "config" if is_enabled() else "none"
    return "env" if is_enabled() else "none"


def _selected_events(saved: NotifyConfig | None) -> list[EventKind]:
    if saved is None:
        return list(EVENT_KINDS)
    return [kind for kind in EVENT_KINDS if kind in saved.events]


def is_event_enabled(kind: str) -> bool:
    """Indica si un tipo de evento debe enviarse como aviso externo."""
    if kind not in EVENT_KINDS:
        return False
    saved = load_config()
    if saved is None:
        return True
    return kind in saved.events


def status() -> dict:
    """Estado público de las notificaciones, con los tokens enmascarados."""
    saved = load_config()
    provider = selected_provider()
    enabled = is_enabled()
    tg_token = (saved.telegram_bot_token if saved else "") or _env("TELEGRAM_BOT_TOKEN")
    tg_chat = (saved.telegram_chat_id if saved else "") or _env("TELEGRAM_CHAT_ID")
    ntfy_url = (saved.ntfy_url if saved else "") or _env("NTFY_URL")
    ntfy_token = (saved.ntfy_token if saved else "") or _env("NTFY_TOKEN")
    return {
        "enabled": enabled,
        "provider": provider,
        "configured": enabled,
        "source": config_source(),
        "events": _selected_events(saved),
        "telegram": {
            "configured": bool(tg_token and tg_chat),
            "chat_id": tg_chat,
            "token_masked": mask_secret(tg_token),
            "token_set": bool(tg_token),
        },
        "ntfy": {
            "configured": bool(ntfy_url),
            "url": ntfy_url,
            "token_masked": mask_secret(ntfy_token),
            "token_set": bool(ntfy_token),
        },
    }


def _provider(value: str) -> Provider:
    choice = (value or "").strip().lower()
    if choice == "off":
        return "off"
    if choice == "telegram":
        return "telegram"
    if choice == "ntfy":
        return "ntfy"
    raise ValueError("Proveedor no válido. Usa off, telegram o ntfy.")


def _clean_secret(value: str, current: str) -> str:
    text = (value or "").strip()
    if not text or text.startswith(MASK):
        return current
    return text


def _clean_events(events: list[str] | None, current: list[EventKind]) -> list[EventKind]:
    if events is None:
        return [kind for kind in EVENT_KINDS if kind in current]
    chosen: set[str] = set()
    for raw in events:
        kind = str(raw).strip().lower()
        if kind not in EVENT_KINDS:
            raise ValueError(
                f"Evento de notificación no válido: {raw}. "
                f"Usa: {', '.join(EVENT_KINDS)}."
            )
        chosen.add(kind)
    return [kind for kind in EVENT_KINDS if kind in chosen]


def save_provider_config(
    provider: str,
    *,
    telegram_bot_token: str = "",
    telegram_chat_id: str = "",
    ntfy_url: str = "",
    ntfy_token: str = "",
    events: list[str] | None = None,
) -> NotifyConfig:
    """Valida y guarda la configuración. Lanza ValueError con un mensaje claro."""
    choice = _provider(provider)
    current = load_config() or NotifyConfig()
    token = _clean_secret(telegram_bot_token, current.telegram_bot_token)
    chat_id = (telegram_chat_id or "").strip() or current.telegram_chat_id
    url = (ntfy_url or "").strip() or current.ntfy_url
    ntfy_secret = _clean_secret(ntfy_token, current.ntfy_token)
    selected_events = _clean_events(events, current.events)
    if choice == "telegram":
        if not (token or _env("TELEGRAM_BOT_TOKEN")):
            raise ValueError("Falta el token del bot de Telegram.")
        if not (chat_id or _env("TELEGRAM_CHAT_ID")):
            raise ValueError("Falta el chat ID de Telegram.")
    elif choice == "ntfy":
        effective_url = url or _env("NTFY_URL")
        if not effective_url:
            raise ValueError("Falta la URL de ntfy.")
        parsed = urlsplit(effective_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("La URL de ntfy debe empezar por http:// o https://.")
    config = NotifyConfig(
        provider=choice,
        telegram_bot_token=token,
        telegram_chat_id=chat_id,
        ntfy_url=url,
        ntfy_token=ntfy_secret,
        events=selected_events,
    )
    save_config(config)
    return config


def _post(
    url: str, data: bytes, headers: dict[str, str], *, provider: str = ""
) -> tuple[bool, str | None]:
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            if 200 <= response.status < 300:
                return True, None
            return False, f"El servidor respondió HTTP {response.status}."
    except urllib.error.HTTPError as exc:
        code = int(exc.code)
        if provider == "telegram" and code in (401, 403, 404):
            return False, "Telegram rechazó el token o el chat. Revisa los datos."
        if provider == "telegram" and code == 400:
            return False, "Telegram rechazó el mensaje. Revisa el chat ID."
        if provider == "ntfy" and code in (401, 403):
            return False, "ntfy rechazó el token. Revisa el token del tema."
        return False, f"El servidor respondió HTTP {code}."
    except OSError:
        return False, "No se pudo conectar con el servidor. Revisa la URL y tu conexión."
    except Exception:
        return False, "No se pudo enviar el mensaje."


def send_detailed(
    text: str, *, title: str = "YEDBot", priority: str = "default"
) -> tuple[bool, str | None]:
    """Envía un mensaje ahora. Devuelve (ok, error) sin incluir secretos."""
    text = str(text).strip()
    if not text:
        return False, "El mensaje está vacío."
    telegram = telegram_config()
    if telegram is not None:
        token, chat_id = telegram
        payload = json.dumps(
            {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        ).encode("utf-8")
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        return _post(
            url, payload, {"Content-Type": "application/json"}, provider="telegram"
        )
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
        return _post(url, text.encode("utf-8"), headers, provider="ntfy")
    return False, "Las notificaciones están apagadas o incompletas."


def send(text: str, *, title: str = "YEDBot", priority: str = "default") -> bool:
    """Envía un mensaje ahora. Devuelve False si está apagado o falla."""
    return send_detailed(text, title=title, priority=priority)[0]


def send_test() -> tuple[bool, str | None]:
    """Envía el mensaje de prueba con la configuración activa."""
    return send_detailed(TEST_MESSAGE, title="YEDBot prueba")


def alert(text: str, *, title: str = "YEDBot", priority: str = "default") -> None:
    """Envía en un hilo aparte para que el motor nunca espere a la red."""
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
    """Devuelve (kind, text, priority) para eventos que deben avisar; si no, None."""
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
    """Envía un aviso para eventos del motor que importan. Nunca lanza error."""
    global _last_daily_loss_day
    try:
        formatted = format_event(level, category, message)
        if formatted is None:
            return
        kind, text, priority = formatted
        if not is_event_enabled(kind):
            return
        if kind == "daily_loss":
            today = et_date_str(int(time.time()))
            if _last_daily_loss_day == today:
                return
            _last_daily_loss_day = today
        alert(text, priority=priority)
    except Exception:
        pass


def reset() -> None:
    """Olvida el estado en memoria. Lo usan los tests."""
    global _last_daily_loss_day
    _last_daily_loss_day = None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    message = " ".join(args).strip() or "YEDBot test alert"
    if not is_enabled():
        print(
            "alerts disabled: configure notifications in the dashboard "
            "or set TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID or NTFY_URL"
        )
        return 1
    ok = send(message, title="YEDBot test")
    print("sent" if ok else "failed")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
