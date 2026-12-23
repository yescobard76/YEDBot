import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { UpdateStatus } from '../types';
import { I18nProvider, LANG_STORAGE_KEY, LanguageSwitch } from '../i18n';
import UpdateChip from './UpdateChip';

const mocks = vi.hoisted(() => ({
  updateStatus: vi.fn(),
  applyUpdate: vi.fn(),
}));

vi.mock('../api', () => ({
  api: { updateStatus: mocks.updateStatus, applyUpdate: mocks.applyUpdate },
}));

function makeStatus(overrides: Partial<UpdateStatus> = {}): UpdateStatus {
  return {
    ok: true,
    available: true,
    current_commit: 'aaaaaaa',
    current_commit_full: 'a'.repeat(40),
    latest_commit: 'bbbbbbb',
    latest_commit_full: 'b'.repeat(40),
    behind: 2,
    ahead: 0,
    changes: ['Add update check', 'Fix banner'],
    change_count: 2,
    branch: 'main',
    dirty: false,
    can_apply: true,
    reason: null,
    blocked_reason: null,
    engine_busy: false,
    checked_at: 1766450000,
    cached: false,
    error: null,
    ...overrides,
  };
}

describe('UpdateChip', () => {
  beforeEach(() => {
    mocks.updateStatus.mockReset();
    mocks.applyUpdate.mockReset();
  });

  it('renders nothing when there is no update', async () => {
    mocks.updateStatus.mockResolvedValue(makeStatus({ available: false, behind: 0, change_count: 0, changes: [] }));
    const { container } = render(<UpdateChip />);

    await waitFor(() => expect(mocks.updateStatus).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it('shows the chip, opens the details and applies the update', async () => {
    mocks.updateStatus.mockResolvedValue(makeStatus());
    mocks.applyUpdate.mockResolvedValue({
      ok: true,
      updated: true,
      message: 'Actualización aplicada. Reinicia la app para usar la nueva versión.',
    });
    render(<UpdateChip />);

    const chip = await screen.findByRole('button', { name: /Nueva versión disponible · 2 cambios/ });
    fireEvent.click(chip);

    expect(await screen.findByRole('dialog', { name: 'Detalles de la actualización' })).toBeInTheDocument();
    expect(screen.getByText('Add update check')).toBeInTheDocument();
    expect(screen.getByText('Fix banner')).toBeInTheDocument();
    expect(screen.getByText('aaaaaaa')).toBeInTheDocument();
    expect(screen.getByText('bbbbbbb')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Actualizar/ }));

    await waitFor(() => expect(mocks.applyUpdate).toHaveBeenCalledTimes(1));
    expect(
      await screen.findByText('Actualización aplicada. Reinicia la app para usar la nueva versión.'),
    ).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('uses singular text for one change', async () => {
    mocks.updateStatus.mockResolvedValue(makeStatus({ behind: 1, change_count: 1, changes: ['Solo un cambio'] }));
    render(<UpdateChip />);

    expect(await screen.findByRole('button', { name: /Nueva versión disponible · 1 cambio/ })).toBeInTheDocument();
  });

  it('shows the blocked reason and disables the update button', async () => {
    mocks.updateStatus.mockResolvedValue(
      makeStatus({
        can_apply: false,
        engine_busy: true,
        blocked_reason: 'El motor está activo. Detén el motor antes de actualizar.',
      }),
    );
    render(<UpdateChip />);

    fireEvent.click(await screen.findByRole('button', { name: /Nueva versión disponible/ }));

    expect(await screen.findByText('El motor está activo. Detén el motor antes de actualizar.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Actualizar/ })).toBeDisabled();
  });

  it('shows the API error when applying fails', async () => {
    mocks.updateStatus.mockResolvedValue(makeStatus());
    mocks.applyUpdate.mockRejectedValue(new Error('Hay una posición abierta. Ciérrala antes de actualizar.'));
    render(<UpdateChip />);

    fireEvent.click(await screen.findByRole('button', { name: /Nueva versión disponible/ }));
    fireEvent.click(await screen.findByRole('button', { name: /Actualizar/ }));

    expect(await screen.findByText('Hay una posición abierta. Ciérrala antes de actualizar.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Actualizar/ })).toBeEnabled();
  });

  it('translates the blocked reason and applied message in English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.updateStatus.mockResolvedValue(
      makeStatus({
        can_apply: false,
        engine_busy: true,
        blocked_reason: 'El motor está activo. Detén el motor antes de actualizar.',
      }),
    );
    const { unmount } = render(
      <I18nProvider>
        <UpdateChip />
      </I18nProvider>,
    );

    fireEvent.click(await screen.findByRole('button', { name: /New version available/ }));
    expect(
      await screen.findByText('The engine is running. Stop the engine before updating.'),
    ).toBeInTheDocument();
    unmount();

    mocks.updateStatus.mockResolvedValue(makeStatus());
    mocks.applyUpdate.mockResolvedValue({
      ok: true,
      updated: true,
      message: 'Actualización aplicada. Reinicia la app para usar la nueva versión.',
    });
    render(
      <I18nProvider>
        <UpdateChip />
      </I18nProvider>,
    );
    fireEvent.click(await screen.findByRole('button', { name: /New version available/ }));
    fireEvent.click(await screen.findByRole('button', { name: 'Update' }));
    expect(
      await screen.findByText('Update applied. Restart the app to use the new version.'),
    ).toBeInTheDocument();
  });

  it('refreshes the status when the popover opens', async () => {
    mocks.updateStatus.mockResolvedValue(makeStatus());
    render(<UpdateChip />);

    const chip = await screen.findByRole('button', { name: /Nueva versión disponible/ });
    expect(mocks.updateStatus).toHaveBeenCalledTimes(1);
    fireEvent.click(chip);
    await waitFor(() => expect(mocks.updateStatus).toHaveBeenCalledWith(true));
  });

  it('updates the applied message and error when the language changes', async () => {
    window.localStorage.clear();
    mocks.updateStatus.mockResolvedValue(makeStatus());
    mocks.applyUpdate.mockResolvedValueOnce({ ok: true, updated: true, message: '' });
    const { unmount } = render(
      <I18nProvider>
        <LanguageSwitch />
        <UpdateChip />
      </I18nProvider>,
    );
    fireEvent.click(await screen.findByRole('button', { name: /Nueva versión disponible/ }));
    fireEvent.click(await screen.findByRole('button', { name: /Actualizar/ }));
    expect(
      await screen.findByText('Actualización aplicada. Reinicia la app para usar la nueva versión.'),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Update applied. Restart the app to use the new version.')).toBeInTheDocument();
    unmount();
    window.localStorage.clear();

    mocks.updateStatus.mockResolvedValue(makeStatus());
    mocks.applyUpdate.mockRejectedValueOnce(new Error(''));
    render(
      <I18nProvider>
        <LanguageSwitch />
        <UpdateChip />
      </I18nProvider>,
    );
    fireEvent.click(await screen.findByRole('button', { name: /Nueva versión disponible/ }));
    fireEvent.click(await screen.findByRole('button', { name: /Actualizar/ }));
    expect(await screen.findByText('No se pudo aplicar la actualización.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Could not apply the update.')).toBeInTheDocument();
    window.localStorage.clear();
  });
});
