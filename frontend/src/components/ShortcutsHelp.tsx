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
  { key: '3', page: 'repeticion', label: 'Repetición' },
  { key: '4', page: 'operaciones', label: 'Operaciones' },
  { key: '5', page: 'historial', label: 'Historial' },
  { key: '6', page: 'diario', label: 'Diario' },
  { key: 'c', page: 'calendario', label: 'Calendario' },
  { key: 'r', page: 'reporte', label: 'Reporte' },
  { key: 'd', page: 'datos', label: 'Datos' },
  { key: '7', page: 'estadisticas', label: 'Estadísticas' },
  { key: '8', page: 'configuracion', label: 'Configuración' },
  { key: '9', page: 'consola', label: 'Consola' },
  { key: '0', page: 'ayuda', label: 'Ayuda' },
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

export function ShortcutsContent({ mode, headings = false }: { mode: UIMode; headings?: boolean }) {
  const { t } = useI18n();
  const items = shortcutsForMode(mode);
  const SectionTitle = headings ? 'h3' : 'div';
  return (
    <>
      <p className="shortcuts-intro">
        {t('Muévete por la terminal sin soltar el teclado. Los atajos no se activan mientras escribes en un campo.')}
      </p>
      <div className="shortcuts-section">
        <SectionTitle className="section-title">{t('Ir a una página')}</SectionTitle>
        <div className="shortcuts-list">
          {items.map((item) => (
            <div className="shortcut-row" key={item.key}>
              <span>{t(item.label)}</span>
              <kbd className="kbd">{item.key.toUpperCase()}</kbd>
            </div>
          ))}
        </div>
        {mode === 'basico' && (
          <p className="shortcuts-note">{t('En modo avanzado hay 13 páginas: teclas 1 a 9, 0, C, R y D.')}</p>
        )}
      </div>
      {mode === 'avanzado' && (
        <div className="shortcuts-section">
          <SectionTitle className="section-title">{t('En el gráfico')}</SectionTitle>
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
        <SectionTitle className="section-title">{t('General')}</SectionTitle>
        <div className="shortcuts-list">
          <div className="shortcut-row">
            <span>{t('Abrir la paleta de comandos')}</span>
            <kbd className="kbd">Ctrl+K</kbd>
          </div>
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
    </>
  );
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
      <ShortcutsContent mode={mode} />
    </Modal>
  );
}
