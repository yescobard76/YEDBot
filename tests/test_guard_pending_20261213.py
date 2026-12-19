"""Guard de sesión para pending_entry y sanidad de las 244 operaciones."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "var/arreglo_fill/guard_probe.py"
PATCHES = [
    ROOT / "var/arreglo_fill/next_open.patch",
    ROOT / "var/arreglo_fill/pending_guard.patch",
]
SANITY = ROOT / "var/arreglo_fill/sanity_guard_244.json"
PROTOCOL = ROOT / "var/arreglo_fill/PROTOCOLO_REINICIO_FORWARD.md"


def load_probe():
    spec = importlib.util.spec_from_file_location("guard_probe_test", PROBE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_guard_verde_en_motor_vivo():
    """Tras aplicar el parche, el motor vivo cancela la orden pendiente."""
    probe = load_probe()
    assert probe.run_day_change(probe.TradingEngine) == (1, True, True)
    assert probe.run_close(probe.TradingEngine) == (1, True, True)


def test_parches_aplicados_y_reversibles():
    assert len(PATCHES) == 2
    assert sha256(PATCHES[0]) == "6b27c45781ed4a24363bcad04d0ec2c871e9cf68a761b334c83eb35deffd4ee6"
    assert sha256(PATCHES[1]) == "f22a30c2dd1cbb3482c6f8569aa7ac7c594d2bbbbb4a3f57275d3a00f078f573"
    engine = (ROOT / "server/engine.py").read_text(encoding="utf-8")
    assert 'cancel_all("Cambio de sesión")' in engine
    assert engine.count("_cancel_pending_at_session_close") >= 2
    # Ya están aplicados: el sentido directo no aplica y el inverso sí.
    direct = subprocess.run(
        ["git", "apply", "--check", *[str(p.relative_to(ROOT)) for p in PATCHES]],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert direct.returncode != 0
    reverse = subprocess.run(
        ["git", "apply", "-R", "--check", *[str(p.relative_to(ROOT)) for p in reversed(PATCHES)]],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert reverse.returncode == 0, reverse.stderr
    config = (ROOT / "profiles/live_8765/config.json").read_text(encoding="utf-8")
    assert '"fill_model": "next_open"' in config
    assert sha256(ROOT / "profiles/live_8765/config.json") == (
        "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    )


def test_sanidad_244():
    data = json.loads(SANITY.read_text(encoding="utf-8"))
    counts = data["counts"]
    assert counts["n"] == 244
    assert counts["cross_day"] == 0
    assert counts["entry_at_or_after_1555"] == 0
    assert counts["outside_trade_window"] == 0
    assert counts["outside_rth"] == 0
    assert counts["delayed_gt_5m"] == 51
    assert data["touched_by_session_edge"]["count"] == 0
    assert data["pending_entry_at_close"]["observable_in_book"] == 0


def test_protocolo_corte():
    text = PROTOCOL.read_text(encoding="utf-8")
    assert "2026-12-14T02:10:00Z" in text
    assert "pre-arreglo" in text
    assert "No se filtra por `entry_ts`" in text
    assert "rowid >" in text
    assert "No se debe calcular un PF" in text
