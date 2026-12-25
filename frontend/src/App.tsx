import React, { lazy, Suspense, useEffect, useRef, useState } from 'react';
import Sidebar from './components/Sidebar';
import TopBar from './components/TopBar';
import ShortcutsHelp, { shortcutsForMode } from './components/ShortcutsHelp';
import CommandPalette from './components/CommandPalette';
import { AlertToasts } from './alerts';
import { useApp } from './store';
import { BASIC_PAGES, useUIMode } from './mode';
import { NAVIGATE_EVENT, type NavigationTarget } from './navigation';
import { Icon } from './icons';
import { Loading } from './components/ui';
import LoginScreen from './components/LoginScreen';
import LegalFooter from './components/LegalFooter';
import { useI18n } from './i18n';
import { translateServerMessage } from './serverMessages';
import { renderUiMessage } from './uiMessage';
import InicioBasico from './pages/InicioBasico';
import OperacionesBasico from './pages/OperacionesBasico';
import HistorialBasico from './pages/HistorialBasico';

// Las páginas de Avanzado se cargan al entrar en ellas; Básico va en el bundle inicial.
const Dashboard = lazy(() => import('./pages/Dashboard'));
const ChartPage = lazy(() => import('./pages/ChartPage'));
const ReplayPage = lazy(() => import('./pages/ReplayPage'));
const TradesPage = lazy(() => import('./pages/TradesPage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const JournalPage = lazy(() => import('./pages/JournalPage'));
const CalendarPage = lazy(() => import('./pages/CalendarPage'));
const ReportPage = lazy(() => import('./pages/ReportPage'));
const DatosPage = lazy(() => import('./pages/DatosPage'));
const StatsPage = lazy(() => import('./pages/StatsPage'));
const ConfigPage = lazy(() => import('./pages/ConfigPage'));
const ConsolePage = lazy(() => import('./pages/ConsolePage'));
const HelpPage = lazy(() => import('./pages/HelpPage'));

export type PageKey = 'inicio' | 'grafico' | 'repeticion' | 'operaciones' | 'historial' | 'diario' | 'calendario' | 'reporte' | 'datos' | 'estadisticas' | 'configuracion' | 'consola' | 'ayuda';

function PageLoading() {
  const { t } = useI18n();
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
      <span>{t('Cargando página…')}</span>
    </div>
  );
}

const PAGES: Record<PageKey, React.ComponentType> = {
  inicio: Dashboard,
  grafico: ChartPage,
  repeticion: ReplayPage,
  operaciones: TradesPage,
  historial: HistoryPage,
  diario: JournalPage,
  calendario: CalendarPage,
  reporte: ReportPage,
  datos: DatosPage,
  estadisticas: StatsPage,
  configuracion: ConfigPage,
  consola: ConsolePage,
  ayuda: HelpPage,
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
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { snap, toast, dismissToast, error, refresh, authRequired, login } = useApp();
  const { mode, setMode } = useUIMode();
  const { lang, t } = useI18n();

  // Al pasar a Básico, si la página actual es solo de avanzado, volvemos al inicio.
  // La ayuda sigue disponible en Básico desde el enlace del pie, pero cambiar a
  // Básico desde Avanzado estando en Ayuda también vuelve al inicio.
  const prevMode = useRef(mode);
  useEffect(() => {
    const switchedToBasic = mode === 'basico' && prevMode.current !== 'basico';
    prevMode.current = mode;
    if (
      mode === 'basico' &&
      (switchedToBasic || page !== 'ayuda') &&
      !(BASIC_PAGES as readonly string[]).includes(page)
    ) {
      setPage('inicio');
    }
  }, [mode, page]);

  useEffect(() => {
    setDrawerOpen(false);
  }, [page, mode]);

  useEffect(() => {
    const content = document.querySelector<HTMLElement>('.content');
    if (content) content.scrollTop = 0;
  }, [page]);

  useEffect(() => {
    const onNavigate = (event: Event) => {
      const detail = (event as CustomEvent<NavigationTarget>).detail;
      if (!detail?.page) return;
      if (detail.mode) setMode(detail.mode);
      setPage(detail.page);
      setDrawerOpen(false);
    };
    window.addEventListener(NAVIGATE_EVENT, onNavigate);
    return () => window.removeEventListener(NAVIGATE_EVENT, onNavigate);
  }, [setMode]);

  const canOpenPalette = Boolean(snap) && !authRequired;

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (!canOpenPalette) return;
      if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
      if (event.key.toLowerCase() !== 'k') return;
      event.preventDefault();
      if (event.repeat) return;
      if (paletteOpen) {
        setPaletteOpen(false);
      } else {
        setHelpOpen(false);
        setPaletteOpen(true);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [canOpenPalette, paletteOpen]);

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
      const shortcut = shortcutsForMode(mode).find((item) => item.key === event.key.toLowerCase());
      if (shortcut) {
        event.preventDefault();
        setPage(shortcut.page);
        setDrawerOpen(false);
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
        <strong>{t('No se pudo conectar con el motor')}</strong>
        <span>{renderUiMessage(error, lang, t)}</span>
        <span className="muted">{t('Revisa que el motor esté encendido y vuelve a intentarlo.')}</span>
        <button type="button" className="btn primary" onClick={() => refresh()}>
          <Icon name="refresh" size={14} /> {t('Reintentar')}
        </button>
      </div>
    );
  }
  const Page = mode === 'basico' && page !== 'ayuda' ? BASIC_PAGES_UI[page] ?? InicioBasico : PAGES[page];
  const emergency = snap.risk.emergency;

  return (
    <div className={`app mode-${mode}`}>
      <a className="skip-link" href="#contenido">{t('Saltar al contenido')}</a>
      <Sidebar
        page={page}
        onNavigate={(next) => {
          setPage(next);
          setDrawerOpen(false);
        }}
        drawerOpen={drawerOpen}
        onCloseDrawer={() => setDrawerOpen(false)}
      />
      <div className="main">
        <TopBar
          onOpenHelp={() => setHelpOpen(true)}
          onOpenPalette={() => setPaletteOpen(true)}
          onOpenMenu={() => setDrawerOpen(true)}
          menuOpen={drawerOpen}
        />
        {snap.mode === 'live' && (
          <div className="banner danger" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="alert" size={15} />
            <div>
              <strong>{t('MODO LIVE — DINERO REAL.')}</strong>{' '}
              {t('Cada orden se envía al broker configurado. Verifica límites de riesgo y que el adaptador esté validado. Este proyecto no garantiza resultados.')}
            </div>
          </div>
        )}
        {emergency && (
          <div className="banner danger" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="shield" size={15} />
            <div>
              <strong>{t('PARADA DE EMERGENCIA ACTIVA.')}</strong>{' '}
              {t('{reason} — nuevas entradas bloqueadas. Desactívala explícitamente desde Operaciones.', {
                reason: translateServerMessage(snap.risk.emergency_reason, lang) || t('Intervención manual'),
              })}
            </div>
          </div>
        )}
        {snap.config_broken && (
          <div className="banner warn" role="alert" style={{ margin: '10px 16px 0', borderRadius: 8 }}>
            <Icon name="alert" size={15} />
            <div>
              <strong>{t('CONFIGURACIÓN INVÁLIDA.')}</strong>{' '}
              {t('Se usaron los valores de fábrica{backup}. Revisa y guarda la configuración.', {
                backup: snap.config_broken.backup
                  ? t(' y se guardó una copia en {path}', { path: snap.config_broken.backup })
                  : '',
              })}
            </div>
          </div>
        )}
        <main className="content" id="contenido" tabIndex={-1}>
          {error && (
            <div className="banner warn" role="alert" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={15} />
              <div style={{ flex: 1 }}>
                <strong>{t('Sin conexión con el motor.')}</strong> {renderUiMessage(error, lang, t)}
              </div>
              <button type="button" className="btn sm" onClick={() => refresh()}>
                {t('Reintentar')}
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
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onOpenShortcuts={() => {
          setPaletteOpen(false);
          setHelpOpen(true);
        }}
      />
      <ShortcutsHelp open={helpOpen} mode={mode} onClose={() => setHelpOpen(false)} />
      <AlertToasts />
      {toast && (
        <div key={toast.id} className={`toast ${toast.kind}`} role="status" aria-live="polite" onClick={dismissToast}>
          <Icon name={toast.kind === 'error' ? 'alert' : toast.kind === 'success' ? 'check' : 'alert'} size={15} />
          <div>{renderUiMessage(toast.message, lang, t)}</div>
          <button
            type="button"
            className="btn ghost icon toast-close"
            aria-label={t('Cerrar aviso')}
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
