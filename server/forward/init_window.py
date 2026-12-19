"""Crea una ventana forward y sus snapshots T0 inmutables."""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from .identity import init_arm, now_utc
from .paths import ARM_PORTS, arm_dir, window_dir

WINDOW_SCHEMA = "forward-window-v1"
FILL_MODELS = frozenset({"next_open", "signal_price"})


def _common_overrides(window_id: str, *, kind: str) -> dict:
    return {
        "mode": "paper",
        "feed": {
            "provider": "csv",
            "csv_path": f"data/forward/{window_id}/capture/bars_forward.csv",
            "series_mode": "raw",
            "exclude_roll_sessions": True,
            "loop_sessions": False,
            "replay_speed": 1.0,
            "start_date": "",
            # El guard forward es exclusivo de las ventanas de tipo forward.
            # En harness/backtest debe quedar apagado aunque la config base lo
            # traiga activado.
            "forward_window": kind == "forward",
        },
        "live": {"live_enabled": False},
    }


def _deep_merge(base: dict, patch: Mapping[str, Any]) -> dict:
    for key, value in patch.items():
        if isinstance(value, Mapping) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = deepcopy(value)
    return base


def _parse_pairs(raw: str, label: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in (raw or "").split(","):
        text = item.strip()
        if not text:
            continue
        if "=" not in text:
            raise ValueError(f"{label} debe ser brazo=valor: {text!r}")
        arm, value = (part.strip() for part in text.split("=", 1))
        if not arm or not value:
            raise ValueError(f"{label} debe ser brazo=valor: {text!r}")
        result[arm] = value
    return result


def parse_arm_overrides(raw: str) -> dict[str, dict[str, Any]]:
    """Parsea ``{"retr33": {"strategy": {...}}}`` para un brazo concreto."""
    if not (raw or "").strip():
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"--arm-overrides no es JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("--arm-overrides debe ser un objeto JSON")
    parsed: dict[str, dict[str, Any]] = {}
    for arm, patch in value.items():
        if not isinstance(arm, str) or not isinstance(patch, dict):
            raise ValueError(
                "--arm-overrides debe mapear brazo -> objeto de overrides"
            )
        parsed[arm.strip().lower()] = patch
    return parsed


def create_window(
    *,
    window_id: str,
    kind: str,
    arms: list[str],
    base_config: str,
    note: str = "",
    start_date: str = "2026-12-01",
    sessions_target: int = 378,
    preserve_risk: bool = True,
    arm_fill_models: Mapping[str, str] | None = None,
    arm_configs: Mapping[str, str] | None = None,
    arm_overrides: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict:
    root = window_dir(window_id)
    if root.exists():
        raise FileExistsError(f"la ventana ya existe: {root}")

    arms = [str(arm).strip().lower() for arm in arms]
    unknown = [arm for arm in arms if arm not in ARM_PORTS]
    if unknown:
        raise ValueError(f"brazos no soportados: {', '.join(unknown)}")
    if len(set(arms)) != len(arms):
        raise ValueError("hay brazos repetidos")

    fills = {str(k).strip().lower(): str(v).strip() for k, v in (arm_fill_models or {}).items()}
    for arm, model in fills.items():
        if arm not in arms:
            raise ValueError(f"fill para un brazo no incluido: {arm}")
        if model not in FILL_MODELS:
            raise ValueError(f"fill_model inválido para {arm}: {model!r}")
    configs = {str(k).strip().lower(): str(v) for k, v in (arm_configs or {}).items()}
    patches = {str(k).strip().lower(): v for k, v in (arm_overrides or {}).items()}
    for arm in list(configs) + list(patches):
        if arm not in arms:
            raise ValueError(f"override para un brazo no incluido: {arm}")

    root.mkdir(parents=True, exist_ok=False)

    arm_meta: dict[str, dict] = {}
    for arm in arms:
        overrides = _common_overrides(window_id, kind=kind)
        if arm in fills:
            overrides["execution"] = {"fill_model": fills[arm]}
        if arm in patches:
            _deep_merge(overrides, patches[arm])
        snapshot = init_arm(
            window_id=window_id,
            arm=arm,
            base_config_path=configs.get(arm, base_config),
            overrides=overrides,
            port=ARM_PORTS[arm],
            kind=kind,
            note=note,
        )
        arm_path = arm_dir(window_id, arm)
        for name in ("sessions", "logs"):
            (arm_path / name).mkdir(parents=True, exist_ok=True)
        (arm_path / "signals.jsonl").touch()
        arm_meta[arm] = {
            "port": ARM_PORTS[arm],
            "profile_dir": f"arms/{arm}/profile",
            "fill_model": fills.get(arm),
            "config_file_sha256": snapshot["config_file_sha256"],
            "code_sha256": snapshot["code_sha256"],
        }

    window = {
        "schema": WINDOW_SCHEMA,
        "window_id": window_id,
        "kind": kind,
        "created_at": now_utc(),
        "start_date": start_date,
        "sessions_target": sessions_target,
        "note": note,
        "holdout_used": False,
        "preserve_risk": bool(preserve_risk),
        "feed": f"data/forward/{window_id}/capture/bars_forward.csv",
        "fill_models": fills,
        "arms": arm_meta,
    }
    (root / "window.json").write_text(
        json.dumps(window, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return window


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crea una ventana forward aislada (T0).")
    parser.add_argument("--window-id", required=True)
    parser.add_argument("--kind", default="harness", choices=["harness", "forward"])
    parser.add_argument("--arms", default="control,treatment")
    parser.add_argument(
        "--base-config",
        default="profiles/p2_freq/config.json",
        help="Config base de solo lectura; nunca se modifica.",
    )
    parser.add_argument("--start-date", default="2026-12-01")
    parser.add_argument("--sessions-target", type=int, default=378)
    parser.add_argument(
        "--preserve-risk",
        action="store_true",
        help=(
            "Conserva max_contracts, max_sl_ticks y min_stop_or_ratio del perfil "
            "base; no inyecta 5/200/0,25. El riesgo nunca se reescribe."
        ),
    )
    parser.add_argument(
        "--arm-fill-model",
        default="",
        help="Fill por brazo, p. ej. retr33=next_open,retr34=next_open,retr30=next_open.",
    )
    parser.add_argument(
        "--arm-config",
        default="",
        help="Config base por brazo: retr33=ruta/config.json,retr34=...",
    )
    parser.add_argument(
        "--arm-overrides",
        default="",
        help=(
            "Overrides JSON por brazo; p. ej. "
            "'{\"retr33\":{\"strategy\":{\"or_retracement_pct\":0.33}}}'."
        ),
    )
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)

    arms = [item.strip() for item in args.arms.split(",") if item.strip()]
    try:
        fills = _parse_pairs(args.arm_fill_model, "--arm-fill-model")
        configs = _parse_pairs(args.arm_config, "--arm-config")
        patches = parse_arm_overrides(args.arm_overrides)
        window = create_window(
            window_id=args.window_id,
            kind=args.kind,
            arms=arms,
            base_config=args.base_config,
            note=args.note,
            start_date=args.start_date,
            sessions_target=args.sessions_target,
            preserve_risk=args.preserve_risk,
            arm_fill_models=fills,
            arm_configs=configs,
            arm_overrides=patches,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"FORWARD_INIT_FAIL: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(window, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
