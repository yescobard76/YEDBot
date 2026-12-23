"""Tests del bloqueo de entradas 10:30-11:00 y 12:30-13:00 ET.

Cubren el sello, los limites semiabiertos, la clasificacion, la inmovilidad de
las operaciones abiertas antes del bloqueo, el control aleatorio y el verificador.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/bloqueo_ventanas/verify_bloqueo_ventanas.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("bloqueo_verify_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not verify.DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def ts(hour: int, minute: int, second: int = 0) -> int:
    return int(datetime(2023, 6, 1, hour, minute, second, tzinfo=verify.ET).timestamp())


def test_preregistro_sellado():
    assert verify.sha256(verify.PRE) == "c37874a2e76e51a0a8a447e165caefda06cf65faf504d21321153f9b2216e43e"


def test_hashes_de_entrada():
    assert verify.sha256(verify.LIVE) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    assert verify.sha256(verify.REF) == "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"


@needs_data
def test_data_hash_matches():
    assert verify.sha256(verify.DATA) == "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"


def test_limites_semiabiertos():
    assert verify.label_of(ts(10, 29, 59)) is None
    assert verify.label_of(ts(10, 30, 0)) == "10:30-11:00"
    assert verify.label_of(ts(10, 45, 0)) == "10:30-11:00"
    assert verify.label_of(ts(10, 59, 59)) == "10:30-11:00"
    assert verify.label_of(ts(11, 0, 0)) is None
    assert verify.label_of(ts(12, 29, 59)) is None
    assert verify.label_of(ts(12, 30, 0)) == "12:30-13:00"
    assert verify.label_of(ts(12, 45, 0)) == "12:30-13:00"
    assert verify.label_of(ts(12, 59, 59)) == "12:30-13:00"
    assert verify.label_of(ts(13, 0, 0)) is None
    assert verify.label_of(ts(15, 45, 0)) is None


def test_clasificacion_y_conteos():
    payload = json.loads(verify.RESULTS.read_text(encoding="utf-8"))
    rows = verify.load_rows(verify.TRADES["MNQ"])
    blocked = [row for row in rows if row["blocked"]]
    assert len(rows) == 297
    assert payload["counts"]["blocked"] == len(blocked)
    assert payload["counts"]["by_window"]["10:30-11:00"] == sum(
        1 for row in blocked if row["block_window"] == "10:30-11:00"
    )
    assert payload["counts"]["by_window"]["12:30-13:00"] == sum(
        1 for row in blocked if row["block_window"] == "12:30-13:00"
    )
    assert abs(payload["counts"]["pct"] - len(blocked) / 297 * 100) < 1e-9


def test_operaciones_abiertas_antes_del_bloqueo_intactas():
    """Una entrada anterior al bloqueo no cambia: ni stop, ni objetivo, ni salida."""
    with verify.REF.open(newline="", encoding="utf-8") as handle:
        refs = {row["signal_id"]: row for row in csv.DictReader(handle)}
    rows = verify.load_rows(verify.TRADES["MNQ"])
    early = [row for row in rows if verify.minute_of(row["entry_ts"]) < 630]
    assert early
    for row in early:
        other = refs[row["signal_id"]]
        assert row["stop"] == float(other["stop"])
        assert row["target"] == float(other["target"])
        assert row["exit_ts"] == int(other["exit_ts"])
        assert row["exit_reason"] == other["exit_reason"]
        assert row["net"] == float(other["net"])


def test_control_reproducible():
    rows = verify.load_rows(verify.TRADES["MNQ"])
    first = verify.control(rows)
    second = verify.control(rows)
    assert first == second
    assert first["target"] == json.loads(verify.RESULTS.read_text(encoding="utf-8"))["counts"]["blocked"]
    assert 0.0 <= first["percentile"] <= 100.0
    assert first["valid_pairs"] > 0


def test_informe_con_tabla_completa():
    text = verify.REPORT.read_text(encoding="utf-8")
    assert "10:30–11:00" in text and "12:30–13:00" in text
    assert "in-sample" in text
    assert text.count("\n| ") >= 297


@needs_data
def test_verificador_independiente_completo():
    assert verify.main() == 0
