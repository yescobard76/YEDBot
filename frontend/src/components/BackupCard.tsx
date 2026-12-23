import React, { useRef, useState } from 'react';
import { api, saveBlob } from '../api';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import { renderUiMessage, uiKey, uiServer, type UiMessage } from '../uiMessage';
import { Card, Modal } from './ui';
import styles from './BackupCard.module.css';

type Busy = 'download' | 'restore' | null;

export default function BackupCard() {
  const { lang, t } = useI18n();
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState<Busy>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [feedback, setFeedback] = useState<{ ok: boolean; message: UiMessage } | null>(null);

  const download = async () => {
    setBusy('download');
    setFeedback(null);
    try {
      const { blob, filename } = await api.downloadBackup();
      saveBlob(blob, filename);
      setFeedback({ ok: true, message: uiKey('Copia descargada: {file}.', { file: filename }) });
    } catch (e: any) {
      setFeedback({ ok: false, message: uiServer(e?.message, 'No se pudo descargar la copia.') });
    } finally {
      setBusy(null);
    }
  };

  const pickFile = () => {
    setFeedback(null);
    inputRef.current?.click();
  };

  const onFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] || null;
    event.target.value = '';
    if (file) {
      setFeedback(null);
      setPendingFile(file);
    }
  };

  const closeModal = () => {
    if (busy === 'restore') return;
    setPendingFile(null);
  };

  const confirmRestore = async () => {
    if (!pendingFile) return;
    const file = pendingFile;
    setPendingFile(null);
    setBusy('restore');
    setFeedback(null);
    try {
      const res = await api.restoreBackup(file);
      const files = res.files?.length ? res.files.join(', ') : 'config.json';
      const parts: UiMessage[] = [uiKey('Copia restaurada: {files}.', { files })];
      if (res.backup_path) {
        parts.push(uiKey('La configuración anterior se guardó en {path}.', { path: res.backup_path }));
      }
      parts.push(uiKey('Reinicia la app para aplicar los cambios.'));
      setFeedback({ ok: true, message: { parts } });
    } catch (e: any) {
      setFeedback({ ok: false, message: uiServer(e?.message, 'No se pudo restaurar la copia.') });
    } finally {
      setBusy(null);
    }
  };

  return (
    <>
      <Card
        title={t('Copia de seguridad')}
        sub={t('Guarda tu configuración en un archivo ZIP y restáurala cuando quieras.')}
        className={styles.card}
      >
        <p className={styles.explain}>
          {t('La copia incluye la configuración y las notificaciones. No incluye la base de datos ni los registros.')}
        </p>
        <div className={styles.actions}>
          <button type="button" className="btn primary" onClick={download} disabled={busy !== null}>
            <Icon name="download" size={13} />{' '}
            {busy === 'download' ? t('Descargando…') : t('Descargar copia')}
          </button>
          <button type="button" className="btn" onClick={pickFile} disabled={busy !== null}>
            <Icon name="refresh" size={13} />{' '}
            {busy === 'restore' ? t('Restaurando…') : t('Restaurar copia')}
          </button>
          <input
            ref={inputRef}
            type="file"
            accept=".zip,application/zip"
            className={styles.fileInput}
            aria-label={t('Archivo de copia (.zip)')}
            onChange={onFileChange}
            tabIndex={-1}
          />
        </div>
        <p className={styles.note}>
          {t('La copia se descarga en este equipo. Guárdala en un lugar seguro.')}
        </p>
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
      </Card>

      <Modal
        open={pendingFile !== null}
        title={t('Restaurar copia de seguridad')}
        onClose={closeModal}
        footer={
          <>
            <button type="button" className="btn" onClick={closeModal} disabled={busy === 'restore'}>
              {t('Cancelar')}
            </button>
            <button
              type="button"
              className="btn primary"
              onClick={confirmRestore}
              disabled={busy === 'restore'}
            >
              {t('Sí, restaurar')}
            </button>
          </>
        }
      >
        <p className={styles.modalText}>
          {t('Se restaurará la configuración desde {file}.', { file: pendingFile?.name || '' })}
        </p>
        <div className="banner info">
          <Icon name="shield" size={15} />
          <div>
            {t(
              'Antes de escribir, la configuración actual se guarda como config.json.bak-<fecha> en la carpeta de datos.',
            )}
          </div>
        </div>
        <p className={styles.modalText}>
          {t('Se reemplazarán config.json y notify.json (si la copia lo incluye).')}
        </p>
        <div className="banner warn">
          <Icon name="alert" size={15} />
          <div>{t('Después de restaurar, reinicia la app para aplicar los cambios.')}</div>
        </div>
      </Modal>
    </>
  );
}
