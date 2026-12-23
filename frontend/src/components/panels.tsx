import React from 'react';
import { Icon } from '../icons';
import { Snapshot } from '../types';
import { dateTimeET, moneySigned, num, pct } from '../utils';
import { Card, Empty, Pill } from './ui';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';

export function PhaseList({ phases }: { phases: Snapshot['assessment']['phases'] }) {
  const { lang } = useI18n();
  return (
    <div className="phases" role="list">
      {phases.map((phase) => (
        <div className="phase" key={phase.key} role="listitem">
          <span className={`phase-icon ${phase.status}`}>
            {phase.status === 'confirmed' ? (
              <Icon name="check" size={11} strokeWidth={3} />
            ) : phase.status === 'rejected' ? (
              <Icon name="close" size={10} strokeWidth={3} />
            ) : phase.status === 'expired' ? (
              <Icon name="clock" size={10} />
            ) : phase.status === 'in_progress' ? (
              <span className="dot blue pulse" style={{ width: 5, height: 5 }} />
            ) : (
              <span style={{ width: 4, height: 4, borderRadius: 9, background: 'var(--phase-pending)', display: 'inline-block' }} />
            )}
          </span>
          <div className="phase-main">
            <div className="phase-top">
              <span className="phase-label">{translateServerMessage(phase.label, lang)}</span>
              <span className="phase-time">{phase.ts ? dateTimeET(phase.ts) : ''}</span>
            </div>
            <div className="phase-detail">{translateServerMessage(phase.detail, lang)}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function StrategyPanel({ snap }: { snap: Snapshot }) {
  const { lang, t } = useI18n();
  const a = snap.assessment;
  const reject = a.reject;
  return (
    <Card
      title={
        <>
          <Icon name="shield" size={14} /> {t('Estado de la estrategia')}
        </>
      }
      actions={<Pill tone={snap.status === 'running' ? 'success' : snap.status === 'paused' ? 'warn' : 'muted'} dot>{snap.status === 'running' ? t('Activa') : snap.status === 'paused' ? t('Pausada') : t('Detenida')}</Pill>}
      noBody
    >
      <PhaseList phases={a.phases} />
      {reject && (
        <div style={{ padding: '10px 12px' }}>
          <div className="banner warn">
            <Icon name="alert" size={14} />
            <div>{translateServerMessage(reject, lang)}</div>
          </div>
        </div>
      )}
      {a.signal && !snap.position && (
        <div style={{ padding: 12, borderTop: '1px solid var(--line-soft)' }}>
          <div className="section-title" style={{ marginTop: 0 }}>{t('Señal vigente')}</div>
          <div className={`pill ${a.signal.direction === 'long' ? 'success' : 'danger'}`}>
            {a.signal.direction === 'long' ? t('Larga') : t('Corta')} · {a.signal.signal_type}
          </div>
          <div className="kv" style={{ marginTop: 8 }}>
            <div className="kv-row"><span className="kv-label">{t('Entrada')}</span><span className="kv-value mono">{num(a.signal.entry_price)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Stop loss')}</span><span className="kv-value mono neg">{num(a.signal.stop)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Take profit')}</span><span className="kv-value mono pos">{num(a.signal.target)}</span></div>
          </div>
          <div className="phase-detail" style={{ marginTop: 8 }}>{translateServerMessage(a.signal.entry_reason, lang)}</div>
        </div>
      )}
    </Card>
  );
}

export function PositionPanel({ snap }: { snap: Snapshot }) {
  const { lang, t } = useI18n();
  const pos = snap.position;
  return (
    <Card
      title={
        <>
          <Icon name="trades" size={14} /> {t('Posición actual')}
        </>
      }
      actions={pos ? <Pill tone={pos.direction === 'long' ? 'success' : 'danger'} dot>{pos.direction === 'long' ? t('Larga') : t('Corta')}</Pill> : <Pill tone="muted">{t('Sin posición')}</Pill>}
    >
      {!pos ? (
        <Empty title={t('Sin posición abierta')} text={t('El bot abrirá una operación cuando se confirmen todas las fases.')} icon="trades" />
      ) : (
        <>
          <div className="hstack" style={{ justifyContent: 'space-between', marginBottom: 8 }}>
            <div>
              <div className="metric-label">{t('Instrumento')}</div>
              <div style={{ fontSize: 14, fontWeight: 700 }}>{pos.symbol} <span className="muted" style={{ fontWeight: 500 }}>· {t(pos.qty === 1 ? '{qty} contrato' : '{qty} contratos', { qty: pos.qty })}</span></div>
            </div>
            <div className="right">
              <div className="metric-label">{t('P&L no realizado')}</div>
              <div className={`metric-value sm ${pos.unrealized > 0 ? 'pos' : pos.unrealized < 0 ? 'neg' : ''}`}>{moneySigned(pos.unrealized)}</div>
              <div className="metric-sub" style={{ justifyContent: 'flex-end' }}>{pos.r_multiple >= 0 ? '+' : ''}{num(pos.r_multiple)} R</div>
            </div>
          </div>
          <div className="kv">
            <div className="kv-row"><span className="kv-label">{t('Entrada')}</span><span className="kv-value mono">{num(pos.entry_price)} · {dateTimeET(pos.entry_ts)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Precio actual')}</span><span className="kv-value mono">{num(pos.current_price)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Stop loss')}</span><span className="kv-value mono neg">{num(pos.stop)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Take profit')}</span><span className="kv-value mono pos">{num(pos.target)}</span></div>
            <div className="kv-row"><span className="kv-label">{t('Riesgo monetario')}</span><span className="kv-value mono">{num(pos.risk_amount)} USD</span></div>
            <div className="kv-row"><span className="kv-label">{t('Tipo de señal')}</span><span className="kv-value">{pos.signal_type}</span></div>
          </div>
          <div className="phase-detail" style={{ marginTop: 8 }}>{translateServerMessage(pos.entry_reason, lang)}</div>
        </>
      )}
    </Card>
  );
}

export function DaySnapshot({ snap }: { snap: Snapshot }) {
  const { t } = useI18n();
  const s = snap.day_stats;
  return (
    <Card title={t('Estadísticas del día')} actions={<span className="card-sub">{snap.session.date || '—'}</span>}>
      <div className="kv">
        <div className="kv-row"><span className="kv-label">{t('Operaciones')}</span><span className="kv-value">{s.trades}</span></div>
        <div className="kv-row"><span className="kv-label">{t('Ganadoras')}</span><span className="kv-value pos">{s.wins}</span></div>
        <div className="kv-row"><span className="kv-label">{t('Aciertos')}</span><span className="kv-value">{pct(s.win_rate, 1)}</span></div>
        <div className="kv-row"><span className="kv-label">{t('Profit factor')}</span><span className="kv-value">{s.trades === 0 ? '—' : s.profit_factor === null ? '∞' : num(s.profit_factor)}</span></div>
        <div className="kv-row"><span className="kv-label">{t('Beneficio neto')}</span><span className={`kv-value ${s.net_profit >= 0 ? 'pos' : 'neg'}`}>{moneySigned(s.net_profit)}</span></div>
        <div className="kv-row"><span className="kv-label">{t('Expectativa')}</span><span className={`kv-value ${s.expectancy >= 0 ? 'pos' : 'neg'}`}>{moneySigned(s.expectancy)}</span></div>
      </div>
    </Card>
  );
}
