import React, { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { Icon, IconName } from '../icons';
import { PageKey } from '../App';
import { useApp } from '../store';
import { BASIC_PAGES, ModeSwitch, useUIMode } from '../mode';
import { ThemeSwitch } from '../theme';
import { shortcutsForMode } from './ShortcutsHelp';
import { LanguageSwitch, useI18n } from '../i18n';

const NAV: Array<{ key: PageKey; label: string; icon: IconName }> = [
  { key: 'inicio', label: 'Inicio', icon: 'dashboard' },
  { key: 'grafico', label: 'Gráfico', icon: 'chart' },
  { key: 'repeticion', label: 'Repetición', icon: 'replay' },
  { key: 'operaciones', label: 'Operaciones', icon: 'trades' },
  { key: 'historial', label: 'Historial', icon: 'history' },
  { key: 'diario', label: 'Diario', icon: 'journal' },
  { key: 'calendario', label: 'Calendario', icon: 'calendar' },
  { key: 'reporte', label: 'Reporte', icon: 'report' },
  { key: 'datos', label: 'Datos', icon: 'database' },
  { key: 'estadisticas', label: 'Estadísticas', icon: 'stats' },
  { key: 'configuracion', label: 'Configuración', icon: 'config' },
  { key: 'consola', label: 'Consola', icon: 'console' },
  { key: 'ayuda', label: 'Ayuda', icon: 'help' },
];

export default function Sidebar({
  page,
  onNavigate,
  drawerOpen = false,
  onCloseDrawer,
}: {
  page: PageKey;
  onNavigate: (p: PageKey) => void;
  drawerOpen?: boolean;
  onCloseDrawer?: () => void;
}) {
  const { snap, wsState } = useApp();
  const { mode } = useUIMode();
  const { t } = useI18n();
  const [version, setVersion] = useState<string | null>(null);
  const running = snap?.status === 'running';
  const closeRef = useRef<HTMLButtonElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const onCloseRef = useRef(onCloseDrawer);
  onCloseRef.current = onCloseDrawer;

  useEffect(() => {
    let alive = true;
    api
      .health()
      .then((data) => {
        if (alive && data?.version) setVersion(data.version);
      })
      .catch(() => {
        /* sin versión si el servidor no responde */
      });
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    if (!drawerOpen) return;
    const node = sidebarRef.current;
    closeRef.current?.focus();
    if (document.activeElement !== closeRef.current) {
      requestAnimationFrame(() => closeRef.current?.focus());
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onCloseRef.current?.();
        return;
      }
      if (event.key !== 'Tab' || !node) return;
      const focusables = Array.from(
        node.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (!focusables.length) {
        event.preventDefault();
        closeRef.current?.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement;
      if (!node.contains(active)) {
        event.preventDefault();
        first.focus();
      } else if (event.shiftKey && active === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.querySelector<HTMLElement>('.menu-btn')?.focus();
    };
  }, [drawerOpen]);

  const items = mode === 'basico' ? NAV.filter((item) => (BASIC_PAGES as readonly string[]).includes(item.key)) : NAV;
  const shortcuts = shortcutsForMode(mode);
  const shortcutFor = (key: PageKey) => shortcuts.find((item) => item.page === key)?.key;
  const SidebarTag = drawerOpen ? 'div' : 'aside';

  return (
    <>
      {drawerOpen && <div className="sidebar-backdrop" aria-hidden="true" onClick={() => onCloseRef.current?.()} />}
      <SidebarTag
        ref={sidebarRef as React.RefObject<HTMLDivElement>}
        id="sidebar-nav"
        className={`sidebar ${drawerOpen ? 'open' : ''}`}
        aria-label={t('Barra lateral')}
        role={drawerOpen ? 'dialog' : undefined}
        aria-modal={drawerOpen ? true : undefined}
      >
        <div className="brand">
          <div className="brand-id">
            <div className="brand-mark" aria-hidden="true">YED</div>
            <div className="brand-name">{t('Terminal')}</div>
          </div>
          {drawerOpen && onCloseDrawer && (
            <button
              ref={closeRef}
              type="button"
              className="btn ghost icon sidebar-close"
              aria-label={t('Cerrar menú')}
              onClick={() => onCloseRef.current?.()}
            >
              <Icon name="close" size={16} />
            </button>
          )}
        </div>
        <nav className="nav" aria-label={t('Secciones')}>
          {items.map((item) => {
            const shortcut = shortcutFor(item.key);
            const label = t(item.label);
            return (
              <div className="nav-item-wrap" key={item.key}>
                <button
                  type="button"
                  className={`nav-item ${page === item.key ? 'active' : ''}`}
                  onClick={() => {
                    onNavigate(item.key);
                    onCloseRef.current?.();
                  }}
                  title={shortcut ? `${label} (${shortcut})` : label}
                  aria-label={label}
                  aria-current={page === item.key ? 'page' : undefined}
                  aria-keyshortcuts={shortcut}
                >
                  <Icon name={item.icon} size={18} />
                  <span className="nav-label">{label}</span>
                </button>
                {shortcut && <kbd className="nav-kbd" aria-hidden="true">{shortcut.toUpperCase()}</kbd>}
              </div>
            );
          })}
        </nav>
        <div
          className="sidebar-mode"
          onClick={(event) => {
            if ((event.target as HTMLElement).closest('button')) onCloseRef.current?.();
          }}
        >
          <span className="sidebar-mode-label">{t('Vista')}</span>
          <ModeSwitch vertical />
        </div>
        {drawerOpen && (
          <div className="sidebar-theme">
            <span className="sidebar-mode-label">{t('Tema')}</span>
            <ThemeSwitch showLabels />
          </div>
        )}
        {drawerOpen && (
          <div className="sidebar-theme">
            <span className="sidebar-mode-label">{t('Idioma de la interfaz')}</span>
            <LanguageSwitch showLabels />
          </div>
        )}
        <div className="sidebar-foot">
          <span
            className={`dot ${running ? 'green pulse' : 'red'}`}
            role="img"
            aria-label={running ? t('Motor en marcha') : t('Motor detenido')}
            title={running ? t('Motor en marcha') : t('Motor detenido')}
          />
          <span
            className={`dot ${wsState === 'open' ? 'green' : 'amber'}`}
            role="img"
            aria-label={`WebSocket: ${wsState}`}
            title={`WebSocket: ${wsState}`}
          />
          <span className="sidebar-version" title={version ? t('Versión {version}', { version }) : undefined}>
            {version ? `v${version}` : 'v—'}
          </span>
        </div>
      </SidebarTag>
    </>
  );
}
