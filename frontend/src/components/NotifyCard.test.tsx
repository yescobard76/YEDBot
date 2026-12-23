import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { NotifyStatus } from '../api';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import NotifyCard from './NotifyCard';

const ALL_EVENTS: NotifyStatus['events'] = ['entry', 'exit', 'stop', 'emergency', 'daily_loss', 'error'];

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
    events: ALL_EVENTS,
    telegram: { configured: false, chat_id: '', token_masked: '', token_set: false },
    ntfy: { configured: false, url: '', token_masked: '', token_set: false },
    ...overrides,
  };
}

function telegramStatus(overrides: Partial<NotifyStatus> = {}): NotifyStatus {
  return makeStatus({
    enabled: true,
    provider: 'telegram',
    configured: true,
    source: 'config',
    telegram: {
      configured: true,
      chat_id: '999',
      token_masked: '••••ABCD',
      token_set: true,
    },
    ...overrides,
  });
}

function ntfyStatus(overrides: Partial<NotifyStatus> = {}): NotifyStatus {
  return makeStatus({
    enabled: true,
    provider: 'ntfy',
    configured: true,
    source: 'config',
    ntfy: {
      configured: true,
      url: 'https://ntfy.sh/mi-tema',
      token_masked: '••••1234',
      token_set: true,
    },
    ...overrides,
  });
}

describe('NotifyCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    Object.values(mocks.api).forEach((fn) => fn.mockReset());
    mocks.api.notifyStatus.mockResolvedValue(makeStatus());
  });

  it('shows the off state and disables the test button', async () => {
    render(<NotifyCard />);

    expect(await screen.findByText('Las notificaciones están apagadas.')).toBeInTheDocument();
    expect(screen.getByText('Apagadas')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Guardar notificaciones/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Probar/ })).toBeDisabled();
    expect(screen.getByText(/No se enviarán avisos externos/)).toBeInTheDocument();
  });

  it('translates server errors and feedback in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.api.notifyStatus.mockRejectedValueOnce(
      new Error('No se pudo conectar con el servidor. Revisa la URL y tu conexión.'),
    );
    const { unmount } = render(
      <I18nProvider>
        <NotifyCard />
      </I18nProvider>,
    );
    expect(
      await screen.findByText('Could not connect to the server. Check the URL and your connection.'),
    ).toBeInTheDocument();
    unmount();

    mocks.api.notifyStatus.mockResolvedValue(makeStatus());
    mocks.api.saveNotifyConfig.mockRejectedValueOnce(
      new Error('Falta el token del bot de Telegram.'),
    );
    render(
      <I18nProvider>
        <NotifyCard />
      </I18nProvider>,
    );
    await screen.findByText('Notifications are off.');
    fireEvent.change(screen.getByLabelText('Provider'), { target: { value: 'telegram' } });
    fireEvent.click(screen.getByRole('button', { name: /Save notifications/ }));
    expect(await screen.findByText('Missing Telegram bot token.')).toBeInTheDocument();
  });

  it('saves a Telegram config and shows the active status', async () => {
    mocks.api.saveNotifyConfig.mockResolvedValue({
      ok: true,
      message: 'Notificaciones guardadas.',
      status: telegramStatus(),
    });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'telegram' } });
    fireEvent.change(screen.getByLabelText('Token del bot'), { target: { value: '123:ABC' } });
    fireEvent.change(screen.getByLabelText('ID del chat'), { target: { value: '999' } });
    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));

    await waitFor(() =>
      expect(mocks.api.saveNotifyConfig).toHaveBeenCalledWith({
        provider: 'telegram',
        telegram_bot_token: '123:ABC',
        telegram_chat_id: '999',
        ntfy_url: '',
        ntfy_token: '',
        events: ALL_EVENTS,
      }),
    );
    expect(await screen.findByText('Notificaciones guardadas.')).toBeInTheDocument();
    expect(screen.getByText('Activas por Telegram · guardadas en la app.')).toBeInTheDocument();
    expect(screen.getByText('Activas')).toBeInTheDocument();
    expect(screen.getByLabelText('Token del bot')).toHaveValue('');
    expect(screen.getByLabelText('Token del bot')).toHaveAttribute('placeholder', '••••ABCD');
    expect(screen.getByLabelText('ID del chat')).toHaveValue('999');
  });

  it('saves and tests ntfy, showing the success message', async () => {
    mocks.api.saveNotifyConfig.mockResolvedValue({
      ok: true,
      message: 'Notificaciones guardadas.',
      status: ntfyStatus(),
    });
    mocks.api.testNotify.mockResolvedValue({
      ok: true,
      message: 'Mensaje de prueba enviado. Revisa tu Telegram o ntfy.',
      error: null,
    });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'ntfy' } });
    fireEvent.change(screen.getByLabelText('URL del tema'), {
      target: { value: 'https://ntfy.sh/mi-tema' },
    });
    fireEvent.change(screen.getByLabelText('Token (opcional)'), {
      target: { value: 'tk_1234' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Probar/ }));

    await waitFor(() =>
      expect(mocks.api.saveNotifyConfig).toHaveBeenCalledWith({
        provider: 'ntfy',
        telegram_bot_token: '',
        telegram_chat_id: '',
        ntfy_url: 'https://ntfy.sh/mi-tema',
        ntfy_token: 'tk_1234',
        events: ALL_EVENTS,
      }),
    );
    await waitFor(() => expect(mocks.api.testNotify).toHaveBeenCalledTimes(1));
    expect(
      await screen.findByText('Mensaje de prueba enviado. Revisa tu Telegram o ntfy.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Activas por ntfy · guardadas en la app.')).toBeInTheDocument();
  });

  it('shows the error returned by the test endpoint', async () => {
    mocks.api.saveNotifyConfig.mockResolvedValue({
      ok: true,
      message: 'Notificaciones guardadas.',
      status: telegramStatus(),
    });
    mocks.api.testNotify.mockResolvedValue({
      ok: false,
      message: 'No se pudo enviar el mensaje de prueba.',
      error: 'No se pudo conectar con el servidor. Revisa la URL y tu conexión.',
    });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'telegram' } });
    fireEvent.change(screen.getByLabelText('Token del bot'), { target: { value: '123:ABC' } });
    fireEvent.change(screen.getByLabelText('ID del chat'), { target: { value: '999' } });
    fireEvent.click(screen.getByRole('button', { name: /Probar/ }));

    expect(
      await screen.findByText('No se pudo conectar con el servidor. Revisa la URL y tu conexión.'),
    ).toBeInTheDocument();
  });

  it('shows the saved token masked and the env source', async () => {
    mocks.api.notifyStatus.mockResolvedValue(
      ntfyStatus({
        source: 'env',
        ntfy: {
          configured: true,
          url: 'https://ntfy.sh/tema-env',
          token_masked: '••••9999',
          token_set: true,
        },
      }),
    );
    render(<NotifyCard />);

    expect(
      await screen.findByText('Activas por ntfy · desde variables de entorno.'),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Proveedor')).toHaveValue('ntfy');
    expect(screen.getByLabelText('URL del tema')).toHaveValue('https://ntfy.sh/tema-env');
    expect(screen.getByLabelText('Token (opcional)')).toHaveAttribute('placeholder', '••••9999');
  });

  it('shows incomplete status when the provider needs more data', async () => {
    mocks.api.notifyStatus.mockResolvedValue(
      makeStatus({
        provider: 'telegram',
        telegram: { configured: false, chat_id: '999', token_masked: '', token_set: false },
      }),
    );
    render(<NotifyCard />);

    expect(await screen.findByText('Faltan datos para activar Telegram.')).toBeInTheDocument();
    expect(screen.getByText('Faltan datos')).toBeInTheDocument();
    expect(screen.getByLabelText('Proveedor')).toHaveValue('telegram');
  });

  it('shows the validation error when saving fails', async () => {
    mocks.api.saveNotifyConfig.mockRejectedValue(new Error('Falta el chat ID de Telegram.'));
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'telegram' } });
    fireEvent.change(screen.getByLabelText('Token del bot'), { target: { value: '123:ABC' } });
    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));

    expect(await screen.findByText('Falta el chat ID de Telegram.')).toBeInTheDocument();
  });

  it('shows a load error and retries', async () => {
    mocks.api.notifyStatus.mockRejectedValueOnce(new Error('Sin conexión con el motor'));
    render(<NotifyCard />);

    expect(await screen.findByText('Sin conexión con el motor')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(await screen.findByText('Las notificaciones están apagadas.')).toBeInTheDocument();
  });

  it('shows a toggle for every event kind, all on by default', async () => {
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    expect(screen.getByText('Avisos que quieres recibir')).toBeInTheDocument();
    expect(
      screen.getByText('6 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.'),
    ).toBeInTheDocument();
    for (const label of [
      'Entrada ejecutada',
      'Operación cerrada',
      'Motor detenido',
      'Parada de emergencia',
      'Límite de pérdida diaria',
      'Errores del motor',
    ]) {
      expect(screen.getByRole('checkbox', { name: label })).toBeChecked();
    }
  });

  it('saves only the selected events', async () => {
    const selected: NotifyStatus['events'] = ['entry', 'stop', 'emergency', 'error'];
    mocks.api.saveNotifyConfig.mockResolvedValue({
      ok: true,
      message: 'Notificaciones guardadas.',
      status: telegramStatus({ events: selected }),
    });
    render(<NotifyCard />);
    await screen.findByText('Las notificaciones están apagadas.');

    fireEvent.click(screen.getByRole('checkbox', { name: 'Operación cerrada' }));
    fireEvent.click(screen.getByRole('checkbox', { name: 'Límite de pérdida diaria' }));
    expect(
      screen.getByText('4 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.'),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Proveedor'), { target: { value: 'telegram' } });
    fireEvent.change(screen.getByLabelText('Token del bot'), { target: { value: '123:ABC' } });
    fireEvent.change(screen.getByLabelText('ID del chat'), { target: { value: '999' } });
    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));

    await waitFor(() =>
      expect(mocks.api.saveNotifyConfig).toHaveBeenCalledWith({
        provider: 'telegram',
        telegram_bot_token: '123:ABC',
        telegram_chat_id: '999',
        ntfy_url: '',
        ntfy_token: '',
        events: selected,
      }),
    );
    expect(screen.getByRole('checkbox', { name: 'Operación cerrada' })).not.toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Límite de pérdida diaria' })).not.toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Entrada ejecutada' })).toBeChecked();
  });

  it('loads the saved event selection from status', async () => {
    mocks.api.notifyStatus.mockResolvedValue(telegramStatus({ events: ['entry', 'error'] }));
    render(<NotifyCard />);
    await screen.findByText('Activas por Telegram · guardadas en la app.');

    expect(screen.getByRole('checkbox', { name: 'Entrada ejecutada' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Errores del motor' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Operación cerrada' })).not.toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Motor detenido' })).not.toBeChecked();
    expect(
      screen.getByText('2 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.'),
    ).toBeInTheDocument();
  });

  it('translates the event toggles to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <NotifyCard />
      </I18nProvider>,
    );
    await screen.findByText('Notifications are off.');

    expect(screen.getByText('Alerts you want to receive')).toBeInTheDocument();
    expect(screen.getByRole('checkbox', { name: 'Entry filled' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Closed trade' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Engine stopped' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Emergency stop' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Daily loss limit' })).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Engine errors' })).toBeChecked();
  });

  it('updates visible errors and feedback when the language changes', async () => {
    window.localStorage.clear();
    mocks.api.notifyStatus.mockRejectedValueOnce(new Error(''));
    const { unmount } = render(
      <I18nProvider>
        <LanguageSwitch />
        <NotifyCard />
      </I18nProvider>,
    );
    expect(await screen.findByText('No se pudo cargar el estado de las notificaciones')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Could not load the notification status')).toBeInTheDocument();
    unmount();
    window.localStorage.clear();

    mocks.api.notifyStatus.mockResolvedValue(makeStatus());
    mocks.api.saveNotifyConfig.mockResolvedValue({ ok: true, message: '', status: makeStatus() });
    render(
      <I18nProvider>
        <LanguageSwitch />
        <NotifyCard />
      </I18nProvider>,
    );
    await screen.findByText('Las notificaciones están apagadas.');
    fireEvent.click(screen.getByRole('button', { name: /Guardar notificaciones/ }));
    expect(await screen.findByText('Notificaciones guardadas.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Notifications saved.')).toBeInTheDocument();
  });
});
