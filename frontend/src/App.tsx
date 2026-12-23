import React, { lazy, Suspense, useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import TopBar from './components/TopBar';
import ShortcutsHelp, { shortcutsForMode } from './components/ShortcutsHelp';
import { AlertToasts } from './alerts';
import { useApp } from './store';
import { BASIC_PAGES, useUIMode } from './mode';
import { NAVIGATE_EVENT, type NavigationTarget } from './navigation';
import { Icon } from './icons';
import { Loading } from './components/ui';
import LoginScreen from './components/LoginScreen';
import LegalFooter from './components/LegalFooter';

const Dashboard = lazy(() => import('./pages/Dashboard'));
const InicioBasico = lazy(() => import('./pages/InicioBasico'));
const OperacionesBasico = lazy(() => import('./pages/OperacionesBasico'));
const HistorialBasico = lazy(() => import('./pages/HistorialBasico'));
const ChartPage = lazy(() => import('./pages/ChartPage'));
const TradesPage = lazy(() => import('./pages/TradesPage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const StatsPage = lazy(() => import('./pages/StatsPage'));
const ConfigPage = lazy(() => import('./pages/ConfigPage'));
const ConsolePage = lazy(() => import('./pages/ConsolePage'));

export type PageKey = 'inicio' | 'grafico' | 'operaciones' | 'historial' | 'estadisticas' | 'configuracion' | 'consola';

function PageLoading() {
  return (
    <div
      className="page-loading"
      role="status"
      aria-live="polite"
      aria-busy="true"
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 10,
        padding: '48px 16px',
        color: 'var(--text-3)',
        fontSize: 12,
      }}
    >
      <span className="spinner" aria-hidden="true" style={{ width: 16, height: 16 }} />
      <span>Cargando página…</span>
    </div>
  );
}

const PAGES: Record<PageKey, React.ComponentType> = {
  inicio: Dashboard,
  grafico: ChartPage,
  operaciones: TradesPage,
  historial: HistoryPage,
  estadisticas: StatsPage,
  configuracion: ConfigPage,
  consola: ConsolePage,
};

// En modo Básico estas tres páginas tienen una versión simplificada propia.
const BASIC_PAGES_UI: Partial<Record<PageKey, React.ComponentType>> = {
  inicio: InicioBasico,
  operaciones: OperacionesBasico,
  historial: HistorialBasico,
};

export default function App() {
  const [page, setPage] = useState<PageKey>('inicio');
  const [helpOpen, setHelpOpen] = useState(false);
  const { snap, toast, dismissToast, error, refresh, authRequired, login } = useApp();
  const { mode, setMode } = useUIMode();

  // Al pasar a Básico, si la página actual es solo de avanzado, volvemos al inicio.
  useEffect(() => {
    if (mode === 'basico' && !(BASIC_PAGES as readonly string[]).includes(page)) {
      setPage('inicio');
    }
  }, [mode, page]);

  useEffect(() => {
    const onNavigate = (event: Event) => {
      const detail = (event as CustomEvent<NavigationTarget>).detail;
      if (!detail?.page) return;
      if (detail.mode) setMode(detail.mode);
      setPage(detail.page);
    };
    window.addEventListener(NAVIGATE_EVENT, onNavigate);
    return () => window.removeEventListener(NAVIGATE_EVENT, onNavigate);
  }, [setMode]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target as HTMLElement | null;
      if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return;
      const dialogOpen = Boolean(document.querySelector('[role="dialog"][aria-modal="true"]'));
      if (event.key === '?') {
        if (dialogOpen && !helpOpen) return;
        event.preventDefault();
        setHelpOpen((open) => !open);
        return;
      }
      if (dialogOpen) return;
      const shortcut = shortcutsForMode(mode).find((item) => item.key === event.key);
      if (shortcut) {
        event.preventDefault();
        setPage(shortcut.page);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mode, helpOpen]);

  if (authRequired) {
    return <LoginScreen onLogin={login} />;
  }

  if (!snap) {
    if (!error) return <Loading />;
    return (
      <div className="error-screen" role="alert">
        <span className="error-icon"><Icon name="alert" size={24} /></span>
        <strong>No se pudo conectar con el motor</strong>
        <span>{error}</span>
        <span className="muted">Revisa que el motor esté encendido y vuelve a intentar.</span>
        <button type="button" className="btn primary" onClick={() => refresh()}>
          <Icon name="refresh" size={14} /> Reintentar
        </button>
      </div>
    );
  }
  const Page = mode === 'basico' ? BASIC_PAGES_UI[page] ?? InicioBasico : PAGES[page];
  const emergency = snap.risk.emergency;

  return (
    <div className={`app mode-${mode}`}>
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <Sidebar page={page} onNavigate={setPage} />
      <div className="main">
        <TopBar onOpenHelp={() => setHelpOpen(true)} />
        {snap.mode === 'live' && (
          <div className="banner danger" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="alert" size={15} />
            <div>
              <strong>MODO LIVE — DINERO REAL.</strong> Cada orden se envía al broker configurado. Verifica límites de riesgo y
              que el adaptador esté validado. Este proyecto no garantiza resultados.
            </div>
          </div>
        )}
        {emergency && (
          <div className="banner danger" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="shield" size={15} />
            <div>
              <strong>PARADA DE EMERGENCIA ACTIVA.</strong> {snap.risk.emergency_reason || 'Intervención manual'} — nuevas entradas
              bloqueadas. Desactívala explícitamente desde Operaciones.
            </div>
          </div>
        )}
        {snap.config_broken && (
          <div className="banner warn" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="alert" size={15} />
            <div>
              <strong>CONFIGURACIÓN INVÁLIDA.</strong> Se usaron los valores de fábrica
              {snap.config_broken.backup ? ` y se guardó una copia en ${snap.config_broken.backup}` : ''}. Revisa y guarda la
              configuración.
            </div>
          </div>
        )}
        <main className="content" id="contenido" tabIndex={-1}>
          {error && (
            <div className="banner warn" role="alert" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={15} />
              <div style={{ flex: 1 }}>
                <strong>Sin conexión con el motor.</strong> {error}
              </div>
              <button type="button" className="btn sm" onClick={() => refresh()}>
                Reintentar
              </button>
            </div>
          )}
          <div className="page-transition" key={page}>
            <Suspense fallback={<PageLoading />}>
              <Page />
            </Suspense>
          </div>
        </main>
        <LegalFooter />
      </div>
      <ShortcutsHelp open={helpOpen} mode={mode} onClose={() => setHelpOpen(false)} />
      <AlertToasts />
      {toast && (
        <div key={toast.id} className={`toast ${toast.kind}`} role="status" aria-live="polite" onClick={dismissToast}>
          <Icon name={toast.kind === 'error' ? 'alert' : toast.kind === 'success' ? 'check' : 'alert'} size={15} />
          <div>{toast.text}</div>
          <button
            type="button"
            className="btn ghost icon toast-close"
            aria-label="Cerrar aviso"
            onClick={(event) => {
              event.stopPropagation();
              dismissToast();
            }}
          >
            <Icon name="close" size={12} />
          </button>
        </div>
      )}
    </div>
  );
}
