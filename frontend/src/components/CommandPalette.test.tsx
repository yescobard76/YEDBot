import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { THEME_STORAGE_KEY, ThemeProvider } from '../theme';
import { UIModeProvider } from '../mode';
import { NAVIGATE_EVENT } from '../navigation';
import CommandPalette, { filterCommands, normalizeSearch, type CommandItem } from './CommandPalette';

const mocks = vi.hoisted(() => ({
  state: {
    snap: null as ReturnType<typeof makeSnapshot> | null,
    act: vi.fn((fn: () => Promise<unknown>) => Promise.resolve(fn())),
  },
  bot: vi.fn().mockResolvedValue({ ok: true }),
}));

vi.mock('../store', () => ({ useApp: () => mocks.state }));
vi.mock('../api', () => ({ api: { bot: mocks.bot } }));

function Providers({ children }: { children: React.ReactNode }) {
  return (
    <I18nProvider>
      <ThemeProvider>
        <UIModeProvider>{children}</UIModeProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}

function renderPalette(overrides: { onClose?: () => void; onOpenShortcuts?: () => void } = {}) {
  const onClose = overrides.onClose ?? vi.fn();
  const onOpenShortcuts = overrides.onOpenShortcuts ?? vi.fn();
  const view = render(
    <Providers>
      <CommandPalette open onClose={onClose} onOpenShortcuts={onOpenShortcuts} />
    </Providers>,
  );
  return { ...view, onClose, onOpenShortcuts };
}

function Harness({ onOpenShortcuts = vi.fn() }: { onOpenShortcuts?: () => void }) {
  const [open, setOpen] = React.useState(false);
  return (
    <Providers>
      <button type="button" onClick={() => setOpen(true)}>
        Abrir paleta
      </button>
      <CommandPalette open={open} onClose={() => setOpen(false)} onOpenShortcuts={onOpenShortcuts} />
    </Providers>
  );
}

beforeEach(() => {
  window.localStorage.clear();
  window.localStorage.setItem('yed.ui.mode', 'avanzado');
  document.documentElement.removeAttribute('data-theme');
  document.documentElement.lang = '';
  mocks.state.snap = makeSnapshot();
  mocks.state.act.mockClear();
  mocks.bot.mockClear();
});

describe('CommandPalette helpers', () => {
  it('normalizes accents and case when filtering', () => {
    expect(normalizeSearch('  Gráfico  ')).toBe('grafico');
    const items: CommandItem[] = [
      { id: 'a', group: 'pages', label: 'Gráfico', icon: 'chart', run: () => {} },
      { id: 'b', group: 'pages', label: 'Configuración', icon: 'config', run: () => {} },
      { id: 'c', group: 'actions', label: 'Tema oscuro', icon: 'moon', run: () => {} },
    ];
    expect(filterCommands(items, 'grafico').map((item) => item.id)).toEqual(['a']);
    expect(filterCommands(items, 'CONFIGURACION').map((item) => item.id)).toEqual(['b']);
    expect(filterCommands(items, 'tema oscuro').map((item) => item.id)).toEqual(['c']);
    expect(filterCommands(items, '   ').map((item) => item.id)).toEqual(['a', 'b', 'c']);
    expect(filterCommands(items, 'zzz')).toEqual([]);
  });
});

describe('CommandPalette', () => {
  it('opens as a dialog with combobox and listbox and filters without accents', () => {
    renderPalette();
    expect(screen.getByRole('dialog', { name: 'Paleta de comandos' })).toBeInTheDocument();
    const input = screen.getByRole('combobox', { name: 'Buscar comandos' });
    expect(input).toHaveFocus();
    expect(input).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('listbox', { name: 'Comandos' })).toBeInTheDocument();
    expect(screen.getAllByRole('option').length).toBeGreaterThan(8);
    expect(screen.getByRole('option', { name: 'Gráfico' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'grafico' } });
    expect(screen.getByRole('option', { name: 'Gráfico' })).toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'Inicio' })).not.toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'estadisticas' } });
    expect(screen.getByRole('option', { name: 'Estadísticas' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'configuracion' } });
    expect(screen.getByRole('option', { name: 'Configuración' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'calendario' } });
    expect(screen.getByRole('option', { name: 'Calendario' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'reporte' } });
    expect(screen.getByRole('option', { name: 'Reporte' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'datos' } });
    expect(screen.getByRole('option', { name: 'Datos' })).toBeInTheDocument();

    fireEvent.change(input, { target: { value: 'zzzz' } });
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('Sin resultados para «zzzz»');
    expect(input).toHaveAttribute('aria-expanded', 'false');
  });

  it('moves with arrow keys and runs the active command with Enter', () => {
    const events: string[] = [];
    const listener = (event: Event) => events.push((event as CustomEvent).detail.page);
    window.addEventListener(NAVIGATE_EVENT, listener);
    const { onClose } = renderPalette();
    const input = screen.getByRole('combobox');
    const options = screen.getAllByRole('option');
    expect(options[0]).toHaveAttribute('aria-selected', 'true');
    expect(input).toHaveAttribute('aria-activedescendant', options[0].id);

    fireEvent.keyDown(input, { key: 'ArrowDown' });
    expect(screen.getAllByRole('option')[1]).toHaveAttribute('aria-selected', 'true');
    expect(input).toHaveAttribute('aria-activedescendant', screen.getAllByRole('option')[1].id);

    fireEvent.keyDown(input, { key: 'ArrowUp' });
    expect(screen.getAllByRole('option')[0]).toHaveAttribute('aria-selected', 'true');

    fireEvent.keyDown(input, { key: 'ArrowUp' });
    const all = screen.getAllByRole('option');
    expect(all[all.length - 1]).toHaveAttribute('aria-selected', 'true');

    fireEvent.change(input, { target: { value: 'grafico' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    expect(events).toEqual(['grafico']);
    expect(onClose).toHaveBeenCalledTimes(1);
    window.removeEventListener(NAVIGATE_EVENT, listener);
  });

  it('runs commands with click: navigation, theme and language', () => {
    const events: string[] = [];
    const listener = (event: Event) => events.push((event as CustomEvent).detail.page);
    window.addEventListener(NAVIGATE_EVENT, listener);
    const { onClose } = renderPalette();

    fireEvent.click(screen.getByRole('option', { name: 'Estadísticas' }));
    expect(events).toEqual(['estadisticas']);
    expect(onClose).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole('option', { name: 'Tema Papel' }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('papel');
    expect(document.documentElement.getAttribute('data-theme')).toBe('papel');

    fireEvent.click(screen.getByRole('option', { name: 'Tema Noche' }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('noche');
    expect(document.documentElement.getAttribute('data-theme')).toBe('noche');

    fireEvent.click(screen.getByRole('option', { name: 'Tema Atardecer' }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('atardecer');

    fireEvent.click(screen.getByRole('option', { name: 'Cambiar a inglés' }));
    expect(window.localStorage.getItem(LANG_STORAGE_KEY)).toBe('en');
    expect(document.documentElement.lang).toBe('en');
    expect(screen.getByRole('dialog', { name: 'Command palette' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: 'Search commands' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Settings' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('option', { name: 'Switch to Spanish' }));
    expect(window.localStorage.getItem(LANG_STORAGE_KEY)).toBe('es');
    window.removeEventListener(NAVIGATE_EVENT, listener);
  });

  it('offers only the bot actions allowed by the current state', () => {
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    const { rerender } = renderPalette();
    expect(screen.getByRole('option', { name: 'Empezar' })).toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'Pausar' })).not.toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'Detener' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('option', { name: 'Empezar' }));
    expect(mocks.bot).toHaveBeenCalledWith('start');
    expect(mocks.state.act).toHaveBeenCalled();

    mocks.state.snap = makeSnapshot({ status: 'running' });
    rerender(
      <Providers>
        <CommandPalette open onClose={vi.fn()} onOpenShortcuts={vi.fn()} />
      </Providers>,
    );
    expect(screen.getByRole('option', { name: 'Pausar' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Detener' })).toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'Empezar' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('option', { name: 'Pausar' }));
    expect(mocks.bot).toHaveBeenCalledWith('pause');
    fireEvent.click(screen.getByRole('option', { name: 'Detener' }));
    expect(mocks.bot).toHaveBeenCalledWith('stop');

    mocks.state.snap = makeSnapshot({ status: 'paused' });
    rerender(
      <Providers>
        <CommandPalette open onClose={vi.fn()} onOpenShortcuts={vi.fn()} />
      </Providers>,
    );
    expect(screen.getByRole('option', { name: 'Reanudar' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Detener' })).toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'Pausar' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('option', { name: 'Reanudar' }));
    expect(mocks.bot).toHaveBeenCalledWith('resume');
  });

  it('shows only basic pages and the switch to Advanced in basic mode', () => {
    window.localStorage.setItem('yed.ui.mode', 'basico');
    renderPalette();
    expect(screen.getByRole('option', { name: 'Inicio' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Operaciones' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Historial' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Pasar a Avanzado' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Abrir Ayuda' })).toBeInTheDocument();
    for (const hidden of ['Gráfico', 'Estadísticas', 'Configuración', 'Consola']) {
      expect(screen.queryByRole('option', { name: hidden })).not.toBeInTheDocument();
    }
    fireEvent.click(screen.getByRole('option', { name: 'Pasar a Avanzado' }));
    expect(window.localStorage.getItem('yed.ui.mode')).toBe('avanzado');
    expect(screen.getByRole('option', { name: 'Gráfico' })).toBeInTheDocument();
  });

  it('opens the shortcuts dialog action and closes with Escape returning focus', () => {
    const onOpenShortcuts = vi.fn();
    render(<Harness onOpenShortcuts={onOpenShortcuts} />);
    const opener = screen.getByRole('button', { name: 'Abrir paleta' });
    opener.focus();
    fireEvent.click(opener);
    const input = screen.getByRole('combobox', { name: 'Buscar comandos' });
    expect(input).toHaveFocus();

    fireEvent.click(screen.getByRole('option', { name: 'Abrir atajos de teclado' }));
    expect(onOpenShortcuts).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();

    fireEvent.click(opener);
    expect(screen.getByRole('combobox')).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });

  it('renders all labels in English when the language is English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.state.snap = makeSnapshot({ status: 'stopped' });
    renderPalette();
    expect(screen.getByRole('dialog', { name: 'Command palette' })).toBeInTheDocument();
    for (const label of ['Home', 'Chart', 'Trades', 'History', 'Stats', 'Settings', 'Console', 'Help']) {
      expect(screen.getByRole('option', { name: label })).toBeInTheDocument();
    }
    for (const label of [
      'Switch to Basic',
      'Start',
      'Theme Paper',
      'Theme Mint',
      'Theme Sky',
      'Theme Peach',
      'Theme Sunset',
      'Theme Sea',
      'Theme Jungle',
      'Theme Night',
      'Switch to Spanish',
      'Switch to English',
      'Open keyboard shortcuts',
    ]) {
      expect(screen.getByRole('option', { name: label })).toBeInTheDocument();
    }
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'grafico' } });
    expect(screen.getByRole('option', { name: 'Chart' })).toBeInTheDocument();
  });
});
