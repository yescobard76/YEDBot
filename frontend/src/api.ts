import { authHeader, basicEncode, getAuth } from './auth';
import type {
  AnalyticsResponse,
  BacktestResult,
  BrokerConnectResponse,
  BrokerDisconnectResponse,
  BrokerStatus,
  DatasetStatus,
  JournalUpdate,
  LabIdeasResponse,
  LabRunResponse,
  LabSlicesResponse,
  LabTestResponse,
  MarketStatus,
  MonteCarloRequest,
  MonteCarloResponse,
  OHLC,
  PresetCatalogResponse,
  PresetComparisonResponse,
  SystemStatus,
  TagStatsResponse,
  Trade,
  TradeBarsResponse,
  UpdateApplyResult,
  UpdateStatus,
  WeeklyReview,
} from './types';

export type NotifyEventKind = 'entry' | 'exit' | 'stop' | 'emergency' | 'daily_loss' | 'error';

export interface NotifyStatus {
  enabled: boolean;
  provider: 'off' | 'telegram' | 'ntfy';
  configured: boolean;
  source: 'config' | 'env' | 'none';
  events: NotifyEventKind[];
  telegram: {
    configured: boolean;
    chat_id: string;
    token_masked: string;
    token_set: boolean;
  };
  ntfy: {
    configured: boolean;
    url: string;
    token_masked: string;
    token_set: boolean;
  };
}

export interface NotifyConfigInput {
  provider: 'off' | 'telegram' | 'ntfy';
  telegram_bot_token?: string;
  telegram_chat_id?: string;
  ntfy_url?: string;
  ntfy_token?: string;
  events?: NotifyEventKind[];
}

export interface NotifyTestResult {
  ok: boolean;
  message: string;
  error: string | null;
}

export interface BackupRestoreResult {
  ok: boolean;
  message: string;
  files: string[];
  backup_path: string | null;
}

const BASE = '/api';

export class AuthError extends Error {
  status = 401;

  constructor(message = 'Authentication required') {
    super(message);
    this.name = 'AuthError';
  }
}

export class ApiError extends Error {
  status: number;
  code?: string;
  retryAfter?: number;

  constructor(message: string, status: number, code?: string, retryAfter?: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const auth = getAuth();
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (auth) headers.Authorization = authHeader(auth);
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      ...options,
      headers: { ...headers, ...((options?.headers as Record<string, string>) || {}) },
    });
  } catch {
    throw new ApiError('Network error', 0);
  }
  if (!res.ok) {
    let message = `Error ${res.status}`;
    let code: string | undefined;
    let retryAfter: number | undefined;
    try {
      const body = await res.json();
      message = body?.detail || message;
      if (typeof body?.code === 'string') code = body.code;
      if (typeof body?.retry_after === 'number') retryAfter = body.retry_after;
    } catch {
      /* respuesta no JSON */
    }
    const text = typeof message === 'string' ? message : JSON.stringify(message);
    if (res.status === 401) throw new AuthError(text);
    throw new ApiError(text, res.status, code, retryAfter);
  }
  return (await res.json()) as T;
}

async function health(): Promise<{ version: string }> {
  const auth = getAuth();
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (auth) headers.Authorization = authHeader(auth);
  const res = await fetch(`${BASE}/health`, { headers });
  let body: any = null;
  try {
    body = await res.json();
  } catch {
    /* respuesta no JSON */
  }
  if (res.status === 401) {
    throw new AuthError(typeof body?.detail === 'string' ? body.detail : 'Authentication required');
  }
  if (!body || typeof body.version !== 'string') {
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Error ${res.status}`);
  }
  return body as { version: string };
}

async function download(path: string): Promise<Blob> {
  const auth = getAuth();
  const headers: Record<string, string> = {};
  if (auth) headers.Authorization = authHeader(auth);
  const res = await fetch(`${BASE}${path}`, { headers });
  if (!res.ok) {
    if (res.status === 401) throw new AuthError('Authentication required');
    throw new Error(`Error ${res.status}`);
  }
  return await res.blob();
}

async function errorMessage(res: Response): Promise<string> {
  let message = `Error ${res.status}`;
  try {
    const body = await res.json();
    message = body?.detail || message;
  } catch {
    /* respuesta no JSON */
  }
  return typeof message === 'string' ? message : JSON.stringify(message);
}

async function downloadWithName(path: string): Promise<{ blob: Blob; filename: string }> {
  const auth = getAuth();
  const headers: Record<string, string> = {};
  if (auth) headers.Authorization = authHeader(auth);
  const res = await fetch(`${BASE}${path}`, { headers });
  if (!res.ok) {
    const text = await errorMessage(res);
    if (res.status === 401) throw new AuthError(text);
    throw new Error(text);
  }
  const disposition = res.headers.get('Content-Disposition') || '';
  const match = /filename="?([^";]+)"?/i.exec(disposition);
  return { blob: await res.blob(), filename: match?.[1] || 'yedbot-backup.zip' };
}

async function upload<T>(path: string, file: File): Promise<T> {
  const auth = getAuth();
  const headers: Record<string, string> = {};
  if (auth) headers.Authorization = authHeader(auth);
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${BASE}${path}`, { method: 'POST', headers, body: form });
  if (!res.ok) {
    const text = await errorMessage(res);
    if (res.status === 401) throw new AuthError(text);
    throw new Error(text);
  }
  return (await res.json()) as T;
}

function queryString(params: Record<string, string | number>): string {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v !== undefined && v !== null) qs.set(k, String(v));
  });
  return qs.toString();
}

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  status: () => request<any>('/status'),
  health,
  systemStatus: () => request<SystemStatus>('/system/status'),
  marketStatus: () => request<MarketStatus>('/market/status'),
  datasetStatus: () => request<DatasetStatus>('/dataset/status'),
  config: () => request<any>('/config'),
  saveConfig: (patch: any, force = false) =>
    request<any>('/config', { method: 'PUT', body: JSON.stringify({ patch, force }) }),
  resetConfig: () => request<any>('/config/reset', { method: 'POST' }),
  bot: (action: 'start' | 'pause' | 'resume' | 'stop') =>
    request<any>(`/bot/${action}`, { method: 'POST' }),
  closePosition: () => request<any>('/position/close', { method: 'POST' }),
  cancelOrders: () => request<any>('/orders/cancel', { method: 'POST' }),
  brokerStatus: () => request<BrokerStatus>('/broker/status'),
  connectBroker: (kind = 'simulated') =>
    request<BrokerConnectResponse>('/broker/connect', {
      method: 'POST',
      body: JSON.stringify({ kind }),
    }),
  disconnectBroker: () =>
    request<BrokerDisconnectResponse>('/broker/disconnect', { method: 'POST' }),
  notifyStatus: () => request<NotifyStatus>('/notify/status'),
  saveNotifyConfig: (payload: NotifyConfigInput) =>
    request<{ ok: boolean; message: string; status: NotifyStatus }>('/notify/config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  testNotify: () => request<NotifyTestResult>('/notify/test', { method: 'POST' }),
  downloadBackup: () => downloadWithName('/backup/download'),
  restoreBackup: (file: File) => upload<BackupRestoreResult>('/backup/restore', file),
  emergency: (reason: string, closePositions: boolean) =>
    request<any>('/emergency', {
      method: 'POST',
      body: JSON.stringify({ reason, close_positions: closePositions }),
    }),
  clearEmergency: () => request<any>('/emergency', { method: 'DELETE' }),
  trades: (params: Record<string, string | number>) => request<any>(`/trades?${queryString(params)}`),
  exportTrades: (params: Record<string, string | number>) => download(`/trades/export.csv?${queryString(params)}`),
  trade: (id: string) => request<Trade>(`/trades/${encodeURIComponent(id)}`),
  tradeBars: (id: string) => request<TradeBarsResponse>(`/trades/${encodeURIComponent(id)}/bars`),
  updateJournal: (id: string, patch: JournalUpdate) =>
    request<Trade>(`/trades/${encodeURIComponent(id)}/journal`, {
      method: 'PATCH',
      body: JSON.stringify(patch),
    }),
  weeklyReview: (weekOf?: string) =>
    request<WeeklyReview>(`/journal/weekly${weekOf ? `?week_of=${encodeURIComponent(weekOf)}` : ''}`),
  journalTags: () => request<TagStatsResponse>('/journal/tags'),
  events: (level?: string, limit = 200) =>
    request<any>(`/events?level=${encodeURIComponent(level || 'all')}&limit=${limit}`),
  stats: (period?: string) => request<any>(`/stats${period ? `?period=${period}` : ''}`),
  monteCarlo: (payload: MonteCarloRequest) =>
    request<MonteCarloResponse>('/stats/montecarlo', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  analytics: (period?: string) =>
    request<AnalyticsResponse>(`/stats/analytics${period && period !== 'all' ? `?period=${encodeURIComponent(period)}` : ''}`),
  previewResetStats: (deleteBacktests = false, archive = false) => {
    const qs = new URLSearchParams({
      delete_backtests: deleteBacktests ? 'true' : 'false',
      archive: archive ? 'true' : 'false',
    });
    return request<any>(`/stats/reset/preview?${qs.toString()}`);
  },
  resetStats: (
    deleteBacktests = false,
    options: { confirmDeleteBacktests?: boolean; archive?: boolean } = {},
  ) =>
    request<any>('/stats/reset', {
      method: 'POST',
      body: JSON.stringify({
        delete_backtests: deleteBacktests,
        confirm_delete_backtests: options.confirmDeleteBacktests ?? false,
        archive: options.archive ?? false,
      }),
    }),
  chartHistory: (limit = 6000) =>
    request<{ bars: OHLC[]; count: number; session: string | null }>(`/chart/history?limit=${limit}`),
  backtest: (payload: { days: number; overrides?: any; compare?: boolean; start_date?: string; idempotency_key?: string }) =>
    request<any>('/backtest/run', { method: 'POST', body: JSON.stringify(payload) }),
  latestBacktest: () => request<{ result: BacktestResult | null }>('/backtest/latest'),
  presetCatalog: () => request<PresetCatalogResponse>('/backtest/presets'),
  presets: (payload: { days: number; presets?: string[]; overrides?: any; start_date?: string; idempotency_key?: string; persist?: boolean }) =>
    request<PresetComparisonResponse>('/backtest/presets', { method: 'POST', body: JSON.stringify(payload) }),
  validateCsv: (path?: string, seriesMode = 'adjusted', excludeRollSessions = true) =>
    request<any>('/data/validate', {
      method: 'POST',
      body: JSON.stringify({
        path: path || null,
        series_mode: seriesMode,
        exclude_roll_sessions: excludeRollSessions,
      }),
    }),
  updateStatus: (refresh = false) =>
    request<UpdateStatus>(`/update/status${refresh ? '?refresh=true' : ''}`),
  applyUpdate: () => request<UpdateApplyResult>('/update/apply', { method: 'POST' }),
  labSlices: () => request<LabSlicesResponse>('/lab/slices'),
  labIdeas: () => request<LabIdeasResponse>('/lab/ideas'),
  labRun: () => request<LabRunResponse>('/lab/run', { method: 'POST' }),
  labRunStatus: (jobId?: string) =>
    request<LabRunResponse>(
      `/lab/run/status${jobId ? `?job_id=${encodeURIComponent(jobId)}` : ''}`,
    ),
  labTestIdea: (ideaId: number) =>
    request<LabTestResponse>(`/lab/ideas/${ideaId}/test`, { method: 'POST' }),
};

export function wsUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
  const base = `${proto}://${window.location.host}/api/ws`;
  const auth = getAuth();
  if (!auth) return base;
  if (auth.kind === 'token') return `${base}?token=${encodeURIComponent(auth.token)}`;
  return `${base}?auth=${encodeURIComponent(basicEncode(`${auth.user}:${auth.password}`))}`;
}
