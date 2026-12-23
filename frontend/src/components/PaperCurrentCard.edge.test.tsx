import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { Snapshot, Stats } from '../types';
import PaperCurrentCard, { useCurrentPaper } from './PaperCurrentCard';

function stats(overrides: Partial<Stats> = {}): Stats {
  return {
    trades: 1,
    wins: 1,
    losses: 0,
    win_rate: 100,
    profit_factor: null,
    net_profit: 350.52,
    max_drawdown: 0,
    ...overrides,
  } as unknown as Stats;
}

function snap(overrides: Partial<Snapshot['paper_current']> = {}, extra: Partial<Snapshot> = {}): Snapshot {
  return {
    status: 'running',
    stats: { trades: 1 },
    config_sha256: '9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f',
    paper_current: {
      config_sha256: '9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f',
      trades: 1,
      stats: stats(),
      ...overrides,
    },
    settings: {
      strategy: { entry_reference: 'or_mid', entry_trigger: 'close', tp_rr: 3.0 },
      risk: { initial_capital: 25000, risk_per_trade_pct: 1.0, max_contracts: 10 },
      execution: { fill_model: 'next_open' },
    },
    ...extra,
  } as unknown as Snapshot;
}

function HookProbe({ value }: { value: Snapshot | null }) {
  const data = useCurrentPaper(value);
  return (
    <div data-testid="probe">
      {JSON.stringify({
        trades: data.trades,
        sha: data.configSha256,
        pf: data.stats.profit_factor,
      })}
    </div>
  );
}

describe('PaperCurrentCard edge cases', () => {
  it('shows a negative net and a profit factor below 1 as negative', () => {
    render(
      <PaperCurrentCard
        snap={snap({
          stats: stats({ net_profit: -120, profit_factor: 0.8, wins: 1, losses: 2, win_rate: 33.3 }),
        })}
      />,
    );

    expect(screen.getByText('-$120.00')).toHaveClass('neg');
    expect(screen.getByText('0.80')).toHaveClass('neg');
    expect(screen.getByText('1 ganadoras')).toBeInTheDocument();
  });

  it('shows a profit factor of 1 or more as positive', () => {
    render(
      <PaperCurrentCard
        snap={snap({ stats: stats({ net_profit: 200, profit_factor: 1.5, wins: 2 }) })}
      />,
    );

    expect(screen.getByText('1.50')).toHaveClass('pos');
  });

  it('shows an infinite profit factor as positive when there are no losses', () => {
    render(
      <PaperCurrentCard
        snap={snap({ stats: stats({ net_profit: 350.52, profit_factor: null, wins: 1 }) })}
      />,
    );

    const value = screen.getByText('∞');
    expect(value).toHaveClass('pos');
    expect(value).not.toHaveClass('neg');
  });

  it('shows a neutral infinite profit factor when net profit is zero', () => {
    render(
      <PaperCurrentCard
        snap={snap({ stats: stats({ net_profit: 0, profit_factor: null, wins: 0 }) })}
      />,
    );

    expect(screen.getByText('∞')).toHaveClass('neutral');
  });

  it('falls back to the snapshot hash and default labels without settings', () => {
    const base = snap({ config_sha256: null }, { settings: {} as Snapshot['settings'] });
    render(<PaperCurrentCard snap={base} />);

    expect(screen.getByText(/Configuración viva · 9bf4f9c7e1dc…/)).toBeInTheDocument();
    expect(screen.getByText('0 contratos · TP 0.0 · —/— · —')).toBeInTheDocument();
  });

  it('shows sin hash when neither hash is available and Motor detenido when stopped', () => {
    render(
      <PaperCurrentCard
        snap={snap({ config_sha256: null }, { config_sha256: null, status: 'stopped' })}
      />,
    );

    expect(screen.getByText('Motor detenido')).toBeInTheDocument();
    expect(screen.getByText(/Configuración viva · sin hash/)).toBeInTheDocument();
  });

  it('returns empty defaults from useCurrentPaper without a snapshot', () => {
    render(<HookProbe value={null} />);

    expect(screen.getByTestId('probe')).toHaveTextContent(
      '{"trades":0,"sha":null,"pf":0}',
    );
  });
});
