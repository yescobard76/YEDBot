"""Verificador independiente del estudio entrada viva vs A vs B.

No importa el medidor. Recalcula las metricas desde los CSV y comprueba las
tablas, los conteos, los hashes y la separacion entre fill literal y ejecutable.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
REF = ROOT / "var/mes_micro/trades_MNQ.csv"
A_TRADES = ROOT / "var/entrada_limite/trades_A.csv"
B_TRADES = ROOT / "var/entrada_limite/trades_B.csv"
SIGNAL = OUT / "trades_signal_price.csv"
RESULT = OUT / "resultados.json"
REPORT = ROOT / "reports/backtest/ENTRADA_VIVA_VS_A_VS_B_20261213.md"
PRE = OUT / "PREREGISTRO_ENTRADA_VIVA_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_ENTRADA_VIVA_20261213.md.sha256"
SHA_FILE = OUT / "SHA256SUMS_ENTRADA_VIVA.txt"

EXPECTED_PRE = "4a3f93a65d799676e857b6f66990f6426b059d3c4f5c6a9e4e1f4273e65f557e"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
EXPECTED_REF = "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
YEARS = (2023, 2024, 2025, 2026)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {"year", "qty", "entry_ts", "exit_ts", "duration_sec", "signal_ts", "signal_hour"}:
                    try:
                        row[key] = int(float(value))
                    except ValueError:
                        row[key] = value
                elif key in {
                    "risk_amount", "risk_usd", "gross", "slip", "fees", "net", "r",
                    "signal_entry", "entry_raw", "entry_price", "exit_raw", "exit_price",
                    "stop", "target",
                }:
                    try:
                        row[key] = float(value)
                    except ValueError:
                        row[key] = value
                else:
                    row[key] = value
            rows.append(row)
    return rows


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"ops": 0, "net": 0.0, "net_r": 0.0, "pf_r": None, "pf_usd": None, "dd_r": 0.0, "avg_r": None}
    nets = [float(row["net"]) for row in rows]
    rs = [float(row["net"]) / float(row["risk_amount"]) for row in rows if float(row["risk_amount"])]
    gp = sum(value for value in nets if value > 0)
    gl = -sum(value for value in nets if value < 0)
    gpr = sum(value for value in rs if value > 0)
    glr = -sum(value for value in rs if value < 0)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda item: (int(item["exit_ts"]), int(item["entry_ts"]), str(item["signal_id"]))):
        risk = float(row["risk_amount"])
        cum += float(row["net"]) / risk if risk else 0.0
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(rows),
        "net": round(sum(nets), 2),
        "net_r": round(sum(rs), 4),
        "pf_r": round(gpr / glr, 4) if glr else None,
        "pf_usd": round(gp / gl, 4) if gl else None,
        "dd_r": round(dd, 4),
        "avg_r": round(statistics.fmean(rs), 4) if rs else None,
    }


def close(a: float | None, b: float | None, tol: float = 1e-6) -> bool:
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


def check_prereg() -> str:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    assert Path(rel.strip().lstrip("*")).name == PRE.name
    actual = sha256(PRE)
    assert actual == digest == EXPECTED_PRE, actual
    return actual


def check_files(rows: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    assert sha256(DATA) == EXPECTED_DATA
    assert sha256(LIVE) == EXPECTED_CONFIG
    assert sha256(REF) == EXPECTED_REF
    assert len(rows["live"]) == 297
    assert len(rows["a"]) == 246
    assert len(rows["b"]) == 213
    assert len(rows["sp"]) >= 290
    assert all(row.get("arm") == "A" for row in rows["a"])
    assert all(row.get("arm") == "B" for row in rows["b"])
    assert all(str(row.get("instrument")) == "MNQ" for row in rows["live"])
    return {
        "live_sha": sha256(REF),
        "a_sha": sha256(A_TRADES),
        "b_sha": sha256(B_TRADES),
        "sp_sha": sha256(SIGNAL),
    }


def check_metrics(payload: dict[str, Any], rows: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, row_key in (("live", "live"), ("a", "a"), ("b", "b"), ("signal_price", "sp")):
        got = metrics(rows[row_key])
        saved = payload[key]
        assert got["ops"] == saved["ops"]
        assert close(got["net"], saved["net"], 0.02)
        assert close(got["pf_r"], saved["pf_r"], 1e-9)
        assert close(got["pf_usd"], saved["pf_usd"], 1e-9)
        assert close(got["dd_r"], saved["dd_r"], 1e-9)
        assert close(got["avg_r"], saved["avg_r"], 1e-9)
        for year in YEARS:
            year_rows = [row for row in rows[row_key] if int(row["year"]) == year]
            ym = metrics(year_rows)
            saved_year = saved["by_year"][str(year)]
            assert ym["ops"] == saved_year["ops"]
            assert close(ym["net"], saved_year["net"], 0.02)
            assert close(ym["pf_r"], saved_year["pf_r"], 1e-9)
        assert sum(saved["by_year"][str(year)]["ops"] for year in YEARS) == saved["ops"]
        out[key] = got
    assert close(out["live"]["pf_r"], 0.9693, 1e-9)
    assert close(out["live"]["net"], -881.44, 0.02)
    assert close(out["a"]["pf_r"], 1.1584, 1e-9)
    assert close(out["a"]["net"], 5648.02, 0.02)
    assert close(out["b"]["pf_r"], 1.0645, 1e-9)
    assert close(out["b"]["net"], 3354.22, 0.02)
    assert out["live"]["ops"] == 297
    assert out["a"]["ops"] == 246
    assert out["b"]["ops"] == 213
    return out


def check_live_rule(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """La senal se arma antes del fill; el toque no se confunde con la ruptura."""
    late = 0
    bad_risk = 0
    for row in rows:
        if int(row["entry_ts"]) <= int(row["signal_ts"]):
            late += 1
        if not 0.0 < float(row["risk_amount"]) <= 400.01:
            bad_risk += 1
    assert late == 0, f"{late} fills sin senal previa"
    assert bad_risk == 0, f"{bad_risk} operaciones fuera del presupuesto 1R"
    assert all(int(row["entry_ts"]) >= int(row["signal_ts"]) + 60 for row in rows)
    return {"late": late, "bad_risk": bad_risk, "ops": len(rows)}


def check_signal_price(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """El fill literal no debe usar el open; su entrada es el cierre del toque."""
    bad_entry = 0
    bad_net = 0
    entry_delta = []
    for row in rows:
        signal_entry = float(row["signal_entry"])
        raw = float(row["entry_raw"])
        if abs(raw - signal_entry) > 0.5:
            bad_entry += 1
        sign = 1.0 if row["direction"] == "long" else -1.0
        net = round(float(row["gross"]) - float(row["slip"]) - float(row["fees"]), 2)
        if abs(net - float(row["net"])) > 0.03:
            bad_net += 1
        entry_delta.append(sign * (float(row["entry_price"]) - raw))
    assert bad_entry == 0, f"{bad_entry} entradas no son el cierre del toque"
    assert bad_net == 0, f"{bad_net} netos no cuadran"
    assert all(abs(delta - 0.25) < 1e-6 for delta in entry_delta), "falta el tick de entrada"
    return {
        "ops": len(rows),
        "bad_entry": bad_entry,
        "bad_net": bad_net,
        "mean_entry_slip_ticks": round(statistics.fmean(entry_delta) / 0.25, 4),
    }


def check_audit(payload: dict[str, Any]) -> dict[str, Any]:
    audit = payload["audit"]
    assert audit["live"] == 7
    assert audit["a"] == 0
    assert audit["other"] == 1
    assert audit["redo_a"] == 0
    assert audit["redo_config"] == 1
    assert len(payload["audit_rows"]) == 8 if "audit_rows" in payload else True
    assert "0 veredictos por herencia de A" in REPORT.read_text(encoding="utf-8")
    return {
        "live": audit["live"],
        "a": audit["a"],
        "other": audit["other"],
        "redo_a": audit["redo_a"],
        "redo_config": audit["redo_config"],
    }


def check_report() -> dict[str, Any]:
    text = REPORT.read_text(encoding="utf-8")
    required = [
        "Tabla única — viva, A y B",
        "retesteo del **38,2 %",
        "PF neto R de la entrada viva ejecutable",
        "signal_price",
        "Auditoría de herencia",
        "Bloqueo 10:30 y 12:30",
        "0 veredictos por herencia de A",
    ]
    missing = [item for item in required if item not in text]
    assert not missing, missing
    assert text.count("\n| ") >= 30
    return {"lines": len(text.splitlines()), "missing": missing}


def check_sha() -> dict[str, Any]:
    if not SHA_FILE.exists():
        return {"exists": False}
    entries = []
    for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        entries.append((digest, rel.strip().lstrip("*")))
    for digest, rel in entries:
        if rel.endswith(".py") or rel.endswith(".md") or rel.endswith(".json") or rel.endswith(".csv"):
            assert sha256(ROOT / rel) == digest, f"SHA roto: {rel}"
    return {"exists": True, "entries": len(entries)}


def main() -> int:
    pre = check_prereg()
    rows = {
        "live": load(REF),
        "a": load(A_TRADES),
        "b": [row for row in load(B_TRADES) if str(row.get("filled", "")).lower() == "true"],
        "sp": load(SIGNAL),
    }
    files = check_files(rows)
    payload = json.loads(RESULT.read_text(encoding="utf-8"))
    metric = check_metrics(payload, rows)
    rule = check_live_rule(rows["live"])
    sp = check_signal_price(rows["sp"])
    audit = check_audit(payload)
    report = check_report()
    sha = check_sha()
    print(json.dumps({
        "ok": True,
        "prereg": pre,
        "files": files,
        "metrics": {key: {k: value[k] for k in ("ops", "pf_r", "pf_usd", "net", "dd_r", "avg_r")} for key, value in metric.items()},
        "rule": rule,
        "signal_price": sp,
        "audit": audit,
        "report": report,
        "sha": sha,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
