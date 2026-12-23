import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { makeMarketStatus } from '../test/fixtures';
import MarketSessionCard, { MARKET_REFRESH_MS } from './MarketSessionCard';

const mocks = vi.hoisted(() => ({
  marketStatus: vi.fn(),
}));

vi.mock('../api', () => ({ api: { marketStatus: mocks.marketStatus } }));

describe('MarketSessionCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.marketStatus.mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('shows the open market with the session window and ET time', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T10:30:00-04:00',
        next_open: '2025-06-04T09:00:00-04:00',
        is_open: true,
        state: 'open',
        feed_kind: 'live',
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado abierto')).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Sesión' })).toBeInTheDocument();
    expect(screen.getByText('Abierto')).toBeInTheDocument();
    expect(screen.getByText('Sesión: 09:00–16:00 ET')).toBeInTheDocument();
    expect(screen.getByText('Hora ET: 10:30')).toBeInTheDocument();
  });

  it('shows the countdown until the next open when closed', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T06:45:00-04:00',
        next_open: '2025-06-03T09:00:00-04:00',
        is_open: false,
        state: 'closed',
        feed_kind: 'live',
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado cerrado · abre en 2 h 15 min')).toBeInTheDocument();
    expect(screen.getByText('Cerrado')).toBeInTheDocument();
    expect(screen.getByText('Sesión: 09:00–16:00 ET')).toBeInTheDocument();
    expect(screen.getByText('Hora ET: 06:45')).toBeInTheDocument();
  });

  it('formats long weekend waits in days and hours', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-06T17:00:00-04:00',
        next_open: '2025-06-09T09:00:00-04:00',
        is_open: false,
        state: 'closed',
        feed_kind: 'live',
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado cerrado · abre en 2 d 16 h')).toBeInTheDocument();
  });

  it('shows less than a minute when the open is about to start', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T08:59:30-04:00',
        next_open: '2025-06-03T09:00:00-04:00',
        is_open: false,
        state: 'closed',
        feed_kind: 'live',
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado cerrado · abre en menos de 1 min')).toBeInTheDocument();
  });

  it('shows the replay state for a simulated feed', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        state: 'replay',
        feed_kind: 'simulated',
        is_open: true,
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Replay simulado')).toBeInTheDocument();
    expect(screen.getByText('Replay')).toBeInTheDocument();
    expect(screen.queryByText(/Mercado abierto/)).not.toBeInTheDocument();
    expect(screen.queryByText(/abre en/)).not.toBeInTheDocument();
    expect(screen.getByText('Sesión: 09:00–16:00 ET')).toBeInTheDocument();
    expect(screen.getByText('Hora ET: 10:30')).toBeInTheDocument();
  });

  it('shows the CSV state for a historical feed', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        state: 'csv',
        feed_kind: 'csv',
        is_open: false,
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('CSV histórico')).toBeInTheDocument();
    expect(screen.getByText('CSV')).toBeInTheDocument();
    expect(screen.queryByText(/abre en/)).not.toBeInTheDocument();
  });

  it('refreshes every 30 seconds', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    mocks.marketStatus.mockResolvedValue(makeMarketStatus());
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado abierto')).toBeInTheDocument();
    expect(mocks.marketStatus).toHaveBeenCalledTimes(1);

    vi.advanceTimersByTime(MARKET_REFRESH_MS);
    await waitFor(() => expect(mocks.marketStatus).toHaveBeenCalledTimes(2));

    vi.advanceTimersByTime(MARKET_REFRESH_MS);
    await waitFor(() => expect(mocks.marketStatus).toHaveBeenCalledTimes(3));
  });

  it('shows an error and retries', async () => {
    mocks.marketStatus
      .mockRejectedValueOnce(new Error('Sin conexión'))
      .mockResolvedValueOnce(makeMarketStatus());
    render(<MarketSessionCard />);

    expect(await screen.findByText('Sin conexión')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(await screen.findByText('Mercado abierto')).toBeInTheDocument();
    expect(mocks.marketStatus).toHaveBeenCalledTimes(2);
  });

  it('translates the server error in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.marketStatus.mockRejectedValueOnce(
      new Error('No se pudo conectar con el servidor. Revisa la URL y tu conexión.'),
    );
    render(
      <I18nProvider>
        <MarketSessionCard />
      </I18nProvider>,
    );

    expect(
      await screen.findByText('Could not connect to the server. Check the URL and your connection.'),
    ).toBeInTheDocument();
  });

  it('translates the card to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T06:45:00-04:00',
        next_open: '2025-06-03T09:00:00-04:00',
        is_open: false,
        state: 'closed',
        feed_kind: 'live',
      }),
    );
    render(
      <I18nProvider>
        <MarketSessionCard />
      </I18nProvider>,
    );

    expect(await screen.findByText('Market closed · opens in 2 h 15 min')).toBeInTheDocument();
    expect(screen.getByText('Session')).toBeInTheDocument();
    expect(screen.getByText('Closed')).toBeInTheDocument();
    expect(screen.getByText('Session: 09:00–16:00 ET')).toBeInTheDocument();
    expect(screen.getByText('ET time: 06:45')).toBeInTheDocument();
  });
});
