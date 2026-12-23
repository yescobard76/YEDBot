import React, { useEffect, useId, useState } from 'react';
import { api } from '../api';
import type { NotifyConfigInput, NotifyEventKind, NotifyStatus, NotifyTestResult } from '../api';
import { Icon } from '../icons';
import { Card, Pill, Toggle } from './ui';
import { useI18n } from '../i18n';
import { renderUiMessage, uiKey, uiServer, type UiMessage } from '../uiMessage';

type Provider = 'off' | 'telegram' | 'ntfy';

const EVENT_OPTIONS: Array<{ kind: NotifyEventKind; label: string; hint: string }> = [
  { kind: 'entry', label: 'Entrada ejecutada', hint: 'Cuando el bot abre una operación.' },
  { kind: 'exit', label: 'Operación cerrada', hint: 'Cuando cierra por stop, objetivo o cierre manual.' },
  { kind: 'stop', label: 'Motor detenido', hint: 'Cuando el motor se detiene o se acaban los datos.' },
  { kind: 'emergency', label: 'Parada de emergencia', hint: 'Cuando se activa la parada de emergencia.' },
  { kind: 'daily_loss', label: 'Límite de pérdida diaria', hint: 'Cuando se alcanza el límite del día (una vez al día).' },
  { kind: 'error', label: 'Errores del motor', hint: 'Cuando hay un error del motor, datos, sistema o configuración.' },
];

const ALL_EVENTS: NotifyEventKind[] = EVENT_OPTIONS.map((option) => option.kind);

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
  const { lang, t } = useI18n();
  const providerId = useId();
  const tokenId = useId();
  const chatId = useId();
  const urlId = useId();
  const ntfyTokenId = useId();
  const [status, setStatus] = useState<NotifyStatus | null>(null);
  const [loadError, setLoadError] = useState<UiMessage | null>(null);
  const [provider, setProvider] = useState<Provider>('off');
  const [token, setToken] = useState('');
  const [chat, setChat] = useState('');
  const [url, setUrl] = useState('');
  const [ntfyToken, setNtfyToken] = useState('');
  const [events, setEvents] = useState<NotifyEventKind[]>(ALL_EVENTS);
  const [busy, setBusy] = useState<'save' | 'test' | null>(null);
  const [feedback, setFeedback] = useState<{ ok: boolean; message: UiMessage } | null>(null);

  const applyStatus = (next: NotifyStatus) => {
    setStatus(next);
    setProvider(next.provider);
    setChat(next.telegram.chat_id || '');
    setUrl(next.ntfy.url || '');
    setToken('');
    setNtfyToken('');
    setEvents(next.events ?? ALL_EVENTS);
  };

  const toggleEvent = (kind: NotifyEventKind, checked: boolean) => {
    setEvents((current) => ALL_EVENTS.filter((item) => (item === kind ? checked : current.includes(item))));
    setFeedback(null);
  };

  const load = () => {
    setLoadError(null);
    api
      .notifyStatus()
      .then(applyStatus)
      .catch((e: any) =>
        setLoadError(uiServer(e?.message, 'No se pudo cargar el estado de las notificaciones')),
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
    events,
  });

  const save = async () => {
    setBusy('save');
    setFeedback(null);
    try {
      const res = await api.saveNotifyConfig(payload());
      applyStatus(res.status);
      setFeedback({ ok: true, message: uiServer(res.message, 'Notificaciones guardadas.') });
    } catch (e: any) {
      setFeedback({ ok: false, message: uiServer(e?.message, 'No se pudieron guardar las notificaciones.') });
    } finally {
      setBusy(null);
    }
  };

  const test = async () => {
    if (provider === 'off') {
      setFeedback({ ok: false, message: uiKey('Elige Telegram o ntfy para probar.') });
      return;
    }
    setBusy('test');
    setFeedback(null);
    try {
      const saved = await api.saveNotifyConfig(payload());
      applyStatus(saved.status);
      const res: NotifyTestResult = await api.testNotify();
      if (res.ok) {
        setFeedback({ ok: true, message: uiServer(res.message, 'Mensaje de prueba enviado.') });
      } else {
        setFeedback({
          ok: false,
          message: uiServer(res.error || res.message, 'No se pudo enviar el mensaje de prueba.'),
        });
      }
    } catch (e: any) {
      setFeedback({ ok: false, message: uiServer(e?.message, 'No se pudo enviar el mensaje de prueba.') });
    } finally {
      setBusy(null);
    }
  };

  if (!status) {
    return (
      <Card
        title={t('Notificaciones')}
        sub={t('Avisos de entradas, salidas y errores por Telegram o ntfy.')}
        className="notify-card"
      >
        {loadError ? (
          <div className="banner danger" role="alert">
            <Icon name="alert" size={15} />
            <div>
              {renderUiMessage(loadError, lang, t)}
              <div style={{ marginTop: 8 }}>
                <button type="button" className="btn sm" onClick={load}>
                  {t('Reintentar')}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <p className="muted" role="status">
            {t('Cargando notificaciones…')}
          </p>
        )}
      </Card>
    );
  }

  const active = status.enabled;
  const incomplete = !active && status.provider !== 'off';
  const name = providerLabel(status.provider);
  const statusLine = active
    ? t('Activas por {provider} · {source}.', {
        provider: name,
        source: status.source === 'env' ? t('desde variables de entorno') : t('guardadas en la app'),
      })
    : incomplete
      ? t('Faltan datos para activar {provider}.', { provider: name })
      : t('Las notificaciones están apagadas.');
  const pill = active ? (
    <Pill tone="success" dot>
      {t('Activas')}
    </Pill>
  ) : incomplete ? (
    <Pill tone="warn" dot>
      {t('Faltan datos')}
    </Pill>
  ) : (
    <Pill tone="muted">{t('Apagadas')}</Pill>
  );

  return (
    <Card
      title={t('Notificaciones')}
      sub={t('Avisos de entradas, salidas y errores por Telegram o ntfy.')}
      actions={pill}
      className="notify-card"
    >
      <p className="notify-status" role="status">
        {statusLine}
      </p>

      <div className="form-grid cols-3">
        <Field id={providerId} label={t('Proveedor')} hint={t('Elige por dónde quieres recibir los avisos.')}>
          <select
            id={providerId}
            className="select"
            value={provider}
            onChange={(e) => {
              setProvider(e.target.value as Provider);
              setFeedback(null);
            }}
          >
            <option value="off">{t('Apagado')}</option>
            <option value="telegram">Telegram</option>
            <option value="ntfy">ntfy</option>
          </select>
        </Field>

        {provider === 'telegram' && (
          <>
            <Field
              id={tokenId}
              label={t('Token del bot')}
              hint={t('Te lo da @BotFather. Si lo dejas vacío, se conserva el actual.')}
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
            <Field id={chatId} label={t('ID del chat')} hint={t('Tu id de chat o grupo. Ejemplo: 123456789.')}>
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
            <Field id={urlId} label={t('URL del tema')} hint={t('Por ejemplo: https://ntfy.sh/mi-tema')}>
              <input
                id={urlId}
                className="input"
                value={url}
                placeholder={t('https://ntfy.sh/mi-tema')}
                onChange={(e) => setUrl(e.target.value)}
              />
            </Field>
            <Field
              id={ntfyTokenId}
              label={t('Token (opcional)')}
              hint={t('Solo si tu tema es privado. Si lo dejas vacío, se conserva el actual.')}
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

      <fieldset className="notify-events">
        <legend className="notify-events-title">{t('Avisos que quieres recibir')}</legend>
        <p className="notify-events-hint">
          {t('{count} de {total} marcados · elige qué eventos te llegan por Telegram o ntfy.', {
            count: events.length,
            total: ALL_EVENTS.length,
          })}
        </p>
        <div className="notify-events-grid">
          {EVENT_OPTIONS.map((option) => (
            <Toggle
              key={option.kind}
              label={t(option.label)}
              hint={t(option.hint)}
              checked={events.includes(option.kind)}
              onChange={(checked) => toggleEvent(option.kind, checked)}
            />
          ))}
        </div>
      </fieldset>

      {provider === 'off' && (
        <p className="notify-off">{t('No se enviarán avisos externos. El bot sigue funcionando igual.')}</p>
      )}

      <div className="hstack" style={{ marginTop: 12 }}>
        <button type="button" className="btn primary" onClick={save} disabled={busy !== null}>
          <Icon name="check" size={13} /> {busy === 'save' ? t('Guardando…') : t('Guardar notificaciones')}
        </button>
        <button
          type="button"
          className="btn"
          onClick={test}
          disabled={busy !== null || provider === 'off'}
        >
          <Icon name="play" size={13} /> {busy === 'test' ? t('Enviando…') : t('Probar')}
        </button>
        <span className="muted" style={{ fontSize: 10.5 }}>
          {t('El mensaje de prueba se envía siempre, aunque apagues todos los avisos.')}
        </span>
      </div>

      {feedback && (
        <div
          className={`banner ${feedback.ok ? 'success' : 'danger'}`}
          role={feedback.ok ? 'status' : 'alert'}
          style={{ marginTop: 10 }}
        >
          <Icon name={feedback.ok ? 'check' : 'alert'} size={15} />
          <div>{renderUiMessage(feedback.message, lang, t)}</div>
        </div>
      )}

      <p className="notify-secret-note">
        {t('El token se guarda solo en este equipo y no se muestra en pantalla.')}
      </p>
    </Card>
  );
}
