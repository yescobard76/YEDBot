import { translate, type Lang } from './i18n';
import type { LabIdeasResponse, LabSliceGroup, LabSlicesResponse } from './types';
import { exitReasonLabel } from './utils';

export const LAB_WEEK_MS = 7 * 24 * 60 * 60 * 1000;
export const LAB_RETRY_MS = 60 * 60 * 1000;

export type LabTone = 'success' | 'danger' | 'warn' | 'info' | 'muted';

export interface FlatSlice extends LabSliceGroup {
  dimension: string;
  dimensionLabel: string;
  groupLabel: string;
}

const DIMENSION_LABELS: Record<string, string> = {
  weekday: 'Día',
  hour: 'Hora',
  atr: 'ATR',
  rsi: 'RSI',
  trend: 'Tendencia',
  smt: 'SMT',
  direction: 'Dirección',
  exit_reason: 'Salida',
};

const WEEKDAY_KEYS: Record<string, string> = {
  mon: 'lun',
  tue: 'mar',
  wed: 'mié',
  thu: 'jue',
  fri: 'vie',
  sat: 'sáb',
  sun: 'dom',
};

const TREND_KEYS: Record<string, string> = {
  up: 'Alcista',
  down: 'Bajista',
  chop: 'Lateral',
};

const SMT_KEYS: Record<string, string> = {
  confirmed: 'confirmado',
  none: 'sin SMT',
  disabled: 'apagado',
};

const DIRECTION_KEYS: Record<string, string> = {
  long: 'Larga',
  short: 'Corta',
};

const ATR_KEYS: Record<string, string> = {
  low: 'menos de 8 pts',
  mid: '8-16 pts',
  high: '16-28 pts',
  very_high: '28 pts o más',
  unknown: 'Sin datos',
};

const RSI_KEYS: Record<string, string> = {
  oversold: 'menos de 30',
  low: '30-50',
  high: '50-70',
  overbought: '70 o más',
  unknown: 'Sin datos',
};

export function sliceDimensionLabel(dimension: string, lang: Lang = 'es'): string {
  return translate(lang, DIMENSION_LABELS[dimension] ?? dimension);
}

export function sliceGroupLabel(
  dimension: string,
  key: string,
  lang: Lang = 'es',
): string {
  if (dimension === 'weekday') return translate(lang, WEEKDAY_KEYS[key] ?? key);
  if (dimension === 'hour') return key === 'unknown' ? translate(lang, 'Sin datos') : `${key}:00`;
  if (dimension === 'atr') return translate(lang, ATR_KEYS[key] ?? key);
  if (dimension === 'rsi') return translate(lang, RSI_KEYS[key] ?? key);
  if (dimension === 'trend') return translate(lang, TREND_KEYS[key] ?? key);
  if (dimension === 'smt') return translate(lang, SMT_KEYS[key] ?? key);
  if (dimension === 'direction') return translate(lang, DIRECTION_KEYS[key] ?? key);
  if (dimension === 'exit_reason') return exitReasonLabel(key, lang);
  return key;
}

export function trustedSlices(
  data: LabSlicesResponse | null,
  lang: Lang = 'es',
): FlatSlice[] {
  if (!data) return [];
  const out: FlatSlice[] = [];
  for (const [dimension, groups] of Object.entries(data.slices)) {
    for (const group of groups) {
      if (group.insufficient || group.n < data.min_n || group.key === 'unknown') continue;
      out.push({
        ...group,
        dimension,
        dimensionLabel: sliceDimensionLabel(dimension, lang),
        groupLabel: sliceGroupLabel(dimension, group.key, lang),
      });
    }
  }
  return out.sort(
    (a, b) => Math.abs(b.t_stat ?? 0) - Math.abs(a.t_stat ?? 0) || b.n - a.n,
  );
}

export function statusLabel(status: string): string {
  if (status === 'testing') return 'Probando';
  if (status === 'passed') return 'Pasó';
  if (status === 'rejected') return 'Falló';
  return 'Pendiente';
}

export function statusTone(status: string): LabTone {
  if (status === 'passed') return 'success';
  if (status === 'rejected') return 'danger';
  if (status === 'testing') return 'info';
  return 'muted';
}

export function runStatusLabel(status: string | null | undefined): string {
  if (status === 'ok') return 'Listo';
  if (status === 'error') return 'Error';
  if (status === 'no_data') return 'Sin datos';
  return 'Sin datos';
}

export function runStatusTone(status: string | null | undefined): LabTone {
  if (status === 'ok') return 'success';
  if (status === 'error') return 'danger';
  if (status === 'no_data') return 'warn';
  return 'muted';
}

export function shouldAutoRun(
  data: LabIdeasResponse | null,
  nowMs: number,
  simulated: boolean,
): boolean {
  if (simulated || !data || !data.llm.configured) return false;
  const lastAttempt = data.last_attempt;
  if (lastAttempt && nowMs - lastAttempt.at * 1000 < LAB_RETRY_MS) return false;
  const lastRun = data.last_run;
  if (lastRun && lastRun.status === 'ok' && nowMs - lastRun.at * 1000 < LAB_WEEK_MS) {
    return false;
  }
  return true;
}
