import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeSystemStatus } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import { navigateTo } from '../navigation';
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

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

mocks.state.snap = makeSnapshot();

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
      or_retracement_pct: 0.382,
      retr33_enabled: false,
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

describe('ConfigPage', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.act.mockClear();
    Object.values(mocks.api).forEach((fn) => fn.mockReset());
    mocks.api.config.mockResolvedValue({ settings: makeSettings() });
    mocks.api.saveConfig.mockImplementation(async (settings) => ({
      settings,
      message: 'Configuración guardada',
    }));
    mocks.api.resetConfig.mockResolvedValue({ settings: makeSettings(), message: 'Configuración restaurada' });
    mocks.api.previewResetStats.mockResolvedValue({
      counts: { trades: 5, events: 10, equity: 3, kv: 2, backtests: 1 },
      archive: true,
    });
    mocks.api.resetStats.mockResolvedValue({
      message: 'Estadísticas reiniciadas',
      archive_path: 'backups/yedbot.db',
    });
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

  it('shows a load error and retries', async () => {
    mocks.api.config.mockRejectedValueOnce(new Error('Sin conexión con el motor'));
    render(<ConfigPage />);

    expect(await screen.findByText('Sin conexión con el motor')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(await screen.findByRole('button', { name: 'Estrategia' })).toBeInTheDocument();
    expect(screen.getByText('Sin cambios')).toBeInTheDocument();
  });

  it('translates server errors and keeps the forced-save check in English mode', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.api.config.mockRejectedValueOnce(
      new Error('Configuración inválida: Formato de hora inválido, use HH:MM'),
    );
    const { unmount } = render(
      <I18nProvider>
        <ConfigPage />
      </I18nProvider>,
    );
    expect(
      await screen.findByText('Invalid configuration: Invalid time format, use HH:MM'),
    ).toBeInTheDocument();
    unmount();

    mocks.api.config.mockResolvedValue({ settings: makeSettings() });
    mocks.api.saveConfig.mockRejectedValueOnce(
      new Error('Hay una posición abierta. Ciérrala antes de actualizar.'),
    );
    render(
      <I18nProvider>
        <ConfigPage />
      </I18nProvider>,
    );
    await screen.findByRole('button', { name: 'Strategy' });
    fireEvent.click(screen.getByRole('button', { name: 'Risk' }));
    fireEvent.change(screen.getByLabelText('Max contracts'), { target: { value: '5' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'Save changes' })[0]);

    expect(
      await screen.findByText('There is an open position. Close it before updating.'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /Force save/ }),
    ).toBeInTheDocument();
  });

  it('edits a field and saves the configuration', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    expect(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: 'Riesgo' }));
    fireEvent.change(screen.getByLabelText('Capital inicial (USD)'), { target: { value: '30000' } });

    expect(screen.getByText('Cambios sin guardar')).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);

    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(1));
    const [saved, force] = mocks.api.saveConfig.mock.calls[0];
    expect(saved.risk.initial_capital).toBe(30000);
    expect(force).toBe(false);
    expect(await screen.findByText('Configuración guardada')).toBeInTheDocument();
    expect(screen.getByText('Sin cambios')).toBeInTheDocument();
  });

  it('offers a forced save when a position is open', async () => {
    mocks.api.saveConfig.mockRejectedValueOnce(new Error('Hay una posición abierta'));
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Riesgo' }));
    fireEvent.change(screen.getByLabelText('Máx. contratos'), { target: { value: '5' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);

    const forceButton = await screen.findByRole('button', { name: /Forzar guardado/ });
    fireEvent.click(forceButton);

    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(2));
    expect(mocks.api.saveConfig.mock.calls[1][1]).toBe(true);
  });

  it('restores the default configuration', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: /Restaurar valores/ }));
    expect(screen.getByText('Restaurar configuración predeterminada')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Restaurar todo' }));

    await waitFor(() => expect(mocks.api.resetConfig).toHaveBeenCalledTimes(1));
    expect(screen.queryByText('Restaurar configuración predeterminada')).not.toBeInTheDocument();
    expect(mocks.state.act).toHaveBeenCalled();
  });

  it('previews and resets statistics, including backtests', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getAllByRole('button', { name: /Reiniciar estadísticas/ })[0]);
    expect(await screen.findByText('Conteos antes de borrar')).toBeInTheDocument();
    await waitFor(() => expect(mocks.api.previewResetStats).toHaveBeenCalledWith(false, true));
    expect(await screen.findByText(/Operaciones:/)).toHaveTextContent('Operaciones: 5');

    fireEvent.click(screen.getByRole('checkbox', { name: 'Borrar también los backtests guardados' }));
    await waitFor(() => expect(mocks.api.previewResetStats).toHaveBeenLastCalledWith(true, true));
    expect(await screen.findByText(/Backtests a eliminar/)).toBeInTheDocument();
    const confirm = screen.getByRole('checkbox', { name: 'Confirmo que quiero eliminar los backtests' });
    expect(screen.getByRole('button', { name: 'Eliminar historial y backtests' })).toBeDisabled();

    fireEvent.click(confirm);
    expect(screen.getByRole('button', { name: 'Eliminar historial y backtests' })).not.toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Eliminar historial y backtests' }));

    await waitFor(() =>
      expect(mocks.api.resetStats).toHaveBeenCalledWith(true, {
        confirmDeleteBacktests: true,
        archive: true,
      }),
    );
    expect(await screen.findByText(/copia previa en backups\/yedbot\.db/)).toBeInTheDocument();
  });

  it('shows the simulated broker card in the advanced tab', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(await screen.findByText('Conectar broker simulado')).toBeInTheDocument();
    expect(screen.getByText('Solo simulado · LIVE bloqueado')).toBeInTheDocument();
  });

  it('shows the notifications card in the advanced tab', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(await screen.findByText('Notificaciones')).toBeInTheDocument();
    expect(await screen.findByText('Las notificaciones están apagadas.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Guardar notificaciones/ })).toBeInTheDocument();
  });

  it('shows the system health card in the advanced tab', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(await screen.findByText('Salud del sistema')).toBeInTheDocument();
    expect(await screen.findByText('Todo bien')).toBeInTheDocument();
    expect(screen.getByText('1.0.0 · abc1234')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Actualizar' })).toBeInTheDocument();
  });

  it('shows the backup card in the advanced tab', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(await screen.findByText('Copia de seguridad')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Descargar copia/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Restaurar copia/ })).toBeInTheDocument();
  });

  it('validates the CSV path from the advanced tab', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));
    fireEvent.click(screen.getByRole('button', { name: /Validar CSV/ }));

    await waitFor(() =>
      expect(mocks.api.validateCsv).toHaveBeenCalledWith('data/real/bars.csv', 'adjusted', true),
    );
    expect(await screen.findByText('CSV válido: series alineadas')).toBeInTheDocument();
  });

  it('opens the advanced tab when navigation asks for it', async () => {
    navigateTo({ page: 'configuracion', mode: 'avanzado', section: 'avanzado' });
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    expect(screen.getByRole('button', { name: 'Avanzado' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('updates visible messages when the language changes', async () => {
    window.localStorage.clear();
    mocks.api.saveConfig.mockResolvedValueOnce({ settings: makeSettings(), message: '' });
    render(
      <I18nProvider>
        <LanguageSwitch />
        <ConfigPage />
      </I18nProvider>,
    );
    await screen.findByRole('button', { name: 'Estrategia' });
    fireEvent.click(screen.getByRole('button', { name: 'Riesgo' }));
    fireEvent.change(screen.getByLabelText('Capital inicial (USD)'), { target: { value: '30000' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    expect(await screen.findByText('Configuración guardada')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Settings saved')).toBeInTheDocument();
    window.localStorage.clear();
  });

  it('updates the stats reset message when the language changes', async () => {
    window.localStorage.clear();
    render(
      <I18nProvider>
        <LanguageSwitch />
        <ConfigPage />
      </I18nProvider>,
    );
    await screen.findByRole('button', { name: 'Estrategia' });
    fireEvent.click(screen.getAllByRole('button', { name: /Reiniciar estadísticas/ })[0]);
    expect(await screen.findByText('Conteos antes de borrar')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reiniciar y empezar de cero' }));
    expect(
      await screen.findByText('Estadísticas reiniciadas · copia previa en backups/yedbot.db'),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Stats reset · previous copy at backups/yedbot.db')).toBeInTheDocument();
    window.localStorage.clear();
  });

  it('toggles the experimental 33% retest flag, locks the reference and saves it', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    const toggle = screen.getByRole('checkbox', { name: 'Retesteo 33% (experimental)' });
    expect(toggle).not.toBeChecked();
    expect(screen.getByText(/Candidato de investigación/)).toBeInTheDocument();
    expect(screen.getByLabelText('Referencia de entrada')).not.toBeDisabled();

    fireEvent.click(toggle);

    expect(toggle).toBeChecked();
    expect(screen.getByText('Cambios sin guardar')).toBeInTheDocument();
    expect(screen.getByLabelText('Referencia de entrada')).toBeDisabled();
    expect(screen.getByLabelText('Referencia de entrada')).toHaveValue('or_retracement');
    expect(screen.getByLabelText('Retroceso del Opening Range (%)')).toBeDisabled();
    expect(screen.getByLabelText('Retroceso del Opening Range (%)')).toHaveValue(33);
    expect(screen.getByText(/Con Retesteo 33% activo/)).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(1));
    const [saved] = mocks.api.saveConfig.mock.calls[0];
    expect(saved.strategy.retr33_enabled).toBe(true);
    expect(saved.strategy.entry_reference).toBe('or_mid');

    fireEvent.click(screen.getByRole('checkbox', { name: 'Retesteo 33% (experimental)' }));
    expect(screen.getByLabelText('Referencia de entrada')).not.toBeDisabled();
    expect(screen.getByLabelText('Referencia de entrada')).toHaveValue('or_mid');
    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(2));
    expect(mocks.api.saveConfig.mock.calls[1][0].strategy.retr33_enabled).toBe(false);
  });

  it('shows the 33% retest toggle in English and reflects an enabled config', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    const enabled = makeSettings();
    enabled.strategy = { ...enabled.strategy, retr33_enabled: true } as any;
    mocks.api.config.mockResolvedValue({ settings: enabled });
    render(
      <I18nProvider>
        <ConfigPage />
      </I18nProvider>,
    );
    await screen.findByRole('button', { name: 'Strategy' });

    const toggle = screen.getByRole('checkbox', { name: '33% retest (experimental)' });
    expect(toggle).toBeChecked();
    expect(screen.getByText(/Research candidate/)).toBeInTheDocument();
    expect(screen.getByText(/With 33% retest on/)).toBeInTheDocument();
    expect(screen.getByLabelText('Entry reference')).toBeDisabled();
    expect(screen.getByLabelText('Entry reference')).toHaveValue('or_retracement');
    expect(screen.getByLabelText('Opening Range pullback (%)')).toBeDisabled();
    expect(screen.getByLabelText('Opening Range pullback (%)')).toHaveValue(33);
    window.localStorage.clear();
  });
});
