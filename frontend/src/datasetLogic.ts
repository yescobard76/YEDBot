import type { DatasetAcceptanceGate, DatasetFileStatus, DatasetStatus } from './types';

export type CheckState = 'pass' | 'fail' | 'pending';
export type Tone = 'success' | 'danger' | 'warn' | 'muted';

export function qaTone(status: string | null): Tone {
  if (status === 'PASS') return 'success';
  if (status === 'FAIL') return 'danger';
  if (status === 'PENDING') return 'warn';
  return 'muted';
}

export function qaLabel(status: string | null): string {
  if (status === 'PASS') return 'Pasa';
  if (status === 'FAIL') return 'Falla';
  if (status === 'PENDING') return 'Pendiente';
  return 'Sin archivo';
}

export function validatorTone(ok: boolean | null): Tone {
  if (ok === true) return 'success';
  if (ok === false) return 'danger';
  return 'muted';
}

export function validatorLabel(ok: boolean | null): string {
  if (ok === true) return 'CSV válido';
  if (ok === false) return 'CSV con errores';
  return 'Sin archivo';
}

export function gateState(ok: boolean | null): CheckState {
  if (ok === true) return 'pass';
  if (ok === false) return 'fail';
  return 'pending';
}

export function gateLabel(ok: boolean | null): string {
  if (ok === true) return 'Pasa';
  if (ok === false) return 'Falla';
  return 'Pendiente';
}

export function acceptanceState(gate: DatasetAcceptanceGate): CheckState {
  if (gate.ok === true) return 'pass';
  if (gate.status === 'PENDING') return 'pending';
  if (gate.ok === false) return 'fail';
  return 'pending';
}

export function acceptanceLabel(gate: DatasetAcceptanceGate): string {
  const state = acceptanceState(gate);
  if (state === 'pass') return 'Pasa';
  if (state === 'fail') return 'Falla';
  return 'Pendiente';
}

export function formatBytes(bytes: number | null): string {
  if (bytes === null || bytes === undefined || Number.isNaN(bytes)) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function shortHash(value: string | null, head = 12, tail = 4): string {
  if (!value) return '—';
  if (value.length <= head + tail + 1) return value;
  return `${value.slice(0, head)}…${value.slice(-tail)}`;
}

export function fileLabel(key: DatasetFileStatus['key']): string {
  switch (key) {
    case 'provenance':
      return 'Procedencia';
    case 'qa':
      return 'QA';
    case 'validator':
      return 'Validador';
    case 'summary':
      return 'Resumen';
  }
}

export function fileState(file: DatasetFileStatus): 'ready' | 'error' | 'missing' {
  if (!file.exists) return 'missing';
  if (file.error) return 'error';
  return 'ready';
}

export function fileStateLabel(file: DatasetFileStatus): string {
  const state = fileState(file);
  if (state === 'ready') return 'Listo';
  if (state === 'error') return 'Con error';
  return 'No existe';
}

export function statusTone(status: DatasetStatus['status']): Tone {
  if (status === 'ready') return 'success';
  if (status === 'review') return 'warn';
  return 'muted';
}

export function statusSummary(status: DatasetStatus['status']): string {
  if (status === 'ready') {
    return 'Los cuatro archivos del pipeline están completos, la QA pasó y el validador está en verde.';
  }
  if (status === 'review') {
    return 'Hay archivos nuevos, pero la QA o el validador piden revisión antes de usar los datos.';
  }
  return 'Aún no hay datos nuevos. Llegan desde enero 2027.';
}

export function statusDetail(status: DatasetStatus['status']): string {
  if (status === 'ready') {
    return 'El dataset nuevo está listo para revisar. El holdout sigue sellado.';
  }
  if (status === 'review') {
    return 'Revisa las tarjetas de QA y validador. El holdout sigue sellado.';
  }
  return 'La primera sesión elegible es el {date}. El holdout {label} sigue sellado.';
}

export function hashLabel(label: string): string {
  switch (label) {
    case 'content_sha256':
      return 'Contenido del manifiesto';
    case 'manifest_sha256':
      return 'Manifiesto';
    case 'bars_csv_sha256':
      return 'CSV de barras';
    case 'fills_csv_sha256':
      return 'CSV de rellenos';
    case 'summary_sha256':
      return 'Resumen';
    case 'validator_sha256':
      return 'Validador';
    case 'qa_sha256':
      return 'QA';
    default:
      return label;
  }
}

export function queryLabel(name: string): string {
  if (name === 'definitions') return 'Definiciones';
  if (name === 'bars') return 'Barras';
  return name;
}
