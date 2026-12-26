import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, wsUrl } from './api';
import { setAuth } from './auth';

function jsonResponse(body: unknown, ok = true, status = 200) {
  return {
    ok,
    status,
    json: async () => body,
  } as Response;
}

describe('api client', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('sends GET requests to /api and returns JSON', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'running' }));
    vi.stubGlobal('fetch', fetchMock);

    const result = await api.status();

    expect(result).toEqual({ status: 'running' });
    expect(fetchMock).toHaveBeenCalledWith('/api/status', {
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('uses the detail message from an error response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'El motor no está pausado' }, false, 400)));

    await expect(api.bot('resume')).rejects.toThrow('El motor no está pausado');
  });

  it('falls back to the HTTP status when the error body is not JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => {
          throw new Error('not json');
        },
      } as unknown as Response),
    );

    await expect(api.status()).rejects.toThrow('Error 500');
  });

  it('serializes object error details', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: { field: 'risk' } }, false, 422)));

    await expect(api.saveConfig({})).rejects.toThrow('{"field":"risk"}');
  });

  it('builds query strings and skips empty values', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ items: [], total: 0 }));
    vi.stubGlobal('fetch', fetchMock);

    await api.trades({ period: '30d', direction: 'long', result: '', signal_type: '', limit: 25 });

    expect(fetchMock.mock.calls[0][0]).toBe('/api/trades?period=30d&direction=long&limit=25');
  });

  it('sends JSON bodies for mutations', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }));
    vi.stubGlobal('fetch', fetchMock);

    await api.saveConfig({ risk: { max_contracts: 5 } }, true);
    expect(fetchMock).toHaveBeenLastCalledWith('/api/config', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patch: { risk: { max_contracts: 5 } }, force: true }),
    });

    await api.resetStats(true, { confirmDeleteBacktests: true, archive: false });
    expect(fetchMock).toHaveBeenLastCalledWith('/api/stats/reset', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        delete_backtests: true,
        confirm_delete_backtests: true,
        archive: false,
      }),
    });
  });

  it('calls the update endpoints', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ available: true }));
    vi.stubGlobal('fetch', fetchMock);

    await api.updateStatus();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/update/status', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.updateStatus(true);
    expect(fetchMock).toHaveBeenLastCalledWith('/api/update/status?refresh=true', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.applyUpdate();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/update/apply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('calls the broker endpoints', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ connected: false }));
    vi.stubGlobal('fetch', fetchMock);

    await api.brokerStatus();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/broker/status', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.connectBroker();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/broker/connect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: 'simulated' }),
    });

    await api.disconnectBroker();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/broker/disconnect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('calls the notify endpoints', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ enabled: false }));
    vi.stubGlobal('fetch', fetchMock);

    await api.notifyStatus();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/notify/status', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.saveNotifyConfig({
      provider: 'telegram',
      telegram_bot_token: '123',
      telegram_chat_id: '999',
      events: ['entry', 'error'],
    });
    expect(fetchMock).toHaveBeenLastCalledWith('/api/notify/config', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        provider: 'telegram',
        telegram_bot_token: '123',
        telegram_chat_id: '999',
        events: ['entry', 'error'],
      }),
    });

    await api.testNotify();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/notify/test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('builds the websocket url from the current page', () => {
    expect(wsUrl()).toBe('ws://localhost:3000/api/ws');
  });

  it('calls the lab run status endpoint with the job id', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true, status: 'running' }));
    vi.stubGlobal('fetch', fetchMock);

    await api.labRunStatus('job-1');

    expect(fetchMock).toHaveBeenCalledWith('/api/lab/run/status?job_id=job-1', {
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('keeps the structured lab error code and retry_after', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({ detail: 'Free model is busy.', code: 'rate_limited', retry_after: 31 }, false, 429),
      ),
    );

    await expect(api.labRun()).rejects.toMatchObject({
      name: 'ApiError',
      status: 429,
      code: 'rate_limited',
      retryAfter: 31,
      message: 'Free model is busy.',
    });
  });

  it('turns a network failure into an ApiError with status 0', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));

    await expect(api.labRun()).rejects.toMatchObject({ name: 'ApiError', status: 0 });
  });

  it('sends persist: false when comparing presets without saving', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ comparison: [] }));
    vi.stubGlobal('fetch', fetchMock);

    await api.presets({ days: 3, presets: ['baseline'], start_date: '2025-12-15', persist: false });

    expect(fetchMock).toHaveBeenCalledWith('/api/backtest/presets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ days: 3, presets: ['baseline'], start_date: '2025-12-15', persist: false }),
    });
  });

  it('posts the Monte Carlo simulation payload', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ p_max_loss: 0.1 }));
    vi.stubGlobal('fetch', fetchMock);

    const payload = {
      risk_per_trade: 250,
      max_loss: 500,
      profit_target: 1000,
      horizon_sessions: 60,
      simulations: 2000,
      period: '30d',
    };
    await api.monteCarlo(payload);

    expect(fetchMock).toHaveBeenCalledWith('/api/stats/montecarlo', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  });

  it('reads the version from /api/health even when degraded', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'degraded', version: '1.0.0' }, false, 503));
    vi.stubGlobal('fetch', fetchMock);

    await expect(api.health()).resolves.toMatchObject({ version: '1.0.0' });
    expect(fetchMock).toHaveBeenCalledWith('/api/health', {
      headers: { 'Content-Type': 'application/json' },
    });
  });

  it('sends journal updates and reads the weekly review', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ id: 'trade-1' }));
    vi.stubGlobal('fetch', fetchMock);

    await api.trade('trade-1');
    expect(fetchMock).toHaveBeenLastCalledWith('/api/trades/trade-1', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.updateJournal('trade-1', { notes: 'ok', tags: ['error'], screenshot: '' });
    expect(fetchMock).toHaveBeenLastCalledWith('/api/trades/trade-1/journal', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ notes: 'ok', tags: ['error'], screenshot: '' }),
    });

    await api.weeklyReview('2026-12-23');
    expect(fetchMock).toHaveBeenLastCalledWith('/api/journal/weekly?week_of=2026-12-23', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.weeklyReview();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/journal/weekly', {
      headers: { 'Content-Type': 'application/json' },
    });

    await api.journalTags();
    expect(fetchMock).toHaveBeenLastCalledWith('/api/journal/tags', {
      headers: { 'Content-Type': 'application/json' },
    });
  });
});

describe('api auth', () => {
  afterEach(() => {
    localStorage.clear();
    vi.unstubAllGlobals();
  });

  it('sends the bearer token when auth is stored', async () => {
    setAuth({ kind: 'token', token: 'tok' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'running' }));
    vi.stubGlobal('fetch', fetchMock);

    await api.status();

    expect(fetchMock).toHaveBeenCalledWith('/api/status', {
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer tok' },
    });
  });

  it('sends basic auth when auth is stored', async () => {
    setAuth({ kind: 'basic', user: 'yoanis', password: 'pw' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'running' }));
    vi.stubGlobal('fetch', fetchMock);

    await api.status();

    expect(fetchMock).toHaveBeenCalledWith('/api/status', {
      headers: { 'Content-Type': 'application/json', Authorization: 'Basic eW9hbmlzOnB3' },
    });
  });

  it('throws AuthError on 401', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'Authentication required' }, false, 401)),
    );

    await expect(api.status()).rejects.toMatchObject({
      name: 'AuthError',
      status: 401,
      message: 'Authentication required',
    });
  });

  it('sends auth to /api/health and throws AuthError on 401', async () => {
    setAuth({ kind: 'token', token: 'tok' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ version: '1.0.0' }));
    vi.stubGlobal('fetch', fetchMock);

    await api.health();

    expect(fetchMock).toHaveBeenCalledWith('/api/health', {
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer tok' },
    });

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'Authentication required' }, false, 401)),
    );
    await expect(api.health()).rejects.toMatchObject({ name: 'AuthError', status: 401 });
  });

  it('downloads the backup zip with its filename', async () => {
    setAuth(null);
    const blob = new Blob(['zip']);
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({
        'Content-Disposition': 'attachment; filename="yedbot-backup-20261223-0745.zip"',
      }),
      blob: async () => blob,
    } as unknown as Response);
    vi.stubGlobal('fetch', fetchMock);

    const result = await api.downloadBackup();

    expect(result.blob).toBe(blob);
    expect(result.filename).toBe('yedbot-backup-20261223-0745.zip');
    expect(fetchMock).toHaveBeenCalledWith('/api/backup/download', { headers: {} });
  });

  it('uploads the backup zip as multipart', async () => {
    setAuth(null);
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse({ ok: true, message: 'Copia restaurada.', files: ['config.json'], backup_path: null }),
      );
    vi.stubGlobal('fetch', fetchMock);
    const file = new File(['zip'], 'copia.zip', { type: 'application/zip' });

    const result = await api.restoreBackup(file);

    expect(result.ok).toBe(true);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/backup/restore');
    expect(init.method).toBe('POST');
    expect(init.headers).toEqual({});
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.body as FormData).get('file')).toBe(file);
  });

  it('uses the detail message when a backup restore is rejected', async () => {
    setAuth(null);
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'El archivo no es un ZIP válido.' }, false, 400)),
    );

    await expect(api.restoreBackup(new File(['x'], 'copia.zip'))).rejects.toThrow(
      'El archivo no es un ZIP válido.',
    );
  });

  it('downloads CSV exports with auth', async () => {
    setAuth({ kind: 'token', token: 'tok' });
    const blob = new Blob(['a,b']);
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      blob: async () => blob,
    } as unknown as Response);
    vi.stubGlobal('fetch', fetchMock);

    const result = await api.exportTrades({ period: '30d', direction: 'long' });

    expect(result).toBe(blob);
    expect(fetchMock).toHaveBeenCalledWith('/api/trades/export.csv?period=30d&direction=long', {
      headers: { Authorization: 'Bearer tok' },
    });
  });

  it('throws AuthError when a CSV export is unauthorized', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 401 } as unknown as Response),
    );

    await expect(api.exportTrades({ period: 'all' })).rejects.toMatchObject({
      name: 'AuthError',
      status: 401,
    });
  });

  it('adds auth to the websocket url', () => {
    setAuth({ kind: 'token', token: 'a b' });
    expect(wsUrl()).toBe('ws://localhost:3000/api/ws?token=a%20b');

    setAuth({ kind: 'basic', user: 'yoanis', password: 'pw' });
    expect(wsUrl()).toBe('ws://localhost:3000/api/ws?auth=eW9hbmlzOnB3');
  });
});
