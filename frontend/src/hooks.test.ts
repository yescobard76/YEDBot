import { renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import {
  sameBars,
  sameEquityCurve,
  sameMarkers,
  sameOpeningRange,
  samePositionLevels,
  sameSeries,
  sameTrades,
  useStableValue,
} from './hooks';
import type { EquityPoint, Marker, OHLC, OpeningRange, Position, Trade } from './types';

function makeBar(t: number, close = 100): OHLC {
  return { t, o: 99, h: 101, l: 98, c: close, v: 10 };
}

function makeTrade(id: string, pnl = 100): Trade {
  return {
    id,
    mode: 'paper',
    symbol: 'MNQ',
    direction: 'long',
    qty: 1,
    entry_ts: 1_700_000_000,
    entry_price: 100,
    exit_ts: 1_700_000_600,
    exit_price: 102,
    stop: 99,
    target: 102,
    pnl,
    gross_pnl: pnl,
    fees: 1,
    r_multiple: 2,
    risk_amount: 50,
    signal_type: 'ORB',
    entry_reason: 'ruptura',
    exit_reason: 'take_profit',
    duration_sec: 600,
    notes: '',
    tags: [],
  };
}

function makePosition(overrides: Partial<Position> = {}): Position {
  return {
    id: 'pos-1',
    symbol: 'MNQ',
    direction: 'long',
    qty: 1,
    entry_price: 100,
    entry_ts: 1_700_000_000,
    stop: 99,
    target: 102,
    initial_stop: 99,
    risk_amount: 50,
    signal_id: 'sig-1',
    signal_type: 'ORB',
    entry_reason: 'ruptura',
    mode: 'paper',
    current_price: 100.5,
    unrealized: 10,
    r_multiple: 0.5,
    ...overrides,
  };
}

function makeRange(overrides: Partial<OpeningRange> = {}): OpeningRange {
  return {
    date: '2025-01-27',
    start_ts: 1_700_000_000,
    end_ts: 1_700_003_600,
    high: 102,
    low: 98,
    mid: 100,
    width: 4,
    width_pct: 4,
    bars: 60,
    complete: true,
    ...overrides,
  };
}

describe('useStableValue', () => {
  it('keeps the previous reference while the content is equal', () => {
    const first = [makeBar(1)];
    const { result, rerender } = renderHook(
      ({ value }) => useStableValue(value, sameBars),
      { initialProps: { value: first } },
    );
    expect(result.current).toBe(first);

    rerender({ value: [makeBar(1)] });
    expect(result.current).toBe(first);

    const changed = [makeBar(1, 105)];
    rerender({ value: changed });
    expect(result.current).toBe(changed);
  });
});

describe('comparadores de snapshot', () => {
  it('sameBars compares every field', () => {
    expect(sameBars([makeBar(1)], [makeBar(1)])).toBe(true);
    expect(sameBars([makeBar(1)], [makeBar(1, 101)])).toBe(false);
    expect(sameBars([makeBar(1)], [makeBar(1), makeBar(2)])).toBe(false);
  });

  it('sameSeries compares time and close', () => {
    expect(sameSeries([{ t: 1, c: 10 }], [{ t: 1, c: 10 }])).toBe(true);
    expect(sameSeries([{ t: 1, c: 10 }], [{ t: 1, c: 11 }])).toBe(false);
    expect(sameSeries([{ t: 1, c: 10 }], [{ t: 2, c: 10 }])).toBe(false);
  });

  it('sameEquityCurve compares time and equity', () => {
    const a: EquityPoint[] = [{ ts: 1, equity: 100 }];
    expect(sameEquityCurve(a, [{ ts: 1, equity: 100 }])).toBe(true);
    expect(sameEquityCurve(a, [{ ts: 1, equity: 101 }])).toBe(false);
  });

  it('sameMarkers compares marker fields', () => {
    const a: Marker[] = [{ ts: 1, price: 100, type: 'smt', direction: 'long', label: 'SMT' }];
    expect(sameMarkers(a, [{ ts: 1, price: 100, type: 'smt', direction: 'long', label: 'SMT' }])).toBe(true);
    expect(sameMarkers(a, [{ ts: 1, price: 100, type: 'smt', direction: 'short', label: 'SMT' }])).toBe(false);
  });

  it('sameOpeningRange compares the range and handles null', () => {
    expect(sameOpeningRange(null, null)).toBe(true);
    expect(sameOpeningRange(makeRange(), null)).toBe(false);
    expect(sameOpeningRange(makeRange(), makeRange())).toBe(true);
    expect(sameOpeningRange(makeRange(), makeRange({ high: 103 }))).toBe(false);
  });

  it('samePositionLevels ignores live price and unrealized P&L', () => {
    const a = makePosition();
    expect(samePositionLevels(a, makePosition({ current_price: 101.5, unrealized: 75 }))).toBe(true);
    expect(samePositionLevels(a, makePosition({ stop: 98 }))).toBe(false);
    expect(samePositionLevels(a, null)).toBe(false);
    expect(samePositionLevels(null, null)).toBe(true);
  });

  it('sameTrades compares the displayed trade fields', () => {
    const a = [makeTrade('t1')];
    expect(sameTrades(a, [makeTrade('t1')])).toBe(true);
    expect(sameTrades(a, [makeTrade('t1', 150)])).toBe(false);
    expect(sameTrades(a, [makeTrade('t2')])).toBe(false);
    expect(sameTrades(a, [])).toBe(false);
  });
});
