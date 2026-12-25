import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import {
  DEFAULT_THEME,
  THEMES,
  THEME_STORAGE_KEY,
  ThemeCycle,
  ThemeMenu,
  ThemePicker,
  ThemeProvider,
  applyTheme,
  chartPalette,
  normalizeTheme,
  readStoredTheme,
  themeDef,
  useTheme,
} from './theme';
import { I18nProvider } from './i18n';

function Probe() {
  const { theme } = useTheme();
  return <span data-testid="probe">{theme}</span>;
}

function metaThemeColor(): string | null {
  return document.querySelector('meta[name="theme-color"]')?.getAttribute('content') ?? null;
}

describe('theme store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute('data-theme');
    document.documentElement.style.colorScheme = '';
    document.querySelector('meta[name="theme-color"]')?.remove();
    const meta = document.createElement('meta');
    meta.setAttribute('name', 'theme-color');
    meta.setAttribute('content', '#f6f1e6');
    document.head.appendChild(meta);
  });

  afterEach(() => {
    document.querySelector('meta[name="theme-color"]')?.remove();
  });

  it('ships eight themes: light solids, gradients and one dark', () => {
    expect(THEMES).toHaveLength(8);
    expect(THEMES.map((item) => item.id)).toEqual([
      'papel', 'menta', 'cielo', 'durazno', 'atardecer', 'mar', 'selva', 'noche',
    ]);
    expect(THEMES.filter((item) => item.kind === 'solid')).toHaveLength(4);
    expect(THEMES.filter((item) => item.kind === 'gradient')).toHaveLength(3);
    expect(THEMES.filter((item) => item.kind === 'dark')).toHaveLength(1);
    expect(DEFAULT_THEME).toBe('papel');
    expect(themeDef(DEFAULT_THEME).kind).toBe('solid');
  });

  it('defaults to the light Papel theme and reads valid stored ids', () => {
    expect(readStoredTheme()).toBe('papel');
    for (const def of THEMES) {
      window.localStorage.setItem(THEME_STORAGE_KEY, def.id);
      expect(readStoredTheme()).toBe(def.id);
    }
  });

  it('maps legacy light/dark/auto values and ignores unknown ones', () => {
    expect(normalizeTheme('light')).toBe('papel');
    expect(normalizeTheme('dark')).toBe('noche');
    expect(normalizeTheme('auto')).toBe('papel');
    expect(normalizeTheme('otro')).toBe('papel');
    expect(normalizeTheme(null)).toBe('papel');
    window.localStorage.setItem(THEME_STORAGE_KEY, 'dark');
    expect(readStoredTheme()).toBe('noche');
  });

  it('applies the theme attribute, color scheme and browser theme color', () => {
    for (const def of THEMES) {
      applyTheme(def.id);
      expect(document.documentElement.getAttribute('data-theme')).toBe(def.id);
      expect(document.documentElement.style.colorScheme).toBe(def.kind === 'dark' ? 'dark' : 'light');
      expect(metaThemeColor()).toBe(def.themeColor);
    }
  });

  it('applies the stored theme on mount and persists changes', () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, 'mar');
    render(
      <ThemeProvider>
        <Probe />
      </ThemeProvider>,
    );
    expect(screen.getByTestId('probe')).toHaveTextContent('mar');
    expect(document.documentElement.getAttribute('data-theme')).toBe('mar');
    expect(metaThemeColor()).toBe(themeDef('mar').themeColor);
  });

  it('renders an accessible radiogroup with all themes and persists the choice', () => {
    render(
      <ThemeProvider>
        <ThemePicker />
        <Probe />
      </ThemeProvider>,
    );
    const group = screen.getByRole('radiogroup', { name: 'Tema del panel' });
    const radios = within(group).getAllByRole('radio');
    expect(radios).toHaveLength(8);
    expect(within(group).getByRole('radio', { name: 'Papel' })).toBeChecked();
    expect(within(group).getByRole('radio', { name: 'Noche' })).not.toBeChecked();

    fireEvent.click(within(group).getByRole('radio', { name: 'Atardecer' }));
    expect(screen.getByTestId('probe')).toHaveTextContent('atardecer');
    expect(within(group).getByRole('radio', { name: 'Atardecer' })).toBeChecked();
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('atardecer');
    expect(document.documentElement.getAttribute('data-theme')).toBe('atardecer');
  });

  it('translates theme names in English', () => {
    window.localStorage.setItem('yed.ui.lang', 'en');
    render(
      <I18nProvider>
        <ThemeProvider>
          <ThemePicker />
        </ThemeProvider>
      </I18nProvider>,
    );
    const group = screen.getByRole('radiogroup', { name: 'Panel theme' });
    expect(within(group).getByRole('radio', { name: 'Paper' })).toBeChecked();
    expect(within(group).getByRole('radio', { name: 'Sunset' })).toBeInTheDocument();
    expect(within(group).getByRole('radio', { name: 'Night' })).toBeInTheDocument();
  });

  it('opens the theme menu, changes theme and closes with Escape', () => {
    render(
      <ThemeProvider>
        <ThemeMenu />
        <Probe />
      </ThemeProvider>,
    );
    const trigger = screen.getByRole('button', { name: 'Tema del panel: Papel' });
    expect(trigger).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(trigger);
    expect(trigger).toHaveAttribute('aria-expanded', 'true');
    const dialog = screen.getByRole('dialog', { name: 'Elegir tema' });
    fireEvent.click(within(dialog).getByRole('radio', { name: 'Selva' }));
    expect(screen.getByTestId('probe')).toHaveTextContent('selva');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('selva');

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Elegir tema' })).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it('cycles to the next theme from the top bar button', () => {
    render(
      <ThemeProvider>
        <ThemeCycle />
        <Probe />
      </ThemeProvider>,
    );
    const button = screen.getByRole('button', { name: 'Tema del panel: Papel. Cambiar a Menta' });
    fireEvent.click(button);
    expect(screen.getByTestId('probe')).toHaveTextContent('menta');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('menta');

    for (let i = 0; i < 6; i += 1) fireEvent.click(screen.getByRole('button'));
    expect(screen.getByTestId('probe')).toHaveTextContent('noche');
    fireEvent.click(screen.getByRole('button'));
    expect(screen.getByTestId('probe')).toHaveTextContent('papel');
  });

  it('builds a distinct chart palette for every theme', () => {
    const seen = new Set<string>();
    for (const def of THEMES) {
      const palette = chartPalette(def.id);
      expect(palette.up).toBe(def.core.positive);
      expect(palette.down).toBe(def.core.negative);
      expect(palette.text).toBe(def.core.ink2);
      expect(palette.border).toBe(def.core.border);
      expect(palette.entry).toBe(def.core.accent);
      expect(palette.smt).toBe(def.core.accent2);
      expect(palette.grid).toMatch(/^rgba\(/);
      expect(palette.volumeUp).toMatch(/^rgba\(/);
      seen.add(`${palette.up}|${palette.down}|${palette.text}|${palette.entry}`);
    }
    expect(seen.size).toBe(THEMES.length);
    expect(chartPalette('noche').up).toBe('#34d399');
    expect(chartPalette('papel').up).toBe('#0b6b45');
  });
});
