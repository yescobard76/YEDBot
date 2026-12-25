import React, { useMemo } from 'react';
import CandleChart from '../components/CandleChart';
import LabCard from '../components/LabCard';
import PaperCurrentCard from '../components/PaperCurrentCard';
import { DaySnapshot, PositionPanel, StrategyPanel } from '../components/panels';
import { AreaChart, Card, Empty, Metric, Pill } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import {
  contractLimitText,
  dateTimeET,
  elapsed,
  exitReasonLabel,
  mergeBars,
  money,
  moneySigned,
  num,
  opsLabel,
  pct,
} from '../utils';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import {
  sameBars,
  sameEquityCurve,
  sameMarkers,
  sameOpeningRange,
  samePositionLevels,
  sameTrades,
  useStableValue,
} from '../hooks';

const formatMoney0 = (v: number) => `$${num(v, 0)}`;

export default function Dashboard() {
  const { snap, chartHistory } = useApp();
  const { lang, t } = useI18n();
  const snapBars = useStableValue(snap?.chart.bars ?? [], sameBars);
  const bars = useMemo(() => mergeBars(chartHistory, snapBars), [chartHistory, snapBars]);
  const markers = useStableValue(snap?.chart.markers ?? [], sameMarkers);
  const openingRange = useStableValue(snap?.opening_range ?? null, sameOpeningRange);
  const chartPosition = useStableValue(snap?.position ?? null, samePositionLevels);
  const recentTrades = useStableValue(snap?.recent_trades ?? [], sameTrades);
  const equityCurve = useStableValue(snap?.stats.equity_curve ?? [], sameEquityCurve);
  const equityPoints = useMemo(() => equityCurve.map((p) => ({ ts: p.ts, value: p.equity })), [equityCurve]);
  const equityPeriod = useMemo(
    () =>
      equityPoints.length > 1
        ? `${dateTimeET(equityPoints[0].ts)} → ${dateTimeET(equityPoints[equityPoints.length - 1].ts)} · ${elapsed(equityPoints[equityPoints.length - 1].ts - equityPoints[0].ts)}`
        : null,
    [equityPoints],
  );
  if (!snap) return null;
  const q = snap.quotes.MNQ;
  const risk = snap.risk;
  const or = openingRange;
  const change = q?.change || 0;
  const stats = snap.stats;
  const historical = snap.historical_series;
  const contractsLabel = contractLimitText(snap.settings?.risk?.max_contracts, lang) ?? t('límite no disponible');

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Inicio')}</h1>
          <p className="page-sub">
            {t('Terminal MNQ · ORB + SMT · sesión {session} · {data}', {
              session: snap.session.date || t('sin iniciar'),
              data: snap.data?.label ? t(snap.data.label) : '',
            })}
          </p>
        </div>
        <div className="page-actions">
          {or ? (
            <Pill tone={or.complete ? 'info' : 'warn'} dot>
              {or.complete ? `OR ${or.high.toFixed(2)} / ${or.low.toFixed(2)}` : t('OR en formación')}
            </Pill>
          ) : (
            <Pill tone="muted">{t('OR pendiente')}</Pill>
          )}
          <Pill tone={snap.position ? 'success' : 'muted'} dot>
            {snap.position ? t('Posición {side}', { side: snap.position.direction === 'long' ? t('larga') : t('corta') }) : t('Sin posición')}
          </Pill>
          <Pill tone={risk.emergency ? 'danger' : 'muted'}>{risk.emergency ? t('Emergencia') : t('Riesgo normal')}</Pill>
        </div>
      </div>

      <div className="grid cols-4" style={{ marginBottom: 12 }}>
        <Card bodyClass="tight" className="metric-card metric-hero">
          <Metric label={t('Equidad (histórico)')} value={`$${num(risk.equity)}`} sub={t('Todas las configuraciones · inicial {amount}', { amount: `$${num(risk.initial_capital, 0)}` })} />
          {equityPoints.length > 1 && (
            <div className="metric-spark" aria-hidden="true">
              <AreaChart points={equityPoints} height={44} />
            </div>
          )}
        </Card>
        <Card bodyClass="tight" className={`metric-card ${risk.daily_pnl > 0 ? 'tone-pos' : risk.daily_pnl < 0 ? 'tone-neg' : ''}`}>
          <Metric
            label={t('P&L del día')}
            value={moneySigned(risk.daily_pnl)}
            tone={risk.daily_pnl > 0 ? 'pos' : risk.daily_pnl < 0 ? 'neg' : 'neutral'}
            sub={t('{pct} · {trades}/{max} operaciones', {
              pct: pct(risk.daily_pnl_pct, 2, true),
              trades: risk.trades_today,
              max: risk.max_trades_per_day,
            })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card tone-info">
          <Metric
            label={t('Riesgo por operación')}
            value={`${num(risk.risk_per_trade_pct, 1)}%`}
            sub={t('Abierto {amount} USD ({pct})', {
              amount: num(risk.risk_open_amount),
              pct: pct(risk.risk_open_pct, 2),
            })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card tone-neg">
          <Metric
            label={t('Drawdown máximo')}
            value={pct(risk.max_drawdown_pct, 2)}
            tone="neg"
            sub={t('Abierto {amount} · Límite diario {limit}', {
              amount: money(-(risk.open_drawdown || 0)),
              limit: `$${num(risk.daily_loss_limit, 0)}`,
            })}
          />
        </Card>
      </div>

      <div className="section-title" style={{ marginTop: 0 }}>
        {t('Rendimiento histórico')}
        <span className="muted" style={{ fontWeight: 400, marginLeft: 6 }}>
          {t('· todas las configuraciones, incluidas las anteriores; la actual va en «Paper actual»')}
        </span>
      </div>

      <div className="grid cols-4" style={{ marginBottom: 12 }}>
        <Card bodyClass="tight" className="metric-card">
          <Metric
            label={t('Profit factor (registrado)')}
            value={stats.trades ? (stats.profit_factor === null ? '∞' : num(stats.profit_factor)) : '—'}
            tone={
              stats.trades
                ? stats.profit_factor === null
                  ? stats.net_profit > 0
                    ? 'pos'
                    : 'neutral'
                  : stats.profit_factor >= 1
                    ? 'pos'
                    : 'neg'
                : 'neutral'
            }
            sub={t('Neto registrado {net} · {ops}', { net: moneySigned(stats.net_profit), ops: opsLabel(stats.trades) })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card">
          <Metric
            label={t('Aciertos')}
            value={pct(stats.win_rate, 1)}
            sub={t('{wins} ganadoras · {losses} perdedoras', { wins: stats.wins, losses: stats.losses })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card">
          <Metric
            label={t('Expectativa')}
            value={moneySigned(stats.expectancy)}
            tone={stats.expectancy > 0 ? 'pos' : stats.expectancy < 0 ? 'neg' : 'neutral'}
            sub={t('R medio {avg} · Total {total} R', { avg: num(stats.avg_r), total: num(stats.total_r) })}
          />
        </Card>
        <Card bodyClass="tight" className="metric-card">
          <Metric
            label={t('Racha perdedora')}
            value={opsLabel(stats.worst_loss_streak)}
            tone={stats.worst_loss_streak >= 5 ? 'neg' : 'neutral'}
            sub={t('Drawdown máx. {pct}', { pct: pct(stats.max_drawdown_pct, 2) })}
          />
        </Card>
      </div>

      {historical && (
        <Card
          noBody
          title={t('Bruto y neto (histórico)')}
          actions={<span className="card-sub">{t('misma serie · {count} operaciones', { count: historical.series[0]?.trades ?? 0 })}</span>}
        >
          <div className="table-wrap" role="region" aria-label={t('Tabla bruto y neto')} tabIndex={0}>
            <table className="table">
              <thead>
                <tr>
                  <th>{t('Métrica')}</th>
                  {historical.series.map((row) => (
                    <th key={row.key} className="right" style={{ whiteSpace: 'normal' }}>
                      {row.key === 'bruto' ? <>{t('Bruto')}<br />({t('precio de señal')})</> : row.key === 'neto' ? <>{t('Neto')}<br />({t('apertura siguiente + costes')})</> : <>{t('Neto 2×')}<br />({t('apertura siguiente + costes')})</>}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>{t('Operaciones')}</td>
                  {historical.series.map((row) => (
                    <td key={row.key} className="right">{row.trades}</td>
                  ))}
                </tr>
                <tr>
                  <td>{t('Neto')}</td>
                  {historical.series.map((row) => (
                    <td key={row.key} className={`right ${row.net_profit >= 0 ? 'pos' : 'neg'}`}>{moneySigned(row.net_profit)}</td>
                  ))}
                </tr>
                <tr>
                  <td>{t('Profit factor')}</td>
                  {historical.series.map((row) => (
                    <td key={row.key} className="right">{row.profit_factor === null ? '∞' : num(row.profit_factor)}</td>
                  ))}
                </tr>
                <tr>
                  <td>{t('Aciertos')}</td>
                  {historical.series.map((row) => (
                    <td key={row.key} className="right">{pct(row.win_rate, 1)}</td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          <div className="muted" style={{ padding: '8px 12px', fontSize: 10.5, lineHeight: 1.5 }}>
            {t('Bruto sin costes. Neto: entrada en la apertura de la vela siguiente, comisión {commission} USD/contrato/lado y {ticks} tick/lado; 2× duplica el deslizamiento. Desglose: comisión {commissionValue} · deslizamiento {slippage} · Δ entrada {entry}.', {
              commission: num(historical.commission_per_contract_side),
              ticks: historical.slippage_ticks,
              commissionValue: moneySigned(historical.breakdown.commission),
              slippage: moneySigned(historical.breakdown.slippage),
              entry: moneySigned(historical.breakdown.entry_price),
            })}
          </div>
        </Card>
      )}

      <PaperCurrentCard snap={snap} />

      <div className="dash">
        <div className="dash-main">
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
              <>
                <span className="chip">15m</span>
                <span className="chip">ORB + SMT</span>
                {snap.assessment.smt && (
                  <Pill tone="purple">{snap.assessment.smt.bias === 'bullish' ? t('SMT alcista') : t('SMT bajista')}</Pill>
                )}
              </>
            }
          >
            <div className="chart-toolbar">
              <div className="legend">
                <span className="legend-item" style={{ color: 'var(--blue)' }}><span className="legend-line" /> ORH {or ? num(or.high) : '—'}</span>
                <span className="legend-item" style={{ color: 'var(--chart-mid)' }}><span className="legend-line" /> 50% {or ? num(or.mid) : '—'}</span>
                <span className="legend-item" style={{ color: 'var(--blue)' }}><span className="legend-line" /> ORL {or ? num(or.low) : '—'}</span>
                <span className="legend-item" style={{ color: 'var(--purple)' }}>● SMT NQ/ES</span>
              </div>
              <span className="muted" style={{ fontSize: 10 }}>
                {snap.assessment.atr ? `ATR ${num(snap.assessment.atr)}` : ''}
              </span>
            </div>
            <div style={{ padding: '0 2px 6px' }}>
              <CandleChart
                bars={bars}
                focusStart={snapBars[0]?.t ?? null}
                timeframe={15}
                openingRange={openingRange}
                markers={markers}
                position={chartPosition}
                referenceLevel={snap.assessment.reference_level}
                height={382}
              />
            </div>
          </Card>

          <div className="dash-bottom">
            <Card
              noBody
              title={<>{t('Posiciones')} <span className="muted">({snap.position ? 1 : 0})</span></>}
              actions={<span className="card-sub">MNQ</span>}
            >
              {snap.position ? (
                <div className="table-wrap" role="region" aria-label={t('Tabla de posiciones abiertas')} tabIndex={0}>
                <table className="table">
                  <thead>
                    <tr>
                      <th>{t('Fecha y hora entrada (ET)')}</th>
                      <th>{t('Dirección')}</th>
                      <th>{t('Cant.')}</th>
                      <th>{t('Entrada')}</th>
                      <th>{t('Actual')}</th>
                      <th>P&L</th>
                      <th>{t('Estado')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td className="mono">{dateTimeET(snap.position.entry_ts)}</td>
                      <td><span className={`pill direction ${snap.position.direction === 'long' ? 'success' : 'danger'}`}>{snap.position.direction === 'long' ? t('Larga') : t('Corta')}</span></td>
                      <td className="strong">{snap.position.qty}</td>
                      <td className="mono">{num(snap.position.entry_price)}</td>
                      <td className="mono">{num(snap.position.current_price)}</td>
                      <td className={snap.position.unrealized >= 0 ? 'pos' : 'neg'}>{moneySigned(snap.position.unrealized)}</td>
                      <td><span className="pill success">{t('Abierta')}</span></td>
                    </tr>
                  </tbody>
                </table>
                </div>
              ) : (
                <Empty
                  title={t('Sin posiciones abiertas')}
                  text={t('Cuando el bot abra una operación verás aquí su entrada, stop y objetivo.')}
                  icon="trades"
                />
              )}
            </Card>

            <Card noBody title={t('Historial reciente (todas las configuraciones)')} actions={<span className="card-sub">{t('incluye anteriores')}</span>}>
              {recentTrades.length ? (
                <div className="table-wrap" role="region" aria-label={t('Tabla de historial reciente')} tabIndex={0}>
                <table className="table">
                  <thead>
                    <tr><th>{t('Fecha y hora (ET)')}</th><th>{t('Dir.')}</th><th>{t('Resultado')}</th><th className="right">R</th><th>{t('Salida')}</th></tr>
                  </thead>
                  <tbody>
                    {recentTrades.slice(0, 5).map((trade) => (
                      <tr key={trade.id}>
                        <td className="mono">
                          <div>{dateTimeET(trade.exit_ts)}</div>
                          <div className="muted" style={{ fontSize: 9.5, marginTop: 2 }}>{t('Entrada {date}', { date: dateTimeET(trade.entry_ts) })}</div>
                        </td>
                        <td><span className={`pill direction ${trade.direction === 'long' ? 'success' : 'danger'}`}>{trade.direction === 'long' ? t('Larga') : t('Corta')}</span></td>
                        <td className={`result ${trade.pnl >= 0 ? 'pos' : 'neg'}`}>{moneySigned(trade.pnl)}</td>
                        <td className={`right ${trade.r_multiple >= 0 ? 'pos' : 'neg'}`}>{num(trade.r_multiple)}</td>
                        <td className="muted">{exitReasonLabel(trade.exit_reason, lang)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                </div>
              ) : (
                <Empty
                  title={t('Sin operaciones cerradas')}
                  text={t('Cuando el bot cierre la primera, aparecerá aquí con su resultado y su R.')}
                  icon="history"
                />
              )}
            </Card>

            <DaySnapshot snap={snap} />

            <Card title={t('Curva de equidad')} actions={<span className="card-sub">{t('{count} operaciones · histórico', { count: snap.stats.trades })}</span>}>
              {equityPoints.length > 1 ? (
                <>
                  <AreaChart points={equityPoints} height={104} formatValue={formatMoney0} />
                  {equityPeriod && <div className="chart-period mono">{equityPeriod}</div>}
                </>
              ) : (
                <Empty title={t('Curva vacía')} text={t('Se dibuja cuando el bot cierra su primera operación.')} />
              )}
            </Card>
          </div>
        </div>

        <div className="dash-side">
          <StrategyPanel snap={snap} />
          <PositionPanel snap={snap} />
          <Card title={t('Sesión y riesgo')} actions={<Icon name="shield" size={14} />}>
            <div className="kv">
              <div className="kv-row"><span className="kv-label">{t('Ventana de operación')}</span><span className="kv-value mono">{snap.session.trade_window_start}–{snap.session.trade_window_end} ET</span></div>
              <div className="kv-row"><span className="kv-label">{t('Cierre de sesión')}</span><span className="kv-value mono">{snap.session.close_time} ET</span></div>
              <div className="kv-row"><span className="kv-label">{t('Operaciones hoy')}</span><span className="kv-value">{risk.trades_today} / {risk.max_trades_per_day}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Máx. contratos')}</span><span className="kv-value" data-testid="contract-limit">{contractsLabel}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Bloqueo actual')}</span><span className={`kv-value ${risk.blocked_reason ? 'amber' : 'pos'}`}>{translateServerMessage(risk.blocked_reason, lang) || t('Ninguno')}</span></div>
              <div className="kv-row"><span className="kv-label">{t('Última actualización')}</span><span className={`kv-value mono ${snap.data?.stale ? 'neg' : 'pos'}`}>{snap.data?.last_bar_ts ? dateTimeET(snap.data.last_bar_ts) : '—'} · {snap.data?.stale ? t('retrasada') : t('válida')}</span></div>
            </div>
          </Card>
        </div>
      </div>

      <div style={{ marginTop: 14 }}>
        <LabCard snap={snap} />
      </div>
    </div>
  );
}
