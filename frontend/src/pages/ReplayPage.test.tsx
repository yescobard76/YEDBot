import React from 'react';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import type { OHLC, Trade, TradeBarsResponse } from '../types';
import { REPLAY_STEP_MS } from '../replayLogic';
import { navigateTo } from '../navigation';
import ReplayPage from './ReplayPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  tradeBars: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: {
    trades: mocks.trades,
    tradeBars: mocks.tradeBars,
  },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

vi.mock('../components/CandleChart', () => ({
  default: (props: {
    bars: unknown[];
    markers: unknown[];
    position: unknown;
    enableKeyboard?: boolean;
    resetViewKey?: string | number | null;
  }) => (
    <div
      data-testid="candle"
      data-bars={props.bars.length}
      data-markers={props.markers.length}
      data-position={props.position ? 'yes' : 'no'}
      data-keyboard={String(props.enableKeyboard)}
      data-view={String(props.resetViewKey)}
    />
  ),
}));

const TRADE_A = makeTrade({
  id: 'a',
  entry_ts: 1_700_000_000,
  exit_ts: 1_700_000_600,
  entry_price: 20_000,
  exit_price: 20_100,
  stop: 19_950,
  target: 20_150,
  pnl: 200,
  r_multiple: 2,
  exit_reason: 'take_profit',
  direction: 'long',
  qty: 2,
  signal_type: 'ORB',
  entry_reason: 'Ruptura del ORH',
});

const TRADE_B = makeTrade({
  id: 'b',
  entry_ts: 1_700_100_000,
  exit_ts: 1_700_100_300,
  entry_price: 20_100,
  exit_price: 20_050,
  stop: 20_150,
  target: 19_950,
  pnl: -100,
  r_multiple: -1,
  exit_reason: 'stop_loss',
  direction: 'short',
  qty: 1,
  signal_type: 'ORB+SMT',
  entry_reason: 'Ruptura del ORL',
});

const TRADE_C = makeTrade({
  id: 'c',
  entry_ts: 1_700_200_000,
  exit_ts: 1_700_200_900,
  entry_price: 20_050,
  exit_price: 20_150,
  stop: 20_000,
  target: 20_200,
  pnl: 300,
  r_multiple: 3,
  exit_reason: 'session_close',
  direction: 'long',
  qty: 3,
  signal_type: 'ORB+SMT+Retest',
  entry_reason: 'Cierre de sesión',
});

const TRADES = [TRADE_A, TRADE_B, TRADE_C];

function barsFor(trade: Trade): OHLC[] {
  const start = trade.entry_ts - 3600;
  return Array.from({ length: 120 }, (_, index) => ({
    t: start + index * 60,
    o: 20_000 + index,
    h: 20_002 + index,
    l: 19_999 + index,
    c: 20_001 + index,
    v: 10,
  }));
}

function barsResponse(trade: Trade): TradeBarsResponse {
  const bars = barsFor(trade);
  return { trade_id: trade.id, session: '2023-11-14', bars, count: bars.length, source: 'simulated' };
}

function resolveBars(id: string): Promise<TradeBarsResponse> {
  const trade = TRADES.find((item) => item.id === id);
  return trade ? Promise.resolve(barsResponse(trade)) : Promise.reject(new Error('missing'));
}

beforeEach(() => {
  window.localStorage.clear();
  mocks.trades.mockReset();
  mocks.tradeBars.mockReset();
  mocks.snap = makeSnapshot();
  mocks.trades.mockResolvedValue({ items: [TRADE_C, TRADE_A, TRADE_B], total: 3, limit: 500, offset: 0 });
  mocks.tradeBars.mockImplementation(resolveBars);
});

afterEach(() => {
  vi.useRealTimers();
});

describe('ReplayPage', () => {
  it('loads paper trades in chronological order and shows the first trade on the chart', async () => {
    render(<ReplayPage />);

    expect(await screen.findByText('Operación 1 de 3')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 500 });
    expect(mocks.tradeBars).toHaveBeenCalledWith('a');
    expect(screen.getByText('Detalle de la operación')).toBeInTheDocument();
    expect(screen.getAllByText('+$200.00').length).toBeGreaterThan(0);
    expect(screen.getAllByText('+2.00 R').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Take profit').length).toBeGreaterThan(0);
    expect(screen.getByText('Ruptura del ORH')).toBeInTheDocument();
    expect(screen.getByText('2 contratos')).toBeInTheDocument();

    const candle = await screen.findByTestId('candle');
    expect(candle).toHaveAttribute('data-markers', '2');
    expect(candle).toHaveAttribute('data-position', 'yes');
    expect(candle).toHaveAttribute('data-keyboard', 'false');
    expect(Number(candle.getAttribute('data-bars'))).toBeGreaterThan(0);
  });

  it('steps with the buttons and the keyboard arrows', async () => {
    render(<ReplayPage />);
    await screen.findByText('Operación 1 de 3');

    const previous = screen.getByRole('button', { name: 'Operación anterior' });
    const next = screen.getByRole('button', { name: 'Operación siguiente' });
    expect(previous).toBeDisabled();

    fireEvent.click(next);
    expect(await screen.findByText('Operación 2 de 3')).toBeInTheDocument();
    expect(screen.getAllByText('-$100.00').length).toBeGreaterThan(0);
    expect(screen.getAllByText('-1.00 R').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Stop loss').length).toBeGreaterThan(0);

    fireEvent.click(previous);
    expect(await screen.findByText('Operación 1 de 3')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(await screen.findByText('Operación 2 de 3')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    expect(await screen.findByText('Operación 1 de 3')).toBeInTheDocument();

    const input = document.createElement('input');
    document.body.appendChild(input);
    fireEvent.keyDown(input, { key: 'ArrowRight' });
    expect(screen.getByText('Operación 1 de 3')).toBeInTheDocument();
    input.remove();
  });

  it('jumps to a trade from the list', async () => {
    render(<ReplayPage />);
    await screen.findByText('Operación 1 de 3');

    fireEvent.click(screen.getByRole('button', { name: 'Ir a la operación 3' }));

    expect(await screen.findByText('Operación 3 de 3')).toBeInTheDocument();
    expect(screen.getAllByText('+$300.00').length).toBeGreaterThan(0);
    expect(screen.getAllByText('+3.00 R').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Cierre de sesión').length).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: 'Ir a la operación 3' })).toHaveAttribute('aria-current', 'true');
  });

  it('opens on the trade requested from another page', async () => {
    navigateTo({ page: 'repeticion', tradeId: 'c' });
    render(<ReplayPage />);

    expect(await screen.findByText('Operación 3 de 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ir a la operación 3' })).toHaveAttribute('aria-current', 'true');
  });

  it('plays slowly, pauses, stops at the last trade and restarts from the first', async () => {
    render(<ReplayPage />);
    await screen.findByText('Operación 1 de 3');
    await screen.findByTestId('candle');

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole('button', { name: 'Reproducir repetición' }));
    expect(screen.getByRole('button', { name: 'Pausar repetición' })).toBeInTheDocument();

    await act(async () => {
      vi.advanceTimersByTime(REPLAY_STEP_MS);
    });
    expect(screen.getByText('Operación 2 de 3')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Pausar repetición' }));
    await act(async () => {
      vi.advanceTimersByTime(REPLAY_STEP_MS * 2);
    });
    expect(screen.getByText('Operación 2 de 3')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Reproducir repetición' }));
    await act(async () => {
      vi.advanceTimersByTime(REPLAY_STEP_MS);
    });
    expect(screen.getByText('Operación 3 de 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Reproducir repetición' })).toBeInTheDocument();

    await act(async () => {
      vi.advanceTimersByTime(REPLAY_STEP_MS);
    });
    expect(screen.getByText('Operación 3 de 3')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Reproducir repetición' }));
    expect(screen.getByText('Operación 1 de 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Pausar repetición' })).toBeInTheDocument();
  });

  it('shows the empty state when there are no paper trades', async () => {
    mocks.trades.mockResolvedValue({
      items: [makeTrade({ id: 'live', mode: 'live' })],
      total: 1,
      limit: 500,
      offset: 0,
    });
    render(<ReplayPage />);

    expect(await screen.findByText('Sin operaciones para repetir')).toBeInTheDocument();
    expect(mocks.tradeBars).not.toHaveBeenCalled();
  });

  it('shows a bars error and retries', async () => {
    mocks.tradeBars.mockRejectedValueOnce(new Error('boom'));
    render(<ReplayPage />);

    expect(await screen.findByText('No se pudieron cargar las velas de esta operación.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByTestId('candle')).toBeInTheDocument();
  });

  it('refetches trades when the engine reports new trades', async () => {
    const { rerender } = render(<ReplayPage />);
    await screen.findByText('Operación 1 de 3');
    expect(mocks.trades).toHaveBeenCalledTimes(1);

    mocks.snap = makeSnapshot({ stats: makeStats({ trades: 4 }) });
    rerender(<ReplayPage />);

    await waitFor(() => expect(mocks.trades).toHaveBeenCalledTimes(2));
  });

  it('shows the simulated data banner', async () => {
    mocks.snap = makeSnapshot({
      data: { ...makeSnapshot().data, quality: 'simulated' },
    });
    render(<ReplayPage />);

    expect(await screen.findByText(/Datos simulados de replay/)).toBeInTheDocument();
  });

  it('renders in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <ReplayPage />
      </I18nProvider>,
    );

    expect(await screen.findByText('Trade 1 of 3')).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1, name: 'Replay' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous trade' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next trade' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Play replay' })).toBeInTheDocument();
    expect(screen.getByText('Trade details')).toBeInTheDocument();
    expect(screen.getByText('Entry time')).toBeInTheDocument();
    expect(screen.getByText('Exit time')).toBeInTheDocument();
    expect(screen.getByText('Trade list')).toBeInTheDocument();
    expect(screen.getAllByText('Take profit').length).toBeGreaterThan(0);
  });
});
