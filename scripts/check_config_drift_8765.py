"""Chequeo read-only de drift de la config del 8765.

Compara tres vistas:
1. `GET /api/config.settings` del proceso vivo (solo GET, sin POST);
2. `profiles/live_8765/config.json` (bytes y objeto canonico);
3. `data/config.json` (snapshot historico, solo informativo).

Fija los hashes esperados de la config viva (`1b981d24...` de archivo y
`479d9e35...` canonico) y devuelve un codigo de salida util como gate:

    0  OK: API == archivo vivo y ambos coinciden con los hashes fijados
    1  DRIFT: cualquier diferencia entre API, archivo o hashes fijados
    2  NO_VERIFICABLE: la API no responde o el payload no es valido

No escribe config, no abre la DB, no reinicia el proceso y no ejecuta runs.

Uso:
    python scripts/check_config_drift_8765.py
    python scripts/check_config_drift_8765.py --json
    python scripts/check_config_drift_8765.py --offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LIVE = ROOT / "profiles/live_8765/config.json"
DATA_CONFIG = ROOT / "data/config.json"
DEFAULT_API = "http://127.0.0.1:8765"
PINNED_FILE_SHA256 = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
PINNED_CANONICAL_SHA256 = "479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8"
LIVE_KEYS_EXPECTED_DIFF_VS_DATA = 5

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical(payload: dict[str, Any]) -> str:
    from server.config import Settings
    from server.experiments import config_sha256

    return config_sha256(Settings.model_validate(payload))


def fetch_settings(base: str, timeout: float = 5.0) -> tuple[dict[str, Any] | None, str | None]:
    try:
        with urllib.request.urlopen(base + "/api/config", timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        settings = payload.get("settings")
        if not isinstance(settings, dict):
            return None, "respuesta sin objeto settings"
        return settings, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return None, f"{type(exc).__name__}: {exc}"


def flatten(payload: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(payload, dict):
        for key, value in payload.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    else:
        out[prefix] = payload
    return out


def diff(left: dict[str, Any], right: dict[str, Any]) -> list[dict[str, Any]]:
    a, b = flatten(left), flatten(right)
    return [
        {"path": key, "left": a.get(key, "<ausente>"), "right": b.get(key, "<ausente>")}
        for key in sorted(set(a) | set(b))
        if a.get(key) != b.get(key)
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="salida machine-readable")
    parser.add_argument("--offline", action="store_true", help="no llama a la API")
    parser.add_argument("--api", default=DEFAULT_API, help="origen del 8765")
    args = parser.parse_args()
    api_base = args.api.rstrip("/")

    file_sha = sha256_file(LIVE)
    live_payload = json.loads(LIVE.read_text(encoding="utf-8"))
    live_canonical = canonical(live_payload)

    data_payload = json.loads(DATA_CONFIG.read_text(encoding="utf-8"))
    data_canonical = canonical(data_payload)
    live_vs_data = diff(live_payload, data_payload)

    api_settings: dict[str, Any] | None = None
    api_error: str | None = None
    api_canonical: str | None = None
    api_vs_live: list[dict[str, Any]] | None = None
    if not args.offline:
        api_settings, api_error = fetch_settings(api_base)
        if api_settings is not None:
            api_canonical = canonical(api_settings)
            api_vs_live = diff(api_settings, live_payload)

    checks = {
        "file_hash_pinned": file_sha == PINNED_FILE_SHA256,
        "canonical_pinned": live_canonical == PINNED_CANONICAL_SHA256,
        "api_reachable": api_settings is not None,
        "api_equals_file": api_settings is not None and api_vs_live == [],
        "api_canonical_pinned": api_canonical == PINNED_CANONICAL_SHA256,
    }
    # data/config.json es un snapshot historico: se informa, no invalida.
    informational = {
        "live_vs_data_diff_count": len(live_vs_data),
        "live_vs_data_expected_count": LIVE_KEYS_EXPECTED_DIFF_VS_DATA,
        "live_vs_data_matches_baseline": len(live_vs_data) == LIVE_KEYS_EXPECTED_DIFF_VS_DATA,
    }

    drift_reasons: list[str] = []
    if not checks["file_hash_pinned"]:
        drift_reasons.append("hash de archivo distinto de 1b981d24")
    if not checks["canonical_pinned"]:
        drift_reasons.append("hash canonico distinto de 479d9e35")
    if api_settings is not None and api_vs_live:
        drift_reasons.append(f"API y archivo difieren en {len(api_vs_live)} claves")
    if api_settings is not None and not checks["api_canonical_pinned"]:
        drift_reasons.append("canonico de la API distinto del fijado")
    if api_error is not None:
        drift_reasons.append(f"API no verificable: {api_error}")

    if drift_reasons:
        status = "DRIFT" if (api_settings is not None or args.offline) else "NO_VERIFICABLE"
        exit_code = 1 if (api_settings is not None or args.offline) else 2
    else:
        status = "OK_OFFLINE" if args.offline else "OK"
        exit_code = 0

    payload = {
        "status": status,
        "exit_code": exit_code,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "api": api_base,
        "pinned": {
            "file_sha256": PINNED_FILE_SHA256,
            "canonical_sha256": PINNED_CANONICAL_SHA256,
        },
        "live_file": {
            "path": str(LIVE.relative_to(ROOT)).replace("\\", "/"),
            "sha256": file_sha,
            "canonical_sha256": live_canonical,
        },
        "api_view": {
            "reachable": api_settings is not None,
            "error": api_error,
            "canonical_sha256": api_canonical,
            "diff_vs_file": api_vs_live,
        },
        "data_config": {
            "path": str(DATA_CONFIG.relative_to(ROOT)).replace("\\", "/"),
            "canonical_sha256": data_canonical,
            "diff_vs_live": live_vs_data,
        },
        "checks": checks,
        "informational": informational,
        "drift_reasons": drift_reasons,
        "constraints": {
            "read_only": True,
            "post_sent": False,
            "config_written": False,
            "db_opened": False,
            "process_restarted": False,
            "run_executed": False,
        },
    }

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"estado: {status} (exit {exit_code})")
        print(f"archivo vivo: {file_sha}  canonico {live_canonical}")
        if args.offline:
            print("API: omitida (--offline)")
        else:
            print(f"API: {'sin respuesta: ' + str(api_error) if api_settings is None else 'ok'}")
        if api_vs_live:
            print(f"drift API vs archivo: {len(api_vs_live)} claves")
            for row in api_vs_live:
                print(f"  {row['path']}: API={row['left']!r} archivo={row['right']!r}")
        print(
            "data/config.json: "
            f"{len(live_vs_data)} diferencias vs vivo "
            f"(baseline esperado {LIVE_KEYS_EXPECTED_DIFF_VS_DATA})"
        )
        for row in live_vs_data:
            print(f"  {row['path']}: vivo={row['left']!r} data={row['right']!r}")
        if drift_reasons:
            print("motivos: " + "; ".join(drift_reasons))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
