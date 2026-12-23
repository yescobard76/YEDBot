import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { makeSystemStatus } from '../test/fixtures';
import SystemHealthCard from './SystemHealthCard';

const mocks = vi.hoisted(() => ({
  api: {
    systemStatus: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));

describe('SystemHealthCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.systemStatus.mockReset();
    mocks.api.systemStatus.mockResolvedValue(makeSystemStatus());
  });

  it('shows the real system values and an ok pill', async () => {
    render(<SystemHealthCard />);

    expect(await screen.findByText('Todo bien')).toBeInTheDocument();
    expect(screen.getByText('1.0.0 · abc1234')).toBeInTheDocument();
    expect(screen.getByText('Python 3.14.6')).toBeInTheDocument();
    expect(screen.getByText('1 h 2 min')).toBeInTheDocument();
    expect(screen.getByText('Detenido')).toBeInTheDocument();
    expect(screen.getByText('CSV histórico')).toBeInTheDocument();
    expect(screen.getByText('2025-12-22 19:33 ET')).toBeInTheDocument();
    expect(screen.getByText('data/yedbot.db · 0.42 MB')).toBeInTheDocument();
    expect(screen.getByText('data · 12.5 MB')).toBeInTheDocument();
    expect(screen.getByText('240.0 GB libres (25.8 %)')).toBeInTheDocument();
    expect(screen.getByText('Al día')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Actualizar' })).toBeEnabled();
    expect(screen.getAllByText('Correcto')).toHaveLength(9);
    expect(screen.queryByText('Atención')).not.toBeInTheDocument();
  });

  it('shows warning dots and simple Spanish hints', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        status: 'warning',
        engine: {
          status: 'paused',
          running: false,
          feed_kind: 'simulated',
          feed_label: 'Replay simulado',
          last_bar_ts: 1_766_450_000,
          last_bar_et: '2025-12-22 19:33 ET',
          stale: true,
        },
        storage: {
          db_path: 'data/yedbot.db',
          db_exists: true,
          db_size_mb: 0.42,
          data_path: 'data',
          data_size_mb: 12.5,
          disk_free_mb: 10,
          disk_total_mb: 1000,
          disk_free_pct: 1,
          min_free_mb: 500,
        },
        update: {
          checked: true,
          available: true,
          current_commit: 'abc1234',
          latest_commit: 'def5678',
          behind: 2,
          change_count: 2,
          checked_at: 1_766_449_900,
          error: null,
        },
        checks: {
          engine: 'warning',
          feed: 'warning',
          last_bar: 'warning',
          database: 'ok',
          disk: 'warning',
          update: 'warning',
        },
      }),
    );

    render(<SystemHealthCard />);

    expect(await screen.findByText('Revisar')).toBeInTheDocument();
    expect(screen.getByText('Pausado')).toBeInTheDocument();
    expect(screen.getByText('El motor está en pausa.')).toBeInTheDocument();
    expect(screen.getByText('Replay simulado')).toBeInTheDocument();
    expect(screen.getByText('Datos de demo: no son mercado real.')).toBeInTheDocument();
    expect(screen.getByText('El motor está activo pero no llegan velas recientes.')).toBeInTheDocument();
    expect(screen.getByText('10.0 MB libres (1.0 %)')).toBeInTheDocument();
    expect(screen.getByText('Mínimo recomendado: 500.0 MB.')).toBeInTheDocument();
    expect(screen.getByText('Hay 2 cambios nuevos')).toBeInTheDocument();
    expect(screen.getByText(/Puedes aplicarla desde la franja de arriba/)).toBeInTheDocument();
    expect(screen.getAllByText('Atención')).toHaveLength(5);
  });

  it('refreshes the values when Actualizar is clicked', async () => {
    mocks.api.systemStatus
      .mockResolvedValueOnce(makeSystemStatus())
      .mockResolvedValueOnce(
        makeSystemStatus({
          app: { version: '1.1.0', commit: 'def5678', python_version: '3.14.6', uptime_sec: 60 },
        }),
      );

    render(<SystemHealthCard />);
    await screen.findByText('1.0.0 · abc1234');

    fireEvent.click(screen.getByRole('button', { name: 'Actualizar' }));

    expect(await screen.findByText('1.1.0 · def5678')).toBeInTheDocument();
    expect(mocks.api.systemStatus).toHaveBeenCalledTimes(2);
  });

  it('shows an error and retries', async () => {
    mocks.api.systemStatus.mockRejectedValueOnce(new Error('Sin conexión con el servidor'));
    render(<SystemHealthCard />);

    expect(await screen.findByText('Sin conexión con el servidor')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(await screen.findByText('Todo bien')).toBeInTheDocument();
    expect(screen.getByText('1.0.0 · abc1234')).toBeInTheDocument();
  });

  it('handles unchecked updates, missing database and unavailable disk', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        status: 'warning',
        engine: {
          status: 'stopped',
          running: false,
          feed_kind: 'none',
          feed_label: 'Sin conexión',
          last_bar_ts: null,
          last_bar_et: null,
          stale: false,
        },
        storage: {
          db_path: 'missing.db',
          db_exists: false,
          db_size_mb: 0,
          data_path: 'data',
          data_size_mb: 0,
          disk_free_mb: null,
          disk_total_mb: null,
          disk_free_pct: null,
          min_free_mb: 500,
        },
        update: {
          checked: false,
          available: null,
          current_commit: null,
          latest_commit: null,
          behind: 0,
          change_count: 0,
          checked_at: null,
          error: null,
        },
        checks: {
          engine: 'ok',
          feed: 'warning',
          last_bar: 'ok',
          database: 'warning',
          disk: 'warning',
          update: 'ok',
        },
      }),
    );

    render(<SystemHealthCard />);

    expect(await screen.findByText('Sin conexión')).toBeInTheDocument();
    expect(screen.getByText('Sin proveedor de datos conectado.')).toBeInTheDocument();
    expect(screen.getByText('Sin velas todavía')).toBeInTheDocument();
    expect(screen.getByText('No se encontró la base de datos')).toBeInTheDocument();
    expect(screen.getByText('No disponible')).toBeInTheDocument();
    expect(screen.getByText('Sin revisar')).toBeInTheDocument();
    expect(screen.getByText('Se revisa sola cada 10 minutos.')).toBeInTheDocument();
  });

  it('shows an update check error', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        status: 'warning',
        update: {
          checked: true,
          available: false,
          current_commit: 'abc1234',
          latest_commit: null,
          behind: 0,
          change_count: 0,
          checked_at: 1_766_449_900,
          error: 'No se pudo consultar GitHub: error de red',
        },
        checks: {
          engine: 'ok',
          feed: 'ok',
          last_bar: 'ok',
          database: 'ok',
          disk: 'ok',
          update: 'warning',
        },
      }),
    );

    render(<SystemHealthCard />);

    expect(await screen.findByText('No se pudo revisar')).toBeInTheDocument();
    expect(
      screen.getByText(/No se pudo consultar GitHub. Se reintenta en la próxima revisión/),
    ).toBeInTheDocument();
  });

  it('translates the card to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <SystemHealthCard />
      </I18nProvider>,
    );

    expect(await screen.findByText('System health')).toBeInTheDocument();
    expect(screen.getByText('All good')).toBeInTheDocument();
    expect(screen.getByText('Version')).toBeInTheDocument();
    expect(screen.getByText('Uptime')).toBeInTheDocument();
    expect(screen.getByText('Engine')).toBeInTheDocument();
    expect(screen.getByText('Stopped')).toBeInTheDocument();
    expect(screen.getByText('Historical CSV')).toBeInTheDocument();
    expect(screen.getByText('Free disk')).toBeInTheDocument();
    expect(screen.getByText('Up to date')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Update' })).toBeInTheDocument();
  });

  it('translates the server error in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.api.systemStatus.mockRejectedValueOnce(new Error('Error en el feed de datos: boom'));
    render(
      <I18nProvider>
        <SystemHealthCard />
      </I18nProvider>,
    );

    expect(await screen.findByText('Data feed error: boom')).toBeInTheDocument();
  });

  it('formats short uptimes and one-change updates', async () => {
    mocks.api.systemStatus.mockResolvedValue(
      makeSystemStatus({
        app: { version: '1.0.0', commit: null, python_version: '3.14.6', uptime_sec: 45 },
        update: {
          checked: true,
          available: true,
          current_commit: 'abc1234',
          latest_commit: 'def5678',
          behind: 1,
          change_count: 1,
          checked_at: 1_766_449_900,
          error: null,
        },
        checks: {
          engine: 'ok',
          feed: 'ok',
          last_bar: 'ok',
          database: 'ok',
          disk: 'ok',
          update: 'warning',
        },
      }),
    );

    render(<SystemHealthCard />);

    expect(await screen.findByText('1.0.0')).toBeInTheDocument();
    expect(screen.getByText('45 s')).toBeInTheDocument();
    expect(screen.getByText('Hay 1 cambio nuevo')).toBeInTheDocument();
  });
});
