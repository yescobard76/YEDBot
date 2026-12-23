"""Sombra: calcula señales con la misma estrategia, sin ejecutar ni escribir DB.

Reutiliza ``server.strategy.strategy.ORBStrategy`` tal cual. Solo mantiene las
listas de velas NQ y ES de la sesión y anota las señales que habría dado el
motor. No abre SQLite, no llama al motor y no toca la configuración.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from server.config import Settings
from server.experiments import config_sha256
from server.models import Bar
from server.strategy.strategy import ORBStrategy
from server.timeutil import et_date, et_hm, et_minutes, hm_to_minutes

ET = ZoneInfo("America/New_York")


def _to_bar(record: dict) -> Bar:
    return Bar(
        ts=int(record["ts"]),
        open=float(record["open"]),
        high=float(record["high"]),
        low=float(record["low"]),
        close=float(record["close"]),
        volume=float(record.get("volume") or 0.0),
    )


class ShadowCore:
    """Reconstruye el estado de la sesión y devuelve señales, sin ejecutar."""

    def __init__(self, settings: Settings, config_path: Path | None = None) -> None:
        self.settings = settings
        self.config_path = Path(config_path) if config_path else None
        self.strategy = ORBStrategy(settings)
        self.day: str | None = None
        self.nq: list[Bar] = []
        self.es: list[Bar] = []
        self.pending: dict[int, dict[str, Bar]] = {}
        self.signals: dict[str, dict] = {}
        self.seen_ids: set[str] = set()
        self.pairs = 0
        self.stale_dropped = 0
        self.late_dropped = 0
        self.out_of_order = 0
        self.roll_resets = 0
        self.last_processed_ts = 0
        self.nq_contract: str | None = None
        self.last_nq: dict | None = None
        self.last_es: dict | None = None

    # ------------------------------------------------------------------ helpers
    def _trade_window_open(self, ts: int) -> bool:
        minute = et_minutes(ts, self.settings.orb.timezone)
        return (
            hm_to_minutes(self.settings.risk.trade_window_start)
            <= minute
            <= hm_to_minutes(self.settings.risk.trade_window_end)
        )

    def _record_signal(self, signal, assess) -> dict:
        ts_et = datetime.fromtimestamp(signal.ts, ET).strftime("%Y-%m-%d %H:%M:%S")
        record = {
            "id": signal.id,
            "ts": signal.ts,
            "ts_et": ts_et,
            "session": assess.session_date,
            "direction": signal.direction,
            "entry_price": round(float(signal.entry_price), 4),
            "stop": round(float(signal.stop), 4),
            "target": round(float(signal.target), 4),
            "signal_type": signal.signal_type,
            "entry_reason": signal.entry_reason,
            "reference_level": round(float(signal.reference_level), 4),
            "breakout_level": round(float(signal.breakout_level), 4),
            "detected_at": int(time.time()),
        }
        self.signals[signal.id] = record
        return record

    # --------------------------------------------------------------------- feed
    def mark_seen(self, signal_ids: set[str]) -> None:
        """Recuerda señales ya anotadas en disco para no repetirlas al reiniciar."""
        self.seen_ids.update(signal_ids)

    def feed(self, record: dict) -> list[dict]:
        """Entrega una barra normalizada. Devuelve las señales nuevas (0 o 1)."""
        symbol = record["symbol"]
        if symbol not in ("NQ", "ES"):
            return []
        bar = _to_bar(record)
        current = self.last_nq if symbol == "NQ" else self.last_es
        if current is not None and int(record["ts"]) < int(current["ts"]):
            self.out_of_order += 1
            return []  # una barra atrasada no puede reescribir la sesión
        if symbol == "NQ":
            self.last_nq = record
        else:
            self.last_es = record
        bucket = self.pending.setdefault(bar.ts, {})
        bucket[symbol] = bar
        return self._drain()

    def drain(self) -> list[dict]:
        return self._drain()

    def _drain(self) -> list[dict]:
        if not self.pending or self.last_nq is None or self.last_es is None:
            return []
        horizon = min(int(self.last_nq["ts"]), int(self.last_es["ts"]))
        emitted: list[dict] = []
        for ts in sorted(t for t in self.pending if t <= horizon):
            bucket = self.pending[ts]
            if ts <= self.last_processed_ts:
                # Llegó después de haber avanzado: no se puede insertar sin
                # reescribir el pasado. Se cuenta para que no sea silencioso.
                self.late_dropped += 1
            elif "NQ" in bucket and "ES" in bucket:
                emitted.extend(self._process_pair(bucket["NQ"], bucket["ES"]))
                self.last_processed_ts = ts
            else:
                # Sin pareja no se puede evaluar SMT; se descarta y se cuenta.
                self.stale_dropped += 1
                self.last_processed_ts = ts
            del self.pending[ts]
        return emitted

    def _process_pair(self, nq_bar: Bar, es_bar: Bar) -> list[dict]:
        day = et_date(nq_bar.ts, self.settings.orb.timezone).isoformat()
        if self.day != day:
            self.day = day
            self.nq = []
            self.es = []
            # Las velas pendientes son posteriores: pertenecen al día nuevo y
            # se conservan para no perder la primera barra de la sesión.
        contract = str((self.last_nq or {}).get("contract") or "")
        if contract and self.nq_contract and contract != self.nq_contract and self.nq:
            # Roll a mitad de sesión: mezclar contratos corrompería el OR.
            # Se empieza de cero ese día; es preferible perder una señal a
            # inventarla con precios de dos contratos.
            self.nq = []
            self.es = []
            self.roll_resets += 1
        self.nq_contract = contract or self.nq_contract
        self.nq.append(nq_bar)
        self.es.append(es_bar)
        self.pairs += 1
        assess = self.strategy.evaluate(
            self.nq, self.es, self._trade_window_open(nq_bar.ts + 60)
        )
        signal = assess.signal
        if signal is None or signal.id in self.signals or signal.id in self.seen_ids:
            return []
        return [self._record_signal(signal, assess)]

    # ------------------------------------------------------------------- status
    def status(self) -> dict:
        last_signal = next(reversed(self.signals.values()), None) if self.signals else None
        return {
            "mode": "shadow",
            "writes_db": 0,
            # El motor identifica la config por el SHA-256 del fichero, no por
            # el hash canónico: así la sombra habla del mismo `bb8d…`.
            "config_sha256": (
                hashlib.sha256(self.config_path.read_bytes()).hexdigest()
                if self.config_path and self.config_path.exists()
                else config_sha256(self.settings)
            ),
            "session": self.day,
            "nq_bars": len(self.nq),
            "es_bars": len(self.es),
            "pairs": self.pairs,
            "pending": len(self.pending),
            "stale_dropped": self.stale_dropped,
            "late_dropped": self.late_dropped,
            "out_of_order": self.out_of_order,
            "roll_resets": self.roll_resets,
            "seen_signals": len(self.seen_ids),
            "signals": len(self.signals),
            "last_signal": last_signal,
            "last_nq_et": (self.last_nq or {}).get("ts_et"),
            "last_es_et": (self.last_es or {}).get("ts_et"),
            "updated_at": int(time.time()),
        }


def load_settings(path: Path) -> Settings:
    return Settings.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def write_json(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
