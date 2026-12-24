import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api';
import CandleChart from '../components/CandleChart';
import { Card, Empty, Pill, SkeletonRows } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import { OHLC, Trade, TradeBarsResponse } from '../types';
import { dateET, dateTimeET, duration, exitReasonLabel, num, timeET } from '../utils';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';
import { takePendingTradeId } from '../navigation';
import {
  REPLAY_STEP_MS,
  clampReplayIndex,
  formatRMultiple,
  formatTradePnl,
  replayCounter,
  replayMarkers,
  replayPosition,
  replayTrades,
  replayWindow,
  stepReplayIndex,
} from '../replayLogic';
import styles from './ReplayPage.module.css';

const EMPTY_BARS: OHLC[] = [];

export default function ReplayPage() {
  const { snap } = useApp();
  const { lang, t } = useI18n();
  const [rawTrades, setRawTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<UiMessage | null>(null);
  const [reload, setReload] = useState(0);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [barsById, setBarsById] = useState<Record<string, OHLC[]>>({});
  const [barsLoading, setBarsLoading] = useState(false);
  const [barsError, setBarsError] = useState(false);
  const [barsReload, setBarsReload] = useState(0);
  const listRef = useRef<HTMLUListElement>(null);
  const barsCache = useRef(new Map<string, OHLC[]>());
  const pendingTradeId = useRef<string | null>(null);

  const trades = useMemo(() => replayTrades(rawTrades), [rawTrades]);
  const total = trades.length;
  const safeIndex = total ? clampReplayIndex(index, total) : 0;
  const trade = total ? trades[safeIndex] : null;
  const bars = trade ? barsById[trade.id] ?? EMPTY_BARS : EMPTY_BARS;
  const chartBars = useMemo(() => (trade ? replayWindow(bars, trade) : EMPTY_BARS), [bars, trade]);
  const markers = useMemo(() => (trade ? replayMarkers(trade) : []), [trade]);
  const position = useMemo(() => (trade ? replayPosition(trade) : null), [trade]);
  const simulated = snap?.data?.quality === 'simulated';

  useEffect(() => {
    const id = takePendingTradeId();
    if (id) pendingTradeId.current = id;
  }, []);

  useEffect(() => {
    const id = pendingTradeId.current;
    if (!id || !trades.length) return;
    const target = trades.findIndex((item) => item.id === id);
    if (target >= 0) setIndex(target);
    pendingTradeId.current = null;
  }, [trades]);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .trades({ period: 'all', limit: 500 })
      .then((res) => {
        if (!alive) return;
        setRawTrades(Array.isArray(res?.items) ? res.items : []);
        setError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setError(uiServer(err?.message, 'No se pudieron cargar las operaciones'));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [snap?.stats.trades, reload]);

  useEffect(() => {
    if (!trade) {
      setBarsLoading(false);
      setBarsError(false);
      return;
    }
    const cached = barsCache.current.get(trade.id);
    if (cached) {
      setBarsById((prev) => (prev[trade.id] === cached ? prev : { ...prev, [trade.id]: cached }));
      setBarsLoading(false);
      setBarsError(false);
      return;
    }
    let alive = true;
    setBarsLoading(true);
    setBarsError(false);
    api
      .tradeBars(trade.id)
      .then((res: TradeBarsResponse) => {
        if (!alive) return;
        const next = Array.isArray(res?.bars) ? res.bars : [];
        barsCache.current.set(trade.id, next);
        setBarsById((prev) => ({ ...prev, [trade.id]: next }));
      })
      .catch(() => {
        if (alive) setBarsError(true);
      })
      .finally(() => {
        if (alive) setBarsLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [trade?.id, barsReload]);

  const step = useCallback(
    (delta: number) => {
      setPlaying(false);
      setIndex((prev) => stepReplayIndex(prev, delta, total));
    },
    [total],
  );

  const selectTrade = (nextIndex: number) => {
    setPlaying(false);
    setIndex(clampReplayIndex(nextIndex, total));
  };

  const togglePlay = () => {
    if (total < 2) return;
    if (playing) {
      setPlaying(false);
      return;
    }
    if (safeIndex >= total - 1) setIndex(0);
    setPlaying(true);
  };

  const retryBars = () => {
    if (trade) barsCache.current.delete(trade.id);
    setBarsReload((value) => value + 1);
  };

  useEffect(() => {
    if (!playing || total < 2) return;
    const timer = window.setInterval(() => {
      setIndex((prev) => stepReplayIndex(prev, 1, total));
    }, REPLAY_STEP_MS);
    return () => window.clearInterval(timer);
  }, [playing, total]);

  useEffect(() => {
    if (playing && total > 0 && safeIndex >= total - 1) setPlaying(false);
  }, [playing, safeIndex, total]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target as HTMLElement | null;
      if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return;
      if (document.querySelector('[role="dialog"][aria-modal="true"]')) return;
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        step(-1);
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        step(1);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [step]);

  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    const active = list.querySelector<HTMLElement>('[aria-current="true"]');
    if (!active) return;
    const listRect = list.getBoundingClientRect();
    const itemRect = active.getBoundingClientRect();
    if (itemRect.top < listRect.top) {
      list.scrollTop -= listRect.top - itemRect.top;
    } else if (itemRect.bottom > listRect.bottom) {
      list.scrollTop += itemRect.bottom - listRect.bottom;
    }
  }, [safeIndex, total]);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Repetición')}</h1>
          <p className="page-sub">{t('Repasa tus operaciones en papel una por una sobre el gráfico.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone="info">{t('{count} operaciones', { count: total })}</Pill>
          {simulated && <Pill tone="warn">{t('Datos simulados')}</Pill>}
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

      {loading && !total ? (
        <Card title={t('Cargando operaciones…')}>
          <SkeletonRows rows={5} label={t('Cargando operaciones…')} />
        </Card>
      ) : error && !total ? (
        <Card>
          <Empty
            title={t('No se pudieron cargar las operaciones')}
            text={renderUiMessage(error, lang, t)}
            icon="alert"
            action={
              <button type="button" className="btn" onClick={() => setReload((value) => value + 1)}>
                <Icon name="refresh" size={13} /> {t('Reintentar')}
              </button>
            }
          />
        </Card>
      ) : !trade ? (
        <Card>
          <Empty
            title={t('Sin operaciones para repetir')}
            text={t('Cuando el bot cierre operaciones en papel, podrás repasarlas aquí una por una.')}
            icon="replay"
          />
        </Card>
      ) : (
        <div className={styles.layout}>
          <div className="vstack" style={{ gap: 12 }}>
            <Card
              noBody
              title={
                <span className="hstack">
                  <span className="symbol-tag"><span className="symbol-dot" /> {trade.symbol}</span>
                  <span>{dateET(trade.entry_ts, lang)}</span>
                </span>
              }
              actions={
                <span className="hstack">
                  <Pill tone={trade.direction === 'long' ? 'success' : 'danger'}>
                    {trade.direction === 'long' ? t('Larga') : t('Corta')}
                  </Pill>
                  <Pill tone={trade.pnl >= 0 ? 'success' : 'danger'}>{formatTradePnl(trade.pnl)}</Pill>
                </span>
              }
            >
              <div className={styles.player}>
                <div className={styles.controls}>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => step(-1)}
                    disabled={safeIndex <= 0}
                    aria-label={t('Operación anterior')}
                  >
                    <Icon name="chevronLeft" size={14} /> {t('Anterior')}
                  </button>
                  <button
                    type="button"
                    className="btn primary"
                    onClick={togglePlay}
                    disabled={total < 2}
                    aria-label={playing ? t('Pausar repetición') : t('Reproducir repetición')}
                  >
                    <Icon name={playing ? 'pause' : 'play'} size={14} /> {playing ? t('Pausar') : t('Reproducir')}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => step(1)}
                    disabled={safeIndex >= total - 1}
                    aria-label={t('Operación siguiente')}
                  >
                    {t('Siguiente')} <Icon name="chevronRight" size={14} />
                  </button>
                </div>
                <div className={styles.position}>
                  <span className={styles.counter} aria-live="polite">
                    {replayCounter(safeIndex, total, t)}
                  </span>
                  <div
                    className={styles.progress}
                    role="progressbar"
                    aria-valuemin={1}
                    aria-valuemax={total}
                    aria-valuenow={safeIndex + 1}
                    aria-label={t('Progreso de la repetición')}
                  >
                    <span
                      className={styles.progressFill}
                      style={{ width: `${total ? ((safeIndex + 1) / total) * 100 : 0}%` }}
                    />
                  </div>
                  <span className={styles.hint}>{t('Usa ← y → para cambiar de operación.')}</span>
                </div>
              </div>
              <div className={styles.legendRow}>
                <span className="legend-item" style={{ color: 'var(--blue)' }}>
                  <span className="legend-line" /> {t('Entrada')} {num(trade.entry_price)}
                </span>
                <span className="legend-item" style={{ color: 'var(--red)' }}>
                  <span className="legend-line" /> SL {num(trade.stop)}
                </span>
                <span className="legend-item" style={{ color: 'var(--green)' }}>
                  <span className="legend-line" /> TP {num(trade.target)}
                </span>
                <span className="legend-item" style={{ color: trade.pnl >= 0 ? 'var(--green)' : 'var(--red)' }}>
                  <span className="legend-line" /> {t('Salida')} {num(trade.exit_price)}
                </span>
              </div>
              {barsLoading && !bars.length ? (
                <div className={styles.emptyChart} role="status" aria-live="polite">
                  {t('Cargando velas…')}
                </div>
              ) : barsError && !bars.length ? (
                <div className={styles.emptyChart} role="alert">
                  <div>
                    <p>{t('No se pudieron cargar las velas de esta operación.')}</p>
                    <button type="button" className="btn sm" onClick={retryBars}>
                      <Icon name="refresh" size={12} /> {t('Reintentar')}
                    </button>
                  </div>
                </div>
              ) : !bars.length ? (
                <div className={styles.emptyChart}>{t('Sin velas para esta operación.')}</div>
              ) : (
                <CandleChart
                  bars={chartBars}
                  timeframe={1}
                  openingRange={null}
                  markers={markers}
                  position={position}
                  height={430}
                  enableKeyboard={false}
                  resetViewKey={`${trade.id}-${chartBars[0]?.t ?? 0}`}
                  fitAll
                />
              )}
            </Card>
          </div>

          <div className={styles.side}>
            <Card
              title={t('Detalle de la operación')}
              actions={
                <Pill tone={trade.direction === 'long' ? 'success' : 'danger'}>
                  {trade.direction === 'long' ? t('Larga') : t('Corta')}
                </Pill>
              }
            >
              <div className={styles.resultRow}>
                <div>
                  <span className={styles.resultLabel}>{t('Resultado')}</span>
                  <span className={`${styles.resultValue} ${trade.pnl >= 0 ? 'pos' : 'neg'}`}>
                    {formatTradePnl(trade.pnl)}
                  </span>
                </div>
                <div>
                  <span className={styles.resultLabel}>R</span>
                  <span className={`${styles.resultValue} ${trade.r_multiple >= 0 ? 'pos' : 'neg'}`}>
                    {formatRMultiple(trade.r_multiple)}
                  </span>
                </div>
              </div>
              <div className="kv">
                <div className="kv-row">
                  <span className="kv-label">{t('Entrada')}</span>
                  <span className="kv-value mono">{num(trade.entry_price)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Hora de entrada')}</span>
                  <span className="kv-value mono">{dateTimeET(trade.entry_ts)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Salida')}</span>
                  <span className="kv-value mono">{num(trade.exit_price)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Hora de salida')}</span>
                  <span className="kv-value mono">{dateTimeET(trade.exit_ts)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Stop / objetivo')}</span>
                  <span className="kv-value mono">{num(trade.stop)} / {num(trade.target)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Duración')}</span>
                  <span className="kv-value mono">{duration(trade.duration_sec)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Motivo de salida')}</span>
                  <span className="kv-value">{exitReasonLabel(trade.exit_reason, lang)}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Tipo de señal')}</span>
                  <span className="kv-value">{trade.signal_type}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">{t('Cantidad')}</span>
                  <span className="kv-value">{t('{qty} contratos', { qty: trade.qty })}</span>
                </div>
              </div>
              {trade.entry_reason && (
                <p className={styles.entryReason}>
                  <span className={styles.reasonLabel}>{t('Motivo de entrada')}</span>
                  {translateServerMessage(trade.entry_reason, lang)}
                </p>
              )}
            </Card>

            <Card
              title={t('Lista de operaciones')}
              actions={<span className="chip">{total}</span>}
              bodyClass="tight"
            >
              <ul className={styles.tradeList} ref={listRef}>
                {trades.map((item, itemIndex) => {
                  const active = itemIndex === safeIndex;
                  return (
                    <li key={item.id}>
                      <button
                        type="button"
                        className={`${styles.tradeItem} ${active ? styles.tradeItemActive : ''}`}
                        aria-current={active ? 'true' : undefined}
                        aria-label={t('Ir a la operación {index}', { index: itemIndex + 1 })}
                        onClick={() => selectTrade(itemIndex)}
                      >
                        <span className={styles.tradeIndex}>#{itemIndex + 1}</span>
                        <span className={styles.tradeMain}>
                          <span className={styles.tradeDate}>
                            {dateET(item.entry_ts, lang)}{' '}
                            <span className="muted">{timeET(item.entry_ts, false)}</span>
                          </span>
                          <span className={styles.tradeMeta}>
                            {item.direction === 'long' ? t('Larga') : t('Corta')} ·{' '}
                            {exitReasonLabel(item.exit_reason, lang)}
                          </span>
                        </span>
                        <span className={styles.tradeResult}>
                          <span className={item.pnl >= 0 ? 'pos' : 'neg'}>{formatTradePnl(item.pnl)}</span>
                          <span className={`${styles.tradeR} ${item.r_multiple >= 0 ? 'pos' : 'neg'}`}>
                            {formatRMultiple(item.r_multiple)}
                          </span>
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
