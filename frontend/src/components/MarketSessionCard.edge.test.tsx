import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeMarketStatus } from '../test/fixtures';
import MarketSessionCard from './MarketSessionCard';

const mocks = vi.hoisted(() => ({ marketStatus: vi.fn() }));

vi.mock('../api', () => ({ api: { marketStatus: mocks.marketStatus } }));

describe('MarketSessionCard edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.marketStatus.mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('formats an ET timestamp without the T separator', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({ now_et: '2025-06-03 10:30:00-04:00', state: 'open', is_open: true }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Hora ET: 10:30')).toBeInTheDocument();
  });

  it('shows a dash for an invalid ET timestamp', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({ now_et: 'not-a-date', state: 'open', is_open: true }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Hora ET: —')).toBeInTheDocument();
  });

  it('shows minutes only when the next open is less than an hour away', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T08:30:00-04:00',
        next_open: '2025-06-03T09:00:00-04:00',
        state: 'closed',
        is_open: false,
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado cerrado · abre en 30 min')).toBeInTheDocument();
  });

  it('shows a plain closed state when the next open is invalid', async () => {
    mocks.marketStatus.mockResolvedValue(
      makeMarketStatus({
        now_et: '2025-06-03T10:30:00-04:00',
        next_open: 'not-a-date',
        state: 'closed',
        is_open: false,
      }),
    );
    render(<MarketSessionCard />);

    expect(await screen.findByText('Mercado cerrado')).toBeInTheDocument();
    expect(screen.getByText('Cerrado')).toBeInTheDocument();
  });

  it('shows the fallback error when the API fails without a message', async () => {
    mocks.marketStatus.mockRejectedValueOnce({});
    render(<MarketSessionCard />);

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo cargar la sesión.');
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeInTheDocument();
  });
});
