import React, { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { useI18n, type TFunction } from '../i18n';
import { Icon } from '../icons';
import {
  LAB_DEFAULT_RETRY_AFTER,
  LAB_POLL_MAX_MS,
  LAB_POLL_MS,
  labNoticeFromError,
  labNoticeFromResult,
  runStatusLabel,
  runStatusTone,
  secondsLeft,
  shouldAutoRun,
  statusLabel,
  statusTone,
  trustedSlices,
  type LabRunNotice,
} from '../labLogic';
import type { LabIdeasResponse, LabRunResponse, LabSlicesResponse, Snapshot } from '../types';
import { dateTimeET, num } from '../utils';
import { Card, Pill } from './ui';
import styles from './LabCard.module.css';

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function loadErrorText(error: unknown, t: TFunction): string {
  if (labNoticeFromError(error).kind === 'network') {
    return t('No llegó la respuesta. Prueba otra vez.');
  }
  return error instanceof Error ? error.message : String(error);
}

function noticeText(notice: LabRunNotice, cooldown: number, t: TFunction): string {
  if (notice.kind === 'rate_limited') {
    const seconds = Math.max(1, cooldown || notice.retryAfter || LAB_DEFAULT_RETRY_AFTER);
    return t('La IA gratis está ocupada. Espera {seconds} s y prueba otra vez.', { seconds });
  }
  if (notice.kind === 'timeout') return t('La IA tardó mucho. Prueba otra vez.');
  if (notice.kind === 'network') return t('No llegó la respuesta. Prueba otra vez.');
  return t('La IA no está disponible. Prueba otra vez.');
}

export default function LabCard({ snap }: { snap: Snapshot }) {
  const { lang, t } = useI18n();
  const [data, setData] = useState<LabIdeasResponse | null>(null);
  const [slices, setSlices] = useState<LabSlicesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [testingId, setTestingId] = useState<number | null>(null);
  const [notice, setNotice] = useState<LabRunNotice | null>(null);
  const [cooldownUntil, setCooldownUntil] = useState(0);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [error, setError] = useState('');
  const autoTried = useRef(false);
  const aliveRef = useRef(true);
  const runningRef = useRef(false);
  const simulated = snap.data?.quality === 'simulated';

  const applyNotice = (next: LabRunNotice | null) => {
    setNotice(next);
    if (next?.kind === 'rate_limited') {
      const now = Date.now();
      setNowMs(now);
      setCooldownUntil(now + (next.retryAfter ?? LAB_DEFAULT_RETRY_AFTER) * 1000);
    } else {
      setCooldownUntil(0);
    }
  };

  const runAgent = async () => {
    if (runningRef.current) return;
    runningRef.current = true;
    setRunning(true);
    setError('');
    applyNotice(null);
    try {
      let res: LabRunResponse = await api.labRun();
      const deadline = Date.now() + LAB_POLL_MAX_MS;
      while (res.status === 'running' && res.job_id) {
        if (Date.now() >= deadline) {
          if (aliveRef.current) applyNotice({ kind: 'timeout' });
          return;
        }
        await sleep(LAB_POLL_MS);
        if (!aliveRef.current) return;
        res = await api.labRunStatus(res.job_id);
      }
      if (!aliveRef.current) return;
      if (res.status === 'running') {
        applyNotice({ kind: 'timeout' });
        return;
      }
      if (!res.ok) applyNotice(labNoticeFromResult(res));
      try {
        const refreshed = await api.labIdeas();
        if (aliveRef.current) setData(refreshed);
      } catch (err) {
        if (aliveRef.current && res.ok) applyNotice(labNoticeFromError(err));
      }
    } catch (err) {
      if (aliveRef.current) applyNotice(labNoticeFromError(err));
    } finally {
      runningRef.current = false;
      if (aliveRef.current) setRunning(false);
    }
  };

  useEffect(() => {
    aliveRef.current = true;
    const boot = async () => {
      try {
        const [ideasRes, slicesRes] = await Promise.all([api.labIdeas(), api.labSlices()]);
        if (!aliveRef.current) return;
        setData(ideasRes);
        setSlices(slicesRes);
        setLoading(false);
        if (!autoTried.current && shouldAutoRun(ideasRes, Date.now(), simulated)) {
          autoTried.current = true;
          await runAgent();
        }
      } catch (err) {
        if (!aliveRef.current) return;
        setError(loadErrorText(err, t));
        setLoading(false);
      }
    };
    void boot();
    return () => {
      aliveRef.current = false;
    };
  }, [simulated]);

  useEffect(() => {
    if (!cooldownUntil) return;
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [cooldownUntil]);

  const cooldown = cooldownUntil ? secondsLeft(cooldownUntil, nowMs) : 0;

  useEffect(() => {
    if (cooldownUntil && cooldown <= 0) {
      setCooldownUntil(0);
      setNotice((current) => (current?.kind === 'rate_limited' ? null : current));
    }
  }, [cooldownUntil, cooldown]);

  const runNow = () => {
    if (running || cooldown > 0) return;
    void runAgent();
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
      setError(loadErrorText(err, t));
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
          <button
            type="button"
            className="btn sm"
            onClick={runNow}
            disabled={running || cooldown > 0}
          >
            {running ? t('Pensando…') : t('Probar ahora')}
          </button>
        </>
      }
    >
      {running && (
        <div className={styles.thinking} role="status" aria-live="polite">
          <span className="spinner" style={{ width: 14, height: 14 }} aria-hidden="true" />
          <span>{t('La IA está pensando…')}</span>
        </div>
      )}
      {notice && (
        <div
          className={`${styles.notice} ${notice.kind === 'rate_limited' ? styles.noticeWarn : styles.noticeError}`}
          role="alert"
        >
          {noticeText(notice, cooldown, t)}
        </div>
      )}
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
