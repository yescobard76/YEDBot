import { api } from './api';
import type { EquityPoint, Snapshot, Stats, Trade } from './types';
import { dateTimeET, duration, exitReasonLabel, money, moneySigned, num, pct } from './utils';
import { Lang, translate } from './i18n';

export const REPORT_PAGE_SIZE = 500;
export const REPORT_MAX_TRADES = 2000;

export interface ReportInput {
  stats: Stats;
  trades: Trade[];
  snapshot: Snapshot | null;
  periodLabel: string;
  filters?: string[];
  generatedAt?: number;
  totalTrades?: number;
  lang?: Lang;
}

export interface ReportTrades {
  trades: Trade[];
  total: number;
}

export function escapeHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function tradeDateRange(trades: Trade[]): { from: number; to: number } | null {
  let from = Infinity;
  let to = -Infinity;
  for (const trade of trades) {
    if (Number.isFinite(trade.entry_ts)) from = Math.min(from, trade.entry_ts);
    if (Number.isFinite(trade.exit_ts)) to = Math.max(to, trade.exit_ts);
  }
  return Number.isFinite(from) && Number.isFinite(to) ? { from, to } : null;
}

export function reportDateRange(
  trades: Trade[],
  stats: Stats,
  totalTrades?: number,
): { from: number | null; to: number | null } {
  const total = totalTrades ?? trades.length;
  const truncated = total > trades.length;
  if (!truncated) {
    const fromTrades = tradeDateRange(trades);
    if (fromTrades) return fromTrades;
  }
  const curve = stats.equity_curve || [];
  if (curve.length > 1) {
    return { from: curve[0].ts, to: curve[curve.length - 1].ts };
  }
  const fallback = tradeDateRange(trades);
  if (fallback) return fallback;
  return { from: null, to: null };
}

export function reportFilename(generatedAt = Math.floor(Date.now() / 1000), lang: Lang = 'es'): string {
  const date = dateTimeET(generatedAt).slice(0, 10);
  const base = lang === 'en' ? 'yedbot_report' : 'informe_yedbot';
  return date && date !== '—' ? `${base}_${date}.html` : `${base}.html`;
}

export async function loadReportTrades(
  filters: Record<string, string | number>,
  maxTrades = REPORT_MAX_TRADES,
): Promise<ReportTrades> {
  const trades: Trade[] = [];
  let total = 0;
  for (let offset = 0; offset < maxTrades; offset += REPORT_PAGE_SIZE) {
    const limit = Math.min(REPORT_PAGE_SIZE, maxTrades - offset);
    const res = await api.trades({ ...filters, limit, offset });
    const items: Trade[] = res?.items || [];
    total = Number(res?.total) || 0;
    trades.push(...items);
    if (items.length < limit || trades.length >= total) break;
  }
  return { trades, total };
}

function entryReferenceLabel(value: string, lang: Lang): string {
  const map: Record<string, string> = {
    or_mid: 'Mitad del OR',
    or_retracement: 'Retroceso del OR',
    breakout_level: 'Nivel de ruptura',
    half_leg: 'Mitad de la pierna',
    none: 'Entrada directa',
  };
  const label = map[value];
  return label ? translate(lang, label) : value;
}

function triggerLabel(value: string, lang: Lang): string {
  const map: Record<string, string> = {
    close: 'Cierre de vela',
    touch: 'Toque del nivel',
  };
  const label = map[value];
  return label ? translate(lang, label) : value;
}

function stopModeLabel(value: string, lang: Lang): string {
  const map: Record<string, string> = {
    structural: 'Estructural',
    or_mid: 'Mitad del OR',
    atr: 'ATR',
    confirmation: 'Confirmación',
  };
  const label = map[value];
  return label ? translate(lang, label) : value;
}

function configItems(snapshot: Snapshot | null, lang: Lang): Array<{ label: string; value: string }> {
  const tr = (key: string, vars?: Record<string, string | number>) => translate(lang, key, vars);
  const settings = (snapshot?.settings ?? {}) as Record<string, any>;
  const strategy = (settings.strategy ?? {}) as Record<string, any>;
  const risk = (settings.risk ?? {}) as Record<string, any>;
  const orb = (settings.orb ?? {}) as Record<string, any>;
  const execution = (settings.execution ?? {}) as Record<string, any>;
  const smt = (settings.smt ?? {}) as Record<string, any>;
  const session = snapshot?.session;
  const data = snapshot?.data;
  const items: Array<{ label: string; value: string }> = [];
  const push = (label: string, value: string) => items.push({ label, value });

  push(tr('Instrumento'), String(snapshot?.instrument || settings.instrument || 'MNQ'));
  const reference = snapshot?.reference_symbol || settings.reference_symbol;
  const comparison = snapshot?.comparison_symbol || settings.comparison_symbol;
  if (reference || comparison) {
    push(tr('Referencia / SMT'), `${reference || '—'} / ${comparison || '—'}`);
  }
  push(tr('Modo'), snapshot?.mode === 'live' ? tr('Live trading') : tr('Paper trading'));
  const dataLabel = data?.label ? translate(lang, String(data.label)) : data?.kind;
  if (dataLabel) push(tr('Datos'), String(dataLabel));

  const initialCapital = risk.initial_capital ?? snapshot?.risk?.initial_capital;
  if (initialCapital !== undefined && initialCapital !== null) {
    push(tr('Capital inicial'), money(Number(initialCapital)));
  }
  if (risk.risk_per_trade_pct !== undefined) {
    push(tr('Riesgo por operación'), pct(Number(risk.risk_per_trade_pct), 1));
  }
  if (risk.max_daily_loss_pct !== undefined) {
    push(tr('Límite de pérdida diaria'), pct(Number(risk.max_daily_loss_pct), 1));
  }
  if (risk.max_trades_per_day !== undefined) {
    push(tr('Máx. operaciones/día'), String(risk.max_trades_per_day));
  }
  if (risk.max_contracts !== undefined) {
    push(tr('Máx. contratos'), String(risk.max_contracts));
  }
  if (risk.max_sl_ticks !== undefined) {
    push(tr('Stop máximo (ticks)'), tr('{ticks} ticks', { ticks: risk.max_sl_ticks }));
  }
  if (strategy.tp_rr !== undefined) {
    push(tr('Take profit'), `${num(Number(strategy.tp_rr), 1)} R`);
  }
  if (strategy.entry_reference) {
    push(tr('Referencia de entrada'), entryReferenceLabel(String(strategy.entry_reference), lang));
  }
  if (strategy.entry_trigger) {
    push(tr('Disparador'), triggerLabel(String(strategy.entry_trigger), lang));
  }
  if (strategy.sl_mode) {
    push(tr('Stop loss'), stopModeLabel(String(strategy.sl_mode), lang));
  }
  if (strategy.confirm_tf) {
    push(tr('Confirmación'), String(strategy.confirm_tf));
  }
  if (strategy.use_smt !== undefined || smt.enabled !== undefined) {
    const smtOn = strategy.use_smt !== false && smt.enabled !== false;
    push(tr('SMT'), smtOn ? tr('Sí') : tr('No'));
  }
  const orStart = orb.start || session?.or_start;
  const orEnd = orb.end || session?.or_end;
  if (orStart || orEnd) {
    push(tr('Opening Range'), `${orStart || '—'}–${orEnd || '—'} ET`);
  }
  const windowStart = risk.trade_window_start || session?.trade_window_start;
  const windowEnd = risk.trade_window_end || session?.trade_window_end;
  if (windowStart || windowEnd) {
    push(tr('Ventana de operación'), `${windowStart || '—'}–${windowEnd || '—'} ET`);
  }
  const closeTime = risk.session_close_time || session?.close_time;
  if (closeTime) push(tr('Cierre de sesión'), `${closeTime} ET`);
  if (execution.commission_per_contract_side !== undefined) {
    push(
      tr('Comisión'),
      tr('{value} por contrato y lado', { value: money(Number(execution.commission_per_contract_side)) }),
    );
  }
  if (execution.slippage_ticks !== undefined) {
    const ticks = Number(execution.slippage_ticks);
    push(tr('Slippage'), tr(ticks === 1 ? '{ticks} tick' : '{ticks} ticks', { ticks }));
  }
  const timezone = orb.timezone || session?.timezone;
  if (timezone) push(tr('Zona horaria'), String(timezone));
  return items;
}

function equityChart(points: EquityPoint[], lang: Lang): string {
  const tr = (key: string, vars?: Record<string, string | number>) => translate(lang, key, vars);
  if (points.length < 2) {
    return `<p class="empty">${escapeHtml(tr('Sin curva de equidad todavía. Se dibuja cuando hay operaciones cerradas.'))}</p>`;
  }
  const width = 760;
  const height = 230;
  const left = 68;
  const right = 14;
  const top = 14;
  const bottom = 28;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const values = points.map((point) => point.equity);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || Math.abs(max) || 1;
  const xAt = (index: number) => left + (index / (points.length - 1)) * plotW;
  const yAt = (value: number) => top + (1 - (value - min) / span) * plotH;
  const coords = points.map((point, index) => [xAt(index), yAt(point.equity)] as const);
  const line = coords
    .map(([x, y], index) => `${index === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`)
    .join(' ');
  const baseY = (top + plotH).toFixed(1);
  const area = `${line} L${xAt(points.length - 1).toFixed(1)},${baseY} L${left},${baseY} Z`;
  const up = points[points.length - 1].equity >= points[0].equity;
  const stroke = up ? '#0f8a5f' : '#c53030';
  const fill = up ? 'rgba(15, 138, 95, 0.12)' : 'rgba(197, 48, 48, 0.10)';
  const grid = [0, 0.5, 1]
    .map((ratio) => {
      const y = top + ratio * plotH;
      const value = max - ratio * span;
      return (
        `<line x1="${left}" y1="${y.toFixed(1)}" x2="${width - right}" y2="${y.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/>` +
        `<text x="${left - 8}" y="${(y + 3).toFixed(1)}" text-anchor="end" class="axis">${escapeHtml(money(value, 0))}</text>`
      );
    })
    .join('');
  const firstDate = dateTimeET(points[0].ts).slice(0, 10);
  const lastDate = dateTimeET(points[points.length - 1].ts).slice(0, 10);
  const last = coords[coords.length - 1];
  const startEquity = money(points[0].equity);
  const endEquity = money(points[points.length - 1].equity);
  return (
    `<svg viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-label="${escapeHtml(tr('Curva de equidad de {count} puntos', { count: points.length }))}">` +
    grid +
    `<path d="${area}" fill="${fill}"/>` +
    `<path d="${line}" fill="none" stroke="${stroke}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>` +
    `<circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="3.5" fill="${stroke}"/>` +
    `<text x="${left}" y="${height - 8}" class="axis">${escapeHtml(firstDate)}</text>` +
    `<text x="${width - right}" y="${height - 8}" text-anchor="end" class="axis">${escapeHtml(lastDate)}</text>` +
    `</svg>` +
    `<div class="chart-foot"><span>${escapeHtml(tr('Inicio: {value}', { value: startEquity }))}</span><span>${escapeHtml(tr('Final: {value}', { value: endEquity }))}</span></div>`
  );
}

function tradesTable(trades: Trade[], totalTrades: number, lang: Lang): string {
  const tr = (key: string, vars?: Record<string, string | number>) => translate(lang, key, vars);
  if (!trades.length) {
    return `<p class="empty">${escapeHtml(tr('Sin operaciones en este periodo.'))}</p>`;
  }
  const rows = trades
    .map((trade) => {
      const direction = trade.direction === 'long' ? tr('Larga') : tr('Corta');
      const pnlTone = trade.pnl > 0 ? 'pos' : trade.pnl < 0 ? 'neg' : '';
      const rTone = trade.r_multiple > 0 ? 'pos' : trade.r_multiple < 0 ? 'neg' : '';
      const [datePart, timePart] = dateTimeET(trade.exit_ts).replace(' ET', '').split(' ');
      return (
        `<tr>` +
        `<td class="mono"><div>${escapeHtml(datePart)}</div><div class="time">${escapeHtml(timePart)}</div></td>` +
        `<td>${escapeHtml(trade.symbol)}</td>` +
        `<td>${escapeHtml(direction)}</td>` +
        `<td class="num">${escapeHtml(trade.qty)}</td>` +
        `<td class="num mono">${escapeHtml(num(trade.entry_price))}</td>` +
        `<td class="num mono">${escapeHtml(num(trade.exit_price))}</td>` +
        `<td class="num mono ${pnlTone}">${escapeHtml(moneySigned(trade.pnl))}</td>` +
        `<td class="num mono ${rTone}">${escapeHtml(num(trade.r_multiple))}</td>` +
        `<td class="num mono">${escapeHtml(duration(trade.duration_sec))}</td>` +
        `<td>${escapeHtml(trade.signal_type)}</td>` +
        `<td>${escapeHtml(exitReasonLabel(trade.exit_reason, lang))}</td>` +
        `</tr>`
      );
    })
    .join('');
  const truncated =
    totalTrades > trades.length
      ? `<p class="note">${escapeHtml(tr('Se muestran las {shown} operaciones más recientes de {total}.', { shown: trades.length, total: totalTrades }))}</p>`
      : '';
  return (
    `<div class="table-wrap"><table>` +
    `<thead><tr>` +
    `<th>${escapeHtml(tr('Salida (ET)'))}</th><th>${escapeHtml(tr('Instrumento'))}</th><th>${escapeHtml(tr('Dirección'))}</th><th class="num">${escapeHtml(tr('Cant.'))}</th>` +
    `<th class="num">${escapeHtml(tr('Entrada'))}</th><th class="num">${escapeHtml(tr('Salida'))}</th><th class="num">${escapeHtml(tr('Resultado'))}</th>` +
    `<th class="num">R</th><th class="num">${escapeHtml(tr('Duración'))}</th><th>${escapeHtml(tr('Señal'))}</th><th>${escapeHtml(tr('Motivo de salida'))}</th>` +
    `</tr></thead><tbody>${rows}</tbody></table></div>${truncated}`
  );
}

const REPORT_CSS = `
:root { color-scheme: light; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html { background: #f1f5f9; }
body {
  margin: 0;
  padding: 28px 16px 40px;
  background: #f1f5f9;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
}
.report {
  max-width: 900px;
  margin: 0 auto;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 30px 34px 26px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
}
.head { display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; padding-bottom: 18px; border-bottom: 2px solid #0f172a; }
.kicker { margin: 0 0 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #2563eb; }
h1 { margin: 0; font-size: 26px; line-height: 1.15; letter-spacing: -0.02em; }
.sub { margin: 6px 0 0; color: #475569; font-size: 12.5px; }
.meta { margin: 0; display: grid; gap: 6px; text-align: right; font-size: 11px; }
.meta dt { color: #64748b; font-size: 9.5px; text-transform: uppercase; letter-spacing: 0.08em; }
.meta dd { margin: 0; font-weight: 600; font-variant-numeric: tabular-nums; }
.warn { margin-top: 16px; padding: 10px 12px; border: 1px solid #f59e0b; border-radius: 8px; background: #fffbeb; color: #78350f; font-size: 11.5px; }
section { margin-top: 24px; }
h2 { margin: 0 0 10px; font-size: 13px; letter-spacing: 0.04em; text-transform: uppercase; color: #334155; }
h2 .count { margin-left: 6px; font-size: 11px; font-weight: 600; color: #64748b; text-transform: none; letter-spacing: 0; }
.metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.metric { border: 1px solid #e2e8f0; border-radius: 8px; padding: 9px 11px; background: #f8fafc; }
.metric .label { display: block; font-size: 9.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: #64748b; }
.metric .value { display: block; margin-top: 2px; font-size: 17px; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }
.metric .sub { display: block; margin-top: 1px; font-size: 10px; color: #64748b; }
.pos { color: #0f8a5f; }
.neg { color: #c53030; }
.chart { border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 12px 8px; background: #ffffff; }
.chart svg { display: block; width: 100%; height: auto; }
.chart .axis { font-size: 10px; fill: #64748b; font-family: inherit; }
.chart-foot { display: flex; justify-content: space-between; gap: 12px; margin-top: 4px; padding: 0 2px; font-size: 10.5px; color: #64748b; font-variant-numeric: tabular-nums; }
.config-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 28px; border-top: 1px solid #e2e8f0; }
.config-item { display: flex; justify-content: space-between; gap: 14px; padding: 6px 0; border-bottom: 1px solid #eef2f7; font-size: 11.5px; }
.config-item span { color: #64748b; }
.config-item strong { font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }
.table-wrap { border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; }
table { width: 100%; border-collapse: collapse; font-size: 9.5px; }
thead th { background: #f1f5f9; color: #475569; font-size: 8.5px; text-transform: uppercase; letter-spacing: 0.05em; text-align: left; padding: 6px 6px; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }
tbody td { padding: 5px 6px; border-bottom: 1px solid #eef2f7; vertical-align: top; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:nth-child(even) td { background: #fafcff; }
.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 9px; }
.time { color: #64748b; }
.empty { margin: 0; padding: 16px; border: 1px dashed #cbd5e1; border-radius: 8px; color: #64748b; font-size: 11.5px; text-align: center; }
.note { margin: 6px 0 0; font-size: 10px; color: #64748b; }
footer { margin-top: 26px; padding-top: 12px; border-top: 1px solid #e2e8f0; color: #64748b; font-size: 10px; }
footer p { margin: 0 0 2px; }
@media print {
  @page { size: A4; margin: 12mm; }
  html, body { background: #ffffff; }
  body { padding: 0; font-size: 11px; }
  .report { max-width: none; border: 0; border-radius: 0; padding: 0; box-shadow: none; }
  .metrics, .chart, .config-grid { break-inside: avoid; }
  table { font-size: 8.5px; }
  thead th { padding: 4px 4px; font-size: 7.5px; white-space: normal; }
  tbody td { padding: 4px 4px; }
  .mono { font-size: 8px; }
  thead { display: table-header-group; }
  tr { break-inside: avoid; }
  h2 { break-after: avoid; }
}
@media (max-width: 640px) {
  .head { flex-direction: column; }
  .meta { text-align: left; }
  .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .config-grid { grid-template-columns: minmax(0, 1fr); }
}
`.trim();

export function buildReportHtml(input: ReportInput): string {
  const { stats, snapshot, periodLabel } = input;
  const lang = input.lang ?? 'es';
  const tr = (key: string, vars?: Record<string, string | number>) => translate(lang, key, vars);
  const generatedAt = input.generatedAt ?? Math.floor(Date.now() / 1000);
  const trades = [...(input.trades || [])].sort((a, b) => a.exit_ts - b.exit_ts);
  const totalTrades = input.totalTrades ?? trades.length;
  const filters = (input.filters || []).filter(Boolean);
  const settings = (snapshot?.settings ?? {}) as Record<string, any>;
  const instrument = snapshot?.instrument || settings.instrument || 'MNQ';
  const modeLabel = snapshot?.mode === 'live' ? tr('Live trading') : tr('Paper trading');
  const data = snapshot?.data;
  const simulated = Boolean(
    data?.simulated ||
      data?.quality === 'simulated' ||
      data?.kind === 'simulated' ||
      data?.kind === 'synthetic',
  );
  const range = reportDateRange(trades, stats, totalTrades);
  const rangeText =
    range.from !== null && range.to !== null
      ? `${dateTimeET(range.from).slice(0, 10)} → ${dateTimeET(range.to).slice(0, 10)} (ET)`
      : tr('Sin operaciones');
  const generatedText = dateTimeET(generatedAt);

  const profitFactor =
    stats.trades === 0 ? '—' : stats.profit_factor === null ? '∞' : num(stats.profit_factor);
  const tone = (value: number) => (value > 0 ? 'pos' : value < 0 ? 'neg' : '');
  const metrics: Array<{ label: string; value: string; sub?: string; tone?: string }> = [
    {
      label: tr('Operaciones'),
      value: String(stats.trades),
      sub: tr('{wins}G · {losses}P · {breakeven}PE', {
        wins: stats.wins,
        losses: stats.losses,
        breakeven: stats.breakeven,
      }),
    },
    { label: tr('Aciertos'), value: pct(stats.win_rate, 1), sub: tr('{wins}G / {losses}P', { wins: stats.wins, losses: stats.losses }) },
    { label: tr('Profit factor'), value: profitFactor, sub: tr('Bruto ganado / perdido') },
    {
      label: tr('Expectativa'),
      value: moneySigned(stats.expectancy),
      sub: tr('Por operación'),
      tone: tone(stats.expectancy),
    },
    {
      label: tr('Beneficio neto'),
      value: moneySigned(stats.net_profit),
      sub: tr('Comisiones {fees}', { fees: money(stats.fees) }),
      tone: tone(stats.net_profit),
    },
    {
      label: tr('Drawdown máx.'),
      value: pct(stats.max_drawdown_pct, 2),
      sub: money(-stats.max_drawdown),
      tone: stats.max_drawdown > 0 ? 'neg' : '',
    },
    {
      label: tr('Sharpe / Sortino'),
      value: `${stats.sharpe === null ? '—' : num(stats.sharpe)} / ${stats.sortino === null ? '—' : num(stats.sortino)}`,
      sub: tr('Anualizado (252)'),
    },
    {
      label: tr('Promedio R'),
      value: num(stats.avg_r),
      sub: tr('Total {total} R', { total: num(stats.total_r) }),
      tone: tone(stats.avg_r),
    },
    {
      label: tr('Ganancia media'),
      value: moneySigned(stats.avg_win),
      sub: tr('Mejor {value}', { value: moneySigned(stats.best_trade) }),
      tone: stats.avg_win > 0 ? 'pos' : '',
    },
    {
      label: tr('Pérdida media'),
      value: moneySigned(stats.avg_loss),
      sub: tr('Peor {value}', { value: moneySigned(stats.worst_trade) }),
      tone: stats.avg_loss < 0 ? 'neg' : '',
    },
    {
      label: tr('Racha'),
      value: tr('{best}G / {worst}P', { best: stats.best_win_streak, worst: stats.worst_loss_streak }),
      sub: tr('Mejor ganadora / peor perdedora'),
    },
    {
      label: tr('Duración media'),
      value: `${Math.round((stats.avg_duration_sec || 0) / 60)} min`,
      sub: tr('Por operación'),
    },
  ];

  const metricHtml = metrics
    .map(
      (metric) =>
        `<div class="metric"><span class="label">${escapeHtml(metric.label)}</span>` +
        `<span class="value ${metric.tone || ''}">${escapeHtml(metric.value)}</span>` +
        (metric.sub ? `<span class="sub">${escapeHtml(metric.sub)}</span>` : '') +
        `</div>`,
    )
    .join('');

  const config = configItems(snapshot, lang);
  const configHtml = config.length
    ? `<div class="config-grid">${config
        .map(
          (item) =>
            `<div class="config-item"><span>${escapeHtml(item.label)}</span><strong>${escapeHtml(item.value)}</strong></div>`,
        )
        .join('')}</div>`
    : `<p class="empty">${escapeHtml(tr('Sin datos de configuración.'))}</p>`;

  const metaHtml = [
    `<div><dt>${escapeHtml(tr('Rango de fechas'))}</dt><dd>${escapeHtml(rangeText)}</dd></div>`,
    `<div><dt>${escapeHtml(tr('Generado'))}</dt><dd>${escapeHtml(generatedText)}</dd></div>`,
    ...(filters.length
      ? [`<div><dt>${escapeHtml(tr('Filtros'))}</dt><dd>${escapeHtml(filters.join(' · '))}</dd></div>`]
      : []),
  ].join('');

  const filtersNote = filters.length
    ? `<p class="note">${escapeHtml(tr('Lista filtrada: {filters}. Las métricas de arriba corresponden al periodo seleccionado.', { filters: filters.join(' · ') }))}</p>`
    : '';
  const emptyNote =
    stats.trades === 0
      ? `<p class="note">${escapeHtml(tr('No hay operaciones en este periodo. Las métricas están a cero.'))}</p>`
      : '';
  const simulatedBanner = simulated
    ? `<div class="warn"><strong>${escapeHtml(tr('Datos simulados.'))}</strong> ${escapeHtml(tr('Este informe usa el replay simulado del bot y no representa el mercado real.'))}</div>`
    : '';

  return `<!doctype html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(tr('Informe de rendimiento · YEDTradingBot'))}</title>
<style>${REPORT_CSS}</style>
</head>
<body>
<main class="report">
<header class="head">
  <div>
    <p class="kicker">YEDTradingBot</p>
    <h1>${escapeHtml(tr('Informe de rendimiento'))}</h1>
    <p class="sub">${escapeHtml(instrument)} · ${escapeHtml(modeLabel)} · ${escapeHtml(tr('Periodo: {period}', { period: periodLabel }))}</p>
  </div>
  <dl class="meta">${metaHtml}</dl>
</header>
${simulatedBanner}
<section>
  <h2>${escapeHtml(tr('Resumen'))}</h2>
  <div class="metrics">${metricHtml}</div>
  ${emptyNote}
</section>
<section>
  <h2>${escapeHtml(tr('Curva de equidad'))}</h2>
  <div class="chart">${equityChart(stats.equity_curve || [], lang)}</div>
</section>
<section>
  <h2>${escapeHtml(tr('Configuración'))}</h2>
  ${configHtml}
</section>
<section>
  <h2>${escapeHtml(tr('Operaciones'))} <span class="count">${trades.length}</span></h2>
  ${filtersNote}
  ${tradesTable(trades, totalTrades, lang)}
</section>
<footer>
  <p>${escapeHtml(tr('Generado por YEDTradingBot el {date}.', { date: generatedText }))}</p>
  <p>${escapeHtml(tr('Los resultados pasados no garantizan resultados futuros. Este informe no es asesoría financiera.'))}</p>
</footer>
</main>
</body>
</html>
`;
}
