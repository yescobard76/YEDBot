import React, { createContext, useCallback, useContext, useEffect, useId, useMemo, useRef, useState } from 'react';
import { Icon } from './icons';
import { useI18n } from './i18n';

export type ThemeId = 'papel' | 'menta' | 'cielo' | 'durazno' | 'atardecer' | 'mar' | 'selva' | 'noche';
export type ThemeKind = 'solid' | 'gradient' | 'dark';

export const THEME_STORAGE_KEY = 'yed.ui.theme';
export const DEFAULT_THEME: ThemeId = 'papel';

export interface ThemeCore {
  ink: string;
  ink2: string;
  ink3: string;
  accent: string;
  accent2: string;
  positive: string;
  negative: string;
  warning: string;
  border: string;
  surface: string;
  surface3: string;
  dark: boolean;
}

export interface ThemeDef {
  id: ThemeId;
  label: string;
  labelEn: string;
  kind: ThemeKind;
  themeColor: string;
  swatch: { bg: string; ink: string; accent: string; accent2: string };
  core: ThemeCore;
}

export const THEMES: ThemeDef[] = [
  {
    id: 'papel',
    label: 'Papel',
    labelEn: 'Paper',
    kind: 'solid',
    themeColor: '#f6f1e6',
    swatch: { bg: '#f6f1e6', ink: '#1b1815', accent: '#b03409', accent2: '#0f5f5c' },
    core: {
      ink: '#1b1815', ink2: '#4a4238', ink3: '#6b6152', accent: '#b03409', accent2: '#0f5f5c',
      positive: '#0b6b45', negative: '#b3261e', warning: '#8a5300', border: '#d9cfbb',
      surface: '#fffdf8', surface3: '#e7dfcc', dark: false,
    },
  },
  {
    id: 'menta',
    label: 'Menta',
    labelEn: 'Mint',
    kind: 'solid',
    themeColor: '#eefaf3',
    swatch: { bg: '#eefaf3', ink: '#0d241c', accent: '#0c6e50', accent2: '#b53a0b' },
    core: {
      ink: '#0d241c', ink2: '#2f4a40', ink3: '#4d6a5e', accent: '#0c6e50', accent2: '#b53a0b',
      positive: '#0b6b45', negative: '#b42318', warning: '#8a5300', border: '#c3e3d3',
      surface: '#ffffff', surface3: '#d2eedf', dark: false,
    },
  },
  {
    id: 'cielo',
    label: 'Cielo',
    labelEn: 'Sky',
    kind: 'solid',
    themeColor: '#eef6ff',
    swatch: { bg: '#eef6ff', ink: '#0c1e33', accent: '#0f52d9', accent2: '#b53a0b' },
    core: {
      ink: '#0c1e33', ink2: '#2c425c', ink3: '#4c637d', accent: '#0f52d9', accent2: '#b53a0b',
      positive: '#0b6b45', negative: '#b42318', warning: '#8a5300', border: '#c4dbf2',
      surface: '#ffffff', surface3: '#d2e5fa', dark: false,
    },
  },
  {
    id: 'durazno',
    label: 'Durazno',
    labelEn: 'Peach',
    kind: 'solid',
    themeColor: '#fff3ea',
    swatch: { bg: '#fff3ea', ink: '#2a1a12', accent: '#a63308', accent2: '#0f6b66' },
    core: {
      ink: '#2a1a12', ink2: '#553a2c', ink3: '#745545', accent: '#a63308', accent2: '#0f6b66',
      positive: '#0b6b45', negative: '#b42318', warning: '#8a5300', border: '#f0cdb8',
      surface: '#fffdfb', surface3: '#f7d8c4', dark: false,
    },
  },
  {
    id: 'atardecer',
    label: 'Atardecer',
    labelEn: 'Sunset',
    kind: 'gradient',
    themeColor: '#ffe9d6',
    swatch: { bg: 'linear-gradient(155deg, #ffd9c2, #ffe4c6 45%, #fff3d9)', ink: '#2b160c', accent: '#a63308', accent2: '#0f5f5c' },
    core: {
      ink: '#2b160c', ink2: '#5a3320', ink3: '#7a4a33', accent: '#a63308', accent2: '#0f5f5c',
      positive: '#0b6b45', negative: '#b3261e', warning: '#8a5300', border: '#e8b99c',
      surface: '#fffaf4', surface3: '#fbdcc4', dark: false,
    },
  },
  {
    id: 'mar',
    label: 'Mar',
    labelEn: 'Sea',
    kind: 'gradient',
    themeColor: '#e6f7fb',
    swatch: { bg: 'linear-gradient(160deg, #d6f5f0, #d3eef7 45%, #d6e8ff)', ink: '#07222e', accent: '#0b6e8a', accent2: '#b53a0b' },
    core: {
      ink: '#07222e', ink2: '#1f4454', ink3: '#3c6273', accent: '#0b6e8a', accent2: '#b53a0b',
      positive: '#0b6b45', negative: '#b42318', warning: '#8a5300', border: '#a9d8e6',
      surface: '#f7fdff', surface3: '#d4ecf6', dark: false,
    },
  },
  {
    id: 'selva',
    label: 'Selva',
    labelEn: 'Jungle',
    kind: 'gradient',
    themeColor: '#eef8e4',
    swatch: { bg: 'linear-gradient(160deg, #d9f2d0, #e6f6cf 48%, #f4fad9)', ink: '#10240f', accent: '#2f6b1f', accent2: '#a34a08' },
    core: {
      ink: '#10240f', ink2: '#2f4a2a', ink3: '#4d6a45', accent: '#2f6b1f', accent2: '#a34a08',
      positive: '#0b6b45', negative: '#b42318', warning: '#8a5300', border: '#b9d9a8',
      surface: '#fbfef6', surface3: '#d9eecb', dark: false,
    },
  },
  {
    id: 'noche',
    label: 'Noche',
    labelEn: 'Night',
    kind: 'dark',
    themeColor: '#0b1220',
    swatch: { bg: 'linear-gradient(165deg, #0b1220, #111c2e)', ink: '#f2f5fa', accent: '#f5b942', accent2: '#4fd1c5' },
    core: {
      ink: '#f2f5fa', ink2: '#c2cddd', ink3: '#94a3b8', accent: '#f5b942', accent2: '#4fd1c5',
      positive: '#34d399', negative: '#fb7185', warning: '#fbbf24', border: '#26344d',
      surface: '#121c2e', surface3: '#1e2c45', dark: true,
    },
  },
];

const THEME_MAP: Record<ThemeId, ThemeDef> = Object.fromEntries(
  THEMES.map((def) => [def.id, def]),
) as Record<ThemeId, ThemeDef>;

export function isThemeId(value: unknown): value is ThemeId {
  return typeof value === 'string' && value in THEME_MAP;
}

export function normalizeTheme(value: unknown): ThemeId {
  if (isThemeId(value)) return value;
  if (value === 'dark') return 'noche';
  if (value === 'light' || value === 'auto') return 'papel';
  return DEFAULT_THEME;
}

export function themeDef(id: ThemeId): ThemeDef {
  return THEME_MAP[id] ?? THEME_MAP[DEFAULT_THEME];
}

export function themeName(def: ThemeDef, lang: 'es' | 'en'): string {
  return lang === 'en' ? def.labelEn : def.label;
}

export function readStoredTheme(): ThemeId {
  try {
    return normalizeTheme(window.localStorage.getItem(THEME_STORAGE_KEY));
  } catch {
    return DEFAULT_THEME;
  }
}

export function applyTheme(theme: ThemeId): void {
  if (typeof document === 'undefined') return;
  const def = themeDef(theme);
  document.documentElement.setAttribute('data-theme', def.id);
  document.documentElement.style.colorScheme = def.kind === 'dark' ? 'dark' : 'light';
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', def.themeColor);
}

type ThemeContextValue = {
  theme: ThemeId;
  setTheme: (theme: ThemeId) => void;
};

const ThemeContext = createContext<ThemeContextValue>({
  theme: DEFAULT_THEME,
  setTheme: () => undefined,
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeId>(readStoredTheme);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  const setTheme = useCallback((next: ThemeId) => {
    const id = normalizeTheme(next);
    setThemeState(id);
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, id);
    } catch {
      /* storage unavailable: the theme lasts for this session */
    }
  }, []);

  const value = useMemo(() => ({ theme, setTheme }), [theme, setTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}

export function ThemeSwatch({ def }: { def: ThemeDef }) {
  return (
    <span className="theme-swatch" style={{ background: def.swatch.bg }} aria-hidden="true">
      <span className="theme-swatch-ink" style={{ background: def.swatch.ink }} />
      <span className="theme-swatch-accent" style={{ background: def.swatch.accent }} />
      <span className="theme-swatch-accent2" style={{ background: def.swatch.accent2 }} />
    </span>
  );
}

export function ThemePicker({ className = '' }: { className?: string }) {
  const { theme, setTheme } = useTheme();
  const { lang, t } = useI18n();
  const name = useId();
  return (
    <div className={`theme-picker ${className}`} role="radiogroup" aria-label={t('Tema del panel')}>
      {THEMES.map((def) => {
        const active = theme === def.id;
        return (
          <label key={def.id} className={`theme-option ${active ? 'active' : ''}`} title={themeName(def, lang)}>
            <input
              type="radio"
              name={`yed-theme-${name}`}
              value={def.id}
              checked={active}
              onChange={() => setTheme(def.id)}
            />
            <ThemeSwatch def={def} />
            <span className="theme-option-name">{themeName(def, lang)}</span>
          </label>
        );
      })}
    </div>
  );
}

export function ThemeMenu() {
  const { theme } = useTheme();
  const { lang, t } = useI18n();
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const def = themeDef(theme);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) setOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  return (
    <div className="theme-menu" ref={wrapRef}>
      <button
        ref={triggerRef}
        type="button"
        className="theme-trigger"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label={t('Tema del panel: {name}', { name: themeName(def, lang) })}
        title={t('Cambiar tema')}
        onClick={() => setOpen((value) => !value)}
      >
        <ThemeSwatch def={def} />
        <span className="theme-trigger-chevron" aria-hidden="true">
          <Icon name="chevronRight" size={12} />
        </span>
      </button>
      {open && (
        <div className="theme-popover" role="dialog" aria-label={t('Elegir tema')}>
          <div className="theme-popover-title">{t('Tema')}</div>
          <ThemePicker />
        </div>
      )}
    </div>
  );
}

export function ThemeCycle() {
  const { theme, setTheme } = useTheme();
  const { lang, t } = useI18n();
  const def = themeDef(theme);
  const index = THEMES.findIndex((item) => item.id === theme);
  const next = THEMES[(index + 1) % THEMES.length];
  return (
    <button
      type="button"
      className="btn icon ghost theme-cycle"
      aria-label={t('Tema del panel: {name}. Cambiar a {next}', { name: themeName(def, lang), next: themeName(next, lang) })}
      title={t('Tema: {name}', { name: themeName(def, lang) })}
      onClick={() => setTheme(next.id)}
    >
      <ThemeSwatch def={def} />
    </button>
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

function rgba(hex: string, alpha: number): string {
  const raw = hex.replace('#', '');
  const full = raw.length === 3 ? raw.split('').map((char) => char + char).join('') : raw;
  const r = parseInt(full.slice(0, 2), 16);
  const g = parseInt(full.slice(2, 4), 16);
  const b = parseInt(full.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

export function chartPalette(theme: ThemeId = DEFAULT_THEME): ChartPalette {
  const c = themeDef(theme).core;
  const grid = rgba(c.ink, c.dark ? 0.07 : 0.08);
  return {
    text: c.ink2,
    grid,
    border: c.border,
    crosshair: rgba(c.accent, 0.45),
    crosshairLabelBg: c.accent,
    up: c.positive,
    down: c.negative,
    vwap: c.warning,
    atr: c.accent2,
    volumeUp: rgba(c.positive, 0.32),
    volumeDown: rgba(c.negative, 0.32),
    orHigh: rgba(c.accent, 0.85),
    orLow: rgba(c.accent, 0.55),
    mid: rgba(c.ink3, 0.6),
    entry: c.accent,
    stop: c.negative,
    target: c.positive,
    smt: c.accent2,
    retest: c.accent,
    falseBreakout: c.warning,
    orFill: rgba(c.accent, 0.08),
    orStroke: rgba(c.accent, 0.35),
    orLabel: c.accent,
    retestFill: rgba(c.accent2, 0.1),
    retestStroke: rgba(c.accent2, 0.4),
    retestLabel: c.accent2,
    posTpFill: rgba(c.positive, 0.1),
    posSlFill: rgba(c.negative, 0.1),
    posEntry: rgba(c.accent, 0.55),
    comparisonNq: c.accent,
    comparisonEs: c.warning,
    comparisonGrid: grid,
    comparisonCrosshair: rgba(c.accent, 0.4),
  };
}
