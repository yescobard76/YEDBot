import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makeOrder, makePosition, makeRisk, makeSnapshot, makeTrade } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import TradesPage from './TradesPage';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
  },
  api: {
    trades: vi.fn(),
    bot: vi.fn().mockResolvedValue({ ok: true }),
    closePosition: vi.fn().mockResolvedValue({ ok: true }),
    cancelOrders: vi.fn().mockResolvedValue({ ok: true }),
    emergency: vi.fn().mockResolvedValue({ ok: true }),
    clearEmergency: vi.fn().mockResolvedValue({ ok: true }),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

describe('TradesPage', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    mocks.state.act.mockClear();
    Object.values(mocks.api).forEach((fn) => fn.mockClear());
    mocks.api.trades.mockResolvedValue({ items: [makeTrade()], total: 1, limit: 100, offset: 0 });
  });

  it('starts, resumes or pauses the bot depending on its status', () => {
    const { rerender } = render(<TradesPage />);
    fireEvent.click(screen.getByRole('button', { name: /Iniciar bot/ }));
    expect(mocks.api.bot).toHaveBeenLastCalledWith('start');

    mocks.state.snap = makeSnapshot({ status: 'paused' });
    rerender(<TradesPage />);
    fireEvent.click(screen.getByRole('button', { name: /Reanudar bot/ }));
    expect(mocks.api.bot).toHaveBeenLastCalledWith('resume');

    mocks.state.snap = makeSnapshot({ status: 'running' });
    rerender(<TradesPage />);
    fireEvent.click(screen.getByRole('button', { name: /Pausar bot/ }));
    expect(mocks.api.bot).toHaveBeenLastCalledWith('pause');
  });

  it('translates the blocked reason and emergency reason in English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.state.snap = makeSnapshot({
      status: 'paused',
      risk: makeRisk({
        blocked_reason: 'Máximo de operaciones diarias alcanzado (3)',
        emergency: true,
        emergency_reason:
          'Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00',
      }),
    });
    render(
      <I18nProvider>
        <TradesPage />
      </I18nProvider>,
    );

    expect(screen.getByText('Maximum daily trades reached (3)')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Emergency active: Prop firm max loss reached: balance 24000.00 <= threshold 24500.00',
      ),
    ).toBeInTheDocument();
  });

  it('shows positions, orders and closed trades in tabs', async () => {
    mocks.state.snap = makeSnapshot({
      position: makePosition(),
      orders: [makeOrder()],
    });
    render(<TradesPage />);

    expect(screen.getByText('2 contratos largo')).toBeInTheDocument();
    expect(screen.getByText('Abierta')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Órdenes pendientes/ }));
    expect(screen.getByText('Señal ORB')).toBeInTheDocument();
    expect(screen.getByText('Pendiente')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Operaciones cerradas/ }));
    expect(await screen.findByText('+$200.00')).toBeInTheDocument();
    expect(screen.getByText('Take profit')).toBeInTheDocument();
  });

  it('shows empty states without position or orders', async () => {
    render(<TradesPage />);

    expect(screen.getByText('Sin posiciones abiertas')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Órdenes pendientes/ }));
    expect(screen.getByText('Sin órdenes')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Operaciones cerradas/ }));
    expect(await screen.findByText('+$200.00')).toBeInTheDocument();
  });

  it('confirms closing the position and cancelling orders', async () => {
    mocks.state.snap = makeSnapshot({ position: makePosition() });
    render(<TradesPage />);

    fireEvent.click(screen.getByRole('button', { name: 'Cerrar posición' }));
    expect(screen.getByText(/Se enviará una orden de mercado/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar' }));
    await waitFor(() => expect(mocks.api.closePosition).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole('button', { name: 'Cancelar órdenes' }));
    expect(screen.getByText(/Se cancelarán la orden de entrada pendiente/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar' }));
    await waitFor(() => expect(mocks.api.cancelOrders).toHaveBeenCalledTimes(1));
  });

  it('activates and clears the emergency stop', async () => {
    const { rerender } = render(<TradesPage />);

    fireEvent.click(screen.getByRole('button', { name: /Parada de emergencia/ }));
    fireEvent.change(screen.getByPlaceholderText('Describe el motivo'), {
      target: { value: 'Fallo de red' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Activar emergencia' }));
    await waitFor(() => expect(mocks.api.emergency).toHaveBeenCalledWith('Fallo de red', true));

    mocks.state.snap = makeSnapshot({
      risk: makeRisk({ emergency: true, emergency_reason: 'Fallo de red' }),
    });
    rerender(<TradesPage />);
    expect(screen.getByText(/Emergencia activa: Fallo de red/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Desactivar parada de emergencia' }));
    await waitFor(() => expect(mocks.api.clearEmergency).toHaveBeenCalledTimes(1));
  });
});
