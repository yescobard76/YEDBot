import React from 'react';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makePosition, makeRisk, makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import type { Snapshot } from '../types';
import Dashboard from './Dashboard';

const mocks = vi.hoisted(() => ({
  state: { snap: null as Snapshot | null },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.state.snap, chartHistory: [] }),
}));

vi.mock('../components/CandleChart', () => ({ default: () => null }));
vi.mock('../components/LabCard', () => ({ default: () => null }));
vi.mock('../components/PaperCurrentCard', () => ({ default: () => null }));
vi.mock('../components/panels', () => ({
  DaySnapshot: () => null,
  PositionPanel: () => null,
  StrategyPanel: () => null,
}));

function fullSnapshot(): Snapshot {
  const base = makeSnapshot();
  return makeSnapshot({
    opening_range: { ...base.opening_range!, complete: true, high: 20_120, low: 20_000 },
    assessment: {
      ...base.assessment,
      smt: { bias: 'bullish' } as unknown as Snapshot['assessment']['smt'],
    },
    position: makePosition({ direction: 'long', unrealized: 160, current_price: 20_080 }),
    recent_trades: [
      makeTrade({
        direction: 'short',
        pnl: -50,
        r_multiple: -1,
        exit_reason: 'stop_loss',
      }),
    ],
    historical_series: {
      commission_per_contract_side: 0.74,
      slippage_ticks: 1,
      series: [
        { key: 'bruto', label: 'Bruto', trades: 3, net_profit: 100, profit_factor: null, win_rate: 66.7, wins: 2, losses: 1 },
        { key: 'neto', label: 'Neto', trades: 3, net_profit: 80, profit_factor: 1.5, win_rate: 66.7, wins: 2, losses: 1 },
        { key: 'neto_doble', label: 'Neto 2×', trades: 3, net_profit: 60, profit_factor: 1.2, win_rate: 66.7, wins: 2, losses: 1 },
      ],
      breakdown: { bruto: 100, commission: -2, slippage: -1, entry_price: 5, neto: 80, neto_doble: 60 },
    },
    stats: makeStats({
      trades: 2,
      wins: 1,
      losses: 1,
      win_rate: 50,
      profit_factor: null,
      net_profit: 150,
      expectancy: 75,
      avg_r: 0.5,
      total_r: 1,
      max_drawdown_pct: 1.2,
      worst_loss_streak: 1,
      equity_curve: [
        { ts: 1_700_000_000, equity: 25_000 },
        { ts: 1_700_100_000, equity: 25_150 },
      ],
    }),
  });
}

describe('Dashboard extra', () => {
  beforeEach(() => {
    mocks.state.snap = fullSnapshot();
  });

  it('shows the historical table, open position, recent trades and equity curve', () => {
    render(<Dashboard />);

    expect(screen.getByText('OR 20120.00 / 20000.00')).toBeInTheDocument();
    expect(screen.getByText('SMT alcista')).toBeInTheDocument();
    expect(screen.getByText('Posición larga')).toBeInTheDocument();
    expect(screen.getByText('Posiciones')).toBeInTheDocument();
    expect(screen.getByText('(1)')).toBeInTheDocument();
    expect(screen.getByText('Larga')).toBeInTheDocument();
    expect(screen.getByText('Abierta')).toBeInTheDocument();
    expect(screen.getByText('+$160.00')).toBeInTheDocument();
    expect(screen.getByText('Corta')).toBeInTheDocument();
    expect(screen.getByText('-$50.00')).toBeInTheDocument();
    expect(screen.getByText('Stop loss')).toBeInTheDocument();

    expect(screen.getByText('Bruto y neto (histórico)')).toBeInTheDocument();
    expect(screen.getByText('misma serie · 3 operaciones')).toBeInTheDocument();
    expect(screen.getByText('+$100.00')).toBeInTheDocument();
    expect(screen.getByText('+$80.00')).toBeInTheDocument();
    expect(screen.getByText('+$60.00')).toBeInTheDocument();
    expect(
      screen.getByText(/Desglose: comisión -\$2\.00 · deslizamiento -\$1\.00 · Δ entrada \+\$5\.00/),
    ).toBeInTheDocument();
    expect(document.querySelector('.chart-period')).not.toBeNull();
  });

  it('shows an infinite profit factor as positive when there are no losses', () => {
    render(<Dashboard />);

    const values = screen.getAllByText('∞');
    const metric = values.find((node) => node.classList.contains('metric-value'));
    expect(metric).toBeDefined();
    expect(metric).toHaveClass('pos');
  });

  it('shows forming OR, bearish SMT, short position, negative PnL and empty states', () => {
    const base = makeSnapshot();
    mocks.state.snap = makeSnapshot({
      opening_range: { ...base.opening_range!, complete: false },
      assessment: {
        ...base.assessment,
        smt: { bias: 'bearish' } as unknown as Snapshot['assessment']['smt'],
      },
      position: makePosition({ direction: 'short', unrealized: -40, current_price: 20_040 }),
      recent_trades: [],
      risk: makeRisk({ daily_pnl: -50, daily_pnl_pct: -0.2, emergency: true, blocked_reason: 'Límite diario' }),
      stats: makeStats({ trades: 0, profit_factor: null, net_profit: 0, equity_curve: [] }),
    });
    render(<Dashboard />);

    expect(screen.getByText('OR en formación')).toBeInTheDocument();
    expect(screen.getByText('SMT bajista')).toBeInTheDocument();
    expect(screen.getByText('Posición corta')).toBeInTheDocument();
    expect(screen.getByText('Corta')).toBeInTheDocument();
    expect(screen.getByText('-$40.00')).toBeInTheDocument();
    expect(screen.getByText('Emergencia')).toBeInTheDocument();
    expect(screen.getByText('Límite diario')).toBeInTheDocument();
    expect(screen.getByText('Sin operaciones cerradas')).toBeInTheDocument();
    expect(screen.getByText('Curva vacía')).toBeInTheDocument();
    expect(screen.getByText('—')).toBeInTheDocument();
  });

  it('shows the empty position state and renders nothing without a snapshot', () => {
    mocks.state.snap = makeSnapshot({ position: null });
    const { unmount } = render(<Dashboard />);
    expect(screen.getByText('Sin posiciones abiertas')).toBeInTheDocument();
    unmount();

    mocks.state.snap = null;
    const { container } = render(<Dashboard />);
    expect(container).toBeEmptyDOMElement();
  });
});
