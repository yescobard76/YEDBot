import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { api, saveBlob } from '../api';
import { AreaChart, BarsChart, Card, Donut, Empty, Metric, Pill } from '../components/ui';
import PnlCalendar from '../components/PnlCalendar';
import MonteCarloCard from '../components/MonteCarloCard';
import AnalyticsCard from '../components/AnalyticsCard';
import { Icon } from '../icons';
import { buildReportHtml, loadReportTrades, reportFilename } from '../report';
import { useApp } from '../store';
import {
  BacktestResult,
  PresetCatalogEntry,
  PresetCatalogResponse,
  PresetCatalogSample,
  PresetComparisonResponse,
  Stats,
} from '../types';
import { dateTimeET, drawdownSeries, elapsed, money, moneySigned, num, pct } from '../utils';
import { TFunction, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';

const PERIODS = [
  { value: 'all', label: 'Todo' },
  { value: '30d', label: '30 días' },
  { value: 'month', label: 'Este mes' },
  { value: 'week', label: 'Esta semana' },
];

type Tab = 'resumen' | 'rendimiento' | 'direccion' | 'hora' | 'mes';

const ACTIVE_WINDOW_SEARCH_LIMIT = 3;

const formatMoney0 = (v: number) => `$${num(v, 0)}`;
const formatPct2 = (v: number) => `${num(v, 2)}%`;

const SAMPLE_TITLES: Record<string, string> = {
  activity: 'Muestra con actividad',
  no_trades: 'Muestra sin operaciones',
  insufficient: 'Muestra insuficiente',
};

function sampleOrigin(sample: PresetCatalogSample, t: TFunction): string {
  const kind = sample.kind === 'csv' ? t('CSV real') : t('sintético');
  const file =
    sample.file_name ||
    sample.path ||
    (sample.kind === 'csv' ? t('CSV configurado') : t('generador sintético'));
  const series = sample.series_mode === 'adjusted' ? t('serie ajustada') : t('serie raw');
  return t('{kind} · {file} · {series}{rolls}', {
    kind,
    file,
    series,
    rolls: sample.exclude_roll_sessions ? t(' · rolls excluidos') : '',
  });
}

function daysDetailFromTrades(result: BacktestResult): BacktestResult['days_detail'] {
  if (result.days_detail?.length) return result.days_detail;
  const byDate = new Map<string, { date: string; pnl: number; trades: number }>();
  for (const trade of result.trades || []) {
    const date = dateTimeET(trade.exit_ts).slice(0, 10);
    const row = byDate.get(date) ?? { date, pnl: 0, trades: 0 };
    row.pnl += Number(trade.pnl) || 0;
    row.trades += 1;
    byDate.set(date, row);
  }
  let equity = Number(result.config?.risk?.initial_capital ?? 0);
  return Array.from(byDate.values())
    .sort((a, b) => a.date.localeCompare(b.date))
    .map((row) => {
      equity += row.pnl;
      return {
        date: row.date,
        pnl: Math.round(row.pnl * 100) / 100,
        trades: row.trades,
        equity: Math.round(equity * 100) / 100,
      };
    });
}

function normalizeSavedBacktest(result: BacktestResult): BacktestResult {
  return {
    ...result,
    data_quality: result.data_quality ?? (result.data_source === 'csv' ? 'historical' : 'simulated'),
    is_synthetic: result.is_synthetic ?? result.data_source !== 'csv',
    days_detail: daysDetailFromTrades(result),
  };
}

export default function StatsPage() {
  const { snap, act } = useApp();
  const { lang, t } = useI18n();
  const [period, setPeriod] = useState('all');
  const [stats, setStats] = useState<Stats | null>(snap?.stats || null);
  const [tab, setTab] = useState<Tab>('resumen');
  const [days, setDays] = useState(20);
  const [startDate, setStartDate] = useState('');
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<UiMessage | null>(null);
  const [bt, setBt] = useState<BacktestResult | null>(null);
  const [loadedSavedBacktest, setLoadedSavedBacktest] = useState(false);
  const [variants, setVariants] = useState<BacktestResult[]>([]);
  const savedBacktestRequest = useRef(0);
  const [presetDays, setPresetDays] = useState(20);
  const [presetStartDate, setPresetStartDate] = useState('');
  const [presetRunning, setPresetRunning] = useState(false);
  const [presetError, setPresetError] = useState<UiMessage | null>(null);
  const [presetComparison, setPresetComparison] = useState<PresetComparisonResponse | null>(null);
  const [presetCatalog, setPresetCatalog] = useState<PresetCatalogResponse | null>(null);
  const [presetSearching, setPresetSearching] = useState(false);
  const [presetSearchMessage, setPresetSearchMessage] = useState<UiMessage | null>(null);
  const [presetResultKey, setPresetResultKey] = useState<string | null>(null);
  const uid = useId();
  const daysId = `stats-days-${uid}`;
  const startDateId = `stats-start-${uid}`;
  const presetDaysId = `preset-days-${uid}`;
  const presetStartDateId = `preset-start-${uid}`;
  const presetInputKey = `${presetDays}|${presetStartDate}`;
  const presetWindowStart =
    presetComparison?.dataset?.sessions?.dates?.[0] ??
    presetComparison?.dataset?.selected_range?.first_et?.slice(0, 10) ??
    null;
  const presetSessionList = presetComparison?.dataset?.all_sessions ?? [];
  const presetCurrentIndex = presetWindowStart
    ? presetSessionList.indexOf(presetWindowStart)
    : -1;
  const activeWindowCandidates =
    presetComparison?.sample.status === 'no_trades' && presetCurrentIndex > 0
      ? Array.from(
          { length: Math.min(ACTIVE_WINDOW_SEARCH_LIMIT, presetCurrentIndex) },
          (_, offset) => presetSessionList[presetCurrentIndex - 1 - offset],
        )
      : [];

  useEffect(() => {
    let alive = true;
    api
      .stats(period === 'all' ? undefined : period)
      .then((s) => alive && setStats(s))
      .catch(() => alive && setStats(null));
    return () => {
      alive = false;
    };
  }, [period, snap?.stats.trades]);

  useEffect(() => {
    let alive = true;
    api
      .presetCatalog()
      .then((catalog) => alive && setPresetCatalog(catalog))
      .catch(() => alive && setPresetCatalog(null));
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    const requestId = ++savedBacktestRequest.current;
    let alive = true;
    api
      .latestBacktest()
      .then(({ result }) => {
        if (!alive || requestId !== savedBacktestRequest.current || !result) return;
        setBt(normalizeSavedBacktest(result));
        setLoadedSavedBacktest(true);
        const savedDays = Number(result.config?.days);
        if (Number.isInteger(savedDays) && savedDays >= 3 && savedDays <= 250) setDays(savedDays);
        const savedStart = result.dataset?.requested_start;
        if (savedStart) setStartDate(savedStart);
      })
      .catch(() => {
        /* No hay backtest guardado o el endpoint no está disponible. */
      });
    return () => {
      alive = false;
    };
  }, []);

  const s = stats || snap?.stats;
  const equity = useMemo(() => (s?.equity_curve || []).map((p) => ({ ts: p.ts, value: p.equity })), [s]);
  const equityPeriod = equity.length > 1
    ? `${dateTimeET(equity[0].ts)} → ${dateTimeET(equity[equity.length - 1].ts)} · ${elapsed(equity[equity.length - 1].ts - equity[0].ts)}`
    : null;
  const dd = useMemo(() => drawdownSeries(s?.equity_curve || []).map((p) => ({ ts: p.ts, value: p.dd })), [s]);
  const backtestPeriod = bt?.equity && bt.equity.length > 1
    ? `${dateTimeET(bt.equity[0].ts)} → ${dateTimeET(bt.equity[bt.equity.length - 1].ts)} · ${elapsed(bt.equity[bt.equity.length - 1].ts - bt.equity[0].ts)}`
    : null;

  const weekly = useMemo(() => {
    if (!s?.daily?.length) return [];
    const buckets = new Map<string, number>();
    for (const day of s.daily) {
      const date = new Date(`${day.key}T12:00:00`);
      const monday = new Date(date);
      const dayIdx = (date.getDay() + 6) % 7;
      monday.setDate(date.getDate() - dayIdx);
      const key = monday.toISOString().slice(5, 10);
      buckets.set(key, (buckets.get(key) || 0) + day.pnl);
    }
    return Array.from(buckets.entries()).map(([label, value]) => ({ label, value }));
  }, [s]);
  const dailyItems = useMemo(() => (s?.daily ?? []).map((d) => ({ label: translateServerMessage(d.label, lang), value: d.pnl })), [s, lang]);
  const weekdayItems = useMemo(() => (s?.by_weekday ?? []).map((d) => ({ label: translateServerMessage(d.label, lang), value: d.pnl })), [s, lang]);
  const signalItems = useMemo(() => (s?.by_signal ?? []).map((d) => ({ label: translateServerMessage(d.label, lang), value: d.pnl })), [s, lang]);
  const directionItems = useMemo(() => (s?.by_direction ?? []).map((d) => ({ label: translateServerMessage(d.label, lang), value: d.pnl })), [s, lang]);
  const hourItems = useMemo(() => (s?.by_hour ?? []).map((h) => ({ label: translateServerMessage(h.label, lang), value: h.pnl })), [s, lang]);
  const donutSegments = useMemo(
    () => [
      { label: t('Ganadoras'), value: s?.wins ?? 0, color: '#18c37e' },
      { label: t('Perdedoras'), value: s?.losses ?? 0, color: '#f6465d' },
      { label: t('Empate'), value: s?.breakeven ?? 0, color: '#637389' },
    ],
    [s, t],
  );
  const byDay = useMemo(() => s?.by_day ?? [], [s]);
  const btEquityPoints = useMemo(
    () => (bt?.equity ?? []).map((p) => ({ ts: p.ts, value: p.equity })),
    [bt],
  );
  const btDaysItems = useMemo(
    () => (bt?.days_detail ?? []).map((d) => ({ label: d.date.slice(5), value: d.pnl })),
    [bt],
  );
  const defaultPresets = useMemo<PresetCatalogEntry[]>(
    () =>
      presetCatalog
        ? presetCatalog.default
            .map((key) => presetCatalog.presets.find((preset) => preset.key === key))
            .filter((preset): preset is PresetCatalogEntry => Boolean(preset))
        : [],
    [presetCatalog],
  );

  const runBacktest = async (compare: boolean) => {
    savedBacktestRequest.current += 1;
    setLoadedSavedBacktest(false);
    setRunning(true);
    setError(null);
    setBt(null);
    setVariants([]);
    try {
      const result = await api.backtest({ days, compare, start_date: startDate || undefined });
      if (compare) setVariants(result.variants || []);
      else setBt(result);
    } catch (e: any) {
      setError(uiServer(e?.message, 'El backtest falló'));
    } finally {
      setRunning(false);
    }
  };

  const runPresetComparison = async () => {
    const resultKey = presetInputKey;
    setPresetRunning(true);
    setPresetError(null);
    setPresetSearchMessage(null);
    setPresetComparison(null);
    setPresetResultKey(null);
    try {
      const result = await api.presets({
        days: presetDays,
        start_date: presetStartDate || undefined,
      });
      setPresetComparison(result);
      setPresetResultKey(resultKey);
    } catch (e: any) {
      setPresetError(e?.message ? { server: e.message } : { key: 'La comparación de presets falló' });
    } finally {
      setPresetRunning(false);
    }
  };

  const searchActiveWindow = async () => {
    if (presetSearching || !activeWindowCandidates.length) return;
    setPresetSearching(true);
    setPresetError(null);
    try {
      for (let index = 0; index < activeWindowCandidates.length; index += 1) {
        const start = activeWindowCandidates[index];
        setPresetSearchMessage({
          key: 'Probando ventana {index}/{total}: {start}…',
          vars: { index: index + 1, total: activeWindowCandidates.length, start },
        });
        const probe = await api.presets({
          days: 3,
          presets: ['baseline'],
          start_date: start,
          persist: false,
        });
        if (probe.sample.status !== 'activity') continue;
        const result = await api.presets({ days: 3, start_date: start, persist: false });
        setPresetDays(3);
        setPresetStartDate(start);
        setPresetComparison(result);
        setPresetResultKey(`3|${start}`);
        setPresetSearchMessage({ key: 'Ventana con actividad encontrada desde {start}.', vars: { start } });
        return;
      }
      setPresetSearchMessage({
        key: 'Sin actividad en las {count} ventanas anteriores probadas.',
        vars: { count: activeWindowCandidates.length },
      });
    } catch (e: any) {
      setPresetSearchMessage(e?.message ? { server: e.message } : { key: 'La búsqueda de ventana falló' });
    } finally {
      setPresetSearching(false);
    }
  };

  if (!snap || !s) return null;
  const noTrades = s.trades === 0;

  const exportReport = () =>
    act(async () => {
      const { trades, total } = await loadReportTrades({ period });
      const periodLabel = t(PERIODS.find((p) => p.value === period)?.label ?? period);
      const html = buildReportHtml({
        stats: s,
        trades,
        snapshot: snap,
        periodLabel,
        totalTrades: total,
        lang,
      });
      saveBlob(new Blob([html], { type: 'text/html;charset=utf-8' }), reportFilename(undefined, lang));
      return { message: 'Informe descargado' };
    });
  const presetSample = presetComparison?.sample;
  const presetStale = Boolean(presetComparison && presetResultKey !== presetInputKey);
  const catalogOrigin = presetCatalog ? sampleOrigin(presetCatalog.sample, t) : null;
  const provenance = bt?.dataset?.id ? bt.dataset : variants[0]?.dataset;
  const contractText = provenance
    ? Object.entries(provenance.contracts || {})
        .flatMap(([symbol, contracts]) => (contracts || []).map((contract) => `${symbol}:${contract}`))
        .join(' · ') || t('sin contrato declarado')
    : '';
  const presetDataset = presetComparison?.dataset;
  const presetRange = presetDataset?.selected_range;
  const sampleTitle = presetSample ? SAMPLE_TITLES[presetSample.status] : undefined;

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Estadísticas y rendimiento')}</h1>
          <p className="page-sub">{t('Métricas calculadas solo con operaciones registradas por el motor.')}</p>
        </div>
        <div className="page-actions">
          <div className="segmented" role="group" aria-label={t('Periodo')}>
            {PERIODS.map((p) => (
              <button
                key={p.value}
                type="button"
                className={`seg-btn ${period === p.value ? 'active' : ''}`}
                aria-pressed={period === p.value}
                onClick={() => setPeriod(p.value)}
              >
                {t(p.label)}
              </button>
            ))}
          </div>
          <button type="button" className="btn" onClick={exportReport}>
            <Icon name="download" size={13} /> {t('Exportar informe')}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() =>
              act(async () => {
                const blob = await api.exportTrades({ period });
                saveBlob(blob, 'trades.csv');
                return { message: 'CSV descargado' };
              })
            }
          >
            <Icon name="download" size={13} /> CSV
          </button>
        </div>
      </div>

      {noTrades && (
        <div className="banner info" style={{ marginBottom: 12 }}>
          <Icon name="alert" size={15} />
          <div>
            {t('No hay operaciones en este periodo, así que las métricas están a cero. Ejecuta el motor o un backtest para ver datos reales.')}
          </div>
        </div>
      )}

      <div className="grid cols-6" style={{ marginBottom: 12 }}>
        <Card bodyClass="tight"><Metric label={t('Aciertos')} value={pct(s.win_rate, 1)} sub={t('{wins}G / {losses}P', { wins: s.wins, losses: s.losses })} /></Card>
        <Card bodyClass="tight"><Metric label={t('Profit factor')} value={s.trades === 0 ? '—' : s.profit_factor === null ? '∞' : num(s.profit_factor)} sub={t('Bruto G / P')} /></Card>
        <Card bodyClass="tight"><Metric label={t('Expectativa')} value={moneySigned(s.expectancy)} tone={s.expectancy >= 0 ? 'pos' : 'neg'} sub={t('Por operación')} /></Card>
        <Card bodyClass="tight"><Metric label={t('Beneficio neto')} value={moneySigned(s.net_profit)} tone={s.net_profit >= 0 ? 'pos' : 'neg'} sub={t('{count} operaciones', { count: s.trades })} /></Card>
        <Card bodyClass="tight"><Metric label={t('Drawdown máx.')} value={pct(s.max_drawdown_pct, 2)} tone="neg" sub={money(-s.max_drawdown)} /></Card>
        <Card bodyClass="tight">
          <Metric label={t('Sharpe / Sortino')} value={`${s.sharpe === null ? '—' : num(s.sharpe)} / ${s.sortino === null ? '—' : num(s.sortino)}`} sub={t('Anualizado (252)')} />
        </Card>
        <Card bodyClass="tight"><Metric label={t('Promedio R')} value={num(s.avg_r)} tone={s.avg_r >= 0 ? 'pos' : 'neg'} sub={t('Total {total} R', { total: num(s.total_r) })} /></Card>
        <Card bodyClass="tight"><Metric label={t('MFE medio')} value={`${num(s.avg_mfe_r ?? 0)} R`} tone="pos" sub={t('Excursión favorable')} /></Card>
        <Card bodyClass="tight"><Metric label={t('MAE medio')} value={`${num(s.avg_mae_r ?? 0)} R`} tone="neg" sub={t('Excursión adversa')} /></Card>
        <Card bodyClass="tight"><Metric label={t('Drawdown abierto máx.')} value={money(-(s.max_open_drawdown ?? 0))} tone="neg" sub={t('P&L no realizado')} /></Card>
        <Card bodyClass="tight"><Metric label={t('Ganancia media')} value={s.wins === 0 ? '—' : moneySigned(s.avg_win)} tone="pos" sub={s.trades === 0 ? '—' : t('Mejor {value}', { value: moneySigned(s.best_trade) })} /></Card>
        <Card bodyClass="tight"><Metric label={t('Pérdida media')} value={s.losses === 0 ? '—' : moneySigned(s.avg_loss)} tone="neg" sub={s.trades === 0 ? '—' : t('Peor {value}', { value: moneySigned(s.worst_trade) })} /></Card>
        <Card bodyClass="tight"><Metric label={t('Racha ganadora')} value={s.best_win_streak} sub={t('Perdedora {value}', { value: s.worst_loss_streak })} /></Card>
        <Card bodyClass="tight"><Metric label={t('Comisiones')} value={money(s.fees)} sub={t('Acumuladas')} /></Card>
        <Card bodyClass="tight"><Metric label={t('Duración media')} value={`${Math.round(s.avg_duration_sec / 60)} min`} sub={t('{count} cerradas', { count: s.trades })} /></Card>
      </div>

      <Card noBody>
        <div className="tab-row" role="group" aria-label={t('Vistas de estadísticas')}>
          {[
            ['resumen', 'Resumen'],
            ['rendimiento', 'Rendimiento'],
            ['direccion', 'Por dirección'],
            ['hora', 'Por hora'],
            ['mes', 'Por mes'],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`tab ${tab === key ? 'active' : ''}`}
              aria-pressed={tab === key}
              onClick={() => setTab(key as Tab)}
            >
              {t(label)}
            </button>
          ))}
        </div>

        {tab === 'resumen' && (
          <div className="grid cols-2 stats-tab-panel">
            <Card title={t('Curva de equidad')} actions={<span className="card-sub">{money(s.equity_curve.length ? s.equity_curve[s.equity_curve.length - 1].equity : snap.risk.equity)}</span>}>
              {equity.length > 1 ? <><AreaChart points={equity} height={190} formatValue={formatMoney0} />{equityPeriod && <div className="chart-period mono">{equityPeriod}</div>}</> : <Empty title={t('Sin curva todavía')} text={t('Se dibuja cuando haya operaciones cerradas.')} />}
            </Card>
            <Card title={t('Drawdown')} actions={<span className="card-sub neg">{pct(s.max_drawdown_pct, 2)}</span>}>
              {dd.length > 1 ? <AreaChart points={dd} height={190} color="#f6465d" formatValue={formatPct2} /> : <Empty title={t('Sin drawdown registrado')} text={t('Aparece cuando la curva baja desde un máximo.')} />}
            </Card>
            <Card title={t('Distribución de resultados')}>
              <Donut
                segments={donutSegments}
                centerLabel={pct(s.win_rate, 1)}
                centerSub={t('Aciertos').toUpperCase()}
              />
            </Card>
            <Card title={t('Resultados diarios')} actions={<span className="card-sub">{t('P&L por sesión')}</span>}>
              <BarsChart items={dailyItems} height={150} showEvery={Math.max(1, Math.ceil(s.daily.length / 8))} />
            </Card>
          </div>
        )}

        {tab === 'rendimiento' && (
          <div className="grid cols-2 stats-tab-panel">
            <Card title={t('Resultado diario')}>
              <BarsChart items={dailyItems} height={170} showEvery={Math.max(1, Math.ceil(s.daily.length / 8))} />
            </Card>
            <Card title={t('Resultado semanal')}>
              <BarsChart items={weekly} height={170} showEvery={Math.max(1, Math.ceil(weekly.length / 8))} />
            </Card>
            <Card title={t('Resultados por día de la semana')}>
              <BarsChart items={weekdayItems} height={150} />
            </Card>
            <Card title={t('Tipos de señal')}>
              <BarsChart items={signalItems} height={150} />
            </Card>
            <Card title={t('Rachas')} className="span-2">
              <div className="grid cols-4">
                <Metric label={t('Mejor racha ganadora')} value={s.best_win_streak} tone="pos" sub={t('operaciones')} />
                <Metric label={t('Peor racha perdedora')} value={s.worst_loss_streak} tone="neg" sub={t('operaciones')} />
                <Metric label={t('Ganancia media R')} value={s.wins === 0 ? '—' : num(s.avg_win_r)} tone="pos" />
                <Metric label={t('Pérdida media R')} value={s.losses === 0 ? '—' : num(s.avg_loss_r)} tone="neg" />
              </div>
            </Card>
          </div>
        )}

        {tab === 'direccion' && (
          <div className="grid cols-2 stats-tab-panel">
            <Card title={t('Resultado por dirección')}>
              {s.by_direction.length ? (
                <div className="table-wrap" role="region" aria-label={t('Tabla por dirección')} tabIndex={0}>
                  <table className="table">
                    <thead><tr><th>{t('Dirección')}</th><th>{t('Operaciones')}</th><th>{t('Aciertos')}</th><th className="right">P&L</th></tr></thead>
                    <tbody>
                      {s.by_direction.map((d) => (
                        <tr key={d.key}>
                          <td><Pill tone={d.key === 'long' ? 'success' : 'danger'} className="direction">{translateServerMessage(d.label, lang)}</Pill></td>
                          <td>{d.trades}</td>
                          <td>{pct(d.win_rate, 1)}</td>
                          <td className={`right ${d.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(d.pnl)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <Empty title={t('Sin operaciones')} text={t('Todavía no hay operaciones en este periodo.')} />}
            </Card>
            <Card title={t('Distribución de P&L')}>
              <BarsChart items={directionItems} height={180} />
            </Card>
          </div>
        )}

        {tab === 'hora' && (
          <div className="grid cols-2 stats-tab-panel">
            <Card title={t('P&L por hora (ET)')}>
              <BarsChart items={hourItems} height={200} />
            </Card>
            <Card title={t('Detalle por hora')}>
              {s.by_hour.length ? (
                <div className="table-wrap" role="region" aria-label={t('Tabla por hora')} tabIndex={0}>
                  <table className="table">
                    <thead><tr><th>{t('Hora')}</th><th>{t('Operaciones')}</th><th>{t('Aciertos')}</th><th className="right">P&L</th></tr></thead>
                    <tbody>
                      {s.by_hour.map((h) => (
                        <tr key={h.key}>
                          <td className="mono">{h.label}</td>
                          <td>{h.trades}</td>
                          <td>{pct(h.win_rate, 1)}</td>
                          <td className={`right ${h.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(h.pnl)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <Empty title={t('Sin operaciones')} text={t('Todavía no hay operaciones en este periodo.')} />}
            </Card>
          </div>
        )}

        {tab === 'mes' && (
          <div className="stats-tab-panel">
            <PnlCalendar days={byDay} />
            <Card title={t('Resultado mensual')} noBody>
              {s.monthly.length ? (
                <div className="table-wrap" role="region" aria-label={t('Tabla mensual')} tabIndex={0}>
                  <table className="table">
                    <thead><tr><th>{t('Mes')}</th><th>{t('Operaciones')}</th><th>{t('Ganadoras')}</th><th>{t('Aciertos')}</th><th className="right">P&L</th></tr></thead>
                    <tbody>
                      {s.monthly.map((m) => (
                        <tr key={m.key}>
                          <td className="strong">{translateServerMessage(m.label, lang)}</td>
                          <td>{m.trades}</td>
                          <td>{m.wins}</td>
                          <td>{pct(m.win_rate, 1)}</td>
                          <td className={`right ${m.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(m.pnl)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <Empty title={t('Sin operaciones mensuales')} text={t('Cuando cierres operaciones verás el resumen por mes.')} />}
            </Card>
          </div>
        )}
      </Card>

      <div style={{ marginTop: 12, marginBottom: 12 }}>
        <MonteCarloCard snap={snap} period={period} />
      </div>

      <div style={{ marginBottom: 12 }}>
        <AnalyticsCard snap={snap} period={period} />
      </div>

      <Card
        title={<><Icon name="chart" size={14} /> {t('Backtest')}</>}
        sub={t('Motor independiente. Los backtests sintéticos se etiquetan como tales y no representan el mercado real.')}
        actions={<span className="card-sub">{t('Datos del sistema · comisiones y slippage incluidos')}</span>}
      >
        <div className="hstack" style={{ marginBottom: 12 }}>
          <div className="field stats-field-sm">
            <label htmlFor={daysId}>{t('Sesiones')}</label>
            <input id={daysId} className="input" type="number" min={3} max={250} value={days} onChange={(e) => setDays(Number(e.target.value) || 20)} />
          </div>
          <button type="button" className="btn primary" disabled={running} onClick={() => runBacktest(false)}>
            <Icon name="play" size={12} /> {running ? t('Ejecutando…') : t('Ejecutar backtest')}
          </button>
          <button type="button" className="btn" disabled={running} onClick={() => runBacktest(true)}>
            <Icon name="stats" size={13} /> {t('Comparar 4 variantes')}
          </button>
          <div className="field stats-field-md">
            <label htmlFor={startDateId}>{t('Muestra desde (opcional)')}</label>
            <input id={startDateId} className="input" type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          {running && <span className="spinner" style={{ width: 16, height: 16 }} />}
          <span className="muted" style={{ fontSize: 10.5 }}>
            {t('ORB · ORB+SMT · ORB+retesteo · completa')}
          </span>
        </div>

        {error && <div className="banner danger" role="alert" style={{ marginBottom: 12 }}><Icon name="alert" size={14} /><div>{renderUiMessage(error, lang, t)}</div></div>}

        {loadedSavedBacktest && bt && (
          <div className="banner info" style={{ marginBottom: 12 }} data-loaded-backtest="true">
            <Icon name="history" size={14} />
            <div>
              <strong>{t('Último backtest guardado.')}</strong> {translateServerMessage(bt.label, lang)} · {dateTimeET(bt.created_ts / 1000)}
            </div>
          </div>
        )}

        {(bt?.is_synthetic || variants.some((v) => v.is_synthetic)) && (
          <div className="banner warn" style={{ marginBottom: 12 }}>
            <Icon name="alert" size={14} />
            <div>
              {t('Resultado sobre')} <strong>{t('datos sintéticos generados')}</strong>{' '}
              {t('por el simulador de replay, no sobre historia real del MNQ. Sirve para validar la lógica, no para estimar rentabilidad. Importa un CSV real para un backtest válido.')}
            </div>
          </div>
        )}

        {provenance && (
          <div className="banner info" style={{ marginBottom: 12, alignItems: 'flex-start' }}>
            <Icon name="shield" size={15} />
            <div style={{ width: '100%' }}>
              <div>
                <strong>{t('Procedencia del dataset')}</strong>{' '}
                <span className="mono">{provenance.id.slice(0, 12)}…</span>{' '}
                <span className="muted">
                  {t('· {kind}', { kind: provenance.kind === 'csv' ? 'CSV' : t('sintético') })}
                  {provenance.selection === 'start_date' && provenance.requested_start
                    ? t(' · desde {start}', { start: provenance.requested_start })
                    : t(' · {count} sesiones', { count: provenance.sessions?.count ?? 0 })}
                </span>
              </div>
              <div className="muted" style={{ marginTop: 3 }}>
                {provenance.file_name || provenance.path || provenance.generator || '—'}
                {t(' · {count}/{available} sesiones', { count: provenance.sessions?.count ?? 0, available: provenance.sessions?.available ?? 0 })}
                {provenance.selected_range?.first_et && provenance.selected_range?.last_et
                  ? ` · ${provenance.selected_range.first_et} → ${provenance.selected_range.last_et}`
                  : ''}
                {' · '}{contractText}
                {provenance.series_mode ? t(' · serie {series}', { series: provenance.series_mode === 'adjusted' ? t('ajustada') : 'raw' }) : ''}
                {provenance.roll_sessions?.length ? t(' · {count} roll(s)', { count: provenance.roll_sessions.length }) : ''}
                {provenance.excluded_sessions?.length ? t(' · {count} sesión(es) de roll excluida(s)', { count: provenance.excluded_sessions.length }) : ''}
                {provenance.file_hash ? t(' · hash {hash}…', { hash: provenance.file_hash.slice(0, 10) }) : ''}
              </div>
            </div>
          </div>
        )}

        {bt && !variants.length && (
          <>
            <div className="grid cols-4" style={{ marginBottom: 12 }}>
              <Metric label={t('Operaciones')} value={bt.metrics.trades} sub={t('{count} sesiones', { count: bt.metrics.days_traded })} />
              <Metric label={t('Aciertos')} value={pct(bt.metrics.win_rate, 1)} sub={t('{wins}G / {losses}P', { wins: bt.metrics.wins, losses: bt.metrics.losses })} />
              <Metric label={t('Profit factor')} value={bt.metrics.profit_factor === null ? '∞' : num(bt.metrics.profit_factor)} />
              <Metric label={t('Beneficio neto')} value={moneySigned(bt.metrics.net_profit)} tone={bt.metrics.net_profit >= 0 ? 'pos' : 'neg'} />
              <Metric label={t('Drawdown máx.')} value={pct(bt.metrics.max_drawdown_pct, 2)} tone="neg" />
              <Metric label={t('MFE medio')} value={`${num(bt.metrics.avg_mfe_r ?? 0)} R`} tone="pos" />
              <Metric label={t('MAE medio')} value={`${num(bt.metrics.avg_mae_r ?? 0)} R`} tone="neg" />
              <Metric label={t('Drawdown abierto')} value={money(-(bt.metrics.max_open_drawdown ?? 0))} tone="neg" />
              <Metric label="Sharpe" value={bt.metrics.sharpe === null ? '—' : num(bt.metrics.sharpe)} />
              <Metric label="Sortino" value={bt.metrics.sortino === null ? '—' : num(bt.metrics.sortino)} />
              <Metric label={t('Expectativa')} value={moneySigned(bt.metrics.expectancy)} tone={bt.metrics.expectancy >= 0 ? 'pos' : 'neg'} />
            </div>
            <div className="grid cols-2">
              <div>
                <div className="section-title">{t('Curva de equidad')}</div>
                <AreaChart points={btEquityPoints} height={180} formatValue={formatMoney0} />
                {backtestPeriod && <div className="chart-period mono">{backtestPeriod}</div>}
              </div>
              <div>
                <div className="section-title">{t('Resultado por sesión')}</div>
                <BarsChart items={btDaysItems} height={150} showEvery={2} />
              </div>
            </div>
          </>
        )}

        {bt?.diagnostics?.ambiguous_bars && bt.diagnostics.ambiguous_bars.count > 0 && (
          <div className="banner warn" style={{ marginTop: 12, alignItems: 'flex-start' }}>
            <Icon name="alert" size={15} />
            <div style={{ width: '100%' }}>
              <strong>{t('Informe de velas ambiguas: {count}', { count: bt.diagnostics.ambiguous_bars.count })}</strong>{' '}
              <span className="muted">{t('Se tocaron SL y TP en la misma vela; se resolvió con SL primero.')}</span>
              <div className="table-wrap" role="region" aria-label={t('Tabla de velas ambiguas')} tabIndex={0} style={{ marginTop: 8 }}>
                <table className="table">
                  <thead><tr><th>{t('Hora ET')}</th><th>{t('Dirección')}</th><th>{t('Apertura')}</th><th>SL</th><th>TP</th><th>{t('Hueco SL')}</th><th>{t('Resolución')}</th></tr></thead>
                  <tbody>
                    {bt.diagnostics.ambiguous_bars.items.slice(0, 12).map((item) => (
                      <tr key={`${item.ts}-${item.trade_id || item.direction}`}>
                        <td className="mono">{dateTimeET(item.ts)}</td>
                        <td>{item.direction === 'long' ? t('Larga') : t('Corta')}</td>
                        <td className="mono">{num(item.open)}</td>
                        <td className="mono neg">{num(item.stop)}</td>
                        <td className="mono pos">{num(item.target)}</td>
                        <td>{item.gap_stop ? t('Sí') : t('No')}</td>
                        <td>{t('Stop loss primero')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {bt.diagnostics.ambiguous_bars.count > 12 && (
                <div className="muted" style={{ marginTop: 5 }}>{t('Mostrando las primeras 12; el JSON del backtest conserva el informe completo.')}</div>
              )}
            </div>
          </div>
        )}

        {variants.length > 0 && (
          <div className="table-wrap" role="region" aria-label={t('Tabla de variantes')} tabIndex={0}>
            <table className="table">
              <thead>
                <tr><th>{t('Variante')}</th><th>Ops.</th><th>{t('Aciertos')}</th><th>PF</th><th>{t('Expectativa')}</th><th>{t('Neto')}</th><th>{t('Drawdown máx.')}</th><th>Amb.</th><th>Sharpe</th><th>{t('R medio')}</th><th>{t('Días+')}</th></tr>
              </thead>
              <tbody>
                {variants.map((v) => (
                  <tr key={v.variant || v.id}>
                    <td className="strong">{translateServerMessage(v.label, lang)}</td>
                    <td>{v.metrics.trades}</td>
                    <td>{pct(v.metrics.win_rate, 1)}</td>
                    <td>{v.metrics.profit_factor === null ? '∞' : num(v.metrics.profit_factor)}</td>
                    <td className={v.metrics.expectancy >= 0 ? 'pos' : 'neg'}>{moneySigned(v.metrics.expectancy)}</td>
                    <td className={v.metrics.net_profit >= 0 ? 'pos' : 'neg'}>{moneySigned(v.metrics.net_profit)}</td>
                    <td className="neg">{pct(v.metrics.max_drawdown_pct, 2)}</td>
                    <td>{v.diagnostics?.ambiguous_bars?.count ?? 0}</td>
                    <td>{v.metrics.sharpe === null ? '—' : num(v.metrics.sharpe)}</td>
                    <td>{num(v.metrics.avg_r)}</td>
                    <td>{v.metrics.winning_days}/{v.metrics.days_traded}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!bt && !variants.length && !running && (
          <Empty title={t('Sin backtest ejecutado')} text={t('Ejecuta una simulación para comparar variantes con comisiones y slippage.')} icon="chart" />
        )}
      </Card>

      <div style={{ marginTop: 12 }}>
        <Card
          title={<><Icon name="stats" size={14} /> {t('Comparación de presets')}</>}
          sub={
            presetCatalog
              ? t('{count} presets por defecto sobre el mismo dataset. Solo simulación: no altera la configuración activa.', { count: presetCatalog.count })
              : t('Catálogo de presets del servidor. Solo simulación: no altera la configuración activa.')
          }
          actions={
            <span className="card-sub">
              {presetComparison
                ? t('{presets} presets · {sessions} sesiones', { presets: presetComparison.comparison.length, sessions: presetComparison.sessions })
                : presetCatalog
                  ? t('{count} presets por defecto', { count: presetCatalog.count })
                  : t('Catálogo no disponible')}
            </span>
          }
        >
          <div className="banner info" style={{ marginBottom: 12 }}>
            <Icon name="shield" size={15} />
            <div>
              <strong>{t('La configuración activa no cambia.')}</strong>{' '}
              {translateServerMessage(presetCatalog?.note, lang) ||
                t('No se pudo cargar el aviso del catálogo; los presets se aplican solo a esta simulación.')}
            </div>
          </div>

          <div className="hstack" style={{ marginBottom: 12 }}>
            <div className="field stats-field-sm">
              <label htmlFor={presetDaysId}>{t('Sesiones')}</label>
              <input
                id={presetDaysId}
                className="input"
                type="number"
                min={3}
                max={250}
                value={presetDays}
                onChange={(e) => setPresetDays(Number(e.target.value) || 20)}
              />
            </div>
            <div className="field stats-field-md">
              <label htmlFor={presetStartDateId}>{t('Muestra desde (opcional)')}</label>
              <input
                id={presetStartDateId}
                className="input"
                type="date"
                value={presetStartDate}
                onChange={(e) => setPresetStartDate(e.target.value)}
              />
            </div>
            <button type="button" className="btn primary" disabled={presetRunning} onClick={runPresetComparison}>
              <Icon name="stats" size={13} /> {presetRunning ? t('Comparando…') : t('Comparar presets')}
            </button>
            {presetComparison?.sample.status === 'no_trades' && activeWindowCandidates.length > 0 && (
              <button
                type="button"
                className="btn"
                disabled={presetSearching || presetRunning}
                onClick={searchActiveWindow}
                title={t('Prueba ventanas anteriores de 3 sesiones solo cuando pulses este botón')}
              >
                <Icon name="search" size={13} />{' '}
                {presetSearching ? t('Buscando ventana…') : t('Buscar ventana con actividad')}
              </button>
            )}
            {presetRunning && <span className="spinner" style={{ width: 16, height: 16 }} />}
            <span className="muted" style={{ fontSize: 10.5 }}>
              {presetCatalog
                ? t('Baseline + {count} {variant}', {
                    count: Math.max(presetCatalog.count - 1, 0),
                    variant: t(presetCatalog.count - 1 === 1 ? 'variante' : 'variantes'),
                  })
                : t('Catálogo no disponible')}
            </span>
          </div>

          {presetComparison?.sample.status === 'no_trades' && (
            <div className="muted" style={{ marginBottom: 8, fontSize: 10.5 }}>
              {activeWindowCandidates.length
                ? t('La búsqueda no se ejecuta sola: probará hasta {count} ventana(s) anteriores de 3 sesiones al pulsar el botón.', { count: activeWindowCandidates.length })
                : t('No hay ventanas anteriores de 3 sesiones en este dataset para buscar.')}
            </div>
          )}

          {presetSearchMessage && (
            <div className="banner info" role="status" style={{ marginBottom: 12 }} data-search-message>
              <Icon name="search" size={14} />
              <div>{renderUiMessage(presetSearchMessage, lang, t)}</div>
            </div>
          )}

          {presetCatalog && (
            <div className="muted" style={{ marginBottom: 8, fontSize: 10.5, lineHeight: 1.6 }}>
              <strong>{t('{count} presets', { count: presetCatalog.total })}</strong> {t('en el catálogo')} ·{' '}
              <strong>{t('{count} por defecto', { count: presetCatalog.count })}</strong>
              {defaultPresets.length
                ? `: ${defaultPresets.map((preset) => translateServerMessage(preset.label, lang)).join(' · ')}`
                : ''}
            </div>
          )}

          {presetError && (
            <div className="banner danger" role="alert" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={14} />
              <div>{renderUiMessage(presetError, lang, t)}</div>
            </div>
          )}

          {presetComparison && presetStale && (
            <div className="banner warn" role="status" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={14} />
              <div>
                <strong>{t('Resultado obsoleto.')}</strong>{' '}
                {t('Cambiaste la fecha o las sesiones desde esta comparación. Vuelve a comparar para actualizar la tabla.')}
              </div>
            </div>
          )}

          {presetSample && (
            <div
              className={`banner ${presetSample.status === 'activity' ? 'success' : 'warn'}`}
              role="status"
              style={{ marginBottom: 12 }}
              data-sample-status={presetSample.status}
            >
              <Icon name={presetSample.status === 'activity' ? 'shield' : 'alert'} size={15} />
              <div>
                <strong>{sampleTitle ? t(sampleTitle) : presetSample.status}.</strong>{' '}
                {translateServerMessage(presetSample.detail, lang)}
              </div>
            </div>
          )}

          {presetComparison?.is_synthetic && (
            <div className="banner warn" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={14} />
              <div>
                {t('Resultado sobre')} <strong>{t('datos sintéticos')}</strong>{' '}
                {t('generados por el simulador. No representa historia real del MNQ ni sirve para estimar rentabilidad.')}
              </div>
            </div>
          )}

          {!presetComparison && catalogOrigin && (
            <div className="muted" style={{ marginBottom: 8, fontSize: 10.5 }}>
              <strong>{t('Procedencia de la muestra configurada:')}</strong> {catalogOrigin}
            </div>
          )}

          {presetComparison && (
            <>
              <div className="muted" style={{ marginBottom: 8, fontSize: 10.5 }}>
                <strong>{t('Procedencia de la muestra:')}</strong>{' '}
                {t('{sessions} sesiones · {kind}', {
                  sessions: presetComparison.sessions,
                  kind: presetComparison.data_source === 'csv' ? t('CSV real') : t('sintético'),
                })}
                {presetDataset?.file_name
                  ? ` · ${presetDataset.file_name}`
                  : presetDataset?.path
                    ? ` · ${presetDataset.path}`
                    : ''}
                {presetRange && presetRange.first_et && presetRange.last_et
                  ? ` · ${presetRange.first_et} → ${presetRange.last_et}`
                  : ''}
              </div>

              <div className="table-wrap" role="region" aria-label={t('Tabla de presets')} tabIndex={0} style={presetStale ? { opacity: 0.55 } : undefined}>
                <table className="table">
                  <thead>
                    <tr>
                      <th>Preset</th>
                      <th className="right">Ops.</th>
                      <th className="right">{t('Señales')}</th>
                      <th className="right">{t('Aciertos')}</th>
                      <th className="right">PF</th>
                      <th className="right">{t('Expectativa')}</th>
                      <th className="right">{t('Neto')}</th>
                      <th className="right">{t('Drawdown')}</th>
                      <th className="right">SL</th>
                      <th className="right">{t('Ticks stop')}</th>
                      <th className="right">{t('Topes')}</th>
                      <th className="right">{t('Cant. 0')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {presetComparison.comparison.map((row) => (
                      <tr key={row.preset} title={translateServerMessage(row.description, lang)}>
                        <td>
                          <strong>{translateServerMessage(row.label, lang)}</strong>
                          <div className="card-sub mono">{row.preset}</div>
                        </td>
                        <td className="right">{row.trades}</td>
                        <td className="right">{row.signals}</td>
                        <td className="right">{pct(row.win_rate, 1)}</td>
                        <td className="right">
                          {row.trades === 0 ? '—' : row.profit_factor === null ? '∞' : num(row.profit_factor)}
                        </td>
                        <td className={`right ${row.expectancy >= 0 ? 'pos' : 'neg'}`}>
                          {moneySigned(row.expectancy)}
                        </td>
                        <td className={`right ${row.net_profit >= 0 ? 'pos' : 'neg'}`}>
                          {moneySigned(row.net_profit)}
                        </td>
                        <td className="right neg">{money(row.max_drawdown)}</td>
                        <td className="right">{row.stop_losses}</td>
                        <td className="right">{num(row.avg_stop_ticks, 1)}</td>
                        <td className="right">{row.stop_cap_sessions}</td>
                        <td className="right">{row.qty_zero_sessions}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="muted" style={{ marginTop: 8, fontSize: 10.5, lineHeight: 1.5 }}>
                {t('Mismas métricas que la terminal.')} <strong>{t('Topes')}</strong>: {t('sesiones con al menos un rechazo por stop >')}{' '}
                <code>max_sl_ticks</code>; <strong>{t('Cant. 0')}</strong>: {t('sesiones sin contratos por tamaño de posición. No son operaciones.')}
              </div>
            </>
          )}

          {!presetComparison && !presetRunning && (
            <Empty
              title={t('Sin comparación de presets')}
              text={
                presetCatalog
                  ? t('Ejecuta la comparación para ver los {count} presets default sobre el mismo dataset, sin tocar la configuración activa.', { count: presetCatalog.count })
                  : t('Ejecuta la comparación para ver los presets default sobre el mismo dataset, sin tocar la configuración activa.')
              }
              icon="stats"
            />
          )}
        </Card>
      </div>
    </div>
  );
}
