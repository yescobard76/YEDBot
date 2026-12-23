import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { Lang, useI18n } from '../i18n';
import { Icon } from '../icons';
import type { DayBucket } from '../types';
import { money, moneySigned, pct } from '../utils';
import { Card } from './ui';
import styles from './PnlCalendar.module.css';

const WEEKDAYS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];

function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

function todayET(): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/New_York',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find((p) => p.type === type)?.value ?? '';
  return `${part('year')}-${part('month')}-${part('day')}`;
}

function dateFromKey(key: string): Date {
  const [year, month, day] = key.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

function formatDate(key: string, lang: Lang, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat(lang === 'en' ? 'en-US' : 'es-ES', { ...options, timeZone: 'UTC' }).format(
    dateFromKey(key),
  );
}

function shiftMonth(key: string, delta: number): string {
  const [year, month] = key.split('-').map(Number);
  const shifted = new Date(Date.UTC(year, month - 1 + delta, 1));
  return `${shifted.getUTCFullYear()}-${pad2(shifted.getUTCMonth() + 1)}`;
}

function buildWeeks(monthKey: string): Array<Array<string | null>> {
  const [year, month] = monthKey.split('-').map(Number);
  const first = new Date(Date.UTC(year, month - 1, 1));
  const offset = (first.getUTCDay() + 6) % 7;
  const total = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const cells: Array<string | null> = [];
  for (let index = 0; index < offset; index += 1) cells.push(null);
  for (let day = 1; day <= total; day += 1) cells.push(`${monthKey}-${pad2(day)}`);
  while (cells.length % 7 !== 0) cells.push(null);
  const weeks: Array<Array<string | null>> = [];
  for (let index = 0; index < cells.length; index += 7) weeks.push(cells.slice(index, index + 7));
  return weeks;
}

function toneOf(pnl: number): 'pos' | 'neg' | 'flat' {
  if (pnl > 0) return 'pos';
  if (pnl < 0) return 'neg';
  return 'flat';
}

function levelOf(pnl: number, maxAbs: number): number {
  if (pnl === 0 || maxAbs <= 0) return 0;
  const ratio = Math.abs(pnl) / maxAbs;
  if (ratio >= 0.75) return 4;
  if (ratio >= 0.5) return 3;
  if (ratio >= 0.25) return 2;
  return 1;
}

function pnlText(value: number): string {
  return value === 0 ? money(0) : moneySigned(value);
}

function PnlCalendar({ days }: { days: DayBucket[] }) {
  const { lang, t } = useI18n();
  const uid = useId();
  const today = todayET();
  const dayByDate = useMemo(() => new Map(days.map((day) => [day.date, day])), [days]);
  const latestMonth = useMemo(() => {
    let latest = '';
    for (const day of days) if (day.date > latest) latest = day.date;
    return latest ? latest.slice(0, 7) : today.slice(0, 7);
  }, [days, today]);
  const [month, setMonth] = useState(latestMonth);
  const [activeDate, setActiveDate] = useState<string | null>(null);
  const previousLatest = useRef(latestMonth);

  useEffect(() => {
    if (previousLatest.current === latestMonth) return;
    previousLatest.current = latestMonth;
    setMonth(latestMonth);
    setActiveDate(null);
  }, [latestMonth]);

  const maxAbs = useMemo(() => days.reduce((max, day) => Math.max(max, Math.abs(day.pnl)), 0), [days]);
  const monthDays = useMemo(() => days.filter((day) => day.date.startsWith(`${month}-`)), [days, month]);
  const summary = useMemo(() => {
    let pnl = 0;
    let trades = 0;
    let wins = 0;
    let best: DayBucket | null = null;
    let worst: DayBucket | null = null;
    for (const day of monthDays) {
      pnl += day.pnl;
      trades += day.trades;
      wins += day.wins;
      if (!best || day.pnl > best.pnl) best = day;
      if (!worst || day.pnl < worst.pnl) worst = day;
    }
    return { pnl, trades, wins, winRate: trades ? (wins / trades) * 100 : null, best, worst };
  }, [monthDays]);

  const weeks = useMemo(() => buildWeeks(month), [month]);
  const rawMonth = formatDate(`${month}-01`, lang, { month: 'long', year: 'numeric' });
  const monthLabel = rawMonth.charAt(0).toUpperCase() + rawMonth.slice(1);
  const summaryTone = summary.pnl > 0 ? styles.posText : summary.pnl < 0 ? styles.negText : styles.flatText;

  const changeMonth = (delta: number) => {
    setMonth((current) => shiftMonth(current, delta));
    setActiveDate(null);
  };
  const goToday = () => {
    setMonth(today.slice(0, 7));
    setActiveDate(null);
  };

  return (
    <Card
      className={styles.calendar}
      title={<><Icon name="stats" size={14} /> {t('Calendario de resultados')}</>}
      sub={t('P&L por día · lunes a domingo')}
      actions={
        <div className={styles.nav}>
          <button
            type="button"
            className="btn sm icon"
            aria-label={t('Mes anterior')}
            title={t('Mes anterior')}
            onClick={() => changeMonth(-1)}
          >
            <Icon name="chevronLeft" size={14} />
          </button>
          <span className={styles.monthLabel} aria-live="polite" data-testid="cal-month">
            {monthLabel}
          </span>
          <button
            type="button"
            className="btn sm icon"
            aria-label={t('Mes siguiente')}
            title={t('Mes siguiente')}
            onClick={() => changeMonth(1)}
          >
            <Icon name="chevronRight" size={14} />
          </button>
          <button type="button" className="btn sm" onClick={goToday}>
            {t('Hoy')}
          </button>
        </div>
      }
    >
      <div className={styles.summary}>
        <div className={styles.summaryItem}>
          <span className={styles.summaryLabel}>{t('Total del mes')}</span>
          <span className={`${styles.summaryValue} ${summaryTone}`} data-testid="cal-total">
            {pnlText(summary.pnl)}
          </span>
        </div>
        <div className={styles.summaryItem}>
          <span className={styles.summaryLabel}>{t('Operaciones')}</span>
          <span className={styles.summaryValue} data-testid="cal-trades">{summary.trades}</span>
        </div>
        <div className={styles.summaryItem}>
          <span className={styles.summaryLabel}>{t('Aciertos')}</span>
          <span className={styles.summaryValue} data-testid="cal-winrate">
            {summary.winRate === null ? '—' : pct(summary.winRate, 1)}
          </span>
        </div>
        <div className={styles.summaryItem}>
          <span className={styles.summaryLabel}>{t('Mejor día')}</span>
          <span
            className={`${styles.summaryValue} ${summary.best ? (summary.best.pnl >= 0 ? styles.posText : styles.negText) : styles.flatText}`}
            data-testid="cal-best"
          >
            {summary.best
              ? `${formatDate(summary.best.date, lang, { day: 'numeric', month: 'short' })} · ${pnlText(summary.best.pnl)}`
              : '—'}
          </span>
        </div>
        <div className={styles.summaryItem}>
          <span className={styles.summaryLabel}>{t('Peor día')}</span>
          <span
            className={`${styles.summaryValue} ${summary.worst ? (summary.worst.pnl >= 0 ? styles.posText : styles.negText) : styles.flatText}`}
            data-testid="cal-worst"
          >
            {summary.worst
              ? `${formatDate(summary.worst.date, lang, { day: 'numeric', month: 'short' })} · ${pnlText(summary.worst.pnl)}`
              : '—'}
          </span>
        </div>
      </div>

      {!monthDays.length && (
        <div className={styles.emptyNote} role="status">
          {days.length === 0
            ? t('Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones.')
            : t('Sin operaciones en este mes.')}
        </div>
      )}

      <div className={styles.gridWrap}>
        <table className={styles.grid} aria-label={t('Calendario de resultados')}>
          <thead>
            <tr>
              {WEEKDAYS.map((label) => (
                <th key={label} scope="col">{t(label)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {weeks.map((week, weekIndex) => (
              <tr key={weekIndex}>
                {week.map((date, column) => {
                  if (!date) {
                    return <td key={`empty-${weekIndex}-${column}`} className={styles.emptyCell} aria-hidden="true" />;
                  }
                  const day = dayByDate.get(date);
                  const dayNumber = Number(date.slice(8, 10));
                  const tone = day ? toneOf(day.pnl) : 'flat';
                  const level = day ? levelOf(day.pnl, maxAbs) : 0;
                  const levelClass =
                    level === 4 ? styles.lvl4 : level === 3 ? styles.lvl3 : level === 2 ? styles.lvl2 : level === 1 ? styles.lvl1 : '';
                  const toneClass = tone === 'pos' ? styles.pos : tone === 'neg' ? styles.neg : styles.flat;
                  const dateLabel = formatDate(date, lang, {
                    weekday: 'short',
                    day: 'numeric',
                    month: 'short',
                    year: 'numeric',
                  });
                  const valueText = day ? pnlText(day.pnl) : '';
                  const detailText = day
                    ? `${dateLabel}: ${t('{count} operaciones', { count: day.trades })}, ${t('Aciertos: {value}', { value: pct(day.win_rate, 1) })}`
                    : `${dateLabel}: ${t('Sin operaciones')}`;
                  const isActive = activeDate === date;
                  const tooltipId = `${uid}-tip-${date}`;
                  const alignClass = column <= 1 ? styles.tipLeft : column >= 5 ? styles.tipRight : '';
                  return (
                    <td
                      key={date}
                      className={styles.cell}
                      data-date={date}
                      data-pnl={day ? day.pnl : undefined}
                      onMouseEnter={() => setActiveDate(date)}
                      onMouseLeave={() => setActiveDate((current) => (current === date ? null : current))}
                    >
                      <button
                        type="button"
                        className={`${styles.dayBtn} ${toneClass} ${levelClass} ${day ? '' : styles.idle} ${date === today ? styles.today : ''}`}
                        data-tone={tone}
                        data-level={level}
                        aria-describedby={isActive ? tooltipId : undefined}
                        aria-current={date === today ? 'date' : undefined}
                        onFocus={() => setActiveDate(date)}
                        onBlur={() => setActiveDate((current) => (current === date ? null : current))}
                        onClick={() => setActiveDate(date)}
                        onKeyDown={(event) => {
                          if (event.key === 'Escape') setActiveDate(null);
                        }}
                      >
                        <span className={styles.dayNum}>{dayNumber}</span>
                        {day && <span className={styles.pnl}>{valueText}</span>}
                        <span className="sr-only">{detailText}</span>
                      </button>
                      {isActive && (
                        <span className={`${styles.tooltip} ${alignClass}`} role="tooltip" id={tooltipId}>
                          <span className={styles.tipDate}>{dateLabel}</span>
                          {day ? (
                            <>
                              <span className={`${styles.tipPnl} ${tone === 'pos' ? styles.posText : tone === 'neg' ? styles.negText : styles.flatText}`}>
                                {valueText}
                              </span>
                              <span className={styles.tipMeta}>{t('{count} operaciones', { count: day.trades })}</span>
                              <span className={styles.tipMeta}>
                                {t('Aciertos: {value}', { value: pct(day.win_rate, 1) })}
                              </span>
                            </>
                          ) : (
                            <span className={styles.tipMeta}>{t('Sin operaciones')}</span>
                          )}
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export default React.memo(PnlCalendar);
