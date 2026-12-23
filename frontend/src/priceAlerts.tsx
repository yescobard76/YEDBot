import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useAlerts } from './alerts';
import { notificationPermission, primeAlertAudio, requestNotificationPermission } from './alertLogic';
import { useI18n } from './i18n';
import {
  PriceAlert,
  PriceAlertInput,
  createPriceAlert,
  evaluatePriceAlerts,
  priceAlertToTradeAlert,
  readPriceAlerts,
  rearmPriceAlert,
  removePriceAlert,
  writePriceAlerts,
} from './priceAlertLogic';
import { useApp } from './store';
import type { Snapshot } from './types';

export interface PriceAlertsContextValue {
  alerts: PriceAlert[];
  price: number | null;
  addAlert: (input: PriceAlertInput) => PriceAlert | null;
  removeAlert: (id: string) => void;
  rearmAlert: (id: string) => void;
}

const defaultContext: PriceAlertsContextValue = {
  alerts: [],
  price: null,
  addAlert: () => null,
  removeAlert: () => undefined,
  rearmAlert: () => undefined,
};

const PriceAlertsContext = createContext<PriceAlertsContextValue>(defaultContext);

export function currentNqPrice(snap: Snapshot | null | undefined): number | null {
  const last = Number(snap?.quotes?.MNQ?.last);
  return Number.isFinite(last) && last > 0 ? last : null;
}

export function PriceAlertsProvider({ children }: { children: React.ReactNode }) {
  const { snap } = useApp();
  const { notify } = useAlerts();
  const { lang } = useI18n();
  const [alerts, setAlerts] = useState<PriceAlert[]>(() => readPriceAlerts());
  const alertsRef = useRef(alerts);
  alertsRef.current = alerts;
  const price = currentNqPrice(snap);

  useEffect(() => {
    writePriceAlerts(alerts);
  }, [alerts]);

  useEffect(() => {
    if (price === null) return;
    const current = alertsRef.current;
    const { alerts: next, triggered } = evaluatePriceAlerts(current, price, Date.now());
    if (next !== current) {
      alertsRef.current = next;
      setAlerts(next);
    }
    if (!triggered.length) return;
    for (const alert of triggered) notify(priceAlertToTradeAlert(alert, lang));
  }, [price, alerts, notify, lang]);

  const addAlert = useCallback((input: PriceAlertInput) => {
    const alert = createPriceAlert(input);
    if (!alert) return null;
    setAlerts((prev) => [...prev, alert]);
    primeAlertAudio();
    if (notificationPermission() === 'default') void requestNotificationPermission();
    return alert;
  }, []);

  const removeAlert = useCallback((id: string) => {
    setAlerts((prev) => removePriceAlert(prev, id));
  }, []);

  const rearmAlert = useCallback(
    (id: string) => {
      setAlerts((prev) => rearmPriceAlert(prev, id, price));
    },
    [price],
  );

  const value = useMemo(
    () => ({ alerts, price, addAlert, removeAlert, rearmAlert }),
    [alerts, price, addAlert, removeAlert, rearmAlert],
  );

  return <PriceAlertsContext.Provider value={value}>{children}</PriceAlertsContext.Provider>;
}

export function usePriceAlerts() {
  return useContext(PriceAlertsContext);
}
