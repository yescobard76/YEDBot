import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Icon } from '../icons';
import { navigateTo, type NavigationTarget } from '../navigation';
import { useUIMode } from '../mode';
import { useI18n } from '../i18n';
import { ShortcutsContent } from '../components/ShortcutsHelp';
import styles from './HelpPage.module.css';

export const HELP_GUIDE_URL = 'https://github.com/yescobard76/yedbot/blob/main/docs/GUIA_RAPIDA.md';

export function normalizeSearch(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

export function matchesSearch(query: string, fields: string[]): boolean {
  const normalized = normalizeSearch(query);
  if (!normalized) return true;
  const haystack = normalizeSearch(fields.join(' '));
  return normalized.split(' ').every((token) => haystack.includes(token));
}

interface HelpStep {
  id: string;
  title: string;
  text: string;
  action: string;
  target: NavigationTarget;
}

interface GlossaryEntry {
  id: string;
  term: string;
  definition: string;
}

interface FaqEntry {
  id: string;
  question: string;
  answer: string;
}

export default function HelpPage() {
  const { t } = useI18n();
  const { mode } = useUIMode();
  const [query, setQuery] = useState('');
  const [openFaq, setOpenFaq] = useState<Record<string, boolean>>({});
  const searchRef = useRef<HTMLInputElement>(null);

  const normalizedQuery = normalizeSearch(query);
  const searching = normalizedQuery.length > 0;

  const steps = useMemo<HelpStep[]>(
    () => [
      {
        id: 'datos',
        title: t('Elige tus datos'),
        text: t('En Configuración → Avanzado elige CSV histórico (datos reales) o Replay simulado (demo). Si usas CSV, escribe la ruta y pulsa Validar CSV antes de guardar. El bot no arranca con datos inventados.'),
        action: t('Elegir datos'),
        target: { page: 'configuracion', mode: 'avanzado', section: 'avanzado' },
      },
      {
        id: 'empezar',
        title: t('Pulsa Empezar'),
        text: t('En Inicio (modo Básico) pulsa Empezar. En modo Avanzado, usa el botón de iniciar de la barra superior. El bot no hace nada hasta que lo pulses.'),
        action: t('Ir a Inicio'),
        target: { page: 'inicio' },
      },
      {
        id: 'operaciones',
        title: t('Mira tus operaciones'),
        text: t('Cuando el bot abra o cierre una operación, la verás en Operaciones y en Historial. En modo Básico las filas están en lenguaje llano.'),
        action: t('Ver operaciones'),
        target: { page: 'operaciones' },
      },
      {
        id: 'grafico',
        title: t('Revisa el gráfico'),
        text: t('En modo Avanzado → Gráfico ves las velas de MNQ, el Opening Range, la divergencia SMT entre NQ y ES y los niveles de la operación. Puedes activar VWAP y ATR en la barra del gráfico.'),
        action: t('Abrir gráfico'),
        target: { page: 'grafico', mode: 'avanzado' },
      },
      {
        id: 'informe',
        title: t('Exporta tu informe'),
        text: t('En Historial (modo Avanzado) pulsa Exportar informe para descargar un HTML con estadísticas y operaciones, o Exportar CSV para la tabla en CSV.'),
        action: t('Ir a Historial'),
        target: { page: 'historial', mode: 'avanzado' },
      },
    ],
    [t],
  );

  const glossary = useMemo<GlossaryEntry[]>(
    () => [
      {
        id: 'orb',
        term: t('ORB'),
        definition: t('Opening Range Breakout. Mide el rango de la primera hora (09:00–10:00 ET) y busca una ruptura con confirmación.'),
      },
      {
        id: 'smt',
        term: t('SMT'),
        definition: t('Divergencia entre NQ y ES: cuando NQ hace un máximo o mínimo nuevo y ES no lo acompaña. Se usa como confirmación.'),
      },
      {
        id: 'r',
        term: t('R'),
        definition: t('Resultado medido en riesgo inicial. +2R = ganaste el doble de lo arriesgado; -1R = perdiste lo arriesgado.'),
      },
      {
        id: 'sl',
        term: t('SL'),
        definition: t('Stop loss. Precio donde se cierra la operación para limitar la pérdida.'),
      },
      {
        id: 'tp',
        term: t('TP'),
        definition: t('Take profit. Precio donde se cierra la operación para asegurar la ganancia.'),
      },
      {
        id: 'vwap',
        term: t('VWAP'),
        definition: t('Precio medio ponderado por volumen. Es una línea de referencia del gráfico.'),
      },
      {
        id: 'atr',
        term: t('ATR'),
        definition: t('Medida de cuánto se mueve el precio en promedio (volatilidad).'),
      },
      {
        id: 'drawdown',
        term: t('Drawdown'),
        definition: t('Caída desde el máximo de equidad hasta el mínimo posterior. Mide cuánto baja la curva.'),
      },
      {
        id: 'profit-factor',
        term: t('Profit factor'),
        definition: t('Ganancias totales divididas entre pérdidas totales. Mayor que 1 es positivo; menor que 1 es negativo.'),
      },
      {
        id: 'win-rate',
        term: t('Aciertos'),
        definition: t('Porcentaje de operaciones ganadoras.'),
      },
      {
        id: 'expectativa',
        term: t('Expectativa'),
        definition: t('Resultado medio esperado por operación.'),
      },
    ],
    [t],
  );

  const faq = useMemo<FaqEntry[]>(
    () => [
      {
        id: 'dinero-real',
        question: t('¿Es dinero real?'),
        answer: t('No. El bot arranca en modo simulado (paper trading): las operaciones se registran en la app, pero no se envía ninguna orden a un broker. El modo LIVE está bloqueado en este proyecto. Verás la etiqueta Paper Trading en la barra superior.'),
      },
      {
        id: 'perder',
        question: t('¿Puedo perder?'),
        answer: t('Sí. Operar futuros tiene riesgo y puedes perder dinero; incluso en simulación verás operaciones perdedoras. El bot limita el riesgo por operación (1% por defecto) y tiene un límite de pérdida diaria (3% por defecto), pero no elimina el riesgo. Los resultados simulados no prueban rentabilidad y los resultados pasados no garantizan resultados futuros. Esto es software, no asesoría financiera.'),
      },
      {
        id: 'csv',
        question: t('¿Cómo cargo mi CSV?'),
        answer: t('Ve a Configuración → Avanzado, elige CSV histórico, escribe la ruta del archivo y pulsa Guardar cambios. Antes puedes comprobarlo con Validar CSV en la misma pestaña. El CSV debe traer velas de 1 minuto de MNQ, NQ y ES con el formato de docs/CSV_DATOS.md; si no pasa la validación, el motor no arranca. También puedes validarlo desde la terminal con python -m server.market.csv_data ruta/al/archivo.csv.'),
      },
      {
        id: 'telefono',
        question: t('¿Cómo lo abro desde el teléfono?'),
        answer: t('Por defecto el servidor solo escucha en tu PC (127.0.0.1). Para abrirlo desde el teléfono: activa el login (YED_AUTH_TOKEN o usuario y clave), instala Tailscale en la PC y en el teléfono, y en la PC ejecuta tailscale serve --bg 8765. Abre la URL https://tu-pc.tu-tailnet.ts.net en el teléfono, inicia sesión y agrégala a la pantalla de inicio. No uses tailscale funnel ni abras el puerto 8765 en el router. También puedes usar Cloudflare Tunnel con Access. Pasos completos en docs/REMOTE.md y docs/SEGURIDAD.md.'),
      },
      {
        id: 'actualizar',
        question: t('¿Cómo se actualiza?'),
        answer: t('El panel revisa GitHub cada 10 minutos. Si hay una versión nueva, aparece arriba una franja con «Nueva versión disponible»; pulsa para ver los cambios y luego Actualizar. Se aplica con git pull --ff-only y después reinicia la app para usar la nueva versión. Si el motor está activo, hay una posición abierta o hay cambios locales sin guardar, la actualización se bloquea y te dice por qué.'),
      },
      {
        id: 'broker',
        question: t('¿Qué es el broker simulado?'),
        answer: t('Es un broker de prueba que vive en memoria, no usa credenciales y nunca envía órdenes reales. Sirve para probar la conexión y la reconciliación: al conectar, el bot compara sus posiciones y órdenes con las del broker y corrige las diferencias. Se conecta desde Operaciones (modo Básico) o Configuración → Avanzado, en la tarjeta Broker. Los brokers reales siguen bloqueados.'),
      },
      {
        id: 'notificaciones',
        question: t('¿Cómo activo las notificaciones?'),
        answer: t('Hay dos tipos. Para avisos en pantalla, notificación del navegador y sonido, pulsa la campana Alertas en la barra superior. Para avisos por Telegram o ntfy, ve a Configuración → Avanzado → Notificaciones, elige el proveedor, completa los datos, pulsa Guardar notificaciones y luego Probar. Los avisos salen al abrir o cerrar una operación, al detener el motor o si hay un error. El token se guarda solo en tu equipo.'),
      },
    ],
    [t],
  );

  const filteredGlossary = useMemo(
    () => glossary.filter((entry) => matchesSearch(normalizedQuery, [entry.term, entry.definition])),
    [glossary, normalizedQuery],
  );
  const filteredFaq = useMemo(
    () => faq.filter((entry) => matchesSearch(normalizedQuery, [entry.question, entry.answer])),
    [faq, normalizedQuery],
  );

  useEffect(() => {
    if (!searching) return;
    setOpenFaq((prev) => {
      let changed = false;
      const next = { ...prev };
      for (const entry of filteredFaq) {
        if (!next[entry.id]) {
          next[entry.id] = true;
          changed = true;
        }
      }
      return changed ? next : prev;
    });
  }, [searching, filteredFaq]);

  const totalCount = glossary.length + faq.length;
  const resultCount = filteredGlossary.length + filteredFaq.length;
  const noResults = searching && resultCount === 0;

  const clearSearch = () => {
    setQuery('');
    searchRef.current?.focus();
  };

  const toggleFaq = (id: string) => {
    setOpenFaq((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className={styles.page}>
      <div className="page-head">
        <div>
          <span className={styles.kicker}>{t('Centro de ayuda')}</span>
          <h1 className="page-title">{t('Ayuda')}</h1>
          <p className="page-sub">{t('Guía rápida para entender el bot sin salir de la app.')}</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn ghost" onClick={() => navigateTo({ page: 'inicio' })}>
            <Icon name="chevronLeft" size={13} /> {t('Volver al inicio')}
          </button>
          <a className={`btn primary ${styles.guideLink}`} href={HELP_GUIDE_URL} target="_blank" rel="noopener">
            <Icon name="external" size={13} /> {t('Ver la guía completa en GitHub')}
          </a>
        </div>
      </div>

      <div className={styles.callout}>
        <span className={styles.calloutIcon} aria-hidden="true">
          <Icon name="shield" size={16} />
        </span>
        <div>
          <strong>{t('El bot no hace nada hasta que pulses Empezar.')}</strong>{' '}
          {t('No hay dinero real: LIVE está bloqueado y todo se registra en modo simulado (paper trading).')}
        </div>
      </div>

      <div className={styles.searchCard} role="search" aria-label={t('Buscar en la ayuda')}>
        <div className={styles.searchField}>
          <span className={styles.searchIcon} aria-hidden="true">
            <Icon name="search" size={15} />
          </span>
          <label htmlFor="help-search" className="sr-only">
            {t('Buscar en la ayuda')}
          </label>
          <input
            ref={searchRef}
            id="help-search"
            type="search"
            className={`input ${styles.searchInput}`}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Escape' && query) {
                event.preventDefault();
                clearSearch();
              }
            }}
            placeholder={t('Buscar en el glosario y preguntas…')}
            autoComplete="off"
            spellCheck={false}
            aria-describedby="help-search-hint"
          />
        </div>
        <div className={styles.searchMeta}>
          <p
            id="help-search-hint"
            className={searching ? styles.resultStatus : styles.searchHint}
            role="status"
            aria-live="polite"
          >
            {searching
              ? noResults
                ? t('Sin resultados para «{query}». Prueba con otra palabra o mira la guía completa.', { query: query.trim() })
                : t('{shown} de {total} resultados', { shown: resultCount, total: totalCount })
              : t('Filtra el glosario y las preguntas frecuentes mientras escribes.')}
          </p>
          {query && (
            <button type="button" className="btn ghost sm" onClick={clearSearch}>
              {t('Limpiar búsqueda')}
            </button>
          )}
        </div>
      </div>

      <nav className={styles.quickNav} aria-label={t('Secciones de la ayuda')}>
        <a href="#help-empezar">{t('Empezar')}</a>
        <a href="#help-glosario">{t('Glosario')}</a>
        <a href="#help-faq">{t('Preguntas frecuentes')}</a>
        <a href="#help-atajos">{t('Atajos de teclado')}</a>
      </nav>

      <section id="help-empezar" className={styles.section} aria-labelledby="help-empezar-title">
        <div className={styles.sectionHead}>
          <div>
            <h2 id="help-empezar-title" className={styles.sectionTitle}>
              <Icon name="play" size={15} /> {t('Empezar')}
            </h2>
            <p className={styles.sectionSub}>{t('Cinco pasos para pasar de cero a ver tus primeras operaciones.')}</p>
          </div>
        </div>
        <ol className={styles.steps}>
          {steps.map((step, index) => (
            <li key={step.id} className={styles.step}>
              <div className={styles.stepTop}>
                <span className={styles.stepNumber} aria-hidden="true">
                  {index + 1}
                </span>
                <h3 className={styles.stepTitle}>{step.title}</h3>
              </div>
              <p className={styles.stepText}>{step.text}</p>
              <button type="button" className={`btn sm ${styles.stepAction}`} onClick={() => navigateTo(step.target)}>
                {step.action}
              </button>
            </li>
          ))}
        </ol>
      </section>

      <section id="help-glosario" className={styles.section} aria-labelledby="help-glosario-title">
        <div className={styles.sectionHead}>
          <div>
            <h2 id="help-glosario-title" className={styles.sectionTitle}>
              <Icon name="search" size={15} /> {t('Glosario')}
            </h2>
            <p className={styles.sectionSub}>{t('Palabras que aparecen en la app, explicadas en simple.')}</p>
          </div>
          <span className={styles.sectionCount}>
            {searching
              ? t('{shown} de {total}', { shown: filteredGlossary.length, total: glossary.length })
              : t('{count} términos', { count: glossary.length })}
          </span>
        </div>
        {filteredGlossary.length ? (
          <dl className={styles.glossary}>
            {filteredGlossary.map((entry) => (
              <div key={entry.id} className={styles.glossaryItem}>
                <dt className={styles.glossaryTerm}>{entry.term}</dt>
                <dd className={styles.glossaryDef}>{entry.definition}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className={styles.sectionEmpty}>{t('Ningún término coincide con tu búsqueda.')}</p>
        )}
      </section>

      <section id="help-faq" className={styles.section} aria-labelledby="help-faq-title">
        <div className={styles.sectionHead}>
          <div>
            <h2 id="help-faq-title" className={styles.sectionTitle}>
              <Icon name="help" size={15} /> {t('Preguntas frecuentes')}
            </h2>
            <p className={styles.sectionSub}>{t('Lo que más se pregunta al empezar.')}</p>
          </div>
          <span className={styles.sectionCount}>
            {searching
              ? t('{shown} de {total}', { shown: filteredFaq.length, total: faq.length })
              : t('{count} preguntas', { count: faq.length })}
          </span>
        </div>
        {filteredFaq.length ? (
          <div className={styles.faqList}>
            {filteredFaq.map((entry) => {
              const open = Boolean(openFaq[entry.id]);
              return (
                <div key={entry.id} className={styles.faqItem}>
                  <h3 className={styles.faqQuestion}>
                    <button
                      type="button"
                      id={`faq-btn-${entry.id}`}
                      className={styles.faqButton}
                      aria-expanded={open}
                      aria-controls={`faq-panel-${entry.id}`}
                      onClick={() => toggleFaq(entry.id)}
                    >
                      <span>{entry.question}</span>
                      <Icon name="chevronRight" size={14} className={styles.faqChevron} />
                    </button>
                  </h3>
                  <div
                    id={`faq-panel-${entry.id}`}
                    className={styles.faqAnswer}
                    role="region"
                    aria-labelledby={`faq-btn-${entry.id}`}
                    hidden={!open}
                  >
                    <p>{entry.answer}</p>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className={styles.sectionEmpty}>{t('Ninguna pregunta coincide con tu búsqueda.')}</p>
        )}
      </section>

      <section id="help-atajos" className={styles.section} aria-labelledby="help-atajos-title">
        <div className={styles.sectionHead}>
          <div>
            <h2 id="help-atajos-title" className={styles.sectionTitle}>
              <Icon name="help" size={15} /> {t('Atajos de teclado')}
            </h2>
          </div>
        </div>
        <div className={styles.shortcutsCard}>
          <ShortcutsContent mode={mode} headings />
        </div>
      </section>
    </div>
  );
}
