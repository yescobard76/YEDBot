import React, { useEffect, useId, useMemo, useState } from 'react';
import { api } from '../api';
import { Card, Empty, Gauge, Metric, Modal, Pill, SkeletonRows } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import { Trade } from '../types';
import { dateTimeET, duration, elapsed, exitReasonLabel, moneySigned, num, pct } from '../utils';
import { Lang, TFunction, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { sameEquityCurve, useStableValue } from '../hooks';

const ClosedTradesTable = React.memo(function ClosedTradesTable({
  closed,
  loading,
  lang,
  t,
}: {
  closed: Trade[];
  loading: boolean;
  lang: Lang;
  t: TFunction;
}) {
  return (
    <div className="table-wrap" role="region" aria-label={t('Tabla de operaciones cerradas')} tabIndex={0}>
      {loading ? (
        <SkeletonRows rows={4} label={t('Cargando operaciones cerradas…')} />
      ) : closed.length ? (
        <table className="table">
          <thead>
            <tr><th>{t('Fecha y hora (ET)')}</th><th>{t('Dirección')}</th><th>{t('Cantidad')}</th><th>{t('Entrada')}</th><th>{t('Salida')}</th><th>SL</th><th>TP</th><th>{t('Resultado')}</th><th>R</th><th>{t('Motivo')}</th><th>{t('Duración')}</th></tr>
          </thead>
          <tbody>
            {closed.map((trade) => (
              <tr key={trade.id}>
                <td className="mono">
                  <div>{dateTimeET(trade.exit_ts)}</div>
                  <div className="muted" style={{ fontSize: 9.5, marginTop: 2 }}>{t('Entrada {date}', { date: dateTimeET(trade.entry_ts) })}</div>
                </td>
                <td><Pill tone={trade.direction === 'long' ? 'success' : 'danger'} className="direction">{trade.direction === 'long' ? t('Larga') : t('Corta')}</Pill></td>
                <td>{trade.qty}</td>
                <td className="mono">{num(trade.entry_price)}</td>
                <td className="mono">{num(trade.exit_price)}</td>
                <td className="mono neg">{num(trade.stop)}</td>
                <td className="mono pos">{num(trade.target)}</td>
                <td className={`result ${trade.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(trade.pnl)}</td>
                <td className={trade.r_multiple >= 0 ? 'pos' : 'neg'}>{num(trade.r_multiple)}</td>
                <td className="muted">{exitReasonLabel(trade.exit_reason, lang)}</td>
                <td className="mono">{duration(trade.duration_sec)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <Empty title={t('Sin operaciones cerradas hoy')} text={t('Cuando el bot cierre una operación hoy, aparecerá aquí.')} icon="history" />
      )}
    </div>
  );
});

export default function TradesPage() {
  const { snap, act } = useApp();
  const { lang, t } = useI18n();
  const [tab, setTab] = useState<'positions' | 'orders' | 'closed'>('positions');
  const [closed, setClosed] = useState<Trade[]>([]);
  const [closedLoading, setClosedLoading] = useState(true);
  const [confirm, setConfirm] = useState<null | 'close' | 'cancel'>(null);
  const [emergencyOpen, setEmergencyOpen] = useState(false);
  const [reason, setReason] = useState(() => t('Intervención manual del operador'));
  const [closeOnEmergency, setCloseOnEmergency] = useState(true);
  const reasonId = useId();
  const curve = useStableValue(snap?.stats.equity_curve ?? [], sameEquityCurve);
  const accumulationPeriod = useMemo(() => {
    const firstEquityTs = curve[0]?.ts;
    const lastEquityTs = curve[curve.length - 1]?.ts;
    return firstEquityTs && lastEquityTs
      ? `${dateTimeET(firstEquityTs)} → ${dateTimeET(lastEquityTs)} · ${elapsed(lastEquityTs - firstEquityTs)}`
      : null;
  }, [curve]);

  useEffect(() => {
    setClosedLoading(true);
    api.trades({ period: 'today', limit: 100 })
      .then((res) => setClosed(res.items || []))
      .catch(() => setClosed([]))
      .finally(() => setClosedLoading(false));
  }, [snap?.recent_trades.length, snap?.position?.id]);

  if (!snap) return null;
  const pos = snap.position;
  const orders = snap.orders;
  const risk = snap.risk;
  const running = snap.status === 'running';
  const paused = snap.status === 'paused';
  const botAction = running ? 'pause' : paused ? 'resume' : 'start';
  const botLabel = running ? t('Pausar bot') : paused ? t('Reanudar bot') : t('Iniciar bot');

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Operaciones')}</h1>
          <p className="page-sub">{t('Posiciones, órdenes y controles de riesgo del motor.')}</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn" onClick={() => act(() => api.bot(botAction))}>
            <Icon name={running ? 'pause' : 'play'} size={13} />
            {botLabel}
          </button>
          <button type="button" className="btn" onClick={() => setConfirm('cancel')}>
            <Icon name="close" size={13} /> {t('Cancelar órdenes')}
          </button>
          <button type="button" className="btn success" disabled={!pos} onClick={() => setConfirm('close')}>
            <Icon name="check" size={13} /> {t('Cerrar posición')}
          </button>
          <button type="button" className="btn danger" onClick={() => setEmergencyOpen(true)}>
            <Icon name="shield" size={13} /> {t('Parada de emergencia')}
          </button>
        </div>
      </div>

      <div className="grid cols-4" style={{ marginBottom: 12 }}>
        <Card bodyClass="tight">
          <Metric
            label={t('Posición actual')}
            size="sm"
            value={pos ? t('{qty} {contracts} {side}', {
              qty: pos.qty,
              contracts: t(pos.qty > 1 ? 'contratos' : 'contrato'),
              side: pos.direction === 'long' ? t('largo') : t('corto'),
            }) : t('Sin posición')}
            sub={pos ? `${pos.symbol} · ${pos.signal_type}` : t('Sin exposición abierta')}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('Precio medio / actual')}
            size="sm"
            value={pos ? `${num(pos.entry_price)} → ${num(pos.current_price)}` : '—'}
            sub={pos ? `SL ${num(pos.stop)} · TP ${num(pos.target)}` : t('Sin órdenes activas')}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('P&L no realizado')}
            tone={pos && pos.unrealized > 0 ? 'pos' : pos && pos.unrealized < 0 ? 'neg' : ''}
            value={pos ? moneySigned(pos.unrealized) : '—'}
            sub={pos ? t('{r} R · riesgo ${amount}', { r: `${pos.r_multiple >= 0 ? '+' : ''}${num(pos.r_multiple)}`, amount: num(pos.risk_amount) }) : t('Sin P&L abierto')}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('P&L del día / acumulado')}
            size="sm"
            tone={risk.daily_pnl >= 0 ? 'pos' : 'neg'}
            value={moneySigned(risk.daily_pnl)}
            sub={
              <span className="vstack" style={{ gap: 2, alignItems: 'flex-start' }}>
                <span>{t('Acumulado histórico {cum} · {pct}', { cum: moneySigned(risk.cum_pnl), pct: pct(risk.daily_pnl_pct, 2, true) })}</span>
                <span className="mono" style={{ fontSize: 9.5 }}>{accumulationPeriod || t('Sin periodo acumulado')}</span>
              </span>
            }
          />
        </Card>
      </div>

      <div className="grid cols-3" style={{ marginBottom: 12 }}>
        <Card title={t('Riesgo actual')} actions={<Icon name="shield" size={14} />}>
          <div className="hstack" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
            <Gauge value={risk.risk_open_pct} max={Math.max(risk.risk_per_trade_pct, 0.5)} label={t('ABIERTO')} color={risk.risk_open_pct > risk.risk_per_trade_pct ? 'var(--red)' : 'var(--green)'} />
            <div className="kv" style={{ flex: 1 }}>
              <div className="kv-row"><span className="kv-label">{t('Riesgo por operación')}</span><span className="kv-value">{num(risk.risk_per_trade_pct, 2)}%</span></div>
              <div className="kv-row"><span className="kv-label">{t('Riesgo abierto')}</span><span className="kv-value">${num(risk.risk_open_amount)}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Límite de pérdida diaria')}</span><span className="kv-value neg">${num(risk.daily_loss_limit)}</span></div>
            </div>
          </div>
        </Card>
        <Card title={t('Límites de sesión')} actions={<Icon name="clock" size={14} />}>
          <div className="kv">
            <div className="kv-row"><span className="kv-label">{t('Operaciones hoy')}</span><span className="kv-value">{risk.trades_today} / {risk.max_trades_per_day}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Ventana permitida')}</span><span className="kv-value mono">{snap.session.trade_window_start}–{snap.session.trade_window_end} ET</span></div>
            <div className="kv-row"><span className="kv-label">{t('Cierre de sesión')}</span><span className="kv-value mono">{snap.session.close_time} ET</span></div>
            <div className="kv-row"><span className="kv-label">{t('Estado')}</span><span className={`kv-value ${risk.blocked_reason ? 'amber' : 'pos'}`}>{translateServerMessage(risk.blocked_reason, lang) || t('Operativo')}</span></div>
          </div>
        </Card>
        <Card title={t('Controles')} actions={<Icon name="config" size={14} />}>
          <div className="vstack" style={{ gap: 8 }}>
            {risk.emergency ? (
              <>
                <div className="banner danger" role="alert"><Icon name="shield" size={14} /><div>{t('Emergencia activa: {reason}', { reason: translateServerMessage(risk.emergency_reason, lang) })}</div></div>
                <button type="button" className="btn success block" onClick={() => act(() => api.clearEmergency())}>{t('Desactivar parada de emergencia')}</button>
              </>
            ) : (
              <div className="banner info"><Icon name="shield" size={14} /><div>{t('La parada de emergencia bloquea entradas, cancela órdenes y permite cerrar posiciones.')}</div></div>
            )}
            <button type="button" className="btn block" disabled={!pos} onClick={() => setConfirm('close')}><Icon name="close" size={13} /> {t('Cerrar posición al mercado')}</button>
            <button type="button" className="btn block" onClick={() => setConfirm('cancel')}><Icon name="x" size={13} /> {t('Cancelar órdenes pendientes')}</button>
          </div>
        </Card>
      </div>

      <Card noBody>
        <div className="tab-row" role="group" aria-label={t('Vistas de operaciones')}>
          <button type="button" className={`tab ${tab === 'positions' ? 'active' : ''}`} aria-pressed={tab === 'positions'} onClick={() => setTab('positions')}>
            {t('Posiciones abiertas')} <span className="count">{pos ? 1 : 0}</span>
          </button>
          <button type="button" className={`tab ${tab === 'orders' ? 'active' : ''}`} aria-pressed={tab === 'orders'} onClick={() => setTab('orders')}>
            {t('Órdenes pendientes')} <span className="count">{orders.filter((o) => o.status === 'pending').length}</span>
          </button>
          <button type="button" className={`tab ${tab === 'closed' ? 'active' : ''}`} aria-pressed={tab === 'closed'} onClick={() => setTab('closed')}>
            {t('Operaciones cerradas')} <span className="count">{closed.length}</span>
          </button>
        </div>

        {tab === 'positions' && (
          <div className="table-wrap" role="region" aria-label={t('Tabla de posiciones')} tabIndex={0}>
            {pos ? (
              <table className="table">
                <thead>
                  <tr>
                    <th>{t('Fecha y hora entrada (ET)')}</th><th>{t('Instrumento')}</th><th>{t('Dirección')}</th><th>{t('Cantidad')}</th><th>{t('Entrada')}</th><th>{t('Actual')}</th>
                    <th>SL</th><th>TP</th><th>{t('Riesgo')}</th><th>{t('Benef. potencial')}</th><th>{t('P&L no realizado')}</th><th>{t('Estado')}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td className="mono">{dateTimeET(pos.entry_ts)}</td>
                    <td className="strong">{pos.symbol}</td>
                    <td><Pill tone={pos.direction === 'long' ? 'success' : 'danger'} className="direction">{pos.direction === 'long' ? t('Larga') : t('Corta')}</Pill></td>
                    <td className="strong">{pos.qty}</td>
                    <td className="mono">{num(pos.entry_price)}</td>
                    <td className="mono">{num(pos.current_price)}</td>
                    <td className="mono neg">{num(pos.stop)}</td>
                    <td className="mono pos">{num(pos.target)}</td>
                    <td className="mono">${num(pos.risk_amount)}</td>
                    <td className="mono pos">${num(Math.abs(pos.target - pos.entry_price) * Number(snap.config.point_value || 2) * pos.qty)}</td>
                    <td className={pos.unrealized >= 0 ? 'pos' : 'neg'}>{moneySigned(pos.unrealized)}</td>
                    <td><Pill tone="success" dot>{t('Abierta')}</Pill></td>
                  </tr>
                </tbody>
              </table>
            ) : (
              <Empty title={t('Sin posiciones abiertas')} text={t('Cuando el bot abra una operación, aparecerá aquí con su stop y objetivo.')} icon="trades" />
            )}
          </div>
        )}

        {tab === 'orders' && (
          <div className="table-wrap" role="region" aria-label={t('Tabla de órdenes')} tabIndex={0}>
            {orders.length ? (
              <table className="table">
                <thead>
                  <tr><th>{t('Fecha y hora (ET)')}</th><th>{t('Rol')}</th><th>{t('Tipo')}</th><th>{t('Lado')}</th><th>{t('Cantidad')}</th><th>{t('Precio')}</th><th>{t('Estado')}</th><th>{t('Origen')}</th></tr>
                </thead>
                <tbody>
                  {orders.map((o) => (
                    <tr key={o.id}>
                      <td className="mono">{dateTimeET(o.created_ts)}</td>
                      <td className="strong">{o.role === 'entry' ? t('Entrada') : o.role === 'stop' ? t('Stop loss') : t('Take profit')}</td>
                      <td>{o.order_type === 'market' ? t('Mercado') : o.order_type === 'stop' ? t('Stop') : t('Límite')}</td>
                      <td className={o.side === 'buy' ? 'pos' : 'neg'}>{o.side === 'buy' ? t('Compra') : t('Venta')}</td>
                      <td>{o.qty}</td>
                      <td className="mono">{o.limit_price ? num(o.limit_price) : t('Mercado')}</td>
                      <td><Pill tone={o.status === 'pending' ? 'warn' : o.status === 'filled' ? 'success' : 'muted'}>{o.status === 'pending' ? t('Pendiente') : o.status === 'filled' ? t('Ejecutada') : t('Cancelada')}</Pill></td>
                      <td className="muted">{o.role === 'entry' ? t('Señal ORB') : t('Bracket protector')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <Empty title={t('Sin órdenes')} text={t('Cuando el bot envíe una orden, la verás aquí con su estado.')} icon="trades" />
            )}
          </div>
        )}

        {tab === 'closed' && (
          <ClosedTradesTable closed={closed} loading={closedLoading} lang={lang} t={t} />
        )}
      </Card>

      <Modal
        open={confirm !== null}
        title={confirm === 'close' ? t('Cerrar posición al mercado') : t('Cancelar órdenes pendientes')}
        onClose={() => setConfirm(null)}
        footer={
          <>
            <button type="button" className="btn ghost" onClick={() => setConfirm(null)}>{t('Cancelar')}</button>
            <button
              type="button"
              className="btn danger"
              onClick={async () => {
                const action = confirm;
                setConfirm(null);
                if (action === 'close') await act(() => api.closePosition());
                if (action === 'cancel') await act(() => api.cancelOrders());
              }}
            >
              {t('Confirmar')}
            </button>
          </>
        }
      >
        <p style={{ margin: 0, color: 'var(--text-2)', lineHeight: 1.5 }}>
          {confirm === 'close'
            ? t('Se enviará una orden de mercado para cerrar la posición abierta. El P&L se registrará en el historial y en la base de datos.')
            : t('Se cancelarán la orden de entrada pendiente y cualquier bracket sin ejecutar. La posición abierta no se modifica.')}
        </p>
      </Modal>

      <Modal
        open={emergencyOpen}
        title={t('Parada de emergencia')}
        onClose={() => setEmergencyOpen(false)}
        footer={
          <>
            <button type="button" className="btn ghost" onClick={() => setEmergencyOpen(false)}>{t('Cancelar')}</button>
            <button
              type="button"
              className="btn danger"
              onClick={async () => {
                setEmergencyOpen(false);
                await act(() => api.emergency(reason, closeOnEmergency));
              }}
            >
              {t('Activar emergencia')}
            </button>
          </>
        }
      >
        <div className="banner danger">
          <Icon name="alert" size={15} />
          <div>{t('Bloquea nuevas entradas, cancela órdenes pendientes y registra el motivo en la consola de eventos.')}</div>
        </div>
        <div className="field">
          <label htmlFor={reasonId}>{t('Motivo de la intervención')}</label>
          <input id={reasonId} className="input" value={reason} onChange={(e) => setReason(e.target.value)} placeholder={t('Describe el motivo')} />
        </div>
        <label className="hstack" style={{ fontSize: 11.5, color: 'var(--text-2)' }}>
          <input type="checkbox" checked={closeOnEmergency} onChange={(e) => setCloseOnEmergency(e.target.checked)} />
          {t('Cerrar también la posición abierta')}
        </label>
      </Modal>
    </div>
  );
}
