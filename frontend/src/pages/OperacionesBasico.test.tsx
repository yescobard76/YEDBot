import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makePosition, makeRisk, makeSnapshot, makeTrade } from '../test/fixtures';
import OperacionesBasico from './OperacionesBasico';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>) => fn().then(() => true)),
  },
  setMode: vi.fn(),
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('../mode', () => ({
  useUIMode: () => ({ mode: 'basico', setMode: mocks.setMode }),
}));

describe('OperacionesBasico', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.setMode.mockClear();
  });

  it('shows the empty position state and daily limits', () => {
    mocks.state.snap = makeSnapshot({
      risk: makeRisk({ trades_today: 1, max_trades_per_day: 3, daily_pnl: 150 }),
    });
    render(<OperacionesBasico />);

    expect(screen.getByText('Ahora mismo no hay ninguna operación abierta')).toBeInTheDocument();
    expect(screen.getByText('Sin exposición')).toBeInTheDocument();
    expect(screen.getByText('1 de 3')).toBeInTheDocument();
    expect(screen.getByText('Quedan 2 como máximo')).toBeInTheDocument();
    expect(screen.getByText('+$150.00')).toBeInTheDocument();
    expect(screen.getByText('$750')).toBeInTheDocument();
    expect(screen.getByText('Todavía no hay operaciones cerradas')).toBeInTheDocument();
  });

  it('shows the open position and recent trades', () => {
    mocks.state.snap = makeSnapshot({
      position: makePosition(),
      recent_trades: [makeTrade(), makeTrade({ id: 'trade-2', pnl: -50, exit_reason: 'stop_loss', direction: 'short' })],
    });
    render(<OperacionesBasico />);

    expect(screen.getByText('2 contratos de compra')).toBeInTheDocument();
    expect(screen.getByText(/Entró en 20,000\.00 y ahora vale 20,080\.00/)).toBeInTheDocument();
    expect(screen.getByText('Los números de esta operación')).toBeInTheDocument();
    expect(screen.getByText('+$160.00')).toBeInTheDocument();
    expect(screen.getByText('+$200.00')).toBeInTheDocument();
    expect(screen.getByText('-$50.00')).toBeInTheDocument();
    expect(screen.getByText('Stop loss')).toBeInTheDocument();
  });

  it('shows the broker card with the simulated broker controls', () => {
    render(<OperacionesBasico />);

    expect(screen.getByText('Broker')).toBeInTheDocument();
    expect(screen.getByText('Sin conexión')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Conectar broker simulado/ })).toBeInTheDocument();
  });

  it('shows the position calculator with the config defaults', () => {
    render(<OperacionesBasico />);

    expect(screen.getByRole('region', { name: 'Calculadora de posición' })).toBeInTheDocument();
    expect(screen.getByLabelText('Capital ($)')).toHaveValue(25_000);
    expect(screen.getByText('Contratos sugeridos')).toBeInTheDocument();
  });

  it('opens the advanced controls', () => {
    render(<OperacionesBasico />);

    fireEvent.click(screen.getByRole('button', { name: 'Ver controles completos' }));
    expect(mocks.setMode).toHaveBeenCalledWith('avanzado');

    fireEvent.click(screen.getByRole('button', { name: /Abrir controles/ }));
    expect(mocks.setMode).toHaveBeenCalledTimes(2);
  });
});
