import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { UIModeProvider } from '../mode';
import { makeSnapshot } from '../test/fixtures';
import Sidebar from './Sidebar';

const mocks = vi.hoisted(() => ({
  state: { snap: null as ReturnType<typeof makeSnapshot> | null, wsState: 'open' as 'open' | 'closed' | 'connecting' },
  health: vi.fn(),
}));

vi.mock('../api', () => ({
  api: { health: mocks.health },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

function renderSidebar(page: Parameters<typeof Sidebar>[0]['page'] = 'inicio', onNavigate = vi.fn()) {
  render(
    <UIModeProvider>
      <Sidebar page={page} onNavigate={onNavigate} />
    </UIModeProvider>,
  );
  return onNavigate;
}

describe('Sidebar', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state.snap = makeSnapshot();
    mocks.state.wsState = 'open';
    mocks.health.mockReset();
    mocks.health.mockReturnValue(new Promise(() => {}));
  });

  it('shows only basic pages in basic mode', () => {
    renderSidebar();

    expect(screen.getByRole('button', { name: 'Inicio' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Operaciones' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Historial' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Gráfico' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Configuración' })).not.toBeInTheDocument();
  });

  it('shows all pages in advanced mode and navigates', () => {
    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    const onNavigate = renderSidebar('inicio');

    expect(screen.getAllByRole('button')).toHaveLength(9);
    expect(screen.getByRole('button', { name: 'Gráfico' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Inicio' })).toHaveAttribute('aria-current', 'page');

    fireEvent.click(screen.getByRole('button', { name: 'Gráfico' }));
    expect(onNavigate).toHaveBeenCalledWith('grafico');
  });

  it('shows engine and websocket status', () => {
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    mocks.state.wsState = 'closed';
    renderSidebar();

    expect(screen.getByTitle('Motor detenido')).toBeInTheDocument();
    expect(screen.getByTitle('WebSocket: closed')).toBeInTheDocument();
  });

  it('exposes page shortcuts on the navigation items', () => {
    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    renderSidebar('inicio');

    expect(screen.getByRole('button', { name: 'Gráfico' })).toHaveAttribute('aria-keyshortcuts', '2');
    expect(screen.getByRole('button', { name: 'Consola' })).toHaveAttribute('aria-keyshortcuts', '7');
  });

  it('uses the basic page shortcuts in basic mode', () => {
    renderSidebar('inicio');

    expect(screen.getByRole('button', { name: 'Inicio' })).toHaveAttribute('aria-keyshortcuts', '1');
    expect(screen.getByRole('button', { name: 'Operaciones' })).toHaveAttribute('aria-keyshortcuts', '2');
    expect(screen.getByRole('button', { name: 'Historial' })).toHaveAttribute('aria-keyshortcuts', '3');
  });

  it('shows the version reported by the server', async () => {
    mocks.health.mockResolvedValue({ version: '1.0.0' });
    renderSidebar();

    expect(await screen.findByText('v1.0.0')).toBeInTheDocument();
    expect(screen.queryByText('v1.1')).not.toBeInTheDocument();
    expect(mocks.health).toHaveBeenCalledTimes(1);
  });

  it('does not invent a version when the server does not answer', async () => {
    mocks.health.mockRejectedValue(new Error('Sin conexión'));
    renderSidebar();

    expect(await screen.findByText('v—')).toBeInTheDocument();
    expect(screen.queryByText('v1.1')).not.toBeInTheDocument();
  });
});
