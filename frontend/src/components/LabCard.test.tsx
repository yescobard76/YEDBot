import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import type {
  LabIdeasResponse,
  LabIdea,
  LabRunResponse,
  LabSlicesResponse,
  Snapshot,
} from '../types';
import LabCard from './LabCard';

const mocks = vi.hoisted(() => ({
  api: {
    labIdeas: vi.fn(),
    labSlices: vi.fn(),
    labRun: vi.fn(),
    labTestIdea: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));

const NOW = Math.floor(Date.now() / 1000);

const llm = {
  configured: true,
  source: 'default',
  base_url: 'https://text.pollinations.ai/openai',
  model: 'openai-fast',
  api_key_set: false,
  cost: '$0',
  note: '',
};

const pendingIdea: LabIdea = {
  id: 1,
  created_ts: NOW - 3600,
  date: '2026-12-25',
  name: 'Retrace 0.33',
  hypothesis: 'If we lower retracement to 0.33 then more trades fill.',
  change_proposed: 'Set strategy.or_retracement_pct to 0.33',
  change_json: { strategy: { or_retracement_pct: 0.33 } },
  motivating_stat: 'dimension=trend group=up n=25 mean_r=0.20',
  stat_ref: { dimension: 'trend', group: 'up' },
  status: 'pending',
  result: '',
  result_json: {},
  prereg_path: '',
  hypothesis_id: '',
  attempts: 0,
  updated_ts: NOW - 3600,
  source: 'agent',
};

const passedIdea: LabIdea = {
  ...pendingIdea,
  id: 2,
  name: 'TP 2.5',
  status: 'passed',
  result: 'PASS: older run.',
  hypothesis_id: 'H-LAB-2-2026-12-25',
  attempts: 1,
};

const rejectedIdea: LabIdea = {
  ...pendingIdea,
  id: 3,
  name: 'Old idea',
  status: 'rejected',
  result: 'FAIL: failed gates PF. Learned; do not repeat.',
  hypothesis_id: 'H-LAB-3-2026-12-25',
  attempts: 1,
};

const lastRun = {
  at: NOW - 60,
  date: '2026-12-25',
  status: 'ok',
  message: 'Saved 1 new idea.',
  ideas_added: 1,
  model: 'openai-fast',
  source: 'default',
};

function makeIdeas(overrides: Partial<LabIdeasResponse> = {}): LabIdeasResponse {
  return {
    items: [pendingIdea, passedIdea, rejectedIdea],
    learned: [rejectedIdea],
    last_run: lastRun,
    last_attempt: lastRun,
    llm,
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
      ],
    },
  };
}

function makeSnap(quality = 'historical'): Snapshot {
  return { data: { quality } } as unknown as Snapshot;
}

function renderCard(quality = 'historical') {
  return render(
    <I18nProvider>
      <LabCard snap={makeSnap(quality)} />
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
  mocks.api.labIdeas.mockReset();
  mocks.api.labSlices.mockReset();
  mocks.api.labRun.mockReset();
  mocks.api.labTestIdea.mockReset();
  mocks.api.labIdeas.mockResolvedValue(makeIdeas());
  mocks.api.labSlices.mockResolvedValue(makeSlices());
});

describe('LabCard', () => {
  it('shows the last run, trusted slices, open ideas and learned ideas', async () => {
    renderCard();

    expect(await screen.findByText('Retrace 0.33')).toBeInTheDocument();
    expect(screen.getByText('Laboratorio')).toBeInTheDocument();
    expect(screen.getByText('Listo')).toBeInTheDocument();
    expect(screen.getByText('Modelo openai-fast')).toBeInTheDocument();
    expect(screen.getByText('Costo $0')).toBeInTheDocument();
    expect(screen.getByText('Ruta gratis lista')).toBeInTheDocument();
    expect(screen.getByText('Saved 1 new idea.')).toBeInTheDocument();
    expect(screen.getByText('Tendencia:')).toBeInTheDocument();
    expect(screen.getByText(/Alcista/)).toBeInTheDocument();
    expect(screen.getByText(/mar/)).toBeInTheDocument();
    expect(screen.queryByText(/lun/)).not.toBeInTheDocument();
    expect(screen.getByText('TP 2.5')).toBeInTheDocument();
    expect(screen.getByText('Aprendidas')).toBeInTheDocument();
    expect(screen.getByText('Old idea')).toBeInTheDocument();
    expect(screen.getByText('FAIL: failed gates PF. Learned; do not repeat.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Probar' })).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Probar' })).toHaveLength(1);
  });

  it('runs the agent and reloads the ideas', async () => {
    const newIdea: LabIdea = { ...pendingIdea, id: 4, name: 'New idea' };
    const runResponse: LabRunResponse = {
      ok: true,
      message: 'Saved 1 new idea.',
      ideas_added: 1,
      ideas: [newIdea],
      dropped: 0,
      model: 'openai-fast',
      last_run: lastRun,
      last_attempt: lastRun,
      llm,
    };
    mocks.api.labIdeas
      .mockResolvedValueOnce(makeIdeas())
      .mockResolvedValueOnce(makeIdeas({ items: [newIdea, pendingIdea, passedIdea, rejectedIdea] }));
    mocks.api.labRun.mockResolvedValue(runResponse);
    renderCard();

    await screen.findByText('Retrace 0.33');
    fireEvent.click(screen.getByRole('button', { name: 'Probar ahora' }));

    await waitFor(() => expect(mocks.api.labRun).toHaveBeenCalledTimes(1));
    expect(await screen.findByText('New idea')).toBeInTheDocument();
  });

  it('shows the model message when the run returns ok false', async () => {
    mocks.api.labRun.mockResolvedValue({
      ok: false,
      message: 'Free model is busy or rate limited.',
      ideas_added: 0,
      ideas: [],
      dropped: 0,
      model: 'openai-fast',
      last_run: null,
      last_attempt: { ...lastRun, status: 'error', message: 'Free model is busy or rate limited.' },
      llm,
    });
    renderCard();

    await screen.findByText('Retrace 0.33');
    fireEvent.click(screen.getByRole('button', { name: 'Probar ahora' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Free model is busy or rate limited.',
    );
  });

  it('tests a pending idea and reloads its status', async () => {
    const tested: LabIdea = {
      ...pendingIdea,
      status: 'passed',
      result: 'PASS: all gates passed.',
      hypothesis_id: 'H-LAB-1-2026-12-25',
      attempts: 1,
    };
    mocks.api.labIdeas
      .mockResolvedValueOnce(makeIdeas())
      .mockResolvedValueOnce(makeIdeas({ items: [tested, passedIdea, rejectedIdea] }));
    mocks.api.labTestIdea.mockResolvedValue({
      ok: true,
      idea: tested,
      message: 'PASS: all gates passed.',
      already_tested: false,
    });
    renderCard();

    await screen.findByText('Retrace 0.33');
    fireEvent.click(screen.getByRole('button', { name: 'Probar' }));

    await waitFor(() => expect(mocks.api.labTestIdea).toHaveBeenCalledWith(1));
    expect(await screen.findByText('PASS: all gates passed.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Probar' })).not.toBeInTheDocument();
  });

  it('runs automatically when there was never a run', async () => {
    mocks.api.labIdeas
      .mockResolvedValueOnce(makeIdeas({ last_run: null, last_attempt: null }))
      .mockResolvedValueOnce(makeIdeas());
    mocks.api.labRun.mockResolvedValue({
      ok: true,
      message: 'Saved 1 new idea.',
      ideas_added: 1,
      ideas: [pendingIdea],
      dropped: 0,
      model: 'openai-fast',
      last_run: lastRun,
      last_attempt: lastRun,
      llm,
    });
    renderCard();

    await waitFor(() => expect(mocks.api.labRun).toHaveBeenCalledTimes(1));
    expect(await screen.findByText('Retrace 0.33')).toBeInTheDocument();
  });

  it('does not run automatically on simulated data', async () => {
    mocks.api.labIdeas.mockResolvedValue(makeIdeas({ last_run: null, last_attempt: null }));
    renderCard('simulated');

    expect(await screen.findByText('Tajadas con datos')).toBeInTheDocument();
    expect(screen.getByText('El agente no corre con datos simulados.')).toBeInTheDocument();
    expect(mocks.api.labRun).not.toHaveBeenCalled();
  });

  it('shows Error when the last attempt failed and there is no last run', async () => {
    const failed = {
      ...lastRun,
      status: 'error',
      message: "Model output must be a JSON object with the key 'ideas' or a list of ideas.",
      ideas_added: 0,
    };
    mocks.api.labIdeas.mockResolvedValue(makeIdeas({ last_run: null, last_attempt: failed }));
    renderCard();

    expect(await screen.findByText('Error')).toBeInTheDocument();
    expect(screen.queryByText('Sin datos')).not.toBeInTheDocument();
    expect(screen.getByText('Todavía no hay corridas')).toBeInTheDocument();
  });

  it('shows a load error', async () => {
    mocks.api.labIdeas.mockRejectedValueOnce(new Error('No se pudo cargar'));
    renderCard();

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo cargar');
  });

  it('translates the card to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderCard();

    expect(await screen.findByText('Lab')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Run now' })).toBeInTheDocument();
    expect(screen.getByText('Last run')).toBeInTheDocument();
    expect(screen.getByText('Slices with data')).toBeInTheDocument();
    expect(screen.getByText('Trend:')).toBeInTheDocument();
    expect(screen.getByText(/Up/)).toBeInTheDocument();
    expect(screen.getByText('Learned')).toBeInTheDocument();
  });
});
