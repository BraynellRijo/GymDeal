import type { ClientModule } from '../../shared/module.ts';
import { HomePage } from './HomePage.tsx';

export const homeModule: ClientModule = {
  routes: [{ path: '/', element: <HomePage /> }],
  nav: [{ to: '/', label: 'Inicio', icon: 'home' }],
};