import { describe, expect, it } from 'vitest';
import { makeTrade } from './test/fixtures';
import {
  MAX_JOURNAL_TAGS,
  MAX_TAG_LENGTH,
  addTags,
  filterJournalTrades,
  normalizeSearch,
  normalizeTag,
  parseTagList,
  removeTag,
} from './journalLogic';

describe('journal tag helpers', () => {
  it('normalizes tags and splits comma lists', () => {
    expect(normalizeTag('  #FOMO   entry ')).toBe('FOMO entry');
    expect(parseTagList('fomo, news, , plan')).toEqual(['fomo', 'news', 'plan']);
    expect(parseTagList('   ')).toEqual([]);
  });

  it('adds tags, removes duplicates and enforces the limit', () => {
    const first = addTags([], 'fomo, news');
    expect(first).toEqual({ tags: ['fomo', 'news'], error: null });

    const duplicate = addTags(first.tags, 'FOMO, plan');
    expect(duplicate).toEqual({ tags: ['fomo', 'news', 'plan'], error: null });

    const full = addTags(['a', 'b', 'c', 'd', 'e'], 'f');
    expect(full.tags).toEqual(['a', 'b', 'c', 'd', 'e']);
    expect(full.tags).toHaveLength(MAX_JOURNAL_TAGS);
    expect(full.error).toBe('limit');

    const tooLong = addTags(['plan'], 'x'.repeat(MAX_TAG_LENGTH + 1));
    expect(tooLong.tags).toEqual(['plan']);
    expect(tooLong.error).toBe('length');
  });

  it('removes tags without caring about case', () => {
    expect(removeTag(['FOMO', 'plan', 'news'], 'fomo')).toEqual(['plan', 'news']);
    expect(removeTag(['plan'], 'missing')).toEqual(['plan']);
  });
});

describe('filterJournalTrades', () => {
  const older = makeTrade({
    id: 'older',
    exit_ts: 1_700_000_100,
    notes: 'Entrada limpia en la apertura',
    tags: ['plan', 'news'],
  });
  const newer = makeTrade({
    id: 'newer',
    exit_ts: 1_700_000_900,
    notes: 'FOMO por la noticia de inflación',
    tags: ['fomo', 'news'],
  });
  const middle = makeTrade({
    id: 'middle',
    exit_ts: 1_700_000_500,
    notes: '',
    tags: ['reentry'],
  });
  const trades = [older, newer, middle];

  it('sorts newest first', () => {
    expect(filterJournalTrades(trades).map((trade) => trade.id)).toEqual(['newer', 'middle', 'older']);
  });

  it('filters by tag case-insensitively', () => {
    expect(filterJournalTrades(trades, { tag: 'NEWS' }).map((trade) => trade.id)).toEqual(['newer', 'older']);
    expect(filterJournalTrades(trades, { tag: 'fomo' }).map((trade) => trade.id)).toEqual(['newer']);
    expect(filterJournalTrades(trades, { tag: 'missing' })).toEqual([]);
  });

  it('searches notes with accents and multiple tokens', () => {
    expect(normalizeSearch('  INFLACIÓN  ')).toBe('inflacion');
    expect(filterJournalTrades(trades, { query: 'inflacion' }).map((trade) => trade.id)).toEqual(['newer']);
    expect(filterJournalTrades(trades, { query: 'entrada apertura' }).map((trade) => trade.id)).toEqual(['older']);
    expect(filterJournalTrades(trades, { query: 'fomo apertura' })).toEqual([]);
  });

  it('combines tag and note filters', () => {
    expect(filterJournalTrades(trades, { tag: 'news', query: 'noticia' }).map((trade) => trade.id)).toEqual([
      'newer',
    ]);
    expect(filterJournalTrades(trades, { tag: 'plan', query: 'noticia' })).toEqual([]);
  });
});
