import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { Card, Empty, Modal, Pill, SkeletonRows } from '../components/ui';
import { Icon } from '../icons';
import { useApp } from '../store';
import { TagStats, Trade } from '../types';
import { dateTimeET, moneySigned, num, pct } from '../utils';
import { useI18n } from '../i18n';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';
import {
  MAX_JOURNAL_TAGS,
  MAX_TAG_LENGTH,
  addTags,
  filterJournalTrades,
  removeTag,
  type TagInputError,
} from '../journalLogic';
import styles from './JournalPage.module.css';

function profitFactorLabel(item: TagStats): string {
  if (item.profit_factor !== null) return num(item.profit_factor);
  return item.wins === 0 && item.losses === 0 ? '—' : '∞';
}

export default function JournalPage() {
  const { snap } = useApp();
  const { lang, t } = useI18n();
  const [trades, setTrades] = useState<Trade[]>([]);
  const [tagStats, setTagStats] = useState<TagStats[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<UiMessage | null>(null);
  const [reload, setReload] = useState(0);
  const [activeTag, setActiveTag] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [editing, setEditing] = useState<Trade | null>(null);
  const [notes, setNotes] = useState('');
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState('');
  const [tagError, setTagError] = useState<TagInputError>(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<UiMessage | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    Promise.all([api.trades({ period: 'all', limit: 500 }), api.journalTags()])
      .then(([res, stats]) => {
        if (!alive) return;
        setTrades(Array.isArray(res?.items) ? res.items : []);
        setTagStats(Array.isArray(stats?.tags) ? stats.tags : []);
        setError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setError(uiServer(err?.message, 'No se pudo cargar el diario'));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [snap?.stats.trades, reload]);

  const filtered = useMemo(
    () => filterJournalTrades(trades, { tag: activeTag, query }),
    [trades, activeTag, query],
  );

  const toggleTag = (tag: string) => {
    setActiveTag((current) => (current && current.toLowerCase() === tag.toLowerCase() ? null : tag));
  };

  const openEditor = useCallback((trade: Trade) => {
    setEditing(trade);
    setNotes(trade.notes || '');
    setTags([...(trade.tags || [])]);
    setTagInput('');
    setTagError(null);
    setSaveError(null);
    setSaved(false);
  }, []);

  const commitTagInput = () => {
    if (!tagInput.trim()) return;
    const result = addTags(tags, tagInput);
    setTags(result.tags);
    setTagError(result.error);
    if (result.error !== 'length') setTagInput('');
  };

  const onTagChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value;
    if (value.includes(',')) {
      const result = addTags(tags, value);
      setTags(result.tags);
      setTagError(result.error);
      setTagInput('');
      return;
    }
    setTagInput(value);
    if (tagError) setTagError(null);
  };

  const onTagKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter' || event.key === ',') {
      event.preventDefault();
      commitTagInput();
      return;
    }
    if (event.key === 'Backspace' && !tagInput && tags.length) {
      event.preventDefault();
      setTags((prev) => prev.slice(0, -1));
      setTagError(null);
    }
  };

  const saveJournal = async () => {
    if (!editing) return;
    const merged = tagInput.trim() ? addTags(tags, tagInput) : { tags, error: null as TagInputError };
    if (merged.error) {
      setTagError(merged.error);
      return;
    }
    setTags(merged.tags);
    setTagInput('');
    setTagError(null);
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const updated = await api.updateJournal(editing.id, { notes, tags: merged.tags });
      setEditing(updated);
      setNotes(updated.notes || '');
      setTags([...(updated.tags || [])]);
      setTrades((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setSaved(true);
      try {
        const stats = await api.journalTags();
        const nextTags = Array.isArray(stats?.tags) ? stats.tags : [];
        setTagStats(nextTags);
        setActiveTag((current) =>
          current && !nextTags.some((item) => item.tag.toLowerCase() === current.toLowerCase())
            ? null
            : current,
        );
      } catch {
        /* las estadísticas se actualizan en el siguiente intento */
      }
    } catch (e: any) {
      setSaveError(uiServer(e?.message, 'No se pudo guardar el diario'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Diario')}</h1>
          <p className="page-sub">{t('Notas y etiquetas de tus operaciones cerradas.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone="info">{t('{count} operaciones', { count: trades.length })}</Pill>
        </div>
      </div>

      {loading && !trades.length ? (
        <Card title={t('Cargando diario…')}>
          <SkeletonRows rows={5} label={t('Cargando diario…')} />
        </Card>
      ) : error && !trades.length ? (
        <Card>
          <Empty
            title={t('No se pudo cargar el diario')}
            text={renderUiMessage(error, lang, t)}
            icon="alert"
            action={
              <button type="button" className="btn" onClick={() => setReload((value) => value + 1)}>
                <Icon name="refresh" size={13} /> {t('Reintentar')}
              </button>
            }
          />
        </Card>
      ) : (
        <>
          {error && (
            <div className="banner warn" role="alert" style={{ marginBottom: 12 }}>
              <Icon name="alert" size={15} />
              <div style={{ flex: 1 }}>{renderUiMessage(error, lang, t)}</div>
              <button type="button" className="btn sm" onClick={() => setReload((value) => value + 1)}>
                {t('Reintentar')}
              </button>
            </div>
          )}
          <div className={styles.layout}>
            <Card
              className={styles.tagsCard}
              title={t('Etiquetas')}
              sub={t('Haz clic en una etiqueta para filtrar.')}
              actions={
                activeTag ? (
                  <button type="button" className="btn ghost sm" onClick={() => setActiveTag(null)}>
                    {t('Ver todas')}
                  </button>
                ) : undefined
              }
            >
              {tagStats.length ? (
                <div className={styles.tagList}>
                  {tagStats.map((item) => {
                    const active = activeTag?.toLowerCase() === item.tag.toLowerCase();
                    return (
                      <button
                        key={item.tag}
                        type="button"
                        className={`${styles.tagBlock} ${active ? styles.tagBlockActive : ''}`}
                        aria-pressed={active}
                        onClick={() => toggleTag(item.tag)}
                      >
                        <span className={styles.tagHead}>
                          <span className={styles.tagName}>{item.tag}</span>
                          <span className={styles.tagTrades}>
                            {t('{count} operaciones', { count: item.trades })}
                          </span>
                        </span>
                        <span className={styles.tagMetrics}>
                          <span className={styles.tagMetric}>
                            <span className={styles.tagMetricLabel}>{t('Aciertos')}</span>
                            <span className={styles.tagMetricValue}>{pct(item.win_rate, 1)}</span>
                          </span>
                          <span className={styles.tagMetric}>
                            <span className={styles.tagMetricLabel}>{t('P&L neto')}</span>
                            <span
                              className={`${styles.tagMetricValue} ${
                                item.net_pnl > 0 ? 'pos' : item.net_pnl < 0 ? 'neg' : ''
                              }`}
                            >
                              {moneySigned(item.net_pnl)}
                            </span>
                          </span>
                          <span className={styles.tagMetric}>
                            <span className={styles.tagMetricLabel}>{t('Profit factor')}</span>
                            <span className={styles.tagMetricValue}>
                              {profitFactorLabel(item)}
                            </span>
                          </span>
                          <span className={styles.tagMetric}>
                            <span className={styles.tagMetricLabel}>{t('R medio')}</span>
                            <span
                              className={`${styles.tagMetricValue} ${
                                item.avg_r > 0 ? 'pos' : item.avg_r < 0 ? 'neg' : ''
                              }`}
                            >
                              {num(item.avg_r)} R
                            </span>
                          </span>
                        </span>
                      </button>
                    );
                  })}
                </div>
              ) : (
                <p className={styles.tagsEmpty}>
                  {t('Aún no hay etiquetas. Abre una operación y añade etiquetas como fomo, news o plan.')}
                </p>
              )}
            </Card>

            <Card className={styles.listCard} noBody>
              <div className={styles.toolbar}>
                <div className={styles.searchField}>
                  <span className={styles.searchIcon} aria-hidden="true">
                    <Icon name="search" size={14} />
                  </span>
                  <input
                    className={`input ${styles.searchInput}`}
                    type="search"
                    aria-label={t('Buscar en notas')}
                    placeholder={t('Buscar en las notas…')}
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                  />
                  {query && (
                    <button
                      type="button"
                      className="btn ghost icon"
                      aria-label={t('Limpiar búsqueda')}
                      onClick={() => setQuery('')}
                    >
                      <Icon name="close" size={12} />
                    </button>
                  )}
                </div>
                {activeTag && (
                  <button
                    type="button"
                    className={styles.activeFilter}
                    aria-label={t('Quitar filtro de etiqueta {tag}', { tag: activeTag })}
                    onClick={() => setActiveTag(null)}
                  >
                    <span>{activeTag}</span>
                    <Icon name="close" size={11} />
                  </button>
                )}
                <span className={styles.count} role="status">
                  {t('{shown} de {total} operaciones', { shown: filtered.length, total: trades.length })}
                </span>
              </div>
              {filtered.length ? (
                <ul className={styles.list} aria-label={t('Operaciones con diario')}>
                  {filtered.map((trade) => (
                    <li key={trade.id} className={styles.item}>
                      <div className={styles.itemTop}>
                        <div className={styles.itemMeta}>
                          <span className={styles.itemDate}>{dateTimeET(trade.exit_ts)}</span>
                          <span className={styles.itemSymbol}>{trade.symbol}</span>
                          <Pill
                            tone={trade.direction === 'long' ? 'success' : 'danger'}
                            className="direction"
                          >
                            {trade.direction === 'long' ? t('Larga') : t('Corta')}
                          </Pill>
                        </div>
                        <div className={styles.itemResult}>
                          <span className={trade.pnl >= 0 ? 'pos' : 'neg'}>{moneySigned(trade.pnl)}</span>
                          <span className={trade.r_multiple >= 0 ? 'pos' : 'neg'}>
                            {num(trade.r_multiple)} R
                          </span>
                        </div>
                      </div>
                      {trade.notes ? (
                        <p className={styles.note}>{trade.notes}</p>
                      ) : (
                        <p className={styles.noNote}>{t('Sin nota')}</p>
                      )}
                      <div className={styles.itemFoot}>
                        <div className={styles.itemTags}>
                          {(trade.tags || []).map((tag) => {
                            const active = activeTag?.toLowerCase() === tag.toLowerCase();
                            return (
                              <button
                                key={tag}
                                type="button"
                                className={`chip ${styles.tagChip} ${active ? styles.tagChipActive : ''}`}
                                aria-pressed={active}
                                onClick={() => toggleTag(tag)}
                              >
                                {tag}
                              </button>
                            );
                          })}
                        </div>
                        <button type="button" className="btn sm" onClick={() => openEditor(trade)}>
                          <Icon name="edit" size={12} /> {t('Editar diario')}
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : trades.length ? (
                <Empty
                  title={t('Sin operaciones con esos filtros')}
                  text={t('Prueba con otra etiqueta o limpia la búsqueda.')}
                  icon="journal"
                  action={
                    <button
                      type="button"
                      className="btn"
                      onClick={() => {
                        setActiveTag(null);
                        setQuery('');
                      }}
                    >
                      {t('Quitar filtros')}
                    </button>
                  }
                />
              ) : (
                <Empty
                  title={t('Sin operaciones cerradas')}
                  text={t('Cuando el bot cierre operaciones, podrás anotar y etiquetar cada una aquí.')}
                  icon="journal"
                />
              )}
            </Card>
          </div>
        </>
      )}

      <Modal
        open={!!editing}
        title={t('Diario de la operación')}
        onClose={() => setEditing(null)}
        width={600}
      >
        {editing && (
          <>
            <div className={styles.modalSummary}>
              <div className={styles.itemMeta}>
                <span className={styles.itemDate}>{dateTimeET(editing.exit_ts)}</span>
                <span className={styles.itemSymbol}>{editing.symbol}</span>
                <Pill tone={editing.direction === 'long' ? 'success' : 'danger'} className="direction">
                  {editing.direction === 'long' ? t('Larga') : t('Corta')}
                </Pill>
              </div>
              <div className={styles.itemResult}>
                <span className={editing.pnl >= 0 ? 'pos' : 'neg'}>{moneySigned(editing.pnl)}</span>
                <span className={editing.r_multiple >= 0 ? 'pos' : 'neg'}>
                  {num(editing.r_multiple)} R
                </span>
              </div>
            </div>
            <div className="field">
              <label htmlFor="journal-edit-notes">{t('Notas')}</label>
              <textarea
                id="journal-edit-notes"
                className="input"
                rows={4}
                maxLength={5000}
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                placeholder={t('Qué pasó y qué harías distinto')}
              />
            </div>
            <div className="field">
              <label htmlFor="journal-edit-tags">{t('Etiquetas')}</label>
              <div className={styles.chipInput}>
                {tags.map((tag) => (
                  <span key={tag} className={styles.editChip}>
                    {tag}
                    <button
                      type="button"
                      className={styles.chipRemove}
                      aria-label={t('Quitar etiqueta {tag}', { tag })}
                      onClick={() => {
                        setTags((prev) => removeTag(prev, tag));
                        setTagError(null);
                      }}
                    >
                      <Icon name="close" size={10} />
                    </button>
                  </span>
                ))}
                <input
                  id="journal-edit-tags"
                  className={styles.chipInputField}
                  value={tagInput}
                  onChange={onTagChange}
                  onKeyDown={onTagKeyDown}
                  onBlur={commitTagInput}
                  placeholder={
                    tags.length >= MAX_JOURNAL_TAGS ? t('Máximo 5 etiquetas') : t('fomo, news, plan')
                  }
                  autoComplete="off"
                  spellCheck={false}
                />
              </div>
              <span className="hint">
                {t('Máximo 5 etiquetas. Escribe una y pulsa Enter o coma.')}
              </span>
              {tagError && (
                <span className={styles.fieldError} role="alert">
                  {tagError === 'limit'
                    ? t('Máximo 5 etiquetas.')
                    : t('Cada etiqueta puede tener hasta {max} caracteres.', { max: MAX_TAG_LENGTH })}
                </span>
              )}
            </div>
            {saveError && (
              <div className="banner danger" role="alert">
                {renderUiMessage(saveError, lang, t)}
              </div>
            )}
            <div className={styles.modalFoot}>
              <span className={styles.savedStatus} role="status">
                {saved ? t('Diario guardado.') : ''}
              </span>
              <div className="hstack">
                <button type="button" className="btn" onClick={() => setEditing(null)}>
                  {t('Cancelar')}
                </button>
                <button type="button" className="btn primary" disabled={saving} onClick={saveJournal}>
                  {saving ? t('Guardando…') : t('Guardar diario')}
                </button>
              </div>
            </div>
          </>
        )}
      </Modal>
    </div>
  );
}
