import { describe, expect, it } from 'vitest';
import themesCss from './themes.css?raw';
import { THEMES, ThemeId, chartPalette } from './theme';

type Tokens = Record<string, string>;

function parseThemeBlocks(css: string): Record<string, Tokens> {
  const normalized = css.replace(/:root,\s*:root\[data-theme="papel"\]/g, ':root[data-theme="papel"]');
  const blocks: Record<string, Tokens> = {};
  const blockRe = /:root\[data-theme="([a-z]+)"\]\s*\{([^}]*)\}/g;
  let match: RegExpExecArray | null;
  while ((match = blockRe.exec(normalized))) {
    const [, id, body] = match;
    const tokens: Tokens = {};
    for (const line of body.split(';')) {
      const decl = line.match(/^\s*(--[a-z0-9-]+)\s*:\s*([\s\S]+?)\s*$/);
      if (decl) tokens[decl[1]] = decl[2];
    }
    blocks[id] = tokens;
  }
  return blocks;
}

function hexToRgb(hex: string): [number, number, number] {
  const raw = hex.replace('#', '');
  const full = raw.length === 3 ? raw.split('').map((char) => char + char).join('') : raw;
  return [parseInt(full.slice(0, 2), 16), parseInt(full.slice(2, 4), 16), parseInt(full.slice(4, 6), 16)];
}

function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((value) => {
    const channel = value / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const la = luminance(a);
  const lb = luminance(b);
  const hi = Math.max(la, lb);
  const lo = Math.min(la, lb);
  return (hi + 0.05) / (lo + 0.05);
}

function gradientStops(value: string): string[] {
  return [...value.matchAll(/#[0-9a-fA-F]{6}/g)].map((match) => match[0]);
}

const blocks = parseThemeBlocks(themesCss);

describe('theme tokens', () => {
  it('defines a CSS block for every theme in the picker', () => {
    expect(Object.keys(blocks).sort()).toEqual(THEMES.map((def) => def.id).sort());
  });

  it('keeps the TypeScript core colors in sync with themes.css', () => {
    for (const def of THEMES) {
      const css = blocks[def.id];
      expect(css['--ink'], `${def.id} ink`).toBe(def.core.ink);
      expect(css['--ink-2'], `${def.id} ink-2`).toBe(def.core.ink2);
      expect(css['--ink-3'], `${def.id} ink-3`).toBe(def.core.ink3);
      expect(css['--accent'], `${def.id} accent`).toBe(def.core.accent);
      expect(css['--accent-2'], `${def.id} accent-2`).toBe(def.core.accent2);
      expect(css['--positive'], `${def.id} positive`).toBe(def.core.positive);
      expect(css['--negative'], `${def.id} negative`).toBe(def.core.negative);
      expect(css['--warning'], `${def.id} warning`).toBe(def.core.warning);
      expect(css['--border'], `${def.id} border`).toBe(def.core.border);
      expect(css['--surface'], `${def.id} surface`).toBe(def.core.surface);
      expect(css['--surface-3'], `${def.id} surface-3`).toBe(def.core.surface3);
    }
  });

  it('meets WCAG AA contrast for text, accents and charts in every theme', () => {
    const failures: string[] = [];
    for (const def of THEMES) {
      const css = blocks[def.id];
      const backgrounds = [css['--bg'], css['--surface'], css['--surface-2'], css['--surface-3']];
      const stops = gradientStops(css['--bg-image'] ?? '');
      const allBg = [...backgrounds, ...stops];
      const textTokens = ['--ink', '--ink-2', '--ink-3'];
      for (const token of textTokens) {
        for (const bg of allBg) {
          const ratio = contrast(css[token], bg);
          if (ratio < 4.5) failures.push(`${def.id}: ${token} on ${bg} = ${ratio.toFixed(2)}`);
        }
      }
      for (const token of ['--accent', '--accent-2', '--positive', '--negative', '--warning', '--info']) {
        for (const bg of allBg) {
          const ratio = contrast(css[token], bg);
          if (ratio < 4.5) failures.push(`${def.id}: ${token} on ${bg} = ${ratio.toFixed(2)}`);
        }
      }
      const onAccent = contrast(css['--accent-ink'], css['--accent']);
      if (onAccent < 4.5) failures.push(`${def.id}: --accent-ink on --accent = ${onAccent.toFixed(2)}`);
      for (const bg of [css['--bg'], css['--surface']]) {
        const focus = contrast(css['--focus'], bg);
        if (focus < 3) failures.push(`${def.id}: --focus on ${bg} = ${focus.toFixed(2)}`);
      }
      const palette = chartPalette(def.id as ThemeId);
      for (const [name, color] of [
        ['up', palette.up],
        ['down', palette.down],
        ['vwap', palette.vwap],
        ['atr', palette.atr],
        ['entry', palette.entry],
        ['stop', palette.stop],
        ['target', palette.target],
        ['smt', palette.smt],
      ] as const) {
        for (const bg of [css['--surface'], css['--bg']]) {
          const ratio = contrast(color, bg);
          if (ratio < 3) failures.push(`${def.id}: chart ${name} on ${bg} = ${ratio.toFixed(2)}`);
        }
      }
      for (const bg of [css['--surface'], css['--bg']]) {
        const ratio = contrast(palette.text, bg);
        if (ratio < 4.5) failures.push(`${def.id}: chart text on ${bg} = ${ratio.toFixed(2)}`);
      }
    }
    expect(failures).toEqual([]);
  });

  it('gives gradient themes a gradient and grain, and solid themes neither', () => {
    for (const def of THEMES) {
      const css = blocks[def.id];
      if (def.kind === 'gradient') {
        expect(css['--bg-image'], def.id).toContain('gradient(');
        expect(css['--grain'], def.id).toMatch(/url\(|var\(--grain-/);
      } else if (def.kind === 'solid') {
        expect(css['--bg-image'], def.id).toBe('none');
        expect(css['--grain'], def.id).toBe('none');
      } else {
        expect(css['--bg-image'], def.id).toContain('gradient(');
        expect(css['--grain'], def.id).toMatch(/url\(|var\(--grain-/);
      }
    }
  });
});
