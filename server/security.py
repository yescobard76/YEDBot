"""Helpers de seguridad: cabeceras, Host/Origin y redacción de logs."""

from __future__ import annotations

import ipaddress
import logging
import os
import re
from typing import TYPE_CHECKING, Awaitable, Callable
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from fastapi import Request
    from fastapi.responses import Response

DEV_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

_SENSITIVE_QUERY = re.compile(r"([?&](?:token|auth)=)([^&\s\"']*)", re.IGNORECASE)


def _env_list(name: str) -> list[str]:
    raw = os.environ.get(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


def allowed_origins() -> list[str]:
    """Orígenes CORS permitidos: Vite en local más YED_ALLOWED_ORIGINS."""
    origins = list(DEV_ORIGINS)
    for origin in _env_list("YED_ALLOWED_ORIGINS"):
        clean = origin.rstrip("/")
        if clean not in origins:
            origins.append(clean)
    return origins


def _host_name(host: str) -> str:
    value = (host or "").strip().lower().rstrip(".")
    if not value:
        return ""
    if value.startswith("["):
        end = value.find("]")
        return value[1:end] if end != -1 else value
    if value.count(":") == 1:
        return value.rsplit(":", 1)[0]
    return value


def host_allowed(host: str) -> bool:
    """Acepta localhost, IPs literales, *.ts.net y YED_ALLOWED_HOSTS."""
    name = _host_name(host)
    if not name:
        return False
    if name in {"localhost", "testserver"}:
        return True
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        pass
    if name.endswith(".ts.net"):
        return True
    extra = {_host_name(item) for item in _env_list("YED_ALLOWED_HOSTS")}
    return name in extra


def _norm_netloc(value: str) -> str:
    text = (value or "").strip().lower()
    for suffix in (":443", ":80"):
        if text.endswith(suffix):
            return text[: -len(suffix)]
    return text


def origin_allowed(origin: str, host: str) -> bool:
    """Sin Origin (curl, watchdog) pasa; si hay Origin debe ser del mismo host o permitido."""
    if not origin:
        return True
    value = origin.strip()
    if value in allowed_origins():
        return True
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    return _norm_netloc(parsed.netloc) == _norm_netloc(host)


def is_loopback_host(host: str) -> bool:
    name = _host_name(host)
    if name in ("", "localhost"):
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def redact_query_secrets(value: str) -> str:
    """Oculta los valores de token/auth en una URL o línea de log."""
    return _SENSITIVE_QUERY.sub(r"\1[redacted]", value)


class RedactSecretsFilter(logging.Filter):
    """Evita que ?token= y ?auth= queden escritos en los logs de uvicorn."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                redact_query_secrets(arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        elif isinstance(record.args, dict):
            record.args = {
                key: redact_query_secrets(val) if isinstance(val, str) else val
                for key, val in record.args.items()
            }
        if isinstance(record.msg, str):
            record.msg = redact_query_secrets(record.msg)
        return True


def install_log_redaction() -> None:
    for name in ("uvicorn.access", "uvicorn.error"):
        logger = logging.getLogger(name)
        if not any(isinstance(item, RedactSecretsFilter) for item in logger.filters):
            logger.addFilter(RedactSecretsFilter())


async def add_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response
