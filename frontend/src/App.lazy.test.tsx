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

vi.mock('./pages/InicioBasico', async () => {
  await mocks.gate;
  return { default: () => <div>inicio-basico-page</div> };
});

describe('App · carga diferida', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.toast = null;
    mocks.state.error = null;
    mocks.state.authRequired = false;
    mocks.mode.mode = 'basico';
  });

  it('shows the page fallback while the page chunk loads', async () => {
    render(<App />);

    expect(screen.getByText('Cargando página…')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.queryByText('inicio-basico-page')).not.toBeInTheDocument();

    await act(async () => {
      mocks.release();
    });

    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();
    expect(screen.queryByText('Cargando página…')).not.toBeInTheDocument();
  });
});
