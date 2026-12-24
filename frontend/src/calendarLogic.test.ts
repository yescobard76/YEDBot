import { describe, expect, it } from 'vitest';
import { makeTrade } from './test/fixtures';
import type { Trade } from './types';
import {
  buildMonthWeeks,
  daysInMonth,
  etDateKey,
  formatDateKey,
  formatMonthLabel,
  formatPnl,
  groupTradesByDay,
  latestMonthWithTrades,
  levelOf,
  monthDateKeys,
  shiftMonth,
  summarizeMonth,
  todayET,
  toneOf,
} from './calendarLogic';

function ts(iso: string): number {
  return Math.floor(Date.parse(iso) / 1000);
}

function trade(id: string, iso: string, pnl: number, overrides: Partial<Trade> = {}) {
  return makeTrade({ id, exit_ts: ts(iso), pnl, ...overrides });
}

describe('ET date keys', () => {
  it('uses America/New_York for the day key, not UTC', () => {
    expect(etDateKey(ts('2026-12-01T20:00:00Z'))).toBe('2026-12-01');
    expect(etDateKey(ts('2026-12-02T03:30:00Z'))).toBe('2026-12-01');
    expect(etDateKey(ts('2026-12-02T05:30:00Z'))).toBe('2026-12-02');
  });

  it('handles month and year boundaries in ET', () => {
    expect(etDateKey(ts('2026-04-01T03:30:00Z'))).toBe('2026-03-31');
    expect(etDateKey(ts('2026-04-01T04:30:00Z'))).toBe('2026-04-01');
    expect(etDateKey(ts('2026-01-01T04:30:00Z'))).toBe('2025-12-31');
    expect(etDateKey(ts('2026-01-01T05:30:00Z'))).toBe('2026-01-01');
  });

  it('handles the spring forward DST change', () => {
    expect(etDateKey(ts('2026-03-08T06:30:00Z'))).toBe('2026-03-08');
    expect(etDateKey(ts('2026-03-08T07:30:00Z'))).toBe('2026-03-08');
    expect(etDateKey(ts('2026-03-09T03:30:00Z'))).toBe('2026-03-08');
    expect(etDateKey(ts('2026-03-09T04:30:00Z'))).toBe('2026-03-09');
  });

  it('handles the fall back DST change', () => {
    expect(etDateKey(ts('2026-11-01T04:30:00Z'))).toBe('2026-11-01');
    expect(etDateKey(ts('2026-11-01T05:30:00Z'))).toBe('2026-11-01');
    expect(etDateKey(ts('2026-11-02T04:30:00Z'))).toBe('2026-11-01');
    expect(etDateKey(ts('2026-11-02T05:30:00Z'))).toBe('2026-11-02');
  });

  it('computes today in ET', () => {
    expect(todayET(new Date('2026-12-24T04:30:00Z'))).toBe('2026-12-23');
    expect(todayET(new Date('2026-12-24T05:30:00Z'))).toBe('2026-12-24');
  });
});

describe('groupTradesByDay', () => {
  it('groups trades by ET day and sums P&L, wins and losses', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-01T15:00:00Z', 120),
      trade('b', '2026-12-01T20:00:00Z', -45),
      trade('c', '2026-12-02T15:00:00Z', 30),
    ]);

    expect(Array.from(days.keys())).toEqual(['2026-12-01', '2026-12-02']);
    const first = days.get('2026-12-01')!;
    expect(first.count).toBe(2);
    expect(first.pnl).toBe(75);
    expect(first.wins).toBe(1);
    expect(first.losses).toBe(1);
    expect(first.winRate).toBe(50);
    expect(first.trades.map((item) => item.id)).toEqual(['a', 'b']);
  });

  it('keeps trades from different UTC days on the same ET day', () => {
    const days = groupTradesByDay([
      trade('late', '2026-03-09T03:30:00Z', 10),
      trade('early', '2026-03-08T15:00:00Z', 20),
    ]);

    expect(Array.from(days.keys())).toEqual(['2026-03-08']);
    const day = days.get('2026-03-08')!;
    expect(day.count).toBe(2);
    expect(day.pnl).toBe(30);
    expect(day.trades.map((item) => item.id)).toEqual(['early', 'late']);
  });

  it('puts a late UTC trade on the previous ET month', () => {
    const days = groupTradesByDay([trade('edge', '2026-04-01T03:30:00Z', 50)]);

    expect(Array.from(days.keys())).toEqual(['2026-03-31']);
  });

  it('counts zero P&L trades as trades but not as wins or losses', () => {
    const days = groupTradesByDay([
      trade('flat', '2026-12-03T15:00:00Z', 0),
      trade('win', '2026-12-03T16:00:00Z', 25),
    ]);

    const day = days.get('2026-12-03')!;
    expect(day.count).toBe(2);
    expect(day.pnl).toBe(25);
    expect(day.wins).toBe(1);
    expect(day.losses).toBe(0);
    expect(day.winRate).toBe(50);
  });

  it('rounds floating point sums to cents', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-04T15:00:00Z', 0.1),
      trade('b', '2026-12-04T16:00:00Z', 0.2),
    ]);

    expect(days.get('2026-12-04')!.pnl).toBe(0.3);
  });

  it('ignores trades without a valid exit time', () => {
    const days = groupTradesByDay([
      makeTrade({ id: 'bad', exit_ts: 0, pnl: 100 }),
      makeTrade({ id: 'nan', exit_ts: Number.NaN, pnl: 100 }),
      trade('ok', '2026-12-05T15:00:00Z', 10),
    ]);

    expect(Array.from(days.keys())).toEqual(['2026-12-05']);
    expect(days.get('2026-12-05')!.count).toBe(1);
  });
});

describe('month helpers', () => {
  it('shifts months across years', () => {
    expect(shiftMonth('2026-12', 1)).toBe('2027-01');
    expect(shiftMonth('2026-01', -1)).toBe('2025-12');
    expect(shiftMonth('2026-03', 1)).toBe('2026-04');
    expect(shiftMonth('2026-12', -12)).toBe('2025-12');
  });

  it('knows the days of each month', () => {
    expect(daysInMonth('2026-02')).toBe(28);
    expect(daysInMonth('2028-02')).toBe(29);
    expect(daysInMonth('2026-04')).toBe(30);
    expect(daysInMonth('2026-12')).toBe(31);
    expect(monthDateKeys('2026-02')).toHaveLength(28);
    expect(monthDateKeys('2026-02')[0]).toBe('2026-02-01');
    expect(monthDateKeys('2026-02')[27]).toBe('2026-02-28');
  });

  it('formats month and day labels in both languages', () => {
    expect(formatMonthLabel('2026-12', 'es')).toBe('Diciembre de 2026');
    expect(formatMonthLabel('2026-12', 'en')).toBe('December 2026');
    expect(formatDateKey('2026-12-01', 'es', { day: 'numeric', month: 'short' })).toBe('1 dic');
    expect(formatDateKey('2026-12-01', 'en', { day: 'numeric', month: 'short' })).toBe('Dec 1');
  });

  it('formats P&L with a sign except for zero', () => {
    expect(formatPnl(120)).toBe('+$120.00');
    expect(formatPnl(-45)).toBe('-$45.00');
    expect(formatPnl(0)).toBe('$0.00');
  });

  it('classifies tones and levels', () => {
    expect(toneOf(10)).toBe('pos');
    expect(toneOf(-10)).toBe('neg');
    expect(toneOf(0)).toBe('flat');
    expect(levelOf(100, 100)).toBe(4);
    expect(levelOf(50, 100)).toBe(3);
    expect(levelOf(25, 100)).toBe(2);
    expect(levelOf(10, 100)).toBe(1);
    expect(levelOf(0, 100)).toBe(0);
    expect(levelOf(10, 0)).toBe(0);
  });
});

describe('buildMonthWeeks', () => {
  it('builds Monday-first weeks for December 2026', () => {
    const weeks = buildMonthWeeks('2026-12', new Map());

    expect(weeks).toHaveLength(5);
    expect(weeks[0].weekStart).toBe('2026-11-30');
    expect(weeks[0].weekEnd).toBe('2026-12-06');
    expect(weeks[0].cells).toEqual([
      null,
      '2026-12-01',
      '2026-12-02',
      '2026-12-03',
      '2026-12-04',
      '2026-12-05',
      '2026-12-06',
    ]);
    expect(weeks[4].weekStart).toBe('2026-12-28');
    expect(weeks[4].weekEnd).toBe('2027-01-03');
    expect(weeks[4].cells).toEqual([
      '2026-12-28',
      '2026-12-29',
      '2026-12-30',
      '2026-12-31',
      null,
      null,
      null,
    ]);
    const dates = weeks.flatMap((week) => week.cells.filter(Boolean));
    expect(dates).toHaveLength(31);
    expect(new Set(dates).size).toBe(31);
    expect(weeks.every((week) => week.cells.length === 7)).toBe(true);
  });

  it('starts on Monday when the month begins on Monday', () => {
    const weeks = buildMonthWeeks('2026-06', new Map());

    expect(weeks).toHaveLength(5);
    expect(weeks[0].cells[0]).toBe('2026-06-01');
    expect(weeks[0].weekStart).toBe('2026-06-01');
    expect(weeks[0].weekEnd).toBe('2026-06-07');
    expect(weeks[4].cells).toEqual(['2026-06-29', '2026-06-30', null, null, null, null, null]);
  });

  it('pads a short February that starts on Sunday', () => {
    const weeks = buildMonthWeeks('2026-02', new Map());

    expect(weeks).toHaveLength(5);
    expect(weeks[0].cells).toEqual([
      null,
      null,
      null,
      null,
      null,
      null,
      '2026-02-01',
    ]);
    expect(weeks[4].cells).toEqual([
      '2026-02-23',
      '2026-02-24',
      '2026-02-25',
      '2026-02-26',
      '2026-02-27',
      '2026-02-28',
      null,
    ]);
  });

  it('sums weekly totals with only the days of the month', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-01T15:00:00Z', 100),
      trade('b', '2026-12-06T15:00:00Z', -40),
      trade('c', '2026-12-07T15:00:00Z', 20),
      trade('d', '2026-12-31T15:00:00Z', 5),
    ]);
    const weeks = buildMonthWeeks('2026-12', days);

    expect(weeks[0].pnl).toBe(60);
    expect(weeks[0].count).toBe(2);
    expect(weeks[0].tradingDays).toBe(2);
    expect(weeks[1].pnl).toBe(20);
    expect(weeks[1].count).toBe(1);
    expect(weeks[2].pnl).toBe(0);
    expect(weeks[2].count).toBe(0);
    expect(weeks[4].pnl).toBe(5);
    expect(weeks[4].count).toBe(1);
  });
});

describe('summarizeMonth', () => {
  it('sums the month and finds best, worst, green and red days', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-01T15:00:00Z', 120),
      trade('b', '2026-12-01T16:00:00Z', -20),
      trade('c', '2026-12-02T15:00:00Z', -45),
      trade('d', '2026-12-15T15:00:00Z', 30),
      trade('e', '2026-11-20T15:00:00Z', 999),
    ]);
    const summary = summarizeMonth('2026-12', days);

    expect(summary.pnl).toBe(85);
    expect(summary.trades).toBe(4);
    expect(summary.wins).toBe(2);
    expect(summary.losses).toBe(2);
    expect(summary.winRate).toBe(50);
    expect(summary.tradingDays).toBe(3);
    expect(summary.greenDays).toBe(2);
    expect(summary.redDays).toBe(1);
    expect(summary.flatDays).toBe(0);
    expect(summary.bestDay?.date).toBe('2026-12-01');
    expect(summary.bestDay?.pnl).toBe(100);
    expect(summary.worstDay?.date).toBe('2026-12-02');
    expect(summary.worstDay?.pnl).toBe(-45);
  });

  it('returns an empty summary for a month without trades', () => {
    const days = groupTradesByDay([trade('a', '2026-11-20T15:00:00Z', 50)]);
    const summary = summarizeMonth('2026-12', days);

    expect(summary.pnl).toBe(0);
    expect(summary.trades).toBe(0);
    expect(summary.winRate).toBe(0);
    expect(summary.tradingDays).toBe(0);
    expect(summary.greenDays).toBe(0);
    expect(summary.redDays).toBe(0);
    expect(summary.bestDay).toBeNull();
    expect(summary.worstDay).toBeNull();
  });

  it('treats a zero P&L day as trading but neither green nor red', () => {
    const days = groupTradesByDay([
      trade('flat', '2026-12-03T15:00:00Z', 0),
      trade('win', '2026-12-04T15:00:00Z', 10),
    ]);
    const summary = summarizeMonth('2026-12', days);

    expect(summary.tradingDays).toBe(2);
    expect(summary.greenDays).toBe(1);
    expect(summary.redDays).toBe(0);
    expect(summary.flatDays).toBe(1);
    expect(summary.bestDay?.date).toBe('2026-12-04');
    expect(summary.worstDay?.date).toBe('2026-12-03');
  });

  it('picks the least bad day as best when every day is red', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-01T15:00:00Z', -80),
      trade('b', '2026-12-02T15:00:00Z', -20),
    ]);
    const summary = summarizeMonth('2026-12', days);

    expect(summary.bestDay?.date).toBe('2026-12-02');
    expect(summary.worstDay?.date).toBe('2026-12-01');
    expect(summary.greenDays).toBe(0);
    expect(summary.redDays).toBe(2);
  });

  it('keeps the earliest day on a tie', () => {
    const days = groupTradesByDay([
      trade('a', '2026-12-01T15:00:00Z', 50),
      trade('b', '2026-12-02T15:00:00Z', 50),
    ]);
    const summary = summarizeMonth('2026-12', days);

    expect(summary.bestDay?.date).toBe('2026-12-01');
    expect(summary.worstDay?.date).toBe('2026-12-01');
  });
});

describe('latestMonthWithTrades', () => {
  it('returns the latest month with trades or today when empty', () => {
    const days = groupTradesByDay([
      trade('a', '2026-10-05T15:00:00Z', 100),
      trade('b', '2026-12-01T15:00:00Z', -40),
    ]);

    expect(latestMonthWithTrades(days, '2026-12-24')).toBe('2026-12');
    expect(latestMonthWithTrades(new Map(), '2026-12-24')).toBe('2026-12');
  });
});
