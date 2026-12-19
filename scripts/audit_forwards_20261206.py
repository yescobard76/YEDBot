#!/usr/bin/env python3
"""Inventario read-only de TODOS los pre-registros forward de YEDBot.

No cancela, no para procesos, no mueve archivos y no toca el 8765 ni v3.
Escribe solo `reports/forward_decision_20261206/INVENTORY.json`.

Cubre `docs/` y `reports/`; excluye `.publish/`, perfiles y locks que no son
forward (hipótesis, puertas). Los locks se descubren por estado y contenido, no
por una lista cerrada.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports/forward_decision_20261206"
OUT = OUT_DIR / "INVENTORY.json"

EXCLUDE_NAMES = {
    "p1_forward.lock.json",
    "pre_registro_puertas_1_2_20261204.lock.json",
    "hipotesis_continuacion_selectiva.lock.json",
}
EXCLUDE_PARTS = {".git", ".publish", "node_modules", ".venv", "archive"}

# Solo presentación: el estado y las sesiones salen del lock.
LIVE_STEMS = {
    "experimento_8765_excl_1130_1330_forward",
    "pre_registro_forward_original_live_r33_20261203",
    "pre_registro_forward_3brazos_20261126",
    "pre_registro_forward_3brazos_causal_20261128",
    "forward_exclusiones_live_20261127",
    "pre_registro_forward_retr30_20261128",
    "pre_registro_forward_retr30_corr32_20261128",
    "pre_registro_shadow_retr30_tp30_20261128",
    "pre_registro_retr30_20261130",
    "pre_registro_validacion_retr33_20261203",
    "PRE_REGISTRO_VALIDACION_SIZING_RETR30",
    "pre_registro_ab_sizing_fijo_250_cap2_20261202",
}
SUPERSEDED = {
    "reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json":
        "reports/pre_registro_forward_original_live_r33_20261203/pre_registro_forward_original_live_r33_20261203.lock.json",
    "reports/autoloop/pre_registro_forward_retr30_20261128.lock.json":
        "reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json",
    "docs/p2_filtro_stop_or_forward.lock.json":
        "docs/p2_filtro_stop_or_forward_v2.lock.json",
}
KEY_CANDIDATE = (
    "reports/pre_registro_forward_original_live_r33_20261203/"
    "pre_registro_forward_original_live_r33_20261203.lock.json"
)
FAMILY_5002 = (
    ROOT / "docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md"
)
LIVE_FILE = ROOT / "profiles/live_8765/config.json"
TASK = "YEDBot-Forward-Autorun"


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def int_or_none(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return None


def session_target(data: dict) -> int | None:
    sample = data.get("sample") if isinstance(data.get("sample"), dict) else {}
    window = data.get("window") if isinstance(data.get("window"), dict) else {}
    candidates = [
        sample.get("target_sessions"),
        sample.get("target_evaluated_sessions"),
        sample.get("target_evaluated_sessions_provisional"),
        (sample.get("window") or {}).get("evaluated_sessions")
        if isinstance(sample.get("window"), dict)
        else None,
        sample.get("evaluated_sessions"),
        sample.get("end_by_count"),
        data.get("target_sessions"),
        data.get("sessions_target"),
        window.get("block_sessions_sum"),
        window.get("evaluated_sessions"),
        data.get("sessions"),
    ]
    for value in candidates:
        parsed = int_or_none(value)
        if parsed:
            return parsed
    return None


def can_execute(data: dict) -> bool:
    top = data.get("can_execute")
    if isinstance(top, bool):
        return top
    gate = data.get("execution_gate") if isinstance(data.get("execution_gate"), dict) else {}
    return bool(gate.get("can_execute"))


ARM_EXCLUDE = {"common_overrides", "differences", "difference_keys", "C_benchmark", "C_historical"}


def arms(data: dict) -> list[str]:
    value = data.get("arms")
    if isinstance(value, dict):
        return [key for key in value if key not in ARM_EXCLUDE]
    if isinstance(value, list):
        return [str(item.get("id", item)) if isinstance(item, dict) else str(item) for item in value]
    grid = data.get("grid")
    if isinstance(grid, dict) and isinstance(grid.get("arms"), dict):
        return list(grid["arms"].keys())
    sample = data.get("sample")
    expected = sample.get("expected_trades") if isinstance(sample, dict) else None
    if isinstance(expected, dict):
        return [key for key in expected if key not in {"basis", "signals", "exec_ops"}]
    return []


def is_forward(data: dict, path: Path) -> bool:
    if data.get("status") != "pre_registered_not_executed":
        return False
    if path.name in EXCLUDE_NAMES:
        return False
    blob = " ".join(
        str(data.get(key, "")) for key in ("kind", "hypothesis_id", "title", "schema")
    ).lower()
    return any(
        word in blob
        for word in ("forward", "3arm", "3-brazos", "exclusion", "retr30", "retr33", "sizing", "shadow")
    )


def discover() -> list[dict]:
    found = []
    for path in sorted(ROOT.rglob("*.lock.json")):
        if any(part in EXCLUDE_PARTS for part in path.parts):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not is_forward(data, path):
            continue
        sessions = session_target(data)
        paired_signals = (
            data.get("sample") or {}
        ).get("target_paired_signals") if isinstance(data.get("sample"), dict) else None
        found.append(
            {
                "id": path.stem.replace(".lock", ""),
                "path": rel(path),
                "lock_sha256": sha256(path),
                "status": data.get("status"),
                "hypothesis": data.get("hypothesis_id") or data.get("hypothesis"),
                "title": data.get("title"),
                "can_execute": can_execute(data),
                "execution_authorized": data.get("execution_authorized"),
                "sessions_target": sessions,
                "signals_target": int_or_none(paired_signals),
                "years_at_252": round(sessions / 252, 2) if sessions else None,
                "arms": arms(data),
                "live_relevant": path.name.replace(".lock.json", "") in LIVE_STEMS,
                "family": None,
                "superseded_by": SUPERSEDED.get(rel(path)),
                "note": (
                    f"Superseded por {Path(SUPERSEDED[rel(path)]).name}; el lock que lo sustituye no siempre lleva supersedes_for_execution."
                    if rel(path) in SUPERSEDED
                    else None
                ),
                "verdict": "archive",
            }
        )
    by_path = {item["path"]: item for item in found}
    for item in found:
        if item["path"] == KEY_CANDIDATE:
            item.update(
                family="r33_3arm_742",
                live_relevant=True,
                verdict="only_reopenable_candidate",
                note=(
                    "Único diseño con potencia y base viva: 742 sesiones, 3 brazos C/L/R33, "
                    "147,6 ops/brazo, N80≈270; can_execute=false; W4=85,86% del neto historico "
                    "y gate W4<=70%."
                ),
            )
        elif item["path"] in SUPERSEDED:
            item.update(family="superseded", verdict="superseded")
        elif "3brazos" in item["path"]:
            item["family"] = "3arm"
        elif "retr30" in item["path"]:
            item["family"] = "retr30"
        elif "retr33" in item["path"] or "grid33" in item["path"].lower():
            item["family"] = "retr33_grid"
        elif "exclusion" in item["path"]:
            item["family"] = "exclusion"
        elif "sizing" in item["path"]:
            item["family"] = "sizing"
        elif "shadow" in item["path"]:
            item["family"] = "shadow"
        elif any(word in item["path"] for word in ("filtro", "manual_filter")):
            item["family"] = "filter"
        elif "p1_" in item["path"]:
            item["family"] = "p1"
        elif "p2" in item["path"]:
            item["family"] = "p2"
        elif "excl_1200" in item["path"] or "excl_1130" in item["path"]:
            item["family"] = "exclusion"
        else:
            item["family"] = "other"
    return [item for item in found if item["path"] in by_path]


def task_state() -> dict:
    ps = (
        "$t=Get-ScheduledTask -TaskName '" + TASK + "' -ErrorAction SilentlyContinue;"
        "if($t){$i=Get-ScheduledTaskInfo -TaskName '" + TASK + "';"
        "[pscustomobject]@{state=[string]$t.State;last=[string]$i.LastRunTime;"
        "result=$i.LastTaskResult;next=[string]$i.NextRunTime}|ConvertTo-Json -Compress}"
    )
    try:
        out = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.strip()
        return json.loads(out) if out else {"state": "unknown"}
    except Exception as exc:  # noqa: BLE001
        return {"state": "unknown", "error": str(exc)}


def process_alive(pid: int) -> bool:
    try:
        tasklist = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True, timeout=15
        )
        return str(pid) in (tasklist.stdout or "")
    except Exception:  # noqa: BLE001
        return False


def line_count(path: Path) -> int:
    if not path.is_file():
        return 0
    with path.open("rb") as fh:
        return sum(1 for _ in fh)


def active_window() -> dict:
    root = ROOT / "data/forward/2026-12-01_p1_filter025"
    window = json.loads((root / "window.json").read_text(encoding="utf-8"))
    state_path = root / "autorun_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    log = root / "arms/treatment/logs/arm-treatment.log"
    text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
    expected_matches = re.findall(r"code_sha256 distinto: esperado ([0-9a-f]+)", text)
    actual_matches = re.findall(r"code_sha256 distinto: esperado [0-9a-f]+, actual ([0-9a-f]+)", text)
    files_matches = re.findall(r"code_files distinto: esperado (\d+), actual (\d+)", text)
    expected = expected_matches[-1] if expected_matches else None
    actual = actual_matches[-1] if actual_matches else None
    files = files_matches[-1] if files_matches else None
    return_codes = []
    autorun = root / "autorun.jsonl"
    if autorun.is_file():
        for line in autorun.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("event") == "PROCESS_EXIT":
                code = (event.get("detail") or {}).get("returncode")
                if code is not None:
                    return_codes.append(code)
    return {
        "window_id": window.get("window_id"),
        "path": rel(root),
        "sessions_target": window.get("sessions_target"),
        "created_at": window.get("created_at"),
        "start_date": window.get("start_date"),
        "control_config_file_sha256": window.get("arms", {}).get("control", {}).get("config_file_sha256"),
        "treatment_config_file_sha256": window.get("arms", {}).get("treatment", {}).get("config_file_sha256"),
        "autorun_state": state.get("status"),
        "autorun_pid": state.get("autorun_pid"),
        "autorun_pid_alive": process_alive(int(state["autorun_pid"])) if state.get("autorun_pid") else False,
        "process_exit_count": len(return_codes),
        "process_exit_returncodes": sorted(set(return_codes)),
        "signals_control": line_count(root / "arms/control/signals.jsonl"),
        "signals_treatment": line_count(root / "arms/treatment/signals.jsonl"),
        "ledger_control_events": line_count(root / "arms/control/ledger.jsonl"),
        "ledger_treatment_events": line_count(root / "arms/treatment/ledger.jsonl"),
        "capture_csv_rows": line_count(root / "capture/bars_forward.csv"),
        "capture_csv_bytes": (root / "capture/bars_forward.csv").stat().st_size
        if (root / "capture/bars_forward.csv").is_file()
        else 0,
        "code_expected": expected or window.get("arms", {}).get("control", {}).get("code_sha256"),
        "code_actual": actual,
        "code_files_expected": int(files[0]) if files else None,
        "code_files_actual": int(files[1]) if files else None,
        "integrity_fail": "FORWARD_INTEGRITY_FAIL" in text,
        "size_mb": round(sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) / 1024 / 1024, 1),
    }


def main() -> int:
    protocols = discover()
    active = active_window()
    p1_dd = ROOT / "data/forward/2026-12-01_p1_dd2000"
    p1_dd_window = json.loads((p1_dd / "window.json").read_text(encoding="utf-8"))
    dd_state = p1_dd / "autorun_state.json"
    p1_dd_data = {
        "window_id": p1_dd_window.get("window_id"),
        "path": rel(p1_dd),
        "sessions_target": p1_dd_window.get("sessions_target"),
        "created_at": p1_dd_window.get("created_at"),
        "start_date": p1_dd_window.get("start_date"),
        "note": p1_dd_window.get("note"),
        "autorun_state": json.loads(dd_state.read_text(encoding="utf-8")).get("status")
        if dd_state.is_file()
        else "no_state",
        "signals": line_count(p1_dd / "arms/control/signals.jsonl")
        + line_count(p1_dd / "arms/treatment/signals.jsonl"),
        "has_arms": (p1_dd / "arms").is_dir(),
        "size_mb": round(sum(p.stat().st_size for p in p1_dd.rglob("*") if p.is_file()) / 1024 / 1024, 2),
    }

    v3 = ROOT / "var/bot8765_dd_study/v3_20261206"
    preflight = json.loads((v3 / "PREFLIGHT_FINAL_V3_20261206.json").read_text(encoding="utf-8"))
    v3_info = {
        "path": rel(v3),
        "preflight_status": preflight.get("status"),
        "blocking": preflight.get("blocking"),
        "runs": len(list((v3 / "runs").glob("*"))) if (v3 / "runs").is_dir() else 0,
        "sessions_window": 162,
        "years_at_252": round(162 / 252, 2),
        "seal_30_30": True,
        "seal_source": "var/bot8765_dd_study/v3_20261206/INFORME_EJECUCION_V3_20261206.md:76",
        "not_a_forward": True,
    }

    validation = json.loads((ROOT / "reports/backtest/forward_validation.json").read_text(encoding="utf-8"))
    decision = validation.get("decision") or {}
    memo = (ROOT / "docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md").read_text(encoding="utf-8")
    memo_lines = [line for line in memo.splitlines() if "Veredicto" in line or "19,85" in line]
    family_5002_text = FAMILY_5002.read_text(encoding="utf-8")
    live = json.loads(LIVE_FILE.read_text(encoding="utf-8"))

    result = {
        "schema": "forward-decision-inventory-v2",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": "read-only; no cancela, no para procesos, no mueve archivos",
        "live_config": {
            "path": rel(LIVE_FILE),
            "sha256": sha256(LIVE_FILE),
            "max_contracts": live.get("risk", {}).get("max_contracts"),
            "max_sl_ticks": live.get("risk", {}).get("max_sl_ticks"),
            "setup_validity_minutes": live.get("strategy", {}).get("setup_validity_minutes"),
            "retest_tolerance_ticks": live.get("strategy", {}).get("retest_tolerance_ticks"),
            "tp_rr": live.get("strategy", {}).get("tp_rr"),
            "fill_model": live.get("execution", {}).get("fill_model"),
        },
        "counts": {
            "protocol_locks": len(protocols),
            "docs_locks": sum(1 for p in protocols if p["path"].startswith("docs/")),
            "reports_locks": sum(1 for p in protocols if p["path"].startswith("reports/")),
            "can_execute_true": sum(1 for p in protocols if p["can_execute"] is True),
            "superseded": sum(1 for p in protocols if p["verdict"] == "superseded"),
            "live_relevant": sum(1 for p in protocols if p["live_relevant"]),
            "key_candidates": sum(1 for p in protocols if p["verdict"] == "only_reopenable_candidate"),
            "real_windows": 2,
        },
        "protocols": protocols,
        "family_5002": {
            "path": rel(FAMILY_5002),
            "sha256": sha256(FAMILY_5002),
            "sessions": 5002,
            "years_at_252": round(5002 / 252, 2),
            "can_execute": False,
            "text_mentions_can_execute_false": "can_execute=false" in family_5002_text,
            "note": "R33 vs R30; memo de potencia lo rechaza; no es el diseno 3-brazos de 742.",
        },
        "windows": {"active_p1_filter025": active, "p1_dd2000": p1_dd_data},
        "v3": v3_info,
        "forward_validation": {
            "path": "reports/backtest/forward_validation.json",
            "sha256": sha256(ROOT / "reports/backtest/forward_validation.json"),
            "status": validation.get("status"),
            "decision": decision.get("kind"),
            "current_profile": decision.get("current_profile"),
            "current_profile_sha256": decision.get("current_profile_sha256"),
            "adopted_candidate": decision.get("adopted_candidate"),
            "note": "Evalua data/config.json 10/300/210/24 TP3, no la viva 8/300 TP2.",
        },
        "power_memo": {
            "path": "docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md",
            "sha256": sha256(ROOT / "docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md"),
            "verdict_lines": memo_lines,
        },
        "scheduled_task": {"name": TASK, **task_state()},
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        try:
            previous = json.loads(OUT.read_text(encoding="utf-8"))
            if previous.get("generated_at") and previous.get("schema") == result["schema"]:
                result["generated_at"] = previous["generated_at"]
        except (OSError, ValueError):
            pass
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["counts"], ensure_ascii=False, indent=2))
    print("wrote", rel(OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
