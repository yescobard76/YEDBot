import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { NotifyStatus } from '../api';
import NotifyCard from './NotifyCard';

const mocks = vi.hoisted(() => ({
  api: {
    notifyStatus: vi.fn(),
    saveNotifyConfig: vi.fn(),
    testNotify: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));

function makeStatus(overrides: Partial<NotifyStatus> = {}): NotifyStatus {
  return {
    enabled: false,
    provider: 'off',
    configured: false,
    source: 'none',
    events: ['entry', 'exit', 'stop', 'emergency', 'daily_loss', 'error'],
    telegram: { configured: false, chat_id: '', token_masked: '', token_set: false },
    ntfy: { configured: false, url: '', token_masked: '', token_set: false },
    ...overrides,
  };
}

function telegramStatus(): NotifyStatus {
  return makeStatus({
    enabled: true,
    provider: 'telegram',
    configured: true,
    source: 'config',
    telegram: { configured: true, chat_id: '999', token_masked: '••••ABCD', token_set: true },
  });
}

describe('NotifyCard edge cases', () => {
  beforeEach(() => {
    Object.values(mocks.api).forEach((fn) => fn.mockReset());
    mocks.api.notifyStatus.mockResolvedValue(makeStatus());
  });

  it('shows the fallback error when loading fails without a message', async () => {
    mocks.api.notifyStatus.mockRejectedValueOnce({});
    render(<NotifyCard />);

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No se pudo cargar el estado de las notificaciones',
    );
  });

  it('uses fallback messages when saving succeeds or fails without a message', async () => {
    mocks.api.saveNotifyConfig.mockResolvedValueOnce({
      ok: true,
      message: '',
      status: makeStatus(),
    });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));
    expect(await screen.findByText('Notificaciones guardadas.')).toBeInTheDocument();

    mocks.api.saveNotifyConfig.mockRejectedValueOnce({});
    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));
    expect(await screen.findByText('No se pudieron guardar las notificaciones.')).toBeInTheDocument();
  });

  it('uses fallback messages for test results and test errors without text', async () => {
    mocks.api.saveNotifyConfig.mockResolvedValue({
      ok: true,
      message: '',
      status: telegramStatus(),
    });
    mocks.api.testNotify.mockResolvedValueOnce({ ok: true, message: '', error: null });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'telegram' } });
    fireEvent.click(screen.getByRole('button', { name: /Probar/ }));
    expect(await screen.findByText('Mensaje de prueba enviado.')).toBeInTheDocument();

    mocks.api.testNotify.mockResolvedValueOnce({ ok: false, message: '', error: '' });
    fireEvent.click(screen.getByRole('button', { name: /Probar/ }));
    expect(await screen.findByText('No se pudo enviar el mensaje de prueba.')).toBeInTheDocument();

    mocks.api.testNotify.mockRejectedValueOnce({});
    fireEvent.click(screen.getByRole('button', { name: /Probar/ }));
    await waitFor(() =>
      expect(screen.getByText('No se pudo enviar el mensaje de prueba.')).toBeInTheDocument(),
    );
  });

  it('shows incomplete status for ntfy without a URL', async () => {
    mocks.api.notifyStatus.mockResolvedValue(
      makeStatus({
        provider: 'ntfy',
        ntfy: { configured: false, url: '', token_masked: '', token_set: false },
      }),
    );
    render(<NotifyCard />);

    expect(await screen.findByText('Faltan datos para activar ntfy.')).toBeInTheDocument();
    expect(screen.getByText('Faltan datos')).toBeInTheDocument();
  });
});
