import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makeAnalytics, makeMarketStatus, makePosition, makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import InicioBasico from './InicioBasico';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
  },
  setMode: vi.fn(),
  bot: vi.fn().mockResolvedValue({ ok: true }),
  marketStatus: vi.fn(),
  analytics: vi.fn(),
  labIdeas: vi.fn(),
  labSlices: vi.fn(),
}));

vi.mock('../api', () => ({
  api: {
    bot: mocks.bot,
    marketStatus: mocks.marketStatus,
    analytics: mocks.analytics,
    labIdeas: mocks.labIdeas,
    labSlices: mocks.labSlices,
  },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('../mode', () => ({
  useUIMode: () => ({ mode: 'basico', setMode: mocks.setMode }),
}));

describe('InicioBasico', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    mocks.state.act.mockClear();
    mocks.setMode.mockClear();
    mocks.bot.mockClear();
    mocks.marketStatus.mockReset();
    mocks.marketStatus.mockResolvedValue(makeMarketStatus());
    mocks.analytics.mockReset();
    mocks.analytics.mockResolvedValue(makeAnalytics());
    mocks.labIdeas.mockReset();
    mocks.labIdeas.mockResolvedValue({
      items: [],
      learned: [],
      last_run: null,
      last_attempt: null,
      llm: {
        configured: false,
        source: 'default',
        base_url: '',
        model: 'openai-fast',
        api_key_set: false,
        cost: '$0',
        note: '',
      },
    });
    mocks.labSlices.mockReset();
    mocks.labSlices.mockResolvedValue({
      trades: 0,
      min_n: 20,
      note: '',
      bars_used: false,
      slices: {},
    });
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
    expect(screen.getByText('Resultado de la configuración actual')).toBeInTheDocument();
    expect(screen.getByText('+$350.52')).toBeInTheDocument();
    expect(screen.getByText('Take profit')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Ver detalle' }));
    expect(mocks.setMode).toHaveBeenCalledWith('avanzado');
  });

  it('shows empty states when there are no trades', () => {
    mocks.state.snap = makeSnapshot({ stats: makeStats() });
    render(<InicioBasico />);

    expect(screen.getByText('Sin datos')).toBeInTheDocument();
    expect(screen.getByText('Todavía no hay operaciones')).toBeInTheDocument();
    expect(screen.getByText('Sin curva todavía')).toBeInTheDocument();
  });

  it('shows the opening range and target from the snapshot settings', () => {
    render(<InicioBasico />);

    expect(
      screen.getByText('Guarda el máximo y el mínimo de 09:00 a 10:00 de Nueva York. Ese es su rango de referencia.'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Coloca stop y objetivo (3 veces el riesgo) y cierra la posición al final de la sesión.'),
    ).toBeInTheDocument();
  });

  it('uses the configured opening range and take profit', () => {
    const base = makeSnapshot();
    mocks.state.snap = makeSnapshot({
      settings: {
        ...base.settings,
        strategy: { ...base.settings.strategy, tp_rr: 2.5 },
        orb: { start: '08:30', end: '09:30', timezone: 'America/New_York' },
      },
    });
    render(<InicioBasico />);

    expect(
      screen.getByText('Guarda el máximo y el mínimo de 08:30 a 09:30 de Nueva York. Ese es su rango de referencia.'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Coloca stop y objetivo (2.5 veces el riesgo) y cierra la posición al final de la sesión.'),
    ).toBeInTheDocument();
  });

  it('uses singular when the target is one time the risk', () => {
    const base = makeSnapshot();
    mocks.state.snap = makeSnapshot({
      settings: {
        ...base.settings,
        strategy: { ...base.settings.strategy, tp_rr: 1 },
      },
    });
    render(<InicioBasico />);

    expect(
      screen.getByText('Coloca stop y objetivo (1 vez el riesgo) y cierra la posición al final de la sesión.'),
    ).toBeInTheDocument();
  });

  it('shows the first steps card with real pending state', () => {
    const base = makeSnapshot();
    mocks.state.snap = makeSnapshot({
      status: 'stopped',
      has_run: false,
      data: { ...base.data, kind: 'simulated', label: 'REPLAY SIMULADO', quality: 'simulated' },
      session: { ...base.session, date: null },
      stats: makeStats(),
      recent_trades: [],
    });
    render(<InicioBasico />);

    expect(screen.getByText('Primeros pasos')).toBeInTheDocument();
    expect(screen.getByText('0 de 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Elegir datos' })).toBeInTheDocument();
  });

  it('focuses the start button from the first steps card', () => {
    const base = makeSnapshot();
    mocks.state.snap = makeSnapshot({
      status: 'stopped',
      has_run: false,
      data: { ...base.data, kind: 'simulated' },
      session: { ...base.session, date: null },
      stats: makeStats(),
      recent_trades: [],
    });
    render(<InicioBasico />);

    const start = screen.getByRole('button', { name: /Empezar/ });
    fireEvent.click(screen.getByRole('button', { name: 'Ir al bot' }));
    expect(start).toHaveFocus();
  });

  it('shows the lab card near the top of the basic content', async () => {
    render(<InicioBasico />);

    expect(await screen.findByRole('heading', { name: 'Laboratorio' })).toBeInTheDocument();
    expect(screen.getByText('Tajadas con datos')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Probar ahora' })).toBeInTheDocument();
    const status = screen.getByRole('heading', { name: 'El bot está detenido' });
    const lab = screen.getByRole('heading', { name: 'Laboratorio' });
    const explain = screen.getByRole('heading', { name: '¿Qué hace este bot?' });
    expect(status.compareDocumentPosition(lab) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(lab.compareDocumentPosition(explain) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('opens the help page from the basic footer', () => {
    render(<InicioBasico />);
    const listener = vi.fn();
    window.addEventListener('yed:navigate', listener);

    fireEvent.click(screen.getByRole('button', { name: /Abre la Ayuda/ }));

    expect(listener).toHaveBeenCalledTimes(1);
    expect((listener.mock.calls[0][0] as CustomEvent).detail).toEqual({ page: 'ayuda' });
    window.removeEventListener('yed:navigate', listener);
  });
});
