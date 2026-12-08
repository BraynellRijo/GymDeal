import { Navigate, Outlet, useLocation, useRoutes } from 'react-router-dom';
import { useAuth } from '../shared/auth.tsx';
import type { ClientModule } from '../shared/module.ts';
import { EmptyState } from '../shared/ui.tsx';
import { homeModule } from '../modules/home/index.tsx';
import { identityModule } from '../modules/identity/index.tsx';
import { membersModule } from '../modules/members/index.tsx';
import { paymentsModule } from '../modules/payments/index.tsx';
import { ChangePasswordPage } from '../modules/identity/ChangePasswordPage.tsx';
import { AppShell } from './AppShell.tsx';

/**
 * Módulos del cliente, en orden del menú. Cada módulo agrega el suyo aquí (una línea)
 * y no toca nada más: así el equipo no se pisa los cambios.
 */
const modules: ClientModule[] = [homeModule, membersModule, paymentsModule, identityModule];

const pick = <K extends keyof ClientModule>(key: K) => modules.flatMap((m) => (m[key] as never[] | undefined) ?? []);

function Splash() {
  return <p className="muted" style={{ padding: '2rem', textAlign: 'center' }}>Cargando…</p>;
}

/** Solo con sesión: si no hay, va al login y recuerda a dónde quería ir. */
function RequireAuth() {
  const { me, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Splash />;
  if (!me) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (me.must_change_password) return <ChangePasswordPage />;
  return <AppShell nav={pick('nav')} />;
}

/** Solo visitantes (login, registro): con sesión se redirige al inicio. */
function GuestOnly() {
  const { me, loading } = useAuth();
  if (loading) return <Splash />;
  if (me) return <Navigate to="/" replace />;
  return <Outlet />;
}

export function App() {
  return useRoutes([
    { element: <GuestOnly />, children: pick('publicRoutes') },
    ...pick('openRoutes'),
    { element: <RequireAuth />, children: pick('routes') },
    { path: '*', element: <EmptyState title="Página no encontrada">La dirección que buscas no existe.</EmptyState> },
  ]);
}
