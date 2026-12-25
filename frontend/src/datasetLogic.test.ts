import { describe, expect, it } from 'vitest';
import {
  acceptanceLabel,
  acceptanceState,
  fileLabel,
  fileState,
  fileStateLabel,
  formatBytes,
  gateLabel,
  gateState,
  hashLabel,
  qaLabel,
  qaTone,
  queryLabel,
  shortHash,
  statusDetail,
  statusSummary,
  statusTone,
  validatorLabel,
  validatorTone,
} from './datasetLogic';
import type { DatasetAcceptanceGate, DatasetFileStatus } from './types';

describe('datasetLogic', () => {
  it('maps QA and validator states to tones and labels', () => {
    expect(qaTone('PASS')).toBe('success');
    expect(qaTone('FAIL')).toBe('danger');
    expect(qaTone('PENDING')).toBe('warn');
    expect(qaTone(null)).toBe('muted');
    expect(qaLabel('PASS')).toBe('Pasa');
    expect(qaLabel('FAIL')).toBe('Falla');
    expect(qaLabel('PENDING')).toBe('Pendiente');
    expect(qaLabel(null)).toBe('Sin archivo');

    expect(validatorTone(true)).toBe('success');
    expect(validatorTone(false)).toBe('danger');
    expect(validatorTone(null)).toBe('muted');
    expect(validatorLabel(true)).toBe('CSV válido');
    expect(validatorLabel(false)).toBe('CSV con errores');
    expect(validatorLabel(null)).toBe('Sin archivo');
  });

  it('maps gates and acceptance gates to pass, fail or pending', () => {
    expect(gateState(true)).toBe('pass');
    expect(gateState(false)).toBe('fail');
    expect(gateState(null)).toBe('pending');
    expect(gateLabel(true)).toBe('Pasa');
    expect(gateLabel(false)).toBe('Falla');
    expect(gateLabel(null)).toBe('Pendiente');

    const gate = (ok: boolean | null, status: string | null): DatasetAcceptanceGate => ({
      id: 'P9',
      ok,
      status,
    });
    expect(acceptanceState(gate(true, null))).toBe('pass');
    expect(acceptanceState(gate(false, 'PENDING'))).toBe('pending');
    expect(acceptanceState(gate(false, null))).toBe('fail');
    expect(acceptanceState(gate(null, null))).toBe('pending');
    expect(acceptanceLabel(gate(false, 'PENDING'))).toBe('Pendiente');
    expect(acceptanceLabel(gate(true, null))).toBe('Pasa');
    expect(acceptanceLabel(gate(false, null))).toBe('Falla');
  });

  it('formats bytes and hashes for display', () => {
    expect(formatBytes(null)).toBe('—');
    expect(formatBytes(512)).toBe('512 B');
    expect(formatBytes(18170)).toBe('17.7 KB');
    expect(formatBytes(2 * 1024 * 1024)).toBe('2.0 MB');
    expect(shortHash(null)).toBe('—');
    expect(shortHash('abcdef')).toBe('abcdef');
    expect(shortHash('a'.repeat(64), 16, 6)).toBe(`${'a'.repeat(16)}…${'a'.repeat(6)}`);
  });

  it('labels files and their state', () => {
    const file = (overrides: Partial<DatasetFileStatus>): DatasetFileStatus => ({
      key: 'qa',
      path: 'reports/backtest/databento_qa.json',
      exists: true,
      bytes: 1200,
      error: null,
      ...overrides,
    });
    expect(fileLabel('provenance')).toBe('Procedencia');
    expect(fileLabel('qa')).toBe('QA');
    expect(fileLabel('validator')).toBe('Validador');
    expect(fileLabel('summary')).toBe('Resumen');
    expect(fileState(file({}))).toBe('ready');
    expect(fileState(file({ error: 'invalid JSON' }))).toBe('error');
    expect(fileState(file({ exists: false, bytes: null }))).toBe('missing');
    expect(fileStateLabel(file({}))).toBe('Listo');
    expect(fileStateLabel(file({ error: 'invalid JSON' }))).toBe('Con error');
    expect(fileStateLabel(file({ exists: false, bytes: null }))).toBe('No existe');
  });

  it('maps status copy and labels', () => {
    expect(statusTone('ready')).toBe('success');
    expect(statusTone('review')).toBe('warn');
    expect(statusTone('empty')).toBe('muted');
    expect(statusSummary('empty')).toBe('Aún no hay datos nuevos. Llegan desde enero 2027.');
    expect(statusSummary('ready')).toContain('la QA pasó');
    expect(statusSummary('review')).toContain('piden revisión');
    expect(statusDetail('empty')).toContain('{date}');
    expect(statusDetail('ready')).toContain('holdout');
    expect(statusDetail('review')).toContain('QA');
    expect(hashLabel('content_sha256')).toBe('Contenido del manifiesto');
    expect(hashLabel('qa_sha256')).toBe('QA');
    expect(hashLabel('otro')).toBe('otro');
    expect(queryLabel('definitions')).toBe('Definiciones');
    expect(queryLabel('bars')).toBe('Barras');
    expect(queryLabel('otro')).toBe('otro');
  });
});
