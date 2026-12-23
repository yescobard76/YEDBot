import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createChart } from 'lightweight-charts';
import type { Marker, OHLC, OpeningRange, Position } from '../types';
import { ThemeProvider } from '../theme';
import CandleChart from './CandleChart';

const mocks = vi.hoisted(() => {
  const makeSeries = () => ({
    setData: vi.fn((_data: unknown) => {}),
    setMarkers: vi.fn((_markers: Array<Record<string, unknown>>) => {}),
    createPriceLine: vi.fn((options: { title?: string }) => ({ options })),
    removePriceLine: vi.fn((_line: unknown) => {}),
    priceScale: vi.fn(() => ({ applyOptions: vi.fn() })),
    priceToCoordinate: vi.fn(() => 100),
  });
  const timeScale = {
    getVisibleRange: vi.fn(() => null as { from: number; to: number } | null),
    setVisibleRange: vi.fn(),
    fitContent: vi.fn(),
    applyOptions: vi.fn(),
    subscribeVisibleTimeRangeChange: vi.fn(),
    timeToCoordinate: vi.fn(() => 50),
  };
  const priceScale = { width: vi.fn(() => 60), applyOptions: vi.fn() };
  const chart = {
    addCandlestickSeries: vi.fn(),
    addHistogramSeries: vi.fn(),
    addLineSeries: vi.fn(),
    priceScale: vi.fn(() => priceScale),
    timeScale: vi.fn(() => timeScale),
    applyOptions: vi.fn(),
    remove: vi.fn(),
  };
  return { makeSeries, timeScale, priceScale, chart };
});

vi.mock('lightweight-charts', () => ({
  ColorType: { Solid: 'solid' },
  CrosshairMode: { Normal: 0 },
  LineStyle: { Dashed: 2, Solid: 0 },
  createChart: vi.fn(() => mocks.chart),
}));

const BASE = 1_700_000_100;

function makeBars(count: number, start = BASE): OHLC[] {
  return Array.from({ length: count }, (_, index) => ({
    t: start + index * 60,
    o: 100 + index,
    h: 102 + index,
    l: 99 + index,
    c: 101 + index,
    v: 10 + index,
  }));
}

const RANGE: OpeningRange = {
  date: '2026-12-01',
  start_ts: BASE,
  end_ts: BASE + 3600,
  high: 120,
  low: 95,
  mid: 107.5,
  width: 25,
  width_pct: 0.2,
  bars: 60,
  complete: true,
};

const POSITION: Position = {
  id: 'pos-1',
  symbol: 'MNQ',
  direction: 'long',
  qty: 1,
  entry_price: 100,
  entry_ts: BASE,
  stop: 95,
  target: 120,
  initial_stop: 95,
  risk_amount: 10,
  signal_id: 'sig-1',
  signal_type: 'ORB',
  entry_reason: 'ruptura',
  mode: 'paper',
  current_price: 105,
  unrealized: 10,
  r_multiple: 1,
};

class FakeResizeObserver {
  observe = vi.fn();
  disconnect = vi.fn();
  unobserve = vi.fn();
}

describe('CandleChart', () => {
  let candle: ReturnType<typeof mocks.makeSeries>;
  let volume: ReturnType<typeof mocks.makeSeries>;
  let vwapLine: ReturnType<typeof mocks.makeSeries>;
  let atrLine: ReturnType<typeof mocks.makeSeries>;

  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    candle = mocks.makeSeries();
    volume = mocks.makeSeries();
    vwapLine = mocks.makeSeries();
    atrLine = mocks.makeSeries();
    mocks.chart.addCandlestickSeries.mockReset().mockReturnValue(candle);
    mocks.chart.addHistogramSeries.mockReset().mockReturnValue(volume);
    mocks.chart.addLineSeries.mockReset().mockReturnValueOnce(vwapLine).mockReturnValueOnce(atrLine);
    mocks.chart.priceScale.mockReset().mockReturnValue(mocks.priceScale);
    mocks.chart.timeScale.mockReset().mockReturnValue(mocks.timeScale);
    mocks.priceScale.width.mockReset().mockReturnValue(60);
    mocks.priceScale.applyOptions.mockReset();
    mocks.timeScale.getVisibleRange.mockReset().mockReturnValue(null);
    mocks.timeScale.setVisibleRange.mockReset();
    mocks.timeScale.fitContent.mockReset();
    vi.stubGlobal('ResizeObserver', FakeResizeObserver);
    vi.stubGlobal('requestAnimationFrame', (callback: FrameRequestCallback) => {
      callback(0);
      return 0;
    });
    vi.stubGlobal('PointerEvent', MouseEvent);
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('shows the empty state when there are no bars', () => {
    render(
      <CandleChart
        bars={[]}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );

    expect(screen.getByText('Esperando velas de la sesión…')).toBeInTheDocument();
    expect(screen.queryByText('Última vela')).not.toBeInTheDocument();
    expect(candle.setData).toHaveBeenCalledWith([]);
    expect(volume.setData).toHaveBeenCalledWith([]);
    expect(mocks.chart.remove).not.toHaveBeenCalled();
  });

  it('aggregates bars, draws levels and deduplicates markers', () => {
    const bars = makeBars(15);
    const markers: Marker[] = [
      { ts: BASE, price: 100, type: 'breakout', direction: 'long', label: 'Ruptura ORH' },
      { ts: BASE, price: 100, type: 'breakout', direction: 'long', label: 'Ruptura ORH' },
      { ts: BASE + 60, price: 100, type: 'smt', direction: 'bearish', label: 'SMT' },
      { ts: BASE + 120, price: 100, type: 'trade_exit', direction: 'long', label: 'TP 2R' },
      { ts: BASE - 600, price: 100, type: 'entry', direction: 'long', label: 'Antigua' },
    ];

    render(
      <CandleChart
        bars={bars}
        timeframe={15}
        openingRange={RANGE}
        markers={markers}
        position={POSITION}
        showVwap
        showAtr
      />,
    );

    expect(screen.getByText('Última vela')).toBeInTheDocument();
    expect(candle.setData).toHaveBeenCalledWith([
      { time: BASE, open: 100, high: 116, low: 99, close: 115 },
    ]);
    expect(volume.setData).toHaveBeenCalledWith([
      { time: BASE, value: 255, color: 'rgba(24,195,126,0.32)' },
    ]);
    expect(vwapLine.setData).toHaveBeenCalled();
    expect(vwapLine.setData.mock.calls[0][0]).toHaveLength(1);
    expect(atrLine.setData).toHaveBeenCalledWith([]);

    const titles = candle.createPriceLine.mock.calls.map((call) => call[0].title);
    expect(titles).toEqual(['ORH', 'ORL', '50%', 'ENT', 'SL', 'TP']);

    const drawn = candle.setMarkers.mock.calls[0][0];
    expect(drawn).toHaveLength(3);
    expect(drawn[0]).toMatchObject({
      time: BASE,
      position: 'belowBar',
      color: '#18c37e',
      shape: 'arrowUp',
      text: 'Ruptura',
    });
    expect(drawn[1]).toMatchObject({
      time: BASE + 60,
      position: 'aboveBar',
      color: '#a78bfa',
      shape: 'circle',
      text: 'SMT',
    });
    expect(drawn[2]).toMatchObject({
      time: BASE + 120,
      position: 'belowBar',
      color: '#18c37e',
      shape: 'square',
      text: 'Salida',
    });
  });

  it('clears vwap and atr lines when the toggles are off', () => {
    render(
      <CandleChart
        bars={makeBars(15)}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );

    expect(vwapLine.setData).toHaveBeenCalledWith([]);
    expect(atrLine.setData).toHaveBeenCalledWith([]);
    expect(candle.createPriceLine).not.toHaveBeenCalled();
  });

  it('focuses the current session when focusStart is provided', () => {
    const bars = makeBars(15);
    const { rerender } = render(
      <CandleChart
        bars={bars}
        focusStart={BASE + 300}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );

    expect(mocks.timeScale.setVisibleRange).toHaveBeenCalledWith({
      from: BASE + 300,
      to: BASE + 15 * 60,
    });
    expect(mocks.timeScale.fitContent).not.toHaveBeenCalled();

    rerender(
      <CandleChart
        bars={bars}
        focusStart={null}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );
    expect(mocks.timeScale.fitContent).not.toHaveBeenCalled();

    const { unmount } = render(
      <CandleChart
        bars={bars}
        focusStart={null}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );
    expect(mocks.timeScale.fitContent).toHaveBeenCalledTimes(1);
    unmount();
  });

  it('keeps the visible range when older bars are prepended', () => {
    const { rerender } = render(
      <CandleChart
        bars={makeBars(60)}
        timeframe={1}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );
    expect(mocks.timeScale.fitContent).toHaveBeenCalledTimes(1);

    mocks.timeScale.getVisibleRange.mockReturnValue({ from: 10, to: 20 });
    rerender(
      <CandleChart
        bars={makeBars(120)}
        timeframe={1}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );
    expect(mocks.timeScale.setVisibleRange).toHaveBeenCalledWith({ from: 10, to: 20 });
  });

  it('falls back to an empty marker list when setMarkers fails', () => {
    candle.setMarkers.mockImplementationOnce(() => {
      throw new Error('marker fuera de rango');
    });
    render(
      <CandleChart
        bars={makeBars(15)}
        timeframe={15}
        openingRange={null}
        markers={[{ ts: BASE, price: 100, type: 'entry', direction: 'long', label: 'Entrada' }]}
        position={null}
      />,
    );

    expect(candle.setMarkers).toHaveBeenCalledTimes(2);
    expect(candle.setMarkers.mock.calls[1][0]).toEqual([]);
  });

  it('uses the light palette when the light theme is active', () => {
    window.localStorage.setItem('yed.ui.theme', 'light');
    render(
      <ThemeProvider>
        <CandleChart
          bars={makeBars(15)}
          timeframe={15}
          openingRange={null}
          markers={[]}
          position={null}
        />
      </ThemeProvider>,
    );

    expect(vi.mocked(createChart).mock.calls[0][1]).toMatchObject({
      layout: { textColor: '#4a5a70' },
      grid: { vertLines: { color: 'rgba(15,23,42,0.06)' } },
      rightPriceScale: { borderColor: '#d5dde8' },
    });
    expect(mocks.chart.addCandlestickSeries).toHaveBeenCalledWith(
      expect.objectContaining({ upColor: '#0e9f6e', downColor: '#dc3d52' }),
    );
    expect(volume.setData).toHaveBeenCalledWith([
      { time: BASE, value: 255, color: 'rgba(14,159,110,0.28)' },
    ]);
  });

  it('restores and persists the price scale width', () => {
    localStorage.setItem('yed.priceScaleWidth', '120');
    render(
      <CandleChart
        bars={makeBars(15)}
        timeframe={15}
        openingRange={null}
        markers={[]}
        position={null}
      />,
    );

    expect(vi.mocked(createChart).mock.calls[0][1]).toMatchObject({
      rightPriceScale: { minimumWidth: 120 },
    });

    const handle = screen.getByRole('separator', { name: 'Ancho de la columna de precios' });
    fireEvent.pointerDown(handle, { clientX: 200 });
    fireEvent.pointerMove(window, { clientX: 150 });
    fireEvent.pointerUp(window);
    expect(mocks.priceScale.applyOptions).toHaveBeenCalledWith({ minimumWidth: 110 });
    expect(localStorage.getItem('yed.priceScaleWidth')).toBe('110');

    fireEvent.doubleClick(handle);
    expect(mocks.priceScale.applyOptions).toHaveBeenCalledWith({ minimumWidth: 0 });
    expect(localStorage.getItem('yed.priceScaleWidth')).toBeNull();
  });
});
