import type { Trade } from './types';

export const MAX_JOURNAL_TAGS = 5;
export const MAX_TAG_LENGTH = 24;

export type TagInputError = 'limit' | 'length' | null;

export function normalizeTag(raw: string): string {
  return raw.trim().replace(/^#+/, '').replace(/\s+/g, ' ').trim();
}

export function parseTagList(input: string): string[] {
  return input
    .split(',')
    .map(normalizeTag)
    .filter(Boolean);
}

export function addTags(current: string[], raw: string): { tags: string[]; error: TagInputError } {
  const tags = [...current];
  let error: TagInputError = null;
  for (const piece of parseTagList(raw)) {
    if (piece.length > MAX_TAG_LENGTH) {
      error = error ?? 'length';
      continue;
    }
    if (tags.some((tag) => tag.toLowerCase() === piece.toLowerCase())) continue;
    if (tags.length >= MAX_JOURNAL_TAGS) {
      error = 'limit';
      break;
    }
    tags.push(piece);
  }
  return { tags, error };
}

export function removeTag(tags: string[], target: string): string[] {
  const key = target.toLowerCase();
  return tags.filter((tag) => tag.toLowerCase() !== key);
}

export function normalizeSearch(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

export interface JournalFilters {
  tag?: string | null;
  query?: string;
}

export function filterJournalTrades(trades: Trade[], filters: JournalFilters = {}): Trade[] {
  const tagKey = filters.tag ? normalizeSearch(filters.tag) : '';
  const tokens = normalizeSearch(filters.query ?? '').split(/\s+/).filter(Boolean);
  return [...trades]
    .sort((a, b) => b.exit_ts - a.exit_ts)
    .filter((trade) => {
      if (tagKey && !(trade.tags ?? []).some((tag) => normalizeSearch(tag) === tagKey)) return false;
      if (tokens.length) {
        const notes = normalizeSearch(trade.notes ?? '');
        if (!tokens.every((token) => notes.includes(token))) return false;
      }
      return true;
    });
}
