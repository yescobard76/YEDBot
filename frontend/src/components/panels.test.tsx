import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { makePosition, makeSnapshot, makeStats } from '../test/fixtures';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { DaySnapshot, PhaseList, PositionPanel, StrategyPanel } from './panels';

describe('panels', () => {
  it('renders the phase list', () => {
    render(
      <PhaseList
        phases={[
          { key: 'or', label: 'Opening Range', status: 'confirmed', detail: 'Rango congelado', ts: 1_700_000_000 },
          { key: 'breakout', label: 'Ruptura', status: 'in_progress', detail: 'Esperando cierre', ts: null },
        ]}
      />,
    );

    expect(screen.getByText('Opening Range')).toBeInTheDocument();
    expect(screen.getByText('Rango congelado')).toBeInTheDocument();
    expect(screen.getByText('Ruptura')).toBeInTheDocument();
    expect(screen.getByText('Esperando cierre')).toBeInTheDocument();
  });

  it('shows strategy status, reject reason and active signal', () => {
    const snap = makeSnapshot({
      status: 'paused',
      assessment: {
        ...makeSnapshot().assessment,
        reject: 'Falta confirmación SMT',
        signal: {
          id: 'sig-1',
          ts: 1_700_000_000,
          direction: 'long',
          entry_price: 20_060,
          stop: 19_980,
          target: 20_300,
          qty: 1,
          risk_amount: 80,
          signal_type: 'ORB',
          entry_reason: 'Ruptura con retesteo',
          reference_level: 20_060,
          breakout_level: 20_120,
          smt_bias: 'bullish',
        },
      },
    });
    render(<StrategyPanel snap={snap} />);

    expect(screen.getByText('Pausada')).toBeInTheDocument();
    expect(screen.getByText('Falta confirmación SMT')).toBeInTheDocument();
    expect(screen.getByText('Señal vigente')).toBeInTheDocument();
    expect(screen.getByText('Larga · ORB')).toBeInTheDocument();
    expect(screen.getByText('Ruptura con retesteo')).toBeInTheDocument();
  });

  it('hides the signal when a position is open', () => {
    const snap = makeSnapshot({
      position: makePosition(),
      assessment: {
        ...makeSnapshot().assessment,
        signal: {
          id: 'sig-1',
          ts: 1_700_000_000,
          direction: 'long',
          entry_price: 20_060,
          stop: 19_980,
          target: 20_300,
          qty: 1,
          risk_amount: 80,
          signal_type: 'ORB',
          entry_reason: 'Ruptura con retesteo',
          reference_level: 20_060,
          breakout_level: 20_120,
          smt_bias: null,
        },
      },
    });
    render(<StrategyPanel snap={snap} />);

    expect(screen.queryByText('Señal vigente')).not.toBeInTheDocument();
  });

  it('shows the open position or an empty state', () => {
    const { rerender } = render(<PositionPanel snap={makeSnapshot()} />);
    expect(screen.getByText('Sin posición abierta')).toBeInTheDocument();

    rerender(<PositionPanel snap={makeSnapshot({ position: makePosition() })} />);
    expect(screen.queryByText('Sin posición abierta')).not.toBeInTheDocument();
    expect(screen.getByText('Larga')).toBeInTheDocument();
    expect(screen.getByText('+$160.00')).toBeInTheDocument();
    expect(screen.getByText('+0.80 R')).toBeInTheDocument();
    expect(screen.getByText('Ruptura del ORH con SMT')).toBeInTheDocument();
  });

  it('translates phases, reject and entry reasons in English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    const snap = makeSnapshot({
      position: makePosition({
        entry_reason:
          'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · retesteo de 50% del Opening Range 21450.00',
      }),
      assessment: {
        ...makeSnapshot().assessment,
        reject: 'Falso rompimiento: el precio cerró de vuelta al otro extremo del rango',
        phases: [
          { key: 'session', label: 'Sesión iniciada', status: 'confirmed', detail: 'Sesión 2026-01-02 en curso', ts: 1_700_000_000 },
          { key: 'opening_range', label: 'Opening Range completado', status: 'confirmed', detail: 'H 21500.00 · L 21400.00 · Mid 21450.00 · amplitud 100.00 pts (0.46%)', ts: 1_700_000_000 },
          { key: 'breakout', label: 'Ruptura detectada', status: 'confirmed', detail: 'Alcista · cierre 21500.00 > 21490.00 (15m)', ts: 1_700_000_000 },
          { key: 'smt', label: 'Divergencia SMT', status: 'confirmed', detail: 'Alcista · NQ 21500.00 vs 21490.00 · ES 5120.00 vs 5115.00', ts: 1_700_000_000 },
          { key: 'retest', label: 'Retesteo', status: 'confirmed', detail: 'Toque de 50% del Opening Range 21450.00 a las 10:15', ts: 1_700_000_000 },
          { key: 'entry', label: 'Confirmación de entrada', status: 'confirmed', detail: 'Larga @ 21500.00 · SL 21490.00 · TP 21520.00 · 100 ticks', ts: 1_700_000_000 },
          { key: 'management', label: 'Gestión de operación', status: 'in_progress', detail: 'Posición abierta 2 contratos · P&L +50.00 USD', ts: 1_700_000_000 },
        ],
      },
    });
    render(
      <I18nProvider>
        <StrategyPanel snap={snap} />
        <PositionPanel snap={snap} />
      </I18nProvider>,
    );

    expect(screen.getByText('Session started')).toBeInTheDocument();
    expect(screen.getByText('Session 2026-01-02 in progress')).toBeInTheDocument();
    expect(screen.getByText('Opening Range completed')).toBeInTheDocument();
    expect(
      screen.getByText('H 21500.00 · L 21400.00 · Mid 21450.00 · width 100.00 pts (0.46%)'),
    ).toBeInTheDocument();
    expect(screen.getByText('Breakout detected')).toBeInTheDocument();
    expect(screen.getByText('Bullish · close 21500.00 > 21490.00 (15m)')).toBeInTheDocument();
    expect(screen.getByText('SMT divergence')).toBeInTheDocument();
    expect(
      screen.getByText('Bullish · NQ 21500.00 vs 21490.00 · ES 5120.00 vs 5115.00'),
    ).toBeInTheDocument();
    expect(screen.getByText('Retest')).toBeInTheDocument();
    expect(
      screen.getByText('Touch of 50% of the Opening Range 21450.00 at 10:15'),
    ).toBeInTheDocument();
    expect(screen.getByText('Entry confirmation')).toBeInTheDocument();
    expect(
      screen.getByText('Long @ 21500.00 · SL 21490.00 · TP 21520.00 · 100 ticks'),
    ).toBeInTheDocument();
    expect(screen.getByText('Trade management')).toBeInTheDocument();
    expect(
      screen.getByText('Open position 2 contracts · P&L +50.00 USD'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('False breakout: the price closed back at the other end of the range'),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        'Breakout bullish of ORH 21500.00 confirmed by 15m close · retest of 50% of the Opening Range 21450.00',
      ),
    ).toBeInTheDocument();
  });

  it('shows the day statistics', () => {
    const snap = makeSnapshot({
      day_stats: makeStats({ trades: 2, wins: 1, win_rate: 50, profit_factor: 1.5, net_profit: 80, expectancy: 40 }),
    });
    render(<DaySnapshot snap={snap} />);

    expect(screen.getByText('Estadísticas del día')).toBeInTheDocument();
    expect(screen.getByText('2025-01-27')).toBeInTheDocument();
    expect(screen.getByText('50.0%')).toBeInTheDocument();
    expect(screen.getByText('+$80.00')).toBeInTheDocument();
    expect(screen.getByText('+$40.00')).toBeInTheDocument();
  });
});
