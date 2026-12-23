import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeStats, makeTrade, makeWeeklyReview } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import HistoryPage from './HistoryPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  stats: vi.fn(),
  exportTrades: vi.fn(),
  weeklyReview: vi.fn(),
  updateJournal: vi.fn(),
  saveBlob: vi.fn(),
  act: vi.fn((fn: () => Promise<unknown>) => fn()),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: {
    trades: mocks.trades,
    stats: mocks.stats,
    exportTrades: mocks.exportTrades,
    weeklyReview: mocks.weeklyReview,
    updateJournal: mocks.updateJournal,
  },
  saveBlob: mocks.saveBlob,
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap, act: mocks.act }),
}));

mocks.snap = makeSnapshot();

function readBlob(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(blob);
  });
}

describe('HistoryPage', () => {
  beforeEach(() => {
    mocks.trades.mockReset();
    mocks.stats.mockReset();
    mocks.exportTrades.mockReset();
    mocks.weeklyReview.mockReset();
    mocks.updateJournal.mockReset();
    mocks.saveBlob.mockReset();
    mocks.stats.mockResolvedValue(makeStats());
    mocks.exportTrades.mockResolvedValue(new Blob(['a,b']));
    mocks.trades.mockResolvedValue({
      items: [makeTrade()],
      total: 1,
      limit: 25,
      offset: 0,
    });
    mocks.weeklyReview.mockResolvedValue(makeWeeklyReview());
  });

  it('loads trades with the default filters', async () => {
    render(<HistoryPage />);

    expect(await screen.findByText('+$200.00')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 25, offset: 0 });
    expect(screen.getByText('1 operaciones')).toBeInTheDocument();
    expect(screen.getByText('Mostrando 1–1 de 1')).toBeInTheDocument();
    expect(screen.getByRole('cell', { name: 'ORB' })).toBeInTheDocument();
    expect(screen.getByText('Take profit')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Quitar filtros' })).not.toBeInTheDocument();
  });

  it('applies filters, resets the page and clears them', async () => {
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'long' } });

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        direction: 'long',
        limit: 25,
        offset: 0,
      }),
    );
    fireEvent.click(screen.getByRole('button', { name: /Exportar CSV/ }));
    await waitFor(() =>
      expect(mocks.exportTrades).toHaveBeenCalledWith({ period: 'all', direction: 'long' }),
    );
    expect(mocks.saveBlob).toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: 'Quitar filtros' }));

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 0 }),
    );
    expect(screen.queryByRole('button', { name: 'Quitar filtros' })).not.toBeInTheDocument();
  });

  it('exports a self-contained HTML report with the current filters', async () => {
    mocks.stats.mockResolvedValue(
      makeStats({
        trades: 1,
        wins: 1,
        win_rate: 100,
        profit_factor: null,
        expectancy: 200,
        net_profit: 200,
        avg_r: 2,
        total_r: 2,
        equity_curve: [
          { ts: 1_700_000_000, equity: 25_000 },
          { ts: 1_700_000_600, equity: 25_200 },
        ],
      }),
    );
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'long' } });
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        direction: 'long',
        limit: 25,
        offset: 0,
      }),
    );
    fireEvent.click(screen.getByRole('button', { name: /Exportar informe/i }));

    await waitFor(() => expect(mocks.saveBlob).toHaveBeenCalledTimes(1));
    expect(mocks.stats).toHaveBeenCalledWith(undefined);
    expect(mocks.trades).toHaveBeenLastCalledWith({
      period: 'all',
      direction: 'long',
      limit: 500,
      offset: 0,
    });
    const [blob, filename] = mocks.saveBlob.mock.calls[0];
    expect(filename).toMatch(/^informe_yedbot_\d{4}-\d{2}-\d{2}\.html$/);
    const html = await readBlob(blob as Blob);
    expect(html).toContain('Informe de rendimiento');
    expect(html).toContain('100.0%');
    expect(html).toContain('+$200.00');
    expect(html).toContain('Periodo: Todo el historial');
    expect(html).toContain('Lista filtrada: Largas');
    expect(html).toContain('<svg');
  });

  it('paginates through results', async () => {
    mocks.trades.mockResolvedValue({
      items: [makeTrade(), makeTrade({ id: 'trade-2', pnl: -50, exit_reason: 'stop_loss' })],
      total: 60,
      limit: 25,
      offset: 0,
    });
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    expect(screen.getByText('Página 1 / 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Anterior/ })).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: /Siguiente/ }));

    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 25 }),
    );
    expect(screen.getByText('Página 2 / 3')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'short' } });
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({
        period: 'all',
        direction: 'short',
        limit: 25,
        offset: 0,
      }),
    );
    expect(screen.getByText('Página 1 / 3')).toBeInTheDocument();
  });

  it('filters by period and resets to all history', async () => {
    render(<HistoryPage />);
    await screen.findByText('+$200.00');

    fireEvent.change(screen.getByLabelText('Periodo'), { target: { value: '30d' } });
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: '30d', limit: 25, offset: 0 }),
    );
    expect(screen.getByRole('button', { name: 'Quitar filtros' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Quitar filtros' }));
    await waitFor(() =>
      expect(mocks.trades).toHaveBeenLastCalledWith({ period: 'all', limit: 25, offset: 0 }),
    );
  });

  it('translates the entry reason and journal error in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.trades.mockResolvedValue({
      items: [
        makeTrade({
          entry_reason:
            'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · retesteo de 50% del Opening Range 21450.00',
        }),
      ],
      total: 1,
      limit: 25,
      offset: 0,
    });
    mocks.updateJournal.mockRejectedValueOnce(new Error('Operación no encontrada'));
    render(
      <I18nProvider>
        <HistoryPage />
      </I18nProvider>,
    );
    const pnl = await screen.findByText('+$200.00');
    fireEvent.click(pnl.closest('tr')!);

    expect(
      screen.getByText(
        'Breakout bullish of ORH 21500.00 confirmed by 15m close · retest of 50% of the Opening Range 21450.00',
      ),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Save journal' }));
    expect(await screen.findByText('Trade not found')).toBeInTheDocument();
  });

  it('opens the trade detail modal', async () => {
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');

    fireEvent.click(pnl.closest('tr')!);

    expect(screen.getByText('Detalle de la operación')).toBeInTheDocument();
    expect(screen.getByText('Ruptura del ORH con SMT')).toBeInTheDocument();
    expect(screen.getByText(/Take profit \(take_profit\)/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    expect(screen.queryByText('Detalle de la operación')).not.toBeInTheDocument();
  });

  it('uses the theme text color for the entry and exit reasons in the detail modal', async () => {
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');

    fireEvent.click(pnl.closest('tr')!);

    expect(screen.getByText('Ruptura del ORH con SMT').style.color).toBe('var(--text-2)');
    expect(screen.getByText(/Take profit \(take_profit\)/).style.color).toBe('var(--text-2)');
  });

  it('shows an empty state when there are no trades', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 25, offset: 0 });
    render(<HistoryPage />);

    expect(await screen.findByText('Sin operaciones en el periodo')).toBeInTheDocument();
    expect(screen.getByText('Mostrando 0–0 de 0')).toBeInTheDocument();
  });

  it('shows the weekly summary with metrics and R histogram', async () => {
    render(<HistoryPage />);

    expect(await screen.findByText('Resumen semanal')).toBeInTheDocument();
    expect(screen.getByText('Semana del 2026-12-21 al 2026-12-27')).toBeInTheDocument();
    expect(screen.getByText('+$25.00')).toBeInTheDocument();
    expect(screen.getByText('0.33 R por operación')).toBeInTheDocument();
    expect(screen.getByText('66.7%')).toBeInTheDocument();
    expect(screen.getByText('1.80')).toBeInTheDocument();
    expect(screen.getByText('0.20%')).toBeInTheDocument();
    expect(screen.getByText('Histograma de R')).toBeInTheDocument();
    expect(screen.getByText('<=-1R')).toBeInTheDocument();
    expect(screen.getByText('>=3R')).toBeInTheDocument();
    expect(mocks.weeklyReview).toHaveBeenCalledTimes(1);
  });

  it('shows existing notes, tags and R-multiple in the detail modal', async () => {
    mocks.trades.mockResolvedValue({
      items: [
        makeTrade({
          notes: 'Entrada limpia',
          tags: ['objetivo', 'limpio'],
          screenshot: 'https://example.com/trade.png',
        }),
      ],
      total: 1,
      limit: 25,
      offset: 0,
    });
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');

    expect(screen.getByText('objetivo')).toBeInTheDocument();
    expect(screen.getByText('Nota')).toBeInTheDocument();
    fireEvent.click(pnl.closest('tr')!);

    expect(screen.getByLabelText('Notas')).toHaveValue('Entrada limpia');
    expect(screen.getByLabelText('Etiquetas')).toHaveValue('objetivo, limpio');
    expect(screen.getByLabelText('Captura (ruta o URL)')).toHaveValue('https://example.com/trade.png');
    expect(screen.getByText('2.00 R')).toBeInTheDocument();
  });

  it('saves notes, tags and screenshot from the detail modal', async () => {
    const updated = makeTrade({
      notes: 'Salida antes de tiempo',
      tags: ['error', 'noticia'],
      screenshot: 'capturas/trade.png',
    });
    mocks.updateJournal.mockResolvedValue(updated);
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');
    fireEvent.click(pnl.closest('tr')!);

    fireEvent.change(screen.getByLabelText('Notas'), {
      target: { value: 'Salida antes de tiempo' },
    });
    fireEvent.change(screen.getByLabelText('Etiquetas'), {
      target: { value: 'error, noticia' },
    });
    fireEvent.change(screen.getByLabelText('Captura (ruta o URL)'), {
      target: { value: 'capturas/trade.png' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Guardar diario' }));

    await waitFor(() =>
      expect(mocks.updateJournal).toHaveBeenCalledWith('trade-1', {
        notes: 'Salida antes de tiempo',
        tags: ['error', 'noticia'],
        screenshot: 'capturas/trade.png',
      }),
    );
    expect(await screen.findByText('Diario guardado.')).toBeInTheDocument();
    expect(screen.getByText('Captura actual: capturas/trade.png')).toBeInTheDocument();
  });

  it('shows an error when saving the journal fails', async () => {
    mocks.updateJournal.mockRejectedValue(new Error('No se pudo guardar'));
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');
    fireEvent.click(pnl.closest('tr')!);

    fireEvent.click(screen.getByRole('button', { name: 'Guardar diario' }));

    expect(await screen.findByText('No se pudo guardar')).toBeInTheDocument();
  });

  it('opens the detail with the keyboard and closes it with Escape', async () => {
    render(<HistoryPage />);
    const pnl = await screen.findByText('+$200.00');
    const row = pnl.closest('tr')!;
    expect(row).toHaveAttribute('tabindex', '0');

    row.focus();
    fireEvent.keyDown(row, { key: 'Enter' });
    expect(screen.getByText('Detalle de la operación')).toBeInTheDocument();

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByText('Detalle de la operación')).not.toBeInTheDocument();
  });

  it('updates the journal error when the language changes', async () => {
    window.localStorage.clear();
    mocks.updateJournal.mockRejectedValueOnce(new Error(''));
    render(
      <I18nProvider>
        <LanguageSwitch />
        <HistoryPage />
      </I18nProvider>,
    );
    const pnl = await screen.findByText('+$200.00');
    fireEvent.click(pnl.closest('tr')!);
    fireEvent.click(screen.getByRole('button', { name: 'Guardar diario' }));
    expect(await screen.findByText('No se pudo guardar el diario')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Could not save the journal')).toBeInTheDocument();
    window.localStorage.clear();
  });
});
