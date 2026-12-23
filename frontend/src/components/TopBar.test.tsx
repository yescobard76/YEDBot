import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot } from '../test/fixtures';
import { ALERTS_STORAGE_KEY } from '../alertLogic';
import { AlertsProvider } from '../alerts';
import { THEME_STORAGE_KEY, ThemeProvider } from '../theme';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import TopBar from './TopBar';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as ReturnType<typeof makeSnapshot> | null,
    wsState: 'open' as 'open' | 'closed' | 'connecting',
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
    refresh: vi.fn(),
  },
  bot: vi.fn().mockResolvedValue({ ok: true }),
  updateStatus: vi.fn().mockResolvedValue({
    ok: true,
    available: false,
    changes: [],
    change_count: 0,
    can_apply: false,
    blocked_reason: null,
    error: null,
  }),
  applyUpdate: vi.fn(),
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

vi.mock('../api', () => ({
  api: { bot: mocks.bot, updateStatus: mocks.updateStatus, applyUpdate: mocks.applyUpdate },
}));

describe('TopBar', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state.snap = makeSnapshot();
    mocks.state.wsState = 'open';
    mocks.state.act.mockClear();
    mocks.state.refresh.mockClear();
    mocks.bot.mockClear();
  });

  it('shows engine status, quotes, opening range and feed badge', () => {
    render(<TopBar />);

    expect(screen.getByText('BOT ACTIVO')).toBeInTheDocument();
    expect(screen.getByText('Paper Trading')).toBeInTheDocument();
    expect(screen.getByText('20,100.00')).toBeInTheDocument();
    expect(screen.getByText('+25.00 (+0.12%)')).toBeInTheDocument();
    expect(screen.getByText('20,120.00')).toBeInTheDocument();
    expect(screen.getByText('20,000.00')).toBeInTheDocument();
    expect(screen.getByText('20,060.00')).toBeInTheDocument();
    expect(screen.getByText('+$150.00')).toBeInTheDocument();
    expect(screen.getByText('HISTÓRICO REAL · CSV')).toBeInTheDocument();
    expect(screen.getByText('Sesión 2025-01-27')).toBeInTheDocument();
    expect(screen.getByText('Hora de la sesión')).toBeInTheDocument();
    expect(screen.getByText('00:30:00')).toBeInTheDocument();
    expect(screen.getByText('17/11/2023 ET')).toBeInTheDocument();
    expect(screen.getByText(/^Hora real \d{2}:\d{2}:\d{2} ET$/)).toBeInTheDocument();
  });

  it('translates the feed detail tooltip in English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.state.snap = makeSnapshot({
      data: {
        ...makeSnapshot().data,
        label: 'CSV HISTÓRICO REAL',
        detail:
          'MNQ_1m.csv · 1200 velas 1m sincronizadas (MNQ/NQ/ES) · id abc123def456 · serie ajustada · sin contrato declarado',
      },
    });
    render(
      <I18nProvider>
        <TopBar />
      </I18nProvider>,
    );

    const badge = screen.getByText('REAL HISTORY · CSV');
    expect(badge).toHaveAttribute(
      'title',
      'MNQ_1m.csv · 1200 1m candles synchronized (MNQ/NQ/ES) · id abc123def456 · series adjusted · no declared contract',
    );
  });

  it('shows real New York time when the feed is live', () => {
    mocks.state.snap = makeSnapshot({
      data: { ...makeSnapshot().data, quality: 'live', connected: true, stale: false },
    });
    render(<TopBar />);

    expect(screen.getByText('Hora Nueva York (real)')).toBeInTheDocument();
    expect(screen.queryByText('Hora de la sesión')).not.toBeInTheDocument();
  });

  it('calls the right bot action for each state', () => {
    const { rerender } = render(<TopBar />);
    fireEvent.click(screen.getByTitle('Pausar motor'));
    expect(mocks.bot).toHaveBeenCalledWith('pause');

    mocks.state.snap = makeSnapshot({ status: 'paused' });
    rerender(<TopBar />);
    expect(screen.getByText('BOT PAUSADO')).toBeInTheDocument();
    fireEvent.click(screen.getByTitle('Reanudar motor'));
    expect(mocks.bot).toHaveBeenCalledWith('resume');

    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    rerender(<TopBar />);
    expect(screen.getByText('BOT DETENIDO')).toBeInTheDocument();
    fireEvent.click(screen.getByTitle('Iniciar motor'));
    expect(mocks.bot).toHaveBeenCalledWith('start');

    fireEvent.click(screen.getByTitle('Detener motor'));
    expect(mocks.bot).toHaveBeenCalledWith('stop');
    fireEvent.click(screen.getByTitle('Actualizar estado'));
    expect(mocks.state.refresh).toHaveBeenCalled();
  });

  it('toggles trade alerts from the top bar and persists the preference', () => {
    render(
      <AlertsProvider>
        <TopBar />
      </AlertsProvider>,
    );

    const toggle = screen.getByRole('button', { name: 'Alertas' });
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBeNull();

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('true');

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('false');
  });

  it('switches the dashboard theme from the top bar and persists it', () => {
    render(
      <ThemeProvider>
        <TopBar />
      </ThemeProvider>,
    );

    const light = screen.getByRole('button', { name: 'Tema claro' });
    fireEvent.click(light);
    expect(light).toHaveAttribute('aria-pressed', 'true');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');

    fireEvent.click(screen.getByRole('button', { name: 'Tema oscuro' }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('warns about simulated, stale and live data', () => {
    mocks.state.snap = makeSnapshot({
      mode: 'live',
      data: { ...makeSnapshot().data, quality: 'simulated', connected: true, stale: false },
    });
    const { rerender } = render(<TopBar />);

    expect(screen.getByText('LIVE')).toBeInTheDocument();
    expect(screen.getByText('SIMULADO · NO ES MERCADO REAL')).toBeInTheDocument();

    mocks.state.snap = makeSnapshot({ data: { ...makeSnapshot().data, stale: true } });
    rerender(<TopBar />);
    expect(screen.getByText('DATOS RETRASADOS')).toBeInTheDocument();

    mocks.state.snap = makeSnapshot({ data: { ...makeSnapshot().data, connected: false } });
    rerender(<TopBar />);
    expect(screen.getByText('SIN CONEXIÓN')).toBeInTheDocument();
  });

  it('labels icon buttons and opens the keyboard shortcuts help', () => {
    const onOpenHelp = vi.fn();
    render(<TopBar onOpenHelp={onOpenHelp} />);

    expect(screen.getByRole('button', { name: 'Pausar motor' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Detener motor' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Actualizar estado' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Atajos de teclado' }));
    expect(onOpenHelp).toHaveBeenCalledTimes(1);
  });

  it('opens the command palette from the top bar button', () => {
    const onOpenPalette = vi.fn();
    render(<TopBar onOpenPalette={onOpenPalette} />);

    const button = screen.getByRole('button', { name: /^Buscar / });
    expect(button).toHaveAttribute('aria-keyshortcuts', 'Control+K Meta+K');
    fireEvent.click(button);
    expect(onOpenPalette).toHaveBeenCalledTimes(1);
  });

  it('opens the navigation drawer from the menu button', () => {
    const onOpenMenu = vi.fn();
    const { rerender } = render(<TopBar onOpenMenu={onOpenMenu} />);

    const menu = screen.getByRole('button', { name: 'Abrir menú' });
    expect(menu).toHaveAttribute('aria-controls', 'sidebar-nav');
    expect(menu).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(menu);
    expect(onOpenMenu).toHaveBeenCalledTimes(1);

    rerender(<TopBar onOpenMenu={onOpenMenu} menuOpen />);
    expect(screen.getByRole('button', { name: 'Abrir menú' })).toHaveAttribute('aria-expanded', 'true');
  });
});
