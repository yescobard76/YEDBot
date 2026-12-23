import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { api, wsUrl } from './api';
import { Auth, getAuth, setAuth } from './auth';
import { EventItem, OHLC, Snapshot } from './types';
import { useI18n } from './i18n';
import { uiServer, type UiMessage } from './uiMessage';

interface Toast {
  id: number;
  kind: 'success' | 'error' | 'info';
  message: UiMessage;
}

export type LoginResult = 'ok' | 'auth' | 'network';

interface AppState {
  snap: Snapshot | null;
  chartHistory: OHLC[];
  events: EventItem[];
  wsState: 'connecting' | 'open' | 'closed';
  error: UiMessage | null;
  refresh: () => Promise<void>;
  act: (fn: () => Promise<any>, success?: string) => Promise<boolean>;
  toast: Toast | null;
  dismissToast: () => void;
  auth: Auth | null;
  authRequired: boolean;
  login: (auth: Auth) => Promise<LoginResult>;
  logout: () => void;
}

const Ctx = createContext<AppState>({
  snap: null,
  chartHistory: [],
  events: [],
  wsState: 'connecting',
  error: null,
  refresh: async () => {},
  act: async () => false,
  toast: null,
  dismissToast: () => {},
  auth: null,
  authRequired: false,
  login: async () => 'auth',
  logout: () => {},
});

export function AppProvider({ children }: { children: React.ReactNode }) {
  const { lang, t } = useI18n();
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [chartHistory, setChartHistory] = useState<OHLC[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [wsState, setWsState] = useState<'connecting' | 'open' | 'closed'>('connecting');
  const [error, setError] = useState<UiMessage | null>(null);
  const [toast, setToast] = useState<Toast | null>(null);
  const [auth, setAuthState] = useState<Auth | null>(() => getAuth());
  const [authRequired, setAuthRequired] = useState(false);
  const toastTimer = useRef<number | null>(null);

  const mergeEvents = useCallback((incoming: EventItem[]) => {
    if (!incoming.length) return;
    setEvents((prev) => {
      if (prev.length) {
        let newest = -Infinity;
        for (const event of incoming) if (event.id > newest) newest = event.id;
        if (newest <= prev[0].id) return prev;
      }
      const known = new Set(prev.map((e) => e.id));
      const fresh = incoming.filter((e) => !known.has(e.id));
      if (!fresh.length) return prev;
      const map = new Map<number, EventItem>();
      [...prev, ...fresh].forEach((e) => map.set(e.id, e));
      const next = Array.from(map.values()).sort((a, b) => b.id - a.id).slice(0, 400);
      if (next.length === prev.length && next.every((e, index) => e === prev[index])) {
        return prev;
      }
      return next;
    });
  }, []);

  const refresh = useCallback(async () => {
    try {
      const data = (await api.status()) as Snapshot;
      setSnap(data);
      mergeEvents(data.events || []);
      setError(null);
    } catch (e: any) {
      if (e?.status === 401) {
        setAuthRequired(true);
        return;
      }
      setError(uiServer(e?.message, 'No se pudo conectar con el motor'));
    }
  }, [mergeEvents]);

  useEffect(() => {
    if (authRequired) return;
    refresh();
    let socket: WebSocket | null = null;
    let retry: number | null = null;
    let poll: number | null = null;
    let closedByUs = false;

    const connect = () => {
      setWsState('connecting');
      try {
        socket = new WebSocket(wsUrl());
      } catch {
        setWsState('closed');
        retry = window.setTimeout(connect, 3000);
        return;
      }
      socket.onopen = () => {
        setWsState('open');
        setError(null);
      };
      socket.onmessage = (msg) => {
        try {
          const payload = JSON.parse(msg.data);
          if (payload.type === 'snapshot') {
            setSnap(payload.data);
            mergeEvents(payload.data.events || []);
          } else if (payload.type === 'event') {
            mergeEvents([payload.data]);
          }
        } catch {
          /* mensaje no válido */
        }
      };
      socket.onclose = () => {
        setWsState('closed');
        if (!closedByUs) retry = window.setTimeout(connect, 2500);
      };
      socket.onerror = () => socket?.close();
    };

    connect();
    poll = window.setInterval(() => {
      if (!socket || socket.readyState !== WebSocket.OPEN) refresh();
    }, 5000);

    return () => {
      closedByUs = true;
      if (retry) window.clearTimeout(retry);
      if (poll) window.clearInterval(poll);
      socket?.close();
    };
  }, [refresh, mergeEvents, authRequired]);

  const sessionDate = snap?.session.date;
  useEffect(() => {
    // Un reinicio de estadísticas deja el motor sin sesión y con el feed
    // rebobinado. Hay que soltar también las velas cacheadas en el navegador;
    // si no, el gráfico seguiría mostrando el tramo anterior.
    if (!sessionDate) {
      setChartHistory([]);
      return;
    }
    let alive = true;
    api
      .chartHistory(6000)
      .then((data) => {
        if (alive) setChartHistory(data.bars || []);
      })
      .catch(() => {
        /* Si el endpoint no está disponible, el gráfico usa la sesión actual. */
      });
    return () => {
      alive = false;
    };
  }, [sessionDate, wsState]);

  const showToast = useCallback((kind: Toast['kind'], message: UiMessage) => {
    setToast({ id: Date.now(), kind, message });
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 6500);
  }, []);

  const dismissToast = useCallback(() => {
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    setToast(null);
  }, []);

  const act = useCallback(
    async (fn: () => Promise<any>, success?: string) => {
      try {
        const res = await fn();
        const message: UiMessage = res?.message
          ? { server: res.message }
          : success
            ? { key: success }
            : { key: 'Acción completada' };
        showToast('success', message);
        await refresh();
        return true;
      } catch (e: any) {
        showToast('error', uiServer(e?.message, 'La acción falló'));
        return false;
      }
    },
    [refresh, showToast],
  );

  const login = useCallback(
    async (next: Auth): Promise<LoginResult> => {
      setAuth(next);
      setAuthState(next);
      try {
        const data = (await api.status()) as Snapshot;
        setSnap(data);
        mergeEvents(data.events || []);
        setError(null);
        setAuthRequired(false);
        return 'ok';
      } catch (e: any) {
        setAuth(null);
        setAuthState(null);
        return e?.status === 401 ? 'auth' : 'network';
      }
    },
    [mergeEvents],
  );

  const logout = useCallback(() => {
    setAuth(null);
    setAuthState(null);
    setSnap(null);
    setChartHistory([]);
    setEvents([]);
    setError(null);
    setAuthRequired(true);
  }, []);

  const value = useMemo<AppState>(
    () => ({
      snap,
      chartHistory,
      events,
      wsState,
      error,
      refresh,
      act,
      toast,
      dismissToast,
      auth,
      authRequired,
      login,
      logout,
    }),
    [snap, chartHistory, events, wsState, error, refresh, act, toast, dismissToast, auth, authRequired, login, logout],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useApp() {
  return useContext(Ctx);
}
