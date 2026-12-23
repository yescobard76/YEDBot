import React from 'react';
import type { PageKey } from '../App';
import type { UIMode } from '../mode';
import { Modal } from './ui';
import { useI18n } from '../i18n';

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

export const CHART_SHORTCUTS: Array<{ keys: string; label: string }> = [
  { keys: '← / →', label: 'Mover el cursor una vela' },
  { keys: 'Home', label: 'Ir a la primera vela' },
  { keys: 'End', label: 'Ir a la última vela' },
  { keys: '+ / −', label: 'Acercar / alejar' },
  { keys: 'Esc', label: 'Quitar el cursor' },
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
  const { t } = useI18n();
  const items = shortcutsForMode(mode);
  return (
    <Modal
      open={open}
      title={t('Atajos de teclado')}
      onClose={onClose}
      width={460}
      footer={
        <button type="button" className="btn primary" onClick={onClose}>
          {t('Entendido')}
        </button>
      }
    >
      <p className="shortcuts-intro">
        {t('Muévete por la terminal sin soltar el teclado. Los atajos no se activan mientras escribes en un campo.')}
      </p>
      <div className="shortcuts-section">
        <div className="section-title">{t('Ir a una página')}</div>
        <div className="shortcuts-list">
          {items.map((item) => (
            <div className="shortcut-row" key={item.key}>
              <span>{t(item.label)}</span>
              <kbd className="kbd">{item.key}</kbd>
            </div>
          ))}
        </div>
        {mode === 'basico' && (
          <p className="shortcuts-note">{t('En modo avanzado hay 7 páginas: teclas 1 a 7.')}</p>
        )}
      </div>
      {mode === 'avanzado' && (
        <div className="shortcuts-section">
          <div className="section-title">{t('En el gráfico')}</div>
          <div className="shortcuts-list">
            {CHART_SHORTCUTS.map((item) => (
              <div className="shortcut-row" key={item.keys}>
                <span>{t(item.label)}</span>
                <kbd className="kbd">{item.keys}</kbd>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="shortcuts-section">
        <div className="section-title">{t('General')}</div>
        <div className="shortcuts-list">
          <div className="shortcut-row">
            <span>{t('Abrir o cerrar esta ayuda')}</span>
            <kbd className="kbd">?</kbd>
          </div>
          <div className="shortcut-row">
            <span>{t('Cerrar ventanas y esta ayuda')}</span>
            <kbd className="kbd">Esc</kbd>
          </div>
        </div>
      </div>
    </Modal>
  );
}
