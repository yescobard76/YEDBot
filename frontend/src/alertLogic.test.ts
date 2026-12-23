import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { EventItem } from './types';
import { makeEvent, makePosition, makeRisk, makeSnapshot, makeTrade } from './test/fixtures';
import {
  ALERTS_STORAGE_KEY,
  ERROR_COOLDOWN_MS,
  classifyEvent,
  createAlertDetector,
  notificationPermission,
  playAlertSound,
  readAlertsEnabled,
  requestNotificationPermission,
  showBrowserNotification,
  writeAlertsEnabled,
} from './alertLogic';

const NEW_TS = 1_700_200_001_000;

function entryEvent(id: number, signalId = 'sig-1', ts = NEW_TS): EventItem {
  return makeEvent({
    id,
    ts,
    level: 'SUCCESS',
    category: 'execution',
    message: 'Entrada ejecutada long 2 @ 20000.00 · SL 19950.00 · TP 20150.00',
    meta: { signal_id: signalId },
  });
}

function exitEvent(id: number, tradeId = 'trade-1', reason = 'take_profit', ts = NEW_TS + 1000): EventItem {
  const win = reason === 'take_profit';
  return makeEvent({
    id,
    ts,
    level: win ? 'SUCCESS' : 'ERROR',
    category: 'trade',
    message: `Operación cerrada long 2 · P&L neto ${win ? '+' : '-'}150.00 USD (${win ? '+' : '-'}1.50 R) · ${reason}`,
    meta: { trade_id: tradeId },
  });
}

const sampleAlert = {
  id: 'entry:sig-1',
  kind: 'entry' as const,
  tone: 'success' as const,
  title: 'Entrada ejecutada',
  body: 'Entrada ejecutada long 2 @ 20000.00 · SL 19950.00 · TP 20150.00',
  sound: 'entry' as const,
  ts: NEW_TS,
};

describe('preferencia de alertas', () => {
  beforeEach(() => window.localStorage.clear());

  it('starts off by default', () => {
    expect(readAlertsEnabled()).toBe(false);
  });

  it('persists on and off in localStorage', () => {
    writeAlertsEnabled(true);
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('true');
    expect(readAlertsEnabled()).toBe(true);

    writeAlertsEnabled(false);
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('false');
    expect(readAlertsEnabled()).toBe(false);
  });

  it('survives unavailable storage', () => {
    const broken = {
      getItem: () => {
        throw new Error('sin almacenamiento');
      },
      setItem: () => {
        throw new Error('sin almacenamiento');
      },
    };
    expect(readAlertsEnabled(broken)).toBe(false);
    expect(() => writeAlertsEnabled(true, broken)).not.toThrow();
  });
});

describe('classifyEvent', () => {
  it('classifies entry fills', () => {
    const alert = classifyEvent(entryEvent(1, 'sig-9'));
    expect(alert).toMatchObject({
      id: 'entry:sig-9',
      kind: 'entry',
      tone: 'success',
      title: 'Entrada ejecutada',
      sound: 'entry',
    });
  });

  it('classifies take profit and stop loss exits', () => {
    expect(classifyEvent(exitEvent(2, 'trade-2', 'take_profit'))).toMatchObject({
      id: 'exit:trade-2',
      kind: 'target',
      tone: 'success',
      title: 'Objetivo alcanzado',
      sound: 'win',
    });
    expect(classifyEvent(exitEvent(3, 'trade-3', 'stop_loss'))).toMatchObject({
      id: 'exit:trade-3',
      kind: 'stop',
      tone: 'error',
      title: 'Stop loss',
      sound: 'loss',
    });
  });

  it('classifies manual, session and risk exits', () => {
    expect(classifyEvent(exitEvent(4, 'trade-4', 'manual'))).toMatchObject({
      kind: 'exit',
      title: 'Cierre manual',
      tone: 'error',
    });
    expect(classifyEvent(exitEvent(5, 'trade-5', 'session_close'))).toMatchObject({
      kind: 'exit',
      title: 'Cierre de sesión',
    });
    expect(classifyEvent(exitEvent(6, 'trade-6', 'daily_loss_limit'))).toMatchObject({
      kind: 'exit',
      title: 'Cierre por límite de riesgo',
      tone: 'error',
    });
  });

  it('classifies emergency stops and engine errors', () => {
    const emergency = makeEvent({
      id: 7,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'risk',
      message: 'PARADA DE EMERGENCIA: Pérdida diaria. Entradas bloqueadas.',
    });
    expect(classifyEvent(emergency)).toMatchObject({
      kind: 'emergency',
      tone: 'error',
      title: 'Parada de emergencia',
      sound: 'alert',
    });

    const engineError = makeEvent({
      id: 8,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'engine',
      message: 'Error procesando vela: boom',
    });
    expect(classifyEvent(engineError)).toMatchObject({
      kind: 'error',
      tone: 'error',
      title: 'Error del motor',
      sound: 'alert',
    });

    const dataError = makeEvent({
      id: 9,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'data',
      message: 'Error en el feed de datos: sin conexión',
    });
    expect(classifyEvent(dataError)?.title).toBe('Error de datos');

    const dailyLoss = makeEvent({
      id: 10,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'risk',
      message: 'Límite de pérdida diaria alcanzado (-750.00 USD): posiciones cerradas y motor pausado',
    });
    expect(classifyEvent(dailyLoss)).toMatchObject({
      kind: 'error',
      title: 'Límite de pérdida diaria',
    });
  });

  it('ignores routine events', () => {
    expect(
      classifyEvent(
        makeEvent({
          category: 'signal',
          level: 'SUCCESS',
          message: 'Señal ORB LARGA · 2 contratos @ 20000.00 · riesgo 100.00 USD',
        }),
      ),
    ).toBeNull();
    expect(classifyEvent(makeEvent({ category: 'system', level: 'INFO', message: 'Motor iniciado' }))).toBeNull();
    expect(
      classifyEvent(makeEvent({ category: 'risk', level: 'WARNING', message: 'Señal descartada: límite de operaciones' })),
    ).toBeNull();
    expect(classifyEvent(makeEvent({ category: 'config', level: 'INFO', message: 'Configuración actualizada' }))).toBeNull();
  });
});

describe('createAlertDetector', () => {
  it('does not alert for events that already existed when the app loaded', () => {
    const detector = createAlertDetector();
    const old = entryEvent(1, 'sig-old', 1_700_000_000_000);
    const snap = makeSnapshot({ events: [old] });
    expect(detector.update({ events: [old], snap })).toEqual([]);
    expect(detector.update({ events: [old], snap: { ...snap, server_time: snap.server_time + 1 } })).toEqual([]);
  });

  it('fires once for a new entry event and ignores snapshot refreshes', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const event = entryEvent(10);
    const first = detector.update({ events: [event], snap });
    expect(first).toHaveLength(1);
    expect(first[0]).toMatchObject({ id: 'entry:sig-1', kind: 'entry', title: 'Entrada ejecutada' });

    expect(detector.update({ events: [event], snap: { ...snap, server_time: snap.server_time + 1 } })).toEqual([]);
  });

  it('does not duplicate the entry alert when the position appears in the snapshot', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const event = entryEvent(10, 'sig-1');
    expect(detector.update({ events: [event], snap })).toHaveLength(1);

    const withPosition = makeSnapshot({ position: makePosition({ signal_id: 'sig-1' }) });
    expect(detector.update({ events: [event], snap: withPosition })).toEqual([]);
  });

  it('alerts from the position when the entry event is missing, then dedupes the event', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const withPosition = makeSnapshot({ position: makePosition({ signal_id: 'sig-1' }) });
    const alerts = detector.update({ events: [], snap: withPosition });
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toMatchObject({ id: 'entry:sig-1', kind: 'entry' });

    expect(detector.update({ events: [entryEvent(10, 'sig-1')], snap: withPosition })).toEqual([]);
  });

  it('alerts once for a closed trade across event and recent_trades', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const event = exitEvent(11, 'trade-9', 'take_profit');
    const alerts = detector.update({ events: [event], snap });
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toMatchObject({ id: 'exit:trade-9', kind: 'target', title: 'Objetivo alcanzado' });

    const withTrade = makeSnapshot({ recent_trades: [makeTrade({ id: 'trade-9', exit_reason: 'take_profit' })] });
    expect(detector.update({ events: [event], snap: withTrade })).toEqual([]);
  });

  it('alerts from recent_trades when the exit event is missing', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const trade = makeTrade({ id: 'trade-9', exit_reason: 'stop_loss', pnl: -100, r_multiple: -1 });
    const withTrade = makeSnapshot({ recent_trades: [trade] });
    const alerts = detector.update({ events: [], snap: withTrade });
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toMatchObject({ id: 'exit:trade-9', kind: 'stop', title: 'Stop loss' });

    expect(detector.update({ events: [exitEvent(12, 'trade-9', 'stop_loss')], snap: withTrade })).toEqual([]);
  });

  it('alerts once when emergency activates and again after it is cleared', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const event = makeEvent({
      id: 20,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'risk',
      message: 'PARADA DE EMERGENCIA: Pérdida diaria. Entradas bloqueadas.',
    });
    const active = makeSnapshot({ risk: makeRisk({ emergency: true, emergency_reason: 'Pérdida diaria' }) });
    const first = detector.update({ events: [event], snap: active });
    expect(first).toHaveLength(1);
    expect(first[0]).toMatchObject({ kind: 'emergency', title: 'Parada de emergencia' });

    expect(detector.update({ events: [event], snap: { ...active, server_time: active.server_time + 1 } })).toEqual([]);

    const cleared = makeSnapshot({ server_time: 1_700_200_010, risk: makeRisk({ emergency: false }) });
    expect(detector.update({ events: [event], snap: cleared })).toEqual([]);

    const again = detector.update({
      events: [event],
      snap: makeSnapshot({ server_time: 1_700_200_020, risk: makeRisk({ emergency: true, emergency_reason: 'Otra vez' }) }),
    });
    expect(again).toHaveLength(1);
    expect(again[0].kind).toBe('emergency');
  });

  it('does not re-alert when a stale snapshot without emergency arrives after the emergency event', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const event = makeEvent({
      id: 21,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'risk',
      message: 'PARADA DE EMERGENCIA: Manual. Entradas bloqueadas.',
    });
    const active = makeSnapshot({
      server_time: 1_700_200_002,
      risk: makeRisk({ emergency: true, emergency_reason: 'Manual' }),
    });
    expect(detector.update({ events: [event], snap: active })).toHaveLength(1);

    const stale = makeSnapshot({ server_time: 1_700_200_000, risk: makeRisk({ emergency: false }) });
    expect(detector.update({ events: [event], snap: stale })).toEqual([]);
    expect(detector.update({ events: [event], snap: active })).toEqual([]);

    const cleared = makeSnapshot({ server_time: 1_700_200_010, risk: makeRisk({ emergency: false }) });
    expect(detector.update({ events: [event], snap: cleared })).toEqual([]);

    const again = makeSnapshot({
      server_time: 1_700_200_020,
      risk: makeRisk({ emergency: true, emergency_reason: 'Otra vez' }),
    });
    expect(detector.update({ events: [event], snap: again })).toHaveLength(1);
  });

  it('alerts on an emergency state change even without an event', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const active = makeSnapshot({ risk: makeRisk({ emergency: true, emergency_reason: 'Manual' }) });
    const alerts = detector.update({ events: [], snap: active });
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toMatchObject({ kind: 'emergency', title: 'Parada de emergencia' });
    expect(alerts[0].body).toContain('Manual');
  });

  it('fires engine errors and throttles identical repeated errors', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const errorEvent = (id: number, ts: number, message = 'Error procesando vela: boom') =>
      makeEvent({ id, ts, level: 'ERROR', category: 'engine', message });

    const first = detector.update({ events: [errorEvent(30, NEW_TS)], snap });
    expect(first).toHaveLength(1);
    expect(first[0]).toMatchObject({ kind: 'error', title: 'Error del motor' });

    const repeated = detector.update({
      events: [errorEvent(30, NEW_TS), errorEvent(31, NEW_TS + 5_000)],
      snap,
    });
    expect(repeated).toEqual([]);

    const different = detector.update({
      events: [errorEvent(30, NEW_TS), errorEvent(31, NEW_TS + 5_000), errorEvent(32, NEW_TS + 6_000, 'Error procesando vela: otro')],
      snap,
    });
    expect(different).toHaveLength(1);
    expect(different[0].body).toContain('otro');

    const afterCooldown = detector.update({
      events: [errorEvent(33, NEW_TS + ERROR_COOLDOWN_MS + 1_000)],
      snap,
    });
    expect(afterCooldown).toHaveLength(1);
  });

  it('ignores historical events that arrive after the first snapshot', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const old = entryEvent(40, 'sig-old', 1_700_000_000_000);
    expect(detector.update({ events: [old], snap })).toEqual([]);
  });

  it('returns alerts in chronological order when several events arrive together', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });

    const entry = entryEvent(50, 'sig-5', NEW_TS);
    const exit = exitEvent(51, 'trade-5', 'take_profit', NEW_TS + 1000);
    const alerts = detector.update({ events: [exit, entry], snap });
    expect(alerts.map((alert) => alert.id)).toEqual(['entry:sig-5', 'exit:trade-5']);
  });

  it('can be reset to seed again', () => {
    const detector = createAlertDetector();
    const snap = makeSnapshot();
    detector.update({ events: [], snap });
    expect(detector.update({ events: [entryEvent(60)], snap })).toHaveLength(1);

    detector.reset();
    expect(detector.update({ events: [entryEvent(60)], snap })).toEqual([]);
  });
});

describe('notificaciones del navegador', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('reports unsupported when Notification is missing', async () => {
    vi.stubGlobal('Notification', undefined);
    expect(notificationPermission()).toBe('unsupported');
    await expect(requestNotificationPermission()).resolves.toBe('unsupported');
    expect(showBrowserNotification(sampleAlert)).toBe(false);
  });

  it('asks permission only when it is still default', async () => {
    const requestPermission = vi.fn().mockResolvedValue('granted');
    class FakeNotification {
      static permission: NotificationPermission = 'default';
      static requestPermission = requestPermission;
      onclick: (() => void) | null = null;
      close = vi.fn();
      constructor(public title: string, public options?: NotificationOptions) {}
    }
    vi.stubGlobal('Notification', FakeNotification);

    expect(notificationPermission()).toBe('default');
    await expect(requestNotificationPermission()).resolves.toBe('granted');
    expect(requestPermission).toHaveBeenCalledTimes(1);

    FakeNotification.permission = 'granted';
    await expect(requestNotificationPermission()).resolves.toBe('granted');
    expect(requestPermission).toHaveBeenCalledTimes(1);

    FakeNotification.permission = 'denied';
    await expect(requestNotificationPermission()).resolves.toBe('denied');
    expect(requestPermission).toHaveBeenCalledTimes(1);
  });

  it('creates a notification only when permission is granted', () => {
    const created: Array<{ title: string; options?: NotificationOptions }> = [];
    class FakeNotification {
      static permission: NotificationPermission = 'granted';
      static requestPermission = vi.fn();
      onclick: (() => void) | null = null;
      close = vi.fn();
      constructor(public title: string, public options?: NotificationOptions) {
        created.push({ title, options });
      }
    }
    vi.stubGlobal('Notification', FakeNotification);

    expect(showBrowserNotification(sampleAlert)).toBe(true);
    expect(created).toHaveLength(1);
    expect(created[0].title).toBe('Entrada ejecutada');
    expect(created[0].options).toMatchObject({
      body: sampleAlert.body,
      tag: sampleAlert.id,
      silent: true,
    });

    FakeNotification.permission = 'denied';
    expect(showBrowserNotification(sampleAlert)).toBe(false);
    expect(created).toHaveLength(1);
  });
});

describe('sonido de alertas', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('does nothing when Web Audio is not available', () => {
    vi.stubGlobal('AudioContext', undefined);
    expect(() => playAlertSound('entry')).not.toThrow();
  });

  it('plays a short beep pattern with Web Audio', () => {
    const oscillators: Array<{ frequency: { value: number }; start: ReturnType<typeof vi.fn>; stop: ReturnType<typeof vi.fn> }> = [];
    class FakeOscillator {
      type = 'sine';
      frequency = { value: 0 };
      connect = vi.fn();
      start = vi.fn();
      stop = vi.fn();
    }
    class FakeGain {
      gain = { setValueAtTime: vi.fn(), exponentialRampToValueAtTime: vi.fn() };
      connect = vi.fn();
    }
    class FakeAudioContext {
      state = 'running';
      currentTime = 0;
      destination = {};
      createOscillator = () => {
        const osc = new FakeOscillator();
        oscillators.push(osc);
        return osc;
      };
      createGain = () => new FakeGain();
      resume = vi.fn().mockResolvedValue(undefined);
    }
    vi.stubGlobal('AudioContext', FakeAudioContext);

    playAlertSound('entry');
    expect(oscillators).toHaveLength(2);
    expect(oscillators.map((osc) => osc.frequency.value)).toEqual([660, 880]);
    expect(oscillators[0].start).toHaveBeenCalled();
    expect(oscillators[0].stop).toHaveBeenCalled();
  });
});

describe('alertas en inglés', () => {
  it('translates event bodies when the UI language is English', () => {
    expect(classifyEvent(entryEvent(1, 'sig-9'), 'en')).toMatchObject({
      title: 'Entry filled',
      body: 'Entry filled long 2 @ 20000.00 · SL 19950.00 · TP 20150.00',
    });
    expect(classifyEvent(exitEvent(2, 'trade-2', 'take_profit'), 'en')).toMatchObject({
      title: 'Target reached',
      body: 'Trade closed long 2 · Net P&L +150.00 USD (+1.50 R) · Take profit',
    });
    expect(classifyEvent(exitEvent(3, 'trade-3', 'stop_loss'), 'en')).toMatchObject({
      title: 'Stop loss',
      body: 'Trade closed long 2 · Net P&L -150.00 USD (-1.50 R) · Stop loss',
    });

    const emergency = makeEvent({
      id: 7,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'risk',
      message: 'PARADA DE EMERGENCIA: Pérdida diaria. Entradas bloqueadas.',
    });
    expect(classifyEvent(emergency, 'en')).toMatchObject({
      title: 'Emergency stop',
      body: 'EMERGENCY STOP: Daily loss. Entries blocked.',
    });

    const engineError = makeEvent({
      id: 8,
      ts: NEW_TS,
      level: 'ERROR',
      category: 'engine',
      message: 'Error procesando vela: boom',
    });
    expect(classifyEvent(engineError, 'en')).toMatchObject({
      title: 'Engine error',
      body: 'Error processing candle: boom',
    });
  });

  it('translates the emergency reason from the snapshot', () => {
    const detector = createAlertDetector();
    detector.update({ events: [], snap: makeSnapshot(), lang: 'en' });
    const alerts = detector.update({
      events: [],
      snap: makeSnapshot({
        server_time: 1_700_200_010,
        risk: makeRisk({
          emergency: true,
          emergency_reason: 'Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00',
        }),
      }),
      lang: 'en',
    });
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toMatchObject({
      kind: 'emergency',
      title: 'Emergency stop',
      body: 'Emergency stop: Prop firm max loss reached: balance 24000.00 <= threshold 24500.00. Entries blocked.',
    });
  });
});
