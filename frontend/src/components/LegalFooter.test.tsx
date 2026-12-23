import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import LegalFooter, { LEGAL_DOC_URL } from './LegalFooter';

describe('LegalFooter', () => {
  it('shows the Spanish legal disclaimer and links the legal doc', () => {
    render(<LegalFooter />);

    expect(screen.getByText(/no un asesor financiero/)).toBeInTheDocument();
    expect(screen.getByText(/puede hacerte perder mucho dinero/)).toBeInTheDocument();
    expect(screen.getByText(/Los resultados pasados no garantizan resultados futuros/)).toBeInTheDocument();

    const link = screen.getByRole('link', { name: /Aviso legal completo/ });
    expect(link).toHaveAttribute('href', LEGAL_DOC_URL);
    expect(link.getAttribute('href')).toContain('docs/LEGAL.md');
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener');
  });
});
