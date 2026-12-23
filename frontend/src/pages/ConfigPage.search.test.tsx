import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeSystemStatus } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import ConfigPage from './ConfigPage';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as ReturnType<typeof makeSnapshot> | null,
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
  },
  api: {
    config: vi.fn(),
    saveConfig: vi.fn(),
    resetConfig: vi.fn(),
    previewResetStats: vi.fn(),
    resetStats: vi.fn(),
    validateCsv: vi.fn(),
    notifyStatus: vi.fn(),
    systemStatus: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));
vi.mock('../store', () => ({ useApp: () => mocks.state }));

function makeSettings() {
  return {
    mode: 'paper',
    instrument: 'MNQ',
    reference_symbol: 'NQ',
    comparison_symbol: 'ES',
    strategy: {
      confirm_tf: '5m',
      breakout_buffer_ticks: 2,
      min_range_ticks: 10,
      setup_validity_minutes: 60,
      entry_reference: 'or_mid',
      retest_tolerance_ticks: 4,
      entry_trigger: 'close',
      sl_mode: 'structural',
      sl_buffer_ticks: 2,
      structural_depth: 3,
      tp_rr: 3,
      atr_period: 14,
      atr_sl_mult: 1.5,
      require_close_breakout: true,
      require_recovery_close: true,
      allow_reentry_after_false_breakout: false,
    },
    smt: {
      detect_tf: '5m',
      pivot_depth: 3,
      window_minutes: 30,
      tolerance_ticks: 2,
      min_break_ticks: 1,
      validity_minutes: 60,
      enabled: true,
      require_recovery: true,
    },
    risk: {
      initial_capital: 25000,
      risk_per_trade_pct: 1,
      max_daily_loss_pct: 3,
      max_daily_profit_pct: 0,
      max_trades_per_day: 3,
      max_concurrent_positions: 1,
      max_contracts: 10,
      max_sl_ticks: 600,
      cooldown_minutes: 0,
      no_trade_after_consecutive_losses: 0,
      trade_window_start: '09:00',
      trade_window_end: '15:30',
      session_close_time: '15:55',
      close_at_session_end: true,
      entry_exclusion_start: '',
      entry_exclusion_end: '',
    },
    orb: { start: '09:00', end: '10:00', max_width_pct: 1.5, timezone: 'America/New_York' },
    execution: {
      tick_size: 0.25,
      tick_value: 0.5,
      point_value: 2,
      commission_per_contract_side: 0.74,
      slippage_ticks: 1,
      max_slippage_ticks: 4,
      fill_model: 'next_open',
      partial_fill_ratio: 1,
      simulate_partial_fills: false,
    },
    feed: {
      provider: 'csv',
      replay_speed: 10,
      csv_path: 'data/real/bars.csv',
      series_mode: 'adjusted',
      start_date: '',
      latency_ms: 0,
      loop_sessions: false,
      exclude_roll_sessions: true,
    },
    live: {
      broker: 'none',
      environment: 'demo',
      account_ref: '',
      data_feed: '',
      live_confirmation: '',
      live_enabled: false,
    },
  };
}

function renderPage() {
  return render(
    <I18nProvider>
      <ConfigPage />
    </I18nProvider>,
  );
}

async function waitLoaded() {
  await screen.findByRole('button', { name: 'Estrategia' });
}

function fieldFor(label: string): HTMLElement {
  const input = screen.getByLabelText(label);
  const wrapper = input.closest('[data-config-field]');
  expect(wrapper).not.toBeNull();
  return wrapper as HTMLElement;
}

describe('ConfigPage · buscador de ajustes', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state.snap = makeSnapshot();
    mocks.state.act.mockClear();
    Object.values(mocks.api).forEach((fn) => fn.mockReset());
    mocks.api.config.mockResolvedValue({ settings: makeSettings() });
    mocks.api.saveConfig.mockImplementation(async (settings) => ({
      settings,
      message: 'Configuración guardada',
    }));
    mocks.api.resetConfig.mockResolvedValue({ settings: makeSettings(), message: 'ok' });
    mocks.api.previewResetStats.mockResolvedValue({
      counts: { trades: 5, events: 10, equity: 3, kv: 2, backtests: 1 },
      archive: true,
    });
    mocks.api.resetStats.mockResolvedValue({ message: 'Estadísticas reiniciadas', archive_path: null });
    mocks.api.validateCsv.mockResolvedValue({
      ok: true,
      path: 'data/real/bars.csv',
      common_bars: 100,
      first_et: '2025-01-02 09:00',
      last_et: '2025-01-03 15:59',
      counts: { MNQ: 100 },
      aligned: true,
    });
    mocks.api.notifyStatus.mockResolvedValue({
      enabled: false,
      provider: 'off',
      configured: false,
      source: 'none',
      events: ['entry', 'exit', 'stop', 'emergency', 'daily_loss', 'error'],
      telegram: { configured: false, chat_id: '', token_masked: '', token_set: false },
      ntfy: { configured: false, url: '', token_masked: '', token_set: false },
    });
    mocks.api.systemStatus.mockResolvedValue(makeSystemStatus());
  });

  it('filters fields by label, hint and section title, ignoring case and accents', async () => {
    renderPage();
    await waitLoaded();
    const search = screen.getByLabelText('Buscar ajuste');
    expect(search).toHaveAttribute('placeholder', 'Buscar ajuste…');

    fireEvent.change(search, { target: { value: 'CAPITAL' } });
    expect(fieldFor('Capital inicial (USD)')).not.toHaveAttribute('hidden');
    expect(fieldFor('Riesgo por operación (%)')).toHaveAttribute('hidden');
    expect(screen.getByText('1 ajuste encontrado')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'operacion' } });
    expect(fieldFor('Riesgo por operación (%)')).not.toHaveAttribute('hidden');
    expect(fieldFor('Capital inicial (USD)')).toHaveAttribute('hidden');

    fireEvent.change(search, { target: { value: 'margen minimo' } });
    expect(fieldFor('Colchón de ruptura (ticks)')).not.toHaveAttribute('hidden');
    expect(fieldFor('Rango mínimo (ticks)')).toHaveAttribute('hidden');

    fireEvent.change(search, { target: { value: 'divergencia smt' } });
    expect(fieldFor('Temporalidad de detección')).not.toHaveAttribute('hidden');
    expect(fieldFor('Colchón de ruptura (ticks)')).toHaveAttribute('hidden');
  });

  it('finds custom cards by title across all tabs and shows the empty state', async () => {
    renderPage();
    await waitLoaded();
    const search = screen.getByLabelText('Buscar ajuste');

    fireEvent.change(search, { target: { value: 'notificaciones' } });
    expect(await screen.findByText('Notificaciones')).toBeInTheDocument();
    expect(screen.getByText('1 ajuste encontrado')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Estrategia' })).not.toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'salud del sistema' } });
    expect(await screen.findByText('Salud del sistema')).toBeInTheDocument();
    expect(screen.getByText('1 ajuste encontrado')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'copia de seguridad' } });
    expect(await screen.findByText('Copia de seguridad')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'apariencia' } });
    expect(screen.getByText('Apariencia')).toBeInTheDocument();
    expect(screen.getByText('2 ajustes encontrados')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'zzzz' } });
    expect(screen.getByText('Sin resultados')).toBeInTheDocument();
    expect(screen.getByText(/No hay ajustes que coincidan con «zzzz»/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Limpiar' }));
    expect(search).toHaveValue('');
    expect(screen.queryByText('Sin resultados')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Estrategia' })).toBeInTheDocument();
    expect(fieldFor('Colchón de ruptura (ticks)')).not.toHaveAttribute('hidden');
  });

  it('keeps the form state and saves the full config while filtered', async () => {
    renderPage();
    await waitLoaded();

    fireEvent.click(screen.getByRole('button', { name: 'Riesgo' }));
    fireEvent.change(screen.getByLabelText('Capital inicial (USD)'), { target: { value: '30000' } });
    const search = screen.getByLabelText('Buscar ajuste');
    fireEvent.change(search, { target: { value: 'notificaciones' } });
    expect(fieldFor('Capital inicial (USD)')).toHaveAttribute('hidden');

    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(1));
    const [saved] = mocks.api.saveConfig.mock.calls[0];
    expect(saved.risk.initial_capital).toBe(30000);
    expect(saved.strategy.confirm_tf).toBe('5m');
    expect(saved.smt.enabled).toBe(true);
    expect(saved.orb.start).toBe('09:00');
    expect(saved.execution.tick_size).toBe(0.25);
    expect(saved.feed.csv_path).toBe('data/real/bars.csv');
    expect(saved.live.broker).toBe('none');
    expect(saved.mode).toBe('paper');
  });

  it('clears the search with the input button and Escape', async () => {
    renderPage();
    await waitLoaded();
    const search = screen.getByLabelText('Buscar ajuste');
    fireEvent.change(search, { target: { value: 'capital' } });
    expect(screen.getByText('1 ajuste encontrado')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Limpiar búsqueda' }));
    expect(search).toHaveValue('');
    expect(screen.queryByText('1 ajuste encontrado')).not.toBeInTheDocument();
    expect(fieldFor('Colchón de ruptura (ticks)')).not.toHaveAttribute('hidden');

    fireEvent.change(search, { target: { value: 'capital' } });
    fireEvent.keyDown(search, { key: 'Escape' });
    expect(search).toHaveValue('');
  });

  it('works in English with translated labels and messages', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderPage();
    await screen.findByRole('button', { name: 'Strategy' });
    const search = screen.getByLabelText('Search settings');
    expect(search).toHaveAttribute('placeholder', 'Search settings…');
    expect(screen.getByText('Filter the settings on this page as you type.')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'backup' } });
    expect(await screen.findByText('Backup')).toBeInTheDocument();
    expect(screen.getByText('1 setting found')).toBeInTheDocument();
    expect(screen.getByText('Showing results from all tabs.')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'zzzz' } });
    expect(screen.getByText('No results')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Clear' })).toBeInTheDocument();
  });

  it('announces the result count in a live region', async () => {
    renderPage();
    await waitLoaded();
    const status = document.getElementById('config-search-status');
    expect(status).toHaveAttribute('role', 'status');
    expect(status).toHaveAttribute('aria-live', 'polite');
    fireEvent.change(screen.getByLabelText('Buscar ajuste'), { target: { value: 'capital' } });
    expect(status).toHaveTextContent('1 ajuste encontrado');
  });
});
