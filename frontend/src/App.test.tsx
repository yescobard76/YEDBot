import React from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from './types';
import { makeRisk, makeSnapshot } from './test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from './i18n';
import type { UiMessage } from './uiMessage';
import App from './App';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    toast: null as { id: number; kind: 'success' | 'error' | 'info'; message: UiMessage } | null,
    dismissToast: vi.fn(),
    error: null as UiMessage | null,
    refresh: vi.fn(),
    authRequired: false,
    login: vi.fn(),
  },
  mode: { mode: 'basico' as 'basico' | 'avanzado', setMode: vi.fn() },
}));

vi.mock('./store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('./mode', () => ({
  BASIC_PAGES: ['inicio', 'operaciones', 'historial'],
  useUIMode: () => mocks.mode,
}));

vi.mock('./components/Sidebar', () => ({
  default: ({ page, onNavigate }: { page: string; onNavigate: (p: string) => void }) => (
    <div>
      <span data-testid="page">{page}</span>
      <button onClick={() => onNavigate('grafico')}>go-grafico</button>
      <button onClick={() => onNavigate('ayuda')}>go-ayuda</button>
    </div>
  ),
}));

vi.mock('./components/TopBar', () => ({ default: () => <div>topbar</div> }));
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
vi.mock('./pages/DatosPage', () => ({ default: () => <div>datos-page</div> }));
vi.mock('./pages/StatsPage', () => ({ default: () => <div>stats-page</div> }));
vi.mock('./pages/ConfigPage', () => ({ default: () => <div>config-page</div> }));
vi.mock('./pages/ConsolePage', () => ({ default: () => <div>console-page</div> }));
vi.mock('./pages/HelpPage', () => ({ default: () => <div>help-page</div> }));

describe('App', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.toast = null;
    mocks.state.error = null;
    mocks.state.dismissToast.mockClear();
    mocks.state.refresh.mockClear();
    mocks.state.authRequired = false;
    mocks.mode.mode = 'basico';
    mocks.mode.setMode.mockClear();
  });

  it('shows the login screen when auth is required', () => {
    mocks.state.snap = null;
    mocks.state.authRequired = true;
    render(<App />);

    expect(screen.getByText('Entra para ver el panel.')).toBeInTheDocument();
    expect(screen.queryByText('Conectando con el motor…')).not.toBeInTheDocument();
  });

  it('shows the loading screen while waiting for the engine', () => {
    mocks.state.snap = null;
    render(<App />);

    expect(screen.getByText('Conectando con el motor…')).toBeInTheDocument();
  });

  it('shows the connection error and retries', () => {
    mocks.state.snap = null;
    mocks.state.error = { server: 'Fallo de red' };
    render(<App />);

    expect(screen.getByText('No se pudo conectar con el motor')).toBeInTheDocument();
    expect(screen.getByText('Fallo de red')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Reintentar/ }));
    expect(mocks.state.refresh).toHaveBeenCalledTimes(1);
  });

  it('navigates when a page requests it', async () => {
    render(<App />);
    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();

    act(() => {
      window.dispatchEvent(
        new CustomEvent('yed:navigate', { detail: { page: 'historial', mode: 'avanzado' } }),
      );
    });

    expect(await screen.findByText('historial-basico-page')).toBeInTheDocument();
    expect(mocks.mode.setMode).toHaveBeenCalledWith('avanzado');
  });

  it('renders the basic home page and dismisses toasts', async () => {
    mocks.state.toast = { id: 1, kind: 'success', message: { key: 'Configuración guardada' } };
    render(<App />);

    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();
    expect(screen.getByText('Configuración guardada')).toBeInTheDocument();
    expect(screen.queryByText(/MODO LIVE/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByText('Configuración guardada'));
    expect(mocks.state.dismissToast).toHaveBeenCalled();
  });

  it('renders advanced pages, live and emergency banners', async () => {
    mocks.mode.mode = 'avanzado';
    mocks.state.snap = makeSnapshot({
      mode: 'live',
      risk: makeRisk({ emergency: true, emergency_reason: 'Pérdida diaria' }),
    });
    render(<App />);

    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    expect(screen.getByText(/MODO LIVE/)).toBeInTheDocument();
    expect(screen.getByText(/PARADA DE EMERGENCIA ACTIVA/)).toBeInTheDocument();
    expect(screen.getByText(/Pérdida diaria/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'go-grafico' }));
    expect(await screen.findByText('chart-page')).toBeInTheDocument();
  });

  it('translates the emergency reason, connection error and toast in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.mode.mode = 'avanzado';
    mocks.state.snap = makeSnapshot({
      risk: makeRisk({
        emergency: true,
        emergency_reason:
          'Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00',
      }),
    });
    mocks.state.error = { server: 'Error procesando vela: boom' };
    mocks.state.toast = { id: 1, kind: 'success', message: { server: 'Motor iniciado' } };
    render(
      <I18nProvider>
        <App />
      </I18nProvider>,
    );

    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    expect(screen.getByText(/EMERGENCY STOP ACTIVE/)).toBeInTheDocument();
    expect(screen.getByText(/Prop firm max loss reached/)).toBeInTheDocument();
    expect(screen.getByText('Error processing candle: boom')).toBeInTheDocument();
    expect(screen.getByText('Engine started')).toBeInTheDocument();
  });

  it('shows a warning banner when the config was reset to defaults', async () => {
    mocks.state.snap = makeSnapshot({
      config_broken: { error: 'provider inválido', backup: 'data/config.json.broken' },
    });
    render(<App />);

    expect(await screen.findByText(/CONFIGURACIÓN INVÁLIDA/)).toBeInTheDocument();
    expect(screen.getByText(/data\/config\.json\.broken/)).toBeInTheDocument();
  });

  it('opens the help page from the sidebar and from basic mode', async () => {
    mocks.mode.mode = 'avanzado';
    const { rerender } = render(<App />);

    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'go-ayuda' }));
    expect(await screen.findByText('help-page')).toBeInTheDocument();

    mocks.mode.mode = 'basico';
    rerender(<App />);
    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();

    act(() => {
      window.dispatchEvent(new CustomEvent('yed:navigate', { detail: { page: 'ayuda' } }));
    });
    expect(await screen.findByText('help-page')).toBeInTheDocument();
    expect(mocks.mode.setMode).not.toHaveBeenCalled();
  });

  it('returns to the basic home page when switching to basic mode', async () => {
    mocks.mode.mode = 'avanzado';
    const { rerender } = render(<App />);

    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'go-grafico' }));
    expect(await screen.findByText('chart-page')).toBeInTheDocument();

    mocks.mode.mode = 'basico';
    rerender(<App />);
    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();
  });

  it('shows an offline banner when a snapshot exists but refresh fails', async () => {
    mocks.state.error = { server: 'Error de red' };
    render(<App />);

    expect(await screen.findByText('inicio-basico-page')).toBeInTheDocument();
    expect(screen.getByText(/Sin conexión con el motor/)).toBeInTheDocument();
    expect(screen.getByText(/Error de red/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
    expect(mocks.state.refresh).toHaveBeenCalledTimes(1);
  });

  it('shows the legal footer in basic and advanced modes', async () => {
    const { rerender } = render(<App />);

    expect(await screen.findByText(/no un asesor financiero/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Aviso legal completo/ })).toHaveAttribute(
      'href',
      'https://github.com/yescobard76/yedbot/blob/main/docs/LEGAL.md',
    );

    mocks.mode.mode = 'avanzado';
    rerender(<App />);
    expect(await screen.findByText('dashboard-page')).toBeInTheDocument();
    expect(screen.getByText(/no un asesor financiero/)).toBeInTheDocument();
  });
});
