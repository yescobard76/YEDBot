import { describe, expect, it } from 'vitest';
import { translate, type TFunction } from './i18n';
import { makeTrade } from './test/fixtures';
import type { OHLC } from './types';
import {
  REPLAY_LOOKAHEAD_SEC,
  REPLAY_LOOKBACK_SEC,
  clampReplayIndex,
  formatRMultiple,
  formatTradePnl,
  replayCounter,
  replayMarkers,
  replayPosition,
  replayTrades,
  replayWindow,
  stepReplayIndex,
} from './replayLogic';

const tEs: TFunction = (key, vars) => translate('es', key, vars);
const tEn: TFunction = (key, vars) => translate('en', key, vars);

function makeBars(count: number, start: number): OHLC[] {
  return Array.from({ length: count }, (_, index) => ({
    t: start + index * 60,
    o: 100 + index,
    h: 102 + index,
    l: 99 + index,
    c: 101 + index,
    v: 10 + index,
  }));
}

describe('replayTrades', () => {
  it('keeps paper trades and sorts them oldest first without mutating the input', () => {
    const late = makeTrade({ id: 'late', entry_ts: 300, exit_ts: 360 });
    const early = makeTrade({ id: 'early', entry_ts: 100, exit_ts: 160 });
    const live = makeTrade({ id: 'live', mode: 'live', entry_ts: 200, exit_ts: 260 });
    const sameEntryLaterExit = makeTrade({ id: 'later-exit', entry_ts: 100, exit_ts: 200 });
    const input = [late, live, sameEntryLaterExit, early];

    const result = replayTrades(input);

    expect(result.map((trade) => trade.id)).toEqual(['early', 'later-exit', 'late']);
    expect(input.map((trade) => trade.id)).toEqual(['late', 'live', 'later-exit', 'early']);
  });
});

describe('replay index helpers', () => {
  it('clamps indexes to the available trades', () => {
    expect(clampReplayIndex(0, 3)).toBe(0);
    expect(clampReplayIndex(2, 3)).toBe(2);
    expect(clampReplayIndex(9, 3)).toBe(2);
    expect(clampReplayIndex(-4, 3)).toBe(0);
    expect(clampReplayIndex(1, 0)).toBe(0);
    expect(clampReplayIndex(Number.NaN, 3)).toBe(0);
  });

  it('steps forward and backward and stops at the ends', () => {
    expect(stepReplayIndex(0, 1, 3)).toBe(1);
    expect(stepReplayIndex(1, -1, 3)).toBe(0);
    expect(stepReplayIndex(0, -1, 3)).toBe(0);
    expect(stepReplayIndex(2, 1, 3)).toBe(2);
    expect(stepReplayIndex(0, 1, 0)).toBe(0);
  });

  it('formats the trade counter in Spanish and English', () => {
    expect(replayCounter(0, 72, tEs)).toBe('Operación 1 de 72');
    expect(replayCounter(11, 72, tEs)).toBe('Operación 12 de 72');
    expect(replayCounter(11, 72, tEn)).toBe('Trade 12 of 72');
    expect(replayCounter(99, 72, tEn)).toBe('Trade 72 of 72');
    expect(replayCounter(0, 0, tEs)).toBe('Operación 0 de 0');
  });
});

describe('replay formatting', () => {
  it('formats R multiples with sign and missing values', () => {
    expect(formatRMultiple(2.98)).toBe('+2.98 R');
    expect(formatRMultiple(-1.02)).toBe('-1.02 R');
    expect(formatRMultiple(0)).toBe('0.00 R');
    expect(formatRMultiple(null)).toBe('—');
    expect(formatRMultiple(Number.NaN)).toBe('—');
  });

  it('formats P&L with sign and missing values', () => {
    expect(formatTradePnl(2998.08)).toBe('+$2,998.08');
    expect(formatTradePnl(-342.4)).toBe('-$342.40');
    expect(formatTradePnl(0)).toBe('+$0.00');
    expect(formatTradePnl(undefined)).toBe('—');
  });
});

describe('replayWindow', () => {
  it('keeps one hour before entry and thirty minutes after exit', () => {
    const entry = 10_000;
    const exit = entry + 600;
    const bars = makeBars(240, entry - 7200);
    const trade = makeTrade({ entry_ts: entry, exit_ts: exit });

    const window = replayWindow(bars, trade);

    expect(window[0].t).toBe(entry - REPLAY_LOOKBACK_SEC);
    expect(window[window.length - 1].t).toBe(exit + REPLAY_LOOKAHEAD_SEC);
    expect(window).toHaveLength((REPLAY_LOOKBACK_SEC + 600 + REPLAY_LOOKAHEAD_SEC) / 60 + 1);
  });

  it('clamps to the available bars and falls back to all bars without overlap', () => {
    const entry = 10_000;
    const exit = entry + 600;
    const trade = makeTrade({ entry_ts: entry, exit_ts: exit });
    const bars = makeBars(80, entry - 600);

    const clamped = replayWindow(bars, trade);
    expect(clamped[0].t).toBe(entry - 600);
    expect(clamped[clamped.length - 1].t).toBe(exit + REPLAY_LOOKAHEAD_SEC);
    expect(clamped).toHaveLength((600 + 600 + REPLAY_LOOKAHEAD_SEC) / 60 + 1);

    const farBars = makeBars(5, exit + 7200);
    expect(replayWindow(farBars, trade)).toEqual(farBars);
    expect(replayWindow([], trade)).toEqual([]);
  });
});

describe('replay chart helpers', () => {
  it('builds entry and exit markers with TP or SL labels', () => {
    const winner = makeTrade({ id: 'win', direction: 'long', entry_ts: 100, exit_ts: 200, pnl: 50 });
    const loser = makeTrade({ id: 'loss', direction: 'short', entry_ts: 100, exit_ts: 200, pnl: -50 });

    expect(replayMarkers(winner)).toEqual([
      { ts: 100, price: winner.entry_price, type: 'trade_entry', direction: 'long', label: 'Entrada long' },
      { ts: 200, price: winner.exit_price, type: 'trade_exit', direction: 'long', label: 'Salida TP' },
    ]);
    expect(replayMarkers(loser)[1].label).toBe('Salida SL');
    expect(replayMarkers(loser)[0].direction).toBe('short');
  });

  it('maps a trade to the chart position levels', () => {
    const trade = makeTrade({
      id: 'pos-1',
      entry_ts: 100,
      exit_ts: 200,
      entry_price: 20_000,
      exit_price: 20_100,
      stop: 19_950,
      target: 20_150,
      pnl: 200,
      r_multiple: 2,
    });

    const position = replayPosition(trade);

    expect(position).toMatchObject({
      id: 'pos-1',
      direction: 'long',
      entry_ts: 100,
      entry_price: 20_000,
      stop: 19_950,
      target: 20_150,
      initial_stop: 19_950,
      current_price: 20_100,
      unrealized: 200,
      r_multiple: 2,
    });
  });
});
