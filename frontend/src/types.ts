export type PhaseStatus = 'pending' | 'in_progress' | 'confirmed' | 'rejected' | 'expired' | 'waiting';

export interface Phase {
  key: string;
  label: string;
  status: PhaseStatus;
  detail: string;
  ts: number | null;
}

export interface Quote {
  symbol: string;
  last: number;
  change: number;
  change_pct: number;
  ts: number | null;
  volume: number;
}

export interface OHLC {
  t: number;
  o: number;
  h: number;
  l: number;
  c: number;
  v: number;
}

export interface Marker {
  ts: number;
  price: number;
  type: string;
  direction: string;
  label: string;
}

export interface OpeningRange {
  date: string;
  start_ts: number;
  end_ts: number;
  high: number;
  low: number;
  mid: number;
  width: number;
  width_pct: number;
  bars: number;
  complete: boolean;
}

export interface SmtInfo {
  bias: 'bullish' | 'bearish';
  level: number;
  primary_prev: number;
  primary_last: number;
  reference_prev: number;
  reference_last: number;
  confirm_ts: number;
  expires_ts: number;
  pivot_ts: number;
}

export interface BreakoutInfo {
  direction: 'long' | 'short';
  level: number;
  close: number;
  ts: number;
  confirm_ts: number;
  timeframe: string;
  type: string;
  failed?: boolean;
}

export interface RetestInfo {
  level: number;
  name: string;
  touch_ts: number;
  touch_price: number;
  tolerance_ticks: number;
}

export interface Signal {
  id: string;
  ts: number;
  direction: 'long' | 'short';
  entry_price: number;
  stop: number;
  target: number;
  qty: number;
  risk_amount: number;
  signal_type: string;
  entry_reason: string;
  reference_level: number;
  breakout_level: number;
  smt_bias: string | null;
}

export interface Position {
  id: string;
  symbol: string;
  direction: 'long' | 'short';
  qty: number;
  entry_price: number;
  entry_ts: number;
  stop: number;
  target: number;
  initial_stop: number;
  risk_amount: number;
  signal_id: string;
  signal_type: string;
  entry_reason: string;
  mode: string;
  current_price: number;
  unrealized: number;
  r_multiple: number;
  mfe_r?: number;
  mae_r?: number;
  mfe_usd?: number;
  mae_usd?: number;
  open_drawdown?: number;
}

export interface Order {
  id: string;
  symbol: string;
  side: 'buy' | 'sell';
  qty: number;
  order_type: string;
  limit_price: number | null;
  role: 'entry' | 'stop' | 'target';
  status: string;
  created_ts: number;
  filled_ts: number | null;
  filled_price: number | null;
  reason: string;
}

export interface Trade {
  id: string;
  mode: string;
  symbol: string;
  direction: 'long' | 'short';
  qty: number;
  entry_ts: number;
  entry_price: number;
  exit_ts: number;
  exit_price: number;
  stop: number;
  target: number;
  pnl: number;
  gross_pnl: number;
  fees: number;
  r_multiple: number;
  risk_amount: number;
  signal_type: string;
  entry_reason: string;
  exit_reason: string;
  duration_sec: number;
  mfe_r?: number;
  mae_r?: number;
  mfe_usd?: number;
  mae_usd?: number;
  open_drawdown?: number;
  contract?: string;
  expiry?: string | null;
  meta?: Record<string, unknown>;
  notes?: string;
  tags?: string[];
  screenshot?: string;
}

export interface JournalUpdate {
  notes?: string | null;
  tags?: string[] | string | null;
  screenshot?: string | null;
}

export interface RHistogramBucket {
  label: string;
  count: number;
}

export interface WeeklyReview {
  week_start: string;
  week_end: string;
  trades: number;
  wins: number;
  losses: number;
  breakeven: number;
  win_rate: number;
  expectancy: number;
  expectancy_r: number;
  profit_factor: number | null;
  net_profit: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  r_histogram: RHistogramBucket[];
}

export interface TagStats {
  tag: string;
  trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  net_pnl: number;
  profit_factor: number | null;
  avg_r: number;
}

export interface TagStatsResponse {
  tags: TagStats[];
}

export interface EquityPoint {
  ts: number;
  equity: number;
}

export interface DayBucket {
  date: string;
  trades: number;
  pnl: number;
  wins: number;
  win_rate: number;
}

export interface Stats {
  trades: number;
  wins: number;
  losses: number;
  breakeven: number;
  win_rate: number;
  profit_factor: number | null;
  expectancy: number;
  net_profit: number;
  gross_profit: number;
  gross_loss: number;
  fees: number;
  avg_win: number;
  avg_loss: number;
  avg_trade: number;
  avg_r: number;
  r_std?: number | null;
  t_stat?: number | null;
  t_trades_needed?: number | null;
  pf_without_best?: number | null;
  pf_without_top3?: number | null;
  net_without_best?: number | null;
  net_without_top3?: number | null;
  avg_mfe_r?: number;
  avg_mae_r?: number;
  avg_open_drawdown?: number;
  max_open_drawdown?: number;
  max_open_drawdown_pct?: number;
  open_drawdown?: number;
  open_drawdown_pct?: number;
  avg_mfe?: number;
  avg_mae?: number;
  total_r: number;
  avg_win_r: number;
  avg_loss_r: number;
  best_trade: number;
  worst_trade: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  sharpe: number | null;
  sortino: number | null;
  best_win_streak: number;
  worst_loss_streak: number;
  avg_duration_sec: number;
  equity_curve: EquityPoint[];
  daily: Array<{ key: string; label: string; pnl: number }>;
  monthly: Array<{ key: string; label: string; trades: number; pnl: number; wins: number; win_rate: number }>;
  by_hour: Array<{ key: number; label: string; trades: number; pnl: number; wins: number; win_rate: number }>;
  by_direction: Array<{ key: string; label: string; trades: number; pnl: number; wins: number; win_rate: number }>;
  by_signal: Array<{ key: string; label: string; trades: number; pnl: number; wins: number; win_rate: number }>;
  by_weekday: Array<{ key: number; label: string; trades: number; pnl: number; wins: number }>;
  by_day?: DayBucket[];
  distribution: { wins: number; losses: number; breakeven: number };
}

export interface MonteCarloRequest {
  risk_per_trade: number;
  max_loss: number;
  profit_target: number;
  horizon_sessions?: number;
  simulations?: number;
  block_sessions?: number;
  trailing?: boolean;
  period?: string;
}

export interface MonteCarloResponse {
  simulations: number;
  horizon_sessions: number;
  block_sessions: number;
  risk_per_trade: number;
  max_loss: number;
  profit_target: number;
  p_max_loss: number;
  p_target: number;
  p_neither: number;
  expected_max_drawdown: number;
  expected_max_drawdown_r: number;
  p95_max_drawdown: number;
  worst_max_drawdown: number;
  expected_final_pnl: number;
  mean_trades: number;
  sessions: number;
  trades: number;
}

export interface PaperGoalInfo {
  start: string | null;
  target_trades: number;
  target_pf: number;
  trades: number;
  wins: number;
  losses: number;
  flat: number;
  gross_profit: number;
  gross_loss: number;
  profit_factor: number | null;
  has_losses: boolean;
  has_wins: boolean;
  win_rate: number;
  avg_r: number;
  avg_win: number;
  avg_loss: number;
  payoff_ratio: number | null;
  breakeven_win_rate: number | null;
  beats_breakeven: boolean | null;
  expectancy: number;
  net: number;
  max_drawdown: number;
  max_drawdown_days: number;
  drawdown_days: number;
  longest_loss_streak: number;
  longest_loss_streak_pnl: number;
  longest_win_streak: number;
  longest_win_streak_pnl: number;
  recovery_factor: number | null;
  r_histogram: Array<{ key: string; label: string; count: number }>;
  pf_without_best: number | null;
  pf_without_top3: number | null;
  net_without_best: number;
  net_without_top3: number;
  cumulative_pf: Array<{ trade: number; pf: number | null }>;
  r_std: number | null;
  t_stat: number | null;
  t_trades_needed: number | null;
  avg_hold_hours: number | null;
  avg_win_hold_hours: number | null;
  avg_loss_hold_hours: number | null;
  days: number;
  trades_to_go: number;
  progress_pct: number;
  trades_per_day: number | null;
  eta_days: number | null;
  eta_date: string | null;
  on_track: boolean;
  reached: boolean;
  status: 'empty' | 'on_track' | 'below' | 'passed';
}

export interface CostStressScenario {
  multiple: number;
  net: number;
  delta: number;
  net_pct: number;
  profit_factor: number | null;
  wins: number;
  losses: number;
  measured: number;
}

export interface SlippageScenario {
  bps_per_side: number;
  extra_cost: number;
  net: number;
  delta: number;
  net_pct: number;
  profit_factor: number | null;
  wins: number;
  losses: number;
  measured: number;
  skipped: number;
}

export interface CostStressResponse {
  trades: number;
  measured: number;
  unmeasured: number;
  initial_capital: number;
  net_total: number;
  net_total_pct: number;
  fees_total: number;
  net_before_fees: number;
  fees_per_trade: number | null;
  fees_share_of_gross_pct: number | null;
  break_even_fee_multiple: number | null;
  profitable_before_fees: boolean;
  scenarios: CostStressScenario[];
  slippage_scenarios: SlippageScenario[];
  slippage_skipped: number;
  ready: boolean;
  note: string;
}

export interface BenchmarkResponse {
  available: boolean;
  reason: string | null;
  trades: number;
  measured: number;
  unmeasured: number;
  initial_capital: number;
  ready: boolean;
  window: {
    start_ts: string;
    end_ts: string;
    start_price: number;
    end_price: number;
    bars: number;
  } | null;
  bot_pnl: number | null;
  bot_return_pct: number | null;
  buy_hold_pnl: number | null;
  buy_hold_return_pct: number | null;
  difference_pct: number | null;
  outperformed: boolean | null;
  bot_max_drawdown_pct: number | null;
  buy_hold_max_drawdown_pct: number | null;
  note: string;
}

export interface ExitQualityGroup {
  count: number;
  avg_mfe_r: number | null;
  avg_mae_r: number | null;
  avg_realized_r: number | null;
  avg_giveback_r?: number | null;
  avg_capture_pct?: number | null;
  pct_went_negative?: number | null;
  pct_mfe_above_half_r?: number | null;
}

export interface ExitQualityRow {
  id: string | null;
  direction: string;
  exit_reason: string;
  realized_r: number | null;
  mfe_r: number | null;
  mae_r: number | null;
  capture: number | null;
  giveback_r: number | null;
}

export interface ExitQualityResponse {
  trades: number;
  measured: number;
  unmeasured: number;
  available: boolean;
  reason: string | null;
  ready: boolean;
  avg_mfe_r: number | null;
  avg_mae_r: number | null;
  avg_realized_r: number | null;
  winners: ExitQualityGroup;
  losers: ExitQualityGroup;
  stopped: ExitQualityGroup;
  left_on_table_r: number | null;
  rows: ExitQualityRow[];
  rows_total: number;
  rows_truncated: boolean;
  note: string;
}

export interface RiskSizingLevel {
  risk_pct: number;
  ruin_probability: number;
  loss_probability: number;
  median_final_multiple: number | null;
  p05_final_multiple: number | null;
  p95_final_multiple: number | null;
  median_max_drawdown_pct: number | null;
  p95_max_drawdown_pct: number | null;
  expected_growth_pct: number;
}

export interface RiskSizingResponse {
  trades: number;
  measured: number;
  unmeasured: number;
  wins: number;
  losses: number;
  flats: number;
  initial_capital: number | null;
  current_risk_pct: number | null;
  win_rate: number | null;
  loss_rate: number | null;
  avg_win_r: number | null;
  avg_loss_r: number | null;
  payoff: number | null;
  expectancy_r: number | null;
  kelly_pct: number | null;
  half_kelly_pct: number | null;
  quarter_kelly_pct: number | null;
  levels: RiskSizingLevel[];
  runs: number;
  horizon: number;
  ruin_pct: number;
  seed: number;
  ready: boolean;
  small_sample: boolean;
  method: string;
  note: string;
}

export interface AnalyticsResponse {
  paper_goal: PaperGoalInfo;
  cost_stress: CostStressResponse;
  benchmark: BenchmarkResponse;
  exit_quality: ExitQualityResponse;
  risk_sizing: RiskSizingResponse;
}

export interface EventItem {
  id: number;
  ts: number;
  level: 'INFO' | 'SUCCESS' | 'WARNING' | 'ERROR' | string;
  category: string;
  message: string;
  meta?: Record<string, unknown>;
}

export interface FeedInfo {
  kind: string;
  label: string;
  quality: string;
  connected: boolean;
  detail: string;
  simulated?: boolean;
  source?: string | null;
  path?: string | null;
  dataset_id?: string | null;
  series_id?: string | null;
  file_hash?: string | null;
  schema_version?: string | null;
  contracts?: Record<string, string[]>;
  contract_column?: boolean;
  contracts_declared?: boolean;
  expiry_column?: boolean;
  contract_expiries?: Record<string, string>;
  series_mode?: 'raw' | 'adjusted';
  contracts_by_session?: Record<string, Record<string, string>>;
  rolls?: Array<Record<string, unknown>>;
  roll_sessions?: string[];
  excluded_sessions?: string[];
  range?: DatasetRange | null;
  sessions?: number | null;
  all_sessions?: string[];
  bars?: number | null;
  first_ts?: number | null;
  last_ts?: number | null;
  aligned?: boolean | null;
  validation?: Record<string, unknown>;
  session?: string | null;
  last_bar_ts?: number | null;
  last_update_ms?: number | null;
  stale?: boolean;
  delayed?: boolean;
}

export interface DatasetRange {
  first_ts: number | null;
  last_ts: number | null;
  first_et: string | null;
  last_et: string | null;
}

export interface DatasetInfo {
  id: string;
  series_id?: string;
  selected_id?: string;
  kind: 'csv' | 'synthetic' | string;
  source?: string;
  schema_version?: string;
  path?: string | null;
  file_name?: string | null;
  file_hash?: string | null;
  row_count?: number;
  common_bars?: number;
  contracts?: Record<string, string[]>;
  contract_column?: boolean;
  contracts_declared?: boolean;
  expiry_column?: boolean;
  contract_expiries?: Record<string, string>;
  series_mode?: 'raw' | 'adjusted';
  contracts_by_session?: Record<string, Record<string, string>>;
  expiry_by_session?: Record<string, Record<string, string>>;
  rolls?: Array<Record<string, unknown>>;
  roll_sessions?: string[];
  excluded_sessions?: string[];
  all_sessions?: string[];
  range?: DatasetRange;
  selected_range?: DatasetRange;
  requested_start?: string | null;
  selection?: 'start_date' | 'last_n' | 'default' | string;
  sessions?: { count: number; available: number; dates: string[] };
  aligned?: boolean;
  gaps?: { count: number; max_gap_seconds: number };
  warnings?: string[];
  generator?: string;
  generator_version?: string;
}

export interface HistoricalSeriesRow {
  key: 'bruto' | 'neto' | 'neto_doble';
  label: string;
  trades: number;
  net_profit: number;
  profit_factor: number | null;
  win_rate: number;
  wins: number;
  losses: number;
}

export interface HistoricalSeries {
  commission_per_contract_side: number;
  slippage_ticks: number;
  series: HistoricalSeriesRow[];
  breakdown: {
    bruto: number;
    commission: number;
    slippage: number;
    entry_price: number;
    neto: number;
    neto_doble: number;
  };
}

export interface BrokerMismatch {
  kind: string;
  symbol: string;
  order_id: string;
  detail: string;
  fix: string;
}

export interface BrokerPositionInfo {
  symbol: string;
  direction: string;
  qty: number;
  entry_price: number;
  stop: number | null;
  target: number | null;
  order_id: string;
  entry_ts: number | null;
}

export interface BrokerOrderInfo {
  order_id: string;
  symbol: string;
  side: string;
  qty: number;
  entry_type: string;
  entry_price: number | null;
  stop: number;
  target: number;
  status: string;
}

export interface BrokerReconcile {
  ok: boolean;
  mismatches: BrokerMismatch[];
  positions: BrokerPositionInfo[];
  orders: BrokerOrderInfo[];
  ts: number;
}

export interface BrokerStatus {
  connected: boolean;
  kind: string | null;
  last_reconcile: BrokerReconcile | null;
}

export interface BrokerConnectResponse {
  ok: boolean;
  message: string;
  broker: BrokerStatus;
  report: BrokerReconcile;
}

export interface BrokerDisconnectResponse {
  ok: boolean;
  message: string;
  broker: BrokerStatus;
}

export interface Snapshot {
  server_time: number;
  status: 'running' | 'paused' | 'stopped';
  has_run?: boolean;
  mode: 'paper' | 'live';
  instrument: string;
  reference_symbol: string;
  comparison_symbol: string;
  data: FeedInfo;
  session: {
    date: string | null;
    or_start: string;
    or_end: string;
    timezone: string;
    trade_window_start: string;
    trade_window_end: string;
    close_time: string;
  };
  quotes: Record<string, Quote>;
  opening_range: OpeningRange | null;
  assessment: {
    phases: Phase[];
    breakout: BreakoutInfo | null;
    smt: SmtInfo | null;
    retest: RetestInfo | null;
    reject: string | null;
    signal: Signal | null;
    reference_level: number | null;
    atr: number | null;
  };
  position: Position | null;
  orders: Order[];
  broker?: BrokerStatus | null;
  risk: {
    equity: number;
    day_start_equity: number;
    daily_pnl: number;
    daily_pnl_pct: number;
    cum_pnl: number;
    risk_per_trade_pct: number;
    risk_open_pct: number;
    risk_open_amount: number;
    trades_today: number;
    max_trades_per_day: number;
    daily_loss_limit: number;
    daily_profit_limit: number | null;
    max_daily_loss_pct: number;
    max_drawdown_pct: number;
    open_drawdown: number;
    open_drawdown_pct: number;
    max_open_drawdown: number;
    emergency: boolean;
    emergency_reason: string | null;
    blocked_reason: string | null;
    initial_capital: number;
  };
  stats: Stats;
  historical_series: HistoricalSeries;
  day_stats: Stats;
  recent_trades: Trade[];
  ambiguous_bars: {
    count: number;
    recent: AmbiguousBar[];
  };
  events: EventItem[];
  chart: {
    bars: OHLC[];
    nq: Array<{ t: number; c: number }>;
    es: Array<{ t: number; c: number }>;
    markers: Marker[];
    smt: SmtInfo | null;
  };
  config: Record<string, unknown>;
  settings: Record<string, any>;
  config_sha256: string | null;
  config_broken?: { error: string; backup: string | null } | null;
  paper_current: {
    config_sha256: string | null;
    trades: number;
    stats: Stats;
  };
}

export interface ForwardValidationMetrics {
  ops: number;
  net_usd: number;
  profit_factor: number;
  max_drawdown_usd: number;
  max_drawdown_pct: number;
  expectancy_usd: number;
  expectancy_r: number;
  total_r: number;
}

export type ForwardValidationStatus = 'reference' | 'validated' | 'rejected' | 'insufficient_data';

export interface ForwardValidationCandidate {
  id: string;
  label: string;
  short_label: string;
  role: 'baseline' | 'candidate';
  profile: string | null;
  profile_sha256: string | null;
  implementation: string;
  production_available?: boolean;
  dev_metrics: ForwardValidationMetrics;
  forward_metrics: ForwardValidationMetrics | null;
  forward_status: ForwardValidationStatus;
  forward_note: string;
}

export interface ForwardValidationReport {
  schema: string;
  generated_at: string;
  status: string;
  decision: {
    kind: 'keep_current' | 'adopt_candidate';
    label: string;
    adopted_candidate: string | null;
    live_config_updated: boolean;
    current_profile: string;
    current_profile_sha256: string;
    summary: string;
    reasons: string[];
  };
  development: {
    window: string;
    start: string;
    end: string;
    sessions: number;
    status: 'in_sample' | string;
    role: string;
    source: string;
    note: string;
  };
  forward: {
    status: ForwardValidationStatus | string;
    evaluated: boolean;
    attempts: number;
    available_sessions: number;
    available_bars: number;
    dataset_last_session: string;
    dataset_last_bar_et: string;
    summary: string;
    reasons: string[];
    candidate_forward_protocol: string | null;
    earliest_preregistered_window?: {
      start: string;
      end: string;
      source: string;
      hypothesis: string;
      applicable_to_candidates: boolean;
    };
  };
  manual_8765?: {
    contract_limit?: {
      value: number | null;
      status: string;
      source: string;
      config_sha256?: string | null;
      note?: string;
    };
  };
  historical_reference?: {
    label: string;
    role?: string;
    dev_metrics: ForwardValidationMetrics;
  };
  holdout: {
    id: string;
    start: string;
    end: string;
    sessions: number;
    status: string;
    executed: boolean;
    used_for_decision: boolean;
    lock_path: string;
    lock_sha256: string;
  };
  candidates: ForwardValidationCandidate[];
  integrity: Record<string, unknown>;
}

export interface BacktestResult {
  backtest_run_id?: string | null;
  // Vínculo plano con el ledger; las cinco claves se emiten juntas.
  ledger_status?: 'pending' | 'sent' | null;
  hypothesis_id?: string | null;
  ledger_event_id?: string | null;
  ledger_event_sha256?: string | null;
  ledger_error?: string | null;
  id: string;
  created_ts: number;
  label: string;
  data_source: string;
  data_quality?: string;
  dataset_id?: string;
  dataset?: DatasetInfo;
  data_range?: DatasetRange;
  is_synthetic?: boolean;
  config: Record<string, any>;
  metrics: Stats & { days_traded: number; winning_days: number; losing_days: number };
  diagnostics?: {
    intrabar_model?: Record<string, string | number>;
    ambiguous_bars?: { count: number; items: AmbiguousBar[] };
  };
  trades: Trade[];
  equity: EquityPoint[];
  days_detail: Array<{ date: string; pnl: number; trades: number; equity: number }>;
  variant?: string;
}

export interface PresetComparisonRow {
  result_id?: string;
  preset: string;
  label: string;
  group: string;
  description: string;
  is_synthetic: boolean;
  trades: number;
  signals: number;
  breakouts: number;
  retests: number;
  days_traded: number;
  win_rate: number;
  profit_factor: number | null;
  expectancy: number;
  net_profit: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  avg_r: number;
  total_r: number;
  sharpe: number | null;
  sortino: number | null;
  stop_losses: number;
  take_profits: number;
  session_closes: number;
  stop_loss_rate: number;
  take_profit_rate: number;
  avg_stop_ticks: number;
  stop_cap_sessions: number;
  qty_zero_sessions: number;
  final_equity: number | null;
  delta?: Record<string, number | null>;
}

export interface PresetCatalogEntry {
  key: string;
  label: string;
  group: string;
  description: string;
  default: boolean;
  patch: Record<string, unknown>;
}

export interface PresetCatalogSample {
  provider: string;
  kind: 'csv' | 'synthetic';
  path: string | null;
  file_name: string | null;
  series_mode: 'raw' | 'adjusted' | string;
  exclude_roll_sessions: boolean;
}

export interface PresetCatalogResponse {
  presets: PresetCatalogEntry[];
  default: string[];
  count: number;
  total: number;
  sample: PresetCatalogSample;
  note: string;
}

export type PresetSampleStatus = 'activity' | 'no_trades' | 'insufficient';

export interface PresetSample {
  status: PresetSampleStatus;
  active_presets: number;
  total_presets: number;
  sessions: number;
  days_requested: number;
  min_sessions: number;
  detail: string;
}

export interface PresetComparisonResponse {
  backtest_run_id?: string | null;
  created_ts: number;
  data_source: string;
  is_synthetic: boolean;
  dataset?: DatasetInfo;
  dataset_id?: string;
  days_requested: number;
  sessions: number;
  overrides: Record<string, unknown>;
  base_config: Record<string, any>;
  default_presets: boolean;
  preset_keys: string[];
  comparison: PresetComparisonRow[];
  sample: PresetSample;
  note: string;
}

export interface AmbiguousBar {
  ts: number;
  direction: 'long' | 'short';
  open: number;
  high: number;
  low: number;
  close: number;
  stop: number;
  target: number;
  gap_stop: boolean;
  gap_target: boolean;
  resolution: 'stop_loss_first' | string;
  mfe_r?: number;
  mae_r?: number;
  open_drawdown?: number;
  trade_id?: string;
  exit_price?: number;
  pnl?: number;
}

export interface TradesResponse {
  items: Trade[];
  total: number;
  limit: number;
  offset: number;
}

export interface TradeBarsResponse {
  trade_id: string;
  session: string | null;
  bars: OHLC[];
  count: number;
  source: string;
}

export interface UpdateStatus {
  ok: boolean;
  available: boolean;
  current_commit: string | null;
  current_commit_full: string | null;
  latest_commit: string | null;
  latest_commit_full: string | null;
  behind: number;
  ahead: number;
  changes: string[];
  change_count: number;
  branch: string | null;
  dirty: boolean;
  can_apply: boolean;
  reason: string | null;
  blocked_reason: string | null;
  engine_busy: boolean;
  checked_at: number;
  cached: boolean;
  error: string | null;
}

export interface UpdateApplyResult {
  ok: boolean;
  updated: boolean;
  previous_commit?: string;
  current_commit?: string;
  changes?: string[];
  change_count?: number;
  message: string;
}

export interface SystemAppInfo {
  version: string;
  commit: string | null;
  python_version: string;
  uptime_sec: number;
}

export interface SystemEngineInfo {
  status: string;
  running: boolean;
  feed_kind: string;
  feed_label: string;
  last_bar_ts: number | null;
  last_bar_et: string | null;
  stale: boolean;
}

export interface SystemStorageInfo {
  db_path: string;
  db_exists: boolean;
  db_size_mb: number;
  data_path: string;
  data_size_mb: number;
  disk_free_mb: number | null;
  disk_total_mb: number | null;
  disk_free_pct: number | null;
  min_free_mb: number;
}

export interface SystemUpdateInfo {
  checked: boolean;
  available: boolean | null;
  current_commit: string | null;
  latest_commit: string | null;
  behind: number;
  change_count: number;
  checked_at: number | null;
  error: string | null;
}

export interface SystemStatus {
  ok: boolean;
  status: 'ok' | 'warning';
  time: number;
  app: SystemAppInfo;
  engine: SystemEngineInfo;
  storage: SystemStorageInfo;
  update: SystemUpdateInfo;
  checks: Record<string, 'ok' | 'warning'>;
}

export interface MarketStatus {
  now_et: string;
  session_start: string;
  session_end: string;
  is_open: boolean;
  next_open: string;
  feed_kind: 'simulated' | 'csv' | 'live';
  state: 'open' | 'closed' | 'replay' | 'csv';
}

export interface LabSliceGroup {
  key: string;
  label: string;
  n: number;
  mean_r: number | null;
  profit_factor: number | null;
  t_stat: number | null;
  insufficient: boolean;
  note: string;
}

export interface LabSlicesResponse {
  trades: number;
  min_n: number;
  note: string;
  bars_used: boolean;
  slices: Record<string, LabSliceGroup[]>;
}

export interface LabIdea {
  id: number;
  created_ts: number;
  date: string;
  name: string;
  hypothesis: string;
  change_proposed: string;
  change_json: Record<string, unknown>;
  motivating_stat: string;
  stat_ref: Record<string, unknown>;
  status: string;
  result: string;
  result_json: Record<string, unknown>;
  prereg_path: string;
  hypothesis_id: string;
  attempts: number;
  updated_ts: number;
  source: string;
}

export interface LabLastRun {
  at: number;
  date: string;
  status: string;
  message: string;
  ideas_added: number;
  model: string;
  source: string;
}

export interface LabLlmInfo {
  configured: boolean;
  source: string;
  base_url: string;
  model: string;
  api_key_set: boolean;
  cost: string;
  note: string;
}

export interface LabIdeasResponse {
  items: LabIdea[];
  learned: LabIdea[];
  last_run: LabLastRun | null;
  last_attempt: LabLastRun | null;
  llm: LabLlmInfo;
}

export type LabRunStatus = 'running' | 'done' | 'error';
export type LabRunErrorCode = 'rate_limited' | 'timeout' | 'unavailable';

export interface LabRunResponse {
  ok: boolean;
  message: string;
  ideas_added: number;
  ideas: LabIdea[];
  dropped: number;
  model: string;
  last_run: LabLastRun | null;
  last_attempt: LabLastRun | null;
  llm: LabLlmInfo;
  status?: LabRunStatus;
  job_id?: string;
  code?: LabRunErrorCode | null;
  retry_after?: number | null;
}

export interface LabTestResponse {
  ok: boolean;
  idea: LabIdea;
  message: string;
  already_tested: boolean;
}

export interface DatasetFileStatus {
  key: 'provenance' | 'qa' | 'validator' | 'summary';
  path: string;
  exists: boolean;
  bytes: number | null;
  error: string | null;
}

export interface DatasetPlan {
  provider: string;
  dataset: string;
  bar_schema: string;
  definition_schema: string;
  symbols: string[];
  development_start: string;
  development_end: string;
}

export interface DatasetDateRange {
  start: string | null;
  end: string | null;
}

export interface DatasetSessionCounts {
  calendar: number | null;
  evaluated: number | null;
  development: number | null;
  holdout: number | null;
  roll_sessions: number | null;
  early_closes: number | null;
}

export interface DatasetRows {
  total: number | null;
  by_root: Record<string, number>;
}

export interface DatasetContracts {
  expected: number | null;
  found: number | null;
}

export interface DatasetFills {
  count: number | null;
  proportion: string | null;
}

export interface DatasetSummary {
  source: string | null;
  dataset: string | null;
  bar_schema: string | null;
  symbols: string[];
  range: DatasetDateRange;
  sessions: DatasetSessionCounts;
  rows: DatasetRows;
  contracts: DatasetContracts;
  fills: DatasetFills;
  snapshot_id: string | null;
  created_at_utc: string | null;
}

export interface DatasetQaGate {
  id: string;
  ok: boolean | null;
}

export interface DatasetQa {
  status: string | null;
  passed: boolean | null;
  gates: DatasetQaGate[];
  passed_gates: number;
  failed_gates: number;
  pending_gates: number;
  sessions: number | null;
  bars_compared: number | null;
  discrepancies: number;
  secondary_source: string | null;
  justification: string | null;
}

export interface DatasetValidator {
  ok: boolean | null;
  aligned: boolean | null;
  common_bars: number | null;
  all_common_bars: number | null;
  sessions: number | null;
  all_sessions: number | null;
  invalid_sessions: number | null;
  missing_sessions: number | null;
  errors: string[];
  warnings: string[];
  dataset_id: string | null;
  series_id: string | null;
  file_hash: string | null;
}

export interface DatasetQuery {
  name: string;
  dataset: string | null;
  schema_name: string | null;
  stype_in: string | null;
  stype_out: string | null;
  symbols: string[];
  start: string | null;
  end: string | null;
  encoding: string | null;
  compression: string | null;
}

export interface DatasetHash {
  label: string;
  value: string;
}

export interface DatasetAcceptanceGate {
  id: string;
  ok: boolean | null;
  status: string | null;
}

export interface DatasetProvenance {
  schema_version: string | null;
  snapshot_id: string | null;
  created_at_utc: string | null;
  pipeline_spec_version: string | null;
  pipeline_version: string | null;
  databento_client: string | null;
  queries: DatasetQuery[];
  hashes: DatasetHash[];
  acceptance: DatasetAcceptanceGate[];
  warnings: string[];
}

export interface DatasetHoldout {
  label: string;
  sealed: boolean;
  start: string;
  end: string;
}

export interface DatasetStatus {
  status: 'empty' | 'ready' | 'review';
  status_text: string;
  read_only: boolean;
  exists: Record<string, boolean>;
  files: DatasetFileStatus[];
  plan: DatasetPlan;
  summary: DatasetSummary;
  qa: DatasetQa;
  validator: DatasetValidator;
  provenance: DatasetProvenance;
  holdout: DatasetHoldout;
  next_eligible_session: string;
}
