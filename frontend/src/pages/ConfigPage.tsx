import React, { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { api } from '../api';
import { Card, Modal, Pill, Skeleton, Toggle } from '../components/ui';
import BackupCard from '../components/BackupCard';
import BrokerCard from '../components/BrokerCard';
import NotifyCard from '../components/NotifyCard';
import SystemHealthCard from '../components/SystemHealthCard';
import { Icon } from '../icons';
import { takePendingSection } from '../navigation';
import { useApp } from '../store';
import { ThemeSwitch } from '../theme';
import { LanguageSwitch, useI18n } from '../i18n';
import { translateServerMessage } from '../serverMessages';
import { renderUiMessage, uiKey, uiServer, type UiMessage } from '../uiMessage';
import { applyConfigFilter, normalizeSearch } from '../configFilter';
import styles from './ConfigPage.module.css';

type Tab = 'estrategia' | 'riesgo' | 'horarios' | 'instrumentos' | 'avanzado';

function Num({
  label,
  value,
  onChange,
  hint,
  step = 1,
  min,
  max,
  disabled,
}: {
  label: string;
  value: any;
  onChange: (v: number) => void;
  hint?: string;
  step?: number;
  min?: number;
  max?: number;
  disabled?: boolean;
}) {
  const id = useId();
  return (
    <div className="field" data-config-field data-config-text={`${label} ${hint ?? ''}`}>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        className="input"
        type="number"
        value={value ?? 0}
        step={step}
        min={min}
        max={max}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value === '' ? 0 : Number(e.target.value))}
      />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function Text({ label, value, onChange, hint, placeholder }: { label: string; value: any; onChange: (v: string) => void; hint?: string; placeholder?: string }) {
  const id = useId();
  return (
    <div className="field" data-config-field data-config-text={`${label} ${hint ?? ''} ${placeholder ?? ''}`}>
      <label htmlFor={id}>{label}</label>
      <input id={id} className="input" value={value ?? ''} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function Time({ label, value, onChange, hint }: { label: string; value: any; onChange: (v: string) => void; hint?: string }) {
  const id = useId();
  return (
    <div className="field" data-config-field data-config-text={`${label} ${hint ?? ''}`}>
      <label htmlFor={id}>{label}</label>
      <input id={id} className="input" type="time" value={value ?? ''} onChange={(e) => onChange(e.target.value)} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function Select({
  label,
  value,
  options,
  onChange,
  hint,
  disabled,
}: {
  label: string;
  value: any;
  options: Array<{ value: string; label: string }>;
  onChange: (v: string) => void;
  hint?: string;
  disabled?: boolean;
}) {
  const id = useId();
  return (
    <div
      className="field"
      data-config-field
      data-config-text={`${label} ${hint ?? ''} ${options.map((o) => o.label).join(' ')}`}
    >
      <label htmlFor={id}>{label}</label>
      <select id={id} className="select" value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function FilterToggle(props: React.ComponentProps<typeof Toggle>) {
  const label = typeof props.label === 'string' ? props.label : '';
  return (
    <div data-config-field data-config-text={`${label} ${props.hint ?? ''}`}>
      <Toggle {...props} />
    </div>
  );
}

type ConfigAction = (fn: () => Promise<any>, success?: string) => Promise<boolean>;

const ConfigPageContent = React.memo(function ConfigPageContent({
  hasPosition,
  status,
  mode,
  act,
}: {
  hasPosition: boolean;
  status: 'running' | 'paused' | 'stopped' | undefined;
  mode: 'paper' | 'live' | undefined;
  act: ConfigAction;
}) {
  const { lang, t } = useI18n();
  const [settings, setSettings] = useState<any>(null);
  const [tab, setTab] = useState<Tab>(() => (takePendingSection() === 'avanzado' ? 'avanzado' : 'estrategia'));
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<UiMessage | null>(null);
  const [message, setMessage] = useState<UiMessage | null>(null);
  const [forceNeeded, setForceNeeded] = useState(false);
  const [resetOpen, setResetOpen] = useState(false);
  const [statsResetOpen, setStatsResetOpen] = useState(false);
  const [resettingStats, setResettingStats] = useState(false);
  const [deleteBacktests, setDeleteBacktests] = useState(false);
  const [confirmDeleteBacktests, setConfirmDeleteBacktests] = useState(false);
  const [archiveBackup, setArchiveBackup] = useState(true);
  const [statsPreview, setStatsPreview] = useState<any | null>(null);
  const [statsPreviewError, setStatsPreviewError] = useState<UiMessage | null>(null);
  const [csvReport, setCsvReport] = useState<any>(null);
  const [csvError, setCsvError] = useState<UiMessage | null>(null);
  const [csvChecking, setCsvChecking] = useState(false);
  const [query, setQuery] = useState('');
  const [resultCount, setResultCount] = useState(0);
  const searchInputRef = useRef<HTMLInputElement>(null);
  const searchRootRef = useRef<HTMLDivElement>(null);
  const normalizedQuery = normalizeSearch(query);
  const searching = normalizedQuery.length > 0;

  const loadConfig = () => {
    setError(null);
    api
      .config()
      .then((res) => setSettings(res.settings))
      .catch((e) => setError(uiServer(e?.message, 'No se pudo cargar la configuración')));
  };

  useEffect(() => {
    loadConfig();
  }, []);

  useEffect(() => {
    if (!statsResetOpen) return;
    let cancelled = false;
    setStatsPreview(null);
    setStatsPreviewError(null);
    api
      .previewResetStats(deleteBacktests, archiveBackup)
      .then((preview) => {
        if (!cancelled) setStatsPreview(preview);
      })
      .catch((e) => {
        if (!cancelled) setStatsPreviewError(uiServer(e?.message, 'No se pudieron calcular los conteos'));
      });
    return () => {
      cancelled = true;
    };
  }, [statsResetOpen, deleteBacktests, archiveBackup]);

  useLayoutEffect(() => {
    const root = searchRootRef.current;
    if (!root) return;
    setResultCount(applyConfigFilter(root, normalizedQuery));
  }, [normalizedQuery, tab, lang, settings]);

  if (!settings) {
    return (
      <div>
        <div className="page-head">
          <div>
            <h1 className="page-title">{t('Configuración')}</h1>
            <p className="page-sub">{t('Parámetros de estrategia, riesgo, horarios, instrumentos y modo de ejecución.')}</p>
          </div>
        </div>
        {error ? (
          <div className="banner danger" role="alert">
            <Icon name="alert" size={15} />
            <div>
              {renderUiMessage(error, lang, t)}
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn sm" onClick={loadConfig}>
                  {t('Reintentar')}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="config-loading" role="status" aria-live="polite" aria-busy="true">
            <span className="sr-only">{t('Cargando configuración…')}</span>
            <div className="config-loading-tabs" aria-hidden="true">
              {Array.from({ length: 5 }).map((_, index) => (
                <Skeleton key={index} width={84} height={28} radius={8} />
              ))}
            </div>
            <div className="config-loading-grid" aria-hidden="true">
              {Array.from({ length: 9 }).map((_, index) => (
                <div className="config-loading-field" key={index}>
                  <Skeleton width={110} height={9} />
                  <Skeleton height={34} radius={8} />
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  const set = (section: string, key: string, value: any) => {
    setSettings((prev: any) => ({ ...prev, [section]: { ...prev[section], [key]: value } }));
    setDirty(true);
    setMessage(null);
  };
  const setTop = (key: string, value: any) => {
    setSettings((prev: any) => ({ ...prev, [key]: value }));
    setDirty(true);
    setMessage(null);
  };

  const clearSearch = () => {
    setQuery('');
    searchInputRef.current?.focus();
  };

  const save = async (force = false) => {
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const res = await api.saveConfig(settings, force);
      setSettings(res.settings);
      setDirty(false);
      setForceNeeded(false);
      setMessage(uiServer(res.message, 'Configuración guardada'));
    } catch (e: any) {
      setError(uiServer(e.message, 'No se pudo guardar'));
      if (String(e.message || '').toLowerCase().includes('posición abierta')) setForceNeeded(true);
    } finally {
      setSaving(false);
    }
  };

  const checkCsv = async () => {
    setCsvChecking(true);
    setCsvError(null);
    setCsvReport(null);
    try {
      setCsvReport(
        await api.validateCsv(
          settings.feed.csv_path,
          settings.feed.series_mode || 'adjusted',
          settings.feed.exclude_roll_sessions !== false,
        ),
      );
    } catch (e: any) {
      setCsvError(uiServer(e?.message, 'No se pudo validar el CSV'));
    } finally {
      setCsvChecking(false);
    }
  };

  const doReset = async () => {
    setResetOpen(false);
    await act(async () => {
      const res = await api.resetConfig();
      setSettings(res.settings);
      setDirty(false);
      return res;
    });
  };

  const openStatsReset = () => {
    setDeleteBacktests(false);
    setConfirmDeleteBacktests(false);
    setArchiveBackup(true);
    setStatsPreview(null);
    setStatsPreviewError(null);
    setStatsResetOpen(true);
  };

  const doResetStats = async () => {
    if (deleteBacktests && !confirmDeleteBacktests) return;
    setStatsResetOpen(false);
    setResettingStats(true);
    setError(null);
    try {
      const res = await api.resetStats(deleteBacktests, {
        confirmDeleteBacktests,
        archive: archiveBackup,
      });
      const parts: UiMessage[] = [uiServer(res.message, 'Estadísticas reiniciadas')];
      if (res.archive_path) parts.push(uiKey(' · copia previa en {path}', { path: res.archive_path }));
      setMessage({ parts, sep: '' });
      await act(async () => res, res.message);
    } catch (e: any) {
      setError(uiServer(e?.message, 'No se pudieron reiniciar las estadísticas'));
    } finally {
      setResettingStats(false);
    }
  };

  const liveConfigured =
    settings.live.broker !== 'none' &&
    settings.live.live_enabled &&
    String(settings.live.live_confirmation || '').trim().toUpperCase() === 'HABILITAR LIVE';
  // Un backend todavía no reiniciado no devuelve el campo nuevo; en ese caso
  // no se muestra una opción que ese proceso no sabría validar.
  const supportsRetrace = settings.strategy?.or_retracement_pct !== undefined;
  const retr33Enabled = Boolean(settings.strategy?.retr33_enabled);
  const effectiveEntryReference = retr33Enabled ? 'or_retracement' : settings.strategy.entry_reference;
  const effectiveRetracePct = retr33Enabled
    ? 33
    : Math.round((settings.strategy.or_retracement_pct ?? 0.382) * 1000) / 10;
  const exclusionEnabled = Boolean(
    settings.risk.entry_exclusion_start && settings.risk.entry_exclusion_end,
  );

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Configuración')}</h1>
          <p className="page-sub">{t('Parámetros de estrategia, riesgo, horarios, instrumentos y modo de ejecución.')}</p>
        </div>
        <div className="page-actions">
          {dirty ? <Pill tone="warn" dot>{t('Cambios sin guardar')}</Pill> : <Pill tone="muted">{t('Sin cambios')}</Pill>}
          <button type="button" className="btn" onClick={() => setResetOpen(true)}><Icon name="refresh" size={13} /> {t('Restaurar valores')}</button>
          <button
            type="button"
            className="btn"
            onClick={openStatsReset}
            disabled={resettingStats || hasPosition}
            title={t('Reinicia operaciones, equidad y eventos; permite conservar o borrar los backtests')}
          >
            <Icon name="refresh" size={13} /> {resettingStats ? t('Reiniciando…') : t('Reiniciar estadísticas')}
          </button>
          <button type="button" className="btn primary" onClick={() => save(false)} disabled={saving || !dirty}>
            <Icon name="check" size={13} /> {saving ? t('Guardando…') : t('Guardar cambios')}
          </button>
        </div>
      </div>

      <div className={styles.searchBar} role="search" aria-label={t('Buscador de ajustes')}>
        <div className={styles.searchField}>
          <span className={styles.searchIcon} aria-hidden="true">
            <Icon name="search" size={15} />
          </span>
          <label htmlFor="config-search" className="sr-only">
            {t('Buscar ajuste')}
          </label>
          <input
            ref={searchInputRef}
            id="config-search"
            type="search"
            className={`input ${styles.searchInput}`}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Escape' && query) {
                event.preventDefault();
                clearSearch();
              }
            }}
            placeholder={t('Buscar ajuste…')}
            autoComplete="off"
            spellCheck={false}
            aria-describedby="config-search-status"
          />
          {query && (
            <button
              type="button"
              className={styles.clearButton}
              aria-label={t('Limpiar búsqueda')}
              onClick={clearSearch}
            >
              <Icon name="x" size={14} />
            </button>
          )}
        </div>
        <div className={styles.searchMeta}>
          <p
            id="config-search-status"
            className={searching && resultCount > 0 ? styles.searchCount : styles.searchHint}
            role="status"
            aria-live="polite"
          >
            {searching
              ? resultCount > 0
                ? resultCount === 1
                  ? t('1 ajuste encontrado')
                  : t('{count} ajustes encontrados', { count: resultCount })
                : ''
              : t('Filtra los ajustes de esta página mientras escribes.')}
          </p>
          {searching && resultCount > 0 && (
            <span className={styles.searchHint}>{t('Se muestran resultados de todas las pestañas.')}</span>
          )}
        </div>
      </div>

      {message && <div className="banner success" role="status" style={{ marginBottom: 12 }}><Icon name="check" size={15} /><div>{renderUiMessage(message, lang, t)}</div></div>}
      {error && (
        <div className="banner danger" role="alert" style={{ marginBottom: 12 }}>
          <Icon name="alert" size={15} />
          <div>
            {renderUiMessage(error, lang, t)}
            {forceNeeded && (
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn danger sm" onClick={() => save(true)}>{t('Forzar guardado (aplica a la operación en curso)')}</button>
              </div>
            )}
          </div>
        </div>
      )}

      <Card noBody>
        {!searching && (
          <div className="tab-row" role="group" aria-label={t('Secciones de configuración')}>
            {[
              ['estrategia', 'Estrategia'],
              ['riesgo', 'Riesgo'],
              ['horarios', 'Horarios'],
              ['instrumentos', 'Instrumentos'],
              ['avanzado', 'Avanzado'],
            ].map(([key, label]) => (
              <button
                key={key}
                type="button"
                className={`tab ${tab === key ? 'active' : ''}`}
                aria-pressed={tab === key}
                onClick={() => setTab(key as Tab)}
              >
                {t(label)}
              </button>
            ))}
          </div>
        )}

        <div
          ref={searchRootRef}
          className={`${styles.searchRoot} ${searching ? styles.searching : ''}`}
          style={{ padding: 16 }}
        >
          {searching && resultCount === 0 && (
            <div className={styles.empty}>
              <span className={styles.emptyIcon} aria-hidden="true">
                <Icon name="search" size={22} />
              </span>
              <div role="status" aria-live="polite">
                <p className={styles.emptyTitle}>{t('Sin resultados')}</p>
                <p className={styles.emptyText}>
                  {t('No hay ajustes que coincidan con «{query}». Prueba con otra palabra.', { query: query.trim() })}
                </p>
              </div>
              <button type="button" className="btn sm" onClick={clearSearch}>
                {t('Limpiar')}
              </button>
            </div>
          )}
          {(searching || tab === 'estrategia') && (
            <div className="vstack" style={{ gap: 18 }}>
              <div data-config-section data-config-title={t('Ruptura y entrada')} data-config-keywords="estrategia strategy ruptura breakout entrada entry">
                <div className="section-title">{t('Ruptura y entrada')}</div>
                <div className="form-grid cols-3">
                  <Select label={t('Temporalidad de confirmación')} value={settings.strategy.confirm_tf}
                    options={[{ value: '1m', label: t('1 minuto') }, { value: '5m', label: t('5 minutos') }, { value: '15m', label: t('15 minutos') }, { value: '30m', label: t('30 minutos') }]}
                    onChange={(v) => set('strategy', 'confirm_tf', v)} hint={t('La ruptura se evalúa al cierre de esta vela.')} />
                  <Num label={t('Colchón de ruptura (ticks)')} value={settings.strategy.breakout_buffer_ticks} onChange={(v) => set('strategy', 'breakout_buffer_ticks', v)} min={0} hint={t('Margen mínimo más allá del ORH/ORL.')} />
                  <Num label={t('Rango mínimo (ticks)')} value={settings.strategy.min_range_ticks} onChange={(v) => set('strategy', 'min_range_ticks', v)} min={0} hint={t('Descarta Opening Ranges degenerados.')} />
                  <Num label={t('Validez del setup (min)')} value={settings.strategy.setup_validity_minutes} onChange={(v) => set('strategy', 'setup_validity_minutes', v)} min={15} />
                  <Select label={t('Referencia de entrada')} value={effectiveEntryReference}
                    options={[
                      { value: 'or_mid', label: t('50% del Opening Range') },
                      ...(supportsRetrace ? [{ value: 'or_retracement', label: t('Retroceso superficial (30–38.2%)') }] : []),
                      { value: 'breakout_level', label: t('Nivel de ruptura') },
                      { value: 'half_leg', label: t('50% de la pierna') },
                      { value: 'none', label: t('Entrada directa (sin retesteo)') },
                    ]}
                    onChange={(v) => set('strategy', 'entry_reference', v)}
                    disabled={retr33Enabled}
                    hint={t('Punto medio = (máximo del OR + mínimo del OR) / 2. Ver docs/ESTRATEGIA.md.')} />
                  {supportsRetrace && (effectiveEntryReference === 'or_retracement') && (
                    <Num label={t('Retroceso del Opening Range (%)')} value={effectiveRetracePct}
                      onChange={(v) => set('strategy', 'or_retracement_pct', v / 100)} min={10} max={49} step={0.1}
                      disabled={retr33Enabled}
                      hint={retr33Enabled
                        ? t('Fijado en 33% por Retesteo 33% (experimental).')
                        : t('30–38.2% desde ORH/ORL; 50% es el punto medio del OR.')} />
                  )}
                  <Num label={t('Tolerancia de retesteo (ticks)')} value={settings.strategy.retest_tolerance_ticks} onChange={(v) => set('strategy', 'retest_tolerance_ticks', v)} min={0} />
                  <Select label={t('Disparador de entrada')} value={settings.strategy.entry_trigger}
                    options={[{ value: 'close', label: t('Cierre de vela') }, { value: 'touch', label: t('Toque del nivel') }]}
                    onChange={(v) => set('strategy', 'entry_trigger', v)} />
                  <Select label={t('Stop loss')} value={settings.strategy.sl_mode}
                    options={[
                      { value: 'structural', label: t('Estructural (swing confirmado)') },
                      { value: 'or_mid', label: t('Relativo al 50% del rango') },
                      { value: 'atr', label: 'ATR' },
                    ]}
                    onChange={(v) => set('strategy', 'sl_mode', v)} />
                  <Num label={t('Buffer del stop (ticks)')} value={settings.strategy.sl_buffer_ticks} onChange={(v) => set('strategy', 'sl_buffer_ticks', v)} min={0} />
                  <Num label={t('Profundidad estructural')} value={settings.strategy.structural_depth} onChange={(v) => set('strategy', 'structural_depth', v)} min={1} />
                  <Num label={t('Relación Riesgo/Beneficio')} value={settings.strategy.tp_rr} onChange={(v) => set('strategy', 'tp_rr', v)} step={0.1} min={0.5} hint={t('3.0 = Take profit a 3R del riesgo real.')} />
                  <Num label={t('Periodo ATR')} value={settings.strategy.atr_period} onChange={(v) => set('strategy', 'atr_period', v)} min={2} />
                  <Num label={t('Multiplicador ATR')} value={settings.strategy.atr_sl_mult} onChange={(v) => set('strategy', 'atr_sl_mult', v)} step={0.1} />
                </div>
                <div style={{ marginTop: 6 }}>
                  <FilterToggle label={t('Exigir cierre de vela para confirmar ruptura')} checked={settings.strategy.require_close_breakout} onChange={(v) => set('strategy', 'require_close_breakout', v)} hint={t('Si se desactiva, una ruptura por mecha también se acepta.')} />
                  <FilterToggle label={t('Exigir cierre de recuperación tras el retesteo')} checked={settings.strategy.require_recovery_close} onChange={(v) => set('strategy', 'require_recovery_close', v)} hint={t('Independiente del disparador: si se desactiva, basta el rechazo dentro de la tolerancia.')} />
                  <FilterToggle label={t('Permitir reentrada tras una ruptura falsa')} checked={settings.strategy.allow_reentry_after_false_breakout} onChange={(v) => set('strategy', 'allow_reentry_after_false_breakout', v)} />
                </div>
                <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--line)' }}>
                  <FilterToggle
                    label={t('Retesteo 33% (experimental)')}
                    checked={retr33Enabled}
                    onChange={(v) => set('strategy', 'retr33_enabled', v)}
                    hint={t('Candidato de investigación: usa retroceso del 33% del Opening Range (or_retracement, 0,33). Apagado por defecto; necesita confirmación en una muestra nueva que no se haya usado antes.')}
                  />
                  {retr33Enabled && (
                    <div className="banner warn" style={{ marginTop: 8 }}>
                      <Icon name="alert" size={15} />
                      <div>
                        {t('Con Retesteo 33% activo, la referencia de entrada es Retroceso superficial del 33% del Opening Range. Los campos de referencia y porcentaje quedan fijados por este modo.')}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              <div data-config-section data-config-title={t('Divergencia SMT (NQ vs ES)')} data-config-keywords="estrategia strategy smt divergencia divergence">
                <div className="section-title">{t('Divergencia SMT (NQ vs ES)')}</div>
                <div className="form-grid cols-3">
                  <Select label={t('Temporalidad de detección')} value={settings.smt.detect_tf}
                    options={[{ value: '1m', label: t('1 minuto') }, { value: '5m', label: t('5 minutos') }, { value: '15m', label: t('15 minutos') }]}
                    onChange={(v) => set('smt', 'detect_tf', v)} />
                  <Num label={t('Profundidad de pivotes')} value={settings.smt.pivot_depth} onChange={(v) => set('smt', 'pivot_depth', v)} min={2} hint={t('Velas a cada lado para confirmar el pivote.')} />
                  <Num label={t('Ventana entre movimientos (min)')} value={settings.smt.window_minutes} onChange={(v) => set('smt', 'window_minutes', v)} min={5} />
                  <Num label={t('Tolerancia de precios (ticks)')} value={settings.smt.tolerance_ticks} onChange={(v) => set('smt', 'tolerance_ticks', v)} min={0} hint={t('Cuánto puede penetrar el ES sin invalidar la divergencia.')} />
                  <Num label={t('Ruptura mínima (ticks)')} value={settings.smt.min_break_ticks} onChange={(v) => set('smt', 'min_break_ticks', v)} min={0} />
                  <Num label={t('Validez de la divergencia (min)')} value={settings.smt.validity_minutes} onChange={(v) => set('smt', 'validity_minutes', v)} min={10} />
                </div>
                <FilterToggle label={t('Divergencia SMT activa')} checked={settings.smt.enabled} onChange={(v) => set('smt', 'enabled', v)} />
                <FilterToggle label={t('Exigir recuperación del nivel barrido')} checked={settings.smt.require_recovery} onChange={(v) => set('smt', 'require_recovery', v)} />
              </div>
            </div>
          )}

          {(searching || tab === 'riesgo') && (
            <div data-config-section data-config-title={t('Gestión de riesgo')} data-config-keywords="riesgo risk gestión management">
              <div className="section-title">{t('Gestión de riesgo')}</div>
              <div className="form-grid cols-3">
                <Num label={t('Capital inicial (USD)')} value={settings.risk.initial_capital} onChange={(v) => set('risk', 'initial_capital', v)} min={100} step={100} />
                <Num label={t('Riesgo por operación (%)')} value={settings.risk.risk_per_trade_pct} onChange={(v) => set('risk', 'risk_per_trade_pct', v)} min={0.1} step={0.1} />
                <Num label={t('Límite de pérdida diaria (%)')} value={settings.risk.max_daily_loss_pct} onChange={(v) => set('risk', 'max_daily_loss_pct', v)} min={0.1} step={0.1} />
                <Num label={t('Objetivo diario (%)')} value={settings.risk.max_daily_profit_pct} onChange={(v) => set('risk', 'max_daily_profit_pct', v)} min={0} step={0.1} hint={t('0 = sin límite de beneficio.')} />
                <Num label={t('Máx. operaciones/día')} value={settings.risk.max_trades_per_day} onChange={(v) => set('risk', 'max_trades_per_day', v)} min={1} />
                <Num label={t('Máx. posiciones simultáneas')} value={settings.risk.max_concurrent_positions} onChange={(v) => set('risk', 'max_concurrent_positions', v)} min={1} />
                <Num label={t('Máx. contratos')} value={settings.risk.max_contracts} onChange={(v) => set('risk', 'max_contracts', v)} min={1} />
                <Num label={t('Stop máximo (ticks)')} value={settings.risk.max_sl_ticks} onChange={(v) => set('risk', 'max_sl_ticks', v)} min={5} hint={t('Rechaza señales con stops más amplios.')} />
                <Num label={t('Espera tras salida (min)')} value={settings.risk.cooldown_minutes} onChange={(v) => set('risk', 'cooldown_minutes', v)} min={0} />
                <Num label={t('Bloqueo tras N pérdidas')} value={settings.risk.no_trade_after_consecutive_losses} onChange={(v) => set('risk', 'no_trade_after_consecutive_losses', v)} min={0} hint={t('0 = desactivado.')} />
              </div>
              <div className="banner info" style={{ marginTop: 14 }}>
                <Icon name="shield" size={15} />
                <div>
                  {t('El tamaño se calcula con:')} <strong>{t('(equidad × riesgo %) / (ticks de stop × valor del tick)')}</strong>{t(', limitado por contratos máximos. Nunca se incrementa el riesgo para recuperar pérdidas.')}
                </div>
              </div>
            </div>
          )}

          {(searching || tab === 'horarios') && (
            <div className="vstack" style={{ gap: 18 }}>
              <div data-config-section data-config-title={t('Opening Range (America/New_York)')} data-config-keywords="horarios schedule horario opening range">
                <div className="section-title">{t('Opening Range (America/New_York)')}</div>
                <div className="form-grid cols-3">
                  <Time label={t('Inicio del OR')} value={settings.orb.start} onChange={(v) => set('orb', 'start', v)} hint={t('Por defecto 09:00 ET.')} />
                  <Time label={t('Fin del OR')} value={settings.orb.end} onChange={(v) => set('orb', 'end', v)} hint={t('El rango se congela aquí.')} />
                  <Num label={t('Amplitud máxima del rango (%)')} value={settings.orb.max_width_pct} onChange={(v) => set('orb', 'max_width_pct', v)} step={0.1} hint={t('Filtro de volatilidad.')} />
                </div>
              </div>
              <div data-config-section data-config-title={t('Ventana de operación')} data-config-keywords="horarios schedule horario ventana window operación trading">
                <div className="section-title">{t('Ventana de operación')}</div>
                <div className="form-grid cols-3">
                  <Time label={t('Inicio permitido')} value={settings.risk.trade_window_start} onChange={(v) => set('risk', 'trade_window_start', v)} />
                  <Time label={t('Fin permitido')} value={settings.risk.trade_window_end} onChange={(v) => set('risk', 'trade_window_end', v)} />
                  <Time label={t('Cierre forzado de sesión')} value={settings.risk.session_close_time} onChange={(v) => set('risk', 'session_close_time', v)} />
                </div>
                <FilterToggle label={t('Cerrar posiciones al finalizar la sesión')} checked={settings.risk.close_at_session_end} onChange={(v) => set('risk', 'close_at_session_end', v)} hint={t('Cierra la posición abierta en el horario de cierre configurado.')} />
              </div>
              <div data-config-section data-config-title={t('Exclusión de entradas (opcional)')} data-config-keywords="horarios schedule horario exclusión exclusion entradas entries franja">
                <div className="section-title">{t('Exclusión de entradas (opcional)')}</div>
                <FilterToggle
                  label={t('Bloquear nuevas entradas en una franja horaria')}
                  checked={exclusionEnabled}
                  onChange={(v) => {
                    if (v) {
                      set('risk', 'entry_exclusion_start', settings.risk.entry_exclusion_start || '11:00');
                      set('risk', 'entry_exclusion_end', settings.risk.entry_exclusion_end || '13:00');
                    } else {
                      set('risk', 'entry_exclusion_start', '');
                      set('risk', 'entry_exclusion_end', '');
                    }
                  }}
                  hint={t('Al activarlo se propone 11:00–13:00 ET. Rango semiabierto [inicio, fin): con 11:00–13:00 se bloquea 11:00:00–12:59:59 y se reanuda a las 13:00:00. Solo afecta entradas nuevas.')}
                />
                <div className="form-grid cols-3">
                  <Time
                    label={t('Inicio de exclusión')}
                    value={settings.risk.entry_exclusion_start}
                    onChange={(v) => set('risk', 'entry_exclusion_start', v)}
                    hint={t('Incluido en el bloqueo. Vacío = sin exclusión; debe indicarse junto con el fin.')}
                  />
                  <Time
                    label={t('Fin de exclusión')}
                    value={settings.risk.entry_exclusion_end}
                    onChange={(v) => set('risk', 'entry_exclusion_end', v)}
                    hint={t('Excluido del bloqueo: a esta hora ya se permiten entradas. No cierra posiciones abiertas.')}
                  />
                </div>
              </div>
              <div data-config-section data-config-title={t('Zona horaria')} data-config-keywords="horarios schedule zona horaria timezone time zone verano invierno DST IANA">
                <div className="banner info">
                  <Icon name="clock" size={15} />
                  <div>{t('Los cambios de horario de verano/invierno se resuelven automáticamente con la zona IANA {zone}, no con offsets fijos.', { zone: settings.orb.timezone })}</div>
                </div>
              </div>
            </div>
          )}

          {(searching || tab === 'instrumentos') && (
            <div data-config-section data-config-title={t('Instrumentos')} data-config-keywords="instrumentos instruments">
              <div className="section-title">{t('Instrumentos')}</div>
              <div className="form-grid cols-3">
                <Text label={t('Instrumento de ejecución')} value={settings.instrument} onChange={(v) => setTop('instrument', v.toUpperCase())} hint={t('MNQ recomendado.')} />
                <Text label={t('Referencia Nasdaq')} value={settings.reference_symbol} onChange={(v) => setTop('reference_symbol', v.toUpperCase())} />
                <Text label={t('Comparación (SMT)')} value={settings.comparison_symbol} onChange={(v) => setTop('comparison_symbol', v.toUpperCase())} />
                <Num label={t('Tamaño del tick')} value={settings.execution.tick_size} onChange={(v) => set('execution', 'tick_size', v)} step={0.01} />
                <Num label={t('Valor del tick (USD)')} value={settings.execution.tick_value} onChange={(v) => set('execution', 'tick_value', v)} step={0.01} hint={t('MNQ: 0.25 pts = 0.50 USD.')} />
                <Num label={t('Valor del punto (USD)')} value={settings.execution.point_value} onChange={(v) => set('execution', 'point_value', v)} step={0.5} hint={t('MNQ: 2.00 USD por punto.')} />
                <Num label={t('Comisión por contrato y lado')} value={settings.execution.commission_per_contract_side} onChange={(v) => set('execution', 'commission_per_contract_side', v)} step={0.01} />
                <Num label={t('Slippage (ticks)')} value={settings.execution.slippage_ticks} onChange={(v) => set('execution', 'slippage_ticks', v)} min={0} />
                <Num label={t('Slippage máximo (ticks)')} value={settings.execution.max_slippage_ticks} onChange={(v) => set('execution', 'max_slippage_ticks', v)} min={0} />
                <Select label={t('Modelo de ejecución')} value={settings.execution.fill_model}
                  options={[{ value: 'next_open', label: t('Apertura de la vela siguiente') }, { value: 'signal_price', label: t('Precio de la señal') }]}
                  onChange={(v) => set('execution', 'fill_model', v)} />
                <Num label={t('Ratio de llenado parcial')} value={settings.execution.partial_fill_ratio} onChange={(v) => set('execution', 'partial_fill_ratio', v)} step={0.1} min={0.1} max={1} />
              </div>
              <FilterToggle label={t('Simular ejecuciones parciales')} checked={settings.execution.simulate_partial_fills} onChange={(v) => set('execution', 'simulate_partial_fills', v)} />
            </div>
          )}

          {(searching || tab === 'avanzado') && (
            <div className="vstack" style={{ gap: 18 }}>
              <div data-config-section data-config-title={t('Modo de ejecución')} data-config-keywords="avanzado advanced modo mode ejecución execution proveedor provider datos data">
                <div className="section-title">{t('Modo de ejecución')}</div>
                <div className="form-grid cols-3">
                  <Select label={t('Modo')} value={settings.mode}
                    options={[{ value: 'paper', label: t('Paper trading') }, { value: 'live', label: t('Live (adaptador pendiente)') }]}
                    onChange={(v) => setTop('mode', v)} hint={t('LIVE no está disponible: falta el adaptador del broker.')} />
                  <Select label={t('Proveedor de datos')} value={settings.feed.provider}
                    options={[{ value: 'simulated', label: t('Replay simulado (demo)') }, { value: 'csv', label: t('CSV histórico') }, { value: 'live', label: t('Proveedor en vivo') }]}
                    onChange={(v) => set('feed', 'provider', v)} hint={t('Cambiar de proveedor reinicia la sesión del motor.')} />
                  <Num label={t('Velocidad de replay (velas/s)')} value={settings.feed.replay_speed} onChange={(v) => set('feed', 'replay_speed', v)} step={0.5} min={0.1} />
                  <Text label={t('Ruta del CSV')} value={settings.feed.csv_path} onChange={(v) => set('feed', 'csv_path', v)} hint={t('Columnas: timestamp,symbol,open,high,low,close,volume[,contract][,expiry]')} />
                  <Select label={t('Serie de contratos')} value={settings.feed.series_mode || 'adjusted'}
                    options={[{ value: 'adjusted', label: t('Ajustada (continua, recomendada)') }, { value: 'raw', label: t('Raw (precios del proveedor)') }]}
                    onChange={(v) => set('feed', 'series_mode', v)} hint={t('La serie ajustada desplaza el histórico por el spread de cada roll.')} />
                  <Text label={t('Fecha de inicio (YYYY-MM-DD)')} value={settings.feed.start_date} onChange={(v) => set('feed', 'start_date', v)} hint={t('Vacío = inicio del replay: primera sesión del CSV o sesión actual en simulado.')} />
                  <Num label={t('Latencia simulada (ms)')} value={settings.feed.latency_ms} onChange={(v) => set('feed', 'latency_ms', v)} min={0} />
                </div>
                <FilterToggle
                  label={t('Repetir sesiones en bucle (replay)')}
                  checked={settings.feed.loop_sessions}
                  onChange={(v) => set('feed', 'loop_sessions', v)}
                  disabled={settings.feed.provider !== 'simulated'}
                  hint={settings.feed.provider === 'simulated' ? undefined : t('Solo aplica al replay simulado; el CSV se reproduce una vez.')}
                />
                <FilterToggle label={t('Excluir sesiones de roll')} checked={settings.feed.exclude_roll_sessions !== false} onChange={(v) => set('feed', 'exclude_roll_sessions', v)} />
                <div className="hstack" style={{ marginTop: 8 }}>
                  <Pill tone={settings.feed.provider === 'simulated' ? 'warn' : settings.feed.provider === 'csv' ? 'info' : 'success'}>
                    {settings.feed.provider === 'simulated'
                      ? t('Datos simulados: no son mercado real')
                      : settings.feed.provider === 'csv'
                        ? t('Datos históricos reales (CSV)')
                        : t('Datos en vivo')}
                  </Pill>
                </div>
              </div>

              <div data-config-section data-config-title={t('Validación del CSV histórico')} data-config-keywords="avanzado advanced validar validate csv columnas columns formato format ruta path">
                <div className="section-title">{t('Validación del CSV histórico')}</div>
                <div className="banner info">
                  <Icon name="chart" size={15} />
                  <div>
                    {t('Formato:')} <code>timestamp,symbol,open,high,low,close,volume[,contract][,expiry]</code> · {t('velas de')}{' '}
                    <strong>{t('1 minuto')}</strong> · {t('una fila por símbolo y minuto.')} <code>timestamp</code>{' '}
                    {t('en ISO-8601 con zona horaria (o epoch en segundos). Las series')}{' '}
                    <strong>{t('MNQ, NQ y ES deben tener exactamente las mismas marcas de tiempo')}</strong>;{' '}
                    {t('el validador rechaza duplicados, OHLC incoherente y desalineaciones. Si declaras contratos, se selecciona el vencimiento más próximo y se excluye la sesión de roll (la última del contrato saliente; configurable arriba).')}
                  </div>
                </div>
                <div className="hstack" style={{ marginTop: 10, flexWrap: 'wrap' }}>
                  <button type="button" className="btn" onClick={checkCsv} disabled={csvChecking}>
                    <Icon name="check" size={13} /> {csvChecking ? t('Validando…') : t('Validar CSV')}
                  </button>
                  <span className="muted" style={{ fontSize: 10.5 }}>
                    {t('Valida la ruta indicada arriba aunque no esté guardada. No arranca ni modifica el motor.')}
                  </span>
                </div>
                {csvError && (
                  <div className="banner danger" role="alert" style={{ marginTop: 10 }}>
                    <Icon name="alert" size={15} />
                    <div>{renderUiMessage(csvError, lang, t)}</div>
                  </div>
                )}
                {csvReport && (
                  <div className={`banner ${csvReport.ok ? 'success' : 'danger'}`} role={csvReport.ok ? 'status' : 'alert'} style={{ marginTop: 10, alignItems: 'flex-start' }}>
                    <Icon name={csvReport.ok ? 'check' : 'alert'} size={15} />
                    <div style={{ width: '100%' }}>
                      <strong>{csvReport.ok ? t('CSV válido: series alineadas') : t('CSV rechazado')}</strong>{' '}
                      <span className="muted">{csvReport.path}</span>
                      <div className="kv" style={{ marginTop: 6 }}>
                        <div className="kv-row"><span className="kv-label">{t('Velas comunes')}</span><span className="kv-value">{csvReport.common_bars}</span></div>
                        <div className="kv-row"><span className="kv-label">{t('Rango temporal')}</span><span className="kv-value mono">{csvReport.first_et || '—'} → {csvReport.last_et || '—'}</span></div>
                        <div className="kv-row"><span className="kv-label">{t('Series')}</span><span className="kv-value">{Object.entries(csvReport.counts || {}).map(([s, n]) => `${s}: ${n}`).join(' · ') || '—'}</span></div>
                        {csvReport.dataset_id && (
                          <div className="kv-row"><span className="kv-label">{t('ID del dataset')}</span><span className="kv-value mono">{String(csvReport.dataset_id).slice(0, 16)}…</span></div>
                        )}
                        {csvReport.contracts && (
                          <div className="kv-row"><span className="kv-label">{t('Contratos')}</span><span className="kv-value">
                            {Object.entries(csvReport.contracts).flatMap(([s, list]) => (list as string[]).map((c) => `${s}:${c}`)).join(' · ') || t('sin contrato declarado')}
                          </span></div>
                        )}
                        {csvReport.series_mode && (
                          <div className="kv-row"><span className="kv-label">{t('Serie / rolls')}</span><span className="kv-value">
                            {csvReport.series_mode === 'adjusted' ? t('ajustada') : t('raw')}
                            {' · '}{csvReport.roll_sessions?.length || 0} roll(s)
                            {csvReport.excluded_sessions?.length ? t(' · {count} excluida(s)', { count: csvReport.excluded_sessions.length }) : ''}
                          </span></div>
                        )}
                        <div className="kv-row"><span className="kv-label">{t('Alineado al minuto')}</span><span className={`kv-value ${csvReport.aligned ? 'pos' : 'neg'}`}>{csvReport.aligned ? t('Sí') : t('No')}</span></div>
                        {csvReport.session_validation && (
                          <div className="kv-row">
                            <span className="kv-label">{t('Sesiones RTH')}</span>
                            <span className={`kv-value ${csvReport.session_validation.ok ? 'pos' : 'neg'}`}>
                              {csvReport.session_validation.ok
                                ? t('Completas (09:00–16:00 ET)')
                                : t('{count} inválidas', { count: csvReport.session_validation.invalid_sessions })}
                            </span>
                          </div>
                        )}
                        {csvReport.gap_count > 0 && (
                          <div className="kv-row"><span className="kv-label">{t('Huecos')}</span><span className="kv-value">{t('{count} · máx {min} min', { count: csvReport.gap_count, min: Math.round((csvReport.max_gap_seconds || 0) / 60) })}</span></div>
                        )}
                      </div>
                      {csvReport.errors?.length > 0 && (
                        <div style={{ marginTop: 6 }} className="neg">{csvReport.errors.map((err: string) => translateServerMessage(err, lang)).join(' · ')}</div>
                      )}
                      {csvReport.warnings?.length > 0 && (
                        <div style={{ marginTop: 6 }} className="muted">{csvReport.warnings.map((warn: string) => translateServerMessage(warn, lang)).join(' · ')}</div>
                      )}
                    </div>
                  </div>
                )}
              </div>

              <div data-config-section data-config-title={t('Broker')} data-config-keywords="avanzado advanced broker simulado simulated conectar connect live">
                <BrokerCard />
              </div>

              <div data-config-section data-config-title={t('Notificaciones')} data-config-keywords="avanzado advanced notificaciones notifications telegram ntfy avisos alerts eventos events">
                <NotifyCard />
              </div>

              <div data-config-section data-config-title={t('Salud del sistema')} data-config-keywords="avanzado advanced salud health sistema system estado status versión version motor engine disco disk actualización update">
                <SystemHealthCard />
              </div>

              <div data-config-section data-config-title={t('Copia de seguridad')} data-config-keywords="avanzado advanced copia backup seguridad security restaurar restore descargar download zip">
                <BackupCard />
              </div>

              <div data-config-section data-config-title={t('Broker y autorizaciones (solo LIVE)')} data-config-keywords="avanzado advanced live broker autorizaciones authorizations credenciales credentials tradovate ibkr rithmic">
                <div className="section-title">{t('Broker y autorizaciones (solo LIVE)')}</div>
                <div className="banner info">
                  <Icon name="lock" size={15} />
                  <div>
                    {t('El paper trading no necesita broker, credenciales ni confirmación. Estos campos solo se aplican si se habilita LIVE.')}
                  </div>
                </div>
                <div className="form-grid cols-3" style={{ marginTop: 10 }}>
                  <Select label="Broker" value={settings.live.broker}
                    options={[{ value: 'none', label: t('Ninguno') }, { value: 'tradovate', label: 'Tradovate' }, { value: 'ibkr', label: 'Interactive Brokers' }, { value: 'rithmic', label: 'Rithmic' }]}
                    onChange={(v) => set('live', 'broker', v)} hint={t('Solo se usa en LIVE; en paper puede quedar en Ninguno.')} />
                  <Select label={t('Entorno')} value={settings.live.environment}
                    options={[{ value: 'demo', label: t('Demo / simulación') }, { value: 'live', label: t('Producción') }]}
                    onChange={(v) => set('live', 'environment', v)} />
                  <Text label={t('Referencia de cuenta')} value={settings.live.account_ref} onChange={(v) => set('live', 'account_ref', v)} hint={t('No introduzcas credenciales aquí: usa variables de entorno.')} />
                  <Text label={t('Fuente de datos')} value={settings.live.data_feed} onChange={(v) => set('live', 'data_feed', v)} hint={t('Ej. CME data bundle / API del broker.')} />
                  <Text label={t('Confirmación explícita')} value={settings.live.live_confirmation} onChange={(v) => set('live', 'live_confirmation', v)} placeholder="HABILITAR LIVE" hint={t('Solo se exige en LIVE; el paper no requiere confirmación. Escribe exactamente HABILITAR LIVE.')} />
                </div>
                <FilterToggle label={t('Live habilitado')} checked={settings.live.live_enabled} onChange={(v) => set('live', 'live_enabled', v)} hint={t('Solo marca la intención; el adaptador del broker aún no está implementado.')} />
                <div className={`banner ${settings.mode === 'live' ? 'danger' : 'info'}`} style={{ marginTop: 10 }}>
                  <Icon name={settings.mode === 'live' ? 'alert' : 'lock'} size={15} />
                  <div>
                    {settings.mode === 'live' ? (
                      <>
                        <strong>{t('Modo LIVE seleccionado.')}</strong>{' '}
                        {t('El motor rechazará el arranque porque el adaptador del broker no está implementado. No se envía dinero real.')}
                      </>
                    ) : (
                      <>
                        {t('En LIVE, las credenciales se leen de variables de entorno')} (<code>TRADOVATE_*</code>, <code>IBKR_*</code>, <code>RITHMIC_*</code>).{' '}
                        {t('Este proyecto no incluye credenciales ni conexiones reales; consulta')} <code>docs/PROVEEDORES.md</code>.
                      </>
                    )}
                  </div>
                </div>
                <div className="hstack" style={{ marginTop: 10 }}>
                  <Pill tone={settings.live.broker !== 'none' ? 'success' : 'muted'}>{settings.live.broker !== 'none' ? t('Broker definido') : t('Broker sin definir')}</Pill>
                  <Pill tone={settings.live.live_enabled ? 'warn' : 'muted'}>{settings.live.live_enabled ? t('Live armado') : t('Live desarmado')}</Pill>
                  <Pill tone={settings.mode === 'live' ? 'danger' : liveConfigured ? 'warn' : 'muted'}>
                    {liveConfigured ? t('LIVE: adaptador pendiente') : t('LIVE: requisitos incompletos')}
                  </Pill>
                </div>
              </div>

              <div data-config-section data-config-title={t('Apariencia')} data-config-keywords="avanzado advanced apariencia appearance aspecto">
                <div className="section-title">{t('Apariencia')}</div>
                <div
                  className="hstack"
                  data-config-field
                  data-config-text={`${t('Tema del panel')} ${t('Se guarda en este navegador. Auto sigue el tema claro u oscuro del sistema.')}`}
                  style={{ justifyContent: 'space-between', alignItems: 'flex-start', gap: 16 }}
                >
                  <div>
                    <div className="switch-label" style={{ fontWeight: 600 }}>{t('Tema del panel')}</div>
                    <div className="hint">{t('Se guarda en este navegador. Auto sigue el tema claro u oscuro del sistema.')}</div>
                  </div>
                  <ThemeSwitch showLabels />
                </div>
                <div
                  className="hstack"
                  data-config-field
                  data-config-text={`${t('Idioma del panel')} ${t('Elige español o inglés. Se guarda en este navegador.')}`}
                  style={{ justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginTop: 12 }}
                >
                  <div>
                    <div className="switch-label" style={{ fontWeight: 600 }}>{t('Idioma del panel')}</div>
                    <div className="hint">{t('Elige español o inglés. Se guarda en este navegador.')}</div>
                  </div>
                  <LanguageSwitch showLabels />
                </div>
              </div>

              <div data-config-section data-config-title={t('Aviso al guardar')} data-config-keywords="avanzado advanced guardar save cambios changes proveedor provider estrategia strategy posición abierta open position">
                <div className="banner warn">
                  <Icon name="alert" size={15} />
                  <div>
                    {t('Guardar cambios de proveedor o de estrategia reinicia el estado de la estrategia de la sesión. Si hay una posición abierta, el servidor bloquea los cambios sensibles salvo confirmación forzada.')}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </Card>

      <div className="hstack" style={{ justifyContent: 'flex-end', marginTop: 12 }}>
        <span className="muted" style={{ fontSize: 10.5 }}>
          {t('Motor: {status} · modo {mode}', {
            status: status === 'running' ? t('activo') : status === 'paused' ? t('pausado') : t('detenido'),
            mode: mode ?? '',
          })}
        </span>
        <button
          type="button"
          className="btn"
          onClick={openStatsReset}
          disabled={resettingStats || hasPosition}
          title={t('Reinicia operaciones, equidad y eventos; permite conservar o borrar los backtests')}
        >
          {resettingStats ? t('Reiniciando…') : t('Reiniciar estadísticas')}
        </button>
        <button type="button" className="btn" onClick={() => setResetOpen(true)}>{t('Restaurar por defecto')}</button>
        <button type="button" className="btn primary" onClick={() => save(false)} disabled={saving || !dirty}>{t('Guardar cambios')}</button>
      </div>

      <Modal
        open={statsResetOpen}
        title={t('Reiniciar estadísticas')}
        onClose={() => setStatsResetOpen(false)}
        footer={
          <>
            <button type="button" className="btn ghost" onClick={() => setStatsResetOpen(false)}>{t('Cancelar')}</button>
            <button
              type="button"
              className="btn danger"
              onClick={doResetStats}
              disabled={
                resettingStats ||
                hasPosition ||
                !statsPreview ||
                (deleteBacktests && !confirmDeleteBacktests)
              }
            >
              {resettingStats
                ? t('Reiniciando…')
                : deleteBacktests
                  ? t('Eliminar historial y backtests')
                  : t('Reiniciar y empezar de cero')}
            </button>
          </>
        }
      >
        <p style={{ margin: 0, color: 'var(--text-2)', lineHeight: 1.5 }}>
          {t('Se borrarán las operaciones, la curva de equidad y los eventos. La equidad volverá al capital inicial configurado; los parámetros no cambian. Los backtests guardados se conservan salvo que actives la opción de abajo. Si el motor está activo, se detendrá.')}
        </p>
        <div
          style={{
            marginTop: 14,
            padding: '10px 12px',
            border: '1px solid var(--line)',
            borderRadius: 8,
            background: 'var(--panel-2)',
            color: 'var(--text-2)',
            fontSize: 12,
          }}
        >
          <div style={{ marginBottom: 8, color: 'var(--text)', fontWeight: 600 }}>
            {t('Conteos antes de borrar')}
          </div>
          {statsPreview ? (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 } as React.CSSProperties}>
              <span>{t('Operaciones:')} <strong>{statsPreview.counts.trades}</strong></span>
              <span>{t('Eventos:')} <strong>{statsPreview.counts.events}</strong></span>
              <span>{t('Equidad:')} <strong>{statsPreview.counts.equity}</strong></span>
              <span>{t('Estado del motor:')} <strong>{statsPreview.counts.kv}</strong></span>
              <span>
                {t('Backtests {state}:', { state: deleteBacktests ? t('a eliminar') : t('conservados') })}{' '}
                <strong>{statsPreview.counts.backtests}</strong>
              </span>
              <span>
                {t('Copia previa:')} <strong>{statsPreview.archive ? t('sí') : t('no')}</strong>
              </span>
            </div>
          ) : statsPreviewError ? (
            <div className="banner danger" role="alert" style={{ margin: 0 }}>
              <Icon name="alert" size={15} />
              <div>{renderUiMessage(statsPreviewError, lang, t)}</div>
            </div>
          ) : (
            <span>{t('Calculando conteos…')}</span>
          )}
        </div>
        <div style={{ marginTop: 14 }}>
          <Toggle
            label={t('Borrar también los backtests guardados')}
            checked={deleteBacktests}
            onChange={(v) => {
              setDeleteBacktests(v);
              if (!v) setConfirmDeleteBacktests(false);
            }}
            hint={t('Desmarcado, los resultados de backtest se conservan. Esta acción no se puede deshacer.')}
          />
        </div>
        {deleteBacktests && (
          <div style={{ marginTop: 10 }}>
            <Toggle
              label={t('Confirmo que quiero eliminar los backtests')}
              checked={confirmDeleteBacktests}
              onChange={setConfirmDeleteBacktests}
              hint={t('La eliminación de backtests exige esta confirmación explícita.')}
            />
          </div>
        )}
        <div style={{ marginTop: 10 }}>
          <Toggle
            label={t('Guardar una copia previa de la base')}
            checked={archiveBackup}
            onChange={setArchiveBackup}
            hint={t('Se archiva en backups/ antes de borrar; si falla el archivado, no se borra nada.')}
          />
        </div>
        {hasPosition && (
          <div className="banner danger" style={{ marginTop: 12 }}>
            <Icon name="alert" size={15} />
            <div>{t('Cierra la posición abierta antes de reiniciar las estadísticas.')}</div>
          </div>
        )}
      </Modal>

      <Modal
        open={resetOpen}
        title={t('Restaurar configuración predeterminada')}
        onClose={() => setResetOpen(false)}
        footer={
          <>
            <button type="button" className="btn ghost" onClick={() => setResetOpen(false)}>{t('Cancelar')}</button>
            <button type="button" className="btn danger" onClick={doReset}>{t('Restaurar todo')}</button>
          </>
        }
      >
        <p style={{ margin: 0, color: 'var(--text-2)', lineHeight: 1.5 }}>
          {t('Se reemplazarán todos los parámetros (estrategia, SMT, riesgo, horarios, ejecución y proveedor) por los valores de fábrica. Las operaciones y el historial no se eliminan.')}
        </p>
      </Modal>
    </div>
  );
});

export default function ConfigPage() {
  const { snap, act } = useApp();
  return (
    <ConfigPageContent
      hasPosition={Boolean(snap?.position)}
      status={snap?.status}
      mode={snap?.mode}
      act={act}
    />
  );
}
