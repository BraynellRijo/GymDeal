import type { ClientModule } from '../../shared/module.ts';
import { StaffPage } from './StaffPage.tsx';
import { LoginPage } from './LoginPage.tsx';
import { RegisterPage } from './RegisterPage.tsx';
import { VerifyEmailPage } from './VerifyEmailPage.tsx';

export const identityModule: ClientModule = {
  routes: [{ path: '/personal', element: <StaffPage /> }],
  nav: [{ to: '/personal', label: 'Personal', icon: 'users', roles: ['DUENO'] }],
  publicRoutes: [
    { path: '/login', element: <LoginPage /> },
    { path: '/registro', element: <RegisterPage /> },
  ],
  openRoutes: ['/verificar-correo', '/verificar'].map(path => ({ path, element: <VerifyEmailPage /> })),
};