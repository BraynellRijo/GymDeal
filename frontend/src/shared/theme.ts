export type Theme = 'light' | 'dark';
const KEY = 'gymdeal.theme';

const system = (): Theme => (window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
export const currentTheme = (): Theme => (localStorage.getItem(KEY) as Theme | null) ?? system();

export function applyTheme(t: Theme) {
  document.documentElement.dataset.theme = t;
}
export function initTheme() {
  applyTheme(currentTheme());
}
export function toggleTheme(): Theme {
  const next: Theme = currentTheme() === 'dark' ? 'light' : 'dark';
  localStorage.setItem(KEY, next);
  applyTheme(next);
  return next;
}