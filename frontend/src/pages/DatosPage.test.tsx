import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import type { DatasetStatus } from '../types';
import emptyFixture from '../../../tests/fixtures/dataset_status/status_empty.json';
import readyFixture from '../../../tests/fixtures/dataset_status/status_ready.json';
import reviewFixture from '../../../tests/fixtures/dataset_status/status_review.json';
import DatosPage from './DatosPage';

const mocks = vi.hoisted(() => ({
  datasetStatus: vi.fn(),
}));

vi.mock('../api', () => ({
  api: { datasetStatus: mocks.datasetStatus },
}));

const EMPTY = emptyFixture as unknown as DatasetStatus;
const READY = readyFixture as unknown as DatasetStatus;
const REVIEW = reviewFixture as unknown as DatasetStatus;

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

function renderPage() {
  return render(
    <I18nProvider>
      <DatosPage />
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
  mocks.datasetStatus.mockReset();
});

describe('DatosPage', () => {
  it('shows the honest empty state when no files exist', async () => {
    mocks.datasetStatus.mockResolvedValue(EMPTY);
    renderPage();

    expect(screen.getByRole('heading', { level: 1, name: 'Datos' })).toBeInTheDocument();
    expect(
      screen.getByText('Estado del dataset nuevo de Databento. Solo lectura.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Solo lectura')).toBeInTheDocument();

    expect(
      await screen.findByRole('heading', { level: 2, name: 'Sin datos nuevos todavía' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Actualizar' })).toBeEnabled();
    expect(
      screen.getByText('Aún no hay datos nuevos. Llegan desde enero 2027.'),
    ).toBeInTheDocument();
    expect(screen.getAllByText('2027-01-04').length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText('2026-07-01 → 2026-10-30')).toHaveLength(2);
    expect(screen.getByRole('heading', { level: 2, name: 'Holdout H1' })).toBeInTheDocument();
    expect(screen.getByText('Sellado')).toBeInTheDocument();
    expect(screen.getByText('Sellado, no se abre')).toBeInTheDocument();

    expect(screen.getByRole('heading', { level: 2, name: 'Qué espera esta página' })).toBeInTheDocument();
    expect(screen.getByText('databento · GLBX.MDP3')).toBeInTheDocument();
    expect(screen.getByText('ohlcv-1m + definition')).toBeInTheDocument();
    expect(screen.getByText('MNQ · NQ · ES')).toBeInTheDocument();

    expect(screen.getByRole('heading', { level: 2, name: 'Archivos' })).toBeInTheDocument();
    expect(screen.getAllByText('No existe')).toHaveLength(4);
    expect(screen.getByText('reports/backtest/databento_provenance.json')).toBeInTheDocument();
    expect(screen.getByText('reports/backtest/databento_qa.json')).toBeInTheDocument();
    expect(screen.getByText('reports/backtest/databento_validator.json')).toBeInTheDocument();
    expect(screen.getByText('data/real/bars_mnq_nq_es_1m_summary.json')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { level: 2, name: 'Resumen del dataset' })).not.toBeInTheDocument();
    expect(mocks.datasetStatus).toHaveBeenCalledTimes(1);
  });

  it('shows summary, QA, validator, provenance and holdout when data is ready', async () => {
    mocks.datasetStatus.mockResolvedValue(READY);
    renderPage();

    expect(await screen.findByRole('heading', { level: 2, name: 'Datos listos' })).toBeInTheDocument();
    expect(
      screen.getByText(
        'Los cuatro archivos del pipeline están completos, la QA pasó y el validador está en verde.',
      ),
    ).toBeInTheDocument();

    const summary = screen.getByRole('heading', { level: 2, name: 'Resumen del dataset' }).closest('section');
    expect(summary).not.toBeNull();
    const summaryView = within(summary as HTMLElement);
    expect(summaryView.getByText('Databento')).toBeInTheDocument();
    expect(summaryView.getByText('GLBX.MDP3 · ohlcv-1m')).toBeInTheDocument();
    expect(summaryView.getByText('2025-07-01 → 2025-07-03')).toBeInTheDocument();
    expect(summaryView.getByText('3,240')).toBeInTheDocument();
    expect(summaryView.getByText('2 desarrollo · 1 holdout')).toBeInTheDocument();
    expect(summaryView.getByText('ES 1,080 · MNQ 1,080 · NQ 1,080')).toBeInTheDocument();
    expect(summaryView.getByText('3 / 3')).toBeInTheDocument();
    expect(summaryView.getByText('1 · 0.000308642')).toBeInTheDocument();

    const qa = screen.getByRole('heading', { level: 2, name: 'QA contra segunda fuente' }).closest('section');
    expect(qa).not.toBeNull();
    const qaView = within(qa as HTMLElement);
    expect(qaView.getByText('9 de 9 puertas pasan')).toBeInTheDocument();
    expect(qaView.getByText('3,240')).toBeInTheDocument();
    expect(qaView.getByText('kibot')).toBeInTheDocument();
    expect(qaView.getByText('Todas las puertas QA1-QA9 pasan.')).toBeInTheDocument();
    for (let index = 1; index <= 9; index += 1) {
      expect(qaView.getByLabelText(`QA${index}: Pasa`)).toBeInTheDocument();
    }

    const validator = screen.getByRole('heading', { level: 2, name: 'Validador del CSV' }).closest('section');
    expect(validator).not.toBeNull();
    const validatorView = within(validator as HTMLElement);
    expect(validatorView.getAllByText('CSV válido')).toHaveLength(2);
    expect(validatorView.getByText('Series alineadas')).toBeInTheDocument();
    expect(validatorView.getByText('1,080')).toBeInTheDocument();
    expect(validatorView.getByText('3 / 3')).toBeInTheDocument();
    expect(validatorView.getByText('2')).toBeInTheDocument();

    const provenance = screen.getByRole('heading', { level: 2, name: 'Procedencia' }).closest('section');
    expect(provenance).not.toBeNull();
    const provView = within(provenance as HTMLElement);
    expect(provView.getByRole('region', { name: 'Peticiones a Databento' })).toBeInTheDocument();
    expect(provView.getByText('Definiciones')).toBeInTheDocument();
    expect(provView.getByText('Barras')).toBeInTheDocument();
    expect(provView.getByText('MNQ.FUT, NQ.FUT, ES.FUT')).toBeInTheDocument();
    expect(provView.getByText('MNQU5, NQU5, ESU5')).toBeInTheDocument();
    expect(provView.getByRole('region', { name: 'Hashes' })).toBeInTheDocument();
    expect(provView.getAllByText(/^[0-9a-f]{64}$/)).toHaveLength(7);
    expect(provView.getByText('Contenido del manifiesto')).toBeInTheDocument();
    expect(provView.getByText('CSV de barras')).toBeInTheDocument();
    expect(provView.getByLabelText('P1: Pasa')).toBeInTheDocument();
    expect(provView.getByLabelText('P9: Pendiente')).toBeInTheDocument();
    expect(provView.getByLabelText('P10: Pasa')).toBeInTheDocument();
    expect(provView.getByLabelText('P11: Pendiente')).toBeInTheDocument();
    expect(provView.getByText('Avisos del manifiesto: STYPE_OUT_INSTRUMENT_ID')).toBeInTheDocument();
    expect(provView.getByText('1.0.0 · spec 1.0')).toBeInTheDocument();

    expect(screen.getAllByText('Listo')).toHaveLength(4);
    expect(screen.getByText('17.7 KB')).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Holdout H1' })).toBeInTheDocument();
    expect(screen.getAllByText('2026-07-01 → 2026-10-30')).toHaveLength(2);
    expect(screen.getAllByText('2027-01-04').length).toBeGreaterThanOrEqual(2);
  });

  it('shows the review state when QA is pending', async () => {
    mocks.datasetStatus.mockResolvedValue(REVIEW);
    renderPage();

    expect(await screen.findByRole('heading', { level: 2, name: 'Revisar QA' })).toBeInTheDocument();
    expect(
      screen.getByText(
        'Hay archivos nuevos, pero la QA o el validador piden revisión antes de usar los datos.',
      ),
    ).toBeInTheDocument();

    const qa = screen.getByRole('heading', { level: 2, name: 'QA contra segunda fuente' }).closest('section');
    expect(qa).not.toBeNull();
    const qaView = within(qa as HTMLElement);
    expect(qaView.getByText('0 de 9 puertas pasan · 9 pendientes')).toBeInTheDocument();
    expect(qaView.getByLabelText('QA1: Pendiente')).toBeInTheDocument();
    expect(qaView.getByText('Sin segunda fuente')).toBeInTheDocument();
    expect(
      qaView.getByText(
        'No hay segunda fuente independiente disponible; el dataset no se acepta para el backtest confirmatorio hasta que qa.status=PASS.',
      ),
    ).toBeInTheDocument();

    const validator = screen.getByRole('heading', { level: 2, name: 'Validador del CSV' }).closest('section');
    expect(validator).not.toBeNull();
    expect(within(validator as HTMLElement).getAllByText('CSV válido')).toHaveLength(2);
    expect(screen.getByRole('heading', { level: 2, name: 'Resumen del dataset' })).toBeInTheDocument();
  });

  it('shows file parse errors without crashing', async () => {
    const broken = clone(READY);
    broken.status = 'review';
    broken.status_text = 'Revisar QA';
    broken.files[1].error = 'invalid JSON: Expecting value (line 1, column 1)';
    broken.files[1].bytes = 9;
    mocks.datasetStatus.mockResolvedValue(broken);
    renderPage();

    expect(await screen.findByRole('heading', { level: 2, name: 'Revisar QA' })).toBeInTheDocument();
    expect(screen.getByText('Con error')).toBeInTheDocument();
    expect(
      screen.getByText('invalid JSON: Expecting value (line 1, column 1)'),
    ).toBeInTheDocument();
    expect(screen.getAllByText('Listo')).toHaveLength(3);
  });

  it('shows an error state and retries', async () => {
    mocks.datasetStatus
      .mockRejectedValueOnce(new Error('Fallo de red'))
      .mockResolvedValueOnce(EMPTY);
    renderPage();

    expect(await screen.findByText('No se pudo cargar el estado de los datos')).toBeInTheDocument();
    expect(screen.getByText('Fallo de red')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    expect(
      await screen.findByRole('heading', { level: 2, name: 'Sin datos nuevos todavía' }),
    ).toBeInTheDocument();
    expect(mocks.datasetStatus).toHaveBeenCalledTimes(2);
  });

  it('refreshes the status when Actualizar is pressed', async () => {
    mocks.datasetStatus.mockResolvedValueOnce(EMPTY).mockResolvedValueOnce(READY);
    renderPage();

    await screen.findByRole('heading', { level: 2, name: 'Sin datos nuevos todavía' });
    fireEvent.click(screen.getByRole('button', { name: 'Actualizar' }));

    expect(await screen.findByRole('heading', { level: 2, name: 'Datos listos' })).toBeInTheDocument();
    expect(mocks.datasetStatus).toHaveBeenCalledTimes(2);
  });

  it('renders in English when the language is English', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    mocks.datasetStatus.mockResolvedValue(READY);
    renderPage();

    expect(await screen.findByRole('heading', { level: 1, name: 'Data' })).toBeInTheDocument();
    expect(
      screen.getByText('Status of the new Databento dataset. Read only.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Read only')).toBeInTheDocument();
    expect(await screen.findByRole('heading', { level: 2, name: 'Data ready' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Update' })).toBeEnabled();
    expect(screen.getByRole('heading', { level: 2, name: 'Dataset summary' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'QA against a second source' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'CSV validator' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Provenance' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Files' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Holdout H1' })).toBeInTheDocument();
    expect(screen.getByText('Sealed')).toBeInTheDocument();
    expect(screen.getAllByText('Next eligible session')).toHaveLength(2);
    expect(screen.getByText('9 of 9 gates pass')).toBeInTheDocument();
    expect(screen.getByText('All QA1-QA9 gates pass.')).toBeInTheDocument();
    expect(screen.getByText('Manifest warnings: STYPE_OUT_INSTRUMENT_ID')).toBeInTheDocument();
  });
});
