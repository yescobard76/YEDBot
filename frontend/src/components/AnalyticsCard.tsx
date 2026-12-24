import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import type { AnalyticsResponse, Snapshot } from '../types';
import { money, moneySigned, num, pct } from '../utils';
import { Card, Metric, Pill } from './ui';
import PaperGoalCard from './PaperGoalCard';
import styles from './AnalyticsCard.module.css';

function signedPct(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return `${value > 0 ? '+' : ''}${value.toFixed(digits)}%`;
}

export default function AnalyticsCard({
  snap,
  period,
}: {
  snap?: Snapshot | null;
  period?: string;
}) {
  const { t } = useI18n();
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .analytics(period)
      .then((response) => {
        if (!alive) return;
        setData(response);
        setError(null);
      })
      .catch((e: any) => {
        if (!alive) return;
        setData(null);
        setError(e?.message || 'No se pudo cargar el análisis.');
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [period, snap?.stats.trades]);

  if (error) {
    return (
      <Card
        title={
          <>
            <Icon name="shield" size={14} /> {t('Honestidad del bot')}
          </>
        }
      >
        <div className={`banner danger ${styles.error}`} role="alert">
          <Icon name="alert" size={14} />
          <div>{error}</div>
        </div>
      </Card>
    );
  }

  if (!data) {
    return (
      <Card
        title={
          <>
            <Icon name="shield" size={14} /> {t('Honestidad del bot')}
          </>
        }
        sub={t('Prueba en papel, costos, comparación con el mercado, calidad de salida y riesgo de ruina.')}
      >
        <p className={styles.hint}>{loading ? t('Cargando…') : t('Sin datos todavía.')}</p>
      </Card>
    );
  }

  const { paper_goal: goal, cost_stress: cost, benchmark: bench, exit_quality: exits, risk_sizing: risk } = data;

  return (
    <div className="grid" style={{ gap: 12 }}>
      <PaperGoalCard goal={goal} loading={loading} />

      <Card
        title={
          <>
            <Icon name="stats" size={14} /> {t('Costos y comparación con el mercado')}
          </>
        }
        sub={t('Qué pasa si las comisiones o el deslizamiento suben, y si era mejor solo comprar y esperar.')}
      >
        <div className={styles.metrics}>
          <Metric label={t('Neto antes de comisiones')} value={moneySigned(cost.net_before_fees)} tone={cost.net_before_fees >= 0 ? 'pos' : 'neg'} />
          <Metric label={t('Comisiones')} value={money(cost.fees_total)} sub={t('{share}% de lo bruto', { share: num(cost.fees_share_of_gross_pct ?? 0, 1) })} />
          <Metric
            label={t('Comisión de equilibrio')}
            value={cost.break_even_fee_multiple === null ? '—' : `${num(cost.break_even_fee_multiple)}×`}
            sub={t('Veces la comisión actual')}
          />
          <Metric
            label={t('Contra comprar y esperar')}
            value={bench.available ? signedPct(bench.difference_pct) : '—'}
            tone={bench.available ? (bench.outperformed ? 'pos' : 'neg') : 'neutral'}
            sub={bench.available ? t('Bot {bot}% vs mercado {market}%', { bot: num(bench.bot_return_pct ?? 0), market: num(bench.buy_hold_return_pct ?? 0) }) : t('Sin datos')}
          />
        </div>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>{t('Si las comisiones suben')}</h3>
          <div className="table-wrap" role="region" aria-label={t('Tabla de comisiones')} tabIndex={0}>
            <table className="table">
              <thead>
                <tr>
                  <th>{t('Comisión')}</th>
                  <th className="right">{t('Neto')}</th>
                  <th className="right">{t('Cambio')}</th>
                  <th className="right">{t('Profit factor')}</th>
                </tr>
              </thead>
              <tbody>
                {cost.scenarios.map((row) => (
                  <tr key={row.multiple}>
                    <td className="mono">{num(row.multiple, 1)}×</td>
                    <td className={`right ${row.net >= 0 ? 'pos' : 'neg'}`}>{moneySigned(row.net)}</td>
                    <td className={`right ${row.delta >= 0 ? 'pos' : 'neg'}`}>{moneySigned(row.delta)}</td>
                    <td className="right">{row.profit_factor === null ? '—' : num(row.profit_factor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>{t('Si el deslizamiento sube')}</h3>
          <div className="table-wrap" role="region" aria-label={t('Tabla de deslizamiento')} tabIndex={0}>
            <table className="table">
              <thead>
                <tr>
                  <th>{t('Bps extra por lado')}</th>
                  <th className="right">{t('Costo extra')}</th>
                  <th className="right">{t('Neto')}</th>
                  <th className="right">{t('Profit factor')}</th>
                </tr>
              </thead>
              <tbody>
                {cost.slippage_scenarios.map((row) => (
                  <tr key={row.bps_per_side}>
                    <td className="mono">{num(row.bps_per_side, 1)}</td>
                    <td className="right neg">{money(-row.extra_cost)}</td>
                    <td className={`right ${row.net >= 0 ? 'pos' : 'neg'}`}>{moneySigned(row.net)}</td>
                    <td className="right">{row.profit_factor === null ? '—' : num(row.profit_factor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {bench.available && bench.window ? (
          <div className={styles.section}>
            <h3 className={styles.sectionTitle}>{t('Bot contra comprar y esperar MNQ')}</h3>
            <div className={styles.metrics}>
              <Metric label={t('Bot')} value={signedPct(bench.bot_return_pct)} tone={(bench.bot_return_pct ?? 0) >= 0 ? 'pos' : 'neg'} sub={moneySigned(bench.bot_pnl ?? 0)} />
              <Metric label={t('Comprar y esperar')} value={signedPct(bench.buy_hold_return_pct)} sub={moneySigned(bench.buy_hold_pnl ?? 0)} />
              <Metric label={t('Caída máxima del bot')} value={pct(bench.bot_max_drawdown_pct ?? 0, 2)} tone="neg" />
              <Metric label={t('Caída máxima del mercado')} value={pct(bench.buy_hold_max_drawdown_pct ?? 0, 2)} tone="neg" />
            </div>
            <p className={styles.hint}>
              {t('Ventana: {start} a {end} · {bars} velas de 1 minuto. El mercado no paga comisiones ni deslizamiento.', {
                start: bench.window.start_ts.slice(0, 10),
                end: bench.window.end_ts.slice(0, 10),
                bars: bench.window.bars,
              })}
            </p>
          </div>
        ) : (
          <p className={styles.hint}>
            {t('No se puede comparar con el mercado: {reason}.', { reason: bench.reason || t('sin velas') })}
          </p>
        )}
      </Card>

      <Card
        title={
          <>
            <Icon name="chart" size={14} /> {t('Calidad de las salidas')}
          </>
        }
        sub={t('Cuánto se movió cada operación a favor y en contra, y cuánto se quedó en la mesa.')}
      >
        {exits.available ? (
          <>
            <div className={styles.metrics}>
              <Metric label={t('MFE medio')} value={`${num(exits.avg_mfe_r ?? 0)} R`} tone="pos" sub={t('A favor')} />
              <Metric label={t('MAE medio')} value={`${num(exits.avg_mae_r ?? 0)} R`} tone="neg" sub={t('En contra')} />
              <Metric label={t('R realizado medio')} value={`${num(exits.avg_realized_r ?? 0)} R`} tone={(exits.avg_realized_r ?? 0) >= 0 ? 'pos' : 'neg'} />
              <Metric label={t('Quedó en la mesa')} value={`${num(exits.left_on_table_r ?? 0)} R`} tone="neg" sub={t('En las ganadoras')} />
            </div>
            <div className={styles.metrics}>
              <Metric
                label={t('Captura de las ganadoras')}
                value={exits.winners.avg_capture_pct === null ? '—' : `${num(exits.winners.avg_capture_pct, 1)}%`}
                sub={t('{count} ganadoras', { count: exits.winners.count })}
              />
              <Metric
                label={t('Devolución media')}
                value={exits.winners.avg_giveback_r === null ? '—' : `${num(exits.winners.avg_giveback_r)} R`}
                sub={t('MFE menos realizado')}
              />
              <Metric
                label={t('Ganadoras que estuvieron en rojo')}
                value={exits.winners.pct_went_negative === null ? '—' : `${num(exits.winners.pct_went_negative, 1)}%`}
                sub={t('Tocaron MAE negativo')}
              />
              <Metric
                label={t('Stops con +0.5R antes')}
                value={exits.stopped.pct_mfe_above_half_r === null ? '—' : `${num(exits.stopped.pct_mfe_above_half_r, 1)}%`}
                sub={t('{count} stops', { count: exits.stopped.count })}
              />
            </div>
            <p className={styles.hint}>{t(exits.note)}</p>
          </>
        ) : (
          <p className={styles.hint}>{t('Sin operaciones con MFE y MAE guardados.')}</p>
        )}
      </Card>

      <Card
        title={
          <>
            <Icon name="shield" size={14} /> {t('Riesgo de ruina y Kelly')}
          </>
        }
        sub={t('Cuánto arriesgar por operación y qué probabilidad hay de perder una parte grande de la cuenta.')}
        actions={
          risk.small_sample ? (
            <Pill tone="warn">{t('Muestra chica')}</Pill>
          ) : risk.ready ? (
            <Pill tone="success">{t('Listo')}</Pill>
          ) : undefined
        }
      >
        <div className={styles.metrics}>
          <Metric
            label={t('Kelly completo')}
            value={risk.kelly_pct === null ? '—' : `${num(risk.kelly_pct)}%`}
            sub={t('Fracción óptima')}
          />
          <Metric label={t('Medio Kelly')} value={risk.half_kelly_pct === null ? '—' : `${num(risk.half_kelly_pct)}%`} />
          <Metric label={t('Cuarto de Kelly')} value={risk.quarter_kelly_pct === null ? '—' : `${num(risk.quarter_kelly_pct)}%`} />
          <Metric
            label={t('Riesgo actual')}
            value={risk.current_risk_pct === null ? '—' : `${num(risk.current_risk_pct, 2)}%`}
            sub={t('Por operación')}
          />
        </div>
        <div className="table-wrap" role="region" aria-label={t('Tabla de riesgo de ruina')} tabIndex={0}>
          <table className="table">
            <thead>
              <tr>
                <th>{t('Riesgo')}</th>
                <th className="right">{t('Ruina')}</th>
                <th className="right">{t('Pierde')}</th>
                <th className="right">{t('Final mediano')}</th>
                <th className="right">{t('P05')}</th>
                <th className="right">{t('DD mediano')}</th>
                <th className="right">{t('DD P95')}</th>
              </tr>
            </thead>
            <tbody>
              {risk.levels.map((level) => (
                <tr key={level.risk_pct}>
                  <td className="mono">{num(level.risk_pct, 2)}%</td>
                  <td className={`right ${level.ruin_probability > 0.05 ? 'neg' : ''}`}>{pct(level.ruin_probability * 100, 1)}</td>
                  <td className="right">{pct(level.loss_probability * 100, 1)}</td>
                  <td className="right">{level.median_final_multiple === null ? '—' : `${num(level.median_final_multiple, 2)}×`}</td>
                  <td className="right">{level.p05_final_multiple === null ? '—' : `${num(level.p05_final_multiple, 2)}×`}</td>
                  <td className="right">{level.median_max_drawdown_pct === null ? '—' : `${num(level.median_max_drawdown_pct, 1)}%`}</td>
                  <td className="right">{level.p95_max_drawdown_pct === null ? '—' : `${num(level.p95_max_drawdown_pct, 1)}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className={styles.hint}>
          {t('Ruina = la cuenta cae {ruin}% o más en {horizon} operaciones. {runs} simulaciones con las operaciones cerradas; es un mapa de estrés, no una promesa.', {
            ruin: num(risk.ruin_pct, 0),
            horizon: risk.horizon,
            runs: risk.runs,
          })}
        </p>
      </Card>
    </div>
  );
}
