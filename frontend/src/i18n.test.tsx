import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import LoginScreen from './components/LoginScreen';
import {
  DEFAULT_LANG,
  EN,
  I18nProvider,
  LANG_STORAGE_KEY,
  LanguageSwitch,
  MESSAGES,
  normalizeLang,
  readStoredLang,
  translate,
  useI18n,
} from './i18n';

function Probe() {
  const { lang, t } = useI18n();
  return (
    <div>
      <span data-testid="lang">{lang}</span>
      <span data-testid="text">{t('{count} operaciones', { count: 3 })}</span>
      <LanguageSwitch />
    </div>
  );
}

beforeEach(() => {
  window.localStorage.clear();
  document.documentElement.lang = '';
});

describe('translate', () => {
  it('keeps the Spanish text as the key', () => {
    expect(translate('es', 'Operaciones')).toBe('Operaciones');
    expect(translate('es', 'No se pudo guardar')).toBe('No se pudo guardar');
  });

  it('translates to English', () => {
    expect(translate('en', 'Operaciones')).toBe('Trades');
    expect(translate('en', 'No se pudo guardar')).toBe('Could not save');
  });

  it('interpolates variables in both languages', () => {
    expect(translate('es', '{count} operaciones', { count: 4 })).toBe('4 operaciones');
    expect(translate('en', '{count} operaciones', { count: 4 })).toBe('4 trades');
    expect(translate('en', 'Riesgo {pct}% · {trades}/{max} operaciones', { pct: 1, trades: 2, max: 3 })).toBe(
      'Risk 1% · 2/3 trades',
    );
  });

  it('leaves unknown placeholders and missing keys untouched', () => {
    expect(translate('en', '{count} operaciones')).toBe('{count} trades');
    expect(translate('en', 'texto que no existe')).toBe('texto que no existe');
  });
});

describe('language storage', () => {
  it('defaults to Spanish', () => {
    expect(DEFAULT_LANG).toBe('es');
    expect(readStoredLang()).toBe('es');
    expect(normalizeLang(null)).toBe('es');
    expect(normalizeLang('fr')).toBe('es');
    expect(normalizeLang('en')).toBe('en');
  });

  it('reads the stored language from yed.ui.lang', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    expect(readStoredLang()).toBe('en');
  });
});

describe('dictionary', () => {
  it('has a non-empty English value for every key and keeps Spanish identical', () => {
    const keys = Object.keys(EN);
    expect(keys.length).toBeGreaterThan(0);
    for (const key of keys) {
      expect(EN[key].trim().length).toBeGreaterThan(0);
      expect(MESSAGES.es[key]).toBe(key);
    }
    expect(Object.keys(MESSAGES.es).sort()).toEqual([...keys].sort());
  });

  it('keeps the same placeholders in English as in Spanish', () => {
    const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
    for (const [key, value] of Object.entries(EN)) {
      expect(placeholders(value), key).toEqual(placeholders(key));
    }
  });
});

describe('I18nProvider and LanguageSwitch', () => {
  it('starts in Spanish, switches to English and persists the choice', () => {
    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );

    expect(screen.getByTestId('lang')).toHaveTextContent('es');
    expect(screen.getByTestId('text')).toHaveTextContent('3 operaciones');
    expect(document.documentElement.lang).toBe('es');

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));

    expect(screen.getByTestId('lang')).toHaveTextContent('en');
    expect(screen.getByTestId('text')).toHaveTextContent('3 trades');
    expect(document.documentElement.lang).toBe('en');
    expect(window.localStorage.getItem(LANG_STORAGE_KEY)).toBe('en');

    fireEvent.click(screen.getByRole('button', { name: 'ES' }));

    expect(screen.getByTestId('lang')).toHaveTextContent('es');
    expect(screen.getByTestId('text')).toHaveTextContent('3 operaciones');
    expect(window.localStorage.getItem(LANG_STORAGE_KEY)).toBe('es');
  });

  it('restores the stored language on load', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );

    expect(screen.getByTestId('lang')).toHaveTextContent('en');
    expect(document.documentElement.lang).toBe('en');
    expect(screen.getByRole('button', { name: 'EN' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'ES' })).toHaveAttribute('aria-pressed', 'false');
  });

  it('translates a real component when the language changes', () => {
    const onLogin = vi.fn().mockResolvedValue('ok');
    render(
      <I18nProvider>
        <LoginScreen onLogin={onLogin} />
      </I18nProvider>,
    );

    expect(screen.getByLabelText('Usuario')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Entrar' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));

    expect(screen.getByLabelText('Username')).toBeInTheDocument();
    expect(screen.getByLabelText('Password')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Log in' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Usuario')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'ES' }));

    expect(screen.getByLabelText('Usuario')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Entrar' })).toBeInTheDocument();
  });
});
