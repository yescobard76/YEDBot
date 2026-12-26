import { describe, expect, it } from 'vitest';
import { translate } from './i18n';
import type { PaperGoalInfo } from './types';
import {
  binomialTail,
  DEFAULT_PAPER_GOAL,
  paperGoalCount,
  paperGoalDependenceLine,
  paperGoalEdgeTLine,
  paperGoalLine,
  paperGoalNeedLine,
  paperGoalPassChanceLine,
  paperGoalPath,
  paperGoalProgress,
  paperGoalStatus,
  paperGoalSummaryText,
} from './paperGoal';

const t = (key: string, vars?: Record<string, string | number>) => translate('es', key, vars);

function goal(overrides: Partial<PaperGoalInfo> = {}): PaperGoalInfo {
  return { ...DEFAULT_PAPER_GOAL, ...overrides };
}

describe('paperGoalStatus and progress', () => {
  it('reports empty, below, on track and passed', () => {
    expect(paperGoalStatus(goal()).key).toBe('empty');
    expect(paperGoalStatus(goal({ trades: 10, status: 'below' })).key).toBe('below');
    expect(paperGoalStatus(goal({ trades: 10, status: 'on_track', on_track: true })).key).toBe('on_track');
    expect(paperGoalStatus(goal({ trades: 40, status: 'passed', reached: true })).key).toBe('passed');
  });

  it('translates every status pill to English', () => {
    for (const word of ['Recién empieza', 'Pasado', 'En camino', 'Por debajo']) {
      expect(translate('en', word)).not.toBe(word);
    }
  });

  it('computes progress and trades left', () => {
    expect(paperGoalProgress(goal({ trades: 10, target_trades: 40 }))).toEqual({
      pct: 25,
      tradesToGo: 30,
      done: false,
    });
    expect(paperGoalProgress(goal({ trades: 72, target_trades: 40 })).done).toBe(true);
  });
});

describe('paperGoal lines', () => {
  it('explains a below-target test', () => {
    const g = goal({
      trades: 72,
      wins: 26,
      losses: 46,
      profit_factor: 1.2273,
      status: 'below',
      has_wins: true,
      has_losses: true,
      target_trades: 40,
    });
    expect(paperGoalLine(g, t)).toContain('Por debajo');
    expect(paperGoalLine(g, t)).toContain('1.23');
    expect(paperGoalCount(g, t)).toBe('72 operaciones cerradas');
  });

  it('explains an on-track test with trades left', () => {
    const g = goal({
      trades: 10,
      wins: 7,
      losses: 3,
      profit_factor: 1.6,
      status: 'on_track',
      on_track: true,
      has_wins: true,
      has_losses: true,
    });
    expect(paperGoalLine(g, t)).toContain('En camino');
    expect(paperGoalLine(g, t)).toContain('30');
  });

  it('computes the wins needed and the binomial chance', () => {
    const g = goal({
      trades: 10,
      wins: 4,
      losses: 6,
      gross_profit: 800,
      gross_loss: 600,
      avg_win: 200,
      avg_loss: 100,
      win_rate: 0.4,
      has_wins: true,
      has_losses: true,
      target_trades: 40,
      target_pf: 1.335,
      status: 'below',
    });
    const path = paperGoalPath(g);
    expect(path).not.toBeNull();
    expect(path!.remaining).toBe(30);
    expect(path!.winsNeeded).toBeGreaterThan(0);
    expect(path!.winsNeeded).toBeLessThanOrEqual(30);
    expect(paperGoalNeedLine(g, t)).toContain('30');
    expect(paperGoalPassChanceLine(g, t)).toContain('probabilidad');
    expect(binomialTail(2, 1, 0.5)).toBeCloseTo(0.75, 6);
  });

  it('flags profit dependence and the t-statistic', () => {
    const g = goal({
      trades: 72,
      profit_factor: 1.2273,
      pf_without_best: 1.1446,
      pf_without_top3: 0.989,
      avg_r: 0.1831,
      t_stat: 0.9607,
      t_trades_needed: 313,
    });
    expect(paperGoalDependenceLine(g, t)).toContain('1.14');
    expect(paperGoalDependenceLine(g, t)).toContain('0.99');
    expect(paperGoalDependenceLine(g, t)).toContain('Unas pocas operaciones grandes');
    expect(paperGoalEdgeTLine(g, t)).toContain('0.96');
    expect(paperGoalEdgeTLine(g, t)).toContain('313');
  });

  it('says the edge is likely real above t = 2', () => {
    const g = goal({ trades: 50, avg_r: 0.5, t_stat: 2.4 });
    expect(paperGoalEdgeTLine(g, t)).toContain('probablemente real');
  });

  it('builds a copyable summary', () => {
    const g = goal({
      trades: 72,
      wins: 26,
      losses: 46,
      profit_factor: 1.2273,
      win_rate: 0.3611,
      net: 2269.38,
      avg_r: 0.1831,
      status: 'below',
      has_wins: true,
      has_losses: true,
    });
    const text = paperGoalSummaryText(g, t);
    expect(text).toContain('Prueba en papel de yedbot');
    expect(text).toContain('1.23');
    expect(text).toContain('Solo dinero en papel');
  });
});
