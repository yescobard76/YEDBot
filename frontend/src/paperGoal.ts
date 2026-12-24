import type { TFunction } from './i18n';
import type { PaperGoalInfo } from './types';

export const DEFAULT_PAPER_GOAL: PaperGoalInfo = {
  start: null,
  target_trades: 40,
  target_pf: 1.335,
  trades: 0,
  wins: 0,
  losses: 0,
  flat: 0,
  gross_profit: 0,
  gross_loss: 0,
  profit_factor: null,
  has_losses: false,
  has_wins: false,
  win_rate: 0,
  avg_r: 0,
  avg_win: 0,
  avg_loss: 0,
  payoff_ratio: null,
  breakeven_win_rate: null,
  beats_breakeven: null,
  expectancy: 0,
  net: 0,
  max_drawdown: 0,
  max_drawdown_days: 0,
  drawdown_days: 0,
  longest_loss_streak: 0,
  longest_loss_streak_pnl: 0,
  longest_win_streak: 0,
  longest_win_streak_pnl: 0,
  recovery_factor: null,
  r_histogram: [],
  pf_without_best: null,
  pf_without_top3: null,
  net_without_best: 0,
  net_without_top3: 0,
  cumulative_pf: [],
  r_std: null,
  t_stat: null,
  t_trades_needed: null,
  avg_hold_hours: null,
  avg_win_hold_hours: null,
  avg_loss_hold_hours: null,
  days: 0,
  trades_to_go: 40,
  progress_pct: 0,
  trades_per_day: null,
  eta_days: null,
  eta_date: null,
  on_track: false,
  reached: false,
  status: 'empty',
};

export interface PaperGoalProgress {
  pct: number;
  tradesToGo: number;
  done: boolean;
}

export function paperGoalProgress(goal: PaperGoalInfo): PaperGoalProgress {
  const target =
    Number.isFinite(goal.target_trades) && goal.target_trades > 0 ? goal.target_trades : 0;
  const trades = Number.isFinite(goal.trades) ? Math.max(0, goal.trades) : 0;
  const pct = target > 0 ? Math.max(0, Math.min(100, (trades / target) * 100)) : 0;
  return { pct, tradesToGo: Math.max(0, target - trades), done: target > 0 && trades >= target };
}

export type PaperGoalStatusKey = 'empty' | 'on_track' | 'below' | 'passed';

export function paperGoalStatus(goal: PaperGoalInfo): { key: PaperGoalStatusKey; word: string } {
  if (goal.reached || goal.status === 'passed') return { key: 'passed', word: 'Pasado' };
  if (goal.status === 'empty' || goal.trades <= 0) return { key: 'empty', word: 'Recién empieza' };
  if (goal.on_track || goal.status === 'on_track') return { key: 'on_track', word: 'En camino' };
  return { key: 'below', word: 'Por debajo' };
}

export function paperGoalPfLabel(goal: PaperGoalInfo, t: TFunction): string {
  if (goal.profit_factor !== null && Number.isFinite(goal.profit_factor)) {
    return goal.profit_factor.toFixed(2);
  }
  if (goal.has_wins) return t('sin pérdidas aún');
  return '—';
}

export function paperGoalStartDate(goal: PaperGoalInfo): string {
  const parsed = Date.parse(goal.start ?? '');
  if (!Number.isFinite(parsed)) return '—';
  return new Date(parsed).toISOString().slice(0, 10);
}

export function paperGoalCount(goal: PaperGoalInfo, t: TFunction): string {
  const target = goal.target_trades;
  const trades = Math.max(0, goal.trades);
  if (trades > target) return t('{trades} operaciones cerradas', { trades });
  return t('{trades} de {target} operaciones', { trades, target });
}

export function paperGoalLine(goal: PaperGoalInfo, t: TFunction): string {
  const status = paperGoalStatus(goal);
  const target = goal.target_pf;
  const pf = paperGoalPfLabel(goal, t);
  const left = paperGoalProgress(goal).tradesToGo;
  if (status.key === 'passed') {
    return t('Meta cumplida: {trades} operaciones cerradas y profit factor {pf} por encima de {target}.', {
      trades: goal.trades,
      pf,
      target,
    });
  }
  if (status.key === 'empty') {
    return t('Todavía no hay operaciones cerradas en papel. La prueba necesita {target} operaciones.', {
      target: goal.target_trades,
    });
  }
  if (status.key === 'on_track') {
    if (goal.profit_factor === null) {
      return t('En camino: sin pérdidas aún. Faltan {left} operaciones para cerrar la prueba.', { left });
    }
    return t('En camino: el profit factor {pf} está por encima de {target}. Faltan {left} operaciones para cerrar la prueba.', {
      pf,
      target,
      left,
    });
  }
  if (goal.profit_factor === null) {
    return t('Por debajo: todavía no hay ninguna operación ganadora.');
  }
  if (left === 0) {
    return t('Por debajo: el profit factor {pf} está bajo {target}. {trades} operaciones cerradas; la prueba no se pasó.', {
      pf,
      target,
      trades: goal.trades,
    });
  }
  return t('Por debajo: el profit factor {pf} está bajo {target}. Faltan {left} operaciones para darle la vuelta.', {
    pf,
    target,
    left,
  });
}

export function paperGoalRule(goal: PaperGoalInfo, t: TFunction): string {
  return t('La prueba se pasa cuando se cierran {target} operaciones y el profit factor queda por encima de {pf}.', {
    target: goal.target_trades,
    pf: goal.target_pf,
  });
}

export function paperGoalHint(goal: PaperGoalInfo, t: TFunction): string {
  const left = paperGoalProgress(goal).tradesToGo;
  const tail =
    left > 0
      ? t('{left} operaciones por cerrar', { left })
      : t('Todas las operaciones cerradas');
  return t('Empezó {date} · {tail} · Solo dinero en papel. No se envía ninguna orden real.', {
    date: paperGoalStartDate(goal),
    tail,
  });
}

function money2(value: number): string {
  const safe = Number.isFinite(value) ? value : 0;
  return Math.abs(safe).toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function signedMoney2(value: number): string {
  const safe = Number.isFinite(value) ? value : 0;
  const sign = safe > 0 ? '+' : safe < 0 ? '-' : '';
  return `${sign}${money2(safe)}`;
}

function signedR(value: number): string {
  const safe = Number.isFinite(value) ? value : 0;
  return `${safe > 0 ? '+' : ''}${safe.toFixed(2)} R`;
}

export function paperGoalEdgeLine(goal: PaperGoalInfo, t: TFunction): string {
  if (goal.trades <= 0) return t('Sin operaciones todavía.');
  const parts: string[] = [];
  if (goal.has_wins) parts.push(t('Ganancia media +{win}', { win: money2(goal.avg_win) }));
  if (goal.has_losses) parts.push(t('Pérdida media -{loss}', { loss: money2(goal.avg_loss) }));
  if (goal.payoff_ratio !== null && Number.isFinite(goal.payoff_ratio)) {
    parts.push(t('Payoff {payoff}', { payoff: goal.payoff_ratio.toFixed(2) }));
  }
  if (parts.length === 0) return t('Todas las operaciones quedaron en cero.');
  return parts.join(' · ');
}

export function paperGoalBreakevenLine(goal: PaperGoalInfo, t: TFunction): string {
  if (goal.trades <= 0) return t('Sin operaciones todavía.');
  if (
    goal.breakeven_win_rate === null ||
    !Number.isFinite(goal.breakeven_win_rate) ||
    goal.beats_breakeven === null
  ) {
    if (goal.has_wins) return t('Todavía no hay pérdidas, así que el acierto está por encima del punto de equilibrio.');
    return t('Todavía no hay ganancias, así que el punto de equilibrio no está definido.');
  }
  const need = Math.round(goal.breakeven_win_rate * 100);
  const have = Math.round(goal.win_rate * 100);
  const side = goal.beats_breakeven ? t('por encima') : t('por debajo');
  return t('Punto de equilibrio: {need}% de aciertos. La prueba acierta {have}%, {side}.', {
    need,
    have,
    side,
  });
}

export function paperGoalExpectancyLine(goal: PaperGoalInfo, t: TFunction): string {
  if (goal.trades <= 0) return t('Sin operaciones todavía.');
  const value = Number.isFinite(goal.expectancy) ? goal.expectancy : 0;
  if (value > 0) {
    return t('Cada operación ganó {value} de media ({r}).', {
      value: signedMoney2(value),
      r: signedR(goal.avg_r),
    });
  }
  if (value < 0) {
    return t('Cada operación perdió {value} de media ({r}).', {
      value: money2(value),
      r: signedR(goal.avg_r),
    });
  }
  return t('Cada operación quedó en cero de media ({r}).', { r: signedR(goal.avg_r) });
}

export function formatHoldHours(hours: number, t: TFunction): string {
  if (!Number.isFinite(hours) || hours <= 0) return '0m';
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m`;
  if (hours < 48) return t('{hours} h', { hours: Math.round(hours) });
  return t('{days} días', { days: (hours / 24).toFixed(1) });
}

export function paperGoalHoldLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades <= 0) return null;
  const win = goal.avg_win_hold_hours;
  const loss = goal.avg_loss_hold_hours;
  if (win !== null && loss !== null && Number.isFinite(win) && Number.isFinite(loss)) {
    return t('Las ganadoras duran {win} en la operación. Las perdedoras duran {loss}.', {
      win: formatHoldHours(win, t),
      loss: formatHoldHours(loss, t),
    });
  }
  if (goal.avg_hold_hours !== null && Number.isFinite(goal.avg_hold_hours)) {
    return t('Tiempo medio en una operación: {hold}.', {
      hold: formatHoldHours(goal.avg_hold_hours, t),
    });
  }
  return null;
}

export function paperGoalDrawdownLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades <= 0) return null;
  const depth = Number.isFinite(goal.max_drawdown) ? Math.max(0, goal.max_drawdown) : 0;
  if (depth <= 0) return t('Sin caída todavía: el dinero está en su mejor día.');
  const parts = [t('Caída más profunda {depth}.', { depth: money2(depth) })];
  const maxDays = goal.max_drawdown_days;
  if (maxDays !== undefined && maxDays !== null && Number.isFinite(maxDays) && maxDays > 0) {
    parts.push(
      t('El dinero estuvo bajo su mejor día {days} como máximo.', {
        days: formatHoldHours(maxDays * 24, t),
      }),
    );
    const nowDays = goal.drawdown_days;
    if (
      nowDays !== undefined &&
      nowDays !== null &&
      Number.isFinite(nowDays) &&
      nowDays > 0 &&
      nowDays < maxDays - 0.01
    ) {
      parts.push(
        t('Ahora mismo está {days} bajo su mejor día.', {
          days: formatHoldHours(nowDays * 24, t),
        }),
      );
    }
  }
  return parts.join(' ');
}

export function paperGoalStreaksLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades <= 0) return null;
  const lossCount = Number.isFinite(goal.longest_loss_streak)
    ? Math.max(0, Math.round(goal.longest_loss_streak))
    : 0;
  const winCount = Number.isFinite(goal.longest_win_streak)
    ? Math.max(0, Math.round(goal.longest_win_streak))
    : 0;
  const lossPnl = Number.isFinite(goal.longest_loss_streak_pnl) ? goal.longest_loss_streak_pnl : 0;
  const winPnl = Number.isFinite(goal.longest_win_streak_pnl) ? goal.longest_win_streak_pnl : 0;
  const lossPart =
    lossCount > 0
      ? t('Peor racha perdedora: {count} operaciones seguidas ({pnl}).', {
          count: lossCount,
          pnl: signedMoney2(lossPnl),
        })
      : t('Sin racha perdedora todavía.');
  const winPart =
    winCount > 0
      ? t('Mejor racha ganadora: {count} operaciones seguidas ({pnl}).', {
          count: winCount,
          pnl: signedMoney2(winPnl),
        })
      : t('Sin racha ganadora todavía.');
  return `${lossPart} ${winPart}`;
}

export function paperGoalRecoveryLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades <= 0) return null;
  const depth = Number.isFinite(goal.max_drawdown) ? Math.max(0, goal.max_drawdown) : 0;
  const raw = goal.recovery_factor;
  const factor =
    raw !== undefined && raw !== null && Number.isFinite(raw)
      ? raw
      : depth > 0 && Number.isFinite(goal.net)
        ? goal.net / depth
        : null;
  if (factor === null) {
    return t('Factor de recuperación: sin caída todavía, no hay nada que dividir.');
  }
  return t('Factor de recuperación {factor}: dinero neto dividido por la caída más profunda.', {
    factor: factor.toFixed(2),
  });
}

const MONTH_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function etaWord(etaKey: string, todayKey: string, nowMs: number): string {
  if (etaKey <= todayKey) return 'today';
  const [yearText, monthText, dayText] = etaKey.split('-');
  const year = Number(yearText);
  const month = Number(monthText);
  const day = Number(dayText);
  if (!Number.isInteger(year) || !Number.isInteger(month) || !Number.isInteger(day)) return etaKey;
  const word = `${MONTH_SHORT[month - 1] ?? monthText} ${day}`;
  return year === new Date(nowMs).getUTCFullYear() ? word : `${word}, ${year}`;
}

export function paperGoalPaceLine(goal: PaperGoalInfo, nowMs: number, t: TFunction): string | null {
  if (goal.trades <= 0) return null;
  const toGo = Number.isFinite(goal.trades_to_go) ? Math.max(0, Math.round(goal.trades_to_go)) : 0;
  if (toGo <= 0) return null;
  const startMs = Date.parse(goal.start ?? '');
  if (!Number.isFinite(startMs) || nowMs <= startMs) return null;
  const elapsedHours = (nowMs - startMs) / 3_600_000;
  const elapsedDays = elapsedHours / 24;
  const pace =
    typeof goal.trades_per_day === 'number' &&
    Number.isFinite(goal.trades_per_day) &&
    goal.trades_per_day > 0
      ? goal.trades_per_day
      : goal.trades / elapsedDays;
  if (!(pace > 0)) return null;
  const etaDays =
    typeof goal.eta_days === 'number' && Number.isFinite(goal.eta_days) && goal.eta_days >= 0
      ? goal.eta_days
      : toGo / pace;
  const todayKey = new Date(nowMs).toISOString().slice(0, 10);
  const etaKey =
    typeof goal.eta_date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(goal.eta_date)
      ? goal.eta_date
      : new Date(nowMs + etaDays * 86_400_000).toISOString().slice(0, 10);
  const word = etaWord(etaKey, todayKey, nowMs);
  const target =
    Number.isFinite(goal.target_trades) && goal.target_trades > 0
      ? Math.round(goal.target_trades)
      : 40;
  const hours = Math.max(1, Math.round(elapsedHours));
  const elapsedWord =
    elapsedHours < 1
      ? t('la primera hora')
      : elapsedHours < 48
        ? t('{hours} horas', { hours })
        : t('{days} días', { days: Math.round(elapsedDays) });
  const when = word === 'today' ? t('hoy') : t('alrededor de {date}', { date: word });
  return t('{trades} operaciones en {elapsed}. A este paso, {target} operaciones cierran {when}.', {
    trades: goal.trades,
    elapsed: elapsedWord,
    target,
    when,
  });
}

export function paperGoalDependenceLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades < 2) return null;
  const pf = goal.profit_factor;
  if (pf === null || pf === undefined || !Number.isFinite(pf) || pf <= 0) return null;
  const best = goal.pf_without_best;
  if (best === null || best === undefined || !Number.isFinite(best)) return null;
  const parts = [
    t('Sin la mejor operación, el profit factor sería {best} (ahora {pf}).', {
      best: best.toFixed(2),
      pf: pf.toFixed(2),
    }),
  ];
  const top3 = goal.pf_without_top3;
  const hasTop3 = goal.trades > 3 && top3 !== null && top3 !== undefined && Number.isFinite(top3);
  if (hasTop3) {
    parts.push(t('Sin las 3 mejores operaciones, {top3}.', { top3: (top3 as number).toFixed(2) }));
  }
  if (best < 1) parts.push(t('Una sola operación sostiene la prueba.'));
  else if (hasTop3 && (top3 as number) < 1) parts.push(t('Unas pocas operaciones grandes sostienen la prueba.'));
  return parts.join(' ');
}

export function paperGoalEdgeTLine(goal: PaperGoalInfo, t: TFunction): string | null {
  if (goal.trades < 2) return null;
  const avg = goal.avg_r;
  if (avg === undefined || avg === null || !Number.isFinite(avg)) return null;
  const stat = goal.t_stat;
  if (stat === undefined || stat === null || !Number.isFinite(stat)) return null;
  const avgText = `${avg > 0 ? '+' : ''}${avg.toFixed(2)}R`;
  const head = t('La operación media es {avg}. Con {trades} operaciones, el estadístico t es {t}:', {
    avg: avgText,
    trades: goal.trades,
    t: stat.toFixed(2),
  });
  if (stat >= 2) {
    return `${head} ${t('está por encima de la línea habitual de 2.0, así que la ventaja es probablemente real.')}`;
  }
  if (avg <= 0) return `${head} ${t('la prueba todavía no está en ganancia.')}`;
  const needed = goal.t_trades_needed;
  if (needed !== undefined && needed !== null && Number.isFinite(needed) && needed > 0) {
    if (needed >= 1000) {
      return `${head} ${t('todavía no alcanza para decir que la ventaja es real (2.0 es la línea habitual). A este ritmo harían falta muchas más operaciones.')}`;
    }
    return `${head} ${t('todavía no alcanza para decir que la ventaja es real (2.0 es la línea habitual). A este ritmo harían falta unas {needed} operaciones.', { needed: Math.round(needed) })}`;
  }
  return `${head} ${t('todavía no alcanza para decir que la ventaja es real (2.0 es la línea habitual).')}`;
}

export interface PaperGoalPath {
  remaining: number;
  winsNeeded: number;
  shareNeeded: number;
  safe: boolean;
  impossible: boolean;
}

export function paperGoalPath(goal: PaperGoalInfo): PaperGoalPath | null {
  const targetTrades = Math.round(goal.target_trades);
  const targetPf = goal.target_pf;
  if (!Number.isFinite(targetTrades) || targetTrades <= 0) return null;
  if (!Number.isFinite(targetPf) || targetPf <= 0) return null;
  if (!Number.isFinite(goal.trades) || goal.trades <= 0) return null;
  if (goal.trades >= targetTrades) return null;
  if (goal.reached || goal.status === 'passed') return null;
  if (!goal.has_wins || !goal.has_losses) return null;
  const avgWin = goal.avg_win;
  const avgLoss = goal.avg_loss;
  if (!Number.isFinite(avgWin) || avgWin <= 0) return null;
  if (!Number.isFinite(avgLoss) || avgLoss <= 0) return null;
  const remaining = targetTrades - goal.trades;
  const grossProfit = Number.isFinite(goal.gross_profit) ? goal.gross_profit : 0;
  const grossLoss = Number.isFinite(goal.gross_loss) ? goal.gross_loss : 0;
  const ratio =
    (targetPf * (grossLoss + remaining * avgLoss) - grossProfit) / (avgWin + targetPf * avgLoss);
  if (!Number.isFinite(ratio)) return null;
  if (ratio <= 0) {
    return { remaining, winsNeeded: 0, shareNeeded: 0, safe: true, impossible: false };
  }
  const winsNeeded = Math.floor(ratio + 1e-9) + 1;
  if (winsNeeded > remaining) {
    return { remaining, winsNeeded, shareNeeded: 1, safe: false, impossible: true };
  }
  return {
    remaining,
    winsNeeded,
    shareNeeded: winsNeeded / remaining,
    safe: false,
    impossible: false,
  };
}

export function binomialTail(n: number, k: number, p: number): number {
  const trials = Math.round(n);
  const need = Math.round(k);
  if (!Number.isFinite(trials) || trials <= 0) return 0;
  if (!Number.isFinite(need) || need <= 0) return 1;
  if (need > trials) return 0;
  if (!Number.isFinite(p) || p <= 0) return 0;
  if (p >= 1) return 1;
  const q = 1 - p;
  let prob = Math.pow(q, trials);
  let sum = 0;
  for (let w = 0; w <= trials; w += 1) {
    if (w >= need) sum += prob;
    if (w < trials) prob = (prob * ((trials - w) / (w + 1)) * p) / q;
  }
  return Math.min(1, Math.max(0, sum));
}

export function paperGoalNeedLine(goal: PaperGoalInfo, t: TFunction): string | null {
  const path = paperGoalPath(goal);
  if (!path) return null;
  const targetTrades = Math.round(goal.target_trades);
  const targetPf = goal.target_pf;
  if (path.safe) {
    return t('Aunque todas las operaciones que faltan pierdan, la prueba sigue por encima de {target}.', {
      target: targetPf,
    });
  }
  if (path.impossible) {
    if (path.remaining === 1) {
      return t('Ni ganando la última operación alcanza con esta ganancia y pérdida medias: la prueba necesita ganancias más grandes o pérdidas más chicas.');
    }
    return t('Ni ganando todas las {left} operaciones que faltan alcanza con esta ganancia y pérdida medias: la prueba necesita ganancias más grandes o pérdidas más chicas.', {
      left: path.remaining,
    });
  }
  return t('Para pasar en {target} operaciones, las próximas {left} necesitan al menos {wins} ganadoras con la ganancia y pérdida medias actuales. Eso es {pct}% de las que faltan; la prueba acierta {rate}% ahora.', {
    target: targetTrades,
    left: path.remaining,
    wins: path.winsNeeded,
    pct: Math.round(path.shareNeeded * 100),
    rate: Math.round(goal.win_rate * 100),
  });
}

export function paperGoalPassChanceLine(goal: PaperGoalInfo, t: TFunction): string | null {
  const path = paperGoalPath(goal);
  if (!path || path.safe || path.impossible) return null;
  const rate = goal.win_rate;
  if (!Number.isFinite(rate) || rate <= 0 || rate >= 1) return null;
  const chance = binomialTail(path.remaining, path.winsNeeded, rate);
  if (!Number.isFinite(chance)) return null;
  let chanceText: string;
  if (chance >= 0.995) chanceText = t('más de 99%');
  else if (chance <= 0.005) chanceText = t('menos de 1%');
  else chanceText = t('alrededor de {pct}%', { pct: Math.round(chance * 100) });
  return t('Con el acierto actual, la probabilidad de pasar en {target} operaciones es {chance} (una proyección con {trades} operaciones).', {
    target: Math.round(goal.target_trades),
    chance: chanceText,
    trades: goal.trades,
  });
}

export function paperGoalSummaryText(goal: PaperGoalInfo, t: TFunction): string {
  const lines = [
    t('Prueba en papel de yedbot'),
    t('{count} · profit factor {pf} · aciertos {rate}%', {
      count: paperGoalCount(goal, t),
      pf: paperGoalPfLabel(goal, t),
      rate: Math.round(goal.win_rate * 100),
    }),
    t('Neto {net} · media {r}', {
      net: signedMoney2(goal.net),
      r: signedR(goal.avg_r),
    }),
  ];
  const need = paperGoalNeedLine(goal, t);
  if (need) lines.push(need);
  const chance = paperGoalPassChanceLine(goal, t);
  if (chance) lines.push(chance);
  lines.push(t('Solo dinero en papel. No es una promesa.'));
  return lines.join('\n');
}
