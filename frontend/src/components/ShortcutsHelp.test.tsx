import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import ShortcutsHelp, {
  ADVANCED_SHORTCUTS,
  BASIC_SHORTCUTS,
  shortcutsForMode,
} from './ShortcutsHelp';

describe('ShortcutsHelp', () => {
  it('returns the shortcut list for each UI mode', () => {
    expect(shortcutsForMode('basico')).toBe(BASIC_SHORTCUTS);
    expect(shortcutsForMode('avanzado')).toBe(ADVANCED_SHORTCUTS);
    expect(BASIC_SHORTCUTS.map((item) => item.page)).toEqual([
      'inicio',
      'operaciones',
      'historial',
    ]);
    expect(ADVANCED_SHORTCUTS).toHaveLength(7);
  });

  it('renders basic shortcuts with the advanced-mode note and closes with the button', () => {
    const onClose = vi.fn();
    render(<ShortcutsHelp open mode="basico" onClose={onClose} />);

    expect(screen.getByRole('dialog', { name: 'Atajos de teclado' })).toBeInTheDocument();
    expect(screen.getByText(/Muévete por la terminal sin soltar el teclado/)).toBeInTheDocument();
    expect(screen.getByText('Inicio')).toBeInTheDocument();
    expect(screen.getByText('Operaciones')).toBeInTheDocument();
    expect(screen.getByText('Historial')).toBeInTheDocument();
    expect(screen.queryByText('Gráfico')).not.toBeInTheDocument();
    expect(screen.getByText('En modo avanzado hay 7 páginas: teclas 1 a 7.')).toBeInTheDocument();
    expect(screen.getByText('Abrir o cerrar esta ayuda')).toBeInTheDocument();
    expect(screen.getByText('Cerrar ventanas y esta ayuda')).toBeInTheDocument();
    expect(screen.getByText('?')).toBeInTheDocument();
    expect(screen.getByText('Esc')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Entendido' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('renders all seven advanced shortcuts without the basic note', () => {
    render(<ShortcutsHelp open mode="avanzado" onClose={vi.fn()} />);

    for (const label of ['Inicio', 'Gráfico', 'Operaciones', 'Historial', 'Estadísticas', 'Configuración', 'Consola']) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.queryByText(/En modo avanzado hay 7 páginas/)).not.toBeInTheDocument();
    expect(screen.getAllByText(/^[1-7]$/)).toHaveLength(7);
  });

  it('does not render the dialog when closed and closes with Escape', () => {
    const onClose = vi.fn();
    const { rerender } = render(<ShortcutsHelp open={false} mode="avanzado" onClose={onClose} />);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    rerender(<ShortcutsHelp open mode="avanzado" onClose={onClose} />);
    expect(screen.getByRole('dialog', { name: 'Atajos de teclado' })).toBeInTheDocument();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
