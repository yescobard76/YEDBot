import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { makeTrade } from '../test/fixtures';
import SimpleTradeRow from './SimpleTradeRow';

describe('SimpleTradeRow', () => {
  it('renders a winning long trade with the short date', () => {
    render(<SimpleTradeRow trade={makeTrade()} />);

    expect(screen.getByText('14 nov')).toBeInTheDocument();
    expect(screen.getByText('Compra')).toHaveClass('pill', 'direction', 'success');
    expect(screen.getByText('Take profit')).toBeInTheDocument();
    expect(screen.queryByText(/contratos/)).not.toBeInTheDocument();
    expect(screen.getByText('+$200.00')).toHaveClass('pos');
    expect(screen.getByText('2.00 R')).toBeInTheDocument();
  });

  it('renders a losing short trade with quantity and the long date', () => {
    render(
      <SimpleTradeRow
        trade={makeTrade({
          direction: 'short',
          qty: 3,
          pnl: -1234.5,
          r_multiple: -1.25,
          exit_reason: 'stop_loss',
        })}
        withYear
      />,
    );

    expect(screen.getByText('14 nov 2023')).toBeInTheDocument();
    expect(screen.getByText('Venta')).toHaveClass('pill', 'direction', 'danger');
    expect(screen.getByText('Stop loss · 3 contratos')).toBeInTheDocument();
    expect(screen.getByText('-$1,234.50')).toHaveClass('neg');
    expect(screen.getByText('-1.25 R')).toBeInTheDocument();
  });

  it('falls back to the raw exit reason and shows breakeven as positive', () => {
    render(
      <SimpleTradeRow
        trade={makeTrade({ pnl: 0, exit_reason: 'session_close', r_multiple: 0 })}
      />,
    );

    expect(screen.getByText('Cierre de sesión')).toBeInTheDocument();
    expect(screen.getByText('+$0.00')).toHaveClass('pos');
    expect(screen.getByText('0.00 R')).toBeInTheDocument();
  });
});
