import React, { useEffect, useMemo, useState } from 'react';
import { saveBlob } from '../api';
import { Card, Empty, Metric, Pill, SkeletonRows } from '../components/ui';
import { Icon } from '../icons';
import { loadReportTrades } from '../report';
import { useApp } from '../store';
import type { EquityPoint, Trade } from '../types';
import { dateTimeET, duration, exitReasonLabel, money, moneySigned, num, pct } from '../utils';
import { TFunction, useI18n } from '../i18n';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';
import {
  REPORT_PERIODS,
  equityAtPeriodStart,
  periodFilters,
  periodRange,
  periodRangeText,
  reportCsvFilename,
  sortTradesByExit,
  summarizePeriod,
  tradesToCsv,
  type PeriodSummary,
  type ReportPeriod,
} from '../reportPeriod';
import styles from './ReportPage.module.css';

const MAX_TRADES = 5000;
const EMPTY_CURVE: EquityPoint[] = [];

function toneOf(value: number | null): 'pos' | 'neg' | '' {
  if (value === null || value === 0) return '';
  return value > 0 ? 'pos' : 'neg';
}

function EquityCurve({
  summary,
  t,
}: {
  summary: PeriodSummary;
  t: TFunction;
}) {
  const points = summary.equityCurve;
  if (points.length < 2) {
    return (
      <Empty
        title={t('Sin curva todavía')}
        text={t('Se dibuja cuando haya operaciones cerradas.')}
      />
    );
  }
  const width = 760;
  const height = 240;
  const left = 78;
  const right = 18;
  const top = 16;
  const bottom = 30;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const values = points.map((point) => point.equity);
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const rawSpan = rawMax - rawMin;
  const pad = rawSpan > 0 ? rawSpan * 0.08 : Math.max(Math.abs(rawMax) * 0.01, 1);
  const lo = rawMin - pad;
  const hi = rawMax + pad;
  const span = hi - lo || 1;
  const t0 = points[0].ts;
  const t1 = points[points.length - 1].ts;
  const timeSpan = t1 - t0;
  const xAt = (point: EquityPoint, index: number) =>
    timeSpan > 0
      ? left + ((point.ts - t0) / timeSpan) * plotW
      : left + (index / (points.length - 1)) * plotW;
  const yAt = (value: number) => top + (1 - (value - lo) / span) * plotH;
  const coords = points.map((point, index) => [xAt(point, index), yAt(point.equity)] as const);
  const line = coords
    .map(([x, y], index) => `${index === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`)
    .join(' ');
  const baseY = (top + plotH).toFixed(1);
  const area = `${line} L${coords[coords.length - 1][0].toFixed(1)},${baseY} L${coords[0][0].toFixed(1)},${baseY} Z`;
  const up = summary.endEquity >= summary.startEquity;
  const stroke = up ? 'var(--green)' : 'var(--red)';
  const fill = up ? 'var(--green-dim)' : 'var(--red-dim)';
  const grid = [0, 0.5, 1].map((ratio) => {
    const y = top + ratio * plotH;
    const value = hi - ratio * span;
    return (
      <g key={ratio}>
        <line
          x1={left}
          y1={y.toFixed(1)}
          x2={width - right}
          y2={y.toFixed(1)}
          stroke="var(--line-soft)"
          strokeWidth="1"
        />
        <text
          x={left - 8}
          y={(y + 3).toFixed(1)}
          textAnchor="end"
          fill="var(--text-3)"
          fontSize="10"
        >
          {money(value, span < 20 ? 2 : 0)}
        </text>
      </g>
    );
  });
  const firstDate = dateTimeET(points[0].ts).slice(0, 10);
  const lastDate = dateTimeET(points[points.length - 1].ts).slice(0, 10);
  const last = coords[coords.length - 1];
  const label = t('Curva de equity: inicio {start}, final {end}, {count} operaciones', {
    start: money(summary.startEquity),
    end: money(summary.endEquity),
    count: summary.trades,
  });
  return (
    <>
      <svg
        className={styles.chart}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={label}
      >
        {grid}
        <path d={area} fill={fill} />
        <path
          d={line}
          fill="none"
          stroke={stroke}
          strokeWidth="2"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        <circle
          cx={last[0].toFixed(1)}
          cy={last[1].toFixed(1)}
          r="3.5"
          fill={stroke}
          stroke="var(--panel)"
          strokeWidth="2"
        />
        <text x={left} y={height - 8} fill="var(--text-3)" fontSize="10">
          {firstDate}
        </text>
        <text x={width - right} y={height - 8} textAnchor="end" fill="var(--text-3)" fontSize="10">
          {lastDate}
        </text>
      </svg>
      <div className={styles.chartFoot}>
        <span>{t('Inicio: {value}', { value: money(summary.startEquity) })}</span>
        <span>{t('Final: {value}', { value: money(summary.endEquity) })}</span>
        <span>{t('Máximo: {value}', { value: money(rawMax) })}</span>
        <span>{t('Mínimo: {value}', { value: money(rawMin) })}</span>
      </div>
    </>
  );
}

export default function ReportPage() {
  const { snap } = useApp();
  const { lang, t } = useI18n();
  const [period, setPeriod] = useState<ReportPeriod>('month');
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<{
    period: ReportPeriod;
    trades: Trade[];
    total: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<UiMessage | null>(null);
  const [printAt, setPrintAt] = useState<number | null>(null);
  const tradeCount = snap?.stats?.trades ?? 0;

  const now = useMemo(() => new Date(), [period, reload, tradeCount]);
  const range = useMemo(() => periodRange(period, now), [period, now]);
  const generatedAt = printAt ?? Math.floor(now.getTime() / 1000);

  useEffect(() => {
    document.body.classList.add('report-page-active');
    return () => document.body.classList.remove('report-page-active');
  }, []);

  useEffect(() => {
    const onBeforePrint = () => setPrintAt(Math.floor(Date.now() / 1000));
    window.addEventListener('beforeprint', onBeforePrint);
    return () => window.removeEventListener('beforeprint', onBeforePrint);
  }, []);

  useEffect(() => {
    setPrintAt(null);
  }, [period, reload, tradeCount]);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    loadReportTrades(periodFilters(period, now), MAX_TRADES)
      .then(({ trades, total }) => {
        if (!alive) return;
        setData({ period, trades, total });
        setError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setError(uiServer(err?.message, 'No se pudo cargar el reporte'));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [period, now, tradeCount]);

  const current = data && data.period === period ? data : null;
  const trades = current?.trades ?? [];
  const total = current?.total ?? 0;
  const truncated = total > trades.length;
  const showSkeleton = loading && !current;
  const showError = !loading && !current && error;

  const initialCapital = Number(
    snap?.risk?.initial_capital ?? snap?.settings?.risk?.initial_capital ?? 0,
  );
  const allTimeCurve = snap?.stats?.equity_curve ?? EMPTY_CURVE;
  const startEquity = useMemo(
    () => equityAtPeriodStart(allTimeCurve, initialCapital, range.from),
    [allTimeCurve, initialCapital, range.from],
  );
  const summary = useMemo(() => summarizePeriod(trades, startEquity), [trades, startEquity]);
  const tableTrades = useMemo(() => sortTradesByExit(trades, 'desc'), [trades]);

  const periodLabel = t(REPORT_PERIODS.find((item) => item.value === period)?.label ?? period);
  const rangeText = periodRangeText(range, trades) ?? t('Todo el historial');
  const modeLabel = snap?.mode === 'live' ? t('Live trading') : t('Paper trading');
  const generatedText = dateTimeET(generatedAt);
  const instrument = snap?.instrument ?? '—';
  const profitFactorText =
    summary.profitFactor !== null
      ? num(summary.profitFactor)
      : summary.wins > 0 && summary.losses === 0
        ? '∞'
        : '—';

  const handlePrint = () => {
    window.print();
  };

  const handleCsv = () => {
    if (!trades.length) return;
    const csv = tradesToCsv(trades);
    saveBlob(
      new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8' }),
      reportCsvFilename(now, lang),
    );
  };

  return (
    <div className={styles.page}>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Reporte')}</h1>
          <p className="page-sub">{t('Cómo va el bot en el periodo que elijas.')}</p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn primary"
            onClick={handlePrint}
            disabled={!current}
          >
            <Icon name="print" size={13} /> {t('Imprimir / PDF')}
          </button>
          <button type="button" className="btn" onClick={handleCsv} disabled={!trades.length}>
            <Icon name="download" size={13} /> {t('Descargar CSV')}
          </button>
        </div>
      </div>

      <div className={`${styles.toolbar} ${styles.noPrint}`}>
        <div className={styles.periods} role="group" aria-label={t('Periodo del reporte')}>
          {REPORT_PERIODS.map((item) => (
            <button
              key={item.value}
              type="button"
              className={styles.periodBtn}
              aria-pressed={period === item.value}
              onClick={() => setPeriod(item.value)}
            >
              {t(item.label)}
            </button>
          ))}
        </div>
        <div className={styles.toolbarMeta}>
          <span className={styles.range} data-testid="report-range">
            {rangeText}
          </span>
          <span className={styles.meta}>
            {`YEDTradingBot · ${instrument} · ${modeLabel}`}
          </span>
          <span className={styles.meta}>{t('Generado {date}', { date: generatedText })}</span>
        </div>
      </div>

      {showSkeleton ? (
        <Card title={t('Cargando reporte…')}>
          <SkeletonRows rows={5} label={t('Cargando reporte…')} />
        </Card>
      ) : showError ? (
        <Card>
          <Empty
            title={t('No se pudo cargar el reporte')}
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

          <header className={styles.printHead}>
            <div>
              <p className={styles.printBrand}>YEDTradingBot</p>
              <h1 className={styles.printTitle}>{t('Reporte de rendimiento')}</h1>
              <p className={styles.printMeta}>
                {t('Periodo: {period} · {range}', { period: periodLabel, range: rangeText })}
              </p>
            </div>
            <dl className={styles.printFacts}>
              <div>
                <dt>{t('Bot')}</dt>
                <dd>YEDTradingBot</dd>
              </div>
              <div>
                <dt>{t('Instrumento')}</dt>
                <dd>{instrument}</dd>
              </div>
              <div>
                <dt>{t('Modo')}</dt>
                <dd>{modeLabel}</dd>
              </div>
              <div>
                <dt>{t('Generado')}</dt>
                <dd>{generatedText}</dd>
              </div>
            </dl>
          </header>

          {!trades.length ? (
            <Card>
              <Empty
                title={t('Aún no hay operaciones en este periodo')}
                text={t('Prueba con otro periodo. Cuando el bot cierre una operación, aparecerá aquí.')}
                icon="report"
              />
            </Card>
          ) : (
            <div className={styles.sheet} aria-busy={loading}>
              <Card
                title={t('Resumen')}
                sub={t('Periodo: {period} · {range}', { period: periodLabel, range: rangeText })}
                className={styles.keepTogether}
              >
                <div className={styles.metricsGrid}>
                  <Metric
                    label={t('Operaciones')}
                    value={summary.trades}
                    sub={t('Cerradas en el periodo')}
                  />
                  <Metric label={t('Ganadoras')} value={summary.wins} tone="pos" />
                  <Metric label={t('Perdedoras')} value={summary.losses} tone="neg" />
                  <Metric
                    label={t('Win rate')}
                    value={summary.winRate === null ? '—' : pct(summary.winRate, 1)}
                    sub={t('Ganadoras / total')}
                  />
                  <Metric
                    label={t('Profit factor')}
                    value={profitFactorText}
                    sub={t('Bruto G / P')}
                  />
                  <Metric
                    label={t('P&L neto')}
                    value={moneySigned(summary.netPnl)}
                    tone={toneOf(summary.netPnl)}
                    sub={t('Después de comisiones')}
                  />
                  <Metric label={t('Comisiones')} value={money(summary.fees)} sub={t('Pagadas')} />
                  <Metric
                    label={t('Max drawdown')}
                    value={pct(summary.maxDrawdownPct, 2)}
                    tone={summary.maxDrawdown > 0 ? 'neg' : ''}
                    sub={money(-summary.maxDrawdown)}
                  />
                  <Metric
                    label={t('Ganancia media')}
                    value={summary.avgWin === null ? '—' : moneySigned(summary.avgWin)}
                    tone={summary.avgWin === null ? '' : 'pos'}
                    sub={t('Por operación ganadora')}
                  />
                  <Metric
                    label={t('Pérdida media')}
                    value={summary.avgLoss === null ? '—' : moneySigned(summary.avgLoss)}
                    tone={summary.avgLoss === null ? '' : 'neg'}
                    sub={t('Por operación perdedora')}
                  />
                  <Metric
                    label={t('Mejor operación')}
                    value={summary.bestTrade === null ? '—' : moneySigned(summary.bestTrade)}
                    tone={toneOf(summary.bestTrade)}
                    sub={summary.bestTradeTs ? dateTimeET(summary.bestTradeTs).slice(0, 10) : '—'}
                  />
                  <Metric
                    label={t('Peor operación')}
                    value={summary.worstTrade === null ? '—' : moneySigned(summary.worstTrade)}
                    tone={toneOf(summary.worstTrade)}
                    sub={summary.worstTradeTs ? dateTimeET(summary.worstTradeTs).slice(0, 10) : '—'}
                  />
                </div>
              </Card>

              <Card
                title={t('Curva de equity')}
                className={styles.keepTogether}
              >
                <EquityCurve summary={summary} t={t} />
              </Card>

              <Card
                title={t('Operaciones del periodo')}
                sub={
                  truncated
                    ? t('Se muestran las {shown} operaciones más recientes de {total}.', {
                        shown: trades.length,
                        total,
                      })
                    : t('{count} operaciones', { count: trades.length })
                }
                bodyClass="tight"
              >
                {truncated && (
                  <p className={styles.note}>{t('Las métricas usan las operaciones cargadas.')}</p>
                )}
                <div
                  className="table-wrap"
                  role="region"
                  aria-label={t('Tabla de operaciones del periodo')}
                  tabIndex={0}
                >
                  <table className="table">
                    <thead>
                      <tr>
                        <th scope="col">{t('Fecha y hora (ET)')}</th>
                        <th scope="col">{t('Instrumento')}</th>
                        <th scope="col">{t('Dirección')}</th>
                        <th scope="col">{t('Cant.')}</th>
                        <th scope="col">{t('Entrada')}</th>
                        <th scope="col">{t('Salida')}</th>
                        <th scope="col">{t('Resultado')}</th>
                        <th scope="col">R</th>
                        <th scope="col">{t('Duración')}</th>
                        <th scope="col">{t('Motivo')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tableTrades.map((trade) => {
                        const [datePart, timePart] = dateTimeET(trade.exit_ts)
                          .replace(' ET', '')
                          .split(' ');
                        return (
                          <tr key={trade.id}>
                            <td className="mono">
                              <div>{datePart}</div>
                              <div className="muted" style={{ fontSize: 9.5, marginTop: 2 }}>
                                {timePart}
                              </div>
                            </td>
                            <td className="strong">{trade.symbol}</td>
                            <td>
                              <Pill
                                tone={trade.direction === 'long' ? 'success' : 'danger'}
                                className="direction"
                              >
                                {trade.direction === 'long' ? t('Larga') : t('Corta')}
                              </Pill>
                            </td>
                            <td>{trade.qty}</td>
                            <td className="mono">{num(trade.entry_price)}</td>
                            <td className="mono">{num(trade.exit_price)}</td>
                            <td className={`result ${trade.pnl >= 0 ? 'pos' : 'neg'}`}>
                              {moneySigned(trade.pnl)}
                            </td>
                            <td className={trade.r_multiple >= 0 ? 'pos' : 'neg'}>
                              {num(trade.r_multiple)}
                            </td>
                            <td className="mono">{duration(trade.duration_sec)}</td>
                            <td className="muted">{exitReasonLabel(trade.exit_reason, lang)}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>
            </div>
          )}
        </>
      )}
    </div>
  );
}
