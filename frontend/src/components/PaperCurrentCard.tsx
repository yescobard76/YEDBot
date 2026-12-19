import React from 'react';
import type { Snapshot, Stats } from '../types';
import { Card, Empty, Metric, Pill } from './ui';
import { moneySigned, num, pct } from '../utils';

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
  const settings = (snap.settings || {}) as Record<string, any>;
  const strategy = settings.strategy || {};
  const risk = settings.risk || {};
  const execution = settings.execution || {};
  const running = snap.status === 'running';
  const { stats, trades, configSha256 } = useCurrentPaper(snap);

  const entryLabel = `${strategy.entry_reference ?? '—'}/${strategy.entry_trigger ?? '—'}`;
  const configLabel = `${num(Number(risk.max_contracts ?? 0), 0)} contratos · TP ${num(
    Number(strategy.tp_rr ?? 0),
    1,
  )} · ${entryLabel} · ${execution.fill_model ?? '—'}`;
  const hashLabel = configSha256 ? `${configSha256.slice(0, 12)}…` : 'sin hash';

  return (
    <Card
      title="Paper actual"
      sub="Operaciones cerradas del paper con la configuración viva"
      actions={
        <Pill tone={running ? 'success' : 'muted'} dot>
          {running ? 'Motor en marcha' : 'Motor parado'}
        </Pill>
      }
      className="validation-card"
    >
      <div className="validation-meta">
        <Pill tone="info">Config viva · {hashLabel}</Pill>
        <span className="muted">{configLabel}</span>
        <span className="muted">Fuente: registro SQLite del paper, filtrado por el SHA-256 de la config viva. El informe forward congelado no alimenta esta tarjeta.</span>
      </div>

      {trades === 0 && (
        <Empty
          title="Sin datos con la config actual"
          text="No hay operaciones cerradas con este SHA de configuración. No se hereda ninguna cifra anterior."
          icon="history"
        />
      )}

      {trades > 0 && (
        <div className="grid cols-4" style={{ marginBottom: 12 }}>
          <Metric
            label="Neto de la config"
            value={moneySigned(Number(stats.net_profit || 0))}
            tone={Number(stats.net_profit) > 0 ? 'pos' : Number(stats.net_profit) < 0 ? 'neg' : 'neutral'}
            sub={`${trades} operaciones cerradas`}
          />
          <Metric
            label="Profit Factor"
            value={stats.profit_factor === null ? '∞' : num(Number(stats.profit_factor))}
            tone={stats.profit_factor !== null && Number(stats.profit_factor) >= 1 ? 'pos' : 'neg'}
            sub={`${Number(stats.wins || 0)} ganadoras`}
          />
          <Metric label="Win rate" value={pct(Number(stats.win_rate || 0), 1)} sub={`${trades} operaciones`} />
          <Metric
            label="Drawdown máximo"
            value={moneySigned(-Number(stats.max_drawdown || 0))}
            tone="neg"
            sub="Solo esta configuración"
          />
        </div>
      )}

      <div className="validation-note">
        <strong>Registro real:</strong> se filtran las operaciones por el SHA-256 de la config viva
        (<code>{hashLabel}</code>) y la entrada <code>{entryLabel}</code>, TP{' '}
        <code>{num(Number(strategy.tp_rr ?? 0), 1)}</code>, máximo{' '}
        <code>{num(Number(risk.max_contracts ?? 0), 0)}</code> contratos y riesgo{' '}
        <code>{num(Number(risk.risk_per_trade_pct ?? 0), 1)} %</code>. Las operaciones de
        configuraciones anteriores no se suman. Si no hay ninguna, la tarjeta dice «Sin datos».
      </div>
    </Card>
  );
}
