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
    expect(screen.queryByRole('button', { name: 'Reporte' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ayuda' })).not.toBeInTheDocument();
  });

  it('shows all pages in advanced mode and navigates', () => {
    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    const onNavigate = renderSidebar('inicio');

    expect(screen.getAllByRole('button')).toHaveLength(16);
    expect(screen.getByRole('button', { name: 'Gráfico' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Repetición' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Diario' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Calendario' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Reporte' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Datos' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ayuda' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Inicio' })).toHaveAttribute('aria-current', 'page');

    fireEvent.click(screen.getByRole('button', { name: 'Gráfico' }));
    expect(onNavigate).toHaveBeenCalledWith('grafico');

    fireEvent.click(screen.getByRole('button', { name: 'Ayuda' }));
    expect(onNavigate).toHaveBeenCalledWith('ayuda');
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
    expect(screen.getByRole('button', { name: 'Repetición' })).toHaveAttribute('aria-keyshortcuts', '3');
    expect(screen.getByRole('button', { name: 'Diario' })).toHaveAttribute('aria-keyshortcuts', '6');
    expect(screen.getByRole('button', { name: 'Calendario' })).toHaveAttribute('aria-keyshortcuts', 'c');
    expect(screen.getByRole('button', { name: 'Reporte' })).toHaveAttribute('aria-keyshortcuts', 'r');
    expect(screen.getByRole('button', { name: 'Datos' })).toHaveAttribute('aria-keyshortcuts', 'd');
    expect(screen.getByRole('button', { name: 'Consola' })).toHaveAttribute('aria-keyshortcuts', '9');
    expect(screen.getByRole('button', { name: 'Ayuda' })).toHaveAttribute('aria-keyshortcuts', '0');
  });

  it('uses the basic page shortcuts in basic mode', () => {
    renderSidebar('inicio');

    expect(screen.getByRole('button', { name: 'Inicio' })).toHaveAttribute('aria-keyshortcuts', '1');
    expect(screen.getByRole('button', { name: 'Operaciones' })).toHaveAttribute('aria-keyshortcuts', '2');
    expect(screen.getByRole('button', { name: 'Historial' })).toHaveAttribute('aria-keyshortcuts', '3');
  });

  it('keeps shortcuts in the title and aria without a visible badge', () => {
    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    renderSidebar('inicio');

    expect(document.querySelector('.nav-kbd')).toBeNull();
    expect(document.querySelector('.nav kbd')).toBeNull();
    const grafico = screen.getByRole('button', { name: 'Gráfico' });
    expect(grafico).toHaveAttribute('title', 'Gráfico (2)');
    expect(grafico).toHaveAttribute('aria-keyshortcuts', '2');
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

  it('shows the drawer controls and closes from the close button', () => {
    const onClose = vi.fn();
    render(
      <UIModeProvider>
        <Sidebar page="inicio" onNavigate={vi.fn()} drawerOpen onCloseDrawer={onClose} />
      </UIModeProvider>,
    );

    expect(document.querySelector('.sidebar')).toHaveClass('open');
    const close = screen.getByRole('button', { name: 'Cerrar menú' });
    expect(close).toHaveFocus();
    fireEvent.click(close);
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('closes the drawer when navigating, clicking the backdrop or pressing Escape', () => {
    const onNavigate = vi.fn();
    const onClose = vi.fn();
    render(
      <UIModeProvider>
        <Sidebar page="inicio" onNavigate={onNavigate} drawerOpen onCloseDrawer={onClose} />
      </UIModeProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Inicio' }));
    expect(onNavigate).toHaveBeenCalledWith('inicio');
    expect(onClose).toHaveBeenCalledTimes(1);

    const backdrop = document.querySelector('.sidebar-backdrop');
    expect(backdrop).not.toBeNull();
    fireEvent.click(backdrop as Element);
    expect(onClose).toHaveBeenCalledTimes(2);

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(3);
  });

  it('offers the theme picker inside the open drawer', () => {
    render(
      <UIModeProvider>
        <Sidebar page="inicio" onNavigate={vi.fn()} drawerOpen onCloseDrawer={vi.fn()} />
      </UIModeProvider>,
    );

    const group = screen.getByRole('radiogroup', { name: 'Tema del panel' });
    expect(group).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Papel' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Noche' })).toBeInTheDocument();
  });

  it('offers the theme menu trigger in the desktop sidebar', () => {
    render(
      <UIModeProvider>
        <Sidebar page="inicio" onNavigate={vi.fn()} />
      </UIModeProvider>,
    );

    expect(screen.getByRole('button', { name: 'Tema del panel: Papel' })).toBeInTheDocument();
  });
});
