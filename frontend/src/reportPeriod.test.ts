import { describe, expect, it } from 'vitest';
import { makeTrade } from './test/fixtures';
import type { EquityPoint, Trade } from './types';
import {
  REPORT_PERIODS,
  equityAtPeriodStart,
  etDateKey,
  etDateStartTs,
  periodFilters,
  periodRange,
  periodRangeText,
  reportCsvFilename,
  sortTradesByExit,
  summarizePeriod,
  tradesToCsv,
} from './reportPeriod';

function ts(iso: string): number {
  return Math.floor(Date.parse(iso) / 1000);
}

function trade(overrides: Partial<Trade>): Trade {
  return makeTrade(overrides);
}

describe('etDateKey', () => {
  it('uses the ET calendar day, not UTC', () => {
    expect(etDateKey(new Date('2026-12-24T15:00:00Z'))).toBe('2026-12-24');
    expect(etDateKey(new Date('2026-12-24T03:00:00Z'))).toBe('2026-12-23');
    expect(etDateKey(new Date('2026-07-01T03:30:00Z'))).toBe('2026-06-30');
  });
});

describe('periodRange', () => {
  const now = new Date('2026-12-24T15:00:00Z');

  it('lists the four periods in order', () => {
    expect(REPORT_PERIODS.map((period) => period.value)).toEqual(['month', 'last_month', '3m', 'all']);
    expect(REPORT_PERIODS.map((period) => period.label)).toEqual([
      'Este mes',
      'Mes pasado',
      'Últimos 3 meses',
      'Todo',
    ]);
  });

  it('computes the current month, last month, last 3 months and all', () => {
    expect(periodRange('month', now)).toEqual({ from: '2026-12-01', to: '2026-12-24' });
    expect(periodRange('last_month', now)).toEqual({ from: '2026-11-01', to: '2026-11-30' });
    expect(periodRange('3m', now)).toEqual({ from: '2026-10-01', to: '2026-12-24' });
    expect(periodRange('all', now)).toEqual({ from: null, to: null });
  });

  it('rolls over the year and handles leap years', () => {
    expect(periodRange('last_month', new Date('2026-01-15T15:00:00Z'))).toEqual({
      from: '2025-12-01',
      to: '2025-12-31',
    });
    expect(periodRange('3m', new Date('2026-01-15T15:00:00Z'))).toEqual({
      from: '2025-11-01',
      to: '2026-01-15',
    });
    expect(periodRange('last_month', new Date('2024-03-15T15:00:00Z'))).toEqual({
      from: '2024-02-01',
      to: '2024-02-29',
    });
    expect(periodRange('last_month', new Date('2026-03-31T15:00:00Z'))).toEqual({
      from: '2026-02-01',
      to: '2026-02-28',
    });
  });

  it('uses the ET day when UTC is already the next day', () => {
    const lateUtc = new Date('2026-12-01T03:00:00Z');
    expect(periodRange('month', lateUtc)).toEqual({ from: '2026-11-01', to: '2026-11-30' });
    expect(periodRange('last_month', lateUtc)).toEqual({ from: '2026-10-01', to: '2026-10-31' });
  });
});

describe('periodFilters', () => {
  const now = new Date('2026-12-24T15:00:00Z');

  it('always asks for all trades and narrows with ET dates', () => {
    expect(periodFilters('month', now)).toEqual({
      period: 'all',
      date_from: '2026-12-01',
      date_to: '2026-12-24',
    });
    expect(periodFilters('last_month', now)).toEqual({
      period: 'all',
      date_from: '2026-11-01',
      date_to: '2026-11-30',
    });
    expect(periodFilters('3m', now)).toEqual({
      period: 'all',
      date_from: '2026-10-01',
      date_to: '2026-12-24',
    });
    expect(periodFilters('all', now)).toEqual({ period: 'all' });
  });
});

describe('etDateStartTs', () => {
  it('returns ET midnight in winter and summer', () => {
    expect(etDateStartTs('2026-12-01')).toBe(Date.UTC(2026, 11, 1, 5, 0, 0) / 1000);
    expect(etDateStartTs('2026-07-01')).toBe(Date.UTC(2026, 6, 1, 4, 0, 0) / 1000);
  });

  it('handles the DST change days', () => {
    expect(etDateStartTs('2026-03-08')).toBe(Date.UTC(2026, 2, 8, 5, 0, 0) / 1000);
    expect(etDateStartTs('2026-11-01')).toBe(Date.UTC(2026, 10, 1, 4, 0, 0) / 1000);
  });
});

describe('equityAtPeriodStart', () => {
  const curve: EquityPoint[] = [
    { ts: 0, equity: 25_000 },
    { ts: ts('2026-11-10T15:00:00Z'), equity: 25_500 },
    { ts: ts('2026-12-05T15:00:00Z'), equity: 25_800 },
  ];

  it('uses the last equity before the period starts', () => {
    expect(equityAtPeriodStart(curve, 25_000, '2026-12-01')).toBe(25_500);
    expect(equityAtPeriodStart(curve, 25_000, '2026-11-01')).toBe(25_000);
    expect(equityAtPeriodStart(curve, 25_000, '2026-11-10')).toBe(25_000);
  });

  it('uses the initial capital for all history and when there is no curve', () => {
    expect(equityAtPeriodStart(curve, 25_000, null)).toBe(25_000);
    expect(equityAtPeriodStart([], 25_000, '2026-12-01')).toBe(25_000);
    expect(equityAtPeriodStart([{ ts: 0, equity: 12_000 }], 0, null)).toBe(12_000);
  });

  it('sorts the curve before reading it', () => {
    const unsorted = [curve[2], curve[0], curve[1]];
    expect(equityAtPeriodStart(unsorted, 25_000, '2026-12-01')).toBe(25_500);
  });
});

describe('summarizePeriod', () => {
  it('returns empty metrics when there are no trades', () => {
    const summary = summarizePeriod([], 25_000);
    expect(summary).toEqual({
      trades: 0,
      wins: 0,
      losses: 0,
      breakeven: 0,
      winRate: null,
      profitFactor: null,
      netPnl: 0,
      fees: 0,
      grossProfit: 0,
      grossLoss: 0,
      avgWin: null,
      avgLoss: null,
      bestTrade: null,
      worstTrade: null,
      bestTradeTs: null,
      worstTradeTs: null,
      maxDrawdown: 0,
      maxDrawdownPct: 0,
      startEquity: 25_000,
      endEquity: 25_000,
      equityCurve: [],
    });
  });

  it('computes wins, losses, profit factor, averages, drawdown and curve', () => {
    const trades = [
      trade({ id: 't3', entry_ts: 2500, exit_ts: 4000, pnl: 100, fees: 2.5 }),
      trade({ id: 't1', entry_ts: 1000, exit_ts: 2000, pnl: 200, fees: 2 }),
      trade({ id: 't4', entry_ts: 3500, exit_ts: 5000, pnl: 0, fees: 1 }),
      trade({ id: 't2', entry_ts: 1500, exit_ts: 3000, pnl: -50, fees: 1.5 }),
    ];
    const summary = summarizePeriod(trades, 25_000);

    expect(summary.trades).toBe(4);
    expect(summary.wins).toBe(2);
    expect(summary.losses).toBe(1);
    expect(summary.breakeven).toBe(1);
    expect(summary.winRate).toBe(50);
    expect(summary.grossProfit).toBe(300);
    expect(summary.grossLoss).toBe(-50);
    expect(summary.profitFactor).toBe(6);
    expect(summary.netPnl).toBe(250);
    expect(summary.fees).toBe(7);
    expect(summary.avgWin).toBe(150);
    expect(summary.avgLoss).toBe(-50);
    expect(summary.bestTrade).toBe(200);
    expect(summary.worstTrade).toBe(-50);
    expect(summary.bestTradeTs).toBe(2000);
    expect(summary.worstTradeTs).toBe(3000);
    expect(summary.maxDrawdown).toBe(50);
    expect(summary.maxDrawdownPct).toBe(0.198);
    expect(summary.startEquity).toBe(25_000);
    expect(summary.endEquity).toBe(25_250);
    expect(summary.equityCurve).toEqual([
      { ts: 1000, equity: 25_000 },
      { ts: 2000, equity: 25_200 },
      { ts: 3000, equity: 25_150 },
      { ts: 4000, equity: 25_250 },
      { ts: 5000, equity: 25_250 },
    ]);
  });

  it('handles a period with only winners', () => {
    const summary = summarizePeriod(
      [
        trade({ id: 'a', exit_ts: 2000, pnl: 100, fees: 1 }),
        trade({ id: 'b', exit_ts: 3000, pnl: 50, fees: 1 }),
      ],
      25_000,
    );
    expect(summary.wins).toBe(2);
    expect(summary.losses).toBe(0);
    expect(summary.winRate).toBe(100);
    expect(summary.profitFactor).toBeNull();
    expect(summary.avgWin).toBe(75);
    expect(summary.avgLoss).toBeNull();
    expect(summary.bestTrade).toBe(100);
    expect(summary.worstTrade).toBe(50);
    expect(summary.maxDrawdown).toBe(0);
    expect(summary.endEquity).toBe(25_150);
  });

  it('handles a period with only losers', () => {
    const summary = summarizePeriod(
      [
        trade({ id: 'a', exit_ts: 2000, pnl: -100, fees: 1 }),
        trade({ id: 'b', exit_ts: 3000, pnl: -50, fees: 1 }),
      ],
      25_000,
    );
    expect(summary.wins).toBe(0);
    expect(summary.losses).toBe(2);
    expect(summary.winRate).toBe(0);
    expect(summary.profitFactor).toBe(0);
    expect(summary.avgWin).toBeNull();
    expect(summary.avgLoss).toBe(-75);
    expect(summary.bestTrade).toBe(-50);
    expect(summary.worstTrade).toBe(-100);
    expect(summary.maxDrawdown).toBe(150);
    expect(summary.maxDrawdownPct).toBe(0.6);
    expect(summary.endEquity).toBe(24_850);
  });

  it('tracks the worst drawdown after a new peak', () => {
    const summary = summarizePeriod(
      [
        trade({ id: 'a', exit_ts: 1000, pnl: 200 }),
        trade({ id: 'b', exit_ts: 2000, pnl: -500 }),
        trade({ id: 'c', exit_ts: 3000, pnl: 100 }),
        trade({ id: 'd', exit_ts: 4000, pnl: 600 }),
        trade({ id: 'e', exit_ts: 5000, pnl: -100 }),
      ],
      1000,
    );
    expect(summary.maxDrawdown).toBe(500);
    expect(summary.maxDrawdownPct).toBe(41.667);
    expect(summary.endEquity).toBe(1300);
  });

  it('treats missing or invalid numbers as zero', () => {
    const summary = summarizePeriod(
      [
        trade({ id: 'a', exit_ts: 1000, pnl: 100, fees: undefined as unknown as number }),
        trade({ id: 'b', exit_ts: 2000, pnl: Number.NaN, fees: 2 }),
      ],
      25_000,
    );
    expect(summary.trades).toBe(2);
    expect(summary.wins).toBe(1);
    expect(summary.breakeven).toBe(1);
    expect(summary.netPnl).toBe(100);
    expect(summary.fees).toBe(2);
  });
});

describe('periodRangeText', () => {
  it('shows the calendar range when the period has dates', () => {
    expect(periodRangeText({ from: '2026-12-01', to: '2026-12-24' }, [])).toBe(
      '2026-12-01 → 2026-12-24 (ET)',
    );
  });

  it('uses the trades for all history and returns null when empty', () => {
    const trades = [
      trade({ exit_ts: ts('2026-11-10T15:00:00Z') }),
      trade({ exit_ts: ts('2026-12-05T15:00:00Z') }),
    ];
    expect(periodRangeText({ from: null, to: null }, trades)).toBe('2026-11-10 → 2026-12-05 (ET)');
    expect(periodRangeText({ from: null, to: null }, [])).toBeNull();
  });
});

describe('sortTradesByExit', () => {
  it('sorts by exit time and breaks ties by entry time and id', () => {
    const trades = [
      trade({ id: 'b', entry_ts: 10, exit_ts: 100 }),
      trade({ id: 'a', entry_ts: 10, exit_ts: 100 }),
      trade({ id: 'c', entry_ts: 5, exit_ts: 100 }),
      trade({ id: 'd', entry_ts: 20, exit_ts: 50 }),
    ];
    expect(sortTradesByExit(trades).map((item) => item.id)).toEqual(['d', 'c', 'a', 'b']);
    expect(sortTradesByExit(trades, 'desc').map((item) => item.id)).toEqual(['b', 'a', 'c', 'd']);
  });
});

describe('tradesToCsv', () => {
  it('writes a semicolon CSV in chronological order with a header', () => {
    const trades = [
      trade({
        id: 'new',
        exit_ts: ts('2026-12-10T15:30:00Z'),
        entry_ts: ts('2026-12-10T15:00:00Z'),
        direction: 'short',
        pnl: -50,
        fees: 1.5,
        r_multiple: -1,
        exit_reason: 'stop_loss',
        notes: 'nota; con "comillas"\ny salto',
        tags: ['fomo', 'news'],
        screenshot: 'C:\\shots\\a;b.png',
      }),
      trade({
        id: 'old',
        exit_ts: ts('2026-12-09T16:00:00Z'),
        entry_ts: ts('2026-12-09T15:00:00Z'),
        pnl: 200,
        fees: 2,
        r_multiple: 2,
        exit_reason: 'take_profit',
        notes: '',
        tags: [],
        screenshot: '',
      }),
    ];
    const csv = tradesToCsv(trades);
    const lines = csv.split('\r\n');
    expect(lines[0]).toBe(
      'Fecha;Hora;Instrumento;Direccion;Cantidad;Entrada;Salida;StopLoss;TakeProfit;ResultadoUSD;Comisiones;R;DuracionSeg;TipoSenal;MotivoEntrada;MotivoSalida;Modo;Notas;Etiquetas;Captura',
    );
    expect(lines[1]).toContain('2026-12-09;11:00:00;MNQ;Larga;1;20000.00;20100.00;19950.00;20150.00;200.00;2.00;2.00;600;ORB;');
    expect(lines[1]).toContain(';take_profit;paper;;;');
    expect(lines[2]).toContain('2026-12-10;10:30:00;MNQ;Corta;1;20000.00;20100.00;19950.00;20150.00;-50.00;1.50;-1.00;600;ORB;');
    expect(lines[2]).toContain(';"nota; con ""comillas""\ny salto";fomo, news;"C:\\shots\\a;b.png"');
    expect(lines).toHaveLength(4);
    expect(csv.endsWith('\r\n')).toBe(true);
    expect(csv.startsWith('\uFEFF')).toBe(false);
  });

  it('writes only the header when there are no trades', () => {
    expect(tradesToCsv([])).toBe(
      'Fecha;Hora;Instrumento;Direccion;Cantidad;Entrada;Salida;StopLoss;TakeProfit;ResultadoUSD;Comisiones;R;DuracionSeg;TipoSenal;MotivoEntrada;MotivoSalida;Modo;Notas;Etiquetas;Captura\r\n',
    );
  });
});

describe('reportCsvFilename', () => {
  it('uses the ET date and the interface language', () => {
    expect(reportCsvFilename(new Date('2026-12-24T15:00:00Z'))).toBe(
      'yedbot_operaciones_2026-12-24.csv',
    );
    expect(reportCsvFilename(new Date('2026-12-24T15:00:00Z'), 'en')).toBe(
      'yedbot_trades_2026-12-24.csv',
    );
    expect(reportCsvFilename(new Date('2026-12-24T03:00:00Z'))).toBe(
      'yedbot_operaciones_2026-12-23.csv',
    );
  });
});
