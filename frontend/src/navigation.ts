import type { PageKey } from './App';
import type { UIMode } from './mode';

export interface NavigationTarget {
  page: PageKey;
  mode?: UIMode;
  section?: string;
  tradeId?: string;
}

export const NAVIGATE_EVENT = 'yed:navigate';

let pendingSection: string | null = null;
let pendingTradeId: string | null = null;
let clearTimer: number | null = null;

export function navigateTo(target: NavigationTarget): void {
  pendingSection = target.section ?? null;
  pendingTradeId = target.tradeId ?? null;
  if (clearTimer !== null) {
    window.clearTimeout(clearTimer);
    clearTimer = null;
  }
  window.dispatchEvent(new CustomEvent<NavigationTarget>(NAVIGATE_EVENT, { detail: target }));
}

export function takePendingSection(): string | null {
  const section = pendingSection;
  if (clearTimer !== null) window.clearTimeout(clearTimer);
  clearTimer = window.setTimeout(() => {
    pendingSection = null;
    clearTimer = null;
  }, 0);
  return section;
}

export function takePendingTradeId(): string | null {
  const tradeId = pendingTradeId;
  pendingTradeId = null;
  return tradeId;
}
