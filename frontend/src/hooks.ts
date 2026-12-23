import { useRef } from 'react';
import type { EquityPoint, Marker, OHLC, OpeningRange, Position, Trade } from './types';

/**
 * Devuelve la referencia anterior mientras el contenido no cambie.
 *
 * El snapshot del WebSocket trae objetos nuevos en cada tick aunque los datos
 * sean los mismos. Con esto los hijos memoizados (gráficos, tablas) no se
 * vuelven a renderizar ni reejecutan sus efectos en cada snapshot.
 */
export function useStableValue<T>(value: T, isEqual: (a: T, b: T) => boolean): T {
  const ref = useRef(value);
  if (!isEqual(ref.current, value)) ref.current = value;
  return ref.current;
}

export function sameBars(a: OHLC[], b: OHLC[]): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let index = 0; index < a.length; index += 1) {
    const x = a[index];
    const y = b[index];
    if (x.t !== y.t || x.o !== y.o || x.h !== y.h || x.l !== y.l || x.c !== y.c || x.v !== y.v) {
      return false;
    }
  }
  return true;
}

export function sameSeries(
  a: Array<{ t: number; c: number }>,
  b: Array<{ t: number; c: number }>,
): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let index = 0; index < a.length; index += 1) {
    if (a[index].t !== b[index].t || a[index].c !== b[index].c) return false;
  }
  return true;
}

export function sameEquityCurve(a: EquityPoint[], b: EquityPoint[]): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let index = 0; index < a.length; index += 1) {
    if (a[index].ts !== b[index].ts || a[index].equity !== b[index].equity) return false;
  }
  return true;
}

export function sameMarkers(a: Marker[], b: Marker[]): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let index = 0; index < a.length; index += 1) {
    const x = a[index];
    const y = b[index];
    if (x.ts !== y.ts || x.price !== y.price || x.type !== y.type || x.direction !== y.direction || x.label !== y.label) {
      return false;
    }
  }
  return true;
}

export function sameOpeningRange(a: OpeningRange | null, b: OpeningRange | null): boolean {
  if (a === b) return true;
  if (!a || !b) return false;
  return (
    a.date === b.date &&
    a.start_ts === b.start_ts &&
    a.end_ts === b.end_ts &&
    a.high === b.high &&
    a.low === b.low &&
    a.mid === b.mid &&
    a.width === b.width &&
    a.width_pct === b.width_pct &&
    a.bars === b.bars &&
    a.complete === b.complete
  );
}

/** El gráfico solo dibuja los niveles de la posición; el precio actual cambia en cada tick. */
export function samePositionLevels(a: Position | null, b: Position | null): boolean {
  if (a === b) return true;
  if (!a || !b) return false;
  return (
    a.id === b.id &&
    a.entry_ts === b.entry_ts &&
    a.entry_price === b.entry_price &&
    a.stop === b.stop &&
    a.target === b.target
  );
}

export function sameTrades(a: Trade[], b: Trade[]): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let index = 0; index < a.length; index += 1) {
    const x = a[index];
    const y = b[index];
    if (
      x.id !== y.id ||
      x.symbol !== y.symbol ||
      x.direction !== y.direction ||
      x.qty !== y.qty ||
      x.entry_ts !== y.entry_ts ||
      x.entry_price !== y.entry_price ||
      x.exit_ts !== y.exit_ts ||
      x.exit_price !== y.exit_price ||
      x.stop !== y.stop ||
      x.target !== y.target ||
      x.pnl !== y.pnl ||
      x.r_multiple !== y.r_multiple ||
      x.signal_type !== y.signal_type ||
      x.exit_reason !== y.exit_reason ||
      x.duration_sec !== y.duration_sec ||
      x.notes !== y.notes ||
      x.screenshot !== y.screenshot ||
      (x.tags?.length ?? 0) !== (y.tags?.length ?? 0) ||
      (x.tags ?? []).some((tag, tagIndex) => tag !== (y.tags ?? [])[tagIndex])
    ) {
      return false;
    }
  }
  return true;
}
