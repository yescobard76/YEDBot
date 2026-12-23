#!/usr/bin/env python3
"""Re-ejecuta el análisis de mejoras sobre el replay congelado del 8765.

Sin argumentos reutiliza el bruto congelado y escribe ``replay_recheck_20261202.json``.
Con un argumento valida ese JSON ya existente, sin regenerarlo ni tocar el 8765.
No abre la DB, no llama a la API y no escribe config.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT / "reports/reprice_fill_audit_20261201/improvements_next_open_20261201.py"
OUT = HERE / "replay_recheck_20261202.json"


def load_source():
    spec = importlib.util.spec_from_file_location("improvements_recheck_20261202", SOURCE)
    if spec is None or spec.loader is None:
        raise SystemExit(f"no se pudo cargar {SOURCE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def close(value: float, expected: float, tol: float = 0.001) -> bool:
    return abs(float(value) - float(expected)) <= tol


def validate(path: Path) -> tuple[dict, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    lock = data["lock"]
    variants = data["variants"]
    checks = {
        "lock_trades_72": lock["trades"] == 72,
        "lock_net_1481_62": close(lock["net"], 1481.62),
        "lock_dd_2054_46": close(lock["dd"], 2054.46),
        "retr30_net_4291_10": close(variants["retr30"]["net"], 4291.10),
        "retr30_delta_2809_48": close(variants["retr30"]["delta_vs_lock"]["net"], 2809.48),
        "retr30_p_01396": close(variants["retr30"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"], 0.1396, 1e-9),
        "excl_net_2862_74": close(variants["excl_1130"]["net"], 2862.74),
        "tp30_net_3518_16": close(variants["tp30"]["net"], 3518.16),
        "mc5_net_1500_24": close(variants["mc5"]["net"], 1500.24),
        "lock_pf_1_17": close(lock["pf"], 1.17),
        "lock_fees_262_88": close(lock["fees"], 262.88),
        "original_net_661_44": close(lock["original_net"], 661.44),
        "allin_net_955_12": close(lock["allin_net"], 955.12),
    }
    failed = [name for name, ok in checks.items() if not ok]
    summary = {
        "out": str(path),
        "checks": f"{len(checks) - len(failed)}/{len(checks)}",
        "lock": lock,
        "retr30": {
            "net": variants["retr30"]["net"],
            "delta": variants["retr30"]["delta_vs_lock"]["net"],
            "dd": variants["retr30"]["dd"],
            "p": variants["retr30"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"],
        },
        "excl_1130": {
            "net": variants["excl_1130"]["net"],
            "delta": variants["excl_1130"]["delta_vs_lock"]["net"],
            "dd": variants["excl_1130"]["dd"],
            "p": variants["excl_1130"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"],
        },
        "tp30": {
            "net": variants["tp30"]["net"],
            "delta": variants["tp30"]["delta_vs_lock"]["net"],
            "p": variants["tp30"]["bootstrap_vs_lock"]["bootstrap"]["p_two_sided"],
        },
        "failed": failed,
    }
    return summary, failed


def main() -> int:
    if len(sys.argv) > 1:
        summary, failed = validate(Path(sys.argv[1]))
    else:
        module = load_source()
        module.RESULT = OUT
        with contextlib.redirect_stdout(io.StringIO()):
            rc = module.main()
        if rc != 0:
            return rc
        summary, failed = validate(OUT)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if failed:
        print("FAIL " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
