import React from 'react';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot } from '../test/fixtures';
import type { BrokerReconcile, BrokerStatus, Snapshot } from '../types';
import BrokerCard from './BrokerCard';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as Snapshot | null,
    act: vi.fn((fn: () => Promise<unknown>) => fn().then(() => true)),
  },
  api: {
    connectBroker: vi.fn(),
    disconnectBroker: vi.fn(),
  },
}));

vi.mock('../api', () => ({ api: mocks.api }));
vi.mock('../store', () => ({ useApp: () => mocks.state }));

function reconcile(overrides: Partial<BrokerReconcile> = {}): BrokerReconcile {
  return { ok: true, mismatches: [], positions: [], orders: [], ts: 1, ...overrides };
}

function broker(overrides: Partial<BrokerStatus> = {}): BrokerStatus {
  return { connected: false, kind: null, last_reconcile: null, ...overrides };
}

describe('BrokerCard edge cases', () => {
  beforeEach(() => {
    mocks.state.snap = makeSnapshot();
    mocks.state.act.mockClear();
  });

  it('falls back to raw labels for unknown mismatch kinds, directions, sides and entry types', () => {
    mocks.state.snap = makeSnapshot({
      broker: broker({
        connected: true,
        kind: 'simulated',
        last_reconcile: reconcile({
          ok: false,
          mismatches: [
            {
              kind: 'margen_raro',
              symbol: '',
              order_id: 'x',
              detail: 'detalle',
              fix: 'arreglo manual',
            },
          ],
          positions: [
            {
              symbol: 'MNQ',
              direction: 'flat',
              qty: 1,
              entry_price: 100,
              stop: 99,
              target: 101,
              order_id: 'p',
              entry_ts: 1,
            },
          ],
          orders: [
            {
              order_id: 'o',
              symbol: 'NQ',
              side: 'hold',
              qty: 1,
              entry_type: 'stop',
              entry_price: 200,
              stop: 201,
              target: 199,
              status: 'pending',
            },
          ],
        }),
      }),
    });
    render(<BrokerCard />);

    expect(screen.getByText('Diferencia: margen_raro')).toBeInTheDocument();
    expect(screen.getByText('arreglo manual')).toBeInTheDocument();
    expect(screen.getByText('MNQ · flat 1')).toBeInTheDocument();
    expect(screen.getByText('NQ · hold 1 · stop')).toBeInTheDocument();
  });

  it('shows a non-simulated broker kind as-is', () => {
    mocks.state.snap = makeSnapshot({
      broker: broker({ connected: true, kind: 'topstep', last_reconcile: reconcile() }),
    });
    render(<BrokerCard />);

    expect(screen.getByText('Broker topstep conectado')).toBeInTheDocument();
    expect(screen.getByText('Conectado')).toBeInTheDocument();
  });
});
