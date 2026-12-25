import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { Card, Empty, Pill, SkeletonRows } from '../components/ui';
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
  type CheckState,
  type Tone,
} from '../datasetLogic';
import { Icon, type IconName } from '../icons';
import { useI18n } from '../i18n';
import type {
  DatasetAcceptanceGate,
  DatasetFileStatus,
  DatasetQaGate,
  DatasetStatus,
} from '../types';
import { renderUiMessage, uiServer, type UiMessage } from '../uiMessage';
import { num } from '../utils';
import styles from './DatosPage.module.css';

function GateChip({
  id,
  state,
  label,
  title,
}: {
  id: string;
  state: CheckState;
  label: string;
  title?: string;
}) {
  const icon: IconName = state === 'pass' ? 'check' : state === 'fail' ? 'x' : 'clock';
  return (
    <span
      role="listitem"
      className={`${styles.gate} ${styles[`gate_${state}`]}`}
      aria-label={`${id}: ${label}`}
      title={title}
    >
      <Icon name={icon} size={11} />
      <span>{id}</span>
    </span>
  );
}

function Lamp({ tone }: { tone: Tone }) {
  return <span className={`${styles.lamp} ${styles[`lamp_${tone}`]}`} aria-hidden="true" />;
}

function Stat({
  label,
  value,
  sub,
  mono = false,
}: {
  label: string;
  value: string;
  sub: string;
  mono?: boolean;
}) {
  return (
    <div className={styles.stat}>
      <span className={styles.statLabel}>{label}</span>
      <span className={`${styles.statValue} ${mono ? styles.statValueMono : ''}`}>{value}</span>
      <span className={styles.statSub}>{sub}</span>
    </div>
  );
}

function Hero({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const icon: IconName =
    data.status === 'ready' ? 'check' : data.status === 'review' ? 'alert' : 'database';
  return (
    <section
      className={`${styles.hero} ${styles[`hero_${data.status}`]}`}
      aria-labelledby="datos-estado"
    >
      <div className={styles.seal} aria-hidden="true">
        <span className={styles.sealRing} />
        <Icon name={icon} size={28} />
      </div>
      <div className={styles.heroMain}>
        <span className={styles.heroKicker}>{t('Estado del dataset')}</span>
        <h2 className={styles.heroTitle} id="datos-estado">
          {t(data.status_text)}
        </h2>
        <p className={styles.heroText}>{t(statusSummary(data.status))}</p>
        <p className={styles.heroDetail}>
          {t(statusDetail(data.status), {
            date: data.next_eligible_session,
            label: data.holdout.label,
          })}
        </p>
      </div>
      <div className={styles.heroNext}>
        <span className={styles.heroNextLabel}>{t('Próxima sesión elegible')}</span>
        <span className={styles.heroNextDate}>{data.next_eligible_session}</span>
        <span className={styles.heroNextSub}>{t('Datos nuevos desde enero 2027')}</span>
      </div>
      <div className={styles.rail} role="list" aria-label={t('Ruta de datos')}>
        <div className={`${styles.railStop} ${styles.railDone}`} role="listitem">
          <span className={styles.railLabel}>
            <Icon name="check" size={12} /> {t('Desarrollo')}
          </span>
          <span className={styles.railDates}>
            {data.plan.development_start} → {data.plan.development_end}
          </span>
          <span className={styles.railState}>{t('W1-W6 usados')}</span>
        </div>
        <div className={`${styles.railStop} ${styles.railSealed}`} role="listitem">
          <span className={styles.railLabel}>
            <Icon name="lock" size={12} /> {t('Holdout {label}', { label: data.holdout.label })}
          </span>
          <span className={styles.railDates}>
            {data.holdout.start} → {data.holdout.end}
          </span>
          <span className={styles.railState}>
            {data.holdout.sealed ? t('Sellado, no se abre') : t('Abierto')}
          </span>
        </div>
        <div className={`${styles.railStop} ${styles.railNext}`} role="listitem">
          <span className={styles.railLabel}>
            <Icon name="database" size={12} /> {t('Datos nuevos')}
          </span>
          <span className={styles.railDates}>
            {t('Desde {date}', { date: data.next_eligible_session })}
          </span>
          <span className={styles.railState}>{t('Primera sesión elegible')}</span>
        </div>
      </div>
    </section>
  );
}

function SummaryCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { summary } = data;
  const source = summary.source
    ? `${summary.source.charAt(0).toUpperCase()}${summary.source.slice(1)}`
    : '—';
  const datasetLine = [summary.dataset, summary.bar_schema].filter(Boolean).join(' · ') || '—';
  const range =
    summary.range.start && summary.range.end
      ? `${summary.range.start} → ${summary.range.end}`
      : '—';
  const sessionsSub =
    summary.sessions.evaluated === null
      ? t('Sin sesiones')
      : t('{development} desarrollo · {holdout} holdout', {
          development: summary.sessions.development ?? '—',
          holdout: summary.sessions.holdout ?? '—',
        });
  const rowsByRoot = Object.entries(summary.rows.by_root);
  const rowsSub = rowsByRoot.length
    ? rowsByRoot.map(([root, count]) => `${root} ${num(count, 0)}`).join(' · ')
    : t('Sin filas');
  return (
    <Card title={t('Resumen del dataset')} sub={t('Lo que dejó el pipeline de Databento.')}>
      <div className={styles.stats}>
        <Stat label={t('Fuente')} value={source} sub={datasetLine} />
        <Stat label={t('Rango')} value={range} sub={t('Fechas en ET')} mono />
        <Stat
          label={t('Sesiones')}
          value={summary.sessions.evaluated === null ? '—' : num(summary.sessions.evaluated, 0)}
          sub={sessionsSub}
        />
        <Stat
          label={t('Filas')}
          value={summary.rows.total === null ? '—' : num(summary.rows.total, 0)}
          sub={rowsSub}
        />
      </div>
      <dl className={styles.extraFacts}>
        <div>
          <dt>{t('Contratos')}</dt>
          <dd>
            {summary.contracts.found ?? '—'} / {summary.contracts.expected ?? '—'}
          </dd>
        </div>
        <div>
          <dt>{t('Rellenos')}</dt>
          <dd>
            {summary.fills.count ?? '—'}
            {summary.fills.proportion ? ` · ${summary.fills.proportion}` : ''}
          </dd>
        </div>
        <div>
          <dt>{t('Símbolos')}</dt>
          <dd>{summary.symbols.length ? summary.symbols.join(' · ') : '—'}</dd>
        </div>
        <div>
          <dt>{t('Sesiones de calendario')}</dt>
          <dd>{summary.sessions.calendar ?? '—'}</dd>
        </div>
        <div>
          <dt>{t('Rolls')}</dt>
          <dd>{summary.sessions.roll_sessions ?? '—'}</dd>
        </div>
        <div>
          <dt>{t('Cierres anticipados')}</dt>
          <dd>{summary.sessions.early_closes ?? '—'}</dd>
        </div>
      </dl>
    </Card>
  );
}

function QaCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { qa } = data;
  const tone = qaTone(qa.status);
  return (
    <Card
      title={t('QA contra segunda fuente')}
      sub={t('Puertas QA1-QA9 del pipeline.')}
      actions={<Pill tone={tone}>{t(qaLabel(qa.status))}</Pill>}
    >
      <div className={styles.checkHead}>
        <Lamp tone={tone} />
        <div>
          <div className={styles.checkTitle}>{t(qaLabel(qa.status))}</div>
          <div className={styles.checkSub}>
            {t('{passed} de {total} puertas pasan', {
              passed: qa.passed_gates,
              total: qa.gates.length,
            })}
            {qa.pending_gates > 0
              ? ` · ${t('{count} pendientes', { count: qa.pending_gates })}`
              : ''}
          </div>
        </div>
      </div>
      <div className={styles.gates} role="list" aria-label={t('Puertas de QA')}>
        {qa.gates.map((gate: DatasetQaGate) => (
          <GateChip
            key={gate.id}
            id={gate.id}
            state={gateState(gate.ok)}
            label={t(gateLabel(gate.ok))}
          />
        ))}
      </div>
      <dl className={styles.facts}>
        <div>
          <dt>{t('Sesiones de muestra')}</dt>
          <dd>{qa.sessions ?? '—'}</dd>
        </div>
        <div>
          <dt>{t('Filas comparadas')}</dt>
          <dd>{num(qa.bars_compared, 0)}</dd>
        </div>
        <div>
          <dt>{t('Discrepancias')}</dt>
          <dd>{qa.discrepancies}</dd>
        </div>
        <div>
          <dt>{t('Segunda fuente')}</dt>
          <dd>{qa.secondary_source ?? t('Sin segunda fuente')}</dd>
        </div>
      </dl>
      {qa.justification && <p className={styles.note}>{t(qa.justification)}</p>}
    </Card>
  );
}

function ValidatorCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { validator } = data;
  const tone = validatorTone(validator.ok);
  return (
    <Card
      title={t('Validador del CSV')}
      sub={t('Comprobaciones de csv_data sobre el archivo.')}
      actions={<Pill tone={tone}>{t(validatorLabel(validator.ok))}</Pill>}
    >
      <div className={styles.checkHead}>
        <Lamp tone={tone} />
        <div>
          <div className={styles.checkTitle}>{t(validatorLabel(validator.ok))}</div>
          <div className={styles.checkSub}>
            {validator.aligned === true
              ? t('Series alineadas')
              : validator.aligned === false
                ? t('Series desalineadas')
                : t('Sin informe del validador')}
          </div>
        </div>
      </div>
      <dl className={styles.facts}>
        <div>
          <dt>{t('Filas comunes')}</dt>
          <dd>{num(validator.common_bars, 0)}</dd>
        </div>
        <div>
          <dt>{t('Sesiones')}</dt>
          <dd>
            {validator.sessions ?? '—'} / {validator.all_sessions ?? '—'}
          </dd>
        </div>
        <div>
          <dt>{t('Sesiones inválidas')}</dt>
          <dd>{validator.invalid_sessions ?? '—'}</dd>
        </div>
        <div>
          <dt>{t('Sesiones faltantes')}</dt>
          <dd>{validator.missing_sessions ?? '—'}</dd>
        </div>
        <div>
          <dt>{t('Errores')}</dt>
          <dd>{validator.errors.length}</dd>
        </div>
        <div>
          <dt>{t('Avisos')}</dt>
          <dd>{validator.warnings.length}</dd>
        </div>
      </dl>
      {validator.errors.length > 0 && (
        <ul className={styles.errorList} aria-label={t('Errores del validador')}>
          {validator.errors.slice(0, 3).map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function ProvenanceCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { provenance } = data;
  return (
    <Card title={t('Procedencia')} sub={t('Parámetros de la petición y hashes del pipeline.')}>
      {provenance.queries.length === 0 && provenance.hashes.length === 0 ? (
        <p className={styles.note}>{t('Sin manifiesto de procedencia.')}</p>
      ) : (
        <div className={styles.prov}>
          {provenance.queries.length > 0 && (
            <div>
              <h3 className={styles.subhead}>{t('Peticiones a Databento')}</h3>
              <div
                className="table-wrap"
                role="region"
                aria-label={t('Peticiones a Databento')}
                tabIndex={0}
              >
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">{t('Petición')}</th>
                      <th scope="col">{t('Dataset')}</th>
                      <th scope="col">{t('Esquema')}</th>
                      <th scope="col">stype_in</th>
                      <th scope="col">{t('Símbolos')}</th>
                      <th scope="col">{t('Desde')}</th>
                      <th scope="col">{t('Hasta')}</th>
                      <th scope="col">{t('Formato')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {provenance.queries.map((query) => (
                      <tr key={query.name}>
                        <td className="strong">{t(queryLabel(query.name))}</td>
                        <td className="mono">{query.dataset ?? '—'}</td>
                        <td className="mono">{query.schema_name ?? '—'}</td>
                        <td className="mono">{query.stype_in ?? '—'}</td>
                        <td className={`mono ${styles.wrapCell}`}>
                          {query.symbols.length ? query.symbols.join(', ') : '—'}
                        </td>
                        <td className="mono">{query.start ?? '—'}</td>
                        <td className="mono">{query.end ?? '—'}</td>
                        <td className="mono">
                          {query.encoding ?? '—'}
                          {query.compression ? ` · ${query.compression}` : ''}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
          {provenance.hashes.length > 0 && (
            <div>
              <h3 className={styles.subhead}>{t('Hashes')}</h3>
              <div className="table-wrap" role="region" aria-label={t('Hashes')} tabIndex={0}>
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">{t('Archivo')}</th>
                      <th scope="col">SHA-256</th>
                    </tr>
                  </thead>
                  <tbody>
                    {provenance.hashes.map((item) => (
                      <tr key={item.label}>
                        <td className="strong">{t(hashLabel(item.label))}</td>
                        <td className={`mono ${styles.hashCell}`}>{item.value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
          <dl className={styles.metaGrid}>
            <div>
              <dt>{t('Snapshot')}</dt>
              <dd title={provenance.snapshot_id ?? undefined}>
                {shortHash(provenance.snapshot_id, 16, 6)}
              </dd>
            </div>
            <div>
              <dt>{t('Creado')}</dt>
              <dd>{provenance.created_at_utc ?? '—'}</dd>
            </div>
            <div>
              <dt>{t('Pipeline')}</dt>
              <dd>
                {provenance.pipeline_version ?? '—'} · spec{' '}
                {provenance.pipeline_spec_version ?? '—'}
              </dd>
            </div>
            <div>
              <dt>{t('Cliente Databento')}</dt>
              <dd>{provenance.databento_client ?? '—'}</dd>
            </div>
          </dl>
          {provenance.acceptance.length > 0 && (
            <div>
              <h3 className={styles.subhead}>{t('Puertas de aceptación')}</h3>
              <div className={styles.gates} role="list" aria-label={t('Puertas de aceptación')}>
                {provenance.acceptance.map((gate: DatasetAcceptanceGate) => (
                  <GateChip
                    key={gate.id}
                    id={gate.id}
                    state={acceptanceState(gate)}
                    label={t(acceptanceLabel(gate))}
                    title={gate.status ?? undefined}
                  />
                ))}
              </div>
            </div>
          )}
          {provenance.warnings.length > 0 && (
            <p className={styles.note}>
              {t('Avisos del manifiesto: {list}', { list: provenance.warnings.join(', ') })}
            </p>
          )}
        </div>
      )}
    </Card>
  );
}

function FilesCard({ files }: { files: DatasetFileStatus[] }) {
  const { t } = useI18n();
  return (
    <Card title={t('Archivos')} sub={t('Los cuatro archivos que lee esta página.')}>
      <ul className={styles.fileList}>
        {files.map((file) => {
          const state = fileState(file);
          const icon: IconName = state === 'ready' ? 'check' : state === 'error' ? 'alert' : 'clock';
          return (
            <li key={file.key} className={styles.fileRow}>
              <span
                className={`${styles.fileIcon} ${styles[`fileIcon_${state}`]}`}
                aria-hidden="true"
              >
                <Icon name={icon} size={13} />
              </span>
              <div className={styles.fileMain}>
                <span className={styles.fileName}>{t(fileLabel(file.key))}</span>
                <span className={styles.filePath}>{file.path}</span>
                {file.error && <span className={styles.fileError}>{file.error}</span>}
              </div>
              <span className={styles.fileMeta}>
                <span className={`${styles.fileState} ${styles[`fileState_${state}`]}`}>
                  {t(fileStateLabel(file))}
                </span>
                <span className={styles.fileBytes}>{formatBytes(file.bytes)}</span>
              </span>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

function HoldoutCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { holdout } = data;
  return (
    <Card
      title={t('Holdout {label}', { label: holdout.label })}
      actions={
        <Pill tone="warn" dot>
          {holdout.sealed ? t('Sellado') : t('Abierto')}
        </Pill>
      }
    >
      <div className={styles.holdout}>
        <div className={styles.holdoutSeal} aria-hidden="true">
          <Icon name="lock" size={22} />
        </div>
        <div className={styles.holdoutMain}>
          <span className={styles.holdoutRange}>
            {holdout.start} → {holdout.end}
          </span>
          <p className={styles.holdoutText}>
            {t('No se abre. El holdout se ejecuta una sola vez cuando el desarrollo pase todas las puertas.')}
          </p>
        </div>
      </div>
      <div className={styles.holdoutNext}>
        <span className={styles.holdoutNextLabel}>{t('Próxima sesión elegible')}</span>
        <span className={styles.holdoutNextDate}>{data.next_eligible_session}</span>
      </div>
    </Card>
  );
}

function PlanCard({ data }: { data: DatasetStatus }) {
  const { t } = useI18n();
  const { plan } = data;
  return (
    <Card
      title={t('Qué espera esta página')}
      sub={t('El dataset nuevo sale de Databento Historical.')}
    >
      <dl className={styles.planGrid}>
        <div>
          <dt>{t('Fuente')}</dt>
          <dd>
            {plan.provider} · {plan.dataset}
          </dd>
        </div>
        <div>
          <dt>{t('Esquema')}</dt>
          <dd>
            {plan.bar_schema} + {plan.definition_schema}
          </dd>
        </div>
        <div>
          <dt>{t('Símbolos')}</dt>
          <dd>{plan.symbols.join(' · ')}</dd>
        </div>
        <div>
          <dt>{t('Primera sesión')}</dt>
          <dd>{data.next_eligible_session}</dd>
        </div>
      </dl>
      <p className={styles.note}>
        {t('Cuando el pipeline termine, aquí verás la fuente, el rango, las sesiones, las filas, la QA, el validador, la procedencia y el sello del holdout.')}
      </p>
    </Card>
  );
}

export default function DatosPage() {
  const { lang, t } = useI18n();
  const [data, setData] = useState<DatasetStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<UiMessage | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .datasetStatus()
      .then((res) => {
        if (!alive) return;
        setData(res);
        setError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setError(uiServer(err?.message, 'No se pudo cargar el estado de los datos'));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [reload]);

  return (
    <div className={styles.page}>
      <div className="page-head">
        <div>
          <h1 className="page-title">{t('Datos')}</h1>
          <p className="page-sub">{t('Estado del dataset nuevo de Databento. Solo lectura.')}</p>
        </div>
        <div className="page-actions">
          <Pill tone="muted">{t('Solo lectura')}</Pill>
          <button
            type="button"
            className="btn"
            onClick={() => setReload((value) => value + 1)}
            disabled={loading}
          >
            <Icon name="refresh" size={13} /> {loading ? t('Actualizando…') : t('Actualizar')}
          </button>
        </div>
      </div>

      {loading && !data ? (
        <Card title={t('Cargando datos…')}>
          <SkeletonRows rows={4} label={t('Cargando datos…')} />
        </Card>
      ) : !data ? (
        <Card>
          <Empty
            title={t('No se pudo cargar el estado de los datos')}
            text={renderUiMessage(
              error ?? uiServer(null, 'No se pudo cargar el estado de los datos'),
              lang,
              t,
            )}
            icon="alert"
            action={
              <button type="button" className="btn" onClick={() => setReload((value) => value + 1)}>
                <Icon name="refresh" size={13} /> {t('Reintentar')}
              </button>
            }
          />
        </Card>
      ) : (
        <>
          {error && (
            <div className="banner warn" role="alert">
              <Icon name="alert" size={15} />
              <div style={{ flex: 1 }}>{renderUiMessage(error, lang, t)}</div>
              <button type="button" className="btn sm" onClick={() => setReload((value) => value + 1)}>
                {t('Reintentar')}
              </button>
            </div>
          )}
          <Hero data={data} />
          {data.status === 'empty' ? (
            <div className={styles.layout}>
              <div className={styles.mainCol}>
                <PlanCard data={data} />
                <FilesCard files={data.files} />
              </div>
              <div className={styles.sideCol}>
                <HoldoutCard data={data} />
              </div>
            </div>
          ) : (
            <div className={styles.layout}>
              <div className={styles.mainCol}>
                <SummaryCard data={data} />
                <div className={styles.checks}>
                  <QaCard data={data} />
                  <ValidatorCard data={data} />
                </div>
                <ProvenanceCard data={data} />
              </div>
              <div className={styles.sideCol}>
                <FilesCard files={data.files} />
                <HoldoutCard data={data} />
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
