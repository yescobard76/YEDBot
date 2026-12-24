"""Métricas de rendimiento a partir de operaciones cerradas reales o backtests."""

from __future__ import annotations

import json
import math
import statistics
from datetime import date
from typing import Any, Iterable

from .config import Settings
from .timeutil import local_dt

TRADING_DAYS = 252


def _safe_div(a: float, b: float) -> float | None:
    if b == 0:
        return None
    return a / b


def _streaks(pnls: list[float]) -> tuple[int, int, int, int]:
    """Devuelve (racha ganadora actual, máxima, racha perdedora actual, máxima)."""
    best_w = worst_l = cur_w = cur_l = 0
    last_win: int = 0
    for pnl in pnls:
        if pnl > 0:
            cur_w = cur_w + 1 if last_win >= 0 else 1
            cur_l = 0
            last_win = 1
            best_w = max(best_w, cur_w)
        elif pnl < 0:
            cur_l = cur_l + 1 if last_win <= 0 else 1
            cur_w = 0
            last_win = -1
            worst_l = max(worst_l, cur_l)
        else:
            cur_w = cur_l = 0
    return cur_w, best_w, cur_l, worst_l


def equity_curve(trades: list[dict], initial: float) -> list[dict]:
    equity = initial
    out = [{"ts": trades[0]["entry_ts"] if trades else 0, "equity": round(equity, 2)}]
    for t in sorted(trades, key=lambda x: x["exit_ts"]):
        equity += float(t["pnl"])
        out.append({"ts": int(t["exit_ts"]), "equity": round(equity, 2)})
    return out


def max_drawdown(curve: list[dict], initial: float) -> tuple[float, float, float]:
    peak = initial
    worst_abs = 0.0
    worst_pct = 0.0
    trough = initial
    for point in curve:
        eq = float(point["equity"])
        peak = max(peak, eq)
        dd = peak - eq
        if dd > worst_abs:
            worst_abs = dd
            worst_pct = (dd / peak * 100) if peak else 0.0
            trough = eq
    return round(worst_abs, 2), round(worst_pct, 3), round(trough, 2)


def _aggregate_keys(trades: list[dict], keys: list[Any]) -> list[dict]:
    buckets: dict[Any, dict] = {}
    for t, key in zip(trades, keys):
        if key is None:
            continue
        b = buckets.get(key)
        if b is None:
            b = buckets[key] = {"key": key, "trades": 0, "pnl": 0.0, "wins": 0, "losses": 0}
        b["trades"] += 1
        pnl = t["pnl"]
        b["pnl"] += float(pnl)
        if pnl > 0:
            b["wins"] += 1
        elif pnl < 0:
            b["losses"] += 1
    return sorted(buckets.values(), key=lambda x: x["key"])


def compute_tag_stats(trades: list[dict]) -> list[dict[str, Any]]:
    """Resumen por etiqueta: operaciones, aciertos, P&L neto, profit factor y R medio."""
    buckets: dict[str, dict[str, Any]] = {}
    for trade in trades:
        pnl = float(trade.get("pnl") or 0)
        r_multiple = float(trade.get("r_multiple") or 0)
        for raw_tag in trade.get("tags") or []:
            tag = " ".join(str(raw_tag).strip().split())
            if not tag:
                continue
            key = tag.lower()
            bucket = buckets.get(key)
            if bucket is None:
                bucket = buckets[key] = {
                    "tag": tag,
                    "trades": 0,
                    "wins": 0,
                    "losses": 0,
                    "gross_profit": 0.0,
                    "gross_loss": 0.0,
                    "net_pnl": 0.0,
                    "r_sum": 0.0,
                }
            bucket["trades"] += 1
            if pnl > 0:
                bucket["wins"] += 1
                bucket["gross_profit"] += pnl
            elif pnl < 0:
                bucket["losses"] += 1
                bucket["gross_loss"] += pnl
            bucket["net_pnl"] += pnl
            bucket["r_sum"] += r_multiple
    out: list[dict[str, Any]] = []
    for bucket in buckets.values():
        count = bucket["trades"]
        gross_loss = bucket["gross_loss"]
        out.append(
            {
                "tag": bucket["tag"],
                "trades": count,
                "wins": bucket["wins"],
                "losses": bucket["losses"],
                "win_rate": round(bucket["wins"] / count * 100, 2) if count else 0.0,
                "net_pnl": round(bucket["net_pnl"], 2),
                "profit_factor": round(bucket["gross_profit"] / abs(gross_loss), 2)
                if gross_loss < 0
                else None,
                "avg_r": round(bucket["r_sum"] / count, 2) if count else 0.0,
            }
        )
    out.sort(key=lambda item: (-item["trades"], item["tag"].lower()))
    return out


def compute_stats(
    trades: list[dict],
    initial_capital: float,
    sessions: Iterable[date | str] | None = None,
) -> dict[str, Any]:
    """Calcula métricas de rendimiento.

    ``sessions`` es el calendario de sesiones evaluadas. Si se proporciona, los
    días sin operaciones entran en la serie diaria con retorno cero, de modo que
    Sharpe y Sortino no se calculan solo sobre los días que tuvieron trades.
    """
    closed = sorted(trades, key=lambda t: t["exit_ts"])
    pnls = [float(t["pnl"]) for t in closed]
    total = len(closed)
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    gross_profit = sum(wins)
    gross_loss = sum(losses)
    net = sum(pnls)
    curve = equity_curve(closed, initial_capital)
    dd_abs, dd_pct, trough = max_drawdown(curve, initial_capital)

    # Rendimiento diario para Sharpe / Sortino. El calendario manda cuando se
    # conoce: una sesión sin trades es un retorno 0, no una sesión inexistente.
    exit_dts = [local_dt(int(t["exit_ts"])) for t in closed]
    daily: dict[str, float] = {}
    if sessions is not None:
        for session in sessions:
            key = session.isoformat() if isinstance(session, date) else str(session)
            daily[key] = 0.0
    for t, dt in zip(closed, exit_dts):
        day = dt.date().isoformat()
        daily[day] = daily.get(day, 0.0) + float(t["pnl"])
    returns = [daily[key] / initial_capital for key in sorted(daily)] if initial_capital else []
    sharpe = sortino = None
    if len(returns) >= 2:
        mean_r = statistics.fmean(returns)
        std = statistics.pstdev(returns)
        if std > 0:
            sharpe = round(mean_r / std * math.sqrt(TRADING_DAYS), 2)
        downside = [r for r in returns if r < 0]
        if len(downside) >= 1:
            dstd = math.sqrt(sum(r * r for r in downside) / len(returns))
            if dstd > 0:
                sortino = round(mean_r / dstd * math.sqrt(TRADING_DAYS), 2)

    rs = [float(t.get("r_multiple") or 0) for t in closed]
    win_rs = [r for r in rs if r > 0]
    loss_rs = [r for r in rs if r < 0]
    mfe_rs = [float(t.get("mfe_r") or 0) for t in closed]
    mae_rs = [float(t.get("mae_r") or 0) for t in closed]
    open_dds = [float(t.get("open_drawdown") or 0) for t in closed]
    durations = [int(t.get("duration_sec") or 0) for t in closed]
    cur_w, best_w, cur_l, best_l = _streaks(pnls)
    win_rate = (len(wins) / total * 100) if total else 0.0
    profit_factor = _safe_div(gross_profit, abs(gross_loss))
    expectancy = _safe_div(net, total) if total else 0.0
    avg_r = statistics.fmean(rs) if rs else 0.0
    r_count = len(rs)
    r_std = (
        math.sqrt(sum((r - avg_r) ** 2 for r in rs) / (r_count - 1))
        if r_count >= 2
        else None
    )
    t_stat = (
        avg_r / (r_std / math.sqrt(r_count))
        if (r_std is not None and r_std > 0)
        else None
    )
    t_trades_needed = (
        math.ceil((2.0 * r_std / avg_r) ** 2)
        if (r_std is not None and r_std > 0 and avg_r > 0 and t_stat is not None and t_stat < 2.0)
        else None
    )
    ordered_pnls = sorted(pnls, reverse=True)

    def _without(remove: int) -> tuple[float | None, float]:
        kept = ordered_pnls[remove:]
        if not kept:
            return None, 0.0
        kept_profit = sum(value for value in kept if value > 0)
        kept_loss = sum(-value for value in kept if value < 0)
        return (kept_profit / kept_loss if kept_loss > 0 else None), sum(kept)

    pf_without_best, net_without_best = _without(1)
    pf_without_top3, net_without_top3 = _without(3)
    avg_mfe_r = statistics.fmean(mfe_rs) if mfe_rs else 0.0
    avg_mae_r = statistics.fmean(mae_rs) if mae_rs else 0.0
    avg_open_dd = statistics.fmean(open_dds) if open_dds else 0.0
    max_open_dd = max(open_dds, default=0.0)

    by_hour = []
    for bucket in _aggregate_keys(closed, [dt.hour for dt in exit_dts]):
        bucket["label"] = f"{int(bucket['key']):02d}:00"
        bucket["win_rate"] = round(bucket["wins"] / bucket["trades"] * 100, 1) if bucket["trades"] else 0
        by_hour.append(bucket)

    by_direction = []
    for bucket in _aggregate_keys(closed, [t["direction"] for t in closed]):
        bucket["label"] = "Larga" if bucket["key"] == "long" else "Corta"
        bucket["win_rate"] = round(bucket["wins"] / bucket["trades"] * 100, 1) if bucket["trades"] else 0
        by_direction.append(bucket)

    by_signal = []
    for bucket in _aggregate_keys(closed, [t.get("signal_type") or "ORB" for t in closed]):
        bucket["label"] = bucket["key"]
        bucket["win_rate"] = round(bucket["wins"] / bucket["trades"] * 100, 1) if bucket["trades"] else 0
        by_signal.append(bucket)

    weekday_names = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    by_weekday = []
    for bucket in _aggregate_keys(closed, [dt.weekday() for dt in exit_dts]):
        bucket["label"] = weekday_names[int(bucket["key"])]
        by_weekday.append(bucket)

    by_day = [
        {
            "date": bucket["key"],
            "trades": bucket["trades"],
            "pnl": bucket["pnl"],
            "wins": bucket["wins"],
            "win_rate": round(bucket["wins"] / bucket["trades"] * 100, 1) if bucket["trades"] else 0,
        }
        for bucket in _aggregate_keys(closed, [dt.date().isoformat() for dt in exit_dts])
    ]

    monthly: dict[str, dict] = {}
    for t, d in zip(closed, exit_dts):
        key = f"{d.year}-{d.month:02d}"
        m = monthly.get(key)
        if m is None:
            m = monthly[key] = {"key": key, "label": key, "trades": 0, "pnl": 0.0, "wins": 0}
        m["trades"] += 1
        m["pnl"] += float(t["pnl"])
        if t["pnl"] > 0:
            m["wins"] += 1
    for m in monthly.values():
        m["win_rate"] = round(m["wins"] / m["trades"] * 100, 1) if m["trades"] else 0

    daily_series = [{"key": k, "label": k[5:], "pnl": round(v, 2)} for k, v in sorted(daily.items())]

    return {
        "trades": total,
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": total - len(wins) - len(losses),
        "win_rate": round(win_rate, 2),
        "profit_factor": round(profit_factor, 2) if profit_factor is not None else None,
        "expectancy": round(expectancy or 0.0, 2),
        "net_profit": round(net, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "fees": round(sum(float(t.get("fees") or 0) for t in closed), 2),
        "avg_win": round(statistics.fmean(wins), 2) if wins else 0.0,
        "avg_loss": round(statistics.fmean(losses), 2) if losses else 0.0,
        "avg_trade": round(statistics.fmean(pnls), 2) if pnls else 0.0,
        "avg_r": round(avg_r, 2),
        "r_std": round(r_std, 4) if r_std is not None else None,
        "t_stat": round(t_stat, 4) if t_stat is not None else None,
        "t_trades_needed": t_trades_needed,
        "pf_without_best": round(pf_without_best, 2) if pf_without_best is not None else None,
        "pf_without_top3": round(pf_without_top3, 2) if pf_without_top3 is not None else None,
        "net_without_best": round(net_without_best, 2),
        "net_without_top3": round(net_without_top3, 2),
        "avg_mfe_r": round(avg_mfe_r, 2),
        "avg_mae_r": round(avg_mae_r, 2),
        "avg_open_drawdown": round(avg_open_dd, 2),
        "max_open_drawdown": round(max_open_dd, 2),
        "max_open_drawdown_pct": round(max_open_dd / initial_capital * 100, 3) if initial_capital else 0.0,
        "open_drawdown": round(max_open_dd, 2),
        "open_drawdown_pct": round(max_open_dd / initial_capital * 100, 3) if initial_capital else 0.0,
        "avg_mfe": round(avg_mfe_r, 2),
        "avg_mae": round(avg_mae_r, 2),
        "total_r": round(sum(rs), 2),
        "best_trade": round(max(pnls), 2) if pnls else 0.0,
        "worst_trade": round(min(pnls), 2) if pnls else 0.0,
        "max_drawdown": dd_abs,
        "max_drawdown_pct": dd_pct,
        "equity_trough": trough,
        "sharpe": sharpe,
        "sortino": sortino,
        "best_win_streak": best_w,
        "worst_loss_streak": best_l,
        "current_win_streak": cur_w,
        "current_loss_streak": cur_l,
        "avg_duration_sec": int(statistics.fmean(durations)) if durations else 0,
        "avg_win_r": round(statistics.fmean(win_rs), 2) if win_rs else 0.0,
        "avg_loss_r": round(statistics.fmean(loss_rs), 2) if loss_rs else 0.0,
        "equity_curve": curve,
        "daily": daily_series,
        "monthly": sorted(monthly.values(), key=lambda x: x["key"]),
        "by_hour": by_hour,
        "by_direction": by_direction,
        "by_signal": by_signal,
        "by_weekday": by_weekday,
        "by_day": by_day,
        "distribution": {"wins": len(wins), "losses": len(losses), "breakeven": total - len(wins) - len(losses)},
    }


NET_COMMISSION_PER_CONTRACT_SIDE = 0.94


def historical_series(trades: list[dict], settings: Settings) -> dict[str, Any]:
    """Serie histórica en bruto y neta con el coste de la medición sellada.

    El bruto usa el precio de señal sin comisión ni deslizamiento. El neto
    sustituye la entrada por el open de la vela siguiente, cobra 0,94 USD por
    contrato y lado y aplica un tick de deslizamiento por lado. La tercera
    serie duplica el deslizamiento. El fill registrado ya coincide con el open
    siguiente más un tick, así que la diferencia de precio de entrada es 0.
    """
    tick_size = float(settings.execution.tick_size)
    tick_value = float(settings.execution.tick_value)
    point_value = float(settings.execution.point_value)
    slip_ticks = int(settings.execution.slippage_ticks)
    slip_price = tick_size * slip_ticks
    slip_per_contract = tick_value * slip_ticks * 2.0
    series_pnls: dict[str, list[float]] = {"bruto": [], "neto": [], "neto_doble": []}
    commission_total = 0.0
    slippage_total = 0.0
    entry_total = 0.0
    for trade in trades:
        qty = float(trade.get("qty") or 0)
        gross = trade.get("gross_pnl")
        if gross is None:
            gross = float(trade.get("pnl") or 0) + float(trade.get("fees") or 0)
        gross = float(gross)
        direction = 1.0 if trade.get("direction") == "long" else -1.0
        # Precio armado: cierre de la vela del toque (meta.signal_entry). El
        # open siguiente se obtiene del fill registrado, que ya lleva su tick.
        if "signal_entry" in trade:
            signal_price = trade.get("signal_entry")
        else:
            meta = trade.get("meta") or {}
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except json.JSONDecodeError:
                    meta = {}
            signal_price = meta.get("signal_entry") if isinstance(meta, dict) else None
        entry_effect = 0.0
        if signal_price is not None and trade.get("entry_price") is not None:
            next_open = float(trade["entry_price"]) - direction * slip_price
            # Efecto en P&L de entrar al open siguiente en vez de al precio armado.
            entry_effect = -direction * (next_open - float(signal_price)) * point_value * qty
        slip = qty * slip_per_contract
        commission = qty * NET_COMMISSION_PER_CONTRACT_SIDE * 2.0
        # El bruto quita comisión y los dos ticks de deslizamiento; el efecto
        # de entrada se separa para verlo en el desglose.
        series_pnls["bruto"].append(gross + slip - entry_effect)
        series_pnls["neto"].append(gross - commission)
        series_pnls["neto_doble"].append(gross - commission - slip)
        commission_total += commission
        slippage_total += slip
        entry_total += entry_effect

    labels = {
        "bruto": "Bruto (precio de señal)",
        "neto": "Neto (next open + costes)",
        "neto_doble": "Neto 2× (next open + costes)",
    }
    series = []
    for key in ("bruto", "neto", "neto_doble"):
        pnls = series_pnls[key]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        profit_factor = (
            round(sum(wins) / abs(sum(losses)), 2) if losses and sum(losses) else None
        )
        series.append(
            {
                "key": key,
                "label": labels[key],
                "trades": len(pnls),
                "net_profit": round(sum(pnls), 2),
                "profit_factor": profit_factor,
                "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0.0,
                "wins": len(wins),
                "losses": len(losses),
            }
        )

    return {
        "commission_per_contract_side": NET_COMMISSION_PER_CONTRACT_SIDE,
        "slippage_ticks": slip_ticks,
        "series": series,
        "breakdown": {
            "bruto": round(sum(series_pnls["bruto"]), 2),
            "commission": round(-commission_total, 2),
            "slippage": round(-slippage_total, 2),
            "entry_price": round(entry_total, 2),
            "neto": round(sum(series_pnls["neto"]), 2),
            "neto_doble": round(sum(series_pnls["neto_doble"]), 2),
        },
    }
