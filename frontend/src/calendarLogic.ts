import type { Lang } from './i18n';
import type { Trade } from './types';
import { money, moneySigned } from './utils';

export const ET = 'America/New_York';
export const WEEKDAYS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'] as const;

const ET_DATE_FMT = new Intl.DateTimeFormat('en-CA', {
  timeZone: ET,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

export function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

function dateKeyFromDate(date: Date): string {
  const parts = ET_DATE_FMT.formatToParts(date);
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find((p) => p.type === type)?.value ?? '';
  return `${part('year')}-${part('month')}-${part('day')}`;
}

export function etDateKey(tsSeconds: number): string {
  return dateKeyFromDate(new Date(tsSeconds * 1000));
}

export function todayET(now: Date = new Date()): string {
  return dateKeyFromDate(now);
}

export function round2(value: number): number {
  return Number(value.toFixed(2));
}

export type DayTone = 'pos' | 'neg' | 'flat';

export function toneOf(pnl: number): DayTone {
  if (pnl > 0) return 'pos';
  if (pnl < 0) return 'neg';
  return 'flat';
}

export function levelOf(pnl: number, maxAbs: number): number {
  if (pnl === 0 || maxAbs <= 0) return 0;
  const ratio = Math.abs(pnl) / maxAbs;
  if (ratio >= 0.75) return 4;
  if (ratio >= 0.5) return 3;
  if (ratio >= 0.25) return 2;
  return 1;
}

export function formatPnl(value: number): string {
  return value === 0 ? money(0) : moneySigned(value);
}

export interface CalendarDay {
  date: string;
  trades: Trade[];
  count: number;
  pnl: number;
  wins: number;
  losses: number;
  winRate: number;
}

export function groupTradesByDay(trades: Trade[]): Map<string, CalendarDay> {
  const days = new Map<string, CalendarDay>();
  const sorted = trades
    .filter((trade) => Number.isFinite(trade.exit_ts) && trade.exit_ts > 0)
    .slice()
    .sort((a, b) => a.exit_ts - b.exit_ts || a.id.localeCompare(b.id));
  for (const trade of sorted) {
    const date = etDateKey(trade.exit_ts);
    let day = days.get(date);
    if (!day) {
      day = { date, trades: [], count: 0, pnl: 0, wins: 0, losses: 0, winRate: 0 };
      days.set(date, day);
    }
    const pnl = Number(trade.pnl) || 0;
    day.trades.push(trade);
    day.count += 1;
    day.pnl += pnl;
    if (pnl > 0) day.wins += 1;
    else if (pnl < 0) day.losses += 1;
  }
  for (const day of days.values()) {
    day.pnl = round2(day.pnl);
    day.winRate = day.count ? (day.wins / day.count) * 100 : 0;
  }
  return days;
}

export function monthKeyOf(dateKey: string): string {
  return dateKey.slice(0, 7);
}

export function shiftMonth(monthKey: string, delta: number): string {
  const [year, month] = monthKey.split('-').map(Number);
  const shifted = new Date(Date.UTC(year, month - 1 + delta, 1));
  return `${shifted.getUTCFullYear()}-${pad2(shifted.getUTCMonth() + 1)}`;
}

export function daysInMonth(monthKey: string): number {
  const [year, month] = monthKey.split('-').map(Number);
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

export function monthDateKeys(monthKey: string): string[] {
  const total = daysInMonth(monthKey);
  return Array.from({ length: total }, (_, index) => `${monthKey}-${pad2(index + 1)}`);
}

function isoDate(date: Date): string {
  return `${date.getUTCFullYear()}-${pad2(date.getUTCMonth() + 1)}-${pad2(date.getUTCDate())}`;
}

export interface CalendarWeek {
  weekStart: string;
  weekEnd: string;
  cells: Array<string | null>;
  pnl: number;
  count: number;
  tradingDays: number;
}

export function buildMonthWeeks(monthKey: string, days: Map<string, CalendarDay>): CalendarWeek[] {
  const [year, month] = monthKey.split('-').map(Number);
  const first = new Date(Date.UTC(year, month - 1, 1));
  const offset = (first.getUTCDay() + 6) % 7;
  const total = daysInMonth(monthKey);
  const cells: Array<string | null> = [];
  for (let index = 0; index < offset; index += 1) cells.push(null);
  for (let day = 1; day <= total; day += 1) cells.push(`${monthKey}-${pad2(day)}`);
  while (cells.length % 7 !== 0) cells.push(null);
  const weeks: CalendarWeek[] = [];
  for (let index = 0; index < cells.length; index += 7) {
    const row = cells.slice(index, index + 7);
    let pnl = 0;
    let count = 0;
    let tradingDays = 0;
    for (const date of row) {
      if (!date) continue;
      const day = days.get(date);
      if (!day || day.count === 0) continue;
      pnl += day.pnl;
      count += day.count;
      tradingDays += 1;
    }
    const monday = new Date(Date.UTC(year, month - 1, 1 - offset + (index / 7) * 7));
    const sunday = new Date(Date.UTC(year, month - 1, 1 - offset + (index / 7) * 7 + 6));
    weeks.push({
      weekStart: isoDate(monday),
      weekEnd: isoDate(sunday),
      cells: row,
      pnl: round2(pnl),
      count,
      tradingDays,
    });
  }
  return weeks;
}

export interface MonthSummary {
  month: string;
  pnl: number;
  trades: number;
  wins: number;
  losses: number;
  winRate: number;
  tradingDays: number;
  greenDays: number;
  redDays: number;
  flatDays: number;
  bestDay: CalendarDay | null;
  worstDay: CalendarDay | null;
}

export function summarizeMonth(monthKey: string, days: Map<string, CalendarDay>): MonthSummary {
  let pnl = 0;
  let trades = 0;
  let wins = 0;
  let losses = 0;
  let tradingDays = 0;
  let greenDays = 0;
  let redDays = 0;
  let flatDays = 0;
  let bestDay: CalendarDay | null = null;
  let worstDay: CalendarDay | null = null;
  for (const date of monthDateKeys(monthKey)) {
    const day = days.get(date);
    if (!day || day.count === 0) continue;
    tradingDays += 1;
    pnl += day.pnl;
    trades += day.count;
    wins += day.wins;
    losses += day.losses;
    if (day.pnl > 0) greenDays += 1;
    else if (day.pnl < 0) redDays += 1;
    else flatDays += 1;
    if (!bestDay || day.pnl > bestDay.pnl) bestDay = day;
    if (!worstDay || day.pnl < worstDay.pnl) worstDay = day;
  }
  return {
    month: monthKey,
    pnl: round2(pnl),
    trades,
    wins,
    losses,
    winRate: trades ? (wins / trades) * 100 : 0,
    tradingDays,
    greenDays,
    redDays,
    flatDays,
    bestDay,
    worstDay,
  };
}

export function latestMonthWithTrades(days: Map<string, CalendarDay>, today: string): string {
  let latest = '';
  for (const [date, day] of days) {
    if (day.count > 0 && date > latest) latest = date;
  }
  return latest ? latest.slice(0, 7) : today.slice(0, 7);
}

export function formatMonthLabel(monthKey: string, lang: Lang): string {
  const [year, month] = monthKey.split('-').map(Number);
  const raw = new Intl.DateTimeFormat(lang === 'en' ? 'en-US' : 'es-ES', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(year, month - 1, 1)));
  return raw.charAt(0).toUpperCase() + raw.slice(1);
}

export function formatDateKey(dateKey: string, lang: Lang, options: Intl.DateTimeFormatOptions): string {
  const [year, month, day] = dateKey.split('-').map(Number);
  return new Intl.DateTimeFormat(lang === 'en' ? 'en-US' : 'es-ES', {
    ...options,
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(year, month - 1, day)));
}
