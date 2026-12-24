import type { EquityPoint, Trade } from './types';
import { dateTimeET } from './utils';
import type { Lang } from './i18n';

export type ReportPeriod = 'month' | 'last_month' | '3m' | 'all';

export interface PeriodRange {
  from: string | null;
  to: string | null;
}

export interface PeriodSummary {
  trades: number;
  wins: number;
  losses: number;
  breakeven: number;
  winRate: number | null;
  profitFactor: number | null;
  netPnl: number;
  fees: number;
  grossProfit: number;
  grossLoss: number;
  avgWin: number | null;
  avgLoss: number | null;
  bestTrade: number | null;
  worstTrade: number | null;
  bestTradeTs: number | null;
  worstTradeTs: number | null;
  maxDrawdown: number;
  maxDrawdownPct: number;
  startEquity: number;
  endEquity: number;
  equityCurve: EquityPoint[];
}

export const REPORT_PERIODS: ReadonlyArray<{ value: ReportPeriod; label: string }> = [
  { value: 'month', label: 'Este mes' },
  { value: 'last_month', label: 'Mes pasado' },
  { value: '3m', label: 'Últimos 3 meses' },
  { value: 'all', label: 'Todo' },
];

const ET_DATE_FMT = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/New_York',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

const ET_OFFSET_FMT = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/New_York',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
});

function partsToMap(parts: Intl.DateTimeFormatPart[]): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of parts) out[part.type] = part.value;
  return out;
}

export function etDateKey(now: Date = new Date()): string {
  const parts = partsToMap(ET_DATE_FMT.formatToParts(now));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

function etOffsetMs(utcMs: number): number {
  const parts = partsToMap(ET_OFFSET_FMT.formatToParts(new Date(utcMs)));
  const asUtc = Date.UTC(
    Number(parts.year),
    Number(parts.month) - 1,
    Number(parts.day),
    Number(parts.hour),
    Number(parts.minute),
    Number(parts.second),
  );
  return asUtc - utcMs;
}

export function etDateStartTs(dateKey: string): number {
  const [year, month, day] = dateKey.split('-').map(Number);
  const guess = Date.UTC(year, month - 1, day, 0, 0, 0);
  const first = guess - etOffsetMs(guess);
  const second = guess - etOffsetMs(first);
  return Math.floor(second / 1000);
}

function monthKey(year: number, month: number): string {
  const normalizedYear = year + Math.floor((month - 1) / 12);
  const normalizedMonth = ((((month - 1) % 12) + 12) % 12) + 1;
  return `${normalizedYear}-${String(normalizedMonth).padStart(2, '0')}`;
}

function daysInMonth(year: number, month: number): number {
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

export function periodRange(period: ReportPeriod, now: Date = new Date()): PeriodRange {
  if (period === 'all') return { from: null, to: null };
  const today = etDateKey(now);
  const [year, month] = today.split('-').map(Number);
  if (period === 'month') return { from: `${monthKey(year, month)}-01`, to: today };
  if (period === 'last_month') {
    const key = monthKey(year, month - 1);
    const [prevYear, prevMonth] = key.split('-').map(Number);
    return {
      from: `${key}-01`,
      to: `${key}-${String(daysInMonth(prevYear, prevMonth)).padStart(2, '0')}`,
    };
  }
  return { from: `${monthKey(year, month - 2)}-01`, to: today };
}

export function periodFilters(
  period: ReportPeriod,
  now: Date = new Date(),
): Record<string, string | number> {
  const range = periodRange(period, now);
  const filters: Record<string, string | number> = { period: 'all' };
  if (range.from) filters.date_from = range.from;
  if (range.to) filters.date_to = range.to;
  return filters;
}

export function periodRangeText(range: PeriodRange, trades: Trade[]): string | null {
  if (range.from && range.to) return `${range.from} → ${range.to} (ET)`;
  const times = trades.map((trade) => trade.exit_ts).filter((ts) => Number.isFinite(ts));
  if (!times.length) return null;
  const from = dateTimeET(Math.min(...times)).slice(0, 10);
  const to = dateTimeET(Math.max(...times)).slice(0, 10);
  return `${from} → ${to} (ET)`;
}

function round2(value: number): number {
  return Math.round((value + Number.EPSILON) * 100) / 100;
}

function round3(value: number): number {
  return Math.round((value + Number.EPSILON) * 1000) / 1000;
}

function numberOrZero(value: unknown): number {
  const num = Number(value);
  return Number.isFinite(num) ? num : 0;
}

export function sortTradesByExit(trades: Trade[], direction: 'asc' | 'desc' = 'asc'): Trade[] {
  const sign = direction === 'asc' ? 1 : -1;
  return [...trades].sort((a, b) => {
    const diff = (numberOrZero(a.exit_ts) - numberOrZero(b.exit_ts)) * sign;
    if (diff !== 0) return diff;
    const entryDiff = (numberOrZero(a.entry_ts) - numberOrZero(b.entry_ts)) * sign;
    if (entryDiff !== 0) return entryDiff;
    return String(a.id).localeCompare(String(b.id)) * sign;
  });
}

export function equityAtPeriodStart(
  curve: EquityPoint[],
  initialCapital: number,
  fromDate: string | null,
): number {
  const sorted = [...curve].sort((a, b) => numberOrZero(a.ts) - numberOrZero(b.ts));
  const base =
    Number.isFinite(initialCapital) && initialCapital > 0
      ? initialCapital
      : numberOrZero(sorted[0]?.equity);
  if (!fromDate) return base;
  const fromTs = etDateStartTs(fromDate);
  let equity = base;
  let found = false;
  for (const point of sorted) {
    if (numberOrZero(point.ts) < fromTs) {
      equity = numberOrZero(point.equity);
      found = true;
    } else {
      break;
    }
  }
  return found ? equity : base;
}

export function summarizePeriod(trades: Trade[], startEquity: number): PeriodSummary {
  const closed = sortTradesByExit(trades, 'asc');
  const total = closed.length;
  const start = numberOrZero(startEquity);
  const pnls = closed.map((trade) => numberOrZero(trade.pnl));
  const wins = pnls.filter((pnl) => pnl > 0);
  const losses = pnls.filter((pnl) => pnl < 0);
  const grossProfit = wins.reduce((sum, pnl) => sum + pnl, 0);
  const grossLoss = losses.reduce((sum, pnl) => sum + pnl, 0);
  const netPnl = pnls.reduce((sum, pnl) => sum + pnl, 0);
  const fees = closed.reduce((sum, trade) => sum + numberOrZero(trade.fees), 0);

  let bestTrade: number | null = null;
  let worstTrade: number | null = null;
  let bestTradeTs: number | null = null;
  let worstTradeTs: number | null = null;
  for (const trade of closed) {
    const pnl = numberOrZero(trade.pnl);
    if (bestTrade === null || pnl > bestTrade) {
      bestTrade = pnl;
      bestTradeTs = numberOrZero(trade.exit_ts);
    }
    if (worstTrade === null || pnl < worstTrade) {
      worstTrade = pnl;
      worstTradeTs = numberOrZero(trade.exit_ts);
    }
  }

  const equityCurve: EquityPoint[] = [];
  let equity = start;
  let peak = start;
  let maxDrawdown = 0;
  let maxDrawdownPct = 0;
  if (total > 0) {
    equityCurve.push({ ts: numberOrZero(closed[0].entry_ts), equity: round2(start) });
    for (const trade of closed) {
      equity += numberOrZero(trade.pnl);
      const point = { ts: numberOrZero(trade.exit_ts), equity: round2(equity) };
      equityCurve.push(point);
      peak = Math.max(peak, point.equity);
      const drawdown = peak - point.equity;
      if (drawdown > maxDrawdown) {
        maxDrawdown = drawdown;
        maxDrawdownPct = peak > 0 ? (drawdown / peak) * 100 : 0;
      }
    }
  }

  return {
    trades: total,
    wins: wins.length,
    losses: losses.length,
    breakeven: total - wins.length - losses.length,
    winRate: total ? round2((wins.length / total) * 100) : null,
    profitFactor: losses.length && grossLoss < 0 ? round2(grossProfit / Math.abs(grossLoss)) : null,
    netPnl: round2(netPnl),
    fees: round2(fees),
    grossProfit: round2(grossProfit),
    grossLoss: round2(grossLoss),
    avgWin: wins.length ? round2(grossProfit / wins.length) : null,
    avgLoss: losses.length ? round2(grossLoss / losses.length) : null,
    bestTrade: bestTrade === null ? null : round2(bestTrade),
    worstTrade: worstTrade === null ? null : round2(worstTrade),
    bestTradeTs,
    worstTradeTs,
    maxDrawdown: round2(maxDrawdown),
    maxDrawdownPct: round3(maxDrawdownPct),
    startEquity: round2(start),
    endEquity: equityCurve.length ? equityCurve[equityCurve.length - 1].equity : round2(start),
    equityCurve,
  };
}

const CSV_HEADERS = [
  'Fecha',
  'Hora',
  'Instrumento',
  'Direccion',
  'Cantidad',
  'Entrada',
  'Salida',
  'StopLoss',
  'TakeProfit',
  'ResultadoUSD',
  'Comisiones',
  'R',
  'DuracionSeg',
  'TipoSenal',
  'MotivoEntrada',
  'MotivoSalida',
  'Modo',
  'Notas',
  'Etiquetas',
  'Captura',
];

function fixed(value: unknown, digits = 2): string {
  const num = Number(value);
  return Number.isFinite(num) ? num.toFixed(digits) : '';
}

function csvCell(value: unknown): string {
  const text = String(value ?? '');
  if (/[;"\r\n]/.test(text)) return `"${text.replace(/"/g, '""')}"`;
  return text;
}

export function tradesToCsv(trades: Trade[]): string {
  const rows = sortTradesByExit(trades, 'asc').map((trade) => {
    const stamp = dateTimeET(trade.exit_ts).replace(' ET', '');
    const [datePart = '', timePart = ''] = stamp.split(' ');
    return [
      datePart,
      timePart,
      trade.symbol,
      trade.direction === 'long' ? 'Larga' : 'Corta',
      trade.qty,
      fixed(trade.entry_price),
      fixed(trade.exit_price),
      fixed(trade.stop),
      fixed(trade.target),
      fixed(trade.pnl),
      fixed(trade.fees),
      fixed(trade.r_multiple),
      Math.round(numberOrZero(trade.duration_sec)),
      trade.signal_type,
      trade.entry_reason,
      trade.exit_reason,
      trade.mode,
      trade.notes ?? '',
      (trade.tags ?? []).join(', '),
      trade.screenshot ?? '',
    ]
      .map(csvCell)
      .join(';');
  });
  return [CSV_HEADERS.join(';'), ...rows].join('\r\n') + '\r\n';
}

export function reportCsvFilename(now: Date = new Date(), lang: Lang = 'es'): string {
  const base = lang === 'en' ? 'yedbot_trades' : 'yedbot_operaciones';
  return `${base}_${etDateKey(now)}.csv`;
}
