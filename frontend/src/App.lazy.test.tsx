import React from 'react';
import { act, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from './types';
import { makeSnapshot } from './test/fixtures';
import App from './App';

const mocks = vi.hoisted(() => {
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  return {
    state: {
      snap: null as Snapshot | null,
      toast: null,
      dismissToast: vi.fn(),
      error: null as string | null,
      refresh: vi.fn(),
      authRequired: false,
      login: vi.fn(),
    },
    mode: { mode: 'basico' as 'basico' | 'avanzado', setMode: vi.fn() },
    gate,
    release: () => release(),
  };
});

vi.mock('./store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('./mode', () => ({
  BASIC_PAGES: ['inicio', 'operaciones', 'historial'],
  useUIMode: () => mocks.mode,
}));

vi.mock('./components/Sidebar', () => ({ default: () => <div>sidebar</div> }));
vi.mock('./components/TopBar', () => ({ default: () => <div>topbar</div> }));

vi.mock('./pages/InicioBasico', () => ({ default: () => <div>inicio-basico-page</div> }));
vi.mock('./pages/OperacionesBasico', () => ({ default: () => <div>operaciones-basico-page</div> }));
vi.mock('./pages/HistorialBasico', () => ({ default: () => <div>historial-basico-page</div> }));

vi.mock('./pages/Dashboard', async () => {
  await mocks.gate;
  return { default: () => <div>dashboard-page</div> };
});

describe('App · carga diferida', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.toast = null;
    mocks.state.error = null;
    mocks.state.authRequired = false;
    mocks.mode.mode = 'basico';
  });

  it('renders basic pages eagerly without the loading fallback', () => {
    render(<App />);

    expect(screen.getByText('inicio-basico-page')).toBeInTheDocument();
    expect(screen.queryByText('Cargando página…')).not.toBeInTheDocument();
  });

  it('shows the page fallback while an advanced page chunk loads', async () => {
    mocks.mode.mode = 'avanzado';
    render(<App />);

    expect(screen.getByText('Cargando página…')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.queryByText('dashboard-page')).not.toBeInTheDocument();

    await act(async () => {
      mocks.release();
    });

    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    expect(screen.queryByText('Cargando página…')).not.toBeInTheDocument();
  });
});
