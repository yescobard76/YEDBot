import React from 'react';
import type { Snapshot, Stats } from '../types';
import { Card, Empty, Metric, Pill } from './ui';
import { moneySigned, num, pct } from '../utils';
import { useI18n } from '../i18n';

/**
 * Tarjeta del paper con la configuración viva.
 *
 * La cifra sale del cálculo del servidor (`snapshot.paper_current`), que suma
 * solo operaciones cuyo `meta.config_sha256` coincide con el SHA-256 del archivo
 * de configuración vivo. Las 39 operaciones del perfil f520 y el informe forward
 * congelado del 1b981 (+4.883,88 y «Mantener manual 8765») no entran.
 */
const EMPTY_STATS = {
  trades: 0,
  net_profit: 0,
  profit_factor: 0,
  win_rate: 0,
  max_drawdown: 0,
} as Stats;

export function useCurrentPaper(snap: Snapshot | null) {
  const current = snap?.paper_current;
  return {
    stats: current?.stats ?? EMPTY_STATS,
    trades: Number(current?.trades ?? 0),
    configSha256: current?.config_sha256 ?? snap?.config_sha256 ?? null,
  };
}

export default function PaperCurrentCard({ snap }: { snap: Snapshot }) {
  const { t } = useI18n();
  const settings = (snap.settings || {}) as Record<string, any>;
  const strategy = settings.strategy || {};
  const risk = settings.risk || {};
  const execution = settings.execution || {};
  const running = snap.status === 'running';
  const { stats, trades, configSha256 } = useCurrentPaper(snap);

  const entryReference = strategy.retr33_enabled ? 'or_retracement' : strategy.entry_reference;
  const entryLabel = `${entryReference ?? '—'}/${strategy.entry_trigger ?? '—'}`;
  const configLabel = t('{qty} contratos · TP {tp} · {entry} · {fill}', {
    qty: num(Number(risk.max_contracts ?? 0), 0),
    tp: num(Number(strategy.tp_rr ?? 0), 1),
    entry: entryLabel,
    fill: execution.fill_model ?? '—',
  });
  const hashLabel = configSha256 ? `${configSha256.slice(0, 12)}…` : t('sin hash');

  return (
    <Card
      title={t('Paper actual')}
      sub={t('Operaciones cerradas del paper con la configuración viva')}
      actions={
        <Pill tone={running ? 'success' : 'muted'} dot>
          {running ? t('Motor en marcha') : t('Motor detenido')}
        </Pill>
      }
      className="validation-card"
    >
      <div className="validation-meta">
        <Pill tone="info">{t('Configuración viva · {hash}', { hash: hashLabel })}</Pill>
        <span className="muted">{configLabel}</span>
        <span className="muted">{t('Fuente: operaciones del paper con la misma configuración (SHA-256). El informe forward congelado no entra aquí.')}</span>
      </div>

      {trades === 0 && (
        <Empty
          title={t('Sin datos con la configuración actual')}
          text={t('Todavía no hay operaciones cerradas con esta configuración. Aparecerán aquí cuando el bot las cierre.')}
          icon="history"
        />
      )}

      {trades > 0 && (
        <div className="grid cols-4" style={{ marginBottom: 12 }}>
          <Metric
            label={t('Neto de la configuración')}
            value={moneySigned(Number(stats.net_profit || 0))}
            tone={Number(stats.net_profit) > 0 ? 'pos' : Number(stats.net_profit) < 0 ? 'neg' : 'neutral'}
            sub={t('{count} operaciones cerradas', { count: trades })}
          />
          <Metric
            label={t('Profit factor')}
            value={stats.profit_factor === null ? '∞' : num(Number(stats.profit_factor))}
            tone={
              stats.profit_factor === null
                ? Number(stats.net_profit) > 0
                  ? 'pos'
                  : 'neutral'
                : Number(stats.profit_factor) >= 1
                  ? 'pos'
                  : 'neg'
            }
            sub={t('{count} ganadoras', { count: Number(stats.wins || 0) })}
          />
          <Metric label={t('Aciertos')} value={pct(Number(stats.win_rate || 0), 1)} sub={t('{count} operaciones', { count: trades })} />
          <Metric
            label={t('Drawdown máximo')}
            value={moneySigned(-Number(stats.max_drawdown || 0))}
            tone="neg"
            sub={t('Solo esta configuración')}
          />
        </div>
      )}

      <div className="validation-note">
        <strong>{t('Solo entra la configuración viva:')}</strong>{' '}
        {t('se filtran las operaciones por su SHA-256')}{' '}
        (<code>{hashLabel}</code>) {t('y por la entrada')} <code>{entryLabel}</code>, TP{' '}
        <code>{num(Number(strategy.tp_rr ?? 0), 1)}</code>, {t('máximo')}{' '}
        <code>{num(Number(risk.max_contracts ?? 0), 0)}</code> {t('contratos y riesgo')}{' '}
        <code>{num(Number(risk.risk_per_trade_pct ?? 0), 1)} %</code>.{' '}
        {t('Las configuraciones anteriores no se suman. Si no hay operaciones, la tarjeta dice «Sin datos».')}
      </div>
    </Card>
  );
}
