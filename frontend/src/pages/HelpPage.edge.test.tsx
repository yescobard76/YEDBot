import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '../i18n';
import { UIModeProvider } from '../mode';
import HelpPage from './HelpPage';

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

describe('HelpPage edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    navigateTo.mockClear();
  });

  it('clears the search and focuses the input when Escape is pressed', () => {
    renderHelp();
    const search = screen.getByRole('searchbox', { name: 'Buscar en la ayuda' });

    fireEvent.change(search, { target: { value: 'drawdown' } });
    expect(screen.getByText('1 de 18 resultados')).toBeInTheDocument();

    fireEvent.keyDown(search, { key: 'Escape' });

    expect(search).toHaveValue('');
    expect(search).toHaveFocus();
    expect(screen.getAllByRole('term')).toHaveLength(11);
    expect(screen.getByText('Filtra el glosario y las preguntas frecuentes mientras escribes.')).toBeInTheDocument();
  });

  it('ignores Escape when the search is empty', () => {
    renderHelp();
    const search = screen.getByRole('searchbox', { name: 'Buscar en la ayuda' });

    fireEvent.keyDown(search, { key: 'Escape' });

    expect(search).toHaveValue('');
    expect(screen.getAllByRole('term')).toHaveLength(11);
  });

  it('searches in English', () => {
    window.localStorage.setItem('yed.ui.lang', 'en');
    renderHelp();
    const search = screen.getByRole('searchbox', { name: 'Search help' });

    fireEvent.change(search, { target: { value: 'drawdown' } });

    expect(screen.getByText('1 of 18 results')).toBeInTheDocument();
    expect(screen.getByText('Drawdown', { selector: 'dt' })).toBeInTheDocument();
  });
});
