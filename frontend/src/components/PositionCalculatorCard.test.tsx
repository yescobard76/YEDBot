import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import { I18nProvider, LANG_STORAGE_KEY } from '../i18n';
import { makeRisk, makeSnapshot } from '../test/fixtures';
import PositionCalculatorCard, {
  DEFAULT_CAPITAL,
  DEFAULT_RISK_PCT,
  DEFAULT_STOP_POINTS,
  calculatePosition,
  positionCalculatorDefaults,
  positionInputProblem,
} from './PositionCalculatorCard';

describe('calculatePosition', () => {
  it('suggests MNQ contracts at $2 per point', () => {
    expect(calculatePosition(25_000, 1, 50)).toEqual({
      contracts: 2,
      riskDollars: 200,
      valuePerPoint: 4,
      riskBudget: 250,
    });
  });

  it('rounds contracts down', () => {
    expect(calculatePosition(25_000, 1, 20)?.contracts).toBe(6);
    expect(calculatePosition(25_000, 1, 30)?.contracts).toBe(4);
  });

  it('handles decimal stop distances', () => {
    expect(calculatePosition(25_000, 1, 12.5)).toEqual({
      contracts: 10,
      riskDollars: 250,
      valuePerPoint: 20,
      riskBudget: 250,
    });
  });

  it('avoids floating point rounding surprises', () => {
    expect(calculatePosition(30, 1, 0.05)?.contracts).toBe(3);
  });

  it('returns 0 contracts when the budget does not cover one contract', () => {
    expect(calculatePosition(1_000, 1, 50)).toEqual({
      contracts: 0,
      riskDollars: 0,
      valuePerPoint: 0,
      riskBudget: 10,
    });
  });

  it('rejects invalid inputs', () => {
    expect(calculatePosition(0, 1, 50)).toBeNull();
    expect(calculatePosition(25_000, 0, 50)).toBeNull();
    expect(calculatePosition(25_000, 1, 0)).toBeNull();
    expect(calculatePosition(-25_000, 1, 50)).toBeNull();
    expect(calculatePosition(Number.NaN, 1, 50)).toBeNull();
    expect(calculatePosition(25_000, 101, 50)).toBeNull();
    expect(calculatePosition(25_000, 1, 50, 0)).toBeNull();
  });
});

describe('positionInputProblem', () => {
  it('distinguishes non-positive numbers from excessive risk', () => {
    expect(positionInputProblem(25_000, 1, 50)).toBeNull();
    expect(positionInputProblem(25_000, 100, 50)).toBeNull();
    expect(positionInputProblem(0, 1, 50)).toBe('numbers');
    expect(positionInputProblem(25_000, Number.NaN, 50)).toBe('numbers');
    expect(positionInputProblem(25_000, 100.1, 50)).toBe('risk');
  });
});

describe('positionCalculatorDefaults', () => {
  it('uses the live config capital and risk', () => {
    expect(positionCalculatorDefaults(makeSnapshot())).toEqual({
      capital: 25_000,
      riskPct: 1,
      stopPoints: DEFAULT_STOP_POINTS,
    });
  });

  it('reads custom settings', () => {
    const snap = makeSnapshot({
      settings: { risk: { initial_capital: 50_000, risk_per_trade_pct: 2 } },
    });
    expect(positionCalculatorDefaults(snap)).toEqual({
      capital: 50_000,
      riskPct: 2,
      stopPoints: DEFAULT_STOP_POINTS,
    });
  });

  it('falls back to snapshot risk and safe defaults', () => {
    const snap = makeSnapshot({
      settings: {},
      risk: makeRisk({ initial_capital: 10_000, risk_per_trade_pct: 0.5 }),
    });
    expect(positionCalculatorDefaults(snap)).toEqual({
      capital: 10_000,
      riskPct: 0.5,
      stopPoints: DEFAULT_STOP_POINTS,
    });
    expect(positionCalculatorDefaults(null)).toEqual({
      capital: DEFAULT_CAPITAL,
      riskPct: DEFAULT_RISK_PCT,
      stopPoints: DEFAULT_STOP_POINTS,
    });
    const broken = makeSnapshot({
      settings: { risk: { initial_capital: 0, risk_per_trade_pct: -1 } },
      risk: makeRisk({ initial_capital: 0, risk_per_trade_pct: 0 }),
    });
    expect(positionCalculatorDefaults(broken)).toEqual({
      capital: DEFAULT_CAPITAL,
      riskPct: DEFAULT_RISK_PCT,
      stopPoints: DEFAULT_STOP_POINTS,
    });
  });
});

describe('PositionCalculatorCard', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('starts with the config defaults and shows the result', () => {
    render(<PositionCalculatorCard snap={makeSnapshot()} />);

    expect(screen.getByRole('region', { name: 'Calculadora de posición' })).toBeInTheDocument();
    expect(screen.getByLabelText('Capital ($)')).toHaveValue(25_000);
    expect(screen.getByLabelText('Riesgo por operación (%)')).toHaveValue(1);
    expect(screen.getByLabelText('Distancia al stop (puntos)')).toHaveValue(50);
    expect(screen.getByRole('status')).toHaveTextContent('Contratos sugeridos');
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('$200.00')).toBeInTheDocument();
    expect(screen.getByText('$4.00')).toBeInTheDocument();
    expect(screen.getByText('Tu límite: $250.00')).toBeInTheDocument();
    expect(screen.getByText('$2 por contrato')).toBeInTheDocument();
    expect(
      screen.getByText('El bot calcula el tamaño solo con tu configuración. Esta calculadora es para operar a mano.'),
    ).toBeInTheDocument();
  });

  it('updates the result when the inputs change', () => {
    render(<PositionCalculatorCard snap={makeSnapshot()} />);

    fireEvent.change(screen.getByLabelText('Capital ($)'), { target: { value: '10000' } });
    fireEvent.change(screen.getByLabelText('Distancia al stop (puntos)'), { target: { value: '50' } });

    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('$100.00')).toBeInTheDocument();
    expect(screen.getByText('$2.00')).toBeInTheDocument();
    expect(screen.getByText('Tu límite: $100.00')).toBeInTheDocument();
  });

  it('shows a friendly message when no contract fits', () => {
    render(<PositionCalculatorCard snap={makeSnapshot()} />);

    fireEvent.change(screen.getByLabelText('Capital ($)'), { target: { value: '1000' } });

    expect(
      screen.getByText('Con esos datos no sale ni 1 contrato. Prueba con menos distancia al stop o más riesgo.'),
    ).toBeInTheDocument();
    expect(screen.queryByText('Contratos sugeridos')).not.toBeInTheDocument();
  });

  it('validates positive numbers and the risk limit', () => {
    render(<PositionCalculatorCard snap={makeSnapshot()} />);

    const capital = screen.getByLabelText('Capital ($)');
    fireEvent.change(capital, { target: { value: '' } });

    expect(screen.getByRole('alert')).toHaveTextContent('Escribe números positivos en capital, riesgo y stop.');
    expect(capital).toHaveAttribute('aria-invalid', 'true');
    expect(screen.queryByText('Contratos sugeridos')).not.toBeInTheDocument();

    fireEvent.change(capital, { target: { value: '25000' } });
    const risk = screen.getByLabelText('Riesgo por operación (%)');
    fireEvent.change(risk, { target: { value: '150' } });

    expect(screen.getByRole('alert')).toHaveTextContent('El riesgo por operación no puede pasar de 100%.');
    expect(risk).toHaveAttribute('aria-invalid', 'true');
    expect(capital).not.toHaveAttribute('aria-invalid');
  });

  it('translates the card to English', () => {
    window.localStorage.setItem(LANG_STORAGE_KEY, 'en');
    render(
      <I18nProvider>
        <PositionCalculatorCard snap={makeSnapshot()} />
      </I18nProvider>,
    );

    expect(screen.getByRole('region', { name: 'Position calculator' })).toBeInTheDocument();
    expect(screen.getByLabelText('Capital ($)')).toBeInTheDocument();
    expect(screen.getByLabelText('Risk per trade (%)')).toBeInTheDocument();
    expect(screen.getByLabelText('Stop distance (points)')).toBeInTheDocument();
    expect(screen.getByText('Suggested contracts')).toBeInTheDocument();
    expect(screen.getByText('Risk in $')).toBeInTheDocument();
    expect(screen.getByText('Value per point')).toBeInTheDocument();
    expect(screen.getByText('Your limit: $250.00')).toBeInTheDocument();
    expect(screen.getByText('$2 per contract')).toBeInTheDocument();
    expect(
      screen.getByText('The bot sizes positions only with your settings. This calculator is for manual trading.'),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Capital ($)'), { target: { value: '1000' } });

    expect(
      screen.getByText('With those numbers you get 0 contracts. Try a smaller stop distance or more risk.'),
    ).toBeInTheDocument();
  });
});
