import type { ClientModule } from '../../shared/module.ts';
import { AccessPage } from './AccessPage.tsx';
import { PaymentPage } from './PaymentPage.tsx';

export const paymentsModule: ClientModule = {
  routes: [
    { path: '/pagos', element: <PaymentPage /> },
    { path: '/acceso', element: <AccessPage /> },
  ],
  nav: [
    { to: '/pagos', label: 'Pagos', icon: 'plus' },
    { to: '/acceso', label: 'Vigencia de acceso', icon: 'check' },
  ],
};
