import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeEvent, makeRisk, makeSnapshot } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import ConsolePage from './ConsolePage';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as ReturnType<typeof makeSnapshot> | null,
    events: [] as ReturnType<typeof makeEvent>[],
    wsState: 'open' as 'open' | 'closed' | 'connecting',
  },
}));

vi.mock('../store', () => ({
  useApp: () => mocks.state,
}));

mocks.state.snap = makeSnapshot();

const EVENTS = [
  makeEvent({ id: 1, level: 'INFO', category: 'system', message: 'Motor iniciado' }),
  makeEvent({ id: 2, level: 'WARNING', category: 'data', message: 'Datos retrasados' }),
  makeEvent({ id: 3, level: 'ERROR', category: 'execution', message: 'Orden rechazada por el broker' }),
  makeEvent({ id: 4, level: 'SUCCESS', category: 'trade', message: 'Operación cerrada con ganancia' }),
];

describe('ConsolePage', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.events = EVENTS;
    mocks.state.wsState = 'open';
  });

  it('shows events, counters and system status', () => {
    render(<ConsolePage />);

    expect(screen.getByRole('button', { name: 'Eventos (4)' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Alertas (2)' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Errores (1)' })).toBeInTheDocument();
    expect(screen.getByText('Motor iniciado')).toBeInTheDocument();
    expect(screen.getByText('Orden rechazada por el broker')).toBeInTheDocument();
    expect(screen.getByText('Stream conectado')).toBeInTheDocument();
    expect(screen.getByText('· Operativo')).toBeInTheDocument();
    expect(screen.getByText('· Conectado')).toBeInTheDocument();
    expect(screen.getByText('· Paper')).toBeInTheDocument();
  });

  it('filters by level and category', () => {
    render(<ConsolePage />);

    fireEvent.click(screen.getByRole('button', { name: 'Errores (1)' }));
    expect(screen.getByText('Orden rechazada por el broker')).toBeInTheDocument();
    expect(screen.queryByText('Motor iniciado')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Alertas (2)' }));
    expect(screen.getByText('Datos retrasados')).toBeInTheDocument();
    expect(screen.getByText('Orden rechazada por el broker')).toBeInTheDocument();
    expect(screen.queryByText('Operación cerrada con ganancia')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Eventos (4)' }));
    fireEvent.change(screen.getByLabelText('Categoría'), { target: { value: 'data' } });
    expect(screen.getByText('Datos retrasados')).toBeInTheDocument();
    expect(screen.queryByText('Motor iniciado')).not.toBeInTheDocument();
  });

  it('searches messages and shows an empty state when nothing matches', () => {
    render(<ConsolePage />);

    fireEvent.change(screen.getByLabelText('Buscar eventos'), { target: { value: 'broker' } });
    expect(screen.getByText('Orden rechazada por el broker')).toBeInTheDocument();
    expect(screen.queryByText('Motor iniciado')).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Buscar eventos'), { target: { value: 'sin coincidencias' } });
    expect(screen.getByText('Sin eventos para este filtro')).toBeInTheDocument();
  });

  it('translates server messages and searches in English when the UI language is English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.state.events = [
      makeEvent({ id: 1, level: 'INFO', category: 'system', message: 'Motor iniciado' }),
      makeEvent({
        id: 2,
        level: 'ERROR',
        category: 'trade',
        message: 'Operación cerrada long 7 · P&L neto -239.68 USD (-1.02 R) · stop_loss',
      }),
    ];
    mocks.state.snap = makeSnapshot({
      data: {
        ...makeSnapshot().data,
        label: 'CSV HISTÓRICO REAL',
        detail:
          'MNQ_1m.csv · 1200 velas 1m sincronizadas (MNQ/NQ/ES) · id abc123def456 · serie ajustada · sin contrato declarado',
      },
      risk: makeRisk({
        emergency: true,
        emergency_reason:
          'Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00',
      }),
    });
    render(
      <I18nProvider>
        <ConsolePage />
      </I18nProvider>,
    );

    expect(screen.getByText('Engine started')).toBeInTheDocument();
    expect(
      screen.getByText('Trade closed long 7 · Net P&L -239.68 USD (-1.02 R) · Stop Loss'),
    ).toBeInTheDocument();
    expect(screen.getByText(/1200 1m candles synchronized/)).toBeInTheDocument();
    expect(screen.getByText(/Prop firm max loss reached/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Search events'), {
      target: { value: 'engine started' },
    });
    expect(screen.getByText('Engine started')).toBeInTheDocument();
    expect(screen.queryByText(/Trade closed long 7/)).not.toBeInTheDocument();
  });

  it('shows normal stop-loss exits as warnings, not errors', () => {
    mocks.state.events = [
      makeEvent({ id: 10, level: 'ERROR', category: 'trade', message: 'Operación cerrada long 7 · P&L neto -239.68 USD (-1.02 R) · stop_loss' }),
      makeEvent({ id: 11, level: 'ERROR', category: 'execution', message: 'Posición cerrada por Stop Loss @ 22989.75 · P&L -239.68 USD (-1.02 R)' }),
      makeEvent({ id: 12, level: 'ERROR', category: 'execution', message: 'Orden rechazada por el broker' }),
    ];
    render(<ConsolePage />);

    expect(screen.getByRole('button', { name: 'Alertas (3)' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Errores (1)' })).toBeInTheDocument();
    expect(screen.getAllByText('● WARNING')).toHaveLength(2);
    expect(screen.getAllByText('● ERROR')).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Errores (1)' }));
    expect(screen.getByText('Orden rechazada por el broker')).toBeInTheDocument();
    expect(screen.queryByText(/stop_loss/)).not.toBeInTheDocument();
  });

  it('shows an empty state without events', () => {
    mocks.state.events = [];
    render(<ConsolePage />);

    expect(screen.getByText('Sin eventos para este filtro')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Eventos (0)' })).toBeInTheDocument();
  });

  it('clears the filters from the empty state', () => {
    render(<ConsolePage />);

    fireEvent.change(screen.getByLabelText('Buscar eventos'), { target: { value: 'sin coincidencias' } });
    expect(screen.getByText('Sin eventos para este filtro')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Quitar filtros' }));

    expect(screen.getByText('Motor iniciado')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Quitar filtros' })).not.toBeInTheDocument();
  });
});
