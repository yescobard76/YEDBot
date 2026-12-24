import React, { useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import { Card, Empty, Pill, SkeletonRows } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import { Trade } from '../types';
import { num, timeET } from '../utils';
import { useI18n } from '../i18n';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';
import { navigateTo } from '../navigation';
import {
  WEEKDAYS,
  buildMonthWeeks,
  formatDateKey,
  formatMonthLabel,
  formatPnl,
  groupTradesByDay,
  latestMonthWithTrades,
  levelOf,
  shiftMonth,
  summarizeMonth,
  todayET,
  toneOf,
} from '../calendarLogic';
import styles from './CalendarPage.module.css';

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export default function CalendarPage() {
  const { snap } = useApp();
  const { lang, t } = useI18n();
  const today = useMemo(() => todayET(), []);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<UiMessage | null>(null);
  const [reload, setReload] = useState(0);
  const [month, setMonth] = useState(() => today.slice(0, 7));
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const monthTouched = useRef(false);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .trades({ period: 'all', limit: 500 })
      .then((res) => {
        if (!alive) return;
        setTrades(Array.isArray(res?.items) ? res.items : []);
        setError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setError(uiServer(err?.message, 'No se pudo cargar el calendario'));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [snap?.stats.trades, reload]);

  const days = useMemo(() => groupTradesByDay(trades), [trades]);

  useEffect(() => {
    if (loading || monthTouched.current) return;
    setMonth(latestMonthWithTrades(days, today));
  }, [loading, days, today]);

  const weeks = useMemo(() => buildMonthWeeks(month, days), [month, days]);
  const summary = useMemo(() => summarizeMonth(month, days), [month, days]);
  const selectedDay = selectedDate ? days.get(selectedDate) ?? null : null;
  const maxAbs = useMemo(() => {
    let max = 0;
    for (const day of days.values()) {
      if (day.date.startsWith(`${month}-`)) max = Math.max(max, Math.abs(day.pnl));
    }
    return max;
  }, [days, month]);

  const monthLabel = formatMonthLabel(month, lang);
  const summaryTone =
    summary.pnl > 0 ? styles.posText : summary.pnl < 0 ? styles.negText : styles.flatText;
  const bestTone = summary.bestDay
    ? summary.bestDay.pnl > 0
      ? styles.posText
      : summary.bestDay.pnl < 0
        ? styles.negText
        : styles.flatText
    : styles.flatText;
  const worstTone = summary.worstDay
    ? summary.worstDay.pnl > 0
      ? styles.posText
      : summary.worstDay.pnl < 0
        ? styles.negText
        : styles.flatText
    : styles.flatText;
  const dayTitle = selectedDate
    ? capitalize(
        formatDateKey(selectedDate, lang, {
          weekday: 'long',
          day: 'numeric',
          month: 'long',
          year: 'numeric',
        }),
      )
    : t('Operaciones del día');

  const changeMonth = (delta: number) => {
    monthTouched.current = true;
    setMonth((current) => shiftMonth(current, delta));
    setSelectedDate(null);
  };

  const goToday = () => {
    monthTouched.current = true;
    setMonth(today.slice(0, 7));
    setSelectedDate(today);
  };

  const selectDay = (date: string) => {
    monthTouched.current = true;
    setSelectedDate(date);
  };

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Calendario')}</h1>
          <p className="page-sub">{t('Resultados por día: P&L neto y operaciones cerradas.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone="info">{t('{count} operaciones', { count: trades.length })}</Pill>
        </div>
      </div>

      {loading && !trades.length ? (
        <Card title={t('Cargando calendario…')}>
          <SkeletonRows rows={5} label={t('Cargando calendario…')} />
        </Card>
      ) : error && !trades.length ? (
        <Card>
          <Empty
            title={t('No se pudo cargar el calendario')}
            text={renderUiMessage(error, lang, t)}
            icon="alert"
            action={
              <button type="button" className="btn" onClick={() => setReload((value) => value + 1)}>
                <Icon name="refresh" size={13} /> {t('Reintentar')}
              </button>
            }
          />
        </Card>
      ) : (
        <>
          {error && (
            <div className="banner warn" role="alert" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={15} />
              <div style={{ flex: 1 }}>{renderUiMessage(error, lang, t)}</div>
              <button type="button" className="btn sm" onClick={() => setReload((value) => value + 1)}>
                {t('Reintentar')}
              </button>
            </div>
          )}

          <Card
            className={styles.calendar}
            title={
              <>
                <Icon name="calendar" size={14} />{' '}
                <span data-testid="calendar-month">{monthLabel}</span>
              </>
            }
            sub={t('{count} operaciones', { count: summary.trades })}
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
            <div className={styles.summaryGrid}>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Total del mes')}</span>
                <span
                  className={`${styles.summaryValue} ${summaryTone}`}
                  data-testid="calendar-total"
                >
                  {formatPnl(summary.pnl)}
                </span>
              </div>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Mejor día')}</span>
                <span
                  className={`${styles.summaryValue} ${bestTone}`}
                  data-testid="calendar-best"
                >
                  {summary.bestDay
                    ? `${formatDateKey(summary.bestDay.date, lang, { day: 'numeric', month: 'short' })} · ${formatPnl(summary.bestDay.pnl)}`
                    : '—'}
                </span>
              </div>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Peor día')}</span>
                <span
                  className={`${styles.summaryValue} ${worstTone}`}
                  data-testid="calendar-worst"
                >
                  {summary.worstDay
                    ? `${formatDateKey(summary.worstDay.date, lang, { day: 'numeric', month: 'short' })} · ${formatPnl(summary.worstDay.pnl)}`
                    : '—'}
                </span>
              </div>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Días verdes')}</span>
                <span
                  className={`${styles.summaryValue} ${styles.posText}`}
                  data-testid="calendar-green-days"
                >
                  {summary.greenDays}
                </span>
              </div>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Días rojos')}</span>
                <span
                  className={`${styles.summaryValue} ${styles.negText}`}
                  data-testid="calendar-red-days"
                >
                  {summary.redDays}
                </span>
              </div>
              <div className={styles.summaryItem}>
                <span className={styles.summaryLabel}>{t('Días con operaciones')}</span>
                <span className={styles.summaryValue} data-testid="calendar-trading-days">
                  {summary.tradingDays}
                </span>
              </div>
            </div>

            {!summary.tradingDays && (
              <div className={styles.emptyNote} role="status">
                {trades.length === 0
                  ? t('Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones.')
                  : t('Sin operaciones en este mes.')}
              </div>
            )}

            <div className={styles.gridWrap}>
              <table className={styles.grid} aria-label={t('Calendario de resultados')}>
                <colgroup>
                  {WEEKDAYS.map((label) => (
                    <col key={label} />
                  ))}
                  <col className={styles.weekCol} />
                </colgroup>
                <thead>
                  <tr>
                    {WEEKDAYS.map((label) => (
                      <th key={label} scope="col">
                        {t(label)}
                      </th>
                    ))}
                    <th scope="col">{t('Semana')}</th>
                  </tr>
                </thead>
                <tbody>
                  {weeks.map((week) => (
                    <tr key={week.weekStart}>
                      {week.cells.map((date, column) => {
                        if (!date) {
                          return (
                            <td
                              key={`empty-${week.weekStart}-${column}`}
                              className={styles.emptyCell}
                              aria-hidden="true"
                            />
                          );
                        }
                        const day = days.get(date);
                        const dayNumber = Number(date.slice(8, 10));
                        const tone = day ? toneOf(day.pnl) : 'flat';
                        const level = day ? levelOf(day.pnl, maxAbs) : 0;
                        const levelClass =
                          level === 4
                            ? styles.lvl4
                            : level === 3
                              ? styles.lvl3
                              : level === 2
                                ? styles.lvl2
                                : level === 1
                                  ? styles.lvl1
                                  : '';
                        const toneClass =
                          tone === 'pos' ? styles.pos : tone === 'neg' ? styles.neg : styles.flat;
                        const dateLabel = formatDateKey(date, lang, {
                          weekday: 'short',
                          day: 'numeric',
                          month: 'short',
                          year: 'numeric',
                        });
                        const isSelected = selectedDate === date;
                        const ariaLabel = day
                          ? `${dateLabel}: ${formatPnl(day.pnl)}, ${t('{count} operaciones', { count: day.count })}`
                          : `${dateLabel}: ${t('Sin operaciones')}`;
                        return (
                          <td
                            key={date}
                            className={styles.cell}
                            data-date={date}
                            data-pnl={day ? day.pnl : undefined}
                          >
                            <button
                              type="button"
                              className={`${styles.dayBtn} ${day ? toneClass : styles.idle} ${day ? levelClass : ''} ${date === today ? styles.today : ''} ${isSelected ? styles.selected : ''}`}
                              data-tone={day ? tone : 'empty'}
                              data-level={level}
                              aria-label={ariaLabel}
                              aria-pressed={isSelected}
                              aria-current={date === today ? 'date' : undefined}
                              onClick={() => selectDay(date)}
                            >
                              <span className={styles.dayNum}>{dayNumber}</span>
                              {day && (
                                <>
                                  <span className={styles.dayPnl}>{formatPnl(day.pnl)}</span>
                                  <span className={styles.dayCount}>
                                    {t('{count} ops', { count: day.count })}
                                  </span>
                                </>
                              )}
                            </button>
                          </td>
                        );
                      })}
                      <td className={styles.weekCell} data-week-start={week.weekStart}>
                        {week.count ? (
                          <>
                            <span
                              className={`${styles.weekPnl} ${
                                week.pnl > 0
                                  ? styles.posText
                                  : week.pnl < 0
                                    ? styles.negText
                                    : styles.flatText
                              }`}
                            >
                              {formatPnl(week.pnl)}
                            </span>
                            <span className={styles.weekCount}>
                              {t('{count} ops', { count: week.count })}
                            </span>
                          </>
                        ) : (
                          <span className={`${styles.weekPnl} ${styles.weekEmpty}`}>—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card
            className={styles.dayCard}
            title={dayTitle}
            sub={
              selectedDay
                ? `${t('{count} operaciones', { count: selectedDay.count })} · ${formatPnl(selectedDay.pnl)}`
                : undefined
            }
            actions={
              selectedDay ? (
                <Pill
                  tone={
                    selectedDay.pnl > 0 ? 'success' : selectedDay.pnl < 0 ? 'danger' : 'muted'
                  }
                >
                  {formatPnl(selectedDay.pnl)}
                </Pill>
              ) : undefined
            }
          >
            {!selectedDate ? (
              <p className={styles.dayHint}>
                {t('Haz clic en un día del calendario para ver sus operaciones.')}
              </p>
            ) : !selectedDay ? (
              <p className={styles.dayEmpty}>{t('Sin operaciones ese día.')}</p>
            ) : (
              <div
                className="table-wrap"
                role="region"
                aria-label={t('Operaciones del día')}
                tabIndex={0}
              >
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">{t('Hora (ET)')}</th>
                      <th scope="col">{t('Lado')}</th>
                      <th scope="col">{t('P&L')}</th>
                      <th scope="col">R</th>
                      <th scope="col">{t('Repetición')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedDay.trades.map((trade) => (
                      <tr key={trade.id}>
                        <td className="mono">{timeET(trade.exit_ts, false)}</td>
                        <td>
                          <Pill
                            tone={trade.direction === 'long' ? 'success' : 'danger'}
                            className="direction"
                          >
                            {trade.direction === 'long' ? t('Larga') : t('Corta')}
                          </Pill>
                        </td>
                        <td
                          className={`mono ${
                            trade.pnl > 0 ? 'pos' : trade.pnl < 0 ? 'neg' : ''
                          }`}
                        >
                          {formatPnl(trade.pnl)}
                        </td>
                        <td
                          className={`mono ${
                            trade.r_multiple > 0 ? 'pos' : trade.r_multiple < 0 ? 'neg' : ''
                          }`}
                        >
                          {num(trade.r_multiple)} R
                        </td>
                        <td className={styles.tradeAction}>
                          <button
                            type="button"
                            className="btn sm"
                            onClick={() => navigateTo({ page: 'repeticion', tradeId: trade.id })}
                          >
                            <Icon name="replay" size={12} /> {t('Ver en Repetición')}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
