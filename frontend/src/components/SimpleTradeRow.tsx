import React from 'react';
import type { Trade } from '../types';
import { exitReasonLabel, moneySigned, num } from '../utils';
import { Lang, useI18n } from '../i18n';

const SHORT_DATE: Record<Lang, Intl.DateTimeFormat> = {
  es: new Intl.DateTimeFormat('es-ES', {
    day: '2-digit',
    month: 'short',
    timeZone: 'America/New_York',
  }),
  en: new Intl.DateTimeFormat('en-US', {
    day: '2-digit',
    month: 'short',
    timeZone: 'America/New_York',
  }),
};

const LONG_DATE: Record<Lang, Intl.DateTimeFormat> = {
  es: new Intl.DateTimeFormat('es-ES', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'America/New_York',
  }),
  en: new Intl.DateTimeFormat('en-US', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'America/New_York',
  }),
};

function SimpleTradeRow({ trade, withYear = false }: { trade: Trade; withYear?: boolean }) {
  const { lang, t } = useI18n();
  const date = (withYear ? LONG_DATE : SHORT_DATE)[lang];
  return (
    <div className="trade-row">
      <span className="trade-row-date">{date.format(new Date(trade.exit_ts * 1000))}</span>
      <span className={`pill direction ${trade.direction === 'long' ? 'success' : 'danger'}`}>
        {trade.direction === 'long' ? t('Compra') : t('Venta')}
      </span>
      <span className="trade-row-exit">
        {exitReasonLabel(trade.exit_reason, lang)}
        {trade.qty > 1 ? ` · ${t('{qty} contratos', { qty: trade.qty })}` : ''}
      </span>
      <span className="trade-row-pnl">
        <strong className={trade.pnl >= 0 ? 'pos' : 'neg'}>{moneySigned(trade.pnl)}</strong>
        <small>{num(trade.r_multiple)} R</small>
      </span>
    </div>
  );
}

export default React.memo(SimpleTradeRow);
