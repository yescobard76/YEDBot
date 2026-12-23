import { describe, expect, it } from 'vitest';
import { applyConfigFilter, matchesConfigQuery, normalizeSearch } from './configFilter';

describe('normalizeSearch', () => {
  it('lowercases, trims and removes accents', () => {
    expect(normalizeSearch('  Gestión de RIESGO  ')).toBe('gestion de riesgo');
    expect(normalizeSearch('Versión')).toBe('version');
    expect(normalizeSearch('  español   inglés ')).toBe('espanol ingles');
  });
});

describe('matchesConfigQuery', () => {
  it('matches everything when the query is empty', () => {
    expect(matchesConfigQuery('', 'Capital inicial')).toBe(true);
    expect(matchesConfigQuery('   ', 'Capital inicial')).toBe(true);
  });

  it('is case- and accent-insensitive', () => {
    expect(matchesConfigQuery('GESTION', 'Gestión de riesgo')).toBe(true);
    expect(matchesConfigQuery('version', 'Versión del sistema')).toBe(true);
    expect(matchesConfigQuery('operacion', 'Riesgo por operación (%)')).toBe(true);
  });

  it('requires every token to appear in the haystack', () => {
    expect(matchesConfigQuery('riesgo capital', 'Gestión de riesgo', 'Capital inicial (USD)')).toBe(true);
    expect(matchesConfigQuery('riesgo capital', 'Gestión de riesgo', 'Riesgo por operación (%)')).toBe(false);
  });
});

describe('applyConfigFilter', () => {
  function makeRoot() {
    const root = document.createElement('div');
    root.innerHTML = `
      <div data-config-section data-config-title="Gestión de riesgo" data-config-keywords="riesgo risk">
        <div data-config-field data-config-text="Capital inicial (USD)"></div>
        <div data-config-field data-config-text="Riesgo por operación (%)"></div>
      </div>
      <div data-config-section data-config-title="Notificaciones" data-config-keywords="telegram">
        <div data-config-field data-config-text="Proveedor Telegram"></div>
      </div>
      <div data-config-section data-config-title="Copia de seguridad" data-config-keywords="backup"></div>
    `;
    return root;
  }

  it('shows everything and counts fields when the query is empty', () => {
    const root = makeRoot();
    const count = applyConfigFilter(root, '');
    expect(count).toBe(4);
    expect(root.querySelectorAll('[hidden]')).toHaveLength(0);
  });

  it('shows the whole section when its title matches', () => {
    const root = makeRoot();
    const count = applyConfigFilter(root, 'riesgo');
    expect(count).toBe(2);
    const sections = root.querySelectorAll<HTMLElement>('[data-config-section]');
    expect(sections[0].hidden).toBe(false);
    expect(sections[1].hidden).toBe(true);
    expect(sections[2].hidden).toBe(true);
    const fields = sections[0].querySelectorAll<HTMLElement>('[data-config-field]');
    expect(fields[0].hidden).toBe(false);
    expect(fields[1].hidden).toBe(false);
  });

  it('hides non-matching fields inside a section and counts matches', () => {
    const root = makeRoot();
    const count = applyConfigFilter(root, 'capital');
    expect(count).toBe(1);
    const sections = root.querySelectorAll<HTMLElement>('[data-config-section]');
    expect(sections[0].hidden).toBe(false);
    const fields = sections[0].querySelectorAll<HTMLElement>('[data-config-field]');
    expect(fields[0].hidden).toBe(false);
    expect(fields[1].hidden).toBe(true);
  });

  it('matches custom sections by title and keywords', () => {
    const root = makeRoot();
    expect(applyConfigFilter(root, 'notificaciones')).toBe(1);
    expect(applyConfigFilter(root, 'telegram')).toBe(1);
    expect(applyConfigFilter(root, 'backup')).toBe(1);
    const sections = root.querySelectorAll<HTMLElement>('[data-config-section]');
    expect(sections[2].hidden).toBe(false);
  });

  it('returns zero and hides every section when nothing matches', () => {
    const root = makeRoot();
    const count = applyConfigFilter(root, 'zzzz');
    expect(count).toBe(0);
    expect(
      Array.from(root.querySelectorAll<HTMLElement>('[data-config-section]')).every((section) => section.hidden),
    ).toBe(true);
  });

  it('restores everything when the query is cleared', () => {
    const root = makeRoot();
    applyConfigFilter(root, 'zzzz');
    const count = applyConfigFilter(root, '');
    expect(count).toBe(4);
    expect(root.querySelectorAll('[hidden]')).toHaveLength(0);
  });
});
