import React, { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { useI18n } from '../i18n';
import { Icon } from '../icons';
import {
  runStatusLabel,
  runStatusTone,
  shouldAutoRun,
  statusLabel,
  statusTone,
  trustedSlices,
} from '../labLogic';
import type { LabIdeasResponse, LabSlicesResponse, Snapshot } from '../types';
import { dateTimeET, num } from '../utils';
import { Card, Pill } from './ui';
import styles from './LabCard.module.css';

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function LabCard({ snap }: { snap: Snapshot }) {
  const { lang, t } = useI18n();
  const [data, setData] = useState<LabIdeasResponse | null>(null);
  const [slices, setSlices] = useState<LabSlicesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [testingId, setTestingId] = useState<number | null>(null);
  const [error, setError] = useState('');
  const autoTried = useRef(false);
  const simulated = snap.data?.quality === 'simulated';

  useEffect(() => {
    let alive = true;
    const boot = async () => {
      try {
        const [ideasRes, slicesRes] = await Promise.all([api.labIdeas(), api.labSlices()]);
        if (!alive) return;
        setData(ideasRes);
        setSlices(slicesRes);
        setLoading(false);
        if (!autoTried.current && shouldAutoRun(ideasRes, Date.now(), simulated)) {
          autoTried.current = true;
          setRunning(true);
          try {
            const runRes = await api.labRun();
            if (!alive) return;
            if (!runRes.ok) setError(runRes.message);
            const refreshed = await api.labIdeas();
            if (alive) setData(refreshed);
          } catch (err) {
            if (alive) setError(errorText(err));
          } finally {
            if (alive) setRunning(false);
          }
        }
      } catch (err) {
        if (!alive) return;
        setError(errorText(err));
        setLoading(false);
      }
    };
    void boot();
    return () => {
      alive = false;
    };
  }, [simulated]);

  const runNow = async () => {
    setRunning(true);
    setError('');
    try {
      const res = await api.labRun();
      if (!res.ok) setError(res.message);
      const refreshed = await api.labIdeas();
      setData(refreshed);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setRunning(false);
    }
  };

  const testIdea = async (ideaId: number) => {
    setTestingId(ideaId);
    setError('');
    try {
      const res = await api.labTestIdea(ideaId);
      if (!res.ok) setError(res.message);
      const refreshed = await api.labIdeas();
      setData(refreshed);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setTestingId(null);
    }
  };

  const lastRun = data?.last_run ?? null;
  const lastAttempt = data?.last_attempt ?? null;
  const runStatus = lastRun?.status ?? lastAttempt?.status ?? null;
  const llm = data?.llm ?? null;
  const activeIdeas = (data?.items ?? []).filter((idea) => idea.status !== 'rejected');
  const learned = data?.learned ?? [];
  const flatSlices = trustedSlices(slices, lang);

  return (
    <Card
      title={
        <>
          <Icon name="stats" size={14} /> {t('Laboratorio')}
        </>
      }
      sub={t('El agente lee las tajadas y propone cambios; el gate los prueba en W1-W6.')}
      actions={
        <>
          {data && (
            <Pill tone={runStatusTone(runStatus)}>{t(runStatusLabel(runStatus))}</Pill>
          )}
          <button type="button" className="btn sm" onClick={runNow} disabled={running}>
            {running ? t('Probando…') : t('Probar ahora')}
          </button>
        </>
      }
    >
      {error && (
        <div className={styles.error} role="alert">
          {error}
        </div>
      )}
      {loading ? (
        <p className={styles.loading}>{t('Cargando laboratorio…')}</p>
      ) : (
        <div className={styles.grid}>
          <div className={styles.brief}>
            <div className={styles.runHead}>
              <span className={styles.runLabel}>{t('Última corrida')}</span>
              <span className={styles.runValue}>
                {lastRun ? dateTimeET(lastRun.at) : t('Todavía no hay corridas')}
              </span>
            </div>
            {lastRun && <p className={styles.runMessage}>{lastRun.message}</p>}
            {llm && (
              <div className={styles.meta}>
                <span>{t('Modelo {model}', { model: llm.model })}</span>
                <span>{t('Costo {cost}', { cost: llm.cost })}</span>
                <span>{llm.configured ? t('Ruta gratis lista') : t('Ruta apagada')}</span>
              </div>
            )}
            {simulated && <p className={styles.rule}>{t('El agente no corre con datos simulados.')}</p>}
            <p className={styles.rule}>
              {t('El agente no calcula números, no toca código ni riesgo, no abre el holdout y no hace merge.')}
            </p>
            <div className={styles.slices}>
              <div className={styles.subhead}>{t('Tajadas con datos')}</div>
              {flatSlices.length === 0 ? (
                <p className={styles.empty}>{t('No hay tajadas con 20 operaciones o más.')}</p>
              ) : (
                <ul className={styles.sliceList}>
                  {flatSlices.slice(0, 6).map((group) => (
                    <li key={`${group.dimension}-${group.key}`} className={styles.slice}>
                      <span className={styles.sliceName}>
                        <span className={styles.sliceDim}>{group.dimensionLabel}:</span>{' '}
                        {group.groupLabel}
                      </span>
                      <span className={styles.sliceStats}>
                        <span>{t('{count} ops', { count: group.n })}</span>
                        <span className={group.mean_r !== null && group.mean_r >= 0 ? 'pos' : 'neg'}>
                          R {num(group.mean_r)}
                        </span>
                        <span>PF {num(group.profit_factor)}</span>
                        <span>t {num(group.t_stat)}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className={styles.queue}>
            <div>
              <div className={styles.subhead}>
                {t('Ideas')} <span className="muted">({activeIdeas.length})</span>
              </div>
              {activeIdeas.length === 0 ? (
                <p className={styles.empty}>
                  {learned.length === 0
                    ? t('Todavía no hay ideas. Pulsa «Probar ahora» para pedirle ideas al agente.')
                    : t('Sin ideas abiertas.')}
                </p>
              ) : (
                <ul className={styles.ideaList}>
                  {activeIdeas.map((idea) => (
                    <li key={idea.id} className={styles.idea}>
                      <div className={styles.ideaHead}>
                        <span className={styles.ideaName}>{idea.name}</span>
                        <Pill tone={statusTone(idea.status)}>{t(statusLabel(idea.status))}</Pill>
                      </div>
                      <p className={styles.ideaHyp}>{idea.hypothesis}</p>
                      <div className={styles.ideaMeta}>
                        <span className={styles.change}>{idea.change_proposed}</span>
                        <span>{t('Stat: {stat}', { stat: idea.motivating_stat })}</span>
                      </div>
                      {idea.result && <p className={styles.result}>{idea.result}</p>}
                      <div className={styles.ideaFoot}>
                        <span className={styles.hypId}>{idea.hypothesis_id}</span>
                        {idea.status === 'pending' && (
                          <button
                            type="button"
                            className="btn sm"
                            onClick={() => testIdea(idea.id)}
                            disabled={testingId === idea.id}
                          >
                            {testingId === idea.id ? t('Probando…') : t('Probar')}
                          </button>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {learned.length > 0 && (
              <div className={styles.learned}>
                <div className={styles.subhead}>
                  {t('Aprendidas')} <span className="muted">({learned.length})</span>
                </div>
                <ul className={styles.learnedList}>
                  {learned.slice(0, 5).map((idea) => (
                    <li key={idea.id} className={styles.learnedItem}>
                      <span className={styles.learnedName}>{idea.name}</span>
                      <span className={styles.learnedResult}>
                        {idea.result || idea.change_proposed}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </Card>
  );
}
