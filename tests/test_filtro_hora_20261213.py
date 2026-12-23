"""Tests del filtro de hora con split temporal: sello, split, puerta y verificación."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/filtro_hora/verify_filtro_hora.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("filtro_hora_verify_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not (verify.DATA.is_file() and verify.BARS.is_file()),
    reason="needs local real market data (data/real and var/tp2_vs_tp3/bars_usadas.csv)",
)


def test_preregistro_sellado():
    assert verify.sha256(verify.PRE) == "6e34ae9523bfe6b84578e9674538463eccfce4c7bda871f3af4407f76ace0dd4"


def test_hashes_de_entrada():
    assert verify.sha256(verify.SOURCE) == "5edd272ad7f33bcb9f2cdbaf59714d626a5a43c2f9562362c343263c56b388d6"
    assert verify.sha256(verify.SCAN) == "9a6fad3ff20a4517df5fe126881fe4274c630bb30fa5cfc29ff2b1c750dda6ce"
    assert verify.sha256(verify.LIVE) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


@needs_data
def test_bars_and_data_hashes():
    assert verify.sha256(verify.BARS) == "4f38f52778999642f7ff1766be716da6674a2155f7f97fb1b5632406fc2db192"
    assert verify.sha256(verify.DATA) == "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"


def test_split_y_variantes():
    path = ROOT / "var/filtro_hora/trades_filtro.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 298
    assert sum(1 for row in rows if row["half"] == "adjustment") == 213
    assert sum(1 for row in rows if row["half"] == "blind") == 83
    assert sum(1 for row in rows if row["half"] == "gap") == 2
    assert sum(1 for row in rows if row["half"] != "gap") == 296
    for row in rows:
        hour = int(row["signal_hour"])
        if row["half"] == "gap":
            assert row["in_total"] == "0"
        else:
            assert row["in_total"] == "1"
            assert row["in_a"] == ("1" if hour in (13, 14) else "0")
            assert row["in_b"] == ("1" if hour in (13, 14, 15) else "0")


def test_seleccion_y_puerta():
    path = ROOT / "var/filtro_hora/resultados.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["selection"]["chosen"] == "b"
    assert payload["blind_gate"]["selected"] == "b"
    assert payload["blind_gate"]["ops"] == 21
    assert payload["blind_gate"]["sample_ok"] is False
    assert payload["blind_gate"]["pf_ok"] is True
    assert payload["blind_gate"]["confirmed"] is False
    assert payload["blind_gate"]["verdict"] == "falta de muestra; no aprobado"
    assert payload["surviving_arm"] == "baseline"
    assert payload["split"]["total_evaluated"] == 296
    assert payload["split"]["gap"]["ops"] == 2


@needs_data
def test_verificador_independiente_completo():
    assert verify.main() == 0
