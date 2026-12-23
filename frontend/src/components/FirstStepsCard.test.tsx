import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats } from '../test/fixtures';
import FirstStepsCard, { FIRST_STEPS_STORAGE_KEY } from './FirstStepsCard';

const mocks = vi.hoisted(() => ({
  navigateTo: vi.fn(),
}));

vi.mock('../navigation', () => ({
  navigateTo: mocks.navigateTo,
}));

function pendingSnapshot() {
  const base = makeSnapshot();
  return makeSnapshot({
    status: 'stopped',
    has_run: false,
    data: {
      ...base.data,
      kind: 'simulated',
      label: 'REPLAY SIMULADO',
      quality: 'simulated',
      connected: true,
      detail: 'Datos sintéticos de replay',
    },
    session: { ...base.session, date: null },
    stats: makeStats(),
    recent_trades: [],
  });
}

describe('FirstStepsCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.navigateTo.mockClear();
  });

  it('shows the three pending steps with hints and buttons', () => {
    render(<FirstStepsCard snap={pendingSnapshot()} />);

    expect(screen.getByText('Primeros pasos')).toBeInTheDocument();
    expect(screen.getByText('0 de 3')).toBeInTheDocument();
    expect(screen.getByText('Elige tus datos')).toBeInTheDocument();
    expect(screen.getByText('Pon el bot a andar')).toBeInTheDocument();
    expect(screen.getByText('Mira tus operaciones')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Elegir datos' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ir al bot' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ver historial' })).toBeInTheDocument();
  });

  it('takes the user to data config, bot controls and history', () => {
    const onGoToBot = vi.fn();
    render(<FirstStepsCard snap={pendingSnapshot()} onGoToBot={onGoToBot} />);

    fireEvent.click(screen.getByRole('button', { name: 'Elegir datos' }));
    expect(mocks.navigateTo).toHaveBeenCalledWith({
      page: 'configuracion',
      mode: 'avanzado',
      section: 'avanzado',
    });

    fireEvent.click(screen.getByRole('button', { name: 'Ir al bot' }));
    expect(onGoToBot).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole('button', { name: 'Ver historial' }));
    expect(mocks.navigateTo).toHaveBeenCalledWith({ page: 'historial' });
  });

  it('marks completed steps with a check and hides their buttons', () => {
    const base = makeSnapshot();
    render(
      <FirstStepsCard
        snap={makeSnapshot({
          status: 'stopped',
          has_run: false,
          data: { ...base.data, kind: 'csv' },
          session: { ...base.session, date: null },
          stats: makeStats(),
          recent_trades: [],
        })}
      />,
    );

    expect(screen.getByText('1 de 3')).toBeInTheDocument();
    expect(screen.getByText('Listo')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Elegir datos' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ir al bot' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ver historial' })).toBeInTheDocument();
  });

  it('treats a running bot as started even without has_run', () => {
    const base = makeSnapshot();
    render(
      <FirstStepsCard
        snap={makeSnapshot({
          status: 'running',
          has_run: false,
          data: { ...base.data, kind: 'simulated' },
          session: { ...base.session, date: null },
          stats: makeStats(),
          recent_trades: [],
        })}
      />,
    );

    expect(screen.getByText('1 de 3')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ir al bot' })).not.toBeInTheDocument();
  });

  it('shows the ready state when all three steps are done', () => {
    render(<FirstStepsCard snap={makeSnapshot()} />);

    expect(screen.getByText('¡Listo!')).toBeInTheDocument();
    expect(screen.queryByText('0 de 3')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Elegir datos' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ocultar' })).toBeInTheDocument();
  });

  it('hides the card and remembers it in localStorage', () => {
    const { unmount } = render(<FirstStepsCard snap={pendingSnapshot()} />);

    fireEvent.click(screen.getByRole('button', { name: 'Ocultar' }));
    expect(screen.queryByText('Primeros pasos')).not.toBeInTheDocument();
    expect(window.localStorage.getItem(FIRST_STEPS_STORAGE_KEY)).toBe('1');

    unmount();
    render(<FirstStepsCard snap={pendingSnapshot()} />);
    expect(screen.queryByText('Primeros pasos')).not.toBeInTheDocument();
  });
});
