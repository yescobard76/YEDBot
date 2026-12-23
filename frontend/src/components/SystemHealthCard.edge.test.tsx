import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSystemStatus } from '../test/fixtures';
import SystemHealthCard from './SystemHealthCard';

const mocks = vi.hoisted(() => ({
  api: { systemStatus: vi.fn() },
}));

vi.mock('../api', () => ({ api: mocks.api }));

describe('SystemHealthCard edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.systemStatus.mockReset();
    mocks.api.systemStatus.mockResolvedValue(makeSystemStatus());
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('shows no hint for a running engine and a live feed', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        engine: {
          status: 'running',
          running: true,
          feed_kind: 'live',
          feed_label: 'Datos en vivo',
          last_bar_ts: 1,
          last_bar_et: '2025-12-22 19:33 ET',
          stale: false,
        },
      }),
    );
    render(<SystemHealthCard />);

    expect(await screen.findByText('Activo')).toBeInTheDocument();
    expect(screen.getByText('Datos en vivo')).toBeInTheDocument();
    expect(screen.queryByText('El motor se inicia a mano desde Inicio.')).not.toBeInTheDocument();
    expect(screen.queryByText('Datos de demo: no son mercado real.')).not.toBeInTheDocument();
  });

  it('shows free disk without percentage and small sizes with two decimals', async () => {
    const base = makeSystemStatus();
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        storage: {
          ...base.storage,
          data_size_mb: 9.5,
          disk_free_mb: 2048,
          disk_free_pct: null,
        },
      }),
    );
    render(<SystemHealthCard />);

    expect(await screen.findByText('2.0 GB libres')).toBeInTheDocument();
    expect(screen.getByText('data · 9.50 MB')).toBeInTheDocument();
  });

  it('keeps the last status and shows the error banner when a refresh fails', async () => {
    mocks.api.systemStatus
      .mockResolvedValueOnce(makeSystemStatus())
      .mockRejectedValueOnce(new Error('Sin conexión con el servidor'));
    render(<SystemHealthCard />);
    expect(await screen.findByText('1.0.0 · abc1234')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Actualizar' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Sin conexión con el servidor');
    expect(screen.getByText('1.0.0 · abc1234')).toBeInTheDocument();
  });

  it('formats long uptimes and relative update times', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date('2026-12-23T12:00:00Z'));
    const now = Math.floor(Date.now() / 1000);
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        app: { version: '1.0.0', commit: 'abc1234', python_version: '3.14.6', uptime_sec: 90_061 },
        update: {
          checked: true,
          available: true,
          current_commit: 'a',
          latest_commit: 'b',
          behind: 3,
          change_count: 0,
          checked_at: now - 120,
          error: null,
        },
      }),
    );
    render(<SystemHealthCard />);

    expect(await screen.findByText('1 d 1 h')).toBeInTheDocument();
    expect(screen.getByText('Hay 3 cambios nuevos')).toBeInTheDocument();
    expect(screen.getByText(/Revisado hace 2 min\./)).toBeInTheDocument();
  });

  it('formats hours and minutes with seconds', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        app: { version: '1.0.0', commit: 'abc1234', python_version: '3.14.6', uptime_sec: 7_230 },
      }),
    );
    render(<SystemHealthCard />);

    expect(await screen.findByText('2 h')).toBeInTheDocument();
  });

  it('formats minutes with seconds', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        app: { version: '1.0.0', commit: 'abc1234', python_version: '3.14.6', uptime_sec: 330 },
      }),
    );
    render(<SystemHealthCard />);

    expect(await screen.findByText('5 min 30 s')).toBeInTheDocument();
  });
});
