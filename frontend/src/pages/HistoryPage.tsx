import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { api, saveBlob } from '../api';
import { Card, Empty, Metric, Modal, Pill, SkeletonTable } from '../components/ui';
import { Icon } from '../icons';
import { buildReportHtml, loadReportTrades, reportFilename } from '../report';
import { useApp } from '../store';
import { Trade, TradesResponse, WeeklyReview } from '../types';
import { dateTimeET, duration, exitReasonLabel, money, moneySigned, num, pct } from '../utils';
import { Lang, TFunction, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';

const PERIODS = [
  { value: 'today', label: 'Hoy' },
  { value: 'week', label: 'Esta semana' },
  { value: 'month', label: 'Este mes' },
  { value: '30d', label: 'Últimos 30 días' },
  { value: 'all', label: 'Todo el historial' },
];

const SIGNALS = ['all', 'ORB', 'ORB+SMT', 'ORB+Retest', 'ORB+SMT+Retest'];
const SIGNAL_OPTIONS = SIGNALS.filter((signal) => signal !== 'all');

const HistoryTable = React.memo(function HistoryTable({
  items,
  loading,
  lang,
  t,
  onOpen,
}: {
  items: Trade[];
  loading: boolean;
  lang: Lang;
  t: TFunction;
  onOpen: (trade: Trade) => void;
}) {
  return (
    <div className="table-wrap" role="region" aria-label={t('Tabla de operaciones')} aria-busy={loading} tabIndex={0}>
      {loading && !items.length ? (
        <SkeletonTable rows={6} cols={6} label={t('Cargando operaciones…')} />
      ) : items.length ? (
        <table className="table">
          <thead>
            <tr>
              <th>{t('Fecha y hora (ET)')}</th><th>{t('Instrumento')}</th><th>{t('Dirección')}</th><th>{t('Cant.')}</th>
              <th>{t('Entrada')}</th><th>{t('Salida')}</th><th>SL</th><th>TP</th><th>{t('Resultado')}</th><th>R</th>
              <th>{t('Duración')}</th><th>{t('Tipo de señal')}</th><th>{t('Motivo de salida')}</th><th>{t('Diario')}</th>
            </tr>
          </thead>
          <tbody>
            {items.map((trade) => (
              <tr
                key={trade.id}
                className="clickable"
                tabIndex={0}
                aria-haspopup="dialog"
                onClick={() => onOpen(trade)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    onOpen(trade);
                  }
                }}
              >
                <td className="mono">
                  <div>{dateTimeET(trade.exit_ts)}</div>
                  <div className="muted" style={{ fontSize: 9.5, marginTop: 2 }}>{t('Entrada {date}', { date: dateTimeET(trade.entry_ts) })}</div>
                </td>
                <td className="strong">{trade.symbol}</td>
                <td><Pill tone={trade.direction === 'long' ? 'success' : 'danger'} className="direction">{trade.direction === 'long' ? t('Larga') : t('Corta')}</Pill></td>
                <td>{trade.qty}</td>
                <td className="mono">{num(trade.entry_price)}</td>
                <td className="mono">{num(trade.exit_price)}</td>
                <td className="mono neg">{num(trade.stop)}</td>
                <td className="mono pos">{num(trade.target)}</td>
                <td className={`result ${trade.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(trade.pnl)}</td>
                <td className={trade.r_multiple >= 0 ? 'pos' : 'neg'}>{num(trade.r_multiple)}</td>
                <td className="mono">{duration(trade.duration_sec)}</td>
                <td><span className="chip">{trade.signal_type}</span></td>
                <td className="muted">{exitReasonLabel(trade.exit_reason, lang)}</td>
                <td>
                  <div className="hstack" style={{ gap: 4, flexWrap: 'wrap' }}>
                    {(trade.tags || []).map((tag) => (
                      <span key={tag} className="chip">{tag}</span>
                    ))}
                    {trade.notes ? <span className="chip">{t('Nota')}</span> : null}
                    {!trade.tags?.length && !trade.notes ? <span className="muted">—</span> : null}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <Empty
          title={t('Sin operaciones en el periodo')}
          text={t('Prueba con otro periodo o quita los filtros. Las operaciones aparecen aquí cuando el bot las cierra.')}
          icon="history"
        />
      )}
    </div>
  );
});

export default function HistoryPage() {
  const { snap, act } = useApp();
  const { lang, t } = useI18n();
  const [period, setPeriod] = useState('all');
  const [direction, setDirection] = useState('all');
  const [result, setResult] = useState('all');
  const [signal, setSignal] = useState('all');
  const [page, setPage] = useState(0);
  const [data, setData] = useState<TradesResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState<Trade | null>(null);
  const [weekly, setWeekly] = useState<WeeklyReview | null>(null);
  const [notes, setNotes] = useState('');
  const [tagsText, setTagsText] = useState('');
  const [screenshot, setScreenshot] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<UiMessage | null>(null);
  const [saved, setSaved] = useState(false);
  const limit = 25;

  const hasFilters = period !== 'all' || direction !== 'all' || result !== 'all' || signal !== 'all';
  const clearFilters = () => {
    setPeriod('all');
    setDirection('all');
    setResult('all');
    setSignal('all');
    setPage(0);
  };

  const filters = useMemo(() => {
    const f: Record<string, string | number> = { period };
    if (direction !== 'all') f.direction = direction;
    if (result !== 'all') f.result = result;
    if (signal !== 'all') f.signal_type = signal;
    return f;
  }, [period, direction, result, signal]);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .trades({ ...filters, limit, offset: page * limit })
      .then((res) => {
        if (alive) setData(res);
      })
      .catch(() => alive && setData({ items: [], total: 0, limit, offset: 0 }))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [filters, page, limit, snap?.stats.trades]);

  useEffect(() => {
    let alive = true;
    api
      .weeklyReview()
      .then((res) => {
        if (alive) setWeekly(res);
      })
      .catch(() => alive && setWeekly(null));
    return () => {
      alive = false;
    };
  }, [snap?.stats.trades]);

  const exportCsv = () =>
    act(async () => {
      const blob = await api.exportTrades(filters);
      saveBlob(blob, 'trades.csv');
      return { message: 'CSV descargado' };
    });

  const exportReport = () =>
    act(async () => {
      const [stats, { trades, total }] = await Promise.all([
        api.stats(period === 'all' ? undefined : period),
        loadReportTrades(filters),
      ]);
      const filterLabels: string[] = [];
      if (direction !== 'all') filterLabels.push(direction === 'long' ? t('Largas') : t('Cortas'));
      if (result !== 'all') {
        filterLabels.push(
          result === 'win' ? t('Ganadoras') : result === 'loss' ? t('Perdedoras') : t('Empate'),
        );
      }
      if (signal !== 'all') filterLabels.push(signal);
      const periodLabel = t(PERIODS.find((p) => p.value === period)?.label ?? period);
      const html = buildReportHtml({
        stats,
        trades,
        snapshot: snap,
        periodLabel,
        filters: filterLabels,
        totalTrades: total,
        lang,
      });
      saveBlob(new Blob([html], { type: 'text/html;charset=utf-8' }), reportFilename(undefined, lang));
      return { message: 'Informe descargado' };
    });

  const openDetail = useCallback((trade: Trade) => {
    setDetail(trade);
    setNotes(trade.notes || '');
    setTagsText((trade.tags || []).join(', '));
    setScreenshot(trade.screenshot || '');
    setSaveError(null);
    setSaved(false);
  }, []);

  const saveJournal = async () => {
    if (!detail) return;
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const tags = tagsText
        .split(',')
        .map((tag) => tag.trim())
        .filter(Boolean);
      const updated = await api.updateJournal(detail.id, { notes, tags, screenshot });
      setDetail(updated);
      setNotes(updated.notes || '');
      setTagsText((updated.tags || []).join(', '));
      setScreenshot(updated.screenshot || '');
      setData((prev) =>
        prev
          ? { ...prev, items: prev.items.map((item) => (item.id === updated.id ? updated : item)) }
          : prev,
      );
      setSaved(true);
    } catch (e: any) {
      setSaveError(uiServer(e?.message, 'No se pudo guardar el diario'));
    } finally {
      setSaving(false);
    }
  };

  const items = useMemo(() => data?.items ?? [], [data]);
  const total = data?.total || 0;
  const pages = Math.max(1, Math.ceil(total / limit));
  const maxHistogram = useMemo(
    () => (weekly ? Math.max(...weekly.r_histogram.map((b) => b.count), 1) : 1),
    [weekly],
  );

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Historial de operaciones')}</h1>
          <p className="page-sub">{t('Todas las operaciones cerradas, con filtros y exportación.')}</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn" onClick={exportReport}>
            <Icon name="download" size={13} /> {t('Exportar informe')}
          </button>
          <button type="button" className="btn primary" onClick={exportCsv}>
            <Icon name="download" size={13} /> {t('Exportar CSV')}
          </button>
        </div>
      </div>

      <Card
        title={t('Resumen semanal')}
        sub={weekly ? t('Semana del {start} al {end}', { start: weekly.week_start, end: weekly.week_end }) : t('Cargando resumen…')}
        actions={weekly ? <span className="card-sub">{t('{count} operaciones', { count: weekly.trades })}</span> : undefined}
      >
        {weekly ? (
          <>
            <div className="grid cols-4">
              <Metric
                label={t('Expectativa')}
                value={moneySigned(weekly.expectancy)}
                tone={weekly.expectancy > 0 ? 'pos' : weekly.expectancy < 0 ? 'neg' : 'neutral'}
                sub={t('{r} R por operación', { r: num(weekly.expectancy_r) })}
              />
              <Metric
                label={t('Aciertos')}
                value={pct(weekly.win_rate, 1)}
                sub={t('{wins} ganadoras · {losses} perdedoras', { wins: weekly.wins, losses: weekly.losses })}
              />
              <Metric
                label={t('Profit factor')}
                value={weekly.trades === 0 ? '—' : weekly.profit_factor === null ? '∞' : num(weekly.profit_factor)}
                sub={t('P&L neto {net}', { net: moneySigned(weekly.net_profit) })}
              />
              <Metric
                label={t('Drawdown máx.')}
                value={pct(weekly.max_drawdown_pct, 2)}
                tone="neg"
                sub={money(-weekly.max_drawdown)}
              />
            </div>
            <div className="section-title" style={{ marginTop: 12 }}>{t('Histograma de R')}</div>
            <div className="r-histogram">
              {weekly.r_histogram.map((bucket) => (
                <div key={bucket.label} className="r-histogram-row">
                  <span className="mono r-histogram-label">{bucket.label}</span>
                  <div className="r-histogram-track">
                    <div
                      className="r-histogram-bar"
                      style={{ width: `${(bucket.count / maxHistogram) * 100}%` }}
                    />
                  </div>
                  <span className="mono r-histogram-count">{bucket.count}</span>
                </div>
              ))}
            </div>
          </>
        ) : (
          <span className="muted">{t('Sin resumen semanal disponible.')}</span>
        )}
      </Card>

      <Card noBody>
        <div className="chart-toolbar">
          <div className="chart-toolbar-left">
            <select
              className="select filter-period"
              aria-label={t('Periodo')}
              value={period}
              onChange={(e) => {
                setPeriod(e.target.value);
                setPage(0);
              }}
            >
              {PERIODS.map((p) => (
                <option key={p.value} value={p.value}>{t(p.label)}</option>
              ))}
            </select>
            <select
              className="select filter-direction"
              aria-label={t('Dirección')}
              value={direction}
              onChange={(e) => {
                setDirection(e.target.value);
                setPage(0);
              }}
            >
              <option value="all">{t('Todas')}</option>
              <option value="long">{t('Largas')}</option>
              <option value="short">{t('Cortas')}</option>
            </select>
            <select
              className="select filter-result"
              aria-label={t('Resultado')}
              value={result}
              onChange={(e) => {
                setResult(e.target.value);
                setPage(0);
              }}
            >
              <option value="all">{t('Todos')}</option>
              <option value="win">{t('Ganadoras')}</option>
              <option value="loss">{t('Perdedoras')}</option>
              <option value="be">{t('Empate')}</option>
            </select>
            <select
              className="select filter-signal"
              aria-label={t('Tipo de señal')}
              value={signal}
              onChange={(e) => {
                setSignal(e.target.value);
                setPage(0);
              }}
            >
              <option value="all">{t('Todas las señales')}</option>
              {SIGNAL_OPTIONS.map((signalOption) => (
                <option key={signalOption} value={signalOption}>{signalOption}</option>
              ))}
            </select>
            {hasFilters && (
              <button type="button" className="btn ghost sm" onClick={clearFilters}>
                {t('Quitar filtros')}
              </button>
            )}
          </div>
          <span className="card-sub">{loading ? t('Cargando…') : t('{count} operaciones', { count: total })}</span>
        </div>

        <HistoryTable items={items} loading={loading} lang={lang} t={t} onOpen={openDetail} />

        <nav className="pagination" aria-label={t('Paginación')}>
          <span>{t('Mostrando {from}–{to} de {total}', { from: items.length ? page * limit + 1 : 0, to: page * limit + items.length, total })}</span>
          <div className="hstack">
            <button type="button" className="btn sm" disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>
              <Icon name="chevronLeft" size={12} /> {t('Anterior')}
            </button>
            <span>{t('Página {page} / {pages}', { page: page + 1, pages })}</span>
            <button type="button" className="btn sm" disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)}>
              {t('Siguiente')} <Icon name="chevronRight" size={12} />
            </button>
          </div>
        </nav>
      </Card>

      <Modal open={!!detail} title={t('Detalle de la operación')} onClose={() => setDetail(null)} width={640}>
        {detail && (
          <>
            <div className="hstack" style={{ justifyContent: 'space-between' }}>
              <div>
                <span className={`pill direction ${detail.direction === 'long' ? 'success' : 'danger'}`}>{detail.direction === 'long' ? t('Larga') : t('Corta')}</span>{' '}
                <span className="chip">{detail.signal_type}</span>
              </div>
              <div className={detail.pnl >= 0 ? 'pos' : 'neg'} style={{ fontSize: 20, fontWeight: 700 }}>
                {moneySigned(detail.pnl)} <span style={{ fontSize: 12 }}>({num(detail.r_multiple)} R)</span>
              </div>
            </div>
            <div className="grid cols-2">
              <div className="kv">
                <div className="kv-row"><span className="kv-label">{t('Instrumento')}</span><span className="kv-value">{detail.symbol}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Cantidad')}</span><span className="kv-value">{t('{qty} contratos', { qty: detail.qty })}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Entrada')}</span><span className="kv-value mono">{num(detail.entry_price)} · {dateTimeET(detail.entry_ts)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Salida')}</span><span className="kv-value mono">{num(detail.exit_price)} · {dateTimeET(detail.exit_ts)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Duración')}</span><span className="kv-value mono">{duration(detail.duration_sec)}</span></div>
              </div>
              <div className="kv">
                <div className="kv-row"><span className="kv-label">{t('Stop loss')}</span><span className="kv-value mono neg">{num(detail.stop)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Take profit')}</span><span className="kv-value mono pos">{num(detail.target)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Bruto / comisiones')}</span><span className="kv-value mono">{moneySigned(detail.gross_pnl)} / -${num(detail.fees)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Riesgo')}</span><span className="kv-value mono">${num(detail.risk_amount)}</span></div>
                <div className="kv-row"><span className="kv-label">{t('R-múltiplo')}</span><span className={`kv-value mono ${detail.r_multiple >= 0 ? 'pos' : 'neg'}`}>{num(detail.r_multiple)} R</span></div>
                <div className="kv-row"><span className="kv-label">{t('MFE / MAE')}</span><span className="kv-value mono">{num(detail.mfe_r ?? 0)} R / {num(detail.mae_r ?? 0)} R</span></div>
                <div className="kv-row"><span className="kv-label">{t('Drawdown abierto')}</span><span className="kv-value mono neg">{money(-(detail.open_drawdown ?? 0))}</span></div>
                <div className="kv-row"><span className="kv-label">{t('Modo')}</span><span className="kv-value">{detail.mode === 'paper' ? t('Simulado') : 'LIVE'}</span></div>
              </div>
            </div>
            <div>
              <div className="section-title">{t('Motivo de entrada')}</div>
              <p style={{ margin: 0, fontSize: 11.5, color: 'var(--text-2)', lineHeight: 1.5 }}>{translateServerMessage(detail.entry_reason, lang)}</p>
            </div>
            <div>
              <div className="section-title">{t('Motivo de salida')}</div>
              <p style={{ margin: 0, fontSize: 11.5, color: 'var(--text-2)' }}>{exitReasonLabel(detail.exit_reason, lang)} ({detail.exit_reason})</p>
            </div>
            <div>
              <div className="section-title">{t('Diario')}</div>
              <div className="vstack" style={{ gap: 8 }}>
                <div className="field">
                  <label htmlFor="journal-notes">{t('Notas')}</label>
                  <textarea
                    id="journal-notes"
                    className="input"
                    rows={3}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder={t('Qué pasó y qué harías distinto')}
                  />
                </div>
                <div className="field">
                  <label htmlFor="journal-tags">{t('Etiquetas')}</label>
                  <input
                    id="journal-tags"
                    className="input"
                    value={tagsText}
                    onChange={(e) => setTagsText(e.target.value)}
                    placeholder={t('error, noticia, salida temprana')}
                  />
                  <span className="hint">{t('Separa las etiquetas con comas.')}</span>
                </div>
                <div className="field">
                  <label htmlFor="journal-screenshot">{t('Captura (ruta o URL)')}</label>
                  <input
                    id="journal-screenshot"
                    className="input"
                    value={screenshot}
                    onChange={(e) => setScreenshot(e.target.value)}
                    placeholder={t('https://... o capturas/operacion.png')}
                  />
                </div>
                {detail.screenshot && (
                  <div className="card-sub">
                    {t('Captura actual:')}{' '}
                    {/^https?:\/\//i.test(detail.screenshot) || detail.screenshot.startsWith('/') ? (
                      <a href={detail.screenshot} target="_blank" rel="noreferrer">{detail.screenshot}</a>
                    ) : (
                      detail.screenshot
                    )}
                  </div>
                )}
                {saveError && <div className="banner danger" role="alert">{renderUiMessage(saveError, lang, t)}</div>}
                <div className="hstack" style={{ justifyContent: 'space-between' }}>
                  <span className="card-sub" role="status">{saved ? t('Diario guardado.') : ''}</span>
                  <button className="btn primary" disabled={saving} onClick={saveJournal}>
                    {saving ? t('Guardando…') : t('Guardar diario')}
                  </button>
                </div>
              </div>
            </div>
            <div className="card-sub">{t('ID {id} · señal {signal}', { id: detail.id, signal: String((detail.meta as any)?.signal_id || '—') })}</div>
          </>
        )}
      </Modal>
    </div>
  );
}
