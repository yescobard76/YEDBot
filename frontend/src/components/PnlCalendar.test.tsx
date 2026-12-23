import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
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

const DECEMBER_DAYS: DayBucket[] = [
  { date: '2026-12-01', trades: 3, pnl: 120, wins: 2, win_rate: 66.7 },
  { date: '2026-12-02', trades: 1, pnl: -45, wins: 0, win_rate: 0 },
  { date: '2026-12-15', trades: 2, pnl: 30, wins: 1, win_rate: 50 },
  { date: '2026-11-20', trades: 1, pnl: 10, wins: 1, win_rate: 100 },
];

beforeEach(() => {
  window.localStorage.clear();
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-12-23T15:00:00Z'));
});

afterEach(() => {
  vi.useRealTimers();
});

describe('PnlCalendar', () => {
  it('muestra el mes actual vacío cuando no hay operaciones', () => {
    renderCalendar([]);

    expect(screen.getByTestId('cal-month')).toHaveTextContent('Diciembre de 2026');
    expect(
      screen.getByText('Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones.'),
    ).toBeInTheDocument();
    expect(screen.getByTestId('cal-total')).toHaveTextContent('$0.00');
    expect(screen.getByTestId('cal-trades')).toHaveTextContent('0');
    expect(screen.getByTestId('cal-winrate')).toHaveTextContent('—');
    expect(screen.getByTestId('cal-best')).toHaveTextContent('—');
    expect(screen.getByTestId('cal-worst')).toHaveTextContent('—');

    const today = dayButton('2026-12-23');
    expect(today).toHaveAttribute('aria-current', 'date');
    expect(today).toHaveAttribute('data-tone', 'flat');
    expect(today).toHaveAccessibleName(/Sin operaciones/);
    expect(cell('2026-12-23')).not.toHaveAttribute('data-pnl');
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('pinta el P&L de cada día, el resumen del mes y el tooltip al enfocar', () => {
    renderCalendar(DECEMBER_DAYS);

    expect(screen.getByTestId('cal-month')).toHaveTextContent('Diciembre de 2026');

    const winCell = cell('2026-12-01');
    expect(winCell).toHaveTextContent('1');
    expect(winCell).toHaveTextContent('+$120.00');
    expect(winCell).toHaveAttribute('data-pnl', '120');
    expect(dayButton('2026-12-01')).toHaveAttribute('data-tone', 'pos');
    expect(dayButton('2026-12-01')).toHaveAttribute('data-level', '4');

    const lossCell = cell('2026-12-02');
    expect(lossCell).toHaveTextContent('-$45.00');
    expect(dayButton('2026-12-02')).toHaveAttribute('data-tone', 'neg');
    expect(dayButton('2026-12-02')).toHaveAttribute('data-level', '2');

    const smallWin = dayButton('2026-12-15');
    expect(smallWin).toHaveAttribute('data-tone', 'pos');
    expect(smallWin).toHaveAttribute('data-level', '2');

    const idle = cell('2026-12-03');
    expect(idle).not.toHaveAttribute('data-pnl');
    expect(dayButton('2026-12-03')).toHaveAttribute('data-tone', 'flat');
    expect(dayButton('2026-12-03')).toHaveAccessibleName(/Sin operaciones/);
    expect(idle).not.toHaveTextContent('$');

    expect(screen.getByTestId('cal-total')).toHaveTextContent('+$105.00');
    expect(screen.getByTestId('cal-trades')).toHaveTextContent('6');
    expect(screen.getByTestId('cal-winrate')).toHaveTextContent('50.0%');
    expect(screen.getByTestId('cal-best')).toHaveTextContent('1 dic · +$120.00');
    expect(screen.getByTestId('cal-worst')).toHaveTextContent('2 dic · -$45.00');

    const winButton = dayButton('2026-12-01');
    expect(winButton).toHaveAccessibleName(/1 dic 2026/);
    expect(winButton).toHaveAccessibleName(/\+\$120\.00/);
    expect(winButton).toHaveAccessibleName(/3 operaciones/);
    expect(winButton).toHaveAccessibleName(/66\.7%/);

    fireEvent.focus(winButton);
    const tooltip = screen.getByRole('tooltip');
    expect(tooltip).toHaveTextContent('+$120.00');
    expect(tooltip).toHaveTextContent('3 operaciones');
    expect(tooltip).toHaveTextContent('Aciertos: 66.7%');
    expect(winButton).toHaveAttribute('aria-describedby', tooltip.id);

    fireEvent.blur(winButton);
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();

    fireEvent.mouseEnter(cell('2026-12-02'));
    const lossTip = screen.getByRole('tooltip');
    expect(lossTip).toHaveTextContent('-$45.00');
    expect(lossTip).toHaveTextContent('1 operaciones');
    expect(lossTip).toHaveTextContent('Aciertos: 0.0%');

    fireEvent.mouseLeave(cell('2026-12-02'));
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('navega entre meses y vuelve a hoy', () => {
    renderCalendar([
      { date: '2026-10-05', trades: 1, pnl: 100, wins: 1, win_rate: 100 },
      { date: '2026-10-06', trades: 1, pnl: -40, wins: 0, win_rate: 0 },
    ]);

    expect(screen.getByTestId('cal-month')).toHaveTextContent('Octubre de 2026');
    expect(cell('2026-10-05')).toHaveTextContent('+$100.00');

    fireEvent.click(screen.getByRole('button', { name: 'Mes siguiente' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Noviembre de 2026');
    expect(document.querySelector('[data-date="2026-10-05"]')).not.toBeInTheDocument();
    expect(cell('2026-11-01')).toBeInTheDocument();
    expect(screen.getByText('Sin operaciones en este mes.')).toBeInTheDocument();
    expect(screen.getByTestId('cal-total')).toHaveTextContent('$0.00');

    fireEvent.click(screen.getByRole('button', { name: 'Mes anterior' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Octubre de 2026');
    expect(cell('2026-10-05')).toHaveTextContent('+$100.00');

    fireEvent.click(screen.getByRole('button', { name: 'Mes anterior' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Septiembre de 2026');

    fireEvent.click(screen.getByRole('button', { name: 'Hoy' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('Diciembre de 2026');
    expect(dayButton('2026-12-23')).toHaveAttribute('aria-current', 'date');
    expect(screen.getByText('Sin operaciones en este mes.')).toBeInTheDocument();
  });

  it('traduce los textos al inglés', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderCalendar(DECEMBER_DAYS);

    expect(screen.getByText('Results calendar')).toBeInTheDocument();
    expect(screen.getByTestId('cal-month')).toHaveTextContent('December 2026');
    expect(screen.getByRole('columnheader', { name: 'Mon' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Sun' })).toBeInTheDocument();
    expect(screen.getByText('Month total')).toBeInTheDocument();
    expect(screen.getByText('Best day')).toBeInTheDocument();
    expect(screen.getByText('Worst day')).toBeInTheDocument();
    expect(screen.getByTestId('cal-best')).toHaveTextContent('Dec 1 · +$120.00');

    fireEvent.focus(dayButton('2026-12-01'));
    expect(screen.getByRole('tooltip')).toHaveTextContent('3 trades');
    expect(screen.getByRole('tooltip')).toHaveTextContent('Win rate: 66.7%');

    fireEvent.click(screen.getByRole('button', { name: 'Next month' }));
    expect(screen.getByTestId('cal-month')).toHaveTextContent('January 2027');
    expect(screen.getByText('No trades this month.')).toBeInTheDocument();
  });
});
