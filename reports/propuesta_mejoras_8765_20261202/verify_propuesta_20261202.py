#!/usr/bin/env python3
"""Verificador independiente de la propuesta de mejoras del 8765.

Comprueba que las cifras del Markdown y del JSON coinciden con los artefactos
del análisis previo, con la re-ejecución del replay, con la DB paper (solo
lectura) y con el proceso vivo. No escribe archivos ni toca el 8765.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPORT = HERE / "PROPUESTA_MEJORAS_8765_20261202.md"
METRICS = HERE / "proposal_metrics_20261202.json"
REPLAY = HERE / "replay_recheck_20261202.json"
CONFIG = ROOT / "profiles/live_8765/config.json"
DB = ROOT / "profiles/live_8765/yedbot.db"
DATA = ROOT / "data/bars.csv"
COMPARISON = ROOT / "reports/cierre_mision_8765_20261202/comparison_8765_20261202.json"
BLOCKED = ROOT / "reports/analisis_bloqueos_8765_20261202/blocked_signals_20261202.json"
PLAN = ROOT / "reports/plan_mejoras_8765_20261202/plan_mejoras_8765_20261202.json"

sys.path.insert(0, str(ROOT))
from server.timeutil import et_date  # noqa: E402

CONFIG_SHA = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
DB_SHA = "4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a"
DATA_SHA = "1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a"
PID = 16016

checks: list[tuple[str, bool, str]] = []


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def chk(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))


def close(actual, expected, tol: float = 0.011) -> bool:
    return abs(float(actual) - float(expected)) <= tol


def num(name: str, actual, expected, tol: float = 0.011) -> None:
    chk(name, close(actual, expected, tol), f"{actual} != {expected}")


def es(value: float, decimals: int = 2) -> str:
    text = f"{float(value):,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def signed(value: float, decimals: int = 2) -> str:
    prefix = "+" if float(value) > 0 else ""
    return prefix + es(value, decimals)


def has(text: str, needle: str) -> None:
    chk(f"doc.contains:{needle}", needle in text, needle)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def db_stats() -> dict:
    uri = DB.as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        rows = con.execute(
            "select exit_ts,pnl,fees,exit_reason,qty from trades order by exit_ts"
        ).fetchall()
    finally:
        con.close()

    net = round(sum(float(r[1]) for r in rows), 2)
    fees = round(sum(float(r[2]) for r in rows), 2)
    gross_profit = sum(float(r[1]) for r in rows if float(r[1]) > 0)
    gross_loss = sum(float(r[1]) for r in rows if float(r[1]) < 0)
    pf = round(gross_profit / abs(gross_loss), 4) if gross_loss else None
    equity = peak = drawdown = 0.0
    for _ts, pnl, _fees, _reason, _qty in rows:
        equity += float(pnl)
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    days: dict[str, float] = defaultdict(float)
    counts: Counter[str] = Counter()
    for ts, pnl, _fees, _reason, _qty in rows:
        day = et_date(int(ts)).isoformat()
        days[day] += float(pnl)
        counts[day] += 1
    session_close = [r for r in rows if r[3] == "session_close"]
    return {
        "trades": len(rows),
        "net": net,
        "fees": fees,
        "pf": pf,
        "dd": round(drawdown, 2),
        "wins": sum(1 for r in rows if float(r[1]) > 0),
        "losses": sum(1 for r in rows if float(r[1]) < 0),
        "days_with_trades": len(days),
        "max_trades_in_a_day": max(counts.values()),
        "worst_day": round(min(days.values()), 2),
        "session_close_trades": len(session_close),
        "session_close_net": round(sum(float(r[1]) for r in session_close), 2),
        "session_close_wins": sum(1 for r in session_close if float(r[1]) > 0),
        "session_close_losses": sum(1 for r in session_close if float(r[1]) < 0),
        "session_close_worst": round(min(float(r[1]) for r in session_close), 2),
        "session_close_best": round(max(float(r[1]) for r in session_close), 2),
    }


def process_checks() -> None:
    try:
        task = subprocess.run(
            ["tasklist", "/FI", f"PID eq {PID}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        chk(
            "process.tasklist",
            task.returncode == 0 and str(PID) in task.stdout and "python" in task.stdout.lower(),
            task.stdout.strip(),
        )
    except Exception as exc:  # pragma: no cover - defensivo
        chk("process.tasklist", False, repr(exc))
    try:
        netstat = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        lines = [
            line
            for line in netstat.stdout.splitlines()
            if "127.0.0.1:8765" in line and "LISTENING" in line and str(PID) in line
        ]
        chk("process.listener", bool(lines), lines[0] if lines else netstat.stdout[:300])
    except Exception as exc:  # pragma: no cover - defensivo
        chk("process.listener", False, repr(exc))


def main() -> int:
    metrics = load(METRICS)
    replay = load(REPLAY)
    comp = load(COMPARISON)
    blocked = load(BLOCKED)
    plan = load(PLAN)
    report = REPORT.read_text(encoding="utf-8")

    # 1. Hashes de fuentes, artefactos y config viva.
    chk("config.sha", sha(CONFIG) == CONFIG_SHA)
    chk("db.sha", sha(DB) == DB_SHA)
    chk("data.sha", sha(DATA) == DATA_SHA)
    cfg = load(CONFIG)
    chk("config.fill_model", cfg["execution"]["fill_model"] == "signal_price")
    chk("config.max_contracts", cfg["risk"]["max_contracts"] == 8)
    chk("config.risk_per_trade_pct", close(cfg["risk"]["risk_per_trade_pct"], 1.0, 1e-9))
    chk("config.max_sl_ticks", cfg["risk"]["max_sl_ticks"] == 300)
    chk("config.setup_validity", cfg["strategy"]["setup_validity_minutes"] == 210)
    chk("config.retest_tolerance", cfg["strategy"]["retest_tolerance_ticks"] == 24)
    chk("config.tp_rr", close(cfg["strategy"]["tp_rr"], 2.0, 1e-9))
    chk("config.or_retracement", close(cfg["strategy"]["or_retracement_pct"], 0.382, 1e-9))
    chk("config.exclusion_empty", cfg["risk"]["entry_exclusion_start"] == "" and cfg["risk"]["entry_exclusion_end"] == "")
    chk("config.trade_window_end", cfg["risk"]["trade_window_end"] == "15:30")
    chk("config.session_close", cfg["risk"]["session_close_time"] == "15:55")
    chk("config.daily_loss_pct", close(cfg["risk"]["max_daily_loss_pct"], 3.0, 1e-9))
    chk("config.max_trades_per_day", cfg["risk"]["max_trades_per_day"] == 3)
    chk("config.cooldown", cfg["risk"]["cooldown_minutes"] == 5)
    chk("config.initial_capital", close(cfg["risk"]["initial_capital"], 25000.0, 1e-9))

    for source in metrics["sources"]:
        path = ROOT / source["path"]
        chk(f"source.exists:{source['path']}", path.exists(), str(path))
        if path.exists():
            chk(f"source.sha:{source['path']}", sha(path) == source["sha256"], sha(path))

    # 2. Re-ejecución del replay.
    lock = replay["lock"]
    num("replay.lock.net", lock["net"], 1481.62)
    num("replay.lock.dd", lock["dd"], 2054.46, 1.0)
    chk("replay.lock.trades", lock["trades"] == 72, str(lock["trades"]))
    num("replay.lock.delta_identity", lock["net"] - lock["original_net"], lock["delta_vs_original"])
    rv = replay["variants"]
    num("replay.retr30.net", rv["retr30"]["net"], 4291.10)
    num("replay.retr30.delta", rv["retr30"]["delta_vs_lock"]["net"], 2809.48)
    num("replay.retr30.delta_identity", rv["retr30"]["net"] - lock["net"], rv["retr30"]["delta_vs_lock"]["net"])
    num("replay.retr30.dd", rv["retr30"]["dd"], 1683.42)
    num("replay.retr30.p", rv["retr30"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"], 0.1396, 1e-9)
    num("replay.retr30.allin", rv["retr30"]["allin_net"], 4051.60)
    num("replay.retr30.allin_delta", rv["retr30"]["delta_vs_lock"]["allin_net"], 3096.48)
    num("replay.retr30.allin_delta_identity", rv["retr30"]["allin_net"] - lock["allin_net"], rv["retr30"]["delta_vs_lock"]["allin_net"])
    num("replay.retr30.survival", rv["retr30"]["delta_vs_lock"]["allin_survival_pct"], 110.22)
    chk("replay.retr30.trades", rv["retr30"]["trades"] == 68)
    chk("replay.retr30.windows", rv["retr30"]["positive_windows"] == 5)
    num("replay.retr30.w4", rv["retr30"]["best_window_share_of_net_pct"], 83.56)
    num("replay.retr30.top3", rv["retr30"]["top3_share_pct"], 33.65)
    num("replay.excl.net", rv["excl_1130"]["net"], 2862.74)
    num("replay.excl.delta", rv["excl_1130"]["delta_vs_lock"]["net"], 1381.12)
    num("replay.excl.delta_identity", rv["excl_1130"]["net"] - lock["net"], rv["excl_1130"]["delta_vs_lock"]["net"])
    num("replay.excl.dd", rv["excl_1130"]["dd"], 811.48)
    num("replay.excl.p", rv["excl_1130"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"], 0.4268, 1e-9)
    chk("replay.excl.trades", rv["excl_1130"]["trades"] == 44)
    num("replay.excl.allin", rv["excl_1130"]["allin_net"], 2229.74)
    num("replay.excl.allin_delta", rv["excl_1130"]["delta_vs_lock"]["allin_net"], 1274.62)
    num("replay.excl.survival", rv["excl_1130"]["delta_vs_lock"]["allin_survival_pct"], 92.29)
    num("replay.tp30.net", rv["tp30"]["net"], 3518.16)
    num("replay.tp30.delta", rv["tp30"]["delta_vs_lock"]["net"], 2036.54)
    num("replay.tp30.delta_identity", rv["tp30"]["net"] - lock["net"], rv["tp30"]["delta_vs_lock"]["net"])
    num("replay.tp30.p", rv["tp30"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"], 0.0998, 1e-9)
    num("replay.mc5.net", rv["mc5"]["net"], 1500.24)
    num("replay.mc5.delta", rv["mc5"]["delta_vs_lock"]["net"], 18.62)
    num("replay.mc5.p", rv["mc5"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"], 0.8804, 1e-9)

    # 3. Comparación manual-original.
    ar = comp["all_records"]
    ex = comp["executable"]
    num("comp.manual.all", ar["manual"]["net"], 1481.62)
    num("comp.original.all", ar["original"]["net"], 661.44)
    num("comp.delta.all", ar["delta"]["delta_usd"], 820.18)
    num("comp.delta.all.identity", ar["manual"]["net"] - ar["original"]["net"], ar["delta"]["delta_usd"])
    num("comp.p.all", ar["delta"]["p_two_sided"], 0.7262, 1e-9)
    num("comp.ci.all.low", ar["delta"]["ci95_usd"][0], -3660.63)
    num("comp.ci.all.high", ar["delta"]["ci95_usd"][1], 5409.84)
    chk("comp.n80", ar["delta"]["n80_sessions"] == 23312, str(ar["delta"]["n80_sessions"]))
    num("comp.power", ar["delta"]["power_at_current_n"], 0.0539, 1e-9)
    num("comp.manual.pf", ar["manual"]["pf"], 1.1691, 0.0001)
    num("comp.original.pf", ar["original"]["pf"], 1.1328, 0.0001)
    num("comp.manual.dd", ar["manual"]["dd"], 2054.46)
    num("comp.original.dd", ar["original"]["dd"], 1967.82)
    num("comp.manual.exec", ex["manual"]["net"], -806.24)
    num("comp.original.exec", ex["original"]["net"], 670.14)
    num("comp.delta.exec", ex["delta"]["delta_usd"], -1476.38)
    num("comp.delta.exec.identity", ex["manual"]["net"] - ex["original"]["net"], ex["delta"]["delta_usd"])
    num("comp.p.exec", ex["delta"]["p_two_sided"], 0.4974, 1e-9)
    num("comp.ci.exec.low", ex["delta"]["ci95_usd"][0], -5693.71)
    num("comp.ci.exec.high", ex["delta"]["ci95_usd"][1], 2798.35)
    chk("comp.manual.fills", ex["manual"]["fills"] == 63)
    chk("comp.manual.nofills", ex["manual"]["no_fills"] == 9)
    chk("comp.original.fills", ex["original"]["fills"] == 37)
    chk("comp.original.nofills", ex["original"]["no_fills"] == 1)
    num("comp.manual.fillrate", ex["manual"]["fill_rate"], 0.875, 1e-9)
    num("comp.original.fillrate", ex["original"]["fill_rate"], 0.9736842105263158, 1e-9)
    num("comp.fill_effect", comp["fill_effect"]["effect_usd"], 3069.04)

    # 4. Bloqueos y guardas.
    bg = blocked["by_primary"]
    for gate in ("max_trades_per_day", "daily_loss", "cooldown"):
        chk(f"blocked.{gate}.signals", bg[gate]["signals"] == 0, str(bg[gate]["signals"]))
        num(f"blocked.{gate}.signal_price", bg[gate]["net_signal_price"], 0.0, 1e-9)
        num(f"blocked.{gate}.next_open", bg[gate]["net_next_open"], 0.0, 1e-9)
    chk("blocked.window.signals", bg["session_window"]["signals"] == 2)
    num("blocked.window.signal_price", bg["session_window"]["net_signal_price"], -84.44)
    num("blocked.window.next_open", bg["session_window"]["net_next_open"], -82.44)
    chk("blocked.after.signals", bg["after_session_close"]["signals"] == 1)
    num("blocked.after.signal_price", bg["after_session_close"]["net_signal_price"], 33.80)
    num("blocked.after.next_open", bg["after_session_close"]["net_next_open"], 46.30)
    chk("blocked.total.scope", blocked["scope"]["baseline_trades"] == 72 and blocked["scope"]["max_trades_in_a_day"] == 1)
    chk("blocked.rows.count", len(blocked["rows"]) == 3)
    chk("blocked.rows.unique_ids", len({r["signal_id"] for r in blocked["rows"]}) == len(blocked["rows"]))
    sum_signal = round(sum(float(r["cf_signal_price"]["pnl"]) for r in blocked["rows"]), 2)
    sum_next = round(sum(float(r["cf_next_open"]["pnl"]) for r in blocked["rows"]), 2)
    num("blocked.total.signal_price", sum_signal, -50.64)
    num("blocked.total.next_open", sum_next, -36.14)
    for row in blocked["rows"]:
        chk(f"blocked.row.{row['signal_id']}.time", row["signal_et"] in report)
        chk(f"blocked.row.{row['signal_id']}.signal", es(row["cf_signal_price"]["pnl"]) in report)
        chk(f"blocked.row.{row['signal_id']}.next", signed(row["cf_next_open"]["pnl"]) in report)

    # 5. DB paper (ro) y cierre de sesión.
    db = db_stats()
    chk("db.trades", db["trades"] == 72, str(db["trades"]))
    chk("db.wins_losses_sum", db["wins"] + db["losses"] == db["trades"])
    num("db.net", db["net"], 4883.88)
    num("db.fees", db["fees"], 295.12)
    num("db.pf", db["pf"], 1.5499, 0.0001)
    num("db.dd", db["dd"], 1330.82)
    chk("db.days", db["days_with_trades"] == 72, str(db["days_with_trades"]))
    chk("db.max_day", db["max_trades_in_a_day"] == 1, str(db["max_trades_in_a_day"]))
    chk("db.max_trades_le_config", db["max_trades_in_a_day"] <= cfg["risk"]["max_trades_per_day"])
    num("db.worst_day", db["worst_day"], -304.44)
    chk("db.session_close.count", db["session_close_trades"] == 10)
    num("db.session_close.net", db["session_close_net"], 1452.18)
    chk("db.session_close.wins", db["session_close_wins"] == 8)
    chk("db.session_close.losses", db["session_close_losses"] == 2)
    chk("db.session_close.wins_losses_sum", db["session_close_wins"] + db["session_close_losses"] == db["session_close_trades"])
    num("db.session_close.worst", db["session_close_worst"], -80.74)
    num("db.session_close.best", db["session_close_best"], 355.52)
    num("metrics.db.net", metrics["live_reporting"]["db_paper"]["net"], db["net"])
    num("metrics.db.pf", metrics["live_reporting"]["db_paper"]["pf"], db["pf"], 0.0001)
    num("metrics.db.dd", metrics["live_reporting"]["db_paper"]["dd"], db["dd"])
    num("metrics.sc.net", metrics["guardrails"]["session_close"]["db_paper"]["net"], db["session_close_net"])
    chk("metrics.sc.count", metrics["guardrails"]["session_close"]["db_paper"]["trades"] == db["session_close_trades"])

    # 6. Propuestas y descartes.
    props = {p["id"]: p for p in metrics["proposals"]}
    chk("proposals.count", len(props) == 3)
    chk("proposals.rank", [p["rank"] for p in metrics["proposals"]] == [1, 2, 3])
    chk("proposals.retr30.current_matches_config", close(props["retr30"]["current"], cfg["strategy"]["or_retracement_pct"], 1e-9))
    num("proposals.retr30.net", props["retr30"]["all_records"]["net"], 4291.10)
    num("proposals.retr30.delta", props["retr30"]["all_records"]["delta"], 2809.48)
    num("proposals.retr30.dd", props["retr30"]["all_records"]["dd"], 1683.42)
    num("proposals.retr30.p", props["retr30"]["all_records"]["p"], 0.1396, 1e-9)
    num("proposals.retr30.allin", props["retr30"]["all_records"]["allin_net"], 4051.60)
    num("proposals.retr30.exec.delta", props["retr30"]["executable"]["delta"], 4007.20)
    num("proposals.retr30.exec.net", props["retr30"]["executable"]["net"], 3200.96)
    num("proposals.retr30.exec.p", props["retr30"]["executable"]["p"], 0.0402, 1e-9)
    num("proposals.retr30.family_p", props["retr30"]["executable"]["family_p"], 0.6428, 1e-9)
    num("proposals.retr30.two_x", props["retr30"]["two_x"]["net"], 3951.70)
    chk("proposals.fixed.current_cap_matches_config", props["fixed_sizing_250_cap2"]["current"]["risk.max_contracts"] == cfg["risk"]["max_contracts"])
    num("proposals.fixed.net", props["fixed_sizing_250_cap2"]["all_records"]["net"], 1915.32)
    num("proposals.fixed.delta", props["fixed_sizing_250_cap2"]["all_records"]["delta"], 433.70)
    num("proposals.fixed.dd", props["fixed_sizing_250_cap2"]["all_records"]["dd"], 1415.76)
    num("proposals.fixed.p", props["fixed_sizing_250_cap2"]["all_records"]["p"], 0.4846, 1e-9)
    num("proposals.fixed.exec.delta", props["fixed_sizing_250_cap2"]["executable"]["delta"], 1006.88)
    num("proposals.fixed.exec.net", props["fixed_sizing_250_cap2"]["executable"]["net"], 200.64)
    num("proposals.fixed.exec.dd", props["fixed_sizing_250_cap2"]["executable"]["dd"], 1580.16)
    num("proposals.fixed.two_x", props["fixed_sizing_250_cap2"]["two_x"]["net"], 1619.64)

    chk("proposals.excl.current_matches_config", props["excl_1130"]["current"]["risk.entry_exclusion_start"] == cfg["risk"]["entry_exclusion_start"] and props["excl_1130"]["current"]["risk.entry_exclusion_end"] == cfg["risk"]["entry_exclusion_end"])
    chk("proposals.excl.exec_unmeasured", next(r for r in comp["improvements_ranking"]["rows"] if r["id"] == "excl_1130")["executable"] is None)
    num("proposals.excl.net", props["excl_1130"]["all_records"]["net"], 2862.74)
    num("proposals.excl.delta", props["excl_1130"]["all_records"]["delta"], 1381.12)
    num("proposals.excl.dd", props["excl_1130"]["all_records"]["dd"], 811.48)
    num("proposals.excl.p", props["excl_1130"]["all_records"]["p"], 0.4268, 1e-9)

    discarded = {d["id"]: d for d in metrics["discarded"]}
    num("discard.tp30.all", discarded["tp30"]["all_net"], 3518.16)
    num("discard.tp30.delta", discarded["tp30"]["all_delta"], 2036.54)
    num("discard.tp30.exec", discarded["tp30"]["executable_delta"], 645.62)
    num("discard.tp30.oos", discarded["tp30"]["executable_oos"], -1130.34)
    num("discard.mc5.delta", discarded["mc5"]["all_delta"], 18.62)
    num("discard.msl200.delta", discarded["msl200"]["delta"], -1468.36)
    num("discard.validity90.delta", discarded["validity90"]["delta"], -2289.26)
    num("discard.risk080.delta", discarded["risk080"]["delta"], -303.44)
    num("discard.retest12.delta", discarded["retest12"]["delta"], -158.88)
    num("discard.limit60.delta", discarded["limit60"]["delta"], -257.64)
    num("discard.limit60_chase.delta", discarded["limit60_chase"]["delta"], -167.82)

    # 7. Coherencia con el plan de sizing y la tabla de ranking.
    fixed_plan = plan["scenarios"]["next_open_fixed"]
    num("plan.fixed.net", fixed_plan["net"], 1915.32)
    num("plan.fixed.delta", fixed_plan["delta_vs_next"]["net"], 433.70)
    num("plan.fixed.dd", fixed_plan["dd"], 1415.76)
    rows = {r["id"]: r for r in comp["improvements_ranking"]["rows"]}
    num("rank.retr30.all", rows["retr30"]["all_records"]["delta_vs_manual"], 2809.48)
    num("rank.retr30.exec", rows["retr30"]["executable"]["delta_vs_manual_exec"], 4007.20)
    num("rank.retr30.family_p", rows["retr30"]["family_p"], 0.6428, 1e-9)
    num("rank.excl.all", rows["excl_1130"]["all_records"]["delta_vs_manual"], 1381.12)
    num("rank.fixed.exec", rows["fixed_sizing_250_cap2"]["executable"]["delta_vs_manual_exec"], 1006.88)
    num("rank.fixed.exec.dd", rows["fixed_sizing_250_cap2"]["executable"]["dd"], 1580.16)
    num("rank.tp30.exec", rows["tp30"]["executable"]["delta_vs_manual_exec"], 645.62)
    num("rank.tp30.oos", rows["tp30"]["executable"]["oos"], -1130.34)

    # 8. Markdown: secciones y cifras obligatorias.
    for heading in [
        "## 0. Veredicto",
        "## 1. Base de medición y configuración viva",
        "## 2. Comparación manual vs original",
        "## 3. Evidencia de guardas y bloqueos",
        "## 4. Propuestas priorizadas",
        "## 5. Propuestas no medidas",
        "## 6. Descartes con números",
        "## 7. Riesgos y límites",
        "## 8. No mutación",
        "## 9. Artefactos y reproducción",
        "## 10. Cierre",
    ]:
        chk(f"doc.heading:{heading}", heading in report)

    for phrase in [
        "no ha demostrado ser más rentable",
        "No se aplica nada en vivo",
        "no medido",
        "no medida",
        "72 sesiones con trades",
        "1 trade/día",
        "8 ganadores, 2 perdedores",
    ]:
        has(report, phrase)

    doc_numbers = [
        "1.481,62", "661,44", "+820,18", "0,7262", "23.312", "5,39 %",
        "-806,24", "+670,14", "-1.476,38", "0,4974", "3.069,04", "87,50 %", "97,37 %",
        "4.883,88", "1,5499", "1.330,82",
        "-304,44", "-750", "-50,64", "-36,14", "15:51", "15:54", "15:57",
        "10 trades", "+1.452,18", "-80,74", "+355,52", "+1.080,66",
        "0,382", "0,30", "4.291,10", "+2.809,48", "1.683,42", "-371,04", "0,1396",
        "[-962,15; 6.526,19]", "4.051,60", "+3.096,48", "110,22", "83,56", "33,65",
        "3.200,96", "+4.007,20", "0,0402", "0,6428", "2.065,88", "667",
        "1.915,32", "+433,70", "1.415,76", "-638,70", "0,4846",
        "[-631,25; 1.229,72]", "68,63", "150,18", "200,64", "+1.006,88", "1.580,16",
        "1,8095", "1.619,64", "1.469,52",
        "2.862,74", "+1.381,12", "1,74", "811,48", "-1.242,98", "44 trades", "0,4268",
        "[-2.126,31; 4.762,04]", "2.229,74", "+1.274,62", "92,29", "63,29", "47,68", "1.003,02",
        "3.518,16", "+2.036,54", "+645,62", "-1.130,34", "63,75",
        "1.500,24", "+18,62", "0,8804", "1.993,78",
        "-1.468,36", "+115,44", "-2.289,26", "-303,44", "-488,78", "-158,88", "-176,92",
        "1.223,98", "-257,64", "1.991,50", "1.313,80", "-167,82", "2.305,62", "-824,00",
        CONFIG_SHA, DB_SHA, DATA_SHA, "16016", "127.0.0.1:8765",
    ]
    for value in doc_numbers:
        has(report, value)

    # 9. Proceso vivo.
    process_checks()

    failed = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        if not ok:
            print(f"FAIL {name} {detail}")
    print(f"checks_total={len(checks)} passed={len(checks) - len(failed)} failed={len(failed)}")
    if failed:
        print("FAIL " + ", ".join(name for name, _ok, _detail in failed))
        return 1
    print("OK propuesta verificada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
