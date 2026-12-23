import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '../i18n';
import type { DayBucket } from '../types';
import PnlCalendar from './PnlCalendar';

function renderCalendar(days: DayBucket[]) {
  return render(
    <I18nProvider>
      <PnlCalendar days={days} />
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
});

afterEach(() => {
  vi.useRealTimers();
});

describe('PnlCalendar edge cases', () => {
  it('shows a flat zero day and all intensity levels', () => {
    renderCalendar([
      { date: '2026-12-01', trades: 1, pnl: 100, wins: 1, win_rate: 100 },
      { date: '2026-12-02', trades: 1, pnl: 60, wins: 1, win_rate: 100 },
      { date: '2026-12-03', trades: 1, pnl: 30, wins: 1, win_rate: 100 },
      { date: '2026-12-04', trades: 1, pnl: 10, wins: 1, win_rate: 100 },
      { date: '2026-12-05', trades: 1, pnl: 0, wins: 0, win_rate: 0 },
    ]);

    expect(dayButton('2026-12-01')).toHaveAttribute('data-level', '4');
    expect(dayButton('2026-12-02')).toHaveAttribute('data-level', '3');
    expect(dayButton('2026-12-03')).toHaveAttribute('data-level', '2');
    expect(dayButton('2026-12-04')).toHaveAttribute('data-level', '1');

    const flat = dayButton('2026-12-05');
    expect(flat).toHaveAttribute('data-tone', 'flat');
    expect(flat).toHaveAttribute('data-level', '0');
    expect(cell('2026-12-05')).toHaveTextContent('$0.00');
    expect(screen.getByTestId('cal-total')).toHaveTextContent('+$200.00');
  });

  it('shows a tooltip with Sin operaciones for an empty day', () => {
    renderCalendar([]);

    fireEvent.mouseEnter(cell('2026-12-10'));

    const tooltip = screen.getByRole('tooltip');
    expect(tooltip).toHaveTextContent('Sin operaciones');
    expect(tooltip).toHaveTextContent('10 dic 2026');
  });

  it('opens the tooltip on click and closes it with Escape', () => {
    renderCalendar([{ date: '2026-12-01', trades: 2, pnl: 120, wins: 2, win_rate: 100 }]);

    const button = dayButton('2026-12-01');
    fireEvent.click(button);
    expect(screen.getByRole('tooltip')).toHaveTextContent('+$120.00');

    fireEvent.keyDown(button, { key: 'Escape' });
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('resets the month and closes the tooltip when the latest month changes', () => {
    const { rerender } = renderCalendar([
      { date: '2026-10-05', trades: 1, pnl: 100, wins: 1, win_rate: 100 },
    ]);
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Octubre de 2026');

    fireEvent.click(screen.getByRole('button', { name: 'Mes siguiente' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Noviembre de 2026');
    fireEvent.focus(dayButton('2026-11-01'));
    expect(screen.getByRole('tooltip')).toBeInTheDocument();

    rerender(
      <I18nProvider>
        <PnlCalendar days={[{ date: '2026-12-01', trades: 1, pnl: 50, wins: 1, win_rate: 100 }]} />
      </I18nProvider>,
    );

    expect(screen.getByTestId('cal-month')).toHaveTextContent('Diciembre de 2026');
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });
});
