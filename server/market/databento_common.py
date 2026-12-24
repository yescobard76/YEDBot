"""Utilidades compartidas del pipeline determinista de Databento.

Aquí viven las reglas de formato que usan tanto la normalización como la QA:
JSON canónico, SHA-256, timestamps en nanosegundos, precios fijos 1e-9 y
representación decimal exacta sin ``float``.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

ROOTS: tuple[str, ...] = ("MNQ", "NQ", "ES")
SESSION_START_MINUTE = 9 * 60
SESSION_END_MINUTE = 16 * 60
UNDEF_TIMESTAMP = (1 << 64) - 1
OHLCV_1M_RTYPE = 33
PRICE_SCALE = 1_000_000_000
NS_PER_SECOND = 1_000_000_000
NS_PER_MINUTE = 60 * NS_PER_SECOND
NS_PER_DAY = 86_400 * NS_PER_SECOND
ET_ZONE = ZoneInfo("America/New_York")

_ISO_NS_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})"
    r"(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})?$"
)


class PipelineError(RuntimeError):
    """Error duro del pipeline: cualquier puerta fallida aborta sin publicar."""


def canonical_json_bytes(value: Any) -> bytes:
    """JSON canónico: UTF-8, claves ordenadas, sin espacios, sin NaN/Infinity."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Any) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def json_safe(value: Any) -> Any:
    """Convierte valores de pandas/numpy a tipos JSON sin perder texto."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]
    if hasattr(value, "item"):
        try:
            return json_safe(value.item())
        except (TypeError, ValueError):
            pass
    return str(value)


def _parse_iso_ns(text: str, field: str) -> int:
    match = _ISO_NS_RE.match(text.strip())
    if not match:
        raise PipelineError(f"{field}: timestamp ISO inválido {text!r}")
    year, month, day, hour, minute, second, frac, tz = match.groups()
    if tz is None or tz == "Z":
        tzinfo = timezone.utc
    else:
        sign = 1 if tz[0] == "+" else -1
        tzinfo = timezone(sign * timedelta(hours=int(tz[1:3]), minutes=int(tz[4:6])))
    dt = datetime(
        int(year), int(month), int(day), int(hour), int(minute), int(second), tzinfo=tzinfo
    ).astimezone(timezone.utc)
    seconds = calendar.timegm(dt.utctimetuple())
    fraction = int((frac or "").ljust(9, "0") or "0")
    return seconds * NS_PER_SECOND + fraction


def as_ns(value: Any, field: str) -> int:
    """Convierte un timestamp de Databento (ns) a entero de nanosegundos."""
    if value is None:
        raise PipelineError(f"{field}: timestamp ausente")
    if isinstance(value, bool):
        raise PipelineError(f"{field}: timestamp booleano no válido")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value) or value != int(value):
            raise PipelineError(f"{field}: timestamp no entero {value!r}")
        return int(value)
    if isinstance(value, datetime):
        dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        dt_utc = dt.astimezone(timezone.utc)
        seconds = calendar.timegm(dt_utc.utctimetuple())
        return seconds * NS_PER_SECOND + dt_utc.microsecond * 1000
    if isinstance(value, date):
        dt = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
        return calendar.timegm(dt.utctimetuple()) * NS_PER_SECOND
    if isinstance(value, str):
        return _parse_iso_ns(value, field)
    if hasattr(value, "item"):
        try:
            return as_ns(value.item(), field)
        except (TypeError, ValueError):
            pass
    try:
        return int(value)
    except (TypeError, ValueError):
        raise PipelineError(f"{field}: timestamp inválido {value!r}") from None


def _split_ns(ns: int) -> tuple[int, int]:
    return divmod(int(ns), NS_PER_SECOND)


def format_ns_utc(ns: int) -> str:
    seconds, fraction = _split_ns(ns)
    dt = datetime.fromtimestamp(seconds, tz=timezone.utc)
    return f"{dt:%Y-%m-%dT%H:%M:%S}.{fraction:09d}+00:00"


def format_ns_et(ns: int) -> str:
    seconds, fraction = _split_ns(ns)
    dt = datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(ET_ZONE)
    offset = dt.strftime("%z")
    offset = f"{offset[:3]}:{offset[3:]}"
    return f"{dt:%Y-%m-%dT%H:%M:%S}.{fraction:09d}{offset}"


def format_et_timestamp(ns: int) -> str:
    """ISO-8601 ET con segundos y offset, sin fracciones (columna timestamp)."""
    seconds, _ = _split_ns(ns)
    dt = datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(ET_ZONE)
    return dt.isoformat(timespec="seconds")


def ns_to_date_utc(ns: int) -> date:
    seconds, _ = _split_ns(ns)
    return datetime.fromtimestamp(seconds, tz=timezone.utc).date()


def ns_to_date_et(ns: int) -> date:
    seconds, _ = _split_ns(ns)
    return datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(ET_ZONE).date()


def ns_to_et_minute(ns: int) -> int:
    seconds, _ = _split_ns(ns)
    dt = datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(ET_ZONE)
    return dt.hour * 60 + dt.minute


def parse_price_int(value: Any, field: str) -> int:
    """Precio fijo 1e-9 como entero, sin pasar por ``float``."""
    if isinstance(value, bool) or value is None:
        raise PipelineError(f"{field}: precio inválido {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value) or value != int(value):
            raise PipelineError(f"{field}: precio fijo no entero {value!r}")
        return int(value)
    if isinstance(value, Decimal):
        scaled = value * PRICE_SCALE
        if scaled != scaled.to_integral_value():
            raise PipelineError(f"{field}: precio con más de 9 decimales {value}")
        return int(scaled)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise PipelineError(f"{field}: precio vacío")
        try:
            return int(text)
        except ValueError:
            pass
        try:
            decimal_value = Decimal(text)
        except InvalidOperation:
            raise PipelineError(f"{field}: precio no numérico {value!r}") from None
        if not decimal_value.is_finite():
            raise PipelineError(f"{field}: precio no finito {value!r}")
        scaled = decimal_value * PRICE_SCALE
        if scaled != scaled.to_integral_value():
            raise PipelineError(f"{field}: precio con más de 9 decimales {value!r}")
        return int(scaled)
    if hasattr(value, "item"):
        try:
            return parse_price_int(value.item(), field)
        except (TypeError, ValueError):
            pass
    raise PipelineError(f"{field}: precio inválido {value!r}")


def format_price(value: int) -> str:
    """Decimal exacto desde entero 1e-9, sin notación científica y >= 2 decimales."""
    decimal_value = Decimal(int(value)) / Decimal(PRICE_SCALE)
    text = format(decimal_value, "f")
    if "." not in text:
        return text + ".00"
    whole, fraction = text.split(".", 1)
    fraction = fraction.rstrip("0")
    if len(fraction) < 2:
        fraction = fraction.ljust(2, "0")
    return f"{whole}.{fraction}"


def parse_volume_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or value is None:
        raise PipelineError(f"{field}: volumen inválido {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value) or value != int(value):
            raise PipelineError(f"{field}: volumen no entero {value!r}")
        return int(value)
    if isinstance(value, Decimal):
        if value != value.to_integral_value():
            raise PipelineError(f"{field}: volumen no entero {value}")
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise PipelineError(f"{field}: volumen vacío")
        try:
            return int(text)
        except ValueError:
            pass
        try:
            decimal_value = Decimal(text)
        except InvalidOperation:
            raise PipelineError(f"{field}: volumen no numérico {value!r}") from None
        if not decimal_value.is_finite() or decimal_value != decimal_value.to_integral_value():
            raise PipelineError(f"{field}: volumen no entero {value!r}")
        return int(decimal_value)
    if hasattr(value, "item"):
        try:
            return parse_volume_int(value.item(), field)
        except (TypeError, ValueError):
            pass
    raise PipelineError(f"{field}: volumen inválido {value!r}")


def format_volume(value: int) -> str:
    return str(int(value))


def normalize_action(value: Any) -> str:
    if value is None:
        return "A"
    text = str(getattr(value, "name", value)).strip().upper()
    if text in {"A", "ADD", "ADDED"}:
        return "A"
    if text in {"M", "MODIFY", "MODIFIED"}:
        return "M"
    if text in {"D", "DELETE", "DELETED"}:
        return "D"
    raise PipelineError(f"security_update_action inválida: {value!r}")


def normalize_instrument_class(value: Any) -> str:
    if value is None:
        return ""
    text = str(getattr(value, "name", value)).strip().upper()
    if text in {"F", "FUTURE"}:
        return "F"
    if text in {"C", "CALL"}:
        return "C"
    if text in {"P", "PUT"}:
        return "P"
    if text in {"S", "FUTURE_SPREAD", "FUTURESPREAD"}:
        return "S"
    if text in {"M", "MIXED_SPREAD", "MIXEDSPREAD"}:
        return "M"
    if text in {"T", "OPTION_SPREAD", "OPTIONSPREAD"}:
        return "T"
    return text


def normalize_rtype(value: Any) -> int:
    if isinstance(value, bool) or value is None:
        raise PipelineError(f"rtype inválido: {value!r}")
    if isinstance(value, int):
        return value
    if hasattr(value, "value"):
        inner = value.value
        if isinstance(inner, int):
            return inner
        value = inner
    text = str(value).strip().upper()
    if text in {"33", "OHLCV-1M", "OHLCV_1M", "OHLCV1M"}:
        return OHLCV_1M_RTYPE
    try:
        return int(text)
    except ValueError:
        raise PipelineError(f"rtype inválido: {value!r}") from None
