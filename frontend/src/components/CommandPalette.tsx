import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import type { PageKey } from '../App';
import { api } from '../api';
import { Icon, IconName } from '../icons';
import { useApp } from '../store';
import { BASIC_PAGES, useUIMode } from '../mode';
import { THEMES, ThemeId, useTheme } from '../theme';
import { useI18n } from '../i18n';
import { navigateTo } from '../navigation';
import { shortcutsForMode } from './ShortcutsHelp';

export type CommandGroupKey = 'pages' | 'actions';

export interface CommandItem {
  id: string;
  group: CommandGroupKey;
  label: string;
  icon: IconName;
  shortcut?: string;
  keywords?: string[];
  run: () => void;
}

const GROUP_KEYWORDS: Record<CommandGroupKey, string> = {
  pages: 'pagina page pages ir go navegar navigate',
  actions: 'accion action actions acciones',
};

const PAGE_DEFS: Array<{ page: PageKey; label: string; icon: IconName; keywords: string[] }> = [
  { page: 'inicio', label: 'Inicio', icon: 'dashboard', keywords: ['home', 'dashboard', 'principal'] },
  { page: 'grafico', label: 'Gráfico', icon: 'chart', keywords: ['chart', 'grafico', 'grafica', 'velas', 'candles'] },
  { page: 'repeticion', label: 'Repetición', icon: 'replay', keywords: ['replay', 'repeticion', 'repetir', 'repasar', 'revisar', 'operaciones'] },
  { page: 'operaciones', label: 'Operaciones', icon: 'trades', keywords: ['trades', 'trade', 'operar', 'posiciones', 'trading'] },
  { page: 'historial', label: 'Historial', icon: 'history', keywords: ['history', 'pasado', 'registro'] },
  { page: 'diario', label: 'Diario', icon: 'journal', keywords: ['journal', 'diario', 'notas', 'notes', 'etiquetas', 'tags'] },
  { page: 'calendario', label: 'Calendario', icon: 'calendar', keywords: ['calendar', 'calendario', 'pnl', 'resultados', 'dias', 'days', 'mes', 'month'] },
  { page: 'reporte', label: 'Reporte', icon: 'report', keywords: ['report', 'reporte', 'informe', 'pdf', 'csv', 'resumen', 'periodo', 'period'] },
  { page: 'datos', label: 'Datos', icon: 'database', keywords: ['data', 'datos', 'dataset', 'databento', 'qa', 'holdout', 'procedencia', 'provenance', 'calidad'] },
  { page: 'estadisticas', label: 'Estadísticas', icon: 'stats', keywords: ['stats', 'statistics', 'estadisticas', 'rendimiento', 'performance'] },
  { page: 'configuracion', label: 'Configuración', icon: 'config', keywords: ['settings', 'config', 'configuracion', 'ajustes', 'opciones'] },
  { page: 'consola', label: 'Consola', icon: 'console', keywords: ['console', 'consola', 'logs', 'eventos', 'events'] },
  { page: 'ayuda', label: 'Ayuda', icon: 'help', keywords: ['help', 'ayuda', 'guia', 'guide', 'faq', 'glosario'] },
];

const THEME_KEYWORDS: Record<ThemeId, string[]> = {
  papel: ['papel', 'paper', 'crema', 'cream', 'claro', 'light'],
  menta: ['menta', 'mint', 'verde', 'green', 'claro', 'light'],
  cielo: ['cielo', 'sky', 'azul', 'blue', 'claro', 'light'],
  durazno: ['durazno', 'peach', 'melocoton', 'naranja', 'orange', 'claro', 'light'],
  atardecer: ['atardecer', 'sunset', 'coral', 'ambar', 'amber', 'degradado', 'gradient'],
  mar: ['mar', 'sea', 'ocean', 'turquesa', 'teal', 'azul', 'blue', 'degradado', 'gradient'],
  selva: ['selva', 'jungle', 'forest', 'verde', 'green', 'lima', 'lime', 'degradado', 'gradient'],
  noche: ['noche', 'night', 'oscuro', 'dark', 'negro', 'black'],
};

const THEME_DEFS: Array<{ value: ThemeId; name: string; nameEn: string; icon: IconName; keywords: string[] }> = THEMES.map((def) => ({
  value: def.id,
  name: def.label,
  nameEn: def.labelEn,
  icon: def.kind === 'dark' ? 'moon' : def.kind === 'gradient' ? 'auto' : 'sun',
  keywords: ['tema', 'theme', 'color', 'colores', 'colors', ...THEME_KEYWORDS[def.id]],
}));

export function normalizeSearch(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

export function filterCommands(items: CommandItem[], query: string): CommandItem[] {
  const tokens = normalizeSearch(query).split(/\s+/).filter(Boolean);
  if (!tokens.length) return items;
  return items.filter((item) => {
    const haystack = normalizeSearch(
      [item.label, item.shortcut ?? '', GROUP_KEYWORDS[item.group], ...(item.keywords ?? [])].join(' '),
    );
    return tokens.every((token) => haystack.includes(token));
  });
}

export default function CommandPalette({
  open,
  onClose,
  onOpenShortcuts,
}: {
  open: boolean;
  onClose: () => void;
  onOpenShortcuts: () => void;
}) {
  const { snap, act } = useApp();
  const { mode, setMode } = useUIMode();
  const { setTheme } = useTheme();
  const { lang, setLang, t } = useI18n();
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const previousFocus = useRef<HTMLElement | null>(null);
  const baseId = useId().replace(/:/g, '');
  const listId = `palette-${baseId}-list`;
  const optionId = (id: string) => `palette-${baseId}-opt-${id}`;

  const status = snap?.status ?? 'stopped';
  const running = status === 'running';
  const paused = status === 'paused';

  const commands = useMemo<CommandItem[]>(() => {
    const items: CommandItem[] = [];
    const shortcuts = shortcutsForMode(mode);
    const pages =
      mode === 'basico'
        ? PAGE_DEFS.filter((def) => (BASIC_PAGES as readonly string[]).includes(def.page))
        : PAGE_DEFS;
    for (const def of pages) {
      items.push({
        id: `page-${def.page}`,
        group: 'pages',
        label: t(def.label),
        icon: def.icon,
        shortcut: shortcuts.find((item) => item.page === def.page)?.key,
        keywords: def.keywords,
        run: () => navigateTo({ page: def.page }),
      });
    }
    if (mode === 'basico') {
      items.push({
        id: 'mode-avanzado',
        group: 'actions',
        label: t('Pasar a Avanzado'),
        icon: 'chevronRight',
        keywords: ['avanzado', 'advanced', 'modo', 'mode', 'vista', 'view'],
        run: () => setMode('avanzado'),
      });
    } else {
      items.push({
        id: 'mode-basico',
        group: 'actions',
        label: t('Pasar a Básico'),
        icon: 'chevronLeft',
        keywords: ['basico', 'basic', 'simple', 'modo', 'mode', 'vista', 'view'],
        run: () => setMode('basico'),
      });
    }
    const botKeywords = [
      'bot', 'motor', 'engine', 'empezar', 'start', 'iniciar',
      'pausar', 'pause', 'reanudar', 'resume', 'detener', 'stop',
    ];
    if (running) {
      items.push({
        id: 'bot-pause',
        group: 'actions',
        label: t('Pausar'),
        icon: 'pause',
        keywords: botKeywords,
        run: () => {
          void act(() => api.bot('pause'), 'Bot pausado');
        },
      });
    } else {
      items.push({
        id: 'bot-start',
        group: 'actions',
        label: paused ? t('Reanudar') : t('Empezar'),
        icon: 'play',
        keywords: botKeywords,
        run: () => {
          void act(
            () => api.bot(paused ? 'resume' : 'start'),
            paused ? 'Bot reanudado' : 'Bot iniciado',
          );
        },
      });
    }
    if (running || paused) {
      items.push({
        id: 'bot-stop',
        group: 'actions',
        label: t('Detener'),
        icon: 'stop',
        keywords: botKeywords,
        run: () => {
          void act(() => api.bot('stop'), 'Bot detenido');
        },
      });
    }
    for (const def of THEME_DEFS) {
      items.push({
        id: `theme-${def.value}`,
        group: 'actions',
        label: t('Tema {name}', { name: lang === 'en' ? def.nameEn : def.name }),
        icon: def.icon,
        keywords: def.keywords,
        run: () => setTheme(def.value),
      });
    }
    items.push(
      {
        id: 'lang-es',
        group: 'actions',
        label: t('Cambiar a español'),
        icon: 'globe',
        keywords: ['idioma', 'language', 'espanol', 'spanish', 'es'],
        run: () => setLang('es'),
      },
      {
        id: 'lang-en',
        group: 'actions',
        label: t('Cambiar a inglés'),
        icon: 'globe',
        keywords: ['idioma', 'language', 'ingles', 'english', 'en'],
        run: () => setLang('en'),
      },
      {
        id: 'shortcuts',
        group: 'actions',
        label: t('Abrir atajos de teclado'),
        icon: 'help',
        keywords: ['atajos', 'shortcuts', 'teclado', 'keyboard', 'ayuda', 'help', '?'],
        run: onOpenShortcuts,
      },
    );
    if (mode === 'basico') {
      items.push({
        id: 'open-help',
        group: 'actions',
        label: t('Abrir Ayuda'),
        icon: 'help',
        keywords: ['ayuda', 'help', 'guia', 'guide', 'faq'],
        run: () => navigateTo({ page: 'ayuda' }),
      });
    }
    return items;
  }, [mode, running, paused, t, setMode, setTheme, setLang, onOpenShortcuts, act]);

  const filtered = useMemo(() => filterCommands(commands, query), [commands, query]);
  const safeIndex = filtered.length ? Math.min(activeIndex, filtered.length - 1) : -1;
  const activeItem = safeIndex >= 0 ? filtered[safeIndex] : null;
  const activeId = activeItem ? optionId(activeItem.id) : undefined;

  useEffect(() => {
    if (!open) return;
    previousFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setQuery('');
    setActiveIndex(0);
    inputRef.current?.focus();
    return () => {
      const previous = previousFocus.current;
      if (previous && typeof previous.focus === 'function' && document.contains(previous)) {
        previous.focus();
      }
    };
  }, [open]);

  useEffect(() => {
    if (!open || !activeId) return;
    const node = document.getElementById(activeId);
    if (node && typeof node.scrollIntoView === 'function') node.scrollIntoView({ block: 'nearest' });
  }, [open, activeId]);

  if (!open) return null;

  const runCommand = (item: CommandItem) => {
    onClose();
    item.run();
  };

  const onKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      if (filtered.length) setActiveIndex((safeIndex + 1) % filtered.length);
      return;
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (filtered.length) setActiveIndex((safeIndex - 1 + filtered.length) % filtered.length);
      return;
    }
    if (event.key === 'Enter') {
      event.preventDefault();
      if (activeItem) runCommand(activeItem);
      return;
    }
    if (event.key === 'Tab') {
      const panel = panelRef.current;
      if (!panel) return;
      const focusables = Array.from(
        panel.querySelectorAll<HTMLElement>('button:not([disabled]), input:not([disabled])'),
      );
      if (!focusables.length) {
        event.preventDefault();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement;
      if (event.shiftKey && (active === first || active === panel)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    }
  };

  const groupLabel = (group: CommandGroupKey) => (group === 'pages' ? t('Ir a') : t('Acciones'));

  return (
    <div className="palette-backdrop" onMouseDown={onClose}>
      <div
        ref={panelRef}
        className="palette-panel"
        role="dialog"
        aria-modal="true"
        aria-label={t('Paleta de comandos')}
        onMouseDown={(event) => event.stopPropagation()}
        onKeyDown={onKeyDown}
      >
        <div className="palette-search">
          <span className="palette-search-icon" aria-hidden="true">
            <Icon name="search" size={16} />
          </span>
          <input
            ref={inputRef}
            className="palette-input"
            type="text"
            role="combobox"
            aria-expanded={filtered.length > 0}
            aria-controls={filtered.length ? listId : undefined}
            aria-autocomplete="list"
            aria-activedescendant={activeId}
            aria-label={t('Buscar comandos')}
            placeholder={t('Buscar una página o acción…')}
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setActiveIndex(0);
            }}
            autoComplete="off"
            spellCheck={false}
          />
          <button
            type="button"
            className="btn ghost icon palette-close"
            aria-label={t('Cerrar')}
            onClick={onClose}
          >
            <Icon name="close" size={14} />
          </button>
        </div>
        {filtered.length > 0 ? (
          <div className="palette-list" role="listbox" id={listId} aria-label={t('Comandos')}>
            {(['pages', 'actions'] as const).map((group) => {
              const groupItems = filtered.filter((item) => item.group === group);
              if (!groupItems.length) return null;
              const headingId = `${listId}-${group}`;
              return (
                <div key={group} role="group" aria-labelledby={headingId} className="palette-group">
                  <div id={headingId} className="palette-group-label">
                    {groupLabel(group)}
                  </div>
                  {groupItems.map((item) => {
                    const index = filtered.indexOf(item);
                    const selected = index === safeIndex;
                    return (
                      <div
                        key={item.id}
                        id={optionId(item.id)}
                        role="option"
                        aria-selected={selected}
                        className={`palette-option ${selected ? 'active' : ''}`}
                        onMouseEnter={() => setActiveIndex(index)}
                        onMouseDown={(event) => event.preventDefault()}
                        onClick={() => runCommand(item)}
                      >
                        <span className="palette-option-icon" aria-hidden="true">
                          <Icon name={item.icon} size={15} />
                        </span>
                        <span className="palette-option-label">{item.label}</span>
                        {item.shortcut && (
                          <kbd className="kbd palette-option-kbd" aria-hidden="true">
                            {item.shortcut}
                          </kbd>
                        )}
                      </div>
                    );
                  })}
                </div>
              );
            })}
          </div>
        ) : (
          <div className="palette-empty" role="status">
            {t('Sin resultados para «{query}»', { query: query.trim() })}
          </div>
        )}
        <div className="palette-foot" aria-hidden="true">
          <span className="palette-hint">
            <kbd className="kbd">↑</kbd>
            <kbd className="kbd">↓</kbd> {t('Navegar')}
          </span>
          <span className="palette-hint">
            <kbd className="kbd">Enter</kbd> {t('Ejecutar')}
          </span>
          <span className="palette-hint">
            <kbd className="kbd">Esc</kbd> {t('Cerrar')}
          </span>
        </div>
      </div>
    </div>
  );
}
