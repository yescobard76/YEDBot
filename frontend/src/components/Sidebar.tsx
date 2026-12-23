import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { Icon, IconName } from '../icons';
import { PageKey } from '../App';
import { useApp } from '../store';
import { BASIC_PAGES, ModeSwitch, useUIMode } from '../mode';
import { shortcutsForMode } from './ShortcutsHelp';

const NAV: Array<{ key: PageKey; label: string; icon: IconName }> = [
  { key: 'inicio', label: 'Inicio', icon: 'dashboard' },
  { key: 'grafico', label: 'Gráfico', icon: 'chart' },
  { key: 'operaciones', label: 'Operaciones', icon: 'trades' },
  { key: 'historial', label: 'Historial', icon: 'history' },
  { key: 'estadisticas', label: 'Estadísticas', icon: 'stats' },
  { key: 'configuracion', label: 'Configuración', icon: 'config' },
  { key: 'consola', label: 'Consola', icon: 'console' },
];

export default function Sidebar({ page, onNavigate }: { page: PageKey; onNavigate: (p: PageKey) => void }) {
  const { snap, wsState } = useApp();
  const { mode } = useUIMode();
  const [version, setVersion] = useState<string | null>(null);
  const running = snap?.status === 'running';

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
  const items = mode === 'basico' ? NAV.filter((item) => (BASIC_PAGES as readonly string[]).includes(item.key)) : NAV;
  const shortcuts = shortcutsForMode(mode);
  const shortcutFor = (key: PageKey) => shortcuts.find((item) => item.page === key)?.key;

  return (
    <aside className="sidebar" aria-label="Barra lateral">
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">YED</div>
        <div className="brand-name">Terminal</div>
      </div>
      <nav className="nav" aria-label="Secciones">
        {items.map((item) => {
          const shortcut = shortcutFor(item.key);
          return (
            <div className="nav-item-wrap" key={item.key}>
              <button
                type="button"
                className={`nav-item ${page === item.key ? 'active' : ''}`}
                onClick={() => onNavigate(item.key)}
                title={shortcut ? `${item.label} (${shortcut})` : item.label}
                aria-label={item.label}
                aria-current={page === item.key ? 'page' : undefined}
                aria-keyshortcuts={shortcut}
              >
                <Icon name={item.icon} size={18} />
                <span className="nav-label">{item.label}</span>
              </button>
              {shortcut && <kbd className="nav-kbd" aria-hidden="true">{shortcut}</kbd>}
            </div>
          );
        })}
      </nav>
      <div className="sidebar-mode">
        <span className="sidebar-mode-label">Vista</span>
        <ModeSwitch vertical />
      </div>
      <div className="sidebar-foot">
        <span
          className={`dot ${running ? 'green pulse' : 'red'}`}
          role="img"
          aria-label={running ? 'Motor en marcha' : 'Motor detenido'}
          title={running ? 'Motor en marcha' : 'Motor detenido'}
        />
        <span
          className={`dot ${wsState === 'open' ? 'green' : 'amber'}`}
          role="img"
          aria-label={`WebSocket: ${wsState}`}
          title={`WebSocket: ${wsState}`}
        />
        <span className="sidebar-version" title={version ? `Versión ${version}` : undefined}>
          {version ? `v${version}` : 'v—'}
        </span>
      </div>
    </aside>
  );
}
