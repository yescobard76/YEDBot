import { describe, expect, it } from 'vitest';
import type { OHLC } from './types';
import {
  aggregate,
  atr,
  contractLimitText,
  dateET,
  dateTimeET,
  drawdownSeries,
  duration,
  elapsed,
  exitReasonLabel,
  levelLabel,
  mergeBars,
  money,
  moneySigned,
  num,
  opsLabel,
  pct,
  tickMarkET,
  timeET,
  vwap,
} from './utils';

function bar(t: number, o: number, h: number, l: number, c: number, v = 10): OHLC {
  return { t, o, h, l, c, v };
}

describe('format helpers', () => {
  it('formats money and signed money', () => {
    expect(money(1234.5)).toBe('$1,234.50');
    expect(money(-1234.5)).toBe('-$1,234.50');
    expect(money(1234.5, 0, true)).toBe('+$1,235');
    expect(money(null)).toBe('—');
    expect(money(Number.NaN)).toBe('—');
    expect(moneySigned(350.52)).toBe('+$350.52');
    expect(moneySigned(-12.3)).toBe('-$12.30');
    expect(moneySigned(0)).toBe('+$0.00');
  });

  it('formats numbers and percentages', () => {
    expect(num(1234.567, 2)).toBe('1,234.57');
    expect(num(undefined)).toBe('—');
    expect(pct(66.666, 1)).toBe('66.7%');
    expect(pct(1.5, 2, true)).toBe('+1.50%');
    expect(pct(-1.5, 2, true)).toBe('-1.50%');
    expect(pct(null)).toBe('—');
  });

  it('formats operation counts', () => {
    expect(opsLabel(0)).toBe('0 ops');
    expect(opsLabel(1)).toBe('1 op');
    expect(opsLabel(3)).toBe('3 ops');
  });

  it('formats contract limits', () => {
    expect(contractLimitText(10)).toBe('10 contratos máx.');
    expect(contractLimitText(1)).toBe('1 contrato máx.');
    expect(contractLimitText(0)).toBeNull();
    expect(contractLimitText(null)).toBeNull();
    expect(contractLimitText('abc')).toBeNull();
  });

  it('formats elapsed time and duration, including zero', () => {
    expect(elapsed(0)).toBe('00:00:00');
    expect(elapsed(3661)).toBe('01:01:01');
    expect(elapsed(90_061)).toBe('1d 01:01:01');
    expect(elapsed(-1)).toBe('—');
    expect(duration(0)).toBe('00:00:00');
    expect(duration(3661)).toBe('01:01:01');
    expect(duration(-1)).toBe('—');
  });

  it('formats dates in New York time', () => {
    const ts = 1_737_988_205;
    expect(timeET(ts)).toBe('09:30:05');
    expect(timeET(ts, false)).toBe('09:30');
    expect(dateET(ts)).toBe('27/01/2025');
    expect(dateTimeET(ts)).toBe('2025-01-27 09:30:05 ET');
    expect(timeET(null)).toBe('—');
    expect(dateET(null)).toBe('—');
    expect(dateTimeET(null)).toBe('—');
    expect(tickMarkET(ts, 0)).toBe('2025');
    expect(tickMarkET(ts, 1)).toBe('Jan');
    expect(tickMarkET(ts, 2)).toBe('Jan 27');
    expect(tickMarkET(ts, 3)).toBe('09:30');
    expect(tickMarkET(ts, 4)).toBe('09:30:05');
  });

  it('translates status and exit reasons', () => {
    expect(levelLabel('confirmed')).toBe('Confirmado');
    expect(levelLabel('otro')).toBe('otro');
    expect(exitReasonLabel('take_profit')).toBe('Take profit');
    expect(exitReasonLabel('manual')).toBe('Cierre manual');
    expect(exitReasonLabel('broker_flatten')).toBe('Cierre del broker');
    expect(exitReasonLabel('broker_flatten', 'en')).toBe('Broker close');
    expect(exitReasonLabel('otro')).toBe('otro');
  });
});

describe('bar helpers', () => {
  it('merges bars by timestamp and keeps the latest value', () => {
    const a = [bar(60, 1, 2, 0.5, 1.5), bar(120, 2, 3, 1, 2.5)];
    const b = [bar(60, 9, 9, 9, 9), bar(180, 3, 4, 2, 3.5)];
    const merged = mergeBars(a, b);
    expect(merged.map((x) => x.t)).toEqual([60, 120, 180]);
    expect(merged[0].c).toBe(9);
    expect(merged[1].c).toBe(2.5);
  });

  it('aggregates bars into higher timeframes', () => {
    const bars = [
      bar(0, 10, 12, 9, 11, 5),
      bar(60, 11, 15, 10, 14, 7),
      bar(120, 14, 13, 8, 9, 3),
      bar(300, 9, 11, 8, 10, 4),
    ];
    const agg = aggregate(bars, 5);
    expect(agg).toHaveLength(2);
    expect(agg[0]).toEqual({ t: 0, o: 10, h: 15, l: 8, c: 9, v: 15 });
    expect(agg[1]).toEqual({ t: 300, o: 9, h: 11, l: 8, c: 10, v: 4 });
    expect(aggregate(bars, 1)).toBe(bars);
    expect(aggregate([], 5)).toEqual([]);
  });

  it('computes VWAP and ATR', () => {
    const bars = [bar(0, 10, 12, 8, 10, 1), bar(60, 10, 14, 10, 12, 1)];
    const vwapPoints = vwap(bars);
    expect(vwapPoints).toHaveLength(2);
    expect(vwapPoints[0].value).toBeCloseTo(10);
    expect(vwapPoints[1].value).toBeCloseTo((10 + 12) / 2);

    const atrPoints = atr(bars, 2);
    expect(atrPoints).toHaveLength(1);
    expect(atrPoints[0].t).toBe(60);
    expect(atrPoints[0].value).toBeCloseTo((4 + 4) / 2);
  });

  it('computes drawdown series from equity peaks', () => {
    const points = drawdownSeries([
      { ts: 1, equity: 100 },
      { ts: 2, equity: 120 },
      { ts: 3, equity: 90 },
    ]);
    expect(points[0].dd).toBe(0);
    expect(points[1].dd).toBe(0);
    expect(points[2].dd).toBeCloseTo(-25);
  });
});
