import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats, makeTrade } from './test/fixtures';
import {
  buildReportHtml,
  escapeHtml,
  loadReportTrades,
  reportDateRange,
  reportFilename,
} from './report';

const mocks = vi.hoisted(() => ({ trades: vi.fn() }));

vi.mock('./api', () => ({
  api: { trades: mocks.trades },
}));

function reportStats() {
  return makeStats({
    trades: 2,
    wins: 1,
    losses: 1,
    breakeven: 0,
    win_rate: 50,
    profit_factor: 2.5,
    expectancy: 75,
    net_profit: 150,
    fees: 4,
    avg_win: 200,
    avg_loss: -50,
    avg_r: 0.5,
    total_r: 1,
    best_trade: 200,
    worst_trade: -50,
    max_drawdown: 300,
    max_drawdown_pct: 1.2,
    sharpe: 1.5,
    sortino: 2.1,
    best_win_streak: 1,
    worst_loss_streak: 1,
    avg_duration_sec: 600,
    equity_curve: [
      { ts: 1_700_000_000, equity: 25_000 },
      { ts: 1_700_000_600, equity: 25_200 },
      { ts: 1_700_001_200, equity: 25_150 },
    ],
  });
}

function reportSnapshot() {
  return makeSnapshot({
    settings: {
      strategy: {
        entry_reference: 'or_mid',
        entry_trigger: 'close',
        sl_mode: 'structural',
        tp_rr: 3,
        confirm_tf: '5m',
        use_smt: true,
      },
      risk: {
        initial_capital: 25_000,
        risk_per_trade_pct: 1,
        max_daily_loss_pct: 3,
        max_trades_per_day: 3,
        max_contracts: 5,
        max_sl_ticks: 200,
      },
      execution: { commission_per_contract_side: 0.62, slippage_ticks: 1 },
      orb: { start: '09:30', end: '10:00', timezone: 'America/New_York' },
      smt: { enabled: true },
    },
  });
}

describe('escapeHtml', () => {
  it('escapes HTML special characters', () => {
    expect(escapeHtml('<script>alert("x") & \'y\'</script>')).toBe(
      '&lt;script&gt;alert(&quot;x&quot;) &amp; &#39;y&#39;&lt;/script&gt;',
    );
    expect(escapeHtml(null)).toBe('');
    expect(escapeHtml(undefined)).toBe('');
    expect(escapeHtml(42)).toBe('42');
  });
});

describe('buildReportHtml', () => {
  it('builds a self-contained HTML report with the key numbers', () => {
    const trades = [
      makeTrade({
        id: 't1',
        entry_ts: 1_700_000_000,
        exit_ts: 1_700_000_600,
        pnl: 200,
        r_multiple: 2,
      }),
      makeTrade({
        id: 't2',
        entry_ts: 1_700_000_700,
        exit_ts: 1_700_001_200,
        pnl: -50,
        r_multiple: -1,
        direction: 'short',
        exit_reason: 'stop_loss',
      }),
    ];
    const html = buildReportHtml({
      stats: reportStats(),
      trades,
      snapshot: reportSnapshot(),
      periodLabel: 'Todo',
      generatedAt: 1_700_200_000,
    });

    expect(html.startsWith('<!doctype html>')).toBe(true);
    expect(html).toContain('<style>');
    expect(html).toContain('@media print');
    expect(html).toContain('<svg');
    expect(html).toContain('viewBox="0 0 760 230"');
    expect(html).not.toMatch(/<link\b/i);
    expect(html).not.toMatch(/<script\b/i);
    expect(html).not.toMatch(/https?:\/\//i);
    expect(html).not.toMatch(/@import/i);
    expect(html).not.toMatch(/url\(/i);

    expect(html).toContain('Informe de rendimiento');
    expect(html).toContain('Periodo: Todo');
    expect(html).toContain('2023-11-14 → 2023-11-14 (ET)');
    expect(html).toContain('2023-11-17 00:46:40 ET');

    expect(html).toContain('50.0%');
    expect(html).toContain('2.50');
    expect(html).toContain('+$75.00');
    expect(html).toContain('+$150.00');
    expect(html).toContain('1.20%');
    expect(html).toContain('-$300.00');
    expect(html).toContain('1.50 / 2.10');
    expect(html).toContain('Total 1.00 R');
    expect(html).toContain('10 min');
    expect(html).toContain('Comisiones $4.00');

    expect(html).toContain('MNQ');
    expect(html).toContain('Paper trading');
    expect(html).toContain('CSV histórico real');
    expect(html).toContain('$25,000.00');
    expect(html).toContain('1.0%');
    expect(html).toContain('3.0%');
    expect(html).toContain('3.0 R');
    expect(html).toContain('Mitad del OR');
    expect(html).toContain('Cierre de vela');
    expect(html).toContain('Estructural');
    expect(html).toContain('09:30–10:00 ET');
    expect(html).toContain('15:55 ET');
    expect(html).toContain('$0.62 por contrato y lado');
    expect(html).toContain('1 tick');
    expect(html).toContain('America/New_York');

    const tbody = html.slice(html.indexOf('<tbody>'), html.indexOf('</tbody>'));
    expect(tbody).toContain('<div>2023-11-14</div><div class="time">17:23:20</div>');
    expect(tbody).toContain('+$200.00');
    expect(tbody).toContain('-$50.00');
    expect(tbody).toContain('Larga');
    expect(tbody).toContain('Corta');
    expect(tbody).toContain('Take profit');
    expect(tbody).toContain('Stop loss');
    expect(tbody.indexOf('+$200.00')).toBeLessThan(tbody.indexOf('-$50.00'));
  });

  it('escapes HTML in trade and config fields', () => {
    const snapshot = makeSnapshot({
      instrument: '<b>MNQ</b>',
      data: { ...makeSnapshot().data, label: '<img src=x onerror=alert(1)>' },
    });
    const trade = makeTrade({
      symbol: '<script>alert("x")</script>',
      signal_type: '<img src=x onerror=alert(1)>',
      exit_reason: '<b>raro</b>',
    });
    const html = buildReportHtml({
      stats: makeStats({ trades: 1, wins: 1, win_rate: 100, net_profit: 200, expectancy: 200 }),
      trades: [trade],
      snapshot,
      periodLabel: '<i>Todo</i>',
      filters: ['<u>Largas</u>'],
      generatedAt: 1_700_200_000,
    });

    expect(html).not.toContain('<script>alert');
    expect(html).not.toContain('<img src=x');
    expect(html).not.toContain('<b>raro</b>');
    expect(html).not.toContain('<b>MNQ</b>');
    expect(html).not.toContain('<i>Todo</i>');
    expect(html).not.toContain('<u>Largas</u>');
    expect(html).toContain('&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;');
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;');
    expect(html).toContain('&lt;b&gt;raro&lt;/b&gt;');
    expect(html).toContain('&lt;b&gt;MNQ&lt;/b&gt;');
    expect(html).toContain('&lt;i&gt;Todo&lt;/i&gt;');
    expect(html).toContain('&lt;u&gt;Largas&lt;/u&gt;');
  });

  it('handles an empty period and simulated data', () => {
    const snapshot = makeSnapshot({
      data: { ...makeSnapshot().data, quality: 'simulated', simulated: true, kind: 'simulated' },
    });
    const html = buildReportHtml({
      stats: makeStats(),
      trades: [],
      snapshot,
      periodLabel: '30 días',
      generatedAt: 1_700_200_000,
    });

    expect(html).toContain('Periodo: 30 días');
    expect(html).toContain('Sin operaciones');
    expect(html).toContain('Sin operaciones en este periodo.');
    expect(html).toContain('Sin curva de equidad todavía');
    expect(html).toContain('No hay operaciones en este periodo.');
    expect(html).toContain('Datos simulados.');
  });

  it('notes the filters and the truncated trade list', () => {
    const html = buildReportHtml({
      stats: reportStats(),
      trades: [makeTrade()],
      snapshot: reportSnapshot(),
      periodLabel: 'Todo el historial',
      filters: ['Largas', 'Ganadoras'],
      totalTrades: 40,
      generatedAt: 1_700_200_000,
    });

    expect(html).toContain('Lista filtrada: Largas · Ganadoras');
    expect(html).toContain('Se muestran las 1 operaciones más recientes de 40.');
  });

  it('uses the full period range when the trade table is truncated', () => {
    const html = buildReportHtml({
      stats: makeStats({
        trades: 2500,
        wins: 1300,
        losses: 1200,
        equity_curve: [
          { ts: 1_600_000_000, equity: 25_000 },
          { ts: 1_700_001_200, equity: 25_150 },
        ],
      }),
      trades: [makeTrade({ entry_ts: 1_700_000_000, exit_ts: 1_700_000_600 })],
      snapshot: reportSnapshot(),
      periodLabel: 'Todo el historial',
      totalTrades: 2500,
      generatedAt: 1_700_200_000,
    });

    expect(html).toContain('2020-09-13 → 2023-11-14 (ET)');
    expect(html).toContain('Se muestran las 1 operaciones más recientes de 2500.');
  });
});

describe('reportDateRange', () => {
  it('uses the trades when present and the equity curve otherwise', () => {
    const trades = [
      makeTrade({ entry_ts: 1_700_000_000, exit_ts: 1_700_000_600 }),
      makeTrade({ entry_ts: 1_700_000_700, exit_ts: 1_700_001_200 }),
    ];
    expect(reportDateRange(trades, makeStats())).toEqual({
      from: 1_700_000_000,
      to: 1_700_001_200,
    });
    expect(reportDateRange([], reportStats())).toEqual({
      from: 1_700_000_000,
      to: 1_700_001_200,
    });
    expect(reportDateRange([], makeStats())).toEqual({ from: null, to: null });
  });

  it('uses the full stats range when the loaded trades are truncated', () => {
    const trades = [
      makeTrade({ entry_ts: 1_700_000_000, exit_ts: 1_700_000_600 }),
      makeTrade({ entry_ts: 1_700_000_700, exit_ts: 1_700_001_200 }),
    ];
    const stats = makeStats({
      trades: 2500,
      equity_curve: [
        { ts: 1_600_000_000, equity: 25_000 },
        { ts: 1_700_001_200, equity: 25_150 },
      ],
    });
    expect(reportDateRange(trades, stats, 2500)).toEqual({
      from: 1_600_000_000,
      to: 1_700_001_200,
    });
  });
});

describe('reportFilename', () => {
  it('uses the ET date', () => {
    expect(reportFilename(1_700_000_000)).toBe('informe_yedbot_2023-11-14.html');
  });
});

describe('loadReportTrades', () => {
  beforeEach(() => {
    mocks.trades.mockReset();
  });

  it('pages through all trades', async () => {
    const page1 = Array.from({ length: 500 }, (_, index) => makeTrade({ id: `a${index}` }));
    const page2 = Array.from({ length: 20 }, (_, index) => makeTrade({ id: `b${index}` }));
    mocks.trades
      .mockResolvedValueOnce({ items: page1, total: 520, limit: 500, offset: 0 })
      .mockResolvedValueOnce({ items: page2, total: 520, limit: 500, offset: 500 });

    const result = await loadReportTrades({ period: 'all' });

    expect(result.trades).toHaveLength(520);
    expect(result.total).toBe(520);
    expect(mocks.trades).toHaveBeenNthCalledWith(1, { period: 'all', limit: 500, offset: 0 });
    expect(mocks.trades).toHaveBeenNthCalledWith(2, { period: 'all', limit: 500, offset: 500 });
  });

  it('stops at the max number of trades', async () => {
    mocks.trades.mockImplementation(async ({ offset, limit }) => ({
      items: Array.from({ length: limit }, (_, index) => makeTrade({ id: `${offset}-${index}` })),
      total: 5000,
      limit,
      offset,
    }));

    const result = await loadReportTrades({ period: '30d' }, 600);

    expect(result.trades).toHaveLength(600);
    expect(result.total).toBe(5000);
    expect(mocks.trades).toHaveBeenCalledTimes(2);
    expect(mocks.trades).toHaveBeenNthCalledWith(1, { period: '30d', limit: 500, offset: 0 });
    expect(mocks.trades).toHaveBeenNthCalledWith(2, { period: '30d', limit: 100, offset: 500 });
  });
});
