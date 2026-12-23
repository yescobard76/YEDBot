import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { MonteCarloResponse, Snapshot } from '../types';
import MonteCarloCard, { monteCarloDefaults } from './MonteCarloCard';

const mocks = vi.hoisted(() => ({
  api: { monteCarlo: vi.fn() },
}));

vi.mock('../api', () => ({ api: mocks.api }));

function makeResponse(overrides: Partial<MonteCarloResponse> = {}): MonteCarloResponse {
  return {
    simulations: 2000,
    horizon_sessions: 60,
    block_sessions: 20,
    risk_per_trade: 250,
    max_loss: 500,
    profit_target: 1000,
    p_max_loss: 0.125,
    p_target: 0.5,
    p_neither: 0.375,
    expected_max_drawdown: 420.5,
    expected_max_drawdown_r: 1.68,
    p95_max_drawdown: 780.25,
    worst_max_drawdown: 950,
    expected_final_pnl: 310.75,
    mean_trades: 42.3,
    sessions: 12,
    trades: 35,
    ...overrides,
  };
}

function makeSnap(overrides: { risk?: Record<string, unknown>; settings?: Record<string, unknown> } = {}): Snapshot {
  return {
    risk: { equity: 25_000, ...(overrides.risk || {}) },
    settings: overrides.settings || {},
  } as unknown as Snapshot;
}

describe('monteCarloDefaults edge cases', () => {
  it('falls back to the risk state when settings.risk is missing', () => {
    const defaults = monteCarloDefaults(
      makeSnap({ risk: { initial_capital: 40_000, risk_per_trade_pct: 0.5 } }),
    );
    expect(defaults.risk_per_trade).toBe(200);
    expect(defaults.max_loss).toBe(400);
    expect(defaults.profit_target).toBe(800);
  });

  it('falls back to 250 when the calculated risk per trade is zero', () => {
    const defaults = monteCarloDefaults(
      makeSnap({ risk: { initial_capital: 0, risk_per_trade_pct: 0 } }),
    );
    expect(defaults.risk_per_trade).toBe(250);
    expect(defaults.max_loss).toBe(500);
    expect(defaults.profit_target).toBe(1000);
  });

  it('ignores zero prop values and uses the daily limit or 2x risk', () => {
    const defaults = monteCarloDefaults(
      makeSnap({
        risk: { daily_loss_limit: 600 },
        settings: { prop: { enabled: true, max_loss: 0, profit_target: 0 } },
      }),
    );
    expect(defaults.max_loss).toBe(600);
    expect(defaults.profit_target).toBe(1200);
  });
});

describe('MonteCarloCard edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.monteCarlo.mockReset();
    mocks.api.monteCarlo.mockResolvedValue(makeResponse());
  });

  it('shows the fallback error when the request fails without a message', async () => {
    mocks.api.monteCarlo.mockRejectedValueOnce({});
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No se pudo ejecutar la simulación.',
    );
  });

  it('does not send the period when it is all', async () => {
    render(<MonteCarloCard snap={makeSnap()} period="all" />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    await waitFor(() =>
      expect(mocks.api.monteCarlo).toHaveBeenCalledWith(
        expect.objectContaining({ period: undefined }),
      ),
    );
  });

  it('marks a negative expected final PnL as negative', async () => {
    mocks.api.monteCarlo.mockResolvedValueOnce(makeResponse({ expected_final_pnl: -310.75 }));
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    const value = await screen.findByText('-$310.75');
    expect(value).toHaveClass('neg');
  });
});
