import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeSnapshot, makeTrade } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import type { TagStats, Trade } from '../types';
import JournalPage from './JournalPage';

const mocks = vi.hoisted(() => ({
  trades: vi.fn(),
  journalTags: vi.fn(),
  updateJournal: vi.fn(),
  snap: null as ReturnType<typeof makeSnapshot> | null,
}));

vi.mock('../api', () => ({
  api: {
    trades: mocks.trades,
    journalTags: mocks.journalTags,
    updateJournal: mocks.updateJournal,
  },
}));

vi.mock('../store', () => ({
  useApp: () => ({ snap: mocks.snap }),
}));

const TRADE_NEW = makeTrade({
  id: 't-new',
  exit_ts: 1_700_000_900,
  pnl: 150,
  r_multiple: 2,
  notes: 'FOMO por la noticia de inflación',
  tags: ['fomo', 'news'],
});

const TRADE_MID = makeTrade({
  id: 't-mid',
  exit_ts: 1_700_000_500,
  pnl: -75,
  r_multiple: -1,
  direction: 'short',
  notes: 'Salida temprana',
  tags: ['plan', 'news'],
});

const TRADE_OLD = makeTrade({
  id: 't-old',
  exit_ts: 1_700_000_100,
  pnl: 75,
  r_multiple: 1,
  notes: '',
  tags: ['plan'],
});

const TRADES = [TRADE_OLD, TRADE_NEW, TRADE_MID];

const TAG_STATS: TagStats[] = [
  { tag: 'plan', trades: 2, wins: 1, losses: 1, win_rate: 50, net_pnl: 0, profit_factor: 1, avg_r: 0 },
  { tag: 'news', trades: 2, wins: 1, losses: 1, win_rate: 50, net_pnl: 75, profit_factor: 2, avg_r: 0.5 },
  { tag: 'fomo', trades: 1, wins: 1, losses: 0, win_rate: 100, net_pnl: 150, profit_factor: null, avg_r: 2 },
];

function renderPage() {
  return render(
    <I18nProvider>
      <JournalPage />
    </I18nProvider>,
  );
}

function listItems() {
  return within(screen.getByRole('list', { name: 'Operaciones con diario' })).getAllByRole('listitem');
}

beforeEach(() => {
  window.localStorage.clear();
  mocks.trades.mockReset();
  mocks.journalTags.mockReset();
  mocks.updateJournal.mockReset();
  mocks.snap = makeSnapshot();
  mocks.trades.mockResolvedValue({ items: TRADES, total: 3, limit: 500, offset: 0 });
  mocks.journalTags.mockResolvedValue({ tags: TAG_STATS });
});

describe('JournalPage', () => {
  it('loads closed trades newest first with notes, tags and tag stats', async () => {
    renderPage();

    expect(await screen.findByText('FOMO por la noticia de inflación')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledWith({ period: 'all', limit: 500 });
    expect(mocks.journalTags).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('heading', { level: 1, name: 'Diario' })).toBeInTheDocument();
    expect(screen.getByText('3 operaciones')).toBeInTheDocument();

    const items = listItems();
    expect(items).toHaveLength(3);
    expect(items[0]).toHaveTextContent('FOMO por la noticia de inflación');
    expect(items[1]).toHaveTextContent('Salida temprana');
    expect(items[2]).toHaveTextContent('Sin nota');

    const plan = screen.getByRole('button', { name: /^plan / });
    expect(within(plan).getByText('2 operaciones')).toBeInTheDocument();
    expect(within(plan).getByText('50.0%')).toBeInTheDocument();
    expect(within(plan).getByText('+$0.00')).toBeInTheDocument();
    expect(within(plan).getByText('1.00')).toBeInTheDocument();
    expect(within(plan).getByText('0.00 R')).toBeInTheDocument();

    const news = screen.getByRole('button', { name: /^news / });
    expect(within(news).getByText('+$75.00')).toBeInTheDocument();
    expect(within(news).getByText('2.00')).toBeInTheDocument();

    const fomo = screen.getByRole('button', { name: /^fomo / });
    expect(within(fomo).getByText('100.0%')).toBeInTheDocument();
    expect(within(fomo).getByText('∞')).toBeInTheDocument();
    expect(within(fomo).getByText('2.00 R')).toBeInTheDocument();
  });

  it('filters by tag from the stats block and from a trade chip', async () => {
    renderPage();
    await screen.findByText('FOMO por la noticia de inflación');

    fireEvent.click(screen.getByRole('button', { name: /^news / }));

    expect(listItems()).toHaveLength(2);
    expect(screen.getByText('2 de 3 operaciones')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Quitar filtro de etiqueta news' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^news / })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(screen.getByRole('button', { name: 'Ver todas' }));
    expect(listItems()).toHaveLength(3);
    expect(screen.getByText('3 de 3 operaciones')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'fomo' }));
    expect(listItems()).toHaveLength(1);
    expect(listItems()[0]).toHaveTextContent('FOMO por la noticia de inflación');

    fireEvent.click(screen.getByRole('button', { name: 'fomo' }));
    expect(listItems()).toHaveLength(3);
  });

  it('searches notes and clears the filters from the empty state', async () => {
    renderPage();
    await screen.findByText('FOMO por la noticia de inflación');

    const search = screen.getByLabelText('Buscar en notas');
    fireEvent.change(search, { target: { value: 'inflacion' } });
    expect(listItems()).toHaveLength(1);
    expect(screen.getByText('1 de 3 operaciones')).toBeInTheDocument();

    fireEvent.change(search, { target: { value: 'salida' } });
    expect(listItems()).toHaveLength(1);
    expect(listItems()[0]).toHaveTextContent('Salida temprana');

    fireEvent.change(search, { target: { value: 'zzzz' } });
    expect(screen.getByText('Sin operaciones con esos filtros')).toBeInTheDocument();
    expect(screen.getByText('0 de 3 operaciones')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Quitar filtros' }));
    expect(listItems()).toHaveLength(3);
    expect(search).toHaveValue('');

    fireEvent.change(search, { target: { value: 'salida' } });
    fireEvent.click(screen.getByRole('button', { name: 'Limpiar búsqueda' }));
    expect(search).toHaveValue('');
    expect(listItems()).toHaveLength(3);
  });

  it('edits the note and tags and saves through the journal endpoint', async () => {
    const updated: Trade = {
      ...TRADE_NEW,
      notes: 'Revisar entrada',
      tags: ['fomo', 'reentry', 'plan'],
    };
    mocks.updateJournal.mockResolvedValue(updated);
    mocks.journalTags.mockResolvedValueOnce({ tags: TAG_STATS }).mockResolvedValueOnce({
      tags: [{ tag: 'reentry', trades: 1, wins: 1, losses: 0, win_rate: 100, net_pnl: 150, profit_factor: null, avg_r: 2 }],
    });

    renderPage();
    await screen.findByText('FOMO por la noticia de inflación');

    fireEvent.click(screen.getAllByRole('button', { name: 'Editar diario' })[0]);
    const dialog = screen.getByRole('dialog', { name: 'Diario de la operación' });
    const notes = within(dialog).getByLabelText('Notas');
    expect(notes).toHaveValue('FOMO por la noticia de inflación');
    fireEvent.change(notes, { target: { value: 'Revisar entrada' } });

    const tagInput = within(dialog).getByLabelText('Etiquetas');
    fireEvent.change(tagInput, { target: { value: 'reentry' } });
    fireEvent.keyDown(tagInput, { key: 'Enter' });
    expect(within(dialog).getByText('reentry')).toBeInTheDocument();

    fireEvent.change(tagInput, { target: { value: 'plan,' } });
    expect(within(dialog).getByText('plan')).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole('button', { name: 'Quitar etiqueta news' }));
    expect(within(dialog).queryByText('news')).not.toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar diario' }));

    await waitFor(() =>
      expect(mocks.updateJournal).toHaveBeenCalledWith('t-new', {
        notes: 'Revisar entrada',
        tags: ['fomo', 'reentry', 'plan'],
      }),
    );
    expect(await within(dialog).findByText('Diario guardado.')).toBeInTheDocument();
    await waitFor(() => expect(listItems()[0]).toHaveTextContent('Revisar entrada'));
    await waitFor(() => expect(mocks.journalTags).toHaveBeenCalledTimes(2));
    expect(await screen.findByRole('button', { name: /^reentry / })).toBeInTheDocument();
  });

  it('limits tags to five short labels and removes the last one with Backspace', async () => {
    renderPage();
    await screen.findByText('FOMO por la noticia de inflación');

    fireEvent.click(screen.getAllByRole('button', { name: 'Editar diario' })[0]);
    const dialog = screen.getByRole('dialog', { name: 'Diario de la operación' });
    const tagInput = within(dialog).getByLabelText('Etiquetas');

    fireEvent.change(tagInput, { target: { value: 'a, b, c' } });
    expect(within(dialog).getByText('a')).toBeInTheDocument();
    expect(within(dialog).getByText('b')).toBeInTheDocument();
    expect(within(dialog).getByText('c')).toBeInTheDocument();

    fireEvent.change(tagInput, { target: { value: 'd' } });
    fireEvent.keyDown(tagInput, { key: 'Enter' });
    expect(within(dialog).getByText('Máximo 5 etiquetas.')).toBeInTheDocument();
    expect(within(dialog).queryByText('d')).not.toBeInTheDocument();

    fireEvent.keyDown(tagInput, { key: 'Backspace' });
    expect(within(dialog).queryByText('c')).not.toBeInTheDocument();

    fireEvent.change(tagInput, { target: { value: 'x'.repeat(25) } });
    fireEvent.keyDown(tagInput, { key: 'Enter' });
    expect(within(dialog).getByText('Cada etiqueta puede tener hasta 24 caracteres.')).toBeInTheDocument();
    expect(within(dialog).queryByText('x'.repeat(25))).not.toBeInTheDocument();
  });

  it('shows an error when saving fails', async () => {
    mocks.updateJournal.mockRejectedValue(new Error('No se pudo guardar'));
    renderPage();
    await screen.findByText('FOMO por la noticia de inflación');

    fireEvent.click(screen.getAllByRole('button', { name: 'Editar diario' })[0]);
    const dialog = screen.getByRole('dialog', { name: 'Diario de la operación' });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar diario' }));

    expect(await within(dialog).findByText('No se pudo guardar')).toBeInTheDocument();
  });

  it('shows empty states when there are no trades or tags', async () => {
    mocks.trades.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
    mocks.journalTags.mockResolvedValue({ tags: [] });
    renderPage();

    expect(await screen.findByText('Sin operaciones cerradas')).toBeInTheDocument();
    expect(
      screen.getByText('Aún no hay etiquetas. Abre una operación y añade etiquetas como fomo, news o plan.'),
    ).toBeInTheDocument();
  });

  it('shows a load error and retries', async () => {
    mocks.trades.mockRejectedValueOnce(new Error('Fallo de red'));
    renderPage();

    expect(await screen.findByText('No se pudo cargar el diario')).toBeInTheDocument();
    expect(screen.getByText('Fallo de red')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Reintentar/ }));
    expect(await screen.findByText('FOMO por la noticia de inflación')).toBeInTheDocument();
    expect(mocks.trades).toHaveBeenCalledTimes(2);
  });

  it('renders in English when the language is set to EN', async () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    renderPage();

    expect(await screen.findByRole('heading', { level: 1, name: 'Journal' })).toBeInTheDocument();
    expect(screen.getByLabelText('Search notes')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Edit journal' })).toHaveLength(3);
    expect(screen.getByText('No note')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^plan / })).toBeInTheDocument();
    expect(screen.getAllByText('Avg R')).toHaveLength(3);
  });
});
