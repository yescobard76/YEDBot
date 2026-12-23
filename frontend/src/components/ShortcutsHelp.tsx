import React from 'react';
import type { PageKey } from '../App';
import type { UIMode } from '../mode';
import { Modal } from './ui';

export interface ShortcutItem {
  key: string;
  page: PageKey;
  label: string;
}

export const ADVANCED_SHORTCUTS: ShortcutItem[] = [
  { key: '1', page: 'inicio', label: 'Inicio' },
  { key: '2', page: 'grafico', label: 'Gráfico' },
  { key: '3', page: 'operaciones', label: 'Operaciones' },
  { key: '4', page: 'historial', label: 'Historial' },
  { key: '5', page: 'estadisticas', label: 'Estadísticas' },
  { key: '6', page: 'configuracion', label: 'Configuración' },
  { key: '7', page: 'consola', label: 'Consola' },
];

export const BASIC_SHORTCUTS: ShortcutItem[] = [
  { key: '1', page: 'inicio', label: 'Inicio' },
  { key: '2', page: 'operaciones', label: 'Operaciones' },
  { key: '3', page: 'historial', label: 'Historial' },
];

export function shortcutsForMode(mode: UIMode): ShortcutItem[] {
  return mode === 'basico' ? BASIC_SHORTCUTS : ADVANCED_SHORTCUTS;
}

export default function ShortcutsHelp({
  open,
  mode,
  onClose,
}: {
  open: boolean;
  mode: UIMode;
  onClose: () => void;
}) {
  const items = shortcutsForMode(mode);
  return (
    <Modal
      open={open}
      title="Atajos de teclado"
      onClose={onClose}
      width={460}
      footer={
        <button type="button" className="btn primary" onClick={onClose}>
          Entendido
        </button>
      }
    >
      <p className="shortcuts-intro">
        Muévete por la terminal sin soltar el teclado. Los atajos no se activan mientras escribes en un campo.
      </p>
      <div className="shortcuts-section">
        <div className="section-title">Ir a una página</div>
        <div className="shortcuts-list">
          {items.map((item) => (
            <div className="shortcut-row" key={item.key}>
              <span>{item.label}</span>
              <kbd className="kbd">{item.key}</kbd>
            </div>
          ))}
        </div>
        {mode === 'basico' && (
          <p className="shortcuts-note">En modo avanzado hay 7 páginas: teclas 1 a 7.</p>
        )}
      </div>
      <div className="shortcuts-section">
        <div className="section-title">General</div>
        <div className="shortcuts-list">
          <div className="shortcut-row">
            <span>Abrir o cerrar esta ayuda</span>
            <kbd className="kbd">?</kbd>
          </div>
          <div className="shortcut-row">
            <span>Cerrar ventanas y esta ayuda</span>
            <kbd className="kbd">Esc</kbd>
          </div>
        </div>
      </div>
    </Modal>
  );
}
