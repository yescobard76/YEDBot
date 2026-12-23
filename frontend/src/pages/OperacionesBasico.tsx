import React from 'react';
import { Icon } from '../icons';
import { useApp } from '../store';
import { useUIMode } from '../mode';
import { Card, Metric, Pill } from '../components/ui';
import BrokerCard from '../components/BrokerCard';
import PositionCalculatorCard from '../components/PositionCalculatorCard';
import PriceAlertsCard from '../components/PriceAlertsCard';
import SimpleTradeRow from '../components/SimpleTradeRow';
import { moneySigned, num, pct } from '../utils';
import { useI18n } from '../i18n';
import { sameTrades, useStableValue } from '../hooks';

export default function OperacionesBasico() {
  const { snap } = useApp();
  const { setMode } = useUIMode();
  const { t } = useI18n();
  const recentTrades = useStableValue(snap?.recent_trades ?? [], sameTrades);
  if (!snap) return null;

  const { position, risk, session } = snap;
  const restantes = Math.max(0, risk.max_trades_per_day - risk.trades_today);

  return (
    <div className="basic">
      <div className="basic-head">
        <div>
          <span className="basic-kicker">{t('Modo básico')}</span>
          <h1 className="page-title">{t('Operaciones')}</h1>
          <p className="page-sub">{t('Lo que el bot tiene abierto y lo que ha cerrado, sin tecnicismos.')}</p>
        </div>
        <button type="button" className="btn ghost sm" onClick={() => setMode('avanzado')}>
          {t('Ver controles completos')}
        </button>
      </div>

      <section className={`basic-hero ${position ? 'success' : 'muted'}`} aria-label={t('Estado de las operaciones')}>
        <div className="basic-hero-main">
          <span className={`basic-hero-dot ${position ? 'on' : ''}`} />
          <div>
            <h2>
              {position
                ? t('{qty} {contracts} de {side}', {
                    qty: position.qty,
                    contracts: t(position.qty === 1 ? 'contrato' : 'contratos'),
                    side: position.direction === 'long' ? t('compra') : t('venta'),
                  })
                : t('Ahora mismo no hay ninguna operación abierta')}
            </h2>
            <p>
              {position
                ? t('Entró en {entry} y ahora vale {current}. {trend} {pnl} ({r} R).', {
                    entry: num(position.entry_price),
                    current: num(position.current_price),
                    trend: position.unrealized >= 0 ? t('Va ganando') : t('Va perdiendo'),
                    pnl: moneySigned(position.unrealized),
                    r: num(position.r_multiple),
                  })
                : t('El bot solo abre una operación cuando se cumplen todas sus condiciones. Si no, se queda mirando.')}
            </p>
          </div>
        </div>
        <div className="basic-hero-tags">
          <Pill tone={position ? 'success' : 'muted'} dot>
            {position ? t('Operación abierta') : t('Sin exposición')}
          </Pill>
          <Pill tone="info">{snap.mode === 'live' ? t('Dinero real') : t('Simulado')}</Pill>
        </div>
      </section>

      {position && (
        <Card title={t('Los números de esta operación')} actions={<Icon name="trades" size={14} />}>
          <div className="basic-position-grid">
            <div>
              <span className="metric-label">{t('Cantidad')}</span>
              <strong>{t(position.qty === 1 ? '{qty} contrato' : '{qty} contratos', { qty: position.qty })}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Precio de entrada')}</span>
              <strong className="mono">{num(position.entry_price)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Precio actual')}</span>
              <strong className="mono">{num(position.current_price)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Ganancia / pérdida')}</span>
              <strong className={position.unrealized >= 0 ? 'pos' : 'neg'}>{moneySigned(position.unrealized)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Si llega a')}</span>
              <strong className="mono neg">{num(position.stop)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Objetivo')}</span>
              <strong className="mono pos">{num(position.target)}</strong>
            </div>
          </div>
          <div className="basic-note">
            <Icon name="shield" size={13} />
            <span>
              {t('No tienes que hacer nada: el bot cierra solo al tocar el stop, al llegar al objetivo o al terminar la sesión ({time} ET).', { time: session.close_time })}
            </span>
          </div>
        </Card>
      )}

      <div className="grid cols-3">
        <Card bodyClass="tight">
          <Metric
            label={t('Operaciones hoy')}
            value={t('{done} de {total}', { done: risk.trades_today, total: risk.max_trades_per_day })}
            sub={t('Quedan {count} como máximo', { count: restantes })}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('Resultado de hoy')}
            value={moneySigned(risk.daily_pnl)}
            tone={risk.daily_pnl > 0 ? 'pos' : risk.daily_pnl < 0 ? 'neg' : 'neutral'}
            sub={pct(risk.daily_pnl_pct, 2, true)}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('Límite de pérdida diaria')}
            value={`$${num(risk.daily_loss_limit, 0)}`}
            tone="neutral"
            sub={t('Si se alcanza, el bot deja de operar ese día')}
          />
        </Card>
      </div>

      <BrokerCard />

      <PositionCalculatorCard snap={snap} />

      <PriceAlertsCard />

      <Card
        title={t('Últimas operaciones cerradas')}
        actions={<span className="card-sub">{t('{count} recientes', { count: recentTrades.length })}</span>}
        noBody
      >
        {recentTrades.length ? (
          <div className="trade-list">
            {recentTrades.slice(0, 8).map((trade) => (
              <SimpleTradeRow key={trade.id} trade={trade} withYear />
            ))}
          </div>
        ) : (
          <div className="basic-empty">
            <Icon name="history" size={20} />
            <strong>{t('Todavía no hay operaciones cerradas')}</strong>
            <span>{t('Cuando el bot cierre la primera, la verás aquí en una línea.')}</span>
          </div>
        )}
      </Card>

      <div className="basic-cta">
        <div>
          <strong>{t('¿Necesitas cerrar una posición o parar el bot a mano?')}</strong>
          <span>{t('Los botones de cierre, cancelación y parada de emergencia están en el modo avanzado.')}</span>
        </div>
        <button type="button" className="btn primary" onClick={() => setMode('avanzado')}>
          <Icon name="config" size={14} /> {t('Abrir controles')}
        </button>
      </div>
    </div>
  );
}
