import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type {
  BacktestResult,
  DatasetInfo,
  MonteCarloResponse,
  PresetCatalogResponse,
  PresetComparisonResponse,
  PresetComparisonRow,
  PresetSample,
  Stats,
} from '../types';
import { makeAnalytics, makeStats, makeTrade } from '../test/fixtures';
import { I18nProvider, LanguageSwitch } from '../i18n';
import StatsPage from './StatsPage';

const mocks = vi.hoisted(() => ({
  stats: vi.fn(),
  latestBacktest: vi.fn(),
  presetCatalog: vi.fn(),
  presets: vi.fn(),
  trades: vi.fn(),
  exportTrades: vi.fn(),
  monteCarlo: vi.fn(),
  analytics: vi.fn(),
  backtest: vi.fn(),
  saveBlob: vi.fn(),
  act: vi.fn((fn: () => Promise<unknown>) => fn()),
  snap: {
    stats: null as Stats | null,
    risk: { equity: 25_000 },
    settings: {
      risk: { initial_capital: 25_000, risk_per_trade_pct: 1 },
      prop: { enabled: false },
    },
  },
}));

vi.mock('../api', () => ({
  api: {
    stats: mocks.stats,
    latestBacktest: mocks.latestBacktest,
    presetCatalog: mocks.presetCatalog,
    presets: mocks.presets,
    trades: mocks.trades,
    exportTrades: mocks.exportTrades,
    monteCarlo: mocks.monteCarlo,
    analytics: mocks.analytics,
    backtest: mocks.backtest,
  },
  saveBlob: mocks.saveBlob,
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap, act: mocks.act }),
}));

function makeCatalog(): PresetCatalogResponse {
  return {
    presets: [],
    default: [],
    count: 0,
    total: 0,
    sample: {
      provider: 'csv',
      kind: 'csv',
      path: 'data/real/bars.csv',
      file_name: 'bars.csv',
      series_mode: 'raw',
      exclude_roll_sessions: false,
    },
    note: '',
  };
}

function makeRow(index: number): PresetComparisonRow {
  return {
    preset: index === 0 ? 'baseline' : `preset_${index}`,
    label: index === 0 ? 'Base actual' : `Preset ${index}`,
    group: 'base',
    description: 'desc',
    is_synthetic: false,
    trades: 1,
    signals: 1,
    breakouts: 0,
    retests: 0,
    days_traded: 3,
    win_rate: 50,
    profit_factor: 1.2,
    expectancy: 10,
    net_profit: 100,
    max_drawdown: 50,
    max_drawdown_pct: 0.2,
    avg_r: 0.1,
    total_r: 0.3,
    sharpe: null,
    sortino: null,
    stop_losses: 1,
    take_profits: 1,
    session_closes: 0,
    stop_loss_rate: 50,
    take_profit_rate: 50,
    avg_stop_ticks: 12,
    stop_cap_sessions: 0,
    qty_zero_sessions: 0,
    final_equity: 25_100,
  };
}

function makeSample(overrides: Partial<PresetSample> = {}): PresetSample {
  return {
    status: 'activity',
    active_presets: 1,
    total_presets: 1,
    sessions: 3,
    days_requested: 3,
    min_sessions: 3,
    detail: '1 de 1 presets operan en 3 sesiones.',
    ...overrides,
  };
}

function makeDataset(allSessions: string[], selected: string[]): DatasetInfo {
  return {
    id: 'dataset-real',
    kind: 'csv',
    file_name: 'bars.csv',
    all_sessions: allSessions,
    sessions: { count: selected.length, available: allSessions.length, dates: selected },
    selected_range: {
      first_ts: 1,
      last_ts: 2,
      first_et: `${selected[0]} 09:00`,
      last_et: `${selected[selected.length - 1]} 15:59`,
    },
  };
}

function makePresetResponse(
  overrides: Partial<PresetComparisonResponse> = {},
): PresetComparisonResponse {
  return {
    created_ts: 1,
    data_source: 'csv',
    is_synthetic: false,
    dataset: makeDataset(['2025-12-10', '2025-12-11', '2025-12-12'], [
      '2025-12-10',
      '2025-12-11',
      '2025-12-12',
    ]),
    dataset_id: 'dataset-real',
    days_requested: 3,
    sessions: 3,
    overrides: {},
    base_config: {},
    default_presets: true,
    preset_keys: ['baseline'],
    comparison: [makeRow(0)],
    sample: makeSample(),
    note: 'Los presets no modifican la configuración activa.',
    ...overrides,
  };
}

function makeMonteCarloResponse(overrides: Partial<MonteCarloResponse> = {}): MonteCarloResponse {
  return {
    simulations: 2000,
    horizon_sessions: 60,
    block_sessions: 20,
    risk_per_trade: 250,
    max_loss: 500,
    profit_target: 1000,
    p_max_loss: 0.125,
    p_target: 0.5,
    p_neither: 0.375,
    expected_max_drawdown: 420.5,
    expected_max_drawdown_r: 1.68,
    p95_max_drawdown: 780.25,
    worst_max_drawdown: 950,
    expected_final_pnl: 310.75,
    mean_trades: 42.3,
    sessions: 12,
    trades: 35,
    ...overrides,
  };
}

function makeBacktest(overrides: Partial<BacktestResult> = {}): BacktestResult {
  const metrics = {
    ...makeStats(),
    trades: 2,
    wins: 1,
    losses: 1,
    win_rate: 50,
    profit_factor: 1.5,
    expectancy: 50,
    net_profit: 100,
    max_drawdown_pct: 0.4,
    avg_mfe_r: 1.2,
    avg_mae_r: -0.5,
    max_open_drawdown: 20,
    sharpe: 1.1,
    sortino: 1.4,
    days_traded: 3,
    winning_days: 2,
    losing_days: 1,
  };
  return {
    id: 'bt-1',
    created_ts: 1_700_000_000_000,
    label: 'Backtest',
    data_source: 'synthetic',
    data_quality: 'simulated',
    is_synthetic: true,
    dataset: {
      id: 'dataset-synthetic',
      kind: 'synthetic',
      selection: 'start_date',
      requested_start: '2025-12-01',
      sessions: { count: 3, available: 10, dates: ['2025-12-01', '2025-12-02', '2025-12-03'] },
      selected_range: {
        first_ts: 1,
        last_ts: 2,
        first_et: '2025-12-01 09:00',
        last_et: '2025-12-03 15:59',
      },
      generator: 'synthetic',
      series_mode: 'raw',
      roll_sessions: ['2025-12-02'],
      excluded_sessions: ['2025-12-02'],
      file_hash: 'abcdef1234567890',
    },
    config: { days: 20, risk: { initial_capital: 25_000 } },
    metrics,
    diagnostics: {
      ambiguous_bars: {
        count: 2,
        items: [
          {
            ts: 1_700_000_000,
            direction: 'long',
            open: 100,
            high: 105,
            low: 98,
            close: 104,
            stop: 99,
            target: 103,
            gap_stop: true,
            gap_target: false,
            resolution: 'stop_loss_first',
            trade_id: 't1',
          },
          {
            ts: 1_700_000_060,
            direction: 'short',
            open: 100,
            high: 102,
            low: 96,
            close: 97,
            stop: 101,
            target: 97,
            gap_stop: false,
            gap_target: false,
            resolution: 'stop_loss_first',
          },
        ],
      },
    },
    trades: [makeTrade()],
    equity: [
      { ts: 1_700_000_000, equity: 25_000 },
      { ts: 1_700_100_000, equity: 25_100 },
    ],
    days_detail: [
      { date: '2025-12-01', pnl: 100, trades: 1, equity: 25_100 },
      { date: '2025-12-02', pnl: 0, trades: 1, equity: 25_100 },
    ],
    ...overrides,
  };
}

describe('StatsPage · Monte Carlo', () => {
  beforeEach(() => {
    Object.values(mocks).forEach((value) => {
      if (typeof value === 'function' && 'mockReset' in value) value.mockReset();
    });
    mocks.snap.stats = makeStats({ trades: 2 });
    mocks.stats.mockResolvedValue(mocks.snap.stats);
    mocks.latestBacktest.mockResolvedValue({ result: null });
    mocks.presetCatalog.mockResolvedValue(makeCatalog());
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    mocks.monteCarlo.mockResolvedValue(makeMonteCarloResponse());
    mocks.analytics.mockResolvedValue(makeAnalytics());
  });

  it('runs the simulation with the selected period and clears the result when the period changes', async () => {
    render(<StatsPage />);
    await screen.findByText('Monte Carlo');

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    await waitFor(() =>
      expect(mocks.monteCarlo).toHaveBeenCalledWith({
        risk_per_trade: 250,
        max_loss: 500,
        profit_target: 1000,
        horizon_sessions: 60,
        simulations: 2000,
        period: undefined,
      }),
    );
    expect(await screen.findByText('12.5%')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: '30 días' }));
    expect(screen.queryByText('12.5%')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));
    await waitFor(() =>
      expect(mocks.monteCarlo).toHaveBeenLastCalledWith(
        expect.objectContaining({ period: '30d' }),
      ),
    );
  });

  it('shows the clear Spanish message when there are fewer than 5 sessions', async () => {
    mocks.monteCarlo.mockRejectedValueOnce(
      new Error('Se necesitan al menos 5 sesiones con operaciones cerradas para simular. Hay 2.'),
    );
    render(<StatsPage />);
    await screen.findByText('Monte Carlo');

    fireEvent.click(screen.getByRole('button', { name: /Simular/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Se necesitan al menos 5 sesiones con operaciones cerradas para simular. Hay 2.',
    );
  });
});

describe('StatsPage · backtesting', () => {
  beforeEach(() => {
    Object.values(mocks).forEach((value) => {
      if (typeof value === 'function' && 'mockReset' in value) value.mockReset();
    });
    mocks.snap.stats = makeStats({ trades: 2 });
    mocks.stats.mockResolvedValue(mocks.snap.stats);
    mocks.latestBacktest.mockResolvedValue({ result: null });
    mocks.presetCatalog.mockResolvedValue(makeCatalog());
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    mocks.monteCarlo.mockResolvedValue(makeMonteCarloResponse());
    mocks.analytics.mockResolvedValue(makeAnalytics());
  });

  it('runs a backtest and shows metrics, provenance and ambiguous bars', async () => {
    mocks.backtest.mockResolvedValue(makeBacktest());
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Ejecutar backtest/ }));

    await waitFor(() =>
      expect(mocks.backtest).toHaveBeenCalledWith({
        days: 20,
        compare: false,
        start_date: undefined,
      }),
    );
    expect(await screen.findByText('Informe de velas ambiguas: 2')).toBeInTheDocument();
    expect(screen.getByText('Procedencia del dataset')).toBeInTheDocument();
    expect(screen.getByText('datos sintéticos generados')).toBeInTheDocument();
    expect(screen.getByText(/desde 2025-12-01/)).toBeInTheDocument();
    expect(screen.getByText(/1 roll\(s\)/)).toBeInTheDocument();
    expect(screen.getByText(/1 sesión\(es\) de roll excluida\(s\)/)).toBeInTheDocument();
    expect(screen.getByText(/hash abcdef1234…/)).toBeInTheDocument();
    expect(screen.getByText('Resultado por sesión')).toBeInTheDocument();
    expect(screen.getAllByText('Stop loss primero')).toHaveLength(2);
    expect(screen.getByText('Sí')).toBeInTheDocument();
    expect(screen.getByText('No')).toBeInTheDocument();
    expect(screen.queryByText(/Mostrando las primeras 12/)).not.toBeInTheDocument();
  });

  it('compares variants and shows the variants table', async () => {
    const base = makeBacktest();
    const variants = [
      { ...base, variant: 'a', label: 'Variante A' },
      { ...base, variant: 'b', label: 'Variante B', metrics: { ...base.metrics, trades: 4 } },
    ];
    mocks.backtest.mockResolvedValue({ ...base, variants } as unknown as BacktestResult);
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Comparar 4 variantes/ }));

    await waitFor(() =>
      expect(mocks.backtest).toHaveBeenCalledWith({
        days: 20,
        compare: true,
        start_date: undefined,
      }),
    );
    expect(await screen.findByText('Variante A')).toBeInTheDocument();
    expect(screen.getByText('Variante B')).toBeInTheDocument();
    expect(screen.getByText('Variante')).toBeInTheDocument();
  });

  it('shows the fallback error when the backtest fails without a message', async () => {
    mocks.backtest.mockRejectedValueOnce({});
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Ejecutar backtest/ }));

    expect(await screen.findByText('El backtest falló')).toBeInTheDocument();
  });

  it('normalizes a saved backtest without derived fields and restores its days and start date', async () => {
    const saved = makeBacktest({
      data_source: 'synthetic',
      config: { days: 5 },
      dataset: { id: 'ds', kind: 'synthetic', requested_start: '2025-12-01' },
      trades: [makeTrade({ exit_ts: 1_700_000_000, pnl: 125 })],
    });
    delete (saved as Partial<BacktestResult>).data_quality;
    delete (saved as Partial<BacktestResult>).is_synthetic;
    delete (saved as Partial<BacktestResult>).days_detail;
    mocks.latestBacktest.mockResolvedValue({ result: saved });
    render(<StatsPage />);

    expect(await screen.findByText(/Último backtest guardado/i)).toBeInTheDocument();
    expect(document.querySelector('[data-loaded-backtest="true"]')).toBeInTheDocument();
    expect(await screen.findByDisplayValue('5')).toBeInTheDocument();
    const dates = document.querySelectorAll<HTMLInputElement>('input[type="date"]');
    expect(dates[0].value).toBe('2025-12-01');
  });

  it('ignores an invalid saved days value and a failing latest backtest request', async () => {
    const saved = makeBacktest({ config: { days: 2 } });
    mocks.latestBacktest.mockResolvedValueOnce({ result: saved });
    const { unmount } = render(<StatsPage />);
    expect(await screen.findByText(/Último backtest guardado/i)).toBeInTheDocument();
    expect(screen.getAllByLabelText('Sesiones')[0]).toHaveValue(20);
    unmount();

    mocks.latestBacktest.mockRejectedValueOnce(new Error('sin endpoint'));
    render(<StatsPage />);
    expect(await screen.findByText('Backtest')).toBeInTheDocument();
    expect(screen.queryByText(/Último backtest guardado/i)).not.toBeInTheDocument();
  });
});

describe('StatsPage · tabs and preset search', () => {
  beforeEach(() => {
    Object.values(mocks).forEach((value) => {
      if (typeof value === 'function' && 'mockReset' in value) value.mockReset();
    });
    mocks.snap.stats = makeStats({ trades: 2 });
    mocks.stats.mockResolvedValue(mocks.snap.stats);
    mocks.latestBacktest.mockResolvedValue({ result: null });
    mocks.presetCatalog.mockResolvedValue(makeCatalog());
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    mocks.monteCarlo.mockResolvedValue(makeMonteCarloResponse());
    mocks.analytics.mockResolvedValue(makeAnalytics());
  });

  it('renders the performance, direction, hour and month tabs with data', async () => {
    const stats = makeStats({
      trades: 2,
      wins: 1,
      losses: 1,
      win_rate: 50,
      net_profit: 60,
      daily: [
        { key: '2025-12-01', label: '1 dic', pnl: 100 },
        { key: '2025-12-02', label: '2 dic', pnl: -40 },
      ],
      by_weekday: [{ key: 1, label: 'Lun', trades: 1, pnl: 100, wins: 1 }],
      by_signal: [{ key: 'ORB', label: 'ORB', trades: 1, pnl: 100, wins: 1, win_rate: 100 }],
      by_direction: [{ key: 'long', label: 'Larga', trades: 1, pnl: 100, wins: 1, win_rate: 100 }],
      by_hour: [{ key: 9, label: '09', trades: 1, pnl: 100, wins: 1, win_rate: 100 }],
      monthly: [
        { key: '2025-12', label: 'dic 2025', trades: 1, pnl: 100, wins: 1, win_rate: 100 },
      ],
      by_day: [{ date: '2025-12-01', trades: 1, pnl: 100, wins: 1, win_rate: 100 }],
    });
    mocks.snap.stats = stats;
    mocks.stats.mockResolvedValue(stats);
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: 'Rendimiento' }));
    expect(screen.getByText('Resultado diario')).toBeInTheDocument();
    expect(screen.getByText('Resultado semanal')).toBeInTheDocument();
    expect(screen.getByText('Resultados por día de la semana')).toBeInTheDocument();
    expect(screen.getByText('Tipos de señal')).toBeInTheDocument();
    expect(screen.getByText('Mejor racha ganadora')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Por dirección' }));
    expect(screen.getByText('Resultado por dirección')).toBeInTheDocument();
    expect(screen.getAllByText('Larga').length).toBeGreaterThan(0);
    expect(screen.getByText('Distribución de P&L')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Por hora' }));
    expect(screen.getByText('P&L por hora (ET)')).toBeInTheDocument();
    expect(screen.getByText('Detalle por hora')).toBeInTheDocument();
    expect(screen.getAllByText('09').length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole('button', { name: 'Por mes' }));
    expect(screen.getByText('Resultado mensual')).toBeInTheDocument();
    expect(screen.getByText('dic 2025')).toBeInTheDocument();
    expect(screen.getByText('Calendario de resultados')).toBeInTheDocument();
  });

  it('reports when no earlier window has activity and when the search fails without a message', async () => {
    const sessions = ['2025-12-10', '2025-12-11', '2025-12-12', '2025-12-15', '2025-12-16'];
    const noTrades = makePresetResponse({
      dataset: makeDataset(sessions, sessions.slice(-3)),
      sample: makeSample({ status: 'no_trades', active_presets: 0 }),
    });
    mocks.presets.mockResolvedValue(noTrades);
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Comparar presets/i }));
    await screen.findByRole('region', { name: /Tabla de presets|Presets table/ });
    fireEvent.click(screen.getByRole('button', { name: /Buscar ventana con actividad/i }));

    expect(
      await screen.findByText('Sin actividad en las 2 ventanas anteriores probadas.'),
    ).toBeInTheDocument();

    mocks.presets.mockRejectedValueOnce({});
    fireEvent.click(screen.getByRole('button', { name: /Buscar ventana con actividad/i }));
    expect(await screen.findByText('La búsqueda de ventana falló')).toBeInTheDocument();
  });

  it('traduce el mensaje de búsqueda de ventana al cambiar de idioma', async () => {
    window.localStorage.clear();
    const sessions = ['2025-12-10', '2025-12-11', '2025-12-12', '2025-12-15', '2025-12-16'];
    const noTrades = makePresetResponse({
      dataset: makeDataset(sessions, sessions.slice(-3)),
      sample: makeSample({ status: 'no_trades', active_presets: 0 }),
    });
    mocks.presets.mockResolvedValue(noTrades);
    render(
      <I18nProvider>
        <LanguageSwitch />
        <StatsPage />
      </I18nProvider>,
    );
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Comparar presets/i }));
    await screen.findByRole('region', { name: /Tabla de presets|Presets table/ });
    fireEvent.click(screen.getByRole('button', { name: /Buscar ventana con actividad/i }));

    expect(
      await screen.findByText('Sin actividad en las 2 ventanas anteriores probadas.'),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('No activity in the 2 previous windows tested.')).toBeInTheDocument();
    window.localStorage.clear();
  });

  it('shows the synthetic preset warning and the dataset path fallback', async () => {
    mocks.presets.mockResolvedValue(
      makePresetResponse({
        data_source: 'synthetic',
        is_synthetic: true,
        dataset: {
          id: 'dataset-synthetic',
          kind: 'synthetic',
          path: 'data/synthetic.csv',
          selected_range: {
            first_ts: 1,
            last_ts: 2,
            first_et: '2025-12-01 09:00',
            last_et: '2025-12-03 15:59',
          },
        },
      }),
    );
    render(<StatsPage />);
    await screen.findByText('Backtest');

    fireEvent.click(screen.getByRole('button', { name: /Comparar presets/i }));
    await screen.findByRole('region', { name: /Tabla de presets|Presets table/ });

    expect(screen.getByText('datos sintéticos')).toBeInTheDocument();
    expect(screen.getByText(/sintético · data\/synthetic\.csv/)).toBeInTheDocument();
  });
});
