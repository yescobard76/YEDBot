import React from 'react';
import { render } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createChart } from 'lightweight-charts';
import { ThemeProvider } from '../theme';
import ComparisonChart from './ComparisonChart';

const mocks = vi.hoisted(() => {
  const makeSeries = () => ({ setData: vi.fn() });
  const timeScale = { fitContent: vi.fn() };
  const chart = {
    addLineSeries: vi.fn(),
    timeScale: vi.fn(() => timeScale),
    applyOptions: vi.fn(),
    remove: vi.fn(),
  };
  return { makeSeries, timeScale, chart };
});

vi.mock('lightweight-charts', () => ({
  ColorType: { Solid: 'solid' },
  CrosshairMode: { Normal: 0 },
  LineStyle: { Dashed: 2 },
  createChart: vi.fn(() => mocks.chart),
}));

let observerCallback: (() => void) | null = null;

class FakeResizeObserver {
  constructor(callback: () => void) {
    observerCallback = callback;
  }
  observe = vi.fn();
  disconnect = vi.fn();
  unobserve = vi.fn();
}

describe('ComparisonChart', () => {
  let nqSeries: ReturnType<typeof mocks.makeSeries>;
  let esSeries: ReturnType<typeof mocks.makeSeries>;

  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();
    observerCallback = null;
    nqSeries = mocks.makeSeries();
    esSeries = mocks.makeSeries();
    let seriesCalls = 0;
    mocks.chart.addLineSeries
      .mockReset()
      .mockImplementation(() => (seriesCalls++ % 2 === 0 ? nqSeries : esSeries));
    mocks.chart.timeScale.mockReset().mockReturnValue(mocks.timeScale);
    mocks.timeScale.fitContent.mockReset();
    vi.stubGlobal('ResizeObserver', FakeResizeObserver);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('normalizes both series to percentage change from the first close', () => {
    const { container } = render(
      <ComparisonChart
        nq={[
          { t: 1, c: 100 },
          { t: 2, c: 110 },
        ]}
        es={[
          { t: 1, c: 200 },
          { t: 2, c: 190 },
        ]}
      />,
    );

    expect(container.firstChild).toBeInstanceOf(HTMLDivElement);
    expect(vi.mocked(createChart).mock.calls[0][1]).toMatchObject({ height: 150 });
    expect(nqSeries.setData).toHaveBeenCalledWith([
      { time: 1, value: 0 },
      { time: 2, value: 10 },
    ]);
    expect(esSeries.setData).toHaveBeenCalledWith([
      { time: 1, value: 0 },
      { time: 2, value: -5 },
    ]);
    expect(mocks.timeScale.fitContent).toHaveBeenCalledTimes(1);
  });

  it('handles empty series and a zero base without fitting the chart', () => {
    render(<ComparisonChart nq={[]} es={[{ t: 1, c: 0 }, { t: 2, c: 3 }]} height={220} />);

    expect(vi.mocked(createChart).mock.calls[0][1]).toMatchObject({ height: 220 });
    expect(nqSeries.setData).toHaveBeenCalledWith([]);
    expect(esSeries.setData).toHaveBeenCalledWith([
      { time: 1, value: -100 },
      { time: 2, value: 200 },
    ]);
    expect(mocks.timeScale.fitContent).not.toHaveBeenCalled();
  });

  it('uses the Papel palette when the default light theme is active', () => {
    window.localStorage.setItem('yed.ui.theme', 'papel');
    render(
      <ThemeProvider>
        <ComparisonChart nq={[{ t: 1, c: 100 }]} es={[{ t: 1, c: 200 }]} />
      </ThemeProvider>,
    );

    expect(vi.mocked(createChart).mock.calls[0][1]).toMatchObject({
      layout: { textColor: '#4a4238' },
      grid: { vertLines: { color: 'rgba(27,24,21,0.08)' } },
    });
    expect(mocks.chart.addLineSeries).toHaveBeenCalledWith(expect.objectContaining({ color: '#b03409' }));
    expect(mocks.chart.addLineSeries).toHaveBeenCalledWith(expect.objectContaining({ color: '#8a5300' }));
  });

  it('updates the chart on resize and cleans up on unmount', () => {
    const { rerender, unmount } = render(
      <ComparisonChart nq={[{ t: 1, c: 100 }]} es={[{ t: 1, c: 200 }]} />,
    );
    expect(observerCallback).not.toBeNull();
    observerCallback?.();
    expect(mocks.chart.applyOptions).toHaveBeenCalledWith({ width: 0 });

    rerender(
      <ComparisonChart
        nq={[
          { t: 1, c: 100 },
          { t: 2, c: 105 },
        ]}
        es={[
          { t: 1, c: 200 },
          { t: 2, c: 210 },
        ]}
      />,
    );
    expect(nqSeries.setData).toHaveBeenLastCalledWith([
      { time: 1, value: 0 },
      { time: 2, value: 5 },
    ]);
    expect(esSeries.setData).toHaveBeenLastCalledWith([
      { time: 1, value: 0 },
      { time: 2, value: 5 },
    ]);

    unmount();
    expect(mocks.chart.remove).toHaveBeenCalledTimes(2);
  });
});
