import React, { useEffect, useId, useRef, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import type { MonteCarloResponse, Snapshot } from '../types';
import { money, moneySigned, num, pct } from '../utils';
import { Card } from './ui';
import styles from './MonteCarloCard.module.css';

export interface MonteCarloDefaults {
  risk_per_trade: number;
  max_loss: number;
  profit_target: number;
  horizon_sessions: number;
  simulations: number;
}

const MAX_HORIZON = 250;
const MAX_SIMULATIONS = 20_000;
const DEFAULT_HORIZON = 60;
const DEFAULT_SIMULATIONS = 2000;

type Problem = 'amounts' | 'horizon' | 'simulations';

const PROBLEM_TEXT: Record<Problem, string> = {
  amounts: 'Escribe números positivos en riesgo, pérdida máxima y objetivo.',
  horizon: 'Las sesiones deben ser un número entero entre 1 y 250.',
  simulations: 'Las simulaciones deben ser un número entero entre 1 y 20000.',
};

interface FormState {
  risk: string;
  maxLoss: string;
  target: string;
  horizon: string;
  simulations: string;
}

function round2(value: number): number {
  return Math.round(value * 100) / 100;
}

export function monteCarloDefaults(snap?: Snapshot | null): MonteCarloDefaults {
  const settings = (snap?.settings ?? {}) as Record<string, any>;
  const riskCfg = (settings.risk ?? {}) as Record<string, any>;
  const propCfg = (settings.prop ?? {}) as Record<string, any>;
  const riskState = (snap?.risk ?? {}) as Record<string, any>;
  const initial = Number(riskCfg.initial_capital ?? riskState.initial_capital ?? 25_000);
  const riskPct = Number(riskCfg.risk_per_trade_pct ?? riskState.risk_per_trade_pct ?? 1);
  const riskPerTrade = round2((initial * riskPct) / 100) || 250;
  const dailyLimit = Number(riskState.daily_loss_limit ?? 0);
  const propMaxLoss = propCfg.enabled ? Number(propCfg.max_loss ?? 0) : 0;
  const propTarget = propCfg.enabled ? Number(propCfg.profit_target ?? 0) : 0;
  const maxLoss =
    propMaxLoss > 0
      ? round2(propMaxLoss)
      : dailyLimit > 0
        ? round2(dailyLimit)
        : round2(riskPerTrade * 2);
  const profitTarget = propTarget > 0 ? round2(propTarget) : round2(maxLoss * 2);
  return {
    risk_per_trade: riskPerTrade,
    max_loss: maxLoss,
    profit_target: profitTarget,
    horizon_sessions: DEFAULT_HORIZON,
    simulations: DEFAULT_SIMULATIONS,
  };
}

function initialForm(defaults: MonteCarloDefaults): FormState {
  return {
    risk: String(defaults.risk_per_trade),
    maxLoss: String(defaults.max_loss),
    target: String(defaults.profit_target),
    horizon: String(defaults.horizon_sessions),
    simulations: String(defaults.simulations),
  };
}

function validate(
  risk: number,
  maxLoss: number,
  target: number,
  horizon: number,
  simulations: number,
): Problem | null {
  if (![risk, maxLoss, target].every((value) => Number.isFinite(value) && value > 0)) {
    return 'amounts';
  }
  if (!Number.isInteger(horizon) || horizon < 1 || horizon > MAX_HORIZON) return 'horizon';
  if (!Number.isInteger(simulations) || simulations < 1 || simulations > MAX_SIMULATIONS) {
    return 'simulations';
  }
  return null;
}

function Probability({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: 'danger' | 'success' | 'neutral';
}) {
  const percent = Math.max(0, Math.min(100, value * 100));
  const fill =
    tone === 'danger'
      ? styles.fillDanger
      : tone === 'success'
        ? styles.fillSuccess
        : styles.fillNeutral;
  const valueTone = tone === 'danger' ? 'neg' : tone === 'success' ? 'pos' : 'neutral';
  return (
    <div className={styles.prob}>
      <div className={styles.probHead}>
        <span className={styles.probLabel}>{label}</span>
        <span className={`${styles.probValue} ${valueTone}`}>{pct(percent, 1)}</span>
      </div>
      <div
        className={styles.track}
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(percent * 10) / 10}
        aria-valuetext={pct(percent, 1)}
      >
        <div className={`${styles.fill} ${fill}`} style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

function Stat({
  label,
  value,
  sub,
  tone,
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  tone?: 'pos' | 'neg';
}) {
  return (
    <div className={styles.stat}>
      <span className={styles.statLabel}>{label}</span>
      <span className={`${styles.statValue} ${tone || ''}`}>{value}</span>
      {sub !== undefined && <span className={styles.statSub}>{sub}</span>}
    </div>
  );
}

export default function MonteCarloCard({
  snap,
  period,
}: {
  snap?: Snapshot | null;
  period?: string;
}) {
  const { lang, t } = useI18n();
  const uid = useId();
  const [form, setForm] = useState<FormState>(() => initialForm(monteCarloDefaults(snap)));
  const [result, setResult] = useState<MonteCarloResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const previousPeriod = useRef(period);

  useEffect(() => {
    if (previousPeriod.current === period) return;
    previousPeriod.current = period;
    setResult(null);
    setError(null);
  }, [period]);

  const update =
    (key: keyof FormState) => (event: React.ChangeEvent<HTMLInputElement>) => {
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [key]: value }));
    };

  const run = async () => {
    const risk = Number(form.risk);
    const maxLoss = Number(form.maxLoss);
    const target = Number(form.target);
    const horizon = Number(form.horizon);
    const simulations = Number(form.simulations);
    const problem = validate(risk, maxLoss, target, horizon, simulations);
    if (problem) {
      setResult(null);
      setError(t(PROBLEM_TEXT[problem]));
      return;
    }
    setRunning(true);
    setError(null);
    try {
      const response = await api.monteCarlo({
        risk_per_trade: risk,
        max_loss: maxLoss,
        profit_target: target,
        horizon_sessions: horizon,
        simulations,
        period: period && period !== 'all' ? period : undefined,
      });
      setResult(response);
    } catch (e: any) {
      setResult(null);
      setError(e?.message || t('No se pudo ejecutar la simulación.'));
    } finally {
      setRunning(false);
    }
  };

  const ids = {
    risk: `mc-risk-${uid}`,
    maxLoss: `mc-loss-${uid}`,
    target: `mc-target-${uid}`,
    horizon: `mc-horizon-${uid}`,
    simulations: `mc-sims-${uid}`,
  };

  return (
    <Card
      title={
        <>
          <Icon name="refresh" size={14} /> Monte Carlo
        </>
      }
      sub={t('Simulación de riesgo con tus operaciones cerradas.')}
      actions={
        result ? (
          <span className="card-sub">
            {t('{sessions} sesiones · {trades} operaciones', {
              sessions: result.sessions,
              trades: result.trades,
            })}
          </span>
        ) : undefined
      }
    >
      <p className={styles.explain}>
        {t('Mezcla tus operaciones al azar en bloques de 20 sesiones. Es una estimación, no una promesa.')}
      </p>
      <div className={styles.form}>
        <div className="field">
          <label htmlFor={ids.risk}>{t('Riesgo por operación ($)')}</label>
          <input
            id={ids.risk}
            className="input"
            type="number"
            min={1}
            step={1}
            inputMode="decimal"
            value={form.risk}
            onChange={update('risk')}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.maxLoss}>{t('Pérdida máxima ($)')}</label>
          <input
            id={ids.maxLoss}
            className="input"
            type="number"
            min={1}
            step={1}
            inputMode="decimal"
            value={form.maxLoss}
            onChange={update('maxLoss')}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.target}>{t('Objetivo de ganancia ($)')}</label>
          <input
            id={ids.target}
            className="input"
            type="number"
            min={1}
            step={1}
            inputMode="decimal"
            value={form.target}
            onChange={update('target')}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.horizon}>{t('Sesiones (horizonte)')}</label>
          <input
            id={ids.horizon}
            className="input"
            type="number"
            min={1}
            max={MAX_HORIZON}
            step={1}
            inputMode="numeric"
            value={form.horizon}
            onChange={update('horizon')}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.simulations}>{t('Simulaciones')}</label>
          <input
            id={ids.simulations}
            className="input"
            type="number"
            min={1}
            max={MAX_SIMULATIONS}
            step={100}
            inputMode="numeric"
            value={form.simulations}
            onChange={update('simulations')}
          />
        </div>
        <button
          type="button"
          className={`btn primary ${styles.submit}`}
          disabled={running}
          onClick={run}
        >
          {running ? (
            <span className="spinner" style={{ width: 14, height: 14 }} />
          ) : (
            <Icon name="play" size={12} />
          )}
          {running ? t('Simulando…') : t('Simular')}
        </button>
      </div>

      {error && (
        <div className={`banner danger ${styles.error}`} role="alert">
          <Icon name="alert" size={14} />
          <div>{translateServerMessage(error, lang)}</div>
        </div>
      )}

      {!result && !running && !error && (
        <p className={styles.hint}>
          {t('Pulsa Simular para ver la probabilidad de tocar la pérdida máxima, llegar al objetivo o quedarte en medio.')}
        </p>
      )}

      {result && (
        <div className={styles.result} role="status" aria-live="polite">
          <div
            className={styles.probabilities}
            role="group"
            aria-label={t('Probabilidades')}
          >
            <Probability
              label={t('Toca la pérdida máxima')}
              value={result.p_max_loss}
              tone="danger"
            />
            <Probability
              label={t('Llega al objetivo')}
              value={result.p_target}
              tone="success"
            />
            <Probability
              label={t('Se queda en medio')}
              value={result.p_neither}
              tone="neutral"
            />
          </div>
          <div className={styles.metrics}>
            <Stat
              label={t('Drawdown máximo esperado')}
              value={money(-result.expected_max_drawdown)}
              tone="neg"
              sub={t('{r} R', { r: num(result.expected_max_drawdown_r) })}
            />
            <Stat
              label={t('Drawdown P95')}
              value={money(-result.p95_max_drawdown)}
              tone="neg"
              sub={t('Peor caso {value}', { value: money(-result.worst_max_drawdown) })}
            />
            <Stat
              label={t('P&L final esperado')}
              value={moneySigned(result.expected_final_pnl)}
              tone={result.expected_final_pnl >= 0 ? 'pos' : 'neg'}
            />
            <Stat
              label={t('Operaciones medias')}
              value={num(result.mean_trades, 1)}
              sub={t('Por simulación')}
            />
          </div>
          <p className={styles.note}>
            {t('Con riesgo {risk}, pérdida máxima {loss} y objetivo {target}.', {
              risk: money(result.risk_per_trade),
              loss: money(result.max_loss),
              target: money(result.profit_target),
            })}{' '}
            {t(
              'Cada simulación recorre {horizon} sesiones. Usa {sessions} sesiones y {trades} operaciones reales en bloques de {block}.',
              {
                horizon: result.horizon_sessions,
                sessions: result.sessions,
                trades: result.trades,
                block: result.block_sessions,
              },
            )}
          </p>
        </div>
      )}
    </Card>
  );
}
