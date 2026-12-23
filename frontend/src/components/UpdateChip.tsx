import React, { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { Icon } from '../icons';
import type { UpdateStatus } from '../types';

const POLL_MS = 10 * 60 * 1000;

export default function UpdateChip() {
  const [status, setStatus] = useState<UpdateStatus | null>(null);
  const [open, setOpen] = useState(false);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [appliedMessage, setAppliedMessage] = useState<string | null>(null);
  const rootRef = useRef<HTMLDivElement | null>(null);

  const load = useCallback(async (refresh = false) => {
    try {
      const data = await api.updateStatus(refresh);
      setStatus(data);
      return data;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    let alive = true;
    const run = async () => {
      try {
        const data = await api.updateStatus();
        if (alive) setStatus(data);
      } catch {
        /* si falla la consulta, se reintenta en la próxima vuelta */
      }
    };
    run();
    const id = window.setInterval(run, POLL_MS);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, []);

  useEffect(() => {
    if (!open) return;
    const onPointer = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const available = Boolean(status?.available);
  if (!available && !appliedMessage) return null;

  const count = status?.change_count ?? status?.changes?.length ?? 0;
  const changes = status?.changes ?? [];
  const countLabel = count === 1 ? '1 cambio' : `${count} cambios`;
  const blocked = status?.blocked_reason || null;
  const checkError = status?.error || null;

  const toggle = () => {
    const next = !open;
    setOpen(next);
    if (next) {
      setError(null);
      load(true);
    }
  };

  const apply = async () => {
    setApplying(true);
    setError(null);
    try {
      const result = await api.applyUpdate();
      setAppliedMessage(result.message || 'Actualización aplicada. Reinicia la app para usar la nueva versión.');
      setStatus((prev) => (prev ? { ...prev, available: false, can_apply: false, blocked_reason: null } : prev));
      setOpen(false);
    } catch (e: any) {
      setError(e?.message || 'No se pudo aplicar la actualización.');
    } finally {
      setApplying(false);
    }
  };

  if (appliedMessage) {
    return (
      <div className="update-strip applied" role="status">
        <span className="update-chip static">
          <Icon name="check" size={13} />
          <span>{appliedMessage}</span>
        </span>
      </div>
    );
  }

  return (
    <div className={`update-strip${open ? ' open' : ''}`} ref={rootRef}>
      <button
        type="button"
        className="update-chip"
        onClick={toggle}
        aria-expanded={open}
        aria-haspopup="dialog"
        title="Ver detalles de la actualización"
      >
        <span className="update-dot" />
        <Icon name="download" size={13} />
        <span>Nueva versión disponible · {countLabel}</span>
        <Icon name="chevronRight" size={12} className="update-chevron" />
      </button>
      {open && (
        <div className="update-popover" role="dialog" aria-label="Detalles de la actualización">
          <div className="update-popover-head">
            <div>
              <div className="update-popover-title">Nueva versión en GitHub</div>
              <div className="update-popover-sub">
                <code>{status?.current_commit || '?'}</code>
                <span>→</span>
                <code>{status?.latest_commit || '?'}</code>
              </div>
            </div>
            <button
              type="button"
              className="btn ghost icon"
              onClick={() => setOpen(false)}
              title="Cerrar"
              aria-label="Cerrar"
            >
              <Icon name="close" size={12} />
            </button>
          </div>
          <div className="update-changes">
            <div className="update-changes-title">{count === 1 ? '1 cambio nuevo' : `${count} cambios nuevos`}</div>
            <ul>
              {changes.length === 0 && <li className="muted">Sin detalle de cambios.</li>}
              {changes.map((subject, index) => (
                <li key={`${index}-${subject}`}>{subject}</li>
              ))}
            </ul>
          </div>
          {blocked && (
            <div className="update-note warn">
              <Icon name="alert" size={13} />
              <span>{blocked}</span>
            </div>
          )}
          {checkError && (
            <div className="update-note warn">
              <Icon name="alert" size={13} />
              <span>{checkError}</span>
            </div>
          )}
          {error && (
            <div className="update-note danger">
              <Icon name="alert" size={13} />
              <span>{error}</span>
            </div>
          )}
          <div className="update-popover-foot">
            <span className="update-hint">Se aplica con git pull --ff-only. Después reinicia la app.</span>
            <div className="update-actions">
              <button type="button" className="btn ghost sm" onClick={() => load(true)} disabled={applying}>
                <Icon name="refresh" size={12} /> Revisar
              </button>
              <button
                type="button"
                className="btn primary sm"
                onClick={apply}
                disabled={applying || Boolean(blocked) || !status?.can_apply}
              >
                <Icon name="download" size={12} /> {applying ? 'Actualizando…' : 'Actualizar'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
