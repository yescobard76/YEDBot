import React, { useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useApp } from '../store';
import { useUIMode } from '../mode';
import { Card, Metric, SkeletonRows } from '../components/ui';
import SimpleTradeRow from '../components/SimpleTradeRow';
import type { Trade } from '../types';
import { moneySigned, opsLabel, pct } from '../utils';
import { Lang, useI18n } from '../i18n';

const LIMIT = 50;
const MONTH: Record<Lang, Intl.DateTimeFormat> = {
  es: new Intl.DateTimeFormat('es-ES', { month: 'long', year: 'numeric', timeZone: 'America/New_York' }),
  en: new Intl.DateTimeFormat('en-US', { month: 'long', year: 'numeric', timeZone: 'America/New_York' }),
};

function monthLabel(ts: number, lang: Lang): string {
  const label = MONTH[lang].format(new Date(ts * 1000));
  return label.charAt(0).toUpperCase() + label.slice(1);
}

export default function HistorialBasico() {
  const { snap } = useApp();
  const { setMode } = useUIMode();
  const { lang, t } = useI18n();
  const [items, setItems] = useState<Trade[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [more, setMore] = useState(false);
  const [error, setError] = useState(false);
  const requestId = useRef(0);
  const loadedRef = useRef(false);

  const cargar = (offset: number, silent = false) => {
    const first = offset === 0;
    const id = ++requestId.current;
    if (first) {
      if (!silent) {
        setLoading(true);
        setError(false);
      }
    } else {
      setMore(true);
    }
    api
      .trades({ period: 'all', limit: LIMIT, offset })
      .then((res) => {
        if (id !== requestId.current) return;
        const items = res.items || [];
        setTotal(res.total || 0);
        setItems((prev) => (first ? items : [...prev, ...items]));
        setError(false);
      })
      .catch(() => {
        if (id !== requestId.current) return;
        if (first && !silent) {
          setItems([]);
          setTotal(0);
          setError(true);
        }
      })
      .finally(() => {
        if (id !== requestId.current) return;
        setLoading(false);
        setMore(false);
      });
  };

  const tradeCount = snap?.stats?.trades;
  useEffect(() => {
    cargar(0, loadedRef.current);
    loadedRef.current = true;
  }, [tradeCount]);

  const grupos = useMemo(() => {
    const map = new Map<string, Trade[]>();
    for (const t of items) {
      const key = monthLabel(t.exit_ts, lang);
      const list = map.get(key);
      if (list) list.push(t);
      else map.set(key, [t]);
    }
    return Array.from(map.entries());
  }, [items, lang]);

  const stats = snap?.stats;
  const resumen = useMemo(() => {
    const neto = items.reduce((sum, t) => sum + t.pnl, 0);
    return { neto };
  }, [items]);

  return (
    <div className="basic">
      <div className="basic-head">
        <div>
          <span className="basic-kicker">{t('Modo básico')}</span>
          <h1 className="page-title">{t('Historial')}</h1>
          <p className="page-sub">{t('Tus operaciones cerradas, contadas en simple y agrupadas por mes.')}</p>
        </div>
        <button type="button" className="btn ghost sm" onClick={() => setMode('avanzado')}>
          {t('Ver historial detallado')}
        </button>
      </div>

      <div className="grid cols-3">
        <Card bodyClass="tight">
          <Metric label={t('Operaciones cerradas')} value={stats ? stats.trades : '—'} sub={t('Desde el inicio de la cuenta')} />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('Resultado total')}
            value={stats ? moneySigned(stats.net_profit) : '—'}
            tone={stats && stats.net_profit > 0 ? 'pos' : stats && stats.net_profit < 0 ? 'neg' : 'neutral'}
            sub={stats ? t('Después de comisiones') : undefined}
          />
        </Card>
        <Card bodyClass="tight">
          <Metric
            label={t('Aciertos')}
            value={stats ? pct(stats.win_rate, 1) : '—'}
            sub={stats ? t('{wins} ganadoras · {losses} perdedoras', { wins: stats.wins, losses: stats.losses }) : undefined}
          />
        </Card>
      </div>

      <Card
        title={t('Operaciones una a una')}
        actions={<span className="card-sub">{loading ? t('Cargando…') : t('{shown} de {total}', { shown: items.length, total })}</span>}
        noBody
      >
        {loading ? (
          <SkeletonRows rows={5} label={t('Cargando tus operaciones…')} />
        ) : error ? (
          <div className="basic-empty">
            <Icon name="alert" size={20} />
            <strong>{t('No se pudo cargar el historial')}</strong>
            <span>{t('Revisa que el motor esté encendido y vuelve a intentarlo.')}</span>
            <button type="button" className="btn sm" onClick={() => cargar(0)}>
              {t('Reintentar')}
            </button>
          </div>
        ) : grupos.length ? (
          <div className="history-months">
            {grupos.map(([mes, lista]) => {
              const totalMes = lista.reduce((sum, t) => sum + t.pnl, 0);
              return (
                <section className="history-month" key={mes}>
                  <header>
                    <span>{mes}</span>
                    <strong className={totalMes >= 0 ? 'pos' : 'neg'}>
                      {moneySigned(totalMes)} <small>· {opsLabel(lista.length)}</small>
                    </strong>
                  </header>
                  <div className="trade-list">
                    {lista.map((trade) => (
                      <SimpleTradeRow key={trade.id} trade={trade} />
                    ))}
                  </div>
                </section>
              );
            })}
          </div>
        ) : (
          <div className="basic-empty">
            <Icon name="history" size={20} />
            <strong>{t('Todavía no hay operaciones')}</strong>
            <span>{t('El historial se llena cuando el bot cierra operaciones.')}</span>
          </div>
        )}

        {!loading && items.length < total && (
          <div className="basic-more">
            <button type="button" className="btn" disabled={more} onClick={() => cargar(items.length)}>
              {more ? t('Cargando…') : t('Ver más operaciones')}
            </button>
          </div>
        )}
      </Card>

      <div className="basic-summary-line">
        <span>
          {t('En pantalla:')} <strong className={resumen.neto >= 0 ? 'pos' : 'neg'}>{moneySigned(resumen.neto)}</strong>{' '}
          {t('sobre {count} operaciones.', { count: items.length })}
        </span>
        <span className="muted">{t('Los filtros, el detalle técnico y la exportación están en el modo avanzado.')}</span>
      </div>

      <div className="basic-cta">
        <div>
          <strong>{t('¿Buscas una operación concreta?')}</strong>
          <span>{t('En avanzado puedes filtrar por fecha, dirección, resultado y tipo de señal, y exportar a CSV.')}</span>
        </div>
        <button type="button" className="btn primary" onClick={() => setMode('avanzado')}>
          <Icon name="stats" size={14} /> {t('Abrir historial avanzado')}
        </button>
      </div>
    </div>
  );
}
