const LOCALE = 'fr-FR';

export const formatNumber = (value: number) => value.toLocaleString(LOCALE);

export const formatEuro = (value: number) =>
  value.toLocaleString(LOCALE, { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });

export const formatEuroCompact = (value: number) =>
  value.toLocaleString(LOCALE, { style: 'currency', currency: 'EUR', notation: 'compact', maximumFractionDigits: 1 });

// BTC : garder les décimales
export const formatMoney = (value: number, currency: string) =>
  value.toLocaleString(LOCALE, { style: 'currency', currency, ...(currency === 'BTC' && { maximumFractionDigits: 6 }) });

export const formatDateTime = (iso: string) =>
  new Date(iso).toLocaleString(LOCALE, { dateStyle: 'short', timeStyle: 'short' });
