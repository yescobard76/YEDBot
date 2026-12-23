import React, { useId, useRef, useState } from 'react';
import { Icon } from '../icons';
import { useI18n } from '../i18n';
import { usePriceAlerts } from '../priceAlerts';
import { PriceAlertDirection, formatAlertPrice, parseAlertPrice } from '../priceAlertLogic';
import { num } from '../utils';
import { Card, Pill } from './ui';
import styles from './PriceAlertsCard.module.css';

const PRICE_ERROR = 'Escribe un precio mayor que 0.';

export default function PriceAlertsCard() {
  const { t } = useI18n();
  const { alerts, price, addAlert, removeAlert, rearmAlert } = usePriceAlerts();
  const uid = useId();
  const priceRef = useRef<HTMLInputElement>(null);
  const [direction, setDirection] = useState<PriceAlertDirection>('above');
  const [priceInput, setPriceInput] = useState('');
  const [note, setNote] = useState('');
  const [error, setError] = useState<string | null>(null);

  const ids = {
    direction: `price-alert-dir-${uid}`,
    price: `price-alert-price-${uid}`,
    note: `price-alert-note-${uid}`,
    error: `price-alert-error-${uid}`,
  };

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    const value = parseAlertPrice(priceInput);
    if (value === null || !addAlert({ direction, price: value, note })) {
      setError(PRICE_ERROR);
      priceRef.current?.focus();
      return;
    }
    setError(null);
    setPriceInput('');
    setNote('');
  };

  return (
    <Card
      title={
        <>
          <Icon name="bell" size={14} /> {t('Alertas de precio')}
        </>
      }
      sub={t('Avisa cuando el NQ llegue a un precio. Se guardan en este navegador.')}
      actions={
        price !== null ? (
          <span className="chip mono" title={t('Precio actual')}>
            NQ {num(price, 2)}
          </span>
        ) : undefined
      }
      className={styles.card}
    >
      <form className={styles.form} onSubmit={submit} noValidate>
        <div className={styles.row}>
          <div className="field">
            <span className={styles.label} id={ids.direction}>
              {t('Dirección')}
            </span>
            <div className="segmented" role="group" aria-labelledby={ids.direction}>
              <button
                type="button"
                className={`seg-btn ${direction === 'above' ? 'active' : ''}`}
                aria-pressed={direction === 'above'}
                onClick={() => setDirection('above')}
              >
                <Icon name="arrowUp" size={12} /> {t('Sube')}
              </button>
              <button
                type="button"
                className={`seg-btn ${direction === 'below' ? 'active' : ''}`}
                aria-pressed={direction === 'below'}
                onClick={() => setDirection('below')}
              >
                <Icon name="arrowDown" size={12} /> {t('Baja')}
              </button>
            </div>
          </div>
          <div className="field">
            <label htmlFor={ids.price}>{t('Precio')}</label>
            <input
              ref={priceRef}
              id={ids.price}
              className="input"
              type="number"
              inputMode="decimal"
              min="0"
              step="0.25"
              placeholder="21500"
              value={priceInput}
              onChange={(event) => {
                setPriceInput(event.target.value);
                if (error) setError(null);
              }}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? ids.error : undefined}
            />
          </div>
        </div>
        <div className="field">
          <label htmlFor={ids.note}>{t('Nota (opcional)')}</label>
          <input
            id={ids.note}
            className="input"
            type="text"
            maxLength={120}
            placeholder={t('Ej.: rompe el máximo de la mañana')}
            value={note}
            onChange={(event) => setNote(event.target.value)}
          />
        </div>
        {error && (
          <div className={`banner danger ${styles.message}`} role="alert" id={ids.error}>
            <Icon name="alert" size={14} />
            <div>{t(error)}</div>
          </div>
        )}
        <button type="submit" className={`btn primary ${styles.submit}`}>
          <Icon name="plus" size={13} /> {t('Agregar alerta')}
        </button>
      </form>

      {alerts.length ? (
        <ul className={styles.list} aria-label={t('Alertas de precio guardadas')}>
          {alerts.map((alert) => {
            const hit = alert.triggeredAt !== null;
            const priceText = formatAlertPrice(alert.price);
            const dirLabel = alert.direction === 'above' ? t('Sube') : t('Baja');
            return (
              <li key={alert.id} className={`${styles.item} ${hit ? styles.hit : ''}`}>
                <span
                  className={`${styles.arrow} ${alert.direction === 'above' ? styles.up : styles.down}`}
                  aria-hidden="true"
                >
                  <Icon name={alert.direction === 'above' ? 'arrowUp' : 'arrowDown'} size={13} />
                </span>
                <div className={styles.copy}>
                  <div className={styles.headline}>
                    <span className={`mono ${styles.level}`}>{priceText}</span>
                    <span className={styles.dirText}>{dirLabel}</span>
                    {hit && <Pill tone="warn">{t('Tocada')}</Pill>}
                  </div>
                  {alert.note && <span className={styles.note}>{alert.note}</span>}
                  {hit && (
                    <button
                      type="button"
                      className={`btn ghost sm ${styles.rearm}`}
                      onClick={() => rearmAlert(alert.id)}
                      aria-label={t('Reactivar alerta de {price}', { price: priceText })}
                    >
                      <Icon name="refresh" size={12} /> {t('Reactivar')}
                    </button>
                  )}
                </div>
                <button
                  type="button"
                  className="btn ghost icon"
                  onClick={() => removeAlert(alert.id)}
                  aria-label={t('Eliminar alerta de {price}', { price: priceText })}
                  title={t('Eliminar')}
                >
                  <Icon name="close" size={13} />
                </button>
              </li>
            );
          })}
        </ul>
      ) : (
        <div className={styles.empty}>
          <Icon name="bell" size={15} />
          <span>{t('Todavía no tienes alertas de precio.')}</span>
        </div>
      )}

      <div className="basic-note">
        <Icon name="bell" size={13} />
        <span>{t('Avisa en pantalla, con notificación del navegador y con sonido.')}</span>
      </div>
    </Card>
  );
}
