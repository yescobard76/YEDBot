import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { AlertsToggle } from '../alerts';
import { Icon } from '../icons';
import { useApp } from '../store';
import { ThemeSwitch } from '../theme';
import { LanguageSwitch, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { clockET, dateET, moneySigned, pct, num } from '../utils';
import { Pill } from './ui';
import UpdateChip from './UpdateChip';

function FeedBadge({ data }: { data: any }) {
  const { lang, t } = useI18n();
  const detail = translateServerMessage(data?.detail, lang);
  if (!data) return <span className="feed-badge offline">{t('SIN CONEXIÓN')}</span>;
  if (!data.connected || data.stale) return <span className="feed-badge offline">{data.stale ? t('DATOS RETRASADOS') : t('SIN CONEXIÓN')}</span>;
  if (data.quality === 'simulated')
    return <span className="feed-badge simulated" title={detail}>{t('SIMULADO · NO ES MERCADO REAL')}</span>;
  if (data.quality === 'historical')
    return <span className="feed-badge historical" title={detail}>{t('HISTÓRICO REAL · CSV')}</span>;
  if (data.quality === 'live') return <span className="feed-badge live" title={detail}>{t('DATOS EN VIVO')}</span>;
  return <span className="feed-badge offline">{t('CALIDAD DESCONOCIDA')}</span>;
}

function paletteShortcutLabel(): string {
  if (typeof navigator === 'undefined') return 'Ctrl K';
  const platform = navigator.platform || navigator.userAgent || '';
  return /Mac|iPhone|iPad|iPod/i.test(platform) ? '⌘K' : 'Ctrl K';
}

export default function TopBar({
  onOpenHelp,
  onOpenPalette,
  onOpenMenu,
  menuOpen = false,
}: {
  onOpenHelp?: () => void;
  onOpenPalette?: () => void;
  onOpenMenu?: () => void;
  menuOpen?: boolean;
}) {
  const { snap, act, refresh, wsState, auth, logout } = useApp();
  const { lang, t } = useI18n();
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);

  const clock = clockET(now, lang);
  const lastBarTs = snap?.data?.last_bar_ts ?? null;
  const sessionClock = snap?.data?.quality === 'historical' && lastBarTs ? clockET(new Date(lastBarTs * 1000), lang) : null;
  const quotes = snap?.quotes || {};
  const or = snap?.opening_range;
  const risk = snap?.risk;
  const status = snap?.status || 'stopped';
  const running = status === 'running';
  const paused = status === 'paused';
  const live = snap?.mode === 'live';

  const statusText = running ? t('BOT ACTIVO') : paused ? t('BOT PAUSADO') : t('BOT DETENIDO');
  const statusTone = running ? 'green' : paused ? 'amber' : 'red';
  const wsLabel = wsState === 'open' ? t('abierta') : wsState === 'connecting' ? t('conectando') : t('cerrada');
  const paletteShortcut = paletteShortcutLabel();

  return (
    <>
    <header className="topbar">
      <div className="tb-section tb-state">
        <div className="tb-status">
          <button
            type="button"
            className="btn icon ghost menu-btn"
            aria-label={t('Abrir menú')}
            aria-controls="sidebar-nav"
            aria-expanded={menuOpen}
            onClick={onOpenMenu}
          >
            <Icon name="menu" size={18} />
          </button>
          <span className={`dot ${statusTone} ${running ? 'pulse' : ''}`} />
          <span className="tb-status-text">{statusText}</span>
          <Pill tone={live ? 'danger' : 'info'}>{live ? 'LIVE' : 'Paper Trading'}</Pill>
          <button
            type="button"
            className="btn ghost palette-trigger"
            title={t('Paleta de comandos ({shortcut})', { shortcut: paletteShortcut })}
            aria-label={t('Buscar {shortcut}: abrir paleta de comandos', { shortcut: paletteShortcut })}
            aria-keyshortcuts="Control+K Meta+K"
            onClick={onOpenPalette}
          >
            <Icon name="search" size={14} />
            <span className="palette-trigger-label">{t('Buscar')}</span>{' '}
            <kbd className="kbd palette-trigger-kbd" aria-hidden="true">{paletteShortcut}</kbd>
          </button>
        </div>
        <div className="tb-controls">
          <button
            type="button"
            className="btn icon ghost"
            title={running ? t('Pausar motor') : paused ? t('Reanudar motor') : t('Iniciar motor')}
            aria-label={running ? t('Pausar motor') : paused ? t('Reanudar motor') : t('Iniciar motor')}
            onClick={() =>
              act(() => (running ? api.bot('pause') : paused ? api.bot('resume') : api.bot('start')))
            }
          >
            <Icon name={running ? 'pause' : 'play'} size={14} />
          </button>
          <button
            type="button"
            className="btn icon ghost"
            title={t('Detener motor')}
            aria-label={t('Detener motor')}
            onClick={() => act(() => api.bot('stop'))}
          >
            <Icon name="stop" size={13} />
          </button>
          <button
            type="button"
            className="btn icon ghost"
            title={t('Actualizar estado')}
            aria-label={t('Actualizar estado')}
            onClick={() => refresh()}
          >
            <Icon name="refresh" size={14} />
          </button>
          <AlertsToggle />
          <ThemeSwitch />
          <LanguageSwitch />
          <button
            type="button"
            className="btn icon ghost"
            title={t('Atajos de teclado (?)')}
            aria-label={t('Atajos de teclado')}
            onClick={onOpenHelp}
          >
            <Icon name="help" size={14} />
          </button>
          {auth && logout && (
            <button type="button" className="btn sm ghost" title={t('Cerrar sesión')} onClick={logout}>
              {t('Salir')}
            </button>
          )}
        </div>
      </div>

      <div className="tb-quotes">
        {['MNQ', 'NQ', 'ES'].map((sym) => {
          const q = quotes[sym];
          const change = q?.change ?? 0;
          return (
            <div className="quote-block" key={sym}>
              <span className="quote-symbol">
                {sym} {sym === 'MNQ' && <span style={{ color: 'var(--blue)' }}>·</span>}
              </span>
              <span className="quote-price">{q && q.last ? num(q.last, 2) : '—'}</span>
              <span className={`quote-change ${change > 0 ? 'pos' : change < 0 ? 'neg' : 'muted'}`}>
                {q && q.last ? `${change >= 0 ? '+' : ''}${num(change, 2)} (${pct(q.change_pct, 2, true)})` : t('sin datos')}
              </span>
            </div>
          );
        })}
      </div>

      <div className="tb-section tb-or">
        <span className="tb-label">{t('Opening Range')}</span>
        <div style={{ display: 'flex', gap: 14 }}>
          <div>
            <div className="muted" style={{ fontSize: 9 }}>{t('ORH')}</div>
            <div className="tb-value sm">{or ? num(or.high, 2) : '—'}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 9 }}>{t('ORL')}</div>
            <div className="tb-value sm">{or ? num(or.low, 2) : '—'}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 9 }}>{t('MID')}</div>
            <div className="tb-value sm" style={{ color: 'var(--blue-text)' }}>{or ? num(or.mid, 2) : '—'}</div>
          </div>
        </div>
        <span className="tb-sub muted">{or ? `${or.width.toFixed(2)} pts · ${or.width_pct.toFixed(2)}%` : '9:00–10:00 ET'}</span>
      </div>

      <div className="tb-section tb-pnl">
        <span className="tb-label">{t('P&L del día')}</span>
        <span className={`tb-value ${(risk?.daily_pnl || 0) > 0 ? 'pos' : (risk?.daily_pnl || 0) < 0 ? 'neg' : ''}`}>
          {moneySigned(risk?.daily_pnl || 0)}
        </span>
        <span className="tb-sub muted">{t('Acumulado histórico {value}', { value: moneySigned(risk?.cum_pnl || 0) })}</span>
      </div>

      <div className="tb-section tb-dd">
        <span className="tb-label">{t('Drawdown máx. histórico')}</span>
        <span className="tb-value sm neg">{pct(risk?.max_drawdown_pct || 0, 2)}</span>
        <span className="tb-sub muted">{t('Riesgo abierto {value}', { value: pct(risk?.risk_open_pct || 0, 2) })}</span>
      </div>

      <div className="tb-section tb-clock" style={{ marginLeft: 'auto' }}>
        {sessionClock ? (
          <>
            <span className="tb-label">{t('Hora de la sesión')}</span>
            <span className="tb-clock-time">{sessionClock.time}</span>
            <span className="tb-clock-date">{dateET(lastBarTs, lang)} ET</span>
            <span className="tb-sub muted">{t('Hora real {time} ET', { time: clock.time })}</span>
          </>
        ) : (
          <>
            <span className="tb-label">{t('Hora Nueva York (real)')}</span>
            <span className="tb-clock-time">{clock.time}</span>
            <span className="tb-clock-date">{clock.date} ET</span>
          </>
        )}
      </div>

      <div className="tb-section tb-feed" style={{ borderLeft: '1px solid var(--line-soft)' }}>
        <div className="tb-feed-head">
          <FeedBadge data={snap?.data} />
          {wsState !== 'open' && (
            <>
              <span
                className={`dot ${wsState === 'connecting' ? 'amber' : 'red'}`}
                role="img"
                aria-label={t('Conexión en vivo: {state}', { state: wsLabel })}
                title={t('Conexión en vivo: {state}', { state: wsLabel })}
              />
              <span className="muted tb-ws" aria-hidden="true">{wsState === 'connecting' ? '…' : 'POLL'}</span>
            </>
          )}
        </div>
        <span className="tb-sub muted">
          {snap?.data?.last_bar_ts
            ? t('Última vela {time}', { time: clockET(new Date(snap.data.last_bar_ts * 1000), lang).time })
            : t('Esperando datos')}
        </span>
        <span className="tb-sub muted">{snap?.session?.date ? t('Sesión {date}', { date: snap.session.date }) : t('Sin sesión')}</span>
      </div>
    </header>
    <UpdateChip />
    </>
  );
}
