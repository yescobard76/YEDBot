import React, { useCallback, useMemo, useState } from 'react';
import { Card, Empty, Pill, StatusRow } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import type { EventItem } from '../types';
import { dateTimeET, timeET } from '../utils';
import { Lang, TFunction, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';

type Filter = 'all' | 'alerts' | 'errors';

function displayLevel(e: EventItem): string {
  if (e.level === 'ERROR' && /^(Operación cerrada|Posición cerrada)/.test(e.message) && /stop.?loss/i.test(e.message)) {
    return 'WARNING';
  }
  return e.level;
}

const CATEGORY_LABEL: Record<string, string> = {
  system: 'Sistema',
  data: 'Datos',
  session: 'Sesión',
  signal: 'Señal',
  risk: 'Riesgo',
  order: 'Órdenes',
  execution: 'Ejecución',
  trade: 'Operación',
  config: 'Configuración',
  engine: 'Motor',
};

const EventsTable = React.memo(function EventsTable({
  filtered,
  hasFilters,
  onClearFilters,
  t,
  lang,
}: {
  filtered: EventItem[];
  hasFilters: boolean;
  onClearFilters: () => void;
  t: TFunction;
  lang: Lang;
}) {
  return (
    <div className="console-feed">
      {filtered.length ? (
        <div className="table-wrap" role="region" aria-label={t('Tabla de eventos')} tabIndex={0}>
          <table className="table">
            <thead>
              <tr><th>{t('Hora')}</th><th>{t('Nivel')}</th><th>{t('Categoría')}</th><th>{t('Mensaje')}</th></tr>
            </thead>
            <tbody>
              {filtered.map((e) => {
                const level = displayLevel(e);
                const message = translateServerMessage(e.message, lang);
                return (
                  <tr key={e.id}>
                    <td className="mono" title={dateTimeET(Math.floor(e.ts / 1000))}>{timeET(Math.floor(e.ts / 1000))}</td>
                    <td><span className={`event-level ${level}`}>● {level}</span></td>
                    <td className="muted">{t(CATEGORY_LABEL[e.category] || e.category)}</td>
                    <td className="event-message" title={message} style={{ color: level === 'ERROR' ? 'var(--red-text)' : undefined }}>{message}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty
          title={t('Sin eventos para este filtro')}
          text={
            hasFilters
              ? t('Prueba con otro filtro o borra la búsqueda.')
              : t('El motor registra cada conexión, señal y orden en la base de datos.')
          }
          icon="console"
          action={
            hasFilters ? (
              <button type="button" className="btn sm" onClick={onClearFilters}>
                {t('Quitar filtros')}
              </button>
            ) : undefined
          }
        />
      )}
    </div>
  );
});

export default function ConsolePage() {
  const { snap, events, wsState } = useApp();
  const { lang, t } = useI18n();
  const [filter, setFilter] = useState<Filter>('all');
  const [onlyCategory, setOnlyCategory] = useState('all');
  const [query, setQuery] = useState('');

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return events.filter((e) => {
      const level = displayLevel(e);
      if (filter === 'alerts' && !['WARNING', 'ERROR'].includes(level)) return false;
      if (filter === 'errors' && level !== 'ERROR') return false;
      if (onlyCategory !== 'all' && e.category !== onlyCategory) return false;
      if (needle) {
        const category = CATEGORY_LABEL[e.category] || e.category;
        const message = translateServerMessage(e.message, lang);
        const text = `${e.message} ${message} ${category} ${t(category)}`.toLowerCase();
        if (!text.includes(needle)) return false;
      }
      return true;
    });
  }, [events, filter, onlyCategory, query, t, lang]);
  const counts = useMemo(
    () => ({
      all: events.length,
      alerts: events.filter((e) => ['WARNING', 'ERROR'].includes(displayLevel(e))).length,
      errors: events.filter((e) => displayLevel(e) === 'ERROR').length,
    }),
    [events],
  );
  const categories = useMemo(() => Array.from(new Set(events.map((e) => e.category))), [events]);
  const hasFilters = filter !== 'all' || onlyCategory !== 'all' || query.trim() !== '';
  const clearFilters = useCallback(() => {
    setFilter('all');
    setOnlyCategory('all');
    setQuery('');
  }, []);

  if (!snap) return null;
  const dataConnected = snap.data?.connected && !snap.data?.stale;
  const brokerLabel =
    snap.mode === 'paper'
      ? t('Paper interno (sin broker)')
      : snap.config.broker === 'none'
        ? t('Sin broker configurado')
        : String(snap.config.broker);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Consola y eventos')}</h1>
          <p className="page-sub">{t('Lo que pasa en el motor, en tiempo real.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone={wsState === 'open' ? 'success' : 'warn'} dot>{wsState === 'open' ? t('Stream conectado') : t('Reconectando')}</Pill>
          <Pill tone={snap.status === 'running' ? 'success' : snap.status === 'paused' ? 'warn' : 'danger'} dot>
            {t('Motor {status}', { status: snap.status === 'running' ? t('activo') : snap.status === 'paused' ? t('pausado') : t('detenido') })}
          </Pill>
        </div>
      </div>

      <div className="console-layout">
        <Card noBody>
          <div className="chart-toolbar">
            <div className="segmented" role="group" aria-label={t('Nivel de eventos')}>
              <button type="button" className={`seg-btn ${filter === 'all' ? 'active' : ''}`} aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>{t('Eventos ({count})', { count: counts.all })}</button>
              <button type="button" className={`seg-btn ${filter === 'alerts' ? 'active' : ''}`} aria-pressed={filter === 'alerts'} onClick={() => setFilter('alerts')}>{t('Alertas ({count})', { count: counts.alerts })}</button>
              <button type="button" className={`seg-btn ${filter === 'errors' ? 'active' : ''}`} aria-pressed={filter === 'errors'} onClick={() => setFilter('errors')}>{t('Errores ({count})', { count: counts.errors })}</button>
            </div>
            <div className="hstack console-filters">
              <input
                className="input console-search"
                type="search"
                aria-label={t('Buscar eventos')}
                placeholder={t('Buscar en mensajes…')}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <select
                className="select console-category"
                aria-label={t('Categoría')}
                value={onlyCategory}
                onChange={(e) => setOnlyCategory(e.target.value)}
              >
                <option value="all">{t('Todas las categorías')}</option>
                {categories.map((c) => (
                  <option key={c} value={c}>{t(CATEGORY_LABEL[c] || c)}</option>
                ))}
              </select>
            </div>
          </div>
          <EventsTable filtered={filtered} hasFilters={hasFilters} onClearFilters={clearFilters} t={t} lang={lang} />
        </Card>

        <div className="vstack" style={{ gap: 12 }}>
          <Card title={<><Icon name="wifi" size={14} /> {t('Estado del sistema')}</>} noBody>
            <div className="status-list">
              <StatusRow
                label={t('Motor de trading')}
                status={snap.status === 'running' ? t('Operativo') : snap.status === 'paused' ? t('Pausado') : t('Detenido')}
                tone={snap.status === 'running' ? 'green' : snap.status === 'paused' ? 'amber' : 'red'}
                detail={t('Modo {mode} · instrumento {instrument}', { mode: snap.mode === 'paper' ? 'paper' : 'live', instrument: snap.instrument })}
              />
              <StatusRow
                label={t('Datos de mercado')}
                status={dataConnected ? t('Conectado') : snap.data?.stale ? t('Retrasados') : t('Desconectado')}
                tone={dataConnected ? 'green' : 'red'}
                detail={t('{label} · {detail}', { label: snap.data?.label ? t(snap.data.label) : t('Sin proveedor'), detail: translateServerMessage(snap.data?.detail, lang) })}
              />
              <StatusRow
                label={t('Broker / ejecución')}
                status={snap.mode === 'paper' ? 'Paper' : 'Live'}
                tone={snap.mode === 'paper' ? 'blue' : 'amber'}
                detail={brokerLabel}
              />
              <StatusRow
                label={t('Estrategia')}
                status={snap.status === 'running' ? t('Activa') : t('En espera')}
                tone={snap.status === 'running' ? 'green' : 'amber'}
                detail={t('OR {start}–{end} ET · confirmación {tf}', { start: snap.session.or_start, end: snap.session.or_end, tf: String(snap.config.confirm_tf) })}
              />
              <StatusRow
                label={t('Gestión de riesgo')}
                status={snap.risk.emergency ? t('Emergencia') : snap.risk.blocked_reason ? t('Bloqueada') : t('Normal')}
                tone={snap.risk.emergency ? 'red' : snap.risk.blocked_reason ? 'amber' : 'green'}
                detail={snap.risk.emergency ? translateServerMessage(snap.risk.emergency_reason, lang) : t('Riesgo {pct}% · {trades}/{max} operaciones', { pct: snap.risk.risk_per_trade_pct, trades: snap.risk.trades_today, max: snap.risk.max_trades_per_day })}
              />
              <StatusRow
                label={t('Base de datos')}
                status="SQLite"
                tone="green"
                detail={t('Persistencia de operaciones, eventos y estado del motor.')}
              />
            </div>
          </Card>

          <Card title={t('Sesión y mercado')}>
            <div className="kv">
              <div className="kv-row"><span className="kv-label">{t('Sesión')}</span><span className="kv-value">{snap.session.date || t('Sin iniciar')}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Última vela')}</span><span className="kv-value mono">{snap.data?.last_bar_ts ? timeET(snap.data.last_bar_ts) : '—'}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Velas cargadas')}</span><span className="kv-value">{snap.chart.bars.length}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Calidad de datos')}</span><span className="kv-value">{snap.data?.quality === 'simulated' ? t('Simulada (no real)') : snap.data?.quality === 'live' ? t('Real en vivo') : snap.data?.quality === 'historical' ? t('Histórico real (CSV)') : t('Desconocida')}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Eventos en memoria')}</span><span className="kv-value">{events.length}</span></div>
            </div>
            {snap.data?.quality === 'simulated' && (
              <div className="banner warn" style={{ marginTop: 10 }}>
                <Icon name="alert" size={14} />
                <div>{t('Los precios mostrados son simulados y no representan el mercado real.')}</div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
