import React, { useState } from 'react';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import type { PaperGoalInfo } from '../types';
import { moneySigned, num, pct } from '../utils';
import { Card, Metric, Pill } from './ui';
import styles from './AnalyticsCard.module.css';
import {
  paperGoalCount,
  paperGoalDependenceLine,
  paperGoalDrawdownLine,
  paperGoalEdgeLine,
  paperGoalEdgeTLine,
  paperGoalExpectancyLine,
  paperGoalHint,
  paperGoalHoldLine,
  paperGoalLine,
  paperGoalNeedLine,
  paperGoalPassChanceLine,
  paperGoalPaceLine,
  paperGoalPfLabel,
  paperGoalProgress,
  paperGoalRecoveryLine,
  paperGoalRule,
  paperGoalStatus,
  paperGoalStreaksLine,
  paperGoalSummaryText,
} from '../paperGoal';

export default function PaperGoalCard({
  goal,
  loading = false,
}: {
  goal: PaperGoalInfo | null;
  loading?: boolean;
}) {
  const { t } = useI18n();
  const [copied, setCopied] = useState(false);

  if (!goal) {
    return (
      <Card
        title={
          <>
            <Icon name="shield" size={14} /> {t('Prueba en papel')}
          </>
        }
        sub={t('Cuánto falta para saber si la ganancia es de verdad o es suerte.')}
      >
        <p className={styles.hint}>
          {loading ? t('Cargando…') : t('Sin datos de prueba en papel todavía.')}
        </p>
      </Card>
    );
  }

  const status = paperGoalStatus(goal);
  const progress = paperGoalProgress(goal);
  const tone =
    status.key === 'passed'
      ? 'success'
      : status.key === 'on_track'
        ? 'info'
        : status.key === 'below'
          ? 'warn'
          : 'muted';
  const fill =
    status.key === 'passed'
      ? styles.fillSuccess
      : status.key === 'on_track'
        ? styles.fillInfo
        : status.key === 'below'
          ? styles.fillWarn
          : styles.fillNeutral;
  const lines = [
    paperGoalNeedLine(goal, t),
    paperGoalPassChanceLine(goal, t),
    paperGoalEdgeTLine(goal, t),
    paperGoalDependenceLine(goal, t),
    paperGoalStreaksLine(goal, t),
    paperGoalDrawdownLine(goal, t),
    paperGoalRecoveryLine(goal, t),
    paperGoalPaceLine(goal, Date.now(), t),
    paperGoalHoldLine(goal, t),
  ].filter((line): line is string => Boolean(line));

  const copy = async () => {
    const text = paperGoalSummaryText(goal, t);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard not available */
    }
  };

  return (
    <Card
      title={
        <>
          <Icon name="shield" size={14} /> {t('Prueba en papel')}
        </>
      }
      sub={t('Cuánto falta para saber si la ganancia es de verdad o es suerte.')}
      actions={
        <Pill tone={tone} dot>
          {t(status.word)}
        </Pill>
      }
    >
      <div className={styles.goalHead}>
        <div>
          <div className={styles.goalCount}>{paperGoalCount(goal, t)}</div>
          <div className={styles.goalLine}>{paperGoalLine(goal, t)}</div>
        </div>
        <div className={styles.goalPf}>
          <span className={styles.statLabel}>{t('Profit factor')}</span>
          <span className={`${styles.statValue} ${goal.on_track ? 'pos' : 'neg'}`}>
            {paperGoalPfLabel(goal, t)}
          </span>
          <span className={styles.statSub}>
            {t('Meta: más de {target}', { target: goal.target_pf })}
          </span>
        </div>
      </div>
      <div
        className={styles.track}
        role="progressbar"
        aria-label={t('Progreso de la prueba en papel')}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(progress.pct)}
      >
        <div className={`${styles.fill} ${fill}`} style={{ width: `${progress.pct}%` }} />
      </div>
      <div className={styles.goalMetrics}>
        <Metric label={t('Operaciones')} value={`${goal.trades} / ${goal.target_trades}`} />
        <Metric
          label={t('Aciertos')}
          value={pct(goal.win_rate * 100, 1)}
          sub={t('{wins}G / {losses}P', { wins: goal.wins, losses: goal.losses })}
        />
        <Metric label={t('Media R')} value={num(goal.avg_r)} tone={goal.avg_r >= 0 ? 'pos' : 'neg'} />
        <Metric
          label={t('Neto')}
          value={moneySigned(goal.net)}
          tone={goal.net >= 0 ? 'pos' : 'neg'}
        />
      </div>
      <ul className={styles.lines}>
        <li>{paperGoalEdgeLine(goal, t)}</li>
        <li>{paperGoalExpectancyLine(goal, t)}</li>
        {lines.map((line, index) => (
          <li key={index}>{line}</li>
        ))}
      </ul>
      <div className={styles.goalFoot}>
        <span className={styles.hint}>{paperGoalHint(goal, t)}</span>
        <button type="button" className="btn ghost sm" onClick={copy}>
          {copied ? t('Copiado') : t('Copiar resumen')}
        </button>
      </div>
      <p className={styles.hint}>{paperGoalRule(goal, t)}</p>
    </Card>
  );
}
