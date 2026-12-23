import React, { useMemo, useState } from 'react';
import { Card, Empty, Pill, StatusRow } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import type { EventItem } from '../types';
import { dateTimeET, timeET } from '../utils';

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

export default function ConsolePage() {
  const { snap, events, wsState } = useApp();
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
        const text = `${e.message} ${CATEGORY_LABEL[e.category] || e.category}`.toLowerCase();
        if (!text.includes(needle)) return false;
      }
      return true;
    });
  }, [events, filter, onlyCategory, query]);

  if (!snap) return null;
  const counts = {
    all: events.length,
    alerts: events.filter((e) => ['WARNING', 'ERROR'].includes(displayLevel(e))).length,
    errors: events.filter((e) => displayLevel(e) === 'ERROR').length,
  };
  const categories = Array.from(new Set(events.map((e) => e.category)));
  const dataConnected = snap.data?.connected && !snap.data?.stale;
  const brokerLabel =
    snap.mode === 'paper'
      ? 'Paper interno (sin broker)'
      : snap.config.broker === 'none'
        ? 'Sin broker configurado'
        : String(snap.config.broker);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">Consola y eventos</h1>
          <p className="page-sub">Lo que pasa en el motor, en tiempo real.</p>
        </div>
        <div className="page-actions">
          <Pill tone={wsState === 'open' ? 'success' : 'warn'} dot>{wsState === 'open' ? 'Stream conectado' : 'Reconectando'}</Pill>
          <Pill tone={snap.status === 'running' ? 'success' : snap.status === 'paused' ? 'warn' : 'danger'} dot>
            Motor {snap.status === 'running' ? 'activo' : snap.status === 'paused' ? 'pausado' : 'detenido'}
          </Pill>
        </div>
      </div>

      <div className="console-layout">
        <Card noBody>
          <div className="chart-toolbar">
            <div className="segmented" role="group" aria-label="Nivel de eventos">
              <button type="button" className={`seg-btn ${filter === 'all' ? 'active' : ''}`} aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>Eventos ({counts.all})</button>
              <button type="button" className={`seg-btn ${filter === 'alerts' ? 'active' : ''}`} aria-pressed={filter === 'alerts'} onClick={() => setFilter('alerts')}>Alertas ({counts.alerts})</button>
              <button type="button" className={`seg-btn ${filter === 'errors' ? 'active' : ''}`} aria-pressed={filter === 'errors'} onClick={() => setFilter('errors')}>Errores ({counts.errors})</button>
            </div>
            <div className="hstack">
              <input
                className="input"
                type="search"
                aria-label="Buscar eventos"
                placeholder="Buscar en mensajes…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                style={{ width: 200 }}
              />
              <select
                className="select"
                aria-label="Categoría"
                style={{ width: 160 }}
                value={onlyCategory}
                onChange={(e) => setOnlyCategory(e.target.value)}
              >
                <option value="all">Todas las categorías</option>
                {categories.map((c) => (
                  <option key={c} value={c}>{CATEGORY_LABEL[c] || c}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="console-feed">
            {filtered.length ? (
              <table className="table">
                <thead>
                  <tr><th>Hora</th><th>Nivel</th><th>Categoría</th><th>Mensaje</th></tr>
                </thead>
                <tbody>
                  {filtered.map((e) => {
                    const level = displayLevel(e);
                    return (
                      <tr key={e.id}>
                        <td className="mono" title={dateTimeET(Math.floor(e.ts / 1000))}>{timeET(Math.floor(e.ts / 1000))}</td>
                        <td><span className={`event-level ${level}`}>● {level}</span></td>
                        <td className="muted">{CATEGORY_LABEL[e.category] || e.category}</td>
                        <td className="event-message" title={e.message} style={{ color: level === 'ERROR' ? 'var(--red-text)' : undefined }}>{e.message}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            ) : (
              <Empty
                title="Sin eventos para este filtro"
                text={
                  filter !== 'all' || onlyCategory !== 'all' || query.trim()
                    ? 'Prueba con otro filtro o borra la búsqueda.'
                    : 'El motor registra cada conexión, señal y orden en la base de datos.'
                }
                icon="console"
                action={
                  filter !== 'all' || onlyCategory !== 'all' || query.trim() ? (
                    <button
                      type="button"
                      className="btn sm"
                      onClick={() => {
                        setFilter('all');
                        setOnlyCategory('all');
                        setQuery('');
                      }}
                    >
                      Quitar filtros
                    </button>
                  ) : undefined
                }
              />
            )}
          </div>
        </Card>

        <div className="vstack" style={{ gap: 12 }}>
          <Card title={<><Icon name="wifi" size={14} /> Estado del sistema</>} noBody>
            <div className="status-list">
              <StatusRow
                label="Motor de trading"
                status={snap.status === 'running' ? 'Operativo' : snap.status === 'paused' ? 'Pausado' : 'Detenido'}
                tone={snap.status === 'running' ? 'green' : snap.status === 'paused' ? 'amber' : 'red'}
                detail={`Modo ${snap.mode === 'paper' ? 'paper' : 'live'} · instrumento ${snap.instrument}`}
              />
              <StatusRow
                label="Datos de mercado"
                status={dataConnected ? 'Conectado' : snap.data?.stale ? 'Retrasados' : 'Desconectado'}
                tone={dataConnected ? 'green' : 'red'}
                detail={`${snap.data?.label || 'Sin proveedor'} · ${snap.data?.detail || ''}`}
              />
              <StatusRow
                label="Broker / ejecución"
                status={snap.mode === 'paper' ? 'Paper' : 'Live'}
                tone={snap.mode === 'paper' ? 'blue' : 'amber'}
                detail={brokerLabel}
              />
              <StatusRow
                label="Estrategia"
                status={snap.status === 'running' ? 'Activa' : 'En espera'}
                tone={snap.status === 'running' ? 'green' : 'amber'}
                detail={`OR ${snap.session.or_start}–${snap.session.or_end} ET · confirmación ${String(snap.config.confirm_tf)}`}
              />
              <StatusRow
                label="Gestión de riesgo"
                status={snap.risk.emergency ? 'Emergencia' : snap.risk.blocked_reason ? 'Bloqueada' : 'Normal'}
                tone={snap.risk.emergency ? 'red' : snap.risk.blocked_reason ? 'amber' : 'green'}
                detail={snap.risk.emergency ? snap.risk.emergency_reason || '' : `Riesgo ${snap.risk.risk_per_trade_pct}% · ${snap.risk.trades_today}/${snap.risk.max_trades_per_day} operaciones`}
              />
              <StatusRow
                label="Base de datos"
                status="SQLite"
                tone="green"
                detail="Persistencia de operaciones, eventos y estado del motor."
              />
            </div>
          </Card>

          <Card title="Sesión y mercado">
            <div className="kv">
              <div className="kv-row"><span className="kv-label">Sesión</span><span className="kv-value">{snap.session.date || 'Sin iniciar'}</span></div>
              <div className="kv-row"><span className="kv-label">Última vela</span><span className="kv-value mono">{snap.data?.last_bar_ts ? timeET(snap.data.last_bar_ts) : '—'}</span></div>
              <div className="kv-row"><span className="kv-label">Velas cargadas</span><span className="kv-value">{snap.chart.bars.length}</span></div>
              <div className="kv-row"><span className="kv-label">Calidad de datos</span><span className="kv-value">{snap.data?.quality === 'simulated' ? 'Simulada (no real)' : snap.data?.quality === 'live' ? 'Real en vivo' : snap.data?.quality === 'historical' ? 'Histórico real (CSV)' : 'Desconocida'}</span></div>
              <div className="kv-row"><span className="kv-label">Eventos en memoria</span><span className="kv-value">{events.length}</span></div>
            </div>
            {snap.data?.quality === 'simulated' && (
              <div className="banner warn" style={{ marginTop: 10 }}>
                <Icon name="alert" size={14} />
                <div>Los precios mostrados son simulados y no representan el mercado real.</div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
