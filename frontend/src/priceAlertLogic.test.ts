import { describe, expect, it } from 'vitest';
import {
  PRICE_ALERTS_STORAGE_KEY,
  PRICE_ALERT_NOTE_MAX,
  PriceAlert,
  createPriceAlert,
  evaluatePriceAlerts,
  formatAlertPrice,
  isPriceAlertMet,
  parseAlertPrice,
  priceAlertMessage,
  priceAlertToTradeAlert,
  readPriceAlerts,
  rearmPriceAlert,
  removePriceAlert,
  writePriceAlerts,
} from './priceAlertLogic';

function makeAlert(overrides: Partial<PriceAlert> = {}): PriceAlert {
  return {
    id: 'a1',
    direction: 'above',
    price: 21_500,
    note: '',
    createdAt: 1_000,
    triggeredAt: null,
    pendingReset: false,
    ...overrides,
  };
}

function memoryStorage(initial: Record<string, string> = {}) {
  const store = new Map(Object.entries(initial));
  return {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => {
      store.set(key, value);
    },
    store,
  };
}

describe('parseAlertPrice', () => {
  it('accepts positive numbers, including decimals', () => {
    expect(parseAlertPrice('21500')).toBe(21_500);
    expect(parseAlertPrice(' 21500.5 ')).toBe(21_500.5);
    expect(parseAlertPrice('0.25')).toBe(0.25);
  });

  it('rejects empty, zero, negative and non-numeric input', () => {
    expect(parseAlertPrice('')).toBeNull();
    expect(parseAlertPrice('   ')).toBeNull();
    expect(parseAlertPrice('0')).toBeNull();
    expect(parseAlertPrice('-5')).toBeNull();
    expect(parseAlertPrice('abc')).toBeNull();
    expect(parseAlertPrice('Infinity')).toBeNull();
  });
});

describe('formatAlertPrice', () => {
  it('shows whole prices without decimals and decimals with two digits', () => {
    expect(formatAlertPrice(21_500)).toBe('21,500');
    expect(formatAlertPrice(21_500.5)).toBe('21,500.50');
  });
});

describe('createPriceAlert', () => {
  it('creates an armed alert with a trimmed note', () => {
    const created = createPriceAlert({ direction: 'above', price: 21_500, note: '  rompe máximo  ' }, 5_000, 'id-1');
    expect(created).toEqual({
      id: 'id-1',
      direction: 'above',
      price: 21_500,
      note: 'rompe máximo',
      createdAt: 5_000,
      triggeredAt: null,
      pendingReset: false,
    });
  });

  it('generates unique ids when none is passed', () => {
    const first = createPriceAlert({ direction: 'below', price: 20_000 }, 5_000);
    const second = createPriceAlert({ direction: 'below', price: 20_000 }, 5_000);
    expect(first?.id).toBeTruthy();
    expect(second?.id).toBeTruthy();
    expect(first?.id).not.toBe(second?.id);
  });

  it('truncates long notes', () => {
    const created = createPriceAlert({ direction: 'above', price: 1, note: 'x'.repeat(500) }, 1, 'id');
    expect(created?.note).toHaveLength(PRICE_ALERT_NOTE_MAX);
  });

  it('rejects invalid prices and directions', () => {
    expect(createPriceAlert({ direction: 'above', price: 0 })).toBeNull();
    expect(createPriceAlert({ direction: 'above', price: -1 })).toBeNull();
    expect(createPriceAlert({ direction: 'above', price: Number.NaN })).toBeNull();
    expect(createPriceAlert({ direction: 'sideways' as never, price: 100 })).toBeNull();
  });
});

describe('isPriceAlertMet', () => {
  it('checks up alerts at or above the level', () => {
    const up = makeAlert({ direction: 'above', price: 21_500 });
    expect(isPriceAlertMet(up, 21_499.75)).toBe(false);
    expect(isPriceAlertMet(up, 21_500)).toBe(true);
    expect(isPriceAlertMet(up, 21_600)).toBe(true);
  });

  it('checks down alerts at or below the level', () => {
    const down = makeAlert({ direction: 'below', price: 21_500 });
    expect(isPriceAlertMet(down, 21_500.25)).toBe(false);
    expect(isPriceAlertMet(down, 21_500)).toBe(true);
    expect(isPriceAlertMet(down, 21_400)).toBe(true);
  });

  it('ignores invalid prices', () => {
    const up = makeAlert();
    expect(isPriceAlertMet(up, 0)).toBe(false);
    expect(isPriceAlertMet(up, Number.NaN)).toBe(false);
  });
});

describe('evaluatePriceAlerts', () => {
  it('triggers an up alert when the price reaches the level', () => {
    const alerts = [makeAlert({ id: 'up', direction: 'above', price: 21_500 })];
    const below = evaluatePriceAlerts(alerts, 21_499, 10_000);
    expect(below.triggered).toEqual([]);
    expect(below.alerts).toBe(alerts);

    const hit = evaluatePriceAlerts(alerts, 21_500, 10_000);
    expect(hit.triggered).toHaveLength(1);
    expect(hit.triggered[0].id).toBe('up');
    expect(hit.triggered[0].triggeredAt).toBe(10_000);
    expect(hit.alerts[0].triggeredAt).toBe(10_000);
  });

  it('triggers a down alert when the price reaches the level', () => {
    const alerts = [makeAlert({ id: 'down', direction: 'below', price: 20_000 })];
    expect(evaluatePriceAlerts(alerts, 20_001, 10_000).triggered).toEqual([]);

    const hit = evaluatePriceAlerts(alerts, 19_990, 10_000);
    expect(hit.triggered).toHaveLength(1);
    expect(hit.triggered[0].id).toBe('down');
    expect(hit.alerts[0].triggeredAt).toBe(10_000);
  });

  it('does not trigger the same alert twice', () => {
    const alerts = [makeAlert({ triggeredAt: 9_000 })];
    const result = evaluatePriceAlerts(alerts, 22_000, 10_000);
    expect(result.triggered).toEqual([]);
    expect(result.alerts).toBe(alerts);
  });

  it('triggers several alerts in one update and leaves the others armed', () => {
    const alerts = [
      makeAlert({ id: 'up', direction: 'above', price: 21_500 }),
      makeAlert({ id: 'down', direction: 'below', price: 20_000 }),
      makeAlert({ id: 'far', direction: 'above', price: 22_000 }),
    ];
    const result = evaluatePriceAlerts(alerts, 21_600, 10_000);
    expect(result.triggered.map((item) => item.id)).toEqual(['up']);
    expect(result.alerts.map((item) => item.triggeredAt)).toEqual([10_000, null, null]);
  });

  it('ignores invalid prices', () => {
    const alerts = [makeAlert()];
    expect(evaluatePriceAlerts(alerts, 0, 10_000)).toEqual({ alerts, triggered: [] });
    expect(evaluatePriceAlerts(alerts, Number.NaN, 10_000)).toEqual({ alerts, triggered: [] });
  });

  it('waits for the price to reset after re-arming while the level is still met', () => {
    const rearmed = [makeAlert({ pendingReset: true })];
    const stillHigh = evaluatePriceAlerts(rearmed, 21_600, 10_000);
    expect(stillHigh.triggered).toEqual([]);
    expect(stillHigh.alerts[0].pendingReset).toBe(true);

    const reset = evaluatePriceAlerts(rearmed, 21_400, 10_100);
    expect(reset.triggered).toEqual([]);
    expect(reset.alerts[0].pendingReset).toBe(false);

    const hit = evaluatePriceAlerts(reset.alerts, 21_500, 10_200);
    expect(hit.triggered).toHaveLength(1);
    expect(hit.alerts[0].triggeredAt).toBe(10_200);
  });
});

describe('rearmPriceAlert', () => {
  it('clears triggeredAt and allows the alert to fire again', () => {
    const alerts = [makeAlert({ triggeredAt: 9_000 })];
    const rearmed = rearmPriceAlert(alerts, 'a1', 21_400);
    expect(rearmed[0].triggeredAt).toBeNull();
    expect(rearmed[0].pendingReset).toBe(false);

    const hit = evaluatePriceAlerts(rearmed, 21_500, 10_000);
    expect(hit.triggered).toHaveLength(1);
  });

  it('waits for a reset when the price still meets the level', () => {
    const alerts = [makeAlert({ triggeredAt: 9_000 })];
    const rearmed = rearmPriceAlert(alerts, 'a1', 21_600);
    expect(rearmed[0].triggeredAt).toBeNull();
    expect(rearmed[0].pendingReset).toBe(true);
  });

  it('leaves other alerts untouched and ignores unknown ids', () => {
    const alerts = [makeAlert({ id: 'a1', triggeredAt: 9_000 }), makeAlert({ id: 'a2', triggeredAt: 8_000 })];
    const rearmed = rearmPriceAlert(alerts, 'a1', 21_000);
    expect(rearmed[0].triggeredAt).toBeNull();
    expect(rearmed[1]).toBe(alerts[1]);
    expect(rearmPriceAlert(alerts, 'missing', 21_000)).toEqual(alerts);
  });
});

describe('removePriceAlert', () => {
  it('removes the alert by id', () => {
    const alerts = [makeAlert({ id: 'a1' }), makeAlert({ id: 'a2' })];
    expect(removePriceAlert(alerts, 'a1').map((item) => item.id)).toEqual(['a2']);
  });

  it('returns the same array when the id is not present', () => {
    const alerts = [makeAlert()];
    expect(removePriceAlert(alerts, 'missing')).toBe(alerts);
  });
});

describe('price alert storage', () => {
  it('round-trips alerts through localStorage', () => {
    const storage = memoryStorage();
    const alerts = [
      makeAlert({ id: 'a1', note: 'máximo de la mañana' }),
      makeAlert({ id: 'a2', direction: 'below', price: 20_000, triggeredAt: 9_000, pendingReset: true }),
    ];
    writePriceAlerts(alerts, storage);
    expect(storage.store.has(PRICE_ALERTS_STORAGE_KEY)).toBe(true);
    expect(readPriceAlerts(storage)).toEqual(alerts);
  });

  it('returns an empty list when there is nothing or the JSON is broken', () => {
    expect(readPriceAlerts(memoryStorage())).toEqual([]);
    expect(readPriceAlerts(memoryStorage({ [PRICE_ALERTS_STORAGE_KEY]: '{broken' }))).toEqual([]);
    expect(readPriceAlerts(memoryStorage({ [PRICE_ALERTS_STORAGE_KEY]: '{"a":1}' }))).toEqual([]);
  });

  it('drops invalid entries and fixes missing fields', () => {
    const raw = JSON.stringify([
      null,
      'nope',
      { id: '', direction: 'above', price: 100 },
      { id: 'bad-dir', direction: 'up', price: 100 },
      { id: 'bad-price', direction: 'above', price: 0 },
      { id: 'ok', direction: 'below', price: '20000', note: '  nota  ' },
      { id: 'long', direction: 'above', price: 100, note: 'y'.repeat(400), triggeredAt: 'nope' },
    ]);
    const alerts = readPriceAlerts(memoryStorage({ [PRICE_ALERTS_STORAGE_KEY]: raw }));
    expect(alerts.map((item) => item.id)).toEqual(['ok', 'long']);
    expect(alerts[0]).toMatchObject({ direction: 'below', price: 20_000, note: 'nota', triggeredAt: null, pendingReset: false });
    expect(alerts[1].note).toHaveLength(PRICE_ALERT_NOTE_MAX);
    expect(alerts[1].triggeredAt).toBeNull();
  });

  it('survives storage errors', () => {
    const broken = {
      getItem: () => {
        throw new Error('blocked');
      },
      setItem: () => {
        throw new Error('blocked');
      },
    };
    expect(readPriceAlerts(broken)).toEqual([]);
    expect(() => writePriceAlerts([makeAlert()], broken)).not.toThrow();
  });
});

describe('price alert messages', () => {
  it('builds the Spanish message for up and down alerts', () => {
    expect(priceAlertMessage(makeAlert({ direction: 'above', price: 21_500 }))).toBe(
      'NQ llegó a 21,500 (alerta de subida)',
    );
    expect(priceAlertMessage(makeAlert({ direction: 'below', price: 20_000 }))).toBe(
      'NQ llegó a 20,000 (alerta de bajada)',
    );
  });

  it('appends the note and formats decimal prices', () => {
    expect(priceAlertMessage(makeAlert({ price: 21_500.5, note: 'máximo' }))).toBe(
      'NQ llegó a 21,500.50 (alerta de subida) · máximo',
    );
  });

  it('translates the message to English', () => {
    expect(priceAlertMessage(makeAlert({ direction: 'above', price: 21_500 }), 'en')).toBe(
      'NQ reached 21,500 (up alert)',
    );
    expect(priceAlertMessage(makeAlert({ direction: 'below', price: 20_000, note: 'low' }), 'en')).toBe(
      'NQ reached 20,000 (down alert) · low',
    );
  });

  it('builds a price TradeAlert for the existing alert system', () => {
    const alert = makeAlert({ triggeredAt: 2_000, note: 'máximo' });
    expect(priceAlertToTradeAlert(alert)).toEqual({
      id: 'price:a1:2000',
      kind: 'price',
      tone: 'info',
      title: 'Alerta de precio',
      body: 'NQ llegó a 21,500 (alerta de subida) · máximo',
      sound: 'alert',
      ts: 2_000,
    });
    expect(priceAlertToTradeAlert(alert, 'en').title).toBe('Price alert');
  });
});
