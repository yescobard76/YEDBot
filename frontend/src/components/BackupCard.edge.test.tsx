import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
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
  fireEvent.change(screen.getByLabelText('Archivo de copia (.zip)'), {
    target: { files: [new File(['zip'], name, { type: 'application/zip' })] },
  });
}

describe('BackupCard edge cases', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mocks.api.downloadBackup.mockReset();
    mocks.api.restoreBackup.mockReset();
    mocks.saveBlob.mockReset();
  });

  it('opens the file picker from the restore button and clears previous feedback', async () => {
    mocks.api.downloadBackup.mockResolvedValue({
      blob: new Blob(['zip']),
      filename: 'copia.zip',
    });
    render(<BackupCard />);

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));
    expect(await screen.findByText('Copia descargada: copia.zip.')).toBeInTheDocument();

    const input = screen.getByLabelText('Archivo de copia (.zip)');
    const clickSpy = vi.spyOn(input, 'click').mockImplementation(() => {});
    fireEvent.click(screen.getByRole('button', { name: /Restaurar copia/ }));

    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(screen.queryByText('Copia descargada: copia.zip.')).not.toBeInTheDocument();
    clickSpy.mockRestore();
  });

  it('ignores an empty file selection', () => {
    render(<BackupCard />);

    fireEvent.change(screen.getByLabelText('Archivo de copia (.zip)'), {
      target: { files: [] },
    });

    expect(screen.queryByText('Restaurar copia de seguridad')).not.toBeInTheDocument();
  });

  it('uses the fallback messages when download or restore fail without a message', async () => {
    mocks.api.downloadBackup.mockRejectedValueOnce({});
    render(<BackupCard />);

    fireEvent.click(screen.getByRole('button', { name: /Descargar copia/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo descargar la copia.');

    mocks.api.restoreBackup.mockRejectedValueOnce({});
    pickFile();
    fireEvent.click(await screen.findByRole('button', { name: 'Sí, restaurar' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo restaurar la copia.');
  });

  it('falls back to config.json when the restore response has no files', async () => {
    mocks.api.restoreBackup.mockResolvedValueOnce({
      ok: true,
      message: 'ok',
      files: [],
      backup_path: null,
    });
    render(<BackupCard />);

    pickFile();
    fireEvent.click(await screen.findByRole('button', { name: 'Sí, restaurar' }));

    expect(
      await screen.findByText('Copia restaurada: config.json. Reinicia la app para aplicar los cambios.'),
    ).toBeInTheDocument();
  });
});
