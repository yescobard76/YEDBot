import React from 'react';
import { useI18n } from '../i18n';

export const LEGAL_DOC_URL = 'https://github.com/yescobard76/yedbot/blob/main/docs/LEGAL.md';

export default function LegalFooter() {
  const { t } = useI18n();
  return (
    <footer className="legal-footer" aria-label={t('Aviso legal')}>
      <span>
        {t('YEDBot es software, no un asesor financiero. Nada aquí es consejo financiero. Operar futuros puede hacerte perder mucho dinero. Los resultados simulados no son reales. Los resultados pasados no garantizan resultados futuros.')}
      </span>
      <a href={LEGAL_DOC_URL} target="_blank" rel="noopener">
        {t('Aviso legal completo (docs/LEGAL.md)')}
      </a>
    </footer>
  );
}
