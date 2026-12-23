"""Edge cases for market feeds, synthetic generator and session calendar."""

from __future__ import annotations

import asyncio
from datetime import date

import pytest

from server.config import Settings
from server.market import feed as feed_module
from server.market.feed import (
    CSVFeed,
    LiveFeed,
    MarketFeed,
    SimulatedFeed,
    build_feed,
)
from server.market.sessions import (
    _fmt,
    _last_weekday,
    early_close_time,
    is_market_holiday,
    validate_sessions,
)
from server.market.synthetic import build_days, build_session
from server.timeutil import timestamp_for


def test_market_feed_base_methods_are_noops() -> None:
    feed = MarketFeed()
    assert feed.rewind() is None
    assert feed.reset_pacing() is None
    info = feed.describe()
    assert info["kind"] == "abstract"
    assert info["connected"] is False
    assert info["simulated"] is False


def test_simulated_feed_rewind_resets_state_and_finishes_without_loop() -> None:
    settings = Settings()
    settings.feed.loop_sessions = False
    settings.feed.replay_speed = 200
    feed = SimulatedFeed(settings)

    async def scenario() -> None:
        await feed.start()
        first = await feed.next_tick()
        assert first is not None
        feed.index = len(feed.bars["NQ"])
        assert await feed.next_tick() is None
        assert feed.finished is True

        feed.rewind()
        assert feed.day is None
        assert feed.bars == {}
        assert feed.index == 0
        assert feed.finished is False
        assert feed._started is False
        assert feed._next_tick_at is None
        again = await feed.next_tick()
        assert again is not None

    asyncio.run(scenario())


def test_simulated_feed_reset_pacing_and_describe() -> None:
    settings = Settings()
    settings.feed.replay_speed = 200
    feed = SimulatedFeed(settings)

    async def scenario() -> None:
        await feed.start()
        await feed.next_tick()
        assert feed._next_tick_at is not None
        feed.reset_pacing()
        assert feed._next_tick_at is None
        info = feed.describe()
        assert info["session"] == feed.day.isoformat()
        assert info["simulated"] is True

    asyncio.run(scenario())


class _FakeDataset:
    def __init__(self) -> None:
        self.bars: list[dict] = []
        self.report = {"first_ts": None, "last_ts": None, "validation": {}}
        self.manifest = {"series_mode": "raw", "session_count": 0}
        self.dataset_id = "dataset-1234567890"
        self.series_id = "series-1234567890"
        self.file_hash = "f" * 64

    def __len__(self) -> int:
        return len(self.bars)


def test_csv_feed_resolves_relative_path_and_reset_pacing(tmp_path, monkeypatch) -> None:
    captured: dict = {}

    def fake_load(path, symbols, **kwargs):
        captured["path"] = path
        captured["kwargs"] = kwargs
        return _FakeDataset()

    monkeypatch.setattr(feed_module.CsvDataset, "load", staticmethod(fake_load))
    settings = Settings()
    settings.feed.provider = "csv"
    settings.feed.csv_path = "data/real/rel.csv"
    settings.feed.series_mode = "raw"

    feed = CSVFeed(settings)

    assert feed.path == feed_module.BASE_DIR / "data/real/rel.csv"
    assert captured["path"] == feed.path
    assert captured["kwargs"]["series_mode"] == "raw"
    feed._next_tick_at = 123.0
    feed.reset_pacing()
    assert feed._next_tick_at is None
    info = feed.describe()
    assert info["kind"] == "csv"
    assert info["series_mode"] == "raw"


def test_live_feed_requires_broker_and_reports_unconnected_adapter() -> None:
    settings = Settings()
    settings.feed.provider = "live"
    settings.live.broker = "none"
    with pytest.raises(RuntimeError, match="No hay proveedor de datos configurado"):
        LiveFeed(settings)

    settings.live.broker = "tradovate"
    with pytest.raises(RuntimeError, match="todavía no está conectado"):
        LiveFeed(settings)


def test_build_feed_dispatches_by_provider(monkeypatch) -> None:
    assert isinstance(build_feed(Settings()), SimulatedFeed)

    monkeypatch.setattr(feed_module, "CSVFeed", lambda settings: "csv-feed")
    settings = Settings()
    settings.feed.provider = "csv"
    assert build_feed(settings) == "csv-feed"

    settings.feed.provider = "live"
    with pytest.raises(RuntimeError):
        build_feed(settings)


def test_build_days_generates_consecutive_weekdays() -> None:
    days = build_days(Settings(), count=2, start=date(2025, 6, 6))

    assert [day for day, _ in days] == [date(2025, 6, 6), date(2025, 6, 9)]
    assert set(days[0][1]) == {"MNQ", "NQ", "ES"}
    assert build_days(Settings(), count=0, start=date(2025, 6, 6)) == []

    generated = build_days(Settings(), count=1)
    assert len(generated) == 1
    assert generated[0][0].weekday() < 5


def test_sessions_helpers_cover_december_and_none_format() -> None:
    assert _last_weekday(2025, 12, 0) == date(2025, 12, 29)
    assert _fmt(None) is None
    assert _fmt(timestamp_for(date(2025, 6, 3), "09:30")) == "2025-06-03 09:30"
    assert early_close_time(date(2025, 6, 7)) is None
    assert is_market_holiday(date(2021, 12, 31)) is True


def _full_session(day: date) -> list[int]:
    return [
        timestamp_for(day, f"{hour:02d}:{minute:02d}")
        for hour in range(9, 16)
        for minute in range(60)
    ]


def test_validate_sessions_accepts_scheduled_early_close_and_skips_missing_one() -> None:
    early_day = date(2025, 7, 3)
    stamps = [
        timestamp_for(early_day, f"{hour:02d}:{minute:02d}")
        for hour in range(9, 13)
        for minute in range(60)
    ]
    report = validate_sessions(stamps)

    assert report["ok"] is True, report["errors"]
    assert report["scheduled_early_close_sessions"] == ["2025-07-03"]
    assert report["sessions"][0]["expected_end"] == "13:00"

    skipped = validate_sessions(_full_session(date(2025, 7, 2)) + _full_session(date(2025, 7, 7)))
    assert skipped["ok"] is True, skipped["errors"]
    assert skipped["skipped_early_close_sessions"] == ["2025-07-03"]


def test_synthetic_build_session_is_deterministic() -> None:
    day = date(2025, 6, 3)
    first = build_session(day, Settings())
    second = build_session(day, Settings())
    assert [bar.close for bar in first["NQ"]] == [bar.close for bar in second["NQ"]]
