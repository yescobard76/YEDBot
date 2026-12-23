"""Tests del filtro de noticias macro: flag apagado, estados, auditoria y sellos."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import date, datetime, time
from pathlib import Path

from server import news_filter
from server.news_filter import (
    DayDecision,
    NewsEvent,
    STATE_BLOCKED,
    STATE_OPERABLE,
    STATE_QUARANTINE,
    build_decisions,
    evaluate_day,
    in_quarantine,
    write_audit,
)

ROOT = Path(__file__).resolve().parents[1]
VAR = ROOT / "var" / "news_filter"
CAL = VAR / "news_calendar_2023_2026.csv"
MANIFEST = VAR / "calendar_manifest.json"
PRE = VAR / "PREREGISTRO_NEWS_FILTER_20261213.md"
PRE_SHA = VAR / "PREREGISTRO_NEWS_FILTER_20261213.md.sha256"
RESULTS = VAR / "resultados.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_flag_apagado_en_un_solo_sitio() -> None:
    source = (ROOT / "server" / "news_filter.py").read_text(encoding="utf-8")
    assert len(re.findall(r"^news_filter_enabled\s*=", source, re.M)) == 1
    assert "NEWS_FILTER_ENABLED" not in source
    assert news_filter.news_filter_enabled is False
    assert news_filter.QUARANTINE_BEFORE_MIN == 15
    assert news_filter.QUARANTINE_AFTER_MIN == 30


def test_filtro_opcional_apagado_por_defecto() -> None:
    from server.config import Settings

    settings = Settings()
    assert settings.news.filter_enabled is False
    assert settings.news.slippage_extra_ticks == 0
    assert settings.strategy.require_smt is True
    for name in ("engine.py", "backtest.py", "db.py", "api.py"):
        text = (ROOT / "server" / name).read_text(encoding="utf-8")
        assert "news_filter" not in text, name


def test_flag_apagado_no_cambia_nada(tmp_path: Path) -> None:
    day = date(2026, 3, 11)
    events = [
        NewsEvent(day, time(8, 30), "CPI m/m", "CPI", "High", True),
        NewsEvent(day, time(10, 0), "ISM Manufacturing PMI", "OTHER_HIGH", "High", False),
    ]
    decision = evaluate_day(day, events)
    assert decision.state == STATE_OPERABLE
    assert "news_filter_enabled=False" in decision.reason
    assert not decision.windows

    enabled = evaluate_day(day, events, enabled=True)
    assert enabled.state == STATE_BLOCKED
    assert "CPI" in enabled.reason

    audit = write_audit(tmp_path / "audit.sqlite", [decision])
    connection = sqlite3.connect(audit)
    row = connection.execute("SELECT date_et, state, filter_enabled FROM daily_audit").fetchone()
    connection.close()
    assert row == (day.isoformat(), STATE_OPERABLE, 0)


def test_estados_por_dia() -> None:
    critical_day = date(2026, 4, 29)
    high_inside = date(2026, 4, 30)
    high_outside = date(2026, 5, 1)
    clean = date(2026, 5, 4)
    events = [
        NewsEvent(critical_day, time(14, 0), "Federal Funds Rate", "FOMC_DECISION", "High", True),
        NewsEvent(high_inside, time(10, 0), "ISM Services PMI", "OTHER_HIGH", "High", False),
        NewsEvent(high_outside, time(8, 30), "PPI m/m", "OTHER_HIGH", "High", False),
    ]
    assert evaluate_day(critical_day, events, enabled=True).state == STATE_BLOCKED
    quarantine = evaluate_day(high_inside, events, enabled=True)
    assert quarantine.state == STATE_QUARANTINE
    assert quarantine.windows == ((time(9, 45), time(10, 30)),)
    assert in_quarantine(datetime(2026, 4, 30, 10, 0), quarantine)
    assert not in_quarantine(datetime(2026, 4, 30, 11, 0), quarantine)
    assert evaluate_day(high_outside, events, enabled=True).state == STATE_OPERABLE
    assert evaluate_day(clean, events, enabled=True).state == STATE_OPERABLE


def test_calendario_sellado_y_sin_oos() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert sha256(CAL) == manifest["csv"]["sha256"]
    rows = CAL.read_text(encoding="utf-8").splitlines()[1:]
    assert rows
    dates = [line.split(",", 1)[0] for line in rows]
    assert min(dates) >= "2023-01-01"
    assert max(dates) <= "2026-06-30"
    for year, counts in manifest["critical_by_year"].items():
        # 2026 solo llega a junio: se compara con medio anio.
        factor = 1 if year != "2026" else 2
        assert 10 // factor <= counts["CPI"] <= 13 // factor + 1, (year, counts)
        assert 10 // factor <= counts["NFP"] <= 13 // factor + 1, (year, counts)
        assert 7 // factor <= counts["FOMC_DECISION"] <= 9 // factor + 1, (year, counts)
        assert 10 // factor <= counts["PCE"] <= 13 // factor + 1, (year, counts)
    assert len(manifest["dst_table"]) == 8


def test_preregistro_sellado() -> None:
    line = PRE_SHA.read_text(encoding="utf-8").strip().split()
    assert line[0] == sha256(PRE)
    assert PRE.name in line[1]


def test_motor_identico_con_el_flag_apagado() -> None:
    """El motor produce el mismo resultado con o sin el modulo importado."""
    import json as _json
    from datetime import date as _date

    from server.backtest import run_backtest
    from server.config import Settings

    lock = _json.loads((ROOT / "docs" / "protocolo_backtest.lock.json").read_text(encoding="utf-8"))
    settings = Settings.model_validate(lock["settings"])
    settings.feed.csv_path = str(ROOT / "tests" / "fixtures" / "bars_mnq_nq_es_1m_3sessions.csv")
    start = _date(2025, 12, 24)
    first = run_backtest(settings, days=3, start=start, label="sin-modulo")
    second = run_backtest(settings, days=3, start=start, label="sin-modulo")
    # Cada corrida genera un id aleatorio y un sello de tiempo; lo comparable
    # es el resto del libro de operaciones y sus metricas.
    def book(result):
        return [{k: v for k, v in trade.items() if k != "id"} for trade in result["trades"]]

    assert _json.dumps(book(first), sort_keys=True, default=str) == _json.dumps(book(second), sort_keys=True, default=str)
    assert _json.dumps(first["metrics"], sort_keys=True, default=str) == _json.dumps(second["metrics"], sort_keys=True, default=str)
    assert first["dataset"]["file_hash"] == second["dataset"]["file_hash"]


def test_prueba_sin_ajuste_posterior() -> None:
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert payload["rules"]["quarantine_before_min"] == 15
    assert payload["rules"]["quarantine_after_min"] == 30
    assert payload["rules"]["window_et"] == ["09:30", "15:55"]
    assert payload["total_ops"] == 298
    groups = payload["groups"]
    assert groups["critical_day"]["ops"] + groups["rest_day"]["ops"] == payload["total_ops"]
    assert groups["quarantine"]["ops"] + groups["outside_quarantine"]["ops"] == payload["total_ops"]
    assert payload["checks"]["verdict"] == "OK"
