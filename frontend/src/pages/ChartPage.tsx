import React, { useMemo, useState } from 'react';
import CandleChart from '../components/CandleChart';
import ComparisonChart from '../components/ComparisonChart';
import { PositionPanel, StrategyPanel } from '../components/panels';
import PriceAlertsCard from '../components/PriceAlertsCard';
import { Card, Empty, Pill } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import { dateTimeET, mergeBars, num, pct } from '../utils';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import {
  sameBars,
  sameMarkers,
  sameOpeningRange,
  samePositionLevels,
  sameSeries,
  useStableValue,
} from '../hooks';

const TFS = [1, 5, 15, 30];

export default function ChartPage() {
  const { snap, chartHistory } = useApp();
  const { lang, t } = useI18n();
  const [tf, setTf] = useState(15);
  const [showVwap, setShowVwap] = useState(false);
  const [showAtr, setShowAtr] = useState(false);
  const [scrollToLast, setScrollToLast] = useState(0);
  const snapBars = useStableValue(snap?.chart.bars ?? [], sameBars);
  const bars = useMemo(() => mergeBars(chartHistory, snapBars), [chartHistory, snapBars]);
  const markers = useStableValue(snap?.chart.markers ?? [], sameMarkers);
  const openingRange = useStableValue(snap?.opening_range ?? null, sameOpeningRange);
  const chartPosition = useStableValue(snap?.position ?? null, samePositionLevels);
  const nq = useStableValue(snap?.chart.nq ?? [], sameSeries);
  const es = useStableValue(snap?.chart.es ?? [], sameSeries);
  if (!snap) return null;

  const q = snap.quotes.MNQ;
  const or = openingRange;
  const smt = snap.assessment.smt;
  const change = q?.change || 0;
  const simulated = snap.data?.quality === 'simulated';

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Gráfico')}</h1>
          <p className="page-sub">{t('Velas MNQ, Opening Range, divergencia SMT NQ/ES y niveles de la operación.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone={snap.data?.connected ? 'success' : 'danger'} dot>
            {snap.data?.label ? t(snap.data.label) : t('Sin datos')}
          </Pill>
          <span className="chip">{t('Sesión {date}', { date: snap.session.date || '—' })}</span>
          {smt && <Pill tone="purple">{t('SMT {bias}', { bias: smt.bias === 'bullish' ? t('alcista') : t('bajista') })}</Pill>}
        </div>
      </div>

      {simulated && (
        <div className="banner warn" style={{ marginBottom: 12 }}>
          <Icon name="alert" size={15} />
          <div>
            <strong>{t('Datos simulados de replay.')}</strong>{' '}
            {t('No son cotizaciones reales del mercado. El gráfico se alimenta del motor, no de una maqueta; carga un CSV histórico real en Configuración → Avanzado para sustituir el replay sintético.')}
          </div>
        </div>
      )}

      {snap.data?.quality === 'historical' && (
        <div className="banner info" style={{ marginBottom: 12 }}>
          <Icon name="chart" size={15} />
          <div>
            <strong>{t('Histórico real cargado desde CSV.')}</strong>{' '}
            {t('{detail}. Es una reproducción de datos históricos, no una cotización en vivo (replay a {speed} velas/s).', {
              detail: translateServerMessage(snap.data.detail, lang),
              speed: num(Number(snap.config.replay_speed) || 0, 1),
            })}
          </div>
        </div>
      )}

      <div className="chart-page">
        <div className="vstack" style={{ gap: 12 }}>
          <Card
            noBody
            title={
              <span className="hstack">
                <span className="symbol-tag"><span className="symbol-dot" /> MNQ</span>
                <span>{q && q.last ? num(q.last, 2) : '—'}</span>
                <span className={change >= 0 ? 'pos' : 'neg'} style={{ fontSize: 11 }}>
                  {change >= 0 ? '+' : ''}{num(change, 2)} ({pct(q?.change_pct || 0, 2, true)})
                </span>
              </span>
            }
            actions={
              <span className="hstack">
                <span className="chip">{or ? `OR ${or.width.toFixed(2)} pts` : t('OR pendiente')}</span>
                <span className="chip">{t('{count} velas 1m', { count: bars.length })}</span>
              </span>
            }
          >
            <div className="chart-toolbar">
              <div className="chart-toolbar-left">
                <div className="segmented" role="group" aria-label={t('Temporalidad')}>
                  {TFS.map((value) => (
                    <button
                      key={value}
                      type="button"
                      className={`seg-btn ${tf === value ? 'active' : ''}`}
                      aria-pressed={tf === value}
                      onClick={() => setTf(value)}
                    >
                      {value}m
                    </button>
                  ))}
                </div>
                <span className="divider" />
                <label className="hstack" style={{ fontSize: 10, color: showVwap ? 'var(--vwap)' : 'var(--text-3)', cursor: 'pointer' }}>
                  <input type="checkbox" checked={showVwap} onChange={(e) => setShowVwap(e.target.checked)} style={{ accentColor: 'var(--vwap)' }} />
                  VWAP
                </label>
                <label className="hstack" style={{ fontSize: 10, color: showAtr ? 'var(--purple)' : 'var(--text-3)', cursor: 'pointer' }}>
                  <input type="checkbox" checked={showAtr} onChange={(e) => setShowAtr(e.target.checked)} style={{ accentColor: 'var(--purple)' }} />
                  ATR
                </label>
              </div>
              <div className="chart-toolbar-right">
                <div className="legend">
                  <span className="legend-item" style={{ color: 'var(--blue)' }}><span className="legend-line" /> ORH {or ? num(or.high) : '—'}</span>
                  <span className="legend-item" style={{ color: 'var(--chart-mid)' }}><span className="legend-line" /> 50% {or ? num(or.mid) : '—'}</span>
                  <span className="legend-item" style={{ color: 'var(--blue)' }}><span className="legend-line" /> ORL {or ? num(or.low) : '—'}</span>
                  {snap.position && (
                    <>
                      <span className="legend-item" style={{ color: 'var(--red)' }}><span className="legend-line" /> SL {num(snap.position.stop)}</span>
                      <span className="legend-item" style={{ color: 'var(--green)' }}><span className="legend-line" /> TP {num(snap.position.target)}</span>
                    </>
                  )}
                </div>
                <button
                  type="button"
                  className="btn sm"
                  onClick={() => setScrollToLast((value) => value + 1)}
                  disabled={!bars.length}
                  title={t('Desplaza el gráfico a la vela más reciente')}
                >
                  <Icon name="chevronRight" size={13} /> {t('Ir a la última vela')}
                </button>
              </div>
            </div>
            <CandleChart
              bars={bars}
              focusStart={snapBars[0]?.t ?? null}
              timeframe={tf}
              openingRange={openingRange}
              markers={markers}
              position={chartPosition}
              referenceLevel={snap.assessment.reference_level}
              showVwap={showVwap}
              showAtr={showAtr}
              height={430}
              scrollToLastRequest={scrollToLast}
            />
          </Card>

          <Card
            noBody
            title={<>{t('NQ vs ES · SMT')} <span className="muted">({t('variación % desde la apertura')})</span></>}
            actions={
              smt ? (
                <Pill tone="purple">{t('Divergencia {bias} confirmada', { bias: smt.bias === 'bullish' ? t('alcista') : t('bajista') })}</Pill>
              ) : (
                <span className="card-sub">{t('Sin divergencia activa')}</span>
              )
            }
          >
            <div className="chart-toolbar">
              <div className="legend">
                <span className="legend-item" style={{ color: 'var(--blue)' }}><span className="legend-line" /> NQ</span>
                <span className="legend-item" style={{ color: 'var(--amber)' }}><span className="legend-line" /> ES</span>
              </div>
              {smt && (
                <span className="muted" style={{ fontSize: 10 }}>
                  NQ {num(smt.primary_prev)} → {num(smt.primary_last)} · ES {num(smt.reference_prev)} → {num(smt.reference_last)}
                </span>
              )}
            </div>
            {nq.length > 1 ? (
              <ComparisonChart nq={nq} es={es} height={170} label={t('Comparación NQ vs ES')} />
            ) : (
              <Empty title={t('Sin datos intermarket')} text={t('Cuando el motor reciba NQ y ES, verás aquí su comparación.')} />
            )}
          </Card>
        </div>

        <div className="dash-side">
          <StrategyPanel snap={snap} />
          <PositionPanel snap={snap} />
          <PriceAlertsCard />
          <Card
            title={<><Icon name="chart" size={14} /> {t('Detalle de señal')}</>}
            actions={snap.assessment.signal ? <Pill tone="success">{t('Validada')}</Pill> : <Pill tone="muted">{t('Sin señal')}</Pill>}
          >
            {snap.assessment.signal ? (
              <>
                <div className="kv">
                  <div className="kv-row"><span className="kv-label">{t('Tipo')}</span><span className="kv-value">{snap.assessment.signal.signal_type}</span></div>
                  <div className="kv-row"><span className="kv-label">{t('Dirección')}</span><span className={`kv-value ${snap.assessment.signal.direction === 'long' ? 'pos' : 'neg'}`}>{snap.assessment.signal.direction === 'long' ? t('Larga') : t('Corta')}</span></div>
                  <div className="kv-row"><span className="kv-label">{t('Activada')}</span><span className="kv-value mono">{dateTimeET(snap.assessment.signal.ts)}</span></div>
                  <div className="kv-row"><span className="kv-label">{t('Entrada')}</span><span className="kv-value mono">{num(snap.assessment.signal.entry_price)}</span></div>
                  <div className="kv-row"><span className="kv-label">{t('Stop / objetivo')}</span><span className="kv-value mono">{num(snap.assessment.signal.stop)} / {num(snap.assessment.signal.target)}</span></div>
                  <div className="kv-row"><span className="kv-label">{t('Referencia')}</span><span className="kv-value mono">{num(snap.assessment.reference_level)}</span></div>
                </div>
                <p className="phase-detail" style={{ marginTop: 8 }}>{translateServerMessage(snap.assessment.signal.entry_reason, lang)}</p>
              </>
            ) : (
              <Empty title={t('Esperando confirmación')} text={t('Revisa el panel de fases para ver qué condición falta.')} icon="clock" />
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
