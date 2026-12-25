import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import ShortcutsHelp, {
  ADVANCED_SHORTCUTS,
  BASIC_SHORTCUTS,
  CHART_SHORTCUTS,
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
    expect(ADVANCED_SHORTCUTS).toHaveLength(13);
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
    expect(screen.getByText('En modo avanzado hay 13 páginas: teclas 1 a 9, 0, C, R y D.')).toBeInTheDocument();
    expect(screen.getByText('Abrir o cerrar esta ayuda')).toBeInTheDocument();
    expect(screen.getByText('Cerrar ventanas y esta ayuda')).toBeInTheDocument();
    expect(screen.getByText('?')).toBeInTheDocument();
    expect(screen.getByText('Esc')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Entendido' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('renders all thirteen advanced shortcuts without the basic note', () => {
    render(<ShortcutsHelp open mode="avanzado" onClose={vi.fn()} />);

    for (const label of ['Inicio', 'Gráfico', 'Repetición', 'Operaciones', 'Historial', 'Diario', 'Calendario', 'Reporte', 'Datos', 'Estadísticas', 'Configuración', 'Consola', 'Ayuda']) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.queryByText(/En modo avanzado hay 13 páginas/)).not.toBeInTheDocument();
    expect(screen.getAllByText(/^[0-9]$/)).toHaveLength(10);
    expect(screen.getByText('C')).toBeInTheDocument();
    expect(screen.getByText('R')).toBeInTheDocument();
    expect(screen.getByText('D')).toBeInTheDocument();
  });

  it('lists the chart shortcuts in advanced mode only', () => {
    const { rerender } = render(<ShortcutsHelp open mode="avanzado" onClose={vi.fn()} />);

    expect(CHART_SHORTCUTS).toHaveLength(5);
    expect(screen.getByText('En el gráfico')).toBeInTheDocument();
    expect(screen.getByText('Mover el cursor una vela')).toBeInTheDocument();
    expect(screen.getByText('← / →')).toBeInTheDocument();
    expect(screen.getByText('Home')).toBeInTheDocument();
    expect(screen.getByText('End')).toBeInTheDocument();
    expect(screen.getByText('+ / −')).toBeInTheDocument();
    expect(screen.getByText('Quitar el cursor')).toBeInTheDocument();
    expect(screen.getAllByText('Esc')).toHaveLength(2);

    rerender(<ShortcutsHelp open mode="basico" onClose={vi.fn()} />);
    expect(screen.queryByText('En el gráfico')).not.toBeInTheDocument();
    expect(screen.queryByText('Mover el cursor una vela')).not.toBeInTheDocument();
  });

  it('mentions the command palette shortcut', () => {
    render(<ShortcutsHelp open mode="avanzado" onClose={vi.fn()} />);
    expect(screen.getByText('Abrir la paleta de comandos')).toBeInTheDocument();
    expect(screen.getByText('Ctrl+K')).toBeInTheDocument();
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
