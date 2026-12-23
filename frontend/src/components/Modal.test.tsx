import React, { useState } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { Modal } from './ui';

function Harness({ onClose }: { onClose: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Abrir</button>
      <Modal
        open={open}
        title="Detalle"
        onClose={() => {
          setOpen(false);
          onClose();
        }}
        footer={<button type="button">Confirmar</button>}
      >
        <button type="button">Dentro</button>
      </Modal>
    </>
  );
}

describe('Modal', () => {
  it('is a labelled dialog that closes with Escape and restores focus', () => {
    const onClose = vi.fn();
    render(<Harness onClose={onClose} />);
    const opener = screen.getByRole('button', { name: 'Abrir' });
    opener.focus();
    fireEvent.click(opener);

    const dialog = screen.getByRole('dialog', { name: 'Detalle' });
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog).toHaveFocus();

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });

  it('keeps Tab focus inside the dialog', () => {
    render(<Harness onClose={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: 'Abrir' }));

    const close = screen.getByRole('button', { name: 'Cerrar' });
    const confirm = screen.getByRole('button', { name: 'Confirmar' });
    confirm.focus();
    fireEvent.keyDown(document, { key: 'Tab' });
    expect(close).toHaveFocus();

    fireEvent.keyDown(document, { key: 'Tab', shiftKey: true });
    expect(confirm).toHaveFocus();
  });
});
