import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import {
  AreaChart,
  BarsChart,
  Card,
  Donut,
  Empty,
  Gauge,
  Loading,
  Metric,
  Modal,
  Pill,
  SkeletonRows,
  StatusRow,
  Toggle,
} from './ui';

describe('ui components', () => {
  it('renders card, metric, pill and empty states', () => {
    render(
      <>
        <Card title="Título" sub="Subtítulo" actions={<span>Acción</span>}>
          <Metric label="Neto" value="+$100.00" sub="1 operación" tone="pos" />
        </Card>
        <Pill tone="success" dot>Activo</Pill>
        <Empty title="Sin datos" text="Nada que mostrar" />
        <Loading text="Cargando…" />
      </>,
    );

    expect(screen.getByText('Título')).toBeInTheDocument();
    expect(screen.getByText('Subtítulo')).toBeInTheDocument();
    expect(screen.getByText('Acción')).toBeInTheDocument();
    expect(screen.getByText('Neto')).toBeInTheDocument();
    expect(screen.getByText('+$100.00')).toHaveClass('metric-value', 'pos');
    expect(screen.getByText('Activo')).toHaveClass('pill', 'success');
    expect(screen.getByText('Sin datos')).toBeInTheDocument();
    expect(screen.getByText('Nada que mostrar')).toBeInTheDocument();
    expect(screen.getByText('Cargando…')).toBeInTheDocument();
  });

  it('toggles a checkbox', () => {
    const onChange = vi.fn();
    render(<Toggle label="Divergencia SMT activa" hint="Ayuda" checked={false} onChange={onChange} />);

    const checkbox = screen.getByRole('checkbox', { name: 'Divergencia SMT activa' });
    expect(checkbox).not.toBeChecked();
    fireEvent.click(checkbox);
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('opens and closes a modal', () => {
    const onClose = vi.fn();
    const { rerender } = render(
      <Modal open={false} title="Detalle" onClose={onClose}>
        Contenido
      </Modal>,
    );
    expect(screen.queryByText('Detalle')).not.toBeInTheDocument();

    rerender(
      <Modal open title="Detalle" onClose={onClose} footer={<button>Confirmar</button>}>
        Contenido
      </Modal>,
    );
    expect(screen.getByText('Detalle')).toBeInTheDocument();
    expect(screen.getByText('Contenido')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Confirmar' })).toBeInTheDocument();

    fireEvent.click(screen.getByText('Contenido'));
    expect(onClose).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    expect(onClose).toHaveBeenCalledTimes(1);
    fireEvent.mouseDown(document.querySelector('.modal-backdrop')!);
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it('renders charts with data and empty states', () => {
    const { rerender } = render(<AreaChart points={[]} />);
    expect(screen.getByText('Sin datos todavía')).toBeInTheDocument();

    rerender(
      <AreaChart
        points={[
          { ts: 1, value: 10 },
          { ts: 2, value: 20 },
        ]}
        formatValue={(v) => `$${v}`}
      />,
    );
    expect(document.querySelector('svg.sparkline')).toBeInTheDocument();
    expect(screen.getByText('$10')).toBeInTheDocument();
    expect(screen.getByText('$20')).toBeInTheDocument();

    rerender(<BarsChart items={[]} />);
    expect(screen.getByText('Sin operaciones en el periodo')).toBeInTheDocument();

    rerender(
      <BarsChart
        items={[
          { label: 'Lun', value: 10 },
          { label: 'Mar', value: -5 },
        ]}
      />,
    );
    expect(screen.getByText('Lun')).toBeInTheDocument();
    expect(screen.getByText('Mar')).toBeInTheDocument();
  });

  it('renders donut, gauge and status rows', () => {
    render(
      <>
        <Donut
          segments={[
            { label: 'Ganadoras', value: 3, color: '#18c37e' },
            { label: 'Perdedoras', value: 1, color: '#f6465d' },
          ]}
          centerLabel="75.0%"
          centerSub="WIN RATE"
        />
        <Gauge value={1.25} max={2} label="ABIERTO" caption="Riesgo abierto" />
        <StatusRow label="Motor de trading" status="Operativo" detail="Modo paper" tone="green" />
      </>,
    );

    expect(screen.getByText('75.0%')).toBeInTheDocument();
    expect(screen.getByText('Ganadoras')).toBeInTheDocument();
    expect(screen.getByText('75%')).toBeInTheDocument();
    expect(screen.getByText('1.25%')).toBeInTheDocument();
    expect(screen.getByText('ABIERTO')).toBeInTheDocument();
    expect(screen.getByText('Riesgo abierto')).toBeInTheDocument();
    expect(screen.getByText(/Motor de trading/)).toBeInTheDocument();
    expect(screen.getByText(/Operativo/)).toBeInTheDocument();
    expect(screen.getByText('Modo paper')).toBeInTheDocument();
  });

  it('renders skeleton rows with a status label', () => {
    render(<SkeletonRows rows={3} label="Cargando lista…" />);

    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Cargando lista…')).toBeInTheDocument();
    expect(document.querySelectorAll('.skeleton-row')).toHaveLength(3);
  });
});
