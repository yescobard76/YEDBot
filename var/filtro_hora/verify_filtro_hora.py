"""Verificador independiente del filtro de hora con split temporal.

No importa el medidor. Reconstruye cada operación TP3 desde las barras y los
niveles del CSV, aplica el split y las dos variantes, y comprueba el JSON, la
selección, la puerta de la prueba ciega y la tabla final.
"""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PRE = OUT / "PREREGISTRO_FILTRO_HORA_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_FILTRO_HORA_20261213.md.sha256"
SOURCE = ROOT / "var/tp2_vs_tp3/trades_por_brazo.csv"
BARS = ROOT / "var/tp2_vs_tp3/bars_usadas.csv"
SCAN = ROOT / "var/tp2_vs_tp3/scan_tp3_trades.csv"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
RESULTS = OUT / "resultados.json"
TRADES_OUT = OUT / "trades_filtro.csv"

EXPECTED_PRE = "6e34ae9523bfe6b84578e9674538463eccfce4c7bda871f3af4407f76ace0dd4"
EXPECTED_SOURCE = "5edd272ad7f33bcb9f2cdbaf59714d626a5a43c2f9562362c343263c56b388d6"
EXPECTED_BARS = "4f38f52778999642f7ff1766be716da6674a2155f7f97fb1b5632406fc2db192"
EXPECTED_SCAN = "9a6fad3ff20a4517df5fe126881fe4274c630bb30fa5cfc29ff2b1c750dda6ce"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"

ET = ZoneInfo("America/New_York")
ADJ_START = date(2023, 1, 10)
ADJ_END = date(2024, 12, 31)
BLIND_START = date(2025, 1, 10)
BLIND_END = date(2026, 6, 30)
BLIND_DAYS = (BLIND_END - BLIND_START).days
BLIND_YEARS = BLIND_DAYS / 365.25
MIN_BLIND_OPS = 40 * BLIND_YEARS
EXPECTED_ADJ = 213
EXPECTED_BLIND = 83
EXPECTED_GAP = 2
EXPECTED_TOTAL = 296
EXPECTED_FULL = 298
EXPECTED_FULL_NET = 6566.52
EXPECTED_FULL_PF = 1.0865
COMMISSION = 0.94
POINT = 2.0
TICK_VALUE = 0.50
ARMS = {"baseline": None, "a": {13, 14}, "b": {13, 14, 15}}
ARM_ORDER = ("baseline", "a", "b")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> None:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise AssertionError(f"sidecar apunta a {rel}")
    actual = sha256(PRE)
    if actual != digest or actual != EXPECTED_PRE:
        raise AssertionError(f"pre-registro alterado: {actual}")


def check_inputs() -> None:
    pairs = (
        ("source", SOURCE, EXPECTED_SOURCE),
        ("bars", BARS, EXPECTED_BARS),
        ("scan", SCAN, EXPECTED_SCAN),
        ("data", DATA, EXPECTED_DATA),
        ("config", LIVE, EXPECTED_CONFIG),
    )
    for name, path, expected in pairs:
        actual = sha256(path)
        if actual != expected:
            raise AssertionError(f"{name} {actual} != {expected}")


def load_bars() -> tuple[dict[int, dict[str, float]], dict[str, int]]:
    bars: dict[int, dict[str, float]] = {}
    last_by_day: dict[str, int] = {}
    with BARS.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            ts = int(float(row["ts"]))
            bars[ts] = {
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
            }
            day = datetime.fromtimestamp(ts, ET).date().isoformat()
            last_by_day[day] = max(last_by_day.get(day, 0), ts)
    if not bars:
        raise AssertionError("CSV de barras vacío")
    return bars, last_by_day


def load_source() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with SOURCE.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if raw["arm"] != "tp3":
                continue
            rows.append(
                {
                    "signal_id": str(raw["signal_id"]),
                    "session": str(raw["session"]),
                    "session_date": date.fromisoformat(raw["session"]),
                    "entry_ts": int(float(raw["entry_ts"])),
                    "exit_ts": int(float(raw["exit_ts"])),
                    "duration_sec": int(float(raw["duration_sec"])),
                    "direction": str(raw["direction"]),
                    "qty": int(float(raw["qty"])),
                    "stop": float(raw["stop"]),
                    "target": float(raw["target"]),
                    "risk_amount": float(raw["risk_amount"]),
                    "exit_reason": str(raw["exit_reason"]),
                    "gap_stop": str(raw["gap_stop"]).lower() == "true",
                    "gap_target": str(raw["gap_target"]).lower() == "true",
                    "gross": float(raw["gross"]),
                    "fees": float(raw["fees"]),
                    "slip_1x": float(raw["slip_1x"]),
                    "slip_2x": float(raw["slip_2x"]),
                    "pnl_1x": float(raw["pnl_1x"]),
                    "pnl_2x": float(raw["pnl_2x"]),
                    "r_1x": float(raw["r_1x"]),
                }
            )
    if len(rows) != EXPECTED_FULL:
        raise AssertionError(f"TP3 tiene {len(rows)} operaciones")
    return rows


def reconstruct(rows: list[dict[str, Any]], bars: dict[int, dict[str, float]], last_by_day: dict[str, int]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        entry_bar = bars.get(row["entry_ts"])
        if entry_bar is None:
            raise AssertionError(f"{row['signal_id']}: sin vela de entrada")
        sign = 1 if row["direction"] == "long" else -1
        raw_entry = entry_bar["open"]
        reason = row["exit_reason"]
        exit_bar_ts = row["exit_ts"] if reason != "session_close" else row["exit_ts"] - 60
        exit_bar = bars.get(exit_bar_ts)
        if exit_bar is None and reason == "session_close":
            day = datetime.fromtimestamp(row["entry_ts"], ET).date().isoformat()
            exit_bar = bars.get(last_by_day.get(day, 0))
        if exit_bar is None:
            raise AssertionError(f"{row['signal_id']}: sin vela de salida")
        if reason == "stop_loss":
            raw_exit = exit_bar["open"] if row["gap_stop"] else row["stop"]
        elif reason == "take_profit":
            raw_exit = exit_bar["open"] if row["gap_target"] else row["target"]
        elif reason == "session_close":
            raw_exit = exit_bar["close"]
        else:
            raise AssertionError(f"{row['signal_id']}: salida {reason}")
        qty = row["qty"]
        gross = round((raw_exit - raw_entry) * POINT * qty * sign, 2)
        fees = round(COMMISSION * 2 * qty, 2)
        slip_1x = round(TICK_VALUE * 2 * qty, 2)
        slip_2x = round(2 * TICK_VALUE * 2 * qty, 2)
        pnl_1x = round(gross - fees - slip_1x, 2)
        pnl_2x = round(gross - fees - slip_2x, 2)
        risk = row["risk_amount"]
        r_1x = round(pnl_1x / risk, 6) if risk else 0.0
        for key, expected in (
            ("gross", gross), ("fees", fees), ("slip_1x", slip_1x), ("slip_2x", slip_2x),
            ("pnl_1x", pnl_1x), ("pnl_2x", pnl_2x),
        ):
            if abs(row[key] - expected) > 0.02:
                raise AssertionError(f"{row['signal_id']}: {key} {row[key]} != {expected}")
        if abs(row["r_1x"] - r_1x) > 1e-6:
            raise AssertionError(f"{row['signal_id']}: r_1x {row['r_1x']} != {r_1x}")
        out.append(
            {
                **row,
                "signal_hour": datetime.fromtimestamp(row["entry_ts"] - 60, ET).hour,
                "gross": gross,
                "fees": fees,
                "slip_1x": slip_1x,
                "slip_2x": slip_2x,
                "pnl_1x": pnl_1x,
                "pnl_2x": pnl_2x,
                "r_1x": r_1x,
            }
        )
    return out


def split(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    adjustment = [row for row in rows if ADJ_START <= row["session_date"] <= ADJ_END]
    blind = [row for row in rows if BLIND_START <= row["session_date"] <= BLIND_END]
    gap = [
        row for row in rows
        if not (ADJ_START <= row["session_date"] <= ADJ_END)
        and not (BLIND_START <= row["session_date"] <= BLIND_END)
    ]
    total = adjustment + blind
    if len(adjustment) != EXPECTED_ADJ or len(blind) != EXPECTED_BLIND:
        raise AssertionError(f"split {len(adjustment)}/{len(blind)}")
    if len(gap) != EXPECTED_GAP or len(total) != EXPECTED_TOTAL:
        raise AssertionError(f"gap/total {len(gap)}/{len(total)}")
    return {"adjustment": adjustment, "blind": blind, "gap": gap, "total": total}


def arm_rows(rows: list[dict[str, Any]], arm: str) -> list[dict[str, Any]]:
    hours = ARMS[arm]
    if hours is None:
        return list(rows)
    return [row for row in rows if row["signal_hour"] in hours]


def pf_value(pnls: list[float]) -> tuple[float | None, float, float]:
    gp = round(sum(value for value in pnls if value > 0), 2)
    gl = round(-sum(value for value in pnls if value < 0), 2)
    return (round(gp / gl, 4) if gl else None), gp, gl


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "ops": 0, "wins": 0, "losses": 0,
            "gross_pf": None, "pf_1x": None, "pf_2x": None,
            "net_1x": 0.0, "net_2x": 0.0,
            "gross_profit_1x": 0.0, "gross_loss_1x": 0.0,
            "gross_profit_2x": 0.0, "gross_loss_2x": 0.0,
            "gross_profit_gross": 0.0, "gross_loss_gross": 0.0,
            "dd_r": 0.0, "avg_r": None,
        }
    pnls_1x = [row["pnl_1x"] for row in rows]
    pnls_2x = [row["pnl_2x"] for row in rows]
    grosses = [row["gross"] for row in rows]
    gp_gross = round(sum(value for value in grosses if value > 0), 2)
    gl_gross = round(-sum(value for value in grosses if value < 0), 2)
    pf_1x, gp_1x, gl_1x = pf_value(pnls_1x)
    pf_2x, gp_2x, gl_2x = pf_value(pnls_2x)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda item: (item["exit_ts"], item["entry_ts"], item["signal_id"])):
        cum += row["r_1x"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(rows),
        "wins": sum(1 for value in pnls_1x if value > 0),
        "losses": sum(1 for value in pnls_1x if value < 0),
        "gross_pf": round(gp_gross / gl_gross, 4) if gl_gross else None,
        "pf_1x": pf_1x,
        "pf_2x": pf_2x,
        "net_1x": round(sum(pnls_1x), 2),
        "net_2x": round(sum(pnls_2x), 2),
        "gross_profit_1x": gp_1x,
        "gross_loss_1x": gl_1x,
        "gross_profit_2x": gp_2x,
        "gross_loss_2x": gl_2x,
        "gross_profit_gross": gp_gross,
        "gross_loss_gross": gl_gross,
        "dd_r": round(dd, 4),
        "avg_r": round(sum(row["r_1x"] for row in rows) / len(rows), 4),
    }


def pf_key(item: dict[str, Any]) -> float:
    if item["ops"] == 0:
        return -1e9
    if item["pf_1x"] is not None:
        return float(item["pf_1x"])
    if item["gross_loss_1x"] == 0 and item["gross_profit_1x"] > 0:
        return 1e9
    return -1e9


def hhmm(minutes: float) -> str:
    total = int(round(minutes))
    return f"{total // 60:02d}:{total % 60:02d}"


def exit_minutes(row: dict[str, Any]) -> float:
    value = datetime.fromtimestamp(int(row["exit_ts"]), ET)
    return value.hour * 60 + value.minute + value.second / 60


def number(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "n/d"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def pf_display(value: float | None, ops: int, gross_profit: float, gross_loss: float) -> str:
    if ops == 0:
        return "n/d"
    if value is not None:
        return number(value, 4)
    if gross_loss == 0 and gross_profit > 0:
        return "∞"
    return "n/d"


def compare(name: str, got: Any, expected: Any, tol: float = 1e-6) -> None:
    if isinstance(expected, float) or isinstance(got, float):
        if expected is None or got is None:
            raise AssertionError(f"{name}: {got} != {expected}")
        if abs(float(got) - float(expected)) > tol:
            raise AssertionError(f"{name}: {got} != {expected}")
        return
    if got != expected:
        raise AssertionError(f"{name}: {got} != {expected}")


def main() -> int:
    try:
        check_prereg()
        print("[OK] pre-registro sellado")
        check_inputs()
        print("[OK] hashes de entrada")
        bars, last_by_day = load_bars()
        source = load_source()
        rows = reconstruct(source, bars, last_by_day)
        print(f"[OK] {len(rows)} operaciones reconstruidas desde barras")
        parts = split(rows)
        print(f"[OK] split {len(parts['adjustment'])}/{len(parts['blind'])}/{len(parts['gap'])}")
        arms = {
            arm: {
                "adjustment": metrics(arm_rows(parts["adjustment"], arm)),
                "blind": metrics(arm_rows(parts["blind"], arm)),
                "total": metrics(arm_rows(parts["total"], arm)),
            }
            for arm in ARM_ORDER
        }
        payload = json.loads(RESULTS.read_text(encoding="utf-8"))
        for arm in ARM_ORDER:
            for half in ("adjustment", "blind", "total"):
                got = arms[arm][half]
                expected = payload["arms"][arm][half]
                for key in ("ops", "wins", "losses"):
                    compare(f"{arm}/{half}/{key}", got[key], expected[key])
                for key in ("gross_pf", "pf_1x", "pf_2x"):
                    if got[key] is None or expected[key] is None:
                        if got[key] is not None or expected[key] is not None:
                            raise AssertionError(f"{arm}/{half}/{key}: {got[key]} != {expected[key]}")
                    else:
                        compare(f"{arm}/{half}/{key}", got[key], expected[key], 1e-6)
                for key in ("net_1x", "net_2x"):
                    compare(f"{arm}/{half}/{key}", got[key], expected[key], 0.011)
                compare(f"{arm}/{half}/dd_r", got["dd_r"], expected["dd_r"], 1e-4)
                compare(f"{arm}/{half}/avg_r", got["avg_r"], expected["avg_r"], 1e-6)
        print("[OK] métricas de los tres brazos en las dos mitades y el total")

        adj = {arm: arms[arm]["adjustment"] for arm in ARM_ORDER}
        chosen = "a" if (pf_key(adj["a"]), adj["a"]["net_1x"]) >= (pf_key(adj["b"]), adj["b"]["net_1x"]) else "b"
        if pf_key(adj[chosen]) <= pf_key(adj["baseline"]):
            chosen = "baseline"
        compare("selección", chosen, payload["selection"]["chosen"])
        print(f"[OK] selección en ajuste: {chosen}")

        baseline = arms["baseline"]["blind"]
        if chosen == "baseline":
            gate = {
                "selected": "baseline", "ops": baseline["ops"],
                "ops_per_year": round(baseline["ops"] / BLIND_YEARS, 2),
                "min_ops": round(MIN_BLIND_OPS, 2),
                "pf_ok": False, "sample_ok": False, "confirmed": False,
                "verdict": "sin filtro seleccionado en el ajuste; baseline conservado",
            }
        else:
            selected = arms[chosen]["blind"]
            sample_ok = selected["ops"] >= MIN_BLIND_OPS
            pf_ok = pf_key(selected) > pf_key(baseline)
            confirmed = sample_ok and pf_ok
            if not sample_ok:
                verdict = "falta de muestra; no aprobado"
            elif not pf_ok:
                verdict = "filtro no confirmado; ruido del ajuste"
            else:
                verdict = "filtro confirmado en la prueba ciega"
            gate = {
                "selected": chosen, "ops": selected["ops"],
                "ops_per_year": round(selected["ops"] / BLIND_YEARS, 2),
                "min_ops": round(MIN_BLIND_OPS, 2),
                "pf_ok": pf_ok, "sample_ok": sample_ok, "confirmed": confirmed,
                "verdict": verdict,
            }
        for key in ("selected", "ops", "ops_per_year", "min_ops", "pf_ok", "sample_ok", "confirmed", "verdict"):
            compare(f"puerta/{key}", gate[key], payload["blind_gate"][key])
        surviving = chosen if gate["confirmed"] else "baseline"
        compare("brazo que sobrevive", surviving, payload["surviving_arm"])
        print(f"[OK] puerta: {gate['verdict']}; sobrevive {surviving}")

        def make_row(block: str, hour: str, group: list[dict[str, Any]]) -> dict[str, Any]:
            pnls = [row["pnl_1x"] for row in group]
            pf, gp, gl = pf_value(pnls)
            return {
                "block": block, "hour": hour, "ops": len(group),
                "exit": hhmm(statistics.fmean(exit_minutes(row) for row in group)),
                "duration": statistics.fmean(row["duration_sec"] / 60 for row in group),
                "gross": statistics.fmean(row["gross"] for row in group),
                "slip": statistics.fmean(row["slip_1x"] for row in group),
                "fees": statistics.fmean(row["fees"] for row in group),
                "net": statistics.fmean(pnls),
                "total": sum(pnls),
                "pf": pf, "gp": gp, "gl": gl,
                "pf_text": "n/d" if len(group) < 10 else pf_display(pf, len(group), gp, gl),
            }

        final_rows: list[dict[str, Any]] = []
        for label, positive in (("Ganadoras", True), ("Perdedoras", False)):
            subset = [row for row in arm_rows(parts["total"], surviving) if (row["pnl_1x"] > 0) == positive]
            if not subset:
                continue
            for hour in sorted({row["signal_hour"] for row in subset}):
                group = [row for row in subset if row["signal_hour"] == hour]
                final_rows.append(make_row(label, f"{hour:02d}:00", group))
            final_rows.append(make_row(f"{label} — total", "—", subset))
        expected_final = payload["final_table"]
        compare("tabla final/filas", len(final_rows), len(expected_final))
        for index, (got, expected) in enumerate(zip(final_rows, expected_final)):
            compare(f"tabla/{index}/block", got["block"], expected["block"])
            compare(f"tabla/{index}/hour", got["hour"], expected["hour"])
            compare(f"tabla/{index}/ops", got["ops"], expected["ops"])
            compare(f"tabla/{index}/total", got["total"], expected["total"], 0.011)
            compare(f"tabla/{index}/net", got["net"], expected["net"], 0.011)
            compare(f"tabla/{index}/gross", got["gross"], expected["gross"], 0.011)
            compare(f"tabla/{index}/slip", got["slip"], expected["slip"], 0.011)
            compare(f"tabla/{index}/fees", got["fees"], expected["fees"], 0.011)
            compare(f"tabla/{index}/exit", got["exit"], expected["exit"])
            compare(f"tabla/{index}/duration", got["duration"], expected["duration"], 1e-6)
            if got["pf"] is None or expected["pf"] is None:
                if got["pf"] is not None or expected["pf"] is not None:
                    raise AssertionError(f"tabla/{index}/pf: {got['pf']} != {expected['pf']}")
            else:
                compare(f"tabla/{index}/pf", got["pf"], expected["pf"], 1e-6)
            compare(f"tabla/{index}/pf_text", got["pf_text"], expected["pf_text"])
        print("[OK] tabla final reconstruida")

        global_rows: list[dict[str, Any]] = []
        surviving_rows = arm_rows(parts["total"], surviving)
        for hour in sorted({row["signal_hour"] for row in surviving_rows}):
            group = [row for row in surviving_rows if row["signal_hour"] == hour]
            pnls = [row["pnl_1x"] for row in group]
            pf, gp, gl = pf_value(pnls)
            global_rows.append(
                {
                    "hour": f"{hour:02d}:00", "ops": len(group), "net": round(sum(pnls), 2), "pf": pf,
                    "pf_text": "n/d" if len(group) < 10 else pf_display(pf, len(group), gp, gl),
                }
            )
        expected_global = payload["global_hourly"]
        compare("global/filas", len(global_rows), len(expected_global))
        for index, (got, expected) in enumerate(zip(global_rows, expected_global)):
            compare(f"global/{index}/hour", got["hour"], expected["hour"])
            compare(f"global/{index}/ops", got["ops"], expected["ops"])
            compare(f"global/{index}/net", got["net"], expected["net"], 0.011)
            if got["pf"] is None or expected["pf"] is None:
                if got["pf"] is not None or expected["pf"] is not None:
                    raise AssertionError(f"global/{index}/pf: {got['pf']} != {expected['pf']}")
            else:
                compare(f"global/{index}/pf", got["pf"], expected["pf"], 1e-6)
            compare(f"global/{index}/pf_text", got["pf_text"], expected["pf_text"])
        print("[OK] PF global por hora")

        with TRADES_OUT.open(newline="", encoding="utf-8") as handle:
            out_rows = list(csv.DictReader(handle))
        compare("trades_filtro/filas", len(out_rows), EXPECTED_FULL)
        compare("trades_filtro/ajuste", sum(1 for row in out_rows if row["half"] == "adjustment"), EXPECTED_ADJ)
        compare("trades_filtro/ciega", sum(1 for row in out_rows if row["half"] == "blind"), EXPECTED_BLIND)
        compare("trades_filtro/hueco", sum(1 for row in out_rows if row["half"] == "gap"), EXPECTED_GAP)
        print("[OK] CSV de operaciones y flags")

        full = metrics(parts["total"] + parts["gap"])
        compare("referencia/full ops", full["ops"], EXPECTED_FULL)
        compare("referencia/full net", full["net_1x"], EXPECTED_FULL_NET, 0.011)
        compare("referencia/full PF", full["pf_1x"], EXPECTED_FULL_PF, 1e-6)
        print("[OK] referencia completa 298")

        print("\nRESULTADO: OK")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"[FALLO] {exc}")
        print("\nRESULTADO: FALLO")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
