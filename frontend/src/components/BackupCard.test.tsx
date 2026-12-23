import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import BackupCard from './BackupCard';

const mocks = vi.hoisted(() => ({
  api: {
    downloadBackup: vi.fn(),
    restoreBackup: vi.fn(),
  },
  saveBlob: vi.fn(),
}));

vi.mock('../api', () => ({ api: mocks.api, saveBlob: mocks.saveBlob }));

function pickFile(name = 'copia.zip') {
  const file = new File(['zip'], name, { type: 'application/zip' });
  fireEvent.change(screen.getByLabelText('Archivo de copia (.zip)'), {
    target: { files: [file] },
  });
  return file;
}

describe('BackupCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.downloadBackup.mockReset();
    mocks.api.restoreBackup.mockReset();
    mocks.saveBlob.mockReset();
    mocks.api.downloadBackup.mockResolvedValue({
      blob: new Blob(['zip']),
      filename: 'yedbot-backup-20261223-0745.zip',
    });
    mocks.api.restoreBackup.mockResolvedValue({
      ok: true,
      message: 'Copia restaurada. Reinicia la app para aplicar los cambios.',
      files: ['config.json', 'notify.json'],
      backup_path: 'data/config.json.bak-20261223-074500',
    });
  });

  it('shows the card with download and restore controls', () => {
    render(<BackupCard />);

    expect(screen.getByText('Copia de seguridad')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Descargar copia/ })).toBeEnabled();
    expect(screen.getByRole('button', { name: /Restaurar copia/ })).toBeEnabled();
    expect(screen.getByLabelText('Archivo de copia (.zip)')).toHaveAttribute('accept', '.zip,application/zip');
    expect(screen.getByText(/No incluye la base de datos ni los registros/)).toBeInTheDocument();
  });

  it('downloads the backup zip and shows the filename', async () => {
    render(<BackupCard />);

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));

    await waitFor(() => expect(mocks.saveBlob).toHaveBeenCalledTimes(1));
    expect(mocks.saveBlob.mock.calls[0][1]).toBe('yedbot-backup-20261223-0745.zip');
    expect(await screen.findByText('Copia descargada: yedbot-backup-20261223-0745.zip.')).toBeInTheDocument();
  });

  it('shows an error when the download fails', async () => {
    mocks.api.downloadBackup.mockRejectedValueOnce(new Error('Sin conexión con el servidor'));
    render(<BackupCard />);

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Sin conexión con el servidor');
    expect(mocks.saveBlob).not.toHaveBeenCalled();
  });

  it('asks for confirmation before restoring and explains the .bak copy', async () => {
    render(<BackupCard />);

    const file = pickFile('mi-copia.zip');

    expect(await screen.findByText('Restaurar copia de seguridad')).toBeInTheDocument();
    expect(screen.getByText('Se restaurará la configuración desde mi-copia.zip.')).toBeInTheDocument();
    expect(screen.getByText(/config\.json\.bak-<fecha>/)).toBeInTheDocument();
    expect(screen.getByText(/reinicia la app para aplicar los cambios/)).toBeInTheDocument();
    expect(mocks.api.restoreBackup).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: 'Sí, restaurar' }));

    await waitFor(() => expect(mocks.api.restoreBackup).toHaveBeenCalledWith(file));
    expect(
      await screen.findByText(
        'Copia restaurada: config.json, notify.json. La configuración anterior se guardó en data/config.json.bak-20261223-074500. Reinicia la app para aplicar los cambios.',
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText('Restaurar copia de seguridad')).not.toBeInTheDocument();
  });

  it('cancels the restore without calling the API', async () => {
    render(<BackupCard />);

    pickFile();
    expect(await screen.findByText('Restaurar copia de seguridad')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));

    expect(screen.queryByText('Restaurar copia de seguridad')).not.toBeInTheDocument();
    expect(mocks.api.restoreBackup).not.toHaveBeenCalled();
  });

  it('shows the backend error when the restore fails', async () => {
    mocks.api.restoreBackup.mockRejectedValueOnce(
      new Error('config.json no es válido: risk.initial_capital: Input should be greater than 0'),
    );
    render(<BackupCard />);

    pickFile();
    fireEvent.click(await screen.findByRole('button', { name: 'Sí, restaurar' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'config.json no es válido: risk.initial_capital: Input should be greater than 0',
    );
  });

  it('omits the backup path when there was no previous config', async () => {
    mocks.api.restoreBackup.mockResolvedValueOnce({
      ok: true,
      message: 'Copia restaurada.',
      files: ['config.json'],
      backup_path: null,
    });
    render(<BackupCard />);

    pickFile();
    fireEvent.click(await screen.findByRole('button', { name: 'Sí, restaurar' }));

    expect(
      await screen.findByText('Copia restaurada: config.json. Reinicia la app para aplicar los cambios.'),
    ).toBeInTheDocument();
  });

  it('translates the restore error in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.api.restoreBackup.mockRejectedValueOnce(new Error('El archivo no es un ZIP válido.'));
    render(
      <I18nProvider>
        <BackupCard />
      </I18nProvider>,
    );

    fireEvent.change(screen.getByLabelText('Backup file (.zip)'), {
      target: { files: [new File(['zip'], 'copia.zip', { type: 'application/zip' })] },
    });
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, restore' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('The file is not a valid ZIP.');
  });

  it('translates the card to English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <BackupCard />
      </I18nProvider>,
    );

    expect(screen.getByText('Backup')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Download backup/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Restore backup/ })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Download backup/ }));
    expect(await screen.findByText('Backup downloaded: yedbot-backup-20261223-0745.zip.')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Backup file (.zip)'), {
      target: { files: [new File(['zip'], 'copia.zip', { type: 'application/zip' })] },
    });
    expect(await screen.findByText('Restore backup settings')).toBeInTheDocument();
    expect(screen.getByText('Settings will be restored from copia.zip.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Yes, restore' })).toBeInTheDocument();
  });

  it('updates visible feedback when the language changes', async () => {
    render(
      <I18nProvider>
        <LanguageSwitch />
        <BackupCard />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));
    expect(await screen.findByText('Copia descargada: yedbot-backup-20261223-0745.zip.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Backup downloaded: yedbot-backup-20261223-0745.zip.')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Backup file (.zip)'), {
      target: { files: [new File(['zip'], 'copia.zip', { type: 'application/zip' })] },
    });
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, restore' }));
    expect(
      await screen.findByText(
        'Backup restored: config.json, notify.json. The previous settings were saved to data/config.json.bak-20261223-074500. Restart the app to apply the changes.',
      ),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'ES' }));
    expect(
      screen.getByText(
        'Copia restaurada: config.json, notify.json. La configuración anterior se guardó en data/config.json.bak-20261223-074500. Reinicia la app para aplicar los cambios.',
      ),
    ).toBeInTheDocument();
  });

  it('translates the fallback download error when the language changes', async () => {
    mocks.api.downloadBackup.mockRejectedValueOnce(new Error(''));
    render(
      <I18nProvider>
        <LanguageSwitch />
        <BackupCard />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo descargar la copia.');

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Could not download the backup.');
  });
});
