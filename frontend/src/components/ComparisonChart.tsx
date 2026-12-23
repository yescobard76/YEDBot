import React, { useEffect, useRef } from 'react';
import { ColorType, CrosshairMode, LineStyle, UTCTimestamp, createChart } from 'lightweight-charts';
import { chartPalette, useTheme } from '../theme';
import { dateTimeET } from '../utils';

interface Props {
  nq: Array<{ t: number; c: number }>;
  es: Array<{ t: number; c: number }>;
  height?: number;
  label?: string;
}

function normalize(points: Array<{ t: number; c: number }>) {
  if (!points.length) return [];
  const base = points[0].c || 1;
  return points.map((p) => ({ time: p.t as UTCTimestamp, value: ((p.c - base) / base) * 100 }));
}

function ComparisonChart({ nq, es, height = 150, label }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { resolved } = useTheme();
  const palette = chartPalette(resolved);

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    const chart = createChart(container, {
      width: container.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: palette.text,
        fontFamily: "'Inter', system-ui, sans-serif",
        fontSize: 9,
      },
      grid: {
        vertLines: { color: palette.comparisonGrid },
        horzLines: { color: palette.comparisonGrid },
      },
      rightPriceScale: { borderColor: palette.border, scaleMargins: { top: 0.15, bottom: 0.1 } },
      timeScale: { borderColor: palette.border, timeVisible: true, secondsVisible: true, rightOffset: 4, barSpacing: 4 },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: palette.comparisonCrosshair, style: LineStyle.Dashed, labelBackgroundColor: palette.crosshairLabelBg },
        horzLine: { color: palette.comparisonCrosshair, style: LineStyle.Dashed, labelBackgroundColor: palette.crosshairLabelBg },
      },
      localization: {
        timeFormatter: (t: any) => dateTimeET(Number(t)),
        priceFormatter: (p: number) => `${p.toFixed(2)}%`,
      },
    });
    const nqSeries = chart.addLineSeries({
      color: palette.comparisonNq,
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerRadius: 3,
      priceFormat: { type: 'custom', formatter: (p: number) => `${p.toFixed(2)}%` },
    });
    const esSeries = chart.addLineSeries({
      color: palette.comparisonEs,
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerRadius: 3,
      priceFormat: { type: 'custom', formatter: (p: number) => `${p.toFixed(2)}%` },
    });
    const nqData = normalize(nq);
    const esData = normalize(es);
    nqSeries.setData(nqData);
    esSeries.setData(esData);
    if (nqData.length && esData.length) chart.timeScale().fitContent();

    const observer = new ResizeObserver(() => chart.applyOptions({ width: container.clientWidth }));
    observer.observe(container);
    return () => {
      observer.disconnect();
      chart.remove();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nq, es, height, resolved]);

  return <div ref={ref} role="img" aria-label={label} style={{ width: '100%' }} />;
}

export default React.memo(ComparisonChart);
