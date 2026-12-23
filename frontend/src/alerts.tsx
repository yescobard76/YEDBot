import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { Icon, IconName } from './icons';
import { useApp } from './store';
import { TFunction, useI18n } from './i18n';
import { translateServerMessage } from './serverMessages';
import {
  AlertDetector,
  AlertKind,
  AlertPermission,
  TradeAlert,
  createAlertDetector,
  notificationPermission,
  playAlertSound,
  primeAlertAudio,
  readAlertsEnabled,
  requestNotificationPermission,
  showBrowserNotification,
  writeAlertsEnabled,
} from './alertLogic';

interface AlertsContextValue {
  enabled: boolean;
  setEnabled: (enabled: boolean) => void;
  permission: AlertPermission;
  alerts: TradeAlert[];
  dismissAlert: (id: string) => void;
  notify: (alert: TradeAlert) => void;
}

const defaultContext: AlertsContextValue = {
  enabled: false,
  setEnabled: () => undefined,
  permission: 'unsupported',
  alerts: [],
  dismissAlert: () => undefined,
  notify: () => undefined,
};

const AlertsContext = createContext<AlertsContextValue>(defaultContext);

const MAX_VISIBLE = 4;
const DISMISS_MS = 8000;
const URGENT_DISMISS_MS = 12000;

export function AlertsProvider({ children }: { children: React.ReactNode }) {
  const { snap, events } = useApp();
  const { lang } = useI18n();
  const [enabled, setEnabledState] = useState<boolean>(() => readAlertsEnabled());
  const [permission, setPermission] = useState<AlertPermission>(() => notificationPermission());
  const [alerts, setAlerts] = useState<TradeAlert[]>([]);
  const detectorRef = useRef<AlertDetector | null>(null);
  const timersRef = useRef<Map<string, number>>(new Map());

  const clearTimer = useCallback((id: string) => {
    const timer = timersRef.current.get(id);
    if (timer !== undefined) {
      window.clearTimeout(timer);
      timersRef.current.delete(id);
    }
  }, []);

  const dismissAlert = useCallback(
    (id: string) => {
      clearTimer(id);
      setAlerts((prev) => prev.filter((alert) => alert.id !== id));
    },
    [clearTimer],
  );

  const notify = useCallback(
    (alert: TradeAlert) => {
      setAlerts((prev) => {
        const next = prev.filter((item) => item.id !== alert.id);
        next.push(alert);
        return next.slice(-MAX_VISIBLE);
      });
      showBrowserNotification(alert);
      playAlertSound(alert.sound);
      clearTimer(alert.id);
      const ms = alert.kind === 'emergency' || alert.kind === 'error' ? URGENT_DISMISS_MS : DISMISS_MS;
      const timer = window.setTimeout(() => dismissAlert(alert.id), ms);
      timersRef.current.set(alert.id, timer);
    },
    [clearTimer, dismissAlert],
  );

  useEffect(() => {
    if (!detectorRef.current) detectorRef.current = createAlertDetector();
    const fresh = detectorRef.current.update({ events: events ?? [], snap, lang });
    if (!fresh.length || !enabled) return;

    setAlerts((prev) => {
      const next = [...prev];
      for (const alert of fresh) {
        if (!next.some((item) => item.id === alert.id)) next.push(alert);
      }
      return next.slice(-MAX_VISIBLE);
    });

    for (const alert of fresh) {
      showBrowserNotification(alert);
      playAlertSound(alert.sound);
      clearTimer(alert.id);
      const ms = alert.kind === 'emergency' || alert.kind === 'error' ? URGENT_DISMISS_MS : DISMISS_MS;
      const timer = window.setTimeout(() => dismissAlert(alert.id), ms);
      timersRef.current.set(alert.id, timer);
    }
  }, [events, snap, enabled, clearTimer, dismissAlert, lang]);

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      timers.forEach((timer) => window.clearTimeout(timer));
      timers.clear();
    };
  }, []);

  const setEnabled = useCallback((next: boolean) => {
    setEnabledState(next);
    writeAlertsEnabled(next);
    if (next) {
      primeAlertAudio();
      const current = notificationPermission();
      if (current === 'default') {
        void requestNotificationPermission().then((result) => setPermission(result));
      } else {
        setPermission(current);
      }
      return;
    }
    setAlerts([]);
    timersRef.current.forEach((timer) => window.clearTimeout(timer));
    timersRef.current.clear();
  }, []);

  const value = useMemo(
    () => ({ enabled, setEnabled, permission, alerts, dismissAlert, notify }),
    [enabled, setEnabled, permission, alerts, dismissAlert, notify],
  );

  return <AlertsContext.Provider value={value}>{children}</AlertsContext.Provider>;
}

export function useAlerts() {
  return useContext(AlertsContext);
}

function toggleTitle(enabled: boolean, permission: AlertPermission, t: TFunction): string {
  if (!enabled) return t('Activar alertas de operaciones (aviso en pantalla, notificación y sonido)');
  if (permission === 'denied') {
    return t('Alertas activadas · el navegador bloqueó las notificaciones; verás avisos en pantalla y oirás un sonido');
  }
  if (permission === 'granted') {
    return t('Alertas activadas · aviso en pantalla, notificación del navegador y sonido');
  }
  return t('Alertas activadas · aviso en pantalla y sonido');
}

export function AlertsToggle() {
  const { enabled, setEnabled, permission } = useAlerts();
  const { t } = useI18n();
  return (
    <button
      type="button"
      className={`alerts-toggle ${enabled ? 'on' : ''}`}
      aria-label={t('Alertas')}
      aria-pressed={enabled}
      title={toggleTitle(enabled, permission, t)}
      onClick={() => setEnabled(!enabled)}
    >
      <Icon name="bell" size={13} />
      <span className="alerts-toggle-label">{t('Alertas')}</span>
    </button>
  );
}

const ALERT_ICON: Record<AlertKind, IconName> = {
  entry: 'arrowUp',
  exit: 'trades',
  stop: 'arrowDown',
  target: 'check',
  emergency: 'shield',
  error: 'alert',
  price: 'bell',
};

export function AlertToasts() {
  const { alerts, dismissAlert } = useAlerts();
  const { lang, t } = useI18n();
  return (
    <div
      className="alert-stack"
      role="region"
      aria-label={t('Alertas de operaciones')}
      aria-live="polite"
      aria-atomic="false"
    >
      {alerts.map((alert) => (
        <div
          key={alert.id}
          className={`alert-toast ${alert.tone}`}
          role={alert.kind === 'emergency' || alert.kind === 'error' ? 'alert' : undefined}
        >
          <span className="alert-toast-icon">
            <Icon name={ALERT_ICON[alert.kind]} size={15} />
          </span>
          <div className="alert-toast-copy">
            <strong>{t(alert.title)}</strong>
            <span>{translateServerMessage(alert.body, lang)}</span>
          </div>
          <button
            type="button"
            className="btn ghost icon alert-toast-close"
            aria-label={t('Cerrar alerta: {title}', { title: t(alert.title) })}
            onClick={() => dismissAlert(alert.id)}
          >
            <Icon name="close" size={12} />
          </button>
        </div>
      ))}
    </div>
  );
}
