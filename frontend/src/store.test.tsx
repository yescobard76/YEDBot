import React from 'react';
import { act as reactAct, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeEvent, makeSnapshot } from './test/fixtures';
import { I18nProvider, LanguageSwitch, useI18n } from './i18n';
import { renderUiMessage } from './uiMessage';
import { AppProvider, useApp } from './store';

const mocks = vi.hoisted(() => ({
  status: vi.fn(),
  chartHistory: vi.fn(),
}));

vi.mock('./api', () => ({
  api: {
    status: mocks.status,
    chartHistory: mocks.chartHistory,
  },
  wsUrl: () => 'ws://test/api/ws',
}));

class FakeWebSocket {
  static OPEN = 1;
  static instances: FakeWebSocket[] = [];
  readyState = 0;
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  onerror: (() => void) | null = null;

  constructor(public url: string) {
    FakeWebSocket.instances.push(this);
  }

  close() {
    this.readyState = 3;
  }

  open() {
    this.readyState = 1;
    this.onopen?.();
  }

  emit(payload: unknown) {
    this.onmessage?.({ data: JSON.stringify(payload) });
  }
}

function Probe() {
  const { snap, chartHistory, events, wsState, error, refresh, act, toast, dismissToast, authRequired, login, logout } =
    useApp();
  const { lang, t } = useI18n();
  const [loginResult, setLoginResult] = React.useState('');
  const previousEvents = React.useRef(events);
  const [eventUpdates, setEventUpdates] = React.useState(0);
  React.useEffect(() => {
    if (previousEvents.current !== events) {
      previousEvents.current = events;
      setEventUpdates((count) => count + 1);
    }
  }, [events]);
  return (
    <div>
      <span data-testid="status">{snap ? snap.status : 'none'}</span>
      <span data-testid="events">{events.map((e) => e.id).join(',')}</span>
      <span data-testid="event-updates">{eventUpdates}</span>
      <span data-testid="bars">{chartHistory.length}</span>
      <span data-testid="ws">{wsState}</span>
      <span data-testid="error">{error ? renderUiMessage(error, lang, t) : ''}</span>
      <span data-testid="toast">{toast ? `${toast.kind}:${renderUiMessage(toast.message, lang, t)}` : ''}</span>
      <span data-testid="auth">{authRequired ? 'required' : 'ok'}</span>
      <span data-testid="login-result">{loginResult}</span>
      <button onClick={() => refresh()}>refresh</button>
      <button onClick={() => act(() => Promise.resolve({ message: 'Hecho' }))}>ok</button>
      <button onClick={() => act(() => Promise.reject(new Error('Falló')))}>fail</button>
      <button onClick={() => act(() => Promise.reject(new Error('')))}>fail-empty</button>
      <button onClick={() => act(() => Promise.resolve({}), 'Bot pausado')}>ok-key</button>
      <button onClick={dismissToast}>dismiss</button>
      <button onClick={async () => setLoginResult(await login({ kind: 'token', token: 'tok' }))}>login</button>
      <button onClick={logout}>logout</button>
      <LanguageSwitch />
    </div>
  );
}

function renderStore() {
  return render(
    <I18nProvider>
      <AppProvider>
        <Probe />
      </AppProvider>
    </I18nProvider>,
  );
}

describe('AppProvider', () => {
  beforeEach(() => {
    FakeWebSocket.instances = [];
    localStorage.clear();
    vi.stubGlobal('WebSocket', FakeWebSocket);
    mocks.status.mockReset();
    mocks.chartHistory.mockReset();
    mocks.status.mockResolvedValue(makeSnapshot({ events: [makeEvent({ id: 1 })] }));
    mocks.chartHistory.mockResolvedValue({
      bars: [{ t: 1, o: 1, h: 2, l: 1, c: 2, v: 1 }],
      count: 1,
      session: '2025-01-27',
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('loads the snapshot, events and chart history, then applies websocket messages', async () => {
    renderStore();

    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));
    expect(screen.getByTestId('events')).toHaveTextContent('1');
    await waitFor(() => expect(screen.getByTestId('bars')).toHaveTextContent('1'));
    expect(FakeWebSocket.instances).toHaveLength(1);
    expect(FakeWebSocket.instances[0].url).toBe('ws://test/api/ws');

    reactAct(() => FakeWebSocket.instances[0].open());
    expect(screen.getByTestId('ws')).toHaveTextContent('open');

    reactAct(() =>
      FakeWebSocket.instances[0].emit({
        type: 'snapshot',
        data: makeSnapshot({ status: 'paused', events: [makeEvent({ id: 2 })] }),
      }),
    );
    expect(screen.getByTestId('status')).toHaveTextContent('paused');
    expect(screen.getByTestId('events')).toHaveTextContent('2,1');

    reactAct(() => FakeWebSocket.instances[0].emit({ type: 'event', data: makeEvent({ id: 3 }) }));
    expect(screen.getByTestId('events')).toHaveTextContent('3,2,1');
  });

  it('keeps the events array when a snapshot repeats known events', async () => {
    renderStore();
    await waitFor(() => expect(screen.getByTestId('events')).toHaveTextContent('1'));
    await waitFor(() => expect(screen.getByTestId('event-updates')).toHaveTextContent('1'));

    reactAct(() =>
      FakeWebSocket.instances[0].emit({
        type: 'snapshot',
        data: makeSnapshot({ events: [makeEvent({ id: 1 })] }),
      }),
    );
    expect(screen.getByTestId('event-updates')).toHaveTextContent('1');

    reactAct(() =>
      FakeWebSocket.instances[0].emit({
        type: 'snapshot',
        data: makeSnapshot({ events: [makeEvent({ id: 2 }), makeEvent({ id: 1 })] }),
      }),
    );
    expect(screen.getByTestId('events')).toHaveTextContent('2,1');
    expect(screen.getByTestId('event-updates')).toHaveTextContent('2');
  });

  it('shows a toast for successful and failed actions', async () => {
    renderStore();
    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));

    fireEvent.click(screen.getByRole('button', { name: 'ok' }));
    await waitFor(() => expect(screen.getByTestId('toast')).toHaveTextContent('success:Hecho'));
    expect(mocks.status).toHaveBeenCalledTimes(2);

    fireEvent.click(screen.getByRole('button', { name: 'dismiss' }));
    expect(screen.getByTestId('toast')).toHaveTextContent('');

    fireEvent.click(screen.getByRole('button', { name: 'fail' }));
    await waitFor(() => expect(screen.getByTestId('toast')).toHaveTextContent('error:Falló'));
  });

  it('keeps the error until a refresh succeeds', async () => {
    mocks.status.mockRejectedValueOnce(new Error('Motor apagado'));
    renderStore();

    await waitFor(() => expect(screen.getByTestId('error')).toHaveTextContent('Motor apagado'));
    expect(screen.getByTestId('status')).toHaveTextContent('none');

    fireEvent.click(screen.getByRole('button', { name: 'refresh' }));
    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));
    expect(screen.getByTestId('error')).toHaveTextContent('');
  });

  it('clears cached chart history when the session is reset', async () => {
    mocks.status.mockResolvedValue(makeSnapshot({ session: { ...makeSnapshot().session, date: null } }));
    renderStore();
    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));
    expect(mocks.chartHistory).not.toHaveBeenCalled();

    reactAct(() =>
      FakeWebSocket.instances[0].emit({
        type: 'snapshot',
        data: makeSnapshot(),
      }),
    );
    await waitFor(() => expect(screen.getByTestId('bars')).toHaveTextContent('1'));
    expect(mocks.chartHistory).toHaveBeenCalledWith(6000);
  });

  it('asks for login on 401 and logs in with a token', async () => {
    mocks.status.mockRejectedValueOnce(Object.assign(new Error('Authentication required'), { status: 401 }));
    renderStore();

    await waitFor(() => expect(screen.getByTestId('auth')).toHaveTextContent('required'));
    expect(screen.getByTestId('status')).toHaveTextContent('none');

    fireEvent.click(screen.getByRole('button', { name: 'login' }));
    await waitFor(() => expect(screen.getByTestId('auth')).toHaveTextContent('ok'));
    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));
    expect(localStorage.getItem('yed_auth')).toContain('tok');

    fireEvent.click(screen.getByRole('button', { name: 'logout' }));
    await waitFor(() => expect(screen.getByTestId('auth')).toHaveTextContent('required'));
    expect(localStorage.getItem('yed_auth')).toBeNull();
  });

  it('reports bad credentials separately from a network failure on login', async () => {
    mocks.status.mockRejectedValueOnce(Object.assign(new Error('Authentication required'), { status: 401 }));
    renderStore();
    await waitFor(() => expect(screen.getByTestId('auth')).toHaveTextContent('required'));

    mocks.status.mockRejectedValueOnce(Object.assign(new Error('Authentication required'), { status: 401 }));
    fireEvent.click(screen.getByRole('button', { name: 'login' }));
    await waitFor(() => expect(screen.getByTestId('login-result')).toHaveTextContent('auth'));
    expect(screen.getByTestId('auth')).toHaveTextContent('required');

    mocks.status.mockRejectedValueOnce(new TypeError('Failed to fetch'));
    fireEvent.click(screen.getByRole('button', { name: 'login' }));
    await waitFor(() => expect(screen.getByTestId('login-result')).toHaveTextContent('network'));
    expect(screen.getByTestId('auth')).toHaveTextContent('required');
  });

  it('updates the connection error when the language changes', async () => {
    mocks.status.mockRejectedValueOnce(new Error(''));
    renderStore();

    await waitFor(() =>
      expect(screen.getByTestId('error')).toHaveTextContent('No se pudo conectar con el motor'),
    );
    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByTestId('error')).toHaveTextContent('Could not connect to the engine');
  });

  it('updates visible toasts when the language changes', async () => {
    renderStore();
    await waitFor(() => expect(screen.getByTestId('status')).toHaveTextContent('running'));

    fireEvent.click(screen.getByRole('button', { name: 'fail-empty' }));
    await waitFor(() => expect(screen.getByTestId('toast')).toHaveTextContent('error:La acción falló'));
    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByTestId('toast')).toHaveTextContent('error:The action failed');

    fireEvent.click(screen.getByRole('button', { name: 'ok-key' }));
    await waitFor(() => expect(screen.getByTestId('toast')).toHaveTextContent('success:Bot paused'));
    fireEvent.click(screen.getByRole('button', { name: 'ES' }));
    expect(screen.getByTestId('toast')).toHaveTextContent('success:Bot pausado');
  });
});
