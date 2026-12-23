import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeSystemStatus } from '../test/fixtures';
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

describe('ConfigPage extra', () => {
  beforeEach(() => {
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
      telegram: { configured: false, chat_id: '', token_masked: '', token_set: false },
      ntfy: { configured: false, url: '', token_masked: '', token_set: false },
    });
    mocks.api.systemStatus.mockResolvedValue(makeSystemStatus());
  });

  it('edits the schedule tab and the entry exclusion window', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Horarios' }));
    expect(screen.getByLabelText('Inicio del OR')).toHaveValue('09:00');
    expect(screen.getByLabelText('Fin del OR')).toHaveValue('10:00');
    expect(screen.getByLabelText('Inicio permitido')).toHaveValue('09:00');
    expect(screen.getByLabelText('Fin permitido')).toHaveValue('15:30');
    expect(screen.getByLabelText('Cierre forzado de sesión')).toHaveValue('15:55');

    fireEvent.change(screen.getByLabelText('Inicio del OR'), { target: { value: '08:30' } });
    fireEvent.click(screen.getByLabelText('Bloquear nuevas entradas en una franja horaria'));
    expect(screen.getByLabelText('Inicio de exclusión')).toHaveValue('11:00');
    expect(screen.getByLabelText('Fin de exclusión')).toHaveValue('13:00');

    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(1));
    const [saved] = mocks.api.saveConfig.mock.calls[0];
    expect(saved.orb.start).toBe('08:30');
    expect(saved.risk.entry_exclusion_start).toBe('11:00');
    expect(saved.risk.entry_exclusion_end).toBe('13:00');

    fireEvent.click(screen.getByLabelText('Bloquear nuevas entradas en una franja horaria'));
    expect(screen.getByLabelText('Inicio de exclusión')).toHaveValue('');
    expect(screen.getByLabelText('Fin de exclusión')).toHaveValue('');
  });

  it('edits instruments and execution settings with uppercase symbols', async () => {
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Instrumentos' }));
    fireEvent.change(screen.getByLabelText('Instrumento de ejecución'), { target: { value: 'mnq' } });
    fireEvent.change(screen.getByLabelText('Referencia Nasdaq'), { target: { value: 'nq' } });
    fireEvent.change(screen.getByLabelText('Comparación (SMT)'), { target: { value: 'es' } });
    fireEvent.change(screen.getByLabelText('Modelo de ejecución'), { target: { value: 'signal_price' } });
    fireEvent.click(screen.getByLabelText('Simular ejecuciones parciales'));

    expect(screen.getByLabelText('Instrumento de ejecución')).toHaveValue('MNQ');
    expect(screen.getByLabelText('Referencia Nasdaq')).toHaveValue('NQ');
    expect(screen.getByLabelText('Comparación (SMT)')).toHaveValue('ES');

    fireEvent.click(screen.getAllByRole('button', { name: 'Guardar cambios' })[0]);
    await waitFor(() => expect(mocks.api.saveConfig).toHaveBeenCalledTimes(1));
    const [saved] = mocks.api.saveConfig.mock.calls[0];
    expect(saved.instrument).toBe('MNQ');
    expect(saved.reference_symbol).toBe('NQ');
    expect(saved.comparison_symbol).toBe('ES');
    expect(saved.execution.fill_model).toBe('signal_price');
    expect(saved.execution.simulate_partial_fills).toBe(true);
  });

  it('shows the full CSV validation report and the fallback error', async () => {
    mocks.api.validateCsv.mockResolvedValueOnce({
      ok: true,
      path: 'data/real/bars.csv',
      common_bars: 120,
      first_et: '2025-01-02 09:00',
      last_et: '2025-01-03 15:59',
      counts: { MNQ: 120, NQ: 120, ES: 120 },
      aligned: true,
      dataset_id: 'abcdef1234567890',
      contracts: { MNQ: ['H25', 'M25'] },
      series_mode: 'adjusted',
      roll_sessions: ['2025-01-02'],
      excluded_sessions: ['2025-01-02'],
      session_validation: { ok: false, invalid_sessions: 2 },
      gap_count: 3,
      max_gap_seconds: 180,
      errors: [],
      warnings: ['Aviso de prueba'],
    });
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));
    fireEvent.click(screen.getByRole('button', { name: /Validar CSV/ }));

    expect(await screen.findByText('CSV válido: series alineadas')).toBeInTheDocument();
    expect(screen.getByText('ID del dataset')).toBeInTheDocument();
    expect(screen.getByText('MNQ:H25 · MNQ:M25')).toBeInTheDocument();
    expect(screen.getByText(/ajustada · 1 roll\(s\) · 1 excluida\(s\)/)).toBeInTheDocument();
    expect(screen.getByText('2 inválidas')).toBeInTheDocument();
    expect(screen.getByText('3 · máx 3 min')).toBeInTheDocument();
    expect(screen.getByText('Aviso de prueba')).toBeInTheDocument();

    mocks.api.validateCsv.mockRejectedValueOnce({});
    fireEvent.click(screen.getByRole('button', { name: /Validar CSV/ }));
    expect(await screen.findByText('No se pudo validar el CSV')).toBeInTheDocument();
  });

  it('shows the LIVE warning and the configured live pill', async () => {
    const settings = makeSettings();
    settings.mode = 'live';
    settings.live.broker = 'tradovate';
    settings.live.live_enabled = true;
    settings.live.live_confirmation = 'habilitar live';
    mocks.api.config.mockResolvedValue({ settings });
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(await screen.findByText('Modo LIVE seleccionado.')).toBeInTheDocument();
    expect(screen.getByText(/El motor rechazará el arranque/)).toBeInTheDocument();
    expect(screen.getByText('LIVE: adaptador pendiente')).toBeInTheDocument();
    expect(screen.getByText('Broker definido')).toBeInTheDocument();
    expect(screen.getByText('Live armado')).toBeInTheDocument();
  });

  it('shows fallback errors for the reset preview and the reset action', async () => {
    mocks.api.previewResetStats.mockRejectedValueOnce({});
    render(<ConfigPage />);
    await screen.findByRole('button', { name: 'Estrategia' });

    fireEvent.click(screen.getAllByRole('button', { name: /Reiniciar estadísticas/ })[0]);
    expect(await screen.findByText('No se pudieron calcular los conteos')).toBeInTheDocument();

    mocks.api.previewResetStats.mockResolvedValueOnce({
      counts: { trades: 5, events: 10, equity: 3, kv: 2, backtests: 1 },
      archive: true,
    });
    mocks.api.resetStats.mockRejectedValueOnce({});
    fireEvent.click(screen.getByRole('checkbox', { name: 'Borrar también los backtests guardados' }));
    fireEvent.click(screen.getByRole('checkbox', { name: 'Borrar también los backtests guardados' }));
    await screen.findByText(/Operaciones:/);
    fireEvent.click(screen.getByRole('button', { name: 'Reiniciar y empezar de cero' }));

    expect(await screen.findByText('No se pudieron reiniciar las estadísticas')).toBeInTheDocument();
  });
});
