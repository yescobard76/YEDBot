import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { makePosition, makeSnapshot, makeStats } from '../test/fixtures';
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
