import React, { useEffect, useId, useState } from 'react';
import { api } from '../api';
import type { NotifyConfigInput, NotifyStatus, NotifyTestResult } from '../api';
import { Icon } from '../icons';
import { Card, Pill } from './ui';

type Provider = 'off' | 'telegram' | 'ntfy';

function Field({
  id,
  label,
  hint,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children}
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function providerLabel(provider: Provider): string {
  if (provider === 'telegram') return 'Telegram';
  if (provider === 'ntfy') return 'ntfy';
  return '';
}

export default function NotifyCard() {
  const providerId = useId();
  const tokenId = useId();
  const chatId = useId();
  const urlId = useId();
  const ntfyTokenId = useId();
  const [status, setStatus] = useState<NotifyStatus | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [provider, setProvider] = useState<Provider>('off');
  const [token, setToken] = useState('');
  const [chat, setChat] = useState('');
  const [url, setUrl] = useState('');
  const [ntfyToken, setNtfyToken] = useState('');
  const [busy, setBusy] = useState<'save' | 'test' | null>(null);
  const [feedback, setFeedback] = useState<{ ok: boolean; text: string } | null>(null);

  const applyStatus = (next: NotifyStatus) => {
    setStatus(next);
    setProvider(next.provider);
    setChat(next.telegram.chat_id || '');
    setUrl(next.ntfy.url || '');
    setToken('');
    setNtfyToken('');
  };

  const load = () => {
    setLoadError(null);
    api
      .notifyStatus()
      .then(applyStatus)
      .catch((e: any) =>
        setLoadError(e?.message || 'No se pudo cargar el estado de las notificaciones'),
      );
  };

  useEffect(() => {
    load();
  }, []);

  const payload = (): NotifyConfigInput => ({
    provider,
    telegram_bot_token: token,
    telegram_chat_id: chat,
    ntfy_url: url,
    ntfy_token: ntfyToken,
  });

  const save = async () => {
    setBusy('save');
    setFeedback(null);
    try {
      const res = await api.saveNotifyConfig(payload());
      applyStatus(res.status);
      setFeedback({ ok: true, text: res.message || 'Notificaciones guardadas.' });
    } catch (e: any) {
      setFeedback({ ok: false, text: e?.message || 'No se pudieron guardar las notificaciones.' });
    } finally {
      setBusy(null);
    }
  };

  const test = async () => {
    if (provider === 'off') {
      setFeedback({ ok: false, text: 'Elige Telegram o ntfy para probar.' });
      return;
    }
    setBusy('test');
    setFeedback(null);
    try {
      const saved = await api.saveNotifyConfig(payload());
      applyStatus(saved.status);
      const res: NotifyTestResult = await api.testNotify();
      if (res.ok) {
        setFeedback({ ok: true, text: res.message || 'Mensaje de prueba enviado.' });
      } else {
        setFeedback({
          ok: false,
          text: res.error || res.message || 'No se pudo enviar el mensaje de prueba.',
        });
      }
    } catch (e: any) {
      setFeedback({ ok: false, text: e?.message || 'No se pudo enviar el mensaje de prueba.' });
    } finally {
      setBusy(null);
    }
  };

  if (!status) {
    return (
      <Card
        title="Notificaciones"
        sub="Avisos de entradas, salidas y errores por Telegram o ntfy."
        className="notify-card"
      >
        {loadError ? (
          <div className="banner danger" role="alert">
            <Icon name="alert" size={15} />
            <div>
              {loadError}
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn sm" onClick={load}>
                  Reintentar
                </button>
              </div>
            </div>
          </div>
        ) : (
          <p className="muted" role="status">
            Cargando notificaciones…
          </p>
        )}
      </Card>
    );
  }

  const active = status.enabled;
  const incomplete = !active && status.provider !== 'off';
  const name = providerLabel(status.provider);
  const statusLine = active
    ? `Activas por ${name} · ${status.source === 'env' ? 'desde variables de entorno' : 'guardadas en la app'}.`
    : incomplete
      ? `Faltan datos para activar ${name}.`
      : 'Las notificaciones están apagadas.';
  const pill = active ? (
    <Pill tone="success" dot>
      Activas
    </Pill>
  ) : incomplete ? (
    <Pill tone="warn" dot>
      Faltan datos
    </Pill>
  ) : (
    <Pill tone="muted">Apagadas</Pill>
  );

  return (
    <Card
      title="Notificaciones"
      sub="Avisos de entradas, salidas y errores por Telegram o ntfy."
      actions={pill}
      className="notify-card"
    >
      <p className="notify-status" role="status">
        {statusLine}
      </p>

      <div className="form-grid cols-3">
        <Field id={providerId} label="Proveedor" hint="Elige por dónde quieres recibir los avisos.">
          <select
            id={providerId}
            className="select"
            value={provider}
            onChange={(e) => {
              setProvider(e.target.value as Provider);
              setFeedback(null);
            }}
          >
            <option value="off">Apagado</option>
            <option value="telegram">Telegram</option>
            <option value="ntfy">ntfy</option>
          </select>
        </Field>

        {provider === 'telegram' && (
          <>
            <Field
              id={tokenId}
              label="Token del bot"
              hint="Te lo da @BotFather. Si lo dejas vacío, se conserva el actual."
            >
              <input
                id={tokenId}
                className="input"
                type="password"
                autoComplete="off"
                value={token}
                placeholder={status.telegram.token_set ? status.telegram.token_masked : '123456:ABC...'}
                onChange={(e) => setToken(e.target.value)}
              />
            </Field>
            <Field id={chatId} label="Chat ID" hint="Tu id de chat o grupo. Ejemplo: 123456789.">
              <input
                id={chatId}
                className="input"
                value={chat}
                placeholder="123456789"
                onChange={(e) => setChat(e.target.value)}
              />
            </Field>
          </>
        )}

        {provider === 'ntfy' && (
          <>
            <Field id={urlId} label="URL del tema" hint="Por ejemplo: https://ntfy.sh/mi-tema">
              <input
                id={urlId}
                className="input"
                value={url}
                placeholder="https://ntfy.sh/mi-tema"
                onChange={(e) => setUrl(e.target.value)}
              />
            </Field>
            <Field
              id={ntfyTokenId}
              label="Token (opcional)"
              hint="Solo si tu tema es privado. Si lo dejas vacío, se conserva el actual."
            >
              <input
                id={ntfyTokenId}
                className="input"
                type="password"
                autoComplete="off"
                value={ntfyToken}
                placeholder={status.ntfy.token_set ? status.ntfy.token_masked : 'tk_...'}
                onChange={(e) => setNtfyToken(e.target.value)}
              />
            </Field>
          </>
        )}
      </div>

      {provider === 'off' && (
        <p className="notify-off">No se enviarán avisos externos. El bot sigue funcionando igual.</p>
      )}

      <div className="hstack" style={{ marginTop: 12 }}>
        <button type="button" className="btn primary" onClick={save} disabled={busy !== null}>
          <Icon name="check" size={13} /> {busy === 'save' ? 'Guardando…' : 'Guardar notificaciones'}
        </button>
        <button
          type="button"
          className="btn"
          onClick={test}
          disabled={busy !== null || provider === 'off'}
        >
          <Icon name="play" size={13} /> {busy === 'test' ? 'Enviando…' : 'Probar'}
        </button>
        <span className="muted" style={{ fontSize: 10.5 }}>
          Los avisos salen al abrir o cerrar una operación, al detener el motor o si hay un error.
        </span>
      </div>

      {feedback && (
        <div
          className={`banner ${feedback.ok ? 'success' : 'danger'}`}
          role="status"
          style={{ marginTop: 10 }}
        >
          <Icon name={feedback.ok ? 'check' : 'alert'} size={15} />
          <div>{feedback.text}</div>
        </div>
      )}

      <p className="notify-secret-note">
        El token se guarda solo en este equipo y no se muestra en pantalla.
      </p>
    </Card>
  );
}
