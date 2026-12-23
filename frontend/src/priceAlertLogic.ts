import type { TradeAlert } from './alertLogic';
import { Lang, translate } from './i18n';
import { num } from './utils';

export const PRICE_ALERTS_STORAGE_KEY = 'yed.price.alerts';
export const PRICE_ALERT_NOTE_MAX = 120;

export type PriceAlertDirection = 'above' | 'below';

export interface PriceAlert {
  id: string;
  direction: PriceAlertDirection;
  price: number;
  note: string;
  createdAt: number;
  triggeredAt: number | null;
  pendingReset: boolean;
}

export interface PriceAlertInput {
  direction: PriceAlertDirection;
  price: number;
  note?: string;
}

export interface PriceAlertEvaluation {
  alerts: PriceAlert[];
  triggered: PriceAlert[];
}

function safeStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null;
  } catch {
    return null;
  }
}

function isDirection(value: unknown): value is PriceAlertDirection {
  return value === 'above' || value === 'below';
}

function sanitizeAlert(raw: unknown): PriceAlert | null {
  if (!raw || typeof raw !== 'object') return null;
  const item = raw as Record<string, unknown>;
  const id = typeof item.id === 'string' ? item.id.trim() : '';
  const price = Number(item.price);
  if (!id || !isDirection(item.direction) || !Number.isFinite(price) || price <= 0) return null;
  const createdAt = Number(item.createdAt);
  const triggeredRaw = item.triggeredAt === null || item.triggeredAt === undefined ? null : Number(item.triggeredAt);
  return {
    id,
    direction: item.direction,
    price,
    note: typeof item.note === 'string' ? item.note.trim().slice(0, PRICE_ALERT_NOTE_MAX) : '',
    createdAt: Number.isFinite(createdAt) && createdAt > 0 ? createdAt : Date.now(),
    triggeredAt: triggeredRaw !== null && Number.isFinite(triggeredRaw) && triggeredRaw > 0 ? triggeredRaw : null,
    pendingReset: item.pendingReset === true,
  };
}

export function readPriceAlerts(storage: Pick<Storage, 'getItem'> | null = safeStorage()): PriceAlert[] {
  try {
    const raw = storage?.getItem(PRICE_ALERTS_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    const alerts: PriceAlert[] = [];
    for (const item of parsed) {
      const alert = sanitizeAlert(item);
      if (alert) alerts.push(alert);
    }
    return alerts;
  } catch {
    return [];
  }
}

export function writePriceAlerts(
  alerts: PriceAlert[],
  storage: Pick<Storage, 'setItem'> | null = safeStorage(),
): void {
  try {
    storage?.setItem(PRICE_ALERTS_STORAGE_KEY, JSON.stringify(alerts));
  } catch {
    /* almacenamiento no disponible: las alertas duran la sesión */
  }
}

export function parseAlertPrice(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const value = Number(trimmed);
  return Number.isFinite(value) && value > 0 ? value : null;
}

export function formatAlertPrice(price: number): string {
  return num(price, Number.isInteger(price) ? 0 : 2);
}

let idCounter = 0;

function nextAlertId(now: number): string {
  idCounter += 1;
  return `price-${now.toString(36)}-${idCounter.toString(36)}`;
}

export function createPriceAlert(input: PriceAlertInput, now = Date.now(), id?: string): PriceAlert | null {
  const price = Number(input.price);
  if (!isDirection(input.direction) || !Number.isFinite(price) || price <= 0) return null;
  const note = (input.note ?? '').trim().slice(0, PRICE_ALERT_NOTE_MAX);
  return {
    id: id ?? nextAlertId(now),
    direction: input.direction,
    price,
    note,
    createdAt: now,
    triggeredAt: null,
    pendingReset: false,
  };
}

export function isPriceAlertMet(alert: Pick<PriceAlert, 'direction' | 'price'>, price: number): boolean {
  if (!Number.isFinite(price) || price <= 0) return false;
  return alert.direction === 'above' ? price >= alert.price : price <= alert.price;
}

export function evaluatePriceAlerts(alerts: PriceAlert[], price: number, now = Date.now()): PriceAlertEvaluation {
  if (!Number.isFinite(price) || price <= 0) return { alerts, triggered: [] };
  const triggered: PriceAlert[] = [];
  let changed = false;
  const next = alerts.map((alert) => {
    if (alert.triggeredAt !== null) return alert;
    const met = isPriceAlertMet(alert, price);
    if (alert.pendingReset) {
      if (met) return alert;
      changed = true;
      return { ...alert, pendingReset: false };
    }
    if (!met) return alert;
    const hit: PriceAlert = { ...alert, triggeredAt: now, pendingReset: false };
    triggered.push(hit);
    changed = true;
    return hit;
  });
  return { alerts: changed ? next : alerts, triggered };
}

export function removePriceAlert(alerts: PriceAlert[], id: string): PriceAlert[] {
  const next = alerts.filter((alert) => alert.id !== id);
  return next.length === alerts.length ? alerts : next;
}

export function rearmPriceAlert(alerts: PriceAlert[], id: string, currentPrice: number | null = null): PriceAlert[] {
  return alerts.map((alert) => {
    if (alert.id !== id) return alert;
    const waiting = currentPrice !== null && isPriceAlertMet(alert, currentPrice);
    return { ...alert, triggeredAt: null, pendingReset: waiting };
  });
}

export function priceAlertMessage(alert: Pick<PriceAlert, 'direction' | 'price' | 'note'>, lang: Lang = 'es'): string {
  const key =
    alert.direction === 'above'
      ? 'NQ llegó a {price} (alerta de subida)'
      : 'NQ llegó a {price} (alerta de bajada)';
  const base = translate(lang, key, { price: formatAlertPrice(alert.price) });
  const note = alert.note.trim();
  return note ? `${base} · ${note}` : base;
}

export function priceAlertToTradeAlert(alert: PriceAlert, lang: Lang = 'es'): TradeAlert {
  const ts = alert.triggeredAt ?? Date.now();
  return {
    id: `price:${alert.id}:${ts}`,
    kind: 'price',
    tone: 'info',
    title: translate(lang, 'Alerta de precio'),
    body: priceAlertMessage(alert, lang),
    sound: 'alert',
    ts,
  };
}
