export function normalizeSearch(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

export function matchesConfigQuery(query: string, ...fields: Array<string | undefined | null>): boolean {
  const normalized = normalizeSearch(query);
  if (!normalized) return true;
  const haystack = normalizeSearch(fields.filter(Boolean).join(' '));
  return normalized.split(' ').every((token) => haystack.includes(token));
}

export function applyConfigFilter(root: HTMLElement, query: string): number {
  const normalized = normalizeSearch(query);
  const sections = Array.from(root.querySelectorAll<HTMLElement>('[data-config-section]'));
  let count = 0;
  for (const section of sections) {
    const title = section.dataset.configTitle ?? '';
    const keywords = section.dataset.configKeywords ?? '';
    const titleMatches = normalized === '' || matchesConfigQuery(normalized, title, keywords);
    const fields = Array.from(section.querySelectorAll<HTMLElement>('[data-config-field]'));
    let visibleFields = 0;
    for (const field of fields) {
      const fieldMatches =
        normalized === '' ||
        titleMatches ||
        matchesConfigQuery(normalized, title, keywords, field.dataset.configText ?? '');
      field.hidden = !fieldMatches;
      if (fieldMatches) visibleFields += 1;
    }
    const sectionVisible = normalized === '' || titleMatches || visibleFields > 0;
    section.hidden = !sectionVisible;
    if (sectionVisible) {
      count += fields.length > 0 ? visibleFields : 1;
    }
  }
  return count;
}
