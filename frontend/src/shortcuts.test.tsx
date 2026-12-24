import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from './types';
import { makeSnapshot } from './test/fixtures';
import App from './App';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    toast: null,
    dismissToast: vi.fn(),
    error: null as string | null,
    refresh: vi.fn(),
  },
  mode: { mode: 'avanzado' as 'basico' | 'avanzado', setMode: vi.fn() },
}));

vi.mock('./store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('./mode', () => ({
  BASIC_PAGES: ['inicio', 'operaciones', 'historial'],
  useUIMode: () => mocks.mode,
}));

vi.mock('./components/Sidebar', () => ({
  default: ({ page }: { page: string }) => <span data-testid="page">{page}</span>,
}));

vi.mock('./components/TopBar', () => ({
  default: ({ onOpenHelp }: { onOpenHelp?: () => void }) => (
    <button type="button" onClick={onOpenHelp}>Abrir ayuda</button>
  ),
}));

vi.mock('./pages/Dashboard', () => ({ default: () => <div>dashboard-page</div> }));
vi.mock('./pages/InicioBasico', () => ({ default: () => <div>inicio-basico-page</div> }));
vi.mock('./pages/OperacionesBasico', () => ({ default: () => <div>operaciones-basico-page</div> }));
vi.mock('./pages/HistorialBasico', () => ({ default: () => <div>historial-basico-page</div> }));
vi.mock('./pages/ChartPage', () => ({ default: () => <div>chart-page</div> }));
vi.mock('./pages/ReplayPage', () => ({ default: () => <div>replay-page</div> }));
vi.mock('./pages/TradesPage', () => ({ default: () => <div>trades-page</div> }));
vi.mock('./pages/HistoryPage', () => ({ default: () => <div>history-page</div> }));
vi.mock('./pages/JournalPage', () => ({ default: () => <div>journal-page</div> }));
vi.mock('./pages/CalendarPage', () => ({ default: () => <div>calendar-page</div> }));
vi.mock('./pages/ReportPage', () => ({ default: () => <div>report-page</div> }));
vi.mock('./pages/StatsPage', () => ({ default: () => <div>stats-page</div> }));
vi.mock('./pages/ConfigPage', () => ({ default: () => <div>config-page</div> }));
vi.mock('./pages/ConsolePage', () => ({ default: () => <div>console-page</div> }));
vi.mock('./pages/HelpPage', () => ({ default: () => <div>help-page</div> }));

describe('App · atajos de teclado', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.toast = null;
    mocks.state.error = null;
    mocks.mode.mode = 'avanzado';
  });

  it('navigates between the twelve advanced pages with number keys, C and R', async () => {
    render(<App />);
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '2' });
    expect(await screen.findByText('chart-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '3' });
    expect(await screen.findByText('replay-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '6' });
    expect(await screen.findByText('journal-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'c' });
    expect(await screen.findByText('calendar-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'C' });
    expect(await screen.findByText('calendar-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'r' });
    expect(await screen.findByText('report-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'R' });
    expect(await screen.findByText('report-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '7' });
    expect(await screen.findByText('stats-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '9' });
    expect(await screen.findByText('console-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '0' });
    expect(await screen.findByText('help-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '1' });
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
  });

  it('uses the three basic pages in basic mode and ignores the rest', async () => {
    mocks.mode.mode = 'basico';
    render(<App />);

    fireEvent.keyDown(window, { key: '2' });
    expect(await screen.findByText('operaciones-basico-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '3' });
    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '5' });
    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '8' });
    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'c' });
    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'r' });
    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();
  });

  it('ignores shortcuts while typing in a field', async () => {
    render(
      <>
        <App />
        <input aria-label="Campo de prueba" />
      </>,
    );

    fireEvent.keyDown(screen.getByLabelText('Campo de prueba'), { key: '2' });
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
  });

  it('opens the shortcuts help with ? and closes it with Escape', async () => {
    render(<App />);
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: '?' });
    const dialog = screen.getByRole('dialog', { name: 'Atajos de teclado' });
    expect(dialog).toBeInTheDocument();
    expect(screen.getByText('Ir a una página')).toBeInTheDocument();
    expect(screen.getByText('Cerrar ventanas y esta ayuda')).toBeInTheDocument();

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Atajos de teclado' })).not.toBeInTheDocument();
  });

  it('opens the shortcuts help from the top bar button', async () => {
    render(<App />);
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Abrir ayuda' }));
    expect(screen.getByRole('dialog', { name: 'Atajos de teclado' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Entendido' }));
    expect(screen.queryByRole('dialog', { name: 'Atajos de teclado' })).not.toBeInTheDocument();
  });

  it('opens the command palette with Ctrl+K or Cmd+K and navigates with Enter', async () => {
    render(<App />);
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'k', ctrlKey: true });
    const input = screen.getByRole('combobox', { name: 'Buscar comandos' });
    expect(input).toHaveFocus();
    fireEvent.change(input, { target: { value: 'grafico' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    expect(await screen.findByText('chart-page')).toBeInTheDocument();
    expect(screen.queryByRole('dialog', { name: 'Paleta de comandos' })).not.toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'k', metaKey: true });
    expect(screen.getByRole('dialog', { name: 'Paleta de comandos' })).toBeInTheDocument();
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Paleta de comandos' })).not.toBeInTheDocument();
  });

  it('opens the command palette with Ctrl+K while typing in a field and returns focus', async () => {
    render(
      <>
        <App />
        <input aria-label="Campo de prueba" />
      </>,
    );
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    const field = screen.getByLabelText('Campo de prueba');
    field.focus();
    fireEvent.keyDown(field, { key: 'k', ctrlKey: true });
    expect(screen.getByRole('dialog', { name: 'Paleta de comandos' })).toBeInTheDocument();
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Paleta de comandos' })).not.toBeInTheDocument();
    expect(field).toHaveFocus();
  });
});
