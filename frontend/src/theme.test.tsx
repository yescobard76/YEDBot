import React from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  DEFAULT_THEME,
  THEME_STORAGE_KEY,
  ThemeProvider,
  ThemeSwitch,
  applyTheme,
  chartPalette,
  readStoredTheme,
  resolveTheme,
  useTheme,
} from './theme';

function mockMatchMedia(initialLight: boolean) {
  let matches = initialLight;
  const listeners = new Set<(event: MediaQueryListEvent) => void>();
  const media = {
    get matches() {
      return matches;
    },
    media: '(prefers-color-scheme: light)',
    onchange: null,
    addEventListener: (_type: string, callback: (event: MediaQueryListEvent) => void) => listeners.add(callback),
    removeEventListener: (_type: string, callback: (event: MediaQueryListEvent) => void) => listeners.delete(callback),
    addListener: (callback: (event: MediaQueryListEvent) => void) => listeners.add(callback),
    removeListener: (callback: (event: MediaQueryListEvent) => void) => listeners.delete(callback),
    dispatchEvent: () => true,
  };
  const fn = vi.fn(() => media as unknown as MediaQueryList);
  Object.defineProperty(window, 'matchMedia', { writable: true, configurable: true, value: fn });
  return {
    setLight(next: boolean) {
      matches = next;
      listeners.forEach((callback) => callback({ matches: next } as MediaQueryListEvent));
    },
  };
}

function Probe() {
  const { theme, resolved } = useTheme();
  return <span data-testid="probe">{`${theme}:${resolved}`}</span>;
}

describe('theme store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute('data-theme');
    mockMatchMedia(false);
  });

  afterEach(() => {
    document.querySelector('meta[name="theme-color"]')?.remove();
  });

  it('defaults to dark and reads valid stored preferences', () => {
    expect(DEFAULT_THEME).toBe('dark');
    expect(readStoredTheme()).toBe('dark');

    window.localStorage.setItem(THEME_STORAGE_KEY, 'light');
    expect(readStoredTheme()).toBe('light');

    window.localStorage.setItem(THEME_STORAGE_KEY, 'auto');
    expect(readStoredTheme()).toBe('auto');

    window.localStorage.setItem(THEME_STORAGE_KEY, 'otro');
    expect(readStoredTheme()).toBe('dark');
  });

  it('resolves auto from the system preference', () => {
    expect(resolveTheme('auto', true)).toBe('light');
    expect(resolveTheme('auto', false)).toBe('dark');
    expect(resolveTheme('light', false)).toBe('light');
    expect(resolveTheme('dark', true)).toBe('dark');
  });

  it('applies the theme attribute and updates the browser theme color', () => {
    const meta = document.createElement('meta');
    meta.setAttribute('name', 'theme-color');
    meta.setAttribute('content', '#0a1f2f');
    document.head.appendChild(meta);

    applyTheme('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
    expect(meta.getAttribute('content')).toBe('#f4f6fa');

    applyTheme('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
    expect(meta.getAttribute('content')).toBe('#0a1f2f');
  });

  it('applies the stored theme on mount and follows system changes in auto mode', () => {
    const media = mockMatchMedia(true);
    window.localStorage.setItem(THEME_STORAGE_KEY, 'auto');
    render(
      <ThemeProvider>
        <Probe />
      </ThemeProvider>,
    );

    expect(screen.getByTestId('probe')).toHaveTextContent('auto:light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');

    act(() => media.setLight(false));
    expect(screen.getByTestId('probe')).toHaveTextContent('auto:dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('ignores system changes when a fixed theme is selected', () => {
    const media = mockMatchMedia(true);
    window.localStorage.setItem(THEME_STORAGE_KEY, 'dark');
    render(
      <ThemeProvider>
        <Probe />
      </ThemeProvider>,
    );

    expect(screen.getByTestId('probe')).toHaveTextContent('dark:dark');
    act(() => media.setLight(false));
    expect(screen.getByTestId('probe')).toHaveTextContent('dark:dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('switches theme from the toggle and persists the choice', () => {
    const media = mockMatchMedia(false);
    render(
      <ThemeProvider>
        <ThemeSwitch />
        <Probe />
      </ThemeProvider>,
    );

    const auto = screen.getByRole('button', { name: 'Tema automático (sigue el sistema)' });
    const light = screen.getByRole('button', { name: 'Tema claro' });
    const dark = screen.getByRole('button', { name: 'Tema oscuro' });

    expect(dark).toHaveAttribute('aria-pressed', 'true');
    expect(auto).toHaveAttribute('aria-pressed', 'false');

    fireEvent.click(light);
    expect(screen.getByTestId('probe')).toHaveTextContent('light:light');
    expect(light).toHaveAttribute('aria-pressed', 'true');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');

    fireEvent.click(auto);
    expect(screen.getByTestId('probe')).toHaveTextContent('auto:dark');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('auto');

    act(() => media.setLight(true));
    expect(screen.getByTestId('probe')).toHaveTextContent('auto:light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');

    fireEvent.click(dark);
    expect(screen.getByTestId('probe')).toHaveTextContent('dark:dark');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('shows text labels when requested', () => {
    render(
      <ThemeProvider>
        <ThemeSwitch showLabels />
      </ThemeProvider>,
    );

    expect(screen.getByText('Auto')).toBeInTheDocument();
    expect(screen.getByText('Claro')).toBeInTheDocument();
    expect(screen.getByText('Oscuro')).toBeInTheDocument();
  });

  it('provides distinct chart palettes for dark and light themes', () => {
    const dark = chartPalette('dark');
    const light = chartPalette('light');
    expect(dark.up).toBe('#18c37e');
    expect(dark.volumeUp).toBe('rgba(24,195,126,0.32)');
    expect(light.up).not.toBe(dark.up);
    expect(light.text).not.toBe(dark.text);
    expect(light.grid).not.toBe(dark.grid);
  });
});
