import React, { useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useApp } from '../store';
import type { BrokerMismatch, BrokerReconcile } from '../types';
import { num } from '../utils';
import { Card, Pill } from './ui';
import { TFunction, useI18n } from '../i18n';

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

function mismatchCopy(mismatch: BrokerMismatch, t: TFunction): { title: string; fix: string } {
  const copy = MISMATCH_COPY[mismatch.kind];
  return {
    title: copy ? t(copy.title) : t('Diferencia: {kind}', { kind: mismatch.kind }),
    fix: copy ? t(copy.fix) : mismatch.fix,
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
  const { t } = useI18n();
  const mismatches = report.mismatches || [];
  const positions = report.positions || [];
  const orders = report.orders || [];
  const empty = mismatches.length === 0 && positions.length === 0 && orders.length === 0;

  return (
    <div className="broker-result">
      <div className="broker-result-head">
        <span className="broker-result-title">
          {connected ? t('Resultado de la reconciliación') : t('Último resultado')}
        </span>
        <Pill tone={report.ok ? 'success' : 'warn'} dot>
          {report.ok
            ? t('Todo cuadra')
            : t(mismatches.length === 1 ? '{count} diferencia' : '{count} diferencias', { count: mismatches.length })}
        </Pill>
      </div>

      {mismatches.length > 0 && (
        <ul className="broker-list" aria-label={t('Diferencias corregidas')}>
          {mismatches.map((mismatch, index) => {
            const copy = mismatchCopy(mismatch, t);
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
          <span className="broker-group-title">{t('Posiciones en el broker')}</span>
          <ul className="broker-list">
            {positions.map((position) => (
              <li key={`${position.order_id}-${position.symbol}`}>
                <strong>
                  {position.symbol} · {t(directionLabel(position.direction))} {position.qty}
                </strong>
                <span>
                  {t('Entrada {entry} · stop {stop} · objetivo {target}', {
                    entry: num(position.entry_price),
                    stop: num(position.stop),
                    target: num(position.target),
                  })}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {orders.length > 0 && (
        <div className="broker-group">
          <span className="broker-group-title">{t('Órdenes abiertas en el broker')}</span>
          <ul className="broker-list">
            {orders.map((order) => (
              <li key={order.order_id}>
                <strong>
                  {order.symbol} · {t(sideLabel(order.side))} {order.qty} · {t(entryLabel(order.entry_type))}
                </strong>
                <span>
                  {t('Stop {stop} · objetivo {target}', {
                    stop: num(order.stop),
                    target: num(order.target),
                  })}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {empty && <p className="broker-empty">{t('Sin posiciones ni órdenes abiertas en el broker.')}</p>}
    </div>
  );
}

export default function BrokerCard() {
  const { snap, act } = useApp();
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const broker = snap?.broker ?? { connected: false, kind: null, last_reconcile: null };
  const connected = Boolean(broker.connected);
  const kindLabel = broker.kind === 'simulated' ? t('simulado') : broker.kind ? String(broker.kind) : '';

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
      title={t('Broker')}
      sub={t('Solo simulado · LIVE bloqueado')}
      actions={
        <Pill tone={connected ? 'success' : 'muted'} dot>
          {connected ? t('Conectado') : t('Sin conexión')}
        </Pill>
      }
      className="broker-card"
    >
      <div className="broker-head">
        <div>
          <strong>{connected ? t('Broker {kind} conectado', { kind: kindLabel }) : t('Ningún broker conectado')}</strong>
          <p>
            {t('El broker simulado vive en memoria y no envía órdenes reales. Los brokers reales siguen bloqueados (LIVE bloqueado).')}
          </p>
        </div>
        {connected ? (
          <button
            type="button"
            className="btn danger sm"
            disabled={busy}
            onClick={() => run(() => api.disconnectBroker(), t('Broker desconectado'))}
          >
            <Icon name="close" size={13} /> {t('Desconectar')}
          </button>
        ) : (
          <button
            type="button"
            className="btn primary sm"
            disabled={busy}
            onClick={() => run(() => api.connectBroker('simulated'), t('Broker simulado conectado'))}
          >
            <Icon name="plus" size={13} /> {t('Conectar broker simulado')}
          </button>
        )}
      </div>

      {broker.last_reconcile && <ReconcileResult report={broker.last_reconcile} connected={connected} />}
    </Card>
  );
}
