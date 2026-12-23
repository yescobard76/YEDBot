import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { UIModeProvider } from '../mode';
import { makeSnapshot } from '../test/fixtures';
import Sidebar from './Sidebar';

const mocks = vi.hoisted(() => ({
  state: { snap: null as ReturnType<typeof makeSnapshot> | null, wsState: 'open' as 'open' | 'closed' | 'connecting' },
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
});
