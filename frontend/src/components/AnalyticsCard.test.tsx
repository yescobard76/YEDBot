import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '../i18n';
import { makeAnalytics } from '../test/fixtures';
import AnalyticsCard from './AnalyticsCard';

const mocks = vi.hoisted(() => ({
  analytics: vi.fn(),
}));

vi.mock('../api', () => ({ api: { analytics: mocks.analytics } }));

function renderCard() {
  return render(
    <I18nProvider>
      <AnalyticsCard period="all" />
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
  mocks.analytics.mockReset();
  mocks.analytics.mockResolvedValue(makeAnalytics());
});

describe('AnalyticsCard', () => {
  it('shows the paper goal, cost stress, benchmark, exit quality and risk sizing', async () => {
    renderCard();

    expect(await screen.findByText('Prueba en papel')).toBeInTheDocument();
    expect(screen.getByText('Por debajo')).toBeInTheDocument();
    expect(screen.getByText('72 operaciones cerradas')).toBeInTheDocument();
    expect(screen.getAllByText('1.23').length).toBeGreaterThan(0);
    expect(screen.getByText(/estadístico t es 0\.96/)).toBeInTheDocument();
    expect(screen.getByText(/Sin la mejor operación/)).toBeInTheDocument();

    expect(screen.getByText('Costos y comparación con el mercado')).toBeInTheDocument();
    expect(screen.getByText('Bot 9.08% vs mercado 35.58%')).toBeInTheDocument();
    expect(screen.getByText('7.35×')).toBeInTheDocument();

    expect(screen.getByText('Calidad de las salidas')).toBeInTheDocument();
    expect(screen.getByText('86.1%')).toBeInTheDocument();
    expect(screen.getByText('6.73 R')).toBeInTheDocument();

    expect(screen.getByText('Riesgo de ruina y Kelly')).toBeInTheDocument();
    expect(screen.getByText('8.46%')).toBeInTheDocument();
    expect(screen.getByText('4.23%')).toBeInTheDocument();
    expect(screen.getByText('2.12%')).toBeInTheDocument();
    expect(screen.getByText('2.8%')).toBeInTheDocument();
  });

  it('passes the period to the API', async () => {
    render(
      <I18nProvider>
        <AnalyticsCard period="30d" />
      </I18nProvider>,
    );
    await waitFor(() => expect(mocks.analytics).toHaveBeenCalledWith('30d'));
  });

  it('shows an error when the request fails', async () => {
    mocks.analytics.mockRejectedValueOnce(new Error('No se pudo cargar'));
    renderCard();
    expect(await screen.findByText('No se pudo cargar')).toBeInTheDocument();
  });

  it('copies the paper test summary', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    renderCard();
    await screen.findByText('Prueba en papel');
    fireEvent.click(screen.getByRole('button', { name: 'Copiar resumen' }));
    await waitFor(() => expect(writeText).toHaveBeenCalled());
    expect(writeText.mock.calls[0][0]).toContain('Prueba en papel de yedbot');
  });
});
