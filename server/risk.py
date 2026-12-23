"""Módulo de riesgo independiente del motor y de la interfaz."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .config import Settings
from .models import Signal
from .timeutil import et_minutes, hm_to_minutes


@dataclass
class RiskDecision:
    ok: bool
    reason: str
    qty: int = 0
    risk_amount: float = 0.0
    stop_ticks: float = 0.0


class RiskManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.emergency = False
        self.emergency_reason = ""
        self.emergency_ts: int | None = None
        self.daily_brake = False
        self.daily_brake_reason = ""
        # Prop-firm state. Only used when settings.prop.enabled is True.
        self.prop_floor: float | None = None
        self.prop_peak: float = 0.0
        self.prop_best_day_pnl: float = 0.0
        self.prop_failed = False
        self.prop_failed_reason = ""
        self.prop_day: str | None = None
        self.prop_last_balance: float = 0.0
        self.prop_day_start_balance: float = 0.0

    # ---------------------------------------------------------------- emergency
    def trigger_emergency(self, reason: str, ts: int) -> None:
        self.emergency = True
        self.emergency_reason = reason
        self.emergency_ts = ts

    def clear_emergency(self) -> None:
        self.emergency = False
        self.emergency_reason = ""
        self.emergency_ts = None

    # --------------------------------------------------------------- daily brake
    def trigger_daily_brake(self, reason: str) -> None:
        self.daily_brake = True
        self.daily_brake_reason = reason

    def clear_daily_brake(self) -> None:
        self.daily_brake = False
        self.daily_brake_reason = ""

    # ------------------------------------------------------------------ limits
    def daily_loss_limit(self, day_start_equity: float | None = None) -> float:
        base = self.settings.risk.initial_capital if day_start_equity is None else day_start_equity
        limit = base * self.settings.risk.max_daily_loss_pct / 100
        prop = self.settings.prop
        if prop.enabled and prop.daily_loss_limit > 0:
            limit = min(limit, prop.daily_loss_limit)
        return limit

    def daily_loss_hit(self, day_pnl: float, day_start_equity: float) -> bool:
        limit = self.daily_loss_limit(day_start_equity)
        return limit > 0 and day_pnl <= -limit

    def daily_loss_remaining(self, day_pnl: float, day_start_equity: float) -> float:
        return max(0.0, self.daily_loss_limit(day_start_equity) + day_pnl)

    def daily_profit_limit(self) -> float | None:
        pct = self.settings.risk.max_daily_profit_pct
        if pct <= 0:
            return None
        return self.settings.risk.initial_capital * pct / 100

    def max_contracts(self) -> int:
        cap = self.settings.risk.max_contracts
        prop = self.settings.prop
        if prop.enabled and prop.max_contracts > 0:
            cap = min(cap, prop.max_contracts)
        return cap

    # --------------------------------------------------------------- volatility
    def volatility_scale(self, recent_vol: float | None, reference_vol: float | None) -> float:
        """Risk multiplier from recent volatility vs a baseline.

        Low recent volatility -> scale above 1; high -> below 1. Clipped to
        [vol_min_scale, vol_max_scale]. Returns 1.0 when disabled or invalid.
        """
        rcfg = self.settings.risk
        if not rcfg.vol_sizing_enabled:
            return 1.0
        if recent_vol is None or reference_vol is None:
            return 1.0
        if not (math.isfinite(recent_vol) and math.isfinite(reference_vol)):
            return 1.0
        if recent_vol <= 0 or reference_vol <= 0:
            return 1.0
        scale = reference_vol / recent_vol
        return max(rcfg.vol_min_scale, min(rcfg.vol_max_scale, scale))

    def size(self, equity: float, stop_ticks: float, vol_scale: float = 1.0) -> tuple[int, float, str]:
        rcfg = self.settings.risk
        ecfg = self.settings.execution
        scale = 1.0
        if rcfg.vol_sizing_enabled:
            if math.isfinite(vol_scale):
                scale = max(rcfg.vol_min_scale, min(rcfg.vol_max_scale, vol_scale))
        risk_budget = max(equity, 0.0) * rcfg.risk_per_trade_pct / 100 * scale
        per_contract = max(stop_ticks, 1.0) * ecfg.tick_value
        if per_contract <= 0:
            return 0, 0.0, "Valor de tick inválido"
        qty = math.floor(risk_budget / per_contract)
        qty = min(qty, self.max_contracts())
        if qty < 1:
            return 0, 0.0, (
                f"Capital/riesgo insuficiente: {risk_budget:.2f} USD para {per_contract:.2f} USD por contrato"
            )
        risk_amount = round(qty * per_contract, 2)
        return qty, risk_amount, ""

    # --------------------------------------------------------------- prop rules
    def prop_consistency_limit(self) -> float:
        prop = self.settings.prop
        if not prop.enabled or prop.consistency_pct <= 0:
            return 0.0
        return prop.profit_target * prop.consistency_pct / 100

    def prop_forced_close_time(self) -> str:
        rcfg = self.settings.risk
        prop = self.settings.prop
        times: list[str] = []
        if rcfg.close_at_session_end and rcfg.session_close_time:
            times.append(rcfg.session_close_time)
        if prop.enabled and prop.forced_close_time:
            times.append(prop.forced_close_time)
        return min(times) if times else ""

    def prop_entry_cutoff_time(self) -> str:
        prop = self.settings.prop
        if prop.enabled and prop.last_entry_time:
            return prop.last_entry_time
        return self.prop_forced_close_time()

    def in_news_window(self, now_ts: int) -> bool:
        prop = self.settings.prop
        if not prop.enabled or prop.news_window_minutes <= 0 or not prop.news_times:
            return False
        minute = et_minutes(now_ts, self.settings.orb.timezone)
        for hhmm in prop.news_times:
            if abs(minute - hm_to_minutes(hhmm)) <= prop.news_window_minutes:
                return True
        return False

    def prop_start_day(self, day: str, balance: float) -> None:
        prop = self.settings.prop
        if not prop.enabled:
            return
        if self.prop_floor is None:
            self.prop_floor = prop.account_size - prop.max_loss
        if self.prop_day == day:
            return
        if self.prop_day is not None and prop.trailing_mode == "end_of_day":
            self.prop_floor = max(self.prop_floor, self.prop_last_balance - prop.max_loss)
        if prop.trailing_cap > 0:
            self.prop_floor = min(self.prop_floor, prop.trailing_cap)
        self.prop_day = day
        self.prop_day_start_balance = balance
        self.prop_last_balance = balance
        self.prop_peak = max(self.prop_peak, balance)

    def prop_update(self, balance: float) -> str:
        """Update trailing state with current balance (realized + unrealized).

        Returns the failure reason when the trailing max loss is touched.
        """
        prop = self.settings.prop
        if not prop.enabled:
            return ""
        if self.prop_floor is None:
            self.prop_floor = prop.account_size - prop.max_loss
        if prop.trailing_mode == "intraday":
            self.prop_peak = max(self.prop_peak, balance)
            floor = self.prop_peak - prop.max_loss
            if prop.trailing_cap > 0:
                floor = min(floor, prop.trailing_cap)
            self.prop_floor = max(self.prop_floor, floor)
        if balance <= self.prop_floor:
            self.prop_failed = True
            self.prop_failed_reason = (
                f"Pérdida máxima de prop firm alcanzada: balance {balance:.2f} "
                f"<= umbral {self.prop_floor:.2f}"
            )
            return self.prop_failed_reason
        return ""

    def prop_end_day(self, day: str, balance: float, day_pnl: float) -> None:
        prop = self.settings.prop
        if not prop.enabled:
            return
        self.prop_last_balance = balance
        if self.prop_floor is None:
            self.prop_floor = prop.account_size - prop.max_loss
        if prop.trailing_mode == "end_of_day":
            self.prop_floor = max(self.prop_floor, balance - prop.max_loss)
        if prop.trailing_cap > 0:
            self.prop_floor = min(self.prop_floor, prop.trailing_cap)
        self.prop_best_day_pnl = max(self.prop_best_day_pnl, day_pnl)

    def prop_reset(self) -> None:
        self.prop_floor = None
        self.prop_peak = 0.0
        self.prop_best_day_pnl = 0.0
        self.prop_failed = False
        self.prop_failed_reason = ""
        self.prop_day = None
        self.prop_last_balance = 0.0
        self.prop_day_start_balance = 0.0

    def prop_status(self, day_pnl: float = 0.0) -> dict:
        prop = self.settings.prop
        if not prop.enabled:
            return {"enabled": False}
        limit = self.prop_consistency_limit()
        return {
            "enabled": True,
            "profile": prop.profile,
            "name": prop.name,
            "account_size": prop.account_size,
            "profit_target": prop.profit_target,
            "max_loss": prop.max_loss,
            "trailing_mode": prop.trailing_mode,
            "trailing_floor": round(self.prop_floor, 2) if self.prop_floor is not None else None,
            "trailing_cap": prop.trailing_cap or None,
            "consistency_pct": prop.consistency_pct,
            "consistency_limit": round(limit, 2),
            "best_day_pnl": round(self.prop_best_day_pnl, 2),
            "consistency_ok": limit <= 0 or max(self.prop_best_day_pnl, day_pnl) < limit,
            "daily_loss_limit": prop.daily_loss_limit,
            "max_contracts": self.max_contracts(),
            "news_window_minutes": prop.news_window_minutes,
            "news_times": list(prop.news_times),
            "forced_close_time": prop.forced_close_time,
            "last_entry_time": prop.last_entry_time,
            "failed": self.prop_failed,
            "failed_reason": self.prop_failed_reason or None,
        }

    def _prop_reason(self, equity: float, day_pnl: float, now_ts: int) -> str:
        prop = self.settings.prop
        if self.prop_floor is not None and equity <= self.prop_floor:
            return (
                f"Pérdida máxima de prop firm alcanzada: balance {equity:.2f} "
                f"<= umbral {self.prop_floor:.2f}"
            )
        limit = self.prop_consistency_limit()
        if limit > 0 and day_pnl >= limit:
            return (
                f"Regla de consistencia: mejor día {day_pnl:.2f} USD "
                f"alcanza el límite ({limit:.2f} USD)"
            )
        cutoff = prop.last_entry_time or prop.forced_close_time
        if cutoff:
            minute = et_minutes(now_ts, self.settings.orb.timezone)
            if minute >= hm_to_minutes(cutoff):
                return f"Cierre forzado de prop firm: sin entradas desde {cutoff} ET"
        if self.in_news_window(now_ts):
            return "Ventana de noticias activa"
        return ""

    def _min_stop_or_reason(self, signal: Signal, stop_ticks: float) -> str:
        """Motivo de rechazo si el stop es demasiado estrecho frente al ORB.

        La regla solo se evalúa cuando está activada. Si falta el ancho del ORB
        o no es válido, la señal se rechaza: no se puede validar la geometría y
        dejarla pasar convertiría el filtro en un no-op silencioso.
        """
        ratio = self.settings.risk.min_stop_or_ratio
        if ratio <= 0:
            return ""
        meta = signal.meta if isinstance(signal.meta, dict) else {}
        try:
            orb_high = float(meta["orb_high"])
            orb_low = float(meta["orb_low"])
        except (KeyError, TypeError, ValueError):
            return "Sin datos de ORB para validar la relación stop/ORB"
        width_ticks = (orb_high - orb_low) / self.settings.execution.tick_size
        if not math.isfinite(width_ticks) or width_ticks <= 0:
            return "Ancho de ORB inválido para validar la relación stop/ORB"
        stop_or = stop_ticks / width_ticks
        if not math.isfinite(stop_or):
            return "Relación stop/ORB inválida"
        if stop_or < ratio:
            return (
                f"Relación stop/ORB {stop_or:.3f} por debajo del mínimo "
                f"({ratio:.2f})"
            )
        return ""

    # ------------------------------------------------------------------ checks
    def evaluate(
        self,
        signal: Signal,
        *,
        equity: float,
        open_positions: int,
        day_pnl: float,
        day_start_equity: float,
        trades_today: int,
        now_ts: int,
        last_exit_ts: int | None,
        consecutive_losses: int,
        has_pending_entry: bool,
        vol_scale: float = 1.0,
    ) -> RiskDecision:
        rcfg = self.settings.risk
        prop = self.settings.prop
        tick = self.settings.execution.tick_size
        stop_ticks = abs(signal.entry_price - signal.stop) / tick

        if self.emergency:
            return RiskDecision(False, f"Parada de emergencia activa: {self.emergency_reason}")
        if self.daily_brake:
            return RiskDecision(False, f"Freno diario activo: {self.daily_brake_reason}")
        if prop.enabled and self.prop_failed:
            return RiskDecision(False, f"Cuenta de prop firm fallida: {self.prop_failed_reason}")
        if has_pending_entry:
            return RiskDecision(False, "Ya existe una orden de entrada pendiente")
        if open_positions >= rcfg.max_concurrent_positions:
            return RiskDecision(False, "Máximo de posiciones simultáneas alcanzado")
        if trades_today >= rcfg.max_trades_per_day:
            return RiskDecision(False, f"Máximo de operaciones diarias alcanzado ({rcfg.max_trades_per_day})")
        # Segunda defensa: el tope se comprueba antes de calcular qty. No es
        # un límite de sizing; una señal que lo supera se rechaza.
        if stop_ticks > rcfg.max_sl_ticks:
            return RiskDecision(False, f"Stop de {stop_ticks:.0f} ticks excede el máximo ({rcfg.max_sl_ticks})")

        minute = et_minutes(now_ts, self.settings.orb.timezone)
        start_min = hm_to_minutes(rcfg.trade_window_start)
        end_min = hm_to_minutes(rcfg.trade_window_end)
        if not (start_min <= minute <= end_min):
            return RiskDecision(False, f"Fuera de la ventana de operación ({rcfg.trade_window_start}–{rcfg.trade_window_end} ET)")

        if rcfg.entry_exclusion_start and rcfg.entry_exclusion_end:
            exclusion_start = hm_to_minutes(rcfg.entry_exclusion_start)
            exclusion_end = hm_to_minutes(rcfg.entry_exclusion_end)
            # Rango semiabierto [inicio, fin): bloquea 11:00:00–12:59:59 y
            # permite reanudar exactamente a las 13:00:00.
            if exclusion_start <= minute < exclusion_end:
                return RiskDecision(
                    False,
                    "Ventana de exclusión de entradas activa "
                    f"({rcfg.entry_exclusion_start}–{rcfg.entry_exclusion_end} ET)",
                )

        stop_or_reason = self._min_stop_or_reason(signal, stop_ticks)
        if stop_or_reason:
            return RiskDecision(False, stop_or_reason)

        loss_limit = -self.daily_loss_limit(day_start_equity)
        if day_pnl <= loss_limit:
            return RiskDecision(False, f"Límite de pérdida diaria alcanzado ({day_pnl:.2f} USD)")
        profit_limit = self.daily_profit_limit()
        if profit_limit and day_pnl >= profit_limit:
            return RiskDecision(False, f"Objetivo de beneficio diario alcanzado ({day_pnl:.2f} USD)")
        if prop.enabled:
            prop_reason = self._prop_reason(equity, day_pnl, now_ts)
            if prop_reason:
                return RiskDecision(False, prop_reason)
        if rcfg.no_trade_after_consecutive_losses and consecutive_losses >= rcfg.no_trade_after_consecutive_losses:
            return RiskDecision(False, f"{consecutive_losses} pérdidas consecutivas: entradas bloqueadas")
        if last_exit_ts and rcfg.cooldown_minutes:
            elapsed = (now_ts - last_exit_ts) / 60
            if elapsed < rcfg.cooldown_minutes:
                return RiskDecision(False, f"Cooldown activo ({rcfg.cooldown_minutes - elapsed:.1f} min restantes)")

        qty, risk_amount, err = self.size(equity, stop_ticks, vol_scale=vol_scale)
        if qty < 1:
            return RiskDecision(False, err, 0, 0.0, stop_ticks)
        return RiskDecision(True, "", qty, risk_amount, stop_ticks)

    # ------------------------------------------------------------------- stats
    def open_risk_pct(self, risk_amount: float, equity: float) -> float:
        if equity <= 0:
            return 0.0
        return round(risk_amount / equity * 100, 2)
