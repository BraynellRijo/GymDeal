import type { ClientModule } from '../../shared/module.ts';
import { LoginPage } from './LoginPage.tsx';
import { RegisterPage } from './RegisterPage.tsx';
import { VerifyEmailPage } from './VerifyEmailPage.tsx';

export const identityModule: ClientModule = {
  publicRoutes: [
    { path: '/login', element: <LoginPage /> },
    { path: '/registro', element: <RegisterPage /> },
  ],
  openRoutes: ['/verificar-correo', '/verificar'].map(path => ({ path, element: <VerifyEmailPage /> })),
};