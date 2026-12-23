import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Icon, IconName } from './icons';
import { useI18n } from './i18n';

export type ThemePreference = 'auto' | 'light' | 'dark';
export type ResolvedTheme = 'light' | 'dark';

export const THEME_STORAGE_KEY = 'yed.ui.theme';
export const DEFAULT_THEME: ThemePreference = 'dark';
const LIGHT_QUERY = '(prefers-color-scheme: light)';

export function readStoredTheme(): ThemePreference {
  try {
    const value = window.localStorage.getItem(THEME_STORAGE_KEY);
    return value === 'auto' || value === 'light' || value === 'dark' ? value : DEFAULT_THEME;
  } catch {
    return DEFAULT_THEME;
  }
}

export function prefersLight(): boolean {
  try {
    return typeof window.matchMedia === 'function' && window.matchMedia(LIGHT_QUERY).matches;
  } catch {
    return false;
  }
}

export function resolveTheme(preference: ThemePreference, systemLight = prefersLight()): ResolvedTheme {
  if (preference === 'auto') return systemLight ? 'light' : 'dark';
  return preference;
}

export function applyTheme(resolved: ResolvedTheme): void {
  if (typeof document === 'undefined') return;
  document.documentElement.setAttribute('data-theme', resolved);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', resolved === 'light' ? '#f4f6fa' : '#0a1f2f');
}

type ThemeContextValue = {
  theme: ThemePreference;
  resolved: ResolvedTheme;
  setTheme: (theme: ThemePreference) => void;
};

const ThemeContext = createContext<ThemeContextValue>({
  theme: DEFAULT_THEME,
  resolved: 'dark',
  setTheme: () => undefined,
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemePreference>(readStoredTheme);
  const [systemLight, setSystemLight] = useState<boolean>(prefersLight);

  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return;
    const media = window.matchMedia(LIGHT_QUERY);
    const onChange = (event: MediaQueryListEvent) => setSystemLight(event.matches);
    setSystemLight(media.matches);
    if (typeof media.addEventListener === 'function') {
      media.addEventListener('change', onChange);
      return () => media.removeEventListener('change', onChange);
    }
    media.addListener?.(onChange);
    return () => media.removeListener?.(onChange);
  }, []);

  const resolved = resolveTheme(theme, systemLight);

  useEffect(() => {
    applyTheme(resolved);
  }, [resolved]);

  const setTheme = useCallback((next: ThemePreference) => {
    setThemeState(next);
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      /* almacenamiento no disponible: el tema dura la sesión */
    }
  }, []);

  const value = useMemo(() => ({ theme, resolved, setTheme }), [theme, resolved, setTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}

const OPTIONS: Array<{ value: ThemePreference; label: string; icon: IconName; title: string }> = [
  { value: 'auto', label: 'Auto', icon: 'auto', title: 'Tema automático (sigue el sistema)' },
  { value: 'light', label: 'Claro', icon: 'sun', title: 'Tema claro' },
  { value: 'dark', label: 'Oscuro', icon: 'moon', title: 'Tema oscuro' },
];

export function ThemeSwitch({ showLabels = false }: { showLabels?: boolean }) {
  const { theme, setTheme } = useTheme();
  const { t } = useI18n();
  return (
    <div className={`theme-switch ${showLabels ? 'with-labels' : ''}`} role="group" aria-label={t('Tema de la interfaz')}>
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          className={theme === option.value ? 'active' : ''}
          aria-pressed={theme === option.value}
          aria-label={showLabels ? `${t(option.label)} · ${t(option.title)}` : t(option.title)}
          title={t(option.title)}
          onClick={() => setTheme(option.value)}
        >
          <Icon name={option.icon} size={14} />
          {showLabels && <span>{t(option.label)}</span>}
        </button>
      ))}
    </div>
  );
}

export interface ChartPalette {
  text: string;
  grid: string;
  border: string;
  crosshair: string;
  crosshairLabelBg: string;
  up: string;
  down: string;
  vwap: string;
  atr: string;
  volumeUp: string;
  volumeDown: string;
  orHigh: string;
  orLow: string;
  mid: string;
  entry: string;
  stop: string;
  target: string;
  smt: string;
  retest: string;
  falseBreakout: string;
  orFill: string;
  orStroke: string;
  orLabel: string;
  retestFill: string;
  retestStroke: string;
  retestLabel: string;
  posTpFill: string;
  posSlFill: string;
  posEntry: string;
  comparisonNq: string;
  comparisonEs: string;
  comparisonGrid: string;
  comparisonCrosshair: string;
}

const DARK_CHART: ChartPalette = {
  text: '#8293a9',
  grid: 'rgba(255,255,255,0.028)',
  border: '#19232f',
  crosshair: 'rgba(63,140,255,0.35)',
  crosshairLabelBg: '#1d2a39',
  up: '#18c37e',
  down: '#f6465d',
  vwap: '#e0b64a',
  atr: '#a78bfa',
  volumeUp: 'rgba(24,195,126,0.32)',
  volumeDown: 'rgba(246,70,93,0.32)',
  orHigh: 'rgba(63,140,255,0.85)',
  orLow: 'rgba(63,140,255,0.55)',
  mid: 'rgba(140,170,205,0.55)',
  entry: '#3f8cff',
  stop: '#f6465d',
  target: '#18c37e',
  smt: '#a78bfa',
  retest: '#5aa9ff',
  falseBreakout: '#f3a83b',
  orFill: 'rgba(63,140,255,0.07)',
  orStroke: 'rgba(63,140,255,0.32)',
  orLabel: 'rgba(156,196,255,0.8)',
  retestFill: 'rgba(167,139,250,0.10)',
  retestStroke: 'rgba(167,139,250,0.35)',
  retestLabel: 'rgba(196,181,253,0.85)',
  posTpFill: 'rgba(24,195,126,0.10)',
  posSlFill: 'rgba(246,70,93,0.10)',
  posEntry: 'rgba(63,140,255,0.5)',
  comparisonNq: '#3f8cff',
  comparisonEs: '#f3a83b',
  comparisonGrid: 'rgba(255,255,255,0.025)',
  comparisonCrosshair: 'rgba(63,140,255,0.3)',
};

const LIGHT_CHART: ChartPalette = {
  text: '#4a5a70',
  grid: 'rgba(15,23,42,0.06)',
  border: '#d5dde8',
  crosshair: 'rgba(37,99,235,0.45)',
  crosshairLabelBg: '#1e3a8a',
  up: '#0e9f6e',
  down: '#dc3d52',
  vwap: '#b7791f',
  atr: '#6d4fd6',
  volumeUp: 'rgba(14,159,110,0.28)',
  volumeDown: 'rgba(220,61,82,0.28)',
  orHigh: 'rgba(37,99,235,0.85)',
  orLow: 'rgba(37,99,235,0.55)',
  mid: 'rgba(71,85,105,0.55)',
  entry: '#2563eb',
  stop: '#c92a3f',
  target: '#0e9f6e',
  smt: '#5b3fc4',
  retest: '#2563eb',
  falseBreakout: '#9a5b00',
  orFill: 'rgba(37,99,235,0.08)',
  orStroke: 'rgba(37,99,235,0.35)',
  orLabel: 'rgba(30,64,175,0.9)',
  retestFill: 'rgba(109,79,214,0.10)',
  retestStroke: 'rgba(109,79,214,0.4)',
  retestLabel: 'rgba(76,49,160,0.9)',
  posTpFill: 'rgba(14,159,110,0.10)',
  posSlFill: 'rgba(220,61,82,0.10)',
  posEntry: 'rgba(37,99,235,0.55)',
  comparisonNq: '#2563eb',
  comparisonEs: '#9a5b00',
  comparisonGrid: 'rgba(15,23,42,0.06)',
  comparisonCrosshair: 'rgba(37,99,235,0.4)',
};

export function chartPalette(resolved: ResolvedTheme): ChartPalette {
  return resolved === 'light' ? LIGHT_CHART : DARK_CHART;
}
