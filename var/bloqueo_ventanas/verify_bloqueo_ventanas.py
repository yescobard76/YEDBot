"""Verificador independiente del bloqueo 10:30-11:00 y 12:30-13:00 ET.

No importa el medidor. Reconstruye la clasificacion desde la hora real de
entrada, recalcula PF, neto, DD y R medio, rehace el control aleatorio con la
misma semilla y contrasta el JSON, los CSV y el informe.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PRE = OUT / "PREREGISTRO_BLOQUEO_1030_1230_20261213.md"
PRE_SHA = OUT / "PREREGISTRO_BLOQUEO_1030_1230_20261213.md.sha256"
RESULTS = OUT / "resultados.json"
REPORT = ROOT / "reports/backtest/BLOQUEO_1030_1230_ET_20261213.md"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
REF = ROOT / "var/mes_micro/trades_MNQ.csv"
TRADES = {name: OUT / f"trades_baseline_{name}.csv" for name in ("MNQ", "NQ", "MES")}
RERUN = OUT / "trades_bloqueo_MNQ.csv"
SIGNALS = OUT / "senales_bloqueadas_MNQ.csv"

EXPECTED_PRE = "c37874a2e76e51a0a8a447e165caefda06cf65faf504d21321153f9b2216e43e"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
EXPECTED_REF = "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
EXPECTED_BASELINE = 297
WINDOWS = ((630, 660, "10:30-11:00"), (750, 780, "12:30-13:00"))
DRAWS = 2000
SEED = 20261213
WINDOW_MIN = 30
SESSION_START = 600
SESSION_END = 945
YEARS = (2023, 2024, 2025, 2026)
ET = ZoneInfo("America/New_York")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def minute_of(ts: int) -> int:
    dt = datetime.fromtimestamp(int(ts), ET)
    return dt.hour * 60 + dt.minute


def label_of(ts: int) -> str | None:
    minute = minute_of(ts)
    for start, end, label in WINDOWS:
        if start <= minute < end:
            return label
    return None


def load_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            rows.append({
                "instrument": raw["instrument"],
                "signal_id": raw["signal_id"],
                "session": raw["session"],
                "year": int(raw["year"]),
                "direction": raw["direction"],
                "qty": int(raw["qty"]),
                "arm_ts": int(raw["arm_ts"]),
                "entry_ts": int(raw["entry_ts"]),
                "exit_ts": int(raw["exit_ts"]),
                "duration_sec": int(raw["duration_sec"]),
                "stop": float(raw["stop"]),
                "target": float(raw["target"]),
                "risk_amount": float(raw["risk_amount"]),
                "gross": float(raw["gross"]),
                "slip": float(raw["slip"]),
                "fees": float(raw["fees"]),
                "net": float(raw["net"]),
                "r": float(raw["r"]),
                "exit_reason": raw["exit_reason"],
                "blocked": raw["blocked"].lower() == "true",
                "block_window": raw["block_window"],
            })
    return rows


def group_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"ops": 0, "wins": 0, "losses": 0, "net": 0.0, "net_r": 0.0, "pf_r": None,
                "pf_usd": None, "dd_r": 0.0, "avg_r": None, "gp_r": 0.0, "gl_r": 0.0,
                "gp_usd": 0.0, "gl_usd": 0.0}
    nets = [row["net"] for row in rows]
    rs = [row["net"] / row["risk_amount"] for row in rows]
    gp_usd = sum(value for value in nets if value > 0)
    gl_usd = -sum(value for value in nets if value < 0)
    gp_r = sum(value for value in rs if value > 0)
    gl_r = -sum(value for value in rs if value < 0)
    cumulative = peak = drawdown = 0.0
    for row in sorted(rows, key=lambda item: (item["exit_ts"], item["entry_ts"], item["signal_id"])):
        cumulative += row["net"] / row["risk_amount"]
        peak = max(peak, cumulative)
        drawdown = max(drawdown, peak - cumulative)
    return {
        "ops": len(rows),
        "wins": sum(1 for value in nets if value > 0),
        "losses": sum(1 for value in nets if value < 0),
        "net": round(sum(nets), 2),
        "net_r": round(sum(rs), 4),
        "pf_r": round(gp_r / gl_r, 4) if gl_r else None,
        "pf_usd": round(gp_usd / gl_usd, 4) if gl_usd else None,
        "dd_r": round(drawdown, 4),
        "avg_r": round(sum(rs) / len(rs), 4),
        "gp_r": round(gp_r, 4), "gl_r": round(gl_r, 4),
        "gp_usd": round(gp_usd, 2), "gl_usd": round(gl_usd, 2),
    }


def control(rows: list[dict[str, Any]]) -> dict[str, Any]:
    minutes = [minute_of(row["entry_ts"]) for row in rows]
    pos = [max(row["net"] / row["risk_amount"], 0.0) for row in rows]
    neg = [max(-row["net"] / row["risk_amount"], 0.0) for row in rows]
    total_pos, total_neg = sum(pos), sum(neg)
    masks: dict[int, int] = {}
    for start in range(SESSION_START, SESSION_END - WINDOW_MIN + 1):
        mask = 0
        for idx, minute in enumerate(minutes):
            if start <= minute < start + WINDOW_MIN:
                mask |= 1 << idx
        masks[start] = mask
    actual_union = masks[WINDOWS[0][0]] | masks[WINDOWS[1][0]]
    target = actual_union.bit_count()

    def sums(mask: int) -> tuple[float, float]:
        gp = gl = 0.0
        remaining = mask
        while remaining:
            low = remaining & -remaining
            idx = low.bit_length() - 1
            gp += pos[idx]
            gl += neg[idx]
            remaining ^= low
        return gp, gl

    starts = sorted(masks)
    valid: list[tuple[int, int, int]] = []
    for i, first in enumerate(starts):
        for second in starts[i + 1:]:
            union = masks[first] | masks[second]
            if union.bit_count() == target:
                valid.append((first, second, union))
    if not valid:
        raise AssertionError("sin pares aleatorios con el mismo conteo")
    rng = random.Random(SEED)
    draws = rng.choices(valid, k=DRAWS)
    survivor_pf: list[float] = []
    blocked_pf: list[float] = []
    for _, _, union in draws:
        gp_blocked, gl_blocked = sums(union)
        gl_survivor = total_neg - gl_blocked
        if gl_survivor > 0:
            survivor_pf.append((total_pos - gp_blocked) / gl_survivor)
        if gl_blocked > 0:
            blocked_pf.append(gp_blocked / gl_blocked)
    gp_actual, gl_actual = sums(actual_union)
    actual_pf = (total_pos - gp_actual) / (total_neg - gl_actual) if (total_neg - gl_actual) > 0 else None
    actual_blocked = gp_actual / gl_actual if gl_actual > 0 else None
    rank = sum(1 for value in survivor_pf if value <= actual_pf) / len(survivor_pf) * 100
    return {
        "valid_pairs": len(valid),
        "target": target,
        "actual_pf": round(actual_pf, 4),
        "actual_blocked_pf": round(actual_blocked, 4),
        "percentile": round(rank, 4),
        "survivor_count": len(survivor_pf),
        "median": round(sorted(survivor_pf)[len(survivor_pf) // 2], 4),
        "min": round(min(survivor_pf), 4),
        "max": round(max(survivor_pf), 4),
        "blocked_median": round(sorted(blocked_pf)[len(blocked_pf) // 2], 4),
    }


def close(a: Any, b: Any, tol: float = 0.02) -> bool:
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


def main() -> int:
    if sha256(PRE) != EXPECTED_PRE:
        raise AssertionError("pre-registro alterado")
    line = PRE_SHA.read_text(encoding="utf-8").strip()
    if line.split()[0] != EXPECTED_PRE:
        raise AssertionError("sidecar del pre-registro no coincide")
    if sha256(DATA) != EXPECTED_DATA or sha256(LIVE) != EXPECTED_CONFIG or sha256(REF) != EXPECTED_REF:
        raise AssertionError("hash de entrada no coincide")

    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    rows = {name: load_rows(path) for name, path in TRADES.items()}
    if len(rows["MNQ"]) != EXPECTED_BASELINE:
        raise AssertionError(f"MNQ {len(rows['MNQ'])} != {EXPECTED_BASELINE}")

    # 1. Cada fila: neto, R y clasificacion.
    for name, data in rows.items():
        for row in data:
            expected_net = round(row["gross"] - row["slip"] - row["fees"], 2)
            if not close(row["net"], expected_net):
                raise AssertionError(f"{name}/{row['signal_id']}: neto {row['net']} != {expected_net}")
            expected_r = round(row["net"] / row["risk_amount"], 6)
            if not close(row["r"], expected_r, 1e-6):
                raise AssertionError(f"{name}/{row['signal_id']}: r {row['r']} != {expected_r}")
            label = label_of(row["entry_ts"])
            if bool(row["blocked"]) != (label is not None) or row["block_window"] != (label or ""):
                raise AssertionError(f"{name}/{row['signal_id']}: clasificacion incoherente")
            if row["arm_ts"] != row["entry_ts"]:
                raise AssertionError(f"{name}/{row['signal_id']}: armado {row['arm_ts']} != fill {row['entry_ts']}")

    # 2. Baseline MNQ contra el libro auditado.
    with REF.open(newline="", encoding="utf-8") as handle:
        ref_rows = list(csv.DictReader(handle))
    refs = {row["signal_id"]: row for row in ref_rows}
    mine = {row["signal_id"]: row for row in rows["MNQ"]}
    if set(refs) != set(mine):
        raise AssertionError("conjunto de senales distinto al libro auditado")
    for key, row in mine.items():
        other = refs[key]
        for field in ("entry_ts", "exit_ts", "duration_sec", "qty", "exit_reason"):
            if str(row[field]) != str(other[field]):
                raise AssertionError(f"{key}/{field} no coincide con el libro auditado")
        for field in ("stop", "target", "gross", "slip", "fees", "net"):
            if not close(row[field], float(other[field])):
                raise AssertionError(f"{key}/{field} no coincide con el libro auditado")
    ref_metrics = group_metrics([{
        "net": float(r["net"]), "r": float(r["r"]), "risk_amount": float(r["risk_amount"]),
        "exit_ts": int(r["exit_ts"]), "entry_ts": int(r["entry_ts"]), "signal_id": r["signal_id"],
        "year": int(r["year"]), "instrument": "MNQ", "session": r["session"], "direction": r["direction"],
        "qty": int(r["qty"]), "arm_ts": int(r["entry_ts"]), "duration_sec": int(r["duration_sec"]),
        "stop": float(r["stop"]), "target": float(r["target"]), "gross": float(r["gross"]),
        "slip": float(r["slip"]), "fees": float(r["fees"]), "exit_reason": r["exit_reason"],
        "blocked": False, "block_window": "",
    } for r in ref_rows])

    # 3. Conteos y grupos.
    mnq = rows["MNQ"]
    allowed = [row for row in mnq if not row["blocked"]]
    blocked = [row for row in mnq if row["blocked"]]
    if int(payload["counts"]["blocked"]) != len(blocked):
        raise AssertionError("conteo bloqueado no coincide")
    if not close(payload["counts"]["pct"], len(blocked) / len(mnq) * 100, 1e-6):
        raise AssertionError("porcentaje bloqueado no coincide")
    for _, _, label in WINDOWS:
        count = sum(1 for row in mnq if row["block_window"] == label)
        if int(payload["counts"]["by_window"][label]) != count:
            raise AssertionError(f"conteo {label} no coincide")
        if int(payload["instruments"]["MNQ"]["blocked_by_window"][label]) != count:
            raise AssertionError(f"conteo por ventana {label} no coincide")
    if len(allowed) + len(blocked) != len(mnq):
        raise AssertionError("grupos no suman el baseline")

    # 4. Metricas por instrumento y por año.
    for name, data in rows.items():
        a = [row for row in data if not row["blocked"]]
        b = [row for row in data if row["blocked"]]
        for key, group in (("allowed", a), ("blocked", b)):
            got = group_metrics(group)
            stored = payload["instruments"][name][key]
            for field in ("ops", "wins", "losses", "dd_r", "net_r"):
                if not close(stored[field], got[field], 1e-4):
                    raise AssertionError(f"{name}/{key}/{field}: {stored[field]} != {got[field]}")
            for field in ("net", "gp_r", "gl_r"):
                if not close(stored[field], got[field], 0.02):
                    raise AssertionError(f"{name}/{key}/{field}: {stored[field]} != {got[field]}")
            if stored["pf_r"] is not None and not close(stored["pf_r"], got["pf_r"], 1e-4):
                raise AssertionError(f"{name}/{key}/pf_r: {stored['pf_r']} != {got['pf_r']}")
    for year in YEARS:
        for key, group in (("baseline", mnq), ("allowed", allowed), ("blocked", blocked)):
            got = group_metrics([row for row in group if row["year"] == year])
            stored = payload["years"]["MNQ"][key][str(year)]
            if stored["ops"] != got["ops"]:
                raise AssertionError(f"año {year}/{key}/ops: {stored['ops']} != {got['ops']}")
            if not close(stored["net"], got["net"], 0.02):
                raise AssertionError(f"año {year}/{key}/net: {stored['net']} != {got['net']}")
            if stored["pf_r"] is not None and not close(stored["pf_r"], got["pf_r"], 1e-4):
                raise AssertionError(f"año {year}/{key}/pf_r: {stored['pf_r']} != {got['pf_r']}")
        for label in ("10:30-11:00", "12:30-13:00"):
            count = sum(1 for row in blocked if row["year"] == year and row["block_window"] == label)
            if int(payload["years"]["MNQ"]["blocked_by_window"][str(year)][label]) != count:
                raise AssertionError(f"año {year}/{label}: conteo no coincide")

    # 5. Control aleatorio reconstruido.
    got_control = control(mnq)
    stored_control = payload["control"]
    if got_control["valid_pairs"] != int(stored_control["valid_pairs"]):
        raise AssertionError(f"pares validos {got_control['valid_pairs']} != {stored_control['valid_pairs']}")
    if got_control["target"] != int(stored_control["blocked_count_actual"]):
        raise AssertionError("conteo objetivo del control no coincide")
    if not close(got_control["actual_pf"], stored_control["actual"]["pf_r"], 1e-4):
        raise AssertionError("PF real del control no coincide")
    if not close(got_control["percentile"], stored_control["actual"]["percentile_survivors"], 1e-4):
        raise AssertionError(f"percentil {got_control['percentile']} != {stored_control['actual']['percentile_survivors']}")
    if not close(got_control["actual_blocked_pf"], stored_control["actual"]["pf_r_blocked"], 1e-4):
        raise AssertionError("PF bloqueado real del control no coincide")
    if not close(got_control["median"], stored_control["survivors"]["median"], 0.02):
        raise AssertionError("mediana del control no coincide")

    # 6. Re-ejecucion con bloqueo activo.
    rerun = load_rows(RERUN)
    if payload["rerun"]["ops"] != len(rerun):
        raise AssertionError("re-run: conteo no coincide")
    if not close(payload["rerun"]["net"], sum(row["net"] for row in rerun), 0.02):
        raise AssertionError("re-run: neto no coincide")
    for row in rerun:
        if row["blocked"]:
            raise AssertionError(f"re-run: entrada bloqueada ejecutada {row['signal_id']}")
    with SIGNALS.open(newline="", encoding="utf-8") as handle:
        signals = list(csv.DictReader(handle))
    if len(signals) != int(payload["rerun"]["blocked_arms"]):
        raise AssertionError("señales bloqueadas del motor no coinciden")
    for item in signals:
        if label_of(int(item["arm_ts"])) != item["window"]:
            raise AssertionError("señal bloqueada fuera de ventana")

    # 7. Baseline: las 297 quedan intactas frente a la referencia.
    if not close(ref_metrics["net"], payload["reconcile"]["reference_net"], 0.02):
        raise AssertionError("neto de referencia no coincide")
    if not close(payload["reconcile"]["net"], sum(row["net"] for row in mnq), 0.02):
        raise AssertionError("reconciliacion del baseline no coincide")
    if int(payload["reconcile"]["arm_equals_entry"]) != len(mnq):
        raise AssertionError("armado != fill en alguna operacion")

    # 8. El informe contiene las cifras clave.
    text = REPORT.read_text(encoding="utf-8")
    for token in ("10:30–11:00", "12:30–13:00", "297", "Percentil de la regla real"):
        if token not in text:
            raise AssertionError(f"informe sin {token}")
    if text.count("\n| ") < EXPECTED_BASELINE:
        raise AssertionError("tabla de operaciones incompleta")

    print(
        "RESULTADO: OK | "
        f"bloqueadas {len(blocked)}/{len(mnq)} ({len(blocked) / len(mnq) * 100:.2f} %) | "
        f"PF permitido {group_metrics(allowed)['pf_r']} vs bloqueado {group_metrics(blocked)['pf_r']} | "
        f"percentil {got_control['percentile']:.2f} | pares {got_control['valid_pairs']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
