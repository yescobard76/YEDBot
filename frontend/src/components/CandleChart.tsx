import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ColorType,
  CrosshairMode,
  IChartApi,
  IPriceLine,
  ISeriesApi,
  LineStyle,
  MouseEventParams,
  TickMarkType,
  UTCTimestamp,
  createChart,
} from 'lightweight-charts';
import { Marker, OHLC, OpeningRange, Position } from '../types';
import { chartPalette, useTheme } from '../theme';
import { aggregate, atr, dateTimeET, num, tickMarkET, vwap } from '../utils';
import { useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';

interface Props {
  bars: OHLC[];
  focusStart?: number | null;
  timeframe: number;
  openingRange: OpeningRange | null;
  markers: Marker[];
  position: Position | null;
  referenceLevel?: number | null;
  showVwap?: boolean;
  showAtr?: boolean;
  height?: number;
  scrollToLastRequest?: number;
  enableKeyboard?: boolean;
  resetViewKey?: string | number | null;
  fitAll?: boolean;
}

const BAR_SPACING = 4;
const PRICE_WIDTH_KEY = 'yed.priceScaleWidth';

function savedPriceWidth(): number {
  try {
    const value = Number(localStorage.getItem(PRICE_WIDTH_KEY));
    return Number.isFinite(value) && value > 0 ? Math.min(value, 240) : 0;
  } catch {
    return 0;
  }
}

const SHORT_LABEL: Record<string, string> = {
  breakout: 'Ruptura',
  false_breakout: 'Falso',
  smt: 'SMT',
  retest: 'Retesteo',
  entry: 'Entrada',
  trade_entry: 'Entrada',
  trade_exit: 'Salida',
};

function CandleChart({
  bars,
  focusStart = null,
  timeframe,
  openingRange,
  markers,
  position,
  referenceLevel = null,
  showVwap = false,
  showAtr = false,
  height = 420,
  scrollToLastRequest = 0,
  enableKeyboard = true,
  resetViewKey = null,
  fitAll = false,
}: Props) {
  const { resolved } = useTheme();
  const { lang, t } = useI18n();
  const palette = chartPalette(resolved);
  const wrapRef = useRef<HTMLDivElement>(null);
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const handleRef = useRef<HTMLDivElement>(null);
  const priceWidthRef = useRef(0);
  const barsCountRef = useRef(0);
  const candleRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const volumeRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const vwapRef = useRef<ISeriesApi<'Line'> | null>(null);
  const atrRef = useRef<ISeriesApi<'Line'> | null>(null);
  const priceLinesRef = useRef<IPriceLine[]>([]);
  const drawRef = useRef<() => void>(() => {});
  const fittedRef = useRef(false);
  const tfRef = useRef(timeframe);
  const viewKeyRef = useRef(resetViewKey);
  const [crosshairTime, setCrosshairTime] = useState<number | null>(null);
  const crosshairTimeRef = useRef<number | null>(null);
  const agg = useMemo(() => aggregate(bars, timeframe), [bars, timeframe]);
  const aggRef = useRef<OHLC[]>(agg);

  const positionHandle = () => {
    const chart = chartRef.current;
    const handle = handleRef.current;
    if (!chart || !handle) return;
    const width = chart.priceScale('right').width();
    handle.style.right = `${Math.max(0, width - 3)}px`;
    handle.style.opacity = width > 0 ? '1' : '0';
  };

  const startPriceResize = (event: React.PointerEvent<HTMLDivElement>) => {
    const chart = chartRef.current;
    if (!chart) return;
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = chart.priceScale('right').width();
    const onMove = (move: PointerEvent) => {
      const next = Math.max(0, Math.min(240, Math.round(startWidth + startX - move.clientX)));
      priceWidthRef.current = next;
      chart.priceScale('right').applyOptions({ minimumWidth: next });
      positionHandle();
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      document.body.style.cursor = '';
      try {
        if (priceWidthRef.current > 0) localStorage.setItem(PRICE_WIDTH_KEY, String(priceWidthRef.current));
        else localStorage.removeItem(PRICE_WIDTH_KEY);
      } catch {
        /* almacenamiento no disponible */
      }
    };
    document.body.style.cursor = 'col-resize';
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  };

  const resetPriceWidth = () => {
    priceWidthRef.current = 0;
    chartRef.current?.priceScale('right').applyOptions({ minimumWidth: 0 });
    try {
      localStorage.removeItem(PRICE_WIDTH_KEY);
    } catch {
      /* almacenamiento no disponible */
    }
    requestAnimationFrame(positionHandle);
  };

  useEffect(() => {
    const container = chartContainerRef.current;
    const shell = wrapRef.current;
    if (!container || !shell) return;
    fittedRef.current = false;
    const chart = createChart(container, {
      width: container.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: palette.text,
        fontFamily: "'Inter', system-ui, sans-serif",
        fontSize: 10,
      },
      grid: {
        vertLines: { color: palette.grid },
        horzLines: { color: palette.grid },
      },
      rightPriceScale: {
        borderColor: palette.border,
        scaleMargins: { top: 0.06, bottom: 0.24 },
        minimumWidth: savedPriceWidth(),
      },
      timeScale: {
        borderColor: palette.border,
        timeVisible: true,
        secondsVisible: true,
        rightOffset: 4,
        barSpacing: BAR_SPACING,
        fixLeftEdge: false,
        tickMarkFormatter: (time: any, type: TickMarkType) => tickMarkET(Number(time), type),
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: palette.crosshair, width: 1, style: LineStyle.Dashed, labelBackgroundColor: palette.crosshairLabelBg },
        horzLine: { color: palette.crosshair, width: 1, style: LineStyle.Dashed, labelBackgroundColor: palette.crosshairLabelBg },
      },
      localization: {
        timeFormatter: (time: any) => dateTimeET(Number(time)),
        priceFormatter: (p: number) => p.toFixed(2),
      },
      handleScroll: true,
      handleScale: true,
    });

    const candle = chart.addCandlestickSeries({
      upColor: palette.up,
      downColor: palette.down,
      wickUpColor: palette.up,
      wickDownColor: palette.down,
      borderVisible: false,
      priceLineVisible: false,
      lastValueVisible: true,
      priceFormat: { type: 'price', precision: 2, minMove: 0.25 },
    });

    const volume = chart.addHistogramSeries({
      priceFormat: { type: 'volume' },
      priceScaleId: '',
      lastValueVisible: false,
      priceLineVisible: false,
    });
    volume.priceScale().applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });

    const vwapLine = chart.addLineSeries({
      color: palette.vwap,
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
      priceFormat: { type: 'price', precision: 2, minMove: 0.25 },
    });

    const atrLine = chart.addLineSeries({
      color: palette.atr,
      lineWidth: 1,
      priceScaleId: 'atr',
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    });
    chart.priceScale('atr').applyOptions({ scaleMargins: { top: 0.82, bottom: 0.02 }, visible: false });

    chartRef.current = chart;
    priceWidthRef.current = savedPriceWidth();
    candleRef.current = candle;
    volumeRef.current = volume;
    vwapRef.current = vwapLine;
    atrRef.current = atrLine;
    crosshairTimeRef.current = null;
    setCrosshairTime(null);

    const onCrosshairMove = (param: MouseEventParams) => {
      const time = typeof param.time === 'number' ? param.time : null;
      const next = time !== null && aggRef.current.some((b) => b.t === time) ? time : null;
      if (crosshairTimeRef.current === next) return;
      crosshairTimeRef.current = next;
      setCrosshairTime(next);
    };
    chart.subscribeCrosshairMove(onCrosshairMove);

    const resize = () => {
      const current = wrapRef.current;
      if (!current) return;
      chart.applyOptions({ width: current.clientWidth, height });
      requestAnimationFrame(positionHandle);
      drawRef.current();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(shell);
    window.addEventListener('resize', resize);
    chart.timeScale().subscribeVisibleTimeRangeChange(() => drawRef.current());

    return () => {
      observer.disconnect();
      window.removeEventListener('resize', resize);
      chart.unsubscribeCrosshairMove(onCrosshairMove);
      chart.remove();
      chartRef.current = null;
      candleRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resolved]);

  useEffect(() => {
    const chart = chartRef.current;
    const candle = candleRef.current;
    const volume = volumeRef.current;
    if (!chart || !candle || !volume) return;

    aggRef.current = agg;
    const viewChanged = viewKeyRef.current !== resetViewKey;
    if (viewChanged) {
      viewKeyRef.current = resetViewKey;
      fittedRef.current = false;
    }
    const previousRange = chart.timeScale().getVisibleRange();
    const previousCount = barsCountRef.current;
    candle.setData(
      agg.map((b) => ({
        time: b.t as UTCTimestamp,
        open: b.o,
        high: b.h,
        low: b.l,
        close: b.c,
      })),
    );
    volume.setData(
      agg.map((b) => ({
        time: b.t as UTCTimestamp,
        value: b.v,
        color: b.c >= b.o ? palette.volumeUp : palette.volumeDown,
      })),
    );
    barsCountRef.current = agg.length;
    if (previousRange && !viewChanged && agg.length - previousCount > 50) {
      // Al cargar el historial se anteponen velas: conserva el encuadre actual.
      chart.timeScale().setVisibleRange(previousRange);
    }

    if (vwapRef.current) {
      vwapRef.current.setData(showVwap ? vwap(agg).map((p) => ({ time: p.t as UTCTimestamp, value: p.value })) : []);
    }
    if (atrRef.current) {
      atrRef.current.setData(showAtr ? atr(agg, 14).map((p) => ({ time: p.t as UTCTimestamp, value: p.value })) : []);
    }

    priceLinesRef.current.forEach((line) => {
      try {
        candle.removePriceLine(line);
      } catch {
        /* ya eliminada */
      }
    });
    priceLinesRef.current = [];
    const addLine = (price: number, color: string, title: string, style: LineStyle = LineStyle.Dashed) => {
      const line = candle.createPriceLine({
        price,
        color,
        lineWidth: 1,
        lineStyle: style,
        axisLabelVisible: true,
        title,
      });
      priceLinesRef.current.push(line);
    };
    if (openingRange) {
      addLine(openingRange.high, palette.orHigh, 'ORH');
      addLine(openingRange.low, palette.orLow, 'ORL');
      addLine(openingRange.mid, palette.mid, '50%');
    }
    if (position) {
      addLine(position.entry_price, palette.entry, t('ENT'), LineStyle.Solid);
      addLine(position.stop, palette.stop, 'SL');
      addLine(position.target, palette.target, 'TP');
    }

    const colorFor = (m: Marker): string => {
      if (m.type === 'smt') return palette.smt;
      if (m.type === 'trade_exit') return m.label.includes('TP') ? palette.target : palette.stop;
      if (m.type === 'retest') return palette.retest;
      if (m.type === 'false_breakout') return palette.falseBreakout;
      return m.direction === 'short' || m.direction === 'bearish' ? palette.stop : palette.up;
    };
    const sorted = [...markers].filter((m) => m.ts >= (agg[0]?.t ?? 0)).sort((a, b) => a.ts - b.ts);
    const unique: Marker[] = [];
    const seen = new Set<string>();
    for (const m of sorted) {
      const key = `${m.ts}-${m.type}-${m.label}`;
      if (seen.has(key)) continue;
      seen.add(key);
      unique.push(m);
    }
    try {
      candle.setMarkers(
        unique.map((m) => {
          const short = SHORT_LABEL[m.type];
          return {
            time: m.ts as UTCTimestamp,
            position: m.direction === 'short' || m.direction === 'bearish' ? ('aboveBar' as const) : ('belowBar' as const),
            color: colorFor(m),
            shape: m.type === 'smt' ? ('circle' as const) : m.type === 'trade_exit' ? ('square' as const) : ('arrowUp' as const),
            text: short ? t(short) : translateServerMessage(m.label, lang).slice(0, 14),
          };
        }),
      );
    } catch {
      candle.setMarkers([]);
    }

    if (tfRef.current !== timeframe) {
      tfRef.current = timeframe;
      fittedRef.current = false;
      chart.clearCrosshairPosition();
      crosshairTimeRef.current = null;
      setCrosshairTime(null);
    } else if (crosshairTimeRef.current !== null && !agg.some((b) => b.t === crosshairTimeRef.current)) {
      chart.clearCrosshairPosition();
      crosshairTimeRef.current = null;
      setCrosshairTime(null);
    }
    if (!fittedRef.current && agg.length) {
      // El historial puede contener muchas sesiones: encuadra solo la sesión
      // actual para no convertir el gráfico en una línea ilegible.
      const focus = focusStart && focusStart > agg[0].t ? focusStart : null;
      if (focus) {
        chart.timeScale().setVisibleRange({
          from: focus as UTCTimestamp,
          to: (agg[agg.length - 1].t + timeframe * 60) as UTCTimestamp,
        });
      } else {
        chart.timeScale().fitContent();
      }
      if (!fitAll) chart.timeScale().applyOptions({ barSpacing: BAR_SPACING });
      fittedRef.current = true;
    }
    requestAnimationFrame(() => {
      positionHandle();
      drawRef.current();
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [agg, focusStart, timeframe, openingRange, markers, position, showVwap, showAtr, resolved, t, lang, resetViewKey, fitAll]);

  useEffect(() => {
    if (!scrollToLastRequest) return;
    const chart = chartRef.current;
    if (!chart) return;
    chart.clearCrosshairPosition();
    crosshairTimeRef.current = null;
    setCrosshairTime(null);
    chart.timeScale().scrollToRealTime();
  }, [scrollToLastRequest]);

  const draw = () => {
    const canvas = canvasRef.current;
    const chart = chartRef.current;
    const series = candleRef.current;
    const container = wrapRef.current;
    if (!canvas || !chart || !series || !container) return;
    const dpr = window.devicePixelRatio || 1;
    const width = container.clientWidth;
    const h = container.clientHeight;
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, h);

    const xOf = (ts: number) => chart.timeScale().timeToCoordinate(ts as UTCTimestamp);
    const yOf = (price: number) => series.priceToCoordinate(price);
    const last = agg[agg.length - 1];

    // Zona del Opening Range
    if (openingRange && last) {
      const x1 = xOf(openingRange.start_ts);
      const x2 = xOf(openingRange.end_ts);
      const yH = yOf(openingRange.high);
      const yL = yOf(openingRange.low);
      if (x1 !== null && x2 !== null && yH !== null && yL !== null) {
        const left = Math.min(x1, x2);
        const right = Math.max(x1, x2);
        ctx.fillStyle = palette.orFill;
        ctx.fillRect(left, yH, Math.max(right - left, 1), Math.max(yL - yH, 1));
        ctx.strokeStyle = palette.orStroke;
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 4]);
        ctx.strokeRect(left + 0.5, yH + 0.5, Math.max(right - left - 1, 1), Math.max(yL - yH - 1, 1));
        ctx.setLineDash([]);
        ctx.fillStyle = palette.orLabel;
        ctx.font = '600 9px Inter, sans-serif';
        ctx.fillText(t('OPENING RANGE'), left + 7, yH + 13);
      }
    }

    // Zona de retesteo alrededor de la referencia configurada
    if (referenceLevel && last) {
      const startTs = openingRange ? openingRange.end_ts : agg[0]?.t;
      const x1 = startTs ? xOf(startTs) : null;
      const x2 = xOf(last.t);
      const y = yOf(referenceLevel);
      if (x1 !== null && x2 !== null && y !== null) {
        const band = 4;
        ctx.fillStyle = palette.retestFill;
        ctx.fillRect(Math.min(x1, x2), y - band, Math.max(Math.abs(x2 - x1), 1), band * 2);
        ctx.strokeStyle = palette.retestStroke;
        ctx.setLineDash([2, 5]);
        ctx.beginPath();
        ctx.moveTo(Math.min(x1, x2), y);
        ctx.lineTo(Math.max(x1, x2), y);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = palette.retestLabel;
        ctx.font = '600 9px Inter, sans-serif';
        ctx.fillText(t('ZONA DE RETESTEO'), Math.min(x1, x2) + 7, y - 7);
      }
    }

    // Zonas de riesgo y beneficio de la posición abierta
    if (position && last) {
      const x1 = xOf(position.entry_ts);
      const x2 = xOf(last.t);
      const yEntry = yOf(position.entry_price);
      const yTp = yOf(position.target);
      const ySl = yOf(position.stop);
      if (x1 !== null && x2 !== null && yEntry !== null && yTp !== null && ySl !== null) {
        const start = Math.min(x1, x2);
        const right = Math.max(x1, x2) + 6;
        ctx.fillStyle = palette.posTpFill;
        ctx.fillRect(start, Math.min(yEntry, yTp), Math.max(right - start, 1), Math.abs(yTp - yEntry));
        ctx.fillStyle = palette.posSlFill;
        ctx.fillRect(start, Math.min(yEntry, ySl), Math.max(right - start, 1), Math.abs(ySl - yEntry));
        ctx.strokeStyle = palette.posEntry;
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.moveTo(start, yEntry);
        ctx.lineTo(right, yEntry);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
    positionHandle();
  };
  drawRef.current = draw;

  const activeIndex = crosshairTime !== null ? agg.findIndex((b) => b.t === crosshairTime) : -1;
  const activeBar = activeIndex >= 0 ? agg[activeIndex] : agg[agg.length - 1];
  const showCrosshair = activeIndex >= 0;
  const hasVolume = useMemo(() => agg.some((b) => Number.isFinite(b.v) && b.v > 0), [agg]);

  const ensureVisible = (index: number) => {
    const chart = chartRef.current;
    if (!chart) return;
    const scale = chart.timeScale();
    const range = scale.getVisibleLogicalRange();
    if (!range) return;
    const span = range.to - range.from;
    if (span <= 0) return;
    if (index < range.from + 1) {
      const from = Math.max(0, index - 1);
      scale.setVisibleLogicalRange({ from, to: from + span });
    } else if (index > range.to - 1) {
      const to = index + 1;
      scale.setVisibleLogicalRange({ from: to - span, to });
    }
  };

  const moveCrosshair = (index: number) => {
    const chart = chartRef.current;
    const series = candleRef.current;
    if (!chart || !series || !agg.length) return;
    const clamped = Math.max(0, Math.min(agg.length - 1, index));
    ensureVisible(clamped);
    const bar = agg[clamped];
    chart.setCrosshairPosition(bar.c, bar.t as UTCTimestamp, series);
    crosshairTimeRef.current = bar.t;
    setCrosshairTime(bar.t);
  };

  const clearCrosshair = () => {
    chartRef.current?.clearCrosshairPosition();
    crosshairTimeRef.current = null;
    setCrosshairTime(null);
  };

  const zoomChart = (factor: number) => {
    const chart = chartRef.current;
    if (!chart || !agg.length) return;
    const scale = chart.timeScale();
    const range = scale.getVisibleLogicalRange();
    if (!range) return;
    const span = range.to - range.from;
    if (span <= 0) return;
    const minSpan = 4;
    const maxSpan = Math.max(agg.length + 8, 20, span);
    const nextSpan = Math.max(minSpan, Math.min(maxSpan, span * factor));
    const center = activeIndex >= 0 ? activeIndex : (range.from + range.to) / 2;
    const from = Math.max(0, center - nextSpan / 2);
    scale.setVisibleLogicalRange({ from, to: from + nextSpan });
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
    const target = event.target as HTMLElement | null;
    if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return;
    if (!agg.length) return;
    const lastIndex = agg.length - 1;
    const baseIndex = activeIndex >= 0 ? activeIndex : lastIndex;
    switch (event.key) {
      case 'ArrowLeft':
        event.preventDefault();
        moveCrosshair(baseIndex - 1);
        break;
      case 'ArrowRight':
        event.preventDefault();
        moveCrosshair(baseIndex + 1);
        break;
      case 'Home':
        event.preventDefault();
        moveCrosshair(0);
        break;
      case 'End':
        event.preventDefault();
        moveCrosshair(lastIndex);
        break;
      case '+':
      case '=':
        event.preventDefault();
        zoomChart(0.8);
        break;
      case '-':
      case '_':
        event.preventDefault();
        zoomChart(1.25);
        break;
      case 'Escape':
        if (crosshairTime !== null) {
          event.preventDefault();
          clearCrosshair();
        }
        break;
      default:
        break;
    }
  };

  return (
    <div
      className="chart-shell"
      ref={wrapRef}
      style={{ height }}
      role="group"
      aria-label={t('Gráfico de velas MNQ')}
      tabIndex={enableKeyboard ? 0 : -1}
      onKeyDown={enableKeyboard ? handleKeyDown : undefined}
    >
      {enableKeyboard && (
        <span className="sr-only">
          {t('Usa las flechas para mover el cursor, Home y End para ir a la primera o última vela, + y − para zoom y Esc para quitar el cursor.')}
        </span>
      )}
      <div ref={chartContainerRef} style={{ position: 'absolute', inset: 0 }} />
      <canvas ref={canvasRef} className="chart-overlay" style={{ width: '100%', height: '100%' }} />
      <div
        ref={handleRef}
        className="chart-price-handle"
        role="separator"
        aria-orientation="vertical"
        aria-label={t('Ancho de la columna de precios')}
        title={t('Arrastra para expandir o contraer la columna de precios · doble clic para restablecer')}
        onPointerDown={startPriceResize}
        onDoubleClick={resetPriceWidth}
      />
      {bars.length > 0 && activeBar && (
        <div className="chart-ohlc" role="group" aria-label={t('Lectura OHLC de la vela')} title={t('Datos de la vela')}>
          <span className="chart-ohlc-tag">{showCrosshair ? t('Vela') : t('Última vela')}</span>
          <span className="chart-ohlc-time">{dateTimeET(activeBar.t)}</span>
          <span className="chart-ohlc-item" title={t('Apertura')}>
            <span className="chart-ohlc-label">O</span>
            <span className="chart-ohlc-value">{num(activeBar.o)}</span>
          </span>
          <span className="chart-ohlc-item" title={t('Máximo')}>
            <span className="chart-ohlc-label">H</span>
            <span className="chart-ohlc-value">{num(activeBar.h)}</span>
          </span>
          <span className="chart-ohlc-item" title={t('Mínimo')}>
            <span className="chart-ohlc-label">L</span>
            <span className="chart-ohlc-value">{num(activeBar.l)}</span>
          </span>
          <span className="chart-ohlc-item" title={t('Cierre')}>
            <span className="chart-ohlc-label">C</span>
            <span className={`chart-ohlc-value ${activeBar.c >= activeBar.o ? 'pos' : 'neg'}`}>{num(activeBar.c)}</span>
          </span>
          {hasVolume && (
            <span className="chart-ohlc-item" title={t('Volumen')}>
              <span className="chart-ohlc-label">V</span>
              <span className="chart-ohlc-value">{num(activeBar.v, 0)}</span>
            </span>
          )}
        </div>
      )}
      {!bars.length && (
        <div className="chart-empty" style={{ position: 'absolute', inset: 0 }}>
          {t('Esperando velas de la sesión…')}
          <br />
          <span style={{ fontSize: 10 }}>{t('El motor entrega datos por WebSocket en tiempo real.')}</span>
        </div>
      )}
    </div>
  );
}

export default React.memo(CandleChart);
