import React from 'react';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { EventItem, Snapshot } from './types';
import { makeEvent, makeSnapshot } from './test/fixtures';
import { ALERTS_STORAGE_KEY } from './alertLogic';
import { AlertToasts, AlertsProvider, AlertsToggle } from './alerts';
import { I18nProvider, LANG_STORAGE_KEY } from './i18n';

const mocks = vi.hoisted(() => ({
  state: { snap: null as Snapshot | null, events: [] as EventItem[] },
}));

vi.mock('./store', () => ({
  useApp: () => mocks.state,
}));

const NEW_TS = 1_700_200_001_000;

function entryEvent(id: number, signalId = 'sig-1'): EventItem {
  return makeEvent({
    id,
    ts: NEW_TS + id,
    level: 'SUCCESS',
    category: 'execution',
    message: 'Entrada ejecutada long 2 @ 20000.00 · SL 19950.00 · TP 20150.00',
    meta: { signal_id: signalId },
  });
}

function exitEvent(id: number, tradeId = 'trade-1'): EventItem {
  return makeEvent({
    id,
    ts: NEW_TS + id,
    level: 'SUCCESS',
    category: 'trade',
    message: 'Operación cerrada long 2 · P&L neto +150.00 USD (+1.50 R) · take_profit',
    meta: { trade_id: tradeId },
  });
}

function Harness() {
  return (
    <AlertsProvider>
      <AlertsToggle />
      <AlertToasts />
    </AlertsProvider>
  );
}

function installNotification(permission: NotificationPermission = 'default') {
  const created: Array<{ title: string; options?: NotificationOptions }> = [];
  const requestPermission = vi.fn().mockResolvedValue('granted');
  class FakeNotification {
    static permission: NotificationPermission = permission;
    static requestPermission = requestPermission;
    onclick: (() => void) | null = null;
    close = vi.fn();
    constructor(public title: string, public options?: NotificationOptions) {
      created.push({ title, options });
    }
  }
  vi.stubGlobal('Notification', FakeNotification);
  return { created, requestPermission, FakeNotification };
}

describe('alertas de operaciones', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state = { snap: null, events: [] };
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it('starts off, persists the toggle and asks for permission only when turning alerts on', async () => {
    const { requestPermission } = installNotification('default');
    mocks.state = { snap: makeSnapshot(), events: [] };
    render(<Harness />);

    const toggle = screen.getByRole('button', { name: 'Alertas' });
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(requestPermission).not.toHaveBeenCalled();
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBeNull();

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('true');
    expect(requestPermission).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(toggle).toHaveAttribute('title', expect.stringContaining('notificación')));

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(window.localStorage.getItem(ALERTS_STORAGE_KEY)).toBe('false');
    expect(requestPermission).toHaveBeenCalledTimes(1);
  });

  it('shows a toast and a browser notification for a new trade event when enabled', async () => {
    const { created } = installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(<Harness />);
    expect(screen.getByRole('button', { name: 'Alertas' })).toHaveAttribute('aria-pressed', 'true');

    const event = entryEvent(1);
    mocks.state = { snap: makeSnapshot(), events: [event] };
    rerender(<Harness />);

    const region = screen.getByRole('region', { name: 'Alertas de operaciones' });
    expect(region).toHaveAttribute('aria-live', 'polite');
    expect(await screen.findByText('Entrada ejecutada')).toBeInTheDocument();
    expect(screen.getByText(/Entrada ejecutada long 2/)).toBeInTheDocument();
    expect(created).toHaveLength(1);
    expect(created[0].title).toBe('Entrada ejecutada');

    mocks.state = { snap: makeSnapshot({ server_time: 1_700_200_001 }), events: [event] };
    rerender(<Harness />);
    expect(screen.getAllByText('Entrada ejecutada')).toHaveLength(1);
    expect(created).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Cerrar alerta: Entrada ejecutada' }));
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();
  });

  it('does not alert while disabled and does not replay old events when enabled', async () => {
    const { created } = installNotification('granted');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(<Harness />);

    const event = entryEvent(1);
    mocks.state = { snap: makeSnapshot(), events: [event] };
    rerender(<Harness />);
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();
    expect(created).toHaveLength(0);

    fireEvent.click(screen.getByRole('button', { name: 'Alertas' }));
    rerender(<Harness />);
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();

    const exit = exitEvent(2);
    mocks.state = { snap: makeSnapshot(), events: [exit, event] };
    rerender(<Harness />);
    expect(await screen.findByText('Objetivo alcanzado')).toBeInTheDocument();
    expect(created).toHaveLength(1);
    expect(created[0].title).toBe('Objetivo alcanzado');
  });

  it('ignores historical events present on first load', () => {
    installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    const old = makeEvent({
      id: 1,
      ts: 1_700_000_000_000,
      level: 'SUCCESS',
      category: 'execution',
      message: 'Entrada ejecutada long 2 @ 20000.00 · SL 19950.00 · TP 20150.00',
      meta: { signal_id: 'sig-old' },
    });
    mocks.state = { snap: makeSnapshot({ events: [old] }), events: [old] };
    render(<Harness />);
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();
  });

  it('marks emergency alerts as urgent', () => {
    installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(<Harness />);

    const emergency = makeEvent({
      id: 9,
      ts: NEW_TS + 9,
      level: 'ERROR',
      category: 'risk',
      message: 'PARADA DE EMERGENCIA: Pérdida diaria. Entradas bloqueadas.',
    });
    mocks.state = { snap: makeSnapshot(), events: [emergency] };
    rerender(<Harness />);
    expect(screen.getByRole('alert')).toHaveTextContent('Parada de emergencia');
  });

  it('clears visible alerts when alerts are turned off', () => {
    installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(<Harness />);

    mocks.state = { snap: makeSnapshot(), events: [entryEvent(1)] };
    rerender(<Harness />);
    expect(screen.getByText('Entrada ejecutada')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Alertas' }));
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();
  });

  it('shows translated alerts when the UI language is English', async () => {
    installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(
      <I18nProvider>
        <Harness />
      </I18nProvider>,
    );

    const event = entryEvent(1);
    mocks.state = { snap: makeSnapshot(), events: [event] };
    rerender(
      <I18nProvider>
        <Harness />
      </I18nProvider>,
    );

    expect(await screen.findByText('Entry filled')).toBeInTheDocument();
    expect(
      screen.getByText('Entry filled long 2 @ 20000.00 · SL 19950.00 · TP 20150.00'),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Close alert: Entry filled' })).toBeInTheDocument();
  });

  it('auto-dismisses alerts after a few seconds', () => {
    vi.useFakeTimers();
    installNotification('granted');
    window.localStorage.setItem(ALERTS_STORAGE_KEY, 'true');
    mocks.state = { snap: makeSnapshot(), events: [] };
    const { rerender } = render(<Harness />);

    mocks.state = { snap: makeSnapshot(), events: [entryEvent(1)] };
    rerender(<Harness />);
    expect(screen.getByText('Entrada ejecutada')).toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(8000);
    });
    expect(screen.queryByText('Entrada ejecutada')).not.toBeInTheDocument();
  });
});
