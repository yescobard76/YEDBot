"""Fase 0 del pre-registro L/S/R/RS.

Implementa en el arnés la política de qty ``fixed_risk_usd=250`` con cap 2 y
las piezas que el pre-registro exige probar antes de crear una ventana:

* sizing determinista, sin modificar ``server/risk.py`` ni la config viva;
* perfiles L/S/R/RS y sus diferencias exactas;
* alineación por sesión sin imputar huecos;
* costes 1x/2x;
* contabilidad de no-fills (IDs, fill rate, no imputación);
* bootstrap por bloques y potencia N80.

No ejecuta motor, replay, backtest ni paper. No lee el 8765, H1 ni sesiones de
la ventana de 742.
"""

from __future__ import annotations

import copy
import json
import math
import random
import statistics
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Literal, Mapping, Sequence

FIXED_RISK_USD = 250.0
FIXED_RISK_CAP = 2
DYNAMIC_RISK_PCT = 1.0
DYNAMIC_CAP = 8
INITIAL_CAPITAL = 25_000.0
TICK_SIZE = 0.25
TICK_VALUE = 0.50
POINT_VALUE = 2.00
MAX_SL_TICKS = 300
MAX_TRADES_PER_DAY = 3
MAX_CONCURRENT_POSITIONS = 1
SETUP_VALIDITY_MINUTES = 210
RETEST_TOLERANCE_TICKS = 24
TP_RR = 2.0
TARGET_SESSIONS = 1_287
BOOTSTRAP_BLOCK = 20
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20_250_102
CONFIDENCE = 0.95
MIN_VALID_RESAMPLES = 9_500
Z_95 = 1.959963984540054
Z_80 = 0.8416212335729143

RESERVED_WINDOW_ID = "LSRRS-2029-12-03-A"
RESERVED_FEED_PATH = (
    f"data/forward/{RESERVED_WINDOW_ID}/capture/bars_forward.csv"
)

_MISSING = object()


class LsrrsError(ValueError):
    """Un perfil o una entrada no cumple el contrato del pre-registro."""


class IncompleteAlignmentError(LsrrsError):
    """La alineación por sesión tiene huecos y no se puede usar."""


class NoFillAccountingError(LsrrsError):
    """La contabilidad de no-fills no es reconcilable."""


def _finite(value: Any, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} no es numérico: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"{label} no es finito: {value!r}")
    return number


def normalize_session(value: str | date) -> str:
    """Devuelve una fecha ISO ``YYYY-MM-DD``; rechaza horas y texto libre."""
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"sesión inválida (se espera YYYY-MM-DD): {value!r}") from exc
    return parsed.isoformat()


def _get_path(payload: Mapping[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _jsonable(value: Any) -> Any:
    return "<missing>" if value is _MISSING else value


# --------------------------------------------------------------------------- costs


@dataclass(frozen=True)
class CostRegime:
    """Coste de ida y vuelta por contrato para un régimen 1x/2x."""

    id: str
    commission_per_contract_side: float
    slippage_ticks: int
    tick_value: float = TICK_VALUE

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("el régimen de coste necesita id")
        if _finite(self.commission_per_contract_side, "comisión") < 0:
            raise ValueError("la comisión no puede ser negativa")
        if int(self.slippage_ticks) < 0:
            raise ValueError("el slippage no puede ser negativo")
        if _finite(self.tick_value, "tick_value") <= 0:
            raise ValueError("tick_value debe ser positivo")

    @property
    def round_trip_per_contract(self) -> float:
        return 2.0 * (
            float(self.commission_per_contract_side)
            + int(self.slippage_ticks) * float(self.tick_value)
        )

    def trade_cost(self, qty: int) -> float:
        contracts = int(qty)
        if contracts < 0:
            raise ValueError("qty no puede ser negativa")
        return self.round_trip_per_contract * contracts


COST_REGIMES: dict[str, CostRegime] = {
    "1x": CostRegime("1x", commission_per_contract_side=0.62, slippage_ticks=1),
    "2x": CostRegime("2x", commission_per_contract_side=1.24, slippage_ticks=2),
}


def get_cost_regime(regime: str | CostRegime) -> CostRegime:
    if isinstance(regime, CostRegime):
        return regime
    key = str(regime).strip().lower()
    if key not in COST_REGIMES:
        raise ValueError(f"régimen de coste desconocido: {regime!r} (usa 1x o 2x)")
    return COST_REGIMES[key]


def net_from_gross(gross_usd: float, qty: int, regime: str | CostRegime = "1x") -> float:
    """Convierte P&L bruto (sin costes) en neto para un régimen concreto."""
    return _finite(gross_usd, "gross_usd") - get_cost_regime(regime).trade_cost(qty)


def rescale_net_from_1x(net_1x_usd: float, qty: int, regime: str | CostRegime = "2x") -> float:
    """Pasa un neto ya calculado a 1x al otro régimen sin tocar el bruto."""
    cost_1x = COST_REGIMES["1x"].trade_cost(qty)
    target = get_cost_regime(regime)
    return _finite(net_1x_usd, "net_1x_usd") - (target.trade_cost(qty) - cost_1x)


# --------------------------------------------------------------------------- sizing


@dataclass(frozen=True)
class SizingPolicy:
    """Política de qty del arnés; no se conecta a ``RiskManager``.

    ``dynamic_equity_pct`` reproduce la semántica de producción: presupuesto
    ``equity * pct / 100``, ``floor`` y 0 si no llega para un contrato.
    ``fixed_risk_usd`` usa el presupuesto fijo y **al menos un contrato**, tal
    como congela el pre-registro: ``max(1, min(cap, floor(budget / riesgo)))``.
    """

    mode: Literal["dynamic_equity_pct", "fixed_risk_usd"]
    max_contracts: int
    risk_per_trade_pct: float = DYNAMIC_RISK_PCT
    fixed_risk_usd: float | None = None

    def __post_init__(self) -> None:
        if self.mode not in ("dynamic_equity_pct", "fixed_risk_usd"):
            raise ValueError(f"modo de sizing inválido: {self.mode!r}")
        if int(self.max_contracts) < 1:
            raise ValueError("max_contracts debe ser >= 1")
        if _finite(self.risk_per_trade_pct, "risk_per_trade_pct") <= 0:
            raise ValueError("risk_per_trade_pct debe ser positivo")
        if self.mode == "fixed_risk_usd":
            if self.fixed_risk_usd is None:
                raise ValueError("fixed_risk_usd es obligatorio en modo fijo")
            if _finite(self.fixed_risk_usd, "fixed_risk_usd") <= 0:
                raise ValueError("fixed_risk_usd debe ser positivo")
        elif self.fixed_risk_usd is not None:
            raise ValueError("fixed_risk_usd solo se usa en modo fixed_risk_usd")

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "risk_per_trade_pct": float(self.risk_per_trade_pct),
            "fixed_risk_usd": (
                None if self.fixed_risk_usd is None else float(self.fixed_risk_usd)
            ),
        }

    def _qty_for_risk(self, risk_per_contract: float, equity: float) -> int:
        per_contract = _finite(risk_per_contract, "riesgo por contrato")
        if per_contract <= 0:
            raise ValueError("el riesgo por contrato debe ser positivo")
        if self.mode == "fixed_risk_usd":
            fixed = self.fixed_risk_usd
            if fixed is None:
                raise ValueError("fixed_risk_usd es obligatorio en modo fijo")
            qty = math.floor(float(fixed) / per_contract)
            return max(1, min(int(self.max_contracts), qty))
        budget = max(_finite(equity, "equity"), 0.0) * float(self.risk_per_trade_pct) / 100.0
        qty = math.floor(budget / per_contract)
        return min(int(self.max_contracts), qty)

    def qty(
        self,
        *,
        equity: float,
        stop_ticks: float,
        tick_value: float = TICK_VALUE,
    ) -> int:
        """Qty usando ticks de stop y valor de tick (0,50 USD/tick)."""
        ticks = _finite(stop_ticks, "stop_ticks")
        if ticks <= 0:
            raise ValueError("stop_ticks debe ser positivo")
        return self._qty_for_risk(ticks * _finite(tick_value, "tick_value"), equity)

    def qty_for_prices(
        self,
        *,
        equity: float,
        entry_price: float,
        stop_price: float,
        point_value: float = POINT_VALUE,
    ) -> int:
        """Qty con la fórmula congelada ``|fill - stop| * 2,00 USD/punto``."""
        distance = abs(_finite(entry_price, "entry_price") - _finite(stop_price, "stop_price"))
        if distance <= 0:
            raise ValueError("entry_price y stop_price no pueden coincidir")
        return self._qty_for_risk(distance * _finite(point_value, "point_value"), equity)


# --------------------------------------------------------------------------- arms


@dataclass(frozen=True)
class ArmSpec:
    id: str
    role: str
    retracement_pct: float
    sizing: SizingPolicy


ARM_SPECS: dict[str, ArmSpec] = {
    "L": ArmSpec(
        "L",
        "control",
        0.382,
        SizingPolicy("dynamic_equity_pct", DYNAMIC_CAP, DYNAMIC_RISK_PCT, None),
    ),
    "S": ArmSpec(
        "S",
        "sizing_validation",
        0.382,
        SizingPolicy("fixed_risk_usd", FIXED_RISK_CAP, DYNAMIC_RISK_PCT, FIXED_RISK_USD),
    ),
    "R": ArmSpec(
        "R",
        "retr30_validation",
        0.300,
        SizingPolicy("dynamic_equity_pct", DYNAMIC_CAP, DYNAMIC_RISK_PCT, None),
    ),
    "RS": ArmSpec(
        "RS",
        "candidate",
        0.300,
        SizingPolicy("fixed_risk_usd", FIXED_RISK_CAP, DYNAMIC_RISK_PCT, FIXED_RISK_USD),
    ),
}
ARM_IDS: tuple[str, ...] = ("L", "S", "R", "RS")


def locked_settings(arm_id: str) -> dict[str, Any]:
    """Valores económicos congelados por el pre-registro para cada brazo."""
    if arm_id not in ARM_SPECS:
        raise KeyError(f"brazo desconocido: {arm_id!r}")
    spec = ARM_SPECS[arm_id]
    return {
        "mode": "paper",
        "live.live_enabled": False,
        "execution.fill_model": "next_open",
        "execution.tick_size": TICK_SIZE,
        "execution.tick_value": TICK_VALUE,
        "execution.point_value": POINT_VALUE,
        "execution.slippage_ticks": 1,
        "execution.commission_per_contract_side": 0.62,
        "risk.initial_capital": INITIAL_CAPITAL,
        "risk.risk_per_trade_pct": DYNAMIC_RISK_PCT,
        "risk.max_sl_ticks": MAX_SL_TICKS,
        "risk.max_trades_per_day": MAX_TRADES_PER_DAY,
        "risk.max_concurrent_positions": MAX_CONCURRENT_POSITIONS,
        "risk.min_stop_or_ratio": 0.0,
        "risk.max_contracts": spec.sizing.max_contracts,
        "strategy.setup_validity_minutes": SETUP_VALIDITY_MINUTES,
        "strategy.retest_tolerance_ticks": RETEST_TOLERANCE_TICKS,
        "strategy.tp_rr": TP_RR,
        "strategy.entry_reference": "or_retracement",
        "strategy.entry_trigger": "touch",
        "strategy.or_retracement_pct": spec.retracement_pct,
    }


def verify_settings(payload: Mapping[str, Any] | Any, arm_id: str) -> list[str]:
    """Lista de desviaciones de los campos congelados; vacío significa OK."""
    data = payload if isinstance(payload, Mapping) else payload.model_dump()
    problems: list[str] = []
    for path, expected in locked_settings(arm_id).items():
        actual = _get_path(data, path)
        if actual is _MISSING:
            problems.append(f"{path}: ausente (esperado {expected!r})")
        elif isinstance(expected, float):
            try:
                same = math.isclose(float(actual), expected, rel_tol=0.0, abs_tol=1e-12)
            except (TypeError, ValueError):
                same = False
            if not same:
                problems.append(f"{path}: esperado {expected!r}, actual {actual!r}")
        elif actual != expected:
            problems.append(f"{path}: esperado {expected!r}, actual {actual!r}")
    return problems


def _deep_merge(base: dict[str, Any], patch: Mapping[str, Any]) -> None:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = copy.deepcopy(value)


def build_arm_config(
    base: Mapping[str, Any],
    arm_id: str,
    *,
    feed_path: str = RESERVED_FEED_PATH,
) -> dict[str, Any]:
    """Construye el payload inmutable de un brazo sobre una base P1."""
    if arm_id not in ARM_SPECS:
        raise KeyError(f"brazo desconocido: {arm_id!r}")
    spec = ARM_SPECS[arm_id]
    payload = copy.deepcopy(dict(base))
    _deep_merge(
        payload,
        {
            "mode": "paper",
            "feed": {
                "provider": "csv",
                "csv_path": str(feed_path),
                "series_mode": "raw",
                "exclude_roll_sessions": True,
                "loop_sessions": False,
                "replay_speed": 1.0,
                "start_date": "",
                "latency_ms": 0,
            },
            "live": {"live_enabled": False},
            "execution": {
                "tick_size": TICK_SIZE,
                "tick_value": TICK_VALUE,
                "point_value": POINT_VALUE,
                "slippage_ticks": 1,
                "commission_per_contract_side": 0.62,
                "fill_model": "next_open",
            },
            "risk": {
                "initial_capital": INITIAL_CAPITAL,
                "risk_per_trade_pct": DYNAMIC_RISK_PCT,
                "max_sl_ticks": MAX_SL_TICKS,
                "max_trades_per_day": MAX_TRADES_PER_DAY,
                "max_concurrent_positions": MAX_CONCURRENT_POSITIONS,
                "min_stop_or_ratio": 0.0,
                "max_contracts": spec.sizing.max_contracts,
            },
            "strategy": {
                "setup_validity_minutes": SETUP_VALIDITY_MINUTES,
                "retest_tolerance_ticks": RETEST_TOLERANCE_TICKS,
                "tp_rr": TP_RR,
                "entry_reference": "or_retracement",
                "entry_trigger": "touch",
                "or_retracement_pct": spec.retracement_pct,
            },
        },
    )
    payload["sizing"] = spec.sizing.as_dict()
    from server.config import Settings

    settings = Settings.model_validate(payload)
    problems = verify_settings(settings, arm_id)
    if problems:
        raise LsrrsError(f"{arm_id}: config fuera del lock: {'; '.join(problems)}")
    return payload


@dataclass(frozen=True)
class LoadedArm:
    arm_id: str
    settings: Any
    sizing: SizingPolicy
    payload: dict[str, Any]


def parse_arm_payload(payload: Mapping[str, Any], arm_id: str) -> LoadedArm:
    """Valida un payload L/S/R/RS y devuelve la política efectiva."""
    if arm_id not in ARM_SPECS:
        raise KeyError(f"brazo desconocido: {arm_id!r}")
    if not isinstance(payload, Mapping):
        raise LsrrsError(f"{arm_id}: el perfil debe ser un objeto JSON")
    raw_sizing = payload.get("sizing")
    if not isinstance(raw_sizing, Mapping):
        raise LsrrsError(f"{arm_id}: falta el bloque sizing")
    unknown = sorted(set(raw_sizing) - {"mode", "risk_per_trade_pct", "fixed_risk_usd"})
    if unknown:
        raise LsrrsError(f"{arm_id}: claves de sizing desconocidas: {unknown}")
    for key in ("mode", "risk_per_trade_pct", "fixed_risk_usd"):
        if key not in raw_sizing:
            raise LsrrsError(f"{arm_id}: sizing sin {key}")

    from server.config import Settings

    try:
        settings = Settings.model_validate(payload)
    except Exception as exc:  # noqa: BLE001
        raise LsrrsError(f"{arm_id}: config inválida: {exc}") from exc
    spec = ARM_SPECS[arm_id]
    try:
        policy = SizingPolicy(
            mode=str(raw_sizing["mode"]),  # type: ignore[arg-type]
            max_contracts=int(settings.risk.max_contracts),
            risk_per_trade_pct=float(raw_sizing["risk_per_trade_pct"]),
            fixed_risk_usd=(
                None
                if raw_sizing["fixed_risk_usd"] is None
                else float(raw_sizing["fixed_risk_usd"])
            ),
        )
    except (TypeError, ValueError) as exc:
        raise LsrrsError(f"{arm_id}: sizing inválido: {exc}") from exc

    problems: list[str] = []
    if policy.mode != spec.sizing.mode:
        problems.append(f"sizing.mode: esperado {spec.sizing.mode!r}, actual {policy.mode!r}")
    if policy.max_contracts != spec.sizing.max_contracts:
        problems.append(
            "sizing.max_contracts (risk.max_contracts): "
            f"esperado {spec.sizing.max_contracts}, actual {policy.max_contracts}"
        )
    if not math.isclose(
        policy.risk_per_trade_pct, spec.sizing.risk_per_trade_pct, abs_tol=1e-12
    ):
        problems.append(
            "sizing.risk_per_trade_pct: "
            f"esperado {spec.sizing.risk_per_trade_pct}, actual {policy.risk_per_trade_pct}"
        )
    expected_fixed = spec.sizing.fixed_risk_usd
    actual_fixed = policy.fixed_risk_usd
    if (expected_fixed is None) != (actual_fixed is None) or (
        expected_fixed is not None
        and actual_fixed is not None
        and not math.isclose(actual_fixed, expected_fixed, abs_tol=1e-12)
    ):
        problems.append(
            f"sizing.fixed_risk_usd: esperado {expected_fixed!r}, actual {actual_fixed!r}"
        )
    problems.extend(verify_settings(settings, arm_id))
    if problems:
        raise LsrrsError(f"{arm_id}: perfil fuera del lock: {'; '.join(problems)}")
    return LoadedArm(arm_id, settings, policy, dict(payload))


def load_arm_profile(path: str | Path, arm_id: str) -> LoadedArm:
    config_path = Path(path)
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LsrrsError(f"{arm_id}: no se puede leer {config_path}: {exc}") from exc
    return parse_arm_payload(payload, arm_id)


# --------------------------------------------------------------------------- diffs


def diff_configs(
    left: Any,
    right: Any,
    prefix: str = "",
) -> list[dict[str, Any]]:
    """Diff determinista; las claves ausentes se marcan como ``<missing>``."""
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        out: list[dict[str, Any]] = []
        for key in sorted(set(left) | set(right)):
            child = f"{prefix}.{key}" if prefix else str(key)
            out.extend(
                diff_configs(
                    left.get(key, _MISSING),
                    right.get(key, _MISSING),
                    child,
                )
            )
        return out
    if left != right:
        return [{"path": prefix, "left": _jsonable(left), "right": _jsonable(right)}]
    return []


EXPECTED_DIFFS: dict[tuple[str, str], tuple[str, ...]] = {
    ("L", "S"): (
        "risk.max_contracts",
        "sizing.fixed_risk_usd",
        "sizing.mode",
    ),
    ("L", "R"): ("strategy.or_retracement_pct",),
    ("S", "RS"): ("strategy.or_retracement_pct",),
    ("R", "RS"): (
        "risk.max_contracts",
        "sizing.fixed_risk_usd",
        "sizing.mode",
    ),
}


def verify_arm_differences(configs: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Comprueba que cada par difiere exactamente en la palanca declarada."""
    problems: list[str] = []
    for arm in ARM_IDS:
        if arm not in configs:
            problems.append(f"falta el perfil {arm}")
    if problems:
        return problems
    for (left, right), expected_paths in EXPECTED_DIFFS.items():
        actual = tuple(item["path"] for item in diff_configs(configs[left], configs[right]))
        if actual != expected_paths:
            problems.append(
                f"{left}->{right}: diferencias {actual!r}; se esperaban {expected_paths!r}"
            )
    return problems


# --------------------------------------------------------------------------- sessions


@dataclass(frozen=True)
class SessionResult:
    """Resultado cerrado de una sesión; 0 es una sesión sin operación."""

    session: str
    net_usd: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "session", normalize_session(self.session))
        object.__setattr__(self, "net_usd", _finite(self.net_usd, "net_usd"))


@dataclass(frozen=True)
class AlignedSessions:
    sessions: tuple[str, ...]
    nets: Mapping[str, dict[str, float]]
    missing: Mapping[str, tuple[str, ...]]

    @property
    def complete(self) -> bool:
        return not any(self.missing.values())

    def series(self, arm: str) -> list[float]:
        if arm not in self.nets:
            raise KeyError(f"brazo ausente: {arm!r}")
        gaps = self.missing.get(arm, ())
        if gaps:
            raise IncompleteAlignmentError(f"{arm}: faltan sesiones {list(gaps)}")
        return [self.nets[arm][session] for session in self.sessions]

    def delta(self, left: str, right: str) -> list[float]:
        if not self.complete:
            detail = {arm: list(gaps) for arm, gaps in self.missing.items() if gaps}
            raise IncompleteAlignmentError(f"alineación incompleta: {detail}")
        return [
            self.nets[right][session] - self.nets[left][session]
            for session in self.sessions
        ]

    def rows(self) -> list[dict[str, Any]]:
        return [
            {
                "session": session,
                "net_usd": {
                    arm: self.nets[arm].get(session) for arm in self.nets
                },
            }
            for session in self.sessions
        ]


def align_sessions(
    results_by_arm: Mapping[str, Iterable[SessionResult]],
) -> AlignedSessions:
    """Alinea por fecha; una sesión sin fila es un hueco, no un cero."""
    nets: dict[str, dict[str, float]] = {}
    for arm, rows in results_by_arm.items():
        if not arm:
            raise ValueError("nombre de brazo vacío")
        if arm in nets:
            raise ValueError(f"brazo duplicado: {arm!r}")
        per_session: dict[str, float] = {}
        for row in rows:
            if row.session in per_session:
                raise ValueError(f"{arm}: sesión duplicada {row.session}")
            per_session[row.session] = float(row.net_usd)
        nets[arm] = per_session
    sessions = sorted({session for per in nets.values() for session in per})
    missing = {
        arm: tuple(session for session in sessions if session not in per)
        for arm, per in nets.items()
    }
    return AlignedSessions(tuple(sessions), nets, missing)


def aggregate_trade_sessions(
    trades: Iterable[TradeRecord],
    regime: str | CostRegime = "1x",
) -> dict[str, SessionResult]:
    """Agrupa trades por sesión; no inventa filas para sesiones sin trade."""
    totals: dict[str, float] = {}
    for trade in trades:
        totals[trade.session] = totals.get(trade.session, 0.0) + net_from_gross(
            trade.gross_usd, trade.qty, regime
        )
    return {
        session: SessionResult(session, value)
        for session, value in sorted(totals.items())
    }


# --------------------------------------------------------------------------- no-fills


@dataclass(frozen=True)
class SignalRecord:
    signal_id: str
    session: str
    filled: bool

    def __post_init__(self) -> None:
        if not str(self.signal_id).strip():
            raise ValueError("signal_id vacío")
        object.__setattr__(self, "signal_id", str(self.signal_id).strip())
        object.__setattr__(self, "session", normalize_session(self.session))
        if not isinstance(self.filled, bool):
            raise ValueError("filled debe ser bool")


@dataclass(frozen=True)
class TradeRecord:
    signal_id: str
    session: str
    gross_usd: float
    qty: int = 1

    def __post_init__(self) -> None:
        if not str(self.signal_id).strip():
            raise ValueError("signal_id vacío")
        object.__setattr__(self, "signal_id", str(self.signal_id).strip())
        object.__setattr__(self, "session", normalize_session(self.session))
        object.__setattr__(self, "gross_usd", _finite(self.gross_usd, "gross_usd"))
        if int(self.qty) < 1:
            raise ValueError("qty debe ser >= 1")
        object.__setattr__(self, "qty", int(self.qty))

    def net(self, regime: str | CostRegime = "1x") -> float:
        return net_from_gross(self.gross_usd, self.qty, regime)


def account_no_fills(
    signals_by_arm: Mapping[str, Iterable[SignalRecord]],
    trades_by_arm: Mapping[str, Iterable[TradeRecord]] | None = None,
) -> dict[str, Any]:
    """Cuenta señales, fills y no-fills; no imputa ni convierte no-fills.

    Con ``trades_by_arm`` comprueba además que ningún no-fill aparece como
    trade, que todos los fills tienen trade y que no hay IDs duplicados.
    """
    trades_by_arm = trades_by_arm or {}
    arms: dict[str, Any] = {}
    problems: list[str] = []

    for arm, records in signals_by_arm.items():
        signals = list(records)
        ids = [item.signal_id for item in signals]
        duplicates = sorted({value for value in ids if ids.count(value) > 1})
        if duplicates:
            raise NoFillAccountingError(f"{arm}: signal_id duplicados {duplicates}")
        no_fill_ids = sorted(item.signal_id for item in signals if not item.filled)
        fills = sum(1 for item in signals if item.filled)
        fill_rate = (fills / len(signals)) if signals else None
        report: dict[str, Any] = {
            "signals": len(signals),
            "fills": fills,
            "no_fills": len(no_fill_ids),
            "no_fill_ids": no_fill_ids,
            "fill_rate": fill_rate,
            "imputed": [],
            "unreconciled_fills": [],
            "unexpected_trades": [],
            "duplicate_trades": [],
            "session_mismatches": [],
            "trades_checked": arm in trades_by_arm,
            "complete": False,
        }

        if arm in trades_by_arm:
            trades = list(trades_by_arm[arm])
            trade_ids = [item.signal_id for item in trades]
            duplicate_trades = sorted(
                {value for value in trade_ids if trade_ids.count(value) > 1}
            )
            signal_by_id = {item.signal_id: item for item in signals}
            imputed = sorted(set(no_fill_ids) & set(trade_ids))
            unreconciled = sorted(
                item.signal_id for item in signals if item.filled and item.signal_id not in trade_ids
            )
            unexpected = sorted(set(trade_ids) - set(signal_by_id))
            mismatches = sorted(
                trade.signal_id
                for trade in trades
                if trade.signal_id in signal_by_id
                and trade.session != signal_by_id[trade.signal_id].session
            )
            report.update(
                {
                    "imputed": imputed,
                    "unreconciled_fills": unreconciled,
                    "unexpected_trades": unexpected,
                    "duplicate_trades": duplicate_trades,
                    "session_mismatches": mismatches,
                }
            )
            if imputed:
                problems.append(f"{arm}: no-fills imputados como trades: {imputed}")
            if unreconciled:
                problems.append(f"{arm}: fills sin trade: {unreconciled}")
            if unexpected:
                problems.append(f"{arm}: trades sin señal: {unexpected}")
            if duplicate_trades:
                problems.append(f"{arm}: trades duplicados: {duplicate_trades}")
            if mismatches:
                problems.append(f"{arm}: trade en sesión distinta: {mismatches}")
            report["complete"] = not (
                imputed or unreconciled or unexpected or duplicate_trades or mismatches
            )
        arms[arm] = report

    return {
        "arms": arms,
        "trades_checked": bool(trades_by_arm),
        "complete": bool(trades_by_arm) and all(item["complete"] for item in arms.values()),
        "problems": problems,
    }


def reconcile_no_fill_ids(
    report: Mapping[str, Any],
    pairs: Sequence[tuple[str, str]] = (("L", "S"), ("R", "RS")),
) -> list[str]:
    """Los pares con la misma señal deben compartir exactamente los IDs."""
    problems: list[str] = []
    arms = report.get("arms") or {}
    for left, right in pairs:
        if left not in arms or right not in arms:
            problems.append(f"faltan brazos para conciliar {left}/{right}")
            continue
        ids_left = list(arms[left]["no_fill_ids"])
        ids_right = list(arms[right]["no_fill_ids"])
        if ids_left != ids_right:
            problems.append(f"{left}/{right}: no-fill IDs distintos {ids_left} != {ids_right}")
    return problems


# --------------------------------------------------------------------------- power


def normal_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(float(value) / math.sqrt(2.0)))


def moving_block_bootstrap(
    delta: Sequence[float],
    *,
    block: int = BOOTSTRAP_BLOCK,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> list[float]:
    """Bootstrap de bloques móviles de la media; salida determinista y ordenada."""
    values = [_finite(value, "delta") for value in delta]
    n = len(values)
    if n == 0:
        raise ValueError("delta vacío")
    if int(block) < 1 or int(block) > n:
        raise ValueError(f"bloque inválido: {block} para n={n}")
    if int(resamples) < 1:
        raise ValueError("resamples debe ser >= 1")
    rng = random.Random(int(seed))
    blocks = math.ceil(n / int(block))
    out: list[float] = []
    for _ in range(int(resamples)):
        sample: list[float] = []
        for _ in range(blocks):
            start = rng.randrange(0, n - int(block) + 1)
            sample.extend(values[start : start + int(block)])
        out.append(sum(sample[:n]) / n)
    out.sort()
    return out


def _ci_bounds(sorted_values: Sequence[float]) -> tuple[float, float]:
    n = len(sorted_values)
    if n == 0:
        raise ValueError("bootstrap vacío")
    low = sorted_values[min(int((1.0 - CONFIDENCE) / 2.0 * n), n - 1)]
    high = sorted_values[max(int((1.0 + CONFIDENCE) / 2.0 * n) - 1, 0)]
    return low, high


def power_stats(
    delta: Sequence[float],
    *,
    block: int = BOOTSTRAP_BLOCK,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
    target_sessions: int = TARGET_SESSIONS,
) -> dict[str, Any]:
    """Media, IC, p, N80, potencia y MDE de una serie de deltas por sesión."""
    values = [_finite(value, "delta") for value in delta]
    n = len(values)
    if n < 2:
        raise ValueError("se necesitan al menos dos sesiones")
    if int(target_sessions) < 1:
        raise ValueError("target_sessions debe ser >= 1")
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    boot = moving_block_bootstrap(
        values, block=block, resamples=resamples, seed=seed
    )
    se = statistics.stdev(boot) if len(boot) > 1 else 0.0
    ci_low, ci_high = _ci_bounds(boot)
    share_zero_or_less = sum(1 for value in boot if value <= 0.0) / len(boot)
    share_zero_or_more = sum(1 for value in boot if value >= 0.0) / len(boot)
    p_two_sided = min(1.0, 2.0 * min(share_zero_or_less, share_zero_or_more))

    if mean == 0.0:
        n80_exact = None
        n80_sessions = None
    else:
        n80_exact = ((Z_95 + Z_80) * se * math.sqrt(n) / abs(mean)) ** 2
        n80_sessions = math.ceil(n80_exact)
    se_target = se * math.sqrt(n / int(target_sessions))
    if se_target > 0.0:
        power_at_target = normal_cdf(abs(mean) / se_target - Z_95)
    elif mean != 0.0:
        power_at_target = 1.0
    else:
        power_at_target = 0.0
    mde_total = (Z_95 + Z_80) * se * math.sqrt(n * int(target_sessions))
    valid_resamples = sum(1 for value in boot if math.isfinite(value))

    return {
        "sessions": n,
        "mean_session_usd": mean,
        "sd_session_usd": sd,
        "se_mean_usd": se,
        "ci95_mean_usd": [ci_low, ci_high],
        "p_two_sided": p_two_sided,
        "effect_total_usd": mean * n,
        "n80_exact": n80_exact,
        "n80_sessions": n80_sessions,
        "target_sessions": int(target_sessions),
        "power_at_target": power_at_target,
        "mde_total_usd_at_target": mde_total,
        "expected_total_usd_at_target": mean * int(target_sessions),
        "valid_resamples": valid_resamples,
        "minimum_valid_resamples": MIN_VALID_RESAMPLES,
        "valid_resamples_ok": valid_resamples >= MIN_VALID_RESAMPLES,
        "bootstrap": {
            "block_sessions": int(block),
            "resamples": int(resamples),
            "seed": int(seed),
            "confidence": CONFIDENCE,
        },
    }
