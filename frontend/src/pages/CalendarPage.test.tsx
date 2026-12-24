import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeTrade } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { NAVIGATE_EVENT } from '../navigation';
import type { Trade } from '../types';
import CalendarPage from './CalendarPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: { trades: mocks.trades },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

function ts(iso: string): number {
  return Math.floor(Date.parse(iso) / 1000);
}

const TRADE_WIN = makeTrade({
  id: 't1',
  exit_ts: ts('2026-12-01T15:00:00Z'),
  pnl: 120,
  r_multiple: 2,
  direction: 'long',
});

const TRADE_LOSS = makeTrade({
  id: 't2',
  exit_ts: ts('2026-12-01T16:30:00Z'),
  pnl: -45,
  r_multiple: -1,
  direction: 'short',
});

const TRADE_NEXT_DAY = makeTrade({
  id: 't3',
  exit_ts: ts('2026-12-02T15:00:00Z'),
  pnl: -30,
  r_multiple: -1,
  direction: 'short',
});

const TRADE_NOVEMBER = makeTrade({
  id: 't4',
  exit_ts: ts('2026-11-20T15:00:00Z'),
  pnl: 10,
  r_multiple: 0.5,
  direction: 'long',
});

const TRADES: Trade[] = [TRADE_WIN, TRADE_LOSS, TRADE_NEXT_DAY, TRADE_NOVEMBER];

function renderPage() {
  return render(
    <I18nProvider>
      <CalendarPage />
    </I18nProvider>,
  );
}

function cell(date: string): HTMLElement {
  const node = document.querySelector<HTMLElement>(`[data-date="${date}"]`);
  if (!node) throw new Error(`No existe la celda ${date}`);
  return node;
}

function dayButton(date: string): HTMLElement {
  return within(cell(date)).getByRole('button');
}

beforeEach(() => {
  window.localStorage.clear();
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-12-23T15:00:00Z'));
  mocks.trades.mockReset();
  mocks.snap = makeSnapshot();
  mocks.trades.mockResolvedValue({ items: TRADES, total: TRADES.length, limit: 500, offset: 0 });
});

afterEach(() => {
  vi.useRealTimers();
});

describe('CalendarPage', () => {
  it('shows the current month empty when there are no closed trades', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    renderPage();

    expect(await screen.findByTestId('calendar-month')).toHaveTextContent('Diciembre de 2026');
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 500 });
    expect(screen.getByRole('heading', { level: 1, name: 'Calendario' })).toBeInTheDocument();
    expect(
      screen.getByText('Resultados por día: P&L neto y operaciones cerradas.'),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        'Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones.',
      ),
    ).toBeInTheDocument();
    expect(screen.getByTestId('calendar-total')).toHaveTextContent('$0.00');
    expect(screen.getByTestId('calendar-best')).toHaveTextContent('—');
    expect(screen.getByTestId('calendar-worst')).toHaveTextContent('—');
    expect(screen.getByTestId('calendar-green-days')).toHaveTextContent('0');
    expect(screen.getByTestId('calendar-red-days')).toHaveTextContent('0');
    expect(screen.getByTestId('calendar-trading-days')).toHaveTextContent('0');

    const table = screen.getByRole('table', { name: 'Calendario de resultados' });
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((node) => node.textContent),
    ).toEqual(['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom', 'Semana']);
    expect(within(table).getAllByRole('button')).toHaveLength(31);

    const today = dayButton('2026-12-23');
    expect(today).toHaveAttribute('aria-current', 'date');
    expect(today).toHaveAttribute('data-tone', 'empty');
    expect(today).toHaveAccessibleName(/Sin operaciones/);
    expect(cell('2026-12-23')).not.toHaveAttribute('data-pnl');

    expect(
      screen.getByText('Haz clic en un día del calendario para ver sus operaciones.'),
    ).toBeInTheDocument();
    fireEvent.click(today);
    expect(screen.getByText('Sin operaciones ese día.')).toBeInTheDocument();
    expect(today).toHaveAttribute('aria-pressed', 'true');
  });

  it('paints daily P&L, trade counts, weekly totals and the month summary', async () => {
    renderPage();
    await screen.findByTestId('calendar-month');

    expect(screen.getByTestId('calendar-month')).toHaveTextContent('Diciembre de 2026');
    expect(screen.getByText('4 operaciones')).toBeInTheDocument();

    const first = cell('2026-12-01');
    expect(first).toHaveTextContent('+$75.00');
    expect(first).toHaveTextContent('2 ops');
    expect(first).toHaveAttribute('data-pnl', '75');
    expect(dayButton('2026-12-01')).toHaveAttribute('data-tone', 'pos');
    expect(dayButton('2026-12-01')).toHaveAttribute('data-level', '4');
    expect(dayButton('2026-12-01')).toHaveAccessibleName(/1 dic 2026/);
    expect(dayButton('2026-12-01')).toHaveAccessibleName(/\+\$75\.00/);
    expect(dayButton('2026-12-01')).toHaveAccessibleName(/2 operaciones/);

    const second = cell('2026-12-02');
    expect(second).toHaveTextContent('-$30.00');
    expect(second).toHaveTextContent('1 ops');
    expect(dayButton('2026-12-02')).toHaveAttribute('data-tone', 'neg');
    expect(dayButton('2026-12-02')).toHaveAttribute('data-level', '2');

    const idle = cell('2026-12-03');
    expect(idle).not.toHaveAttribute('data-pnl');
    expect(idle).not.toHaveTextContent('$');
    expect(dayButton('2026-12-03')).toHaveAttribute('data-tone', 'empty');

    const firstWeek = document.querySelector<HTMLElement>('[data-week-start="2026-11-30"]')!;
    expect(firstWeek).toHaveTextContent('+$45.00');
    expect(firstWeek).toHaveTextContent('3 ops');
    const secondWeek = document.querySelector<HTMLElement>('[data-week-start="2026-12-07"]')!;
    expect(secondWeek).toHaveTextContent('—');

    expect(screen.getByTestId('calendar-total')).toHaveTextContent('+$45.00');
    expect(screen.getByTestId('calendar-best')).toHaveTextContent('1 dic · +$75.00');
    expect(screen.getByTestId('calendar-worst')).toHaveTextContent('2 dic · -$30.00');
    expect(screen.getByTestId('calendar-green-days')).toHaveTextContent('1');
    expect(screen.getByTestId('calendar-red-days')).toHaveTextContent('1');
    expect(screen.getByTestId('calendar-trading-days')).toHaveTextContent('2');
  });

  it('shows the selected day trades and links each one to Replay', async () => {
    const events: Array<Record<string, unknown>> = [];
    const listener = (event: Event) => events.push((event as CustomEvent).detail);
    window.addEventListener(NAVIGATE_EVENT, listener);
    renderPage();
    await screen.findByTestId('calendar-month');

    fireEvent.click(dayButton('2026-12-01'));

    expect(
      screen.getByRole('heading', { level: 2, name: 'Martes, 1 de diciembre de 2026' }),
    ).toBeInTheDocument();
    expect(screen.getByText('2 operaciones · +$75.00')).toBeInTheDocument();

    const region = screen.getByRole('region', { name: 'Operaciones del día' });
    const table = within(region).getByRole('table');
    const rows = within(table).getAllByRole('row');
    expect(rows).toHaveLength(3);
    expect(rows[1]).toHaveTextContent('10:00');
    expect(rows[1]).toHaveTextContent('Larga');
    expect(rows[1]).toHaveTextContent('+$120.00');
    expect(rows[1]).toHaveTextContent('2.00 R');
    expect(rows[2]).toHaveTextContent('11:30');
    expect(rows[2]).toHaveTextContent('Corta');
    expect(rows[2]).toHaveTextContent('-$45.00');
    expect(rows[2]).toHaveTextContent('-1.00 R');

    const replayButtons = within(table).getAllByRole('button', { name: 'Ver en Repetición' });
    expect(replayButtons).toHaveLength(2);
    fireEvent.click(replayButtons[0]);
    expect(events).toEqual([{ page: 'repeticion', tradeId: 't1' }]);
    window.removeEventListener(NAVIGATE_EVENT, listener);
  });

  it('navigates months, clears the selection and returns to today', async () => {
    renderPage();
    await screen.findByTestId('calendar-month');

    fireEvent.click(dayButton('2026-12-01'));
    expect(screen.getByRole('region', { name: 'Operaciones del día' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Mes anterior' }));
    expect(screen.getByTestId('calendar-month')).toHaveTextContent('Noviembre de 2026');
    expect(document.querySelector('[data-date="2026-12-01"]')).not.toBeInTheDocument();
    expect(screen.getByTestId('calendar-total')).toHaveTextContent('+$10.00');
    expect(screen.getByTestId('calendar-best')).toHaveTextContent('20 nov · +$10.00');
    expect(screen.getByTestId('calendar-worst')).toHaveTextContent('20 nov · +$10.00');
    expect(screen.getByTestId('calendar-green-days')).toHaveTextContent('1');
    expect(screen.getByTestId('calendar-red-days')).toHaveTextContent('0');
    expect(screen.getByTestId('calendar-trading-days')).toHaveTextContent('1');
    expect(
      screen.getByText('Haz clic en un día del calendario para ver sus operaciones.'),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Mes anterior' }));
    expect(screen.getByTestId('calendar-month')).toHaveTextContent('Octubre de 2026');
    expect(screen.getByText('Sin operaciones en este mes.')).toBeInTheDocument();
    expect(screen.getByTestId('calendar-total')).toHaveTextContent('$0.00');

    fireEvent.click(screen.getByRole('button', { name: 'Mes siguiente' }));
    fireEvent.click(screen.getByRole('button', { name: 'Mes siguiente' }));
    expect(screen.getByTestId('calendar-month')).toHaveTextContent('Diciembre de 2026');

    fireEvent.click(screen.getByRole('button', { name: 'Hoy' }));
    expect(screen.getByTestId('calendar-month')).toHaveTextContent('Diciembre de 2026');
    expect(dayButton('2026-12-23')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Sin operaciones ese día.')).toBeInTheDocument();
  });

  it('opens on the latest month with trades', async () => {
    mocks.trades.mockResolvedValue({
      items: [TRADE_NOVEMBER],
      total: 1,
      limit: 500,
      offset: 0,
    });
    renderPage();

    expect(await screen.findByTestId('calendar-month')).toHaveTextContent('Noviembre de 2026');
    expect(cell('2026-11-20')).toHaveTextContent('+$10.00');
  });

  it('keeps a zero P&L day neutral', async () => {
    mocks.trades.mockResolvedValue({
      items: [makeTrade({ id: 'flat', exit_ts: ts('2026-12-04T15:00:00Z'), pnl: 0, r_multiple: 0 })],
      total: 1,
      limit: 500,
      offset: 0,
    });
    renderPage();
    await screen.findByTestId('calendar-month');

    const flat = cell('2026-12-04');
    expect(flat).toHaveTextContent('$0.00');
    expect(flat).toHaveTextContent('1 ops');
    expect(dayButton('2026-12-04')).toHaveAttribute('data-tone', 'flat');
    expect(dayButton('2026-12-04')).toHaveAttribute('data-level', '0');
    expect(screen.getByTestId('calendar-total')).toHaveTextContent('$0.00');
    expect(screen.getByTestId('calendar-green-days')).toHaveTextContent('0');
    expect(screen.getByTestId('calendar-red-days')).toHaveTextContent('0');
    expect(screen.getByTestId('calendar-trading-days')).toHaveTextContent('1');
    expect(screen.getByTestId('calendar-best')).toHaveTextContent('4 dic · $0.00');
  });

  it('shows an error state and retries', async () => {
    mocks.trades.mockRejectedValueOnce(new Error('boom'));
    mocks.trades.mockResolvedValueOnce({ items: [], total: 0, limit: 500, offset: 0 });
    renderPage();

    expect(await screen.findByText('No se pudo cargar el calendario')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Reintentar/ }));
    expect(await screen.findByTestId('calendar-month')).toHaveTextContent('Diciembre de 2026');
    expect(mocks.trades).toHaveBeenCalledTimes(2);
  });

  it('translates the page to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderPage();
    await screen.findByTestId('calendar-month');

    expect(screen.getByRole('heading', { level: 1, name: 'Calendar' })).toBeInTheDocument();
    expect(screen.getByText('Daily results: net P&L and closed trades.')).toBeInTheDocument();
    expect(screen.getByTestId('calendar-month')).toHaveTextContent('December 2026');
    expect(screen.getByText('Month total')).toBeInTheDocument();
    expect(screen.getByText('Best day')).toBeInTheDocument();
    expect(screen.getByText('Worst day')).toBeInTheDocument();
    expect(screen.getByText('Green days')).toBeInTheDocument();
    expect(screen.getByText('Red days')).toBeInTheDocument();
    expect(screen.getByText('Trading days')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Mon' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Week' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous month' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next month' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Today' })).toBeInTheDocument();
    expect(screen.getByTestId('calendar-best')).toHaveTextContent('Dec 1 · +$75.00');
    expect(cell('2026-12-01')).toHaveTextContent('2 trades');
    expect(
      screen.getByText('Click a day on the calendar to see its trades.'),
    ).toBeInTheDocument();

    fireEvent.click(dayButton('2026-12-01'));
    expect(screen.getByText('2 trades · +$75.00')).toBeInTheDocument();
    const region = screen.getByRole('region', { name: 'Day trades' });
    const table = within(region).getByRole('table');
    expect(within(table).getByRole('columnheader', { name: 'Time (ET)' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Side' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'P&L' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Replay' })).toBeInTheDocument();
    expect(within(table).getAllByRole('button', { name: 'View in Replay' })).toHaveLength(2);
    expect(within(table).getByText('Long')).toBeInTheDocument();
    expect(within(table).getByText('Short')).toBeInTheDocument();

    fireEvent.click(dayButton('2026-12-03'));
    expect(screen.getByText('No trades that day.')).toBeInTheDocument();
  });

  it('reloads when the trade count changes', async () => {
    const { rerender } = renderPage();
    await screen.findByTestId('calendar-month');
    expect(mocks.trades).toHaveBeenCalledTimes(1);

    mocks.snap = makeSnapshot({ stats: { ...makeSnapshot().stats, trades: 5 } });
    rerender(
      <I18nProvider>
        <CalendarPage />
      </I18nProvider>,
    );
    await waitFor(() => expect(mocks.trades).toHaveBeenCalledTimes(2));
  });
});
