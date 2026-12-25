import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '../i18n';
import { UIModeProvider } from '../mode';
import HelpPage, { HELP_GUIDE_URL, matchesSearch, normalizeSearch } from './HelpPage';

const navigateTo = vi.hoisted(() => vi.fn());

vi.mock('../navigation', () => ({ navigateTo }));

function renderHelp() {
  return render(
    <I18nProvider>
      <UIModeProvider>
        <HelpPage />
      </UIModeProvider>
    </I18nProvider>,
  );
}

describe('HelpPage', () => {
  beforeEach(() => {
    window.localStorage.clear();
    navigateTo.mockClear();
  });

  it('renders the four sections, the five steps, the glossary and the FAQ', () => {
    renderHelp();

    expect(screen.getByRole('heading', { level: 1, name: 'Ayuda' })).toBeInTheDocument();
    for (const title of ['Empezar', 'Glosario', 'Preguntas frecuentes', 'Atajos de teclado']) {
      expect(screen.getByRole('heading', { level: 2, name: title })).toBeInTheDocument();
    }

    expect(screen.getAllByRole('listitem')).toHaveLength(5);
    for (const step of ['Elige tus datos', 'Pulsa Empezar', 'Mira tus operaciones', 'Revisa el gráfico', 'Exporta tu informe']) {
      expect(screen.getByRole('heading', { level: 3, name: step })).toBeInTheDocument();
    }

    expect(screen.getAllByRole('term').map((node) => node.textContent)).toEqual([
      'ORB',
      'SMT',
      'R',
      'SL',
      'TP',
      'VWAP',
      'ATR',
      'Drawdown',
      'Profit factor',
      'Aciertos',
      'Expectativa',
    ]);
    expect(screen.getAllByRole('definition')).toHaveLength(11);

    for (const question of [
      '¿Es dinero real?',
      '¿Puedo perder?',
      '¿Cómo cargo mi CSV?',
      '¿Cómo lo abro desde el teléfono?',
      '¿Cómo se actualiza?',
      '¿Qué es el broker simulado?',
      '¿Cómo activo las notificaciones?',
    ]) {
      expect(screen.getByRole('button', { name: question })).toBeInTheDocument();
    }

    const guide = screen.getByRole('link', { name: /Ver la guía completa en GitHub/ });
    expect(guide).toHaveAttribute('href', HELP_GUIDE_URL);
    expect(guide).toHaveAttribute('target', '_blank');
    expect(guide).toHaveAttribute('rel', 'noopener');
    expect(HELP_GUIDE_URL).toContain('docs/GUIA_RAPIDA.md');
    expect(screen.getByText(/El bot no hace nada hasta que pulses Empezar/)).toBeInTheDocument();
  });

  it('filters the glossary and the FAQ as you type', () => {
    renderHelp();
    const search = screen.getByRole('searchbox', { name: 'Buscar en la ayuda' });
    expect(screen.getByText('Filtra el glosario y las preguntas frecuentes mientras escribes.')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'drawdown' } });
    expect(screen.getAllByRole('term').map((node) => node.textContent)).toEqual(['Drawdown']);
    expect(screen.queryByText('ORB', { exact: true })).not.toBeInTheDocument();
    expect(screen.getByText('Ninguna pregunta coincide con tu búsqueda.')).toBeInTheDocument();
    expect(screen.getByText('1 de 18 resultados')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'csv' } });
    expect(screen.getByText('Ningún término coincide con tu búsqueda.')).toBeInTheDocument();
    const csvQuestion = screen.getByRole('button', { name: '¿Cómo cargo mi CSV?' });
    expect(csvQuestion).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(/Ve a Configuración → Avanzado, elige CSV histórico/)).toBeVisible();
    expect(screen.getByText('1 de 18 resultados')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'telefono' } });
    expect(screen.getByRole('button', { name: '¿Cómo lo abro desde el teléfono?' })).toBeInTheDocument();
    expect(screen.getByText('1 de 18 resultados')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'zzz' } });
    expect(screen.getByText('Sin resultados para «zzz». Prueba con otra palabra o mira la guía completa.')).toBeInTheDocument();
    expect(screen.queryAllByRole('term')).toHaveLength(0);
    expect(screen.getByText('Ningún término coincide con tu búsqueda.')).toBeInTheDocument();
    expect(screen.getByText('Ninguna pregunta coincide con tu búsqueda.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Limpiar búsqueda' }));
    expect(search).toHaveValue('');
    expect(search).toHaveFocus();
    expect(screen.getAllByRole('term')).toHaveLength(11);
    expect(screen.getByText('Filtra el glosario y las preguntas frecuentes mientras escribes.')).toBeInTheDocument();
  });

  it('toggles FAQ answers and keeps aria attributes in sync', () => {
    renderHelp();
    const button = screen.getByRole('button', { name: '¿Es dinero real?' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    const panelId = button.getAttribute('aria-controls');
    expect(panelId).toBeTruthy();
    const panel = document.getElementById(panelId as string);
    expect(panel).not.toBeNull();
    expect(panel).toHaveAttribute('hidden');

    fireEvent.click(button);
    expect(button).toHaveAttribute('aria-expanded', 'true');
    expect(panel).not.toHaveAttribute('hidden');
    expect(screen.getByText(/No\. El bot arranca en modo simulado/)).toBeVisible();

    fireEvent.click(button);
    expect(button).toHaveAttribute('aria-expanded', 'false');
    expect(panel).toHaveAttribute('hidden');
  });

  it('navigates from the steps and the back button', () => {
    renderHelp();

    fireEvent.click(screen.getByRole('button', { name: 'Elegir datos' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'configuracion', mode: 'avanzado', section: 'avanzado' });

    fireEvent.click(screen.getByRole('button', { name: 'Ir a Inicio' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'inicio' });

    fireEvent.click(screen.getByRole('button', { name: 'Ver operaciones' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'operaciones' });

    fireEvent.click(screen.getByRole('button', { name: 'Abrir gráfico' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'grafico', mode: 'avanzado' });

    fireEvent.click(screen.getByRole('button', { name: 'Ir a Historial' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'historial', mode: 'avanzado' });

    fireEvent.click(screen.getByRole('button', { name: 'Volver al inicio' }));
    expect(navigateTo).toHaveBeenLastCalledWith({ page: 'inicio' });
  });

  it('shows the shortcuts for the current UI mode', () => {
    const { unmount } = renderHelp();
    expect(screen.getByText('En modo avanzado hay 13 páginas: teclas 1 a 9, 0, C, R y D.')).toBeInTheDocument();
    expect(screen.queryByText('Gráfico', { selector: '.shortcut-row span' })).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 3, name: 'Ir a una página' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 3, name: 'General' })).toBeInTheDocument();
    unmount();

    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    renderHelp();
    expect(screen.getByText('Gráfico', { selector: '.shortcut-row span' })).toBeInTheDocument();
    expect(screen.getByText('Ayuda', { selector: '.shortcut-row span' })).toBeInTheDocument();
    expect(screen.getByText('9', { selector: 'kbd.kbd' })).toBeInTheDocument();
    expect(screen.queryByText(/En modo avanzado hay 13 páginas/)).not.toBeInTheDocument();
  });

  it('renders in English when the language is set to EN', () => {
    window.localStorage.setItem('yed.ui.lang', 'en');
    renderHelp();

    expect(screen.getByRole('heading', { level: 1, name: 'Help' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Glossary' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Frequently asked questions' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Keyboard shortcuts' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /See the full guide on GitHub/ })).toBeInTheDocument();
    expect(screen.getByRole('searchbox', { name: 'Search help' })).toHaveAttribute(
      'placeholder',
      'Search the glossary and questions…',
    );
    expect(screen.getByRole('button', { name: 'Is it real money?' })).toBeInTheDocument();
    expect(screen.getByText('Expectancy', { selector: 'dt' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { level: 2, name: 'Glosario' })).not.toBeInTheDocument();
  });
});

describe('help search helpers', () => {
  it('normalizes accents, case and extra spaces', () => {
    expect(normalizeSearch('  Teléfono  ')).toBe('telefono');
    expect(normalizeSearch('¿Cómo está?')).toBe('¿como esta?');
  });

  it('matches every token against the entry text', () => {
    expect(matchesSearch('', ['anything'])).toBe(true);
    expect(matchesSearch('telefono', ['¿Cómo lo abro desde el teléfono?'])).toBe(true);
    expect(matchesSearch('csv archivo', ['Ve a Configuración, elige CSV histórico y escribe la ruta del archivo.'])).toBe(true);
    expect(matchesSearch('csv telefono', ['CSV histórico'])).toBe(false);
  });
});
