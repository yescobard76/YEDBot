import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makePosition, makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import InicioBasico from './InicioBasico';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
  },
  setMode: vi.fn(),
  bot: vi.fn().mockResolvedValue({ ok: true }),
}));

vi.mock('../api', () => ({
  api: { bot: mocks.bot },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('../mode', () => ({
  useUIMode: () => ({ mode: 'basico', setMode: mocks.setMode }),
}));

describe('InicioBasico', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    mocks.state.act.mockClear();
    mocks.setMode.mockClear();
    mocks.bot.mockClear();
  });

  it('starts, pauses, resumes and stops the bot', async () => {
    const { rerender } = render(<InicioBasico />);
    expect(screen.getByText('El bot está detenido')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Detener/ })).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: /Empezar/ }));
    await waitFor(() => expect(mocks.bot).toHaveBeenLastCalledWith('start'));

    mocks.state.snap = makeSnapshot({ status: 'running' });
    rerender(<InicioBasico />);
    expect(screen.getByText('El bot está vigilando el mercado')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Pausar/ }));
    await waitFor(() => expect(mocks.bot).toHaveBeenLastCalledWith('pause'));
    fireEvent.click(screen.getByRole('button', { name: /Detener/ }));
    await waitFor(() => expect(mocks.bot).toHaveBeenLastCalledWith('stop'));

    mocks.state.snap = makeSnapshot({ status: 'paused' });
    rerender(<InicioBasico />);
    expect(screen.getByText('El bot está en pausa')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Reanudar/ }));
    await waitFor(() => expect(mocks.bot).toHaveBeenLastCalledWith('resume'));
  });

  it('shows the open position in simple words', () => {
    mocks.state.snap = makeSnapshot({ position: makePosition() });
    render(<InicioBasico />);

    expect(screen.getByText('Posición abierta: 2 contratos de compra')).toBeInTheDocument();
    expect(screen.getByText(/está ganando \+\$160\.00/)).toBeInTheDocument();
    expect(screen.getByText('Lo que tiene abierto ahora')).toBeInTheDocument();
    expect(screen.getByText('+$160.00')).toBeInTheDocument();
  });

  it('shows account metrics, paper config result and recent trades', () => {
    mocks.state.snap = makeSnapshot({
      recent_trades: [makeTrade()],
      paper_current: {
        config_sha256: '9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f',
        trades: 1,
        stats: makeStats({ trades: 1, net_profit: 350.52 }),
      },
    });
    render(<InicioBasico />);

    expect(screen.getByText('Tu dinero (histórico)')).toBeInTheDocument();
    expect(screen.getByText('$25,150.00')).toBeInTheDocument();
    expect(screen.getByText('Resultado de hoy')).toBeInTheDocument();
    expect(screen.getByText('+$150.00')).toBeInTheDocument();
    expect(screen.getByText('Resultado de la config actual')).toBeInTheDocument();
    expect(screen.getByText('+$350.52')).toBeInTheDocument();
    expect(screen.getByText('Take Profit')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Ver detalle' }));
    expect(mocks.setMode).toHaveBeenCalledWith('avanzado');
  });

  it('shows empty states when there are no trades', () => {
    mocks.state.snap = makeSnapshot({ stats: makeStats() });
    render(<InicioBasico />);

    expect(screen.getByText('Sin datos')).toBeInTheDocument();
    expect(screen.getByText('Todavía no hay operaciones')).toBeInTheDocument();
    expect(screen.getByText('Aún sin curva')).toBeInTheDocument();
  });
});
