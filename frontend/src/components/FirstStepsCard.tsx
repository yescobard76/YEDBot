import React, { useState } from 'react';
import { Icon } from '../icons';
import { navigateTo } from '../navigation';
import type { Snapshot } from '../types';
import { Card } from './ui';
import { useI18n } from '../i18n';
import styles from './FirstStepsCard.module.css';

export const FIRST_STEPS_STORAGE_KEY = 'yed.firstSteps.hidden';

type StepKey = 'datos' | 'bot' | 'operaciones';

interface Step {
  key: StepKey;
  title: string;
  hint: string;
  action: string;
  done: boolean;
  onAction: () => void;
}

function readHidden(): boolean {
  try {
    return window.localStorage.getItem(FIRST_STEPS_STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

export function firstStepsDone(snap: Snapshot): Record<StepKey, boolean> {
  const dataReady = snap.data?.kind === 'csv' || snap.data?.kind === 'live';
  const botStarted =
    Boolean(snap.has_run) ||
    snap.status === 'running' ||
    snap.status === 'paused' ||
    Boolean(snap.session?.date) ||
    (snap.stats?.trades ?? 0) > 0;
  const hasTrades = (snap.stats?.trades ?? 0) > 0 || (snap.recent_trades?.length ?? 0) > 0;
  return { datos: dataReady, bot: botStarted, operaciones: hasTrades };
}

export default function FirstStepsCard({
  snap,
  onGoToBot,
}: {
  snap: Snapshot;
  onGoToBot?: () => void;
}) {
  const { t } = useI18n();
  const [hidden, setHidden] = useState(readHidden);
  if (hidden) return null;

  const done = firstStepsDone(snap);
  const steps: Step[] = [
    {
      key: 'datos',
      title: t('Elige tus datos'),
      hint: t('Usa un CSV histórico o datos en vivo. El simulado es solo una demo.'),
      action: t('Elegir datos'),
      done: done.datos,
      onAction: () => navigateTo({ page: 'configuracion', mode: 'avanzado', section: 'avanzado' }),
    },
    {
      key: 'bot',
      title: t('Pon el bot a andar'),
      hint: t('Pulsa «Empezar» y el bot buscará operaciones por ti.'),
      action: t('Ir al bot'),
      done: done.bot,
      onAction: () => (onGoToBot ? onGoToBot() : navigateTo({ page: 'inicio' })),
    },
    {
      key: 'operaciones',
      title: t('Mira tus operaciones'),
      hint: t('Cuando cierre la primera, la verás en el historial.'),
      action: t('Ver historial'),
      done: done.operaciones,
      onAction: () => navigateTo({ page: 'historial' }),
    },
  ];
  const completed = steps.filter((step) => step.done).length;
  const allDone = completed === steps.length;

  const hide = () => {
    setHidden(true);
    try {
      window.localStorage.setItem(FIRST_STEPS_STORAGE_KEY, '1');
    } catch {
      /* almacenamiento no disponible: se oculta solo en esta sesión */
    }
  };

  return (
    <Card
      className={styles.card}
      title={t('Primeros pasos')}
      actions={
        <>
          {!allDone && (
            <span className={styles.progress}>
              {t('{done} de {total}', { done: completed, total: steps.length })}
            </span>
          )}
          <button type="button" className="btn ghost sm" onClick={hide}>
            {t('Ocultar')}
          </button>
        </>
      }
    >
      {!allDone && (
        <div
          className={styles.progressBar}
          role="progressbar"
          aria-label={t('Progreso de primeros pasos')}
          aria-valuemin={0}
          aria-valuemax={steps.length}
          aria-valuenow={completed}
        >
          <span style={{ width: `${(completed / steps.length) * 100}%` }} />
        </div>
      )}
      {allDone ? (
        <div className={styles.done}>
          <span className={styles.doneIcon} aria-hidden="true">
            <Icon name="check" size={16} />
          </span>
          <div>
            <strong>{t('¡Listo!')}</strong>
            <p className={styles.doneCopy}>
              {t('Ya elegiste tus datos, pusiste el bot a andar y tienes operaciones para ver.')}
            </p>
          </div>
        </div>
      ) : (
        <ol className={styles.steps} aria-label={t('Pasos para empezar')}>
          {steps.map((step, index) => (
            <li key={step.key} className={`${styles.step} ${step.done ? styles.stepDone : ''}`}>
              <span className={styles.marker} aria-hidden="true">
                {step.done ? <Icon name="check" size={13} strokeWidth={2.2} /> : index + 1}
              </span>
              <div className={styles.body}>
                <strong className={styles.title}>{step.title}</strong>
                {step.done ? (
                  <span className={styles.doneText}>{t('Listo')}</span>
                ) : (
                  <>
                    <p className={styles.hint}>{step.hint}</p>
                    <button type="button" className="btn sm" onClick={step.onAction}>
                      {step.action}
                    </button>
                  </>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
