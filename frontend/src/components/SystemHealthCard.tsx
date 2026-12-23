import React, { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useI18n, type TFunction } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import type { SystemStatus } from '../types';
import { Card, Pill } from './ui';
import styles from './SystemHealthCard.module.css';

type Tone = 'ok' | 'warning';

function formatUptime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (days > 0) return hours > 0 ? `${days} d ${hours} h` : `${days} d`;
  if (hours > 0) return minutes > 0 ? `${hours} h ${minutes} min` : `${hours} h`;
  if (minutes > 0) return secs > 0 ? `${minutes} min ${secs} s` : `${minutes} min`;
  return `${secs} s`;
}

function formatMb(mb: number | null): string {
  if (mb === null || Number.isNaN(mb)) return '—';
  if (mb >= 1024) return `${(mb / 1024).toFixed(1)} GB`;
  if (mb >= 10) return `${mb.toFixed(1)} MB`;
  return `${mb.toFixed(2)} MB`;
}

function engineLabel(status: string, t: TFunction): string {
  if (status === 'running') return t('Activo');
  if (status === 'paused') return t('Pausado');
  return t('Detenido');
}

function updateLabel(update: SystemStatus['update'], t: TFunction): string {
  if (!update.checked) return t('Sin revisar');
  if (update.error) return t('No se pudo revisar');
  if (update.available) {
    const count = update.change_count || update.behind || 0;
    return count === 1
      ? t('Hay 1 cambio nuevo')
      : t('Hay {count} cambios nuevos', { count });
  }
  return t('Al día');
}

function updateHint(update: SystemStatus['update'], t: TFunction): string {
  if (!update.checked) return t('Se revisa sola cada 10 minutos.');
  if (update.error) return t('No se pudo consultar GitHub. Se reintenta en la próxima revisión.');
  if (update.available) return t('Puedes aplicarla desde la franja de arriba.');
  return t('No hay versiones nuevas en GitHub.');
}

function relativeTime(checkedAt: number | null, t: TFunction): string {
  if (!checkedAt) return '';
  const age = Math.max(0, Math.floor(Date.now() / 1000) - checkedAt);
  if (age < 60) return t('hace un momento');
  if (age < 3600) return t('hace {count} min', { count: Math.floor(age / 60) });
  if (age < 86400) return t('hace {count} h', { count: Math.floor(age / 3600) });
  return t('hace {count} d', { count: Math.floor(age / 86400) });
}

function Row({
  label,
  value,
  hint,
  tone,
  mono = false,
}: {
  label: string;
  value: React.ReactNode;
  hint?: string;
  tone: Tone;
  mono?: boolean;
}) {
  const { t } = useI18n();
  return (
    <li className={styles.row}>
      <span
        className={`${styles.dot} ${tone === 'ok' ? styles.dotOk : styles.dotWarn}`}
        aria-hidden="true"
      />
      <div className={styles.body}>
        <div className={styles.head}>
          <span className={styles.label}>{label}</span>
          <span className={`${styles.value} ${mono ? styles.mono : ''}`}>{value}</span>
        </div>
        {hint && <span className={styles.hint}>{hint}</span>}
        <span className="sr-only">{tone === 'ok' ? t('Correcto') : t('Atención')}</span>
      </div>
    </li>
  );
}

export default function SystemHealthCard() {
  const { lang, t } = useI18n();
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .systemStatus()
      .then((data) => setStatus(data))
      .catch((e: any) => setError(e?.message || ''))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const errorText =
    error !== null ? translateServerMessage(error, lang) || t('No se pudo cargar la salud del sistema.') : null;

  const pill = status ? (
    status.status === 'ok' ? (
      <Pill tone="success" dot>
        {t('Todo bien')}
      </Pill>
    ) : (
      <Pill tone="warn" dot>
        {t('Revisar')}
      </Pill>
    )
  ) : null;

  const refreshButton = (
    <button
      type="button"
      className="btn sm"
      onClick={load}
      disabled={loading}
      title={t('Volver a consultar el estado')}
    >
      <Icon name="refresh" size={13} /> {loading ? t('Actualizando…') : t('Actualizar')}
    </button>
  );

  if (!status) {
    return (
      <Card
        title={t('Salud del sistema')}
        sub={t('Versión, motor, datos y disco de este equipo.')}
        actions={refreshButton}
        className={styles.card}
      >
        {errorText ? (
          <div className="banner danger" role="alert">
            <Icon name="alert" size={15} />
            <div>
              {errorText}
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn sm" onClick={load}>
                  {t('Reintentar')}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <p className={styles.loading} role="status">
            {t('Cargando salud del sistema…')}
          </p>
        )}
      </Card>
    );
  }

  const checks = status.checks || {};
  const tone = (key: string): Tone => (checks[key] === 'warning' ? 'warning' : 'ok');
  const { app, engine, storage, update } = status;

  const versionValue = app.commit ? `${app.version} · ${app.commit}` : app.version;
  const engineHint =
    engine.status === 'stopped'
      ? t('El motor se inicia a mano desde Inicio.')
      : engine.status === 'paused'
        ? t('El motor está en pausa.')
        : undefined;
  const feedHint =
    engine.feed_kind === 'simulated'
      ? t('Datos de demo: no son mercado real.')
      : engine.feed_kind === 'none'
        ? t('Sin proveedor de datos conectado.')
        : undefined;
  const lastBarValue = engine.last_bar_et || t('Sin velas todavía');
  const lastBarHint = engine.stale
    ? t('El motor está activo pero no llegan velas recientes.')
    : undefined;
  const dbValue = storage.db_exists
    ? `${storage.db_path} · ${formatMb(storage.db_size_mb)}`
    : t('No se encontró la base de datos');
  const diskValue =
    storage.disk_free_mb === null
      ? t('No disponible')
      : storage.disk_free_pct !== null
        ? t('{size} libres ({pct} %)', {
            size: formatMb(storage.disk_free_mb),
            pct: storage.disk_free_pct.toFixed(1),
          })
        : t('{size} libres', { size: formatMb(storage.disk_free_mb) });
  const diskHint =
    tone('disk') === 'warning'
      ? t('Mínimo recomendado: {size}.', { size: formatMb(storage.min_free_mb) })
      : undefined;
  const updateValue = updateLabel(update, t);
  const updateHintText = updateHint(update, t);
  const updateChecked = update.checked && update.checked_at ? relativeTime(update.checked_at, t) : '';
  const updateRowHint = updateChecked
    ? `${updateHintText} ${t('Revisado {when}.', { when: updateChecked })}`
    : updateHintText;

  return (
    <Card
      title={t('Salud del sistema')}
      sub={t('Versión, motor, datos y disco de este equipo.')}
      actions={
        <>
          {pill}
          {refreshButton}
        </>
      }
      className={styles.card}
    >
      <p className={styles.explain}>
        {t(
          'Revisa de un vistazo si el servidor, los datos y el disco están bien. Es solo lectura: no cambia nada.',
        )}
      </p>

      {errorText && (
        <div className="banner danger" role="alert" style={{ marginBottom: 10 }}>
          <Icon name="alert" size={15} />
          <div>{errorText}</div>
        </div>
      )}

      <ul className={styles.grid} aria-label={t('Indicadores del sistema')}>
        <Row
          label={t('Versión')}
          value={versionValue}
          hint={t('Python {version}', { version: app.python_version })}
          tone="ok"
          mono
        />
        <Row label={t('Tiempo activo')} value={formatUptime(app.uptime_sec)} tone="ok" />
        <Row
          label={t('Motor')}
          value={engineLabel(engine.status, t)}
          hint={engineHint}
          tone={tone('engine')}
        />
        <Row label={t('Datos')} value={t(engine.feed_label)} hint={feedHint} tone={tone('feed')} />
        <Row
          label={t('Última vela')}
          value={lastBarValue}
          hint={lastBarHint}
          tone={tone('last_bar')}
        />
        <Row
          label={t('Base de datos')}
          value={dbValue}
          tone={tone('database')}
          mono
        />
        <Row
          label={t('Carpeta de datos')}
          value={`${storage.data_path} · ${formatMb(storage.data_size_mb)}`}
          tone="ok"
          mono
        />
        <Row label={t('Disco libre')} value={diskValue} hint={diskHint} tone={tone('disk')} />
        <Row
          label={t('Actualización')}
          value={updateValue}
          hint={updateRowHint}
          tone={tone('update')}
        />
      </ul>
    </Card>
  );
}
