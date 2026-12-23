import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats } from '../test/fixtures';
import FirstStepsCard from './FirstStepsCard';

const mocks = vi.hoisted(() => ({ navigateTo: vi.fn() }));

vi.mock('../navigation', () => ({ navigateTo: mocks.navigateTo }));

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

describe('FirstStepsCard edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.navigateTo.mockClear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows the card when localStorage cannot be read', () => {
    vi.spyOn(window.localStorage, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    render(<FirstStepsCard snap={pendingSnapshot()} />);

    expect(screen.getByText('Primeros pasos')).toBeInTheDocument();
  });

  it('hides the card for this session when localStorage cannot be written', () => {
    vi.spyOn(window.localStorage, 'setItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    render(<FirstStepsCard snap={pendingSnapshot()} />);

    fireEvent.click(screen.getByRole('button', { name: 'Ocultar' }));

    expect(screen.queryByText('Primeros pasos')).not.toBeInTheDocument();
  });

  it('counts live data, a session date and trades as completed steps', () => {
    const base = makeSnapshot();
    render(
      <FirstStepsCard
        snap={makeSnapshot({
          status: 'stopped',
          has_run: false,
          data: { ...base.data, kind: 'live' },
          session: { ...base.session, date: '2025-01-27' },
          stats: makeStats({ trades: 1 }),
          recent_trades: [],
        })}
      />,
    );

    expect(screen.getByText('¡Listo!')).toBeInTheDocument();
  });

  it('navigates to Inicio when no onGoToBot handler is provided', () => {
    render(<FirstStepsCard snap={pendingSnapshot()} />);

    fireEvent.click(screen.getByRole('button', { name: 'Ir al bot' }));

    expect(mocks.navigateTo).toHaveBeenCalledWith({ page: 'inicio' });
  });
});
