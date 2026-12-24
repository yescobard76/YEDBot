import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats, makeTrade } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import type { Trade } from '../types';
import ReportPage from './ReportPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  saveBlob: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: { trades: mocks.trades },
  saveBlob: mocks.saveBlob,
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

function ts(iso: string): number {
  return Math.floor(Date.parse(iso) / 1000);
}

const TRADE_WIN = makeTrade({
  id: 't1',
  entry_ts: ts('2026-12-10T14:30:00Z'),
  exit_ts: ts('2026-12-10T15:00:00Z'),
  pnl: 200,
  fees: 2,
  r_multiple: 2,
  direction: 'long',
  exit_reason: 'take_profit',
});

const TRADE_LOSS = makeTrade({
  id: 't2',
  entry_ts: ts('2026-12-12T15:30:00Z'),
  exit_ts: ts('2026-12-12T16:00:00Z'),
  pnl: -50,
  fees: 1.5,
  r_multiple: -1,
  direction: 'short',
  exit_reason: 'stop_loss',
});

const TRADE_LAST = makeTrade({
  id: 't3',
  entry_ts: ts('2026-12-15T16:30:00Z'),
  exit_ts: ts('2026-12-15T17:00:00Z'),
  pnl: 100,
  fees: 2.5,
  r_multiple: 1,
  direction: 'long',
  exit_reason: 'session_close',
});

const TRADE_NOVEMBER = makeTrade({
  id: 't4',
  entry_ts: ts('2026-11-20T14:30:00Z'),
  exit_ts: ts('2026-11-20T15:00:00Z'),
  pnl: 500,
  fees: 2,
  r_multiple: 3,
  direction: 'long',
  exit_reason: 'take_profit',
});

const ALL_TRADES: Trade[] = [TRADE_WIN, TRADE_LOSS, TRADE_LAST, TRADE_NOVEMBER];

function filterTrades(params: Record<string, string | number>) {
  const from = typeof params.date_from === 'string' ? params.date_from : null;
  const to = typeof params.date_to === 'string' ? params.date_to : null;
  const items = ALL_TRADES.filter((trade) => {
    const day = new Date(trade.exit_ts * 1000).toLocaleDateString('en-CA', {
      timeZone: 'America/New_York',
    });
    if (from && day < from) return false;
    if (to && day > to) return false;
    return true;
  });
  return { items, total: items.length, limit: params.limit, offset: params.offset };
}

function readBlobBytes(blob: Blob): Promise<Uint8Array> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(new Uint8Array(reader.result as ArrayBuffer));
    reader.onerror = () => reject(reader.error);
    reader.readAsArrayBuffer(blob);
  });
}

function metricValue(label: string): string {
  const labelNode = screen.getByText(label, { selector: '.metric-label' });
  const value = labelNode.parentElement?.querySelector('.metric-value');
  return value?.textContent ?? '';
}

function renderPage() {
  return render(
    <I18nProvider>
      <ReportPage />
    </I18nProvider>,
  );
}

let printMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  window.localStorage.clear();
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-12-24T15:00:00Z'));
  mocks.trades.mockReset();
  mocks.saveBlob.mockReset();
  mocks.snap = makeSnapshot({
    stats: makeStats({ trades: 4, equity_curve: [] }),
  });
  mocks.trades.mockImplementation(async (params: Record<string, string | number>) => filterTrades(params));
  printMock = vi.fn();
  Object.defineProperty(window, 'print', { value: printMock, configurable: true, writable: true });
});

afterEach(() => {
  vi.useRealTimers();
  document.body.classList.remove('report-page-active');
});

describe('ReportPage', () => {
  it('shows the empty state, the period range and disables CSV when there are no trades', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    const { unmount } = renderPage();

    expect(await screen.findByText('Aún no hay operaciones en este periodo')).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1, name: 'Reporte' })).toBeInTheDocument();
    expect(screen.getByText('Cómo va el bot en el periodo que elijas.')).toBeInTheDocument();
    expect(screen.getByTestId('report-range')).toHaveTextContent('2026-12-01 → 2026-12-24 (ET)');
    expect(screen.getByText('YEDTradingBot · MNQ · Paper trading')).toBeInTheDocument();
    expect(screen.getByText('Generado 2026-12-24 10:00:00 ET')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Descargar CSV' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Imprimir / PDF' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Este mes' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Mes pasado' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('button', { name: 'Últimos 3 meses' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Todo' })).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({
      period: 'all',
      date_from: '2026-12-01',
      date_to: '2026-12-24',
      limit: 500,
      offset: 0,
    });
    expect(document.body.classList.contains('report-page-active')).toBe(true);
    unmount();
    expect(document.body.classList.contains('report-page-active')).toBe(false);
  });

  it('shows the summary, equity curve and trades table for the period', async () => {
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Operaciones del periodo' })).toBeInTheDocument();
    expect(metricValue('Operaciones')).toBe('3');
    expect(metricValue('Ganadoras')).toBe('2');
    expect(metricValue('Perdedoras')).toBe('1');
    expect(metricValue('Win rate')).toBe('66.7%');
    expect(metricValue('Profit factor')).toBe('6.00');
    expect(metricValue('P&L neto')).toBe('+$250.00');
    expect(metricValue('Comisiones')).toBe('$6.00');
    expect(metricValue('Max drawdown')).toBe('0.20%');
    expect(metricValue('Ganancia media')).toBe('+$150.00');
    expect(metricValue('Pérdida media')).toBe('-$50.00');
    expect(metricValue('Mejor operación')).toBe('+$200.00');
    expect(metricValue('Peor operación')).toBe('-$50.00');

    const chart = screen.getByRole('img', {
      name: 'Curva de equity: inicio $25,000.00, final $25,250.00, 3 operaciones',
    });
    expect(chart).toBeInTheDocument();
    expect(screen.getByText('Inicio: $25,000.00')).toBeInTheDocument();
    expect(screen.getByText('Final: $25,250.00')).toBeInTheDocument();
    expect(screen.getByText('Máximo: $25,250.00')).toBeInTheDocument();
    expect(screen.getByText('Mínimo: $25,000.00')).toBeInTheDocument();

    const region = screen.getByRole('region', { name: 'Tabla de operaciones del periodo' });
    const rows = within(region).getAllByRole('row');
    expect(rows).toHaveLength(4);
    expect(within(rows[1]).getByText('2026-12-15')).toBeInTheDocument();
    expect(within(rows[1]).getByText('12:00:00')).toBeInTheDocument();
    expect(within(rows[1]).getByText('+$100.00')).toBeInTheDocument();
    expect(within(rows[1]).getByText('Larga')).toBeInTheDocument();
    expect(within(rows[1]).getByText('Cierre de sesión')).toBeInTheDocument();
    expect(within(rows[2]).getByText('2026-12-12')).toBeInTheDocument();
    expect(within(rows[2]).getByText('-$50.00')).toBeInTheDocument();
    expect(within(rows[2]).getByText('Corta')).toBeInTheDocument();
    expect(within(rows[2]).getByText('Stop loss')).toBeInTheDocument();
    expect(within(rows[3]).getByText('2026-12-10')).toBeInTheDocument();
    expect(within(rows[3]).getByText('+$200.00')).toBeInTheDocument();
    expect(within(rows[3]).getByText('Take profit')).toBeInTheDocument();
  });

  it('switches periods and asks the API for the right ET dates', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Operaciones del periodo' });

    fireEvent.click(screen.getByRole('button', { name: 'Mes pasado' }));
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        date_from: '2026-11-01',
        date_to: '2026-11-30',
        limit: 500,
        offset: 0,
      }),
    );
    expect(await screen.findByText('2026-11-01 → 2026-11-30 (ET)')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Mes pasado' })).toHaveAttribute('aria-pressed', 'true');
    expect(metricValue('Operaciones')).toBe('1');
    expect(metricValue('Profit factor')).toBe('∞');
    expect(metricValue('Pérdida media')).toBe('—');
    expect(metricValue('P&L neto')).toBe('+$500.00');

    fireEvent.click(screen.getByRole('button', { name: 'Últimos 3 meses' }));
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        date_from: '2026-10-01',
        date_to: '2026-12-24',
        limit: 500,
        offset: 0,
      }),
    );
    expect(await screen.findByText('2026-10-01 → 2026-12-24 (ET)')).toBeInTheDocument();
    expect(metricValue('Operaciones')).toBe('4');
    expect(metricValue('P&L neto')).toBe('+$750.00');

    fireEvent.click(screen.getByRole('button', { name: 'Todo' }));
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        limit: 500,
        offset: 0,
      }),
    );
    expect(await screen.findByText('2026-11-20 → 2026-12-15 (ET)')).toBeInTheDocument();
    expect(metricValue('Operaciones')).toBe('4');
  });

  it('starts the curve at the equity before the period', async () => {
    mocks.snap = makeSnapshot({
      stats: makeStats({
        trades: 4,
        equity_curve: [{ ts: ts('2026-11-30T15:00:00Z'), equity: 26_000 }],
      }),
    });
    renderPage();

    expect(
      await screen.findByRole('img', {
        name: 'Curva de equity: inicio $26,000.00, final $26,250.00, 3 operaciones',
      }),
    ).toBeInTheDocument();
    expect(metricValue('Max drawdown')).toBe('0.19%');
  });

  it('downloads the period trades as a CSV with BOM and semicolons', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Operaciones del periodo' });

    fireEvent.click(screen.getByRole('button', { name: 'Descargar CSV' }));
    expect(mocks.saveBlob).toHaveBeenCalledTimes(1);
    const [blob, filename] = mocks.saveBlob.mock.calls[0];
    expect(filename).toBe('yedbot_operaciones_2026-12-24.csv');
    const bytes = await readBlobBytes(blob as Blob);
    expect(Array.from(bytes.slice(0, 3))).toEqual([0xef, 0xbb, 0xbf]);
    const text = new TextDecoder('utf-8').decode(bytes).replace(/^\uFEFF/, '');
    const lines = text.split('\r\n');
    expect(lines[0]).toContain('Fecha;Hora;Instrumento;Direccion;Cantidad;Entrada;Salida;');
    expect(lines[0]).toContain('ResultadoUSD;Comisiones;R;DuracionSeg;');
    expect(lines).toHaveLength(5);
    expect(lines[1]).toContain('2026-12-10;10:00:00;MNQ;Larga;1;');
    expect(lines[1]).toContain(';200.00;2.00;2.00;600;');
    expect(lines[2]).toContain('2026-12-12;11:00:00;MNQ;Corta;1;');
    expect(lines[2]).toContain(';-50.00;1.50;-1.00;600;');
    expect(lines[3]).toContain('2026-12-15;12:00:00;MNQ;Larga;1;');
    expect(lines[3]).toContain(';100.00;2.50;1.00;600;');
  });

  it('prints the report with the browser print dialog', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Operaciones del periodo' });

    fireEvent.click(screen.getByRole('button', { name: 'Imprimir / PDF' }));
    expect(printMock).toHaveBeenCalledTimes(1);
  });

  it('shows the error state and retries', async () => {
    mocks.trades.mockRejectedValueOnce(new Error('Sin conexión'));
    renderPage();

    expect(await screen.findByText('No se pudo cargar el reporte')).toBeInTheDocument();
    expect(screen.getByText('Sin conexión')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Imprimir / PDF' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Descargar CSV' })).toBeDisabled();

    mocks.trades.mockResolvedValueOnce({ items: [], total: 0, limit: 500, offset: 0 });
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByText('Aún no hay operaciones en este periodo')).toBeInTheDocument();
  });

  it('notes when the loaded trade list is truncated', async () => {
    mocks.trades.mockResolvedValueOnce({
      items: [TRADE_WIN, TRADE_LOSS],
      total: 3,
      limit: 500,
      offset: 0,
    });
    renderPage();

    expect(
      await screen.findByText('Se muestran las 2 operaciones más recientes de 3.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Las métricas usan las operaciones cargadas.')).toBeInTheDocument();
    expect(metricValue('Operaciones')).toBe('2');
  });

  it('renders in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderPage();

    expect(await screen.findByRole('heading', { level: 1, name: 'Report' })).toBeInTheDocument();
    expect(screen.getByText('How the bot is doing in the period you pick.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Print / PDF' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Download CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'This month' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Last month' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Last 3 months' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'All' })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: 'Trades in the period' })).toBeInTheDocument();
    expect(screen.getByText('Closed in the period')).toBeInTheDocument();
    expect(screen.getByText('Winners / total')).toBeInTheDocument();
    expect(screen.getByText('After commissions')).toBeInTheDocument();
    expect(screen.getByText('Best trade')).toBeInTheDocument();
    expect(screen.getByText('Worst trade')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Date and time (ET)' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Instrument' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Result' })).toBeInTheDocument();
    expect(screen.getAllByText('Long').length).toBeGreaterThan(0);
    expect(screen.getByText('Short')).toBeInTheDocument();
    expect(screen.getByText('Session close')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Download CSV' }));
    expect(mocks.saveBlob.mock.calls[0][1]).toBe('yedbot_trades_2026-12-24.csv');
  });
});
