"""Modelos públicos de respuesta que reflejan los tipos del frontend.

El frontend consume ``/api`` con interfaces TypeScript en ``frontend/src/types.ts``.
Estos modelos existen para que ``/openapi.json`` documente esos campos y para que
FastAPI valide la forma de las respuestas. Llevan ``extra="allow"`` cuando el
motor devuelve métricas adicionales que el frontend no consume: el contrato
declara lo necesario sin recortar la respuesta.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Phase(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: str
    label: str
    status: Literal[
        "pending", "in_progress", "confirmed", "rejected", "expired", "waiting"
    ]
    detail: str
    ts: int | None


class Quote(BaseModel):
    model_config = ConfigDict(extra="allow")

    symbol: str
    last: float
    change: float
    change_pct: float
    ts: int | None
    volume: float


class OHLC(BaseModel):
    model_config = ConfigDict(extra="allow")

    t: int
    o: float
    h: float
    # Campo del contrato OHLC (se llama "l" en el CSV y la API).
    l: float  # noqa: E741
    c: float
    v: float


class ChartPoint(BaseModel):
    model_config = ConfigDict(extra="allow")

    t: int
    c: float


class Marker(BaseModel):
    model_config = ConfigDict(extra="allow")

    ts: int
    price: float
    type: str
    direction: str
    label: str


class OpeningRange(BaseModel):
    model_config = ConfigDict(extra="allow")

    date: str
    start_ts: int
    end_ts: int
    high: float
    low: float
    mid: float
    width: float
    width_pct: float
    bars: int
    complete: bool


class SmtInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    bias: Literal["bullish", "bearish"]
    level: float
    primary_prev: float
    primary_last: float
    reference_prev: float
    reference_last: float
    confirm_ts: int
    expires_ts: int
    pivot_ts: int


class BreakoutInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    direction: Literal["long", "short"]
    level: float
    close: float
    ts: int
    confirm_ts: int
    timeframe: str
    type: str
    failed: bool | None = None


class RetestInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    level: float
    name: str
    touch_ts: int
    touch_price: float
    tolerance_ticks: int


class Signal(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    ts: int
    direction: Literal["long", "short"]
    entry_price: float
    stop: float
    target: float
    qty: int
    risk_amount: float
    signal_type: str
    entry_reason: str
    reference_level: float
    breakout_level: float
    smt_bias: str | None


class Position(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    symbol: str
    direction: Literal["long", "short"]
    qty: int
    entry_price: float
    entry_ts: int
    stop: float
    target: float
    initial_stop: float
    risk_amount: float
    signal_id: str
    signal_type: str
    entry_reason: str
    mode: str
    current_price: float
    unrealized: float
    r_multiple: float
    mfe_r: float | None = None
    mae_r: float | None = None
    mfe_usd: float | None = None
    mae_usd: float | None = None
    open_drawdown: float | None = None


class Order(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    symbol: str
    side: Literal["buy", "sell"]
    qty: int
    order_type: str
    limit_price: float | None
    role: Literal["entry", "stop", "target"]
    status: str
    created_ts: int
    filled_ts: int | None
    filled_price: float | None
    reason: str


class Trade(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    mode: str
    symbol: str
    direction: Literal["long", "short"]
    qty: int
    entry_ts: int
    entry_price: float
    exit_ts: int
    exit_price: float
    stop: float
    target: float
    pnl: float
    gross_pnl: float
    fees: float
    r_multiple: float
    risk_amount: float
    signal_type: str
    entry_reason: str
    exit_reason: str
    duration_sec: int
    mfe_r: float | None = None
    mae_r: float | None = None
    mfe_usd: float | None = None
    mae_usd: float | None = None
    open_drawdown: float | None = None
    contract: str | None = None
    expiry: str | None = None
    meta: dict[str, Any] | None = None
    notes: str = ""
    tags: list[str] = Field(default_factory=list)
    screenshot: str = ""


class JournalUpdate(BaseModel):
    notes: str | None = None
    tags: list[str] | str | None = None
    screenshot: str | None = None


class RHistogramBucket(BaseModel):
    label: str
    count: int


class WeeklyReview(BaseModel):
    week_start: str
    week_end: str
    trades: int
    wins: int
    losses: int
    breakeven: int
    win_rate: float
    expectancy: float
    expectancy_r: float
    profit_factor: float | None
    net_profit: float
    max_drawdown: float
    max_drawdown_pct: float
    r_histogram: list[RHistogramBucket]


class TagStats(BaseModel):
    tag: str
    trades: int
    wins: int
    losses: int
    win_rate: float
    net_pnl: float
    profit_factor: float | None
    avg_r: float


class TagStatsResponse(BaseModel):
    tags: list[TagStats]


class MonteCarloResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    simulations: int
    horizon_sessions: int
    block_sessions: int
    risk_per_trade: float
    max_loss: float
    profit_target: float
    p_max_loss: float
    p_target: float
    p_neither: float
    expected_max_drawdown: float
    expected_max_drawdown_r: float
    p95_max_drawdown: float
    worst_max_drawdown: float
    expected_final_pnl: float
    mean_trades: float
    sessions: int
    trades: int


class PaperGoalHistogramBucket(BaseModel):
    key: str
    label: str
    count: int


class PaperGoalCumulativePoint(BaseModel):
    trade: int
    pf: float | None


class PaperGoalInfo(BaseModel):
    start: str | None
    target_trades: int
    target_pf: float
    trades: int
    wins: int
    losses: int
    flat: int
    gross_profit: float
    gross_loss: float
    profit_factor: float | None
    has_losses: bool
    has_wins: bool
    win_rate: float
    avg_r: float
    avg_win: float
    avg_loss: float
    payoff_ratio: float | None
    breakeven_win_rate: float | None
    beats_breakeven: bool | None
    expectancy: float
    net: float
    max_drawdown: float
    max_drawdown_days: float
    drawdown_days: float
    longest_loss_streak: int
    longest_loss_streak_pnl: float
    longest_win_streak: int
    longest_win_streak_pnl: float
    recovery_factor: float | None
    r_histogram: list[PaperGoalHistogramBucket]
    pf_without_best: float | None
    pf_without_top3: float | None
    net_without_best: float
    net_without_top3: float
    cumulative_pf: list[PaperGoalCumulativePoint]
    r_std: float | None
    t_stat: float | None
    t_trades_needed: int | None
    avg_hold_hours: float | None
    avg_win_hold_hours: float | None
    avg_loss_hold_hours: float | None
    days: int
    trades_to_go: int
    progress_pct: float
    trades_per_day: float | None
    eta_days: float | None
    eta_date: str | None
    on_track: bool
    reached: bool
    status: str


class CostStressScenario(BaseModel):
    multiple: float
    net: float
    delta: float
    net_pct: float
    profit_factor: float | None
    wins: int
    losses: int
    measured: int


class SlippageScenario(BaseModel):
    bps_per_side: float
    extra_cost: float
    net: float
    delta: float
    net_pct: float
    profit_factor: float | None
    wins: int
    losses: int
    measured: int
    skipped: int


class CostStressResponse(BaseModel):
    trades: int
    measured: int
    unmeasured: int
    initial_capital: float
    net_total: float
    net_total_pct: float
    fees_total: float
    net_before_fees: float
    fees_per_trade: float | None
    fees_share_of_gross_pct: float | None
    break_even_fee_multiple: float | None
    profitable_before_fees: bool
    scenarios: list[CostStressScenario]
    slippage_scenarios: list[SlippageScenario]
    slippage_skipped: int
    ready: bool
    note: str


class BenchmarkWindow(BaseModel):
    start_ts: str
    end_ts: str
    start_price: float
    end_price: float
    bars: int


class BenchmarkResponse(BaseModel):
    available: bool
    reason: str | None
    trades: int
    measured: int
    unmeasured: int
    initial_capital: float
    ready: bool
    window: BenchmarkWindow | None
    bot_pnl: float | None
    bot_return_pct: float | None
    buy_hold_pnl: float | None
    buy_hold_return_pct: float | None
    difference_pct: float | None
    outperformed: bool | None
    bot_max_drawdown_pct: float | None
    buy_hold_max_drawdown_pct: float | None
    note: str


class ExitQualityGroup(BaseModel):
    count: int
    avg_mfe_r: float | None
    avg_mae_r: float | None
    avg_realized_r: float | None
    avg_giveback_r: float | None = None
    avg_capture_pct: float | None = None
    pct_went_negative: float | None = None
    pct_mfe_above_half_r: float | None = None


class ExitQualityRow(BaseModel):
    id: str | None
    direction: str
    exit_reason: str
    realized_r: float | None
    mfe_r: float | None
    mae_r: float | None
    capture: float | None
    giveback_r: float | None


class ExitQualityResponse(BaseModel):
    trades: int
    measured: int
    unmeasured: int
    available: bool
    reason: str | None
    ready: bool
    avg_mfe_r: float | None
    avg_mae_r: float | None
    avg_realized_r: float | None
    winners: ExitQualityGroup
    losers: ExitQualityGroup
    stopped: ExitQualityGroup
    left_on_table_r: float | None
    rows: list[ExitQualityRow]
    rows_total: int
    rows_truncated: bool
    note: str


class RiskSizingLevel(BaseModel):
    risk_pct: float
    ruin_probability: float
    loss_probability: float
    median_final_multiple: float | None
    p05_final_multiple: float | None
    p95_final_multiple: float | None
    median_max_drawdown_pct: float | None
    p95_max_drawdown_pct: float | None
    expected_growth_pct: float


class RiskSizingResponse(BaseModel):
    trades: int
    measured: int
    unmeasured: int
    wins: int
    losses: int
    flats: int
    initial_capital: float | None
    current_risk_pct: float | None
    win_rate: float | None
    loss_rate: float | None
    avg_win_r: float | None
    avg_loss_r: float | None
    payoff: float | None
    expectancy_r: float | None
    kelly_pct: float | None
    half_kelly_pct: float | None
    quarter_kelly_pct: float | None
    levels: list[RiskSizingLevel]
    runs: int
    horizon: int
    ruin_pct: float
    seed: int
    ready: bool
    small_sample: bool
    method: str
    note: str


class AnalyticsResponse(BaseModel):
    paper_goal: PaperGoalInfo
    cost_stress: CostStressResponse
    benchmark: BenchmarkResponse
    exit_quality: ExitQualityResponse
    risk_sizing: RiskSizingResponse


class EquityPoint(BaseModel):
    model_config = ConfigDict(extra="allow")

    ts: int
    equity: float


class DailyBucket(BaseModel):
    key: str
    label: str
    pnl: float


class MonthlyBucket(BaseModel):
    key: str
    label: str
    trades: int
    pnl: float
    wins: int
    win_rate: float


class HourBucket(BaseModel):
    key: int
    label: str
    trades: int
    pnl: float
    wins: int
    win_rate: float


class DirectionBucket(BaseModel):
    key: str
    label: str
    trades: int
    pnl: float
    wins: int
    win_rate: float


class SignalBucket(BaseModel):
    key: str
    label: str
    trades: int
    pnl: float
    wins: int
    win_rate: float


class WeekdayBucket(BaseModel):
    key: int
    label: str
    trades: int
    pnl: float
    wins: int


class DayBucket(BaseModel):
    date: str
    trades: int
    pnl: float
    wins: int
    win_rate: float


class Distribution(BaseModel):
    wins: int
    losses: int
    breakeven: int


class Stats(BaseModel):
    model_config = ConfigDict(extra="allow")

    trades: int
    wins: int
    losses: int
    breakeven: int
    win_rate: float
    profit_factor: float | None
    expectancy: float
    net_profit: float
    gross_profit: float
    gross_loss: float
    fees: float
    avg_win: float
    avg_loss: float
    avg_trade: float
    avg_r: float
    r_std: float | None = None
    t_stat: float | None = None
    t_trades_needed: int | None = None
    pf_without_best: float | None = None
    pf_without_top3: float | None = None
    net_without_best: float | None = None
    net_without_top3: float | None = None
    avg_mfe_r: float | None = None
    avg_mae_r: float | None = None
    avg_open_drawdown: float | None = None
    max_open_drawdown: float | None = None
    max_open_drawdown_pct: float | None = None
    open_drawdown: float | None = None
    open_drawdown_pct: float | None = None
    avg_mfe: float | None = None
    avg_mae: float | None = None
    total_r: float
    avg_win_r: float
    avg_loss_r: float
    best_trade: float
    worst_trade: float
    max_drawdown: float
    max_drawdown_pct: float
    sharpe: float | None
    sortino: float | None
    best_win_streak: int
    worst_loss_streak: int
    avg_duration_sec: int
    equity_curve: list[EquityPoint]
    daily: list[DailyBucket]
    monthly: list[MonthlyBucket]
    by_hour: list[HourBucket]
    by_direction: list[DirectionBucket]
    by_signal: list[SignalBucket]
    by_weekday: list[WeekdayBucket]
    by_day: list[DayBucket] = Field(default_factory=list)
    distribution: Distribution


class EventItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    ts: int
    level: str
    category: str
    message: str
    meta: dict[str, Any] | None = None


class DatasetRange(BaseModel):
    model_config = ConfigDict(extra="allow")

    first_ts: int | None
    last_ts: int | None
    first_et: str | None
    last_et: str | None


class DatasetSessions(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int
    available: int
    dates: list[str]


class DatasetInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    series_id: str | None = None
    selected_id: str | None = None
    kind: str
    source: str | None = None
    schema_version: str | None = None
    path: str | None = None
    file_name: str | None = None
    file_hash: str | None = None
    row_count: int | None = None
    common_bars: int | None = None
    contracts: dict[str, list[str]] = Field(default_factory=dict)
    contract_column: bool | None = None
    contracts_declared: bool | None = None
    expiry_column: bool | None = None
    contract_expiries: dict[str, str] = Field(default_factory=dict)
    series_mode: str | None = None
    contracts_by_session: dict[str, dict[str, str]] = Field(default_factory=dict)
    expiry_by_session: dict[str, dict[str, str]] = Field(default_factory=dict)
    rolls: list[dict[str, Any]] = Field(default_factory=list)
    roll_sessions: list[str] = Field(default_factory=list)
    excluded_sessions: list[str] = Field(default_factory=list)
    all_sessions: list[str] = Field(default_factory=list)
    range: DatasetRange | None = None
    selected_range: DatasetRange | None = None
    requested_start: str | None = None
    selection: str | None = None
    sessions: DatasetSessions | None = None
    aligned: bool | None = None
    gaps: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    generator: str | None = None
    generator_version: str | None = None


class FeedInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    kind: str
    label: str
    quality: str
    connected: bool
    detail: str
    simulated: bool | None = None
    source: str | None = None
    path: str | None = None
    dataset_id: str | None = None
    series_id: str | None = None
    file_hash: str | None = None
    schema_version: str | None = None
    contracts: dict[str, list[str]] | None = None
    contract_column: bool | None = None
    contracts_declared: bool | None = None
    expiry_column: bool | None = None
    contract_expiries: dict[str, str] | None = None
    series_mode: str | None = None
    contracts_by_session: dict[str, dict[str, str]] | None = None
    rolls: list[dict[str, Any]] | None = None
    roll_sessions: list[str] | None = None
    excluded_sessions: list[str] | None = None
    range: DatasetRange | None = None
    sessions: int | None = None
    all_sessions: list[str] | None = None
    bars: int | None = None
    first_ts: int | None = None
    last_ts: int | None = None
    aligned: bool | None = None
    validation: dict[str, Any] | None = None
    session: str | None = None
    last_bar_ts: int | None = None
    last_update_ms: int | None = None
    stale: bool | None = None
    delayed: bool | None = None


class AmbiguousBar(BaseModel):
    model_config = ConfigDict(extra="allow")

    ts: int
    direction: Literal["long", "short"]
    open: float
    high: float
    low: float
    close: float
    stop: float
    target: float
    gap_stop: bool
    gap_target: bool
    resolution: str
    mfe_r: float | None = None
    mae_r: float | None = None
    open_drawdown: float | None = None
    trade_id: str | None = None
    exit_price: float | None = None
    pnl: float | None = None


class SnapshotSession(BaseModel):
    date: str | None
    or_start: str
    or_end: str
    timezone: str
    trade_window_start: str
    trade_window_end: str
    close_time: str


class SnapshotAssessment(BaseModel):
    phases: list[Phase]
    breakout: BreakoutInfo | None
    smt: SmtInfo | None
    retest: RetestInfo | None
    reject: str | None
    signal: Signal | None
    reference_level: float | None
    atr: float | None


class SnapshotRisk(BaseModel):
    model_config = ConfigDict(extra="allow")

    equity: float
    day_start_equity: float
    daily_pnl: float
    daily_pnl_pct: float
    open_pnl: float = 0.0
    cum_pnl: float
    risk_per_trade_pct: float
    risk_open_pct: float
    risk_open_amount: float
    trades_today: int
    max_trades_per_day: int
    daily_loss_limit: float
    daily_loss_remaining: float = 0.0
    daily_loss_hit: bool = False
    daily_brake: bool = False
    daily_brake_reason: str | None = None
    daily_profit_limit: float | None
    max_daily_loss_pct: float
    vol_sizing_enabled: bool = False
    vol_scale: float = 1.0
    prop: dict[str, Any] = Field(default_factory=dict)
    max_drawdown_pct: float
    open_drawdown: float
    open_drawdown_pct: float
    max_open_drawdown: float
    emergency: bool
    emergency_reason: str | None
    blocked_reason: str | None
    initial_capital: float


class SnapshotAmbiguous(BaseModel):
    count: int
    recent: list[AmbiguousBar]


class SnapshotChart(BaseModel):
    bars: list[OHLC]
    nq: list[ChartPoint]
    es: list[ChartPoint]
    markers: list[Marker]
    smt: SmtInfo | None


class HistoricalSeriesRow(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: Literal["bruto", "neto", "neto_doble"]
    label: str
    trades: int
    net_profit: float
    profit_factor: float | None
    win_rate: float
    wins: int
    losses: int


class HistoricalSeriesBreakdown(BaseModel):
    model_config = ConfigDict(extra="allow")

    bruto: float
    commission: float
    slippage: float
    entry_price: float
    neto: float
    neto_doble: float


class HistoricalSeries(BaseModel):
    model_config = ConfigDict(extra="allow")

    commission_per_contract_side: float
    slippage_ticks: int
    series: list[HistoricalSeriesRow]
    breakdown: HistoricalSeriesBreakdown


class PaperCurrent(BaseModel):
    model_config = ConfigDict(extra="allow")

    config_sha256: str | None
    trades: int
    stats: Stats


class BrokerMismatch(BaseModel):
    kind: str
    symbol: str
    order_id: str
    detail: str
    fix: str


class BrokerPositionInfo(BaseModel):
    symbol: str
    direction: str
    qty: int
    entry_price: float
    stop: float | None
    target: float | None
    order_id: str
    entry_ts: int | None


class BrokerOrderInfo(BaseModel):
    order_id: str
    symbol: str
    side: str
    qty: int
    entry_type: str
    entry_price: float | None
    stop: float
    target: float
    status: str


class BrokerReconcile(BaseModel):
    ok: bool
    mismatches: list[BrokerMismatch]
    positions: list[BrokerPositionInfo]
    orders: list[BrokerOrderInfo]
    ts: int


class BrokerStatus(BaseModel):
    connected: bool
    kind: str | None
    last_reconcile: BrokerReconcile | None


class BrokerConnectRequest(BaseModel):
    kind: str = "simulated"


class BrokerConnectResponse(BaseModel):
    ok: bool
    message: str
    broker: BrokerStatus
    report: BrokerReconcile


class BrokerDisconnectResponse(BaseModel):
    ok: bool
    message: str
    broker: BrokerStatus


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="allow")

    server_time: int
    status: str
    has_run: bool = False
    mode: str
    instrument: str
    reference_symbol: str
    comparison_symbol: str
    data: FeedInfo
    session: SnapshotSession
    quotes: dict[str, Quote]
    opening_range: OpeningRange | None
    assessment: SnapshotAssessment
    position: Position | None
    orders: list[Order]
    broker: BrokerStatus | None = None
    risk: SnapshotRisk
    stats: Stats
    historical_series: HistoricalSeries
    day_stats: Stats
    recent_trades: list[Trade]
    ambiguous_bars: SnapshotAmbiguous
    events: list[EventItem]
    chart: SnapshotChart
    config: dict[str, Any]
    settings: dict[str, Any]
    config_sha256: str | None
    config_broken: dict[str, Any] | None = None
    paper_current: PaperCurrent


class TradesResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    items: list[Trade]
    total: int
    limit: int
    offset: int


class TradeBarsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    trade_id: str
    session: str | None
    bars: list[OHLC]
    count: int
    source: str


class EventsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    items: list[EventItem]


class OrdersResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    items: list[Order]
    position: Position | None


class ChartHistoryResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    bars: list[OHLC]
    count: int
    session: str | None


class PresetSample(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["activity", "no_trades", "insufficient"]
    active_presets: int = Field(ge=0)
    total_presets: int = Field(ge=0)
    sessions: int = Field(ge=0)
    days_requested: int = Field(ge=0)
    min_sessions: int = Field(ge=1)
    detail: str = Field(min_length=1)


class PresetCatalogEntry(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: str
    label: str
    group: str
    description: str
    default: bool
    patch: dict[str, Any]


class PresetCatalogSample(BaseModel):
    model_config = ConfigDict(extra="allow")

    provider: str
    kind: Literal["csv", "synthetic"]
    path: str | None
    file_name: str | None
    series_mode: str
    exclude_roll_sessions: bool


class PresetCatalogResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    presets: list[PresetCatalogEntry]
    default: list[str]
    count: int
    total: int
    sample: PresetCatalogSample
    note: str


class BacktestVariant(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    variant: str
    created_ts: int
    label: str
    data_source: Literal["csv", "synthetic"]
    data_quality: str
    dataset: dict[str, Any] | None = None
    dataset_id: str | None = None
    data_range: dict[str, Any] | None = None
    is_synthetic: bool
    config: dict[str, Any]
    metrics: dict[str, Any]
    diagnostics: dict[str, Any]
    trades: list[dict[str, Any]]
    equity: list[EquityPoint]
    days_detail: list[dict[str, Any]]
    funnel: dict[str, Any]


class BacktestVariantsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    backtest_run_id: str | None = None
    variants: list[BacktestVariant]
    data_source: Literal["csv", "synthetic"]


class UpdateStatus(BaseModel):
    model_config = ConfigDict(extra="allow")

    ok: bool
    available: bool
    current_commit: str | None
    current_commit_full: str | None
    latest_commit: str | None
    latest_commit_full: str | None
    behind: int
    ahead: int
    changes: list[str]
    change_count: int
    branch: str | None
    dirty: bool
    can_apply: bool
    reason: str | None
    blocked_reason: str | None
    engine_busy: bool
    checked_at: int
    cached: bool
    error: str | None


class UpdateApplyResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    ok: bool
    updated: bool
    previous_commit: str | None = None
    current_commit: str | None = None
    changes: list[str] | None = None
    change_count: int | None = None
    message: str


class SystemAppInfo(BaseModel):
    version: str
    commit: str | None
    python_version: str
    uptime_sec: int


class SystemEngineInfo(BaseModel):
    status: str
    running: bool
    feed_kind: str
    feed_label: str
    last_bar_ts: int | None
    last_bar_et: str | None
    stale: bool


class SystemStorageInfo(BaseModel):
    db_path: str
    db_exists: bool
    db_size_mb: float
    data_path: str
    data_size_mb: float
    disk_free_mb: float | None
    disk_total_mb: float | None
    disk_free_pct: float | None
    min_free_mb: int


class SystemUpdateInfo(BaseModel):
    checked: bool
    available: bool | None
    current_commit: str | None
    latest_commit: str | None
    behind: int
    change_count: int
    checked_at: int | None
    error: str | None


class SystemStatus(BaseModel):
    ok: bool
    status: Literal["ok", "warning"]
    time: int
    app: SystemAppInfo
    engine: SystemEngineInfo
    storage: SystemStorageInfo
    update: SystemUpdateInfo
    checks: dict[str, Literal["ok", "warning"]]


class MarketStatus(BaseModel):
    now_et: str
    session_start: str
    session_end: str
    is_open: bool
    next_open: str
    feed_kind: Literal["simulated", "csv", "live"]
    state: Literal["open", "closed", "replay", "csv"]


class LabSliceGroup(BaseModel):
    key: str
    label: str
    n: int
    mean_r: float | None
    profit_factor: float | None
    t_stat: float | None
    insufficient: bool
    note: str


class LabSlicesResponse(BaseModel):
    trades: int
    min_n: int
    note: str
    bars_used: bool
    slices: dict[str, list[LabSliceGroup]]


class LabIdea(BaseModel):
    id: int
    created_ts: int
    date: str
    name: str
    hypothesis: str
    change_proposed: str
    change_json: dict[str, Any]
    motivating_stat: str
    stat_ref: dict[str, Any]
    status: str
    result: str
    result_json: dict[str, Any]
    prereg_path: str
    hypothesis_id: str
    attempts: int
    updated_ts: int
    source: str


class LabLastRun(BaseModel):
    at: int
    date: str
    status: str
    message: str
    ideas_added: int
    model: str
    source: str


class LabLlmInfo(BaseModel):
    configured: bool
    source: str
    base_url: str
    model: str
    api_key_set: bool
    cost: str
    note: str


class LabIdeasResponse(BaseModel):
    items: list[LabIdea]
    learned: list[LabIdea]
    last_run: LabLastRun | None
    last_attempt: LabLastRun | None
    llm: LabLlmInfo


class LabRunResponse(BaseModel):
    ok: bool
    message: str
    ideas_added: int
    ideas: list[LabIdea]
    dropped: int
    model: str
    last_run: LabLastRun | None
    last_attempt: LabLastRun | None
    llm: LabLlmInfo
    status: Literal["running", "done", "error"] | None = None
    job_id: str | None = None
    code: Literal["rate_limited", "timeout", "unavailable"] | None = None
    retry_after: int | None = None


class LabTestResponse(BaseModel):
    ok: bool
    idea: LabIdea
    message: str
    already_tested: bool


class DatasetFileStatus(BaseModel):
    key: Literal["provenance", "qa", "validator", "summary"]
    path: str
    exists: bool
    bytes: int | None
    error: str | None


class DatasetPlan(BaseModel):
    provider: str
    dataset: str
    bar_schema: str
    definition_schema: str
    symbols: list[str]
    development_start: str
    development_end: str


class DatasetDateRange(BaseModel):
    start: str | None
    end: str | None


class DatasetSessionCounts(BaseModel):
    calendar: int | None
    evaluated: int | None
    development: int | None
    holdout: int | None
    roll_sessions: int | None
    early_closes: int | None


class DatasetRows(BaseModel):
    total: int | None
    by_root: dict[str, int]


class DatasetContracts(BaseModel):
    expected: int | None
    found: int | None


class DatasetFills(BaseModel):
    count: int | None
    proportion: str | None


class DatasetSummary(BaseModel):
    source: str | None
    dataset: str | None
    bar_schema: str | None
    symbols: list[str]
    range: DatasetDateRange
    sessions: DatasetSessionCounts
    rows: DatasetRows
    contracts: DatasetContracts
    fills: DatasetFills
    snapshot_id: str | None
    created_at_utc: str | None


class DatasetQaGate(BaseModel):
    id: str
    ok: bool | None


class DatasetQa(BaseModel):
    status: str | None
    passed: bool | None
    gates: list[DatasetQaGate]
    passed_gates: int
    failed_gates: int
    pending_gates: int
    sessions: int | None
    bars_compared: int | None
    discrepancies: int
    secondary_source: str | None
    justification: str | None


class DatasetValidator(BaseModel):
    ok: bool | None
    aligned: bool | None
    common_bars: int | None
    all_common_bars: int | None
    sessions: int | None
    all_sessions: int | None
    invalid_sessions: int | None
    missing_sessions: int | None
    errors: list[str]
    warnings: list[str]
    dataset_id: str | None
    series_id: str | None
    file_hash: str | None


class DatasetQuery(BaseModel):
    name: str
    dataset: str | None
    schema_name: str | None
    stype_in: str | None
    stype_out: str | None
    symbols: list[str]
    start: str | None
    end: str | None
    encoding: str | None
    compression: str | None


class DatasetHash(BaseModel):
    label: str
    value: str


class DatasetAcceptanceGate(BaseModel):
    id: str
    ok: bool | None
    status: str | None


class DatasetProvenance(BaseModel):
    schema_version: str | None
    snapshot_id: str | None
    created_at_utc: str | None
    pipeline_spec_version: str | None
    pipeline_version: str | None
    databento_client: str | None
    queries: list[DatasetQuery]
    hashes: list[DatasetHash]
    acceptance: list[DatasetAcceptanceGate]
    warnings: list[str]


class DatasetHoldout(BaseModel):
    label: str
    sealed: bool
    start: str
    end: str


class DatasetStatus(BaseModel):
    status: Literal["empty", "ready", "review"]
    status_text: str
    read_only: bool
    exists: dict[str, bool]
    files: list[DatasetFileStatus]
    plan: DatasetPlan
    summary: DatasetSummary
    qa: DatasetQa
    validator: DatasetValidator
    provenance: DatasetProvenance
    holdout: DatasetHoldout
    next_eligible_session: str
