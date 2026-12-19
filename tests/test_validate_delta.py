"""Pruebas mínimas de validate_delta: coste y variantes extra por régimen.

No leen datos de mercado, no ejecutan backtests y no tocan config, DB, 8765 ni H1.
"""

from __future__ import annotations

import json
import sys

import pytest

import research.validate_delta as validate_delta


def _trade(pnl: float, session: str, ts: int) -> dict:
    return {
        "pnl": pnl,
        "entry_ts": ts,
        "exit_ts": ts + 60,
        "direction": "long",
        "duration_sec": 60,
        "fees": 0.0,
        "window": "W1",
        "session": session,
        "r_multiple": pnl / 100.0,
    }


def _dump(
    path,
    *,
    dump_id: str,
    cost_mult: int,
    trades: list[dict],
    net: float,
    patch: dict,
    config_sha: str,
) -> None:
    path.write_text(
        json.dumps(
            {
                "id": dump_id,
                "patch": patch,
                "cost_mult": cost_mult,
                "config_sha256": config_sha,
                "aggregate": {
                    "trades": len(trades),
                    "net": net,
                    "pf": 1.0,
                    "dd": 0.0,
                    "rdd": 0.0,
                    "avg_r": 0.0,
                },
                "trades": trades,
            }
        ),
        encoding="utf-8",
    )


def test_dump_rejects_mult_outside_1_and_2(monkeypatch, tmp_path) -> None:
    out = tmp_path / "unused.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_delta.py",
            "dump",
            "--id",
            "manual_base",
            "--out",
            str(out),
            "--mult",
            "3",
        ],
    )

    with pytest.raises(SystemExit) as exc_info:
        validate_delta.main()

    assert exc_info.value.code == 2
    with pytest.raises(SystemExit, match="multiplicador"):
        validate_delta.cost_patch(3)


def test_analyze_pairs_bases_per_regime_and_omits_extra_x2_from_1x(tmp_path) -> None:
    config_sha = "a" * 64
    base_x1_path = tmp_path / "base_x1.json"
    base_x2_path = tmp_path / "base_x2.json"
    extra_x2_path = tmp_path / "extra_x2.json"
    out_path = tmp_path / "analysis.json"
    base_x1_trade = _trade(10.0, "2025-01-02", 1_700_000_000)
    base_x2_trade = _trade(0.0, "2025-01-02", 1_700_000_000)
    extra_trades = [
        _trade(40.0, "2025-01-02", 1_700_000_100),
        _trade(60.0, "2025-01-03", 1_700_000_200),
    ]

    _dump(
        base_x1_path,
        dump_id="manual_base",
        cost_mult=1,
        trades=[base_x1_trade],
        net=10.0,
        patch={},
        config_sha=config_sha,
    )
    _dump(
        base_x2_path,
        dump_id="manual_base",
        cost_mult=2,
        trades=[base_x2_trade],
        net=0.0,
        patch={},
        config_sha=config_sha,
    )
    _dump(
        extra_x2_path,
        dump_id="extra_x2",
        cost_mult=2,
        trades=extra_trades,
        net=100.0,
        patch={"risk": {"min_stop_or_ratio": 0.25}},
        config_sha=config_sha,
    )

    assert (
        validate_delta.cmd_analyze(
            out_path,
            [base_x1_path, base_x2_path, extra_x2_path],
            config_sha,
            None,
        )
        == 0
    )
    result = json.loads(out_path.read_text(encoding="utf-8"))

    # Cada régimen usa su propia base: x1 no hereda la base de x2.
    assert set(result["regimes"]) == {"x1", "x2"}
    assert result["regimes"]["x1"]["cost_mult"] == 1
    assert result["regimes"]["x1"]["base"]["net"] == 10.0
    assert result["regimes"]["x2"]["cost_mult"] == 2
    assert result["regimes"]["x2"]["base"]["net"] == 0.0

    # extra_x2 solo existe a 2x: a 1x no hay resultados que analizar.
    assert result["regimes"]["x1"]["results"] == []
    assert [row["id"] for row in result["regimes"]["x2"]["results"]] == ["extra_x2"]

    # La comparación de 2x sigue intacta y se omite limpiamente de 1x.
    comparison = {row["id"]: row for row in result["comparison"]}
    assert set(comparison) >= {"extra_x2"}
    assert {row["id"] for row in result["comparison"] if "x2" in row} == {"extra_x2"}
    assert not any("x1" in row for row in result["comparison"])
    assert "x2" in comparison["extra_x2"]
    assert "x1" not in comparison["extra_x2"]
    assert comparison["extra_x2"]["x2"]["delta_net"] == 100.0
    assert comparison["extra_x2"]["x2"]["ops"] == 2
    assert comparison["extra_x2"]["x2"]["delta_by_window"]["W1"] == 100.0
    assert comparison["extra_x2"]["patch"] == {"risk": {"min_stop_or_ratio": 0.25}}
