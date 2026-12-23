"""Edge cases for the decision funnel recorder, summary and CLI."""

from __future__ import annotations

import csv
import json
from datetime import date
from types import SimpleNamespace

import pytest

from server.config import Settings
from server.funnel import (
    CSV_FIELDS,
    FunnelRecorder,
    _describe,
    _load_results,
    _main,
    _percentile,
    summarize_funnel,
    write_csv,
)
from server.models import Bar

DAY = date(2025, 6, 3)


def _assess(**overrides) -> SimpleNamespace:
    base = {
        "opening_range": None,
        "reject_code": None,
        "reject": None,
        "reject_ts": None,
        "breakout": None,
        "event_metrics": {},
        "smt_diagnostics": {},
        "smt": None,
        "retest": None,
        "signal": None,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _signal(**meta) -> SimpleNamespace:
    return SimpleNamespace(
        id="sig-1",
        ts=1000,
        direction="long",
        entry_price=20000.0,
        stop=19990.0,
        target=20020.0,
        meta=meta,
        signal_type="breakout",
    )


def _bar(ts: int, high: float, low: float, close: float = 20000.0) -> Bar:
    return Bar(ts=ts, open=close, high=high, low=low, close=close, volume=1.0)


def _record(**overrides) -> dict:
    base = {
        "stage": "ruptura",
        "or_valid": True,
        "opening_range": {"complete": True, "mid": 20000.0},
        "breakout": {"direction": "long", "confirm_ts": 1000, "close": 20010.0},
        "wick": None,
        "traded": False,
        "risk": None,
        "signal": None,
        "reject_code": None,
        "retest_seen": False,
        "smt_seen": False,
        "smt_expired_seen": False,
        "smt_recovery_pending_seen": False,
        "smt_required": False,
    }
    base.update(overrides)
    return base


def test_skip_creates_sin_datos_record() -> None:
    recorder = FunnelRecorder(Settings())
    recorder.skip(DAY)
    records = recorder.records()
    assert len(records) == 1
    assert records[0]["stage"] == "sin_datos"
    assert records[0]["terminal_reason"] == "sin_datos"
    assert recorder.summary()["sessions"] == 1


def test_observe_or_reject_and_valid() -> None:
    recorder = FunnelRecorder(Settings())
    recorder.observe(
        DAY,
        _assess(
            opening_range={"complete": True, "mid": 20000.0},
            reject_code="or_too_wide",
            reject="rango amplio",
        ),
    )
    record = recorder.records()[0]
    assert record["or_valid"] is False
    assert record["or_reject"] == "rango amplio"
    assert record["stage"] == "or"

    recorder.observe(
        DAY,
        _assess(opening_range={"complete": True, "mid": 20000.0}),
    )
    record = recorder.records()[0]
    assert record["or_valid"] is False

    other = FunnelRecorder(Settings())
    other.observe(DAY, _assess(opening_range={"complete": True, "mid": 20000.0}))
    assert other.records()[0]["or_valid"] is True


def test_observe_breakout_wick_failed_and_event_metrics() -> None:
    settings = Settings()
    recorder = FunnelRecorder(settings)
    rejected = {"direction": "long", "level": 20000.0, "close": 20001.0, "ts": 900, "confirm_ts": 1000, "type": "wick", "rejected": True}
    recorder.observe(DAY, _assess(breakout=rejected))
    record = recorder.records()[0]
    assert record["wick"]["direction"] == "long"
    assert record["breakout"] is None
    assert record["stage"] == "sin_datos"

    recorder.observe(DAY, _assess(breakout=rejected | {"level": 1.0}))
    assert recorder.records()[0]["wick"]["level"] == 20000.0

    breakout = {
        "direction": "long",
        "level": 20000.0,
        "open": 19999.0,
        "close": 20010.0,
        "high": 20011.0,
        "low": 19998.0,
        "ts": 900,
        "confirm_ts": 1000,
        "timeframe": "1m",
        "type": "close",
        "failed": True,
        "failed_ts": 1100,
    }
    recorder.observe(
        DAY,
        _assess(
            breakout=breakout,
            event_metrics={
                "event_id": "evt-1",
                "retest_distance_ticks": 4,
                "direct_stop_ticks": 999,
                "entry_delay_min": 3,
                "stop_cap_binding": True,
            },
        ),
    )
    record = recorder.records()[0]
    assert record["breakout"]["close"] == 20010.0
    assert record["stage"] == "ruptura"
    assert record["setup_expires_ts"] == 1000 + settings.strategy.setup_validity_minutes * 60
    assert record["false_breakout"] is True
    assert record["false_breakout_ts"] == 1100
    assert record["event_id"] == "evt-1"
    assert record["retest_distance_ticks"] == 4
    assert record["direct_stop_ticks"] == 999
    assert record["entry_delay_min"] == 3
    assert record["stop_cap_binding"] is True
    assert record["direct_stop_cap_binding"] is True

    recorder.observe(DAY, _assess(event_metrics={"event_id": "evt-2"}))
    assert recorder.records()[0]["event_id"] == "evt-2"


def test_observe_smt_statuses() -> None:
    recorder = FunnelRecorder(Settings())
    recorder.observe(DAY, _assess(smt_diagnostics={"enabled": False}))
    assert recorder.records()[0]["smt_status"] == "desactivada"

    recorder.observe(DAY, _assess(smt={"confirm_ts": 1200}))
    record = recorder.records()[0]
    assert record["smt_seen"] is True
    assert record["smt_status"] == "confirmada"
    assert record["stage"] == "smt"

    cases = [
        ({"enabled": True, "expired_before_recovery": True}, "caducada", "smt_expired_seen"),
        ({"enabled": True, "pending_recovery": True}, "esperando_recuperacion", "smt_recovery_pending_seen"),
        ({"enabled": True, "matching": True}, "sin_recuperacion", "smt_matching_seen"),
        ({"enabled": True}, "sin_divergencia", None),
    ]
    for diagnostics, status, flag in cases:
        fresh = FunnelRecorder(Settings())
        fresh.observe(DAY, _assess(smt_diagnostics=diagnostics))
        record = fresh.records()[0]
        assert record["smt_status"] == status
        if flag:
            assert record[flag] is True

    fresh = FunnelRecorder(Settings())
    fresh.observe(DAY, _assess(smt={"confirm_ts": 1200}))
    fresh.observe(DAY, _assess(smt_diagnostics={"enabled": True, "expired_before_recovery": True}))
    assert fresh.records()[0]["smt_status"] == "confirmada"


def test_observe_retest_signal_and_reject() -> None:
    recorder = FunnelRecorder(Settings())
    recorder.observe(
        DAY,
        _assess(
            retest={"level": 20000.0, "touch_ts": 1300},
            signal=_signal(
                stop_ticks=40,
                breakout_ts=900,
                retest_ts=1300,
                direct_entry=False,
                smt_label="confirmed",
                event_id="evt-1",
                retest_distance_ticks=2,
                direct_stop_ticks=50,
                entry_delay_min=5,
            ),
            reject="fuera de ventana",
            reject_code="outside_window",
            reject_ts=1400,
        ),
    )
    record = recorder.records()[0]
    assert record["retest_seen"] is True
    assert record["stage"] == "senal"
    assert record["signal"]["stop_ticks"] == 40
    assert record["signal"]["smt_label"] == "confirmed"
    assert record["signal"]["event_id"] == "evt-1"
    assert record["reject_code"] == "outside_window"
    assert record["reject_detail"] == "fuera de ventana"
    assert record["reject_ts"] == 1400

    recorder.observe(
        DAY,
        _assess(
            signal=_signal(id="sig-2"),
            reject="noticia",
            reject_code="news_blocked",
            reject_ts=1500,
        ),
    )
    record = recorder.records()[0]
    assert record["signal"]["id"] == "sig-1"
    assert record["reject_code"] == "news_blocked"
    assert record["reject_detail"] == "noticia"

    recorder.observe(
        DAY,
        _assess(reject="otra", reject_code="stop_cap", reject_ts=1600),
    )
    assert recorder.records()[0]["reject_code"] == "news_blocked"


def test_risk_arm_and_finish_excursions() -> None:
    recorder = FunnelRecorder(Settings())
    recorder.observe(
        DAY,
        _assess(
            opening_range={"complete": True, "mid": 20000.0},
            breakout={
                "direction": "long",
                "level": 20000.0,
                "open": 19999.0,
                "close": 20010.0,
                "high": 20011.0,
                "low": 19998.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
        ),
    )
    bars = [
        _bar(900, 20005.0, 19990.0),
        _bar(1000, 20030.0, 20005.0),
        _bar(1060, 20020.0, 19995.0),
    ]
    recorder.finish(DAY, bars)
    record = recorder.records()[0]
    assert record["session_last_ts"] == 1060
    assert record["bars_after_breakout"] == 2
    assert record["distance_to_mid_at_breakout_pts"] == 10.0
    assert record["mfe_pts"] == 20.0
    assert record["mae_pts"] == 15.0
    assert record["mfe_ticks"] == 80.0
    assert record["mae_ticks"] == 60.0
    assert record["closest_to_mid_pts"] == -5.0
    assert record["touched_mid"] is True
    assert record["terminal_reason"] == "sin_retesteo_al_cierre"

    short = FunnelRecorder(Settings())
    short.observe(
        DAY,
        _assess(
            opening_range={"complete": True, "mid": 20000.0},
            breakout={
                "direction": "short",
                "level": 20000.0,
                "open": 20001.0,
                "close": 19990.0,
                "high": 20002.0,
                "low": 19989.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
        ),
    )
    short.finish(DAY, [_bar(1000, 19995.0, 19980.0), _bar(1060, 20010.0, 19985.0)])
    record = short.records()[0]
    assert record["distance_to_mid_at_breakout_pts"] == 10.0
    assert record["mfe_pts"] == 10.0
    assert record["mae_pts"] == 20.0
    assert record["closest_to_mid_pts"] == -10.0
    assert record["touched_mid"] is True

    no_after = FunnelRecorder(Settings())
    no_after.observe(
        DAY,
        _assess(
            opening_range={"complete": True, "mid": 20000.0},
            breakout={
                "direction": "long",
                "level": 20000.0,
                "open": 19999.0,
                "close": 20010.0,
                "high": 20011.0,
                "low": 19998.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
        ),
    )
    no_after.finish(DAY, [_bar(900, 20005.0, 19990.0)])
    record = no_after.records()[0]
    assert record["bars_after_breakout"] == 0
    assert record["mfe_pts"] is None

    no_mid = FunnelRecorder(Settings())
    no_mid.observe(
        DAY,
        _assess(
            opening_range={"complete": True},
            breakout={
                "direction": "long",
                "level": 20000.0,
                "open": 19999.0,
                "close": 20010.0,
                "high": 20011.0,
                "low": 19998.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
        ),
    )
    no_mid.finish(DAY, [_bar(1000, 20020.0, 20000.0)])
    record = no_mid.records()[0]
    assert record["distance_to_mid_at_breakout_pts"] is None
    assert record["closest_to_mid_pts"] is None

    empty = FunnelRecorder(Settings())
    empty.finish(DAY, [])
    assert empty.records()[0]["session_last_ts"] is None
    assert empty.records()[0]["terminal_reason"] == "sin_datos"

    risk = FunnelRecorder(Settings())
    risk.observe(
        DAY,
        _assess(
            opening_range={"complete": True},
            breakout={
                "direction": "long",
                "level": 20000.0,
                "open": 19999.0,
                "close": 20010.0,
                "high": 20011.0,
                "low": 19998.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
            signal=_signal(),
        ),
    )
    risk.reject_risk(DAY, SimpleNamespace(reason="cap", qty=0, stop_ticks=12.345, risk_amount=0.0))
    record = risk.records()[0]
    assert record["risk"] == {"ok": False, "reason": "cap", "qty": 0, "stop_ticks": 12.3, "risk_amount": 0.0}
    assert risk._terminal(record) == "riesgo_rechazado"

    armed = FunnelRecorder(Settings())
    armed.observe(
        DAY,
        _assess(
            opening_range={"complete": True},
            breakout={
                "direction": "long",
                "level": 20000.0,
                "open": 19999.0,
                "close": 20010.0,
                "high": 20011.0,
                "low": 19998.0,
                "ts": 900,
                "confirm_ts": 1000,
                "timeframe": "1m",
                "type": "close",
            },
        ),
    )
    armed.arm(DAY, SimpleNamespace(qty=2, stop_ticks=40.0, risk_amount=100.0))
    record = armed.records()[0]
    assert record["traded"] is True
    assert record["stage"] == "operado"
    assert record["risk"]["ok"] is True
    assert armed._terminal(record) == "operado"


def test_terminal_reason_branches() -> None:
    recorder = FunnelRecorder(Settings())
    assert recorder._terminal(_record(stage="sin_datos")) == "sin_datos"
    assert recorder._terminal(_record(or_valid=False)) == "or_invalido"
    assert recorder._terminal(_record(opening_range={})) == "or_incompleto"
    assert recorder._terminal(_record(breakout=None, wick={"direction": "long"})) == "ruptura_sin_confirmacion"
    assert recorder._terminal(_record(breakout=None, wick=None)) == "sin_ruptura"
    assert recorder._terminal(_record(traded=True)) == "operado"
    assert recorder._terminal(_record(signal={"id": "s"}, risk={"ok": False})) == "riesgo_rechazado"
    assert recorder._terminal(_record(reject_code="false_breakout")) == "falso_rompimiento"
    assert recorder._terminal(_record(reject_code="stop_cap")) == "stop_cap"
    assert recorder._terminal(_record(reject_code="outside_window")) == "fuera_ventana"
    assert recorder._terminal(_record(reject_code="news_blocked")) == "news_blocked"
    assert recorder._terminal(_record(reject_code="news_window")) == "news_window"
    assert recorder._terminal(_record(reject_code="no_stop")) == "sin_stop"
    assert recorder._terminal(_record(reject_code="setup_expired", retest_seen=True)) == "setup_expirado_tras_retesteo"
    assert recorder._terminal(_record(reject_code="setup_expired", smt_seen=True)) == "setup_expirado_con_smt_sin_retesteo"
    assert recorder._terminal(_record(reject_code="setup_expired", smt_expired_seen=True)) == "setup_expirado_smt_caducada"
    assert recorder._terminal(_record(reject_code="setup_expired", smt_recovery_pending_seen=True)) == "setup_expirado_smt_sin_recuperacion"
    assert recorder._terminal(_record(reject_code="setup_expired", smt_required=True)) == "setup_expirado_sin_smt"
    assert recorder._terminal(_record(reject_code="setup_expired")) == "setup_expirado_sin_retesteo"
    assert recorder._terminal(_record(signal={"id": "s"})) == "senal_sin_ejecutar"
    assert recorder._terminal(_record(retest_seen=True)) == "entrada_sin_confirmar"
    assert recorder._terminal(_record()) == "sin_retesteo_al_cierre"


def test_percentile_describe_and_summary_edges() -> None:
    assert _percentile([5.0], 0.9) == 5.0
    assert _percentile([1.0, 2.0, 3.0], 0.5) == 2.0
    assert _describe([]) == {"count": 0, "median": None, "p90": None, "max": None}
    assert _describe([1, "x", None, 3.0]) == {"count": 2, "median": 2.0, "p90": 2.8, "max": 3.0}

    records = [
        {
            "date": "2025-06-03",
            "stage": "ruptura",
            "terminal_reason": "sin_retesteo_al_cierre",
            "or_valid": True,
            "breakout": {"direction": "long"},
            "smt_seen": False,
            "retest_seen": False,
            "signal": None,
            "traded": False,
            "smt_status": "sin_divergencia",
            "event_id": "evt-1",
            "retest_distance_ticks": 2,
            "direct_stop_ticks": 50,
            "entry_delay_min": 5,
            "direct_stop_cap_binding": True,
            "stop_cap_binding": False,
            "mfe_pts": 120.0,
            "mae_pts": 40.0,
            "closest_to_mid_pts": -5.0,
            "touched_mid": True,
        },
        {
            "date": "2025-06-04",
            "stage": "senal",
            "terminal_reason": "senal_sin_ejecutar",
            "or_valid": False,
            "breakout": {"direction": "short"},
            "smt_seen": True,
            "retest_seen": True,
            "signal": {"smt_label": "confirmed"},
            "traded": True,
            "smt_status": "confirmada",
            "event_id": None,
            "mfe_pts": 250.0,
            "mae_pts": 10.0,
            "closest_to_mid_pts": 1.0,
            "touched_mid": False,
        },
    ]
    summary = summarize_funnel(records)
    assert summary["sessions"] == 2
    assert summary["with_data"] == 2
    assert summary["or_valid"] == 1
    assert summary["breakouts"] == 2
    assert summary["smt_confirmed"] == 1
    assert summary["retests"] == 1
    assert summary["signals"] == 1
    assert summary["signals_with_smt"] == 1
    assert summary["traded"] == 1
    assert summary["no_retest"]["count"] == 1
    assert summary["no_retest"]["mfe_ge_100_pts"] == 1
    assert summary["no_retest"]["mfe_ge_100_and_mae_le_50_pts"] == 1
    assert summary["no_retest"]["mfe_ge_200_and_mae_le_50_pts"] == 0
    assert summary["no_retest"]["reached_mid"] == 1
    assert summary["event_metrics"]["events"] == 1
    assert summary["event_metrics"]["direct_stop_cap_binding"] == 1


def test_write_csv_and_load_results_edges(tmp_path) -> None:
    records = [
        {
            "date": "2025-06-03",
            "stage": "sin_datos",
            "terminal_reason": "sin_datos",
            "or_valid": None,
            "breakout": None,
            "smt": None,
            "retest": None,
            "signal": None,
            "risk": None,
        }
    ]
    out = write_csv(records, tmp_path / "nested" / "funnel.csv")
    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert list(rows[0]) == list(CSV_FIELDS)
    assert rows[0]["date"] == "2025-06-03"

    variants = tmp_path / "variants.json"
    variants.write_text(json.dumps({"variants": [{"variant": "full"}]}), encoding="utf-8")
    assert _load_results(variants) == [{"variant": "full"}]

    as_list = tmp_path / "list.json"
    as_list.write_text(json.dumps([{"variant": "a"}]), encoding="utf-8")
    assert _load_results(as_list) == [{"variant": "a"}]

    single = tmp_path / "single.json"
    single.write_text(json.dumps({"funnel": {"sessions": []}}), encoding="utf-8")
    assert _load_results(single) == [{"funnel": {"sessions": []}}]

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"other": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="no contiene resultados"):
        _load_results(bad)


def test_main_cli_consolidates_inputs(tmp_path, capsys) -> None:
    record = {
        "date": "2025-06-03",
        "stage": "ruptura",
        "terminal_reason": "sin_retesteo_al_cierre",
        "or_valid": True,
        "breakout": {"direction": "long"},
        "smt_seen": False,
        "retest_seen": False,
        "signal": None,
        "traded": False,
        "smt_status": "sin_divergencia",
        "event_id": None,
        "mfe_pts": 10.0,
        "mae_pts": 5.0,
        "closest_to_mid_pts": -1.0,
        "touched_mid": True,
    }
    first = tmp_path / "W1.json"
    first.write_text(
        json.dumps(
            {
                "variants": [
                    {
                        "variant": "full",
                        "funnel": {
                            "sessions": [record],
                            "summary": summarize_funnel([record]),
                        },
                    },
                    {"variant": "skip", "funnel": {"sessions": []}},
                    {"variant": "no-funnel"},
                ]
            }
        ),
        encoding="utf-8",
    )
    second = tmp_path / "W2.json"
    second.write_text(
        json.dumps(
            [
                {
                    "funnel": {
                        "sessions": [record | {"date": "2025-06-04"}],
                    }
                }
            ]
        ),
        encoding="utf-8",
    )
    out = tmp_path / "out" / "funnel.csv"
    summary = tmp_path / "out" / "summary.json"
    assert _main(["--input", str(first), "--input", str(second), "--out", str(out), "--summary", str(summary)]) == 0

    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2
    assert rows[0]["variant"] == "full"
    assert rows[0]["source"] == "W1"
    assert rows[1]["variant"] == "single"
    assert rows[1]["source"] == "W2"

    summaries = json.loads(summary.read_text(encoding="utf-8"))
    assert len(summaries) == 3
    assert summaries[0]["variant"] == "full"
    assert summaries[1]["variant"] == "skip"
    assert summaries[1]["summary"]["sessions"] == 0
    assert summaries[2]["summary"]["sessions"] == 1
    printed = capsys.readouterr().out
    assert "2 sesiones ->" in printed
    assert "W1/full" in printed

    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps([{"variant": "x"}]), encoding="utf-8")
    with pytest.raises(SystemExit, match="No se encontraron registros"):
        _main(["--input", str(empty), "--out", str(tmp_path / "empty.csv")])
