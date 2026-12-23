"""Núcleo del puente de barras en vivo. Solo lectura para la DB.

No importa nada que escriba en SQLite ni en la configuración. Valida barras de
1 minuto ya cerradas, las fecha en hora de Nueva York, resuelve el contrato y el
roll, y las guarda en un diario JSONL append-only.
"""

from __future__ import annotations

import json
import math
import os
import threading
import time
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from server.market.contracts import default_expiry, parse_contract, parse_expiry

ROOT = Path(__file__).resolve().parents[2]
ET = ZoneInfo("America/New_York")
SYMBOLS = ("MNQ", "NQ", "ES")
MAX_FUTURE_SKEW_SEC = 180
# Retención en RAM: el diario es el archivo. 20.000 barras por símbolo son
# unas dos semanas; sin esto, 18 meses de forward superarían 1 GB.
MAX_BARS_IN_MEMORY = 20_000
REQUIRED_FIELDS = ("symbol", "contract", "open", "high", "low", "close")


class BarError(ValueError):
    """Barra inválida con un código estable para el cliente."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "detail": self.detail}


def _num(payload: dict, key: str) -> float:
    if key not in payload:
        raise BarError("missing_field", f"falta {key}")
    try:
        value = float(payload[key])
    except (TypeError, ValueError):
        raise BarError("bad_field", f"{key} no es numérico") from None
    if not math.isfinite(value):
        raise BarError("bad_field", f"{key} no es finito")
    return value


def _ts_from_payload(payload: dict, now: float) -> int:
    raw = payload.get("ts_utc")
    if raw is not None:
        try:
            ts = int(raw)
        except (TypeError, ValueError):
            raise BarError("bad_timestamp", "ts_utc no es entero") from None
    else:
        et = str(payload.get("ts_et") or "").strip()
        if not et:
            raise BarError("missing_timestamp", "falta ts_utc o ts_et")
        try:
            parsed = datetime.strptime(et, "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET)
        except ValueError:
            raise BarError("bad_timestamp", "ts_et debe ser 'YYYY-MM-DD HH:MM:SS' ET") from None
        ts = int(parsed.timestamp())
    if ts % 60:
        raise BarError("not_minute", "la barra no empieza en un minuto exacto")
    if ts > now + MAX_FUTURE_SKEW_SEC:
        raise BarError("future_timestamp", "la barra está en el futuro")
    return ts


def normalize_bar(payload: dict, now: float | None = None) -> dict:
    """Valida una barra y devuelve el registro normalizado (epoch UTC)."""
    if not isinstance(payload, dict):
        raise BarError("bad_payload", "la barra no es un objeto")
    missing = [name for name in REQUIRED_FIELDS if name not in payload]
    if missing:
        raise BarError("missing_field", "faltan campos: " + ", ".join(missing))
    if payload.get("closed", True) is False:
        raise BarError("bar_not_closed", "solo se aceptan barras cerradas")

    symbol = str(payload.get("symbol") or "").strip().upper()
    if symbol not in SYMBOLS:
        raise BarError("bad_symbol", f"símbolo no soportado: {symbol or '(vacío)'}")

    now = time.time() if now is None else now
    ts = _ts_from_payload(payload, now)
    open_, high, low, close = (_num(payload, key) for key in ("open", "high", "low", "close"))
    volume = _num(payload, "volume") if "volume" in payload else 0.0
    if volume < 0:
        raise BarError("bad_volume", "volume no puede ser negativo")
    if high < max(open_, close, low) or low > min(open_, close, high):
        raise BarError("bad_ohlc", "OHLC incoherente")
    if min(open_, high, low, close) <= 0:
        raise BarError("bad_price", "precio no positivo")

    try:
        spec = parse_contract(str(payload["contract"]), symbol)
    except ValueError as exc:
        raise BarError("bad_contract", str(exc)) from None
    declared = str(payload.get("expiry") or "").strip()
    if declared:
        try:
            expiry = parse_expiry(declared)
        except ValueError as exc:
            raise BarError("bad_expiry", str(exc)) from None
        if expiry != spec.expiry:
            raise BarError(
                "expiry_mismatch",
                f"expiry {expiry} no coincide con {spec.code} ({spec.expiry})",
            )
        spec = spec.with_expiry(expiry)

    local = datetime.fromtimestamp(ts, ET)
    session = local.date().isoformat()
    if spec.expiry < local.date():
        raise BarError("expired_contract", f"{spec.code} venció el {spec.expiry}")

    return {
        "symbol": symbol,
        "contract": spec.code,
        "expiry": spec.expiry.isoformat(),
        "ts": ts,
        "ts_et": local.strftime("%Y-%m-%d %H:%M:%S"),
        "session": session,
        "open": round(open_, 4),
        "high": round(high, 4),
        "low": round(low, 4),
        "close": round(close, 4),
        "volume": round(volume, 2),
        "source": str(payload.get("source") or "unknown")[:40],
        "received_at": int(now),
    }


class BarStore:
    """Diario append-only y estado en memoria. Nunca abre la DB del bot."""

    def __init__(self, journal_path: Path, state_path: Path) -> None:
        self.journal_path = Path(journal_path)
        self.state_path = Path(state_path)
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        # El diario existe desde el arranque: la sombra puede seguirlo aunque
        # todavía no haya llegado ninguna barra.
        self.journal_path.touch(exist_ok=True)
        # RLock: add() ya tiene el candado y _write_state() vuelve a entrar
        # a través de snapshot(). Con Lock normal el POST se quedaría colgado.
        self._lock = threading.RLock()
        self._bars: dict[str, dict[int, dict]] = {symbol: {} for symbol in SYMBOLS}
        self._last: dict[str, dict] = {}
        self._contracts: dict[str, str] = {}
        self._rolls: list[dict] = []
        self._counts = {symbol: 0 for symbol in SYMBOLS}
        self._duplicates = 0
        self._conflicts: list[dict] = []
        self._rejects: list[dict] = []
        self._started_at = int(time.time())
        self._load_journal()
        self._write_state()

    def _load_journal(self) -> None:
        """Reconstruye la memoria desde el diario: reiniciar no duplica ni pierde."""
        if not self.journal_path.exists():
            return
        previous: dict[str, str] = {}
        with self.journal_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    bar = json.loads(line)
                except json.JSONDecodeError:
                    continue
                symbol = bar.get("symbol")
                if symbol not in SYMBOLS:
                    continue
                contract = bar.get("contract")
                if previous.get(symbol) and contract and previous[symbol] != contract:
                    self._rolls.append(
                        {
                            "symbol": symbol,
                            "from": previous[symbol],
                            "to": contract,
                            "ts_et": bar.get("ts_et"),
                            "session": bar.get("session"),
                        }
                    )
                if contract:
                    previous[symbol] = contract
                self._bars[symbol][int(bar["ts"])] = bar
                self._last[symbol] = bar
        for symbol in SYMBOLS:
            self._counts[symbol] = len(self._bars[symbol])
            if self._last.get(symbol):
                self._contracts[symbol] = self._last[symbol]["contract"]
            self._trim(symbol)

    # ------------------------------------------------------------------ ingest
    def add(self, payload: dict, now: float | None = None) -> dict:
        bar = normalize_bar(payload, now)
        key = (bar["symbol"], bar["ts"])
        with self._lock:
            known = self._bars[bar["symbol"]].get(bar["ts"])
            if known is not None:
                fields = ("open", "high", "low", "close", "volume")
                if all(known[f] == bar[f] for f in fields):
                    self._duplicates += 1
                    return {"status": "duplicate", "symbol": bar["symbol"], "ts_et": bar["ts_et"]}
                conflict = {
                    "code": "conflict",
                    "detail": "barra repetida con OHLC distinto",
                    "symbol": bar["symbol"],
                    "ts_et": bar["ts_et"],
                }
                self._conflicts.append(conflict)
                self._write_state()
                return {"status": "rejected", **conflict}

            previous = self._contracts.get(bar["symbol"])
            if previous and previous != bar["contract"]:
                self._rolls.append(
                    {
                        "symbol": bar["symbol"],
                        "from": previous,
                        "to": bar["contract"],
                        "ts_et": bar["ts_et"],
                        "session": bar["session"],
                    }
                )
            self._contracts[bar["symbol"]] = bar["contract"]
            self._bars[bar["symbol"]][bar["ts"]] = bar
            self._last[bar["symbol"]] = bar
            self._counts[bar["symbol"]] = len(self._bars[bar["symbol"]])
            self._trim(bar["symbol"])
            with self.journal_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(bar, ensure_ascii=False) + "\n")
            self._write_state()
        return {"status": "accepted", "symbol": bar["symbol"], "ts_et": bar["ts_et"]}

    def _trim(self, symbol: str) -> None:
        """Suelta las barras más viejas cuando la memoria pasa del límite."""
        bars = self._bars[symbol]
        while len(bars) > MAX_BARS_IN_MEMORY:
            bars.pop(min(bars), None)

    def reject(self, error: BarError, payload: object) -> None:
        with self._lock:
            self._rejects.append(
                {
                    "code": error.code,
                    "detail": error.detail,
                    "payload": str(payload)[:200],
                    "at": int(time.time()),
                }
            )
            if len(self._rejects) > 200:
                del self._rejects[:-200]
            self._write_state()

    # ------------------------------------------------------------------- status
    def snapshot(self) -> dict:
        with self._lock:
            return {
                "ok": True,
                "started_at": self._started_at,
                "now": int(time.time()),
                "bars": dict(self._counts),
                "duplicates": self._duplicates,
                "conflicts": len(self._conflicts),
                "last_rejects": self._rejects[-5:],
                "last": self._last,
                "contracts": dict(self._contracts),
                "rolls": self._rolls[-10:],
                "sessions": {s: (bar["session"] if bar else None) for s, bar in self._last.items()},
            }

    def _write_state(self) -> None:
        payload = json.dumps(self.snapshot(), ensure_ascii=False, indent=1)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, self.state_path)
