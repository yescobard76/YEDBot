import React, { useEffect, useMemo, useState } from 'react';
import { api, saveBlob } from '../api';
import { Card, Empty, Metric, Modal, Pill, SkeletonTable } from '../components/ui';
import { Icon } from '../icons';
import { buildReportHtml, loadReportTrades, reportFilename } from '../report';
import { useApp } from '../store';
import { Trade, TradesResponse, WeeklyReview } from '../types';
import { dateTimeET, duration, exitReasonLabel, money, moneySigned, num, pct } from '../utils';

const PERIODS = [
  { value: 'today', label: 'Hoy' },
  { value: 'week', label: 'Esta semana' },
  { value: 'month', label: 'Este mes' },
  { value: '30d', label: 'Últimos 30 días' },
  { value: 'all', label: 'Todo el historial' },
];

const SIGNALS = ['all', 'ORB', 'ORB+SMT', 'ORB+Retest', 'ORB+SMT+Retest'];

export default function HistoryPage() {
  const { snap, act } = useApp();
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
  const [saveError, setSaveError] = useState<string | null>(null);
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
      if (direction !== 'all') filterLabels.push(direction === 'long' ? 'Largas' : 'Cortas');
      if (result !== 'all') {
        filterLabels.push(
          result === 'win' ? 'Ganadoras' : result === 'loss' ? 'Perdedoras' : 'Breakeven',
        );
      }
      if (signal !== 'all') filterLabels.push(signal);
      const html = buildReportHtml({
        stats,
        trades,
        snapshot: snap,
        periodLabel: PERIODS.find((p) => p.value === period)?.label ?? period,
        filters: filterLabels,
        totalTrades: total,
      });
      saveBlob(new Blob([html], { type: 'text/html;charset=utf-8' }), reportFilename());
      return { message: 'Informe descargado' };
    });

  const openDetail = (trade: Trade) => {
    setDetail(trade);
    setNotes(trade.notes || '');
    setTagsText((trade.tags || []).join(', '));
    setScreenshot(trade.screenshot || '');
    setSaveError(null);
    setSaved(false);
  };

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
      setSaveError(e?.message || 'No se pudo guardar el diario');
    } finally {
      setSaving(false);
    }
  };

  const items = data?.items || [];
  const total = data?.total || 0;
  const pages = Math.max(1, Math.ceil(total / limit));
  const maxHistogram = weekly ? Math.max(...weekly.r_histogram.map((b) => b.count), 1) : 1;

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">Historial de operaciones</h1>
          <p className="page-sub">Todas las operaciones cerradas, con filtros y exportación.</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn" onClick={exportReport}>
            <Icon name="download" size={13} /> Exportar informe
          </button>
          <button type="button" className="btn primary" onClick={exportCsv}>
            <Icon name="download" size={13} /> Exportar CSV
          </button>
        </div>
      </div>

      <Card
        title="Resumen semanal"
        sub={weekly ? `Semana del ${weekly.week_start} al ${weekly.week_end}` : 'Cargando resumen…'}
        actions={weekly ? <span className="card-sub">{weekly.trades} operaciones</span> : undefined}
      >
        {weekly ? (
          <>
            <div className="grid cols-4">
              <Metric
                label="Expectativa"
                value={moneySigned(weekly.expectancy)}
                tone={weekly.expectancy > 0 ? 'pos' : weekly.expectancy < 0 ? 'neg' : 'neutral'}
                sub={`${num(weekly.expectancy_r)} R por operación`}
              />
              <Metric
                label="Win rate"
                value={pct(weekly.win_rate, 1)}
                sub={`${weekly.wins} ganadoras · ${weekly.losses} perdedoras`}
              />
              <Metric
                label="Profit factor"
                value={weekly.trades === 0 ? '—' : weekly.profit_factor === null ? '∞' : num(weekly.profit_factor)}
                sub={`P&L neto ${moneySigned(weekly.net_profit)}`}
              />
              <Metric
                label="Drawdown máx."
                value={pct(weekly.max_drawdown_pct, 2)}
                tone="neg"
                sub={money(-weekly.max_drawdown)}
              />
            </div>
            <div className="section-title" style={{ marginTop: 12 }}>Histograma de R</div>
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
          <span className="muted">Sin resumen semanal disponible.</span>
        )}
      </Card>

      <Card noBody>
        <div className="chart-toolbar">
          <div className="chart-toolbar-left">
            <select
              className="select"
              aria-label="Periodo"
              value={period}
              onChange={(e) => {
                setPeriod(e.target.value);
                setPage(0);
              }}
              style={{ width: 160 }}
            >
              {PERIODS.map((p) => (
                <option key={p.value} value={p.value}>{p.label}</option>
              ))}
            </select>
            <select
              className="select"
              aria-label="Dirección"
              value={direction}
              onChange={(e) => {
                setDirection(e.target.value);
                setPage(0);
              }}
              style={{ width: 140 }}
            >
              <option value="all">Todas</option>
              <option value="long">Largas</option>
              <option value="short">Cortas</option>
            </select>
            <select
              className="select"
              aria-label="Resultado"
              value={result}
              onChange={(e) => {
                setResult(e.target.value);
                setPage(0);
              }}
              style={{ width: 130 }}
            >
              <option value="all">Todos</option>
              <option value="win">Ganadoras</option>
              <option value="loss">Perdedoras</option>
              <option value="be">Breakeven</option>
            </select>
            <select
              className="select"
              aria-label="Tipo de señal"
              value={signal}
              onChange={(e) => {
                setSignal(e.target.value);
                setPage(0);
              }}
              style={{ width: 180 }}
            >
              <option value="all">Todas las señales</option>
              {SIGNALS.filter((s) => s !== 'all').map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            {hasFilters && (
              <button type="button" className="btn ghost sm" onClick={clearFilters}>
                Limpiar filtros
              </button>
            )}
          </div>
          <span className="card-sub">{loading ? 'Cargando…' : `${total} operaciones`}</span>
        </div>

        <div className="table-wrap" aria-busy={loading}>
          {loading && !items.length ? (
            <SkeletonTable rows={6} cols={6} label="Cargando operaciones…" />
          ) : items.length ? (
            <table className="table">
              <thead>
                <tr>
                  <th>Fecha y hora (ET)</th><th>Instrumento</th><th>Dirección</th><th>Cant.</th>
                  <th>Entrada</th><th>Salida</th><th>SL</th><th>TP</th><th>Resultado</th><th>R</th>
                  <th>Duración</th><th>Tipo de señal</th><th>Motivo salida</th><th>Diario</th>
                </tr>
              </thead>
              <tbody>
                {items.map((t) => (
                  <tr
                    key={t.id}
                    className="clickable"
                    tabIndex={0}
                    aria-haspopup="dialog"
                    onClick={() => openDetail(t)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault();
                        openDetail(t);
                      }
                    }}
                  >
                    <td className="mono">
                      <div>{dateTimeET(t.exit_ts)}</div>
                      <div className="muted" style={{ fontSize: 9.5, marginTop: 2 }}>Entrada {dateTimeET(t.entry_ts)}</div>
                    </td>
                    <td className="strong">{t.symbol}</td>
                    <td><Pill tone={t.direction === 'long' ? 'success' : 'danger'} className="direction">{t.direction === 'long' ? 'Larga' : 'Corta'}</Pill></td>
                    <td>{t.qty}</td>
                    <td className="mono">{num(t.entry_price)}</td>
                    <td className="mono">{num(t.exit_price)}</td>
                    <td className="mono neg">{num(t.stop)}</td>
                    <td className="mono pos">{num(t.target)}</td>
                    <td className={`result ${t.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(t.pnl)}</td>
                    <td className={t.r_multiple >= 0 ? 'pos' : 'neg'}>{num(t.r_multiple)}</td>
                    <td className="mono">{duration(t.duration_sec)}</td>
                    <td><span className="chip">{t.signal_type}</span></td>
                    <td className="muted">{exitReasonLabel(t.exit_reason)}</td>
                    <td>
                      <div className="hstack" style={{ gap: 4, flexWrap: 'wrap' }}>
                        {(t.tags || []).map((tag) => (
                          <span key={tag} className="chip">{tag}</span>
                        ))}
                        {t.notes ? <span className="chip">Nota</span> : null}
                        {!t.tags?.length && !t.notes ? <span className="muted">—</span> : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <Empty
              title="Sin operaciones en el periodo"
              text="Prueba con otro periodo o quita los filtros. Las operaciones aparecen aquí cuando el bot las cierra."
              icon="history"
            />
          )}
        </div>

        <nav className="pagination" aria-label="Paginación">
          <span>Mostrando {items.length ? page * limit + 1 : 0}–{page * limit + items.length} de {total}</span>
          <div className="hstack">
            <button type="button" className="btn sm" disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>
              <Icon name="chevronLeft" size={12} /> Anterior
            </button>
            <span>Página {page + 1} / {pages}</span>
            <button type="button" className="btn sm" disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)}>
              Siguiente <Icon name="chevronRight" size={12} />
            </button>
          </div>
        </nav>
      </Card>

      <Modal open={!!detail} title="Detalle de la operación" onClose={() => setDetail(null)} width={640}>
        {detail && (
          <>
            <div className="hstack" style={{ justifyContent: 'space-between' }}>
              <div>
                <span className={`pill direction ${detail.direction === 'long' ? 'success' : 'danger'}`}>{detail.direction === 'long' ? 'Larga' : 'Corta'}</span>{' '}
                <span className="chip">{detail.signal_type}</span>
              </div>
              <div className={detail.pnl >= 0 ? 'pos' : 'neg'} style={{ fontSize: 20, fontWeight: 700 }}>
                {moneySigned(detail.pnl)} <span style={{ fontSize: 12 }}>({num(detail.r_multiple)} R)</span>
              </div>
            </div>
            <div className="grid cols-2">
              <div className="kv">
                <div className="kv-row"><span className="kv-label">Instrumento</span><span className="kv-value">{detail.symbol}</span></div>
                <div className="kv-row"><span className="kv-label">Cantidad</span><span className="kv-value">{detail.qty} contratos</span></div>
                <div className="kv-row"><span className="kv-label">Entrada</span><span className="kv-value mono">{num(detail.entry_price)} · {dateTimeET(detail.entry_ts)}</span></div>
                <div className="kv-row"><span className="kv-label">Salida</span><span className="kv-value mono">{num(detail.exit_price)} · {dateTimeET(detail.exit_ts)}</span></div>
                <div className="kv-row"><span className="kv-label">Duración</span><span className="kv-value mono">{duration(detail.duration_sec)}</span></div>
              </div>
              <div className="kv">
                <div className="kv-row"><span className="kv-label">Stop Loss</span><span className="kv-value mono neg">{num(detail.stop)}</span></div>
                <div className="kv-row"><span className="kv-label">Take Profit</span><span className="kv-value mono pos">{num(detail.target)}</span></div>
                <div className="kv-row"><span className="kv-label">Bruto / comisiones</span><span className="kv-value mono">{moneySigned(detail.gross_pnl)} / -${num(detail.fees)}</span></div>
                <div className="kv-row"><span className="kv-label">Riesgo</span><span className="kv-value mono">${num(detail.risk_amount)}</span></div>
                <div className="kv-row"><span className="kv-label">R-múltiplo</span><span className={`kv-value mono ${detail.r_multiple >= 0 ? 'pos' : 'neg'}`}>{num(detail.r_multiple)} R</span></div>
                <div className="kv-row"><span className="kv-label">MFE / MAE</span><span className="kv-value mono">{num(detail.mfe_r ?? 0)} R / {num(detail.mae_r ?? 0)} R</span></div>
                <div className="kv-row"><span className="kv-label">Drawdown abierto</span><span className="kv-value mono neg">{money(-(detail.open_drawdown ?? 0))}</span></div>
                <div className="kv-row"><span className="kv-label">Modo</span><span className="kv-value">{detail.mode === 'paper' ? 'Paper' : detail.mode}</span></div>
              </div>
            </div>
            <div>
              <div className="section-title">Motivo de entrada</div>
              <p style={{ margin: 0, fontSize: 11.5, color: 'var(--text-2)', lineHeight: 1.5 }}>{detail.entry_reason}</p>
            </div>
            <div>
              <div className="section-title">Motivo de salida</div>
              <p style={{ margin: 0, fontSize: 11.5, color: 'var(--text-2)' }}>{exitReasonLabel(detail.exit_reason)} ({detail.exit_reason})</p>
            </div>
            <div>
              <div className="section-title">Diario</div>
              <div className="vstack" style={{ gap: 8 }}>
                <div className="field">
                  <label htmlFor="journal-notes">Notas</label>
                  <textarea
                    id="journal-notes"
                    className="input"
                    rows={3}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Qué pasó y qué harías distinto"
                  />
                </div>
                <div className="field">
                  <label htmlFor="journal-tags">Etiquetas</label>
                  <input
                    id="journal-tags"
                    className="input"
                    value={tagsText}
                    onChange={(e) => setTagsText(e.target.value)}
                    placeholder="error, noticia, salida temprana"
                  />
                  <span className="hint">Separa las etiquetas con comas.</span>
                </div>
                <div className="field">
                  <label htmlFor="journal-screenshot">Captura (ruta o URL)</label>
                  <input
                    id="journal-screenshot"
                    className="input"
                    value={screenshot}
                    onChange={(e) => setScreenshot(e.target.value)}
                    placeholder="https://... o capturas/operacion.png"
                  />
                </div>
                {detail.screenshot && (
                  <div className="card-sub">
                    Captura actual:{' '}
                    {/^https?:\/\//i.test(detail.screenshot) || detail.screenshot.startsWith('/') ? (
                      <a href={detail.screenshot} target="_blank" rel="noreferrer">{detail.screenshot}</a>
                    ) : (
                      detail.screenshot
                    )}
                  </div>
                )}
                {saveError && <div className="banner danger">{saveError}</div>}
                <div className="hstack" style={{ justifyContent: 'space-between' }}>
                  <span className="card-sub">{saved ? 'Diario guardado.' : ''}</span>
                  <button className="btn primary" disabled={saving} onClick={saveJournal}>
                    {saving ? 'Guardando…' : 'Guardar diario'}
                  </button>
                </div>
              </div>
            </div>
            <div className="card-sub">ID {detail.id} · señal {String((detail.meta as any)?.signal_id || '—')}</div>
          </>
        )}
      </Modal>
    </div>
  );
}
