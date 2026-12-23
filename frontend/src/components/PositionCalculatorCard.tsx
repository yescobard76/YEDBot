import React, { useId, useState } from 'react';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import type { Snapshot } from '../types';
import { money, num } from '../utils';
import { Card } from './ui';
import styles from './PositionCalculatorCard.module.css';

export const MNQ_POINT_VALUE = 2;
export const DEFAULT_STOP_POINTS = 50;
export const DEFAULT_CAPITAL = 25_000;
export const DEFAULT_RISK_PCT = 1;

export interface PositionCalculatorDefaults {
  capital: number;
  riskPct: number;
  stopPoints: number;
}

export interface PositionCalculation {
  contracts: number;
  riskDollars: number;
  valuePerPoint: number;
  riskBudget: number;
}

export type PositionInputProblem = 'numbers' | 'risk';

const PROBLEM_TEXT: Record<PositionInputProblem, string> = {
  numbers: 'Escribe números positivos en capital, riesgo y stop.',
  risk: 'El riesgo por operación no puede pasar de 100%.',
};

function firstPositive(...values: unknown[]): number | null {
  for (const value of values) {
    const parsed = Number(value);
    if (Number.isFinite(parsed) && parsed > 0) return parsed;
  }
  return null;
}

function round2(value: number): number {
  return Math.round(value * 100) / 100;
}

export function positionCalculatorDefaults(snap?: Snapshot | null): PositionCalculatorDefaults {
  const settings = (snap?.settings ?? {}) as Record<string, any>;
  const riskCfg = (settings.risk ?? {}) as Record<string, any>;
  const riskState = (snap?.risk ?? {}) as Record<string, any>;
  return {
    capital: firstPositive(riskCfg.initial_capital, riskState.initial_capital) ?? DEFAULT_CAPITAL,
    riskPct: firstPositive(riskCfg.risk_per_trade_pct, riskState.risk_per_trade_pct) ?? DEFAULT_RISK_PCT,
    stopPoints: DEFAULT_STOP_POINTS,
  };
}

export function positionInputProblem(
  capital: number,
  riskPct: number,
  stopPoints: number,
): PositionInputProblem | null {
  if (![capital, riskPct, stopPoints].every((value) => Number.isFinite(value) && value > 0)) {
    return 'numbers';
  }
  if (riskPct > 100) return 'risk';
  return null;
}

export function calculatePosition(
  capital: number,
  riskPct: number,
  stopPoints: number,
  pointValue = MNQ_POINT_VALUE,
): PositionCalculation | null {
  if (positionInputProblem(capital, riskPct, stopPoints)) return null;
  if (!Number.isFinite(pointValue) || pointValue <= 0) return null;
  const riskBudget = (capital * riskPct) / 100;
  const riskPerContract = stopPoints * pointValue;
  const contracts = Math.floor(riskBudget / riskPerContract + 1e-9);
  return {
    contracts,
    riskDollars: round2(contracts * riskPerContract),
    valuePerPoint: round2(contracts * pointValue),
    riskBudget: round2(riskBudget),
  };
}

function parseInput(raw: string): number {
  const trimmed = raw.trim();
  return trimmed === '' ? Number.NaN : Number(trimmed);
}

interface FormState {
  capital: string;
  riskPct: string;
  stopPoints: string;
}

function initialForm(defaults: PositionCalculatorDefaults): FormState {
  return {
    capital: String(defaults.capital),
    riskPct: String(defaults.riskPct),
    stopPoints: String(defaults.stopPoints),
  };
}

export default function PositionCalculatorCard({ snap }: { snap?: Snapshot | null }) {
  const { t } = useI18n();
  const uid = useId();
  const [form, setForm] = useState<FormState>(() => initialForm(positionCalculatorDefaults(snap)));

  const capital = parseInput(form.capital);
  const riskPct = parseInput(form.riskPct);
  const stopPoints = parseInput(form.stopPoints);
  const problem = positionInputProblem(capital, riskPct, stopPoints);
  const result = problem ? null : calculatePosition(capital, riskPct, stopPoints);
  const zero = !problem && result !== null && result.contracts === 0;

  const capitalInvalid = !Number.isFinite(capital) || capital <= 0;
  const riskInvalid = !Number.isFinite(riskPct) || riskPct <= 0 || riskPct > 100;
  const stopInvalid = !Number.isFinite(stopPoints) || stopPoints <= 0;

  const update =
    (key: keyof FormState) => (event: React.ChangeEvent<HTMLInputElement>) => {
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [key]: value }));
    };

  const ids = {
    capital: `calc-capital-${uid}`,
    risk: `calc-risk-${uid}`,
    stop: `calc-stop-${uid}`,
    error: `calc-error-${uid}`,
  };

  return (
    <Card
      title={
        <>
          <Icon name="calculator" size={14} /> {t('Calculadora de posición')}
        </>
      }
      sub={t('Para operar a mano: cuántos contratos MNQ usar según tu capital y tu stop.')}
      className={styles.card}
    >
      <div className={styles.form}>
        <div className="field">
          <label htmlFor={ids.capital}>{t('Capital ($)')}</label>
          <input
            id={ids.capital}
            className="input"
            type="number"
            min={1}
            step={100}
            inputMode="decimal"
            value={form.capital}
            onChange={update('capital')}
            aria-invalid={capitalInvalid || undefined}
            aria-describedby={problem ? ids.error : undefined}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.risk}>{t('Riesgo por operación (%)')}</label>
          <input
            id={ids.risk}
            className="input"
            type="number"
            min={0.1}
            max={100}
            step={0.1}
            inputMode="decimal"
            value={form.riskPct}
            onChange={update('riskPct')}
            aria-invalid={riskInvalid || undefined}
            aria-describedby={problem ? ids.error : undefined}
          />
        </div>
        <div className="field">
          <label htmlFor={ids.stop}>{t('Distancia al stop (puntos)')}</label>
          <input
            id={ids.stop}
            className="input"
            type="number"
            min={0.25}
            step={0.25}
            inputMode="decimal"
            value={form.stopPoints}
            onChange={update('stopPoints')}
            aria-invalid={stopInvalid || undefined}
            aria-describedby={problem ? ids.error : undefined}
          />
        </div>
      </div>

      <p className={styles.formula}>{t('Cálculo: capital × riesgo % ÷ (puntos de stop × $2).')}</p>

      {problem && (
        <div className={`banner danger ${styles.message}`} role="alert" id={ids.error}>
          <Icon name="alert" size={14} />
          <div>{t(PROBLEM_TEXT[problem])}</div>
        </div>
      )}

      {zero && (
        <div className={`banner warn ${styles.message}`} role="status">
          <Icon name="alert" size={14} />
          <div>{t('Con esos datos no sale ni 1 contrato. Prueba con menos distancia al stop o más riesgo.')}</div>
        </div>
      )}

      {result && !zero && (
        <div className={styles.results} role="status" aria-live="polite">
          <div className={styles.stat}>
            <span className={styles.statLabel}>{t('Contratos sugeridos')}</span>
            <span className={`${styles.statValue} ${styles.statHighlight}`}>{num(result.contracts, 0)}</span>
            <span className={styles.statSub}>{t('Redondeado hacia abajo')}</span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statLabel}>{t('Riesgo en $')}</span>
            <span className={styles.statValue}>{money(result.riskDollars)}</span>
            <span className={styles.statSub}>
              {t('Tu límite: {amount}', { amount: money(result.riskBudget) })}
            </span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statLabel}>{t('Valor por punto')}</span>
            <span className={styles.statValue}>{money(result.valuePerPoint)}</span>
            <span className={styles.statSub}>{t('$2 por contrato')}</span>
          </div>
        </div>
      )}

      <div className="basic-note">
        <Icon name="shield" size={13} />
        <span>
          {t('El bot calcula el tamaño solo con tu configuración. Esta calculadora es para operar a mano.')}
        </span>
      </div>
    </Card>
  );
}
