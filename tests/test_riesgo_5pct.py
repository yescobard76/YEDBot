"""Riesgo 5%: la config por defecto usa 5% por operación con tope de 10 contratos."""

from __future__ import annotations

import json
from pathlib import Path

from server.config import Settings
from server.risk import RiskManager

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "data" / "config.json"


def _settings() -> Settings:
    raw = json.loads(CONFIG.read_text(encoding="utf-8"))
    return Settings.model_validate(raw)


def test_default_config_uses_5pct_risk_and_10_contract_cap() -> None:
    raw = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert raw["risk"]["risk_per_trade_pct"] == 5.0
    assert raw["risk"]["max_contracts"] == 10
    settings = _settings()
    assert settings.risk.risk_per_trade_pct == 5.0
    assert settings.risk.max_contracts == 10
    assert settings.risk.max_daily_loss_pct == 3.0


def test_5pct_risk_sizes_more_contracts_than_1pct() -> None:
    settings = _settings()
    qty, amount, reason = RiskManager(settings).size(25_000.0, 300.0)
    assert reason == ""
    assert qty == 8
    assert amount == 1_200.0
    old = settings.model_copy(deep=True)
    old.risk.risk_per_trade_pct = 1.0
    assert RiskManager(old).size(25_000.0, 300.0)[0] == 1


def test_5pct_risk_still_respects_the_10_contract_cap() -> None:
    qty, amount, reason = RiskManager(_settings()).size(25_000.0, 40.0)
    assert reason == ""
    assert qty == 10
    assert amount == 200.0
