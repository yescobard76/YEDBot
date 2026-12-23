import React, { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useI18n, type TFunction } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import type { MarketStatus } from '../types';
import { Card, Pill } from './ui';
import styles from './MarketSessionCard.module.css';

export const MARKET_REFRESH_MS = 30_000;

type PillTone = 'success' | 'warn' | 'info' | 'muted';

function etTime(iso: string): string {
  const match = /T(\d{2}:\d{2})/.exec(iso);
  if (match) return match[1];
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('es-ES', {
    timeZone: 'America/New_York',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
}

function formatRemaining(ms: number, t: TFunction): string {
  const totalMinutes = Math.floor(ms / 60_000);
  if (totalMinutes <= 0) return t('menos de 1 min');
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor((totalMinutes % 1440) / 60);
  const minutes = totalMinutes % 60;
  if (days > 0) return hours > 0 ? `${days} d ${hours} h` : `${days} d`;
  if (hours > 0) return minutes > 0 ? `${hours} h ${minutes} min` : `${hours} h`;
  return `${minutes} min`;
}

function remainingMs(status: MarketStatus): number {
  const next = new Date(status.next_open).getTime();
  const now = new Date(status.now_et).getTime();
  if (!Number.isFinite(next) || !Number.isFinite(now)) return Number.NaN;
  return next - now;
}

function stateLabel(status: MarketStatus, t: TFunction): string {
  if (status.state === 'open') return t('Mercado abierto');
  if (status.state === 'replay') return t('Replay simulado');
  if (status.state === 'csv') return t('CSV histórico');
  const diff = remainingMs(status);
  if (diff > 0) return t('Mercado cerrado · abre en {time}', { time: formatRemaining(diff, t) });
  return t('Mercado cerrado');
}

function pillFor(status: MarketStatus, t: TFunction): { tone: PillTone; label: string } {
  if (status.state === 'open') return { tone: 'success', label: t('Abierto') };
  if (status.state === 'closed') return { tone: 'muted', label: t('Cerrado') };
  if (status.state === 'replay') return { tone: 'info', label: t('Replay') };
  return { tone: 'info', label: t('CSV') };
}

export default function MarketSessionCard() {
  const { lang, t } = useI18n();
  const [status, setStatus] = useState<MarketStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    api
      .marketStatus()
      .then((data) => {
        setStatus(data);
        setError(null);
      })
      .catch((e: any) => setError(e?.message || ''));
  }, []);

  useEffect(() => {
    load();
    const id = window.setInterval(load, MARKET_REFRESH_MS);
    return () => window.clearInterval(id);
  }, [load]);

  const title = (
    <>
      <Icon name="clock" size={14} /> {t('Sesión')}
    </>
  );

  if (!status) {
    return (
      <Card title={title} className={styles.card}>
        {error !== null ? (
          <div className={styles.error} role="alert">
            <span>{translateServerMessage(error, lang) || t('No se pudo cargar la sesión.')}</span>
            <button type="button" className="btn sm" onClick={load}>
              {t('Reintentar')}
            </button>
          </div>
        ) : (
          <p className={styles.loading} role="status">
            {t('Cargando sesión…')}
          </p>
        )}
      </Card>
    );
  }

  const pill = pillFor(status, t);
  const dotClass =
    status.state === 'open'
      ? styles.dotOpen
      : status.state === 'closed'
        ? styles.dotClosed
        : styles.dotInfo;

  return (
    <Card title={title} actions={<Pill tone={pill.tone}>{pill.label}</Pill>} className={styles.card}>
      <div className={styles.body}>
        <div className={styles.main}>
          <span className={`${styles.dot} ${dotClass}`} aria-hidden="true" />
          <strong className={styles.state}>{stateLabel(status, t)}</strong>
        </div>
        <div className={styles.meta}>
          <span>{t('Sesión: {start}–{end} ET', { start: status.session_start, end: status.session_end })}</span>
          <span className={styles.sep} aria-hidden="true">·</span>
          <span>{t('Hora ET: {time}', { time: etTime(status.now_et) })}</span>
        </div>
      </div>
    </Card>
  );
}
