import React, { useEffect, useId, useRef } from 'react';
import { Icon, IconName } from '../icons';
import { money, num } from '../utils';
import { useI18n } from '../i18n';

const COLOR_VARS: Record<string, string> = {
  '#18c37e': 'var(--green)',
  '#f6465d': 'var(--red)',
  '#3f8cff': 'var(--blue)',
  '#f3a83b': 'var(--amber)',
  '#a78bfa': 'var(--purple)',
  '#e0b64a': 'var(--vwap)',
  '#8caacd': 'var(--chart-mid)',
  '#637389': 'var(--text-3)',
  '#9aa9bd': 'var(--text-2)',
  '#e9eff8': 'var(--text)',
};

function cssColor(color: string): string {
  return COLOR_VARS[color.toLowerCase()] ?? color;
}

export function Card({
  title,
  sub,
  actions,
  children,
  className = '',
  bodyClass = '',
  noBody = false,
}: {
  title?: React.ReactNode;
  sub?: React.ReactNode;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
  bodyClass?: string;
  noBody?: boolean;
}) {
  const titleId = useId();
  return (
    <section className={`card ${className}`} aria-labelledby={title ? titleId : undefined}>
      {(title || actions) && (
        <header className="card-head">
          <div>
            <h2 className="card-title" id={titleId}>{title}</h2>
            {sub && <div className="card-sub">{sub}</div>}
          </div>
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      {noBody ? children : <div className={`card-body ${bodyClass}`}>{children}</div>}
    </section>
  );
}

export function Metric({
  label,
  value,
  sub,
  tone,
  size,
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  tone?: 'pos' | 'neg' | 'neutral' | '';
  size?: 'sm' | 'lg';
}) {
  return (
    <div className="metric">
      <span className="metric-label">{label}</span>
      <span className={`metric-value ${size || ''} ${tone || ''}`}>{value}</span>
      {sub !== undefined && <span className="metric-sub">{sub}</span>}
    </div>
  );
}

export function Pill({
  tone = 'muted',
  children,
  dot = false,
  className = '',
}: {
  tone?: 'success' | 'danger' | 'warn' | 'info' | 'muted' | 'purple';
  children: React.ReactNode;
  dot?: boolean;
  className?: string;
}) {
  return (
    <span className={`pill ${tone} ${className}`}>
      {dot && <span className={`dot ${tone === 'success' ? 'green' : tone === 'danger' ? 'red' : tone === 'warn' ? 'amber' : 'blue'}`} />}
      {children}
    </span>
  );
}

export function Toggle({
  checked,
  onChange,
  label,
  hint,
  disabled,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  label: React.ReactNode;
  hint?: string;
  disabled?: boolean;
}) {
  return (
    <div className="switch-row">
      <div>
        <div className="switch-label">{label}</div>
        {hint && <div className="hint">{hint}</div>}
      </div>
      <label className="switch">
        <input
          type="checkbox"
          aria-label={typeof label === 'string' ? label : undefined}
          checked={checked}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked)}
        />
        <span className="track" />
      </label>
    </div>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
  width,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
  width?: number;
}) {
  const titleId = useId();
  const { t } = useI18n();
  const dialogRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    const node = dialogRef.current;
    node?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        event.stopPropagation();
        onCloseRef.current();
        return;
      }
      if (event.key !== 'Tab' || !node) return;
      const focusables = Array.from(
        node.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (!focusables.length) {
        event.preventDefault();
        node.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement;
      if (event.shiftKey && (active === first || active === node)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', onKeyDown, true);
    return () => {
      document.removeEventListener('keydown', onKeyDown, true);
      if (previous && typeof previous.focus === 'function' && document.contains(previous)) {
        previous.focus();
      }
    };
  }, [open]);

  if (!open) return null;
  return (
    <div className="modal-backdrop" onMouseDown={onClose}>
      <div
        ref={dialogRef}
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        style={width ? { width: `min(${width}px, 100%)` } : undefined}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <div className="modal-title" id={titleId}>{title}</div>
          <button type="button" className="btn ghost icon" onClick={onClose} aria-label={t('Cerrar')}>
            <Icon name="close" size={15} />
          </button>
        </div>
        <div className="modal-body" tabIndex={0}>{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

export function Empty({
  title,
  text,
  icon = 'chart',
  action,
}: {
  title: string;
  text?: string;
  icon?: IconName;
  action?: React.ReactNode;
}) {
  return (
    <div className="empty">
      <span className="empty-icon"><Icon name={icon} size={20} /></span>
      <strong>{title}</strong>
      {text && <span className="empty-text">{text}</span>}
      {action && <div className="empty-action">{action}</div>}
    </div>
  );
}

export function Skeleton({
  width,
  height = 12,
  radius = 6,
  className = '',
}: {
  width?: number | string;
  height?: number | string;
  radius?: number;
  className?: string;
}) {
  return <span className={`skeleton ${className}`} style={{ width, height, borderRadius: radius }} aria-hidden="true" />;
}

export function SkeletonRows({ rows = 4, label }: { rows?: number; label?: string }) {
  const { t } = useI18n();
  const text = label ?? t('Cargando…');
  return (
    <div className="skeleton-rows" role="status" aria-live="polite" aria-busy="true">
      <span className="sr-only">{text}</span>
      {Array.from({ length: rows }).map((_, index) => (
        <div className="skeleton-row" key={index} aria-hidden="true">
          <Skeleton width={72} height={10} />
          <Skeleton width="30%" height={10} />
          <Skeleton width="18%" height={10} />
          <Skeleton width={54} height={10} />
        </div>
      ))}
    </div>
  );
}

export function SkeletonTable({ rows = 5, cols = 5, label }: { rows?: number; cols?: number; label?: string }) {
  const { t } = useI18n();
  const text = label ?? t('Cargando…');
  return (
    <div className="skeleton-table" role="status" aria-live="polite" aria-busy="true">
      <span className="sr-only">{text}</span>
      {Array.from({ length: rows }).map((_, row) => (
        <div className="skeleton-row" key={row} aria-hidden="true">
          {Array.from({ length: cols }).map((_, col) => (
            <Skeleton key={col} width={col === 0 ? '20%' : `${Math.max(9, Math.round(64 / cols))}%`} height={10} />
          ))}
        </div>
      ))}
    </div>
  );
}

export function Loading({ text }: { text?: string }) {
  const { t } = useI18n();
  const copy = text ?? t('Conectando con el motor…');
  return (
    <div className="loading-screen" role="status" aria-live="polite" aria-busy="true">
      <div className="loading-shell" aria-hidden="true">
        <div className="loading-brand">
          <span className="brand-mark">YED</span>
          <Skeleton width={92} height={10} />
        </div>
        <div className="loading-top">
          <Skeleton width={150} height={28} />
          <Skeleton width={110} height={28} />
          <Skeleton width={130} height={28} />
        </div>
        <div className="loading-grid">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} height={78} radius={14} />
          ))}
        </div>
        <div className="loading-main">
          <Skeleton height={260} radius={14} />
          <Skeleton height={260} radius={14} />
        </div>
      </div>
      <div className="loading-copy">
        <span className="spinner" />
        <span>{copy}</span>
      </div>
    </div>
  );
}

export const AreaChart = React.memo(function AreaChart({
  points,
  height = 120,
  color,
  fill = true,
  formatValue,
}: {
  points: Array<{ ts: number; value: number }>;
  height?: number;
  color?: string;
  fill?: boolean;
  formatValue?: (v: number) => string;
}) {
  const id = useId().replace(/:/g, '');
  const { t } = useI18n();
  if (!points.length) return <Empty title={t('Sin datos todavía')} text={t('La curva se dibuja con operaciones cerradas.')} />;
  const values = points.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || Math.abs(max) || 1;
  const upward = points[points.length - 1].value >= points[0].value;
  const stroke = cssColor(color || (upward ? 'var(--green)' : 'var(--red)'));
  const pad = 6;
  const w = 100;
  const h = 40;
  const coords = points.map((p, i) => {
    const x = points.length === 1 ? w : (i / (points.length - 1)) * w;
    const y = h - pad - ((p.value - min) / span) * (h - pad * 2);
    return [x, y] as const;
  });
  const line = coords.map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${x.toFixed(2)},${y.toFixed(2)}`).join(' ');
  const area = `${line} L${w},${h} L0,${h} Z`;
  const last = coords[coords.length - 1];
  const lastTop = `${(last[1] / h) * 100}%`;
  return (
    <div style={{ position: 'relative' }}>
      <svg
        className="sparkline"
        viewBox={`0 0 ${w} ${h}`}
        preserveAspectRatio="none"
        style={{ height }}
        role="img"
        aria-label={t('Curva de {count} puntos', { count: points.length })}
      >
        <defs>
          <linearGradient id={`grad-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={stroke} stopOpacity="0.34" />
            <stop offset="100%" stopColor={stroke} stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0.25, 0.5, 0.75].map((ratio) => (
          <line key={ratio} x1="0" y1={h * ratio} x2={w} y2={h * ratio} stroke="var(--chart-grid-line)" strokeWidth="0.35" />
        ))}
        {fill && <path d={area} fill={`url(#grad-${id})`} />}
        <path d={line} fill="none" stroke={stroke} strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
      </svg>
      {points.length > 1 && (
        <span className="spark-dot" style={{ top: lastTop, color: stroke }} aria-hidden="true" />
      )}
      {formatValue && (
        <div className="spark-axis">
          <span>{formatValue(min)}</span>
          <span className="spark-last" style={{ color: stroke }}>{formatValue(points[points.length - 1].value)}</span>
        </div>
      )}
    </div>
  );
});

export const BarsChart = React.memo(function BarsChart({
  items,
  height = 140,
  format = (v: number) => money(v, 0, true),
  showEvery = 1,
}: {
  items: Array<{ label: string; value: number }>;
  height?: number;
  format?: (v: number) => string;
  showEvery?: number;
}) {
  const { t } = useI18n();
  if (!items.length) return <Empty title={t('Sin operaciones en el periodo')} />;
  const maxPos = Math.max(0, ...items.map((i) => i.value));
  const maxNeg = Math.max(0, ...items.map((i) => -i.value));
  const total = maxPos + maxNeg || 1;
  const zeroTop = (maxPos / total) * 100;
  return (
    <div className="bars-chart" role="img" aria-label={t('Barras de {count} periodos', { count: items.length })}>
      <div className="bars-plot" style={{ height }}>
        <span className="bars-zero" style={{ top: `${zeroTop}%` }} aria-hidden="true" />
        {items.map((item, idx) => {
          const size = (Math.abs(item.value) / total) * 100;
          const style = item.value >= 0
            ? { bottom: `${100 - zeroTop}%`, height: `${size}%` }
            : { top: `${zeroTop}%`, height: `${size}%` };
          return (
            <div key={`${item.label}-${idx}`} className="bars-col" title={`${item.label}: ${format(item.value)}`}>
              <div className={`bar ${item.value >= 0 ? 'pos' : 'neg'}`} style={style} />
            </div>
          );
        })}
      </div>
      <div className="bars-labels">
        {items.map((item, idx) => (
          <div key={`lbl-${item.label}-${idx}`} className="bars-label">
            {idx % showEvery === 0 ? item.label : ''}
          </div>
        ))}
      </div>
    </div>
  );
});

export const Donut = React.memo(function Donut({
  segments,
  size = 132,
  centerLabel,
  centerSub,
}: {
  segments: Array<{ label: string; value: number; color: string }>;
  size?: number;
  centerLabel: string;
  centerSub?: string;
}) {
  const { t } = useI18n();
  const total = segments.reduce((a, s) => a + s.value, 0);
  const radius = 46;
  const circumference = 2 * Math.PI * radius;
  const gap = segments.filter((seg) => seg.value > 0).length > 1 ? 3 : 0;
  let offset = 0;
  return (
    <div className="hstack" style={{ gap: 20 }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 120 120"
        role="img"
        aria-label={t('Distribución: {items}', { items: segments.map((seg) => `${seg.label} ${seg.value}`).join(', ') })}
      >
        <circle cx="60" cy="60" r={radius} fill="none" stroke="var(--line-soft)" strokeWidth="12" />
        {total > 0 &&
          segments.map((seg) => {
            const fraction = seg.value / total;
            const dash = Math.max(0, fraction * circumference - gap);
            const circle = (
              <circle
                key={seg.label}
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke={cssColor(seg.color)}
                strokeWidth="12"
                strokeDasharray={`${dash} ${circumference - dash}`}
                strokeDashoffset={-offset}
                transform="rotate(-90 60 60)"
                strokeLinecap="round"
              />
            );
            offset += fraction * circumference;
            return circle;
          })}
        <text x="60" y="58" textAnchor="middle" fill="var(--text)" fontSize="18" fontWeight="750">
          {centerLabel}
        </text>
        {centerSub && (
          <text x="60" y="73" textAnchor="middle" fill="var(--text-3)" fontSize="8.5" letterSpacing="0.7">
            {centerSub}
          </text>
        )}
      </svg>
      <div className="vstack" style={{ gap: 8 }}>
        {segments.map((seg) => (
          <div key={`legend-${seg.label}`} className="legend-item" style={{ fontSize: 11.5, color: 'var(--text-2)' }}>
            <span style={{ width: 9, height: 9, borderRadius: 3, background: cssColor(seg.color), display: 'inline-block' }} />
            <span>{seg.label}</span>
            <strong style={{ color: 'var(--text)', marginLeft: 4 }}>{seg.value}</strong>
            <span style={{ color: 'var(--text-3)' }}>{total ? `${((seg.value / total) * 100).toFixed(0)}%` : ''}</span>
          </div>
        ))}
      </div>
    </div>
  );
});

export function Gauge({
  value,
  max = 100,
  label,
  color = 'var(--green)',
  caption,
}: {
  value: number;
  max?: number;
  label: string;
  color?: string;
  caption?: string;
}) {
  const ratio = Math.max(0, Math.min(1, max > 0 ? value / max : 0));
  const r = 52;
  const cx = 66;
  const cy = 66;
  const endX = cx - r * Math.cos(Math.PI * ratio);
  const endY = cy - r * Math.sin(Math.PI * ratio);
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  return (
    <div className="gauge-wrap">
      <svg width="120" height="72" viewBox="0 0 132 76" role="img" aria-label={`${label}: ${num(value, 2)}%`}>
        <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" stroke="var(--line-soft)" strokeWidth="10" strokeLinecap="round" />
        {ticks.map((tick) => {
          const angle = Math.PI * tick;
          const x1 = cx - (r + 8) * Math.cos(angle);
          const y1 = cy - (r + 8) * Math.sin(angle);
          const x2 = cx - (r + 11) * Math.cos(angle);
          const y2 = cy - (r + 11) * Math.sin(angle);
          return <line key={tick} x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--line)" strokeWidth="1.5" strokeLinecap="round" />;
        })}
        {ratio > 0 && (
          <path
            d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${endX} ${endY}`}
            fill="none"
            stroke={cssColor(color)}
            strokeWidth="10"
            strokeLinecap="round"
          />
        )}
        <text x={cx} y={cy - 11} textAnchor="middle" fill="var(--text)" fontSize="20" fontWeight="750">
          {num(value, 2)}%
        </text>
        <text x={cx} y={cy + 5} textAnchor="middle" fill="var(--text-3)" fontSize="9" letterSpacing="0.7">
          {label}
        </text>
      </svg>
      {caption && <div className="gauge-meta"><span className="muted" style={{ fontSize: 11.5 }}>{caption}</span></div>}
    </div>
  );
}

export function StatusRow({
  label,
  status,
  detail,
  tone,
}: {
  label: string;
  status: string;
  detail?: string;
  tone: 'green' | 'red' | 'amber' | 'blue';
}) {
  return (
    <div className="status-item">
      <span className={`dot ${tone}`} style={{ marginTop: 5 }} />
      <div className="status-item-main">
        <div className="status-item-title">
          {label} <span className="muted" style={{ fontWeight: 500 }}>· {status}</span>
        </div>
        {detail && <div className="status-item-sub">{detail}</div>}
      </div>
    </div>
  );
}

export function SectionTitle({ children }: { children: React.ReactNode }) {
  return <div className="section-title">{children}</div>;
}
