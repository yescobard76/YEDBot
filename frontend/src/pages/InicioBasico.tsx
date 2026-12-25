import React, { useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useApp } from '../store';
import { useUIMode } from '../mode';
import { navigateTo } from '../navigation';
import { AreaChart, Card, Empty, Metric, Pill } from '../components/ui';
import { useCurrentPaper } from '../components/PaperCurrentCard';
import FirstStepsCard from '../components/FirstStepsCard';
import LabCard from '../components/LabCard';
import MarketSessionCard from '../components/MarketSessionCard';
import PaperGoalCard from '../components/PaperGoalCard';
import SimpleTradeRow from '../components/SimpleTradeRow';
import { moneySigned, num, pct } from '../utils';
import type { PaperGoalInfo, Snapshot } from '../types';
import { TFunction, useI18n } from '../i18n';
import { sameEquityCurve, sameTrades, useStableValue } from '../hooks';

const formatMoney0 = (v: number) => `$${num(v, 0)}`;

function estadoActual(
  running: boolean,
  paused: boolean,
  position: Snapshot['position'],
  t: TFunction,
): { titulo: string; texto: string; tono: 'success' | 'danger' | 'warn' | 'muted' } {
  if (position) {
    const lado = position.direction === 'long' ? t('compra') : t('venta');
    const resultado = position.unrealized >= 0 ? t('ganando') : t('perdiendo');
    return {
      titulo: t('Posición abierta: {qty} {contracts} de {side}', {
        qty: position.qty,
        contracts: t(position.qty === 1 ? 'contrato' : 'contratos'),
        side: lado,
      }),
      texto: t('Ahora mismo está {result} {pnl}. El bot cerrará solo cuando toque el stop ({stop}) o el objetivo ({target}).', {
        result: resultado,
        pnl: moneySigned(position.unrealized),
        stop: num(position.stop),
        target: num(position.target),
      }),
      tono: 'success',
    };
  }
  if (running) {
    return {
      titulo: t('El bot está vigilando el mercado'),
      texto: t('Busca una ruptura del rango de la primera hora con confirmación. Si no se cumplen todas las condiciones, no hace nada.'),
      tono: 'success',
    };
  }
  if (paused) {
    return {
      titulo: t('El bot está en pausa'),
      texto: t('No abrirá operaciones nuevas hasta que lo reanudes. Una posición abierta se seguiría gestionando.'),
      tono: 'warn',
    };
  }
  return {
    titulo: t('El bot está detenido'),
    texto: t('Pulsa «Empezar» para que empiece a buscar operaciones en modo simulado. No se envía dinero real.'),
    tono: 'muted',
  };
}

export default function InicioBasico() {
  const { snap, act } = useApp();
  const { setMode } = useUIMode();
  const { t } = useI18n();
  const startRef = useRef<HTMLButtonElement>(null);

  const goToBot = () => {
    const button = startRef.current;
    if (!button) return;
    button.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
    button.focus({ preventScroll: true });
  };

  const equityCurve = useStableValue(snap?.stats.equity_curve ?? [], sameEquityCurve);
  const equityPoints = useMemo(
    () => equityCurve.map((p) => ({ ts: p.ts, value: p.equity })),
    [equityCurve],
  );
  const recentTrades = useStableValue(snap?.recent_trades ?? [], sameTrades);
  const currentPaper = useCurrentPaper(snap);
  const [paperGoal, setPaperGoal] = useState<PaperGoalInfo | null>(null);
  const [goalLoading, setGoalLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setGoalLoading(true);
    const request = api.analytics ? api.analytics() : Promise.resolve(null);
    request
      .then((data) => {
        if (alive) setPaperGoal(data?.paper_goal ?? null);
      })
      .catch(() => {
        if (alive) setPaperGoal(null);
      })
      .finally(() => {
        if (alive) setGoalLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [snap?.stats.trades]);

  if (!snap) return null;

  const { risk, stats, position, session, data } = snap;
  const running = snap.status === 'running';
  const paused = snap.status === 'paused';
  const estado = estadoActual(running, paused, position, t);
  const enPositivo = risk.daily_pnl > 0;
  const enNegativo = risk.daily_pnl < 0;
  const limiteContratos = snap.settings?.risk?.max_contracts;
  const tpRr = Number(snap.settings?.strategy?.tp_rr ?? snap.config?.tp_rr);
  const tpRrValue = Number.isInteger(tpRr) ? tpRr : Number(tpRr.toFixed(2));
  const tpRrTexto =
    Number.isFinite(tpRr) && tpRr > 0
      ? t(tpRr === 1 ? '{value} vez el riesgo' : '{value} veces el riesgo', { value: tpRrValue })
      : t('según tu configuración');
  const orStart = snap.settings?.orb?.start ?? session.or_start ?? '09:00';
  const orEnd = snap.settings?.orb?.end ?? session.or_end ?? '10:00';
  const zona = session.timezone === 'America/New_York' ? t('Nueva York') : session.timezone || t('Nueva York');

  return (
    <div className="basic">
      <div className="basic-head">
        <div>
          <span className="basic-kicker">{t('Modo básico')}</span>
          <h1 className="page-title">{t('Tu bot, en simple')}</h1>
          <p className="page-sub">
            {t('Sesión {session} · {data} · modo simulado', {
              session: session.date || t('sin iniciar'),
              data: data?.label ? t(data.label) : t('sin datos'),
            })}
          </p>
        </div>
        <div className="basic-head-actions">
          {running ? (
            <button type="button" className="btn" onClick={() => act(() => api.bot('pause'), 'Bot pausado')}>
              <Icon name="pause" size={14} /> {t('Pausar')}
            </button>
          ) : (
            <button
              ref={startRef}
              type="button"
              className="btn primary"
              onClick={() => act(() => api.bot(paused ? 'resume' : 'start'), paused ? 'Bot reanudado' : 'Bot iniciado')}
            >
              <Icon name="play" size={14} /> {paused ? t('Reanudar') : t('Empezar')}
            </button>
          )}
          <button type="button" className="btn danger" onClick={() => act(() => api.bot('stop'), 'Bot detenido')} disabled={!running && !paused}>
            <Icon name="stop" size={13} /> {t('Detener')}
          </button>
        </div>
      </div>

      <FirstStepsCard snap={snap} onGoToBot={goToBot} />

      <section className={`basic-hero ${estado.tono}`} aria-label={t('Estado del bot')}>
        <div className="basic-hero-main">
          <span className={`basic-hero-dot ${running ? 'on' : ''}`} />
          <div>
            <h2>{estado.titulo}</h2>
            <p>{estado.texto}</p>
          </div>
        </div>
        <div className="basic-hero-tags">
          <Pill tone={snap.mode === 'live' ? 'danger' : 'info'}>{snap.mode === 'live' ? t('DINERO REAL') : t('Simulado')}</Pill>
          <Pill tone={running ? 'success' : paused ? 'warn' : 'muted'} dot>
            {running ? t('En marcha') : paused ? t('Pausado') : t('Detenido')}
          </Pill>
          {risk.emergency && <Pill tone="danger">{t('Emergencia activa')}</Pill>}
        </div>
      </section>

      <MarketSessionCard />

      <div className="grid cols-3 basic-metrics">
        <Card bodyClass="tight" className="metric-card metric-hero">
          <Metric label={t('Tu dinero (histórico)')} value={`$${num(risk.equity)}`} size="lg" sub={t('Con todas las configuraciones · empezaste con {amount}', { amount: `$${num(risk.initial_capital, 0)}` })} />
          {equityPoints.length > 1 && (
            <div className="metric-spark" aria-hidden="true">
              <AreaChart points={equityPoints} height={44} />
            </div>
          )}
        </Card>
        <Card bodyClass="tight" className={`metric-card ${enPositivo ? 'tone-pos' : enNegativo ? 'tone-neg' : ''}`}>
          <Metric
            label={t('Resultado de hoy')}
            value={moneySigned(risk.daily_pnl)}
            size="lg"
            tone={enPositivo ? 'pos' : enNegativo ? 'neg' : 'neutral'}
            sub={t('{pct} · {trades} de {max} operaciones', {
              pct: pct(risk.daily_pnl_pct, 2, true),
              trades: risk.trades_today,
              max: risk.max_trades_per_day,
            })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card">
          <Metric
            label={t('Resultado de la configuración actual')}
            value={currentPaper.trades === 0 ? t('Sin datos') : moneySigned(Number(currentPaper.stats.net_profit || 0))}
            size="lg"
            tone={
              currentPaper.trades > 0
                ? Number(currentPaper.stats.net_profit) > 0
                  ? 'pos'
                  : Number(currentPaper.stats.net_profit) < 0
                    ? 'neg'
                    : 'neutral'
                : 'neutral'
            }
            sub={t('{count} operaciones · misma configuración', { count: currentPaper.trades })}
          />
        </Card>
      </div>

      <PaperGoalCard goal={paperGoal} loading={goalLoading} />

      {position && (
        <Card
          className="basic-position"
          title={t('Lo que tiene abierto ahora')}
          actions={<Pill tone={position.direction === 'long' ? 'success' : 'danger'} dot>{position.direction === 'long' ? t('Compra') : t('Venta')}</Pill>}
        >
          <div className="basic-position-grid">
            <div>
              <span className="metric-label">{t('Cantidad')}</span>
              <strong>{t(position.qty === 1 ? '{qty} contrato' : '{qty} contratos', { qty: position.qty })}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Precio de entrada')}</span>
              <strong className="mono">{num(position.entry_price)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Precio actual')}</span>
              <strong className="mono">{num(position.current_price)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Ganancia / pérdida')}</span>
              <strong className={position.unrealized >= 0 ? 'pos' : 'neg'}>{moneySigned(position.unrealized)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Si llega a')}</span>
              <strong className="mono neg">{num(position.stop)}</strong>
            </div>
            <div>
              <span className="metric-label">{t('Objetivo')}</span>
              <strong className="mono pos">{num(position.target)}</strong>
            </div>
          </div>
        </Card>
      )}

      <div className="basic-columns">
        <Card
          title={t('Últimas operaciones')}
          actions={<button type="button" className="btn ghost sm" onClick={() => setMode('avanzado')}>{t('Ver detalle')}</button>}
          noBody
        >
          {recentTrades.length ? (
            <div className="trade-list">
              {recentTrades.slice(0, 6).map((trade) => (
                <SimpleTradeRow key={trade.id} trade={trade} />
              ))}
            </div>
          ) : (
            <Empty title={t('Todavía no hay operaciones')} text={t('Cuando el bot cierre la primera, aparecerá aquí.')} icon="history" />
          )}
        </Card>

        <Card title={t('Historial de la cuenta')} actions={<span className="card-sub">{t('{count} operaciones · todas las configuraciones', { count: stats.trades })}</span>}>
          {equityPoints.length > 1 ? (
            <AreaChart points={equityPoints} height={120} formatValue={formatMoney0} />
          ) : (
            <Empty title={t('Sin curva todavía')} text={t('Se dibuja al cerrar operaciones.')} />
          )}
          <div className="basic-note">
            <Icon name="shield" size={13} />
            <span>
              {t('Cada operación arriesga el')}{' '}
              <strong>{num(snap.settings?.risk?.risk_per_trade_pct ?? 0, 1)}%</strong>{' '}
              {t('de la cuenta y nunca hay más de una posición abierta. Límite de {limit} contratos.', { limit: limiteContratos ?? '—' })}
            </span>
          </div>
        </Card>
      </div>

      <Card className="basic-explain" title={t('¿Qué hace este bot?')} actions={<span className="card-sub">{t('en 3 pasos')}</span>}>
        <ol className="basic-steps">
          <li>
            <span className="basic-step" aria-hidden="true">1</span>
            <div>
              <strong>{t('Mide la primera hora')}</strong>
              <p>{t('Guarda el máximo y el mínimo de {start} a {end} de {zone}. Ese es su rango de referencia.', { start: orStart, end: orEnd, zone: zona })}</p>
            </div>
          </li>
          <li>
            <span className="basic-step" aria-hidden="true">2</span>
            <div>
              <strong>{t('Espera una ruptura con confirmación')}</strong>
              <p>{t('No entra con la primera chispa: exige cierre fuera del rango y que el patrón SMT acompañe.')}</p>
            </div>
          </li>
          <li>
            <span className="basic-step" aria-hidden="true">3</span>
            <div>
              <strong>{t('Gestiona el riesgo por ti')}</strong>
              <p>{t('Coloca stop y objetivo ({tp}) y cierra la posición al final de la sesión.', { tp: tpRrTexto })}</p>
            </div>
          </li>
        </ol>
        <div className="basic-cta">
          <div>
            <strong>{t('¿Quieres ver el gráfico, las fases y la configuración?')}</strong>
            <span>{t('Eso está en el modo avanzado. Puedes volver aquí cuando quieras.')}</span>
          </div>
          <button type="button" className="btn primary" onClick={() => setMode('avanzado')}>
            <Icon name="chart" size={14} /> {t('Ver modo avanzado')}
          </button>
        </div>
      </Card>

      <p className="basic-tip">
        {t('Atajos:')} <kbd className="kbd">1</kbd> {t('Inicio')} · <kbd className="kbd">2</kbd> {t('Operaciones')} · <kbd className="kbd">3</kbd> {t('Historial')} ·{' '}
        <kbd className="kbd">?</kbd> {t('Atajos')}
      </p>
      <p className="basic-foot">
        {t('Modo simulado: el bot no envía órdenes a ningún broker. Los resultados pasados no garantizan resultados futuros.')}{' '}
        <button
          type="button"
          className="btn ghost sm"
          style={{ marginLeft: 4, verticalAlign: 'middle' }}
          onClick={() => navigateTo({ page: 'ayuda' })}
        >
          <Icon name="help" size={13} /> {t('¿Dudas? Abre la Ayuda')}
        </button>
      </p>

      <div style={{ marginTop: 14 }}>
        <LabCard snap={snap} />
      </div>
    </div>
  );
}
