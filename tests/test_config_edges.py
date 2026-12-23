"""Edge cases for configuration validation and persistence."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from pydantic import ValidationError

from server import config
from server.config import (
    AuthConfig,
    FeedConfig,
    LiveConfig,
    NewsConfig,
    ORBConfig,
    PropFirmConfig,
    RiskConfig,
    Settings,
    _hhmm,
    _profile_path,
    apply_settings,
    last_config_error,
    load_auth_config,
    load_settings,
    save_settings,
)


def test_profile_path_resolves_relative_absolute_and_blank(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    default = tmp_path / "default.json"

    assert _profile_path(None, default) == default
    assert _profile_path("   ", default) == default
    assert _profile_path("sub/dir", default) == (tmp_path / "sub" / "dir").resolve()
    absolute = tmp_path / "abs" / "config.json"
    assert _profile_path(str(absolute), default) == absolute.resolve()


def test_orb_config_rejects_bad_time_format_and_range() -> None:
    with pytest.raises(ValidationError, match="Formato de hora"):
        ORBConfig(start="0900")
    with pytest.raises(ValidationError, match="Hora fuera de rango"):
        ORBConfig(start="25:00")
    with pytest.raises(ValidationError, match="Hora fuera de rango"):
        ORBConfig(end="10:60")
    with pytest.raises(ValidationError, match="anterior al fin"):
        ORBConfig(start="10:00", end="09:00")
    assert ORBConfig(start="9:5", end="10:0").start == "09:05"


def test_risk_entry_exclusion_validation() -> None:
    with pytest.raises(ValidationError, match="Formato de hora"):
        RiskConfig(entry_exclusion_start="ab:cd", entry_exclusion_end="13:00")
    with pytest.raises(ValidationError, match="requiere hora de inicio y fin"):
        RiskConfig(entry_exclusion_start="12:00")
    with pytest.raises(ValidationError, match="anterior al fin"):
        RiskConfig(entry_exclusion_start="13:00", entry_exclusion_end="12:00")
    with pytest.raises(ValidationError, match="Hora fuera de rango"):
        RiskConfig(entry_exclusion_start="24:00", entry_exclusion_end="25:00")

    valid = RiskConfig(entry_exclusion_start="12:0", entry_exclusion_end="13:5")
    assert valid.entry_exclusion_start == "12:00"
    assert valid.entry_exclusion_end == "13:05"
    assert RiskConfig(entry_exclusion_start="", entry_exclusion_end="").entry_exclusion_start == ""


def test_hhmm_helper_and_prop_firm_time_validation() -> None:
    assert _hhmm("8:30") == "08:30"
    with pytest.raises(ValueError, match="Formato de hora"):
        _hhmm("830")
    with pytest.raises(ValueError, match="Formato de hora"):
        _hhmm("ab:cd")
    with pytest.raises(ValueError, match="Hora fuera de rango"):
        _hhmm("24:00")

    prop = PropFirmConfig(news_times=["8:30", "14:0"], forced_close_time="9:5", last_entry_time="")
    assert prop.news_times == ["08:30", "14:00"]
    assert prop.forced_close_time == "09:05"
    assert prop.last_entry_time == ""

    with pytest.raises(ValidationError, match="Formato de hora"):
        PropFirmConfig(news_times=["bad"])
    with pytest.raises(ValidationError, match="Hora fuera de rango"):
        PropFirmConfig(news_times=["25:00"])
    with pytest.raises(ValidationError, match="Formato de hora"):
        PropFirmConfig(forced_close_time="bad")


def test_atomic_write_removes_temp_file_on_replace_error(tmp_path, monkeypatch) -> None:
    target = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", target)

    def fail_replace(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(config.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        save_settings(Settings())

    assert list(tmp_path.glob(".cfg-*.tmp")) == []
    assert not target.exists()


def test_load_settings_creates_default_file_when_missing(tmp_path, monkeypatch) -> None:
    target = tmp_path / "nested" / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", target)
    monkeypatch.setattr(config, "_LAST_LOAD_ERROR", None)

    loaded = load_settings()

    assert target.exists()
    assert loaded == Settings()
    assert last_config_error() is None


def test_load_settings_reports_none_backup_when_rename_fails(tmp_path, monkeypatch) -> None:
    target = tmp_path / "config.json"
    target.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", target)
    monkeypatch.setattr(config, "_LAST_LOAD_ERROR", None)

    original_replace = Path.replace

    def fake_replace(self, destination):
        if Path(self) == target:
            raise OSError("file locked")
        return original_replace(self, destination)

    monkeypatch.setattr(Path, "replace", fake_replace)

    loaded = load_settings()

    assert loaded == Settings()
    info = last_config_error()
    assert info is not None
    assert info["backup"] is None
    assert info["error"]
    assert target.exists()


def test_last_config_error_returns_a_copy(tmp_path, monkeypatch) -> None:
    target = tmp_path / "config.json"
    target.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", target)
    monkeypatch.setattr(config, "_LAST_LOAD_ERROR", None)

    load_settings()
    info = last_config_error()
    assert info is not None
    info["error"] = "mutado"
    assert last_config_error()["error"] != "mutado"


def test_apply_settings_profile_switch_keeps_enabled_and_overrides() -> None:
    switched = apply_settings(
        Settings(),
        {"prop": {"profile": "topstep_50k", "daily_loss_limit": 500.0}},
    )
    assert switched.prop.profile == "topstep_50k"
    assert switched.prop.enabled is False
    assert switched.prop.daily_loss_limit == 500.0
    assert switched.prop.max_contracts == 50

    with pytest.raises(ValidationError):
        apply_settings(Settings(), {"risk": {"max_sl_ticks": 1}})


def test_news_config_calendar_digest(tmp_path) -> None:
    calendar = tmp_path / "calendar.csv"
    calendar.write_text("date,time\n2026-01-02,08:30\n", encoding="utf-8")
    expected = hashlib.sha256(calendar.read_bytes()).hexdigest()

    enabled = NewsConfig(filter_enabled=True, calendar_path=str(calendar))
    assert enabled.calendar_sha256 == expected

    slippage = NewsConfig(slippage_extra_ticks=2, calendar_path=str(calendar))
    assert slippage.calendar_sha256 == expected

    disabled = NewsConfig(calendar_path=str(calendar))
    assert disabled.calendar_sha256 == ""

    missing = NewsConfig(filter_enabled=True, calendar_path=str(tmp_path / "missing.csv"))
    assert missing.calendar_sha256 == ""


def test_auth_config_and_load_auth_config(monkeypatch) -> None:
    assert AuthConfig().enabled is False
    assert AuthConfig(token="t").token_enabled is True
    assert AuthConfig(token="t").basic_enabled is False
    assert AuthConfig(user="u", password="p").basic_enabled is True
    assert AuthConfig(user="u").basic_enabled is False

    for name in ("YED_AUTH_TOKEN", "YED_AUTH_USER", "YED_AUTH_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    assert load_auth_config().enabled is False

    monkeypatch.setenv("YED_AUTH_TOKEN", "  tok  ")
    monkeypatch.setenv("YED_AUTH_USER", " user ")
    monkeypatch.setenv("YED_AUTH_PASSWORD", " pass ")
    auth = load_auth_config()
    assert auth.token == "tok"
    assert auth.user == "user"
    assert auth.password == " pass "
    assert auth.enabled is True


def test_settings_confirm_minutes_and_feed_live_validation() -> None:
    assert Settings(strategy={"confirm_tf": "5m"}).confirm_minutes() == 5
    assert Settings(strategy={"confirm_tf": "30m"}).confirm_minutes() == 30

    with pytest.raises(ValidationError):
        FeedConfig(replay_speed=0.05)
    with pytest.raises(ValidationError):
        FeedConfig(latency_ms=6000)
    with pytest.raises(ValidationError):
        LiveConfig(broker="other")
    with pytest.raises(ValidationError):
        RiskConfig(vol_reference_bars=14, vol_lookback_bars=14)
