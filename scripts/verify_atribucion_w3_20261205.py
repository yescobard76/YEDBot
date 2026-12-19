"""Verifica la atribucion del +114,24 de W3 en la corrida del candidato.

Read-only. No ejecuta motores, no abre la DB, no llama a la API y no toca el
8765. Contrasta tres cosas:

1. el brazo M3 contrafactual se reconstruye trade a trade desde el ledger de
   72 trades (ratio stop/ORB >= 0,25) y coincide con el JSON de reconciliacion;
2. la corrida real coincide con ese brazo en 5 de 6 ventanas y difiere
   exactamente +114,24 en W3 (y en los totales);
3. las identidades internas del JSON de la corrida (sumas, OOS, ex-W4, W4).

Limitacion que el script deja constancia: el JSON de la corrida no guarda la
lista de trades del brazo real, asi que el +114,24 se verifica por diferencia
de ventana, no por trade nombrado. El brazo M3 si se verifica trade a trade.

Sale 0 si todas las comprobaciones verificables pasan; 1 si alguna falla.

Uso:
    python scripts/verify_atribucion_w3_20261205.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/reconciliacion_riesgo_comunes_20261205"
REC = OUT / "RECONCILIACION_RIESGO_COMUNES.json"
RUN = OUT / "RUN_CANDIDATO_3CLAVES_20261205.json"
LEDGER = (
    ROOT
    / "reports/comparacion_viva_vs_original_raw_20261204"
    / "raw_resultados_comparacion.json"
)

INITIAL = 25_000.0
TICK = 0.25
RATIO = 0.25
CAP = 5
WINDOWS = ["W1", "W2", "W3", "W4", "W5", "W6"]
TOL = 0.01

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capped_qty(trade: dict) -> int:
    return min(int(trade["qty"]), CAP)


def capped_pnl(trade: dict) -> float:
    return float(trade["pnl"]) / int(trade["qty"]) * capped_qty(trade)


def capped_risk(trade: dict) -> float:
    return float(trade["risk_amount"]) / int(trade["qty"]) * capped_qty(trade)


def drawdown(trades: list[dict]) -> float:
    equity = INITIAL
    peak = equity
    worst = 0.0
    for trade in sorted(trades, key=lambda item: int(item["exit_ts"])):
        equity += capped_pnl(trade)
        peak = max(peak, equity)
        worst = max(worst, peak - equity)
    return worst


def main() -> int:
    rec = load(REC)
    run = load(RUN)
    ledger = load(LEDGER)

    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    digest = sha256(LEDGER)
    check(
        "ledger_sha256",
        digest == rec["scope"]["ledger_sha256"],
        f"{digest[:16]}…",
    )

    trades = ledger["variants"]["viva_8c"]["trades"]
    kept: list[dict] = []
    rejected: list[dict] = []
    ratios: list[tuple[dict, float]] = []
    for trade in trades:
        meta = trade["meta"]
        width = (float(meta["orb_high"]) - float(meta["orb_low"])) / TICK
        ratio = float(meta["stop_ticks"]) / width
        ratios.append((trade, ratio))
        (kept if ratio >= RATIO else rejected).append(trade)

    check("ledger_72", len(trades) == 72, str(len(trades)))
    check("m3_kept_43", len(kept) == 43, str(len(kept)))
    check("m3_rejected_29", len(rejected) == 29, str(len(rejected)))
    min_kept = min(ratio for _, ratio in ratios if ratio >= RATIO)
    max_rejected = max(ratio for _, ratio in ratios if ratio < RATIO)
    check(
        "frontera_0_25",
        max_rejected < RATIO <= min_kept,
        f"max rechazado {max_rejected:.4f} < 0,25 <= min aceptado {min_kept:.4f}",
    )

    kept_by_window = {
        window: round(sum(capped_pnl(t) for t in kept if t["window"] == window), 2)
        for window in WINDOWS
    }
    kept_net = round(sum(kept_by_window.values()), 2)
    kept_dd = round(drawdown(kept), 2)
    kept_risk = max(capped_risk(t) for t in kept) / INITIAL * 100
    kept_worst = min(capped_pnl(t) for t in kept)
    kept_qty = sum(capped_qty(t) for t in kept)
    kept_over_1 = sum(1 for t in kept if capped_risk(t) / INITIAL * 100 > 1.0)

    selected = rec["counterfactuals"]["min_stop_or"]["selected"]
    check("m3_net", abs(kept_net - selected["net"]) <= TOL, f"{kept_net:.2f}")
    check("m3_dd", abs(kept_dd - selected["dd"]) <= 1.0, f"{kept_dd:.2f}")
    check(
        "m3_by_window",
        all(abs(kept_by_window[w] - selected["by_window"][w]) <= TOL for w in WINDOWS),
        json.dumps(kept_by_window),
    )
    check(
        "m3_risk",
        abs(round(kept_risk, 3) - selected["max_risk_pct"]) <= 0.001
        and kept_over_1 == selected["over_1pct"]
        and abs(round(kept_worst, 2) - selected["max_loss_usd"]) <= TOL,
        f"max {kept_risk:.3f} % / >1 % {kept_over_1} / peor {kept_worst:.2f}",
    )
    check("m3_qty_total", kept_qty == selected["qty_total"], str(kept_qty))
    check(
        "m3_qty_cap",
        max(capped_qty(t) for t in kept) <= CAP,
        f"max {max(capped_qty(t) for t in kept)}",
    )

    base = rec["counterfactuals"]["base"]
    rejected_net = round(base["net"] - kept_net, 2)
    check(
        "m3_seleccion_identidad",
        abs((kept_net - base["net"]) - 257.72) <= TOL
        and abs(rejected_net - (base["net"] - kept_net)) <= TOL,
        f"rechazados {rejected_net:+.2f}; 1481,62 + 257,72 = 1739,34",
    )

    candidate = run["candidate"]
    real_by = {row["window"]: row for row in candidate["by_window"]}
    real_net = round(candidate["stats"]["net_profit"], 2)
    real_dd = round(candidate["stats"]["max_drawdown"], 2)
    real_oos = round(candidate["oos"]["net"], 2)
    real_ex_w4 = round(candidate["ex_w4"], 2)
    real_w4 = round(candidate["w4"], 2)
    real_trades = int(candidate["stats"]["trades"])
    real_by_sum = round(sum(row["net"] for row in candidate["by_window"]), 2)
    real_trades_sum = sum(int(row["trades"]) for row in candidate["by_window"])

    check("run_net_suma", abs(real_by_sum - real_net) <= TOL, f"{real_by_sum:.2f}")
    check("run_trades_suma", real_trades_sum == real_trades == 43, str(real_trades_sum))
    check(
        "run_oos",
        abs(real_oos - sum(real_by[w]["net"] for w in ("W5", "W6"))) <= TOL
        and real_oos == -681.66,
        f"{real_oos:.2f}",
    )
    check(
        "run_ex_w4",
        abs(real_ex_w4 - sum(real_by[w]["net"] for w in WINDOWS if w != "W4"))
        <= TOL,
        f"{real_ex_w4:.2f}",
    )
    check(
        "run_w4_share",
        abs(round(real_w4 / real_net * 100, 2) - 124.29) <= 0.01,
        f"{real_w4 / real_net * 100:.2f} %",
    )

    equal_windows = [
        w
        for w in WINDOWS
        if w != "W3" and abs(real_by[w]["net"] - kept_by_window[w]) <= TOL
    ]
    check("ventanas_identicas_5_de_6", equal_windows == ["W1", "W2", "W4", "W5", "W6"], str(equal_windows))

    w3_delta = round(real_by["W3"]["net"] - kept_by_window["W3"], 2)
    total_delta = round(real_net - kept_net, 2)
    check(
        "w3_delta_114_24",
        abs(kept_by_window["W3"] - (-880.18)) <= TOL and abs(w3_delta - 114.24) <= TOL,
        f"{kept_by_window['W3']:.2f} -> {real_by['W3']['net']:.2f} = {w3_delta:+.2f}",
    )
    check(
        "delta_total_identidad",
        abs(total_delta - 114.24) <= TOL
        and abs(run["deltas"]["net"] - (selected["delta_net"] + 114.24)) <= TOL,
        f"total {total_delta:+.2f}; 371,96 = 257,72 + 114,24",
    )
    check(
        "dd_delta_espejo",
        abs((base["dd"] - real_dd) - 356.18) <= TOL
        and abs((kept_dd - real_dd) - 114.24) <= TOL,
        f"{kept_dd:.2f} -> {real_dd:.2f}",
    )
    check(
        "w3_mismo_numero_trades",
        int(real_by["W3"]["trades"]) == sum(1 for t in kept if t["window"] == "W3"),
        f"{real_by['W3']['trades']} vs {sum(1 for t in kept if t['window'] == 'W3')}",
    )

    print("ATRIBUCION W3 — verificacion read-only")
    print(f"ledger: {LEDGER.relative_to(ROOT).as_posix()} ({digest[:16]}…)")
    print(f"M3: {len(kept)} aceptados / {len(rejected)} rechazados (frontera stop/ORB 0,25)")
    print("")
    print("ventana   M3 contrafactual   corrida real     delta   trades M3/real")
    for window in WINDOWS:
        print(
            f"{window:7s} {kept_by_window[window]:16.2f} {real_by[window]['net']:15.2f} "
            f"{real_by[window]['net'] - kept_by_window[window]:+9.2f}   "
            f"{sum(1 for t in kept if t['window'] == window):2d}/{real_by[window]['trades']:2d}"
        )
    print(
        f"{'TOTAL':7s} {kept_net:16.2f} {real_net:15.2f} {total_delta:+9.2f}   "
        f"{len(kept):2d}/{real_trades:2d}"
    )
    print("")
    print(f"DD: {kept_dd:.2f} -> {real_dd:.2f} ({real_dd - kept_dd:+.2f})")
    print(f"OOS: {selected['oos']:.2f} -> {real_oos:.2f} ({(real_oos - selected['oos']):+.2f})")
    print(f"rechazados por M3: neto {rejected_net:+.2f} sobre los 72")
    print("")
    for name, ok, detail in checks:
        print(f"[{'OK' if ok else 'FALLO'}] {name}: {detail}")
    print("")
    print(
        "LIMITACION: el JSON de la corrida no contiene 'trades'; el +114,24 del "
        "brazo real se verifica por diferencia de ventana, no por trade nombrado."
    )
    failed = [name for name, ok, _ in checks if not ok]
    print(f"RESULTADO: {len(checks) - len(failed)}/{len(checks)} checks OK")
    if failed:
        print(f"FALLAN: {failed}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
