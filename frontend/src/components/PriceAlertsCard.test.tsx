import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../types';
import { makeSnapshot } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { AlertToasts, AlertsProvider } from '../alerts';
import { PRICE_ALERTS_STORAGE_KEY, PriceAlert } from '../priceAlertLogic';
import { PriceAlertsProvider } from '../priceAlerts';
import PriceAlertsCard from './PriceAlertsCard';

const mocks = vi.hoisted(() => ({
  state: { snap: null as Snapshot | null, events: [] as unknown[] },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

function snapshotAt(price: number): Snapshot {
  const base = makeSnapshot();
  return {
    ...base,
    quotes: { ...base.quotes, MNQ: { ...base.quotes.MNQ, last: price } },
  };
}

function Harness() {
  return (
    <I18nProvider>
      <AlertsProvider>
        <PriceAlertsProvider>
          <PriceAlertsCard />
          <AlertToasts />
        </PriceAlertsProvider>
      </AlertsProvider>
    </I18nProvider>
  );
}

function installNotification(permission: NotificationPermission = 'granted') {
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
  return { created, requestPermission };
}

function addAlert(price: string, note = '', direction: 'Sube' | 'Baja' = 'Sube') {
  if (direction === 'Baja') fireEvent.click(screen.getByRole('button', { name: 'Baja' }));
  fireEvent.change(screen.getByLabelText('Precio'), { target: { value: price } });
  if (note) fireEvent.change(screen.getByLabelText('Nota (opcional)'), { target: { value: note } });
  fireEvent.click(screen.getByRole('button', { name: 'Agregar alerta' }));
}

function storedAlerts(): PriceAlert[] {
  return JSON.parse(window.localStorage.getItem(PRICE_ALERTS_STORAGE_KEY) || '[]');
}

describe('PriceAlertsCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.state = { snap: snapshotAt(20_100), events: [] };
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('shows the card, the current NQ price and the empty state', () => {
    render(<Harness />);

    expect(screen.getByRole('region', { name: 'Alertas de precio' })).toBeInTheDocument();
    expect(screen.getByText('NQ 20,100.00')).toBeInTheDocument();
    expect(screen.getByText('Todavía no tienes alertas de precio.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sube' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Baja' })).toHaveAttribute('aria-pressed', 'false');
  });

  it('adds an alert, shows it in the list and saves it to localStorage', () => {
    render(<Harness />);

    addAlert('21500', 'rompe el máximo');

    const list = screen.getByRole('list', { name: 'Alertas de precio guardadas' });
    expect(within(list).getByText('21,500')).toBeInTheDocument();
    expect(within(list).getByText('Sube')).toBeInTheDocument();
    expect(within(list).getByText('rompe el máximo')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Eliminar alerta de 21,500' })).toBeInTheDocument();
    expect((screen.getByLabelText('Precio') as HTMLInputElement).value).toBe('');
    expect((screen.getByLabelText('Nota (opcional)') as HTMLInputElement).value).toBe('');
    expect(storedAlerts()).toHaveLength(1);
    expect(storedAlerts()[0]).toMatchObject({
      direction: 'above',
      price: 21_500,
      note: 'rompe el máximo',
      triggeredAt: null,
    });
  });

  it('adds a down alert', () => {
    render(<Harness />);

    addAlert('20000', 'soporte', 'Baja');

    const list = screen.getByRole('list', { name: 'Alertas de precio guardadas' });
    expect(within(list).getByText('20,000')).toBeInTheDocument();
    expect(within(list).getByText('Baja')).toBeInTheDocument();
    expect(within(list).getByText('soporte')).toBeInTheDocument();
    expect(storedAlerts()[0]).toMatchObject({ direction: 'below', price: 20_000 });
  });

  it('validates the price and clears the error when typing', () => {
    render(<Harness />);

    fireEvent.click(screen.getByRole('button', { name: 'Agregar alerta' }));

    expect(screen.getByRole('alert')).toHaveTextContent('Escribe un precio mayor que 0.');
    expect(screen.getByLabelText('Precio')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
    expect(storedAlerts()).toEqual([]);

    fireEvent.change(screen.getByLabelText('Precio'), { target: { value: '21500' } });
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByLabelText('Precio')).not.toHaveAttribute('aria-invalid');
  });

  it('fires the existing alert system when the price reaches the level', async () => {
    const { created } = installNotification('granted');
    const { rerender } = render(<Harness />);

    addAlert('21500', 'rompe el máximo');
    expect(screen.queryByText('Alerta de precio')).not.toBeInTheDocument();
    expect(created).toHaveLength(0);

    mocks.state.snap = snapshotAt(21_600);
    rerender(<Harness />);

    expect(await screen.findByText('Alerta de precio')).toBeInTheDocument();
    expect(screen.getByText('NQ llegó a 21,500 (alerta de subida) · rompe el máximo')).toBeInTheDocument();
    expect(created).toHaveLength(1);
    expect(created[0].title).toBe('Alerta de precio');
    expect(created[0].options?.body).toBe('NQ llegó a 21,500 (alerta de subida) · rompe el máximo');
    expect(within(screen.getByRole('list')).getByText('Tocada')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Reactivar alerta de 21,500' })).toBeInTheDocument();
    expect(storedAlerts()[0].triggeredAt).toBeGreaterThan(0);

    mocks.state.snap = snapshotAt(21_700);
    rerender(<Harness />);
    expect(created).toHaveLength(1);
    expect(screen.getAllByText('Alerta de precio')).toHaveLength(1);
  });

  it('fires a down alert when the price drops to the level', async () => {
    const { created } = installNotification('granted');
    const { rerender } = render(<Harness />);

    addAlert('20000', '', 'Baja');
    mocks.state.snap = snapshotAt(19_900);
    rerender(<Harness />);

    expect(await screen.findByText('NQ llegó a 20,000 (alerta de bajada)')).toBeInTheDocument();
    expect(created).toHaveLength(1);
    expect(within(screen.getByRole('list')).getByText('Tocada')).toBeInTheDocument();
  });

  it('re-arms an alert and waits for the level to reset before firing again', async () => {
    const { created } = installNotification('granted');
    const { rerender } = render(<Harness />);

    addAlert('21500');
    mocks.state.snap = snapshotAt(21_600);
    rerender(<Harness />);
    expect(await screen.findByText('Alerta de precio')).toBeInTheDocument();
    expect(created).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Reactivar alerta de 21,500' }));
    expect(within(screen.getByRole('list')).queryByText('Tocada')).not.toBeInTheDocument();
    expect(created).toHaveLength(1);

    mocks.state.snap = snapshotAt(21_400);
    rerender(<Harness />);
    expect(created).toHaveLength(1);

    mocks.state.snap = snapshotAt(21_500);
    rerender(<Harness />);
    await waitFor(() => expect(created).toHaveLength(2));
    expect(within(screen.getByRole('list')).getByText('Tocada')).toBeInTheDocument();
  });

  it('deletes an alert', () => {
    render(<Harness />);

    addAlert('21500');
    fireEvent.click(screen.getByRole('button', { name: 'Eliminar alerta de 21,500' }));

    expect(screen.queryByRole('list')).not.toBeInTheDocument();
    expect(screen.getByText('Todavía no tienes alertas de precio.')).toBeInTheDocument();
    expect(storedAlerts()).toEqual([]);
  });

  it('restores saved alerts and keeps triggered alerts marked without firing again', () => {
    const { created } = installNotification('granted');
    const saved: PriceAlert[] = [
      { id: 'armed', direction: 'below', price: 19_900, note: 'soporte', createdAt: 1_000, triggeredAt: null, pendingReset: false },
      { id: 'hit', direction: 'above', price: 20_000, note: '', createdAt: 1_000, triggeredAt: 5_000, pendingReset: false },
    ];
    window.localStorage.setItem(PRICE_ALERTS_STORAGE_KEY, JSON.stringify(saved));

    render(<Harness />);

    const list = screen.getByRole('list', { name: 'Alertas de precio guardadas' });
    expect(within(list).getByText('19,900')).toBeInTheDocument();
    expect(within(list).getByText('soporte')).toBeInTheDocument();
    expect(within(list).getByText('Tocada')).toBeInTheDocument();
    expect(created).toHaveLength(0);
  });

  it('asks for notification permission when adding the first alert', () => {
    const { requestPermission } = installNotification('default');
    render(<Harness />);

    addAlert('21500');

    expect(requestPermission).toHaveBeenCalledTimes(1);
  });

  it('translates the card and the alert message to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    const { created } = installNotification('granted');
    const { rerender } = render(<Harness />);

    expect(screen.getByRole('region', { name: 'Price alerts' })).toBeInTheDocument();
    expect(screen.getByLabelText('Price')).toBeInTheDocument();
    expect(screen.getByLabelText('Note (optional)')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add alert' })).toBeInTheDocument();
    expect(screen.getByText('You have no price alerts yet.')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Price'), { target: { value: '21500' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add alert' }));
    expect(within(screen.getByRole('list')).getByText('Up')).toBeInTheDocument();

    mocks.state.snap = snapshotAt(21_600);
    rerender(<Harness />);

    expect(await screen.findByText('Price alert')).toBeInTheDocument();
    expect(screen.getByText('NQ reached 21,500 (up alert)')).toBeInTheDocument();
    expect(created[0].title).toBe('Price alert');
    expect(within(screen.getByRole('list')).getByText('Hit')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Re-arm alert at 21,500' })).toBeInTheDocument();
  });
});
