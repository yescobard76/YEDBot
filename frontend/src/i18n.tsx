import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { EN } from './i18n.en';

export type Lang = 'es' | 'en';
export type TFunction = (key: string, vars?: Record<string, string | number>) => string;

export const LANG_STORAGE_KEY = 'yed.ui.lang';
export const DEFAULT_LANG: Lang = 'es';

export { EN };

export const MESSAGES: Record<Lang, Record<string, string>> = {
  es: Object.fromEntries(Object.keys(EN).map((key) => [key, key])),
  en: EN,
};

export function normalizeLang(value: unknown): Lang {
  return value === 'en' ? 'en' : DEFAULT_LANG;
}

export function readStoredLang(): Lang {
  try {
    return normalizeLang(window.localStorage.getItem(LANG_STORAGE_KEY));
  } catch {
    return DEFAULT_LANG;
  }
}

export function translate(lang: Lang, key: string, vars?: Record<string, string | number>): string {
  const template = MESSAGES[lang]?.[key] ?? key;
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) =>
    vars[name] !== undefined ? String(vars[name]) : match,
  );
}

type I18nContextValue = {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: TFunction;
};

const I18nContext = createContext<I18nContextValue>({
  lang: DEFAULT_LANG,
  setLang: () => undefined,
  t: (key, vars) => translate(DEFAULT_LANG, key, vars),
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>(readStoredLang);

  useEffect(() => {
    if (typeof document !== 'undefined') document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    try {
      window.localStorage.setItem(LANG_STORAGE_KEY, next);
    } catch {
      /* almacenamiento no disponible: el idioma dura la sesión */
    }
  }, []);

  const t = useCallback<TFunction>((key, vars) => translate(lang, key, vars), [lang]);
  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}

const LANG_OPTIONS: Array<{ value: Lang; label: string; title: string }> = [
  { value: 'es', label: 'ES', title: 'Cambiar a español' },
  { value: 'en', label: 'EN', title: 'Cambiar a inglés' },
];

export function LanguageSwitch({ showLabels = false }: { showLabels?: boolean }) {
  const { lang, setLang, t } = useI18n();
  return (
    <div className={`lang-switch ${showLabels ? 'with-labels' : ''}`} role="group" aria-label={t('Idioma de la interfaz')}>
      {LANG_OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          className={lang === option.value ? 'active' : ''}
          aria-pressed={lang === option.value}
          title={t(option.title)}
          onClick={() => setLang(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
