import React, { useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useApp } from '../store';
import type { BrokerMismatch, BrokerReconcile } from '../types';
import { num } from '../utils';
import { Card, Pill } from './ui';

const MISMATCH_COPY: Record<string, { title: string; fix: string }> = {
  position_missing_at_broker: {
    title: 'El broker no tenía la posición local',
    fix: 'Se descartó la posición local',
  },
  position_missing_locally: {
    title: 'El broker tenía una posición que el bot no conocía',
    fix: 'Se adoptó la posición del broker',
  },
  position_mismatch: {
    title: 'La posición local no coincidía con la del broker',
    fix: 'Se adoptó la posición del broker',
  },
  bracket_mismatch: {
    title: 'El stop o el objetivo no coincidían',
    fix: 'Se adoptaron los del broker',
  },
  order_missing_at_broker: {
    title: 'El broker no tenía una orden pendiente local',
    fix: 'Se descartó la orden local',
  },
  order_missing_locally: {
    title: 'El broker tenía una orden que el bot no conocía',
    fix: 'Se canceló la orden del broker',
  },
  order_mismatch: {
    title: 'Una orden local no coincidía con la del broker',
    fix: 'Se canceló la orden del broker',
  },
};

function mismatchCopy(mismatch: BrokerMismatch): { title: string; fix: string } {
  const copy = MISMATCH_COPY[mismatch.kind];
  return {
    title: copy?.title ?? `Diferencia: ${mismatch.kind}`,
    fix: copy?.fix ?? mismatch.fix,
  };
}

function directionLabel(direction: string): string {
  if (direction === 'long') return 'largo';
  if (direction === 'short') return 'corto';
  return direction;
}

function sideLabel(side: string): string {
  if (side === 'buy') return 'compra';
  if (side === 'sell') return 'venta';
  return side;
}

function entryLabel(entryType: string): string {
  if (entryType === 'market') return 'a mercado';
  if (entryType === 'limit') return 'límite';
  return entryType;
}

function ReconcileResult({ report, connected }: { report: BrokerReconcile; connected: boolean }) {
  const mismatches = report.mismatches || [];
  const positions = report.positions || [];
  const orders = report.orders || [];
  const empty = mismatches.length === 0 && positions.length === 0 && orders.length === 0;

  return (
    <div className="broker-result">
      <div className="broker-result-head">
        <span className="broker-result-title">
          {connected ? 'Resultado de la reconciliación' : 'Último resultado'}
        </span>
        <Pill tone={report.ok ? 'success' : 'warn'} dot>
          {report.ok ? 'Todo cuadra' : `${mismatches.length} diferencia${mismatches.length === 1 ? '' : 's'}`}
        </Pill>
      </div>

      {mismatches.length > 0 && (
        <ul className="broker-list" aria-label="Diferencias corregidas">
          {mismatches.map((mismatch, index) => {
            const copy = mismatchCopy(mismatch);
            return (
              <li key={`${mismatch.kind}-${mismatch.order_id}-${index}`}>
                <strong>{copy.title}</strong>
                <span>
                  {copy.fix}
                  {mismatch.symbol ? ` · ${mismatch.symbol}` : ''}
                </span>
              </li>
            );
          })}
        </ul>
      )}

      {positions.length > 0 && (
        <div className="broker-group">
          <span className="broker-group-title">Posiciones en el broker</span>
          <ul className="broker-list">
            {positions.map((position) => (
              <li key={`${position.order_id}-${position.symbol}`}>
                <strong>
                  {position.symbol} · {directionLabel(position.direction)} {position.qty}
                </strong>
                <span>
                  Entrada {num(position.entry_price)} · stop {num(position.stop)} · objetivo {num(position.target)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {orders.length > 0 && (
        <div className="broker-group">
          <span className="broker-group-title">Órdenes abiertas en el broker</span>
          <ul className="broker-list">
            {orders.map((order) => (
              <li key={order.order_id}>
                <strong>
                  {order.symbol} · {sideLabel(order.side)} {order.qty} · {entryLabel(order.entry_type)}
                </strong>
                <span>
                  Stop {num(order.stop)} · objetivo {num(order.target)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {empty && <p className="broker-empty">Sin posiciones ni órdenes abiertas en el broker.</p>}
    </div>
  );
}

export default function BrokerCard() {
  const { snap, act } = useApp();
  const [busy, setBusy] = useState(false);
  const broker = snap?.broker ?? { connected: false, kind: null, last_reconcile: null };
  const connected = Boolean(broker.connected);
  const kindLabel = broker.kind === 'simulated' ? 'simulado' : broker.kind ? String(broker.kind) : '';

  const run = async (fn: () => Promise<unknown>, success: string) => {
    setBusy(true);
    try {
      await act(fn, success);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card
      title="Broker"
      sub="Solo simulado · LIVE bloqueado"
      actions={
        <Pill tone={connected ? 'success' : 'muted'} dot>
          {connected ? 'Conectado' : 'Sin conexión'}
        </Pill>
      }
      className="broker-card"
    >
      <div className="broker-head">
        <div>
          <strong>{connected ? `Broker ${kindLabel} conectado` : 'Ningún broker conectado'}</strong>
          <p>
            El broker simulado vive en memoria y no envía órdenes reales. Los brokers reales siguen bloqueados
            (LIVE bloqueado).
          </p>
        </div>
        {connected ? (
          <button
            type="button"
            className="btn danger sm"
            disabled={busy}
            onClick={() => run(() => api.disconnectBroker(), 'Broker desconectado')}
          >
            <Icon name="close" size={13} /> Desconectar
          </button>
        ) : (
          <button
            type="button"
            className="btn primary sm"
            disabled={busy}
            onClick={() => run(() => api.connectBroker('simulated'), 'Broker simulado conectado')}
          >
            <Icon name="plus" size={13} /> Conectar broker simulado
          </button>
        )}
      </div>

      {broker.last_reconcile && <ReconcileResult report={broker.last_reconcile} connected={connected} />}
    </Card>
  );
}
