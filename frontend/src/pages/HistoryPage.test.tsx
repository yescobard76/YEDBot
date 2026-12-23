import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeTrade } from '../test/fixtures';
import HistoryPage from './HistoryPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: { trades: mocks.trades },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

mocks.snap = makeSnapshot();

describe('HistoryPage', () => {
  beforeEach(() => {
    mocks.trades.mockReset();
    mocks.trades.mockResolvedValue({
      items: [makeTrade()],
      total: 1,
      limit: 25,
      offset: 0,
    });
  });

  it('loads trades with the default filters', async () => {
    render(<HistoryPage />);

    expect(await screen.findByText('+$200.00')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 25, offset: 0 });
    expect(screen.getByText('1 operaciones')).toBeInTheDocument();
    expect(screen.getByText('Mostrando 1–1 de 1')).toBeInTheDocument();
    expect(screen.getByRole('cell', { name: 'ORB' })).toBeInTheDocument();
    expect(screen.getByText('Take Profit')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Limpiar filtros' })).not.toBeInTheDocument();
  });

  it('applies filters, resets the page and clears them', async () => {
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'long' } });

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        direction: 'long',
        limit: 25,
        offset: 0,
      }),
    );
    expect(screen.getByRole('link', { name: /Exportar CSV/ })).toHaveAttribute(
      'href',
      '/api/trades/export.csv?period=all&direction=long',
    );

    fireEvent.click(screen.getByRole('button', { name: 'Limpiar filtros' }));

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 0 }),
    );
    expect(screen.queryByRole('button', { name: 'Limpiar filtros' })).not.toBeInTheDocument();
  });

  it('paginates through results', async () => {
    mocks.trades.mockResolvedValue({
      items: [makeTrade(), makeTrade({ id: 'trade-2', pnl: -50, exit_reason: 'stop_loss' })],
      total: 60,
      limit: 25,
      offset: 0,
    });
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    expect(screen.getByText('Página 1 / 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Anterior/ })).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: /Siguiente/ }));

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 25 }),
    );
    expect(screen.getByText('Página 2 / 3')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'short' } });
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        direction: 'short',
        limit: 25,
        offset: 0,
      }),
    );
    expect(screen.getByText('Página 1 / 3')).toBeInTheDocument();
  });

  it('filters by period and resets to all history', async () => {
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    fireEvent.change(screen.getByLabelText('Periodo'), { target: { value: '30d' } });
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: '30d', limit: 25, offset: 0 }),
    );
    expect(screen.getByRole('button', { name: 'Limpiar filtros' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Limpiar filtros' }));
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 0 }),
    );
  });

  it('opens the trade detail modal', async () => {
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');

    fireEvent.click(pnl.closest('tr')!);

    expect(screen.getByText('Detalle de la operación')).toBeInTheDocument();
    expect(screen.getByText('Ruptura del ORH con SMT')).toBeInTheDocument();
    expect(screen.getByText(/Take Profit \(take_profit\)/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    expect(screen.queryByText('Detalle de la operación')).not.toBeInTheDocument();
  });

  it('shows an empty state when there are no trades', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 25, offset: 0 });
    render(<HistoryPage />);

    expect(await screen.findByText('Sin operaciones en el periodo')).toBeInTheDocument();
    expect(screen.getByText('Mostrando 0–0 de 0')).toBeInTheDocument();
  });
});
