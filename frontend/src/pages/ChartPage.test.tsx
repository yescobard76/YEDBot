import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makePosition, makeSnapshot } from '../test/fixtures';
import ChartPage from './ChartPage';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    chartHistory: [],
  },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('../components/CandleChart', () => ({
  default: (props: { timeframe: number; showVwap?: boolean; showAtr?: boolean; bars: unknown[] }) => (
    <div
      data-testid="candle"
      data-tf={props.timeframe}
      data-vwap={String(Boolean(props.showVwap))}
      data-atr={String(Boolean(props.showAtr))}
      data-bars={props.bars.length}
    />
  ),
}));

vi.mock('../components/ComparisonChart', () => ({
  default: () => <div data-testid="comparison" />,
}));

describe('ChartPage', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.chartHistory = [];
  });

  it('changes timeframe and toggles VWAP and ATR', () => {
    render(<ChartPage />);

    expect(screen.getByText('Gráfico')).toBeInTheDocument();
    const candle = screen.getByTestId('candle');
    expect(candle).toHaveAttribute('data-tf', '15');
    expect(candle).toHaveAttribute('data-vwap', 'false');
    expect(candle).toHaveAttribute('data-atr', 'false');

    fireEvent.click(screen.getByRole('button', { name: '5m' }));
    expect(candle).toHaveAttribute('data-tf', '5');

    fireEvent.click(screen.getByRole('checkbox', { name: 'VWAP' }));
    fireEvent.click(screen.getByRole('checkbox', { name: 'ATR' }));
    expect(candle).toHaveAttribute('data-vwap', 'true');
    expect(candle).toHaveAttribute('data-atr', 'true');
  });

  it('shows the data quality banners', () => {
    mocks.state.snap = makeSnapshot({
      data: { ...makeSnapshot().data, quality: 'simulated', label: 'Replay simulado' },
    });
    const { rerender } = render(<ChartPage />);
    expect(screen.getByText(/Datos simulados de replay/)).toBeInTheDocument();

    mocks.state.snap = makeSnapshot();
    rerender(<ChartPage />);
    expect(screen.getByText(/Histórico real cargado desde CSV/)).toBeInTheDocument();
  });

  it('shows the intermarket chart only with enough data', () => {
    const { rerender } = render(<ChartPage />);
    expect(screen.getByText('Sin datos intermarket')).toBeInTheDocument();
    expect(screen.queryByTestId('comparison')).not.toBeInTheDocument();

    mocks.state.snap = makeSnapshot({
      chart: {
        ...makeSnapshot().chart,
        nq: [
          { t: 1, c: 100 },
          { t: 2, c: 101 },
        ],
        es: [
          { t: 1, c: 200 },
          { t: 2, c: 201 },
        ],
      },
    });
    rerender(<ChartPage />);
    expect(screen.getByTestId('comparison')).toBeInTheDocument();
    expect(screen.queryByText('Sin datos intermarket')).not.toBeInTheDocument();
  });

  it('shows the signal detail and position levels', () => {
    const { rerender } = render(<ChartPage />);
    expect(screen.getByText('Sin señal')).toBeInTheDocument();
    expect(screen.getByText('Esperando confirmación')).toBeInTheDocument();

    mocks.state.snap = makeSnapshot({
      position: makePosition(),
      assessment: {
        ...makeSnapshot().assessment,
        signal: {
          id: 'sig-1',
          ts: 1_700_000_000,
          direction: 'short',
          entry_price: 20_060,
          stop: 20_140,
          target: 19_820,
          qty: 1,
          risk_amount: 80,
          signal_type: 'ORB+SMT',
          entry_reason: 'Ruptura bajista confirmada',
          reference_level: 20_060,
          breakout_level: 20_000,
          smt_bias: 'bearish',
        },
      },
    });
    rerender(<ChartPage />);

    expect(screen.getByText('Validada')).toBeInTheDocument();
    expect(screen.getByText('ORB+SMT')).toBeInTheDocument();
    expect(screen.getByText('Corta')).toBeInTheDocument();
    expect(screen.getByText('Ruptura bajista confirmada')).toBeInTheDocument();
    expect(screen.getByText(/SL 19,950.00/)).toBeInTheDocument();
    expect(screen.getByText(/TP 20,150.00/)).toBeInTheDocument();
  });
});
