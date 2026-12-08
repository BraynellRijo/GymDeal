const date = new Intl.DateTimeFormat('es-DO', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'America/Santo_Domingo' });

export const formatDate = (iso: string | null) => (iso ? date.format(new Date(iso)).replace('.', '') : '—');

/** "Faltan 8 días", "Vence hoy", "6 días de atraso", "Sin pagos registrados". */
export function daysText(days: number | null): string {
  if (days === null) return 'Sin pagos registrados';
  if (days === 0) return 'Vence hoy';
  if (days === 1) return 'Vence mañana';
  if (days > 1) return `Faltan ${days} días`;
  return days === -1 ? 'Venció ayer' : `${-days} días de atraso`;
}