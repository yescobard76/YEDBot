import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import { ModeSwitch, UIModeProvider, useUIMode } from './mode';

function ModeProbe() {
  const { mode } = useUIMode();
  return <span data-testid="mode">{mode}</span>;
}

describe('UIModeProvider and ModeSwitch', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('defaults to basic mode', () => {
    render(
      <UIModeProvider>
        <ModeProbe />
        <ModeSwitch />
      </UIModeProvider>,
    );

    expect(screen.getByTestId('mode')).toHaveTextContent('basico');
    expect(screen.getByRole('button', { name: 'Básico' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Avanzado' })).toHaveAttribute('aria-pressed', 'false');
  });

  it('switches to advanced mode and saves it', () => {
    render(
      <UIModeProvider>
        <ModeProbe />
        <ModeSwitch />
      </UIModeProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Avanzado' }));

    expect(screen.getByTestId('mode')).toHaveTextContent('avanzado');
    expect(screen.getByRole('button', { name: 'Avanzado' })).toHaveAttribute('aria-pressed', 'true');
    expect(window.localStorage.getItem('yed.ui.mode')).toBe('avanzado');
  });

  it('reads the saved mode and ignores unknown values', () => {
    window.localStorage.setItem('yed.ui.mode', 'avanzado');
    const { unmount } = render(
      <UIModeProvider>
        <ModeProbe />
      </UIModeProvider>,
    );
    expect(screen.getByTestId('mode')).toHaveTextContent('avanzado');
    unmount();

    window.localStorage.setItem('yed.ui.mode', 'otro');
    render(
      <UIModeProvider>
        <ModeProbe />
      </UIModeProvider>,
    );
    expect(screen.getByTestId('mode')).toHaveTextContent('basico');
  });
});
