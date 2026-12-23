import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import type { MonteCarloResponse, Snapshot } from '../types';
import MonteCarloCard, { monteCarloDefaults } from './MonteCarloCard';

const mocks = vi.hoisted(() => ({
  api: {
    monteCarlo: vi.fn(),
  },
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
    risk: {
      equity: 25_000,
      initial_capital: 25_000,
      risk_per_trade_pct: 1,
      daily_loss_limit: 0,
      ...(overrides.risk || {}),
    },
    settings: {
      risk: { initial_capital: 25_000, risk_per_trade_pct: 1 },
      prop: { enabled: false },
      ...(overrides.settings || {}),
    },
  } as unknown as Snapshot;
}

describe('monteCarloDefaults', () => {
  it('uses 1% of capital as risk, 2x risk as max loss and 2x max loss as target', () => {
    expect(monteCarloDefaults(makeSnap())).toEqual({
      risk_per_trade: 250,
      max_loss: 500,
      profit_target: 1000,
      horizon_sessions: 60,
      simulations: 2000,
    });
  });

  it('falls back to sensible values without a snapshot', () => {
    expect(monteCarloDefaults(null)).toEqual({
      risk_per_trade: 250,
      max_loss: 500,
      profit_target: 1000,
      horizon_sessions: 60,
      simulations: 2000,
    });
  });

  it('uses the daily loss limit when the config exposes one', () => {
    const defaults = monteCarloDefaults(makeSnap({ risk: { daily_loss_limit: 750 } }));
    expect(defaults.risk_per_trade).toBe(250);
    expect(defaults.max_loss).toBe(750);
    expect(defaults.profit_target).toBe(1500);
  });

  it('uses the prop firm max loss and target when enabled', () => {
    const defaults = monteCarloDefaults(
      makeSnap({
        settings: {
          risk: { initial_capital: 50_000, risk_per_trade_pct: 1 },
          prop: { enabled: true, max_loss: 2000, profit_target: 3000 },
        },
      }),
    );
    expect(defaults.risk_per_trade).toBe(500);
    expect(defaults.max_loss).toBe(2000);
    expect(defaults.profit_target).toBe(3000);
  });
});

describe('MonteCarloCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.monteCarlo.mockReset();
    mocks.api.monteCarlo.mockResolvedValue(makeResponse());
  });

  it('shows the card, the honest note and the default inputs', () => {
    render(<MonteCarloCard snap={makeSnap()} />);

    expect(screen.getByText('Monte Carlo')).toBeInTheDocument();
    expect(
      screen.getByText('Mezcla tus operaciones al azar en bloques de 20 sesiones. Es una estimación, no una promesa.'),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Riesgo por operación ($)')).toHaveValue(250);
    expect(screen.getByLabelText('Pérdida máxima ($)')).toHaveValue(500);
    expect(screen.getByLabelText('Objetivo de ganancia ($)')).toHaveValue(1000);
    expect(screen.getByLabelText('Sesiones (horizonte)')).toHaveValue(60);
    expect(screen.getByLabelText('Simulaciones')).toHaveValue(2000);
    expect(screen.getByRole('button', { name: /Simular/ })).toBeEnabled();
    expect(screen.getByText(/Pulsa Simular para ver la probabilidad/)).toBeInTheDocument();
  });

  it('runs the simulation and shows probabilities, drawdowns, PnL and mean trades', async () => {
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    await waitFor(() =>
      expect(mocks.api.monteCarlo).toHaveBeenCalledWith({
        risk_per_trade: 250,
        max_loss: 500,
        profit_target: 1000,
        horizon_sessions: 60,
        simulations: 2000,
        period: undefined,
      }),
    );

    expect(await screen.findByText('12.5%')).toBeInTheDocument();
    expect(screen.getByText('50.0%')).toBeInTheDocument();
    expect(screen.getByText('37.5%')).toBeInTheDocument();
    expect(screen.getByText('Toca la pérdida máxima')).toBeInTheDocument();
    expect(screen.getByText('Llega al objetivo')).toBeInTheDocument();
    expect(screen.getByText('Se queda en medio')).toBeInTheDocument();
    expect(screen.getByText('-$420.50')).toBeInTheDocument();
    expect(screen.getByText('-$780.25')).toBeInTheDocument();
    expect(screen.getByText('+$310.75')).toBeInTheDocument();
    expect(screen.getByText('42.3')).toBeInTheDocument();
    expect(screen.getByText('12 sesiones · 35 operaciones')).toBeInTheDocument();
    expect(screen.getByText(/Con riesgo \$250\.00, pérdida máxima \$500\.00 y objetivo \$1,000\.00\./)).toBeInTheDocument();
    expect(
      screen.getByText(/Cada simulación recorre 60 sesiones\. Usa 12 sesiones y 35 operaciones reales en bloques de 20\./),
    ).toBeInTheDocument();

    const lossBar = screen.getByRole('progressbar', { name: 'Toca la pérdida máxima' });
    expect(lossBar).toHaveAttribute('aria-valuenow', '12.5');
    expect(lossBar).toHaveAttribute('aria-valuetext', '12.5%');
  });

  it('shows the loading state while the simulation runs', async () => {
    let resolveRequest!: (value: MonteCarloResponse) => void;
    mocks.api.monteCarlo.mockReturnValue(
      new Promise<MonteCarloResponse>((resolve) => {
        resolveRequest = resolve;
      }),
    );

    render(<MonteCarloCard snap={makeSnap()} />);
    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    expect(await screen.findByText('Simulando…')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Simulando…' })).toBeDisabled();

    resolveRequest(makeResponse());
    expect(await screen.findByText('12.5%')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Simular/ })).toBeEnabled();
  });

  it('shows the backend error when there are too few sessions', async () => {
    mocks.api.monteCarlo.mockRejectedValueOnce(
      new Error('Se necesitan al menos 5 sesiones con operaciones cerradas para simular. Hay 2.'),
    );
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Se necesitan al menos 5 sesiones con operaciones cerradas para simular. Hay 2.',
    );
    expect(screen.queryByText('12.5%')).not.toBeInTheDocument();
  });

  it('validates amounts before calling the API', async () => {
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.change(screen.getByLabelText('Riesgo por operación ($)'), { target: { value: '0' } });
    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Escribe números positivos en riesgo, pérdida máxima y objetivo.',
    );
    expect(mocks.api.monteCarlo).not.toHaveBeenCalled();
  });

  it('validates the horizon and the simulations cap', async () => {
    render(<MonteCarloCard snap={makeSnap()} />);

    fireEvent.change(screen.getByLabelText('Sesiones (horizonte)'), { target: { value: '0' } });
    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Las sesiones deben ser un número entero entre 1 y 250.',
    );

    fireEvent.change(screen.getByLabelText('Sesiones (horizonte)'), { target: { value: '60' } });
    fireEvent.change(screen.getByLabelText('Simulaciones'), { target: { value: '25000' } });
    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Las simulaciones deben ser un número entero entre 1 y 20000.',
    );
    expect(mocks.api.monteCarlo).not.toHaveBeenCalled();
  });

  it('sends the selected period and clears the result when it changes', async () => {
    const { rerender } = render(<MonteCarloCard snap={makeSnap()} period="30d" />);

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));
    await waitFor(() =>
      expect(mocks.api.monteCarlo).toHaveBeenCalledWith(
        expect.objectContaining({ period: '30d' }),
      ),
    );
    expect(await screen.findByText('12.5%')).toBeInTheDocument();

    rerender(<MonteCarloCard snap={makeSnap()} period="week" />);
    expect(screen.queryByText('12.5%')).not.toBeInTheDocument();
  });

  it('uses the prop firm defaults in the form', () => {
    render(
      <MonteCarloCard
        snap={makeSnap({
          settings: {
            risk: { initial_capital: 50_000, risk_per_trade_pct: 1 },
            prop: { enabled: true, max_loss: 2000, profit_target: 3000 },
          },
        })}
      />,
    );

    expect(screen.getByLabelText('Riesgo por operación ($)')).toHaveValue(500);
    expect(screen.getByLabelText('Pérdida máxima ($)')).toHaveValue(2000);
    expect(screen.getByLabelText('Objetivo de ganancia ($)')).toHaveValue(3000);
  });

  it('translates the server error in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.api.monteCarlo.mockRejectedValueOnce(
      new Error('Se necesitan al menos 3 sesiones con operaciones cerradas para simular. Hay 1.'),
    );
    render(
      <I18nProvider>
        <MonteCarloCard snap={makeSnap()} />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: /Simulate/ }));
    expect(
      await screen.findByText(
        'At least 3 sessions with closed trades are needed to simulate. There are 1.',
      ),
    ).toBeInTheDocument();
  });

  it('renders the card in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <MonteCarloCard snap={makeSnap()} />
      </I18nProvider>,
    );

    expect(screen.getByText('Monte Carlo')).toBeInTheDocument();
    expect(
      screen.getByText('Shuffles your trades at random in 20-session blocks. It is an estimate, not a promise.'),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Risk per trade ($)')).toHaveValue(250);
    expect(screen.getByLabelText('Max loss ($)')).toHaveValue(500);
    expect(screen.getByLabelText('Profit target ($)')).toHaveValue(1000);
    expect(screen.getByLabelText('Sessions (horizon)')).toHaveValue(60);
    expect(screen.getByLabelText('Simulations')).toHaveValue(2000);

    fireEvent.click(screen.getByRole('button', { name: /Simulate/ }));

    expect(await screen.findByText('Hits max loss')).toBeInTheDocument();
    expect(screen.getByText('Reaches the target')).toBeInTheDocument();
    expect(screen.getByText('Ends in between')).toBeInTheDocument();
    expect(screen.getByText('Expected max drawdown')).toBeInTheDocument();
    expect(screen.getByText('P95 drawdown')).toBeInTheDocument();
    expect(screen.getByText('Expected final P&L')).toBeInTheDocument();
    expect(screen.getByText('Average trades')).toBeInTheDocument();
  });

  it('translates a visible validation error when the language changes', async () => {
    window.localStorage.clear();
    render(
      <I18nProvider>
        <LanguageSwitch />
        <MonteCarloCard snap={makeSnap()} />
      </I18nProvider>,
    );

    fireEvent.change(screen.getByLabelText('Riesgo por operación ($)'), { target: { value: '0' } });
    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Escribe números positivos en riesgo, pérdida máxima y objetivo.',
    );

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Enter positive numbers for risk, max loss and target.',
    );
    window.localStorage.clear();
  });
});
