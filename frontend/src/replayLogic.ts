import type { TFunction } from './i18n';
import type { Marker, OHLC, Position, Trade } from './types';
import { moneySigned, num } from './utils';

export const REPLAY_STEP_MS = 2500;
export const REPLAY_LOOKBACK_SEC = 60 * 60;
export const REPLAY_LOOKAHEAD_SEC = 30 * 60;

export function replayTrades(trades: Trade[]): Trade[] {
  return trades
    .filter((trade) => (trade.mode || 'paper') === 'paper')
    .slice()
    .sort((a, b) => a.entry_ts - b.entry_ts || a.exit_ts - b.exit_ts || a.id.localeCompare(b.id));
}

export function clampReplayIndex(index: number, total: number): number {
  if (total <= 0) return 0;
  if (!Number.isFinite(index)) return 0;
  return Math.max(0, Math.min(total - 1, Math.trunc(index)));
}

export function stepReplayIndex(index: number, delta: number, total: number): number {
  return clampReplayIndex(clampReplayIndex(index, total) + delta, total);
}

export function replayCounter(index: number, total: number, t: TFunction): string {
  if (total <= 0) return t('Operación {index} de {total}', { index: 0, total: 0 });
  return t('Operación {index} de {total}', { index: clampReplayIndex(index, total) + 1, total });
}

export function formatRMultiple(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const sign = value > 0 ? '+' : '';
  return `${sign}${num(value, 2)} R`;
}

export function formatTradePnl(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return moneySigned(value);
}

export function replayWindow(bars: OHLC[], trade: Trade): OHLC[] {
  if (!bars.length) return [];
  const first = bars[0].t;
  const last = bars[bars.length - 1].t;
  const start = Math.max(first, trade.entry_ts - REPLAY_LOOKBACK_SEC);
  const end = Math.min(last, trade.exit_ts + REPLAY_LOOKAHEAD_SEC);
  const window = bars.filter((bar) => bar.t >= start && bar.t <= end);
  return window.length ? window : bars;
}

export function replayMarkers(trade: Trade): Marker[] {
  return [
    {
      ts: trade.entry_ts,
      price: trade.entry_price,
      type: 'trade_entry',
      direction: trade.direction,
      label: `Entrada ${trade.direction}`,
    },
    {
      ts: trade.exit_ts,
      price: trade.exit_price,
      type: 'trade_exit',
      direction: trade.direction,
      label: trade.pnl > 0 ? 'Salida TP' : 'Salida SL',
    },
  ];
}

export function replayPosition(trade: Trade): Position {
  return {
    id: trade.id,
    symbol: trade.symbol,
    direction: trade.direction,
    qty: trade.qty,
    entry_price: trade.entry_price,
    entry_ts: trade.entry_ts,
    stop: trade.stop,
    target: trade.target,
    initial_stop: trade.stop,
    risk_amount: trade.risk_amount,
    signal_id: trade.id,
    signal_type: trade.signal_type,
    entry_reason: trade.entry_reason,
    mode: trade.mode,
    current_price: trade.exit_price,
    unrealized: trade.pnl,
    r_multiple: trade.r_multiple,
  };
}
