import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot } from '../test/fixtures';
import type { BrokerReconcile, BrokerStatus, Snapshot } from '../types';
import BrokerCard from './BrokerCard';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>, _success?: string) => fn().then(() => true)),
  },
  api: {
    connectBroker: vi.fn(),
    disconnectBroker: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));
vi.mock('../store', () => ({ useApp: () => mocks.state }));

function reconcile(overrides: Partial<BrokerReconcile> = {}): BrokerReconcile {
  return {
    ok: true,
    mismatches: [],
    positions: [],
    orders: [],
    ts: 1_700_000_000,
    ...overrides,
  };
}

function broker(overrides: Partial<BrokerStatus> = {}): BrokerStatus {
  return { connected: false, kind: null, last_reconcile: null, ...overrides };
}

describe('BrokerCard', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.act.mockClear();
    mocks.api.connectBroker.mockReset();
    mocks.api.disconnectBroker.mockReset();
  });

  it('shows the disconnected state and connects the simulated broker', async () => {
    mocks.api.connectBroker.mockResolvedValue({
      ok: true,
      message: 'Broker simulado conectado',
      broker: broker({ connected: true, kind: 'simulated' }),
      report: reconcile(),
    });
    render(<BrokerCard />);

    expect(screen.getByText('Broker')).toBeInTheDocument();
    expect(screen.getByText('Sin conexión')).toBeInTheDocument();
    expect(screen.getByText('Ningún broker conectado')).toBeInTheDocument();
    expect(screen.getByText(/Los brokers reales siguen bloqueados/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Desconectar/ })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Conectar broker simulado/ }));

    await waitFor(() => expect(mocks.api.connectBroker).toHaveBeenCalledWith('simulated'));
    expect(mocks.state.act).toHaveBeenCalledWith(expect.any(Function), 'Broker simulado conectado');
  });

  it('shows the connected state and disconnects', async () => {
    mocks.state.snap = makeSnapshot({
      broker: broker({ connected: true, kind: 'simulated', last_reconcile: reconcile() }),
    });
    mocks.api.disconnectBroker.mockResolvedValue({
      ok: true,
      message: 'Broker desconectado',
      broker: broker(),
    });
    render(<BrokerCard />);

    expect(screen.getByText('Conectado')).toBeInTheDocument();
    expect(screen.getByText('Broker simulado conectado')).toBeInTheDocument();
    expect(screen.getByText('Resultado de la reconciliación')).toBeInTheDocument();
    expect(screen.getByText('Todo cuadra')).toBeInTheDocument();
    expect(screen.getByText('Sin posiciones ni órdenes abiertas en el broker.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Desconectar/ }));

    await waitFor(() => expect(mocks.api.disconnectBroker).toHaveBeenCalledTimes(1));
    expect(mocks.state.act).toHaveBeenCalledWith(expect.any(Function), 'Broker desconectado');
  });

  it('shows mismatches, positions and orders from the reconcile report', () => {
    mocks.state.snap = makeSnapshot({
      broker: broker({
        connected: true,
        kind: 'simulated',
        last_reconcile: reconcile({
          ok: false,
          mismatches: [
            {
              kind: 'position_missing_locally',
              symbol: 'MNQ',
              order_id: 'a',
              detail: 'broker long 1 is not in local state',
              fix: 'adopted broker position',
            },
            {
              kind: 'order_mismatch',
              symbol: 'NQ',
              order_id: 'b',
              detail: 'local order does not match broker order',
              fix: 'cancelled broker order and dropped local order',
            },
          ],
          positions: [
            {
              symbol: 'MNQ',
              direction: 'long',
              qty: 1,
              entry_price: 100,
              stop: 98,
              target: 104,
              order_id: 'a',
              entry_ts: 2,
            },
          ],
          orders: [
            {
              order_id: 'b',
              symbol: 'NQ',
              side: 'sell',
              qty: 2,
              entry_type: 'limit',
              entry_price: 200,
              stop: 204,
              target: 196,
              status: 'pending',
            },
          ],
        }),
      }),
    });
    render(<BrokerCard />);

    expect(screen.getByText('2 diferencias')).toBeInTheDocument();
    expect(screen.getByText('El broker tenía una posición que el bot no conocía')).toBeInTheDocument();
    expect(screen.getByText(/Se adoptó la posición del broker · MNQ/)).toBeInTheDocument();
    expect(screen.getByText('Una orden local no coincidía con la del broker')).toBeInTheDocument();
    expect(screen.getByText(/Se canceló la orden del broker · NQ/)).toBeInTheDocument();
    expect(screen.getByText('Posiciones en el broker')).toBeInTheDocument();
    expect(screen.getByText('MNQ · largo 1')).toBeInTheDocument();
    expect(screen.getByText(/Entrada 100\.00 · stop 98\.00 · objetivo 104\.00/)).toBeInTheDocument();
    expect(screen.getByText('Órdenes abiertas en el broker')).toBeInTheDocument();
    expect(screen.getByText('NQ · venta 2 · límite')).toBeInTheDocument();
    expect(screen.getByText(/Stop 204\.00 · objetivo 196\.00/)).toBeInTheDocument();
  });

  it('keeps the last reconcile result visible after disconnecting', () => {
    mocks.state.snap = makeSnapshot({
      broker: broker({
        connected: false,
        kind: null,
        last_reconcile: reconcile({
          ok: false,
          mismatches: [
            {
              kind: 'position_missing_at_broker',
              symbol: 'MNQ',
              order_id: 'sig-1',
              detail: 'local long 1 is not open at the broker',
              fix: 'dropped local position',
            },
          ],
        }),
      }),
    });
    render(<BrokerCard />);

    expect(screen.getByText('Último resultado')).toBeInTheDocument();
    expect(screen.getByText('1 diferencia')).toBeInTheDocument();
    expect(screen.getByText('El broker no tenía la posición local')).toBeInTheDocument();
  });

  it('works with snapshots that do not include broker status', () => {
    const snap = makeSnapshot();
    delete snap.broker;
    mocks.state.snap = snap;
    render(<BrokerCard />);

    expect(screen.getByText('Sin conexión')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Conectar broker simulado/ })).toBeInTheDocument();
  });
});
