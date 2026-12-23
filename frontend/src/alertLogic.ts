import type { EventItem, Position, Snapshot, Trade } from './types';
import { exitReasonLabel, moneySigned, num } from './utils';
import { Lang, translate } from './i18n';
import { translateServerMessage } from './serverMessages';

export const ALERTS_STORAGE_KEY = 'yed.alerts.enabled';
export const ERROR_COOLDOWN_MS = 60_000;

export type AlertKind = 'entry' | 'exit' | 'stop' | 'target' | 'emergency' | 'error' | 'price';
export type AlertTone = 'success' | 'error' | 'warning' | 'info';
export type AlertSound = 'entry' | 'win' | 'loss' | 'alert';
export type AlertPermission = NotificationPermission | 'unsupported';

export interface TradeAlert {
  id: string;
  kind: AlertKind;
  tone: AlertTone;
  title: string;
  body: string;
  sound: AlertSound;
  ts: number;
}

export interface AlertDetectorInput {
  events: EventItem[];
  snap: Snapshot | null;
  lang?: Lang;
}

export interface AlertDetector {
  update: (input: AlertDetectorInput) => TradeAlert[];
  reset: () => void;
}

function safeStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function readAlertsEnabled(storage: Pick<Storage, 'getItem'> | null = safeStorage()): boolean {
  try {
    return storage?.getItem(ALERTS_STORAGE_KEY) === 'true';
  } catch {
    return false;
  }
}

export function writeAlertsEnabled(
  enabled: boolean,
  storage: Pick<Storage, 'setItem'> | null = safeStorage(),
): void {
  try {
    storage?.setItem(ALERTS_STORAGE_KEY, enabled ? 'true' : 'false');
  } catch {
    /* almacenamiento no disponible: la preferencia dura la sesión */
  }
}

function exitReasonFromMessage(message: string): string {
  const match = message.match(/·\s*([a-z_]+)\s*$/i);
  return match ? match[1].toLowerCase() : '';
}

function errorTitle(category: string, lang: Lang): string {
  switch (category) {
    case 'engine':
      return translate(lang, 'Error del motor');
    case 'data':
      return translate(lang, 'Error de datos');
    case 'system':
      return translate(lang, 'Error del sistema');
    case 'config':
      return translate(lang, 'Error de configuración');
    case 'risk':
      return translate(lang, 'Alerta de riesgo');
    default:
      return translate(lang, 'Error del motor');
  }
}

function exitCopy(
  reason: string,
  win: boolean,
  lang: Lang,
): { kind: AlertKind; title: string; tone: AlertTone; sound: AlertSound } {
  if (reason === 'stop_loss') {
    return { kind: 'stop', title: translate(lang, 'Stop loss'), tone: 'error', sound: 'loss' };
  }
  if (reason === 'take_profit') {
    return { kind: 'target', title: translate(lang, 'Objetivo alcanzado'), tone: 'success', sound: 'win' };
  }
  if (reason === 'manual') {
    return {
      kind: 'exit',
      title: translate(lang, 'Cierre manual'),
      tone: win ? 'success' : 'error',
      sound: win ? 'win' : 'loss',
    };
  }
  if (reason === 'session_close') {
    return {
      kind: 'exit',
      title: translate(lang, 'Cierre de sesión'),
      tone: win ? 'success' : 'error',
      sound: win ? 'win' : 'loss',
    };
  }
  if (reason === 'emergency') {
    return { kind: 'exit', title: translate(lang, 'Cierre por emergencia'), tone: 'error', sound: 'alert' };
  }
  if (reason === 'daily_loss_limit' || reason === 'prop_max_loss') {
    return { kind: 'exit', title: translate(lang, 'Cierre por límite de riesgo'), tone: 'error', sound: 'loss' };
  }
  return {
    kind: 'exit',
    title: translate(lang, 'Operación cerrada'),
    tone: win ? 'success' : 'error',
    sound: win ? 'win' : 'loss',
  };
}

export function classifyEvent(event: EventItem, lang: Lang = 'es'): TradeAlert | null {
  const message = String(event.message || '').trim();
  if (!message) return null;
  const meta = event.meta || {};

  if (event.category === 'execution' && message.startsWith('Entrada ejecutada')) {
    const signalId = typeof meta.signal_id === 'string' && meta.signal_id ? meta.signal_id : null;
    return {
      id: signalId ? `entry:${signalId}` : `entry:evt:${event.id}`,
      kind: 'entry',
      tone: 'success',
      title: translate(lang, 'Entrada ejecutada'),
      body: translateServerMessage(message, lang),
      sound: 'entry',
      ts: event.ts,
    };
  }

  if (event.category === 'trade' && message.startsWith('Operación cerrada')) {
    const tradeId = typeof meta.trade_id === 'string' && meta.trade_id ? meta.trade_id : null;
    const copy = exitCopy(exitReasonFromMessage(message), event.level === 'SUCCESS', lang);
    return {
      id: tradeId ? `exit:${tradeId}` : `exit:evt:${event.id}`,
      ...copy,
      body: translateServerMessage(message, lang),
      ts: event.ts,
    };
  }

  if (event.category === 'risk' && message.startsWith('PARADA DE EMERGENCIA')) {
    return {
      id: `emergency:evt:${event.id}`,
      kind: 'emergency',
      tone: 'error',
      title: translate(lang, 'Parada de emergencia'),
      body: translateServerMessage(message, lang),
      sound: 'alert',
      ts: event.ts,
    };
  }

  if (event.category === 'risk' && message.includes('Límite de pérdida diaria alcanzado')) {
    return {
      id: `error:evt:${event.id}`,
      kind: 'error',
      tone: 'error',
      title: translate(lang, 'Límite de pérdida diaria'),
      body: translateServerMessage(message, lang),
      sound: 'alert',
      ts: event.ts,
    };
  }

  if (event.level === 'ERROR') {
    return {
      id: `error:evt:${event.id}`,
      kind: 'error',
      tone: 'error',
      title: errorTitle(event.category, lang),
      body: translateServerMessage(message, lang),
      sound: 'alert',
      ts: event.ts,
    };
  }

  return null;
}

function entryKey(position: Position): string {
  return position.signal_id ? `entry:${position.signal_id}` : `entry:pos:${position.id}`;
}

function alertFromPosition(position: Position, lang: Lang): TradeAlert {
  return {
    id: entryKey(position),
    kind: 'entry',
    tone: 'success',
    title: translate(lang, 'Entrada ejecutada'),
    body: translate(lang, 'Entrada {direction} {qty} @ {entry} · SL {sl} · TP {tp}', {
      direction: position.direction,
      qty: position.qty,
      entry: num(position.entry_price),
      sl: num(position.stop),
      tp: num(position.target),
    }),
    sound: 'entry',
    ts: position.entry_ts * 1000,
  };
}

function alertFromTrade(trade: Trade, lang: Lang): TradeAlert {
  const reason = trade.exit_reason || '';
  const copy = exitCopy(reason, trade.pnl > 0, lang);
  const r = Number.isFinite(trade.r_multiple) ? `${trade.r_multiple >= 0 ? '+' : ''}${trade.r_multiple.toFixed(2)} R` : '';
  const detail = [
    translate(lang, 'P&L neto {pnl}', { pnl: moneySigned(trade.pnl) }),
    r ? `(${r})` : '',
    exitReasonLabel(reason, lang),
  ]
    .filter(Boolean)
    .join(' ');
  return {
    id: `exit:${trade.id}`,
    ...copy,
    body: translate(lang, 'Operación cerrada {direction} {qty} · {detail}', {
      direction: trade.direction,
      qty: trade.qty,
      detail,
    }),
    ts: trade.exit_ts * 1000,
  };
}

function serverTimeMs(value: number | null | undefined): number {
  const time = Number(value);
  if (!Number.isFinite(time) || time <= 0) return Date.now();
  return time < 1e12 ? time * 1000 : time;
}

export function createAlertDetector(): AlertDetector {
  const seenEventIds = new Set<number>();
  const seenKeys = new Set<string>();
  let seeded = false;
  let seededAt = 0;
  let emergencyActive = false;
  let emergencySince = 0;
  let lastError: { key: string; ts: number } | null = null;

  function seed(snap: Snapshot, events: EventItem[]): void {
    seeded = true;
    seededAt = serverTimeMs(snap.server_time);
    for (const event of events) seenEventIds.add(event.id);
    for (const trade of snap.recent_trades || []) seenKeys.add(`exit:${trade.id}`);
    if (snap.position) seenKeys.add(entryKey(snap.position));
    emergencyActive = Boolean(snap.risk?.emergency);
    emergencySince = emergencyActive ? seededAt : 0;
  }

  function update(input: AlertDetectorInput): TradeAlert[] {
    const events = input.events || [];
    const snap = input.snap;
    const lang = input.lang ?? 'es';
    if (!seeded) {
      if (!snap) return [];
      seed(snap, events);
      return [];
    }

    const alerts: TradeAlert[] = [];
    const fresh = events.filter((event) => !seenEventIds.has(event.id)).sort((a, b) => a.id - b.id);

    for (const event of fresh) {
      seenEventIds.add(event.id);
      if (event.ts <= seededAt) continue;
      const alert = classifyEvent(event, lang);
      if (!alert) continue;
      if (alert.kind === 'emergency') {
        if (emergencyActive) continue;
        emergencyActive = true;
        emergencySince = event.ts;
      } else if (alert.kind === 'error') {
        const errorKey = `${event.category}:${event.message}`;
        if (lastError && lastError.key === errorKey && event.ts - lastError.ts < ERROR_COOLDOWN_MS) continue;
        lastError = { key: errorKey, ts: event.ts };
      } else {
        if (seenKeys.has(alert.id)) continue;
        seenKeys.add(alert.id);
      }
      alerts.push(alert);
    }

    if (snap) {
      const snapMs = serverTimeMs(snap.server_time);
      const emergencyNow = Boolean(snap.risk?.emergency);
      if (emergencyNow && !emergencyActive) {
        emergencyActive = true;
        emergencySince = snapMs;
        alerts.push({
          id: `emergency:state:${snap.server_time}`,
          kind: 'emergency',
          tone: 'error',
          title: translate(lang, 'Parada de emergencia'),
          body: snap.risk.emergency_reason
            ? translate(lang, 'Parada de emergencia: {reason}. Entradas bloqueadas.', {
                reason: translateServerMessage(snap.risk.emergency_reason, lang),
              })
            : translate(lang, 'Parada de emergencia activa. Entradas bloqueadas.'),
          sound: 'alert',
          ts: snapMs,
        });
      } else if (!emergencyNow && emergencyActive && snapMs > emergencySince) {
        // Un snapshot viejo (anterior a la emergencia) no debe reactivar el aviso.
        emergencyActive = false;
      }

      if (snap.position) {
        const key = entryKey(snap.position);
        if (!seenKeys.has(key)) {
          seenKeys.add(key);
          alerts.push(alertFromPosition(snap.position, lang));
        }
      }

      for (const trade of [...(snap.recent_trades || [])].reverse()) {
        const key = `exit:${trade.id}`;
        if (seenKeys.has(key)) continue;
        seenKeys.add(key);
        alerts.push(alertFromTrade(trade, lang));
      }
    }

    return alerts;
  }

  function reset(): void {
    seenEventIds.clear();
    seenKeys.clear();
    seeded = false;
    seededAt = 0;
    emergencyActive = false;
    emergencySince = 0;
    lastError = null;
  }

  return { update, reset };
}

export function notificationPermission(): AlertPermission {
  if (typeof Notification === 'undefined') return 'unsupported';
  return Notification.permission;
}

export function requestNotificationPermission(): Promise<AlertPermission> {
  if (typeof Notification === 'undefined') return Promise.resolve('unsupported');
  if (Notification.permission !== 'default') return Promise.resolve(Notification.permission);
  try {
    const result = Notification.requestPermission();
    if (result && typeof result.then === 'function') {
      return result.then((value) => value as AlertPermission).catch(() => notificationPermission());
    }
    return Promise.resolve(notificationPermission());
  } catch {
    return Promise.resolve(notificationPermission());
  }
}

export function showBrowserNotification(alert: TradeAlert): boolean {
  if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return false;
  try {
    const notification = new Notification(alert.title, {
      body: alert.body,
      tag: alert.id,
      icon: '/favicon.svg',
      silent: true,
    });
    notification.onclick = () => {
      window.focus();
      notification.close();
    };
    return true;
  } catch {
    return false;
  }
}

type AudioContextCtor = new () => AudioContext;

let audioCtx: AudioContext | null = null;

function audioContextCtor(): AudioContextCtor | null {
  if (typeof window === 'undefined') return null;
  const legacy = window as typeof window & { webkitAudioContext?: AudioContextCtor };
  return window.AudioContext ?? legacy.webkitAudioContext ?? null;
}

function getAudioContext(): AudioContext | null {
  if (audioCtx) return audioCtx;
  const Ctor = audioContextCtor();
  if (!Ctor) return null;
  try {
    audioCtx = new Ctor();
    return audioCtx;
  } catch {
    return null;
  }
}

export function primeAlertAudio(): void {
  const ctx = getAudioContext();
  if (ctx && ctx.state === 'suspended') {
    void ctx.resume().catch(() => undefined);
  }
}

const SOUND_PATTERNS: Record<AlertSound, Array<{ freq: number; at: number; dur: number }>> = {
  entry: [
    { freq: 660, at: 0, dur: 0.09 },
    { freq: 880, at: 0.11, dur: 0.12 },
  ],
  win: [
    { freq: 523.25, at: 0, dur: 0.08 },
    { freq: 659.25, at: 0.09, dur: 0.08 },
    { freq: 783.99, at: 0.18, dur: 0.14 },
  ],
  loss: [
    { freq: 392, at: 0, dur: 0.11 },
    { freq: 294, at: 0.12, dur: 0.16 },
  ],
  alert: [
    { freq: 880, at: 0, dur: 0.1 },
    { freq: 880, at: 0.16, dur: 0.1 },
    { freq: 880, at: 0.32, dur: 0.14 },
  ],
};

export function playAlertSound(sound: AlertSound): void {
  const ctx = getAudioContext();
  if (!ctx) return;
  try {
    if (ctx.state === 'suspended') void ctx.resume().catch(() => undefined);
    const now = ctx.currentTime;
    for (const note of SOUND_PATTERNS[sound]) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = note.freq;
      const start = now + note.at;
      const end = start + note.dur;
      gain.gain.setValueAtTime(0.0001, start);
      gain.gain.exponentialRampToValueAtTime(0.12, start + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, end);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(end + 0.02);
    }
  } catch {
    /* audio no disponible */
  }
}
