import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { Snapshot, Stats } from '../types';
import PaperCurrentCard from './PaperCurrentCard';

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

function snap(overrides: Partial<Snapshot['paper_current']> = {}): Snapshot {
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
  } as unknown as Snapshot;
}

describe('PaperCurrentCard', () => {
  it('muestra sin datos cuando no hay operaciones del SHA vivo', () => {
    render(<PaperCurrentCard snap={snap({ trades: 0, stats: stats({ trades: 0, net_profit: 0, wins: 0, win_rate: 0 }) })} />);

    expect(screen.getByText('Sin datos con la configuración actual')).toBeTruthy();
    expect(screen.queryByText(/4[.,]883/)).toBeNull();
  });

  it('muestra el neto de la config viva y su SHA', () => {
    render(<PaperCurrentCard snap={snap()} />);

    expect(screen.getByText('Neto de la configuración')).toBeTruthy();
    expect(screen.getByText('+$350.52')).toBeTruthy();
    expect(screen.getByText('1 operaciones cerradas')).toBeTruthy();
    expect(screen.getAllByText(/9bf4f9c7e1dc/).length).toBeGreaterThan(0);
    expect(screen.queryByText(/4[.,]883/)).toBeNull();
  });

  it('muestra la referencia efectiva cuando retr33 está activo', () => {
    const active = snap();
    (active.settings as any).strategy.retr33_enabled = true;
    render(<PaperCurrentCard snap={active} />);

    expect(screen.getByText(/10 contratos · TP 3.0 · or_retracement\/close · next_open/)).toBeTruthy();
  });
});
