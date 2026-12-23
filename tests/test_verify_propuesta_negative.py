"""Prueba negativa del verificador de la propuesta del 8765.

Copia artefactos a una carpeta temporal, altera una sola cifra en la copia del
JSON de métricas y otra en la copia del Markdown, y comprueba que el verificador
falla en cada caso. Los artefactos originales, la config viva, la DB y los datos
no se escriben.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports/propuesta_mejoras_8765_20261202"
VERIFIER = REPORT_DIR / "verify_propuesta_20261202.py"
REPORT = REPORT_DIR / "PROPUESTA_MEJORAS_8765_20261202.md"
METRICS = REPORT_DIR / "proposal_metrics_20261202.json"
REPLAY = REPORT_DIR / "replay_recheck_20261202.json"
HISTORICAL_CONFIG_SHA = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"


def _historical_inputs_present() -> bool:
    if not (VERIFIER.is_file() and METRICS.is_file() and REPLAY.is_file()):
        return False
    if not (ROOT / "profiles/live_8765/yedbot.db").is_file():
        return False
    if not (ROOT / "data/bars.csv").is_file():
        return False
    config = ROOT / "profiles/live_8765/config.json"
    if not config.is_file():
        return False
    return hashlib.sha256(config.read_bytes()).hexdigest() == HISTORICAL_CONFIG_SHA


pytestmark = pytest.mark.skipif(
    not _historical_inputs_present(),
    reason="historical verifier needs the 2026-12-02 config, DB and data",
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_verifier():
    """Carga el verificador sin dejar __pycache__ en el directorio del informe."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(
        "verify_propuesta_negative_target", VERIFIER
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"no se pudo cargar {VERIFIER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(verifier) -> tuple[int, set[str]]:
    """Ejecuta el verificador con su lista de checks limpia y sin proceso vivo."""
    verifier.checks = []
    with contextlib.redirect_stdout(io.StringIO()):
        code = verifier.main()
    failed = {name for name, ok, _detail in verifier.checks if not ok}
    return code, failed


def test_verifier_rejects_tampered_metrics_copy(tmp_path, monkeypatch) -> None:
    assert VERIFIER.is_file()
    assert METRICS.is_file()
    assert REPLAY.is_file()

    verifier = load_verifier()
    # La prueba no debe depender de que el 8765 esté levantado en el runner.
    monkeypatch.setattr(verifier, "process_checks", lambda: None)

    protected = [
        verifier.REPORT,
        verifier.METRICS,
        verifier.CONFIG,
        verifier.DB,
        verifier.DATA,
    ]
    before = {path: sha(path) for path in protected}

    # Baseline: con los artefactos originales el verificador pasa.
    baseline_code, baseline_failed = run(verifier)
    assert baseline_code == 0, f"baseline falló: {sorted(baseline_failed)}"

    # Copia de artefactos a una carpeta temporal. Solo se muta la copia.
    copies = tmp_path / "artifacts"
    copies.mkdir()
    metrics_copy = copies / METRICS.name
    replay_copy = copies / REPLAY.name
    shutil.copy2(METRICS, metrics_copy)
    shutil.copy2(REPLAY, replay_copy)
    assert metrics_copy.is_file() and replay_copy.is_file()

    payload = json.loads(metrics_copy.read_text(encoding="utf-8"))
    retr30 = next(p for p in payload["proposals"] if p["id"] == "retr30")
    original_net = retr30["all_records"]["net"]
    retr30["all_records"]["net"] = float(original_net) + 1.0
    metrics_copy.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(verifier, "METRICS", metrics_copy)
    tampered_code, tampered_failed = run(verifier)

    assert tampered_code == 1
    assert "proposals.retr30.net" in tampered_failed
    assert metrics_copy != METRICS
    assert metrics_copy.is_file()

    # La mutación no puede haber tocado los originales.
    after = {path: sha(path) for path in protected}
    assert after == before


def test_verifier_rejects_tampered_markdown_copy(tmp_path, monkeypatch) -> None:
    assert VERIFIER.is_file()
    assert REPORT.is_file()

    verifier = load_verifier()
    monkeypatch.setattr(verifier, "process_checks", lambda: None)
    original_sha = sha(REPORT)

    baseline_code, baseline_failed = run(verifier)
    assert baseline_code == 0, f"baseline falló: {sorted(baseline_failed)}"

    markdown_copy = tmp_path / REPORT.name
    shutil.copy2(REPORT, markdown_copy)
    text = markdown_copy.read_text(encoding="utf-8")
    old = "4.291,10"
    new = "4.291,11"
    assert old in text
    markdown_copy.write_text(text.replace(old, new), encoding="utf-8")
    assert old not in markdown_copy.read_text(encoding="utf-8")

    monkeypatch.setattr(verifier, "REPORT", markdown_copy)
    tampered_code, tampered_failed = run(verifier)

    assert tampered_code == 1
    assert "doc.contains:4.291,10" in tampered_failed
    assert markdown_copy != REPORT
    assert markdown_copy.is_file()
    assert sha(REPORT) == original_sha
