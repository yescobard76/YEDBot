import { describe, expect, it } from 'vitest';
import {
  LAB_RETRY_MS,
  LAB_WEEK_MS,
  runStatusLabel,
  runStatusTone,
  shouldAutoRun,
  sliceGroupLabel,
  statusLabel,
  statusTone,
  trustedSlices,
} from './labLogic';
import type { LabIdeasResponse, LabSlicesResponse } from './types';

function makeIdeas(overrides: Partial<LabIdeasResponse> = {}): LabIdeasResponse {
  return {
    items: [],
    learned: [],
    last_run: null,
    last_attempt: null,
    llm: {
      configured: true,
      source: 'default',
      base_url: 'https://text.pollinations.ai/openai',
      model: 'openai-fast',
      api_key_set: false,
      cost: '$0',
      note: '',
    },
    ...overrides,
  };
}

function makeSlices(): LabSlicesResponse {
  return {
    trades: 30,
    min_n: 20,
    note: '',
    bars_used: false,
    slices: {
      weekday: [
        {
          key: 'tue',
          label: 'Tue',
          n: 25,
          mean_r: 0.2,
          profit_factor: 1.5,
          t_stat: 1.0,
          insufficient: false,
          note: '',
        },
        {
          key: 'mon',
          label: 'Mon',
          n: 5,
          mean_r: 0.1,
          profit_factor: 1.1,
          t_stat: 0.2,
          insufficient: true,
          note: 'not enough data',
        },
      ],
      trend: [
        {
          key: 'up',
          label: 'Up',
          n: 25,
          mean_r: 0.3,
          profit_factor: 1.8,
          t_stat: 2.4,
          insufficient: false,
          note: '',
        },
        {
          key: 'unknown',
          label: 'Trend unknown',
          n: 25,
          mean_r: 0,
          profit_factor: 1,
          t_stat: 0,
          insufficient: false,
          note: '',
        },
      ],
    },
  };
}

describe('shouldAutoRun', () => {
  const now = 1_800_000_000_000;

  it('skips simulated feeds, missing data and disabled routes', () => {
    expect(shouldAutoRun(makeIdeas(), now, true)).toBe(false);
    expect(shouldAutoRun(null, now, false)).toBe(false);
    expect(
      shouldAutoRun(
        makeIdeas({ llm: { ...makeIdeas().llm, configured: false } }),
        now,
        false,
      ),
    ).toBe(false);
  });

  it('runs when there was never a run', () => {
    expect(shouldAutoRun(makeIdeas(), now, false)).toBe(true);
  });

  it('waits seven days after a successful run', () => {
    const recent = Math.floor((now - LAB_WEEK_MS + 60_000) / 1000);
    const old = Math.floor((now - LAB_WEEK_MS - 60_000) / 1000);
    expect(
      shouldAutoRun(
        makeIdeas({
          last_run: {
            at: recent,
            date: '2026-12-25',
            status: 'ok',
            message: 'Saved 1 new idea.',
            ideas_added: 1,
            model: 'openai-fast',
            source: 'default',
          },
          last_attempt: {
            at: recent,
            date: '2026-12-25',
            status: 'ok',
            message: 'Saved 1 new idea.',
            ideas_added: 1,
            model: 'openai-fast',
            source: 'default',
          },
        }),
        now,
        false,
      ),
    ).toBe(false);
    expect(
      shouldAutoRun(
        makeIdeas({
          last_run: {
            at: old,
            date: '2026-12-01',
            status: 'ok',
            message: 'Saved 1 new idea.',
            ideas_added: 1,
            model: 'openai-fast',
            source: 'default',
          },
          last_attempt: {
            at: old,
            date: '2026-12-01',
            status: 'ok',
            message: 'Saved 1 new idea.',
            ideas_added: 1,
            model: 'openai-fast',
            source: 'default',
          },
        }),
        now,
        false,
      ),
    ).toBe(true);
  });

  it('waits one hour after a failed attempt', () => {
    const recent = Math.floor((now - LAB_RETRY_MS + 60_000) / 1000);
    const old = Math.floor((now - LAB_RETRY_MS - 60_000) / 1000);
    const errorRun = {
      at: recent,
      date: '2026-12-25',
      status: 'error',
      message: 'Free model is busy.',
      ideas_added: 0,
      model: 'openai-fast',
      source: 'default',
    };
    expect(shouldAutoRun(makeIdeas({ last_attempt: errorRun }), now, false)).toBe(false);
    expect(
      shouldAutoRun(makeIdeas({ last_attempt: { ...errorRun, at: old } }), now, false),
    ).toBe(true);
  });
});

describe('trustedSlices', () => {
  it('drops small, insufficient and unknown groups and sorts by t-stat', () => {
    const flat = trustedSlices(makeSlices());
    expect(flat.map((item) => `${item.dimension}:${item.key}`)).toEqual([
      'trend:up',
      'weekday:tue',
    ]);
    expect(flat[0].dimensionLabel).toBe('Tendencia');
    expect(flat[0].groupLabel).toBe('Alcista');
    expect(flat[1].groupLabel).toBe('mar');
  });

  it('translates labels to English', () => {
    const flat = trustedSlices(makeSlices(), 'en');
    expect(flat[0].dimensionLabel).toBe('Trend');
    expect(flat[0].groupLabel).toBe('Up');
    expect(flat[1].dimensionLabel).toBe('Day');
    expect(flat[1].groupLabel).toBe('Tue');
  });

  it('returns an empty list without data', () => {
    expect(trustedSlices(null)).toEqual([]);
  });
});

describe('labels and tones', () => {
  it('maps idea statuses', () => {
    expect(statusLabel('pending')).toBe('Pendiente');
    expect(statusLabel('testing')).toBe('Probando');
    expect(statusLabel('passed')).toBe('Pasó');
    expect(statusLabel('rejected')).toBe('Falló');
    expect(statusLabel('other')).toBe('Pendiente');
    expect(statusTone('passed')).toBe('success');
    expect(statusTone('rejected')).toBe('danger');
    expect(statusTone('testing')).toBe('info');
    expect(statusTone('pending')).toBe('muted');
  });

  it('maps run statuses', () => {
    expect(runStatusLabel('ok')).toBe('Listo');
    expect(runStatusLabel('error')).toBe('Error');
    expect(runStatusLabel('no_data')).toBe('Sin datos');
    expect(runStatusLabel(null)).toBe('Sin datos');
    expect(runStatusTone('ok')).toBe('success');
    expect(runStatusTone('error')).toBe('danger');
    expect(runStatusTone('no_data')).toBe('warn');
    expect(runStatusTone(null)).toBe('muted');
  });

  it('labels slice groups in both languages', () => {
    expect(sliceGroupLabel('hour', '10')).toBe('10:00');
    expect(sliceGroupLabel('hour', 'unknown')).toBe('Sin datos');
    expect(sliceGroupLabel('trend', 'down')).toBe('Bajista');
    expect(sliceGroupLabel('trend', 'chop')).toBe('Lateral');
    expect(sliceGroupLabel('smt', 'confirmed')).toBe('confirmado');
    expect(sliceGroupLabel('smt', 'none')).toBe('sin SMT');
    expect(sliceGroupLabel('smt', 'disabled')).toBe('apagado');
    expect(sliceGroupLabel('smt', 'confirmed', 'en')).toBe('confirmed');
    expect(sliceGroupLabel('direction', 'long')).toBe('Larga');
    expect(sliceGroupLabel('direction', 'short', 'en')).toBe('Short');
    expect(sliceGroupLabel('exit_reason', 'take_profit')).toBe('Take profit');
    expect(sliceGroupLabel('atr', 'mid')).toBe('8-16 pts');
    expect(sliceGroupLabel('atr', 'unknown')).toBe('Sin datos');
    expect(sliceGroupLabel('rsi', 'high')).toBe('50-70');
    expect(sliceGroupLabel('rsi', 'unknown', 'en')).toBe('No data');
    expect(sliceGroupLabel('weekday', 'sun', 'en')).toBe('Sun');
  });
});
