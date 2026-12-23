import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import HistorialBasico from './HistorialBasico';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
  setMode: vi.fn(),
}));

vi.mock('../api', () => ({
  api: { trades: mocks.trades },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

vi.mock('../mode', () => ({
  useUIMode: () => ({ mode: 'basico', setMode: mocks.setMode }),
}));

mocks.snap = makeSnapshot();

describe('HistorialBasico', () => {
  beforeEach(() => {
    mocks.trades.mockReset();
    mocks.setMode.mockClear();
    mocks.snap = makeSnapshot();
  });

  it('groups trades by month and shows the on-screen summary', async () => {
    mocks.trades.mockResolvedValue({
      items: [
        makeTrade({ id: 'nov', exit_ts: 1_700_000_000, pnl: 200 }),
        makeTrade({ id: 'dec', exit_ts: 1_701_500_000, pnl: -50, exit_reason: 'stop_loss' }),
      ],
      total: 2,
      limit: 50,
      offset: 0,
    });
    render(<HistorialBasico />);

    expect(await screen.findByText('Noviembre de 2023')).toBeInTheDocument();
    expect(screen.getByText('Diciembre de 2023')).toBeInTheDocument();
    expect(screen.getAllByText('+$200.00')).toHaveLength(2);
    expect(screen.getAllByText('-$50.00')).toHaveLength(2);
    expect(screen.getByText(/En pantalla:/)).toHaveTextContent('En pantalla: +$150.00 sobre 2 operaciones.');
    expect(screen.getByText('2 de 2')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 50, offset: 0 });
  });

  it('loads more trades', async () => {
    mocks.trades
      .mockResolvedValueOnce({
        items: [makeTrade({ id: 'a' }), makeTrade({ id: 'b' })],
        total: 4,
        limit: 50,
        offset: 0,
      })
      .mockResolvedValueOnce({
        items: [makeTrade({ id: 'c' }), makeTrade({ id: 'd' })],
        total: 4,
        limit: 50,
        offset: 2,
      });
    render(<HistorialBasico />);

    const more = await screen.findByRole('button', { name: 'Ver más operaciones' });
    fireEvent.click(more);

    await waitFor(() => expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 50, offset: 2 }));
    expect(await screen.findByText('4 de 4')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ver más operaciones' })).not.toBeInTheDocument();
  });

  it('shows an error state and retries', async () => {
    mocks.trades.mockRejectedValueOnce(new Error('Sin conexión'));
    mocks.trades.mockResolvedValueOnce({ items: [makeTrade()], total: 1, limit: 50, offset: 0 });
    render(<HistorialBasico />);

    expect(await screen.findByText('No se pudo cargar el historial')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(await screen.findByText('Noviembre de 2023')).toBeInTheDocument();
    expect(screen.getAllByText('+$200.00').length).toBeGreaterThan(0);
    expect(screen.queryByText('No se pudo cargar el historial')).not.toBeInTheDocument();
  });

  it('shows an empty state without trades and opens advanced mode', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 50, offset: 0 });
    render(<HistorialBasico />);

    expect(await screen.findByText('Todavía no hay operaciones')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Ver historial detallado' }));
    expect(mocks.setMode).toHaveBeenCalledWith('avanzado');
  });

  it('refreshes the list when a new trade closes', async () => {
    mocks.snap = makeSnapshot({ stats: makeStats({ trades: 1 }) });
    mocks.trades
      .mockResolvedValueOnce({ items: [makeTrade({ id: 'a' })], total: 1, limit: 50, offset: 0 })
      .mockResolvedValueOnce({
        items: [makeTrade({ id: 'b', pnl: 300 }), makeTrade({ id: 'a' })],
        total: 2,
        limit: 50,
        offset: 0,
      });
    const { rerender } = render(<HistorialBasico />);

    expect(await screen.findByText('1 de 1')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledTimes(1);

    mocks.snap = makeSnapshot({ stats: makeStats({ trades: 1 }), server_time: 1_700_300_000 });
    rerender(<HistorialBasico />);
    expect(mocks.trades).toHaveBeenCalledTimes(1);

    mocks.snap = makeSnapshot({ stats: makeStats({ trades: 2 }) });
    rerender(<HistorialBasico />);

    expect(await screen.findByText('2 de 2')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledTimes(2);
    expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 50, offset: 0 });
    expect(screen.getByText('+$300.00')).toBeInTheDocument();
  });

  it('shows skeleton rows while loading', async () => {
    let resolveTrades!: (value: unknown) => void;
    mocks.trades.mockReturnValue(new Promise((resolve) => {
      resolveTrades = resolve;
    }));
    render(<HistorialBasico />);

    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Cargando tus operaciones…')).toBeInTheDocument();

    resolveTrades({ items: [], total: 0, limit: 50, offset: 0 });
    expect(await screen.findByText('Todavía no hay operaciones')).toBeInTheDocument();
  });
});
